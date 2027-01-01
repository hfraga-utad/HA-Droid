"""Hitzeschutz, Teil in Home Assistant: Nachricht hier und auf die Handys mit der App „Home Assistant“.

Die Temperatur misst und bewertet die HA-Pocket-App (Heat.kt), die Steckdose schaltet battery.py. Die Nachricht
auf die Handys kommt auch unterwegs an, ganz ohne Fernzugriff: sie läuft über den Push-Dienst der App.
"""

from __future__ import annotations

import logging

from homeassistant.components import persistent_notification
from homeassistant.core import Event, HomeAssistant, callback

from .const import DOMAIN
from .heat_alarm import STOP_ACTION, HeatAlarm, phone_entities, phones
from .lang import tr

_LOGGER = logging.getLogger(__name__)

NOTIFICATION_ID = f"{DOMAIN}_heat"
LEVELS = ("ok", "warm", "hot", "rest", "alarm")
STOP_CHARGING = ("hot", "rest", "alarm")


def heat_state(data: dict | None) -> str:
    """Stufe aus dem Zustand der App; eine ältere App ohne Hitzeschutz gilt als „ok“."""
    state = ((data or {}).get("heat") or {}).get("state")
    return state if state in LEVELS else "ok"


class HeatWatch:
    def __init__(self, hass: HomeAssistant, coordinator) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self._last = "ok"
        self._ringing = False
        self.alarm = HeatAlarm(hass, coordinator.entry)

    async def async_phone_action(self, event: Event) -> None:
        """„Stopp“ in der Mitteilung auf einem Handy: Die App beendet den Alarm, alles andere folgt ihr."""
        if event.data.get("action") != STOP_ACTION:
            return
        self.alarm.async_stop()
        try:
            await self.coordinator.async_call("POST", "/heat", {"stop": 1})
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Hitzealarm: App nicht erreichbar: %s", err)
        await self.coordinator.async_refresh()

    @callback
    def async_evaluate(self) -> None:
        if not self.coordinator.last_update_success:
            return
        data = self.coordinator.data or {}
        heat = data.get("heat") or {}
        ringing = bool(heat.get("alarm"))
        if ringing and not self._ringing:
            self.alarm.async_start(data.get("battery_temperature"), bool(heat.get("alarm_test")))
        elif self._ringing and not ringing:
            self.alarm.async_stop()
        self._ringing = ringing
        state, before = heat_state(data), self._last
        if state == before:
            return
        self._last = state
        if state == "ok":
            persistent_notification.async_dismiss(self.hass, NOTIFICATION_ID)
            if before != "warm":
                self._push(tr(self.hass, "Der Akku ist wieder kühl", "The battery has cooled down"),
                           tr(self.hass, "HA-Pocket läuft wieder normal.", "HA-Pocket is back to normal."))
            return
        title, text = self._text(state, data)
        persistent_notification.async_create(self.hass, text, title=title, notification_id=NOTIFICATION_ID)
        # Beim Alarm läuten die Handys schon selbst (heat_alarm.py)
        if state != "alarm" and LEVELS.index(state) > LEVELS.index(before):
            self._push(title, text)

    def _text(self, state: str, data: dict) -> tuple[str, str]:
        temp = data.get("battery_temperature")
        at = f" ({temp} °C)" if temp is not None else ""
        if state == "warm":
            return (tr(self.hass, f"Der Akku wird warm{at}", f"The battery is getting warm{at}"),
                    tr(self.hass, "Bitte für Luft sorgen: aus der Sonne nehmen, Hülle ab.",
                       "Please give the device some air: out of the sun, case off."))
        if state == "hot":
            guard = self.coordinator.battery_guard.options
            plug = guard["enabled"] and guard["entity"]
            return (tr(self.hass, f"Der Akku ist heiß{at}", f"The battery is hot{at}"),
                    tr(self.hass, "Das Laden wird gestoppt, bis er abgekühlt ist.", "Charging is stopped until it has cooled down.")
                    if plug else tr(self.hass, "Bitte das Ladegerät abziehen.", "Please unplug the charger."))
        if state == "rest":
            return (tr(self.hass, f"Der Akku ist sehr heiß{at}", f"The battery is very hot{at}"),
                    tr(self.hass, "Weckwort, Kamera und ESPHome pausieren, bis das Gerät abgekühlt ist.",
                       "Wake word, camera and ESPHome are paused until the device has cooled down."))
        return (tr(self.hass, f"Der Akku ist zu heiß{at}", f"The battery is too hot{at}"),
                tr(self.hass, "Home Assistant pausiert gleich, bis das Gerät abgekühlt ist. Bitte nachsehen.",
                   "Home Assistant is about to pause until the device has cooled down. Please check on it."))

    def _push(self, title: str, text: str) -> None:
        """An alle Handys mit der App „Home Assistant“; gibt es keine, passiert nichts."""
        if targets := phone_entities(self.hass):
            self._call("send_message", {"entity_id": targets, "title": title, "message": text})
            return
        for name in phones(self.hass):
            self._call(name, {"title": title, "message": text})

    def _call(self, service: str, data: dict) -> None:
        async def _send() -> None:
            try:
                await self.hass.services.async_call("notify", service, data, blocking=True)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Hitzeschutz: Nachricht über notify.%s nicht möglich: %s", service, err)

        self.hass.async_create_task(_send())
