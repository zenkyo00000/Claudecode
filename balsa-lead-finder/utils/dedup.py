"""Déduplication des leads par téléphone normalisé ou par nom+ville."""
import re


def normalize_phone(phone: str) -> str:
    return re.sub(r"\D", "", phone or "")[-10:]


def normalize_name_city(name: str, city: str) -> str:
    return f"{(name or '').strip().lower()}|{(city or '').strip().lower()}"


def lead_key(lead: dict) -> str:
    phone_key = normalize_phone(lead.get("phone", ""))
    if len(phone_key) == 10:
        return f"phone:{phone_key}"
    return f"namecity:{normalize_name_city(lead.get('business_name', ''), lead.get('city', ''))}"


def dedupe_leads(leads: list[dict], existing_keys: set[str] | None = None) -> list[dict]:
    """Filtre les doublons internes à `leads`, et ceux déjà présents dans `existing_keys`."""
    existing_keys = existing_keys or set()
    seen: set[str] = set()
    unique: list[dict] = []
    for lead in leads:
        key = lead_key(lead)
        if key in seen or key in existing_keys:
            continue
        seen.add(key)
        unique.append(lead)
    return unique
