"""Scraper 411.ca (anciennement Canada411).

Mêmes réserves que pages_jaunes.py : vérifie robots.txt et respecte un
délai entre requêtes, mais la conformité ToS reste à valider par
l'utilisateur avant un usage en production (voir README).
"""
import logging
import time

import requests
from bs4 import BeautifulSoup

import config
from utils.robots import can_fetch

logger = logging.getLogger(__name__)

BASE_URL = "https://411.ca/search/{category}/{region}"


def search(region: str, category: str, max_results: int = None) -> list[dict]:
    max_results = max_results or config.MAX_RESULTS_PER_QUERY
    url = BASE_URL.format(category=requests.utils.quote(category), region=requests.utils.quote(region))

    if not can_fetch(url):
        logger.warning("robots.txt interdit le scraping de %s — recherche ignorée.", url)
        return []

    try:
        resp = requests.get(
            url,
            headers={"User-Agent": config.USER_AGENT},
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Erreur de requête 411.ca (%s / %s): %s", region, category, exc)
        return []
    finally:
        time.sleep(config.REQUEST_DELAY_SECONDS)

    soup = BeautifulSoup(resp.text, "lxml")
    city = region.split(" QC")[0].strip()
    leads: list[dict] = []

    for card in soup.select(".listing-card, .result-item")[:max_results]:
        name_el = card.select_one(".business-name, h2 a")
        phone_el = card.select_one(".phone-number, .phone")
        address_el = card.select_one(".address")
        website_el = card.select_one("a.website-link")

        name = name_el.get_text(strip=True) if name_el else ""
        if not name:
            continue

        leads.append(
            {
                "business_name": name,
                "category": category,
                "city": city,
                "region": region,
                "phone": phone_el.get_text(strip=True) if phone_el else "",
                "email": "",
                "address": address_el.get_text(strip=True) if address_el else "",
                "google_maps_url": "",
                "website_url": website_el.get("href", "") if website_el else "",
                "source": "411.ca",
            }
        )

    return leads
