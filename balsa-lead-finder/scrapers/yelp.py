"""Source Yelp via l'API officielle Yelp Fusion (pas de scraping HTML).

Note : l'API Yelp Fusion ne retourne pas l'URL du site web propre au
commerce (seulement son URL de fiche Yelp), donc cette source sert
surtout à découvrir des commerces et leurs coordonnées ; la détection
"site web ou pas" reste faite par analyzers/website_checker.py une fois
qu'on a une URL (via Google Maps en priorité).
"""
import logging
import time

import requests

import config

logger = logging.getLogger(__name__)

SEARCH_URL = "https://api.yelp.com/v3/businesses/search"


def search(region: str, category: str, max_results: int = None) -> list[dict]:
    if not config.YELP_API_KEY:
        logger.info("YELP_API_KEY absente — source Yelp ignorée.")
        return []

    max_results = max_results or config.MAX_RESULTS_PER_QUERY
    headers = {"Authorization": f"Bearer {config.YELP_API_KEY}"}
    params = {"term": category, "location": region, "limit": min(max_results, 50)}

    try:
        resp = requests.get(
            SEARCH_URL, headers=headers, params=params, timeout=config.REQUEST_TIMEOUT_SECONDS
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Erreur API Yelp (%s / %s): %s", region, category, exc)
        return []
    finally:
        time.sleep(config.REQUEST_DELAY_SECONDS)

    city = region.split(" QC")[0].strip()
    leads: list[dict] = []
    for biz in resp.json().get("businesses", []):
        location = biz.get("location", {})
        address = ", ".join(filter(None, location.get("display_address", [])))
        leads.append(
            {
                "business_name": biz.get("name", ""),
                "category": category,
                "city": city,
                "region": region,
                "phone": biz.get("display_phone", ""),
                "email": "",
                "address": address,
                "google_maps_url": "",
                "website_url": "",  # non fourni par l'API Yelp
                "source": "Yelp",
            }
        )
    return leads
