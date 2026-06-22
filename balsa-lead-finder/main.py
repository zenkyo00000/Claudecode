"""Orchestrateur principal du Balsa Lead Finder.

Usage:
    python main.py                      # run complet, écrit dans Google Sheets
    python main.py --dry-run            # ne touche pas à Google Sheets, écrit un JSON local
    python main.py --resume             # reprend après une interruption (saute les combos déjà faites)
    python main.py --regions "Alma QC" --categories plombier
"""
import argparse
import json
import logging
from datetime import date

from tqdm import tqdm

import config
from analyzers.scorer import score_lead
from scrapers import canada411, google_maps, pages_jaunes, req_quebec, yelp
from utils import checkpoint
from utils.dedup import dedupe_leads

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("main")

SCRAPERS = [google_maps, pages_jaunes, canada411, yelp, req_quebec]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Balsa Lead Finder")
    parser.add_argument("--dry-run", action="store_true", help="N'écrit pas dans Google Sheets")
    parser.add_argument("--resume", action="store_true", help="Reprend depuis le dernier checkpoint")
    parser.add_argument("--regions", nargs="*", default=config.REGIONS)
    parser.add_argument("--categories", nargs="*", default=config.CATEGORIES)
    parser.add_argument("--assigne", default="", help="Nom de la personne assignée aux nouveaux leads")
    return parser.parse_args()


def collect_leads(regions: list[str], categories: list[str], resume: bool) -> list[dict]:
    done = checkpoint.load() if resume else set()
    all_leads: list[dict] = []

    combos = [(r, c) for r in regions for c in categories]
    for region, category in tqdm(combos, desc="Collecte"):
        if resume and checkpoint.is_done(region, category, done):
            continue

        for scraper in SCRAPERS:
            try:
                leads = scraper.search(region, category)
                all_leads.extend(leads)
            except Exception as exc:
                logger.error("Échec scraper %s pour (%s, %s): %s", scraper.__name__, region, category, exc)

        checkpoint.mark_done(region, category)

    return all_leads


def score_and_filter(leads: list[dict]) -> list[dict]:
    max_order = config.LEAD_SCORE_ORDER[config.MIN_LEAD_SCORE_TO_EXPORT]
    scored = []
    for lead in tqdm(leads, desc="Analyse des sites"):
        scored.append(score_lead(lead))

    return [
        lead
        for lead in scored
        if config.LEAD_SCORE_ORDER.get(lead.get("lead_score"), 99) <= max_order
    ]


def save_backup(leads: list[dict]) -> None:
    backup_path = config.DATA_DIR / f"leads_backup_{date.today():%Y%m%d}.json"
    with open(backup_path, "w", encoding="utf-8") as f:
        json.dump(leads, f, ensure_ascii=False, indent=2)
    logger.info("Sauvegarde locale écrite: %s", backup_path)


def main() -> None:
    args = parse_args()

    logger.info("Démarrage collecte sur %d régions x %d catégories", len(args.regions), len(args.categories))
    raw_leads = collect_leads(args.regions, args.categories, args.resume)
    logger.info("Leads bruts collectés (avant dédoublonnage): %d", len(raw_leads))

    unique_leads = dedupe_leads(raw_leads)
    logger.info("Leads uniques: %d", len(unique_leads))

    qualified_leads = score_and_filter(unique_leads)
    logger.info("Leads qualifiés (score <= %s): %d", config.MIN_LEAD_SCORE_TO_EXPORT, len(qualified_leads))

    save_backup(qualified_leads)

    if args.dry_run:
        logger.info("Mode --dry-run : aucune écriture dans Google Sheets.")
        return

    from exporters import google_sheets

    summary = google_sheets.export_leads(qualified_leads, assigne=args.assigne)
    logger.info(
        "Export terminé: %d ajoutés, %d doublons ignorés. Feuille: %s",
        summary["leads_added"],
        summary["leads_skipped_duplicates"],
        summary["spreadsheet_url"],
    )


if __name__ == "__main__":
    main()
