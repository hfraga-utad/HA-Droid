"""Hören ohne Internet: TinyASR und FastConformer als Spracherkennung in Home Assistant.

Nur wählbar (supported_languages nicht leer), wenn das Modell für die eingestellte Sprache geladen ist.
"""

from __future__ import annotations

from collections.abc import AsyncIterable
import io
import logging
import wave

from homeassistant.components import stt
from homeassistant.components.homeassistant.exposed_entities import async_should_expose
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar, entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .correct import correct, fix_small, fix_verb, tidy
from .entity import PocketEntity
from .localvoice import STT_PARTS, LocalVoiceError

_LOGGER = logging.getLogger(__name__)
MAX_BYTES = 60 * 32000  # eine Minute
# Schlösser, Alarmanlagen, Tore: nie aus einem falsch verstandenen Wort erraten
PROTECTED_DOMAINS = ("lock", "alarm_control_panel", "valve")
PROTECTED_COVERS = ("door", "garage", "gate")


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities(LocalStt(entry.runtime_data, part) for part in STT_PARTS)


@callback
def known_names(hass: HomeAssistant) -> tuple[list[str], list[str]]:
    """Namen der für Sprache freigegebenen Geräte: (normale, geschützte)."""
    names: list[str] = []
    protected: list[str] = []
    entities = er.async_get(hass)
    for state in hass.states.async_all():
        if not async_should_expose(hass, "conversation", state.entity_id):
            continue
        entry = entities.async_get(state.entity_id)
        found = [state.name, *(a for a in (entry.aliases if entry else ()) if isinstance(a, str) and a)]
        guard = state.domain in PROTECTED_DOMAINS or (
            state.domain == "cover" and state.attributes.get("device_class") in PROTECTED_COVERS)
        (protected if guard else names).extend(found)
    return names, protected


class LocalStt(PocketEntity, stt.SpeechToTextEntity):
    """Eine lokale Spracherkennung."""

    def __init__(self, coordinator, part: str) -> None:
        super().__init__(coordinator, f"stt_{part}")
        self._part = part

    @property
    def available(self) -> bool:
        return True

    @property
    def supported_languages(self) -> list[str]:
        voice = self.coordinator.local_voice
        return voice.languages if voice.ready(self._part) else []

    @property
    def supported_formats(self) -> list[stt.AudioFormats]:
        return [stt.AudioFormats.WAV]

    @property
    def supported_codecs(self) -> list[stt.AudioCodecs]:
        return [stt.AudioCodecs.PCM]

    @property
    def supported_bit_rates(self) -> list[stt.AudioBitRates]:
        return [stt.AudioBitRates.BITRATE_16]

    @property
    def supported_sample_rates(self) -> list[stt.AudioSampleRates]:
        return [stt.AudioSampleRates.SAMPLERATE_16000]

    @property
    def supported_channels(self) -> list[stt.AudioChannels]:
        return [stt.AudioChannels.CHANNEL_MONO]

    async def async_process_audio_stream(
        self, metadata: stt.SpeechMetadata, stream: AsyncIterable[bytes]
    ) -> stt.SpeechResult:
        data = bytearray()
        async for chunk in stream:
            if len(data) < MAX_BYTES:
                data.extend(chunk)
        try:
            pcm = bytes(data)
            if pcm[:4] == b"RIFF":
                with wave.open(io.BytesIO(pcm)) as src:
                    pcm = src.readframes(src.getnframes())
            pcm = pcm[: len(pcm) // 2 * 2]
            buf = io.BytesIO()
            with wave.open(buf, "wb") as dst:
                dst.setnchannels(1)
                dst.setsampwidth(2)
                dst.setframerate(16000)
                dst.writeframes(pcm)
            text = await self.coordinator.local_voice.async_listen(self._part, pcm, buf.getvalue())
        except (OSError, EOFError, ValueError, TimeoutError, wave.Error, LocalVoiceError) as err:
            _LOGGER.warning("Lokale Spracherkennung (%s) fehlgeschlagen: %s", self._part, err)
            return stt.SpeechResult(None, stt.SpeechResultState.ERROR)
        names, protected = known_names(self.hass)
        text = correct(tidy(text), names, protected)
        areas = [a.name for a in ar.async_get(self.hass).async_list_areas()]
        lang = self.coordinator.local_voice.language
        text = fix_small(fix_verb(text, lang, [*names, *areas], protected), lang, names, protected)
        return stt.SpeechResult(text, stt.SpeechResultState.SUCCESS)
