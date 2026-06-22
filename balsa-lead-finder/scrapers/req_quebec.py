"""Source : Registre des entreprises du Québec (REQ) — données ouvertes.

Le REQ n'expose pas d'API de recherche en ligne ; Données Québec publie
en revanche des extraits CSV téléchargeables (voir README, section REQ).
Ce module lit un extrait local (REQ_QUEBEC_CSV_PATH) et filtre par
ville/catégorie. Comme le REQ ne contient aucune information sur la
présence web d'une entreprise, website_url est toujours laissé vide ici
— ces leads sont donc considérés "🔴 aucun site connu" tant qu'ils n'ont
pas été vérifiés manuellement ou enrichis par une autre source.

Adapter REQ_COLUMN_MAP ci-dessous si le schéma du fichier téléchargé
diffère (Données Québec fait évoluer ses exports de temps en temps).
"""
import csv
import logging

import config

logger = logging.getLogger(__name__)

# Mapping nom_logique -> en-tête de colonne réelle dans le CSV REQ.
REQ_COLUMN_MAP = {
    "name": "NOM_ASSUJ",
    "city": "ADR_VILLE",
    "address": "ADR_LIGNE1",
    "activity": "COD_DESC_ACTIVITE_ECON",
}


def search(region: str, category: str, max_results: int = None) -> list[dict]:
    max_results = max_results or config.MAX_RESULTS_PER_QUERY

    if not config.REQ_QUEBEC_CSV_PATH:
        logger.info("REQ_QUEBEC_CSV_PATH absent — source REQ ignorée.")
        return []

    city = region.split(" QC")[0].strip().lower()
    category_lower = category.lower()
    leads: list[dict] = []

    try:
        with open(config.REQ_QUEBEC_CSV_PATH, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if len(leads) >= max_results:
                    break
                row_city = (row.get(REQ_COLUMN_MAP["city"], "") or "").strip().lower()
                row_activity = (row.get(REQ_COLUMN_MAP["activity"], "") or "").strip().lower()
                if city not in row_city:
                    continue
                if category_lower not in row_activity:
                    continue

                leads.append(
                    {
                        "business_name": row.get(REQ_COLUMN_MAP["name"], "").strip(),
                        "category": category,
                        "city": region.split(" QC")[0].strip(),
                        "region": region,
                        "phone": "",
                        "email": "",
                        "address": row.get(REQ_COLUMN_MAP["address"], "").strip(),
                        "google_maps_url": "",
                        "website_url": "",
                        "source": "REQ Québec",
                    }
                )
    except FileNotFoundError:
        logger.warning("Fichier REQ introuvable: %s", config.REQ_QUEBEC_CSV_PATH)
        return []

    return leads
