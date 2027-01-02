# For developers

[Back to the overview](../README.md)

## How it works

1. The app ships **proot**, a small tool that runs a normal Linux inside an app folder, without root.
2. On the first start it downloads the **official Home Assistant image** (the Docker one, arm64, about 660 MB) from ghcr.io and
   unpacks it into `files/rootfs`.
3. `HaService` runs `python3 -m homeassistant --config /config` as a foreground service. The app shows `http://127.0.0.1:8123`.
4. For Zigbee it installs **Zigbee2MQTT** and **Mosquitto** in the same Linux. A bridge (`tcp://127.0.0.1:6638`) connects
   Zigbee2MQTT to the ESP32-C6 over encrypted Bluetooth. The protocol is described at the top of `firmware/main/ble_link.cpp`.
5. ESPHome Builder needs glibc, so it runs in a second Linux (`files/esphome-rootfs`, Debian).

## Where things are

| File | Task |
| --- | --- |
| `ImageInstaller.kt`, `SystemSwap.kt` | download and unpack the image; swap in a new version and roll back if it does not start |
| `Slim.kt` | removes source maps and duplicate `.br` files from the image, nothing that has a function |
| `Proot.kt` | start command for the Linux, replacement files for blocked `/proc` entries |
| `HaService.kt` | the service: set up, start, watch, update |
| `MainActivity.kt` | start screen, “Advanced” menu, web view, full screen, standby |
| `Zigbee.kt`, `EspBridge.kt`, `BleLink.kt`, `EspFlasher.kt` | Zigbee2MQTT and Mosquitto, bridge, Bluetooth link, flasher |
| `WakeWord.kt`, `OpenWakeWord.kt`, `Voice.kt`, `PhoneTts.kt` | wake word, microphone and answers, the phone's own voice |
| `Heat.kt`, `Clock.kt`, `Motion.kt`, `BleScan.kt`, `Remote.kt` | heat protection, alarms, camera motion, Bluetooth sensors, Tailscale |
| `LocalApi.kt` | local interface (127.0.0.1:8765, token in `/config/.hapocket_token`) for the integration |
| `assets/hapocket/` | the Home Assistant integration, copied to `/config/custom_components` on every start |
| `assets/hapocket/frontend/panel.js` | the “Android settings” page |
| `localvoice/`, `firmware/` | helper program for local speech; firmware for the ESP32-C6 (ESP-IDF) |

## Names

- The app is `app.ha.droid` since 0.1.127. Never change it again: Android treats another name as another app, and people lose their data.
- Up to 0.1.125 it was `de.drsilv.hapocket`, in 0.1.126 `app.hadroid`. `OldApp.kt` waits while one of them is still running, because both use the same ports.
  Those versions look for `version.json` or `update.json` in the release. The file is now `latest.json`, so they do not offer an update they cannot install.
- The integration domain `hapocket` and some file names stay. Home Assistant treats another domain as another integration, so people
  would lose entities and automations, also when they restore a backup.

## Languages

- App: `tr(de, en)` in `I18n.kt`. German and English are in the code. Other languages are looked up by the English text in
  `app/src/main/resources/lang/<language>.json`, `{0}` stands for inserted values. Missing texts stay English, log lines on purpose.
- Integration: the same in `lang.py` with `texts/<language>.json`, plus Home Assistant's own `translations/<language>.json`.
- Page: `TEXT` in `panel.js` for German and English, `frontend/lang/<language>.json` for the others.
- Welcome screens: `assets/onboarding/lang.js`.
- `python3 scripts/check-i18n.py` lists missing and outdated texts.

## Building

- **GitHub Actions** builds firmware and app on every push that touches code and replaces the pre-release “aktuell”, where the app looks for updates. A version with two parts (1.0, 1.1) also gets its own permanent release `v1.0`, which is never replaced.
- The version name is in `version.txt`; raise it with every build that users get (1.0.1, 1.0.2 …). The internal number is build number + 100, and updates go by that. Add a section `## <version>` at the top of `docs/CHANGELOG.md` before pushing. The release shows them all.
- **Locally:** `./scripts/fetch-proot.sh`, `fetch-wakeword.sh`, `fetch-localvoice.sh`, then `gradle assembleDebug` (Gradle 8.14,
  JDK 17+, Android SDK 35). Without the signing key from the GitHub secrets the result cannot be installed over an official version.

## Things that break easily

- **`targetSdk 28` is on purpose.** From 29 on, Android forbids running programs from the app's storage.
- **Never remove `jniLibs.keepDebugSymbols += "**/*.so"`.** Otherwise the build strips proot and its loader, and everything in the
  Linux crashes with code 139.
- **Never break boards that are already flashed.** Firmware commands and packets may only be added, never changed. The app must
  recognise old firmware and work without the new function. Never burn eFuses.
- The fixed values in `firmware/test/crypto_test.cpp` and `LinkCryptoTest` must stay the same.
- Calls from the integration to the app only through `link.py`. Home Assistant's shared session fails without a network.
- Never run proot or apk inside `rootfs-new`. Delete Linux folders only with `SystemSwap.deleteTree`, because
  `deleteRecursively` follows links.
- New update entities derive from `PocketUpdate`, otherwise Home Assistant ignores the progress.
- `tests/ha_smoke.py` starts a real Home Assistant with the integration and a simulated app. GitHub runs it every week with the newest
  stable and beta version (`.github/workflows/ha-latest.yml`) and sends an e-mail if something breaks. It does not build a release.
- The automatic update (`autoupdate.py`) only calls `/update?safe=1`, so the app skips it when the previous version cannot be kept.
- A service started in the background (`BOOT_COMPLETED`, `MY_PACKAGE_REPLACED`) gets only silence from the microphone on Android 11+.
  `HaService.touch()` starts it again while the app is visible. Do not remove it.
- The integration type stays `hardware`, like the boxes made by Home Assistant. With `service` or `device` it shows up as a found
  device during the first setup.
- The screen must never be registered as a light again: “turn off all lights” would switch the phone off.
- Android closes listening sockets when Wi-Fi drops. `Zigbee.kt` checks the MQTT port every 2 minutes for this reason.
- Kernels older than 4.8 need `PROOT_NO_SECCOMP=1` (set by `Proot.hostEnv()`).
- After a new Zigbee network is formed, the first start of Zigbee2MQTT fails. That is normal. Changing the Zigbee channel or the
  ESP32-C6 means pairing all devices again. If Zigbee is slow, check first whether Wi-Fi uses the same channel.
- The Java TensorFlow Lite `Interpreter` allocates in its constructor, so `OpenWakeWord` sets the input size in the model first.
- Heat alarm: Home Assistant pauses 150 s after the alarm. Keep that longer than one 30 s poll plus `RUN_S` in `heat_alarm.py`,
  otherwise sirens stay on.
- Check the page at 360 and 320 px width and with 1.3× text. Raise `PANEL_VERSION` and the version in `manifest.json` when it changes.

## Diagnosis with adb

```
adb logcat -s HADroid                                               # live log
adb shell run-as app.ha.droid cat files/logs/hapocket.log     # the app's log
adb shell run-as app.ha.droid files/bin/ha-shell              # shell in the Linux
```

Xiaomi blocks `adb install` unless “Install via USB” is on, and needs “Autostart” plus “No restrictions” for the battery.
