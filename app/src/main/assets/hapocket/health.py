"""Backups auf Knopfdruck/vor Updates und Reparatur-Hinweise in Home Assistant.

Backup: nimmt die Einstellungen der automatischen Backups (Speicherorte, Passwort, Datenbank).
Ist dort noch nichts eingerichtet, landet das Backup lokal auf dem Gerät.

Reparatur-Hinweise (Einstellungen → System → Reparaturen), werden nach jedem Statusabruf geprüft:
- Akku-Optimierung von Android ist für HA-Droid an
- das verbundene WLAN funkt auf dem Zigbee-Kanal
- der ESP32-C6 (Zigbee über Bluetooth) ist länger als 5 Minuten getrennt
- kein Backup-Speicherort außerhalb des Geräts
"""

from __future__ import annotations

import logging
from pathlib import Path
import re
import time

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN
from .lang import tr

_LOGGER = logging.getLogger(__name__)

LOCAL_DOMAINS = ("backup", DOMAIN)  # „backup.local“ und die SD-Karte – beides geht mit dem Gerät verloren
ESP_GRACE_S = 300
Z2M_CONF = "zigbee2mqtt/configuration.yaml"


# ---------------------------------------------------------------- Backup

def _manager(hass: HomeAssistant):
    from homeassistant.components.backup import async_get_manager
    return async_get_manager(hass)


def _agent_domain(agent_id: str) -> str:
    return agent_id.split(".", 1)[0]


@callback
def backup_info(hass: HomeAssistant) -> dict:
    """Zustand für die Seite: Speicherorte, außer Haus ja/nein, Zeitplan, letzte Backups."""
    try:
        manager = _manager(hass)
    except HomeAssistantError:
        return {"available": False}
    data = manager.config.data
    configured = [a for a in data.create_backup.agent_ids if a in manager.backup_agents]
    offsite = [a for a in configured if _agent_domain(a) not in LOCAL_DOMAINS]
    recurrence = str(data.schedule.recurrence)

    def iso(d):
        return d.isoformat() if d else None

    return {
        "available": True,
        "agents": [{"id": a, "name": getattr(manager.backup_agents[a], "name", a), "offsite": a in offsite}
                   for a in configured],
        "offsite": bool(offsite),
        "schedule": recurrence,
        "last_completed": iso(data.last_completed_automatic_backup),
        "last_attempted": iso(data.last_attempted_automatic_backup),
        "running": str(manager.state) != "idle",
    }


async def async_last_backup(hass: HomeAssistant) -> str | None:
    """Datum des neuesten Backups (egal ob automatisch oder von Hand), über alle Speicherorte."""
    try:
        backups, _errors = await _manager(hass).async_get_backups()
    except Exception:  # noqa: BLE001 – z. B. Cloud gerade nicht erreichbar
        return None
    dates = [b.date for b in backups.values() if getattr(b, "date", None)]
    return max(dates) if dates else None


async def async_backup_now(hass: HomeAssistant, name: str | None = None) -> None:
    """Backup erstellen und warten, bis es fertig ist. Fehler → HomeAssistantError."""
    manager = _manager(hass)
    cfg = manager.config.data.create_backup
    agents = [a for a in cfg.agent_ids if a in manager.backup_agents]
    include_db = cfg.include_database
    if not agents:  # noch nichts eingerichtet → lokal auf dem Gerät
        agents = list(manager.local_backup_agents)[:1]
        include_db = True
    if not agents:
        raise HomeAssistantError(tr(hass, "Kein Speicherort für Backups gefunden", "No backup location found"))
    _LOGGER.info("Backup wird erstellt (%s) → %s", name or "manuell", ", ".join(agents))
    await manager.async_create_backup(
        agent_ids=agents,
        include_addons=None,
        include_all_addons=False,
        include_database=include_db,
        include_folders=None,
        include_homeassistant=True,
        name=name,
        password=cfg.password,
    )


async def async_backup_list(hass: HomeAssistant) -> list[dict]:
    """Die neuesten Backups mit Home-Assistant-Einstellungen, jeweils vom Speicherort, der am schnellsten geht."""
    from awesomeversion import AwesomeVersion
    from homeassistant.const import __version__

    manager = _manager(hass)
    try:
        backups, _errors = await manager.async_get_backups()
    except Exception:  # noqa: BLE001
        return []
    out = []
    for b in sorted(backups.values(), key=lambda x: x.date, reverse=True):
        if not b.homeassistant_included or not b.agents:
            continue
        agent = next((a for a in b.agents if a in manager.local_backup_agents), next(iter(b.agents)))
        out.append({
            "id": b.backup_id, "agent": agent, "name": b.name, "date": b.date, "size": b.agents[agent].size,
            "version": b.homeassistant_version,
            "where": [tr(hass, "dieses Gerät", "this device") if a in manager.local_backup_agents
                      else getattr(manager.backup_agents.get(a), "name", a) for a in b.agents],
            "newer": bool(b.homeassistant_version) and AwesomeVersion(b.homeassistant_version) > AwesomeVersion(__version__),
        })
    return out[:8]


async def async_restore(hass: HomeAssistant, backup_id: str, agent_id: str, password: str | None) -> bool:
    """Backup wiederherstellen; Home Assistant startet dabei neu. False = der Verschlüsselungs-Schlüssel fehlt oder ist falsch.

    Vorher wird der jetzige Stand gesichert, damit sich auch das rückgängig machen lässt (Backups bleiben beim
    Wiederherstellen liegen).
    """
    from homeassistant.components.backup import manager as backup_manager

    manager = _manager(hass)
    backup, _errors = await manager.async_get_backup(backup_id)
    if backup is None or agent_id not in backup.agents:
        raise HomeAssistantError(tr(hass, "Dieses Backup gibt es nicht mehr", "This backup no longer exists"))
    if backup.agents[agent_id].protected:
        password = password or manager.config.data.create_backup.password
        if not password:
            return False
        if not await _password_ok(hass, manager, backup_id, agent_id, password):
            return False
    else:
        password = None
    # Nur auf dem Gerät (schnell, auch ohne Netz) und ohne Schlüssel: nach dem Wiederherstellen gilt womöglich ein anderer
    local = list(manager.local_backup_agents)[:1]
    if not local:
        raise HomeAssistantError(tr(hass, "Kein Speicherort für Backups gefunden", "No backup location found"))
    await manager.async_create_backup(
        agent_ids=local, include_addons=None, include_all_addons=False, include_database=True, include_folders=None,
        include_homeassistant=True, name=tr(hass, "HA-Droid vor dem Wiederherstellen", "HA-Droid before restoring"),
        password=None,
    )
    try:
        await manager.async_restore_backup(
            backup_id, agent_id=agent_id, password=password, restore_addons=None,
            restore_database=backup.database_included, restore_folders=None, restore_homeassistant=True,
        )
    except backup_manager.IncorrectPasswordError:
        return False
    return True


async def _password_ok(hass: HomeAssistant, manager, backup_id: str, agent_id: str, password: str) -> bool:
    """Schlüssel prüfen, bevor gesichert wird. Geht das nicht vorab, entscheidet das Wiederherstellen selbst."""
    from homeassistant.components.backup import manager as backup_manager

    try:
        await manager.async_can_decrypt_on_download(backup_id, agent_id=agent_id, password=password)
    except backup_manager.IncorrectPasswordError:
        return False
    except Exception:  # noqa: BLE001
        pass
    return True


# ---------------------------------------------------------------- Reparatur-Hinweise

def zigbee_channel(config_dir: str) -> int | None:
    """Zigbee-Kanal aus der Zigbee2MQTT-Einstellung (ohne Eintrag: 11, der Standard von Z2M)."""
    p = Path(config_dir) / Z2M_CONF
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r"^\s+channel:\s*(\d+)\s*$", text, re.MULTILINE)
    return int(m.group(1)) if m else 11


def wifi_overlaps(wifi_mhz: int | None, channel: int | None) -> bool:
    """Liegt das WLAN (20 MHz breit) über dem Zigbee-Kanal (2 MHz breit)?"""
    if not wifi_mhz or not channel or not 2400 <= wifi_mhz <= 2500:
        return False
    zigbee_mhz = 2405 + 5 * (channel - 11)
    return abs(zigbee_mhz - wifi_mhz) < 11


def wifi_channel(wifi_mhz: int) -> int:
    return 14 if wifi_mhz == 2484 else (wifi_mhz - 2407) // 5


class HealthCheck:
    """Legt Reparatur-Hinweise an und nimmt sie wieder weg, wenn das Problem weg ist."""

    def __init__(self, hass: HomeAssistant, coordinator) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self._esp_lost_since: float | None = None
        self._channel: int | None = None
        self._channel_read = 0.0
        self._busy = False

    def _set(self, issue_id: str, active: bool, severity=ir.IssueSeverity.WARNING,
             placeholders: dict[str, str] | None = None) -> None:
        if active:
            ir.async_create_issue(
                self.hass, DOMAIN, issue_id, is_fixable=False, severity=severity,
                translation_key=issue_id, translation_placeholders=placeholders,
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    @callback
    def async_evaluate(self) -> None:
        if not self._busy:
            self._busy = True
            self.hass.async_create_task(self._async_check())

    async def _async_check(self) -> None:
        try:
            await self._check()
        except Exception:  # noqa: BLE001 – Hinweise sind ein Extra
            _LOGGER.exception("Reparatur-Hinweise: Prüfung fehlgeschlagen")
        finally:
            self._busy = False

    async def _check(self) -> None:
        data = self.coordinator.data or {}
        if not self.coordinator.last_update_success:
            return  # App gerade nicht erreichbar → nichts ändern

        self._set("battery_optimization", bool(data.get("battery_optimized")))

        zigbee = bool(data.get("zigbee_enabled"))
        if zigbee and time.monotonic() - self._channel_read > 600:
            self._channel = await self.hass.async_add_executor_job(zigbee_channel, self.hass.config.config_dir)
            self._channel_read = time.monotonic()
        mhz = data.get("wifi_mhz")
        overlap = zigbee and wifi_overlaps(mhz, self._channel)
        self._set("wifi_on_zigbee_channel", overlap, placeholders={
            "wifi": str(wifi_channel(mhz)) if overlap else "",
            "zigbee": str(self._channel or ""),
        })

        lost = zigbee and bool(data.get("zigbee_bluetooth")) and not data.get("esp_connected")
        if lost:
            if self._esp_lost_since is None:
                self._esp_lost_since = time.monotonic()
        else:
            self._esp_lost_since = None
        self._set("esp_disconnected",
                  self._esp_lost_since is not None and time.monotonic() - self._esp_lost_since >= ESP_GRACE_S,
                  severity=ir.IssueSeverity.ERROR)

        info = backup_info(self.hass)
        self._set("no_offsite_backup", info.get("available", False) and not info.get("offsite"))
