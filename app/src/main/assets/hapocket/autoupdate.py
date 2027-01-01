"""Home Assistant nachts von selbst aktualisieren (Übersicht → „Updates“, standardmäßig aus).

Es geht nur um Home Assistant selbst. Die App HA-Droid kann das nicht: Android verlangt dort ein Antippen.

Einmal am Tag, nachts: nach neuen Versionen sehen und prüfen, ob es passt (Akku, Temperatur, Speicher). Dann Backup,
und die App lädt die neue Version neben die laufende. Startet die neue nicht, schaltet die App selbst zurück.
Eine neue Monatsversion (2027.1.0) wartet auf ihre erste Korrektur (2027.1.1), Korrekturen kommen gleich.
"""

from __future__ import annotations

from datetime import datetime
import logging
import re
import time

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .heat import heat_state
from .lang import tr

_LOGGER = logging.getLogger(__name__)

CONF_AUTO_UPDATE = "auto_update"
NOTIFICATION_ID = f"{DOMAIN}_auto_update"
AT_HOUR, AT_MINUTE = 4, 10
MIN_BATTERY = 50          # ohne Ladegerät
MIN_FREE_GB = 4.0         # zwei Versionen nebeneinander (3 GB, siehe SystemSwap.fits) und das Backup
MAX_TRIES = 3
KEEP_BACKUPS = 2
SETTLE_S = 60             # so lange kann noch der Fehler vom vorigen Versuch gemeldet werden
GIVE_UP_S = 3 * 3600


def _parse(version: str | None) -> tuple[int, int, int] | None:
    m = re.fullmatch(r"(\d{4})\.(\d+)\.(\d+)", version or "")   # Vorabversionen (b0, dev) nie
    return (int(m[1]), int(m[2]), int(m[3])) if m else None


def decide(installed: str | None, latest: str | None) -> str:
    """none = nichts Neues, wait = neue Monatsversion ohne Korrektur, go = passt."""
    old, new = _parse(installed), _parse(latest)
    if old is None or new is None or new <= old:
        return "none"
    return "go" if new[:2] == old[:2] or new[2] >= 1 else "wait"


def blocker(data: dict) -> str | None:
    """Warum es jetzt gerade nicht geht, oder None."""
    if heat_state(data) != "ok":
        return "heat"
    level = data.get("battery_level")
    if not data.get("charging") and (level is None or level < MIN_BATTERY):
        return "battery"
    free = data.get("storage_free_gb")
    if free is None or free < MIN_FREE_GB:
        return "space"
    return None


class AutoUpdate:
    def __init__(self, hass: HomeAssistant, coordinator) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self._store: Store[dict] = Store(hass, 1, f"{DOMAIN}.auto_update")
        # pending = laufender Versuch, failed = {version, tries, stop}, backups = Namen der eigenen Backups
        self._saved: dict = {}
        self._busy = False

    @property
    def enabled(self) -> bool:
        return bool(self.coordinator.entry.options.get(CONF_AUTO_UPDATE, False))

    async def async_start(self) -> None:
        self._saved = await self._store.async_load() or {}
        entry = self.coordinator.entry
        entry.async_on_unload(async_track_time_change(
            self.hass, self._nightly, hour=AT_HOUR, minute=AT_MINUTE, second=0))
        entry.async_on_unload(self.coordinator.async_add_listener(self.async_evaluate))
        self.async_evaluate()

    def _given_up(self, version: str | None) -> bool:
        failed = self._saved.get("failed") or {}
        return failed.get("version") == version and bool(failed.get("stop"))

    def info(self) -> dict:
        data = self.coordinator.data or {}
        latest = data.get("ha_latest")
        what = decide(data.get("ha_installed"), latest)
        state = {"none": "ok", "wait": "wait"}.get(what) or ("failed" if self._given_up(latest) else blocker(data) or "tonight")
        return {"enabled": self.enabled, "state": state, "latest": latest, "time": f"{AT_HOUR:02d}:{AT_MINUTE:02d}"}

    async def _nightly(self, _now: datetime) -> None:
        if not self.enabled or self._busy or self._saved.get("pending"):
            return
        self._busy = True
        try:
            await self._async_try()
        finally:
            self._busy = False

    async def _async_try(self) -> None:
        try:
            await self.coordinator.async_call("POST", "/check", timeout=60)
        except Exception as err:  # noqa: BLE001 – dann gilt der letzte bekannte Stand
            _LOGGER.debug("Automatisches Update: Nachsehen nicht möglich: %s", err)
        await self.coordinator.async_refresh()
        data = self.coordinator.data or {}
        if not self.coordinator.last_update_success or data.get("update_running") or data.get("z2m_update_running"):
            return
        old, new = data.get("ha_installed"), data.get("ha_latest")
        if decide(old, new) != "go" or self._given_up(new):
            return
        if why := blocker(data):
            _LOGGER.info("Automatisches Update auf %s heute nicht: %s", new, why)
            return
        _LOGGER.info("Automatisches Update: Home Assistant %s → %s", old, new)
        from .health import async_backup_now
        title = tr(self.hass, "HA-Droid vor automatischem Update", "HA-Droid before automatic update")
        name = f"{title} {new}"
        try:
            await async_backup_now(self.hass, name)
        except Exception as err:  # noqa: BLE001
            await self._async_failed(new, str(err), False)
            return
        self._saved["backups"] = [n for n in self._saved.get("backups", []) if n != name] + [name]
        self._saved["pending"] = {"from": old, "to": new, "at": time.time()}
        await self._store.async_save(self._saved)   # gleich: Home Assistant wird bald beendet
        try:
            await self.coordinator.async_post("/update?safe=1")
        except HomeAssistantError as err:
            self._saved.pop("pending", None)
            await self._async_failed(new, str(err), False)

    @callback
    def async_evaluate(self) -> None:
        """Nach jedem Statusabruf: Ist der laufende Versuch zu Ende?"""
        pending = self._saved.get("pending")
        if not pending or not self.coordinator.last_update_success:
            return
        data = self.coordinator.data or {}
        age = time.time() - pending["at"]
        if data.get("ha_installed") == pending["to"]:
            self._saved.pop("pending")
            self._saved.pop("failed", None)
            self.hass.async_create_task(self._async_done(pending))
        elif data.get("update_running") or age < SETTLE_S:
            return
        elif data.get("update_error") or age > GIVE_UP_S:
            self._saved.pop("pending")
            self.hass.async_create_task(self._async_failed(
                pending["to"], data.get("update_error") or "", bool(data.get("update_rolled_back"))))

    async def _async_done(self, pending: dict) -> None:
        await self._store.async_save(self._saved)
        old, new = pending["from"], pending["to"]
        persistent_notification.async_create(
            self.hass,
            tr(self.hass, f"In der Nacht wurde Home Assistant von {old} auf {new} aktualisiert. Funktioniert etwas nicht mehr, stelle unter „Android-Einstellungen“ → „Backup“ das Backup von davor wieder her.",
               f"Home Assistant was updated from {old} to {new} during the night. If something no longer works, restore the backup from before under “Android settings” → “Backup”."),
            title=tr(self.hass, "Home Assistant ist aktualisiert", "Home Assistant is up to date"), notification_id=NOTIFICATION_ID)
        try:
            await self._async_tidy()
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Alte Backups nicht aufgeräumt: %s", err)

    async def _async_tidy(self) -> None:
        """Nur die eigenen Backups von früheren automatischen Updates löschen, die letzten bleiben."""
        names = self._saved.get("backups", [])
        drop, keep = names[:-KEEP_BACKUPS], names[-KEEP_BACKUPS:]
        if not drop:
            return
        from homeassistant.components.backup import async_get_manager
        manager = async_get_manager(self.hass)
        backups, _errors = await manager.async_get_backups()
        for b in list(backups.values()):
            if b.name in drop:
                await manager.async_delete_backup(b.backup_id)
        self._saved["backups"] = keep
        await self._store.async_save(self._saved)

    async def _async_failed(self, version: str, error: str, rolled_back: bool) -> None:
        failed = self._saved.get("failed") or {}
        tries = (failed.get("tries", 0) if failed.get("version") == version else 0) + 1
        stop = rolled_back or tries >= MAX_TRIES
        self._saved["failed"] = {"version": version, "tries": tries, "stop": stop}
        await self._store.async_save(self._saved)
        _LOGGER.warning("Automatisches Update auf %s fehlgeschlagen (%s. Versuch): %s", version, tries, error)
        if not stop:   # morgen noch einmal, ohne jemanden damit zu behelligen
            return
        text = (tr(self.hass, f"Home Assistant {version} ist nicht gestartet, die vorige Version läuft wieder.",
                   f"Home Assistant {version} did not start, the previous version is running again.") if rolled_back else
                tr(self.hass, f"Das Update auf {version} hat {tries} Nächte nicht geklappt: {error}",
                   f"The update to {version} failed {tries} nights in a row: {error}"))
        persistent_notification.async_create(
            self.hass, text + " " + tr(self.hass, "Die nächste Version wird wieder automatisch versucht.", "The next version will be tried automatically again."),
            title=tr(self.hass, "Home Assistant wurde nicht aktualisiert", "Home Assistant was not updated"), notification_id=NOTIFICATION_ID)
