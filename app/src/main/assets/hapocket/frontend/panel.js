// HA-Droid: eigene Seite in der Seitenleiste von Home Assistant – die Zentrale für das Gerät, auf dem
// Home Assistant läuft. Drei Bereiche: Übersicht (Zustand, Updates), Display (Standby, Infos unter der
// Uhr, Helligkeit), Zigbee & Bluetooth (Funkstick, MQTT im Netzwerk mit Benutzern).
// Bewusst ohne Bausteine aus dem HA-Frontend, die erst nachgeladen werden müssten – so läuft die Seite
// mit jeder HA-Version. Farben kommen aus dem Theme, dazu das HA-Droid-Blau.

// KI-Anbieter für den Sprachassistenten (Einrichtung in ai_setup.py); speech = kann auch hören und sprechen
const AI_PROVIDERS = {
  gemini: { name: "Google Gemini", key: "aistudio.google.com/apikey", speech: true },
  openai: { name: "OpenAI (ChatGPT)", key: "platform.openai.com/api-keys", speech: true },
  claude: { name: "Claude (Anthropic)", key: "console.anthropic.com/settings/keys", speech: false },
  openrouter: { name: "OpenRouter", key: "openrouter.ai/keys", speech: false },
  mistral: { name: "Mistral", key: "console.mistral.ai/api-keys", speech: false },
};
const PIPELINE_NAME = "HA-Droid", PIPELINE_OLD = "HA-Pocket";   // Name vor 0.1.119

const LANGS = ["pt", "es", "fr", "it", "nl"];   // dazu Deutsch und Englisch hier im Code
const lang = (hass) => { const l = (hass?.language || "en").split("-")[0]; return l === "de" || LANGS.includes(l) ? l : "en"; };
async function loadLang(l) {
  let own = {};
  try { const r = await fetch(new URL(`./lang/${l}.json${new URL(import.meta.url).search}`, import.meta.url)); if (r.ok) own = await r.json(); } catch (e) { /* dann englisch */ }
  const merge = (en, x) => {
    if (typeof en === "function") return typeof x === "string" ? (n) => x.replace("{n}", () => n) : en;
    if (Array.isArray(en)) return Array.isArray(x) && x.length === en.length ? x : en;
    if (typeof en === "object") return Object.fromEntries(Object.entries(en).map(([k, v]) => [k, merge(v, x?.[k])]));
    return typeof x === "string" ? x : en;
  };
  TEXT[l] = merge(TEXT.en, own);
}

const TEXT = {
  de: {
    tabs: { overview: "Übersicht", display: "Bildschirm", voice: "Sprache", clock: "Wecker & Timer", devices: "Verbindungen", battery: "Akku", backup: "Backup", remote: "Fernzugriff", system: "Erweitert" }, tools: "Werkzeuge",
    open: "Öffnen", view: "Ansehen", perDay2: "Durchschnitt pro Tag", adv: "Erweitert", wwAddHead: "Weckwort hinzufügen",
    idle: "Wenn niemand ihn berührt", idleHint: "Gilt im Vollbild.", idleDo: { device: "Wie am Gerät eingestellt", bright: "Bleibt hell", standby: "Geht in den Standby" },
    parts: "Hören, Antworten und Sprechen einzeln wählen", partsHint: "In Home Assistant unter Einstellungen → Sprachassistenten den Assistenten „{n}“ antippen.",
    nStick: "Der Zigbee-Funkstick ist getrennt.", nHeat: "Der Akku ist zu warm.",
    where: "Hier stellst du dieses Gerät und die App HA-Droid ein. Lampen, Räume, Automationen und Benutzer findest du in den Einstellungen von Home Assistant.", whereGo: "Allgemeine HA-Einstellungen", full: "Vollbild (Wandpanel)", fullHint: "Home Assistant füllt den ganzen Bildschirm, ohne Leisten. Verlassen mit dem runden Knopf unten rechts.", advHint: "Selten nötig. Die Knöpfe öffnen etwas in der App am Gerät.", stopHa: "Home Assistant stoppen", stopHint: "Alles ist aus, bis du am Gerät wieder auf „Start“ tippst. Neu starten geht unter Einstellungen → System.", stopAsk: "Home Assistant stoppen? Automationen, Zigbee und der Zugriff von anderen Geräten sind dann aus. Einschalten geht nur am Gerät selbst: HA-Droid öffnen, „Start“.", stopping: "Home Assistant wird beendet", opened: "Am Gerät geöffnet", notOpen: "Öffne zuerst HA-Droid am Gerät und lass den Bildschirm an", z2mOpen: "Zigbee2MQTT öffnen", flash: "Funkstick flashen", acts: {"background": "Hintergrundbetrieb erlauben", "log": "Protokoll ansehen", "diagnose": "Diagnose teilen", "help": "Hilfe"},
    sub: "Home Assistant auf diesem Gerät",
    ok: "Alles in Ordnung", upd: "Update verfügbar", off: "App antwortet nicht", noStick: "Zigbee-Funkstick getrennt",
    battery: "Akku", charging: "lädt", discharging: "auf Akku", free: "Freier Speicher",
    written: "Heute geschrieben", stick: "Zigbee-Funkstick", connected: "Verbunden", disconnected: "Getrennt",
    screenTile: "Bildschirm", on: "An", offS: "Aus", standbyS: "Standby",
    updCore: "Der Motor: Automationen, Geräte, Verlauf", updApp: "Unsere App drumherum: Bildschirm, Sprache, Akku", updZ2m: "Verbindet deine Zigbee-Geräte", autoUpd: "Home Assistant nachts selbst aktualisieren", autoUpdHint: "Nur Home Assistant, nicht die App. Einmal pro Nacht um {t}, immer mit Backup vorher. Es steht dann einige Minuten still.", autoUpdStates: {"ok": "Nichts zu tun", "tonight": "{v} kommt heute Nacht", "wait": "{v} wartet auf die erste Korrektur", "battery": "{v} wartet: Gerät ans Ladegerät", "heat": "{v} wartet: Akku zu warm", "space": "{v} wartet: 4 GB freier Speicher nötig", "failed": "{v} hat nicht geklappt, weiter mit der nächsten Version"},
    svc: "Nützliche Dienste", svcHint: "Kostenlos und ohne Konto. Entfernen: Einstellungen → Geräte & Dienste.", svcAsk: "Diese Dienste gleich einrichten?", svcAskHint: "Ort, Land und Sprache sind schon bekannt. Ein Tipp genügt, alles ist kostenlos und ohne Konto.", svcAdd: "Einrichten", svcWait: "Wird eingerichtet …", svcFailed: "Nicht geklappt: {s}. Ist das Gerät im Internet?", svcNet: "Braucht Internet. Der Wetterdienst bekommt den ungefähren Standort, die Nachrichten nur Land und Sprache.", svcList: {"weather": ["Wetter fragen", "„Wie ist das Wetter?“, „Regnet es morgen?“ (Met.no, weltweit)"], "holiday": ["Feiertage", "Kalender deines Landes. „Ist morgen Feiertag?“"], "news": ["Nachrichten", "„Was sind die Nachrichten?“ liest fünf Schlagzeilen vor (Google News)"], "web": ["Wissen und Radio", "„Wer war Goethe?“, „Was sind 50 Dollar in Euro?“, „Spiel Radio Eins“ (Wikipedia, EZB-Kurse, Radio Browser)"], "planner": ["Kalender und Aufgaben", "Liegen auf diesem Gerät"], "omie": ["Strompreis (OMIE)", "Börsenpreis je Viertelstunde, nur bei dynamischem Tarif sinnvoll"], "workday": ["Arbeitstag", "Für Automationen nur an Werktagen"], "gdacs": ["Katastrophen (GDACS)", "Schwere Erdbeben, Fluten und Stürme im Umkreis von 500 km"]},
    add: "Geräte hinzufügen", addHint: "Marke antippen, den Rest fragt Home Assistant ab. Viele Geräte müssen vorher in der App des Herstellers im WLAN sein.", addGo: "Gerät hinzufügen", addFound: "In deinem Netz gefunden", addFoundSee: "Ansehen", addSearch: "Marke oder Gerät suchen", addPop: "Beliebt", addAll: "Alle", addNone: "Nichts gefunden. Steht ein Zigbee- oder Matter-Zeichen auf dem Gerät? Dann geht es auch ohne die Marke: nach „Matter“ suchen oder über den Zigbee-Funkstick.", addLocal: "im eigenen Netz", addCloud: "über das Internet", addZigbee: "Zigbee: über den Zigbee-Funkstick", addBack: "Zurück", addDone: "Fertig", addZbHint: "Dieses Gerät funkt mit Zigbee: hier den Funkstick verbinden und in Zigbee2MQTT anlernen",
    wz: "Einrichtungs-Assistent", wzHint: "Dienste, Geräte, Zigbee, Sprache, Akku, Backup, Wandpanel und Fernzugriff, Schritt für Schritt.", wzResume: "Weiter bei Schritt {i} von {n}", wzStep: "Schritt {i} von {n}", wzStart: "Starten", wzOpt: "Alles ist freiwillig.", wzNext: "Weiter", wzEnd: "Beenden", wzEndTip: "Den Assistenten findest du unter „Übersicht“ wieder", vtListen: "Ich höre zu … frag zum Beispiel „Wie spät ist es?“", vtHeard: "Verstanden: „{x}“", vtAnswer: "Antwort: {x}", vtNoText: "Nichts verstanden. Sprich näher am Gerät und etwas langsamer.", vtNothing: "Nichts gehört. Darf HA-Droid das Mikrofon benutzen, und ist die App auf dem Gerät offen?", vtError: "Das ging schief ({x}).",
    updates: "Updates", installed: "installiert", current: "aktuell", running: "läuft …",
    appNote: "Das App-Update muss am Gerät einmal bestätigt werden.",
    check: "Nach Updates suchen",
    previewHint: "So sieht der Standby aus – in echt deutlich dunkler. Antippen weckt den Bildschirm.",
    standby: "Standby",
    standbyHint: "„Jetzt in den Standby“ geht immer, solange HA-Droid offen ist. Der Bildschirm wird schwarz und ganz dunkel, bleibt aber wach für Berührungen.",
    after: "… nach Minuten ohne Berührung", style: "Anzeige im Standby",
    black: "Nur schwarz", clock: "Gedimmte Uhr", date: "Datum unter der Uhr", font: "Schriftart der Uhr", fontHint: "Die Schriften dieses Geräts. Auf einem anderen Gerät kann die Vorschau abweichen.", fonts: {"sans-serif-thin": "Dünn (Standard)", "sans-serif": "Normal", "sans-serif-light": "Leicht", "sans-serif-medium": "Kräftig", "sans-serif-black": "Fett", "sans-serif-condensed": "Schmal", "sans-serif-condensed-light": "Schmal, leicht", "serif": "Klassisch (Serifen)", "monospace": "Gleich breit", "serif-monospace": "Schreibmaschine", "casual": "Locker", "cursive": "Handschrift"},
    dim: "Helligkeit im Standby", dimHint: "1 % ist das Dunkelste. Heller braucht mehr Strom und wärmt das Gerät.", size: "Größe der Uhr", sizeHint: "Datum und Infos wachsen mit. Größer als der Bildschirm wird sie nie.", now: "Jetzt in den Standby", nowFail: "HA-Droid ist auf dem Gerät gerade nicht offen",
    infos: "Infos unter der Uhr",
    infosHint: "Bis zu drei Einträge. Die Beschriftung ist frei wählbar – ohne Beschriftung steht nur der Wert da.",
    entity: "Eintrag suchen (Name oder ID)", label: "Beschriftung", remove: "Entfernen", unknown: "Diesen Eintrag gibt es nicht",
    screen: "Bildschirm", screenOn: "Bildschirm eingeschaltet", brightness: "Helligkeit im Vollbild", brightAuto: "Wie am Gerät", brightDev: "wie am Gerät", 
    stickHint: "Der ESP32-C6 ist per Bluetooth mit diesem Gerät verbunden. Neue Geräte lernst du in Zigbee2MQTT an.",
    restart: "Zigbee2MQTT neu starten",
    mqtt: "MQTT im Netzwerk",
    mqttHint: "Der eingebaute MQTT-Server ist normalerweise nur für dieses Gerät da. Eingeschaltet erreichen ihn auch andere Geräte im WLAN – nur mit Benutzer und Passwort.",
    mqttAllow: "MQTT im Netzwerk erlauben", mqttAddr: "Adresse für andere Geräte", port: "Port 1883", noWifi: "kein WLAN",
    users: "Benutzer", noUsers: "Noch kein Benutzer angelegt.", user: "Benutzername", pass: "Passwort (mind. 8 Zeichen)", addUser: "Benutzer speichern",
    mqttNeed: "Der MQTT-Server gehört zu Zigbee. Richte zuerst Zigbee ein (oben: „Funkstick flashen“).",
    saved: "Gespeichert", failed: "Das hat nicht geklappt", sent: "Erledigt",
    wake: "Weckwort",
    wakeHint: "Das Gerät hört auf ein Weckwort – direkt auf dem Gerät, ohne Internet. Es wird nichts aufgezeichnet oder gesendet.",
    wakeOn: "Auf das Weckwort hören", wakeModel: "Weckwort", wakeSens: "Empfindlichkeit",
    sens: { strict: "Streng", normal: "Normal", high: "Empfindlich", max: "Sehr empfindlich" },
    sensHint: "Empfindlicher heißt: Das Gerät reagiert leichter, aber auch öfter aus Versehen.",
    wakeDo: "Beim Weckwort", wakeBeep: "Kurzer Ton", wakeScreen: "Bildschirm wecken (beendet auch den Standby)",
    wakeState: "Zustand", wakeLast: "Zuletzt erkannt", never: "noch nie",
    anim: "Animation", animHint: "Läuft auf dem Bildschirm, sobald das Weckwort erkannt wird – wenn HA-Droid am Gerät im Vordergrund ist (zum Beispiel im Vollbild). Antippen schließt sie.",
    animKind: "Was soll laufen?", animNone: "Nichts", animEclipse: "Eclipse", animCustom: "Eigene Datei",
    animFile: "Eigene Datei", animPick: "Datei wählen …", animTypes: "GIF, WebP, PNG, JPG, MP4 oder WebM, höchstens 15 MB. Videos laufen ohne Ton in Schleife.",
    animNoFile: "noch keine hochgeladen", animRemove: "Entfernen", animTest: "Animation jetzt zeigen",
    animUploading: "Lade hoch …", animUploaded: "Hochgeladen", animHidden: "Am Gerät ist HA-Droid gerade nicht im Vordergrund – dort einmal öffnen.",
    animShown: "Läuft jetzt am Gerät",
    ownWake: "Eigenes Weckwort", ownWakeHint: "Ein microWakeWord-Modell: die .tflite-Datei und die .json dazu zusammen auswählen – fertige gibt es zum Beispiel bei ESPHome, eigene lassen sich trainieren.",
    ownWakePick: "Hochladen …", ownWakeNone: "noch keins hochgeladen", ownWakeUploaded: "Weckwort hochgeladen und ausgewählt",
    lv: "Lokal", lvHint: "Hören und Sprechen direkt auf dem Gerät. Was du einschaltest, wird einmal geladen und steht danach zur Wahl. Antworten kann „Home Assistant“ selbst, ganz ohne KI.",
    lvLang: "Sprache", lvLangHint: "Wie in Home Assistant eingestellt", lvPart: { tinyasr: "Hören: TinyASR", fastconformer: "Hören: FastConformer", piper: "Sprechen: Piper-Stimme", phone: "Sprechen: Stimme des Geräts" },
    lvVoice: "Piper-Stimme", lvVoiceHint: "Jede Stimme hat ihre eigene Lizenz, manche nur für private Nutzung", lvNot: "Gibt es für diese Sprache nicht", lvReady: "Bereit", lvLoad: "Lädt … {p} %", lvLoad0: "Lädt …", lvWait: "Wartet …", lvSize: "Download etwa {n} MB", lvNoSize: "Kein Download",
    lvWarn: { both: "Für deine Sprache gibt es weder eine lokale Spracherkennung noch eine lokale Stimme. Der Sprachassistent funktioniert auf diesem Gerät nur mit einem Online-Anbieter.", stt: "Für deine Sprache gibt es keine lokale Spracherkennung. Zum Hören brauchst du einen Online-Anbieter.", tts: "Für deine Sprache gibt es keine lokale Stimme. Zum Sprechen brauchst du einen Online-Anbieter." },
    ai: "Internet", aiHint: "Wohin deine Frage geht. Anbieter wählen, API-Schlüssel einfügen, Modell aussuchen – HA-Droid richtet den Rest in Home Assistant ein und nutzt ihn als Assistenten „HA-Droid“. Der Schlüssel bleibt in deinem Home Assistant.",
    aiProvider: "Anbieter", aiKey: "API-Schlüssel", aiKeyKeep: "eingerichtet – leer lassen, um den vorhandenen zu nutzen",
    aiKeyWhere: "Schlüssel gibt es bei", aiModel: "Modell", aiLoad: "Modelle laden", aiLoading: "Frage Modelle ab …",
    aiSetup: "Einrichten", aiWorking: "Richte ein … beim ersten Mal kann das ein paar Minuten dauern", aiDone: "Fertig – der Assistent „HA-Droid“ ist eingestellt",
    aiRecommended: "empfohlen", aiCurrent: "aktuell",
    aiNoSpeech: "Dieser Anbieter kann nicht hören und sprechen. Dafür zusätzlich Google Gemini oder OpenAI einrichten.",
    
    aiNeedStt: "Zum Hören fehlt noch etwas: richte oben „Lokal“ oder Google Gemini oder OpenAI ein.",
    aiNoPipe: "Noch nicht eingerichtet.", aiCount: "{n} Modelle gefunden",
    cAlarms: "Wecker", cAlarmsHint: "Klingelt auf diesem Gerät – auch ohne Internet und wenn Home Assistant gerade neu startet. Ohne Wochentage klingelt ein Wecker einmal und schaltet sich dann aus.",
    cAdd: "Wecker hinzufügen", cNone: "Noch kein Wecker.", cLabel: "Name (optional)", cNext: "Nächster Wecker", cNoNext: "keiner geplant",
    cDays: ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"], cOnce: "einmalig",
    cRing: "Klingeln", cSound: "Ton", cSoundAlarm: "Weckton", cSoundBeep: "Piepen",
    cTone: "Melodie", cToneHint: "Die Töne dieses Geräts. Mit „Testen“ anhören.", cToneDef: "Wie in Android eingestellt", cToneAlarm: "Wecktöne", cToneRing: "Klingeltöne",
    cRamp: "Langsam lauter werden", cRampHint: "Startet leise und wird in dieser Zeit voll laut.", cRampOff: "sofort laut",
    cVol: "Lautstärke", cSnooze: "Schlummern (Minuten)",
    cTest: "Probe (8 s)", cStop: "Klingeln stoppen", cRinging: "Klingelt gerade: {t}", cSnoozeUntil: "Schlummert bis {t}",
    cTimers: "Timer", cTimersHint: "Per Sprache: „Stell einen Timer auf 5 Minuten“, „Wie lange läuft der Timer noch?“, „Brich den Timer ab“. Braucht den Sprachassistenten.",
    cShow: "Laufende Timer oben im Bild zeigen", cTimerSound: "Ton, wenn ein Timer abläuft", cNoTimers: "Gerade läuft kein Timer.",
    cTestTimer: "Timer-Ton probieren",
    vm: "Sprachassistent", vmLocal: "Lokal", vmNet: "Internet",
    vmHintLocal: "Hören, Verstehen und Sprechen laufen auf diesem Gerät. Nichts verlässt dein Zuhause.", vmHintNet: "Ein Online-Anbieter hört zu und antwortet. Er versteht freie Fragen, braucht aber Internet und einen Schlüssel.",
    vmStep: { speech: "Hören und Sprechen", mic: "Mikrofon", wake: "Weckwort" }, vmOk: "Bereit", vmTodo: "Noch nicht eingerichtet", vmMic: "Erlaubt", vmNoMic: "Noch nicht erlaubt – Android fragt am Gerät", vmSay: "Sag „{w}“", vmOff: "Aus",
    vmSetup: "Jetzt einrichten", vmSetupMb: "Jetzt einrichten ({n} MB laden)", vmTry: "Ausprobieren", vmBusy: "Wird eingerichtet …", vmDone: "Fertig – probier es aus", vmUse: "in Benutzung", vmIdle: "nicht in Benutzung", vmNeedNet: "Trag unten bei „Internet“ einen Anbieter ein.",
    
    ww: "Mehr Weckwörter", wwHint: "Aus offenen Sammlungen auf GitHub, auch im Format von Dicio (openWakeWord). Fast alle sind auf Englisch trainiert.", wwAll: "Alle Sammlungen", wwSearch: "Suchen, z. B. computer", wwMore: "{n} Weckwörter – tippe, um zu suchen", wwNone: "Nichts gefunden", wwAdd: "Nehmen", wwLoad: "Wird geladen …", wwNoLic: "Lizenz nicht angegeben",
    wwRepo: "Eigene Quelle", wwRepoHint: "GitHub-Repo mit .tflite-Weckwörtern", wwRepoAdd: "Hinzufügen", wwRepoOk: "{n} Weckwörter gefunden",
    ble: "Bluetooth-Sensoren", bleHint: "Das Handy hört Bluetooth-Sensoren in seiner Nähe zu (Thermometer, Tür- und Bewegungsmelder) und reicht sie an Home Assistant weiter. Neue Geräte erscheinen unter Einstellungen → Geräte & Dienste. Geräte, die eine feste Verbindung brauchen, gehen nicht.",
    bleOn: "Sensoren empfangen", bleState: "Zustand", bleRun: "{n} Geräte in den letzten 5 Minuten", bleWait: "startet …", bleOff: "aus",
    bleErr: { no_bluetooth: "Dieses Gerät hat kein Bluetooth LE.", no_permission: "Android muss die Suche erst erlauben (zählt als Standort). HA-Droid am Gerät öffnen und „Immer zulassen“ wählen.", bluetooth_off: "Bluetooth ist am Gerät ausgeschaltet.", location_off: "Der Standort ist am Gerät ausgeschaltet. Android liefert sonst keine Bluetooth-Sensoren.", other: "Die Suche startet nicht: {e}", background: "Für den Betrieb im Hintergrund in den Android-Einstellungen unter HA-Droid → Berechtigungen → Standort „Immer zulassen“ wählen." },
    mot: "Bewegungsmelder (Kamera)", motHint: "Die Frontkamera erkennt, ob sich etwas bewegt – direkt auf dem Gerät. Es werden keine Bilder gespeichert oder gesendet, Home Assistant bekommt nur „Bewegung ja/nein“.",
    motOn: "Bewegungsmelder an", motSens: "Empfindlichkeit", motLevels: ["sehr wenig", "wenig", "normal", "viel", "sehr viel"],
    motWake: "Bei Bewegung aus dem Standby aufwachen", motState: "Zustand", motNow: "Bewegung", motQuiet: "keine Bewegung", motOff: "aus",
    motPerm: "Die App braucht die Kamera-Erlaubnis: einmal HA-Droid am Gerät öffnen und „Erlauben“ tippen.",
    motNoCam: "Dieses Gerät hat keine Kamera.", motErr: "Kamera nicht verfügbar ({e}) – neuer Versuch in einer Minute.",
    ws: { off: "Aus", listening: "Hört zu", nomic: "Mikrofon nicht erlaubt", error: "Fehler", starting: "Startet …" },
    wakeMic: "Das Mikrofon ist noch nicht erlaubt. Öffne HA-Droid einmal am Gerät – Android fragt dann nach der Erlaubnis.",
    voice: "Sprachassistent", voiceHint: "Nach dem Weckwort hört das Gerät deine Frage, gibt sie an den gewählten Assistenten von Home Assistant und spricht die Antwort. Erst ab dem Weckwort verlässt Ton das Gerät – wohin, bestimmt der Assistent (Einstellungen → Sprachassistenten).",
    voiceOn: "Nach dem Weckwort zuhören und antworten", voicePipe: "Assistent", voicePreferred: "Bevorzugter Assistent",
    voiceEnd: "Ende der Frage erkennen", voiceEndHint: "Wie lange nach dem letzten Wort gewartet wird.",
    vad: { default: "Normal", aggressive: "Schnell", relaxed: "Geduldig" },
    voiceState: "Sprachassistent", vs: { off: "Aus", wait: "Verbindet …", idle: "Bereit", listening: "Hört zu", thinking: "Denkt nach", speaking: "Spricht", old: "Braucht eine neuere App" },
    voiceListening: "Das Gerät hört jetzt zu",
    voiceNeedsWake: "Dafür muss „Auf das Weckwort hören“ eingeschaltet sein – nur dann ist das Mikrofon offen.",
    voiceTap: "Unter der Animation steht, was verstanden wurde und was geantwortet wird. Antippen bricht ab; mit dem Weckwort lässt sich eine Antwort auch per Stimme unterbrechen.",
    voiceVol: "Lautstärke", voiceVolHint: "Für Töne und Antworten. Danach gilt wieder die Lautstärke des Geräts.", voiceVolDevice: "Wie am Gerät",
    heat: "Hitzeschutz",
    heatHint: "HA-Droid misst alle 10 Sekunden die Akkutemperatur und greift in Stufen ein. Ist der Akku wieder auf 40 °C, läuft alles von selbst weiter.",
    heatSteps: ["42 °C: Hinweis", "45 °C: Laden stoppen (braucht den Akkuschutz mit Steckdose oben)", "48 °C für 1 min: Weckwort, Kamera und ESPHome pausieren", "50 °C für 20 s: Alarm, danach pausiert auch Home Assistant"],
    heatOn: "Hitzeschutz einschalten", heatNow: "Temperatur jetzt",
    heatState: { ok: "Alles in Ordnung", warm: "Der Akku ist warm", hot: "Heiß – das Laden ist gestoppt", rest: "Sehr heiß – Teile pausieren", alarm: "Zu heiß – Alarm!" },
    heatNoPlug: "Ohne Steckdose kann HA-Droid das Laden nicht stoppen, nur warnen.",
    ha: "Alarm bei 50 °C", haHint: "Dieses Gerät klingelt laut, ebenso alle Handys mit der App „Home Assistant“, auch wenn sie lautlos sind. Dazu kannst du Sirenen, Lautsprecher und blinkende Lichter wählen.",
    haPhones: "Handys mit der App", haNoPhone: "Noch kein Handy verbunden: App „Home Assistant“ installieren, anmelden und Benachrichtigungen erlauben.",
    haNone: "Keine Sirenen, Lautsprecher oder Lichter gefunden.", haTest: "Probealarm (10 s)", haTestHint: "Laut! Löst alles aus, was oben gewählt ist.", haStop: "Alarm stoppen", haTested: "Probealarm läuft",
    haNote: "Der Alarm ersetzt keinen Rauchmelder: Brennt das Gerät schon, kann es niemanden mehr warnen.",
    guard: "Akkuschutz",
    guardHint: "Ein Gerät, das dauerhaft am Ladegerät hängt, steht ständig bei 100 % – das lässt den Akku schnell altern und kann ihn aufblähen. Mit einer schaltbaren Steckdose oder einem USB-Relais am Ladegerät lädt HA-Droid nur noch zwischen zwei Grenzen.",
    guardOn: "Akkuschutz einschalten", guardEntity: "Steckdose am Ladegerät", guardSearch: "Schalter suchen (Name oder ID)",
    guardLow: "Laden ab", guardHigh: "Laden bis", guardSave: "Speichern",
    guardNow: "Akku jetzt", guardSwitch: "Steckdose",
    quiet: "In diesen Zeiten nie laden", quietHint: "Zum Beispiel, während du schläfst. In den zwei Stunden davor lädt das Gerät bis zur oberen Grenze.", quietAdd: "Zeit hinzufügen", quietFrom: "von", quietTo: "bis", quietSos: "Im Notfall trotzdem laden", quietSosHint: "Bei 10 % lädt es bis 20 %. Ohne das kann das Gerät ausgehen: Dann laufen Home Assistant und Wecker nicht mehr, und die Steckdose muss von Hand eingeschaltet werden.", quietNeed: "Braucht den Akkuschutz mit Steckdose oben.",
    phase: { quiet: "Ruhezeit: lädt nicht bis {u}", emergency: "Ruhezeit, aber Akku fast leer: lädt bis 20 %", prepare: "Lädt vor der Ruhezeit noch auf", off: "Akkuschutz ist aus", charging: "Lädt bis zur oberen Grenze", discharging: "Läuft auf Akku bis zur unteren Grenze",
             heat: "Zu heiß – lädt erst wieder, wenn der Akku abgekühlt ist", holding: "Wartet", failsafe: "Akkustand unbekannt – zur Sicherheit wird geladen" },
    problem: { switch_unavailable: "Die Steckdose ist gerade nicht erreichbar.",
               on_not_charging: "Die Steckdose ist an, aber das Gerät lädt nicht. Ist es die richtige Steckdose?",
               off_still_charging: "Die Steckdose ist aus, aber das Gerät lädt weiter. Hängt das Ladegerät woanders?" },
    guardNote: "Sicherheit: Ist der Akkustand unbekannt oder die App nicht erreichbar, wird die Steckdose eingeschaltet. Manche Geräte haben zusätzlich einen eigenen Ladeschutz (z. B. Laden nur bis 60 %) – dann liegt die obere Grenze am besten darunter.",
    missing: "Die HA-Droid-App antwortet nicht. Läuft Home Assistant in HA-Droid?",
    esp: "ESPHome Builder",
    espHint: "Eigene Geräte mit ESP32 bauen – direkt auf diesem Gerät, ohne PC. Beim ersten Einschalten lädt HA-Droid ESPHome herunter (etwa 260 MB), beim ersten Bauen holt ESPHome noch seine Werkzeuge (einige hundert MB). Bauen dauert auf einem Handy ein paar Minuten und braucht viel Arbeitsspeicher – ausschalten, wenn du ihn nicht brauchst.",
    espOn: "ESPHome Builder einschalten", espState: "Zustand",
    espStates: { off: "Aus", installing: "Wird eingerichtet", starting: "Startet …", running: "Läuft", error: "Problem" },
    espOpen: "ESPHome öffnen",
    espOpenHint: "Die Oberfläche von ESPHome öffnet sich in der App am Gerät.",
    espRam: (mb) => `Das Gerät hat ${mb} MB Arbeitsspeicher – Bauen kann knapp werden.`,
    espBuilds: "Per USB flashen",
    espFlashHint: "Das erste Mal kommt die Firmware per Kabel auf den ESP, danach geht es in ESPHome drahtlos („Install“ → „Wirelessly“). In ESPHome zuerst „Install“ → „Manual download“ wählen, dann hier den ESP32-C6 per USB-C anstecken und „Flashen“ drücken. Geht bisher nur mit dem ESP32-C6.",
    espNoBuilds: "Noch keine fertige Firmware. In ESPHome ein Gerät anlegen und bauen.",
    espFlash: "Flashen", espFlashAsk: (n) => `„${n}“ auf den angesteckten ESP32-C6 schreiben? Was bisher darauf war, wird überschrieben.`,
    espFlashing: "Flashen läuft – den Fortschritt zeigt das Protokoll in der HA-Droid-App.",
    wear: "Speicher schonen", wearHint: "Weniger Schreiben verlängert die Lebensdauer des Gerätespeichers – wichtig für Geräte, die jahrelang durchlaufen.",
    wearCommit: "Datenbank schreiben alle", wearCommitHint: "Home Assistant schreibt normal alle 5 Sekunden. Länger heißt weniger Schreiben; bei einem Absturz fehlt im Verlauf höchstens, was seit dem letzten Schreiben dazukam. Automationen und Einstellungen betrifft das nicht.",
    wearStd: "(Standard)", wearQuiet: "Harmlose Meldungen ausblenden", wearQuietHint: "Meldungen, die ohne Root unter Android immer kommen und nichts bedeuten.",
    wearHidden: (n) => `${n} ausgeblendet seit dem Start`,
    wearStates: { warte: "wird gleich übernommen", aktiv: "aktiv", yaml: "in configuration.yaml festgelegt – bleibt so", nicht_moeglich: "bei dieser Home-Assistant-Version nicht möglich" },
    resDel: "Backup löschen", resDelAsk: "Backup vom {d} löschen? Es verschwindet überall, wo es liegt: {w}. Das lässt sich nicht rückgängig machen.", resDeleted: "Backup gelöscht",
    resGo: "Wiederherstellen", resHint: "Ersetzt alle Einstellungen durch die aus dem Backup. Vorher wird der jetzige Stand gesichert. Danach meldest du dich mit dem Benutzer aus dem Backup an.", resNone: "Noch kein Backup da.", resFile: "Datei hinzufügen …", resAsk: "Backup vom {d} wiederherstellen? Die jetzigen Einstellungen werden ersetzt und Home Assistant startet neu. Das dauert ein paar Minuten.", resKey: "Dieses Backup ist verschlüsselt. Verschlüsselungs-Schlüssel:", resBadKey: "Der Schlüssel passt nicht zu diesem Backup", resRun: "Wird wiederhergestellt … Home Assistant startet gleich neu", resAdded: "Hinzugefügt – jetzt in der Liste antippen", resNewer: "braucht Home Assistant {v}",
    bak: "Backup", bakHint: "Sichert Einstellungen, Automationen und Verlauf. HA-Droid macht vor jedem Home-Assistant-Update automatisch eins.",
    bakNow: "Backup jetzt", bakRunning: "Backup läuft …", bakDone: "Backup fertig", bakLast: "Letztes Backup", bakNever: "noch keins",
    
    bakWarn: "Kein Speicherort außerhalb des Geräts. Geht das Gerät verloren oder kaputt, sind alle Einstellungen weg.",
    bakOk: "Backups gehen auch außer Haus – gut so.",
    bakCloud: "Cloud-Speicher", bakCloudHint: "Am einfachsten: OneDrive. Anmelden, erlauben, fertig – Home Assistant bringt alles mit. Danach unter „Backup-Einstellungen“ OneDrive bei den automatischen Backups anhaken.",
    bakOneDrive: "OneDrive einrichten", bakSettings: "Backup-Einstellungen",
    bakSd: "SD-Karte", bakSdHint: "Backups auf eine microSD-Karte im Gerät. Die Karte muss als „tragbarer Speicher“ eingerichtet sein. Nach dem Einlegen Home Assistant einmal neu starten.",
    bakSdApp: "Karte erkannt", bakSdHa: "Home Assistant kann schreiben", bakSdAgent: "Als Speicherort da",
    bakSdOk: "Alles bereit. Unter „Backup-Einstellungen“ die SD-Karte bei den automatischen Backups anhaken.",
    bakSdNoCard: "Die App findet keine SD-Karte. Ist sie als tragbarer Speicher eingerichtet (nicht als interner)?",
    bakSdRestart: "Karte erkannt, aber noch nicht in Home Assistant eingeblendet. Home Assistant einmal neu starten.",
    bakSdRo: "Karte eingeblendet, aber Home Assistant kann nicht darauf schreiben:",
    yes: "ja", no: "nein",
    rem: "Fernzugriff (Tailscale)",
    remHint: "Home Assistant von unterwegs erreichen – über Tailscale, ohne Portfreigabe am Router und ohne Cloud-Abo. Du brauchst ein kostenloses Tailscale-Konto (oder einen eigenen Headscale-Server) und die Tailscale-App auf dem Handy, mit dem du von unterwegs zugreifst. Auf diesem Gerät ist keine Tailscale-App nötig.",
    remOn: "Fernzugriff einschalten", remState: "Zustand",
    remStates: { off: "Aus", installing: "Wird eingerichtet", starting: "Startet …", needs_login: "Anmeldung nötig", running: "Verbunden", error: "Problem" },
    remAddr: "Adresse von unterwegs", remAddrHint: "In der Home-Assistant-App auf dem Handy als zweite Adresse eintragen.",
    remLogin: "Anmelden", remLoginHint: "Ohne Schlüssel bekommst du einen Link: im Browser öffnen, bei Tailscale anmelden und das Gerät bestätigen. Mit einem Schlüssel (Auth-Key aus der Tailscale-Verwaltung) geht es ohne Link.",
    remKey: "Schlüssel (optional)", remLinkOpen: "Anmelde-Link öffnen", remLinkWait: "Anmeldung läuft …",
    remLogout: "Abmelden", remLogoutAsk: "Dieses Gerät bei Tailscale abmelden? Fernzugriff geht dann erst nach erneuter Anmeldung wieder.",
    remAdv: "Einstellungen", remName: "Gerätename im Tailnet", remServer: "Eigener Server (Headscale)", remServerPh: "leer = Tailscale",
    remSave: "Speichern", remSaved: "Gespeichert – gilt bei der nächsten Anmeldung",
    remSafe: "Aus dem Tailnet erreichbar ist nur Home Assistant (mit Anmeldung). MQTT, Zigbee2MQTT und ESPHome bleiben gesperrt.",
  },
  en: {
    tabs: { overview: "Overview", display: "Screen", voice: "Voice", clock: "Alarm & timer", devices: "Connections", battery: "Battery", backup: "Backup", remote: "Remote access", system: "Advanced" }, tools: "Tools",
    open: "Open", view: "View", perDay2: "Average per day", adv: "Advanced", wwAddHead: "Add a wake word",
    idle: "When nobody touches it", idleHint: "Applies in full screen.", idleDo: { device: "As set on the phone", bright: "Stays bright", standby: "Goes to standby" },
    parts: "Choose listening, answering and speaking separately", partsHint: "In Home Assistant under Settings → Voice assistants, tap the “{n}” assistant.",
    nStick: "The Zigbee radio is disconnected.", nHeat: "The battery is too hot.",
    where: "This page is about this device and the HA-Droid app. Lights, rooms, automations and users are in the settings of Home Assistant.", whereGo: "General HA settings", full: "Full screen (wall panel)", fullHint: "Home Assistant fills the whole screen, without any bars. Leave it with the round button at the bottom right.", advHint: "Rarely needed. The buttons open something in the app on the device.", stopHa: "Stop Home Assistant", stopHint: "Everything is off until you tap “Start” on the device. To restart, use Settings → System.", stopAsk: "Stop Home Assistant? Automations, Zigbee and access from other devices will be off. It can only be started on the device itself: open HA-Droid, “Start”.", stopping: "Home Assistant is shutting down", opened: "Opened on the device", notOpen: "Open HA-Droid on the device first and keep its screen on", z2mOpen: "Open Zigbee2MQTT", flash: "Flash radio", acts: {"background": "Allow running in the background", "log": "Show log", "diagnose": "Share diagnostics", "help": "Help"},
    sub: "Home Assistant on this device",
    ok: "All good", upd: "Update available", off: "App does not answer", noStick: "Zigbee radio disconnected",
    battery: "Battery", charging: "charging", discharging: "on battery", free: "Free storage",
    written: "Written today", stick: "Zigbee radio", connected: "Connected", disconnected: "Disconnected",
    screenTile: "Screen", on: "On", offS: "Off", standbyS: "Standby",
    updCore: "The engine: automations, devices, history", updApp: "Our app around it: screen, voice, battery", updZ2m: "Connects your Zigbee devices", autoUpd: "Update Home Assistant by itself at night", autoUpdHint: "Only Home Assistant, not the app. Once a night at {t}, always with a backup first. It is down for a few minutes.", autoUpdStates: {"ok": "Nothing to do", "tonight": "{v} comes tonight", "wait": "{v} waits for its first fix", "battery": "{v} waits: plug in the device", "heat": "{v} waits: battery too warm", "space": "{v} waits: needs 4 GB of free storage", "failed": "{v} did not work, trying again with the next version"},
    svc: "Useful services", svcHint: "Free and without an account. To remove one: Settings → Devices & services.", svcAsk: "Set up these services now?", svcAskHint: "Location, country and language are already known. One tap is enough, everything is free and needs no account.", svcAdd: "Set up", svcWait: "Setting up …", svcFailed: "Did not work: {s}. Is the device online?", svcNet: "Needs internet. The weather service gets the approximate location, the news only country and language.", svcList: {"weather": ["Ask about the weather", "“What’s the weather?”, “Will it rain tomorrow?” (Met.no, worldwide)"], "holiday": ["Public holidays", "Calendar for your country. “Is tomorrow a holiday?”"], "news": ["News", "“What’s the news?” reads five headlines aloud (Google News)"], "web": ["Facts and radio", "“Who was Darwin?”, “How much is 50 dollars in euros?”, “Play radio …” (Wikipedia, ECB rates, Radio Browser)"], "planner": ["Calendar and tasks", "Stored on this device"], "omie": ["Electricity price (OMIE)", "Market price per quarter hour, only useful with a dynamic tariff"], "workday": ["Workday", "For automations on working days only"], "gdacs": ["Disasters (GDACS)", "Severe earthquakes, floods and storms within 500 km"]},
    add: "Add devices", addHint: "Tap the brand, and Home Assistant asks for the rest. Many devices first have to join the Wi-Fi in the manufacturer’s app.", addGo: "Add a device", addFound: "Found on your network", addFoundSee: "View", addSearch: "Search brand or device", addPop: "Popular", addAll: "All", addNone: "Nothing found. Is there a Zigbee or Matter logo on the device? Then it works without the brand: search for “Matter” or use the Zigbee radio.", addLocal: "on your own network", addCloud: "over the internet", addZigbee: "Zigbee: through the Zigbee radio", addBack: "Back", addDone: "Done", addZbHint: "This device uses Zigbee: connect the radio here and pair it in Zigbee2MQTT",
    wz: "Setup wizard", wzHint: "Services, devices, Zigbee, voice, battery, backup, wall panel and remote access, step by step.", wzResume: "Continue at step {i} of {n}", wzStep: "Step {i} of {n}", wzStart: "Start", wzOpt: "Everything is optional.", wzNext: "Next", wzEnd: "Finish", wzEndTip: "You find the wizard again under “Overview”", vtListen: "Listening … ask, for example, “What time is it?”", vtHeard: "Understood: “{x}”", vtAnswer: "Answer: {x}", vtNoText: "Nothing understood. Speak closer to the device and a little slower.", vtNothing: "Nothing heard. Is HA-Droid allowed to use the microphone, and is the app open on the device?", vtError: "That went wrong ({x}).",
    updates: "Updates", installed: "installed", current: "up to date", running: "running …",
    appNote: "The app update has to be confirmed once on the device.",
    check: "Check for updates",
    previewHint: "This is what standby looks like – much darker in reality. A tap wakes the screen.",
    standby: "Standby",
    standbyHint: "“Standby now” works whenever HA-Droid is open. The screen turns black and very dim but stays awake for touch.",
    after: "… after minutes without touch", style: "Standby display",
    black: "Black only", clock: "Dimmed clock", date: "Date below the clock", font: "Clock font", fontHint: "The fonts of this phone. On another device the preview can look different.", fonts: {"sans-serif-thin": "Thin (default)", "sans-serif": "Normal", "sans-serif-light": "Light", "sans-serif-medium": "Medium", "sans-serif-black": "Heavy", "sans-serif-condensed": "Narrow", "sans-serif-condensed-light": "Narrow, light", "serif": "Classic (serif)", "monospace": "Monospace", "serif-monospace": "Typewriter", "casual": "Casual", "cursive": "Handwriting"},
    dim: "Brightness in standby mode", dimHint: "1 % is the darkest. Brighter uses more power and warms the device.", size: "Clock size", sizeHint: "Date and info lines scale with it. It never gets wider than the screen.", now: "Standby now", nowFail: "HA-Droid is not open on the device right now",
    infos: "Info below the clock",
    infosHint: "Up to three entities. The label is yours to choose – without a label only the value is shown.",
    entity: "Search entity (name or ID)", label: "Label", remove: "Remove", unknown: "This entity does not exist",
    screen: "Screen", screenOn: "Screen switched on", brightness: "Brightness in full screen", brightAuto: "Same as device", brightDev: "same as device", 
    stickHint: "The ESP32-C6 is linked to this device over Bluetooth. You pair new devices in Zigbee2MQTT.",
    restart: "Restart Zigbee2MQTT",
    mqtt: "MQTT on the network",
    mqttHint: "The built-in MQTT server normally serves only this device. Switched on, other devices on your Wi-Fi can reach it too – only with user and password.",
    mqttAllow: "Allow MQTT on the network", mqttAddr: "Address for other devices", port: "port 1883", noWifi: "no Wi-Fi",
    users: "Users", noUsers: "No user yet.", user: "User name", pass: "Password (8 characters min.)", addUser: "Save user",
    mqttNeed: "The MQTT server belongs to Zigbee. Set up Zigbee first (above: “Flash radio”).",
    saved: "Saved", failed: "That did not work", sent: "Done",
    wake: "Wake word",
    wakeHint: "The device listens for a wake word – on the device itself, without internet. Nothing is recorded or sent.",
    wakeOn: "Listen for the wake word", wakeModel: "Wake word", wakeSens: "Sensitivity",
    sens: { strict: "Strict", normal: "Normal", high: "Sensitive", max: "Very sensitive" },
    sensHint: "More sensitive means the device reacts more easily, but also more often by mistake.",
    wakeDo: "On wake word", wakeBeep: "Short tone", wakeScreen: "Wake the screen (also ends standby)",
    wakeState: "State", wakeLast: "Last heard", never: "never",
    anim: "Animation", animHint: "Plays on the screen as soon as the wake word is heard – when HA-Droid is in the foreground on the device (in full screen, for example). A tap closes it.",
    animKind: "What should play?", animNone: "Nothing", animEclipse: "Eclipse", animCustom: "Own file",
    animFile: "Own file", animPick: "Choose file …", animTypes: "GIF, WebP, PNG, JPG, MP4 or WebM, 15 MB at most. Videos loop without sound.",
    animNoFile: "none uploaded yet", animRemove: "Remove", animTest: "Show animation now",
    animUploading: "Uploading …", animUploaded: "Uploaded", animHidden: "HA-Droid is not in the foreground on the device right now – open it there once.",
    animShown: "Playing on the device now",
    ownWake: "Own wake word", ownWakeHint: "A microWakeWord model: select the .tflite file and its .json together – ready-made ones come from ESPHome, for example, or train your own.",
    ownWakePick: "Upload …", ownWakeNone: "none uploaded yet", ownWakeUploaded: "Wake word uploaded and selected",
    lv: "Local", lvHint: "Listening and speaking right on the device. Whatever you turn on is downloaded once and can then be used. “Home Assistant” itself can answer, without any AI.",
    lvLang: "Language", lvLangHint: "As set in Home Assistant", lvPart: { tinyasr: "Listening: TinyASR", fastconformer: "Listening: FastConformer", piper: "Speaking: Piper voice", phone: "Speaking: device voice" },
    lvVoice: "Piper voice", lvVoiceHint: "Each voice has its own licence, some for private use only", lvNot: "Not available for this language", lvReady: "Ready", lvLoad: "Downloading … {p} %", lvLoad0: "Downloading …", lvWait: "Waiting …", lvSize: "Download about {n} MB", lvNoSize: "No download",
    lvWarn: { both: "There is neither local speech recognition nor a local voice for your language. On this device the voice assistant only works with an online provider.", stt: "There is no local speech recognition for your language. Listening needs an online provider.", tts: "There is no local voice for your language. Speaking needs an online provider." },
    ai: "Internet", aiHint: "Where your question goes. Pick a provider, paste your API key, choose a model – HA-Droid sets up the rest in Home Assistant and uses it as the “HA-Droid” assistant. The key stays in your Home Assistant.",
    aiProvider: "Provider", aiKey: "API key", aiKeyKeep: "set up – leave empty to keep the existing one",
    aiKeyWhere: "Get a key at", aiModel: "Model", aiLoad: "Load models", aiLoading: "Fetching models …",
    aiSetup: "Set up", aiWorking: "Setting up … the first time this can take a few minutes", aiDone: "Done – the “HA-Droid” assistant is set",
    aiRecommended: "recommended", aiCurrent: "current",
    aiNoSpeech: "This provider cannot listen or speak. For that, also set up Google Gemini or OpenAI.",
    
    aiNeedStt: "Listening still needs a provider: set up “Local” above or set up Google Gemini or OpenAI.",
    aiNoPipe: "Not set up yet.", aiCount: "{n} models found",
    cAlarms: "Alarms", cAlarmsHint: "Rings on this device – even without internet and while Home Assistant restarts. An alarm without weekdays rings once and then switches itself off.",
    cAdd: "Add alarm", cNone: "No alarm yet.", cLabel: "Name (optional)", cNext: "Next alarm", cNoNext: "none planned",
    cDays: ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"], cOnce: "once",
    cRing: "Ringing", cSound: "Sound", cSoundAlarm: "Alarm tone", cSoundBeep: "Beeps",
    cTone: "Melody", cToneHint: "The tones of this device. Use the test button to listen.", cToneDef: "As set in Android", cToneAlarm: "Alarm tones", cToneRing: "Ringtones",
    cRamp: "Get louder slowly", cRampHint: "Starts quietly and reaches full volume within this time.", cRampOff: "full volume",
    cVol: "Volume", cSnooze: "Snooze (minutes)",
    cTest: "Try (8 s)", cStop: "Stop ringing", cRinging: "Ringing now: {t}", cSnoozeUntil: "Snoozing until {t}",
    cTimers: "Timers", cTimersHint: "By voice: “Set a timer for 5 minutes”, “How much time is left?”, “Cancel the timer”. Needs the voice assistant.",
    cShow: "Show running timers on screen", cTimerSound: "Sound when a timer ends", cNoTimers: "No timer running.",
    cTestTimer: "Try timer sound",
    vm: "Voice assistant", vmLocal: "Local", vmNet: "Internet",
    vmHintLocal: "Listening, understanding and speaking run on this device. Nothing leaves your home.", vmHintNet: "An online provider listens and answers. It understands free questions, but needs internet and a key.",
    vmStep: { speech: "Listening and speaking", mic: "Microphone", wake: "Wake word" }, vmOk: "Ready", vmTodo: "Not set up yet", vmMic: "Allowed", vmNoMic: "Not allowed yet – Android asks on the device", vmSay: "Say “{w}”", vmOff: "Off",
    vmSetup: "Set up now", vmSetupMb: "Set up now (downloads {n} MB)", vmTry: "Try it", vmBusy: "Setting up …", vmDone: "Done – try it out", vmUse: "in use", vmIdle: "not in use", vmNeedNet: "Enter a provider under “Internet” below.",
    
    ww: "More wake words", wwHint: "From open collections on GitHub, including the format Dicio uses (openWakeWord). Almost all were trained in English.", wwAll: "All collections", wwSearch: "Search, e.g. computer", wwMore: "{n} wake words – type to search", wwNone: "Nothing found", wwAdd: "Use", wwLoad: "Downloading …", wwNoLic: "licence not stated",
    wwRepo: "Your own source", wwRepoHint: "GitHub repository with .tflite wake words", wwRepoAdd: "Add", wwRepoOk: "Found {n} wake words",
    ble: "Bluetooth sensors", bleHint: "The phone listens to Bluetooth sensors near it (thermometers, door and motion sensors) and passes them on to Home Assistant. New devices appear under Settings → Devices & services. Devices that need a permanent connection do not work.",
    bleOn: "Receive sensors", bleState: "State", bleRun: "{n} devices in the last 5 minutes", bleWait: "starting …", bleOff: "off",
    bleErr: { no_bluetooth: "This device has no Bluetooth LE.", no_permission: "Android has to allow scanning first (it counts as location). Open HA-Droid on the device and choose “Allow all the time”.", bluetooth_off: "Bluetooth is turned off on the device.", location_off: "Location is turned off on the device. Without it Android delivers no Bluetooth sensors.", other: "Scanning does not start: {e}", background: "To work in the background, choose “Allow all the time” in the Android settings under HA-Droid → Permissions → Location." },
    mot: "Motion sensor (camera)", motHint: "The front camera detects movement – right on the device. No pictures are stored or sent; Home Assistant only gets “motion yes/no”.",
    motOn: "Motion sensor on", motSens: "Sensitivity", motLevels: ["very low", "low", "normal", "high", "very high"],
    motWake: "Wake from standby on motion", motState: "State", motNow: "Motion", motQuiet: "no motion", motOff: "off",
    motPerm: "The app needs camera permission: open HA-Droid on the device once and tap “Allow”.",
    motNoCam: "This device has no camera.", motErr: "Camera not available ({e}) – trying again in a minute.",
    ws: { off: "Off", listening: "Listening", nomic: "Microphone not allowed", error: "Error", starting: "Starting …" },
    wakeMic: "The microphone is not allowed yet. Open HA-Droid once on the device – Android will then ask for permission.",
    voice: "Voice assistant", voiceHint: "After the wake word the device listens to your question, hands it to the chosen Home Assistant assistant and speaks the answer. Audio only leaves the device after the wake word – where it goes is up to the assistant (Settings → Voice assistants).",
    voiceOn: "Listen and answer after the wake word", voicePipe: "Assistant", voicePreferred: "Preferred assistant",
    voiceEnd: "Finished speaking detection", voiceEndHint: "How long to wait after the last word.",
    vad: { default: "Default", aggressive: "Quick", relaxed: "Patient" },
    voiceState: "Voice assistant", vs: { off: "Off", wait: "Connecting …", idle: "Ready", listening: "Listening", thinking: "Thinking", speaking: "Speaking", old: "Needs a newer app" },
    voiceListening: "The device is listening now",
    voiceNeedsWake: "This needs “Listen for the wake word” switched on – only then is the microphone open.",
    voiceTap: "Below the animation you see what was understood and what is being answered. A tap cancels; saying the wake word interrupts an answer too.",
    voiceVol: "Volume", voiceVolHint: "For tones and answers. Afterwards the device volume applies again.", voiceVolDevice: "As on the device",
    heat: "Heat protection",
    heatHint: "HA-Droid measures the battery temperature every 10 seconds and steps in gradually. Once the battery is back at 40 °C, everything carries on by itself.",
    heatSteps: ["42 °C: notification", "45 °C: stop charging (needs battery protection with a plug above)", "48 °C for 1 min: pause wake word, camera and ESPHome", "50 °C for 20 s: alarm, then Home Assistant pauses too"],
    heatOn: "Enable heat protection", heatNow: "Temperature now",
    heatState: { ok: "All good", warm: "The battery is warm", hot: "Hot – charging is stopped", rest: "Very hot – partly paused", alarm: "Too hot – alarm!" },
    heatNoPlug: "Without a plug, HA-Droid cannot stop charging, only warn you.",
    ha: "Alarm at 50 °C", haHint: "This device rings loudly, and so do all phones with the Home Assistant app, even if they are muted. You can also choose sirens, speakers and flashing lights.",
    haPhones: "Phones with the app", haNoPhone: "No phone connected yet: install the Home Assistant app, sign in and allow notifications.",
    haNone: "No sirens, speakers or lights found.", haTest: "Test alarm (10 s)", haTestHint: "Loud! Sets off everything chosen above.", haStop: "Stop alarm", haTested: "Test alarm is running",
    haNote: "The alarm does not replace a smoke detector: if the device is already burning, it cannot warn anyone.",
    guard: "Battery protection",
    guardHint: "A device that is always on the charger sits at 100 % all the time – that ages the battery quickly and can make it swell. With a switchable plug or USB relay on the charger, HA-Droid only charges between two limits.",
    guardOn: "Enable battery protection", guardEntity: "Plug on the charger", guardSearch: "Search switch (name or ID)",
    guardLow: "Charge from", guardHigh: "Charge up to", guardSave: "Save",
    guardNow: "Battery now", guardSwitch: "Plug",
    quiet: "Never charge at these times", quietHint: "For example while you sleep. In the two hours before, the device charges up to the upper limit.", quietAdd: "Add time", quietFrom: "from", quietTo: "to", quietSos: "Charge anyway in an emergency", quietSosHint: "At 10 % it charges up to 20 %. Without this the device can switch off: Home Assistant and alarms stop, and the plug has to be switched on by hand.", quietNeed: "Needs battery protection with a plug above.",
    phase: { quiet: "Quiet time: not charging until {u}", emergency: "Quiet time, but the battery is almost empty: charging to 20 %", prepare: "Charging up before the quiet time", off: "Battery protection is off", charging: "Charging up to the upper limit", discharging: "Running on battery down to the lower limit",
             heat: "Too hot – charging resumes once the battery has cooled down", holding: "Waiting", failsafe: "Battery level unknown – charging to be safe" },
    problem: { switch_unavailable: "The plug cannot be reached right now.",
               on_not_charging: "The plug is on but the device is not charging. Is it the right plug?",
               off_still_charging: "The plug is off but the device keeps charging. Is the charger plugged in elsewhere?" },
    guardNote: "Safety: if the battery level is unknown or the app cannot be reached, the plug is switched on. Some devices also have their own charge protection (e.g. charging only up to 60 %) – then set the upper limit below that.",
    missing: "The HA-Droid app does not answer. Is Home Assistant running inside HA-Droid?",
    esp: "ESPHome Builder",
    espHint: "Build your own ESP32 devices – right on this device, no PC needed. The first time you switch it on, HA-Droid downloads ESPHome (about 260 MB); the first build fetches ESPHome's tools (a few hundred MB). Building takes a few minutes on a phone and needs a lot of memory – switch it off when you don't need it.",
    espOn: "Switch on ESPHome Builder", espState: "State",
    espStates: { off: "Off", installing: "Setting up", starting: "Starting …", running: "Running", error: "Problem" },
    espOpen: "Open ESPHome",
    espOpenHint: "The ESPHome interface opens in the app on the device.",
    espRam: (mb) => `This device has ${mb} MB of memory – building may be tight.`,
    espBuilds: "Flash via USB",
    espFlashHint: "The first time, the firmware goes onto the ESP by cable; after that ESPHome updates it wirelessly (“Install” → “Wirelessly”). In ESPHome choose “Install” → “Manual download” first, then plug the ESP32-C6 into this device via USB-C and press “Flash”. Only the ESP32-C6 is supported so far.",
    espNoBuilds: "No firmware built yet. Create and build a device in ESPHome.",
    espFlash: "Flash", espFlashAsk: (n) => `Write “${n}” to the connected ESP32-C6? Whatever is on it now will be overwritten.`,
    espFlashing: "Flashing – the HA-Droid app's log shows the progress.",
    wear: "Save storage", wearHint: "Writing less makes the device's storage last longer – important for devices that run for years.",
    wearCommit: "Write database every", wearCommitHint: "Home Assistant normally writes every 5 seconds. Longer means less writing; after a crash, the history only lacks what was added since the last write. Automations and settings are not affected.",
    wearStd: "(default)", wearQuiet: "Hide harmless messages", wearQuietHint: "Messages that always appear on Android without root and mean nothing.",
    wearHidden: (n) => `${n} hidden since start`,
    wearStates: { warte: "applied shortly", aktiv: "active", yaml: "set in configuration.yaml – left as is", nicht_moeglich: "not possible with this Home Assistant version" },
    resDel: "Delete backup", resDelAsk: "Delete the backup from {d}? It is removed everywhere it is stored: {w}. This cannot be undone.", resDeleted: "Backup deleted",
    resGo: "Restore", resHint: "Replaces all settings with the ones from the backup. The current state is saved first. Afterwards you sign in with the user from the backup.", resNone: "No backup yet.", resFile: "Add file …", resAsk: "Restore the backup from {d}? The current settings are replaced and Home Assistant restarts. This takes a few minutes.", resKey: "This backup is encrypted. Encryption key:", resBadKey: "The key does not match this backup", resRun: "Restoring … Home Assistant restarts in a moment", resAdded: "Added – now tap it in the list", resNewer: "needs Home Assistant {v}",
    bak: "Backup", bakHint: "Saves settings, automations and history. HA-Droid makes one automatically before every Home Assistant update.",
    bakNow: "Back up now", bakRunning: "Backing up …", bakDone: "Backup done", bakLast: "Last backup", bakNever: "none yet",
    
    bakWarn: "No location outside this device. If the device is lost or broken, all settings are gone.",
    bakOk: "Backups also leave the house – good.",
    bakCloud: "Cloud storage", bakCloudHint: "Easiest: OneDrive. Sign in, allow, done – Home Assistant brings everything it needs. Then tick OneDrive for automatic backups under “Backup settings”.",
    bakOneDrive: "Set up OneDrive", bakSettings: "Backup settings",
    bakSd: "SD card", bakSdHint: "Backups to a microSD card in the device. The card must be set up as “portable storage”. Restart Home Assistant once after inserting it.",
    bakSdApp: "Card found", bakSdHa: "Home Assistant can write", bakSdAgent: "Offered as location",
    bakSdOk: "All set. Tick the SD card for automatic backups under “Backup settings”.",
    bakSdNoCard: "The app finds no SD card. Is it set up as portable storage (not internal)?",
    bakSdRestart: "Card found, but not yet mounted in Home Assistant. Restart Home Assistant once.",
    bakSdRo: "Card mounted, but Home Assistant can't write to it:",
    yes: "yes", no: "no",
    rem: "Remote access (Tailscale)",
    remHint: "Reach Home Assistant from anywhere – via Tailscale, without opening ports on your router and without a cloud subscription. You need a free Tailscale account (or your own Headscale server) and the Tailscale app on the phone you use when you're away. No Tailscale app is needed on this device.",
    remOn: "Switch on remote access", remState: "State",
    remStates: { off: "Off", installing: "Setting up", starting: "Starting …", needs_login: "Sign-in needed", running: "Connected", error: "Problem" },
    remAddr: "Address when away", remAddrHint: "Add it as a second address in the Home Assistant app on your phone.",
    remLogin: "Sign in", remLoginHint: "Without a key you get a link: open it in a browser, sign in to Tailscale and approve the device. With a key (auth key from the Tailscale admin console) no link is needed.",
    remKey: "Key (optional)", remLinkOpen: "Open sign-in link", remLinkWait: "Signing in …",
    remLogout: "Sign out", remLogoutAsk: "Sign this device out of Tailscale? Remote access only works again after signing in again.",
    remAdv: "Settings", remName: "Device name in the tailnet", remServer: "Own server (Headscale)", remServerPh: "empty = Tailscale",
    remSave: "Save", remSaved: "Saved – applies at the next sign-in",
    remSafe: "Only Home Assistant (with its login) is reachable from the tailnet. MQTT, Zigbee2MQTT and ESPHome stay blocked.",
  },
};

const LOGO = `<svg viewBox="26 8 76 112" aria-hidden="true"><rect x="36" y="13" width="56" height="102" rx="14" fill="#ffffff"/><rect x="41.5" y="18.5" width="45" height="91" rx="9.5" fill="#1e1b4b"/>
<g transform="translate(64 39) scale(0.78)"><rect x="9" y="4" width="6" height="12" rx="1.5" fill="#5eead4"/><path d="M-17 20 H17 V44 Q17 48 13 48 H-13 Q-17 48 -17 44 Z" fill="#ffffff"/><path d="M0 1 L23 21 H-23 Z" fill="#5eead4" stroke="#5eead4" stroke-width="5" stroke-linejoin="round"/><path d="M-5.5 48 V36 Q-5.5 31 0 31 Q5.5 31 5.5 36 V48 Z" fill="#fbbf24"/></g><rect x="55" y="99" width="18" height="3" rx="1.5" fill="#8b86c9"/></svg>`;

const CSS = `
  :host { --hp:#7566f2; --hp-dark:#4a3cc4; display:block; height:100%; overflow:auto; background:var(--primary-background-color);
          color:var(--primary-text-color); font-family:var(--paper-font-body1_-_font-family, Roboto, sans-serif); }
  header { display:flex; align-items:center; gap:4px; min-height:56px; padding:0 8px; line-height:1.2; position:sticky; top:0; z-index:3;
           background:var(--app-header-background-color, var(--primary-color)); color:var(--app-header-text-color, #fff); font-size:20px; }
  main { max-width:900px; margin:0 auto; padding:16px 16px 48px; display:grid; gap:16px; grid-template-columns:minmax(0,1fr); }
  .hero { display:flex; align-items:center; gap:16px; padding:20px; border-radius:20px; color:#fff;
          background:linear-gradient(135deg, var(--hp) 0%, var(--hp-dark) 100%); box-shadow:0 6px 20px rgba(74,60,196,.28); flex-wrap:wrap; }
  .hero svg { width:64px; height:64px; flex:none; }
  .hero h1 { white-space:nowrap; margin:0; font-size:24px; font-weight:600; letter-spacing:.2px; }
  .hero p { margin:2px 0 0; opacity:.9; font-size:14px; }
  .hero .grow { flex:1 1 200px; min-width:0; }
  .pill { display:inline-flex; align-items:center; gap:8px; padding:7px 14px; border-radius:999px; background:rgba(255,255,255,.2); font-size:14px; font-weight:500; white-space:nowrap; }
  .pill::before { content:""; width:9px; height:9px; border-radius:50%; background:#7CFFB2; }
  .pill.warn::before { background:#FFD466; } .pill.bad { background:#b3261e; color:#fff; } .pill.bad::before { background:#fff; }
  nav { display:flex; gap:6px; padding:5px; border-radius:26px; background:var(--card-background-color); border:1px solid var(--divider-color); width:fit-content; max-width:100%; box-sizing:border-box; flex-wrap:wrap; }
  nav button { background:none; color:var(--secondary-text-color); border:none; border-radius:999px; padding:9px 18px; font:inherit; font-weight:500; cursor:pointer; white-space:nowrap; }
  nav button[aria-selected=true] { background:var(--hp); color:#fff; }
  @media (max-width:600px) {
    nav { gap:2px; flex-wrap:nowrap; overflow-x:auto; scrollbar-width:none; width:auto; } nav::-webkit-scrollbar { display:none; }
    nav button { padding:8px 12px; font-size:14px; flex:none; }
    .hero { padding:10px 14px; gap:12px; border-radius:16px; flex-wrap:nowrap; } .hero svg { width:34px; height:34px; }
    .hero .grow { flex:1 0 auto; } .hero h1 { font-size:17px; } .hero p { display:none; } .pill { padding:5px 10px; font-size:13px; min-width:0; flex:0 1 auto; white-space:normal; }
    [data-page=overview] .tiles { grid-template-columns:repeat(2, minmax(0,1fr)); gap:10px; } [data-page=overview] .tile { padding:12px 10px; gap:10px; align-items:flex-start; }
    [data-page=overview] .tile .ic { width:34px; height:34px; } [data-page=overview] .tile b { font-size:17px; }
    header { min-height:48px; font-size:17px; }
  }
  .page { display:none; gap:16px; grid-template-columns:minmax(0,1fr); } .page.on { display:grid; }
  .tiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(190px, 1fr)); gap:12px; }
  .tile { display:flex; gap:12px; align-items:center; padding:14px; border-radius:16px; background:var(--card-background-color); border:1px solid var(--divider-color); min-width:0; }
  .tile .ic { width:42px; height:42px; border-radius:12px; display:grid; place-items:center; flex:none; background:rgba(117,102,242,.14); color:var(--hp); }
  .tile .ic.good { background:rgba(67,160,71,.16); color:#43a047; } .tile .ic.bad { background:rgba(219,68,55,.16); color:#db4437; }
  .tile b { display:block; font-size:20px; font-weight:600; line-height:1.2; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .tile span { display:block; font-size:13px; color:var(--secondary-text-color); line-height:1.3; }
  .tile div { min-width:0; }
  section { background:var(--card-background-color); border:1px solid var(--divider-color); border-radius:16px; padding:18px 20px; }
  h2 { margin:0 0 4px; font-size:18px; font-weight:600; display:flex; align-items:center; gap:8px; }
  h2 ha-icon { color:var(--hp); }
  p.hint { margin:0 0 14px; color:var(--secondary-text-color); font-size:14px; line-height:1.45; }
  .row { display:flex; align-items:center; justify-content:space-between; gap:16px; padding:11px 0; border-top:1px solid var(--divider-color); flex-wrap:wrap; }
  .row.first, .row:first-of-type { border-top:none; }
  .row > span, .row > label:not(.switch) { flex:1 1 200px; min-width:0; }
  .row > span:empty { display:none; } .row > span:empty + * { margin-left:auto; }
  .row small { display:block; color:var(--secondary-text-color); font-size:13px; margin-top:2px; }
  input[type=number], input[type=text], input[type=search], input[type=password] { font:inherit; color:inherit; background:var(--secondary-background-color);
      border:1px solid var(--divider-color); border-radius:10px; padding:10px 12px; min-width:0; box-sizing:border-box; }
  input[type=number] { width:88px; text-align:right; }
  select { font:inherit; color:inherit; background:var(--secondary-background-color); border:1px solid var(--divider-color);
      border-radius:10px; padding:10px 12px; max-width:60%; min-width:0; }
  input:focus-visible { outline:2px solid var(--hp); outline-offset:0; }
  input[type=range] { flex:1 1 220px; accent-color:var(--hp); }
  .mode { display:flex; align-items:center; justify-content:center; gap:16px; margin:6px 0 10px; font-size:17px; }
  .mode b { font-weight:500; color:var(--secondary-text-color); opacity:.6; min-width:84px; } .mode b:first-child { text-align:right; }
  .mode b.on { color:var(--primary-text-color); opacity:1; } .mode .switch i { background:var(--hp); }
  .step { display:flex; align-items:center; gap:10px; }
  .step i { width:10px; height:10px; border-radius:50%; flex:none; background:var(--disabled-text-color, #9e9e9e); } .step i.ok { background:#43a047; }
  section.idle { opacity:.45; filter:grayscale(1); }
  .fold > h2 { cursor:pointer; margin:0; user-select:none; } .fold.open > h2 { margin-bottom:6px; }
  .fold > h2::after { content:""; width:8px; height:8px; flex:none; margin:0 4px 4px auto; border:solid var(--secondary-text-color); border-width:0 2px 2px 0; transform:rotate(45deg); }
  .fold.open > h2::after { transform:rotate(225deg); margin-bottom:-4px; } .use + * { margin-left:0; }
  .fold:not(.open) > :not(h2) { display:none !important; } .fold > h2:focus-visible { outline:2px solid var(--hp); border-radius:6px; }
  .fold > h2:has(.use:not(:empty))::after { margin-left:8px; }
  .sub { border-top:1px solid var(--divider-color); padding-top:14px; margin-top:6px; } .sub > h2 { font-size:16px; font-weight:500; }
  .brands { max-height:min(56vh,520px); overflow-y:auto; margin-top:8px; overscroll-behavior:contain; }
  .brands h3 { position:sticky; top:0; z-index:1; margin:0; padding:10px 0 6px; font-size:13px; font-weight:500; color:var(--secondary-text-color); background:var(--card-background-color); }
  .brands button { display:flex; align-items:center; gap:12px; width:100%; min-height:52px; padding:6px 2px; border:none; border-top:1px solid var(--divider-color); background:none; font:inherit; color:inherit; text-align:start; cursor:pointer; }
  .brands img, .brands i { flex:none; width:32px; height:32px; object-fit:contain; } .brands span { min-width:0; } .brands small { display:block; color:var(--secondary-text-color); font-size:13px; }
  .brands i { display:grid; place-items:center; border-radius:8px; background:var(--secondary-background-color); font-style:normal; font-weight:600; }
  /* Assistent: von jeder Seite nur das Wichtigste */
  main.wiz .page > :not([data-w]), main.wiz [data-w0], main.wiz #sec-net.idle { display:none !important; }
  #wz-nav { position:sticky; bottom:0; z-index:2; display:flex; justify-content:space-between; gap:10px; padding:10px 0 calc(10px + env(safe-area-inset-bottom)); background:var(--primary-background-color); }
  .part { border-top:1px solid var(--divider-color); padding-top:14px; margin-top:12px; }
  h3 { margin:0 0 4px; font-size:16px; font-weight:500; display:flex; align-items:center; gap:8px; } h3 ha-icon { color:var(--hp); }
  .use { text-align:right; } .use.bad { color:var(--error-color); }
  .vm-btns { display:flex; gap:8px; margin-top:12px; } .vm-btns button { flex:1 1 0; min-width:0; }
  .use { margin-left:auto; font-size:13px; font-weight:400; color:var(--secondary-text-color); }
  .switch { position:relative; width:46px; height:26px; flex:none; }
  .switch input { opacity:0; width:100%; height:100%; margin:0; cursor:pointer; position:absolute; z-index:1; }
  .switch i { position:absolute; inset:0; border-radius:13px; background:var(--disabled-text-color, #9e9e9e); transition:background .15s; }
  .switch i::after { content:""; position:absolute; top:3px; left:3px; width:20px; height:20px; border-radius:50%; background:#fff; transition:transform .15s; box-shadow:0 1px 3px rgba(0,0,0,.3); }
  .switch input:checked + i { background:var(--hp); }
  .switch input:checked + i::after { transform:translateX(20px); }
  .switch input:focus-visible + i { outline:2px solid var(--hp); outline-offset:2px; }
  .choice { display:flex; gap:8px; flex-wrap:wrap; }
  .choice label { border:1px solid var(--divider-color); border-radius:999px; padding:8px 16px; cursor:pointer; user-select:none; }
  .choice input { position:absolute; opacity:0; pointer-events:none; }
  .choice label:has(input:checked) { border-color:var(--hp); background:rgba(117,102,242,.12); color:var(--hp); font-weight:500; }
  .choice label:has(input:focus-visible) { outline:2px solid var(--hp); }
  button.act { font:inherit; font-weight:500; border:none; border-radius:999px; padding:9px 18px; cursor:pointer; background:var(--hp); color:#fff; }
  button.act.ghost { background:none; color:var(--hp); border:1px solid var(--hp); }
  button.act:disabled { opacity:.5; cursor:default; }
  button.plain { font:inherit; border:none; background:none; color:var(--secondary-text-color); padding:8px; cursor:pointer; border-radius:8px; }
  .item { display:grid; grid-template-columns:minmax(0,1.6fr) minmax(0,1fr) auto; gap:8px; align-items:center; padding:10px 0; border-top:1px solid var(--divider-color); }
  .item:first-of-type { border-top:none; }
  .item small { grid-column:1 / -1; color:var(--secondary-text-color); min-height:1.2em; font-size:13px; }
  .item small.bad, .bad { color:var(--error-color); }
  @media (max-width:560px) { .item { grid-template-columns:minmax(0,1fr) auto; } .item input.lab { grid-column:1 / -1; grid-row:2; } main { padding:10px 10px 40px; gap:10px; } .page { gap:10px; } section { padding:14px; } }
  .frame { max-width:520px; margin:4px auto 0; padding:12px; border-radius:22px; background:#1f2937; box-shadow:0 8px 24px rgba(0,0,0,.25); }
  .screen { background:#000; border-radius:10px; aspect-ratio:16 / 10; display:flex; flex-direction:column; align-items:center; justify-content:center;
            overflow:hidden; text-align:center; padding:12px; container-type:size; }
  .screen .t { font-size:24cqh; font-weight:200; line-height:1.1; color:#9a9a9a; }
  .screen .d { font-size:5cqh; color:#858585; }
  .screen .l { font-size:4.6cqh; color:#7a7a7a; margin-top:6cqh; line-height:1.5; white-space:pre-line; }
  .upd { display:flex; align-items:center; gap:12px; padding:12px 0; border-top:1px solid var(--divider-color); flex-wrap:wrap; }
  .upd:first-of-type { border-top:none; }
  .upd .grow { flex:1 1 180px; min-width:0; } .upd b { font-weight:500; } .upd small { display:block; color:var(--secondary-text-color); font-size:13px; }
  .good { color:#43a047; }
  .chips { display:flex; gap:8px; flex-wrap:wrap; padding:4px 0 10px; }
  .chip { display:inline-flex; align-items:center; gap:2px; padding:4px 4px 4px 12px; border-radius:999px; background:var(--secondary-background-color); border:1px solid var(--divider-color); font-size:14px; }
  .form { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr) auto; gap:8px; align-items:center; }
  @media (max-width:560px) { .form { grid-template-columns:minmax(0,1fr); } }
  code { background:var(--secondary-background-color); padding:3px 8px; border-radius:6px; font-size:14px; }
  #msg { position:fixed; left:50%; bottom:20px; transform:translateX(-50%); background:var(--primary-text-color); color:var(--primary-background-color);
         padding:9px 18px; border-radius:999px; opacity:0; transition:opacity .2s; pointer-events:none; font-size:14px; max-width:90vw; z-index:5; }
  #msg.on { opacity:.94; }
  [hidden] { display:none !important; }
`;

// „Geräte hinzufügen“: beliebte Marken (Kennungen von Home Assistant) und Namen, unter denen man sie auch sucht
const WIZARD = ["welcome", "add", "devices", "voice", "battery", "backup", "display", "remote"];   // Schritte des Assistenten = Seiten
const POPULAR = ["xiaomi", "shelly", "tuya", "tplink", "philips", "ikea", "aqara", "samsung", "lg", "google", "sonos", "roborock", "switchbot", "broadlink", "reolink", "ring", "daikin", "tado", "netatmo", "matter"];
const ALIAS = { xiaomi: "mi home mijia redmi", tuya: "smart life smartlife", tplink: "kasa tapo", google: "chromecast nest home", amazon: "alexa echo", lg: "thinq webos", samsung: "smartthings tizen", ikea: "tradfri dirigera", roomba: "irobot", broadlink: "rm4 rm mini", androidtv: "android tv google tv" };
const fold = (x) => String(x || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

class HaPocketPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._items = [];
    this._date = true;
    this._ids = null; // Schlüssel der Erweiterung → entity_id
    this._loaded = false;
    this._mqtt = null;
    this._tab = "overview";
  }

  set hass(hass) {
    this._hass = hass;
    // Weitere Sprachen liegen in lang/<sprache>.json; erst laden, dann bauen
    if (!TEXT[lang(hass)]) {
      if (!this._langLoading) { this._langLoading = true; loadLang(lang(hass)).then(() => { this._langLoading = false; this.hass = this._hass; }); }
      return;
    }
    if (!this._built) this._build();
    if (this._menu) this._menu.hass = hass;
    if (!this._loading) { this._loading = true; this._load(); }
    this._sync();
  }
  set narrow(v) { this._narrow = v; if (this._menu) this._menu.narrow = v; }
  set route(_) {}
  set panel(p) {
    this._title = p?.config?.title;
    const el = this._built && this._$("header span:last-child");
    if (el && this._title) el.textContent = this._title;
  }

  get _t() { return TEXT[lang(this._hass)] || TEXT.en; }
  _$(sel) { return this.shadowRoot.querySelector(sel); }
  _all(sel) { return this.shadowRoot.querySelectorAll(sel); }

  _build() {
    this._built = true;
    const t = this._t;
    const sw = (id) => `<label class="switch"><input type="checkbox" id="${id}"><i></i></label>`;
    const tile = (id, icon, label) => `<div class="tile"><div class="ic" id="${id}-ic"><ha-icon icon="${icon}"></ha-icon></div>
      <div><b id="${id}">–</b><span id="${id}-s">${label}</span></div></div>`;
    this.shadowRoot.innerHTML = `<style>${CSS}</style>
      <header><span id="menu"></span><span>${this._title || "HA-Droid"}</span></header>
      <main>
        <div class="hero">${LOGO}<div class="grow"><h1>HA-Droid</h1><p id="sub">${t.sub}</p></div><span class="pill" id="pill">…</span></div>
        <section id="wz-top" hidden>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:10px"><span><b id="wz-n" style="font-weight:500"></b> <small style="color:var(--secondary-text-color);font-size:13px">${t.wzOpt}</small></span><button class="plain" id="wz-end">${t.wzEnd}</button></div>
          <div style="height:6px;border-radius:3px;background:var(--secondary-background-color);margin-top:8px;overflow:hidden"><div id="wz-bar" style="height:100%;border-radius:3px;background:var(--primary-color);transition:width .25s"></div></div>
        </section>
        <nav role="tablist">${Object.entries(t.tabs).map(([k, v]) => `<button role="tab" data-tab="${k}">${v}</button>`).join("")}</nav>

        <div class="page" data-page="overview">
          <section id="notices" hidden></section>
          <section><div class="row first" style="padding-top:0"><span>${t.wz}<small>${t.wzHint}</small></span><button class="act" id="wz-go"></button></div></section>
          <section><p class="hint" style="margin-bottom:10px">${t.where}</p><button class="act ghost" id="where-go">${t.whereGo}</button></section>
          <div class="tiles">
            ${tile("t-bat", "mdi:battery", t.battery)}${tile("t-free", "mdi:harddisk", t.free)}${tile("t-stick", "mdi:zigbee", t.stick)}${tile("t-scr", "mdi:tablet", t.screenTile)}
          </div>
          <section>
            <h2><ha-icon icon="mdi:update"></ha-icon>${t.updates}</h2>
            ${[["core", "Home Assistant", t.updCore], ["app", "HA-Droid", t.updApp], ["z2m", "Zigbee2MQTT", t.updZ2m]].map(([k, n, d]) =>
              `<div class="upd" id="u-${k}-row"><div class="grow"><b>${n}</b><small>${d}</small><small id="u-${k}"></small></div><button class="act" id="u-${k}-b" hidden>${t.view}</button></div>` +
              (k !== "core" ? "" : `<div class="row" id="u-auto-row" hidden style="border-top:none;padding-top:0"><span>${t.autoUpd}<small>${t.autoUpdHint.replace("{t}", "04:10")}</small><small id="u-auto-s" style="color:var(--primary-color)"></small></span>${sw("u-auto")}</div>`)).join("")}
            <div class="upd"><div class="grow"><small id="u-note" hidden>${t.appNote}</small></div><button class="act ghost" id="check">${t.check}</button></div>
          </section>
        </div>

        <div class="page" data-page="display">
          <section data-w>
            <h2><ha-icon icon="mdi:brightness-6"></ha-icon>${t.screen}</h2>
            <div class="row first" data-w0><span>${t.screenOn}</span>${sw("scr")}</div>
            <div class="row"><span>${t.full}<small>${t.fullHint}</small></span>${sw("full")}</div>
            <div class="row" data-w0><label for="bright">${t.brightness}<br><small id="bright-v"></small></label><input type="range" id="bright" min="1" max="100" step="1"></div>
            <div class="row" data-w0><span></span><button class="act ghost" id="bright-auto">${t.brightAuto}</button></div>
          </section>
          <section data-w>
            <h2><ha-icon icon="mdi:sleep"></ha-icon>${t.standby}</h2><p class="hint">${t.standbyHint}</p>
            <div class="frame"><div class="screen"><div class="t" id="pt"></div><div class="d" id="pd"></div><div class="l" id="pl"></div></div></div>
            <p class="hint" style="text-align:center;margin:10px 0 6px">${t.previewHint}</p>
            <div class="row first"><span>${t.idle}<small>${t.idleHint}</small></span><div class="choice">
              ${["device", "bright", "standby"].map((k) => `<label><input type="radio" name="idle" value="${k}"><span>${t.idleDo[k]}</span></label>`).join("")}</div></div>
            <div class="row" id="after-row"><label for="after">${t.after}</label><input type="number" id="after" min="1" max="120" step="1" inputmode="numeric"></div>
            <div class="row"><span>${t.style}</span><div class="choice">
              <label><input type="radio" name="style" value="black"><span>${t.black}</span></label>
              <label><input type="radio" name="style" value="clock"><span>${t.clock}</span></label></div></div>
            <div class="row" data-w0><span>${t.date}</span>${sw("date")}</div>
            <div class="row" data-w0><label for="dim">${t.dim} <b id="dim-v" style="font-weight:500">1 %</b><br><small>${t.dimHint}</small></label><input type="range" id="dim" min="1" max="100" step="1" value="1"></div>
            <div class="row" data-w0><label for="font">${t.font}<br><small>${t.fontHint}</small></label><select id="font" style="max-width:min(200px,45vw)" disabled></select></div>
            <div class="row" data-w0><label for="size">${t.size} <b id="size-v" style="font-weight:500">100 %</b><br><small>${t.sizeHint}</small></label><input type="range" id="size" min="50" max="200" step="10" value="100"></div>
            <div class="row"><span></span><button class="act" id="now">${t.now}</button></div>
          </section>
          <section class="fold">
            <h2 role="button" tabindex="0" aria-expanded="false"><ha-icon icon="mdi:format-list-bulleted"></ha-icon>${t.infos}</h2><p class="hint">${t.infosHint}</p>
            <div id="items"></div><datalist id="all"></datalist>
          </section>
          <section class="fold">
            <h2 role="button" tabindex="0" aria-expanded="false"><ha-icon icon="mdi:motion-sensor"></ha-icon>${t.mot}<span class="use" id="use-motion"></span></h2><p class="hint">${t.motHint}</p>
            <p class="bad" id="mo-msg" hidden></p>
            <div class="row first"><span>${t.motOn}</span>${sw("mo-on")}</div>
            <div class="row"><span>${t.motState}</span><b id="mo-state" style="font-weight:500">–</b></div>
            <div class="row"><span>${t.motSens}</span><div class="choice">
              ${t.motLevels.map((v, i) => `<label><input type="radio" name="mo-sens" value="${i + 1}"><span>${v}</span></label>`).join("")}</div></div>
            <div class="row"><span>${t.motWake}</span>${sw("mo-wake")}</div>
          </section>
        </div>

        <div class="page" data-page="voice">
          <section data-w>
            <h2><ha-icon icon="mdi:account-voice"></ha-icon>${t.vm}</h2>
            <div class="mode"><b id="vm-l">${t.vmLocal}</b>${sw("vm-net")}<b id="vm-n">${t.vmNet}</b></div>
            <p class="hint" id="vm-hint" style="text-align:center"></p>
            <p class="bad" id="vm-warn" hidden></p>
            ${["speech", "mic", "wake"].map((k, i) => `<div class="row${i ? "" : " first"}" style="flex-wrap:nowrap"><span class="step" style="flex:1 1 0"><i id="vm-d-${k}"></i>${t.vmStep[k]}</span><b id="vm-s-${k}" style="font-weight:500;text-align:right;min-width:0;max-width:60%"></b></div>`).join("")}
            <div class="row" data-w0><span>${t.voiceVol}<small>${t.voiceVolHint}</small></span><div class="choice" id="v-vol">
              ${[-1, 20, 40, 60, 80, 100].map((v) =>
                `<label><input type="radio" name="v-vol" value="${v}"><span>${v < 0 ? t.voiceVolDevice : v + " %"}</span></label>`).join("")}</div></div>
            <div class="vm-btns"><button class="act" id="vm-setup" hidden></button><button class="act" id="vm-try" hidden>${t.vmTry}</button></div>
            <p class="hint" id="vm-heard" role="status" hidden style="text-align:center;white-space:pre-line;color:var(--primary-text-color)"></p>
          </section>
          <section class="fold" data-w>
            <h2 role="button" tabindex="0" aria-expanded="false"><ha-icon icon="mdi:microphone-message"></ha-icon>${t.wake}</h2><p class="hint">${t.wakeHint}</p>
            <div class="tiles" style="margin-bottom:8px">
              ${tile("w-state", "mdi:microphone", t.wakeState)}${tile("w-last", "mdi:clock-outline", t.wakeLast)}${tile("v-state", "mdi:account-voice", t.voiceState)}
            </div>
            <p class="bad" id="w-mic" hidden>${t.wakeMic}</p>
            <p class="bad" id="w-err" hidden></p>
            <div class="row first"><span>${t.wakeOn}</span>${sw("w-on")}</div>
            <div class="row"><span>${t.wakeModel}</span><div class="choice" id="w-models"></div></div>
            <div class="row"><span>${t.wakeSens}<small>${t.sensHint}</small></span><div class="choice" id="w-sens">
              ${[["strict", 0.99], ["normal", 0], ["high", 0.9], ["max", 0.8]].map(([k, v]) =>
                `<label><input type="radio" name="w-sens" value="${v}"><span>${t.sens[k]}</span></label>`).join("")}</div></div>
            <div class="row"><span><b style="font-weight:500">${t.wakeDo}</b></span></div>
            <div class="row first"><span>${t.wakeBeep}</span>${sw("w-beep")}</div>
            <div class="row"><span>${t.wakeScreen}</span>${sw("w-wake")}</div>
          <div class="fold sub">
            <h2 role="button" tabindex="0" aria-expanded="false"><ha-icon icon="mdi:plus-circle-outline"></ha-icon>${t.wwAddHead}</h2>
            <div class="row first"><span>${t.ww}<small>${t.wwHint}</small></span></div>
            <div style="display:flex;gap:8px;flex-wrap:wrap"><select id="ww-src" style="flex:1 1 150px;min-width:0"></select><input type="search" id="ww-q" placeholder="${t.wwSearch}" autocomplete="off" spellcheck="false" style="flex:1 1 150px;min-width:0"></div>
            <div id="ww-list"></div>
            <div class="row"><span>${t.wwRepo}<small>${t.wwRepoHint}</small></span><span style="display:flex;gap:8px;flex:1 1 220px;min-width:0"><input type="text" id="ww-repo" placeholder="name/repo" autocapitalize="off" autocomplete="off" spellcheck="false" style="flex:1;min-width:0"><button class="act ghost" id="ww-repo-add">${t.wwRepoAdd}</button></span></div>
            <div id="ww-repos"></div>
            <div class="row"><span>${t.ownWake}<small>${t.ownWakeHint}</small><span id="w-own" style="display:flex;flex-direction:column;gap:4px;margin-top:6px"></span></span>
              <span style="flex:none;display:flex;gap:8px;align-items:center">
                <button class="act ghost" id="w-pick">${t.ownWakePick}</button>
                <input type="file" id="w-input" accept=".tflite,.json" multiple hidden>
              </span></div>
          </div>
          </section>
          <section class="fold" id="sec-local">
            <h2 role="button" tabindex="0" aria-expanded="false"><ha-icon icon="mdi:home-account"></ha-icon>${t.lv}<span class="use" id="use-local"></span></h2><p class="hint">${t.lvHint}</p>
            <p class="bad" id="lv-warn" hidden></p>
            <div class="row first"><span>${t.lvLang}<small>${t.lvLangHint}</small></span><b style="font-weight:500" id="lv-lang"></b></div>
            ${["tinyasr", "fastconformer", "piper", "phone"].map((k) =>
              `<div class="row"><span>${t.lvPart[k]}<small id="lv-s-${k}"></small></span>${sw(`lv-${k}`)}</div>`).join("")}
            <div class="row" id="lv-voice-row" hidden><span>${t.lvVoice}<small>${t.lvVoiceHint}</small></span><select id="lv-voice" style="max-width:260px"></select></div>
            <p class="bad" id="lv-err" hidden></p>
          </section>
          <section class="fold" id="sec-net" data-w>
            <h2 role="button" tabindex="0" aria-expanded="false"><ha-icon icon="mdi:cloud-outline"></ha-icon>${t.ai}<span class="use" id="use-net"></span></h2><p class="hint">${t.aiHint}</p>
            <div class="row first"><span>${t.aiProvider}</span><select id="ai-prov">
              ${Object.entries(AI_PROVIDERS).map(([k, p]) => `<option value="${k}">${p.name}</option>`).join("")}</select></div>
            <div class="row"><span>${t.aiKey}<small id="ai-where"></small></span>
              <input type="password" id="ai-key" autocomplete="off" spellcheck="false" style="flex:0 1 260px"></div>
            <div class="row"><span>${t.aiModel}</span>
              <span style="flex:none;display:flex;gap:8px;align-items:center;flex-wrap:wrap;justify-content:flex-end">
                <select id="ai-model" style="max-width:260px" disabled></select>
                <button class="act ghost" id="ai-load">${t.aiLoad}</button></span></div>
            <p class="hint" id="ai-nospeech" hidden style="margin:8px 0 0">${t.aiNoSpeech}</p>
            <p class="bad" id="ai-need-stt" hidden>${t.aiNeedStt}</p>
            <div class="row"><span></span><button class="act" id="ai-setup" disabled>${t.aiSetup}</button></div>
          </section>
          <section class="fold">
            <h2 role="button" tabindex="0" aria-expanded="false"><ha-icon icon="mdi:tune-variant"></ha-icon>${t.adv}</h2><p class="hint">${t.voiceHint}</p>
            <p class="bad" id="v-need" hidden>${t.voiceNeedsWake}</p>
            <div class="row first"><span>${t.voiceOn}</span>${sw("v-on")}</div>
            <div class="row"><span>${t.voicePipe}<small id="ai-pipe-state"></small></span><select id="v-pipe"></select></div>
            <div class="row"><span>${t.voiceEnd}<small>${t.voiceEndHint}</small></span><div class="choice" id="v-vad">
              ${["aggressive", "default", "relaxed"].map((k) =>
                `<label><input type="radio" name="v-vad" value="${k}"><span>${t.vad[k]}</span></label>`).join("")}</div></div>
            <div class="row"><span>${t.parts}<small id="parts-hint">${t.partsHint.replace("{n}", PIPELINE_NAME)}</small></span><button class="act ghost" id="ha-voice">${t.open}</button></div>
            <p class="hint" style="margin:12px 0 0">${t.voiceTap}</p>
          </section>
          <section class="fold">
            <h2 role="button" tabindex="0" aria-expanded="false"><ha-icon icon="mdi:creation"></ha-icon>${t.anim}</h2><p class="hint">${t.animHint}</p>
            <div class="row first"><span>${t.animKind}</span><div class="choice" id="w-anim">
              ${[["none", t.animNone], ["eclipse", t.animEclipse], ["custom", t.animCustom]].map(([k, v]) =>
                `<label><input type="radio" name="w-anim" value="${k}"><span>${v}</span></label>`).join("")}</div></div>
            <div class="row"><span>${t.animFile}<small id="a-file"></small><small>${t.animTypes}</small></span>
              <span style="flex:none;display:flex;gap:8px;align-items:center">
                <button class="plain" id="a-remove" hidden>${t.animRemove}</button>
                <button class="act ghost" id="a-pick">${t.animPick}</button>
                <input type="file" id="a-input" accept=".gif,.webp,.png,.jpg,.jpeg,.mp4,.webm,image/gif,image/webp,image/png,image/jpeg,video/mp4,video/webm" hidden>
              </span></div>
            <div class="row"><span></span><button class="act" id="a-test">${t.animTest}</button></div>
          </section>
        </div>

        <div class="page" data-page="clock">
          <section>
            <h2><ha-icon icon="mdi:alarm"></ha-icon>${t.cAlarms}</h2><p class="hint">${t.cAlarmsHint}</p>
            <div class="row first"><span>${t.cNext}</span><b id="c-next" style="font-weight:500">–</b></div>
            <div id="c-alarms" style="display:flex;flex-direction:column;gap:10px;margin-top:10px"></div>
            <div class="row"><span></span><button class="act ghost" id="c-add">${t.cAdd}</button></div>
          </section>
          <section>
            <h2><ha-icon icon="mdi:bell-ring-outline"></ha-icon>${t.cRing}</h2>
            <p class="bad" id="c-ringing" hidden></p>
            <div class="row first"><span>${t.cSound}</span><div class="choice">
              <label><input type="radio" name="c-sound" value="alarm"><span>${t.cSoundAlarm}</span></label>
              <label><input type="radio" name="c-sound" value="beep"><span>${t.cSoundBeep}</span></label></div></div>
            <div class="row" id="c-tone-row"><label for="c-tone">${t.cTone}<br><small>${t.cToneHint}</small></label><select id="c-tone" style="max-width:min(200px,45vw)" disabled></select></div>
            <div class="row"><span>${t.cRamp}<small>${t.cRampHint}</small></span><div class="choice">
              ${[0, 15, 30, 60, 120].map((v) => `<label><input type="radio" name="c-ramp" value="${v}"><span>${v ? v + " s" : t.cRampOff}</span></label>`).join("")}</div></div>
            <div class="row"><label for="c-vol">${t.cVol} <span id="c-vol-v"></span></label><input type="range" id="c-vol" min="10" max="100" step="5"></div>
            <div class="row"><label for="c-snooze">${t.cSnooze}</label><input type="number" id="c-snooze" min="1" max="60" step="1" inputmode="numeric"></div>
            <div class="row"><span></span><span style="flex:none;display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end">
              <button class="act ghost" id="c-test">${t.cTest}</button><button class="act" id="c-stop" hidden>${t.cStop}</button></span></div>
          </section>
          <section>
            <h2><ha-icon icon="mdi:timer-outline"></ha-icon>${t.cTimers}</h2><p class="hint">${t.cTimersHint}</p>
            <div id="c-timers" style="display:flex;flex-direction:column;gap:6px"></div>
            <div class="row first"><span>${t.cShow}</span>${sw("c-show")}</div>
            <div class="row"><span>${t.cTimerSound}</span>${sw("c-tsound")}</div>
            <div class="row"><span></span><button class="act ghost" id="c-ttest">${t.cTestTimer}</button></div>
          </section>
        </div>

        <div class="page" data-page="welcome">
          <section data-w>
            <h2><ha-icon icon="mdi:creation"></ha-icon>${t.svcAsk}</h2><p class="hint">${t.svcAskHint}</p>
            <div class="svc"></div>
          </section>
        </div>

        <div class="page" data-page="add">
          <section data-w>
            <h2><ha-icon icon="mdi:plus-circle-outline"></ha-icon>${t.add}</h2><p class="hint">${t.addHint}</p>
            <div id="ad-found" hidden><h3 style="margin:12px 0 2px;font-size:15px">${t.addFound}</h3>
              <div class="row first"><span id="ad-names"></span><button class="act" id="ad-see">${t.addFoundSee}</button></div></div>
            <input type="search" id="ad-q" placeholder="${t.addSearch}" aria-label="${t.addSearch}" style="width:100%;box-sizing:border-box;margin-top:10px">
            <div id="ad-list" class="brands"></div>
            <div class="row" data-w0 style="border-top:none"><span></span><button class="act ghost" id="ad-back">${t.addBack}</button></div>
          </section>
        </div>

        <div class="page" data-page="devices">
          <section>
            <h2><ha-icon icon="mdi:plus-circle-outline"></ha-icon>${t.add}</h2>
            <div class="row first"><span><small style="margin:0">Xiaomi, Shelly, Tuya, TP-Link, Philips Hue …</small></span><button class="act" id="ad-go">${t.addGo}</button></div>
          </section>
          <section data-w>
            <h2><ha-icon icon="mdi:zigbee"></ha-icon>${t.stick}</h2><p class="hint">${t.stickHint}</p>
            <div class="row first"><span id="z-state">–</span><button class="act" data-open="zigbee">${t.z2mOpen}</button></div>
            <div class="row"><button class="act ghost" data-open="flash">${t.flash}</button><button class="act ghost" id="restart">${t.restart}</button></div>
          </section>
          <section class="fold">
            <h2 role="button" tabindex="0" aria-expanded="false"><ha-icon icon="mdi:bluetooth"></ha-icon>${t.ble}<span class="use" id="use-ble"></span></h2><p class="hint">${t.bleHint}</p>
            <p class="bad" id="bl-msg" hidden></p>
            <div class="row first"><span>${t.bleOn}</span>${sw("bl-on")}</div>
            <div class="row"><span>${t.bleState}</span><b id="bl-state" style="font-weight:500">–</b></div>
          </section>
          <section class="fold">
            <h2 role="button" tabindex="0" aria-expanded="false"><ha-icon icon="mdi:lan"></ha-icon>${t.mqtt}<span class="use" id="use-mqtt"></span></h2><p class="hint">${t.mqttHint}</p>
            <p class="bad" id="m-need" hidden>${t.mqttNeed}</p>
            <div id="m-body">
              <div class="row first"><span>${t.mqttAllow}</span>${sw("m-lan")}</div>
              <div class="row" id="m-addr-row"><span>${t.mqttAddr}</span><span id="m-addr" style="flex:0 1 auto"></span></div>
              <div class="row"><span><b style="font-weight:500">${t.users}</b></span></div>
              <div class="chips" id="m-users"></div>
              <form class="form" id="m-form" autocomplete="off">
                <input type="text" id="m-name" placeholder="${t.user}" aria-label="${t.user}" autocomplete="off" maxlength="64">
                <input type="password" id="m-pass" placeholder="${t.pass}" aria-label="${t.pass}" autocomplete="new-password" minlength="8" maxlength="128">
                <button class="act" type="submit">${t.addUser}</button>
              </form>
            </div>
          </section>
          <section class="fold">
            <h2 role="button" tabindex="0" aria-expanded="false"><ha-icon icon="mdi:chip"></ha-icon>${t.esp}<span class="use" id="use-esp"></span></h2><p class="hint">${t.espHint}</p>
            <div class="row first"><span>${t.espOn}</span>${sw("e-on")}</div>
            <div class="row"><span>${t.espState}<small id="e-detail"></small></span><b id="e-state" style="font-weight:500">–</b></div>
            <p class="bad" id="e-ram" hidden></p>
            <div class="row"><span><small id="e-open-hint"></small></span><button class="act" id="e-open">${t.espOpen}</button></div>
            <div class="part">
            <h3><ha-icon icon="mdi:usb"></ha-icon>${t.espBuilds}</h3><p class="hint">${t.espFlashHint}</p>
            <div id="e-builds"></div>
            </div>
          </section>
          <section>
            <h2><ha-icon icon="mdi:creation"></ha-icon>${t.svc}</h2><p class="hint">${t.svcHint}</p>
            <div class="svc"></div>
          </section>
        </div>

        <div class="page" data-page="battery">
          <section data-w>
            <h2><ha-icon icon="mdi:battery-heart-variant"></ha-icon>${t.guard}<span class="use" id="use-guard"></span></h2><p class="hint">${t.guardHint}</p>
            <div class="tiles" style="margin-bottom:8px">
              ${tile("g-level", "mdi:battery", t.guardNow)}${tile("g-sw", "mdi:power-socket-de", t.guardSwitch)}
            </div>
            <p id="g-phase" style="margin:6px 0 2px;font-weight:500"></p>
            <p class="bad" id="g-problem" hidden></p>
            <div class="row first"><span>${t.guardOn}</span>${sw("g-on")}</div>
            <div class="row"><label for="g-entity">${t.guardEntity}</label>
              <input type="search" id="g-entity" list="switches" placeholder="${t.guardSearch}" style="flex:1 1 260px"></div>
            <div class="row"><label for="g-low">${t.guardLow}</label><span style="flex:none"><input type="number" id="g-low" min="5" max="80" step="5" inputmode="numeric"> %</span></div>
            <div class="row"><label for="g-high">${t.guardHigh}</label><span style="flex:none"><input type="number" id="g-high" min="20" max="100" step="5" inputmode="numeric"> %</span></div>
            <div class="row"><span><small id="g-name"></small></span><button class="act" id="g-save">${t.guardSave}</button></div>
            <p class="hint" style="margin:12px 0 0">${t.guardNote}</p>
            <div class="part">
            <h3><ha-icon icon="mdi:sleep"></ha-icon>${t.quiet}</h3><p class="hint">${t.quietHint}</p>
            <p class="bad" id="q-need" hidden>${t.quietNeed}</p>
            <div id="q-list"></div>
            <div class="row"><span></span><button class="act ghost" id="q-add">${t.quietAdd}</button></div>
            <div class="row" id="q-sos-row"><span>${t.quietSos}<small>${t.quietSosHint}</small></span>${sw("q-sos")}</div>
            </div>
            <datalist id="switches"></datalist>
          </section>
          <section>
            <h2><ha-icon icon="mdi:thermometer-alert"></ha-icon>${t.heat}<span class="use" id="use-heat"></span></h2><p class="hint">${t.heatHint}</p>
            <div class="tiles" style="margin-bottom:8px">${tile("h-temp", "mdi:thermometer", t.heatNow)}</div>
            <p id="h-state" style="margin:6px 0 2px;font-weight:500"></p>
            <ul class="hint" style="margin:6px 0 4px;padding-inline-start:20px">${t.heatSteps.map((s) => `<li>${s}</li>`).join("")}</ul>
            <p class="hint" id="h-noplug" hidden>${t.heatNoPlug}</p>
            <div class="row first"><span>${t.heatOn}</span>${sw("h-on")}</div>
            <h3 style="margin:18px 0 4px">${t.ha}</h3><p class="hint">${t.haHint}</p>
            <div class="row first"><span>${t.haPhones}</span><b id="ha-phones" style="flex:none">–</b></div>
            <p class="hint" id="ha-nophone" hidden>${t.haNoPhone}</p>
            <div id="ha-list" style="max-height:264px;overflow-y:auto;margin:6px 0"></div>
            <div class="row"><span><small>${t.haTestHint}</small></span><button class="act" id="ha-test">${t.haTest}</button></div>
            <div class="row" id="ha-stoprow" hidden><span></span><button class="act" id="ha-stop">${t.haStop}</button></div>
            <p class="hint" style="margin:12px 0 0">${t.haNote}</p>
          </section>
        </div>

        <div class="page" data-page="backup">
          <section data-w>
            <h2><ha-icon icon="mdi:backup-restore"></ha-icon>${t.bak}<span class="use" id="use-bak"></span></h2><p class="hint">${t.bakHint}</p>
            <div class="row first"><span>${t.bakLast}</span><b id="b-last" style="font-weight:500">–</b></div>
            <p class="bad" id="b-warn" hidden>${t.bakWarn}</p>
            <p class="hint" id="b-ok" hidden>${t.bakOk}</p>
            <div class="row"><span></span><button class="act" id="b-now">${t.bakNow}</button></div>
            <div class="part" data-w0>
            <h3><ha-icon icon="mdi:history"></ha-icon>${t.resGo}</h3><p class="hint">${t.resHint}</p>
            <div id="b-list"></div>
            <div class="row"><span></span><button class="act ghost" id="b-file">${t.resFile}</button><input type="file" id="b-pick" accept=".tar,application/x-tar" hidden></div>
            </div>
            <div class="part">
            <h3><ha-icon icon="mdi:cloud-upload"></ha-icon>${t.bakCloud}</h3><p class="hint">${t.bakCloudHint}</p>
            <div class="row first"><span></span><span><button class="act" id="b-od">${t.bakOneDrive}</button> <button class="act ghost" id="b-set">${t.bakSettings}</button></span></div>
            </div>
            <div class="part" data-w0>
            <h3><ha-icon icon="mdi:sd"></ha-icon>${t.bakSd}</h3><p class="hint">${t.bakSdHint}</p>
            <div class="row first"><span>${t.bakSdApp}</span><b id="b-sd-app" style="font-weight:500">–</b></div>
            <div class="row"><span>${t.bakSdHa}</span><b id="b-sd-ha" style="font-weight:500">–</b></div>
            <div class="row"><span>${t.bakSdAgent}</span><b id="b-sd-agent" style="font-weight:500">–</b></div>
            <p class="hint" id="b-sd-msg"></p>
            </div>
          </section>
        </div>

        <div class="page" data-page="remote">
          <section data-w>
            <h2><ha-icon icon="mdi:earth"></ha-icon>${t.rem}<span class="use" id="use-rem"></span></h2><p class="hint">${t.remHint}</p>
            <div class="row first"><span>${t.remOn}</span>${sw("r-on")}</div>
            <div class="row"><span>${t.remState}<small id="r-detail"></small></span><b id="r-state" style="font-weight:500">–</b></div>
            <div class="row" id="r-addr-row" hidden><span>${t.remAddr}<small>${t.remAddrHint}</small></span><b id="r-addr" style="font-weight:500;user-select:all"></b></div>
            <p class="hint" id="r-safe" hidden>${t.remSafe}</p>
            <div class="part" id="r-login-box" hidden>
            <h3><ha-icon icon="mdi:login"></ha-icon>${t.remLogin}</h3><p class="hint">${t.remLoginHint}</p>
            <div class="row first"><span><input type="password" id="r-key" placeholder="${t.remKey}" aria-label="${t.remKey}" autocomplete="off" maxlength="200" style="width:100%"></span>
              <button class="act" id="r-login">${t.remLogin}</button></div>
            <div class="row" id="r-link-row" hidden><span><small id="r-link-text"></small></span><a class="act" id="r-link" target="_blank" rel="noopener" href="#">${t.remLinkOpen}</a></div>
            <p class="bad" id="r-err" hidden></p>
            </div>
            <div class="part" data-w0>
            <h3><ha-icon icon="mdi:cog"></ha-icon>${t.remAdv}</h3>            <div class="row first"><span>${t.remName}</span><input type="text" id="r-host" maxlength="63" autocomplete="off" aria-label="${t.remName}"></div>
            <div class="row"><span>${t.remServer}</span><input type="text" id="r-server" maxlength="200" autocomplete="off" placeholder="${t.remServerPh}" aria-label="${t.remServer}"></div>
            <div class="row"><span></span><span><button class="act ghost" id="r-save">${t.remSave}</button> <button class="act ghost" id="r-logout">${t.remLogout}</button></span></div>
            </div>
          </section>
        </div>

        <div class="page" data-page="system">
          <section>
            <h2><ha-icon icon="mdi:harddisk"></ha-icon>${t.wear}<span class="use" id="use-wear"></span></h2><p class="hint">${t.wearHint}</p>
            <div class="row first"><span>${t.written}</span><b id="t-wr" style="font-weight:500">–</b></div>
            <div class="row"><span>${t.perDay2}</span><b id="t-wr-d" style="font-weight:500">–</b></div>
            <div class="row"><span>${t.wearCommit}<small id="wr-state"></small></span><div class="choice" id="wr-commit">
              ${[5, 15, 30, 60, 120, 300].map((v) => `<label><input type="radio" name="wrc" value="${v}"><span>${v > 60 ? v / 60 + " min" : v + " s"}${v === 60 ? " " + t.wearStd : ""}</span></label>`).join("")}</div></div>
            <p class="hint">${t.wearCommitHint}</p>
            <div class="row"><span>${t.wearQuiet}<small id="wr-hidden"></small></span>${sw("wr-quiet")}</div>
            <p class="hint">${t.wearQuietHint}</p>
          </section>
          <section>
            <h2><ha-icon icon="mdi:tools"></ha-icon>${t.tools}</h2><p class="hint">${t.advHint}</p>
            <div style="display:flex;flex-wrap:wrap;gap:10px;margin-bottom:6px">${Object.entries(t.acts).map(([k, v]) => `<button class="act ghost" data-open="${k}">${v}</button>`).join("")}</div>
            <div class="row"><span><small>${t.stopHint}</small></span><button class="act ghost" id="ha-off">${t.stopHa}</button></div>
          </section>
        </div>
        <div id="wz-nav" hidden><button class="act ghost" id="wz-back">${t.addBack}</button><button class="act" id="wz-next"></button></div>
      </main>
      <div id="msg" role="status"></div>`;

    // Menüknopf für die Seitenleiste (auf schmalen Bildschirmen); gehört zur Grundausstattung des Frontends
    this._menu = document.createElement("ha-menu-button");
    this._menu.hass = this._hass; this._menu.narrow = this._narrow;
    this._$("#menu").appendChild(this._menu);

    this._all("nav button").forEach((b) => b.addEventListener("click", () => this._show(b.dataset.tab)));
    try { this._tab = sessionStorage.getItem("hapocket-tab") || "overview"; } catch (e) { /* egal */ }
    this._show(this._tab);

    const itemsBox = this._$("#items");
    for (let i = 0; i < 3; i++) {
      const row = document.createElement("div");
      row.className = "item";
      row.innerHTML = `<input type="search" class="ent" list="all" placeholder="${t.entity}" aria-label="${t.entity} ${i + 1}">
        <input type="text" class="lab" maxlength="24" placeholder="${t.label}" aria-label="${t.label} ${i + 1}">
        <button class="plain" title="${t.remove}" aria-label="${t.remove}">✕</button><small></small>`;
      const [ent, lab, del] = row.querySelectorAll("input, button");
      ent.addEventListener("change", () => this._itemsChanged());
      lab.addEventListener("input", () => this._itemsChanged(600));
      del.addEventListener("click", () => { ent.value = ""; lab.value = ""; this._itemsChanged(); });
      itemsBox.appendChild(row);
    }

    const onoff = (e) => (e.target.checked ? "turn_on" : "turn_off");
    // Eine Wahl für zwei Schalter der Erweiterung („Standby automatisch“, „Bildschirm bleibt an“)
    this._all("input[name=idle]").forEach((r) => r.addEventListener("change", async () => {
      this._$("#after-row").hidden = r.value !== "standby";
      await this._call("switch", r.value === "standby" ? "turn_on" : "turn_off", "standby_auto");
      await this._call("switch", r.value === "bright" ? "turn_on" : "turn_off", "screen_keep_on");
    }));
    this._$("#scr").addEventListener("change", (e) => this._call("switch", onoff(e), "screen"));
    this._$("#after").addEventListener("change", (e) => {
      const v = Math.min(120, Math.max(1, parseInt(e.target.value, 10) || 1));
      e.target.value = v;
      this._call("number", "set_value", "standby_after", { value: v });
    });
    this._all("input[name=style]").forEach((r) =>
      r.addEventListener("change", () => { this._call("select", "select_option", "standby_style", { option: r.value }); this._preview(); }));
    this._$("#date").addEventListener("change", (e) => { this._date = e.target.checked; this._save(); this._preview(); });
    this._$("#now").addEventListener("click", async () => {
      await this._call("switch", "turn_on", "standby", {}, t.sent);
      // Ist die App nicht zu sehen, kann sie nicht in den Standby – das auch sagen
      setTimeout(() => { if (this._state("standby")?.state === "off") this._toast(t.nowFail); }, 2500);
    });
    this._$("#dim").addEventListener("input", (e) => { this._$("#dim-v").textContent = `${e.target.value} %`; });
    this._$("#dim").addEventListener("change", (e) => this._sizeCall({ brightness: parseInt(e.target.value, 10) }));
    this._$("#font").addEventListener("change", (e) => this._sizeCall({ font: e.target.value }));
    this._$("#size").addEventListener("input", () => this._preview());
    this._$("#size").addEventListener("change", (e) => this._sizeCall({ size: parseInt(e.target.value, 10) }));
    this._$("#full").addEventListener("change", (e) => this._call("switch", onoff(e), "panel_mode"));
    this._all("[data-open]").forEach((b) => b.addEventListener("click", () => this._appOpen(b.dataset.open)));
    this._$("#where-go").addEventListener("click", () => this._go("/config"));
    this._$("#ha-off").addEventListener("click", async () => {
      if (!window.confirm(this._t.stopAsk)) return;
      try { await this._hass.callWS({ type: "hapocket/ha/stop" }); this._toast(this._t.stopping); } catch (err) { this._toast(err?.message || this._t.failed); }
    });
    this._$("#bright-auto").addEventListener("click", async () => {
      try { await this._hass.callWS({ type: "hapocket/screen/auto_brightness" }); this._toast(this._t.saved); }
      catch (err) { this._toast(err?.message || this._t.failed); }
    });
    this._$("#bright").addEventListener("change", (e) => this._call("number", "set_value", "screen_brightness", { value: parseInt(e.target.value, 10) }));
    this._$("#check").addEventListener("click", () => this._call("button", "press", "check_update", {}, t.sent));
    this._$("#restart").addEventListener("click", () => this._call("button", "press", "restart_zigbee", {}, t.sent));
    // Installieren geht im Update-Fenster von Home Assistant (mit Fortschritt und Neuigkeiten)
    for (const k of ["core", "app", "z2m"]) this._$(`#u-${k}-b`).addEventListener("click", () => this._moreInfo(`${k}_update`));
    this._$("#ha-voice").addEventListener("click", () => this._go("/config/voice-assistants/assistants"));
    this._$("#m-lan").addEventListener("change", (e) => this._mqttCall({ type: "hapocket/mqtt/set", lan: e.target.checked }));
    this._$("#e-on").addEventListener("change", (e) => this._espCall({ type: "hapocket/esphome/set", on: e.target.checked }));
    this._all('input[name="wrc"]').forEach((r) => r.addEventListener("change", () => this._wearCall({ type: "hapocket/wear/set", commit: Number(r.value) })));
    this._$("#ad-go").addEventListener("click", () => this._show("add"));
    this._$("#ad-see").addEventListener("click", () => this._go("/config/integrations/dashboard"));
    this._$("#ad-q").addEventListener("input", () => this._addFill());
    this._$("#ad-back").addEventListener("click", () => this._show("devices"));
    this._$("#wz-go").addEventListener("click", () => this._wizGo(this._svc?.wizard ?? 0));
    this._$("#wz-back").addEventListener("click", () => this._wizGo(this._wiz - 1));
    this._$("#wz-next").addEventListener("click", () => this._wizNext());
    this._$("#wz-end").addEventListener("click", () => this._wizEnd(true));
    this._$("#u-auto").addEventListener("change", (e) => this._autoUpd(e.target.checked));
    this._$("#wr-quiet").addEventListener("change", (e) => this._wearCall({ type: "hapocket/wear/set", quiet: e.target.checked }));
    this._$("#b-file").addEventListener("click", () => this._$("#b-pick").click());
    this._$("#b-pick").addEventListener("change", (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) this._resUpload(f); });
    this._$("#b-now").addEventListener("click", () => this._bakNow());
    this._$("#b-od").addEventListener("click", () => this._go("/config/integrations/dashboard/add?domain=onedrive"));
    this._$("#b-set").addEventListener("click", () => this._go("/config/backup/settings"));
    this._$("#r-on").addEventListener("change", (e) => this._remCall({ type: "hapocket/remote/set", on: e.target.checked }));
    this._$("#r-login").addEventListener("click", () => {
      const key = this._$("#r-key").value.trim();
      this._remCall(key ? { type: "hapocket/remote/login", key } : { type: "hapocket/remote/login" }).then((ok) => { if (ok) this._$("#r-key").value = ""; });
    });
    ["#r-host", "#r-server"].forEach((id) => this._$(id).addEventListener("input", (e) => { e.target.dataset.touched = "1"; }));
    this._$("#r-save").addEventListener("click", () => {
      ["#r-host", "#r-server"].forEach((id) => delete this._$(id).dataset.touched);
      this._remCall({ type: "hapocket/remote/set", hostname: this._$("#r-host").value.trim(), server: this._$("#r-server").value.trim() }, false, this._t.remSaved);
    });
    this._$("#r-logout").addEventListener("click", () => {
      if (window.confirm(this._t.remLogoutAsk)) this._remCall({ type: "hapocket/remote/logout" });
    });
    // Die Oberfläche lauscht nur auf 127.0.0.1 – erreichbar also nur auf dem Gerät selbst (App oder dortiger Browser)
    this._$("#e-open").addEventListener("click", async () => {
      if (!(await this._appOpen("esphome", this._onDevice())) && this._onDevice()) window.location.href = "http://127.0.0.1:6052/";
    });
    this._$("#g-save").addEventListener("click", () => this._guardSave());
    this._$("#w-on").addEventListener("change", (e) => this._wakeCall({ enabled: e.target.checked }));
    this._$("#v-on").addEventListener("change", (e) => this._wakeCall({ voice: e.target.checked }));
    this._$("#v-pipe").addEventListener("change", (e) => this._voiceSelect("pipeline", e.target.value));
    this._all("input[name=v-vol]").forEach((r) => r.addEventListener("change", () => this._wakeCall({ volume: parseInt(r.value, 10) })));
    this._all("input[name=v-vad]").forEach((r) => r.addEventListener("change", () => this._voiceSelect("vad_sensitivity", r.value)));
    this._$("#vm-try").addEventListener("click", async () => {
      try { await this._hass.callWS({ type: "hapocket/voice/listen" }); this._vmHeard(); this._wakeCall(null, true); }
      catch (err) { this._toast(err?.message || this._t.failed); }
    });
    this._all("input[name=w-anim]").forEach((r) => r.addEventListener("change", () => this._wakeCall({ anim: r.value })));
    this._$("#a-pick").addEventListener("click", () => this._$("#a-input").click());
    this._$("#w-pick").addEventListener("click", () => this._$("#w-input").click());
    this._$("#ai-prov").addEventListener("change", () => this._aiProvider());
    this._$("#ai-key").addEventListener("input", () => { this._$("#ai-model").disabled = true; this._$("#ai-setup").disabled = true; });
    this._$("#ai-load").addEventListener("click", () => this._aiModels());
    this._$("#ai-setup").addEventListener("click", () => this._aiSetup());
    for (const k of ["tinyasr", "fastconformer", "piper", "phone"]) this._$(`#lv-${k}`).addEventListener("change", (e) => this._lvSet({ part: k, on: e.target.checked }));
    this._all(".fold > h2").forEach((h) => {
      const flip = () => this._fold(h.parentElement);
      h.addEventListener("click", flip);
      h.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); flip(); } });
    });
    this._$("#vm-net").addEventListener("change", (e) => this._vmSwitch(e.target.checked));
    this._$("#vm-setup").addEventListener("click", () => this._vmSetup());
    this._$("#ww-q").addEventListener("input", () => this._wwRender());
    this._$("#ww-src").addEventListener("change", () => this._wwPick());
    this._$("#ww-repo-add").addEventListener("click", () => this._wwRepo());
    this._$("#lv-voice").addEventListener("change", (e) => this._lvSet({ voice: e.target.value }));
    this._$("#w-input").addEventListener("change", (e) => { const files = [...e.target.files]; e.target.value = ""; if (files.length) this._ownWakeUpload(files); });
    this._$("#a-input").addEventListener("change", (e) => { const file = e.target.files[0]; e.target.value = ""; if (file) this._animUpload(file); });
    this._$("#a-remove").addEventListener("click", () => this._animRemove());
    this._$("#a-test").addEventListener("click", () => this._animTest());
    this._$("#w-beep").addEventListener("change", (e) => this._wakeCall({ beep: e.target.checked }));
    this._$("#w-wake").addEventListener("change", (e) => this._wakeCall({ wake: e.target.checked }));
    this._all("input[name=w-sens]").forEach((r) => r.addEventListener("change", () => this._wakeCall({ cutoff: parseFloat(r.value) })));
    this._$("#g-on").addEventListener("change", () => this._guardSave());
    this._$("#q-sos").addEventListener("change", (e) => this._quietSave({ emergency: e.target.checked }));
    this._$("#q-add").addEventListener("click", () => this._quietSave({ quiet: [...(this._guard?.quiet || []), { start: "23:00", end: "07:00" }] }));
    this._$("#h-on").addEventListener("change", (e) => this._heatSet({ on: e.target.checked }));
    this._$("#ha-test").addEventListener("click", () => this._haCall({ action: "test" }, this._t.haTested));
    this._$("#ha-stop").addEventListener("click", () => this._haCall({ action: "stop" }, this._t.saved));
    this._$("#ha-list").addEventListener("change", () =>
      this._haCall({ entities: [...this._$("#ha-list").querySelectorAll("input:checked")].map((i) => i.value) }, this._t.saved));
    this._$("#bl-on").addEventListener("change", (e) => this._bleCall({ type: "hapocket/ble/set", on: e.target.checked }));
    this._$("#mo-on").addEventListener("change", (e) => this._motionCall({ type: "hapocket/motion/set", enabled: e.target.checked }));
    this._$("#mo-wake").addEventListener("change", (e) => this._motionCall({ type: "hapocket/motion/set", wake: e.target.checked }));
    this._all("input[name=mo-sens]").forEach((r) => r.addEventListener("change", () => this._motionCall({ type: "hapocket/motion/set", sensitivity: parseInt(r.value, 10) })));
    this._all("input[name=c-sound]").forEach((r) => r.addEventListener("change", () => this._clockCall({ type: "hapocket/clock/set", sound: r.value })));
    this._$("#c-tone").addEventListener("change", (e) => this._clockCall({ type: "hapocket/clock/set", tone: e.target.value }));
    this._all("input[name=c-ramp]").forEach((r) => r.addEventListener("change", () => this._clockCall({ type: "hapocket/clock/set", ramp: parseInt(r.value, 10) })));
    this._$("#c-vol").addEventListener("input", (e) => { this._$("#c-vol-v").textContent = e.target.value + " %"; });
    this._$("#c-vol").addEventListener("change", (e) => this._clockCall({ type: "hapocket/clock/set", volume: parseInt(e.target.value, 10) }));
    this._$("#c-snooze").addEventListener("change", (e) => {
      const v = Math.min(60, Math.max(1, parseInt(e.target.value, 10) || 9)); e.target.value = v;
      this._clockCall({ type: "hapocket/clock/set", snooze: v });
    });
    this._$("#c-show").addEventListener("change", (e) => this._clockCall({ type: "hapocket/clock/set", timer_show: e.target.checked }));
    this._$("#c-tsound").addEventListener("change", (e) => this._clockCall({ type: "hapocket/clock/set", timer_sound: e.target.checked }));
    this._$("#c-test").addEventListener("click", () => this._clockCall({ type: "hapocket/clock/action", action: "test_alarm" }));
    this._$("#c-ttest").addEventListener("click", () => this._clockCall({ type: "hapocket/clock/action", action: "test_timer" }));
    this._$("#c-stop").addEventListener("click", () => this._clockCall({ type: "hapocket/clock/action", action: "stop" }));
    this._$("#c-add").addEventListener("click", () => {
      const list = this._alarms || [];
      if (list.length >= 10) return;
      const id = Math.max(0, ...list.map((a) => a.id)) + 1;
      list.push({ id, hour: 7, minute: 0, days: 31, label: "", enabled: true });
      this._alarms = list; this._clockRenderAlarms(); this._clockSaveAlarms(0);
    });
    this._$("#g-entity").addEventListener("input", () => this._guardName());
    this._$("#m-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const name = this._$("#m-name").value.trim(), password = this._$("#m-pass").value;
      if (!name || password.length < 8) { this._toast(t.pass); return; }
      this._mqttCall({ type: "hapocket/mqtt/user", name, password }).then((ok) => { if (ok) { this._$("#m-name").value = ""; this._$("#m-pass").value = ""; } });
    });
    this._clock = setInterval(() => this._preview(), 10000);
  }

  disconnectedCallback() { clearInterval(this._clock); clearInterval(this._clockPoll); }
  connectedCallback() { if (this._built) { clearInterval(this._clock); this._clock = setInterval(() => this._preview(), 10000); } }

  _show(tab) {
    tab = { zigbee: "devices", esphome: "devices" }[tab] || tab;   // gemerkt von früher
    const extra = tab === "welcome" || tab === "add" || this._wiz != null;   // Seiten ohne eigenen Reiter, Assistent
    if (!TEXT.de.tabs[tab] && tab !== "welcome" && tab !== "add") tab = "overview";
    this._$("nav").hidden = extra;
    this._tab = tab;
    this._$("main").classList.toggle("wiz", this._wiz != null);
    this._$("#wz-top").hidden = this._$("#wz-nav").hidden = this._wiz == null;
    if (tab !== "welcome") try { sessionStorage.setItem("hapocket-tab", tab === "add" ? "devices" : tab); } catch (e) { /* egal */ }
    this._all("nav button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === tab)));
    const nav = this._$("nav"), cur = this._$(`nav [data-tab="${tab}"]`);   // schmal: Reiter in einer Zeile, den gewählten zeigen
    if (cur) nav.scrollLeft = cur.offsetLeft - nav.offsetLeft - (nav.clientWidth - cur.offsetWidth) / 2;
    this._all(".page").forEach((p) => p.classList.toggle("on", p.dataset.page === tab));
    clearInterval(this._blePoll); clearInterval(this._clockPoll);
    if (!this._hass) return;
    const every = (ms, fn) => { fn(); return setInterval(() => { if (this.isConnected) fn(); }, ms); };
    if (tab === "overview") { this._bakCall(true); this._autoUpd(); }
    if (tab === "devices") this._svcLoad();
    if (tab === "add") this._addLoad();
    if (tab === "devices") {
      this._mqttCall({ type: "hapocket/mqtt/get" }, true);
      this._blePoll = every(5000, () => this._bleCall({ type: "hapocket/ble/get" }, true));
      this._clockPoll = every(4000, () => this._espCall({ type: "hapocket/esphome/get" }, true));
    }
    if (tab === "battery") this._guardLoad();
    if (tab === "backup") { this._bakCall(true); this._resLoad(); }
    if (tab === "system") this._wearCall({ type: "hapocket/wear/get" }, true);
    if (tab === "remote") this._clockPoll = every(3000, () => this._remCall({ type: "hapocket/remote/get" }, true));
    if (tab === "voice") this._wakeLoad();
    if (tab === "display") {
      this._sizeCall({});
      this._motionCall({ type: "hapocket/motion/get" }, true);
      this._clockPoll = setInterval(() => { if (this.isConnected) this._motionCall({ type: "hapocket/motion/get" }, true); }, 5000);
    }
    if (tab === "clock") {
      this._clockCall({ type: "hapocket/clock/get" }, true);
      this._clockPoll = setInterval(() => { if (this.isConnected) this._clockCall({ type: "hapocket/clock/get" }, true); }, 5000);
    }
  }

  // --- Bewegungsmelder -------------------------------------------------------------------------------
  async _bleCall(msg, quiet = false) {
    const t = this._t;
    try {
      const b = await this._hass.callWS(msg);
      this._$("#bl-on").checked = !!b.enabled; this._$("#bl-on").disabled = !b.available;
      this._$("#bl-state").textContent = !b.enabled ? t.bleOff : b.running ? t.bleRun.replace("{n}", b.devices) : b.error ? "–" : t.bleWait;
      const text = b.available === false ? t.bleErr.no_bluetooth : !b.enabled ? ""
        : b.error ? (t.bleErr[b.error] || t.bleErr.other.replace("{e}", b.error)) : b.background === false ? t.bleErr.background : "";
      this._use("ble", b.enabled ? t.on : t.offS, !!text);
      this._$("#bl-msg").hidden = !text; this._$("#bl-msg").textContent = text;
      if (!quiet) this._toast(t.saved);
    } catch (err) { if (!quiet) this._toast(err?.message || t.failed); }
  }

  async _motionCall(msg, quiet = false) {
    try {
      const m = await this._hass.callWS(msg);
      const t = this._t;
      this._$("#mo-on").checked = !!m.enabled; this._$("#mo-wake").checked = !!m.wake;
      this._all("input[name=mo-sens]").forEach((r) => { r.checked = r.value === String(m.sensitivity); });
      this._$("#mo-state").textContent = !m.enabled ? t.motOff : m.running ? (m.motion ? t.motNow : t.motQuiet) : "–";
      const box = this._$("#mo-msg");
      const text = !m.available ? t.motNoCam : m.enabled && !m.permission ? t.motPerm : m.enabled && m.error ? t.motErr.replace("{e}", m.error) : "";
      box.hidden = !text; box.textContent = text;
      this._use("motion", m.enabled ? t.on : t.offS, !!(m.enabled && text));
      if (!quiet) this._toast(t.saved);
    } catch (err) { if (!quiet) this._toast(err?.message || this._t.failed); }
  }

  // --- Wecker und Timer ------------------------------------------------------------------------------
  async _clockCall(msg, quiet = false) {
    try {
      const st = await this._hass.callWS(msg);
      this._clockRender(st);
      if (!quiet && msg.type !== "hapocket/clock/get") this._toast(this._t.saved);
      return true;
    } catch (err) {
      if (!quiet) this._toast(err?.message || this._t.failed);
      return false;
    }
  }

  _clockRender(st) {
    if (!st) return;
    const t = this._t, lang = this._hass?.language || "en";
    const fmtTime = (sec) => new Date(sec * 1000).toLocaleString(lang, { weekday: "short", hour: "2-digit", minute: "2-digit", hour12: false });
    this._$("#c-next").textContent = st.next_alarm ? fmtTime(st.next_alarm) : t.cNoNext;
    const ring = this._$("#c-ringing");
    ring.hidden = !st.ringing && !st.snooze_until;
    ring.textContent = st.ringing ? t.cRinging.replace("{t}", st.ringing) : st.snooze_until ? t.cSnoozeUntil.replace("{t}", fmtTime(st.snooze_until)) : "";
    this._$("#c-stop").hidden = !st.ringing;
    const set = (name, v) => this._all(`input[name=${name}]`).forEach((r) => { r.checked = r.value === String(v); });
    set("c-sound", st.sound); set("c-ramp", st.ramp);
    this._$("#c-tone-row").hidden = st.sound !== "alarm" || st.tone === undefined;
    if (st.tone !== undefined) this._toneRender(st.tone);
    const vol = this._$("#c-vol");
    if (this.shadowRoot.activeElement !== vol) { vol.value = st.volume; this._$("#c-vol-v").textContent = st.volume + " %"; }
    const sn = this._$("#c-snooze"); if (this.shadowRoot.activeElement !== sn) sn.value = st.snooze;
    this._$("#c-show").checked = !!st.timer_show; this._$("#c-tsound").checked = !!st.timer_sound;
    // Timer
    const box = this._$("#c-timers"); box.innerHTML = "";
    if (!(st.timers || []).length) box.innerHTML = `<small style="color:var(--secondary-text-color)">${t.cNoTimers}</small>`;
    for (const tm of st.timers || []) {
      const s = tm.left, h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
      const txt = (h ? `${h}:${String(m).padStart(2, "0")}` : `${m}`) + `:${String(sec).padStart(2, "0")}`;
      const row = document.createElement("div"); row.className = "row first";
      row.innerHTML = `<span><b style="font-weight:500;font-variant-numeric:tabular-nums">⏱ ${txt}${tm.active ? "" : " ⏸"}</b> <small></small></span><button class="plain" aria-label="${t.remove}">✕</button>`;
      row.querySelector("small").textContent = tm.name || "";
      row.querySelector("button").addEventListener("click", () => this._clockCall({ type: "hapocket/clock/action", action: "cancel_timer", timer_id: tm.id }, true));
      box.appendChild(row);
    }
    // Wecker nur neu zeichnen, wenn gerade nichts bearbeitet wird
    if (!this._alarmEditing) { this._alarms = (st.alarms || []).map((a) => ({ ...a })); this._clockRenderAlarms(); }
  }

  /** Töne des Geräts: einmal je Besuch holen, dann nur noch die Auswahl setzen */
  async _toneRender(tone) {
    const t = this._t, sel = this._$("#c-tone");
    this._tone = tone;
    if (!this._tones) {
      this._tones = this._hass.callWS({ type: "hapocket/clock/tones" }).then((r) => {
        const group = (label, kind) => {
          const g = Object.assign(document.createElement("optgroup"), { label });
          g.append(...r.tones.filter((x) => x.kind === kind).map((x) => new Option(x.title, x.uri)));
          return g.children.length ? [g] : [];
        };
        sel.replaceChildren(new Option(t.cToneDef, ""), ...group(t.cToneAlarm, "alarm"), ...group(t.cToneRing, "ringtone"));
        sel.disabled = false;
      }).catch(() => { this._tones = null; });
    }
    await this._tones;
    if (this.shadowRoot.activeElement !== sel) sel.value = this._tone;
    if (sel.selectedIndex < 0) sel.value = "";   // Ton gibt es nicht mehr: dann klingelt der Weckton des Geräts
  }

  _clockRenderAlarms() {
    const t = this._t, box = this._$("#c-alarms");
    box.innerHTML = "";
    if (!(this._alarms || []).length) { box.innerHTML = `<small style="color:var(--secondary-text-color)">${t.cNone}</small>`; return; }
    this._alarms.forEach((a, idx) => {
      const el = document.createElement("div");
      el.style.cssText = "display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;padding:10px 0;border-top:1px solid var(--divider-color)";
      el.innerHTML = `<input type="time" class="c-time" style="font-size:20px;padding:4px 6px" value="${String(a.hour).padStart(2, "0")}:${String(a.minute).padStart(2, "0")}">
        <div class="choice c-days" style="gap:4px">${t.cDays.map((d, i) =>
          `<label style="padding:6px 9px"><input type="checkbox" value="${i}" ${(a.days >> i) & 1 ? "checked" : ""}><span>${d}</span></label>`).join("")}</div>
        <input type="text" class="c-lab" maxlength="40" placeholder="${t.cLabel}" style="flex:1 1 120px">
        <small class="c-once" style="color:var(--secondary-text-color)"></small>
        <label class="switch"><input type="checkbox" class="c-en" ${a.enabled ? "checked" : ""}><i></i></label>
        <button class="plain" aria-label="${t.remove}">✕</button>`;
      el.querySelector(".c-lab").value = a.label || "";
      const day = a.date && new Date(a.date + "T12:00").toLocaleDateString(this._hass?.language, { weekday: "short", day: "numeric", month: "short" });
      el.querySelector(".c-once").textContent = a.days ? "" : day || t.cOnce;
      const save = (ms) => { this._alarmEditing = true; this._clockSaveAlarms(ms); };
      el.querySelector(".c-time").addEventListener("change", (e) => {
        const [h, m] = (e.target.value || "07:00").split(":").map((x) => parseInt(x, 10));
        a.hour = h || 0; a.minute = m || 0; a.enabled = true; a.date = "";   // neu gestellt: wieder das nächste Mal el.querySelector(".c-en").checked = true; save(0);
      });
      el.querySelectorAll(".c-days input").forEach((c) => c.addEventListener("change", () => {
        a.days = [...el.querySelectorAll(".c-days input")].reduce((s, x) => s | (x.checked ? 1 << parseInt(x.value, 10) : 0), 0);
        el.querySelector(".c-once").textContent = a.days ? "" : t.cOnce; save(800);
      }));
      el.querySelector(".c-lab").addEventListener("input", (e) => { a.label = e.target.value; save(800); });
      el.querySelector(".c-en").addEventListener("change", (e) => { a.enabled = e.target.checked; save(0); });
      el.querySelector("button").addEventListener("click", () => { this._alarms.splice(idx, 1); this._clockRenderAlarms(); save(0); });
      box.appendChild(el);
    });
  }

  _clockSaveAlarms(ms) {
    clearTimeout(this._alarmTimer);
    this._alarmEditing = true;
    this._alarmTimer = setTimeout(async () => {
      await this._clockCall({ type: "hapocket/clock/set", alarms: (this._alarms || []).map((a) => ({
        id: a.id, hour: a.hour, minute: a.minute, days: a.days, label: a.label || "", enabled: !!a.enabled, date: a.days ? "" : a.date || "" })) });
      this._alarmEditing = false;
    }, ms);
  }

  async _load() {
    this._svcLoad();   // nach der ersten Einrichtung: zuerst die Frage nach den Diensten
    try {
      const reg = await this._hass.callWS({ type: "config/entity_registry/list" });
      this._ids = {};
      for (const e of reg) if (e.platform === "hapocket") this._ids[e.unique_id.replace(/^hapocket_/, "")] = e.entity_id;
      const cfg = await this._hass.callWS({ type: "hapocket/standby/get" });
      this._items = (cfg.items || []).slice(0, 3);
      this._date = cfg.date !== false;
    } catch (err) { /* _sync zeigt den Zustand */ }
    const list = this._$("#all");
    const states = Object.values(this._hass.states).sort((a, b) => a.entity_id.localeCompare(b.entity_id));
    list.innerHTML = "";
    for (const s of states) {
      const o = document.createElement("option");
      o.value = s.entity_id;
      o.label = s.attributes.friendly_name || s.entity_id;
      list.appendChild(o);
    }
    this._all(".item").forEach((row, i) => {
      row.querySelector(".ent").value = this._items[i]?.entity || "";
      row.querySelector(".lab").value = this._items[i]?.label || "";
    });
    this._$("#date").checked = this._date;
    this._loaded = true;
    this._sync();
    const sws = this._$("#switches");
    sws.innerHTML = "";
    for (const s of states) {
      if (!/^(switch|light|input_boolean)\./.test(s.entity_id) || this._ownIds().has(s.entity_id)) continue;
      const o = document.createElement("option");
      o.value = s.entity_id; o.label = s.attributes.friendly_name || s.entity_id;
      sws.appendChild(o);
    }
    if (this._tab === "battery") this._guardLoad();
    if (this._tab === "voice") this._wakeLoad();
  }

  _state(key) { const id = this._ids?.[key]; return id ? this._hass.states[id] : undefined; }
  _val(key) {
    const s = this._state(key);
    if (!s || s.state === "unknown" || s.state === "unavailable") return "–";
    try { if (this._hass.formatEntityState) return this._hass.formatEntityState(s); } catch (e) { /* unten weiter */ }
    return s.state + (s.attributes.unit_of_measurement ? " " + s.attributes.unit_of_measurement : "");
  }

  // Zeigt, was Home Assistant gerade weiß – aber nie in ein Feld hinein, in dem jemand tippt
  _sync() {
    if (!this._built || !this._loaded) return;
    const t = this._t;
    const active = this.shadowRoot.activeElement;
    const set = (sel, fn) => { const el = this._$(sel); if (el && el !== active) fn(el); };
    const on = (key) => this._state(key)?.state === "on";
    const alive = !!this._state("standby_auto") && this._state("standby_auto").state !== "unavailable";

    // Kopf
    const core = this._state("core_update"), app = this._state("app_update"), z2m = this._state("z2m_update");
    const updates = [core, app, z2m].filter((u) => u?.state === "on").length;
    const pill = this._$("#pill");
    const noStick = this._state("esp_connected")?.state === "off";   // „unbekannt“ (ESP am USB) zählt nicht
    pill.textContent = !alive ? t.off : noStick ? t.noStick : updates ? t.upd : t.ok;
    pill.className = "pill" + (!alive || noStick ? " bad" : updates ? " warn" : "");
    const ver = [core?.attributes?.installed_version && "Home Assistant " + core.attributes.installed_version,
      app?.attributes?.installed_version && "App " + app.attributes.installed_version].filter(Boolean).join("  ·  ");
    this._$("#sub").textContent = ver || t.sub;

    // Kacheln
    const charging = on("charging");
    this._$("#t-bat").textContent = this._val("battery_level");
    this._$("#t-bat-s").textContent = `${t.battery} · ${charging ? t.charging : t.discharging}`;
    this._$("#t-bat-ic").firstElementChild.setAttribute("icon", charging ? "mdi:battery-charging" : "mdi:battery");
    const temp = this._val("battery_temperature"), free = this._val("storage_free");
    if (temp !== "–") this._$("#t-bat-s").textContent += ` · ${temp}`;
    this._$("#use-heat").textContent = temp === "–" ? "" : temp;
    this._$("#use-heat").classList.toggle("bad", on("overheating"));
    this._$("#t-free").textContent = free;
    this._$("#use-wear").textContent = free === "–" ? "" : free;
    this._$("#t-wr").textContent = this._val("written_today");
    this._$("#t-wr-d").textContent = this._val("written_per_day");
    const stick = on("esp_connected");
    const stickText = stick ? t.connected : noStick ? t.disconnected : "–";
    this._$("#t-stick").textContent = stickText;
    this._$("#t-stick-ic").className = "ic " + (stick ? "good" : noStick ? "bad" : "");
    this._$("#z-state").innerHTML = "";
    this._$("#z-state").append(Object.assign(document.createElement("b"), { textContent: stickText, className: stick ? "good" : noStick ? "bad" : "" }));
    this._$("#t-scr").textContent = on("standby") ? t.standbyS : on("screen") ? t.on : t.offS;

    // Updates
    const upd = (u, k) => {
      const a = u?.attributes || {};
      const busy = a.in_progress === true || typeof a.in_progress === "number";
      const has = u?.state === "on";
      if (k === "z2m") this._$("#u-z2m-row").hidden = !u;   // nur, wenn Zigbee eingerichtet ist
      this._$(`#u-${k}`).textContent = has ? `${t.installed} ${a.installed_version} → ${a.latest_version}` : `${a.installed_version || "–"} · ${t.current}`;
      const b = this._$(`#u-${k}-b`);
      b.hidden = !has && !busy;
      b.textContent = !busy ? t.view : a.update_percentage != null ? `${Math.round(a.update_percentage)} %` : t.running;
    };
    upd(core, "core"); upd(app, "app"); upd(z2m, "z2m");
    this._$("#u-note").hidden = app?.state !== "on";
    const note = z2m?.attributes?.release_summary;
    if (note) { this._$("#u-z2m").textContent += ` · ${note}`; }
    this._notices(noStick);

    // Display
    const idle = on("standby_auto") ? "standby" : on("screen_keep_on") ? "bright" : "device";
    this._all("input[name=idle]").forEach((r) => { if (r !== active) r.checked = r.value === idle; });
    this._$("#after-row").hidden = idle !== "standby";
    set("#scr", (el) => (el.checked = on("screen")));
    set("#full", (el) => (el.checked = on("panel_mode")));
    set("#after", (el) => { const v = this._state("standby_after")?.state; if (v && !isNaN(v)) el.value = Math.round(v); });
    const style = this._state("standby_style")?.state;
    this._all("input[name=style]").forEach((r) => { if (r !== active) r.checked = r.value === style; });
    set("#bright", (el) => { const b = parseInt(this._state("screen_brightness")?.state, 10); el.value = b || 100; this._$("#bright-v").textContent = b ? `${b} %` : this._t.brightDev; });
    this._preview();
  }

  // Hinweise oben in der Übersicht, jeder führt dorthin, wo man ihn behebt
  _notices(noStick) {
    const t = this._t, list = [];
    if (this._state("overheating")?.state === "on") list.push([t.nHeat, "battery", "use-heat"]);
    if (noStick) list.push([t.nStick, "devices"]);
    if (this._bak?.available && !this._bak.offsite) list.push([t.bakWarn, "backup"]);
    const box = this._$("#notices"), key = list.map((n) => n[0]).join("|");
    box.hidden = !list.length;
    if (box.dataset.key === key) return;
    box.dataset.key = key; box.textContent = "";
    list.forEach(([text, tab, use], i) => {
      const row = Object.assign(document.createElement("div"), { className: "row" + (i ? "" : " first") });
      const b = Object.assign(document.createElement("button"), { className: "act ghost", textContent: t.open });
      b.addEventListener("click", () => {
        this._show(tab);
        const sec = use && this._$(`#${use}`).closest("section");
        if (sec) { sec.scrollIntoView({ block: "start", behavior: "smooth" }); }
      });
      row.append(Object.assign(document.createElement("span"), { textContent: text }), b);
      box.append(row);
    });
  }

  _moreInfo(key) {
    const entityId = this._ids?.[key];
    if (entityId) this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId } }));
  }

  _line(item) {
    const s = this._hass.states[item.entity];
    if (!s) return null;
    let v = s.state;
    if (v === "unknown" || v === "unavailable") v = "–";
    else if (v.includes(".") && !isNaN(v)) v = String(Math.round(parseFloat(v) * 10) / 10);
    const unit = s.attributes.unit_of_measurement;
    const text = v + (unit ? " " + unit : "");
    return item.label ? `${item.label}: ${text}` : text;
  }

  _readItems() {
    const t = this._t;
    const out = [];
    this._all(".item").forEach((row) => {
      const entity = row.querySelector(".ent").value.trim();
      const label = row.querySelector(".lab").value.trim();
      const note = row.querySelector("small");
      if (!entity) { note.textContent = ""; note.className = ""; return; }
      const line = this._line({ entity, label });
      if (line === null) { note.textContent = t.unknown; note.className = "bad"; return; }
      const name = this._hass.states[entity].attributes.friendly_name;
      note.textContent = "→ " + line + (name ? "   ·   " + name : ""); note.className = "";
      out.push({ entity, label });
    });
    return out;
  }

  _itemsChanged(delay = 0) {
    this._items = this._readItems();
    this._preview();
    clearTimeout(this._saveTimer);
    this._saveTimer = setTimeout(() => this._save(), delay);
  }

  async _save() {
    try {
      await this._hass.callWS({ type: "hapocket/standby/set", items: this._items, date: this._date });
      this._toast(this._t.saved);
    } catch (err) { this._toast(err?.message || this._t.failed); }
  }

  async _call(domain, service, key, data = {}, done) {
    const entity_id = this._ids?.[key];
    if (!entity_id) { this._toast(this._t.missing); return; }
    try { await this._hass.callService(domain, service, { entity_id, ...data }); this._toast(done || this._t.saved); }
    catch (err) { this._toast(err?.message || this._t.failed); }
  }

  // MQTT im Netzwerk: fragt/ändert über die Erweiterung und zeigt den neuen Stand
  async _mqttCall(msg, quiet = false) {
    const t = this._t;
    try {
      this._mqtt = await this._hass.callWS(msg);
      if (!quiet) this._toast(t.saved);
    } catch (err) {
      if (!quiet) this._toast(err?.message || t.failed);
      if (!this._mqtt) { // noch nie geladen: sagen, woran es liegt, statt leere Felder zu zeigen
        this._$("#m-body").hidden = true;
        const need = this._$("#m-need");
        need.textContent = err?.message || t.missing; need.hidden = false;
        return false;
      }
      this._renderMqtt();
      return false;
    }
    this._renderMqtt();
    return true;
  }

  // ---- Weckwort ---------------------------------------------------------------------------------
  async _wakeLoad() {
    await this._wakeCall(null, true);
    this._animLoad();
    await this._aiLoad();
    await this._lvLoad();
    this._wwLoad();
    clearInterval(this._wakeTimer);
    this._wakeTimer = setInterval(() => {
      if (this._tab !== "voice" || !this.isConnected) { clearInterval(this._wakeTimer); return; }
      this._wakeCall(null, true);
    }, 10000);
  }

  async _animLoad() {
    try { this._animCustom = (await this._hass.callWS({ type: "hapocket/animation/get" })).custom; } catch (e) { /* bleibt wie es ist */ }
    this._animRender();
  }

  _animRender() {
    const t = this._t, c = this._animCustom;
    const mb = (b) => (b / 1048576).toLocaleString(this._hass?.language || "en", { maximumFractionDigits: 1 }) + " MB";
    this._$("#a-file").textContent = c ? `${c.name} (${mb(c.size)})` : t.animNoFile;
    this._$("#a-remove").hidden = !c;
  }

  async _animUpload(file) {
    const t = this._t;
    if (file.size > 15 * 1024 * 1024) { this._toast(t.animTypes); return; }
    this._toast(t.animUploading);
    try {
      const body = new FormData();
      body.append("file", file, file.name);
      const resp = await this._hass.fetchWithAuth("/api/hapocket/animation", { method: "POST", body });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) throw new Error(data.message || `HTTP ${resp.status}`);
      this._animCustom = data;
      this._animRender();
      await this._wakeCall({ anim: "custom" }, true);   // hochgeladen = gewollt: gleich auswählen
      this._toast(t.animUploaded);
    } catch (err) { this._toast(err?.message || t.failed); }
  }

  async _animRemove() {
    try {
      const resp = await this._hass.fetchWithAuth("/api/hapocket/animation", { method: "DELETE" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      this._animCustom = null;
      this._animRender();
      if (this._wake?.anim === "custom") await this._wakeCall({ anim: "eclipse" }, true);
      this._toast(this._t.saved);
    } catch (err) { this._toast(err?.message || this._t.failed); }
  }

  async _ownWakeUpload(files) {
    const t = this._t;
    if (files.some((f) => f.size > 5 * 1024 * 1024)) { this._toast(t.failed); return; }
    this._toast(t.animUploading);
    try {
      const body = new FormData();
      for (const f of files) body.append("file", f, f.name);
      const resp = await this._hass.fetchWithAuth("/api/hapocket/wakeword", { method: "POST", body });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) throw new Error(data.message || `HTTP ${resp.status}`);
      await this._wakeCall({ model: data.id }, true);   // hochgeladen = gewollt: gleich auswählen
      this._toast(t.ownWakeUploaded);
    } catch (err) { this._toast(err?.message || t.failed); }
  }

  async _ownWakeRemove(id) {
    try {
      const resp = await this._hass.fetchWithAuth(`/api/hapocket/wakeword?id=${encodeURIComponent(id)}`, { method: "DELETE" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      // war es das gewählte, hört die App wieder auf „Hey Jarvis“ – neu setzen startet das Zuhören neu
      await this._wakeCall(this._wake?.model === id ? { model: "hey_jarvis" } : null, true);
      this._toast(this._t.saved);
    } catch (err) { this._toast(err?.message || this._t.failed); }
  }

  // ---- KI-Assistent -----------------------------------------------------------------------------
  async _aiLoad() {
    try { this._ai = (await this._hass.callWS({ type: "hapocket/ai/list" })).providers; } catch (e) { this._ai = []; }
    if (!this._aiInit) {   // beim ersten Mal den schon eingerichteten Anbieter vorwählen
      this._aiInit = true;
      if (this._ai.length) this._$("#ai-prov").value = this._ai[this._ai.length - 1].provider;
    }
    this._aiProvider(true);
    await this._aiEngines();
  }

  _aiProvider(keepModels = false) {
    const t = this._t, prov = this._$("#ai-prov").value, info = AI_PROVIDERS[prov];
    const have = (this._ai || []).find((p) => p.provider === prov);
    const key = this._$("#ai-key");
    key.placeholder = have ? t.aiKeyKeep : "";
    if (!keepModels) key.value = "";
    this._$("#ai-where").textContent = `${t.aiKeyWhere} ${info.key}`;
    this._$("#ai-nospeech").hidden = info.speech;
    if (!keepModels || this._aiModelsFor !== prov) {
      const sel = this._$("#ai-model");
      sel.innerHTML = "";
      if (have?.model) sel.append(Object.assign(document.createElement("option"), { value: have.model, textContent: `${have.model} (${t.aiCurrent})` }));
      sel.disabled = !have; this._$("#ai-setup").disabled = !have;
      this._aiModelsFor = null;
    }
  }

  async _aiModels() {
    const t = this._t, prov = this._$("#ai-prov").value;
    this._toast(t.aiLoading);
    try {
      const res = await this._hass.callWS({ type: "hapocket/ai/models", provider: prov, api_key: this._$("#ai-key").value.trim() });
      const sel = this._$("#ai-model");
      sel.innerHTML = "";
      for (const m of res.models) {
        const tags = [m.id === res.recommended && t.aiRecommended, m.id === res.current && t.aiCurrent].filter(Boolean);
        sel.append(Object.assign(document.createElement("option"), { value: m.id, textContent: m.name + (tags.length ? ` (${tags.join(", ")})` : "") }));
      }
      sel.value = res.current || res.recommended || res.models[0].id;
      sel.disabled = false; this._$("#ai-setup").disabled = false;
      this._aiModelsFor = prov;
      this._toast(t.aiCount.replace("{n}", res.models.length));
    } catch (err) { this._toast(err?.message || t.failed); }
  }

  // Lokale Sprache: Zustand holen; solange etwas lädt, alle 2 s nachsehen
  async _lvLoad(res) {
    clearTimeout(this._lvTimer);
    try { this._lv = res || await this._hass.callWS({ type: "hapocket/local_voice/get" }); }
    catch (err) { this._$("#lv-err").hidden = false; this._$("#lv-err").textContent = err?.message || this._t.failed; return; }
    this._lvRender();
    const busy = !!(this._lv.busy || this._lv.syncing);
    if (busy && this.isConnected) this._lvTimer = setTimeout(() => this._lvLoad(), 2000);
    else if (this._lvWas || this._vmPending) {
      this._lvWas = false;
      await this._aiEngines();   // neu Geladenes in den Listen zeigen
      if (this._vmPending) await this._vmFinish();
    }
    this._lvWas = busy;
    this._vmRender();
  }

  // ---- Schalter Lokal ⇄ Internet: der Teil, der nicht in Benutzung ist, wird grau -------------------
  _vmLocalId(id) { return !!id && Object.values(this._lv?.parts || {}).some((p) => p.entity === id); }

  /** Was gerade gilt: aus dem Assistenten abgelesen; ohne Assistent lokal, wenn es das für die Sprache gibt. */
  _vmNet() {
    if (this._vmChoice != null) return this._vmChoice;
    const stt = this._aiPipe?.stt_engine;
    return stt ? !this._vmLocalId(stt) : !!this._lv?.missing?.length;
  }

  /** Die lokalen Teile, die der Knopf einrichtet: schon Eingeschaltetes zuerst, sonst das Beste für die Sprache. */
  _vmParts() {
    const p = this._lv?.parts || {};
    const used = [this._aiPipe?.stt_engine, this._aiPipe?.tts_engine];
    const pick = (keys) => keys.find((k) => p[k]?.ready && p[k].entity && used.includes(p[k].entity)) || keys.find((k) => p[k]?.on && p[k].offered) || keys.find((k) => p[k]?.offered) || null;
    return { stt: pick(["fastconformer", "tinyasr"]), tts: pick(["piper", "phone"]) };
  }

  _vmReady() {
    const p = this._aiPipe;
    if (!p?.stt_engine || !p.tts_engine) return false;
    const local = this._vmLocalId(p.stt_engine);
    if (this._vmNet() === local) return false;
    const has = (list, id) => (list || []).some((e) => e.engine_id === id);
    return has(this._aiEng?.stt, p.stt_engine) && has(this._aiEng?.tts, p.tts_engine);
  }

  _vmRender() {
    const t = this._t, v = this._lv, w = this._wake;
    if (!v || !this._$("#vm-net")) return;
    const net = this._vmNet(), ready = this._vmReady(), busy = !!(v.busy || v.syncing) && !!this._vmPending;
    this._$("#vm-net").checked = net;
    this._$("#vm-l").classList.toggle("on", !net); this._$("#vm-n").classList.toggle("on", net);
    this._$("#vm-hint").textContent = net ? t.vmHintNet : t.vmHintLocal;
    const warn = !net && v.missing.length ? t.lvWarn[v.missing.length > 1 ? "both" : v.missing[0]] : "";
    this._$("#vm-warn").hidden = !warn; this._$("#vm-warn").textContent = warn;
    for (const [id, off] of [["local", net], ["net", !net]]) {
      const sec = this._$(`#sec-${id}`);
      sec.classList.toggle("idle", off); sec.inert = off;
      if (off) this._fold(sec, false);
      this._$(`#use-${id}`).textContent = off ? t.vmIdle : ready ? t.vmUse : "";
    }
    if (this._wiz != null && net && !ready && this._aiEng && !this._netShown) { this._netShown = true; this._fold(this._$("#sec-net"), true); }
    const mic = !!w?.mic, wake = !!(w?.enabled && w?.voice);
    const step = (k, ok, text) => { this._$(`#vm-d-${k}`).className = ok ? "ok" : ""; this._$(`#vm-s-${k}`).textContent = text; };
    step("speech", ready, ready ? t.vmOk : busy ? (v.percent == null ? t.vmBusy : t.lvLoad.replace("{p}", v.percent)) : t.vmTodo);
    step("mic", mic, mic ? t.vmMic : t.vmNoMic);
    step("wake", wake && !w.error, wake && mic && w.error ? w.error : wake ? t.vmSay.replace("{w}", w.models?.[w.model] || w.model) : t.vmOff);
    const p = this._vmParts(), todo = [p.stt, p.tts].filter((k) => k && !v.parts[k].ready);
    const mb = todo.reduce((n, k) => n + v.parts[k].mb, 0), done = ready && wake && mic;
    const btn = this._$("#vm-setup");
    btn.hidden = done || (!net && !!warn) || (net && !ready); btn.disabled = busy;
    btn.textContent = busy ? t.vmBusy : !net && mb ? t.vmSetupMb.replace("{n}", mb) : t.vmSetup;
    const can = !!(w?.voice && w.enabled && w.voice_connected);   // auch mit einem anderen Assistenten
    this._$("#vm-try").hidden = !done && !can; this._$("#vm-try").disabled = !can;
  }

  _fold(sec, open = !sec.classList.contains("open")) {
    sec.classList.toggle("open", open);
    sec.querySelector("h2").setAttribute("aria-expanded", open);
  }

  async _vmSwitch(net) {
    const t = this._t;
    this._vmChoice = net;
    this._vmRender();
    const list = this._aiEng?.stt || [], voices = this._aiEng?.tts || [];
    if (net) {
      const stt = list.find((e) => !this._vmLocalId(e.engine_id)), tts = voices.find((e) => !this._vmLocalId(e.engine_id));
      if (!stt || !tts) { this._fold(this._$("#sec-net"), true); this._toast(t.vmNeedNet); return; }
      const agent = (this._aiEng.conv || []).find((a) => a.id !== "conversation.home_assistant");
      await this._aiPipeline({ conversation: agent?.id, stt: stt.engine_id, tts: tts.engine_id });
    } else if (this._vmPartsReady()) await this._vmUseLocal();
    this._vmRender();
  }

  _vmPartsReady() {
    const { stt, tts } = this._vmParts(), p = this._lv?.parts;
    return !!(stt && tts && p[stt].ready && p[tts].ready);
  }

  async _vmUseLocal() {
    const { stt, tts } = this._vmParts(), p = this._lv.parts;
    await this._aiPipeline({ conversation: "conversation.home_assistant", stt: p[stt].entity, tts: p[tts].entity });
  }

  /** Ein Knopf für alles: laden, Assistent anlegen, Weckwort und Antworten einschalten. */
  async _vmSetup() {
    if (this._vmNet()) { await this._wakeCall({ enabled: true, voice: true }, true); this._vmRender(); return; }
    const { stt, tts } = this._vmParts(), p = this._lv.parts;
    if (!stt || !tts) return;
    this._vmPending = true;
    try {
      for (const k of [stt, tts]) if (!p[k].on) await this._hass.callWS({ type: "hapocket/local_voice/set", part: k, on: true });
    } catch (err) { this._vmPending = false; this._toast(err?.message || this._t.failed); }
    await this._lvLoad();
  }

  async _vmFinish() {
    this._vmPending = false;
    if (!this._vmPartsReady()) { this._toast(this._lv.error || this._t.failed); return; }
    await this._vmUseLocal();
    await this._wakeCall({ enabled: true, voice: true }, true);
    this._vmChoice = null;
    this._toast(this._t.vmDone);
  }

  // ---- Mehr Weckwörter: offene Sammlungen und eigene GitHub-Repos --------------------------------------
  async _wwLoad() {
    if (this._ww) return;
    try { this._ww = await this._hass.callWS({ type: "hapocket/wakeword/catalog" }); this._ww.extra = {}; } catch (e) { return; }
    this._wwSources();
  }

  _wwSources(current = "") {
    const sel = this._$("#ww-src"), opt = (value, textContent) => Object.assign(document.createElement("option"), { value, textContent });
    sel.innerHTML = "";
    sel.append(opt("", this._t.wwAll), ...this._ww.sources.map((s) => opt(s.id, `${s.name} (${s.words.length})`)), ...this._ww.repos.map((r) => opt(r, r)));
    sel.value = current;
    const box = this._$("#ww-repos");
    box.innerHTML = "";
    for (const repo of this._ww.repos) {
      const row = document.createElement("div"); row.className = "row";
      const del = Object.assign(document.createElement("button"), { className: "act ghost", textContent: this._t.animRemove });
      del.addEventListener("click", async () => {
        try { this._ww.repos = (await this._hass.callWS({ type: "hapocket/wakeword/repo", repo, remove: true })).repos; delete this._ww.extra[repo]; this._wwSources(); }
        catch (err) { this._toast(err?.message || this._t.failed); }
      });
      row.append(Object.assign(document.createElement("span"), { textContent: repo }), del); box.append(row);
    }
    this._wwRender();
  }

  async _wwPick() {
    const id = this._$("#ww-src").value;
    if (this._ww.repos.includes(id) && !this._ww.extra[id]) await this._wwRepo(id);
    else this._wwRender();
  }

  async _wwRepo(known) {
    const t = this._t, repo = known || this._$("#ww-repo").value.trim();
    if (!repo) return;
    this._toast(t.wwLoad);
    try {
      const res = await this._hass.callWS({ type: "hapocket/wakeword/repo", repo });
      this._ww.extra[res.source.id] = res.source; this._ww.repos = res.repos;
      if (!known) this._$("#ww-repo").value = "";
      this._wwSources(res.source.id);
      this._toast(t.wwRepoOk.replace("{n}", res.source.words.length));
    } catch (err) { this._toast(err?.message || t.failed); }
  }

  _wwRender() {
    const t = this._t, id = this._$("#ww-src").value, q = this._$("#ww-q").value.trim().toLowerCase(), box = this._$("#ww-list");
    const all = [...this._ww.sources, ...Object.values(this._ww.extra)].filter((s) => !id || s.id === id);
    const hits = all.flatMap((s) => s.words.filter((w) => w[0].toLowerCase().includes(q)).map((w) => ({ s, w })));
    // genau Passendes zuerst, dann was so anfängt
    const rank = (h) => { const n = h.w[0].toLowerCase(); return n === q ? 0 : n.startsWith(q) ? 1 : 2; };
    hits.sort((a, b) => rank(a) - rank(b));
    box.innerHTML = "";
    for (const { s, w } of q || id ? hits.slice(0, 8) : []) {
      const row = document.createElement("div"); row.className = "row";
      const text = Object.assign(document.createElement("span"), { textContent: w[0] });
      text.append(Object.assign(document.createElement("small"), { textContent: `${s.name} · ${s.license || t.wwNoLic}` }));
      const btn = Object.assign(document.createElement("button"), { className: "act ghost", textContent: t.wwAdd });
      btn.addEventListener("click", () => this._wwAdd(s, w, btn));
      row.append(text, btn); box.append(row);
    }
    const note = !hits.length ? t.wwNone : hits.length > box.children.length ? t.wwMore.replace("{n}", hits.length) : "";
    if (note) box.append(Object.assign(document.createElement("p"), { className: "hint", textContent: note, style: "margin:8px 0 0" }));
  }

  async _wwAdd(s, w, btn) {
    const t = this._t;
    btn.disabled = true; btn.textContent = t.wwLoad;
    try {
      const res = await this._hass.callWS({ type: "hapocket/wakeword/add", source: s.id, path: w[1] });
      await this._wakeCall({ model: res.id }, true);
      this._toast(t.ownWakeUploaded);
    } catch (err) { this._toast(err?.message || t.failed); }
    btn.disabled = false; btn.textContent = t.wwAdd;
  }

  async _lvSet(change) {
    try {
      await this._hass.callWS({ type: "hapocket/local_voice/set", ...change });
      this._lvWas = true;
      clearTimeout(this._lvTimer);
      this._lvTimer = setTimeout(() => this._lvLoad(), 500); // das Laden beginnt gleich danach
    } catch (err) { this._toast(err?.message || this._t.failed); this._lvLoad(); }
  }

  _lvRender() {
    const t = this._t, v = this._lv;
    this._$("#lv-lang").textContent = v.language;
    const warn = this._$("#lv-warn");
    warn.hidden = !v.missing.length;
    warn.textContent = v.missing.length ? t.lvWarn[v.missing.length > 1 ? "both" : v.missing[0]] : "";
    for (const [k, p] of Object.entries(v.parts)) {
      const box = this._$(`#lv-${k}`);
      box.checked = p.on; box.disabled = !p.offered && !p.on;
      this._$(`#lv-s-${k}`).textContent = !p.offered ? t.lvNot : p.ready ? t.lvReady
        : v.busy === k ? (v.percent == null ? t.lvLoad0 : t.lvLoad.replace("{p}", v.percent))
        : p.on && v.busy ? t.lvWait : p.mb ? t.lvSize.replace("{n}", p.mb) : t.lvNoSize;
    }
    this._$("#lv-voice-row").hidden = v.voices.length < 2;
    const sel = this._$("#lv-voice");
    if (this.shadowRoot.activeElement !== sel) {
      sel.innerHTML = "";
      for (const name of v.voices) sel.append(Object.assign(document.createElement("option"), { value: name, textContent: name.replace("-", " – ").replace(/_/g, " ") }));
      sel.value = v.voice || "";
    }
    this._$("#lv-err").hidden = !v.error;
    this._$("#lv-err").textContent = v.error || "";
  }

  async _aiSetup() {
    const t = this._t, prov = this._$("#ai-prov").value, btn = this._$("#ai-setup");
    btn.disabled = true;
    this._toast(t.aiWorking);
    try {
      const res = await this._hass.callWS({
        type: "hapocket/ai/setup", provider: prov, model: this._$("#ai-model").value, api_key: this._$("#ai-key").value.trim(),
      });
      this._$("#ai-key").value = "";
      await this._aiLoad();
      // Hören/Sprechen: vom selben Anbieter, sonst das, was schon eingestellt ist, sonst das erste vorhandene
      await this._aiPipeline({ conversation: res.conversation, stt: res.stt, tts: res.tts });
      this._toast(t.aiDone);
    } catch (err) { this._toast(err?.message || t.failed); }
    btn.disabled = false;
  }

  _aiLang() {
    const lang = this._hass?.config?.language || this._hass?.language || "en", country = this._hass?.config?.country;
    return { lang, pick: (list) => {
      const l = list || [];
      return l.find((x) => x.toLowerCase() === `${lang}-${country}`.toLowerCase()) || l.find((x) => x === lang)
        || l.find((x) => x.toLowerCase().startsWith(lang.toLowerCase())) || l[0] || null;
    } };
  }

  // Auswahl-Listen füllen: alle Assistenten / Spracherkennungen / Sprachausgaben, die Home Assistant kennt
  async _aiEngines() {
    const t = this._t, hass = this._hass, { lang } = this._aiLang();
    try {
      const [conv, stt, tts, pipes] = await Promise.all([
        hass.callWS({ type: "conversation/agent/list", language: lang }),
        hass.callWS({ type: "stt/engine/list", language: lang, country: hass.config?.country }),
        hass.callWS({ type: "tts/engine/list", language: lang, country: hass.config?.country }),
        hass.callWS({ type: "assist_pipeline/pipeline/list" }),
      ]);
      this._aiEng = {
        conv: conv.agents.filter((a) => a.supported_languages === "*" || a.supported_languages?.length),
        stt: stt.providers.filter((p) => p.supported_languages?.length),
        tts: tts.providers.filter((p) => p.supported_languages?.length),
      };
      this._aiPipe = pipes.pipelines.find((p) => p.name === PIPELINE_NAME) || pipes.pipelines.find((p) => p.name === PIPELINE_OLD) || null;
    } catch (err) { this._$("#ai-pipe-state").textContent = err?.message || t.failed; return; }
    const p = this._aiPipe;
    this._$("#ai-pipe-state").textContent = p ? "" : t.aiNoPipe;
    this._$("#parts-hint").textContent = t.partsHint.replace("{n}", p?.name || PIPELINE_NAME);
    this._$("#ai-need-stt").hidden = this._aiEng.stt.length > 0;
    this._vmRender();
  }

  // Assistent „HA-Droid“ anlegen oder ändern und am Gerät auswählen. want: {conversation, stt, tts} überschreibt die Listen.
  async _aiPipeline(want) {
    const t = this._t, hass = this._hass, { lang, pick } = this._aiLang();
    if (!this._aiEng) await this._aiEngines();
    const eng = this._aiEng || { conv: [], stt: [], tts: [] }, p = this._aiPipe;
    const choose = (wanted, list, field) => {
      const ok = (id) => id && list.some((e) => (e.engine_id || e.id) === id);
      if (ok(wanted)) return wanted;
      if (ok(p?.[field])) return p[field];
      return (list[0]?.engine_id || list[0]?.id) || null;
    };
    const conversation = choose(want.conversation, eng.conv, "conversation_engine") || "conversation.home_assistant";
    const stt = choose(want.stt, eng.stt, "stt_engine");
    const tts = choose(want.tts, eng.tts, "tts_engine");
    const sttLang = stt ? pick(eng.stt.find((e) => e.engine_id === stt)?.supported_languages) : null;
    const ttsLang = tts ? pick(eng.tts.find((e) => e.engine_id === tts)?.supported_languages) : null;
    const data = {
      name: PIPELINE_NAME, language: lang,
      conversation_engine: conversation, conversation_language: lang,
      stt_engine: stt, stt_language: sttLang,
      tts_engine: tts, tts_language: ttsLang, tts_voice: tts && tts === p?.tts_engine ? p.tts_voice ?? null : null,
      wake_word_entity: null, wake_word_id: null, prefer_local_intents: true,
    };
    try {
      if (p) await hass.callWS({ type: "assist_pipeline/pipeline/update", pipeline_id: p.id, ...data });
      else await hass.callWS({ type: "assist_pipeline/pipeline/create", ...data });
      await this._aiEngines();
      // am Gerät diesen Assistenten nehmen (Auswahl der Erweiterung)
      const id = this._voiceEntity("pipeline");
      if (id && hass.states[id]?.state !== PIPELINE_NAME) {
        for (let i = 0; i < 10 && !(this._hass.states[id]?.attributes?.options || []).includes(PIPELINE_NAME); i++) await new Promise((r) => setTimeout(r, 300));
        await this._hass.callService("select", "select_option", { entity_id: id, option: PIPELINE_NAME });
      }
      if (!want.conversation) this._toast(t.saved);
    } catch (err) { this._toast(err?.message || t.failed); }
  }

  async _animTest() {
    const t = this._t;
    try {
      const res = await this._hass.callWS({ type: "hapocket/wakeword/test" });
      this._toast(res.visible ? t.animShown : t.animHidden);
    } catch (err) { this._toast(err?.message || t.failed); }
  }

  // Die Auswahl-Einträge der Erweiterung (Assistent, Ende der Frage) über ihren Schlüssel finden
  _voiceEntity(key) {
    const all = this._hass?.entities || {};
    return Object.keys(all).find((id) => id.startsWith("select.") && all[id].platform === "hapocket" && all[id].translation_key === key);
  }

  async _voiceSelect(key, option) {
    const id = this._voiceEntity(key);
    if (!id) { this._toast(this._t.failed); return; }
    try { await this._hass.callService("select", "select_option", { entity_id: id, option }); this._toast(this._t.saved); }
    catch (err) { this._toast(err?.message || this._t.failed); }
  }

  _voiceRender() {
    const t = this._t, w = this._wake || {}, hass = this._hass;
    const active = this.shadowRoot.activeElement;
    const state = !w.voice_supported ? "old" : !w.voice || !w.enabled ? "off" : !w.voice_connected ? "wait" : (w.voice_state || "idle");
    this._$("#v-state").textContent = t.vs[state] || state;
    this._$("#v-state-ic").className = "ic " + (state === "old" ? "bad" : state === "off" || state === "wait" ? "" : "good");
    if (this._$("#v-on") !== active) this._$("#v-on").checked = !!w.voice;
    this._$("#v-on").disabled = !w.voice_supported;
    this._$("#v-need").hidden = !(w.voice && w.voice_supported && !w.enabled);
    const vol = Number(w.voice_volume ?? -1), volKeys = [-1, 20, 40, 60, 80, 100];
    const near = vol < 0 ? -1 : volKeys.slice(1).reduce((a, b) => (Math.abs(b - vol) < Math.abs(a - vol) ? b : a));
    this._all("input[name=v-vol]").forEach((r) => { r.checked = Number(r.value) === near; r.disabled = !w.voice_supported; });
    const pipe = hass?.states?.[this._voiceEntity("pipeline")], sel = this._$("#v-pipe");
    const opts = pipe?.attributes?.options || [];
    if (sel.dataset.keys !== opts.join("|")) {
      sel.dataset.keys = opts.join("|");
      sel.innerHTML = "";
      for (const o of opts) sel.append(Object.assign(document.createElement("option"), { value: o, textContent: o === "preferred" ? t.voicePreferred : o }));
    }
    sel.disabled = !pipe;
    if (pipe && sel !== active) sel.value = pipe.state;
    const vad = hass?.states?.[this._voiceEntity("vad_sensitivity")];
    this._all("input[name=v-vad]").forEach((r) => { r.checked = r.value === vad?.state; r.disabled = !vad; });
  }

  // change = null: nur den Stand holen
  async _wakeCall(change, quiet = false) {
    const t = this._t;
    try {
      this._wake = await this._hass.callWS(change ? { type: "hapocket/wakeword/set", ...change } : { type: "hapocket/wakeword/get" });
      if (!quiet) this._toast(t.saved);
    } catch (err) {
      if (!quiet) this._toast(err?.message || t.failed);
      if (!this._wake) { const e = this._$("#w-err"); e.textContent = err?.message || t.missing; e.hidden = false; return; }
    }
    this._wakeRender();
  }

  _wakeRender() {
    const t = this._t, w = this._wake;
    if (!w) return;
    this._vmRender();
    const active = this.shadowRoot.activeElement;
    const state = !w.enabled ? "off" : !w.mic ? "nomic" : w.error ? "error" : w.running ? "listening" : "starting";
    this._$("#w-state").textContent = t.ws[state];
    this._$("#w-state-ic").className = "ic " + (state === "listening" ? "good" : state === "off" || state === "starting" ? "" : "bad");
    const lang = this._hass?.language || "en";
    this._$("#w-last").textContent = w.last
      ? new Date(w.last * 1000).toLocaleString(lang, { weekday: "short", hour: "2-digit", minute: "2-digit" }) : t.never;
    this._$("#w-mic").hidden = !(w.enabled && !w.mic);
    const err = this._$("#w-err");
    err.hidden = !(w.enabled && w.mic && w.error); err.textContent = w.error || "";
    if (this._$("#w-on") !== active) this._$("#w-on").checked = !!w.enabled;
    this._$("#w-beep").checked = !!w.beep;
    this._$("#w-wake").checked = !!w.wake;
    const box = this._$("#w-models");
    const keys = Object.keys(w.models || {}).sort();
    if (box.dataset.keys !== keys.join(",")) {
      box.dataset.keys = keys.join(",");
      box.innerHTML = "";
      for (const k of keys) {
        const lab = document.createElement("label");
        const inp = Object.assign(document.createElement("input"), { type: "radio", name: "w-model", value: k });
        inp.addEventListener("change", () => this._wakeCall({ model: k }));
        lab.append(inp, Object.assign(document.createElement("span"), { textContent: w.models[k] }));
        box.append(lab);
      }
    }
    box.querySelectorAll("input").forEach((r) => (r.checked = r.value === w.model));
    const own = this._$("#w-own"), ownKeys = (w.custom || []).join(",");
    if (own.dataset.keys !== ownKeys + "|" + keys.map((k) => w.models[k]).join(",")) {
      own.dataset.keys = ownKeys + "|" + keys.map((k) => w.models[k]).join(",");
      own.innerHTML = "";
      if (!(w.custom || []).length) own.append(Object.assign(document.createElement("small"), { textContent: t.ownWakeNone }));
      for (const id of w.custom || []) {
        const line = Object.assign(document.createElement("span"), { style: "display:flex;gap:8px;align-items:center" });
        const del = Object.assign(document.createElement("button"), { className: "plain", textContent: t.animRemove });
        del.addEventListener("click", () => this._ownWakeRemove(id));
        line.append(Object.assign(document.createElement("small"), { textContent: `${w.models?.[id] || id} (${id})` }), del);
        own.append(line);
      }
    }
    this._all("input[name=w-anim]").forEach((r) => (r.checked = r.value === (w.anim || "eclipse")));
    this._voiceRender();
    const cut = Number(w.cutoff) || 0;
    this._all("input[name=w-sens]").forEach((r) => (r.checked = Math.abs(parseFloat(r.value) - cut) < 0.005));
  }

  // ---- Akkuschutz -------------------------------------------------------------------------------
  _ownIds() { return new Set(Object.values(this._ids || {})); }

  async _guardLoad() {
    this._heatSet({}, true);
    this._haCall({});
    try { this._guard = await this._hass.callWS({ type: "hapocket/battery/get" }); this._guardFill(true); }
    catch (err) { this._$("#g-phase").textContent = err?.message || this._t.missing; }
    clearInterval(this._guardTimer);
    this._guardTimer = setInterval(async () => {
      if (this._tab !== "battery" || !this.isConnected) { clearInterval(this._guardTimer); return; }
      try { this._guard = await this._hass.callWS({ type: "hapocket/battery/get" }); this._guardFill(false); } catch (e) { /* nächstes Mal */ }
      this._heatSet({}, true);
      this._haCall({});
    }, 15000);
  }

  // Kurzer Zustand rechts in der Überschrift eines zugeklappten Abschnitts
  _use(id, text, bad = false) { const el = this._$(`#use-${id}`); el.textContent = text || ""; el.classList.toggle("bad", bad); }

  _guardName() {
    const id = this._$("#g-entity").value.trim();
    const s = id && this._hass.states[id];
    const note = this._$("#g-name");
    note.textContent = !id ? "" : s ? (s.attributes.friendly_name || id) : this._t.unknown;
    note.className = id && !s ? "bad" : "";
  }

  // fields = true: auch die Eingabefelder füllen (nur beim Laden und nach dem Speichern)
  _guardFill(fields) {
    const t = this._t, g = this._guard;
    if (!g) return;
    if (fields) {
      this._$("#g-on").checked = !!g.enabled;
      this._$("#g-entity").value = g.entity || "";
      this._$("#g-low").value = g.low; this._$("#g-high").value = g.high;
      this._guardName();
      this._quietFill();
    }
    this._$("#q-need").hidden = !(g.quiet || []).length || (g.enabled && !!g.entity);
    this._$("#g-level").textContent = g.level == null ? "–" : `${g.level} %`;
    this._$("#g-level-s").textContent = `${t.guardNow} · ${g.charging ? t.charging : t.discharging}`;
    this._$("#g-level-ic").firstElementChild.setAttribute("icon", g.charging ? "mdi:battery-charging" : "mdi:battery");
    const sw = g.switch_state;
    this._$("#g-sw").textContent = !g.entity ? "–" : sw === "on" ? t.on : sw === "off" ? t.offS : "?";
    this._$("#g-sw-ic").className = "ic " + (sw === "on" ? "good" : "");
    this._$("#g-phase").textContent = (t.phase[g.phase] || "").replace("{u}", g.quiet_until || "");
    this._use("guard", g.enabled ? t.on : t.offS, !!g.problem);
    const p = this._$("#g-problem");
    p.hidden = !g.problem; p.textContent = g.problem ? t.problem[g.problem] || g.problem : "";
  }

  /** Ruhezeiten: je Zeile von–bis, jede Änderung wird gleich gespeichert */
  _quietFill() {
    const t = this._t, g = this._guard, list = g.quiet || [], box = this._$("#q-list");
    this._$("#q-sos").checked = g.emergency !== false;
    this._$("#q-sos-row").hidden = !list.length;
    this._$("#q-add").hidden = list.length >= 4;
    box.replaceChildren(...list.map((q, i) => {
      const row = Object.assign(document.createElement("div"), { className: "row" + (i ? "" : " first") });
      const times = document.createElement("span");
      times.style.cssText = "display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center";
      for (const [key, label] of [["start", t.quietFrom], ["end", t.quietTo]]) {
        const input = Object.assign(document.createElement("input"), { type: "time", value: q[key] });
        input.setAttribute("aria-label", label); input.style.cssText = "font:inherit;padding:6px 8px;width:auto;border:1px solid var(--divider-color);border-radius:10px;background:transparent;color:inherit";
        input.addEventListener("change", () => {
          if (!input.value) { input.value = q[key]; return; }
          this._quietSave({ quiet: list.map((x, n) => (n === i ? { ...x, [key]: input.value.slice(0, 5) } : x)) });
        });
        const pair = Object.assign(document.createElement("span"), { textContent: label });
        pair.style.cssText = "display:inline-flex;gap:6px;align-items:center;white-space:nowrap";
        pair.append(input); times.append(pair);
      }
      const del = Object.assign(document.createElement("button"), { className: "plain", textContent: "✕" });
      del.setAttribute("aria-label", t.remove);
      del.addEventListener("click", () => this._quietSave({ quiet: list.filter((_, n) => n !== i) }));
      row.append(times, del);
      return row;
    }));
  }

  async _quietSave(change) {
    try { this._guard = await this._hass.callWS({ type: "hapocket/battery/quiet", ...change }); this._toast(this._t.saved); }
    catch (err) { this._toast(err?.message || this._t.failed); }
    if (this._guard) { this._quietFill(); this._guardFill(false); }   // nicht die Felder darüber: dort kann Ungespeichertes stehen
  }

  // Hitzeschutz: lesen ({}), einstellen ({on})
  async _heatSet(change, quiet = false) {
    const t = this._t;
    try {
      const h = await this._hass.callWS({ type: "hapocket/heat", ...change });
      this._heat = h;
      if (!quiet) this._toast(t.saved);
    } catch (err) { if (!quiet) this._toast(err?.message || t.failed); }
    this._heatFill();
  }

  // Hitzealarm: lesen ({}), Geräte wählen ({entities}), {action: "test"|"stop"}
  async _haCall(change, done) {
    try {
      const a = await this._hass.callWS({ type: "hapocket/heat_alarm", ...change });
      this._$("#ha-phones").textContent = a.phones;
      this._$("#ha-nophone").hidden = a.phones > 0;
      this._$("#ha-stoprow").hidden = !a.ringing;
      this._haList(a.entities || []);
      if (done) this._toast(done);
    } catch (err) { if (done) this._toast(err?.message || this._t.failed); }
  }

  _haList(chosen) {
    const order = { siren: 0, media_player: 1, light: 2 }, icon = { siren: "mdi:bullhorn", media_player: "mdi:speaker", light: "mdi:lightbulb" };
    const dom = (id) => id.split(".")[0], own = this._ownIds();
    const ids = Object.keys(this._hass.states).filter((id) => dom(id) in order && !own.has(id));
    const name = (id) => this._hass.states[id]?.attributes.friendly_name || id;
    for (const id of chosen) if (!ids.includes(id)) ids.push(id);          // gerade nicht da, aber gewählt
    ids.sort((a, b) => order[dom(a)] - order[dom(b)] || name(a).localeCompare(name(b)));
    const list = this._$("#ha-list"), key = ids.map((id) => id + name(id)).join("|");
    if (list.dataset.key !== key || !ids.length) {
      list.dataset.key = key; list.textContent = ids.length ? "" : this._t.haNone;
      for (const id of ids) {
        const row = document.createElement("label");
        row.style.cssText = "display:flex;align-items:center;gap:10px;padding:9px 2px;cursor:pointer";
        const box = Object.assign(document.createElement("input"), { type: "checkbox", value: id });
        box.style.cssText = "flex:none;width:20px;height:20px";
        const ic = document.createElement("ha-icon"); ic.setAttribute("icon", icon[dom(id)]);
        const text = document.createElement("span"); text.textContent = name(id); text.style.cssText = "min-width:0;overflow-wrap:anywhere";
        row.append(box, ic, text); list.append(row);
      }
    }
    list.querySelectorAll("input").forEach((i) => (i.checked = chosen.includes(i.value)));
  }

  _heatFill() {
    const t = this._t, h = this._heat || {}, known = h.state !== undefined;
    this._$("#h-temp").textContent = this._ids ? this._val("battery_temperature") : "–";
    const bad = ["hot", "rest", "alarm"].includes(h.state);
    this._$("#h-temp-ic").className = "ic " + (bad ? "bad" : h.state === "ok" ? "good" : "");
    this._$("#h-state").textContent = known && h.enabled ? t.heatState[h.state] || "" : "";
    this._$("#h-on").checked = !!h.enabled; this._$("#h-on").disabled = !known;
    this._$("#h-noplug").hidden = !h.enabled || !this._guard || !!(this._guard.enabled && this._guard.entity);
  }

  async _guardSave() {
    const t = this._t;
    const msg = {
      type: "hapocket/battery/set",
      enabled: this._$("#g-on").checked,
      entity: this._$("#g-entity").value.trim(),
      low: parseInt(this._$("#g-low").value, 10) || 30,
      high: parseInt(this._$("#g-high").value, 10) || 80,
    };
    try { this._guard = await this._hass.callWS(msg); this._guardFill(true); this._toast(t.saved); }
    catch (err) { this._toast(err?.message || t.failed); if (this._guard) this._$("#g-on").checked = !!this._guard.enabled; }
  }

  _renderMqtt() {
    const t = this._t, m = this._mqtt;
    if (!m) return;
    this._$("#m-need").textContent = t.mqttNeed;
    this._$("#m-need").hidden = m.available;
    this._$("#m-body").hidden = !m.available;
    this._$("#m-lan").checked = m.lan;
    this._use("mqtt", m.available && m.lan ? t.on : t.offS);
    this._$("#m-addr-row").hidden = !m.lan;
    const addr = this._$("#m-addr");
    addr.innerHTML = "";
    if (!m.addresses.length) addr.textContent = t.noWifi;
    for (const a of m.addresses) { addr.append(Object.assign(document.createElement("code"), { textContent: a }), " " + t.port + " "); }
    const box = this._$("#m-users");
    box.innerHTML = "";
    if (!m.users.length) box.append(Object.assign(document.createElement("span"), { textContent: t.noUsers, className: "hint", style: "color:var(--secondary-text-color)" }));
    for (const u of m.users) {
      const chip = Object.assign(document.createElement("span"), { className: "chip" });
      const del = Object.assign(document.createElement("button"), { className: "plain", textContent: "✕", title: `${t.remove}: ${u}` });
      del.setAttribute("aria-label", `${t.remove}: ${u}`);
      del.addEventListener("click", () => this._mqttCall({ type: "hapocket/mqtt/user", name: u, delete: true }));
      chip.append(u, del);
      box.append(chip);
    }
  }

  // --- ESPHome Builder ------------------------------------------------------------------------------
  _onDevice() { return ["127.0.0.1", "localhost"].includes(window.location.hostname); }

  async _espCall(msg, quiet = false) {
    try {
      this._esp = await this._hass.callWS(msg);
      if (!quiet) this._toast(this._t.saved);
    } catch (err) {
      if (!quiet) this._toast(err?.message || this._t.failed);
      if (!this._esp) this._$("#e-detail").textContent = err?.message || this._t.missing;
    }
    this._espRender();
  }

  _espRender() {
    const t = this._t, e = this._esp;
    if (!e) return;
    const on = this._$("#e-on");
    if (this.shadowRoot.activeElement !== on) on.checked = !!e.enabled;
    const st = e.state || "off";
    this._$("#e-state").textContent = t.espStates[st] || st;
    this._use("esp", t.espStates[st] || st, st === "error");
    this._$("#e-state").className = st === "error" ? "bad" : "";
    this._$("#e-detail").textContent = st === "running" ? (e.version ? `ESPHome ${e.version}` : "") : (e.detail || "");
    const ram = this._$("#e-ram");
    ram.hidden = !(e.ram_mb > 0 && e.ram_mb < 2800);
    if (!ram.hidden) ram.textContent = t.espRam(e.ram_mb);
    const open = this._$("#e-open");
    open.disabled = st !== "running";
    this._$("#e-open-hint").textContent = this._onDevice() ? "" : t.espOpenHint;
    const list = this._$("#e-builds");
    const builds = e.builds || [];
    const key = JSON.stringify(builds);
    if (list.dataset.key === key) return;   // nicht bei jedem Abruf neu zeichnen
    list.dataset.key = key;
    if (!builds.length) { list.innerHTML = `<p class="hint">${t.espNoBuilds}</p>`; return; }
    const lang = this._hass?.language || "en";
    list.innerHTML = builds.map((b, i) => `<div class="row${i ? "" : " first"}"><span>${this._esc(b.name)}
        <small>${new Date(b.time * 1000).toLocaleString(lang)} · ${Math.round(b.size / 1024)} kB</small></span>
        <button class="act ghost" data-flash="${i}">${t.espFlash}</button></div>`).join("");
    list.querySelectorAll("button[data-flash]").forEach((btn) => btn.addEventListener("click", async () => {
      const name = builds[Number(btn.dataset.flash)].name;
      if (!window.confirm(t.espFlashAsk(name))) return;
      try { await this._hass.callWS({ type: "hapocket/esphome/flash", name }); this._toast(t.espFlashing); }
      catch (err) { this._toast(err?.message || t.failed); }
    }));
  }

  // --- Speicher schonen -----------------------------------------------------------------------------------
  // --- Geräte hinzufügen: Gefundenes, beliebte Marken und Suche. Einrichten macht der Dialog von Home Assistant ---
  async _addLoad() {
    const t = this._t;
    if (!this._brands) {
      let d;
      try { d = await this._hass.callWS({ type: "integration/descriptions" }); }
      catch (err) { this._$("#ad-list").textContent = err?.message || t.failed; return; }
      const all = { ...d.core.integration, ...d.custom.integration }, names = {};
      this._brands = Object.entries(all).filter(([id]) => id !== "hapocket").map(([id, x]) => {
        const parts = Object.entries(x.integrations || {}).filter(([, p]) => p.config_flow);
        for (const [pid, p] of parts) names[pid] = p.name || x.name;
        names[id] = x.name || id;
        const std = x.iot_standards || [], cls = [x, ...parts.map(([, p]) => p)].map((p) => p.iot_class || "");
        const usable = x.config_flow || parts.length || std.length || x.supported_by;
        return usable && {
          id, name: id === "shelly" ? "Shelly" : x.name || id, brand: !!x.integrations,
          // nur Zigbee: über Zigbee2MQTT, nicht über die Zigbee-Integration von Home Assistant
          zigbee: !x.config_flow && !parts.length && !x.supported_by && std.includes("zigbee"),
          matter: !x.config_flow && !parts.length && !x.supported_by && !std.includes("zigbee") && std.includes("matter"),
          service: !x.integrations && x.integration_type === "service",
          note: cls.some((c) => c.startsWith("local")) ? t.addLocal : cls.some((c) => c.startsWith("cloud")) ? t.addCloud : "",
          find: fold([id, x.name, ...parts.flatMap(([pid, p]) => [pid, p.name]), ALIAS[id]].join(" ")),
        };
      }).filter(Boolean).sort((a, b) => a.name.localeCompare(b.name));
      this._brandNames = names;
    }
    this._addFill();
    try {
      const flows = (await this._hass.callWS({ type: "config_entries/flow/progress" })).filter((f) => f.handler !== "hapocket");
      this._$("#ad-found").hidden = !flows.length;
      this._$("#ad-names").textContent = [...new Set(flows.map((f) => f.context?.title_placeholders?.name || this._brandNames[f.handler] || f.handler))].join(", ");
    } catch (e) { /* dann ohne diese Zeile */ }
  }

  _addFill() {
    const t = this._t, box = this._$("#ad-list"), q = fold(this._$("#ad-q").value.trim());
    const row = (b) => {
      const el = document.createElement("button");
      const img = Object.assign(document.createElement("img"), { alt: "", loading: "lazy", referrerPolicy: "no-referrer" });
      img.addEventListener("error", () => img.replaceWith(Object.assign(document.createElement("i"), { textContent: b.name[0].toUpperCase() })));
      img.src = `https://brands.home-assistant.io/_/${b.id}/icon.png`;
      const text = Object.assign(document.createElement("span"), { textContent: b.name });
      const note = b.zigbee ? t.addZigbee : b.matter ? "Matter" : b.note;
      if (note) text.append(Object.assign(document.createElement("small"), { textContent: note }));
      el.append(img, text);
      el.addEventListener("click", () => {
        if (b.zigbee) { if (this._wiz != null) this._wizGo(WIZARD.indexOf("devices")); else this._show("devices"); this._toast(t.addZbHint); return; }
        this._go(`/config/integrations/dashboard/add?${b.brand && !b.matter ? "brand" : "domain"}=${b.matter ? "matter" : b.id}`);
      });
      return el;
    };
    const head = (text) => Object.assign(document.createElement("h3"), { textContent: text });
    if (q) {
      // zuerst, was mit dem Gesuchten anfängt
      const hits = this._brands.filter((b) => q.split(" ").every((w) => b.find.includes(w)))
        .sort((a, b) => fold(b.name).startsWith(q) - fold(a.name).startsWith(q));
      box.replaceChildren(...(hits.length ? hits.slice(0, 60).map(row)
        : [Object.assign(document.createElement("p"), { className: "hint", textContent: t.addNone })]));
    } else {
      const top = POPULAR.map((id) => this._brands.find((b) => b.id === id)).filter(Boolean);
      box.replaceChildren(head(t.addPop), ...top.map(row), head(t.addAll), ...this._brands.filter((b) => !b.service).map(row));
    }
    box.scrollTop = 0;
  }

  // --- Assistent: zeigt nacheinander die Seiten, von jeder nur das mit data-w -------------------------------
  _wizGo(step) {
    const t = this._t;
    if (step >= WIZARD.length) { this._wizEnd(false); return; }
    this._wiz = step = Math.max(0, step);
    try { sessionStorage.setItem("hapocket-wiz", "1"); } catch (e) { /* egal */ }
    this._hass.callWS({ type: "hapocket/wizard", step }).catch(() => { /* dann beginnt er beim nächsten Mal von vorn */ });
    if (this._svc) { this._svc.wizard = step; this._svc.ask = false; }
    const fill = (x) => x.replace("{i}", step + 1).replace("{n}", WIZARD.length);
    this._$("#wz-n").textContent = fill(t.wzStep);
    this._$("#wz-bar").style.width = `${((step + 1) / WIZARD.length) * 100}%`;
    this._$("#wz-back").style.visibility = step ? "" : "hidden";
    this._$("#wz-next").textContent = step === WIZARD.length - 1 ? t.addDone : t.wzNext;
    this._show(WIZARD[step]);
    if (WIZARD[step] === "welcome") { if (this._svc) this._svcFill(); else this._svcLoad(); }
    this._$(".hero").scrollIntoView({ block: "start" });
  }

  /** Weiter: Angehaktes und Eingetipptes gilt, ohne dass man vorher noch auf „Einrichten“ oder „Speichern“ tippen muss */
  async _wizNext() {
    const next = this._$("#wz-next"), page = WIZARD[this._wiz];
    if (page === "welcome") {
      const ids = [...this._all('[data-page="welcome"] .svc input:checked')].map((c) => c.value);
      if (ids.length) { await this._svcAdd(ids, next); next.disabled = false; if (WIZARD[this._wiz] === page) next.textContent = this._t.wzNext; return; }
    }
    if (page === "battery" && this._guard) {
      const g = this._guard, val = (id) => this._$(id).value.trim();
      if (val("#g-entity") !== (g.entity || "") || val("#g-low") !== String(g.low) || val("#g-high") !== String(g.high)) {
        next.disabled = true; await this._guardSave(); next.disabled = false;
        if (val("#g-entity") !== (this._guard.entity || "") || val("#g-low") !== String(this._guard.low)) return;   // Fehler steht unten
      }
    }
    this._wizGo(this._wiz + 1);
  }

  _wizEnd(early) {
    const first = this._wizFirst;
    this._wiz = null; this._wizFirst = false;
    try { sessionStorage.removeItem("hapocket-wiz"); } catch (e) { /* egal */ }
    this._hass.callWS({ type: "hapocket/wizard", step: -1 }).catch(() => { /* egal */ });
    if (this._svc) this._svc.wizard = null;
    this._wizButton();
    this._show("overview");
    if (early) this._toast(this._t.wzEndTip);
    if (first) this._go("/");
  }

  _wizButton() {
    const t = this._t, at = this._svc?.wizard;
    this._$("#wz-go").textContent = at ? t.wzResume.replace("{i}", at + 1).replace("{n}", WIZARD.length) : t.wzStart;
  }

  /** Nach „Ausprobieren“: zeigen, was verstanden und geantwortet wurde */
  async _vmHeard() {
    const t = this._t, el = this._$("#vm-heard"), run = (this._heardRun = (this._heardRun || 0) + 1);
    el.hidden = false; el.textContent = t.vtListen;
    for (let i = 0; i < 40 && run === this._heardRun && this.isConnected; i++) {
      await new Promise((r) => setTimeout(r, 1000));
      let v;
      try { v = await this._hass.callWS({ type: "hapocket/voice/last" }); } catch (e) { continue; }
      if (run !== this._heardRun) return;
      const lines = [];
      if (v.heard) lines.push(t.vtHeard.replace("{x}", v.heard));
      if (v.answer) lines.push(t.vtAnswer.replace("{x}", v.answer));
      if (v.error) lines.push(v.error === "stt-no-text-recognized" ? t.vtNoText : t.vtError.replace("{x}", v.error));
      if (lines.length) el.textContent = lines.join("\n");
      if (v.answer || v.error) return;
      if (i === 24 && !v.heard) { el.textContent = t.vtNothing; return; }
    }
  }

  // --- Nützliche Dienste: einmal nach der ersten Einrichtung (Seite „welcome“), sonst unter „Verbindungen“ ----
  async _svcLoad() {
    try { this._svc = await this._hass.callWS({ type: "hapocket/services" }); } catch (e) { return; }
    this._wizButton();
    if (this._wiz == null && !this._wizSeen) {
      this._wizSeen = true;
      let here = false;   // in dieser Sitzung begonnen und nur kurz weg (z. B. zum Hinzufügen eines Geräts)
      try { here = sessionStorage.getItem("hapocket-wiz") === "1"; } catch (e) { /* egal */ }
      if (this._svc.ask) { this._wizFirst = true; this._wizGo(0); return; }
      if (here && this._svc.wizard != null) { this._wizGo(this._svc.wizard); return; }
    }
    this._svcFill();
  }

  _svcFill() {
    const t = this._t, ask = this._tab === "welcome";
    const box = this._$(`[data-page="${ask ? "welcome" : "devices"}"] .svc`);
    const open = this._svc.services.filter((x) => !x.on);
    box.replaceChildren(...this._svc.services.map((x, i) => {
      const row = Object.assign(document.createElement("label"), { className: "row" + (i ? "" : " first") });
      const text = Object.assign(document.createElement("span"), { textContent: t.svcList[x.id][0] });
      text.append(Object.assign(document.createElement("small"), { textContent: t.svcList[x.id][1] }));
      if (x.on) {
        const ok = Object.assign(document.createElement("ha-icon"), { icon: "mdi:check-circle" });
        ok.setAttribute("icon", "mdi:check-circle"); ok.setAttribute("aria-label", t.on);
        ok.style.cssText = "flex:none;color:var(--success-color, #43a047)";
        row.append(text, ok);
      } else {
        const c = Object.assign(document.createElement("input"), { type: "checkbox", value: x.id, checked: ask && x.suggested });
        c.style.cssText = "flex:none;width:22px;height:22px;accent-color:var(--primary-color)";
        if (!ask) c.addEventListener("change", () => { add.disabled = !box.querySelector("input:checked"); });
        row.append(text, c);
      }
      return row;
    }));
    if (!open.length) return;
    box.append(Object.assign(document.createElement("p"), { className: "hint", textContent: t.svcNet }));
    if (ask) return;   // im Assistenten richtet „Weiter“ ein
    const bar = Object.assign(document.createElement("div"), { className: "row" });
    const acts = document.createElement("span"); acts.style.cssText = "flex:none;display:flex;gap:8px;margin-inline-start:auto";
    const add = Object.assign(document.createElement("button"), { className: "act", textContent: t.svcAdd });
    add.disabled = !box.querySelector("input:checked");
    add.addEventListener("click", () => this._svcAdd([...box.querySelectorAll("input:checked")].map((c) => c.value), add));
    acts.append(add); bar.append(document.createElement("span"), acts); box.append(bar);
  }

  async _svcAdd(ids, button) {
    const t = this._t, ask = this._tab === "welcome";
    button.disabled = true;
    if (ids.length) { button.textContent = t.svcWait; this._toast(t.svcWait); }
    try { this._svc = await this._hass.callWS({ type: "hapocket/services", add: ids }); }
    catch (err) { this._toast(err?.message || t.failed); this._svcFill(); return; }
    const failed = this._svc.failed.map((id) => t.svcList[id][0]).join(", ");
    if (failed) this._toast(t.svcFailed.replace("{s}", failed)); else if (ids.length) this._toast(t.saved);
    if (ask && !failed) this._wizGo(1); else { this._svcFill(); if (ask) this._all('[data-page="welcome"] .svc input').forEach((c) => (c.checked = false)); }   // noch einmal „Weiter“ geht dann weiter
  }

  /** Home Assistant nachts selbst aktualisieren: lesen (ohne Wert) oder schalten */
  async _autoUpd(enabled) {
    const t = this._t;
    let r;
    try {
      r = await this._hass.callWS({ type: "hapocket/autoupdate", ...(enabled === undefined ? {} : { enabled }) });
      if (enabled !== undefined) this._toast(t.saved);
    } catch (err) {
      if (enabled !== undefined) { this._toast(err?.message || t.failed); this._$("#u-auto").checked = !enabled; }
      return;
    }
    this._$("#u-auto-row").hidden = false;
    this._$("#u-auto").checked = r.enabled;
    this._$("#u-auto-s").textContent = r.enabled ? (t.autoUpdStates[r.state] || "").replace("{v}", r.latest) : "";
  }

  async _wearCall(msg, quiet = false) {
    try { this._wear = await this._hass.callWS(msg); if (!quiet) this._toast(this._t.saved); }
    catch (err) { if (!quiet) this._toast(err?.message || this._t.failed); }
    const t = this._t, w = this._wear;
    if (!w) return;
    this._all('input[name="wrc"]').forEach((r) => { r.checked = Number(r.value) === w.commit; });
    this._$("#wr-state").textContent = t.wearStates[w.commit_state] || w.commit_state || "";
    this._$("#wr-quiet").checked = !!w.quiet;
    this._$("#wr-hidden").textContent = w.quiet ? t.wearHidden(w.hidden || 0) : "";
  }

  // --- Backup --------------------------------------------------------------------------------------------
  async _bakCall(quiet = true) {
    try { this._bak = await this._hass.callWS({ type: "hapocket/backup/get" }); }
    catch (err) { if (!quiet) this._toast(err?.message || this._t.failed); }
    this._bakRender();
  }

  async _bakNow() {
    const b = this._$("#b-now");
    b.disabled = true; b.textContent = this._t.bakRunning;
    try { this._bak = await this._hass.callWS({ type: "hapocket/backup/now" }); this._toast(this._t.bakDone); }
    catch (err) { this._toast(err?.message || this._t.failed); }
    b.disabled = false; b.textContent = this._t.bakNow;
    this._bakRender();
    this._resLoad();
  }

  // --- Wiederherstellen ----------------------------------------------------------------------------------
  async _resLoad() {
    let list;
    try { list = (await this._hass.callWS({ type: "hapocket/backup/list" })).backups; } catch (e) { return; }
    const t = this._t, box = this._$("#b-list");
    box.textContent = list.length ? "" : t.resNone;
    list.forEach((b, i) => {
      const when = new Date(b.date).toLocaleString(this._hass?.language || undefined, { dateStyle: "medium", timeStyle: "short" });
      const row = Object.assign(document.createElement("div"), { className: "row" + (i ? "" : " first") });
      const text = Object.assign(document.createElement("span"), { textContent: when });
      text.append(Object.assign(document.createElement("small"), { textContent: `${b.name} · ${b.where.join(", ")} · ${Math.max(1, Math.round(b.size / 1e6))} MB${b.newer ? ` · ${t.resNewer.replace("{v}", b.version)}` : ""}` }));
      const go = Object.assign(document.createElement("button"), { className: "act ghost", textContent: t.resGo, disabled: b.newer });
      go.addEventListener("click", () => this._resStart(b, when));
      const del = Object.assign(document.createElement("button"), { className: "plain", title: t.resDel });
      del.setAttribute("aria-label", t.resDel); del.style.minHeight = del.style.minWidth = "40px";
      del.append(Object.assign(document.createElement("ha-icon"), { icon: "mdi:delete-outline" }));
      del.addEventListener("click", () => this._resDelete(b, when));
      const acts = document.createElement("span"); acts.style.cssText = "flex:none;display:flex;gap:4px;align-items:center";
      acts.append(del, go); row.append(text, acts); box.append(row);
    });
  }

  async _resStart(b, when) {
    const t = this._t;
    if (this._restoring || !window.confirm(t.resAsk.replace("{d}", when))) return;
    this._restoring = true;
    const buttons = this._all("#b-list button"); buttons.forEach((x) => (x.disabled = true));
    try {
      let password;
      for (;;) {
        this._toast(t.resRun);
        const r = await this._hass.callWS({ type: "hapocket/backup/restore", backup_id: b.id, agent_id: b.agent, ...(password ? { password } : {}) });
        if (r.ok) break;
        password = (window.prompt(password ? `${t.resBadKey}. ${t.resKey}` : t.resKey) || "").trim();
        if (!password) break;
      }
    } catch (err) { if (err?.message) this._toast(err.message); /* ohne Text: Home Assistant startet gerade neu */ }
    this._restoring = false;
    this._resLoad();
  }

  async _resDelete(b, when) {
    const t = this._t;
    if (this._restoring || !window.confirm(t.resDelAsk.replace("{d}", when).replace("{w}", b.where.join(", ")))) return;
    this._all("#b-list button").forEach((x) => (x.disabled = true));
    try {
      const errors = Object.values((await this._hass.callWS({ type: "backup/delete", backup_id: b.id })).agent_errors || {});
      this._toast(errors.length ? errors.join(" ") : t.resDeleted);
    } catch (err) { this._toast(err?.message || t.failed); }
    await this._resLoad(); this._bakCall(true);
  }

  async _resUpload(file) {
    const t = this._t, b = this._$("#b-file");
    b.disabled = true; this._toast(t.animUploading);
    try {
      const body = new FormData();
      body.append("file", file, file.name);
      const resp = await this._hass.fetchWithAuth("/api/backup/upload?agent_id=backup.local", { method: "POST", body });
      if (!resp.ok) throw new Error((await resp.text()) || `HTTP ${resp.status}`);
      await this._resLoad(); this._bakCall(true);
      this._toast(t.resAdded);
    } catch (err) { this._toast(err?.message || t.failed); }
    b.disabled = false;
  }

  _bakRender() {
    const t = this._t, b = this._bak;
    if (!b || !b.available) return;
    const fmt = (iso) => { try { return new Date(iso).toLocaleString(this._hass?.language || undefined, { dateStyle: "medium", timeStyle: "short" }); } catch (e) { return iso; } };
    this._$("#b-last").textContent = b.last_backup ? fmt(b.last_backup) : t.bakNever;
    this._use("bak", b.last_backup ? new Date(b.last_backup).toLocaleDateString(this._hass?.language || undefined, { day: "numeric", month: "short" }) : t.bakNever, !b.offsite);
    this._notices(this._state("esp_connected")?.state === "off");
    this._$("#b-warn").hidden = !!b.offsite;
    this._$("#b-ok").hidden = !b.offsite;
    if (b.running) { this._$("#b-now").disabled = true; this._$("#b-now").textContent = t.bakRunning; }
    const sd = b.sd || {}, app = sd.app || {}, found = !!app.found, ha = sd.ha || "missing";
    this._$("#b-sd-app").textContent = sd.app ? (found ? t.yes : t.no) : "–";
    this._$("#b-sd-ha").textContent = ha === "ok" ? t.yes : t.no;
    this._$("#b-sd-agent").textContent = sd.agent ? t.yes : t.no;
    let m;
    if (ha === "ok" && sd.agent) m = t.bakSdOk;
    else if (ha.startsWith("readonly")) m = `${t.bakSdRo} ${ha.slice(10)}`;
    else if (sd.app && !found) m = t.bakSdNoCard;
    else if (found) m = t.bakSdRestart;
    else m = "";
    this._$("#b-sd-msg").textContent = m;
  }

  // Etwas in der App am Gerät öffnen; true: Sie war zu sehen und hat es geöffnet
  async _appOpen(what, quiet = false) {
    try {
      const r = await this._hass.callWS({ type: "hapocket/app/open", what });
      if (!r.opened) { if (!quiet) this._toast(this._t.notOpen); return false; }
      if (!this._onDevice()) this._toast(this._t.opened);
      return true;
    } catch (err) { this._toast(err?.message || this._t.failed); return true; }
  }

  _go(path) {
    history.pushState(null, "", path);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
  }

  // --- Fernzugriff ---------------------------------------------------------------------------------------
  async _remCall(msg, quiet = false, okText = null) {
    let ok = true;
    try {
      this._rem = await this._hass.callWS(msg);
      if (!quiet) this._toast(okText || this._t.saved);
    } catch (err) {
      ok = false;
      if (!quiet) this._toast(err?.message || this._t.failed);
      if (!this._rem) this._$("#r-detail").textContent = err?.message || this._t.missing;
    }
    this._remRender();
    return ok;
  }

  _remRender() {
    const t = this._t, r = this._rem;
    if (!r) return;
    const on = this._$("#r-on");
    if (this.shadowRoot.activeElement !== on) on.checked = !!r.enabled;
    const st = r.state || "off";
    this._$("#r-state").textContent = t.remStates[st] || st;
    this._use("rem", t.remStates[st] || st, st === "error");
    this._$("#r-state").className = st === "error" ? "bad" : "";
    this._$("#r-detail").textContent = st === "running"
      ? [r.dns_name || r.tailnet, r.version ? `Tailscale ${r.version}` : ""].filter(Boolean).join(" · ")
      : (r.detail || "");
    const running = st === "running" && r.url;
    this._$("#r-addr-row").hidden = !running;
    this._$("#r-addr").textContent = r.url || "";
    this._$("#r-safe").hidden = !running;
    this._$("#r-login-box").hidden = !(r.enabled && (st === "needs_login" || r.logging_in || r.login_error));
    this._$("#r-login").disabled = !!r.logging_in || !(st === "needs_login" || st === "running");
    const link = this._$("#r-link");
    this._$("#r-link-row").hidden = !(r.auth_url || r.logging_in);
    link.hidden = !r.auth_url;
    if (r.auth_url) link.href = r.auth_url;
    this._$("#r-link-text").textContent = r.auth_url ? r.auth_url : (r.logging_in ? t.remLinkWait : "");
    const err = this._$("#r-err");
    err.hidden = !r.login_error; err.textContent = r.login_error || "";
    this._$("#r-logout").disabled = !(r.enabled && st === "running");
    for (const [id, v] of [["#r-host", r.hostname], ["#r-server", r.server]]) {
      const el = this._$(id);
      if (this.shadowRoot.activeElement !== el && !el.dataset.touched) el.value = v || "";
    }
  }

  _esc(s) { return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }

  _toast(text) {
    const m = this._$("#msg");
    m.textContent = text; m.classList.add("on");
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => m.classList.remove("on"), 2200);
  }

  // Größe der Uhr und Helligkeit im Standby lesen ({}) oder setzen ({size}, {brightness}), dazu die Schriftart ({font})
  async _sizeCall(change) {
    const el = this._$("#size");
    try {
      const r = await this._hass.callWS({ type: "hapocket/standby/size", ...change });
      el.disabled = r.size == null;                       // ältere App
      if (r.size != null) el.value = r.size;
      const dim = this._$("#dim");
      dim.disabled = r.brightness == null;
      if (r.brightness != null) { dim.value = r.brightness; this._$("#dim-v").textContent = `${r.brightness} %`; }
      const font = this._$("#font");
      font.disabled = !r.fonts?.length;
      if (r.fonts?.length) {
        font.replaceChildren(...r.fonts.map((f) => new Option(this._t.fonts[f] || f, f)));
        font.value = r.font;
      }
      if (Object.keys(change).length) this._toast(this._t.saved);
    } catch (err) { if (Object.keys(change).length) this._toast(err?.message || this._t.failed); }
    this._preview();
  }

  _preview() {
    if (!this._built) return;
    const size = parseInt(this._$("#size").value, 10) || 100;
    this._$("#size-v").textContent = `${size} %`;
    // Android-Namen kennt auch die Browser-Ansicht auf dem Gerät; anderswo gilt die ähnlichste Grundschrift
    const font = this._$("#font").value || "sans-serif-thin";
    const base = /cursive|casual/.test(font) ? "cursive" : /mono/.test(font) ? "monospace" : font === "serif" ? "serif" : "Roboto, sans-serif";
    this._$("#pt").style.fontFamily = font === base ? base : `"${font}", ${base}`;
    this._$("#pt").style.fontWeight = /thin/.test(font) ? 200 : /light/.test(font) ? 300 : /medium/.test(font) ? 500 : /black/.test(font) ? 900 : 400;
    this._$("#pt").style.fontSize = `${0.24 * size}cqh`;
    this._$("#pd").style.fontSize = `${0.05 * size}cqh`;
    this._$("#pl").style.fontSize = `${0.046 * size}cqh`;
    const checked = this.shadowRoot.querySelector("input[name=style]:checked");
    const clock = (checked ? checked.value : this._state("standby_style")?.state) !== "black";
    const now = new Date();
    const lang = this._hass?.language || "en";
    this._$("#pt").textContent = clock ? now.toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit", hour12: false }) : "";
    this._$("#pd").textContent = clock && this._date ? now.toLocaleDateString(lang, { weekday: "long", day: "numeric", month: "long" }) : "";
    if (this._loaded) this._readItems();
    this._$("#pl").textContent = clock ? this._items.map((i) => this._line(i)).filter(Boolean).join("\n") : "";
  }
}

customElements.define("hapocket-panel", HaPocketPanel);

// Direkt nach dem Start von Home Assistant kann die Seite ohne diesen Zusatz geladen worden sein
import(new URL("./sidebar.js", import.meta.url).href).catch(() => {});
