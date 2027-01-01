"""Weitere Weckwörter aus offenen Sammlungen auf GitHub (Liste: wakewords.json) oder aus einem eigenen Repo.

Zwei Formate: microWakeWord (.tflite + .json) und openWakeWord (nur .tflite, so macht es auch die App Dicio).
Für openWakeWord kommen einmal zwei gemeinsame Modelle dazu. Geladen wird nur, was jemand auswählt.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .lang import tr

MAX_BYTES = 5 * 1024 * 1024
MAX_WORDS = 3000
REPO = re.compile(r"^(?:https?://github\.com/)?([\w.-]+/[\w.-]+?)(?:\.git)?/?$")


class WakeWordError(Exception):
    """Der Text ist für Menschen."""


def load_catalog() -> dict:
    return json.loads((Path(__file__).parent / "wakewords.json").read_text(encoding="utf-8"))


def word_id(label: str) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9_]", "_", label.lower())).strip("_")[:40]


def _label(path: str) -> str:
    stem = re.sub(r"[_-]v?\d+(\.\d+)*$", "", path.rsplit("/", 1)[-1].removesuffix(".tflite"))
    return " ".join(w.capitalize() for w in re.split(r"[_\s]+", stem) if w) or stem


async def _get(hass: HomeAssistant, url: str, *, missing_ok: bool = False) -> bytes | None:
    try:
        async with async_get_clientsession(hass).get(url, timeout=aiohttp.ClientTimeout(total=90)) as resp:
            if resp.status == 404 and missing_ok:
                return None
            if resp.status != 200:
                raise WakeWordError(tr(hass, f"GitHub antwortet mit {resp.status}", f"GitHub answered with {resp.status}"))
            data = await resp.content.read(MAX_BYTES + 1)
            while len(data) <= MAX_BYTES and (more := await resp.content.read(MAX_BYTES + 1 - len(data))):
                data += more
    except (aiohttp.ClientError, TimeoutError) as err:
        raise WakeWordError(tr(hass, f"Keine Verbindung zu GitHub: {err}", f"No connection to GitHub: {err}")) from err
    if len(data) > MAX_BYTES:
        raise WakeWordError(tr(hass, "Die Datei ist zu groß (höchstens 5 MB).", "The file is too large (5 MB at most)."))
    return data


async def async_repo_words(hass: HomeAssistant, text: str) -> dict:
    """Alle .tflite-Dateien eines GitHub-Repos, im Aufbau wie eine Quelle aus wakewords.json."""
    if not (match := REPO.match(text.strip())):
        raise WakeWordError(tr(hass, "Bitte so angeben: name/repo", "Please enter it as: name/repo"))
    repo = match[1]
    raw = await _get(hass, f"https://api.github.com/repos/{repo}/git/trees/HEAD?recursive=1", missing_ok=True)
    if raw is None:
        raise WakeWordError(tr(hass, f"„{repo}“ gibt es auf GitHub nicht (oder es ist privat).", f"“{repo}” does not exist on GitHub (or is private)."))
    paths = [f["path"] for f in json.loads(raw).get("tree", []) if f.get("type") == "blob" and f["path"].endswith(".tflite")]
    # gemeinsame openWakeWord-Modelle sind selbst keine Weckwörter
    paths = [p for p in paths if p.rsplit("/", 1)[-1] not in ("melspectrogram.tflite", "embedding_model.tflite", "vad.tflite", "silero_vad.tflite")]
    if not paths:
        raise WakeWordError(tr(hass, f"In „{repo}“ liegen keine Weckwörter (.tflite).", f"There are no wake words (.tflite) in “{repo}”."))
    words = sorted(([_label(p), p] for p in paths[:MAX_WORDS]), key=lambda w: w[0].lower())
    return {"id": repo, "name": repo, "url": f"https://github.com/{repo}", "license": None,
            "base": f"https://raw.githubusercontent.com/{repo}/HEAD/", "words": words}


async def async_fetch(hass: HomeAssistant, source: dict, path: str) -> tuple[str, str, bytes, dict]:
    """(Kennung, Name, Modell, Beschreibung) eines Weckworts aus einer Quelle."""
    label = next((w[0] for w in source["words"] if w[1] == path), None)
    if label is None or not (wid := word_id(label)):
        raise WakeWordError(tr(hass, "Unbekanntes Weckwort", "Unknown wake word"))
    url = source["base"] + quote(path)
    model = await _get(hass, url)
    if len(model) < 16 or model[4:8] != b"TFL3":
        raise WakeWordError(tr(hass, "Das ist keine TensorFlow-Lite-Datei.", "This is not a TensorFlow Lite file."))
    meta: dict = {}
    if source.get("kind") != "openwakeword" and (raw := await _get(hass, url.removesuffix(".tflite") + ".json", missing_ok=True)):
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = None
        if isinstance(parsed, dict) and isinstance(parsed.get("micro"), dict):
            meta = parsed
            if meta["micro"].get("feature_step_size", 10) != 10:
                raise WakeWordError(tr(hass, "Dieses Weckwort ist für ein älteres Format gebaut und geht hier nicht.", "This wake word was built for an older format and does not work here."))
    if not meta:
        await async_shared_models(hass)
    meta = {**meta, "wake_word": label, "source": source["url"]}
    return wid, label, model, meta


async def async_shared_models(hass: HomeAssistant) -> None:
    """Die beiden gemeinsamen Modelle von openWakeWord, einmal laden."""
    folder = Path(hass.config.path("hapocket", "wakeword", "openwakeword"))
    shared = (await hass.async_add_executor_job(load_catalog))["openwakeword"]

    async def _one(name: str, sha256: str) -> None:
        if await hass.async_add_executor_job((folder / name).is_file):
            return
        data = await _get(hass, shared["base"] + name)
        if hashlib.sha256(data).hexdigest() != sha256:
            raise WakeWordError(tr(hass, "Prüfsumme passt nicht", "Checksum mismatch"))

        def _write() -> None:
            folder.mkdir(parents=True, exist_ok=True)
            part = folder / f"{name}.part"
            part.write_bytes(data)
            part.rename(folder / name)

        await hass.async_add_executor_job(_write)

    await asyncio.gather(*(_one(n, s) for n, s in shared["files"].items()))
