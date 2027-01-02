"""Sprechen ohne Internet: Piper-Stimme oder die Sprachausgabe des Handys, als Sprachausgabe in Home Assistant."""

from __future__ import annotations

import io
import logging
import re
import struct
from typing import Any, AsyncGenerator
import wave

import aiohttp

from homeassistant.components.tts import TextToSpeechEntity, TtsAudioType
from homeassistant.components.tts.entity import TTSAudioRequest, TTSAudioResponse
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import PocketEntity
from .localvoice import LocalVoiceError

_LOGGER = logging.getLogger(__name__)


# Lange Antworten stückweise: Der erste Satz ist zu hören, während der Rest noch entsteht
FIRST, NEXT, REST = 40, 160, 60   # Mindestlänge des ersten und der weiteren Stücke, und was mindestens übrig bleiben muss
_END = re.compile(r"(?<!\d)[.!?…]+[\"”»’)]*\s+|[。！？]\s*|\n+")   # nicht nach „1.“ in einer Aufzählung


def _cut(text: str, want: int) -> int:
    """Wo das nächste Stück endet, 0 = (noch) nicht teilen."""
    for m in _END.finditer(text):
        if m.end() >= want:
            return m.end() if len(text) - m.end() >= REST else 0
    return 0


async def _pieces(texts: AsyncGenerator[str]) -> AsyncGenerator[tuple[str, bool]]:
    """Text in Stücken, dazu: Ist es das letzte?"""
    rest, want = "", FIRST
    async for text in texts:
        rest += text
        while cut := _cut(rest, want):
            yield rest[:cut], False
            rest, want = rest[cut:], NEXT
    if rest.strip():
        yield rest, True


def _pcm(wav: bytes) -> tuple[bytes, tuple[int, int, int]]:
    with wave.open(io.BytesIO(wav)) as w:
        return w.readframes(w.getnframes()), (w.getnchannels(), w.getsampwidth(), w.getframerate())


def _open_header(channels: int, width: int, rate: int) -> bytes:
    """WAV-Kopf ohne bekannte Länge."""
    block = channels * width
    return struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 0xFFFFFFFF, b"WAVE", b"fmt ", 16, 1, channels, rate,
                       rate * block, block, width * 8, b"data", 0xFFFFFFFF)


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

    async def async_stream_tts_audio(self, request: TTSAudioRequest) -> TTSAudioResponse:
        return TTSAudioResponse("wav", self._stream(request.message_gen))

    async def _stream(self, texts: AsyncGenerator[str]) -> AsyncGenerator[bytes]:
        form = None
        async for text, last in _pieces(texts):
            _, wav = await self.async_get_tts_audio(text, self.default_language, {})
            if last and form is None:
                yield wav   # kurze Antwort: unverändert
                return
            data, this = _pcm(wav)
            if form is None:
                form = this
                yield _open_header(*form)
            if this == form:
                yield data

    async def async_get_tts_audio(self, message: str, language: str, options: dict[str, Any]) -> TtsAudioType:
        try:
            return "wav", await self.coordinator.local_voice.async_speak(self._part, message)
        except (OSError, KeyError, TimeoutError, aiohttp.ClientError, LocalVoiceError) as err:
            _LOGGER.warning("Lokale Sprachausgabe (%s) fehlgeschlagen: %s", self._part, err)
            raise HomeAssistantError(f"HA-Droid: {err}") from err
