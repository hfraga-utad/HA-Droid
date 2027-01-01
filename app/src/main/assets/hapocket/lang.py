"""Texte der Erweiterung: Deutsch und Englisch stehen im Code, weitere Sprachen in texts/<sprache>.json.

Nachgeschlagen wird über den englischen Text; {0}, {1} … stehen für eingesetzte Werte. Fehlt etwas, bleibt es
englisch. Gegenstück zu I18n.kt in der App. Zeilen im Protokoll von Home Assistant (_LOGGER) bleiben deutsch.
"""

from __future__ import annotations

import json
from pathlib import Path
import re

from homeassistant.core import HomeAssistant

_PLACE = re.compile(r"\{(\d)\}")


def _load() -> dict[str, tuple[dict[str, str], list[tuple[re.Pattern, str]]]]:
    out = {}
    for file in (Path(__file__).parent / "texts").glob("*.json"):
        try:
            texts = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        patterns = [
            (re.compile("(.*?)".join(re.escape(p) for p in _PLACE.split(en)[::2]), re.S), text)
            for en, text in texts.items() if _PLACE.search(en)
        ]
        out[file.stem] = (texts, patterns)
    return out


_TEXTS = _load()   # beim Laden der Erweiterung, das macht Home Assistant außerhalb der Ereignisschleife


def translate(language: str | None, en: str) -> str:
    """Englischer Text in der gewünschten Sprache, sonst unverändert."""
    texts, patterns = _TEXTS.get((language or "").split("-")[0], ({}, []))
    if en in texts:
        return texts[en]
    for pattern, text in patterns:
        if m := pattern.fullmatch(en):
            return _PLACE.sub(lambda p: m.group(int(p.group(1)) + 1), text)
    return en


def tr(hass: HomeAssistant, de: str, en: str) -> str:
    language = hass.config.language or ""
    return de if language.startswith("de") else translate(language, en)
