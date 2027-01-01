"""Hitzealarm: lässt Sirenen und Lautsprecher klingen, Lichter blinken und die Handys auch im Lautlos-Modus läuten.

Auslöser ist der Zustand der App (`heat.alarm`, Heat.kt); mit „Stopp“ am Gerät oder auf der Seite wird er falsch.
Danach kommt alles wieder in den Zustand von vorher. Der Probealarm läuft über genau denselben Weg, nur kürzer.
"""

from __future__ import annotations

import asyncio
import logging
import time

from homeassistant.components.media_player.browse_media import async_process_play_media_url
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.util import slugify

from .const import CONF_HEAT_ALARM, DOMAIN
from .lang import tr

_LOGGER = logging.getLogger(__name__)

ALARM_DOMAINS = ("siren", "media_player", "light")
RUN_S = 90           # kürzer als ALARM_RUN_MS in Heat.kt: danach beendet die App Home Assistant
TEST_S = 10
PUSH_EVERY_S = 15
SPEAK_AFTER_S = 5    # erst der Ton der Mitteilung (etwa 5 s), dann die Ansage
BLINK_S = 1.5
VOLUME = 0.8
VOLUME_SET = 4       # MediaPlayerEntityFeature.VOLUME_SET
SOUND = f"/{DOMAIN}_static/alarm.mp3"
TAG = f"{DOMAIN}_heat_alarm"
# Ansage auf Android-Handys. Dort spricht die Stimme des Handys, deshalb kurz und in der Sprache von Home Assistant.
SPOKEN = {
    "de": ("Alarm! Der Akku von HA Pocket ist zu heiß! Sofort nachsehen!", "Das ist ein Probealarm. Alles in Ordnung."),
    "en": ("Alarm! The HA Pocket battery is too hot! Check on it now!", "This is a test alarm. Everything is fine."),
    "pt": ("Alarme! A bateria do HA Pocket está demasiado quente! Vá ver já!", "Isto é um teste do alarme. Está tudo bem."),
}
STOP_ACTION = "HAPOCKET_HEAT_STOP"            # Knopf „Stopp“ in der Mitteilung auf dem Handy


def alarm_entities(entry) -> list[str]:
    return list((entry.options.get(CONF_HEAT_ALARM) or {}).get("entities") or [])


@callback
def phones(hass: HomeAssistant) -> list[str]:
    """Nachrichten-Dienste der Handys mit der App „Home Assistant“."""
    return [n for n in hass.services.async_services_for_domain("notify") if n.startswith("mobile_app_")]


@callback
def android_phones(hass: HomeAssistant) -> list[str]:
    """Nur diese können die Ansage; ein iPhone zeigte stattdessen das Wort „TTS“ an."""
    names = {slugify(f"mobile_app_{e.data.get('device_name')}") for e in hass.config_entries.async_entries("mobile_app")
             if "android" in str(e.data.get("os_name", "")).lower()}
    return [n for n in phones(hass) if n in names]


@callback
def phone_entities(hass: HomeAssistant) -> list[str]:
    return [e.entity_id for e in er.async_get(hass).entities.values()
            if e.platform == "mobile_app" and e.domain == "notify" and not e.disabled]


class HeatAlarm:
    def __init__(self, hass: HomeAssistant, entry) -> None:
        self.hass = hass
        self.entry = entry
        self._stop: asyncio.Event | None = None

    @callback
    def async_start(self, temp, test: bool) -> None:
        self.async_stop()
        self._stop = asyncio.Event()
        self.hass.async_create_background_task(self._run(temp, test, self._stop), TAG)

    @callback
    def async_stop(self) -> None:
        if self._stop is not None:
            self._stop.set()
            self._stop = None

    async def _call(self, domain: str, service: str, data: dict) -> None:
        """Ein Gerät, das nicht antwortet, darf die anderen nicht aufhalten."""
        try:
            async with asyncio.timeout(10):
                await self.hass.services.async_call(domain, service, data, blocking=True)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Hitzealarm: %s.%s für %s fehlgeschlagen: %s", domain, service, data.get("entity_id", "Handy"), err)

    async def _run(self, temp, test: bool, stop: asyncio.Event) -> None:
        before = [s for e in alarm_entities(self.entry) if (s := self.hass.states.get(e)) and s.state != "unavailable"]
        sirens = [s.entity_id for s in before if s.domain == "siren"]
        players = [s for s in before if s.domain == "media_player"]
        lights = [s for s in before if s.domain == "light"]
        end = time.monotonic() + (TEST_S if test else RUN_S)
        parts = [self._push(temp, test, stop, end)]
        if sirens:
            parts.append(self._call("siren", "turn_on", {"entity_id": sirens}))
        parts += [self._play(p) for p in players]
        if lights:
            parts.append(self._blink([s.entity_id for s in lights], stop, end))
        try:
            await asyncio.gather(*parts)
            await self._wait(stop, end - time.monotonic())
        finally:
            await asyncio.gather(
                *([self._call("siren", "turn_off", {"entity_id": sirens})] if sirens else []),
                *(self._quiet(p) for p in players),
                *(self._restore(s) for s in lights),
            )

    @staticmethod
    async def _wait(stop: asyncio.Event, seconds: float) -> bool:
        """True, sobald gestoppt wurde."""
        if seconds > 0:
            try:
                await asyncio.wait_for(stop.wait(), seconds)
            except TimeoutError:
                pass
        return stop.is_set()

    async def _push(self, temp, test: bool, stop: asyncio.Event, end: float) -> None:
        if test:
            title = tr(self.hass, "Hitzealarm (Test)", "Heat alarm (test)")
            text = tr(self.hass, "So klingt der Alarm. Es ist alles in Ordnung.", "This is how the alarm sounds. Everything is fine.")
        else:
            title = tr(self.hass, f"ALARM: Akku zu heiß ({temp} °C)", f"ALARM: battery too hot ({temp} °C)")
            text = tr(self.hass, "Sofort nach dem HA-Pocket-Gerät sehen und das Ladegerät abziehen. Brennt oder raucht es: Abstand halten, 112 rufen.",
                      "Check on the HA-Pocket device right away and unplug the charger. If it smokes or burns: keep away and call emergency services.")
        # Android: über den Wecker-Kanal, klingelt auch lautlos; iPhone: kritische Mitteilung (dort einmal erlauben)
        data = {"ttl": 0, "priority": "high", "channel": "alarm_stream", "tag": TAG,
                "actions": [{"action": STOP_ACTION, "title": tr(self.hass, "Stopp", "Stop")}],
                "push": {"interruption-level": "critical", "sound": {"name": "default", "critical": 1, "volume": 1.0}}}
        while True:
            if names := phones(self.hass):
                await asyncio.gather(*(self._call("notify", n, {"title": title, "message": text, "data": data}) for n in names))
            elif ids := phone_entities(self.hass):
                await self._call("notify", "send_message", {"entity_id": ids, "title": title, "message": text})
            # Ansage mit voller Wecker-Lautstärke: der Ton der Mitteilung ist je nach Handy kurz und leise
            if speakers := android_phones(self.hass):
                if await self._wait(stop, SPEAK_AFTER_S):
                    return
                spoken = SPOKEN.get((self.hass.config.language or "")[:2], SPOKEN["en"])[test]
                await asyncio.gather(*(self._call("notify", n, {"message": "TTS", "data": {
                    "ttl": 0, "priority": "high", "media_stream": "alarm_stream_max", "tts_text": spoken}}) for n in speakers))
            left = end - time.monotonic()
            if test or left <= 0 or await self._wait(stop, min(PUSH_EVERY_S, left)):
                return

    async def _play(self, state: State) -> None:
        try:
            url = async_process_play_media_url(self.hass, SOUND)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Hitzealarm: keine Adresse für Lautsprecher: %s", err)
            return
        if state.attributes.get("supported_features", 0) & VOLUME_SET:
            await self._call("media_player", "volume_set", {"entity_id": state.entity_id, "volume_level": VOLUME})
        await self._call("media_player", "play_media", {
            "entity_id": state.entity_id, "media_content_id": url, "media_content_type": "music"})

    async def _quiet(self, state: State) -> None:
        await self._call("media_player", "media_stop", {"entity_id": state.entity_id})
        if (volume := state.attributes.get("volume_level")) is not None:
            await self._call("media_player", "volume_set", {"entity_id": state.entity_id, "volume_level": volume})

    async def _blink(self, ids: list[str], stop: asyncio.Event, end: float) -> None:
        on = True
        while time.monotonic() < end and not stop.is_set():
            await self._call("light", "turn_on" if on else "turn_off", {"entity_id": ids, **({"brightness": 255} if on else {})})
            on = not on
            await self._wait(stop, BLINK_S)

    async def _restore(self, state: State) -> None:
        if state.state != "on":
            await self._call("light", "turn_off", {"entity_id": state.entity_id})
            return
        level = state.attributes.get("brightness")
        await self._call("light", "turn_on", {"entity_id": state.entity_id, **({"brightness": level} if level else {})})
