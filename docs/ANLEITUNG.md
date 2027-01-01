<p align="center"><img src="img/banner.svg" alt="HA-Droid" width="100%"></p>

# Anleitung

[English version](GUIDE.en.md) · [Zurück zur Übersicht](../README.md)

Von der Installation bis zum ersten Zigbee-Gerät. Plane für alles zusammen etwa **20 Minuten** ein.

**Inhalt:** [1. Installieren](#1-installieren) · [2. Erster Start](#2-erster-start) ·
[3. Gerät wach halten](#3-gerät-wach-halten) · [4. Home Assistant einrichten](#4-home-assistant-einrichten) ·
[5. Zigbee mit dem ESP32-C6](#5-zigbee-mit-dem-esp32-c6) · [6. Backups](#6-backups) ·
[7. Wandpanel](#7-wandpanel) · [8. Updates](#8-updates) · [9. Wenn etwas hakt](#9-wenn-etwas-hakt)

---

## Was du brauchst

- Handy oder Tablet mit **Android 8 oder neuer**, 64-Bit-**ARM**-Prozessor (das haben fast alle
  Handys und Tablets), ab **3 GB Arbeitsspeicher**
- etwa **3 GB freien Speicher** und WLAN
- für Zigbee: ein **ESP32-C6-Board mit USB-C**, ein passendes Kabel und ein USB-Netzteil

**Chromebooks werden nicht unterstützt.** Die meisten Chromebooks haben einen Intel- oder
AMD-Prozessor. Die App lässt sich dort zwar installieren, Home Assistant startet aber nicht. Wer ein
Chromebook nutzen will, kann Home Assistant dort in der eingebauten Linux-Umgebung betreiben
(„Home Assistant Container“).

## 1. Installieren

1. Auf dem Gerät **[HA-Droid.apk](../../../releases/tag/aktuell)** herunterladen und antippen.
2. Android fragt, ob dein Browser Apps installieren darf → **erlauben**.
3. **Installieren** antippen.

> **Play Protect möchte die App scannen?** Das ist normal: HA-Droid ist nicht im Play Store,
> deshalb kennt Google die App noch nicht und prüft sie beim Installieren – auch bei jedem Update
> einmal. Einfach **„App scannen“** antippen und kurz warten, danach geht die Installation weiter.
> Sollte Play Protect stattdessen blockieren: „Weitere Details“ → „Trotzdem installieren“.
> Der Quelltext der App liegt offen in diesem Repository.

> **Samsung: Installation bricht ab oder „App wurde nicht installiert“?** Dann blockiert meist der
> **Auto Blocker** Apps aus fremden Quellen: Einstellungen → Sicherheit und Datenschutz →
> Auto Blocker → ausschalten, App installieren, danach kannst du ihn wieder einschalten.
> Hilft das nicht, Play Protect kurz pausieren (Play Store → Profilbild → Play Protect → Zahnrad).

## 2. Erster Start

1. App öffnen. Der Willkommens-Bildschirm zeigt die wichtigsten Schritte – du findest ihn später
   jederzeit über **„Erweitert“ → „Hilfe“** wieder.
2. **„Start“ antippen.**
3. Die App lädt jetzt Home Assistant (etwa 660 MB) und richtet es ein. Das dauert **4–6 Minuten**;
   der Bildschirm zeigt den Fortschritt. Bricht der Download ab, macht die App beim nächsten
   Start dort weiter.
4. Home Assistant öffnet sich von selbst, sobald es bereit ist.

Alles, was man selten braucht (Stoppen, Protokoll, Flashen, Hilfe), steht unter **„Erweitert“**: auf dem Startbildschirm, in Home
Assistant unter **„Handy-Einstellungen“ → „System“ → „Erweitert“** und als Knopf in der Benachrichtigung von HA-Droid.

## 3. Gerät wach halten

Android schickt Apps gern schlafen. Für einen Server ist das Gift – diese Einstellungen sind
deshalb wichtig:

- **Akku:** **„Erweitert“ → „Hintergrundbetrieb erlauben“** in der App → „Nicht optimieren“ bzw. „Keine Beschränkungen“.
- **Benachrichtigung** von HA-Droid erlauben – sie hält den Dienst am Leben.
- **Autostart** erlauben, falls dein Hersteller das anbietet (Xiaomi, Huawei, Oppo …). Der
  Willkommens-Bildschirm hat dafür auf Xiaomi-Geräten einen eigenen Knopf.
- Das Gerät am besten **dauerhaft am Ladegerät** lassen.

<details>
<summary><b>Xiaomi / Redmi / POCO (HyperOS, MIUI)</b></summary>

1. Einstellungen → Apps → HA-Droid → **Autostart** einschalten.
2. Dort unter **„Akkuverbrauch“ / „Ein/Aus“** → **„Keine Beschränkungen“**.

Ohne diese zwei Schalter beendet das System die App nach einiger Zeit.
</details>

## 4. Home Assistant einrichten

1. In der Oberfläche führt dich Home Assistant durch die Einrichtung. **Lege das Benutzerkonto
   gleich an** – Home Assistant ist im ganzen WLAN erreichbar, solange noch kein Konto existiert,
   könnte es jeder im Netz anlegen.
2. **Erweiterung hinzufügen:** Einstellungen → Geräte & Dienste. Oben steht
   **„Entdeckt: HA-Droid“** → **Hinzufügen**. Danach gibt es das Gerät „HA-Droid“ mit Akku,
   Updates, Zigbee-Verbindung und mehr.
3. **Von anderen Geräten:** Im Browser `http://<IP-des-Geräts>:8123` öffnen. Die Adresse steht
   auf der dritten Seite der Hilfe.

## 5. Zigbee mit dem ESP32-C6

<p align="center"><img src="img/esp32-flash.svg" alt="Anstecken, flashen, abziehen" width="100%"></p>

### Flashen (einmalig, etwa 1 Minute)

1. Den **ESP32-C6 per USB-C** an das Handy oder Tablet stecken. Android fragt, ob HA-Droid auf
   das USB-Gerät zugreifen darf → **erlauben**.
2. In der App auf **„Erweitert“ → „Zigbee-Funkstick flashen“** tippen → **„Flashen“**.
3. Nach etwa **12 Sekunden** steht im Protokoll, dass der Flash geprüft und erfolgreich ist.
4. ESP **abziehen** und an ein beliebiges **USB-Netzteil** stecken. Stell ihn dorthin, wo deine
   Zigbee-Geräte gut erreichbar sind – er muss nur in Bluetooth-Reichweite des Handys bleiben.

Das war es. Die App richtet Zigbee2MQTT und den MQTT-Server jetzt selbst ein (beim ersten Mal
1–2 Minuten) und verbindet sich per Bluetooth mit dem ESP. Im Protokoll erscheint
„ESP über Bluetooth verbunden – angemeldet und verschlüsselt“.

> **Gut zu wissen**
> - Beim Flashen bekommt der ESP einen **geheimen Schlüssel**, der nur zu dieser Installation
>   passt. Ziehst du auf ein anderes Handy um oder installierst die App neu, musst du den ESP
>   einfach **noch einmal flashen**.
> - Manche Handys geben am USB-Anschluss keinen Strom ab (kein „OTG“). Dann erkennt die App den
>   ESP nicht – zum Flashen ein anderes Gerät nehmen oder einen USB-Hub mit eigener Stromversorgung.
> - Bricht der Flash ab: ESP ab- und wieder anstecken, noch einmal versuchen.

### In Home Assistant verbinden

1. Einstellungen → Geräte & Dienste → **Integration hinzufügen** → **MQTT**.
2. Server **`127.0.0.1`**, Port **`1883`**, Benutzer und Passwort leer lassen.

### Geräte anlernen

1. **„Handy-Einstellungen“ → „Geräte“ → „Zigbee2MQTT öffnen“** antippen – das öffnet die Oberfläche von Zigbee2MQTT.
2. Oben **„Anlernen erlauben“ (Permit join)** einschalten.
3. Dein Zigbee-Gerät in den Anlern-Modus bringen (meist: Knopf 5 Sekunden halten, bis es blinkt).
4. Das Gerät erscheint in Zigbee2MQTT und kurz darauf automatisch in Home Assistant.

### Wenn Zigbee träge reagiert: Kanal prüfen

WLAN und Zigbee funken im selben Bereich. Sendet dein WLAN auf **Kanal 1**, stört es den
Zigbee-Standardkanal 11 – Schalten dauert dann Sekunden statt Zehntelsekunden. Ab Version 0.1.110
richtet HA-Droid neue Zigbee-Netze deshalb gleich auf **Kanal 25** ein. Wer Zigbee mit einer
älteren Version eingerichtet hat, stellt den Kanal in Zigbee2MQTT unter Einstellungen → Erweitert
auf 25. Achtung: Danach müssen alle Zigbee-Geräte neu angelernt werden.

### MQTT für andere Geräte im WLAN (ab 0.1.113)

Der mitgelieferte MQTT-Server (Mosquitto) ist normalerweise nur für das Gerät selbst da. Braucht
ein anderes Gerät im WLAN einen MQTT-Server (zum Beispiel ein Akku-Speicher), dann öffne in Home
Assistant die Seite **„Handy-Einstellungen“ → „Geräte“ → „MQTT im Netzwerk“**:
„MQTT im Netzwerk erlauben“ einschalten und einen Benutzer mit Passwort anlegen.
Der Server ist danach unter der WLAN-Adresse des Geräts auf Port 1883 erreichbar – von außen nur
mit Benutzer und Passwort. Home Assistant und Zigbee2MQTT im Gerät laufen unverändert weiter.

## 6. Backups

Ein Handy kann herunterfallen oder kaputtgehen. Richte deshalb ein Backup **außerhalb des Geräts** ein:

1. In Home Assistant: Einstellungen → System → **Backups** → automatische Backups einschalten.
2. Als Speicherort empfehlen wir **OneDrive**: Integration „OneDrive“ hinzufügen, anmelden, fertig.
3. Den **Verschlüsselungs-Schlüssel** für die Backups, den Home Assistant anzeigt, sicher aufbewahren.

Nach einem Umzug auf ein neues Gerät: HA-Droid installieren, Backup in Home Assistant
wiederherstellen, ESP neu flashen.

## 7. Wandpanel

Hängt das Tablet an der Wand, schalte **„Handy-Einstellungen“ → „Bildschirm“ → „Vollbild (Wandpanel)“** ein: Home Assistant füllt dann den ganzen
Bildschirm, ohne Leisten. Der runde Knopf **unten rechts** beendet den Modus.

Beim ersten Mal fragt die App nach der Freigabe „Geräteadministrator“. Sie wird nur gebraucht,
damit Home Assistant den **Bildschirm ausschalten** kann (zum Beispiel nachts oder wenn niemand
im Raum ist). Einschalten und Helligkeit gehen auch ohne. In Home Assistant findest du dafür beim
Gerät „HA-Droid“ die Schalter **„Bildschirm“**, **„Vollbild“** und **„Bildschirm bleibt an“** sowie die Zahl **„Bildschirmhelligkeit“**.

### Die Seite „Handy-Einstellungen“ in Home Assistant

In der Seitenleiste von Home Assistant gibt es den Eintrag **„Handy-Einstellungen“** (für Administratoren).
Dort stellst du alles ein, was das Gerät betrifft. Im Vollbild ist die Seitenleiste ausgeblendet –
öffne die Seite dann vom PC oder Handy aus, oder verlasse den Panel-Modus kurz.

<p align="center"><img src="img/seite-display.jpg" alt="Seite HA-Droid, Bereich Bildschirm: Standby mit Vorschau." width="80%"></p>

### Standby

Im Bereich **Bildschirm** stellst du „Wenn niemand ihn berührt“ auf **„Geht in den Standby“**: Nach der eingestellten Zeit
wird der Bildschirm schwarz und ganz dunkel. Er bleibt dabei wach für Berührungen – **ein Antippen
weckt ihn sofort**. Statt nur Schwarz kannst du eine **stark gedimmte Uhr** wählen, mit Datum und bis
zu **drei Infos deiner Wahl** (zum Beispiel Temperatur innen und außen). Die Beschriftung ist frei. **Größe der Uhr** macht alles größer oder kleiner,
**Schriftart der Uhr** wählt eine der Schriften des Geräts,
**Helligkeit im Standby** bestimmt, wie dunkel das Bild wird.
Automatisch geht es nur im Panel-Modus, **„Jetzt in den Standby“** immer, solange HA-Droid offen ist.

Für Automationen gibt es beim Gerät „HA-Droid“ den Schalter **„Standby“**: So legt zum Beispiel ein
Präsenzmelder das Tablet schlafen und weckt es wieder.

### Akkuschutz

Ein Gerät, das dauerhaft am Ladegerät hängt, steht ständig bei 100 % – das lässt den Akku schnell
altern und kann ihn aufblähen. Unter **System → Akkuschutz** wählst du eine **schaltbare Steckdose** (oder ein
USB-Relais) am Ladegerät und zwei Grenzen, zum Beispiel 30 % und 80 %. HA-Droid schaltet das
Ladegerät dann selbst – eine eigene Automation brauchst du nicht.

- Ist der Akkustand unbekannt, wird zur Sicherheit geladen.
- Lädt das Gerät trotz eingeschalteter Steckdose nicht, erscheint eine Warnung (falsche Steckdose?).
- Hat dein Gerät einen eigenen Ladeschutz (etwa „nur bis 60 %“), lege die obere Grenze darunter.

Der **Hitzeschutz** (gleiche Seite, ab Werk an) misst die Akkutemperatur und greift in Stufen ein:

- 42 °C: Hinweis am Gerät, in Home Assistant und auf Handys mit der App „Home Assistant“.
- 45 °C: Das Laden stoppt. Das braucht den Akkuschutz mit schaltbarer Steckdose, sonst bitte das Ladegerät abziehen.
- 48 °C für eine Minute: Weckwort, Kamera und ESPHome pausieren.
- 50 °C für 20 Sekunden: **Alarm**. Das Gerät klingelt, Handys mit der App „Home Assistant“ läuten auch lautlos, und die gewählten
  Sirenen, Lautsprecher und Lichter machen bis zu 90 Sekunden mit. „Stopp“ am Gerät, auf der Seite oder am Handy beendet ihn.
  Etwa 2½ Minuten später pausiert auch Home Assistant.

Bei 40 °C startet alles wieder. Am besten einmal mit **Probealarm** testen. Gerät und Lautsprecher spielen eine Sirene.
Android-Handys spielen ihren Mitteilungs-Ton und sprechen die Warnung dann mit voller Wecker-Lautstärke; am
iPhone in der App „Home Assistant“ kritische Mitteilungen erlauben. „Stopp“ am Handy braucht eine Verbindung zu Home Assistant.

Er hängt davon ab, dass das Gerät noch funktioniert, und ersetzt keinen Rauchmelder. Einen aufgeblähten Akku nicht weiter benutzen.

### Sprachassistent mit Weckwort (Beta)

Das Gerät kann auf ein Weckwort hören und dann deine Frage beantworten – wie ein smarter Lautsprecher.
Alles stellst du auf der Seite „Handy-Einstellungen“ im Bereich **Sprache** ein:

1. **Weckwort:** „Auf das Weckwort hören“ einschalten und ein Weckwort wählen („Hey Jarvis“, „Okay Nabu“,
   „Hey Mycroft“). Das Weckwort wird direkt auf dem Gerät erkannt, ohne Internet. Beim ersten Mal fragt
   Android am Gerät nach dem Mikrofon.
2. **Eigenes Weckwort (optional):** Unter „Weckwort“ → „Weckwort hinzufügen“ → **„Hochladen …“** wählst du die `.tflite`-Datei
   und die `.json` dazu zusammen aus (ein microWakeWord-Modell, wie es auch ESPHome nutzt). Es wird gleich
   ausgewählt und lässt sich wieder entfernen.
3. **KI-Assistent:** Anbieter wählen (**Google Gemini, OpenAI, Claude, OpenRouter oder Mistral**),
   API-Schlüssel einfügen, **„Modelle laden“**, Modell wählen, **„Einrichten“**. HA-Droid richtet die passende
   Einbindung in Home Assistant ein und legt den Assistenten **„HA-Droid“** an. Beim ersten Mal kann das ein
   paar Minuten dauern. Der Schlüssel bleibt in deinem Home Assistant.
4. Willst du einzeln wählen, wer **antwortet**, **hört** und **spricht**: „Erweitert“ öffnet dafür Einstellungen → Sprachassistenten.
   Gemini und OpenAI können alles drei; Claude, OpenRouter und Mistral nur antworten – richte für Hören und
   Sprechen dann zusätzlich Gemini oder OpenAI ein.
5. Unter „Erweitert“ **„Nach dem Weckwort zuhören und antworten“** einschalten. Mit **„Ausprobieren“** kannst du ohne Weckwort
   ausprobieren.

#### Ohne Internet: lokale Sprache (Beta)

Unter **„Lokale Sprache“** schaltest du ein, was auf dem Gerät selbst laufen soll. Es wird einmal geladen und steht
danach bei „Hört“ und „Spricht“ zur Wahl, neben den Online-Anbietern:

- **Hören:** TinyASR (klein, 75 Sprachen) oder FastConformer (größer, nur einige Sprachen). Probiere aus, was dich besser versteht.
- **Sprechen:** eine Piper-Stimme oder die Stimme des Geräts (Android „Text-in-Sprache“, Stimme ohne Internet).
- **Antwortet:** „Home Assistant“ wählen. Dann geht alles ohne KI und ohne Internet, aber nur mit festen Befehlen.

Es gilt die Sprache, auf die Home Assistant eingestellt ist. Gibt es für sie nichts zum Hören oder Sprechen, steht das
auf der Seite und unter Einstellungen → System → Reparaturen. Gib deinen Geräten Namen, wie du sie aussprichst
(Alias in Home Assistant): Leicht falsch verstandene Namen richtet HA-Droid damit selbst, außer bei Schlössern,
Alarmanlagen und Toren.

Einfache Befehle wie „Schalte das Licht an“ erledigt Home Assistant selbst, ohne die KI zu fragen – das geht
schneller. Mit dem Weckwort lässt sich eine laufende Antwort unterbrechen, Antippen bricht ab.

### Timer und Wecker (ab 0.1.134)

- **Timer per Sprache** (braucht den Sprachassistenten): „Stell einen Timer auf 10 Minuten“, „Wie lange noch?“,
  „Brich den Timer ab“. Laufende Timer stehen oben im Bild, ✕ bricht ab. Beim Ablauf klingelt es, „Stopp“ beendet.
- **Wecker:** „Handy-Einstellungen“ → „Wecker & Timer“ → „Wecker hinzufügen“, Uhrzeit und Wochentage wählen (ohne Wochentage
  klingelt er einmal). Unter „Klingeln“: Weckton oder Piepen, wie schnell er lauter wird, Lautstärke, Schlummern.
  Der Wecker klingelt auf dem Gerät selbst, auch wenn Home Assistant gerade neu startet oder das Internet fehlt.
- In Home Assistant gibt es dazu den Sensor „Nächster Wecker“.

### Bewegungsmelder und Helligkeit (ab 0.1.135)

- **Kamera als Bewegungsmelder** (standardmäßig aus): „Handy-Einstellungen“ → „Bildschirm“ → „Bewegungsmelder“. Beim
  Einschalten fragt die App einmal nach der Kamera-Erlaubnis (dazu HA-Droid am Gerät öffnen). In Home Assistant
  erscheint „Bewegung“; auf Wunsch weckt Bewegung das Display aus dem Standby. Es werden keine Bilder
  gespeichert oder gesendet. Andere Apps können die Kamera in der Zeit nicht nutzen.
- **Helligkeit:** Hat das Gerät einen Lichtsensor, erscheint „Helligkeit“ (lx) in Home Assistant.

### Bluetooth-Sensoren über das Handy (Beta)

Standardmäßig aus. „Handy-Einstellungen“ → „Geräte“ → „Bluetooth-Sensoren“ → **„Sensoren empfangen“** einschalten. Android fragt nach dem Standort,
weil es die Bluetooth-Suche dazu zählt: **„Immer zulassen“** wählen und den Standort am Gerät eingeschaltet lassen. Den Standort
selbst fragt HA-Droid nie ab. Gefundene Geräte erscheinen unter Einstellungen → Geräte & Dienste.

- Geht: Sensoren, die ihre Werte einfach aussenden (Xiaomi, BTHome/Shelly BLU, SwitchBot, Govee, Ruuvi, iBeacon …).
- Geht nicht: Geräte, die eine feste Verbindung brauchen (Schlösser, viele Motoren).
- Mit dunklem Bildschirm lässt Android nur bekannte Sensor-Arten durch.

## 8. Updates

- **Home Assistant:** Beim Gerät „HA-Droid“ gibt es den Update-Eintrag **„Home Assistant“**.
  „Installieren“ antippen – die App lädt die neue Version und startet neu. Das dauert einige
  Minuten; Einstellungen, Geräte und Verlauf bleiben erhalten. Mosquitto wird dabei mit aktualisiert.
- **Zigbee2MQTT:** eigener Update-Eintrag **„Zigbee2MQTT“**, sobald Zigbee eingerichtet ist.
  Die neue Version kommt direkt vom Zigbee2MQTT-Projekt – damit kennt Zigbee2MQTT auch die neuesten
  Geräte. Vorher macht HA-Droid ein Backup und sichert die Zigbee2MQTT-Daten. Startet die neue Version
  nicht, läuft automatisch wieder die alte. Das Zigbee-Netz und der ESP32-C6 bleiben unverändert,
  nichts muss neu angelernt werden. Das Update dauert je nach Gerät einige Minuten.
- **HA-Droid selbst:** Die App meldet eine neue Version beim Öffnen und als Update-Eintrag
  **„HA-Droid App“** in Home Assistant. Android verlangt zum Installieren immer einen Tipp am Gerät.
- **Erweiterungen aus dem Marketplace** aktualisierst du wie gewohnt in Home Assistant.

## 9. Wenn etwas hakt

| Problem | Das hilft |
|---|---|
| „Einen Moment …“ steht lange da | Home Assistant startet noch. „Erweitert“ → „Protokoll ansehen“ zeigt, was es gerade macht. |
| App läuft nach einiger Zeit nicht mehr | Akku-Einstellung und Autostart prüfen (Schritt 3). |
| ESP wird am USB nicht erkannt | Anderes Kabel (manche laden nur), USB-Zugriff erlauben, Handy ohne OTG? |
| „ESP über Bluetooth verbunden“ erscheint nicht | Bluetooth eingeschaltet? Erlaubnis „Geräte in der Nähe“ erteilt? ESP hat Strom? |
| Zigbee reagiert langsam | Kanal prüfen (siehe oben), ESP näher an die Geräte stellen. |
| App-Update meldet „Signatur passt nicht zur installierten App“ | Betrifft Android 12 und älter mit einer Version vor 0.1.112. Einmal die neue APK von Hand installieren (wie in Schritt 1, [Download](../../../releases/tag/aktuell)) – Einstellungen und Home Assistant bleiben erhalten. Danach klappen Updates wieder aus der App. |
| Zigbee hängt | In Home Assistant beim Gerät „HA-Droid“ den Knopf **„Zigbee2MQTT neu starten“** drücken. |
| Ich will einen Fehler melden | In der App über dem Protokoll **„Diagnose teilen“** antippen und den Text in den [Fehlerbericht](../../../issues/new/choose) einfügen. |
| Im Protokoll steht `Permission denied … /proc/net` | Harmlos – Android erlaubt das ohne Root nicht. |

**Fehler melden:** Bitte ein [Issue](../../../issues) aufmachen und Gerät, Android-Version und die
letzten Zeilen aus dem Protokoll der App dazuschreiben („Erweitert“ → „Protokoll ansehen“, Text lässt sich markieren).
