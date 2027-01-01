"""Nützliche Dienste auf einen Tipp einrichten: einmal nach der ersten Einrichtung, später unter „Verbindungen“.

Alles davon sind Integrationen von Home Assistant ohne Konto und ohne Schlüssel. Hier werden nur deren Formulare
ausgefüllt (Ort, Land und Sprache sind seit der Einrichtung bekannt). Entfernt wird ein Dienst in Home Assistant selbst:
Am Kalender und an den Aufgaben hängen eigene Daten, die ein Schalter hier nicht versehentlich löschen soll.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging

from homeassistant.components.homeassistant.exposed_entities import (
    async_expose_entity,
    async_get_assistant_settings,
    async_should_expose,
)
from homeassistant.config_entries import SOURCE_USER, ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType, section
from homeassistant.helpers import entity_registry as er

from .lang import tr

_LOGGER = logging.getLogger(__name__)

CONF_ASK = "ask_services"     # entry.data: nach der ersten Einrichtung einmal fragen
CONF_WIZARD = "wizard"        # entry.data: angefangener Schritt des Assistenten, fehlt = fertig oder nie begonnen
CONF_TALK = "talk"            # entry.options: worauf die Fragen in talk.py antworten
ASSISTANT = "conversation"


@dataclass(frozen=True)
class Service:
    domains: tuple[str, ...] = ()
    countries: tuple[str, ...] = ()     # leer = überall
    suggested: bool = False
    talk: str | None = None


# Reihenfolge = Reihenfolge auf der Seite. Möglichst nur Dienste, die es überall gibt (Wetter: Met.no, weltweit)
SERVICES: dict[str, Service] = {
    "weather": Service((), (), True, "weather"),
    "holiday": Service(("holiday",), (), True, "holiday"),
    "news": Service((), (), False, "news"),
    "web": Service((), (), True, "web"),
    "planner": Service(("local_calendar", "local_todo"), (), True),
    "omie": Service(("omie",), ("PT", "ES")),
    "workday": Service(("workday",)),
    "gdacs": Service(("gdacs",)),
}


def _forms(hass: HomeAssistant, domain: str) -> list[dict]:
    """Was in die Formulare der Integration gehört."""
    place = {"latitude": hass.config.latitude, "longitude": hass.config.longitude}
    return {
        "holiday": [{"country": hass.config.country}],
        "workday": [{"country": hass.config.country}],
        "local_calendar": [{"calendar_name": tr(hass, "Kalender", "Calendar")}],
        "local_todo": [{"todo_list_name": tr(hass, "Aufgaben", "Tasks")}],
        "gdacs": [{"location": {**place, "radius": 500_000}}],
    }.get(domain, [])


def _there(hass: HomeAssistant, domain: str) -> bool:
    return bool(hass.config_entries.async_entries(domain, include_ignore=False, include_disabled=False))


def _offered(hass: HomeAssistant, key: str) -> bool:
    service = SERVICES[key]
    if service.countries and hass.config.country not in service.countries:
        return False
    return bool(hass.config.country) or key not in ("holiday", "workday")


@callback
def async_services(hass: HomeAssistant, entry: ConfigEntry) -> dict:
    talk = entry.options.get(CONF_TALK, [])
    return {
        "ask": bool(entry.data.get(CONF_ASK)),
        "wizard": entry.data.get(CONF_WIZARD),
        "services": [
            {"id": key, "suggested": s.suggested,
             "on": all(_there(hass, d) for d in s.domains) and (s.talk is None or s.talk in talk)}
            for key, s in SERVICES.items() if _offered(hass, key)
        ],
    }


async def _async_add(hass: HomeAssistant, domain: str) -> bool:
    """Integration einrichten. Weitere Formulare (z. B. Bundesland) bleiben bei ihren Vorgaben."""
    if _there(hass, domain):
        return True
    flow = hass.config_entries.flow
    result = await flow.async_init(domain, context={"source": SOURCE_USER})
    for data in [*_forms(hass, domain), {}, {}]:
        if result["type"] is not FlowResultType.FORM or result.get("errors"):
            break
        # Abschnitte eines Formulars muss man mitschicken, auch wenn darin alles bei der Vorgabe bleibt
        schema = getattr(result.get("data_schema"), "schema", None) or {}
        blank = {str(name): {} for name, kind in schema.items() if isinstance(kind, section)}
        result = await flow.async_configure(result["flow_id"], {**blank, **data})
    if result["type"] is FlowResultType.CREATE_ENTRY:
        return True
    if result["type"] is FlowResultType.FORM:
        flow.async_abort(result["flow_id"])
    _LOGGER.warning("Dienst %s nicht eingerichtet: %s", domain, result.get("errors") or result.get("reason") or result["type"])
    return False


def weather_entity(hass: HomeAssistant) -> str | None:
    """Das Wetter zu Hause: zuerst, was dem Assistenten freigegeben ist, dann Met.no, dann irgendeines."""
    registry = er.async_get(hass)

    def rank(entity_id: str) -> tuple[bool, bool, str]:
        item = registry.async_get(entity_id)
        return not async_should_expose(hass, ASSISTANT, entity_id), not (item and item.platform == "met"), entity_id

    return min(hass.states.async_entity_ids("weather"), key=rank, default=None)


@callback
def _expose_weather(hass: HomeAssistant) -> None:
    """Dem Sprachassistenten das Wetter freigeben, auch für die eingebauten Sätze. Eine eigene Wahl bleibt."""
    chosen = async_get_assistant_settings(hass, ASSISTANT)
    if any(e.startswith("weather.") and "should_expose" in s for e, s in chosen.items()):
        return
    if entity := weather_entity(hass):
        async_expose_entity(hass, ASSISTANT, entity, True)


async def async_apply(hass: HomeAssistant, entry: ConfigEntry, wanted: list[str]) -> list[str]:
    """Gewählte Dienste einrichten; zurück kommt, was nicht ging."""
    failed = []
    talk = list(entry.options.get(CONF_TALK, []))
    for key, service in SERVICES.items():
        if key not in wanted or not _offered(hass, key):
            continue
        ok = True
        for domain in service.domains:
            try:
                ok = await _async_add(hass, domain) and ok
            except Exception:  # noqa: BLE001 – ein Dienst darf die anderen nicht aufhalten
                _LOGGER.exception("Dienst %s nicht eingerichtet", domain)
                ok = False
        if key == "weather":
            if weather_entity(hass) is None and not _there(hass, "met"):
                try:
                    await hass.config_entries.flow.async_init("met", context={"source": "onboarding"})
                except Exception:  # noqa: BLE001
                    _LOGGER.exception("Met.no nicht eingerichtet")
            for _ in range(20):   # direkt nach der ersten Einrichtung holt Met.no noch seine ersten Daten
                if weather_entity(hass):
                    break
                await asyncio.sleep(0.5)
            ok = weather_entity(hass) is not None or _there(hass, "met")
            _expose_weather(hass)
        if not ok:
            failed.append(key)
        elif service.talk and service.talk not in talk:
            talk.append(service.talk)
    async_asked(hass, entry, {CONF_TALK: talk})
    return failed


@callback
def async_asked(hass: HomeAssistant, entry: ConfigEntry, options: dict | None = None) -> None:
    """Nicht noch einmal fragen."""
    hass.config_entries.async_update_entry(
        entry, data={k: v for k, v in entry.data.items() if k != CONF_ASK}, options={**entry.options, **(options or {})})


@callback
def async_wizard_step(hass: HomeAssistant, entry: ConfigEntry, step: int) -> None:
    """Merken, wie weit der Assistent ist; -1 = beendet."""
    data = {k: v for k, v in entry.data.items() if k not in (CONF_ASK, CONF_WIZARD)}
    if step >= 0:
        data[CONF_WIZARD] = step
    hass.config_entries.async_update_entry(entry, data=data)
