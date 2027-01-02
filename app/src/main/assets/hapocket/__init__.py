"""HA-Droid: Brücke zwischen Home Assistant und der Android-App, in der es läuft.

Die App bietet auf 127.0.0.1:8765 eine kleine Schnittstelle an. Darüber kommen der Zustand des
Handys (Akku, Laden), der Zigbee-Verbindung und die Update-Anzeige für Home Assistant selbst.
Dazu eine eigene Seite in der Seitenleiste (frontend/panel.js) für den Panel-Betrieb: Standby,
Infos unter der Uhr, Helligkeit.
"""

from __future__ import annotations

from datetime import timedelta
import json
import logging
from pathlib import Path
import re

import aiohttp
from aiohttp import web
import voluptuous as vol

from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import KEY_HASS, HomeAssistantView, StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from . import ai_setup
from .autoupdate import CONF_AUTO_UPDATE, AutoUpdate
from .ble import PhoneBluetooth
from .battery import ALLOWED_DOMAINS, BatteryGuard
from .heat import HeatWatch
from .heat_alarm import ALARM_DOMAINS, alarm_entities, phone_entities, phones
from .health import HealthCheck, async_backup_list, async_backup_now, async_last_backup, async_restore, backup_info
from .lang import tr
from .services import SERVICES, async_apply, async_asked, async_services, async_wizard_step
from .talk import Talk
from .localvoice import PARTS as LOCAL_VOICE_PARTS, LocalVoice, LocalVoiceError
from .link import async_local_session
from .wakewords import WakeWordError, async_fetch, async_repo_words, async_shared_models, load_catalog
from .wear import COMMIT_CHOICES, DEFAULT_COMMIT, DEFAULT_QUIET, WearControl
from .const import (
    API_URL, CONF_BATTERY_GUARD, CONF_HEAT_ALARM, CONF_STANDBY_DATE, CONF_STANDBY_INFO, CONF_STANDBY_ITEMS, DOMAIN, TOKEN_FILE,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [
    Platform.UPDATE, Platform.SENSOR, Platform.BINARY_SENSOR, Platform.BUTTON,
    Platform.SWITCH, Platform.NUMBER, Platform.SELECT, Platform.ASSIST_SATELLITE,
    Platform.STT, Platform.TTS, Platform.MEDIA_PLAYER,
]
PANEL_VERSION = "0.39.1"  # ändert die Adresse von panel.js, damit der Browser eine neue Fassung lädt


CONF_HIDDEN = "entities_hidden"
HIDE = {"binary_sensor", "button", "number", "select", "sensor", "switch", "assist_satellite"}   # nicht: update, stt, tts


def _hide_entities(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Blendet die Einträge aus vorhandenen Installationen einmal aus (neue sind es von Anfang an, siehe PocketEntity).

    Sonst steht HA-Droid auf der Startseite wie ein Gerät im Haus. Bedient wird es auf der eigenen Seite; in Automationen
    und Karten bleiben die Einträge nutzbar. Nur einmal: Wer danach etwas wieder einblendet, behält es.
    """
    if entry.data.get(CONF_HIDDEN):
        return
    registry = er.async_get(hass)
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if item.domain in HIDE and item.hidden_by is None:
            registry.async_update_entity(item.entity_id, hidden_by=er.RegistryEntryHider.INTEGRATION)
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_HIDDEN: True})


def panel_title(language: str) -> str:
    """Name in der Seitenleiste: sagt, worum es geht, damit ihn niemand mit „Einstellungen“ von Home Assistant verwechselt."""
    return {
        "de": "Android-Einstellungen",
        "pt": "Configurações Android",
        "es": "Configuración de Android",
        "fr": "Paramètres Android",
        "it": "Impostazioni Android",
        "nl": "Android-instellingen",
    }.get(language.split("-")[0], "Android settings")


def standby_options(entry: ConfigEntry) -> dict:
    """Was im Standby unter der Uhr steht: bis zu drei Einträge mit freier Beschriftung, Datum an/aus."""
    items = entry.options.get(CONF_STANDBY_ITEMS)
    if items is None:  # Fassung 0.5.0 kannte nur eine Liste von Einträgen
        items = [{"entity": e, "label": ""} for e in entry.options.get(CONF_STANDBY_INFO, [])]
    return {"items": list(items)[:3], "date": entry.options.get(CONF_STANDBY_DATE, True)}


class PocketCoordinator(DataUpdateCoordinator[dict]):
    """Fragt die App regelmäßig nach ihrem Zustand."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=30),
        )
        self.entry = entry
        self._token: str | None = None
        self._info_sent: str | None = None
        self._unsub_info = None
        self.battery_guard = BatteryGuard(hass, self)
        self.heat = HeatWatch(hass, self)
        self.health = HealthCheck(hass, self)
        self.wear = WearControl(hass)
        self.auto_update = AutoUpdate(hass, self)
        self.talk = Talk(hass, self)
        self.voice_last: dict = {}   # heard, answer, error der letzten Frage
        self.local_voice = LocalVoice(hass, self)
        self.bluetooth = PhoneBluetooth(hass, self)

    def _read_token(self) -> str:
        with open(self.hass.config.path(TOKEN_FILE), encoding="utf-8") as f:
            return f.read().strip()

    async def async_headers(self) -> dict:
        if self._token is None:
            self._token = await self.hass.async_add_executor_job(self._read_token)
        return {"Authorization": f"Bearer {self._token}"}

    async def async_call(self, method: str, path: str, params: dict | None = None, timeout: float = 10) -> dict:
        """Aufruf der App mit eigener Wartezeit (Sprachassistent: Abspielen dauert so lange wie die Antwort)."""
        return await self._request(method, path, params, timeout)

    async def _request(self, method: str, path: str, params: dict | None = None, timeout: float = 10) -> dict:
        if self._token is None:
            self._token = await self.hass.async_add_executor_job(self._read_token)
        session = async_local_session(self.hass)
        async with session.request(
            method,
            f"{API_URL}{path}",
            params=params,
            headers={"Authorization": f"Bearer {self._token}"},
            timeout=aiohttp.ClientTimeout(total=timeout),
        ) as resp:
            if resp.status == 401:
                self._token = None
            resp.raise_for_status()
            return await resp.json(content_type=None)

    async def _async_update_data(self) -> dict:
        try:
            return await self._request("GET", "/status")
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(tr(self.hass, f"HA-Droid-App nicht erreichbar: {err}", f"HA-Droid app not reachable: {err}")) from err

    async def async_post(self, path: str) -> None:
        try:
            await self._request("POST", path)
        except aiohttp.ClientResponseError as err:
            if err.status == 409 and path.startswith("/z2m/"):
                raise HomeAssistantError(
                    tr(self.hass, "Zigbee2MQTT-Update gerade nicht möglich: läuft schon, Home Assistant wird aktualisiert oder Zigbee ist aus.", "Zigbee2MQTT update not possible right now: already running, Home Assistant is being updated or Zigbee is off.")
                ) from err
            if err.status == 409 and path.startswith("/app/"):
                raise HomeAssistantError(
                    tr(self.hass, "App-Update nicht möglich: Update-Server nicht erreichbar oder keine neue Version.", "App update not possible: update server not reachable or no new version.")
                ) from err
            if err.status == 409:
                raise HomeAssistantError(
                    tr(self.hass, "Ausschalten nicht erlaubt: Am Gerät in HA-Droid einmal „Erweitert“ → „Vollbild“ öffnen und die Freigabe erteilen.",
                       "Turning off is not allowed: on the device, open “Advanced” → “Full screen” in HA-Droid once and grant the permission.")
                ) from err
            raise HomeAssistantError(f"HA-Droid: {err}") from err
        await self.async_request_refresh()

    @callback
    def async_watch_standby_info(self) -> None:
        """Auf Änderungen der gewählten Einträge hören und die Zeilen dann neu an die App geben."""
        if self._unsub_info is not None:
            self._unsub_info()
            self._unsub_info = None
        ids = [i["entity"] for i in standby_options(self.entry)["items"] if i.get("entity")]

        @callback
        def _changed(event: Event) -> None:
            self.hass.async_create_task(self.async_push_standby_info())

        if ids:
            self._unsub_info = async_track_state_change_event(self.hass, ids, _changed)
        self.hass.async_create_task(self.async_push_standby_info())

    @callback
    def async_stop(self) -> None:
        if self._unsub_info is not None:
            self._unsub_info()
            self._unsub_info = None

    async def async_push_standby_info(self) -> None:
        """Die gewählten Einträge als fertige Textzeilen an die App geben (stehen im Standby unter der Uhr)."""
        opts = standby_options(self.entry)
        lines: list[str] = []
        for item in opts["items"]:
            state = self.hass.states.get(item.get("entity", ""))
            if state is None:
                continue
            value = state.state
            if value in ("unknown", "unavailable"):
                value = "–"
            elif "." in value:
                try:
                    value = f"{round(float(value), 1):g}"
                except ValueError:
                    pass
            unit = state.attributes.get("unit_of_measurement")
            text = f"{value} {unit}" if unit else value
            label = (item.get("label") or "").strip()
            lines.append(f"{label}: {text}" if label else text)
        key = f"{int(opts['date'])}|" + "\n".join(lines)
        if key == self._info_sent:
            return
        try:
            await self._request("POST", "/standby/config", {"date": int(opts["date"])})
            await self._request("POST", "/standby/info", {f"l{i + 1}": line for i, line in enumerate(lines)})
            self._info_sent = key
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Standby-Infos nicht übertragen: %s", err)


def _entry(hass: HomeAssistant) -> ConfigEntry | None:
    entries = hass.config_entries.async_entries(DOMAIN)
    return entries[0] if entries else None


@websocket_api.websocket_command({vol.Required("type"): "hapocket/standby/get"})
@websocket_api.require_admin
@callback
def _ws_standby_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    connection.send_result(msg["id"], standby_options(entry))


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/standby/set",
    vol.Required("items"): vol.All(
        [vol.Schema({vol.Required("entity"): str, vol.Optional("label", default=""): vol.All(str, vol.Length(max=24))})],
        vol.Length(max=3),
    ),
    vol.Optional("date", default=True): bool,
})
@websocket_api.require_admin
@callback
def _ws_standby_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_STANDBY_ITEMS: msg["items"], CONF_STANDBY_DATE: msg["date"]}
    )
    connection.send_result(msg["id"], {"ok": True})


def _mqtt_view(status: dict) -> dict:
    return {
        "available": bool(status.get("mqtt_available")),
        "lan": bool(status.get("mqtt_lan")),
        "users": list(status.get("mqtt_users") or []),
        "addresses": list(status.get("mqtt_addresses") or []),
    }


ANIMATION_TYPES = ("gif", "webp", "png", "jpg", "jpeg", "mp4", "webm")
ANIMATION_MAX_BYTES = 15 * 1024 * 1024


def _animation_dir(hass: HomeAssistant) -> Path:
    return Path(hass.config.path("hapocket"))


def _animation_info(hass: HomeAssistant) -> dict | None:
    """Eigene Animation zum Weckwort: liegt als /config/hapocket/animation.<endung>, die App liest sie dort."""
    folder = _animation_dir(hass)
    for ext in ANIMATION_TYPES:
        file = folder / f"animation.{ext}"
        if file.is_file():
            name = file.name
            try:
                name = (folder / "animation.name").read_text(encoding="utf-8").strip() or name
            except OSError:
                pass
            return {"name": name, "size": file.stat().st_size}
    return None


def _animation_remove(hass: HomeAssistant) -> None:
    folder = _animation_dir(hass)
    for ext in (*ANIMATION_TYPES, "name"):
        (folder / f"animation.{ext}").unlink(missing_ok=True)


def _animation_save(hass: HomeAssistant, ext: str, name: str, data: bytes) -> None:
    folder = _animation_dir(hass)
    folder.mkdir(parents=True, exist_ok=True)
    _animation_remove(hass)
    (folder / f"animation.{ext}").write_bytes(data)
    (folder / "animation.name").write_text(name[:120], encoding="utf-8")


class AnimationView(HomeAssistantView):
    """Hochladen/Entfernen der eigenen Animation (Seite „HA-Droid“ → „Sprache“). Nur für Administratoren."""

    url = "/api/hapocket/animation"
    name = "api:hapocket:animation"

    async def post(self, request: web.Request) -> web.Response:
        if not request["hass_user"].is_admin:
            return self.json_message(tr(request.app[KEY_HASS], "Nur für Administratoren", "Administrators only"), 403)
        hass = request.app[KEY_HASS]
        reader = await request.multipart()
        field = await reader.next()
        while field is not None and field.name != "file":
            field = await reader.next()
        if field is None:
            return self.json_message(tr(request.app[KEY_HASS], "Keine Datei erhalten", "No file received"), 400)
        name = (field.filename or "animation").replace("\\", "/").rsplit("/", 1)[-1]
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if ext not in ANIMATION_TYPES:
            return self.json_message(tr(request.app[KEY_HASS], "Dieser Dateityp geht nicht. Möglich sind GIF, WebP, PNG, JPG, MP4 und WebM.", "This file type does not work. Possible are GIF, WebP, PNG, JPG, MP4 and WebM."), 400)
        data = bytearray()
        while chunk := await field.read_chunk(65536):
            data.extend(chunk)
            if len(data) > ANIMATION_MAX_BYTES:
                return self.json_message(tr(request.app[KEY_HASS], "Die Datei ist zu groß (höchstens 15 MB).", "The file is too large (15 MB at most)."), 413)
        if not data:
            return self.json_message(tr(request.app[KEY_HASS], "Die Datei ist leer", "The file is empty"), 400)
        await hass.async_add_executor_job(_animation_save, hass, ext, name, bytes(data))
        return self.json({"name": name, "size": len(data)})

    async def delete(self, request: web.Request) -> web.Response:
        if not request["hass_user"].is_admin:
            return self.json_message(tr(request.app[KEY_HASS], "Nur für Administratoren", "Administrators only"), 403)
        hass = request.app[KEY_HASS]
        await hass.async_add_executor_job(_animation_remove, hass)
        return self.json({"ok": True})


WAKEWORD_MAX_BYTES = 5 * 1024 * 1024  # microWakeWord-Modelle sind meist unter 100 KB


def _wakeword_id(filename: str) -> str:
    """Dateiname → Kennung des Weckworts (klein, nur a–z, 0–9, _)."""
    stem = filename.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0].lower()
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9_]", "_", stem)).strip("_")[:40] or "eigenes_weckwort"


def _wakeword_save(hass: HomeAssistant, wid: str, model: bytes | None, meta: dict | None) -> None:
    folder = Path(hass.config.path("hapocket", "wakeword"))
    folder.mkdir(parents=True, exist_ok=True)
    if model is not None:
        (folder / f"{wid}.json").unlink(missing_ok=True)  # alte Beschreibung gehört nicht zum neuen Modell
        (folder / f"{wid}.tflite").write_bytes(model)
    if meta is not None:
        (folder / f"{wid}.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")


def _wakeword_remove(hass: HomeAssistant, wid: str) -> None:
    folder = Path(hass.config.path("hapocket", "wakeword"))
    for ext in ("tflite", "json"):
        (folder / f"{wid}.{ext}").unlink(missing_ok=True)


class WakeWordView(HomeAssistantView):
    """Eigenes Weckwort hochladen/entfernen (microWakeWord: .tflite + .json). Nur für Administratoren."""

    url = "/api/hapocket/wakeword"
    name = "api:hapocket:wakeword"

    async def post(self, request: web.Request) -> web.Response:
        if not request["hass_user"].is_admin:
            return self.json_message(tr(request.app[KEY_HASS], "Nur für Administratoren", "Administrators only"), 403)
        hass = request.app[KEY_HASS]
        model: tuple[str, bytes] | None = None
        meta: tuple[str, dict] | None = None
        reader = await request.multipart()
        while (field := await reader.next()) is not None:
            if field.name != "file":
                continue
            fname = field.filename or ""
            ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
            if ext not in ("tflite", "json"):
                return self.json_message(tr(request.app[KEY_HASS], f"„{fname}“ passt nicht – gebraucht wird die .tflite-Datei (und die .json dazu).", f"“{fname}” does not fit – the .tflite file (and its .json) is needed."), 400)
            data = bytearray()
            while chunk := await field.read_chunk(65536):
                data.extend(chunk)
                if len(data) > WAKEWORD_MAX_BYTES:
                    return self.json_message(tr(request.app[KEY_HASS], "Die Datei ist zu groß (höchstens 5 MB).", "The file is too large (5 MB at most)."), 413)
            if ext == "tflite":
                if len(data) < 16 or data[4:8] != b"TFL3":
                    return self.json_message(tr(request.app[KEY_HASS], f"„{fname}“ ist keine TensorFlow-Lite-Datei.", f"“{fname}” is not a TensorFlow Lite file."), 400)
                model = (fname, bytes(data))
            else:
                try:
                    parsed = json.loads(bytes(data).decode("utf-8"))
                except ValueError:
                    return self.json_message(tr(request.app[KEY_HASS], f"„{fname}“ lässt sich nicht lesen (kein gültiges JSON).", f"“{fname}” cannot be read (not valid JSON)."), 400)
                if not isinstance(parsed, dict) or not isinstance(parsed.get("micro"), dict):
                    return self.json_message(
                        tr(request.app[KEY_HASS], f"„{fname}“ ist keine microWakeWord-Beschreibung. openWakeWord-Modelle gehen hier nicht.", f"“{fname}” is not a microWakeWord description. openWakeWord models do not work here."), 400)
                meta = (fname, parsed)
        if model is None and meta is None:
            return self.json_message(tr(request.app[KEY_HASS], "Keine Datei erhalten", "No file received"), 400)
        # Kennung: aus der Beschreibung (sonst aus dem Modell) – beide Dateien landen unter demselben Namen
        wid = _wakeword_id(meta[0] if meta else model[0])
        folder = Path(hass.config.path("hapocket", "wakeword"))
        if model is None and not await hass.async_add_executor_job((folder / f"{wid}.tflite").is_file):
            return self.json_message(tr(request.app[KEY_HASS], "Die .tflite-Datei fehlt – bitte beide Dateien zusammen auswählen.", "The .tflite file is missing – please select both files together."), 400)
        await hass.async_add_executor_job(
            _wakeword_save, hass, wid, model[1] if model else None, meta[1] if meta else None)
        if meta is None:
            # ohne Beschreibung könnte es openWakeWord sein; das braucht zwei gemeinsame Modelle
            try:
                await async_shared_models(hass)
            except WakeWordError as err:
                _LOGGER.debug("Gemeinsame Modelle nicht geladen: %s", err)
        label = str((meta[1] if meta else {}).get("wake_word") or wid)
        return self.json({"id": wid, "name": label})

    async def delete(self, request: web.Request) -> web.Response:
        if not request["hass_user"].is_admin:
            return self.json_message(tr(request.app[KEY_HASS], "Nur für Administratoren", "Administrators only"), 403)
        wid = request.query.get("id", "")
        if not re.fullmatch(r"[a-z0-9_]{1,40}", wid):
            return self.json_message(tr(request.app[KEY_HASS], "Unbekanntes Weckwort", "Unknown wake word"), 400)
        await request.app[KEY_HASS].async_add_executor_job(_wakeword_remove, request.app[KEY_HASS], wid)
        return self.json({"ok": True})


def _wake_view(status: dict) -> dict:
    return {
        "enabled": bool(status.get("wakeword")),
        "running": bool(status.get("wakeword_running")),
        "model": status.get("wakeword_model"),
        "models": dict(status.get("wakeword_labels") or {}),
        "custom": list(status.get("wakeword_custom") or []),
        "mic": bool(status.get("wakeword_mic")),
        "error": status.get("wakeword_error"),
        "last": status.get("wakeword_last"),
        "cutoff": status.get("wakeword_cutoff") or 0,
        "beep": bool(status.get("wakeword_beep", True)),
        "wake": bool(status.get("wakeword_wake", True)),
        "anim": status.get("wakeword_anim") or "eclipse",
        "voice": bool(status.get("voice", False)),
        "voice_supported": "voice" in status,
        "voice_connected": bool(status.get("voice_connected")),
        "voice_state": status.get("voice_state") or "idle",
        "voice_volume": status.get("voice_volume", -1),
    }


async def _mqtt_call(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict,
                     method: str, path: str, params: dict | None = None, view=_mqtt_view) -> None:
    """Gibt eine Einstellung an die App weiter und antwortet mit dem neuen Stand (MQTT, Weckwort)."""
    entry = _entry(hass)
    if entry is None or getattr(entry, "runtime_data", None) is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    coordinator: PocketCoordinator = entry.runtime_data
    try:
        if coordinator._token is None:  # noqa: SLF001
            coordinator._token = await hass.async_add_executor_job(coordinator._read_token)  # noqa: SLF001
        session = async_local_session(hass)
        async with session.request(
            method, f"{API_URL}{path}", params=params,
            headers={"Authorization": f"Bearer {coordinator._token}"},  # noqa: SLF001
            timeout=aiohttp.ClientTimeout(total=30),
        ) as resp:
            body = await resp.json(content_type=None)
            if resp.status != 200:
                connection.send_error(msg["id"], "app_error", str(body.get("error") or f"HTTP {resp.status}"))
                return
    except Exception as err:  # noqa: BLE001
        connection.send_error(msg["id"], "app_unreachable", tr(hass, f"HA-Droid-App nicht erreichbar: {err}", f"HA-Droid app not reachable: {err}"))
        return
    connection.send_result(msg["id"], view(body))
    await coordinator.async_request_refresh()


@websocket_api.websocket_command({vol.Required("type"): "hapocket/mqtt/get"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_mqtt_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "GET", "/status")


# --- Lokale Sprache ohne Internet (Reiter „Sprache“) ------------------------------------------------------

@websocket_api.websocket_command({vol.Required("type"): "hapocket/local_voice/get"})
@websocket_api.require_admin
@callback
def _ws_local_voice_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass)
    if entry is None or getattr(entry, "runtime_data", None) is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    connection.send_result(msg["id"], entry.runtime_data.local_voice.info())


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/local_voice/set",
    vol.Optional("part"): vol.In(LOCAL_VOICE_PARTS),
    vol.Optional("on", default=True): bool,
    vol.Optional("voice"): vol.All(str, vol.Length(max=64)),
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_local_voice_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass)
    if entry is None or getattr(entry, "runtime_data", None) is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    local_voice: LocalVoice = entry.runtime_data.local_voice
    try:
        await local_voice.async_set(msg.get("part"), msg["on"], msg.get("voice"))
    except LocalVoiceError as err:
        connection.send_error(msg["id"], "not_offered", str(err))
        return
    connection.send_result(msg["id"], local_voice.info())


# --- Wecker und Timer (Reiter „Wecker“) ------------------------------------------------------------------

def _clock_view(body: dict) -> dict:
    return body.get("clock", body) if isinstance(body, dict) else {}


@websocket_api.websocket_command({vol.Required("type"): "hapocket/clock/get"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_clock_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "GET", "/clock", view=_clock_view)


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/clock/set",
    vol.Optional("sound"): vol.In(["alarm", "beep"]),
    vol.Optional("tone"): vol.All(str, vol.Length(max=1000)),   # Adresse aus der Liste, leer = Weckton des Geräts
    vol.Optional("ramp"): vol.All(int, vol.Range(min=0, max=300)),
    vol.Optional("volume"): vol.All(int, vol.Range(min=10, max=100)),
    vol.Optional("snooze"): vol.All(int, vol.Range(min=1, max=60)),
    vol.Optional("timer_sound"): bool,
    vol.Optional("timer_show"): bool,
    vol.Optional("alarms"): [{
        vol.Required("id"): int,
        vol.Required("hour"): vol.All(int, vol.Range(min=0, max=23)),
        vol.Required("minute"): vol.All(int, vol.Range(min=0, max=59)),
        vol.Optional("days", default=0): vol.All(int, vol.Range(min=0, max=127)),
        vol.Optional("label", default=""): vol.All(str, vol.Length(max=40)),
        vol.Optional("enabled", default=True): bool,
        vol.Optional("date", default=""): vol.Match(r"^(\d{4}-\d{2}-\d{2})?$"),   # einmalig an diesem Tag
    }],
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_clock_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    if "alarms" in msg:
        await _mqtt_call(hass, connection, msg, "POST", "/clock/alarms",
                         {"list": json.dumps(msg["alarms"][:10])}, view=_clock_view)
        return
    params = {k: (int(v) if isinstance(v, bool) else v) for k, v in msg.items()
              if k in ("sound", "tone", "ramp", "volume", "snooze", "timer_sound", "timer_show")}
    await _mqtt_call(hass, connection, msg, "POST", "/clock", params, view=_clock_view)


@websocket_api.websocket_command({vol.Required("type"): "hapocket/clock/tones"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_clock_tones(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "GET", "/clock/tones", view=lambda body: body)


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/clock/action",
    vol.Required("action"): vol.In(["stop", "snooze", "test_alarm", "test_timer", "cancel_timer"]),
    vol.Optional("timer_id"): str,
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_clock_action(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    action = msg["action"]
    if action in ("stop", "snooze"):
        await _mqtt_call(hass, connection, msg, "POST", "/clock/stop", {"snooze": int(action == "snooze")}, view=_clock_view)
    elif action == "cancel_timer":
        manager = hass.data.get("intent.timer")
        tid = msg.get("timer_id", "")
        if manager is not None and tid in manager.timers:
            await manager.async_cancel_timer(tid)
        await _mqtt_call(hass, connection, msg, "GET", "/clock", view=_clock_view)
    else:
        await _mqtt_call(hass, connection, msg, "POST", "/clock/test",
                         {"kind": "alarm" if action == "test_alarm" else "timer"}, view=_clock_view)


# --- Bewegungsmelder (Kamera) ----------------------------------------------------------------------------

def _motion_view(body: dict) -> dict:
    return body.get("motion", body) if isinstance(body, dict) else {}


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/motion/set",
    vol.Optional("enabled"): bool,
    vol.Optional("sensitivity"): vol.All(int, vol.Range(min=1, max=5)),
    vol.Optional("wake"): bool,
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_motion_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    params = {}
    if "enabled" in msg:
        params["on"] = int(msg["enabled"])
    if "sensitivity" in msg:
        params["sens"] = msg["sensitivity"]
    if "wake" in msg:
        params["wake"] = int(msg["wake"])
    await _mqtt_call(hass, connection, msg, "POST", "/motion", params, view=_motion_view)


@websocket_api.websocket_command({vol.Required("type"): "hapocket/motion/get"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_motion_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "GET", "/status", view=_motion_view)


# --- Bluetooth-Sensoren über das Handy (Reiter „Zigbee & Bluetooth“) ------------------------------------------

def _ble_view(body: dict) -> dict:
    return body.get("ble", body if "available" in body else {}) if isinstance(body, dict) else {}


@websocket_api.websocket_command({vol.Required("type"): "hapocket/ble/get"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_ble_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "GET", "/status", view=_ble_view)


@websocket_api.websocket_command({vol.Required("type"): "hapocket/ble/set", vol.Required("on"): bool})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_ble_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "POST", "/ble", {"on": int(msg["on"])}, view=_ble_view)


@websocket_api.websocket_command({vol.Required("type"): "hapocket/mqtt/set", vol.Required("lan"): bool})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_mqtt_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "POST", "/mqtt/lan", {"on": int(msg["lan"])})


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/mqtt/user",
    vol.Required("name"): vol.All(str, vol.Length(min=1, max=64)),
    vol.Optional("password"): vol.All(str, vol.Length(min=8, max=128)),
    vol.Optional("delete", default=False): bool,
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_mqtt_user(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    if msg["delete"]:
        params = {"name": msg["name"], "delete": 1}
    elif "password" in msg:
        params = {"name": msg["name"], "password": msg["password"]}
    else:
        connection.send_error(msg["id"], "invalid_format", tr(hass, "Passwort fehlt", "Password is missing"))
        return
    await _mqtt_call(hass, connection, msg, "POST", "/mqtt/user", params)


# --- ESPHome Builder (Reiter „ESPHome“) -----------------------------------------------------------------

def _esphome_view(body: dict) -> dict:
    return body.get("esphome", body) if isinstance(body, dict) else {}


@websocket_api.websocket_command({vol.Required("type"): "hapocket/esphome/get"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_esphome_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "GET", "/status", view=_esphome_view)


@websocket_api.websocket_command({vol.Required("type"): "hapocket/esphome/set", vol.Required("on"): bool})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_esphome_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "POST", "/esphome", {"on": int(msg["on"])}, view=_esphome_view)


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/esphome/flash",
    vol.Required("name"): vol.All(str, vol.Length(min=1, max=128)),
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_esphome_flash(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "POST", "/esphome/flash", {"name": msg["name"]}, view=_esphome_view)


# --- Speicher schonen (Übersicht → „Speicher schonen“) --------------------------------------------------

CONF_COMMIT = "commit_interval"
CONF_QUIET = "quiet_logs"


@callback
def _apply_wear(entry: ConfigEntry) -> None:
    wear = entry.runtime_data.wear
    wear.set_quiet(bool(entry.options.get(CONF_QUIET, DEFAULT_QUIET)))
    wear.set_commit(int(entry.options.get(CONF_COMMIT, DEFAULT_COMMIT)))


@websocket_api.websocket_command({vol.Required("type"): "hapocket/wear/get"})
@websocket_api.require_admin
@callback
def _ws_wear_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    connection.send_result(msg["id"], entry.runtime_data.wear.info())


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/wear/set",
    vol.Optional("commit"): vol.In(COMMIT_CHOICES),
    vol.Optional("quiet"): bool,
})
@websocket_api.require_admin
@callback
def _ws_wear_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    opts = dict(entry.options)
    if "commit" in msg:
        opts[CONF_COMMIT] = msg["commit"]
    if "quiet" in msg:
        opts[CONF_QUIET] = msg["quiet"]
    hass.config_entries.async_update_entry(entry, options=opts)
    _apply_wear(entry)
    connection.send_result(msg["id"], entry.runtime_data.wear.info())


# --- Nützliche Dienste (nach der ersten Einrichtung und unter „Verbindungen“) -------------------------------

@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/services",
    vol.Optional("add"): [vol.In(list(SERVICES))],   # leere Liste = „Jetzt nicht“
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_services(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    failed: list[str] = []
    if msg.get("add"):
        failed = await async_apply(hass, entry, msg["add"])
    elif "add" in msg:
        async_asked(hass, entry)
    connection.send_result(msg["id"], {**async_services(hass, entry), "failed": failed})


@websocket_api.websocket_command({vol.Required("type"): "hapocket/wizard", vol.Required("step"): vol.All(int, vol.Range(min=-1, max=20))})
@websocket_api.require_admin
@callback
def _ws_wizard(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Assistent nach der ersten Einrichtung: Schritt merken, -1 = beendet."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    async_wizard_step(hass, entry, msg["step"])
    connection.send_result(msg["id"], {"ok": True})


# --- Home Assistant von selbst aktualisieren (Übersicht → „Updates“) ----------------------------------------

@websocket_api.websocket_command({vol.Required("type"): "hapocket/autoupdate", vol.Optional("enabled"): bool})
@websocket_api.require_admin
@callback
def _ws_autoupdate(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass)
    if entry is None or getattr(entry, "runtime_data", None) is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    if "enabled" in msg:
        hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_AUTO_UPDATE: msg["enabled"]})
    connection.send_result(msg["id"], entry.runtime_data.auto_update.info())


# --- Backup (Reiter „Backup“) -------------------------------------------------------------------------------

@websocket_api.websocket_command({vol.Required("type"): "hapocket/backup/get"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_backup_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    info = backup_info(hass)
    if info.get("available"):
        info["last_backup"] = await async_last_backup(hass)
    info["sd"] = await _sd_diag(hass)
    connection.send_result(msg["id"], info)


async def _sd_diag(hass: HomeAssistant) -> dict:
    """SD-Karte: was die App sieht (app) und ob Home Assistant darauf schreiben kann (ha)."""
    from .backup import sd_state

    entry = _entry(hass)
    data = getattr(getattr(entry, "runtime_data", None), "data", None) or {}
    ha = await hass.async_add_executor_job(sd_state)
    agent = False
    try:
        from homeassistant.components.backup import async_get_manager
        agent = f"{DOMAIN}.sdcard" in async_get_manager(hass).backup_agents
    except Exception:  # noqa: BLE001
        pass
    return {"app": data.get("sd_card"), "ha": ha, "agent": agent}


@websocket_api.websocket_command({vol.Required("type"): "hapocket/backup/list"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_backup_list(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    connection.send_result(msg["id"], {"backups": await async_backup_list(hass)})


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/backup/restore",
    vol.Required("backup_id"): str,
    vol.Required("agent_id"): str,
    vol.Optional("password"): str,
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_backup_restore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    try:
        ok = await async_restore(hass, msg["backup_id"], msg["agent_id"], msg.get("password"))
    except Exception as err:  # noqa: BLE001
        connection.send_error(msg["id"], "restore_failed", str(err))
        return
    connection.send_result(msg["id"], {"ok": ok})


@websocket_api.websocket_command({vol.Required("type"): "hapocket/backup/now"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_backup_now(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    try:
        await async_backup_now(hass, "HA-Droid Backup")
    except Exception as err:  # noqa: BLE001
        connection.send_error(msg["id"], "backup_failed", str(err))
        return
    info = backup_info(hass)
    info["last_backup"] = await async_last_backup(hass)
    connection.send_result(msg["id"], info)


# --- Fernzugriff (Tailscale, Reiter „Fernzugriff“) ---------------------------------------------------------

def _remote_view(body: dict) -> dict:
    return body.get("remote", body) if isinstance(body, dict) else {}


@websocket_api.websocket_command({vol.Required("type"): "hapocket/remote/get"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_remote_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "GET", "/status", view=_remote_view)


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/remote/set",
    vol.Optional("on"): bool,
    vol.Optional("server"): vol.All(str, vol.Length(max=200)),
    vol.Optional("hostname"): vol.All(str, vol.Length(max=63)),
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_remote_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    if "on" not in msg:  # nur Einstellungen merken (Server, Gerätename)
        params = {k: msg[k] for k in ("server", "hostname") if k in msg}
        await _mqtt_call(hass, connection, msg, "POST", "/remote/config", params, view=_remote_view)
        return
    await _mqtt_call(hass, connection, msg, "POST", "/remote", {"on": int(msg["on"])}, view=_remote_view)


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/remote/login",
    vol.Optional("key"): vol.All(str, vol.Length(max=200)),
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_remote_login(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    params = {"key": msg["key"].strip()} if msg.get("key", "").strip() else None
    await _mqtt_call(hass, connection, msg, "POST", "/remote/login", params, view=_remote_view)


@websocket_api.websocket_command({vol.Required("type"): "hapocket/remote/logout"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_remote_logout(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "POST", "/remote/logout", view=_remote_view)


@websocket_api.websocket_command({vol.Required("type"): "hapocket/battery/get"})
@websocket_api.require_admin
@callback
def _ws_battery_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass)
    if entry is None or getattr(entry, "runtime_data", None) is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    connection.send_result(msg["id"], entry.runtime_data.battery_guard.status())


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/battery/set",
    vol.Required("enabled"): bool,
    vol.Optional("entity", default=""): str,
    vol.Required("low"): vol.All(vol.Coerce(int), vol.Range(min=5, max=80)),
    vol.Required("high"): vol.All(vol.Coerce(int), vol.Range(min=20, max=100)),
})
@websocket_api.require_admin
@callback
def _ws_battery_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass)
    if entry is None or getattr(entry, "runtime_data", None) is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    entity = msg["entity"].strip()
    if msg["high"] - msg["low"] < 10:
        connection.send_error(msg["id"], "invalid_format", tr(hass, "Die obere Grenze muss mindestens 10 % über der unteren liegen.", "The upper limit must be at least 10 % above the lower one."))
        return
    if msg["enabled"] and (entity.split(".")[0] not in ALLOWED_DOMAINS or hass.states.get(entity) is None):
        connection.send_error(msg["id"], "invalid_format", tr(hass, "Bitte eine vorhandene schaltbare Steckdose wählen (Schalter).", "Please choose an existing plug that can be switched."))
        return
    hass.config_entries.async_update_entry(entry, options={
        **entry.options,
        CONF_BATTERY_GUARD: {**(entry.options.get(CONF_BATTERY_GUARD) or {}), "enabled": msg["enabled"], "entity": entity, "low": msg["low"], "high": msg["high"]},
    })
    guard = entry.runtime_data.battery_guard
    guard.async_evaluate()
    connection.send_result(msg["id"], guard.status())


def _clock_time(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value):
        raise vol.Invalid("HH:MM")
    return value


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/battery/quiet",
    vol.Optional("quiet"): vol.All([{vol.Required("start"): _clock_time, vol.Required("end"): _clock_time}], vol.Length(max=4)),
    vol.Optional("emergency"): bool,
})
@websocket_api.require_admin
@callback
def _ws_battery_quiet(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Ruhezeiten, in denen das Gerät nie lädt."""
    entry = _entry(hass)
    if entry is None or getattr(entry, "runtime_data", None) is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    change = {k: msg[k] for k in ("quiet", "emergency") if k in msg}
    if any(q["start"] == q["end"] for q in change.get("quiet", [])):
        connection.send_error(msg["id"], "invalid_format", tr(hass, "Anfang und Ende müssen verschieden sein.", "Start and end must be different."))
        return
    hass.config_entries.async_update_entry(entry, options={
        **entry.options, CONF_BATTERY_GUARD: {**(entry.options.get(CONF_BATTERY_GUARD) or {}), **change}})
    guard = entry.runtime_data.battery_guard
    guard.async_evaluate()
    connection.send_result(msg["id"], guard.status())


def _heat_view(body: dict) -> dict:
    return body.get("heat", body if "state" in body else {}) if isinstance(body, dict) else {}


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/heat",
    vol.Optional("on"): bool,
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_heat(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Hitzeschutz lesen oder ein-/ausschalten."""
    if "on" in msg:
        await _mqtt_call(hass, connection, msg, "POST", "/heat", {"on": int(msg["on"])}, view=_heat_view)
    else:
        await _mqtt_call(hass, connection, msg, "GET", "/status", view=_heat_view)


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/heat_alarm",
    vol.Optional("entities"): [str],
    vol.Optional("action"): vol.In(["test", "stop"]),
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_heat_alarm(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Hitzealarm: Geräte lesen oder wählen, Probealarm auslösen, Alarm stoppen."""
    entry = _entry(hass)
    if entry is None or getattr(entry, "runtime_data", None) is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    coordinator: PocketCoordinator = entry.runtime_data
    if "entities" in msg:
        chosen = [e for e in dict.fromkeys(msg["entities"]) if e.split(".")[0] in ALARM_DOMAINS][:50]
        hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_HEAT_ALARM: {"entities": chosen}})
    if action := msg.get("action"):
        try:
            await coordinator.async_call("POST", "/heat", {action: 1})
        except Exception as err:  # noqa: BLE001
            connection.send_error(msg["id"], "app_unreachable", tr(hass, f"HA-Droid-App nicht erreichbar: {err}", f"HA-Droid app not reachable: {err}"))
            return
        await coordinator.async_refresh()
    connection.send_result(msg["id"], {
        "entities": alarm_entities(entry),
        "phones": len(phones(hass)) or len(phone_entities(hass)),
        "ringing": bool(((coordinator.data or {}).get("heat") or {}).get("alarm")),
    })


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/standby/size",
    vol.Optional("size"): vol.All(vol.Coerce(int), vol.Range(min=50, max=200)),
    vol.Optional("brightness"): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
    vol.Optional("font"): vol.Match(r"^[A-Za-z0-9._-]{1,40}$"),
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_standby_size(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Größe der Uhr (% der automatischen Größe), Helligkeit (%) und Schriftart im Standby lesen oder setzen."""
    def view(body: dict) -> dict:
        body = body if isinstance(body, dict) else {}
        return {"size": body.get("standby_size"), "brightness": body.get("standby_brightness"),
                "font": body.get("standby_font"), "fonts": body.get("standby_fonts")}

    if params := {k: msg[k] for k in ("size", "brightness", "font") if k in msg}:
        await _mqtt_call(hass, connection, msg, "POST", "/standby/config", params, view=view)
    else:
        await _mqtt_call(hass, connection, msg, "GET", "/status", view=view)


@websocket_api.websocket_command({vol.Required("type"): "hapocket/screen/auto_brightness"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_auto_brightness(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Helligkeit im Betrieb vergessen: Es gilt wieder die des Geräts."""
    await _mqtt_call(hass, connection, msg, "POST", "/screen", {"brightness": 0}, view=lambda body: {})
    if (entry := _entry(hass)) is not None and getattr(entry, "runtime_data", None) is not None:
        await entry.runtime_data.async_refresh()


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/app/open",
    vol.Required("what"): vol.In(["log", "zigbee", "esphome", "flash", "background", "help", "diagnose"]),
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_app_open(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Öffnet am Gerät einen Teil der App. opened = False: Die App ist dort gerade nicht zu sehen."""
    await _mqtt_call(hass, connection, msg, "POST", "/app/open", {"what": msg["what"]},
                     view=lambda body: {"opened": bool(body.get("opened"))})


@websocket_api.websocket_command({vol.Required("type"): "hapocket/ha/stop"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_ha_stop(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Stoppt Home Assistant ganz; einschalten geht danach nur noch in der App am Gerät."""
    await _mqtt_call(hass, connection, msg, "POST", "/ha/stop", view=lambda body: {})


@websocket_api.websocket_command({vol.Required("type"): "hapocket/wakeword/get"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_wake_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _mqtt_call(hass, connection, msg, "GET", "/status", view=_wake_view)


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/wakeword/set",
    vol.Optional("enabled"): bool,
    vol.Optional("model"): vol.All(str, vol.Match(r"^[a-z0-9_]{1,40}$")),
    vol.Optional("cutoff"): vol.All(vol.Coerce(float), vol.Range(min=0, max=0.99)),
    vol.Optional("beep"): bool,
    vol.Optional("wake"): bool,
    vol.Optional("anim"): vol.In(["none", "eclipse", "custom"]),
    vol.Optional("voice"): bool,
    vol.Optional("volume"): vol.All(int, vol.Range(min=-1, max=100)),
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_wake_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    params: dict = {}
    if "enabled" in msg:
        params["on"] = int(msg["enabled"])
    if "model" in msg:
        params["model"] = msg["model"]
    if "cutoff" in msg:
        params["cutoff"] = msg["cutoff"]
    if "beep" in msg:
        params["beep"] = int(msg["beep"])
    if "wake" in msg:
        params["wake"] = int(msg["wake"])
    if "anim" in msg:
        params["anim"] = msg["anim"]
    if "voice" in msg:
        params["voice"] = int(msg["voice"])
    if "volume" in msg:
        params["volume"] = msg["volume"]
    await _mqtt_call(hass, connection, msg, "POST", "/wakeword", params, view=_wake_view)


# Weitere Weckwörter: offene Sammlungen und selbst hinzugefügte GitHub-Repos (wakewords.py)

@websocket_api.websocket_command({vol.Required("type"): "hapocket/wakeword/catalog"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_wake_catalog(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    catalog = await hass.async_add_executor_job(load_catalog)
    entry = _entry(hass)
    connection.send_result(msg["id"], {"sources": catalog["sources"],
                                       "repos": list(entry.options.get("wake_repos", [])) if entry else []})


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/wakeword/repo",
    vol.Required("repo"): vol.All(str, vol.Length(max=200)),
    vol.Optional("remove", default=False): bool,
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_wake_repo(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Ein GitHub-Repo als Quelle: auflisten und merken, oder wieder vergessen."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_found", tr(hass, "HA-Droid ist nicht eingerichtet", "HA-Droid is not set up"))
        return
    repos = list(entry.options.get("wake_repos", []))
    if msg["remove"]:
        source, new = None, [r for r in repos if r != msg["repo"]]
    else:
        try:
            source = await async_repo_words(hass, msg["repo"])
        except WakeWordError as err:
            connection.send_error(msg["id"], "failed", str(err))
            return
        new = repos if source["id"] in repos else [*repos, source["id"]]
    if new != repos:
        hass.config_entries.async_update_entry(entry, options={**entry.options, "wake_repos": new})
    connection.send_result(msg["id"], {"source": source, "repos": new})


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/wakeword/add",
    vol.Required("source"): vol.All(str, vol.Length(max=200)),
    vol.Required("path"): vol.All(str, vol.Length(max=300)),
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_wake_add(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    try:
        catalog = await hass.async_add_executor_job(load_catalog)
        source = next((s for s in catalog["sources"] if s["id"] == msg["source"]), None) or await async_repo_words(hass, msg["source"])
        wid, label, model, meta = await async_fetch(hass, source, msg["path"])
    except WakeWordError as err:
        connection.send_error(msg["id"], "failed", str(err))
        return
    await hass.async_add_executor_job(_wakeword_save, hass, wid, model, meta)
    connection.send_result(msg["id"], {"id": wid, "name": label})


@websocket_api.websocket_command({vol.Required("type"): "hapocket/wakeword/test"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_wake_test(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Zeigt die Animation am Gerät, ohne Ton (zum Ausprobieren)."""
    await _mqtt_call(hass, connection, msg, "POST", "/wakeword/test", view=lambda body: {"visible": bool(body.get("visible"))})


@websocket_api.websocket_command({vol.Required("type"): "hapocket/voice/listen"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_voice_listen(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Zuhören ohne Weckwort (Knopf „Jetzt zuhören“)."""
    if (entry := _entry(hass)) and getattr(entry, "runtime_data", None):
        entry.runtime_data.voice_last = {}
    await _mqtt_call(hass, connection, msg, "POST", "/voice/listen", view=lambda body: {"ok": True})


@websocket_api.websocket_command({vol.Required("type"): "hapocket/voice/last"})
@websocket_api.require_admin
@callback
def _ws_voice_last(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Was bei der letzten Frage verstanden und geantwortet wurde (nur im Arbeitsspeicher)."""
    entry = _entry(hass)
    connection.send_result(msg["id"], getattr(getattr(entry, "runtime_data", None), "voice_last", {}))


@websocket_api.websocket_command({vol.Required("type"): "hapocket/ai/list"})
@websocket_api.require_admin
@callback
def _ws_ai_list(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    connection.send_result(msg["id"], {"providers": ai_setup.async_list(hass)})


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/ai/models",
    vol.Required("provider"): vol.In(list(ai_setup.PROVIDERS)),
    vol.Optional("api_key", default=""): vol.All(str, vol.Length(max=400)),
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_ai_models(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    try:
        connection.send_result(msg["id"], await ai_setup.async_models(hass, msg["provider"], msg["api_key"]))
    except ai_setup.AiError as err:
        connection.send_error(msg["id"], "ai_error", err.text(hass))


@websocket_api.websocket_command({
    vol.Required("type"): "hapocket/ai/setup",
    vol.Required("provider"): vol.In(list(ai_setup.PROVIDERS)),
    vol.Optional("api_key", default=""): vol.All(str, vol.Length(max=400)),
    vol.Required("model"): vol.All(str, vol.Length(min=1, max=200)),
})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_ai_setup(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    try:
        connection.send_result(msg["id"], await ai_setup.async_setup(hass, msg["provider"], msg["api_key"], msg["model"]))
    except ai_setup.AiError as err:
        connection.send_error(msg["id"], "ai_error", err.text(hass))
    except Exception as err:  # noqa: BLE001
        _LOGGER.exception("KI-Assistent: Einrichtung fehlgeschlagen")
        connection.send_error(msg["id"], "ai_error", tr(hass, f"Das hat nicht geklappt: {err}", f"That did not work: {err}"))


@websocket_api.websocket_command({vol.Required("type"): "hapocket/animation/get"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_animation_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    connection.send_result(msg["id"], {"custom": await hass.async_add_executor_job(_animation_info, hass)})


async def _async_register_panel(hass: HomeAssistant) -> None:
    """Seite „HA-Droid“ in der Seitenleiste (nur für Administratoren)."""
    if not hass.data.get(f"{DOMAIN}_static"):
        hass.data[f"{DOMAIN}_static"] = True
        await hass.http.async_register_static_paths(
            [StaticPathConfig(f"/{DOMAIN}_static", str(Path(__file__).parent / "frontend"), False)]
        )
        websocket_api.async_register_command(hass, _ws_standby_get)
        websocket_api.async_register_command(hass, _ws_standby_set)
        websocket_api.async_register_command(hass, _ws_mqtt_get)
        websocket_api.async_register_command(hass, _ws_mqtt_set)
        websocket_api.async_register_command(hass, _ws_mqtt_user)
        websocket_api.async_register_command(hass, _ws_esphome_get)
        websocket_api.async_register_command(hass, _ws_esphome_set)
        websocket_api.async_register_command(hass, _ws_esphome_flash)
        websocket_api.async_register_command(hass, _ws_backup_get)
        websocket_api.async_register_command(hass, _ws_wear_get)
        websocket_api.async_register_command(hass, _ws_wear_set)
        websocket_api.async_register_command(hass, _ws_backup_now)
        websocket_api.async_register_command(hass, _ws_autoupdate)
        websocket_api.async_register_command(hass, _ws_services)
        websocket_api.async_register_command(hass, _ws_wizard)
        websocket_api.async_register_command(hass, _ws_voice_last)
        websocket_api.async_register_command(hass, _ws_backup_list)
        websocket_api.async_register_command(hass, _ws_backup_restore)
        websocket_api.async_register_command(hass, _ws_remote_get)
        websocket_api.async_register_command(hass, _ws_remote_set)
        websocket_api.async_register_command(hass, _ws_remote_login)
        websocket_api.async_register_command(hass, _ws_remote_logout)
        websocket_api.async_register_command(hass, _ws_battery_get)
        websocket_api.async_register_command(hass, _ws_battery_set)
        websocket_api.async_register_command(hass, _ws_battery_quiet)
        websocket_api.async_register_command(hass, _ws_heat)
        websocket_api.async_register_command(hass, _ws_auto_brightness)
        websocket_api.async_register_command(hass, _ws_app_open)
        websocket_api.async_register_command(hass, _ws_ha_stop)
        websocket_api.async_register_command(hass, _ws_standby_size)
        websocket_api.async_register_command(hass, _ws_heat_alarm)
        websocket_api.async_register_command(hass, _ws_wake_get)
        websocket_api.async_register_command(hass, _ws_wake_set)
        websocket_api.async_register_command(hass, _ws_wake_test)
        websocket_api.async_register_command(hass, _ws_voice_listen)
        websocket_api.async_register_command(hass, _ws_animation_get)
        websocket_api.async_register_command(hass, _ws_ai_list)
        websocket_api.async_register_command(hass, _ws_ai_models)
        websocket_api.async_register_command(hass, _ws_ai_setup)
        websocket_api.async_register_command(hass, _ws_local_voice_get)
        websocket_api.async_register_command(hass, _ws_local_voice_set)
        websocket_api.async_register_command(hass, _ws_clock_get)
        websocket_api.async_register_command(hass, _ws_clock_set)
        websocket_api.async_register_command(hass, _ws_clock_tones)
        websocket_api.async_register_command(hass, _ws_clock_action)
        websocket_api.async_register_command(hass, _ws_wake_catalog)
        websocket_api.async_register_command(hass, _ws_wake_repo)
        websocket_api.async_register_command(hass, _ws_wake_add)
        websocket_api.async_register_command(hass, _ws_ble_get)
        websocket_api.async_register_command(hass, _ws_ble_set)
        websocket_api.async_register_command(hass, _ws_motion_get)
        websocket_api.async_register_command(hass, _ws_motion_set)
        hass.http.register_view(AnimationView())
        hass.http.register_view(WakeWordView())
    if DOMAIN not in hass.data.get(frontend.DATA_PANELS, {}):
        title = panel_title(hass.config.language)
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=DOMAIN,
            webcomponent_name="hapocket-panel",
            sidebar_title=title,
            sidebar_icon="mdi:android",
            module_url=f"/{DOMAIN}_static/panel.js?v={PANEL_VERSION}",
            require_admin=True,
            config={"title": title},
            config_panel_domain=DOMAIN,   # „Konfigurieren“ bei der Integration öffnet dieselbe Seite
        )
        frontend.add_extra_js_url(hass, f"/{DOMAIN}_static/sidebar.js?v={PANEL_VERSION}")


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = PocketCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    if entry.title == "HA-Pocket":   # Name bis 0.1.118
        hass.config_entries.async_update_entry(entry, title="HA-Droid")
    await coordinator.local_voice.async_start()
    registry = er.async_get(hass)
    if old := registry.async_get_entity_id("light", DOMAIN, f"{DOMAIN}_screen"):   # bis 0.1.122 war der Bildschirm eine Lampe
        registry.async_remove(old)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _hide_entities(hass, entry)
    try:
        await _async_register_panel(hass)
    except Exception as err:  # noqa: BLE001 – die Seite ist ein Extra, der Rest soll trotzdem laufen
        _LOGGER.warning("Seite in der Seitenleiste konnte nicht angelegt werden: %s", err)
    coordinator.async_watch_standby_info()
    entry.async_on_unload(coordinator.async_add_listener(coordinator.battery_guard.async_evaluate))
    # Jede Minute: Ruhezeiten beginnen und enden pünktlich, auch wenn die App nicht antwortet (dann meldet sich der Abruf nur einmal)
    entry.async_on_unload(async_track_time_change(hass, coordinator.battery_guard.async_tick, second=5))
    coordinator.battery_guard.async_evaluate()
    entry.async_on_unload(coordinator.async_add_listener(coordinator.heat.async_evaluate))
    coordinator.heat.async_evaluate()
    entry.async_on_unload(coordinator.heat.alarm.async_stop)
    entry.async_on_unload(hass.bus.async_listen("mobile_app_notification_action", coordinator.heat.async_phone_action))
    entry.async_on_unload(coordinator.async_add_listener(coordinator.health.async_evaluate))
    coordinator.health.async_evaluate()
    entry.async_on_unload(coordinator.async_add_listener(coordinator.bluetooth.async_evaluate))
    entry.async_on_unload(coordinator.bluetooth.async_stop)
    coordinator.bluetooth.async_evaluate()
    await coordinator.auto_update.async_start()
    coordinator.talk.async_update(entry)
    entry.async_on_unload(hass.bus.async_listen("core_config_updated", callback(lambda _event: coordinator.talk.async_update(entry))))   # andere Sprache
    entry.async_on_unload(coordinator.async_add_listener(lambda: coordinator.talk.async_update(entry)))   # eine KI kann dazukommen
    entry.async_on_unload(coordinator.talk.async_stop)
    _apply_wear(entry)
    entry.async_on_unload(coordinator.wear.stop)
    entry.async_on_unload(coordinator.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    # Speicherort „SD-Karte“ für Backups (backup.py) an- bzw. abmelden
    from .backup import async_notify_backup_listeners
    async_notify_backup_listeners(hass)
    entry.async_on_unload(lambda: async_notify_backup_listeners(hass))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    # Kein Neuladen: nur neu hinhören und die Zeilen frisch übertragen
    entry.runtime_data.async_watch_standby_info()
    entry.runtime_data.battery_guard.async_evaluate()
    entry.runtime_data.talk.async_update(entry)
    _apply_wear(entry)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    frontend.async_remove_panel(hass, DOMAIN, warn_if_unknown=False)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
