<p align="center"><img src="docs/img/banner.svg" alt="HA-Droid: your smart home, on the phone you already have" width="100%"></p>

<p align="center">
  <a href="../../releases/download/aktuell/HA-Droid.apk"><b>⬇️ Download the app</b></a> &nbsp;·&nbsp;
  <a href="docs/GUIDE.md">Guide</a> &nbsp;·&nbsp;
  <a href="docs/CHANGELOG.md">What's new</a> &nbsp;·&nbsp;
  <a href="#questions">Questions</a>
</p>

That old phone in the drawer can run your whole smart home. HA-Droid installs the **real Home Assistant server** as an Android
app. You can talk to it, hang it on the wall, and let it look after its own battery. No root, no Raspberry Pi, no subscription.

## Up and running in three steps

1. **Install** [HA-Droid.apk](../../releases/download/aktuell/HA-Droid.apk) on a 64-bit phone or tablet with Android 8 or newer.
2. **Tap “Start”.** The app downloads the official Home Assistant and sets it up. That takes a few minutes.
3. **Follow the welcome screens.** Every other device on your Wi-Fi can then open Home Assistant too.

You need about 3 GB of free storage and 3 GB of memory. Keep the phone on a charger.

**Coming from 0.1.126 or older?** The new version installs next to the old one. [This is how you move your data.](docs/GUIDE.md#moving-from-01126-or-older)

## Ready from the start

You do not start with an empty system. After you create your user and choose your home:

- **Already set up:** the connection between Home Assistant and the phone, the weather, internet radio and a shopping list.
- **A setup wizard for the rest,** in eight short steps:

| Step | What you get |
|---|---|
| **Services** | weather and news by voice, public holidays, calendar and tasks, all free and without an account |
| **Devices** | what was found on your network, popular brands such as Xiaomi, Shelly, Tuya and TP-Link, and a search box |
| **Zigbee** | your own Zigbee radio from a cheap ESP32-C6 |
| **Voice** | local or over the internet, with a test that shows what was understood |
| **Battery, backup, wall panel, remote access** | the settings that matter for a phone that is always on |

Every step is optional. Finish whenever you like, and start the wizard again under **“Android settings” → “Overview”**.

## What it looks like

<p align="center"><img src="docs/img/app.jpg" alt="Four phone screens showing the “Android settings” page: Overview, Voice, Screen and Battery" width="100%"></p>

<p align="center"><sub>The “Android settings” page inside Home Assistant, with sample data</sub></p>

## What it does

### 🎙️ Talk to your home

Say a wake word such as “Hey Jarvis”, and the phone listens and answers. One switch decides where the work happens:

| | **Local** | **Internet** |
|---|---|---|
| **Runs on** | your phone | Gemini, OpenAI, Claude, OpenRouter or Mistral |
| **Your voice** | stays at home | goes to the provider you choose |
| **Understands** | fixed commands like “turn on the light” | free questions too |
| **Needs** | one download | an API key |

Local recognition still mishears now and then. HA-Droid corrects device names and commands that are slightly off, except for
locks, alarms and gates. Wake words come from open collections, or you upload your own.

### 🔋 Safe on the charger

A phone that is always plugged in needs some care. With a smart plug, HA-Droid only charges between two limits you set.
It also watches the battery temperature:

> **42 °C** warning → **45 °C** charging stops → **48 °C** work pauses → **50 °C** alarm on this phone, your other phones and your sirens

Stopping the charger needs the smart plug. None of this replaces a smoke detector.

### 🖼️ A panel for the wall

Your dashboard in full screen. When nobody touches it, the phone dims to a clock with the font, size and brightness you like,
plus up to three values from your home. A tap wakes it. The camera can wake it too, without saving any pictures.

### 📡 Sensors and devices

- **Wi-Fi devices:** hundreds of brands, with popular ones on top and a search box.
- **Bluetooth:** the phone itself picks up thermometers, door sensors and motion sensors that broadcast their values.
- **Zigbee:** add an ESP32-C6 board for a few euros. [See how](#add-zigbee-for-a-few-euros)
- **ESPHome:** build firmware for your own ESP32 devices right on the phone.
- **MQTT:** a built-in server, which you can open to other devices on your Wi-Fi with a user name and password.

### 🧰 And the rest

- **Everyday questions by voice**, without AI: weather, news, alarms, reminders, calendar, shopping list, sums, currencies, radio and Wikipedia
- **Alarms and timers** that ring even while Home Assistant restarts, with the tones already on your device
- **Remote access** through Tailscale, without opening ports on your router
- **Backups** to OneDrive or an SD card, and automatically before every Home Assistant update. Restore them with one tap
- **Updates** for the app, Home Assistant and Zigbee2MQTT from one place. Home Assistant can update itself at night
- **Your language:** English, Portuguese, Spanish, French, Italian, Dutch and German

## Add Zigbee for a few euros

<p align="center"><img src="docs/img/esp32-flash.svg" alt="1: plug the ESP32-C6 into the phone. 2: flash it in the app, about 12 seconds. 3: unplug it, done." width="100%"></p>

Plug an ESP32-C6 into the phone and choose **Advanced → Flash Zigbee radio**. Afterwards it only needs a USB charger, anywhere
in Bluetooth range of the phone. Zigbee2MQTT and the MQTT server are set up for you.

<p align="center"><img src="docs/img/aufbau.svg" alt="Home Assistant, Zigbee2MQTT and Mosquitto run on the phone. Encrypted Bluetooth leads to the ESP32-C6, which talks Zigbee to your devices." width="100%"></p>

The Bluetooth link is encrypted, and the board only talks to the phone that flashed it.

## How finished is it?

**1.0 is the first release**, tested on a **Redmi Note 8 Pro**. Some parts are still new, so please set up backups before you rely on it.

| | |
|---|---|
| ✅ **Tested on a Redmi Note 8 Pro** | installing, running Home Assistant, adding devices, spoken commands with local speech recognition |
| ✅ **Tested on devices by the original project** | Home Assistant on Android, Zigbee with the ESP32-C6, updates, backups, alarms, standby |
| 🟡 **Tried on a phone for the first time** | receiving Bluetooth sensors, the new start screen and settings page |
| 🧪 **Only tested on a computer so far** | the faster spoken answers, heat protection and alarm, the new clock options, restoring backups, choosing the alarm tone, updating Home Assistant at night, times without charging, everyday questions by voice, the radio, the setup wizard |

The original project tested on a Motorola moto g05 (Android 15), a Redmi Pad 2 (Android 16) and a ZTE Blade A7 (Android 8.1).

## Questions

<details>
<summary><b>Android says “App not installed”. What now?</b></summary>
<br>

Either the phone is 32-bit, which does not work, or something is blocking the installation. Play Protect does that, and so does
**Auto Blocker** on Samsung. Turn it off briefly, install the app, then turn it back on. An app like CPU-Z shows
whether your phone is 64-bit: look for “arm64-v8a”.
</details>

<details>
<summary><b>Why is it not on the Play Store?</b></summary>
<br>

HA-Droid runs a small Linux system inside the app, and the Play Store does not allow that. This is also why Android warns you
when you install it.
</details>

<details>
<summary><b>Can I use add-ons?</b></summary>
<br>

No. It works like “Home Assistant Container”, which has no add-ons. Zigbee2MQTT, the MQTT server and ESPHome are already built in.
Community extensions install through the Marketplace in Home Assistant.
</details>

<details>
<summary><b>Does my USB Zigbee stick work?</b></summary>
<br>

No, only the ESP32-C6 does.
</details>

<details>
<summary><b>Which Bluetooth devices work?</b></summary>
<br>

Sensors that simply broadcast their values. Devices that need a permanent connection, such as locks, do not.
</details>

<details>
<summary><b>Does HA-Droid collect data?</b></summary>
<br>

No. It sends nothing to us. If you switch voice to “Internet”, your questions go to the provider you picked.
</details>

More answers are in the [guide](docs/GUIDE.md#9-troubleshooting).

## Where it comes from

HA-Droid is built on **[HA-Pocket by DrSilv](https://github.com/DrSilv/HA-Pocket)**. It started as a few additions meant to be
merged back. Then it grew so far and so quickly that a merge no longer made sense, so it continues as its own project.
Many thanks to DrSilv for the foundation!

It also stands on [Home Assistant](https://www.home-assistant.io), [Zigbee2MQTT](https://www.zigbee2mqtt.io),
[Mosquitto](https://mosquitto.org), [ESPHome](https://esphome.io), [proot / Termux](https://github.com/termux/proot),
[esp-coordinator](https://github.com/tostmann/esp-coordinator), [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx),
[TinyASR](https://github.com/dkaraush/tinyasr) and [openWakeWord](https://github.com/dscripka/openWakeWord).

## License

[Apache 2.0](LICENSE) for the app, MIT for the [firmware](firmware). Everything else that is included or downloaded is listed in
[THIRD-PARTY-NOTICES](THIRD-PARTY-NOTICES.md). Notes for developers are in [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

---

HA-Droid is an unofficial community project. It is not affiliated with, endorsed by or sponsored by Home Assistant, Nabu Casa
or the Open Home Foundation. “Home Assistant” is a trademark of its respective owner.
