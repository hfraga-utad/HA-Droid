"""Das Gerät als Lautsprecher: Radio und andere Töne aus Home Assistant (Radio.kt in der App)."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from homeassistant.components import media_source
from homeassistant.components.media_player import (
    BrowseMedia,
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    async_process_play_media_url,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import PocketEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    if "media" in (entry.runtime_data.data or {}):
        async_add_entities([PocketSpeaker(entry.runtime_data, "speaker")])


class PocketSpeaker(PocketEntity, MediaPlayerEntity):
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER
    _attr_media_content_type = MediaType.MUSIC
    _attr_supported_features = (
        MediaPlayerEntityFeature.PLAY_MEDIA | MediaPlayerEntityFeature.BROWSE_MEDIA | MediaPlayerEntityFeature.STOP
        | MediaPlayerEntityFeature.PAUSE | MediaPlayerEntityFeature.PLAY | MediaPlayerEntityFeature.VOLUME_SET
    )

    @property
    def _media(self) -> dict:
        return self.data.get("media") or {}

    @property
    def state(self) -> MediaPlayerState:
        return {"playing": MediaPlayerState.PLAYING, "paused": MediaPlayerState.PAUSED,
                "buffering": MediaPlayerState.BUFFERING}.get(self._media.get("state"), MediaPlayerState.IDLE)

    @property
    def media_title(self) -> str | None:
        return self._media.get("title") or None

    @property
    def volume_level(self) -> float | None:
        volume = self._media.get("volume")
        return None if volume is None else volume / 100

    async def async_browse_media(self, media_content_type: str | None = None, media_content_id: str | None = None) -> BrowseMedia:
        return await media_source.async_browse_media(
            self.hass, media_content_id, content_filter=lambda item: item.media_content_type.startswith("audio/"))

    async def async_play_media(self, media_type: str, media_id: str, **kwargs: Any) -> None:
        title = ((kwargs.get("extra") or {}).get("metadata") or {}).get("title") or (kwargs.get("extra") or {}).get("title") or ""
        if media_source.is_media_source_id(media_id):
            media_id = (await media_source.async_resolve_media(self.hass, media_id, self.entity_id)).url
        if media_id.startswith("/"):   # die App holt es über 127.0.0.1
            media_id = async_process_play_media_url(self.hass, media_id, allow_relative_url=True)
        await self.coordinator.async_post("/media/play?" + urlencode({"url": media_id, "title": str(title)[:80]}))

    async def async_media_stop(self) -> None:
        await self.coordinator.async_post("/media/stop")

    async def async_media_pause(self) -> None:
        await self.coordinator.async_post("/media/pause")

    async def async_media_play(self) -> None:
        await self.coordinator.async_post("/media/resume")

    async def async_set_volume_level(self, volume: float) -> None:
        await self.coordinator.async_post(f"/media/volume?v={round(volume * 100)}")
