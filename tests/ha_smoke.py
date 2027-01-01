#!/usr/bin/env python3
"""Starts the installed Home Assistant with the HA-Droid integration and a simulated app, and checks that everything loads.

Usage: pip install homeassistant aiohttp && python tests/ha_smoke.py
Runs weekly on GitHub (.github/workflows/ha-latest.yml) with the newest stable and beta version of Home Assistant.
"""
import asyncio, pathlib, shutil, sys, tempfile
import aiohttp
from aiohttp import web

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8123"
CONFIG = "frontend:\nconfig:\nrecorder:\nhistory:\nconversation:\nassist_pipeline:\nzeroconf:\nsun:\nlogger:\n  default: warning\n"
STATUS = {
    "app_version": "0.1.0", "ha_installed": "2026.12.3", "ha_latest": "2026.12.4", "update_running": False, "app_installed": "0.1.0",
    "app_latest": "0.1.0", "battery_level": 80, "battery_temperature": 28.0, "charging": True, "storage_free_gb": 20.0, "media": {"state": "idle", "title": "", "volume": 80},
    "heat": {"enabled": True, "state": "ok"}, "screen_on": True, "voice": False, "wakeword": False, "ble": {"enabled": False, "available": True},
}


async def fake_app():
    async def stream(request):
        resp = web.StreamResponse(); await resp.prepare(request)
        while True:
            await resp.write(b"\0\0\0" if "voice" in request.path else b"\0\0"); await asyncio.sleep(5)

    async def answer(request):
        return web.json_response({"available": False} if request.path == "/tts" else STATUS)

    app = web.Application()
    app.router.add_get("/voice/stream", stream); app.router.add_get("/ble/stream", stream); app.router.add_route("*", "/{p:.*}", answer)
    runner = web.AppRunner(app); await runner.setup(); await web.TCPSite(runner, "127.0.0.1", 8765).start()


async def check(session, ha):
    for _ in range(300):
        assert ha.returncode is None, "Home Assistant has quit"
        try:
            async with session.get(f"{BASE}/api/onboarding") as r:
                if r.status == 200: break
        except aiohttp.ClientError: pass
        await asyncio.sleep(2)
    else:
        raise AssertionError("Home Assistant does not answer")
    async with session.post(f"{BASE}/api/onboarding/users", json={"client_id": f"{BASE}/", "name": "t", "username": "t", "password": "smoke-test", "language": "en"}) as r:
        code = (await r.json())["auth_code"]
    async with session.post(f"{BASE}/auth/token", data={"grant_type": "authorization_code", "code": code, "client_id": f"{BASE}/"}) as r:
        token = (await r.json())["access_token"]
    head = {"Authorization": f"Bearer {token}"}
    ws = await session.ws_connect(f"{BASE}/api/websocket", max_msg_size=0)
    await ws.receive_json(); await ws.send_json({"type": "auth", "access_token": token}); await ws.receive_json()
    number = 0

    async def call(**msg):
        nonlocal number
        number += 1; mine = number
        await ws.send_json({"id": mine, **msg})
        while True:
            x = await ws.receive_json(timeout=120)
            if x.get("id") == mine and x["type"] == "result":
                assert x["success"], f"{msg['type']}: {x.get('error')}"
                return x["result"]

    while (await call(type="get_config"))["state"] != "RUNNING": await asyncio.sleep(2)
    if not await call(type="config_entries/get", domain="hapocket"):
        async with session.post(f"{BASE}/api/config/config_entries/flow", json={"handler": "hapocket"}, headers=head) as r: flow = await r.json()
        if flow.get("type") == "form":
            async with session.post(f"{BASE}/api/config/config_entries/flow/{flow['flow_id']}", json={}, headers=head) as r: await r.read()
    for _ in range(60):
        entries = await call(type="config_entries/get", domain="hapocket")
        if entries and entries[0]["state"] == "loaded": break
        await asyncio.sleep(2)
    assert entries and entries[0]["state"] == "loaded", f"integration not loaded: {entries}"
    mine = [e for e in await call(type="config/entity_registry/list") if e["platform"] == "hapocket"]
    assert len(mine) > 20, f"only {len(mine)} entities"
    panel = (await call(type="get_panels"))["hapocket"]["config"]["_panel_custom"]["module_url"]
    async with session.get(BASE + panel) as r: assert r.status == 200 and "hapocket-panel" in await r.text(), "page is missing"
    assert (await call(type="hapocket/autoupdate"))["state"] in ("tonight", "ok")
    await call(type="hapocket/backup/now")
    assert (await call(type="hapocket/backup/list"))["backups"], "no backup in the list"
    # Useful services: the local ones must work, the ones on the internet may be down for a moment
    await call(type="config/core/update", country="PT", language="pt", latitude=41.15, longitude=-8.61, time_zone="Europe/Lisbon")
    result = await call(type="hapocket/services", add=["weather", "holiday", "news", "web", "planner", "omie", "workday", "gdacs"])
    print("services that failed:", result["failed"] or "none")
    assert not {"holiday", "planner", "workday"} & set(result["failed"]), result
    async with session.post(f"{BASE}/api/config/config_entries/flow", json={"handler": "radio_browser"}, headers=head) as r: flow = await r.json()
    if flow.get("type") == "form":
        async with session.post(f"{BASE}/api/config/config_entries/flow/{flow['flow_id']}", json={}, headers=head) as r: await r.read()
    await asyncio.sleep(5)
    for question, bad, online in (("amanhã é feriado ou não", "Não encontro", False), ("qual é o próximo feriado", "Não encontro", False), ("como está o tempo", "Não consigo", True),
                                  ("vai chover amanhã", "Não consigo", True), ("Quais são as principais notícias?", "Não consigo", True),
                                  ("quanto é 15% de 80", "Não consegui", False), ("a que horas nasce o sol", "Não consegui", False), ("que alarmes tenho", "Não consigo", False),
                                  ("o que tenho hoje", "Não encontro", False), ("o que está na lista de tarefas", "Não encontro", False), ("quem foi Luís de Camões", "Preciso de", True),
                                  ("quanto são 50 dólares em euros", "Preciso de", True), ("põe a tocar a Antena 1", "Não encontro", True)):
        answer = (await call(type="conversation/process", text=question, language="pt"))["response"]
        text = answer["speech"]["plain"]["speech"]
        print(f"  {question} -> {text}")
        if answer["response_type"] == "error" or bad in text:
            assert online, f"{question}: {text}"
            print(f"::warning::{question}: {text}")
    for _ in range(50):   # the recorder may take a moment; "nicht_moeglich" = its internals have changed
        state = (await call(type="hapocket/wear/get"))["commit_state"]
        if state != "warte": break
        await asyncio.sleep(2)
    assert state == "aktiv", f"database interval: {state}"
    print("OK:", (await call(type="get_config"))["version"], f"{len(mine)} entities")


async def main():
    await fake_app()
    with tempfile.TemporaryDirectory() as tmp:
        conf = pathlib.Path(tmp)
        shutil.copytree(ROOT / "app/src/main/assets/hapocket", conf / "custom_components/hapocket")
        (conf / "configuration.yaml").write_text(CONFIG); (conf / ".hapocket_token").write_text("0" * 48 + "\n")
        log = open(conf / "out.log", "wb")
        ha = await asyncio.create_subprocess_exec(sys.executable, "-m", "homeassistant", "-c", tmp, stdout=log, stderr=log)
        try:
            async with aiohttp.ClientSession() as session: await asyncio.wait_for(check(session, ha), 1500)
            text = (conf / "out.log").read_text(errors="replace")
            bad = [line for line in text.splitlines() if "custom_components.hapocket" in line and " ERROR " in line]
            assert not bad, "errors in the log:\n" + "\n".join(bad)
            for line in text.splitlines():   # announced changes, good to know early
                if "hapocket" in line and "will stop working" in line: print("::warning::" + line)
        except BaseException:
            print((conf / "out.log").read_text(errors="replace")[-15000:]); raise
        finally:
            if ha.returncode is None: ha.terminate(); await ha.wait()

asyncio.run(main())
