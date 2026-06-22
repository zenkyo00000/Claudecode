"""Scraper pagesjaunes.ca.

ATTENTION (voir README) : les conditions d'utilisation de Pages Jaunes
limitent l'extraction automatisée de leur contenu. Ce module vérifie
robots.txt avant chaque requête (sauf si RESPECT_ROBOTS_TXT=false, usage
perso) et fait tourner User-Agent + délai aléatoire entre deux requêtes
(utils/stealth.py), mais il reste de la responsabilité de l'utilisateur de
valider la conformité légale de cet usage avant une utilisation en
production. Les sélecteurs HTML ci-dessous ont été vérifiés contre le
balisage réel du site (juin 2026) mais devront probablement être ajustés
si Pages Jaunes change sa structure.
"""
import logging
from urllib.parse import parse_qs, urlparse

import requests
from bs4 import BeautifulSoup

import config
from utils.robots import can_fetch
from utils.stealth import random_delay, random_headers

logger = logging.getLogger(__name__)

BASE_URL = "https://www.pagesjaunes.ca/search/si/1/{category}/{region}"


def _extract_website(card) -> str:
    """Le lien 'site web' passe par un redirecteur de tracking
    (/gourl/...?redirect=<url encodée>) : on décode l'URL réelle."""
    link = card.select_one(".mlr__item--website a, a.jsListingWebsite")
    if not link or not link.get("href"):
        return ""
    href = link["href"]
    redirect = parse_qs(urlparse(href).query).get("redirect")
    return redirect[0] if redirect else href


def search(region: str, category: str, max_results: int = None) -> list[dict]:
    max_results = max_results or config.MAX_RESULTS_PER_QUERY
    url = BASE_URL.format(category=requests.utils.quote(category), region=requests.utils.quote(region))

    if not can_fetch(url):
        logger.warning("robots.txt interdit le scraping de %s — recherche ignorée.", url)
        return []

    try:
        resp = requests.get(url, headers=random_headers(), timeout=config.REQUEST_TIMEOUT_SECONDS)
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Erreur de requête Pages Jaunes (%s / %s): %s", region, category, exc)
        return []
    finally:
        random_delay()

    soup = BeautifulSoup(resp.text, "lxml")
    city = region.split(" QC")[0].strip()
    leads: list[dict] = []

    for card in soup.select(".listing, .merchant-card, .jsCard")[:max_results]:
        name_el = card.select_one("a.jsListingName, .listing__name a, h3 a")
        phone_el = card.select_one("[data-phone]")
        address_el = card.select_one(".listing__address, .address")

        name = name_el.get_text(strip=True) if name_el else ""
        if not name:
            continue

        address = address_el.get_text(strip=True) if address_el else ""
        address = address.replace("Itinéraire", "").strip()

        leads.append(
            {
                "business_name": name,
                "category": category,
                "city": city,
                "region": region,
                "phone": phone_el.get("data-phone", "") if phone_el else "",
                "email": "",
                "address": address,
                "google_maps_url": "",
                "website_url": _extract_website(card),
                "source": "Pages Jaunes",
            }
        )

    return leads
