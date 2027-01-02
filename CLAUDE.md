# HA-Droid – notes for working with Claude

Read `docs/DEVELOPMENT.md` first: structure, languages, building and the things that break easily. The rules there apply.

## Rules

- **Already flashed ESP32-C6 boards must keep working** with every change to app, firmware or Bluetooth protocol.
- **No private data** in the repository or in commit messages: no IP addresses, Wi-Fi names, device IDs or personal names.
- Repository, release notes and documentation are in **English**. New app texts need `tr(de, en)` plus the files in `resources/lang`.
- HA-Droid is a separate project. The credit to HA-Pocket stays in NOTICE, README and “About” (the licence asks for it).
- The page shows only what Home Assistant lacks or what is much easier here. Everything else is a link.
- Every release holds only `HA-Droid.apk` and `latest.json`. “aktuell” must stay: installed apps update from there. Raise `version.txt` before pushing app changes. Do not push while a build is running.
- The secrets for signing are called `HAPOCKET_KEYSTORE_*`; renaming them means entering them again.
- Keep `README.md` up to date with every change a user notices, including its table “How finished is it?” and the pictures.
- Use `git pull --rebase` before pushing.

## Not yet checked on a real device

Streamed spoken answers, heat protection and alarm, clock fonts, start screen and “Advanced” menu, full screen without the button bar, Tailscale
sign-in, scanning for Bluetooth sensors next to a connected ESP32-C6.
