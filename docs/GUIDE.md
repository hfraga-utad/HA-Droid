<p align="center"><img src="img/banner.svg" alt="HA-Droid" width="100%"></p>

# Guide

[Back to the overview](../README.md)

From installation to your first Zigbee device. Allow about **20 minutes** in total.
The app follows your device's language: English, Portuguese, Spanish, French, Italian, Dutch or German.

---

## What you need

- A phone or tablet with **Android 8 or newer**, a 64-bit **ARM** processor (almost all phones and
  tablets have one), **3 GB RAM** or more
- About **3 GB of free storage** and Wi-Fi
- For Zigbee: an **ESP32-C6 board with USB-C**, a matching cable and a USB charger

**Chromebooks are not supported.** Most Chromebooks have an Intel or AMD processor. The app can be
installed there, but Home Assistant won't start. On a Chromebook you can run Home Assistant in the
built-in Linux environment instead (“Home Assistant Container”).

## 1. Install

1. On the device, download **[HA-Droid.apk](../../../releases/tag/aktuell)** and tap it.
2. Android asks whether your browser may install apps → **allow**.
3. Tap **Install**.

> **Play Protect wants to scan the app?** That is normal: HA-Droid is not on the Play Store, so
> Google does not know it yet and checks it during installation – once for every update, too.
> Just tap **“Scan app”** and wait a moment; the installation then continues. If Play Protect
> blocks instead: “More details” → “Install anyway”. The app's source code is open in this repository.

> **Samsung: installation fails or “App not installed”?** Usually **Auto Blocker** is stopping apps
> from unknown sources: Settings → Security and privacy → Auto Blocker → turn it off, install the app,
> then you can turn it back on. If that does not help, pause Play Protect for a moment
> (Play Store → profile picture → Play Protect → gear icon).

## 2. First start

1. Open the app. The welcome screen shows the key steps – you can reopen it any time with **“Advanced” → “Help”**.
2. **Tap “Start”.**
3. The app downloads Home Assistant (about 660 MB) and sets it up. This takes **4–6 minutes**;
   the screen shows the progress. If the download is interrupted, it resumes on the next start.
4. Home Assistant opens by itself when it is ready.

Everything you rarely need (stop, log, flashing, help) is under **“Advanced”**: on the start screen, in Home Assistant under
**“Android settings” → “Advanced”**, and as a button on the HA-Droid notification.

## 3. Keep the device awake

Android likes to put apps to sleep. For a server that is fatal, so these settings matter:

- **Battery:** **“Advanced” → “Allow running in the background”** in the app → “Don't optimise” / “No restrictions”.
- Allow the HA-Droid **notification** – it keeps the service alive.
- Allow **autostart** if your vendor has such a switch (Xiaomi, Huawei, Oppo …).
- Ideally keep the device **on its charger**.

<details>
<summary><b>Xiaomi / Redmi / POCO (HyperOS, MIUI)</b></summary>

1. Settings → Apps → HA-Droid → turn on **Autostart**.
2. In the same place, **Battery saver** → **No restrictions**.

Without these two switches the system stops the app after a while.
</details>

## 4. Set up Home Assistant

1. Home Assistant walks you through onboarding. **Create the user account right away** – Home
   Assistant is reachable on your whole Wi-Fi, and until an account exists anyone on the network
   could create it.
2. **HA-Droid is added by itself** during onboarding, with battery, updates, Zigbee link and more. Only if it is missing later: Settings →
   Devices & services → **“Discovered: HA-Droid”** → **Add**.
3. **The setup wizard** opens right after that: [services](#weather-holidays-and-news), [devices](#adding-devices), Zigbee, voice, battery, backup,
   wall panel and remote access. Every step is optional. Start it again under “Android settings” → “Overview” → **“Setup wizard”**.
4. **From other devices:** open `http://<device-IP>:8123` in a browser. The address is shown on
   the third page of the help screen.

## 5. Zigbee with the ESP32-C6

<p align="center"><img src="img/esp32-flash.svg" alt="Plug in, flash, unplug" width="100%"></p>

### Flash (once, about a minute)

1. Plug the **ESP32-C6 into the phone or tablet with USB-C**. Android asks whether HA-Droid may
   access the USB device → **allow**.
2. In Home Assistant open **“Android settings” → “Connections” → “Flash radio”** (or “Advanced” → “Flash Zigbee radio”) → **“Flash”**.
3. After about **12 seconds** the log reports that the flash was verified and succeeded.
4. **Unplug** the ESP and power it from any **USB charger**. Put it where your Zigbee devices are
   within reach – it only has to stay within Bluetooth range of the phone.

That's it. The app now sets up Zigbee2MQTT and the MQTT broker by itself (one to two minutes the
first time) and connects to the ESP over Bluetooth.

> **Good to know**
> - While flashing, the ESP receives a **secret key** that matches this installation only. If you
>   move to another phone or reinstall the app, simply **flash the ESP again**.
> - Some phones do not supply power on USB (no “OTG”). The app then cannot see the ESP – use
>   another device for flashing, or a powered USB hub.
> - If flashing fails: unplug, plug in again, retry.

### Connect it in Home Assistant

1. Settings → Devices & services → **Add integration** → **MQTT**.
2. Broker **`127.0.0.1`**, port **`1883`**, leave user and password empty.

### Pair devices

1. Tap **“Android settings” → “Connections” → “Open Zigbee2MQTT”** – it opens in the app on the phone. “← Home Assistant” takes you back.
2. Turn on **Permit join** at the top.
3. Put your Zigbee device into pairing mode (usually: hold its button for 5 seconds until it blinks).
4. The device shows up in Zigbee2MQTT and shortly after in Home Assistant.

### If Zigbee feels sluggish: check the channel

Wi-Fi and Zigbee share the same band. If your Wi-Fi uses **channel 1**, it interferes with the
default Zigbee channel 11 – switching then takes seconds instead of tenths of a second. From
version 0.1.110 on, HA-Droid therefore sets up new Zigbee networks on **channel 25**. If you set
up Zigbee with an older version, change the channel to 25 in Zigbee2MQTT (Settings → Advanced).
Note that all Zigbee devices must be paired again afterwards.

### MQTT for other devices on your Wi-Fi (from 0.1.113)

The bundled MQTT server (Mosquitto) normally serves only the device itself. If another device on
your Wi-Fi needs an MQTT server (a battery storage unit, for example), open the page
**“Android settings” → “Connections” → “MQTT on the network”** in Home Assistant: switch on
“Allow MQTT on the network” and create a user with a password. The server is then
reachable at the device’s Wi-Fi address on port 1883 – from outside only with user and password.
Home Assistant and Zigbee2MQTT on the device keep working as before.

## 6. Backups

A phone can be dropped or die. Set up a backup **off the device**:

1. In Home Assistant: Settings → System → **Backups** → enable automatic backups.
2. We recommend **OneDrive** as the location: add the “OneDrive” integration, sign in, done.
3. Keep the backup **encryption key** that Home Assistant shows you in a safe place.

### Restoring a backup

1. Open **“Android settings” → “Backup”**. Under **“Restore”** you see the latest backups.
2. From another device? Tap **“Add file …”** and choose the `.tar` file. It then appears in the list.
3. Tap **“Restore”** next to the backup. If HA-Droid does not know the encryption key, it asks for it.

HA-Droid first saves the current state as “HA-Droid before restoring”, on the device and not encrypted. To undo the restore, restore that one.
Home Assistant then restarts with the settings from the backup, and you sign in with the user from the backup.
The bin next to a backup deletes it everywhere it is stored, also in the cloud.
A backup from a newer Home Assistant version cannot be restored: update Home Assistant first.

After moving to a new device: install HA-Droid, choose **restore from backup** on the first page of Home Assistant (or restore as above
once it is set up), and flash the ESP again.

### Moving from 0.1.126 or older

From 0.1.127 on, HA-Droid has a different internal name. Android treats it as a new app, so it does not install over the old one.

1. In the **old** app, open Home Assistant → Settings → System → Backups and make a backup of everything.
2. Open `http://127.0.0.1:8123` in Chrome on the same device and **download** the backup there. Also save the **encryption key**.
   Backups on the SD card are deleted together with the old app, so copy them elsewhere.
3. In the old app, tap **“Advanced” → “Stop Home Assistant”**. Do not uninstall it yet.
4. Install the new [HA-Droid.apk](../../../releases/tag/aktuell), open it and tap **“Start”**.
5. On the first page of Home Assistant, choose **restore from backup** and upload the file.
6. Check that everything is there. Then uninstall the old app.

Set the permissions again (battery, autostart, microphone). If you use Zigbee, flash the ESP32-C6 again. Expect to pair your Zigbee devices again.
Sign in to Tailscale again if you use it.

## 7. Wall panel

With the tablet on the wall, turn on **“Android settings” → “Screen” → “Full screen (wall panel)”**: Home Assistant fills the whole screen, without any
bars. The round button at the **bottom right** leaves the mode.

The first time, the app asks for the “device admin” permission. It is only needed so that Home
Assistant can turn the **screen off**. Turning it on and setting the brightness work without it.
In Home Assistant, the device “HA-Droid” offers the switches **“Screen”**, **“Full screen”** and
**“Keep screen on”** and the number **“Screen brightness”**.

### “Android settings” and “General HA settings”

The sidebar has two kinds of settings (for administrators): **“Android settings”** holds everything about this device and the app. **“General HA settings”** is Home Assistant's own settings page, with devices, rooms,
automations and users. In full screen the sidebar is hidden – open the page from a PC or phone, or
leave full screen for a moment.

<p align="center"><img src="img/page-display.jpg" alt="Android settings page, display section: standby with preview." width="80%"></p>

### Standby

In the **Screen** section, set “When nobody touches it” to **“Goes to standby”**: after the chosen time the screen
turns black and very dim. It stays awake for touch – **a tap wakes it at once**. Instead of plain
black you can pick a **heavily dimmed clock** with date and up to **three values of your choice**
(indoor and outdoor temperature, for example). The labels are yours to choose. **Clock size** makes everything larger or smaller,
**Clock font** lets you pick one of the phone's own fonts, and
**Brightness in standby mode** sets how dark the screen gets.
Automatic standby needs panel mode; **“Standby now”** works whenever HA-Droid is open.

For automations the device “HA-Droid” offers the switch **“Standby”** – a presence sensor can put
the tablet to sleep and wake it again.

### Battery protection

A device that is always on the charger sits at 100 % all the time – that ages the battery quickly
and can make it swell. On the **Battery** tab you choose a **switchable plug** (or USB relay) on
the charger and two limits, for example 30 % and 80 %. HA-Droid then switches the charger by
itself – no automation needed.

- If the battery level is unknown, it charges to be safe.
- **“Never charge at these times”** keeps the charger off, for example from 23:00 to 07:00. In the two hours before, the device charges up to
  the upper limit. At 10 % it charges to 20 % anyway: if the device switched off, Home Assistant could not turn the plug on again.
  You can turn this exception off. Home Assistant has to be running to switch the plug at the start of the quiet time.
- If the device does not charge although the plug is on, you get a warning (wrong plug?).
- If your device has its own charge protection (“only up to 60 %”), set the upper limit below it.

**Heat protection** (same page, on by default) watches the battery temperature and steps in gradually:

- 42 °C: a notification on the device, in Home Assistant and on phones with the Home Assistant app.
- 45 °C: charging stops. This needs battery protection with a switchable plug; without one, unplug the charger.
- 48 °C for a minute: wake word, camera and ESPHome pause.
- 50 °C for 20 seconds: **alarm**. The device rings, phones with the Home Assistant app ring even if muted, and the sirens, speakers
  and lights you chose join in for up to 90 seconds. “Stop” on the device, on the page or on a phone ends it. About 2½ minutes
  later Home Assistant pauses too.

Everything starts again at 40 °C. Try it once with **Test alarm**. The device and speakers play a siren.
Android phones play their notification sound and then speak the warning at full alarm volume; on an iPhone, allow
critical notifications in the Home Assistant app. “Stop” on a phone needs a connection to Home Assistant.

It depends on the device still working and does not replace a smoke detector. Do not keep using a swollen battery.

### Voice assistant with wake word (beta)

The device can listen for a wake word and then answer your question – like a smart speaker. You set
everything up on the “Android settings” page in the **Voice** section:

1. **Wake word:** turn on “Listen for the wake word” and pick one (“Hey Jarvis”, “Okay Nabu”, “Hey Mycroft”).
   It is detected on the device itself, without internet. The first time, Android asks for the microphone
   on the device.
2. **Own wake word (optional):** under “Wake word” → “Add a wake word” → **“Upload …”** select the `.tflite` file and its
   `.json` together (a microWakeWord model, as ESPHome uses). It is selected right away and can be removed again.
3. **AI assistant:** pick a provider (**Google Gemini, OpenAI, Claude, OpenRouter or Mistral**), paste your
   API key, **“Load models”**, choose a model, **“Set up”**. HA-Droid sets up the matching integration in Home
   Assistant and creates the **“HA-Droid”** assistant. The first time this can take a few minutes. The key
   stays in your Home Assistant.
4. To choose separately who **answers**, **listens** and **speaks**, use “Advanced”, which opens Settings → Voice assistants.
   Gemini and OpenAI can do all three; Claude, OpenRouter and Mistral only answer – for listening and speaking,
   also set up Gemini or OpenAI.
5. Under “Advanced”, turn on **“Listen and answer after the wake word”**. **“Try it”** lets you test it without the wake word.

#### Without internet: local voice (beta)

Under **“Local voice”** you turn on what should run on the device itself. It is downloaded once and can then be chosen
for “Listens” and “Speaks”, next to the online providers:

- **Listening:** TinyASR (small, 75 languages) or FastConformer (larger, a few languages). Try which one understands you better.
- **Speaking:** a Piper voice or the device's own voice (Android “Text-to-speech”, offline voice).
- **Answers:** choose “Home Assistant”. Everything then works without AI and without internet, but only with fixed commands.

It follows the language Home Assistant is set to. If there is nothing for listening or speaking in that language, the page
says so, and so does Settings → System → Repairs. Name your devices the way you say them (aliases in Home Assistant):
HA-Droid uses these names to fix slightly misheard ones, except for locks, alarms and gates. With local speech recognition it also fixes a
misheard command at the start: “swich the lights off” becomes “switch the lights off”.

Simple commands like “turn on the light” are handled by Home Assistant itself without asking the AI – that
is faster. Saying the wake word interrupts an answer, a tap cancels it.

### Adding devices

Open **“Android settings” → “Connections” → “Add a device”**. At the top you see what Home Assistant found on your network, below it popular brands
and the full list. Search for a brand or an app name (“Tapo”, “Smart Life”) and tap it: Home Assistant asks for the rest. Many Wi-Fi devices first have to
join the Wi-Fi in the manufacturer’s app. Zigbee devices are paired in Zigbee2MQTT instead.

### Weather, holidays and news

Turn them on under **“Android settings” → “Connections” → “Useful services”** (or in the setup wizard). Then ask:

- “What’s the weather?”, “What’s the forecast for tomorrow?”, “Will it rain today?”, “Do I need an umbrella tomorrow?”
- “Is tomorrow a holiday?”, “When is the next holiday?”
- “What’s the news?” – reads five headlines

This needs no AI, but weather and news need internet. The weather comes from Met.no, which gets your approximate location. The headlines come from
Google News, which gets your country and language, and only when you ask. To remove a service, use Settings → Devices & services.

### More to ask, without AI

| Ask | Needs |
|---|---|
| “Wake me tomorrow at half past six”, “What alarms do I have?”, “Cancel the alarm” | – |
| “Remind me in 10 minutes to check the oven” | – |
| “What do I have today?”, “When is my next appointment?” | a calendar |
| “What’s on my shopping list?”, “Take milk off the list” | a list |
| “What is 15 percent of 80?”, “How many grams in a pound?” | – |
| “When does the sun set?” | – |
| “How much is 50 dollars in euros?”, “Who was Darwin?”, “Play radio …”, “Stop the radio” | internet and the service “Facts and radio” |
| “Tell me a joke”, “Flip a coin”, “Roll a die”, “What can you do?” | – |

Currencies come from the European Central Bank (frankfurter.dev), facts from Wikipedia, stations from Radio Browser. With an AI assistant set up, HA-Droid leaves
sums and facts to the AI and keeps the rest. In automations, the radio is the media player “HA-Droid Speaker”.

### Timers and alarms (from 0.1.134)

- **Timers by voice** (needs the voice assistant): “Set a timer for 10 minutes”, “How much time is left?”,
  “Cancel the timer”. Running timers show at the top of the screen, ✕ cancels. It rings when done, “Stop” ends it.
- **Alarm clock:** “Android settings” → “Alarm & timer” → “Add alarm”, pick the time and weekdays (without weekdays it
  rings once). Under “Ringing”: alarm tone or beeps, which of the device’s own tones, how fast it gets louder, volume, snooze.
  The alarm rings on the device itself, even while Home Assistant restarts or the internet is down.
- Home Assistant gets a “Next alarm” sensor.

### Motion sensor and illuminance (from 0.1.135)

- **Camera as motion sensor** (off by default): “Android settings” → “Screen” → “Motion sensor”. When you switch it on,
  the app asks once for camera permission (open HA-Droid on the device). Home Assistant gets “Motion”; optionally
  motion wakes the display from standby. No pictures are stored or sent. Other apps can't use the camera meanwhile.
- **Illuminance:** if the device has a light sensor, “Illuminance” (lx) appears in Home Assistant.

### Bluetooth sensors through the phone (beta)

Off by default. Turn on “Android settings” → “Connections” → “Bluetooth sensors” → **“Receive sensors”**. Android asks for the location because it counts
Bluetooth scanning as such: choose **“Allow all the time”** and leave location turned on. HA-Droid never reads the location
itself. Devices that are found appear under Settings → Devices & services.

- Works: sensors that simply broadcast their values (Xiaomi, BTHome/Shelly BLU, SwitchBot, Govee, Ruuvi, iBeacon …).
- Does not work: devices that need a permanent connection (locks, many motors).
- With the screen off, Android only lets known kinds of sensors through.

## 8. Updates

- **Home Assistant:** the device “HA-Droid” has the update entry **“Home Assistant”**. Tap
  “Install” – the app downloads the new version and restarts. It takes a few minutes; settings,
  devices and history are kept. Mosquitto is updated along with it.
  - **By itself at night:** turn on “Android settings” → “Overview” → “Update Home Assistant by itself at night” (off by default).
    Once a night at 04:10 it makes a backup and installs the new version; Home Assistant is down for a few minutes. It only runs when the
    device is charging or has at least 50 % battery, is not too warm and has 4 GB of free storage. If the new version does not start,
    the previous one runs again. New monthly versions (2027.1.0) wait for their first fix (2027.1.1). It keeps the backups from its last two updates.
- **Zigbee2MQTT:** its own update entry **“Zigbee2MQTT”** once Zigbee is set up. The
  new version comes straight from the Zigbee2MQTT project, so it knows the newest devices. Before
  updating, HA-Droid makes a backup and saves the Zigbee2MQTT data. If the new version does not
  start, the old one runs again automatically. The Zigbee network and the ESP32-C6 stay as they are –
  nothing needs to be paired again. The update takes a few minutes depending on the device.
- **HA-Droid itself:** the app announces a new version when you open it, and as the update entry
  **“HA-Droid App”** in Home Assistant. Android always requires one tap on the device to install.
- **Marketplace extensions** are updated in Home Assistant as usual.

## 9. Troubleshooting

| Problem | What helps |
|---|---|
| “One moment …” stays for a long time | Home Assistant is still starting. “Advanced” → “Show log” tells you what it is doing. |
| The phone no longer listens after an update or restart | Open HA-Droid once on the device. Android mutes the microphone of apps that started in the background. |
| The app stops after a while | Check battery setting and autostart (step 3). |
| ESP not detected on USB | Try another cable (some only charge), allow USB access, phone without OTG? |
| No “ESP connected via Bluetooth” in the log | Bluetooth on? “Nearby devices” permission granted? ESP powered? |
| Zigbee reacts slowly | Check the channel (see above), move the ESP closer to the devices. |
| App update says “Signatur passt nicht zur installierten App” (signature mismatch) | Affects Android 12 and older with a version before 0.1.112. Install the new APK by hand once (as in step 1, [download](../../../releases/tag/aktuell)) – settings and Home Assistant are kept. After that, updates from the app work again. |
| Zigbee is stuck | In Home Assistant, press **“Restart Zigbee2MQTT”** on the device “HA-Droid”. |
| I want to report a bug | In the app, tap **“Advanced” → “Share diagnostics”** and paste the text into a [bug report](../../../issues/new/choose). |
| Log shows `Permission denied … /proc/net` | Harmless – Android does not allow this without root. |

**Reporting bugs:** please open an [issue](../../../issues) with device, Android version and the
last lines of the app's log (“Advanced” → “Show log”; the text can be selected).
