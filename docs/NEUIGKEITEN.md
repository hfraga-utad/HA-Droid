# Changes per version

<!-- One section per version, newest first. The release shows only the section of its own version (scripts/release-notes.sh). Version = build number + 100. -->

## 0.1.107

- **Fits small phones:** the Voice tab was wider than the screen and cut off. Its sections now fold, the tabs take one line, and the app's buttons are in two rows with readable labels.

## 0.1.106

- **Voice tab redesigned:** one switch, Local or Internet; the part that is not in use is greyed out. One button sets up everything for local voice.
- **HA-Pocket is active from the start:** new installations no longer need to add the integration by hand.
- **More wake words:** about 900 from five open collections on GitHub, or from any GitHub repository you enter. The format used by the Dicio app (openWakeWord) works too.
- **Fixed:** Home Assistant's own voice setup waited for a wake word although the device was not listening yet.

## 0.1.105

- **Updates install on top:** builds are now signed with a fixed key. Versions up to 0.1.104 have to be uninstalled once.

## 0.1.104

- **Updates come from this fork:** the app no longer offers the version of the original project.

## 0.1.103

- **New (beta, off by default): Bluetooth sensors through the phone** – the device receives thermometers, door and motion sensors near it and passes them on to Home Assistant. Turn it on under “HA-Pocket” → “Zigbee & MQTT”.

## 0.1.102

- **New (beta, off by default): local voice without internet** – listening and speaking right on the device, selectable next to the online providers: TinyASR or FastConformer for listening, a Piper voice or the device's own voice for speaking. It follows the language of Home Assistant; if there is nothing for it, HA-Pocket tells you. Turn it on under “HA-Pocket” → “Voice”.
- First version of this fork, based on HA-Pocket 0.1.178.

## Before the fork (HA-Pocket up to 0.1.178)

- **New: “Reload page” button** in Home Assistant (device “HA-Pocket”): reloads the dashboard shown on the device, e.g. after changing it. Also works in panel mode and remotely.
- **App fully available in English:** the log, the messages while flashing and all error messages are now in English too, unless the device is set to German. In Home Assistant, HA-Pocket follows the language set there.
- **Home Assistant comes back by itself:** after several crashes in a row it no longer stays off. The app keeps trying every 5 to 30 minutes and tells you on the device. “Start” tries right away.
- **Battery protection:** if the plug on the charger cannot be reached for more than 5 minutes, Home Assistant shows a notification.
- **Alarms and timers can always be stopped:** if one rings while another app is open or the screen is locked, a notification with “Stop” and “Snooze” appears.
- Fixed: when Android rebuilt the view during standby (e.g. when switching to dark mode), the screen stayed almost black and could not be woken.
- Fixed: full storage during setup is now reliably detected and reported, even before downloading. The app log stays small in continuous operation.
- Home Assistant now shows when an update is running, for the Home Assistant update with progress in percent.
- Fixed: when Home Assistant started without any network, the HA-Pocket entities and switches were missing (“No such device”). The integration no longer needs Wi-Fi.
- **Safer Home Assistant updates:** the new version is now downloaded in the background while Home Assistant keeps running. If the download is interrupted, nothing changes. If the new version does not start, the old one runs again automatically. (Needs about 3 GB of free storage, otherwise it is replaced directly as before.)
- Fixed: if the internet was briefly gone after an update, Zigbee stayed off. The installation is now repeated until it works.
- Fixed: when the display crashed or memory ran low, Home Assistant was closed too. Now only the display reloads.
- Fixed: when the ESP32-C6 restarted on its own (e.g. a short power cut), Zigbee stood still. The app now notices and restarts Zigbee2MQTT. No need to re-flash.
- **New: Zigbee2MQTT updates** – its own update entry “Zigbee2MQTT” in Home Assistant. The new version comes straight from the Zigbee2MQTT project, so it knows the newest devices. Backup and a copy of the Zigbee2MQTT data first; if the new version does not start, the old one runs again automatically. The ESP32-C6 and the Zigbee network stay as they are.
- Note: Chromebooks are not supported (mostly Intel/AMD processors).
- **SD card in the “Backup” tab:** now shows whether the app finds a card, whether Home Assistant can write to it and whether it is offered as a location – with a hint about what is missing. The write check now uses a real test file.
- **New: Zigbee radio firmware shown** (entity “Zigbee radio firmware” in Home Assistant). Older ESP32-C6 keep working unchanged – no need to re-flash.
- **New: save storage** (page “HA-Pocket” → Overview): Home Assistant now writes its database every 30 instead of every 5 seconds by default (adjustable 5–60 s), and harmless Android messages no longer end up in the log. This makes storage last longer on devices that run all the time.
- **New: app in English** – buttons, messages and hints in the app are now English on devices not set to German.
- **New: backup before every update** – before Home Assistant is updated, HA-Pocket makes a backup automatically. If that fails, the update doesn't run.
- **New: “Backup” tab** on the “HA-Pocket” page: “Back up now”, last backup, locations and a warning when no backup leaves the device. OneDrive can be set up with one tap. Plus a “Back up now” button entity in Home Assistant.
- **New: repair hints** in Home Assistant (Settings → System → Repairs): when Android throttles the app through battery optimization, when the Wi-Fi transmits on the Zigbee channel, when the ESP32-C6 has been disconnected for a while and when no backup leaves the house.
- **New (beta, off by default): ESPHome Builder on the device** – build your own ESP32 devices without a PC. Switch it on under “HA-Pocket” → “ESPHome”; the first time, the app downloads ESPHome (about 260 MB). Open the interface in the app via “ESP” → “ESPHome”. The first firmware goes onto an ESP32-C6 via USB-C from the app, after that wirelessly.
- **New: project website** – everything about HA-Pocket, try it in your browser, in 17 languages: https://ha-pocket.de/en/
- **New: backups to SD card:** with a microSD card in the device, Home Assistant offers the backup location “SD-Karte” (Settings → System → Backups). Note: Android deletes that folder on the card when the app is uninstalled.
- Fixed: in panel mode the view sometimes jumped back to the start page. A single slow reply from Home Assistant no longer reloads; after a real interruption the last open page comes back.
- **New: timers by voice:** “Set a timer for 5 minutes” – the timer counts down at the top of the screen, ✕ cancels it, and it rings when done.
- **New: alarm clock:** alarm times with weekdays on the “HA-Pocket” → “Alarm & timer” page. The tone starts quietly and slowly gets louder, with snooze. Rings on the device itself – even without internet.
- **New: camera as motion sensor (off by default):** the front camera reports motion to Home Assistant and can wake the display from standby. No pictures are stored or sent. Switch it on under “Display”.
- **New: illuminance sensor:** the device's light sensor shows up as a sensor in Home Assistant (e.g. for lighting automations).
- Less writing to storage (counters and statistics are saved every 15 minutes only).
- **“HA-Pocket” page in Home Assistant:** its own sidebar entry – overview (battery, storage, Zigbee radio, updates), display, battery, Zigbee & MQTT.
- **Standby for the wall panel:** the screen turns black and very dim, a tap wakes it. Optionally with a heavily dimmed clock, date and up to three values of your choice.
- **Battery protection:** with a switchable plug on the charger the device only charges between two limits (e.g. 30–80 %) – no automation needed.
- **New: AI assistant in one click:** on the “Voice” page pick a provider (Google Gemini, OpenAI, Claude, OpenRouter or Mistral), paste your API key, choose a model, “Set up” – HA-Pocket sets up the rest in Home Assistant. Who answers, listens and speaks can be mixed freely (e.g. Claude answers, Gemini listens and speaks).
- **New: your own wake word:** upload a microWakeWord model (.tflite + .json), for example one you trained yourself.
- **Voice assistant with wake word (beta, off by default):** the device listens for “Hey Jarvis”, “Okay Nabu” or “Hey Mycroft” – the wake word is detected on the device itself, without internet. It then records your question, hands it to your voice assistant in Home Assistant and speaks the answer, with an animation on screen (built in, or a file of your own). Announcements from Home Assistant play on the device too. Settings under “HA-Pocket” → “Voice”.
- **MQTT on the network:** the built-in MQTT server can be opened to other devices on your Wi-Fi, with user and password only.
- New Zigbee networks start on channel 25 (less Wi-Fi interference); the app update now also works on Android 12 and older.
