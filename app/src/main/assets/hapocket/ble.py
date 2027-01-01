"""Bluetooth-Sensoren über das Handy: Gegenstück zu BleScan.kt in der App.

Android lässt das Linux nicht selbst ans Bluetooth. Die App hört mit und schickt jede Aussendung hierher; für
Home Assistant sieht das aus wie ein entfernter Empfänger (so wie ein Shelly). Nur zuhören, keine Verbindungen:
Geräte, die man koppeln muss (z. B. Schlösser), gehen darüber nicht.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging

import aiohttp

from homeassistant.core import HomeAssistant, callback
from homeassistant.setup import async_setup_component

from .const import API_URL
from .link import async_local_session

_LOGGER = logging.getLogger(__name__)
RETRY_S = 10


class PhoneBluetooth:
    """Hält die Verbindung zur App, solange die Suche eingeschaltet ist."""

    def __init__(self, hass: HomeAssistant, coordinator) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self._task: asyncio.Task | None = None

    @callback
    def async_evaluate(self) -> None:
        """Nach jedem Statusabruf: passend zum Schalter in der App starten oder beenden."""
        on = bool(((self.coordinator.data or {}).get("ble") or {}).get("enabled"))
        if on and (self._task is None or self._task.done()):
            self._task = self.coordinator.entry.async_create_background_task(
                self.hass, self._async_run(), "hapocket_bluetooth")
        elif not on:
            self.async_stop()

    @callback
    def async_stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            self._task = None

    def _source(self) -> str:
        """Feste, erfundene Adresse als Kennung des Empfängers (Android verrät die echte nicht)."""
        digest = hashlib.sha256(self.coordinator.entry.entry_id.encode()).digest()
        return ":".join(f"{b:02X}" for b in (0x02, *digest[:5]))

    async def _async_run(self) -> None:
        # Erst hier laden: Ohne den Schalter soll die Bluetooth-Einbindung nicht mitlaufen
        if not await async_setup_component(self.hass, "bluetooth", {}):
            _LOGGER.warning("Bluetooth-Einbindung von Home Assistant startet nicht")
            await asyncio.sleep(300)
            return
        from homeassistant.components.bluetooth import (
            MONOTONIC_TIME, BaseHaRemoteScanner, async_register_scanner,
        )
        from bluetooth_data_tools import parse_advertisement_data

        class PhoneScanner(BaseHaRemoteScanner):
            """Empfänger „Handy“."""

            @callback
            def async_take(self, payload: bytes) -> None:
                adv = parse_advertisement_data((payload[7:],))
                self._async_on_advertisement(
                    payload[:6].hex(":").upper(), int.from_bytes(payload[6:7], signed=True), adv.local_name,
                    adv.service_uuids, adv.service_data, adv.manufacturer_data, adv.tx_power, {}, MONOTONIC_TIME())

        scanner = PhoneScanner(self._source(), "HA-Pocket", None, False)
        undo = [async_register_scanner(self.hass, scanner), scanner.async_setup()]
        try:
            while True:
                try:
                    await self._async_listen(scanner)
                except (aiohttp.ClientError, asyncio.IncompleteReadError, OSError, TimeoutError) as err:
                    _LOGGER.debug("Bluetooth-Sensoren: Verbindung zur App unterbrochen: %s", err)
                await asyncio.sleep(RETRY_S)
        finally:
            for call in undo:
                call()

    async def _async_listen(self, scanner) -> None:
        session = async_local_session(self.hass)
        async with session.get(
            f"{API_URL}/ble/stream", headers=await self.coordinator.async_headers(),
            timeout=aiohttp.ClientTimeout(total=None, sock_connect=10, sock_read=60),
        ) as resp:
            resp.raise_for_status()
            while True:
                size = int.from_bytes(await resp.content.readexactly(2), "big")
                if not size:
                    continue
                payload = await resp.content.readexactly(size)
                if size < 9:
                    continue
                try:
                    scanner.async_take(payload)
                except Exception as err:  # noqa: BLE001 – eine unlesbare Aussendung soll die anderen nicht aufhalten
                    _LOGGER.debug("Bluetooth-Sensoren: Aussendung nicht lesbar: %s", err)
