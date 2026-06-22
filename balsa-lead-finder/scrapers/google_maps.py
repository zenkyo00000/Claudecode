"""Scraper Google Maps via l'API officielle Places (Text Search + Details).

Source la plus fiable du pipeline : aucune violation de ToS puisqu'on
utilise l'API Google, pas du scraping HTML de maps.google.com.
"""
import logging
import time

import googlemaps

import config

logger = logging.getLogger(__name__)


def _client() -> googlemaps.Client:
    if not config.GOOGLE_MAPS_API_KEY:
        raise RuntimeError("GOOGLE_MAPS_API_KEY manquante dans .env")
    return googlemaps.Client(key=config.GOOGLE_MAPS_API_KEY)


def search(region: str, category: str, max_results: int = None) -> list[dict]:
    """Recherche `category` autour de `region` et retourne des leads bruts."""
    max_results = max_results or config.MAX_RESULTS_PER_QUERY
    client = _client()
    query = f"{category} {region}"

    leads: list[dict] = []
    response = client.places(query=query)

    while True:
        for place in response.get("results", []):
            if len(leads) >= max_results:
                break
            leads.append(_to_lead(client, place, region, category))
        if len(leads) >= max_results:
            break

        token = response.get("next_page_token")
        if not token:
            break
        # Google exige un court délai avant que le page_token soit valide.
        time.sleep(2)
        response = client.places(query=query, page_token=token)

    return leads


def _to_lead(client: googlemaps.Client, place: dict, region: str, category: str) -> dict:
    place_id = place.get("place_id", "")
    details = {}
    if place_id:
        try:
            details = client.place(
                place_id,
                fields=["formatted_phone_number", "website", "url", "formatted_address", "name"],
            ).get("result", {})
        except Exception as exc:
            logger.warning("Échec place details pour %s: %s", place_id, exc)

    address = details.get("formatted_address") or place.get("formatted_address", "")
    city = region.split(" QC")[0].strip()

    return {
        "business_name": details.get("name") or place.get("name", ""),
        "category": category,
        "city": city,
        "region": region,
        "phone": details.get("formatted_phone_number", ""),
        "email": "",
        "address": address,
        "google_maps_url": details.get("url", ""),
        "website_url": details.get("website", ""),
        "source": "Google Maps",
    }
