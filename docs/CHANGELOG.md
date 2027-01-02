# Changes per version

What changed since HA-Droid left the project it is [built on](../README.md#where-it-comes-from).

<!-- One section per version, newest first. The release shows all of them (scripts/release-notes.sh). The version is in version.txt. -->

## 1.0

The first release of HA-Droid: the real Home Assistant server on an Android phone, with a voice assistant that can work without
internet and without AI. Everything before it was a pre-release.

- **Tested on a Redmi Note 8 Pro:** installing, running Home Assistant, adding devices, and giving spoken commands with local speech recognition.
- Some parts are still new and not yet tried on a phone. The [README](https://github.com/hfraga-utad/HA-Droid#how-finished-is-it) lists them.
- HA-Droid 0.1.127 and newer update to 1.0 from within the app, with all settings.

## 0.1.144

- Local speech recognition: a misheard little word between command and device is corrected too, such as “liga ao aquecimento” → “liga o aquecimento”.

## 0.1.143

- **Local voices answer sooner:** the answer is no longer converted to MP3 first, which took extra time on slower phones. Long answers start with the first sentence while the rest is still being prepared.
- The voice of the device gets ready while you are still speaking, and connects again by itself if Android had closed it.
- Fixed “tts-not-supported”: switching a local voice or speech recognition on or off now also changes it in the assistant. Assistants that still point to a switched-off voice are repaired when Home Assistant starts.
- **Misheard commands are corrected** with local speech recognition, without AI: “oiga o aquecimento” becomes “liga o aquecimento”. Only the first word is changed, only if a device, room or something like “lights” follows, and never for locks, alarms and gates.
- “I didn’t catch that” on the screen now appears in all seven languages.

## 0.1.142

**Many more things to ask, without AI, in all seven languages:**

- **Alarms and reminders:** “Wake me at half past six”, “Remind me at 6 pm to call Anna”, “What alarms do I have?”, “Cancel the alarm”. They ring on the device, also while Home Assistant restarts.
- **Calendar and lists:** “What do I have today?”, “When is my next event?”, “What’s on my shopping list?”, “Take milk off the list”.
- **Sums, units and currencies:** “What is 15 percent of 80?”, “How many grams in a pound?”, “How much is 50 dollars in euros?”.
- **Radio:** “Play radio …” on the device itself. It goes quiet while you talk to the assistant or an alarm rings.
- **Sunrise and sunset, Wikipedia** (“Who was Darwin?”), **jokes, coin and dice.** Ask “What can you do?” for a short list.
- Currencies, radio and Wikipedia need internet and are one service: “Connections” → “Useful services” → “Facts and radio”.
- The device is now a speaker in Home Assistant (media player), for radio, music and announcements.

The app grows by less than 0.1 MB, and a spoken command takes no longer than before.

## 0.1.141

- Voice after an update or restart, second part: a recording that began muted stayed muted even with the app open. HA-Droid now opens the microphone again within seconds.
- If the microphone stays silent, the “Voice” tab now tells the cause apart: app in the background, another app using the microphone, or microphone access turned off in Android.

## 0.1.140

- Voice questions need less computing time, which helps on slower phones: only the sentences for your language are loaded now, not all seven.

## 0.1.139

- **Voice works again after an update or a restart of the phone.** Android 11 and newer mute the microphone when an app starts in the background, which is what happens then. Opening HA-Droid once now turns it back on, also for when the app is in the background later.
- If Android mutes the microphone, a notification says so and the “Voice” tab shows the reason. Before, the phone just stayed silent.

## 0.1.138

- **Questions about weather, holidays and news may be worded freely:** “What are the top news stories?” works as well as “What’s the news?”, in all seven languages.
- Local voice: stray fragments that the recognition adds after the end of a sentence are dropped. They made Home Assistant misunderstand the whole question.
- If a service is not set up yet, the answer now says where to turn it on, instead of “no device with that name”.

## 0.1.137

- **Setup wizard with eight short steps:** services, devices, Zigbee, voice, battery, backup, wall panel and remote access. It starts by itself after the first setup. You can skip every step, finish at any time and pick it up again where you left off. To start it yourself: “Android settings” → “Overview” → “Setup wizard”.
- **Voice test:** after “Try it”, the page shows what was understood and the answer, or what went wrong.

## 0.1.136

- Welcome screens: the picture makes room for the text, and the buttons for battery and autostart are always visible. Before, they could be hidden below the edge on smaller phones or with larger text.

## 0.1.135

- **Add devices step by step.** New page with devices found on your network, popular brands such as Xiaomi, Shelly, Tuya and TP-Link, a search box and a list of everything Home Assistant knows. Tap a brand, and Home Assistant asks for the rest. It appears once after the first setup, and later under “Connections” → “Add a device”. Brands that only use Zigbee lead to the Zigbee radio.
- The welcome screens in the app match this: HA-Droid adds itself, so the step for that is gone.

## 0.1.134

- **Useful services with one tap.** After the first setup, HA-Droid asks once which ones you want: asking about the weather, public holidays, news, a calendar and a task list, and, if you need them, electricity prices (Portugal and Spain), workday and disaster alerts. All free and without an account. Already set up? You find them under “Android settings” → “Connections”.
- **More questions by voice, without AI, in all seven languages:** “What’s the weather?”, “Will it rain tomorrow?”, “What’s the forecast?”, “Is tomorrow a holiday?”, “When is the next holiday?”, “What’s the news?”.

## 0.1.133

- **Times without charging**, for example while you sleep: “Android settings” → “Battery” → “Never charge at these times”. In the two hours before, the device charges up to the upper limit. If the battery falls to 10 %, it charges to 20 % anyway, so the device does not switch off; you can turn that off. Needs battery protection with a switchable plug.

## 0.1.132

- **Home Assistant can update itself at night.** Off by default: “Android settings” → “Overview” → “Updates”. It tries once a night at 04:10, makes a backup first, and only runs with enough battery and storage and a cool device. If the new version does not start, the previous one comes back. New monthly versions wait for their first fix.
- “Updates” now shows what is what: Home Assistant is the engine, HA-Droid is the app around it. The app itself still needs one tap to update.
- The app looks for new versions once a day (before: every 6 hours). “Check for updates” still looks right away.

## 0.1.131

- **Less writing to the storage:** Home Assistant's history is now written every 60 seconds unless you chose something else (before: 30). New choices: 2 and 5 minutes (“Advanced” → “Save storage”). Longer would not help, because Home Assistant writes everything every 5 minutes for its statistics anyway.

## 0.1.130

- **Delete backups** in the Android settings, tab “Backup”: tap the bin next to a backup. The list now also shows where each one is stored.

## 0.1.129

- **Restore backups** in the Android settings, tab “Backup”: choose one from the list or add a file. HA-Droid saves the current state first, so you can go back.
- After a restore, HA-Droid and Home Assistant find each other again, also when the backup comes from another device or an older version.
- **Choose the alarm tone** from the alarm tones and ringtones of your device (“Alarm & timer” → “Ringing”). If the tone is deleted later, the normal alarm tone rings.
- The tab “Devices” is now called **“Connections”**, so it is not confused with the devices in Home Assistant.

## 0.1.128

- HA-Droid no longer appears in the list of devices found while you set up Home Assistant for the first time. It is already set up, so there is nothing to do there.

## 0.1.127

- **The internal name is now `app.ha.droid`, for good.** Versions up to 0.1.126 do not update to this one: it installs as a new app. [How to move your data](https://github.com/hfraga-utad/HA-Droid/blob/main/docs/GUIDE.md#moving-from-01126-or-older).
- **New tabs “Battery”, “Backup” and “Remote access”** in the Android settings. “System” is now **“Advanced”**, with saving storage and the tools.
- **HA-Droid no longer shows up as a device on the home page** of Home Assistant. Its entries are hidden there, and still work in automations and on your own dashboards. To get one back: open the HA-Droid device, tap the entry and turn on “Visible”.
- **About 170 MB less storage.** After installing the official Home Assistant, the app removes files that never do anything on the device: debugging data for developers and second compressed copies of web files. Nothing else is touched. Existing installations are cleaned once at the next start.

## 0.1.126

- **New internal name: `app.hadroid`.** The old one belonged to the original project and is registered to its author, which could block installing later on. **Android treats this as a new app, so it does not update the old one.** Your data moves with a Home Assistant backup: [how to move](https://github.com/hfraga-utad/HA-Droid/blob/main/docs/GUIDE.md#moving-from-01126-or-older).
- The new app waits while the old one is still running and says so.
- **Choosing files** now works inside the app: upload a backup, your own wake word or an animation. Downloads open in the browser.

## 0.1.125

- **More languages:** Spanish, French, Italian and Dutch, next to Portuguese, English and German. The app follows the language of the device, the settings page and names follow Home Assistant.
- “Phone settings” is now called **“Android settings”**, because HA-Droid also runs on tablets. It has the Android icon in the sidebar.

## 0.1.124

- **Portuguese:** the settings page, the names and notices in Home Assistant, the app and the welcome screens now follow your language. Until now only German and English were included. Spanish, French, Italian and Dutch are next.
- **Cleaned up:** the old website, German documents and other leftovers of the project HA-Droid is built on are gone from the repository. Spoken alarm messages on speakers now say “HA Droid”.
- Long page titles are no longer cut off on phones with large text.

## 0.1.123

- **No more start menu.** Home Assistant now fills the app right away. While it starts you see a simple screen with the progress, and a **Start** button if it is off.
- **Everything technical is under “Advanced”:** stop, log, full screen, Zigbee2MQTT, flashing, ESPHome, background operation, help. You find it on the start screen, on the HA-Droid notification and in Home Assistant under “Phone settings” → “System”.
- **Clear names in the sidebar:** “HA-Droid” is now **“Phone settings”** (“Tablet settings” on a tablet), and Home Assistant's own “Settings” is called **“General HA settings”**. Names follow the language of Home Assistant.
- **The phone is no longer a lamp.** Its screen used to be a light, so “turn off all lights” switched it off too. It is now a switch (“Screen”) plus a number (“Screen brightness”). **Automations that used the old light need the new switch.**
- Full screen (wall panel) can be switched on the “Screen” tab. Zigbee2MQTT and the flasher open from the “Devices” tab.
- Stopping asks for confirmation instead of a 3-second press.

## 0.1.122

- The release now contains only HA-Droid.apk. If you still have 0.1.118 or older, install HA-Droid.apk once by hand; your data stays. Nothing else changed.

## 0.1.121

- **New logo:** a phone with a house on its screen, in the app icon, the status bar, the settings page and Home Assistant.
- **New welcome screens and pictures** in a clean style instead of the comic style of the original project.

## 0.1.120

- Links in the app and in Home Assistant point to the new project address, github.com/hfraga-utad/HA-Droid. The README is now in English only.

## 0.1.119

- **New name and look: HA-Droid.** New logo, colours and pictures. The update installs over the old app and keeps all data. Devices and automations in Home Assistant keep their entity names.
- **Tidier settings page:** 6 tabs instead of 9 – Overview, Screen, Voice, Alarm & timer, Devices (Zigbee, Bluetooth, MQTT, ESPHome) and System (battery, heat, backup, remote access, storage). Folded sections show their state on the right.
- **Nothing is there twice any more:** one choice “When nobody touches it” replaces two switches, adding wake words is in one place, and updates open Home Assistant's own window. To choose listening, answering and speaking separately, use Settings → Voice assistants (linked under “Voice” → “Advanced”).
- **Overview shows warnings** (battery too hot, Zigbee radio disconnected, no backup elsewhere) with a button that leads to the right place.
- **App buttons:** flashing the Zigbee radio, ESPHome, background operation (was “Battery”) and help are under “More”. MQTT for other devices is now only on the settings page.
- **Fixed:** the release notes link of the app update opened the original project.

## 0.1.118

- **New: “Clock font”** for the standby clock (“Display”). The list shows the fonts your phone already has, so it differs between phones.

## 0.1.117

- **New: “Brightness in standby mode”** (“Display”), 1 to 100 %. It stays at the darkest level until you change it.

## 0.1.116

- **New: clock size** for standby, 50 to 200 % with preview (“Display”). Date and info lines scale with it, and it always fits the screen.

## 0.1.115

- **Fixed:** the screen could stay dark after standby. “Display” now shows the brightness saved for panel mode, and **“Same as device”** clears it. Before, a low value could not be undone.

## 0.1.114

- **Fixed:** “Standby now” did nothing unless the app was in panel mode. It now works whenever HA-Droid is open; a tap wakes the screen. Automatic standby still needs panel mode.

## 0.1.113

- The “Zigbee & MQTT” tab is now called **“Zigbee & Bluetooth”**. MQTT is still on the same page.

## 0.1.112

- **Louder heat alarm:** the device and the speakers now play a siren instead of the wake-up tone. Android phones also speak the warning at full alarm volume.

## 0.1.111

- **New: heat alarm at 50 °C:** the device rings loudly, and so do all phones with the Home Assistant app, even if they are muted. You can add sirens, speakers and flashing lights under “HA-Droid” → “Battery”, with a test button. “Stop” on the device, on the page or on a phone ends it everywhere.
- **Changed:** at 48 °C only wake word, camera and ESPHome pause. Home Assistant keeps running until the alarm has been sent, and pauses after that.

## 0.1.110

- **New: heat protection** (on by default, “HA-Droid” → “Battery”): the app watches the battery temperature. At 42 °C it warns you, at 45 °C it stops charging (with battery protection and a switchable plug), and if it stays at 48 °C, Home Assistant and everything else pause until the battery is back at 40 °C.
- The warnings also go to phones with the Home Assistant app, and there is a new “Overheating” entity for your own automations.

## 0.1.109

- The release page lists all changes since the fork. The app itself is unchanged.

## 0.1.108

- **Fixed:** downloaded wake words in the openWakeWord format (the one Dicio uses, e.g. “Alexa”) stopped with “BytesRequired number of elements overflowed” and never listened. No need to download them again.

## 0.1.107

- **Fits small phones:** the Voice tab was wider than the screen and cut off. Its sections now fold, the tabs take one line, and the app's buttons are in two rows with readable labels.

## 0.1.106

- **Voice tab redesigned:** one switch, Local or Internet; the part that is not in use is greyed out. One button sets up everything for local voice.
- **HA-Droid is active from the start:** new installations no longer need to add the integration by hand.
- **More wake words:** about 900 from five open collections on GitHub, or from any GitHub repository you enter. The format used by the Dicio app (openWakeWord) works too.
- **Fixed:** Home Assistant's own voice setup waited for a wake word although the device was not listening yet.

## 0.1.105

- **Updates install on top:** builds are now signed with a fixed key. Versions up to 0.1.104 have to be uninstalled once.

## 0.1.104

- **Updates come from this fork:** the app no longer offers the version of the original project.

## 0.1.103

- **New (beta, off by default): Bluetooth sensors through the phone** – the device receives thermometers, door and motion sensors near it and passes them on to Home Assistant. Turn it on under “HA-Droid” → “Zigbee & MQTT”.

## 0.1.102

- **New (beta, off by default): local voice without internet** – listening and speaking right on the device, selectable next to the online providers: TinyASR or FastConformer for listening, a Piper voice or the device's own voice for speaking. It follows the language of Home Assistant; if there is nothing for it, HA-Droid tells you. Turn it on under “HA-Droid” → “Voice”.
- First version, based on HA-Pocket 0.1.178.
