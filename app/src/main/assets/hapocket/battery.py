"""Akkuschutz: hält den Akku des Geräts zwischen zwei Grenzen, indem er das Ladegerät schaltet.

Ein Gerät, das dauerhaft am Ladegerät hängt, steht ständig bei 100 % – das lässt den Akku schnell
altern und kann ihn aufblähen. Mit einer schaltbaren Steckdose (oder einem USB-Relais) am Ladegerät
lädt HA-Droid nur noch zwischen einer unteren und einer oberen Grenze.

Regeln:
- Akku <= untere Grenze  → Steckdose an
- Akku >= obere Grenze   → Steckdose aus
- dazwischen             → bleibt, wie es ist
- Akkustand unbekannt oder App nicht erreichbar → Steckdose an (lieber laden als leer)
- Akku zu heiß (Hitzeschutz, heat.py) → Steckdose aus, egal bei welchem Stand, bis er abgekühlt ist
- Ruhezeiten (z. B. nachts): nie laden, auch wenn der Akkustand unbekannt ist. In den zwei Stunden davor lädt das
  Gerät bis zur oberen Grenze vor. Ausnahme, abschaltbar: Bei 10 % lädt es bis 20 % – geht das Gerät aus, kann
  Home Assistant die Steckdose sonst nie wieder einschalten.
- Ausgeschaltet wird der Akkuschutz mit eingeschalteter Steckdose verlassen.

Passt das Laden nicht zur Steckdose (an, aber es lädt nicht – oder aus, aber es lädt weiter), steht
nach einigen Minuten eine Warnung auf der Seite und als Benachrichtigung in Home Assistant. Dasselbe gilt,
wenn die Steckdose nicht erreichbar ist: Ist sie dabei aus, läuft der Akku sonst unbemerkt leer.
"""

from __future__ import annotations

import logging
import time

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import CONF_BATTERY_GUARD, DOMAIN
from .heat import STOP_CHARGING, heat_state

_LOGGER = logging.getLogger(__name__)

DEFAULTS = {"enabled": False, "entity": "", "low": 30, "high": 80, "quiet": [], "emergency": True}
ALLOWED_DOMAINS = ("switch", "light", "input_boolean")
MISMATCH_AFTER = 300  # s: so lange darf das Laden der Steckdose hinterherhinken
MIN_SWITCH_GAP = 60   # s: nicht öfter schalten
UNAVAILABLE_AFTER = 300  # s: kurze Aussetzer und der Start von Home Assistant sind kein Grund zur Warnung
NOTIFICATION_ID = f"{DOMAIN}_battery_guard"
PRECHARGE_MIN = 120   # so lange vor einer Ruhezeit wird vorgeladen
EMERGENCY_ON, EMERGENCY_OFF = 10, 20
DAY = 24 * 60

# Text der Benachrichtigung je Problem: deutsch, englisch
MESSAGES = {
    "on_not_charging": (
        "Die Steckdose ist an, aber das Gerät lädt nicht. Ist es die richtige Steckdose, steckt das Ladegerät?",
        "The plug is on, but the device is not charging. Is it the right plug, is the charger plugged in?",
    ),
    "off_still_charging": (
        "Die Steckdose ist aus, aber das Gerät lädt weiter. Hängt das Ladegerät an einer anderen Steckdose?",
        "The plug is off, but the device is still charging. Is the charger connected to another plug?",
    ),
    "switch_unavailable": (
        "Die Steckdose am Ladegerät ist nicht erreichbar, der Akkuschutz kann nicht schalten. "
        "Ist sie gerade aus, läuft der Akku leer. Bitte die Steckdose prüfen oder das Gerät direkt laden.",
        "The plug on the charger cannot be reached, so battery protection cannot switch it. "
        "If it is off right now, the battery will run empty. Please check the plug or charge the device directly.",
    ),
}


def minutes(text: str) -> int:
    """„23:30“ → Minuten seit Mitternacht."""
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def quiet_now(quiet: list[dict], now: int) -> str | None:
    """Ende der laufenden Ruhezeit („07:00“) oder None. Ruhezeiten dürfen über Mitternacht gehen."""
    running = [q for q in quiet if (now - minutes(q["start"])) % DAY < (minutes(q["end"]) - minutes(q["start"])) % DAY]
    return max(running, key=lambda q: (minutes(q["end"]) - now) % DAY)["end"] if running else None


def quiet_soon(quiet: list[dict], now: int) -> bool:
    """Beginnt in den nächsten zwei Stunden eine Ruhezeit?"""
    return any(0 < (minutes(q["start"]) - now) % DAY <= PRECHARGE_MIN for q in quiet)


def guard_options(entry) -> dict:
    return {**DEFAULTS, **(entry.options.get(CONF_BATTERY_GUARD) or {})}


class BatteryGuard:
    def __init__(self, hass: HomeAssistant, coordinator) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self._last_switch = 0.0
        self._want: bool | None = None       # zuletzt gewünschter Zustand der Steckdose
        self._want_since = 0.0
        self._was_enabled = False
        self._notified: str | None = None    # Problem, zu dem gerade eine Benachrichtigung steht
        self._gone_since: float | None = None  # seit wann die Steckdose nicht erreichbar ist
        self.problem: str | None = None      # Kurzschlüssel für die Seite
        self.phase = "off"                   # off | charging | discharging | holding | failsafe | heat | quiet | emergency | prepare
        self.quiet_until: str | None = None  # Ende der laufenden Ruhezeit
        self._rescue = False                 # Notladung in einer Ruhezeit läuft
        self._hot = False                    # bleibt beim letzten bekannten Stand, wenn die App nicht antwortet

    @property
    def options(self) -> dict:
        return guard_options(self.coordinator.entry)

    def status(self) -> dict:
        opts = self.options
        target = self.hass.states.get(opts["entity"]) if opts["entity"] else None
        data = self.coordinator.data or {}
        return {
            **opts,
            "phase": self.phase,
            "problem": self.problem,
            "quiet_until": self.quiet_until,
            "switch_state": target.state if target else None,
            "level": data.get("battery_level") if self.coordinator.last_update_success else None,
            "charging": data.get("charging") if self.coordinator.last_update_success else None,
        }

    @callback
    def async_tick(self, _now=None) -> None:
        self.async_evaluate()

    @callback
    def async_evaluate(self) -> None:
        """Nach jedem Abruf des Gerätezustands (alle 30 s) und nach geänderten Einstellungen."""
        if self.coordinator.last_update_success:
            self._hot = heat_state(self.coordinator.data) in STOP_CHARGING
        opts = self.options
        self.quiet_until = None
        if not opts["enabled"] or not opts["entity"]:
            if self._was_enabled and opts["entity"]:
                self._set(opts["entity"], True, force=True)  # beim Abschalten nicht ohne Strom dastehen
            self._was_enabled = False
            self.phase, self.problem, self._want = "off", None, None
            self._gone_since = None
            self._clear_notification()
            return
        self._was_enabled = True

        entity_id = opts["entity"]
        target = self.hass.states.get(entity_id)
        if target is None or target.state in ("unavailable", "unknown"):
            now = time.monotonic()
            if self._gone_since is None:
                self._gone_since = now
            self.phase, self.problem = "holding", "switch_unavailable"
            self._want = None  # danach zählt die Wartezeit bis zur Lade-Warnung von vorn
            if now - self._gone_since >= UNAVAILABLE_AFTER:
                self._notify(self.problem)
            return
        self._gone_since = None

        data = self.coordinator.data or {}
        level = data.get("battery_level") if self.coordinator.last_update_success else None
        charging = data.get("charging") if self.coordinator.last_update_success else None
        is_on = target.state == "on"

        local = dt_util.now()
        now_min = local.hour * 60 + local.minute
        self.quiet_until = quiet_now(opts["quiet"], now_min)

        if self._hot:
            want, self.phase = False, "heat"
        elif self.quiet_until:
            rescue = opts["emergency"] and level is not None and (
                level <= EMERGENCY_ON or (self._rescue and level < EMERGENCY_OFF))
            want, self.phase = rescue, "emergency" if rescue else "quiet"
        elif level is None:
            want, self.phase = True, "failsafe"
        elif quiet_soon(opts["quiet"], now_min) and (level <= opts["high"] - 5 or (is_on and level < opts["high"])):
            want, self.phase = True, "prepare"
        elif level <= opts["low"]:
            want, self.phase = True, "charging"
        elif level >= opts["high"]:
            want, self.phase = False, "discharging"
        else:
            want = is_on
            self.phase = "charging" if is_on else "discharging"

        self._rescue = self.phase == "emergency"
        if want != self._want:
            self._want, self._want_since = want, time.monotonic()
        if want != is_on:
            self._set(entity_id, want, force=self._hot)

        # Passt das Laden zur Steckdose?
        self.problem = None
        settled = time.monotonic() - self._want_since > MISMATCH_AFTER
        if charging is not None and settled and want == is_on:
            if is_on and not charging and level is not None and level < 100:
                self.problem = "on_not_charging"
            elif not is_on and charging:
                self.problem = "off_still_charging"
        if self.problem:
            self._notify(self.problem)
        else:
            self._clear_notification()

    def _notify(self, problem: str) -> None:
        if self._notified == problem:
            return
        self._notified = problem
        german = (self.hass.config.language or "").startswith("de")
        persistent_notification.async_create(
            self.hass,
            MESSAGES[problem][0 if german else 1],
            title="HA-Droid Akkuschutz" if german else "HA-Droid battery protection",
            notification_id=NOTIFICATION_ID,
        )

    def _clear_notification(self) -> None:
        if self._notified:
            self._notified = None
            persistent_notification.async_dismiss(self.hass, NOTIFICATION_ID)

    def _set(self, entity_id: str, on: bool, force: bool = False) -> None:
        now = time.monotonic()
        if not force and now - self._last_switch < MIN_SWITCH_GAP:
            return
        self._last_switch = now
        _LOGGER.info("Akkuschutz: %s wird %s", entity_id, "eingeschaltet" if on else "ausgeschaltet")
        self.hass.async_create_task(
            self.hass.services.async_call(
                "homeassistant", "turn_on" if on else "turn_off", {"entity_id": entity_id}, blocking=False
            )
        )
