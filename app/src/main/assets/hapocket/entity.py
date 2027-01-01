"""Gemeinsame Basis für alle HA-Droid-Einträge."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


class PocketEntity(CoordinatorEntity):
    _attr_has_entity_name = True
    _attr_entity_registry_visible_default = False   # nicht auf der Startseite; siehe _hide_entities

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{DOMAIN}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, "app")},
            name="HA-Droid",
            manufacturer="HA-Droid",
            model="Android-App",
            sw_version=(coordinator.data or {}).get("app_version"),
        )

    @property
    def data(self) -> dict:
        return self.coordinator.data or {}
