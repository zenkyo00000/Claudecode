"""Scraper Google Maps en mode "simulation navigateur" (Playwright/Chromium).

⚠️ Usage personnel/local uniquement (voir README, section conformité).
Les conditions d'utilisation de Google Maps Platform interdisent
explicitement d'extraire des données de Maps en dehors de l'API
officielle. Ce module contourne cette restriction en pilotant un vrai
navigateur headless — ce n'est PAS conforme aux ToS Google. Volontairement
limité à une rotation de User-Agent + délais aléatoires (utils/stealth.py) :
pas de contournement de CAPTCHA, pas de rotation de proxy/IP. Si Google
bloque ou affiche un CAPTCHA, le scraper s'arrête et le signale au lieu
d'essayer de le contourner davantage.

Le rendu de la page est en JavaScript : on charge la page de recherche
(google.com/maps/search/...), on scrolle le panneau de résultats
(div[role=feed]) pour charger plus de fiches, puis on parse le HTML.
Les classes CSS de Google sont obfusquées et changent régulièrement —
ces sélecteurs sont valides au moment de l'écriture (juin 2026) et
devront être réajustés s'ils cassent (utiliser un navigateur, F12, et
chercher div[role=article] dans le panneau de gauche).
"""
import logging
import random

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

import config
from utils.stealth import random_delay, random_user_agent

logger = logging.getLogger(__name__)

SEARCH_URL = "https://www.google.com/maps/search/{query}?hl=fr"
MAX_SCROLL_ATTEMPTS = 12


def search(region: str, category: str, max_results: int = None) -> list[dict]:
    max_results = max_results or config.MAX_RESULTS_PER_QUERY
    query = f"{category} {region}".replace(" ", "+")
    city = region.split(" QC")[0].strip()

    try:
        html = _fetch_rendered_html(SEARCH_URL.format(query=query), max_results)
    except Exception as exc:
        logger.warning("Échec scraping Google Maps (%s / %s): %s", region, category, exc)
        return []
    finally:
        random_delay()

    return _parse_results(html, region, city, category)[:max_results]


def _fetch_rendered_html(url: str, max_results: int) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page(
                locale="fr-CA",
                user_agent=random_user_agent(),
                ignore_https_errors=config.PLAYWRIGHT_IGNORE_HTTPS_ERRORS,
            )
            page.goto(url, timeout=30000)
            page.wait_for_selector("div[role=feed]", timeout=15000)
            feed = page.query_selector("div[role=feed]")

            last_count = 0
            for _ in range(MAX_SCROLL_ATTEMPTS):
                count = len(page.query_selector_all("div[role=feed] div[role=article]"))
                if count >= max_results or count == last_count:
                    break
                last_count = count
                feed.evaluate("(el) => el.scrollBy(0, 2000)")
                page.wait_for_timeout(random.randint(800, 1800))

            return page.content()
        finally:
            browser.close()


def _parse_results(html: str, region: str, city: str, category: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    feed = soup.select_one("div[role=feed]")
    if not feed:
        logger.info("Aucun panneau de résultats trouvé pour Google Maps (%s, %s).", region, category)
        return []

    leads = []
    for article in feed.find_all("div", attrs={"role": "article"}):
        name = article.get("aria-label", "").strip()
        if not name:
            continue

        link = article.find("a", class_="hfpxzc", href=True)
        website_link = article.find("a", attrs={"data-value": "Site Web"})
        phone_span = article.find("span", class_="UsdlK")

        # Le bloc catégorie/adresse est le premier <div class="W4Efsd"> imbriqué
        # directement sous un autre (le rating a la même classe mais un niveau
        # d'imbrication différent — voir docstring du module).
        info_blocks = article.select("div.W4Efsd > div.W4Efsd")
        address = ""
        if info_blocks:
            texts = [t.strip() for t in info_blocks[0].find_all(string=True) if t.strip()]
            # Ignore le séparateur "·" et les glyphes d'icônes (zone Unicode privée).
            texts = [t for t in texts if t != "·" and not all(0xE000 <= ord(c) <= 0xF8FF for c in t)]
            if len(texts) >= 2:
                # texts[0] est la catégorie ; sans 2e élément, il n'y a pas
                # d'adresse affichée (entreprise sans local physique listé).
                address = texts[-1]

        leads.append(
            {
                "business_name": name,
                "category": category,
                "city": city,
                "region": region,
                "phone": phone_span.get_text(strip=True) if phone_span else "",
                "email": "",
                "address": address,
                "google_maps_url": link["href"] if link else "",
                "website_url": website_link["href"] if website_link else "",
                "source": "Google Maps",
            }
        )

    return leads
