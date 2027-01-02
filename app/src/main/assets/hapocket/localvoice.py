"""Lokale Sprache ohne Internet: Hören (TinyASR, FastConformer) und Sprechen (Piper-Stimme, Stimme des Handys).

Es gilt immer die Sprache, auf die Home Assistant eingestellt ist. Was es für sie gibt, steht in
localvoice_models.json. Geladen wird erst, wenn jemand etwas auf der Seite „HA-Droid“ → „Sprache“
einschaltet; wechselt die Sprache, kommen die passenden Dateien nach. Gibt es für die Sprache nichts
zum Hören oder nichts zum Sprechen, sagt das die Seite und ein Reparatur-Hinweis.

Die Dateien liegen in /localvoice (eigener Ordner der App), nicht in /config – sonst wären sie in jedem Backup.
Die Programme sind für glibc gebaut, das HA-Linux ist Alpine (musl): darum starten sie über den
mitgelieferten Lader (base/lib).
"""

from __future__ import annotations

import asyncio
import gzip
import hashlib
import json
import logging
from pathlib import Path
import platform
import shutil
import tarfile
import tempfile
from typing import Any
import urllib.request
import uuid

from homeassistant.components.assist_pipeline import async_get_pipelines, async_update_pipeline
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.const import EVENT_CORE_CONFIG_UPDATE
from homeassistant.helpers import entity_registry as er, issue_registry as ir

from .const import DOMAIN
from .lang import tr

_LOGGER = logging.getLogger(__name__)

ROOT = Path("/localvoice")
CONF_LOCAL_VOICE = "local_voice"
STT_PARTS = ("tinyasr", "fastconformer")
TTS_PARTS = ("piper", "phone")
PARTS = (*STT_PARTS, "piper", "phone")
ISSUE = "local_voice_language"
# Home Assistant nennt nur die Sprache, die Stimmen nennen auch das Land
REGION = {"en": "US", "es": "ES", "es-419": "MX", "pt": "PT", "de": "DE", "fr": "FR", "nl": "NL", "nb": "NO", "nn": "NO"}
TIMEOUT = 60


class LocalVoiceError(Exception):
    """Etwas Lokales ging schief; der Text ist für Menschen."""


def _base(lang: str) -> str:
    return lang.replace("_", "-").split("-")[0].lower()


class Catalog:
    """Was es für welche Sprache gibt (localvoice_models.json)."""

    def __init__(self, data: dict) -> None:
        self.data = data

    @classmethod
    def load(cls) -> Catalog:
        return cls(json.loads((Path(__file__).parent / "localvoice_models.json").read_text(encoding="utf-8")))

    def tinyasr(self, lang: str) -> tuple[str, str] | None:
        """(Paket, Sprachkennung im Modell)."""
        langs = self.data["tinyasr"]["languages"]
        found = langs.get(lang) or langs.get(_base(lang))
        return tuple(found) if found else None

    def fastconformer(self, lang: str) -> str | None:
        return next((n for n, m in self.data["fastconformer"]["models"].items() if _base(lang) in m["languages"]), None)

    def voices(self, lang: str) -> tuple[str, dict[str, str]] | None:
        """(Sprachraum, {Stimme: Prüfsumme}) – erst die genaue Region, dann dieselbe Sprache anderswo."""
        voices = self.data["piper"]["voices"]
        code = "no" if _base(lang) in ("nb", "nn") else _base(lang)
        region = lang.split("-")[1].upper() if "-" in lang and len(lang.split("-")[1]) == 2 else None
        region = region or REGION.get(lang) or REGION.get(_base(lang))
        locale = f"{code}_{region}"
        if locale not in voices:
            locale = next((loc for loc in voices if loc.startswith(f"{code}_")), "")
        return (locale, voices[locale]) if locale else None


def _download(url: str, sha256: str, target: Path, progress) -> None:
    digest = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=60) as resp, target.open("wb") as out:  # noqa: S310 – feste https-Adressen
        total = int(resp.headers.get("Content-Length") or 0)
        while chunk := resp.read(262144):
            out.write(chunk)
            digest.update(chunk)
            if total:
                progress(out.tell() * 100 // total)
    if digest.hexdigest() != sha256:
        raise LocalVoiceError(f"Prüfsumme passt nicht / checksum mismatch: {url.rsplit('/', 1)[-1]}")


def _unpack(archive: Path, target: Path, wanted) -> None:
    """Nur die gebrauchten Dateien auspacken, ohne den obersten Ordner."""
    with tarfile.open(archive) as tar:
        for member in tar:
            name = member.name.removeprefix("./").split("/", 1)[-1]
            if member.isfile() and wanted(name):
                member.name = name
                tar.extract(member, target, filter="data")


class LocalVoice:
    """Was eingeschaltet ist, was geladen ist, und das Ausführen selbst."""

    def __init__(self, hass: HomeAssistant, coordinator) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self.entry = coordinator.entry
        self.catalog: Catalog | None = None
        self.busy: str | None = None
        self.percent: int | None = None
        self.error: str | None = None
        self.phone_ok = False
        self._usable = False
        self._ready: set[str] = set()
        self._task: asyncio.Task | None = None
        self._again = False
        self._picked: dict[str, str] = {}   # gerade eingeschaltet: soll der Assistent nehmen
        self._lock = asyncio.Lock()  # ein Modell zur Zeit, sonst wird der Arbeitsspeicher knapp

    # ------------------------------------------------------------ Zustand

    @property
    def language(self) -> str:
        return self.hass.config.language or "en"

    @property
    def languages(self) -> list[str]:
        """Unter welchen Namen die eingestellte Sprache gefunden werden soll („pt“ und „pt-PT“)."""
        lang, names = self.language, [self.language]
        if "-" not in lang and (region := self.hass.config.country or REGION.get(lang)):
            names.append(f"{lang}-{region}")
        return names

    @property
    def options(self) -> dict[str, Any]:
        return dict(self.entry.options.get(CONF_LOCAL_VOICE) or {})

    @property
    def usable(self) -> bool:
        """Läuft auf diesem Gerät überhaupt etwas davon?"""
        return platform.machine().lower() in ("aarch64", "arm64") and (ROOT / "base/lib/ld-linux-aarch64.so.1").exists()

    def enabled(self, part: str) -> bool:
        return bool(self.options.get(part))

    def ready(self, part: str) -> bool:
        return self.enabled(part) and (self.phone_ok if part == "phone" else part in self._ready)

    def voice(self) -> str | None:
        found = self.catalog.voices(self.language)
        if not found:
            return None
        wanted = self.options.get("voice")
        return wanted if wanted in found[1] else next(iter(found[1]))

    def offers(self) -> dict[str, bool]:
        """Was es für die eingestellte Sprache auf diesem Gerät gibt (unabhängig davon, ob es an ist)."""
        ok, lang = self._usable, self.language
        return {
            "tinyasr": ok and self.catalog.tinyasr(lang) is not None,
            "fastconformer": ok and self.catalog.fastconformer(lang) is not None,
            "piper": ok and self.catalog.voices(lang) is not None,
            "phone": self.phone_ok,
        }

    def missing(self) -> list[str]:
        offers = self.offers()
        return [
            *([] if any(offers[p] for p in STT_PARTS) else ["stt"]),
            *([] if offers["piper"] or offers["phone"] else ["tts"]),
        ]

    def _entity(self, part: str) -> str | None:
        kind = "stt" if part in STT_PARTS else "tts"
        return er.async_get(self.hass).async_get_entity_id(kind, DOMAIN, f"{DOMAIN}_{kind}_{part}")

    def part_of(self, engine: str | None) -> str | None:
        """Welcher lokale Teil ist das? None = etwas anderes."""
        return next((p for p in PARTS if engine and self._entity(p) == engine), None)

    async def _async_follow(self) -> None:
        """Assistenten, die eine ausgeschaltete lokale Spracherkennung oder Stimme nehmen, auf eine eingeschaltete stellen."""
        for kind, parts in (("stt", STT_PARTS), ("tts", TTS_PARTS)):
            picked = self._picked.pop(kind, None)
            ready = [p for p in parts if self.ready(p) and self._entity(p)]
            if not ready:
                continue
            new = picked if picked in ready else ready[0]
            for pipeline in list(async_get_pipelines(self.hass)):
                part = self.part_of(getattr(pipeline, f"{kind}_engine"))
                if part is None or part == new or (self.enabled(part) and new != picked):
                    continue
                lang = getattr(pipeline, f"{kind}_language")
                change = {f"{kind}_engine": self._entity(new), f"{kind}_language": lang if lang in self.languages else self.languages[-1]}
                if kind == "tts":
                    change["tts_voice"] = None
                await async_update_pipeline(self.hass, pipeline, **change)

    def info(self) -> dict:
        offers, data, lang = self.offers(), self.catalog.data, self.language
        sizes = {"phone": 0, "piper": 20}
        if tiny := self.catalog.tinyasr(lang):
            sizes["tinyasr"] = data["tinyasr"]["packs"][tiny[0]]["mb"]
        if fast := self.catalog.fastconformer(lang):
            sizes["fastconformer"] = data["fastconformer"]["models"][fast]["mb"]
        if not (ROOT / "sherpa").exists():
            for part in ("fastconformer", "piper"):
                if part in sizes:
                    sizes[part] += data["sherpa"]["mb"]
        voices = self.catalog.voices(lang)
        return {
            "language": lang, "missing": self.missing(), "busy": self.busy,
            "syncing": bool(self._task and not self._task.done()), "percent": self.percent, "error": self.error,
            "parts": {p: {"offered": offers[p], "on": self.enabled(p), "ready": self.ready(p), "mb": sizes.get(p, 0),
                          "entity": self._entity(p)}
                      for p in PARTS},
            "voices": list(voices[1]) if voices else [], "voice": self.voice(),
        }

    # ------------------------------------------------------------ Start, Sprache, Ein/Aus

    async def async_start(self) -> None:
        self.catalog = await self.hass.async_add_executor_job(Catalog.load)
        self._usable = await self.hass.async_add_executor_job(lambda: self.usable)

        @callback
        def _core_changed(event: Event) -> None:
            if "language" in event.data or "country" in event.data:
                self.async_refresh()

        self.entry.async_on_unload(self.hass.bus.async_listen(EVENT_CORE_CONFIG_UPDATE, _core_changed))
        self.entry.async_on_unload(self._cancel)
        self.async_refresh()

    @callback
    def _cancel(self) -> None:
        if self._task:
            self._task.cancel()

    @callback
    def async_refresh(self) -> None:
        """Nachsehen, was gebraucht wird, und es im Hintergrund holen."""
        if self._task and not self._task.done():
            self._again = True
            return
        self._task = self.entry.async_create_background_task(self.hass, self._async_sync(), "hapocket-localvoice")

    async def async_set(self, part: str | None, on: bool, voice: str | None) -> None:
        options = self.options
        if part:
            if on and not self.offers()[part]:
                raise LocalVoiceError(tr(self.hass, "Das gibt es für diese Sprache nicht.", "This is not available for this language."))
            options[part] = on
            kind = "stt" if part in STT_PARTS else "tts"
            if on:
                self._picked[kind] = part
            elif self._picked.get(kind) == part:
                del self._picked[kind]
        if voice:
            options["voice"] = voice
        self.hass.config_entries.async_update_entry(self.entry, options={**self.entry.options, CONF_LOCAL_VOICE: options})
        self.error = None
        self.async_refresh()

    async def _async_sync(self) -> None:
        while True:
            self._again = False
            await self._async_check_phone()
            self._async_issue()
            lang, offers = self.language, self.offers()
            self._ready.clear()
            for part in ("tinyasr", "fastconformer", "piper"):
                if not (self.enabled(part) and offers[part]):
                    continue
                self.busy, self.percent = part, None
                try:
                    await self.hass.async_add_executor_job(self._install, part, lang, self.voice())
                    self._ready.add(part)
                except (OSError, LocalVoiceError, tarfile.TarError, EOFError) as err:
                    _LOGGER.warning("Lokale Sprache: %s nicht geladen: %s", part, err)
                    self.error = tr(self.hass, f"Laden fehlgeschlagen: {err}", f"Download failed: {err}")
            self.busy = self.percent = None
            if not self._again:
                await self.hass.async_add_executor_job(self._tidy)
                self.coordinator.async_update_listeners()
                try:
                    await self._async_follow()
                except Exception:  # noqa: BLE001 – dann bleibt der Assistent, wie er ist
                    _LOGGER.exception("Assistent ließ sich nicht umstellen")
                return

    async def _async_check_phone(self) -> None:
        try:
            res = await self.coordinator.async_call("GET", "/tts", {"lang": self.languages[-1]}, timeout=20)
            self.phone_ok = bool(res.get("available"))
        except Exception as err:  # noqa: BLE001 – ältere App oder keine Sprachausgabe auf dem Gerät
            _LOGGER.debug("Stimme des Handys nicht nutzbar: %s", err)
            self.phone_ok = False

    @callback
    def _async_issue(self) -> None:
        missing = self.missing()
        if not missing or not any(self.enabled(p) for p in PARTS):
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE)
            return
        key = "local_voice_none" if len(missing) == 2 else f"local_voice_no_{missing[0]}"
        ir.async_create_issue(self.hass, DOMAIN, ISSUE, is_fixable=False, severity=ir.IssueSeverity.WARNING,
                              translation_key=key, translation_placeholders={"language": self.language})

    # ------------------------------------------------------------ Dateien (läuft im Hintergrund-Thread)

    def _folder(self, part: str, lang: str, voice: str | None) -> Path | None:
        if part == "tinyasr":
            found = self.catalog.tinyasr(lang)
            return ROOT / "models" / f"tinyasr-{found[0]}" if found else None
        if part == "fastconformer":
            found = self.catalog.fastconformer(lang)
            return ROOT / "models" / found if found else None
        found = self.catalog.voices(lang)
        return ROOT / "models" / f"vits-piper-{found[0]}-{voice}-int8" if found else None

    def _progress(self, percent: int) -> None:
        self.percent = percent

    def _fetch(self, folder: Path, url: str, sha256: str, unpack) -> None:
        """Laden, prüfen, auspacken – der Ordner erscheint erst, wenn alles da ist."""
        folder.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT, prefix=".load-") as tmp:
            file, stage = Path(tmp) / "file", Path(tmp) / "stage"
            stage.mkdir()
            _download(url, sha256, file, self._progress)
            unpack(file, stage)
            shutil.rmtree(folder, ignore_errors=True)
            stage.rename(folder)

    def _gunzip(self, file: Path, target: Path) -> None:
        with gzip.open(file) as src, target.open("wb") as dst:
            shutil.copyfileobj(src, dst)

    def _install(self, part: str, lang: str, voice: str | None) -> None:
        data, folder = self.catalog.data, self._folder(part, lang, voice)
        if part == "tinyasr":
            tiny = data["tinyasr"]
            pack = self.catalog.tinyasr(lang)[0]
            vad = ROOT / "models/silero-vad"
            if not vad.exists():
                self._fetch(vad, f"{tiny['base']}silero_vad.onnx.gz", tiny["vad_sha256"],
                            lambda f, d: self._gunzip(f, d / "vad.onnx"))
            if not folder.exists():
                self._fetch(folder, f"{tiny['base']}{pack}.tzf.gz", tiny["packs"][pack]["sha256"],
                            lambda f, d: self._gunzip(f, d / "model.tzf"))
            return
        sherpa = ROOT / "sherpa"
        if not sherpa.exists():
            self._fetch(sherpa, data["sherpa"]["url"], data["sherpa"]["sha256"], lambda f, d: _unpack(
                f, d, lambda n: n in ("bin/sherpa-onnx-offline", "bin/sherpa-onnx-offline-tts", "lib/libonnxruntime.so")))
        if folder.exists():
            return
        if part == "fastconformer":
            sha256, base = data["fastconformer"]["models"][folder.name]["sha256"], data["fastconformer"]["base"]
        else:
            sha256, base = self.catalog.voices(lang)[1][voice], data["piper"]["base"]
        self._fetch(folder, f"{base}{folder.name}.tar.bz2", sha256,
                    lambda f, d: _unpack(f, d, lambda n: not n.startswith("test_wavs/")))

    def _tidy(self) -> None:
        """Modelle ausgeschalteter Teile und früherer Sprachen löschen."""
        keep = {f.name for p in self._ready if (f := self._folder(p, self.language, self.voice()))}
        if "tinyasr" in self._ready:
            keep.add("silero-vad")
        if self.error:
            return  # erst aufräumen, wenn alles Gewünschte da ist
        for folder in (ROOT / "models").glob("*"):
            if folder.name not in keep:
                shutil.rmtree(folder, ignore_errors=True)
        if not {"fastconformer", "piper"} & self._ready:
            shutil.rmtree(ROOT / "sherpa", ignore_errors=True)

    # ------------------------------------------------------------ Hören und Sprechen

    async def _run(self, program: Path, *args: str, stdin: bytes | None = None) -> str:
        proc = await asyncio.create_subprocess_exec(
            str(ROOT / "base/lib/ld-linux-aarch64.so.1"), "--library-path", f"{ROOT}/base/lib:{ROOT}/sherpa/lib",
            str(program), *args, cwd=str(ROOT),
            stdin=asyncio.subprocess.PIPE if stdin is not None else asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        try:
            out, err = await asyncio.wait_for(proc.communicate(stdin), TIMEOUT)
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
        if proc.returncode:
            raise LocalVoiceError(f"{program.name}: {proc.returncode}: {err.decode(errors='replace')[-300:]}")
        return out.decode(errors="replace") + "\n" + err.decode(errors="replace") if stdin is None else out.decode(errors="replace")

    def _temp(self) -> Path:
        folder = ROOT / "tmp"
        folder.mkdir(parents=True, exist_ok=True)
        return folder / f"{uuid.uuid4().hex}.wav"

    async def async_listen(self, part: str, pcm: bytes, wav: bytes) -> str:
        """Ein Satz Ton (16 kHz, 16 Bit, mono) → Text."""
        lang, run = self.language, self.hass.async_add_executor_job
        folder = self._folder(part, lang, None)
        async with self._lock:
            if part == "tinyasr":
                return (await self._run(ROOT / "base/tinyasr-cli", str(folder / "model.tzf"),
                                        str(ROOT / "models/silero-vad/vad.onnx"), self.catalog.tinyasr(lang)[1], stdin=pcm)).strip()
            file = await run(self._temp)
            try:
                await run(file.write_bytes, wav)
                out = await self._run(ROOT / "sherpa/bin/sherpa-onnx-offline", "--num-threads=2",
                                      f"--nemo-ctc-model={folder}/model.int8.onnx", f"--tokens={folder}/tokens.txt", str(file))
            finally:
                await run(lambda: file.unlink(missing_ok=True))
        for line in out.splitlines():
            if line.startswith("{") and '"text"' in line:
                return str(json.loads(line)["text"]).strip()
        raise LocalVoiceError("sherpa-onnx: kein Ergebnis")

    async def async_speak(self, part: str, text: str) -> bytes:
        """Text → WAV."""
        run = self.hass.async_add_executor_job
        text = " ".join(text.split()).lstrip("-")[:2000]
        if part == "phone":
            res = await self.coordinator.async_call("POST", "/tts", {"lang": self.languages[-1], "text": text}, timeout=TIMEOUT)
            file = ROOT / "tmp" / Path(str(res["file"])).name
        else:
            folder, voice = self._folder("piper", self.language, self.voice()), self.voice()
            locale = self.catalog.voices(self.language)[0]
            file = await run(self._temp)
            async with self._lock:
                await self._run(ROOT / "sherpa/bin/sherpa-onnx-offline-tts", "--num-threads=2",
                                f"--vits-model={folder}/{locale}-{voice}.onnx", f"--vits-tokens={folder}/tokens.txt",
                                f"--vits-data-dir={folder}/espeak-ng-data", f"--output-filename={file}", text)
        try:
            return await run(file.read_bytes)
        finally:
            await run(lambda: file.unlink(missing_ok=True))
