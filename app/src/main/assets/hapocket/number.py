"""Zahlen rund um den Bildschirm: Helligkeit und nach wie vielen Minuten er in den Standby geht."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import PocketEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([
        PocketStandbyAfter(entry.runtime_data, "standby_after"), PocketBrightness(entry.runtime_data, "screen_brightness"),
    ])


class PocketStandbyAfter(PocketEntity, NumberEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:timer-outline"
    _attr_native_min_value = 1
    _attr_native_max_value = 120
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_mode = NumberMode.BOX

    @property
    def native_value(self) -> float | None:
        return self.data.get("standby_after")

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_post(f"/standby/config?after={int(value)}")


class PocketBrightness(PocketEntity, NumberEntity):
    """Helligkeit, solange HA-Droid offen ist. Unbekannt = es gilt die Einstellung des Geräts."""

    _attr_icon = "mdi:brightness-6"
    _attr_native_min_value = 1
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

    @property
    def native_value(self) -> float | None:
        v = self.data.get("screen_brightness")
        return max(1, round(v / 2.55)) if v else None

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_post(f"/screen?brightness={max(1, round(value * 2.55))}")
