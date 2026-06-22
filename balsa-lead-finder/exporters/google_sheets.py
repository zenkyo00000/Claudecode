"""Export des leads vers Google Sheets, avec mini-CRM intégré.

Onglets gérés :
  - "Leads"               : toutes les données lead + colonnes CRM
  - "Dashboard"           : compteurs, graphique, leads à rappeler
  - "Script de cold call" : scripts d'appel par catégorie / lead_score
"""
import logging

import gspread
from google.oauth2.service_account import Credentials
from gspread.utils import rowcol_to_a1

import config
from utils.dedup import dedupe_leads, lead_key

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.file",
]

HEADERS = config.LEAD_FIELDS + config.CRM_FIELDS
STATUS_COL = len(config.LEAD_FIELDS) + 1
PRIORITY_COL = len(config.LEAD_FIELDS) + 2

LEAD_SCORE_TO_PRIORITY = {
    "🔴": "🔴 Haute",
    "🟠": "🟠 Moyenne",
    "🟡": "🟡 Basse",
    "🟢": "🟡 Basse",
}

COLD_CALL_SCRIPTS = [
    (
        "🔴 Aucun site web",
        "Bonjour, je m'appelle {assigne} de Balsa°, une agence web d'ici. "
        "J'ai remarqué que {business_name} n'a pas encore de site web — beaucoup de vos clients "
        "potentiels vous cherchent sur Google avant de vous appeler. On aide des entreprises comme "
        "la vôtre à se faire trouver facilement et à avoir l'air professionnel en ligne, sans jargon "
        "technique. Est-ce que ce serait un bon moment pour vous expliquer en 2 minutes comment ça "
        "fonctionne ?",
    ),
    (
        "🟠 Site faible / dépassé",
        "Bonjour, {assigne} de Balsa°. J'ai jeté un œil au site de {business_name} et je pense qu'il "
        "pourrait travailler beaucoup plus fort pour vous — sur mobile, dans Google, et pour convertir "
        "les visiteurs en clients. On accompagne des entreprises québécoises pour moderniser leur site "
        "et améliorer leur visibilité locale. Ça vous intéresserait d'avoir un diagnostic gratuit ?",
    ),
    (
        "🟡 Site moyen",
        "Bonjour, {assigne} de Balsa°. Votre site pour {business_name} a de bonnes bases, mais on "
        "remarque qu'il pourrait générer plus d'appels et de demandes avec quelques ajustements SEO et "
        "une meilleure présence locale sur Google. On offre un audit gratuit de 15 minutes pour vous "
        "montrer où sont les opportunités, ça vous tente ?",
    ),
]


def _client() -> gspread.Client:
    creds = Credentials.from_service_account_file(config.GOOGLE_SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    return gspread.authorize(creds)


def open_or_create_spreadsheet() -> gspread.Spreadsheet:
    client = _client()
    if config.GOOGLE_SHEETS_ID:
        return client.open_by_key(config.GOOGLE_SHEETS_ID)
    logger.info("Aucun GOOGLE_SHEETS_ID fourni — création d'une nouvelle feuille.")
    return client.create(config.SPREADSHEET_TITLE)


def _ensure_worksheet(spreadsheet: gspread.Spreadsheet, title: str, rows: int, cols: int) -> gspread.Worksheet:
    try:
        return spreadsheet.worksheet(title)
    except gspread.WorksheetNotFound:
        return spreadsheet.add_worksheet(title=title, rows=rows, cols=cols)


def setup_leads_tab(spreadsheet: gspread.Spreadsheet) -> gspread.Worksheet:
    ws = _ensure_worksheet(spreadsheet, config.SHEET_LEADS_TAB, rows=2000, cols=len(HEADERS))
    if ws.row_values(1) != HEADERS:
        ws.update("A1", [HEADERS])
        ws.freeze(rows=1)
    _apply_dropdown_validation(spreadsheet, ws)
    return ws


def _apply_dropdown_validation(spreadsheet: gspread.Spreadsheet, ws: gspread.Worksheet) -> None:
    def rule_request(col_index: int, options: list[str]) -> dict:
        return {
            "setDataValidation": {
                "range": {
                    "sheetId": ws.id,
                    "startRowIndex": 1,
                    "endRowIndex": 2000,
                    "startColumnIndex": col_index - 1,
                    "endColumnIndex": col_index,
                },
                "rule": {
                    "condition": {
                        "type": "ONE_OF_LIST",
                        "values": [{"userEnteredValue": v} for v in options],
                    },
                    "showCustomUi": True,
                    "strict": True,
                },
            }
        }

    spreadsheet.batch_update(
        {
            "requests": [
                rule_request(STATUS_COL, config.STATUS_OPTIONS),
                rule_request(PRIORITY_COL, config.PRIORITY_OPTIONS),
            ]
        }
    )


def get_existing_keys(ws: gspread.Worksheet) -> set[str]:
    records = ws.get_all_records()
    return {lead_key(record) for record in records}


def append_leads(ws: gspread.Worksheet, leads: list[dict], assigne: str = "") -> int:
    """Ajoute les nouveaux leads (dédupliqués contre l'existant). Retourne le nombre ajouté."""
    existing_keys = get_existing_keys(ws)
    new_leads = dedupe_leads(leads, existing_keys)
    if not new_leads:
        return 0

    rows = []
    for lead in new_leads:
        row = [lead.get(field, "") for field in config.LEAD_FIELDS]
        row += [
            "Nouveau",
            LEAD_SCORE_TO_PRIORITY.get(lead.get("lead_score", ""), "🟡 Basse"),
            assigne,
            "",  # Date dernier contact
            "",  # Prochain suivi
            "",  # Notes appel 1
            "",  # Notes appel 2
            "",  # Notes appel 3
            "",  # Lien devis
        ]
        rows.append(row)

    ws.append_rows(rows, value_input_option="USER_ENTERED")
    return len(rows)


def setup_dashboard_tab(spreadsheet: gspread.Spreadsheet) -> gspread.Worksheet:
    ws = _ensure_worksheet(spreadsheet, config.SHEET_DASHBOARD_TAB, rows=60, cols=10)
    leads_range = f"'{config.SHEET_LEADS_TAB}'"
    status_col = rowcol_to_a1(1, STATUS_COL).rstrip("1")
    priority_col = rowcol_to_a1(1, PRIORITY_COL).rstrip("1")
    score_col = rowcol_to_a1(1, config.LEAD_FIELDS.index("lead_score") + 1).rstrip("1")
    region_col = rowcol_to_a1(1, config.LEAD_FIELDS.index("region") + 1).rstrip("1")
    next_followup_col = rowcol_to_a1(1, len(config.LEAD_FIELDS) + config.CRM_FIELDS.index("Prochain suivi") + 1).rstrip("1")

    rows = [
        ["Balsa° - Dashboard de prospection", ""],
        ["", ""],
        ["Total leads", f"=COUNTA({leads_range}!A2:A2000)"],
        ["", ""],
        ["Répartition par statut", ""],
    ]
    for status in config.STATUS_OPTIONS:
        rows.append([status, f'=COUNTIF({leads_range}!{status_col}2:{status_col}2000,"{status}")'])

    rows += [["", ""], ["Répartition par priorité (lead_score)", ""]]
    for priority in config.PRIORITY_OPTIONS:
        rows.append([priority, f'=COUNTIF({leads_range}!{priority_col}2:{priority_col}2000,"{priority}")'])

    rows += [["", ""], ["Répartition par région", ""]]
    for region in config.REGIONS:
        rows.append([region, f'=COUNTIF({leads_range}!{region_col}2:{region_col}2000,"{region}")'])

    rows += [
        ["", ""],
        ["Leads à rappeler aujourd'hui", f'=COUNTIF({leads_range}!{next_followup_col}2:{next_followup_col}2000,TODAY())'],
        ["", ""],
        ["Taux de conversion",
         f'=IFERROR(COUNTIF({leads_range}!{status_col}2:{status_col}2000,"Converti")'
         f'/COUNTIF({leads_range}!{status_col}2:{status_col}2000,"<>Nouveau"),0)'],
    ]

    ws.update("A1", rows, value_input_option="USER_ENTERED")
    _add_status_donut_chart(spreadsheet, ws)
    return ws


def _add_status_donut_chart(spreadsheet: gspread.Spreadsheet, ws: gspread.Worksheet) -> None:
    start_row = 5  # ligne "Répartition par statut" + 1
    end_row = start_row + len(config.STATUS_OPTIONS)
    request = {
        "addChart": {
            "chart": {
                "spec": {
                    "title": "Répartition des leads par statut",
                    "pieChart": {
                        "legendPosition": "RIGHT_LEGEND",
                        "pieHole": 0.4,
                        "domain": {
                            "sourceRange": {
                                "sources": [
                                    {
                                        "sheetId": ws.id,
                                        "startRowIndex": start_row,
                                        "endRowIndex": end_row,
                                        "startColumnIndex": 0,
                                        "endColumnIndex": 1,
                                    }
                                ]
                            }
                        },
                        "series": {
                            "sourceRange": {
                                "sources": [
                                    {
                                        "sheetId": ws.id,
                                        "startRowIndex": start_row,
                                        "endRowIndex": end_row,
                                        "startColumnIndex": 1,
                                        "endColumnIndex": 2,
                                    }
                                ]
                            }
                        },
                    },
                },
                "position": {
                    "overlayPosition": {
                        "anchorCell": {"sheetId": ws.id, "rowIndex": 0, "columnIndex": 3}
                    }
                },
            }
        }
    }
    try:
        spreadsheet.batch_update({"requests": [request]})
    except Exception as exc:
        logger.info("Graphique non créé (probablement déjà existant): %s", exc)


def setup_script_tab(spreadsheet: gspread.Spreadsheet) -> gspread.Worksheet:
    ws = _ensure_worksheet(spreadsheet, config.SHEET_SCRIPT_TAB, rows=30, cols=2)
    if ws.row_values(1):
        return ws  # déjà rempli, on ne réécrit pas par-dessus des modifications manuelles

    rows = [["Contexte (lead_score)", "Script suggéré (variables : {business_name}, {assigne})"]]
    rows += [[title, script] for title, script in COLD_CALL_SCRIPTS]
    ws.update("A1", rows)
    return ws


def export_leads(leads: list[dict], assigne: str = "") -> dict:
    """Point d'entrée principal : ouvre/crée la feuille, configure les 3 onglets,
    et ajoute les nouveaux leads. Retourne un résumé."""
    spreadsheet = open_or_create_spreadsheet()
    leads_ws = setup_leads_tab(spreadsheet)
    setup_dashboard_tab(spreadsheet)
    setup_script_tab(spreadsheet)
    added = append_leads(leads_ws, leads, assigne=assigne)
    return {
        "spreadsheet_url": spreadsheet.url,
        "leads_added": added,
        "leads_skipped_duplicates": len(leads) - added,
    }
