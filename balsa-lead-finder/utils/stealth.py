"""Rotation de User-Agent et délais aléatoires entre requêtes.

Usage personnel/local uniquement : ceci simule un navigateur réel pour
les sites HTML statiques (Pages Jaunes, 411.ca). Volontairement limité à
la rotation de UA + délais aléatoires — pas de contournement de CAPTCHA,
pas de rotation de proxy/IP. Si un site bloque malgré ça, c'est un signal
qu'il faut ralentir ou arrêter, pas une raison d'aller plus loin.
"""
import random
import time

import config

# Quelques UA desktop réalistes et récents (Chrome/Firefox/Edge, Win/Mac/Linux).
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) "
    "Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0",
]


def random_user_agent() -> str:
    return random.choice(USER_AGENTS)


def random_headers() -> dict:
    return {
        "User-Agent": random_user_agent(),
        "Accept-Language": "fr-CA,fr;q=0.9,en;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    }


def random_delay() -> None:
    time.sleep(random.uniform(config.REQUEST_DELAY_MIN_SECONDS, config.REQUEST_DELAY_MAX_SECONDS))
