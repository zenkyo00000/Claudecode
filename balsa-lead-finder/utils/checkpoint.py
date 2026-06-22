"""Checkpoint simple pour reprendre une collecte interrompue.

On marque chaque combinaison (région, catégorie) comme "terminée" une
fois traitée, afin de pouvoir relancer main.py --resume sans repartir
de zéro après une interruption (rate limit, crash, etc.).
"""
import json

import config


def load() -> set[str]:
    if not config.CHECKPOINT_FILE.exists():
        return set()
    with open(config.CHECKPOINT_FILE, encoding="utf-8") as f:
        return set(json.load(f))


def mark_done(region: str, category: str) -> None:
    done = load()
    done.add(f"{region}::{category}")
    with open(config.CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(done), f, ensure_ascii=False, indent=2)


def is_done(region: str, category: str, done: set[str]) -> bool:
    return f"{region}::{category}" in done


def clear() -> None:
    if config.CHECKPOINT_FILE.exists():
        config.CHECKPOINT_FILE.unlink()
