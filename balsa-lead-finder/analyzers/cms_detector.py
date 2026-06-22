"""Détecte le CMS d'un site à partir des headers HTTP et du HTML."""
import logging
import time

import requests

import config

logger = logging.getLogger(__name__)

_SIGNATURES = (
    ("WordPress", ("wp-content", "wp-includes", "/wp-json/")),
    ("Wix", ("wix.com", "static.wixstatic.com", "_wixCssTrack")),
    ("Squarespace", ("squarespace.com", "static1.squarespace.com")),
    ("Weebly", ("weebly.com", "cdn2.editmysite.com")),
    ("Shopify", ("cdn.shopify.com", "shopify.com")),
    ("Webflow", ("webflow.com", "assets-global.website-files.com")),
)


def detect(website_url: str) -> str:
    if not website_url:
        return ""

    try:
        resp = requests.get(
            website_url,
            headers={"User-Agent": config.ANALYZER_USER_AGENT},
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        logger.info("CMS non détectable (%s): %s", website_url, exc)
        return "inconnu"
    finally:
        time.sleep(config.ANALYZER_REQUEST_DELAY_SECONDS)

    haystack = resp.text.lower() + " ".join(resp.headers.values()).lower()

    for cms_name, markers in _SIGNATURES:
        if any(marker.lower() in haystack for marker in markers):
            return cms_name

    return "custom" if resp.status_code < 400 else "inconnu"
