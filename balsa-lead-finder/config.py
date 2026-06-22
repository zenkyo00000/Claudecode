"""Paramètres globaux du Balsa Lead Finder."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

CHECKPOINT_FILE = DATA_DIR / "checkpoint.json"

# --- Clés API / credentials (chargées depuis .env) ---
# Google Maps et Yelp sont scrapés directement (pas de clé requise, voir
# scrapers/google_maps.py et scrapers/yelp.py) — seule PageSpeed Insights
# (utilisée par analyzers/, pas un scraper de leads) garde une clé optionnelle.
PAGESPEED_API_KEY = os.getenv("PAGESPEED_API_KEY", "")
GOOGLE_SHEETS_ID = os.getenv("GOOGLE_SHEETS_ID", "")
GOOGLE_SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "service_account.json")
REQ_QUEBEC_CSV_PATH = os.getenv("REQ_QUEBEC_CSV_PATH", "")

# --- Zones et catégories ciblées ---
REGIONS = [
    "Saguenay QC",
    "Chicoutimi QC",
    "Jonquière QC",
    "Alma QC",
    "Roberval QC",
    "Québec QC",
    "Montréal QC",
]

CATEGORIES = [
    "restaurant",
    "café",
    "traiteur",
    "plombier",
    "électricien",
    "entrepreneur en rénovation",
    "salon de coiffure",
    "salon d'esthétique",
    "spa",
    "comptable",
    "notaire",
    "photographe",
    "vidéaste",
    "coach professionnel",
    "consultant",
    "organisme communautaire",
    "naturopathe",
    "acupuncteur",
    "ostéopathe",
    "centre de fitness",
    "agence immobilière",
]

# --- Paramètres de scraping ---
MAX_RESULTS_PER_QUERY = 20
REQUEST_DELAY_MIN_SECONDS = 2.0  # délai aléatoire entre deux requêtes (anti rate-limit)
REQUEST_DELAY_MAX_SECONDS = 5.0
REQUEST_TIMEOUT_SECONDS = 15

# Usage personnel uniquement : robots.txt est vérifié par défaut, mais peut
# être désactivé pour ton propre usage local (RESPECT_ROBOTS_TXT=false dans
# .env). À ne JAMAIS désactiver pour un usage à grande échelle / commercial.
RESPECT_ROBOTS_TXT = os.getenv("RESPECT_ROBOTS_TXT", "true").lower() != "false"

# À activer uniquement si ton réseau local intercepte le TLS (proxy
# d'entreprise, certain sandbox) et casse Playwright/Chromium. Laisser
# désactivé en usage normal : ça affaiblit la validation TLS.
PLAYWRIGHT_IGNORE_HTTPS_ERRORS = os.getenv("PLAYWRIGHT_IGNORE_HTTPS_ERRORS", "false").lower() == "true"

# Utilisé par analyzers/ pour visiter le site web du lead lui-même : on
# s'identifie de façon transparente (pas de stealth nécessaire, ce n'est
# pas un site tiers protégé qu'on contourne) avec un délai fixe modeste.
ANALYZER_USER_AGENT = "BalsaLeadFinder/1.0 (+https://balsa.agency; analyse de site pour prospection)"
ANALYZER_REQUEST_DELAY_SECONDS = 1.0

# --- Seuils de scoring ---
MIN_LEAD_SCORE_TO_EXPORT = "🟡"  # 🔴 et 🟠 et 🟡 inclus ; mettre "🟠" pour exclure les 🟡
PAGESPEED_LOW_THRESHOLD = 50
DOMAIN_AGE_STALE_YEARS = 3

LEAD_SCORE_ORDER = {"🔴": 0, "🟠": 1, "🟡": 2, "🟢": 3}

# --- Google Sheets ---
SHEET_LEADS_TAB = "Leads"
SHEET_DASHBOARD_TAB = "Dashboard"
SHEET_SCRIPT_TAB = "Script de cold call"
SPREADSHEET_TITLE = "Balsa° - Leads prospection"

STATUS_OPTIONS = [
    "Nouveau",
    "À appeler",
    "Tenté 1x",
    "Tenté 2x",
    "Tenté 3x",
    "Intéressé",
    "RDV fixé",
    "Proposition envoyée",
    "Converti",
    "Sans intérêt",
]

PRIORITY_OPTIONS = ["🔴 Haute", "🟠 Moyenne", "🟡 Basse"]

LEAD_FIELDS = [
    "business_name",
    "category",
    "city",
    "region",
    "phone",
    "email",
    "address",
    "google_maps_url",
    "website_url",
    "website_status",
    "cms_detected",
    "domain_age_years",
    "pagespeed_score",
    "lead_score",
    "source",
    "notes_auto",
]

CRM_FIELDS = [
    "Status",
    "Priorité",
    "Assigné à",
    "Date dernier contact",
    "Prochain suivi",
    "Notes appel 1",
    "Notes appel 2",
    "Notes appel 3",
    "Lien devis",
]
