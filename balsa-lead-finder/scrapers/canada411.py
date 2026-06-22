"""Scraper 411.ca.

Note sur "Canada411" : la marque Canada411 fait aujourd'hui uniquement de
la recherche de particuliers (pages blanches) — son formulaire de
recherche d'entreprises redirige vers yellowpages.ca, qui est le même
moteur/la même société que Pages Jaunes (pagesjaunes.ca est la version
française de Yellow Pages Canada). Il n'y a donc pas de scraper Canada411
séparé : ça serait juste re-scraper Pages Jaunes sous un autre nom. 411.ca
est, lui, un annuaire d'entreprises distinct.

⚠️ Non vérifié en conditions réelles : ce site a renvoyé un 403 Forbidden
constant pendant le développement (probable blocage par réputation d'IP
datacenter plutôt qu'un vrai défi JS/CAPTCHA — testé aussi bien avec
requests qu'avec un vrai navigateur Playwright). Les sélecteurs ci-dessous
sont donc une estimation à valider/ajuster toi-même en inspectant le HTML
réel depuis ta connexion (F12 sur une page de résultats 411.ca).

Mêmes réserves que pages_jaunes.py côté ToS et robots.txt (voir README).
"""
import logging

import requests
from bs4 import BeautifulSoup

import config
from utils.robots import can_fetch
from utils.stealth import random_delay, random_headers

logger = logging.getLogger(__name__)

BASE_URL = "https://411.ca/search/{category}/{region}"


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
        logger.warning("Erreur de requête 411.ca (%s / %s): %s", region, category, exc)
        return []
    finally:
        random_delay()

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
