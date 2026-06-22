"""Vérification du robots.txt avant tout scraping HTML.

Chaque scraper basé sur BeautifulSoup doit appeler can_fetch() avant
de récupérer une page. Le résultat est mis en cache par domaine pour
éviter de re-télécharger robots.txt à chaque requête.
"""
import urllib.robotparser
from urllib.parse import urlparse

import config
from utils.stealth import random_user_agent

_cache: dict[str, urllib.robotparser.RobotFileParser] = {}


def _get_parser(url: str) -> urllib.robotparser.RobotFileParser:
    parsed = urlparse(url)
    domain = f"{parsed.scheme}://{parsed.netloc}"
    if domain not in _cache:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(f"{domain}/robots.txt")
        try:
            rp.read()
        except Exception:
            # Si robots.txt est inaccessible, on est conservateur : on bloque.
            rp.disallow_all = True
        _cache[domain] = rp
    return _cache[domain]


def can_fetch(url: str) -> bool:
    """Retourne True si on est autorisé à récupérer cette URL.

    Vérifie robots.txt sauf si RESPECT_ROBOTS_TXT=false (usage perso local
    uniquement, voir config.py)."""
    if not config.RESPECT_ROBOTS_TXT:
        return True
    parser = _get_parser(url)
    return parser.can_fetch(random_user_agent(), url)
