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
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")
PAGESPEED_API_KEY = os.getenv("PAGESPEED_API_KEY", "")
YELP_API_KEY = os.getenv("YELP_API_KEY", "")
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
REQUEST_DELAY_SECONDS = 2.0  # délai minimal entre deux requêtes vers un même site
REQUEST_TIMEOUT_SECONDS = 10
USER_AGENT = "BalsaLeadFinder/1.0 (+https://balsa.agency; prospection B2B Quebec)"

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
