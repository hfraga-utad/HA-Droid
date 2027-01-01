"""Sprechen ohne Internet: Piper-Stimme oder die Sprachausgabe des Handys, als Sprachausgabe in Home Assistant."""

from __future__ import annotations

import logging
from typing import Any

import aiohttp

from homeassistant.components.tts import TextToSpeechEntity, TtsAudioType
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import PocketEntity
from .localvoice import LocalVoiceError

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities(LocalTts(entry.runtime_data, part) for part in ("piper", "phone"))


class LocalTts(PocketEntity, TextToSpeechEntity):
    """Eine lokale Sprachausgabe."""

    def __init__(self, coordinator, part: str) -> None:
        super().__init__(coordinator, f"tts_{part}")
        self._part = part

    @property
    def available(self) -> bool:
        return True

    @property
    def default_language(self) -> str:
        return self.coordinator.local_voice.language

    @property
    def supported_languages(self) -> list[str]:
        voice = self.coordinator.local_voice
        return voice.languages if voice.ready(self._part) else []

    @property
    def default_options(self) -> dict[str, Any]:
        # steckt im Namen des Zwischenspeichers: nach einem Stimmenwechsel nicht die alte Aufnahme spielen
        return {"local_voice": self.coordinator.local_voice.voice() or ""} if self._part == "piper" else {}

    @property
    def supported_options(self) -> list[str]:
        return ["local_voice"] if self._part == "piper" else []

    async def async_get_tts_audio(self, message: str, language: str, options: dict[str, Any]) -> TtsAudioType:
        try:
            return "wav", await self.coordinator.local_voice.async_speak(self._part, message)
        except (OSError, KeyError, TimeoutError, aiohttp.ClientError, LocalVoiceError) as err:
            _LOGGER.warning("Lokale Sprachausgabe (%s) fehlgeschlagen: %s", self._part, err)
            raise HomeAssistantError(f"HA-Pocket: {err}") from err
