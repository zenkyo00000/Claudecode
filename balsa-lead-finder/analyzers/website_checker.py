"""Vérifie l'existence et la qualité de base du site web d'un lead."""
import logging
import time
from urllib.parse import urlparse

import requests

import config

logger = logging.getLogger(__name__)

# Certaines sources (ex. Pages Jaunes) renvoient un lien Facebook/Instagram
# à la place d'un vrai site web. Une page de réseau social n'est pas un
# site web : on traite ça comme "aucun site", avec une note distincte —
# c'est d'ailleurs une catégorie de lead recherchée explicitement.
SOCIAL_ONLY_DOMAINS = ("facebook.com", "fb.com", "m.me", "instagram.com")

_NO_WEBSITE_RESULT = {
    "website_status": "aucun",
    "is_https": False,
    "is_mobile_friendly": None,
    "has_analytics": None,
    "http_status": None,
}


def _is_social_only(website_url: str) -> bool:
    host = urlparse(website_url).netloc.lower()
    return any(host == d or host.endswith(f".{d}") for d in SOCIAL_ONLY_DOMAINS)


def check(website_url: str) -> dict:
    """Retourne un diagnostic technique du site, ou 'aucun' si pas d'URL
    (ou si l'URL n'est qu'une page Facebook/Instagram)."""
    if not website_url:
        return dict(_NO_WEBSITE_RESULT)

    if _is_social_only(website_url):
        result = dict(_NO_WEBSITE_RESULT)
        result["social_only"] = True
        return result

    try:
        resp = requests.get(
            website_url,
            headers={"User-Agent": config.USER_AGENT},
            timeout=config.REQUEST_TIMEOUT_SECONDS,
            allow_redirects=True,
        )
    except requests.RequestException as exc:
        logger.info("Site inaccessible (%s): %s", website_url, exc)
        return {
            "website_status": "aucun",
            "is_https": False,
            "is_mobile_friendly": None,
            "has_analytics": None,
            "http_status": None,
        }
    finally:
        time.sleep(config.REQUEST_DELAY_SECONDS)

    html = resp.text.lower()
    is_https = resp.url.startswith("https://")
    is_mobile_friendly = 'name="viewport"' in html
    has_analytics = any(
        marker in html for marker in ("gtag(", "google-analytics", "fbq(", "googletagmanager")
    )

    if resp.status_code >= 400:
        status = "aucun"
    elif not is_https or not is_mobile_friendly:
        status = "faible"
    elif not has_analytics:
        status = "moyen"
    else:
        status = "correct"

    return {
        "website_status": status,
        "is_https": is_https,
        "is_mobile_friendly": is_mobile_friendly,
        "has_analytics": has_analytics,
        "http_status": resp.status_code,
    }


def pagespeed_score(website_url: str) -> int | None:
    """Score PageSpeed Insights (0-100), ou None si l'API n'est pas configurée."""
    if not website_url or not config.PAGESPEED_API_KEY:
        return None

    try:
        resp = requests.get(
            "https://www.googleapis.com/pagespeedonline/v5/runPagespeed",
            params={
                "url": website_url,
                "key": config.PAGESPEED_API_KEY,
                "category": "PERFORMANCE",
                "strategy": "MOBILE",
            },
            timeout=config.REQUEST_TIMEOUT_SECONDS * 2,
        )
        resp.raise_for_status()
        data = resp.json()
        score = data["lighthouseResult"]["categories"]["performance"]["score"]
        return round(score * 100)
    except Exception as exc:
        logger.info("PageSpeed indisponible pour %s: %s", website_url, exc)
        return None
