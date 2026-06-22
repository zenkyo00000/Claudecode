"""Calcule l'âge du domaine, le score PageSpeed et le lead_score final."""
import logging
from datetime import datetime

import whois

import config
from analyzers import cms_detector, website_checker

logger = logging.getLogger(__name__)


def domain_age_years(website_url: str) -> int | None:
    if not website_url:
        return None
    try:
        domain = website_url.split("//")[-1].split("/")[0]
        info = whois.whois(domain)
        creation = info.creation_date
        if isinstance(creation, list):
            creation = creation[0]
        if not creation:
            return None
        return (datetime.now() - creation).days // 365
    except Exception as exc:
        logger.info("Whois indisponible pour %s: %s", website_url, exc)
        return None


def score_lead(lead: dict) -> dict:
    """Enrichit `lead` avec website_status, cms_detected, domain_age_years,
    pagespeed_score, lead_score et notes_auto."""
    website_url = lead.get("website_url", "")

    diagnostic = website_checker.check(website_url)
    lead["website_status"] = diagnostic["website_status"]

    if website_url and diagnostic["website_status"] != "aucun":
        lead["cms_detected"] = cms_detector.detect(website_url)
        lead["domain_age_years"] = domain_age_years(website_url)
        lead["pagespeed_score"] = website_checker.pagespeed_score(website_url)
    else:
        lead["cms_detected"] = ""
        lead["domain_age_years"] = None
        lead["pagespeed_score"] = None

    lead["lead_score"] = _compute_score(lead, diagnostic)
    lead["notes_auto"] = _build_notes(lead, diagnostic)
    return lead


def _compute_score(lead: dict, diagnostic: dict) -> str:
    if lead["website_status"] == "aucun":
        return "🔴"

    weak_signals = 0
    if not diagnostic.get("is_https"):
        weak_signals += 1
    if not diagnostic.get("is_mobile_friendly"):
        weak_signals += 1
    if not diagnostic.get("has_analytics"):
        weak_signals += 1
    age = lead.get("domain_age_years")
    if age is not None and age >= config.DOMAIN_AGE_STALE_YEARS:
        weak_signals += 1
    speed = lead.get("pagespeed_score")
    if speed is not None and speed < config.PAGESPEED_LOW_THRESHOLD:
        weak_signals += 1

    if weak_signals >= 2:
        return "🟠"
    if weak_signals == 1:
        return "🟡"
    return "🟢"


def _build_notes(lead: dict, diagnostic: dict) -> str:
    if lead["website_status"] == "aucun":
        if diagnostic.get("social_only"):
            return "Présence Facebook/Instagram uniquement, aucun site web."
        return "Aucun site web détecté."

    notes = []
    notes.append("HTTP non sécurisé" if not diagnostic.get("is_https") else "HTTPS actif")
    notes.append("non responsive" if not diagnostic.get("is_mobile_friendly") else "responsive mobile")
    if lead.get("cms_detected"):
        notes.append(f"CMS: {lead['cms_detected']}")
    if lead.get("domain_age_years") is not None:
        notes.append(f"domaine vieux de {lead['domain_age_years']} ans")
    if lead.get("pagespeed_score") is not None:
        notes.append(f"PageSpeed mobile: {lead['pagespeed_score']}/100")
    if not diagnostic.get("has_analytics"):
        notes.append("pas d'analytics détecté")

    return ", ".join(notes) + "."
