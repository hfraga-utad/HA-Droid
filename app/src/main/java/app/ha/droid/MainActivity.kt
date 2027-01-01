package app.ha.droid

import android.annotation.SuppressLint
import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.os.Bundle
import android.os.PowerManager
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

/**
 * Zeigt Home Assistant auf der ganzen Fläche. Läuft es (noch) nicht, steht dort der Startbildschirm mit „Start“.
 * Alles Technische (Stoppen, Protokoll, Funkstick flashen …) liegt im Menü „Erweitert“ ([showAdvanced]); dorthin
 * führen der Startbildschirm, die Seite „Android-Einstellungen“ in Home Assistant und die Benachrichtigung.
 */
class MainActivity : Activity() {

    private lateinit var logView: TextView
    private lateinit var logScroll: ScrollView
    private lateinit var logBox: LinearLayout
    private lateinit var web: WebView

    private val logListener: (String) -> Unit = { line ->
        logView.append(line + "\n")
        if (logView.lineCount > 600) logView.text = AppLog.snapshot().joinToString("\n", postfix = "\n")
        logScroll.post { logScroll.fullScroll(View.FOCUS_DOWN) }
    }
    private val statusListener: (String) -> Unit = { refreshStart() }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        AppLog.init(this)

        val dp = resources.displayMetrics.density
        val content = FrameLayout(this).apply { setBackgroundColor(Color.rgb(17, 24, 39)) }
        logView = TextView(this).apply {
            setTextColor(Color.rgb(209, 213, 219)); typeface = Typeface.MONOSPACE; textSize = 10f
            setTextIsSelectable(true); setPadding((8 * dp).toInt(), (8 * dp).toInt(), (8 * dp).toInt(), (8 * dp).toInt())
            text = AppLog.snapshot().joinToString("\n", postfix = "\n")
        }
        logScroll = ScrollView(this).apply { addView(logView) }
        web = buildWeb()
        content.addView(web, FrameLayout.LayoutParams(-1, -1))
        content.addView(buildStart(dp), FrameLayout.LayoutParams(-1, -1))
        // Über Zigbee2MQTT/ESPHome: zurück zu Home Assistant (wie die Zurück-Taste, nur sichtbar)
        siteBack = Button(this).apply {
            text = tr("←  Home Assistant", "←  Home Assistant"); isAllCaps = false; textSize = 14f; setTextColor(Color.WHITE)
            background = pill(Color.argb(225, 0x4a, 0x3c, 0xc4), dp); elevation = 8 * dp; visibility = View.GONE
            setPadding((18 * dp).toInt(), 0, (18 * dp).toInt(), 0)
            setOnClickListener { showWeb() }
        }
        content.addView(siteBack, FrameLayout.LayoutParams(-2, (44 * dp).toInt(), Gravity.BOTTOM or Gravity.START).apply {
            setMargins((16 * dp).toInt(), 0, 0, (16 * dp).toInt())
        })
        // Protokoll: nur auf Wunsch, liegt über allem anderen
        logBox = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setBackgroundColor(Color.rgb(17, 24, 39)); isClickable = true
            elevation = 10 * dp; visibility = View.GONE
            addView(LinearLayout(this@MainActivity).apply {
                fun b(label: String, go: () -> Unit) = Button(this@MainActivity).apply { text = label; isAllCaps = false; textSize = 14f; setOnClickListener { go() } }
                addView(b(tr("←  Zurück", "←  Back")) { showLog(false) })
                addView(View(this@MainActivity), LinearLayout.LayoutParams(0, 1, 1f))
                addView(b(tr("Diagnose teilen", "Share diagnostics")) { askDiagnose() })
            })
            addView(logScroll, LinearLayout.LayoutParams(-1, 0, 1f))
        }
        content.addView(logBox, FrameLayout.LayoutParams(-1, -1))
        // Knopf rechts unten: Panel (Vollbild) verlassen. Dunkler Kreis mit Symbol, auf jedem Hintergrund sichtbar.
        panelExit = android.widget.ImageView(this).apply {
            setImageResource(R.drawable.ic_panel_exit)
            scaleType = android.widget.ImageView.ScaleType.CENTER
            background = android.graphics.drawable.GradientDrawable().apply {
                shape = android.graphics.drawable.GradientDrawable.OVAL
                setColor(Color.argb(170, 17, 24, 39)); setStroke((1 * dp).toInt(), Color.argb(120, 255, 255, 255))
            }
            elevation = 8 * dp
            visibility = View.GONE
            contentDescription = tr("Vollbild beenden", "Exit full screen")
            setOnClickListener { setPanel(false) }
        }
        content.addView(panelExit, FrameLayout.LayoutParams((48 * dp).toInt(), (48 * dp).toInt(), Gravity.BOTTOM or Gravity.END).apply {
            setMargins(0, 0, (16 * dp).toInt(), (16 * dp).toInt())
        })
        // Standby: schwarze Fläche über allem, wahlweise mit stark gedimmter Uhr und Infos. Antippen weckt.
        standbyClock = TextView(this).apply {
            textSize = 96f; setTextColor(Color.rgb(96, 96, 96)); gravity = Gravity.CENTER
            typeface = Typeface.create("sans-serif-thin", Typeface.NORMAL)
        }
        standbyDate = TextView(this).apply { textSize = 22f; setTextColor(Color.rgb(80, 80, 80)); gravity = Gravity.CENTER }
        standbyInfo = TextView(this).apply {
            textSize = 20f; setTextColor(Color.rgb(72, 72, 72)); gravity = Gravity.CENTER
            setLineSpacing(6 * dp, 1f); setPadding(0, (28 * dp).toInt(), 0, 0)
        }
        standbyBox = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
            addView(standbyClock); addView(standbyDate); addView(standbyInfo)
        }
        standbyView = FrameLayout(this).apply {
            setBackgroundColor(Color.BLACK); visibility = View.GONE; elevation = 16 * dp
            isClickable = true; contentDescription = tr("Standby – antippen zum Aufwecken", "Standby – tap to wake")
            addView(standbyBox, FrameLayout.LayoutParams(-2, -2, Gravity.CENTER))
            setOnClickListener { setStandby(false) }
        }
        content.addView(standbyView, FrameLayout.LayoutParams(-1, -1))
        setContentView(content)
        showWeb()
        Screen.attach(this)
        // Baut Android die Ansicht neu auf (z. B. andere Schriftgröße oder Sprache), gilt der Standby aus der alten
        // Ansicht noch, seine schwarze Fläche aber nicht: das Bild bliebe dunkel und Antippen würde nicht wecken.
        val inStandby = Screen.standby && savedInstanceState != null
        Screen.standby = false
        if (Screen.panelMode(this)) setPanel(true, save = false)
        if (inStandby) setStandby(true)

        WebView.setWebContentsDebuggingEnabled(true) // erlaubt Diagnose per Chrome/adb
        // Beim Öffnen direkt starten (z. B. nach Update oder "Beenden erzwingen"), außer der Nutzer hat gestoppt
        // Vor der ersten Einrichtung: Speicher, RAM und WLAN prüfen und ggf. erst nachfragen
        if (!HaService.running && AppLog.status != St.STOPPED) startWithCheck()
        // Willkommensbildschirm erklärt Akku & Autostart selbst; ohne ihn direkt nach der Akku-Ausnahme fragen
        if (savedInstanceState == null && OnboardingActivity.shouldShow(this)) OnboardingActivity.start(this)
        else askBatteryExemption(force = false)
        askBluetooth()
        if (WakeWord.enabled(this) && !WakeWord.hasMic(this)) askMic() else askCamera()   // nacheinander, nicht gleichzeitig
        offerAppUpdate(fromNotification = intent?.getBooleanExtra("app_update", false) == true)
        if (savedInstanceState == null) openFrom(intent)
    }

    /** Aus einer Benachrichtigung geöffnet: gleich das Protokoll oder „Erweitert“ zeigen. */
    private fun openFrom(i: Intent?) {
        val what = i?.getStringExtra("open") ?: return
        i.removeExtra("open")
        open(what)
    }

    /** Teile der App öffnen – auch von der Seite „Android-Einstellungen“ in Home Assistant aus (LocalApi /app/open). */
    fun open(what: String) {
        if (isFinishing) return
        setStandby(false)
        when (what) {
            "advanced" -> showAdvanced()
            "log" -> showLog(true)
            "zigbee" -> openZigbee()
            "esphome" -> openEspHome()
            "flash" -> askFlashEsp()
            "background" -> askBatteryExemption(force = true)
            "help" -> OnboardingActivity.start(this)
            "diagnose" -> askDiagnose()
        }
    }

    /** Die Ansicht für Home Assistant (und Zigbee2MQTT/ESPHome). */
    @SuppressLint("SetJavaScriptEnabled")
    private fun buildWeb(): WebView {
        return WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.mediaPlaybackRequiresUserGesture = false
            webViewClient = object : WebViewClient() {
                override fun onReceivedError(v: WebView, req: WebResourceRequest, err: WebResourceError) {
                    // Home Assistant (noch) nicht erreichbar: statt der Android-Fehlerseite den Warte-Hinweis
                    // zeigen; die Prüfung in [haCheck] lädt neu, sobald es wieder antwortet.
                    if (!req.isForMainFrame) return
                    if (onOtherSite()) siteDown() else setHaReady(false)
                }
                override fun onPageFinished(v: WebView, url: String?) {
                    // Zuletzt offene HA-Seite merken (z. B. ein Dashboard), damit ein Neuladen dorthin zurückführt
                    if (url != null && url.startsWith(haUrl) && haReady) lastHaPage = url
                    applyHaChrome()
                    if (url != null && url.startsWith(haUrl)) v.evaluateJavascript(SIDEBAR_JS, null)
                }
                override fun onRenderProcessGone(v: WebView, d: android.webkit.RenderProcessGoneDetail): Boolean {
                    rebuildWeb(v, d.didCrash())
                    return true   // sonst beendet Android die ganze App samt Home Assistant
                }
            }
            // Anmeldungen (z. B. OneDrive) öffnet Home Assistant in einem neuen Fenster
            settings.setSupportMultipleWindows(true)
            settings.javaScriptCanOpenWindowsAutomatically = true
            webChromeClient = object : android.webkit.WebChromeClient() {
                override fun onCreateWindow(view: WebView, isDialog: Boolean, isUserGesture: Boolean, resultMsg: android.os.Message): Boolean {
                    val transport = resultMsg.obj as? WebView.WebViewTransport ?: return false
                    transport.webView = openPopup()
                    resultMsg.sendToTarget()
                    return true
                }
                // Datei auswählen: Backup hochladen, eigenes Weckwort, Animation …
                override fun onShowFileChooser(v: WebView, done: android.webkit.ValueCallback<Array<android.net.Uri>>, p: FileChooserParams): Boolean {
                    fileChosen?.onReceiveValue(null)
                    fileChosen = done
                    val pick = Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
                        .putExtra(Intent.EXTRA_ALLOW_MULTIPLE, p.mode == FileChooserParams.MODE_OPEN_MULTIPLE)
                    return try { startActivityForResult(pick, REQ_FILE); true } catch (_: Exception) { fileChosen = null; false }
                }
            }
            // Herunterladen (z. B. ein Backup) kann die Ansicht nicht selbst: Der Browser übernimmt, die Adresse ist schon freigegeben
            setDownloadListener { link, _, _, _, _ ->
                if (link.startsWith("http")) try { startActivity(Intent(Intent.ACTION_VIEW, android.net.Uri.parse(link))) }
                catch (_: Exception) { android.widget.Toast.makeText(this@MainActivity, tr("Kein Browser zum Herunterladen gefunden", "No browser found for the download"), android.widget.Toast.LENGTH_LONG).show() }
            }
        }
    }

    private var fileChosen: android.webkit.ValueCallback<Array<android.net.Uri>>? = null

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(code: Int, result: Int, data: Intent?) {
        @Suppress("DEPRECATION") super.onActivityResult(code, result, data)
        if (code != REQ_FILE) return
        val clip = data?.clipData
        val files = when {
            result != RESULT_OK -> null
            clip != null -> Array(clip.itemCount) { clip.getItemAt(it).uri }
            else -> data?.data?.let { arrayOf(it) }
        }
        fileChosen?.onReceiveValue(files)
        fileChosen = null
    }

    private var webCrashes = 0
    private var lastWebCrash = 0L

    /**
     * Android hat den Anzeige-Prozess der WebView beendet (Absturz oder zu wenig Arbeitsspeicher). Die alte
     * Ansicht ist damit unbrauchbar: durch eine neue ersetzen und dieselbe Seite laden. Home Assistant läuft weiter.
     */
    private fun rebuildWeb(dead: WebView, crashed: Boolean) {
        if (dead !== web) return
        AppLog.i(tr("Anzeige ${if (crashed) "abgestürzt" else "von Android beendet (wenig Arbeitsspeicher)"} – wird neu geladen, Home Assistant läuft weiter", "Display ${if (crashed) "crashed" else "closed by Android (low memory)"} – reloading, Home Assistant keeps running"))
        dead.removeCallbacks(haCheck)
        val parent = dead.parent as? android.view.ViewGroup
        val index = parent?.indexOfChild(dead) ?: 0
        parent?.removeView(dead)
        dead.destroy()
        web = buildWeb()
        parent?.addView(web, index, FrameLayout.LayoutParams(-1, -1))
        val site = loadedSite ?: haUrl
        loadedSite = null
        haReady = false   // die nächste Prüfung lädt die zuletzt offene Seite
        // Stirbt sie gleich wieder, langsamer werden statt im Kreis zu laden
        val now = android.os.SystemClock.elapsedRealtime()
        webCrashes = if (now - lastWebCrash < 60_000) webCrashes + 1 else 0
        lastWebCrash = now
        val again = web
        ui.postDelayed({
            if (web !== again || isDestroyed) return@postDelayed
            showWeb(site)
            if (checking) { web.removeCallbacks(haCheck); web.post(haCheck) }
        }, if (webCrashes == 0) 300L else minOf(webCrashes, 6) * 10_000L)
    }

    override fun onNewIntent(intent: Intent?) {
        super.onNewIntent(intent)
        if (intent?.getBooleanExtra("app_update", false) == true) offerAppUpdate(fromNotification = true)
        openFrom(intent)
    }

    /**
     * Starten – beim ersten Mal (Home Assistant noch nicht eingerichtet) vorher prüfen, ob das Gerät
     * passt. Gibt es Bedenken, erklärt ein Dialog sie; „Trotzdem einrichten“ startet dennoch.
     */
    private fun startWithCheck() {
        val paths = Paths(this)
        if (paths.installedMarker.exists() || paths.stateFile.exists()) { launchHa(); return }
        val problems = Requirements.problems(this, paths)
        if (problems.isEmpty()) { launchHa(); return }
        AppLog.i(tr("Vor der Einrichtung: ", "Before the setup: ") + problems.joinToString(" | "))
        android.app.AlertDialog.Builder(this)
            .setTitle(tr("Bevor es losgeht", "Before you start"))
            .setMessage(problems.joinToString("\n\n") { "• $it" })
            .setPositiveButton(tr("Trotzdem einrichten", "Set up anyway")) { _, _ -> launchHa() }
            .setNegativeButton(tr("Abbrechen", "Cancel")) { _, _ -> AppLog.setStatus(tr("Bereit – Einrichtung noch nicht gestartet", "Ready – setup not started yet")) }
            .setCancelable(false)
            .show()
    }

    private var launchedAt = 0L

    private fun launchHa() {
        launchedAt = android.os.SystemClock.elapsedRealtime()
        HaService.start(this)
        refreshStart()
    }

    private var appUpdatePending = false

    /**
     * Update laden und installieren. Fehlt die Android-Erlaubnis „Unbekannte Apps installieren“, erst
     * deren Seite öffnen – nach der Rückkehr geht es in [onResume] von selbst weiter.
     */
    private fun startAppUpdate() {
        if (android.os.Build.VERSION.SDK_INT >= 26 && !packageManager.canRequestPackageInstalls()) {
            appUpdatePending = true
            android.widget.Toast.makeText(this, tr("Bitte „Unbekannte Apps installieren“ für HA-Droid erlauben – danach geht es von selbst weiter.", "Please allow “Install unknown apps” for HA-Droid – it continues by itself afterwards."), android.widget.Toast.LENGTH_LONG).show()
            try {
                startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:$packageName")))
            } catch (e: Exception) { AppLog.e(tr("Einstellung konnte nicht geöffnet werden", "Could not open the setting"), e) }
            return
        }
        appUpdatePending = false
        android.widget.Toast.makeText(this, tr("Die neue Version wird geladen …", "Downloading the new version …"), android.widget.Toast.LENGTH_LONG).show()
        AppUpdater.downloadAndInstall(applicationContext)
    }

    override fun onResume() {
        super.onResume()
        if (appUpdatePending && (android.os.Build.VERSION.SDK_INT < 26 || packageManager.canRequestPackageInstalls())) startAppUpdate()
        updateClock()
    }

    /** Neue App-Version? Kurz nachfragen (im Hintergrund prüfen, Dialog nur wenn wirklich neuer). */
    private fun offerAppUpdate(fromNotification: Boolean) {
        if (fromNotification && AppUpdater.confirm(applicationContext)) return   // schon geladen, nur noch bestätigen
        val app = applicationContext
        Thread({
            val avail = AppUpdater.check(app)
            runOnUiThread {
                if (isFinishing) return@runOnUiThread
                if (!avail) {
                    if (fromNotification) AppLog.i(AppUpdater.lastError ?: tr("App ist aktuell", "App is up to date"))
                    return@runOnUiThread
                }
                android.app.AlertDialog.Builder(this)
                    .setTitle(tr("Neue Version von HA-Droid", "New version of HA-Droid"))
                    .setMessage(tr("Installiert: ${AppUpdater.installedName(app)}\nNeu: ${AppUpdater.latestName}\n\n" +
                        "Home Assistant und deine Einstellungen bleiben erhalten. Android fragt gleich noch einmal nach.",
                        "Installed: ${AppUpdater.installedName(app)}\nNew: ${AppUpdater.latestName}\n\n" +
                        "Home Assistant and your settings are kept. Android will ask once more."))
                    .setPositiveButton(tr("Aktualisieren", "Update")) { _, _ -> startAppUpdate() }
                    .setNegativeButton(tr("Später", "Later"), null)
                    .show()
            }
        }, "app-update-check").start()
    }

    /**
     * Zweites Fenster über der Oberfläche (Anmeldung bei OneDrive & Co.). Die Seite kann sich selbst
     * schließen (window.close), sonst hilft der Knopf „Schließen“ oder die Zurück-Taste.
     */
    @SuppressLint("SetJavaScriptEnabled")
    private fun openPopup(): WebView {
        val dp = resources.displayMetrics.density
        val dialog = android.app.Dialog(this, android.R.style.Theme_Material_NoActionBar)
        val popup = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            webViewClient = object : WebViewClient() {
                override fun onRenderProcessGone(v: WebView, d: android.webkit.RenderProcessGoneDetail): Boolean {
                    dialog.dismiss()
                    return true
                }
            }
            webChromeClient = object : android.webkit.WebChromeClient() {
                override fun onCloseWindow(window: WebView) { dialog.dismiss() }
            }
        }
        val close = Button(this).apply { text = tr("Schließen", "Close"); setOnClickListener { dialog.dismiss() } }
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.rgb(17, 24, 39))
            addView(close, LinearLayout.LayoutParams(-2, -2).apply { gravity = Gravity.END; setMargins(0, (4 * dp).toInt(), (8 * dp).toInt(), (4 * dp).toInt()) })
            addView(popup, LinearLayout.LayoutParams(-1, 0, 1f))
        }
        dialog.setContentView(box)
        dialog.setOnDismissListener { box.removeView(popup); popup.destroy() }
        dialog.show()
        return popup
    }

    /** Android 12+: Bluetooth zum ESP braucht die Erlaubnis „Geräte in der Nähe“. */
    // --- Animation zum Weckwort ------------------------------------------------------------------
    private var wakeView: FrameLayout? = null
    private val hideWake = Runnable { hideWakeAnimation() }

    /** Zeigt die Animation über allem (auch über dem Standby) und blendet sie nach [ms] wieder aus. Antippen schließt sie. */
    fun showWakeAnimation(ms: Long = 6000) {
        val style = WakeWord.animation(this)
        if (style == "none" || !::standbyView.isInitialized) return
        if (wakeView != null) {   // läuft schon (Frage → Antwort): nur die Zeit verlängern
            ui.removeCallbacks(hideWake); ui.postDelayed(hideWake, ms)
            return
        }
        val dp = resources.displayMetrics.density
        val box = FrameLayout(this).apply {
            setBackgroundColor(Color.BLACK); elevation = 24 * dp; isClickable = true; alpha = 0f
            addView(WakeAnimation.build(this@MainActivity, style), FrameLayout.LayoutParams(-1, -1))
            // Unten: was verstanden wurde (klein, grau) und die Antwort (weiß)
            val texts = android.widget.LinearLayout(this@MainActivity).apply {
                orientation = android.widget.LinearLayout.VERTICAL
                gravity = android.view.Gravity.CENTER_HORIZONTAL
                setPadding((32 * dp).toInt(), 0, (32 * dp).toInt(), (36 * dp).toInt())
            }
            fun line(size: Float, color: Int, lines: Int) = TextView(this@MainActivity).apply {
                textSize = size; setTextColor(color); gravity = android.view.Gravity.CENTER
                maxLines = lines; ellipsize = android.text.TextUtils.TruncateAt.END
                setShadowLayer(8 * dp, 0f, 0f, Color.BLACK)
            }
            wakeHeard = line(17f, Color.argb(190, 200, 215, 230), 2).also { texts.addView(it) }
            wakeAnswer = line(22f, Color.WHITE, 4).also { it.setPadding(0, (8 * dp).toInt(), 0, 0); texts.addView(it) }
            addView(texts, FrameLayout.LayoutParams(-1, -2, android.view.Gravity.BOTTOM))
            setOnClickListener { hideWakeAnimation(); Thread({ Voice.cancel() }, "voice-cancel").start() }
        }
        // Über das ganze Fenster legen, auch über die Knopfleiste außerhalb des Panel-Modus
        findViewById<FrameLayout>(android.R.id.content).addView(box, FrameLayout.LayoutParams(-1, -1))
        box.animate().alpha(1f).setDuration(220).start()
        wakeView = box
        wakeLit = true
        updateVoiceText()
        applyScreenSettings()
        ui.removeCallbacks(hideWake); ui.postDelayed(hideWake, ms)
    }

    private var wakeHeard: TextView? = null
    private var wakeAnswer: TextView? = null

    fun updateVoiceText() {
        val active = Voice.state != Voice.State.IDLE
        wakeHeard?.apply { text = if (active && Voice.heard.isNotEmpty()) tr("„${Voice.heard}“", "“${Voice.heard}”") else ""; visibility = if (text.isEmpty()) View.GONE else View.VISIBLE }
        wakeAnswer?.apply { text = if (active) Voice.answer else ""; visibility = if (text.isEmpty()) View.GONE else View.VISIBLE }
    }

    fun hideWakeAnimation(fade: Boolean = true) {
        ui.removeCallbacks(hideWake)
        val box = wakeView ?: return
        wakeView = null; wakeHeard = null; wakeAnswer = null
        wakeLit = false
        val remove = Runnable { (box.parent as? FrameLayout)?.removeView(box) }
        if (fade) box.animate().alpha(0f).setDuration(350).withEndAction(remove).start() else remove.run()
        applyScreenSettings(); armIdle()
    }

    // --- Timer und Wecker ------------------------------------------------------------------------------
    private var timerBar: LinearLayout? = null
    private var ringView: FrameLayout? = null
    private val clockTick = object : Runnable {
        override fun run() { updateClock() }   // plant sich selbst neu, solange etwas läuft
    }

    /** Zeichnet die laufenden Timer (oben, klein) und das Klingeln (ganzer Bildschirm). */
    fun updateClock() {
        if (!::standbyView.isInitialized) return
        // Ein Fehler in der Anzeige darf nie die App (und damit Home Assistant) beenden
        try { drawClock() } catch (e: Exception) { AppLog.e(tr("Timer/Wecker: Anzeige fehlgeschlagen", "Timer/alarm: display failed"), e) }
    }

    private fun drawClock() {
        val dp = resources.displayMetrics.density
        val root = findViewById<FrameLayout>(android.R.id.content)
        // Klingeln
        val title = Clock.ringing
        if (title != null && ringView == null) {
            if (android.os.Build.VERSION.SDK_INT >= 27) { setShowWhenLocked(true); setTurnScreenOn(true) }
            val box = FrameLayout(this).apply {
                setBackgroundColor(Color.argb(245, 8, 12, 20)); elevation = 30 * dp; isClickable = true
                val col = LinearLayout(this@MainActivity).apply { orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER }
                col.addView(TextView(this@MainActivity).apply {
                    tag = "time"; textSize = 72f; setTextColor(Color.WHITE); gravity = Gravity.CENTER
                    typeface = android.graphics.Typeface.create("sans-serif-light", android.graphics.Typeface.NORMAL)
                })
                col.addView(TextView(this@MainActivity).apply {
                    tag = "title"; textSize = 24f; setTextColor(Color.argb(220, 200, 215, 230)); gravity = Gravity.CENTER
                    setPadding(0, (4 * dp).toInt(), 0, (36 * dp).toInt())
                })
                fun btn(text: String, main: Boolean, onClick: () -> Unit) = Button(this@MainActivity).apply {
                    this.text = text; textSize = 22f; isAllCaps = false
                    setTextColor(if (main) Color.BLACK else Color.WHITE)
                    background = android.graphics.drawable.GradientDrawable().apply {
                        cornerRadius = 40 * dp
                        if (main) setColor(Color.rgb(3, 169, 244)) else { setColor(Color.TRANSPARENT); setStroke((2 * dp).toInt(), Color.argb(160, 255, 255, 255)) }
                    }
                    setPadding((40 * dp).toInt(), (14 * dp).toInt(), (40 * dp).toInt(), (14 * dp).toInt())
                    setOnClickListener { onClick() }
                }
                val row = LinearLayout(this@MainActivity).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER }
                row.addView(btn(tr("Stopp", "Stop"), true) { Thread({ Clock.stop(this@MainActivity) }, "clock-stop").start() })
                if (Clock.ringKind == "alarm") row.addView(btn(tr("Schlummern", "Snooze"), false) { Thread({ Clock.stop(this@MainActivity, snooze = true) }, "clock-snooze").start() },
                    LinearLayout.LayoutParams(-2, -2).apply { leftMargin = (16 * dp).toInt() })
                col.addView(row)
                addView(col, FrameLayout.LayoutParams(-1, -2, Gravity.CENTER))
            }
            root.addView(box, FrameLayout.LayoutParams(-1, -1))
            ringView = box
            if (Screen.standby) setStandby(false)
        } else if (title == null && ringView != null) {
            ringView?.let { root.removeView(it) }; ringView = null
            if (android.os.Build.VERSION.SDK_INT >= 27) { setShowWhenLocked(false); setTurnScreenOn(false) }
            armIdle()
        }
        ringView?.let { v ->
            v.findViewWithTag<TextView>("time")?.text = java.text.SimpleDateFormat("HH:mm", java.util.Locale.getDefault()).format(java.util.Date())
            v.findViewWithTag<TextView>("title")?.text = title
        }
        // Laufende Timer: kleine Leiste oben in der Mitte, ✕ bricht ab
        val list = Clock.timers.values.sortedBy { Clock.timerLeft(it) }
        if (list.isEmpty() || !Clock.timerShow(this)) {
            timerBar?.let { root.removeView(it) }; timerBar = null
        } else {
            val bar = timerBar ?: LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL; elevation = 28 * dp
                root.addView(this, FrameLayout.LayoutParams(-2, -2, Gravity.TOP or Gravity.CENTER_HORIZONTAL).apply { topMargin = (10 * dp).toInt() })
                timerBar = this
            }
            val key = "bar:" + list.joinToString { it.id }
            if (bar.childCount != list.size || bar.tag != key) {
                bar.removeAllViews(); bar.tag = key
                for (t in list) {
                    val pill = LinearLayout(this).apply {
                        orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL
                        background = android.graphics.drawable.GradientDrawable().apply { cornerRadius = 24 * dp; setColor(Color.argb(215, 17, 24, 39)) }
                        setPadding((16 * dp).toInt(), (6 * dp).toInt(), (6 * dp).toInt(), (6 * dp).toInt())
                    }
                    pill.addView(TextView(this).apply { tag = "t:" + t.id; textSize = 20f; setTextColor(Color.WHITE) })
                    pill.addView(TextView(this).apply {
                        text = "✕"; textSize = 18f; setTextColor(Color.argb(200, 255, 255, 255)); gravity = Gravity.CENTER
                        setPadding((14 * dp).toInt(), (2 * dp).toInt(), (10 * dp).toInt(), (2 * dp).toInt())
                        setOnClickListener { Thread({ Clock.cancelTimer(t.id) }, "timer-cancel").start() }
                    })
                    bar.addView(pill, LinearLayout.LayoutParams(-2, -2).apply { bottomMargin = (6 * dp).toInt(); gravity = Gravity.CENTER_HORIZONTAL })
                }
            }
            for (t in list) (bar.findViewWithTag<View>("t:" + t.id) as? TextView)?.text =
                "⏱ " + Clock.fmt(Clock.timerLeft(t)) + (if (!t.active) " ⏸" else "") + (if (t.name.isNotBlank()) "  ${t.name}" else "")
        }
        ui.removeCallbacks(clockTick)
        if (list.isNotEmpty() || title != null) ui.postDelayed(clockTick, 1000)
    }

    /** Solange die Animation läuft, volle eingestellte Helligkeit – auch wenn darunter der Standby liegt. */
    private var wakeLit = false

    /** Weckwort eingeschaltet, aber Mikrofon noch nicht erlaubt → Android fragen. */
    fun askMic() {
        if (!WakeWord.enabled(this) || WakeWord.hasMic(this)) return
        requestPermissions(arrayOf(android.Manifest.permission.RECORD_AUDIO), 3)
    }

    fun askCamera() {
        if (!Motion.enabled(this) || Motion.hasPermission(this)) { askBle(); return }
        requestPermissions(arrayOf(android.Manifest.permission.CAMERA), 4)
    }

    /** Bluetooth-Sensoren eingeschaltet, aber die Suche noch nicht erlaubt → Android fragen. */
    fun askBle() {
        if (!BleScan.enabled(this) || BleScan.hasPermission(this)) return
        requestPermissions(BleScan.permissions(), 5)
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 4) {
            if (Motion.hasPermission(this)) Motion.start(applicationContext)
            else AppLog.i(tr("Bewegungsmelder: ohne Kamera-Erlaubnis geht es nicht", "Motion detector: needs the camera permission"))
            askBle()
        }
        if (requestCode == 5 && !BleScan.hasPermission(this)) {
            AppLog.i(tr("Bluetooth-Sensoren: ohne die Standort-Erlaubnis liefert Android nichts", "Bluetooth sensors: Android returns nothing without the location permission"))
        }
        if (requestCode == 3) {
            if (WakeWord.hasMic(this)) WakeWord.start(applicationContext)
            else AppLog.i(tr("Weckwort: ohne Mikrofon-Erlaubnis kann die App nicht zuhören", "Wake word: the app cannot listen without the microphone permission"))
            askCamera()
        }
    }

    private fun askBluetooth() {
        if (android.os.Build.VERSION.SDK_INT < 31) return
        val perm = "android.permission.BLUETOOTH_CONNECT"
        if (checkSelfPermission(perm) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(perm), 2)
        }
    }

    // --- Ist Home Assistant erreichbar? ----------------------------------------------------------
    private lateinit var startView: LinearLayout
    private lateinit var startTitle: TextView
    private lateinit var startText: TextView
    private lateinit var startSpin: View
    private lateinit var startBtn: Button
    private lateinit var siteBack: Button
    @Volatile private var haReady = false
    @Volatile private var checking = false
    private var loadedSite: String? = null
    /** Zuletzt angezeigte HA-Seite; nach einer Unterbrechung wird sie statt der Startseite geladen. */
    private var lastHaPage: String? = null
    /** Fehlgeschlagene Prüfungen hintereinander – erst ab [CHECK_FAILS] gilt HA als weg. */
    private var checkFails = 0
    /** Wurde schon einmal nachgesehen? Vorher zeigt der Startbildschirm nur das Logo. */
    private var checked = false
    private val CHECK_FAILS = 3
    private val REQ_FILE = 71

    /** Fragt alle 2 s, ob Home Assistant eine Seite liefert. Läuft, solange die App sichtbar ist. */
    private val haCheck = object : Runnable {
        override fun run() {
            if (!checking) return
            Thread({
                val ok = try {
                    val c = java.net.URL("$haUrl/manifest.json").openConnection() as java.net.HttpURLConnection
                    c.connectTimeout = 1500; c.readTimeout = 2500
                    val code = c.responseCode
                    c.disconnect()
                    code in 200..399
                } catch (_: Exception) { false }
                runOnUiThread {
                    // Eine einzelne langsame Antwort (HA kurz ausgelastet) soll das Panel nicht neu laden
                    val mine = ok && HaService.haRuns
                    checkFails = if (mine) 0 else checkFails + 1
                    checked = true
                    if (mine || checkFails >= CHECK_FAILS || !haReady) setHaReady(mine)
                    if (checking) web.postDelayed(this, 2000)
                }
            }, "ha-check").start()
        }
    }

    // Zigbee2MQTT/ESPHome nicht erreichbar: Hinweis statt der Fehlerseite des Browsers, alle 5 s nachsehen
    private var siteIsDown = false
    private val siteRetry: Runnable = Runnable {
        val site = loadedSite
        if (!checking || !siteIsDown || site == null || site == haUrl) return@Runnable
        Thread({
            val ok = try {
                val c = java.net.URL(site).openConnection() as java.net.HttpURLConnection
                c.connectTimeout = 1500; c.readTimeout = 2500
                c.responseCode.also { c.disconnect() } < 500
            } catch (_: Exception) { false }
            runOnUiThread {
                if (!siteIsDown || loadedSite != site) return@runOnUiThread
                if (ok) { siteIsDown = false; web.loadUrl(site); setHaReady(haReady) } else siteDown()
            }
        }, "site-check").start()
    }

    /** Zeigt die Ansicht gerade Zigbee2MQTT oder ESPHome statt Home Assistant? */
    private fun onOtherSite() = loadedSite != null && loadedSite != haUrl

    private fun siteDown() {
        siteIsDown = true
        setHaReady(haReady)
        ui.removeCallbacks(siteRetry); ui.postDelayed(siteRetry, 5000)
    }

    private fun pill(color: Int, dp: Float) = android.graphics.drawable.GradientDrawable().apply { setColor(color); cornerRadius = 30 * dp }

    /** Der Startbildschirm: Logo, was gerade geschieht, „Start“ und ganz unten „Erweitert“. */
    private fun buildStart(dp: Float): View {
        fun text(size: Float, color: Int) = TextView(this).apply { textSize = size; setTextColor(color); gravity = Gravity.CENTER }
        startTitle = text(24f, Color.WHITE)
        startText = text(16f, Color.rgb(0xe4, 0xe0, 0xff)).apply { setLineSpacing(0f, 1.2f); setPadding(0, (10 * dp).toInt(), 0, (22 * dp).toInt()) }
        startSpin = android.widget.ProgressBar(this).apply { indeterminateTintList = android.content.res.ColorStateList.valueOf(Color.WHITE) }
        startBtn = Button(this).apply {
            isAllCaps = false; textSize = 18f; setTextColor(Color.rgb(0x4a, 0x3c, 0xc4)); background = pill(Color.WHITE, dp)
            setPadding((36 * dp).toInt(), 0, (36 * dp).toInt(), 0); visibility = View.GONE
        }
        val middle = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
            addView(android.widget.ImageView(this@MainActivity).apply { setImageResource(R.drawable.ic_launcher_foreground) }, LinearLayout.LayoutParams((168 * dp).toInt(), (168 * dp).toInt()))
            addView(startTitle); addView(startText)
            addView(startSpin, LinearLayout.LayoutParams((36 * dp).toInt(), (36 * dp).toInt()))
            addView(startBtn, LinearLayout.LayoutParams(-2, (54 * dp).toInt()))
        }
        startView = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER_HORIZONTAL; isClickable = true
            background = android.graphics.drawable.GradientDrawable(android.graphics.drawable.GradientDrawable.Orientation.TL_BR, intArrayOf(Color.rgb(0x75, 0x66, 0xf2), Color.rgb(0x4a, 0x3c, 0xc4)))
            setPadding((28 * dp).toInt(), 0, (28 * dp).toInt(), (12 * dp).toInt())
            // Füllt den Bildschirm, lässt sich aber schieben, wenn lange Texte oder große Schrift nicht passen
            addView(ScrollView(this@MainActivity).apply { isFillViewport = true; addView(middle, FrameLayout.LayoutParams(-1, -1)) }, LinearLayout.LayoutParams(-1, 0, 1f))
            addView(Button(this@MainActivity).apply {
                text = tr("Erweitert", "Advanced"); isAllCaps = false; textSize = 15f; setTextColor(Color.rgb(0xe4, 0xe0, 0xff)); background = null
                setOnClickListener { showAdvanced() }
            }, LinearLayout.LayoutParams(-2, (48 * dp).toInt()))
        }
        return startView
    }

    /** Text und Knopf des Startbildschirms nach dem, was gerade geschieht. */
    private fun refreshStart() {
        if (!::startView.isInitialized) return
        val other = onOtherSite()
        val working = HaService.working || android.os.SystemClock.elapsedRealtime() - launchedAt < 5000
        val status = AppLog.status
        var button: Pair<String, () -> Unit>? = null
        when {
            other -> {
                startTitle.text = if (loadedSite == zigbeeUrl) "Zigbee2MQTT" else "ESPHome"
                startText.text = if (loadedSite == zigbeeUrl) tr("Läuft gerade nicht. Meist ist der ESP32-C6 nicht erreichbar: Hat er Strom, ist er in Reichweite?\n\nDie Seite erscheint von selbst, sobald es läuft.",
                    "Not running right now. Usually the ESP32-C6 cannot be reached: does it have power, is it in range?\n\nThe page appears by itself as soon as it is running.")
                    else tr("Antwortet gerade nicht.\n\nDie Seite erscheint von selbst, sobald es bereit ist.", "Not responding right now.\n\nThe page appears by itself as soon as it is ready.")
            }
            !checked && working -> { startTitle.text = "HA-Droid"; startText.text = "" }
            working -> {
                val waiting = HaService.waiting
                startTitle.text = if (waiting) tr("Home Assistant startet nicht", "Home Assistant does not start") else tr("Einen Moment …", "One moment …")
                val first = if (Paths(this).installedMarker.exists()) "" else tr("\n\nDas erste Mal dauert ein paar Minuten. Du kannst das Handy so lange benutzen.", "\n\nThe first time takes a few minutes. You can use the phone in the meantime.")
                startText.text = (if (status == St.RUNNING) tr("Home Assistant wird geöffnet", "Opening Home Assistant") else status) + first
                if (waiting) button = tr("Jetzt versuchen", "Try now") to { launchHa() }
            }
            !Paths(this).wasSetUp() && !Paths(this).installedMarker.exists() -> {
                startTitle.text = tr("Willkommen bei HA-Droid", "Welcome to HA-Droid")
                startText.text = tr("„Start“ lädt Home Assistant (etwa 660 MB) und richtet es ein. Am besten im WLAN und am Ladegerät.",
                    "“Start” downloads Home Assistant (about 660 MB) and sets it up. Best on Wi-Fi and on the charger.")
                button = tr("Start", "Start") to { startWithCheck() }
            }
            else -> {
                startTitle.text = tr("Home Assistant ist aus", "Home Assistant is off")
                // Ein Grund (z. B. kein Speicherplatz) gehört dazu, die üblichen Zustände nicht
                startText.text = if (status == St.STOPPED || status == St.RUNNING) tr("Automationen laufen nicht, solange es aus ist.", "Automations do not run while it is off.") else status
                button = tr("Start", "Start") to { startWithCheck() }
            }
        }
        startSpin.visibility = if (button == null) View.VISIBLE else View.GONE
        startBtn.visibility = if (button == null) View.GONE else View.VISIBLE
        button?.let { (label, go) -> startBtn.text = label; startBtn.setOnClickListener { go() } }
    }

    private fun setHaReady(ok: Boolean) {
        val was = haReady
        haReady = ok
        val onHa = !onOtherSite()
        val wait = (onHa && !ok) || (!onHa && siteIsDown)
        refreshStart()
        startView.visibility = if (wait) View.VISIBLE else View.GONE
        siteBack.visibility = if (onHa) View.GONE else View.VISIBLE
        // Verdeckte Fehlerseite auch für Vorleseprogramme ausblenden
        web.importantForAccessibility = if (wait) View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS else View.IMPORTANT_FOR_ACCESSIBILITY_AUTO
        // Wieder da → frisch laden (die Fehlerseite bzw. alte Verbindung loswerden)
        if (ok && !was && onHa) { web.loadUrl(lastHaPage ?: haUrl); loadedSite = haUrl }
    }

    /**
     * Angezeigte Home-Assistant-Seite frisch laden (Knopf „Seite neu laden“ in Home Assistant), z. B. nach einer
     * Änderung am Dashboard. Zwischengespeicherte Dateien werden verworfen, die Anmeldung bleibt.
     */
    fun reloadPage() {
        if (!::web.isInitialized) return
        web.clearCache(true)
        if (onOtherSite() || !haReady) return   // Zigbee2MQTT/ESPHome offen: HA lädt beim Zurückwechseln ohnehin frisch
        AppLog.i(tr("Anzeige: Seite wird neu geladen", "Display: reloading the page"))
        // Die Adresse ändert sich beim Wechsel im Dashboard ohne neues Laden – deshalb die aktuelle neu laden
        if (web.url?.startsWith(haUrl) == true) web.reload() else { web.loadUrl(lastHaPage ?: haUrl); loadedSite = haUrl }
    }

    private lateinit var panelExit: View
    private var panel = false

    /**
     * Panel-Modus (Wandpanel): nur Home Assistant, ohne Status- und Navigationsleiste. Die App erscheint
     * dann auch über dem Sperrbildschirm, damit "Bildschirm an" aus Home Assistant direkt das Panel zeigt.
     */
    @Suppress("DEPRECATION")
    fun setPanel(on: Boolean, save: Boolean = true) {
        if (on == panel && save) return
        if (!on) setStandby(false)
        panel = on
        if (save) Screen.setPanelMode(this, on)
        panelExit.visibility = if (on) View.VISIBLE else View.GONE
        if (on) { showLog(false); showWeb() }
        if (android.os.Build.VERSION.SDK_INT >= 27) { setShowWhenLocked(on); setTurnScreenOn(on) }
        applyImmersive()
        applyScreenSettings()
        applyHaChrome()
        armIdle()
        if (on && save && !Screen.canTurnOff(this)) askScreenAdmin()
    }

    /**
     * Im Panel-Modus Seitenleiste und Kopfzeile von Home Assistant ausblenden (wie „Kiosk-Mode“).
     * HA baut seine Seiten aus Shadow-DOM-Bausteinen; das Skript hängt dort eigene Regeln ein und prüft
     * jede Sekunde nach, weil HA beim Wechsel der Ansicht Teile neu aufbaut. Außerhalb des Panels: entfernen.
     */
    private fun applyHaChrome() {
        if (!::web.isInitialized) return
        web.evaluateJavascript("window.__hapPanel && window.__hapPanel(${if (panel) "true" else "false"}); " +
            if (panel) PANEL_JS else "", null)
    }


    @Suppress("DEPRECATION")
    private fun applyImmersive() {
        window.decorView.systemUiVisibility = if (panel || Screen.standby)
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or View.SYSTEM_UI_FLAG_FULLSCREEN or View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or
                View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION or View.SYSTEM_UI_FLAG_LAYOUT_STABLE
        else View.SYSTEM_UI_FLAG_VISIBLE
    }

    /** Helligkeit und "bleibt an" aus Home Assistant (wirkt, solange die App sichtbar ist). */
    fun applyScreenSettings() {
        val lp = window.attributes
        val b = Screen.brightness(this)
        lp.screenBrightness = when {
            Screen.standby && !wakeLit -> Screen.standbyBrightness(this) / 100f
            panel && b > 0 -> b / 255f
            else -> android.view.WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE
        }
        window.attributes = lp
        // Mit automatischem Standby ersetzt dieser die Abschaltzeit von Android: Der Bildschirm muss
        // technisch an bleiben, sonst weckt ihn ein Antippen nicht.
        if (Screen.standby || (panel && (Screen.keepOn(this) || Screen.standbyAuto(this))))
            window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        else window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
    }

    // --- Standby (automatisch nur im Panel-Modus, von Hand immer) --------------------------------------------------------------------
    private lateinit var standbyView: FrameLayout
    private lateinit var standbyBox: LinearLayout
    private lateinit var standbyClock: TextView
    private lateinit var standbyDate: TextView
    private lateinit var standbyInfo: TextView
    private val ui = android.os.Handler(android.os.Looper.getMainLooper())
    private val idleRun = Runnable { if (panel && Screen.standbyAuto(this)) setStandby(true) }
    private val tickRun = object : Runnable {
        override fun run() { if (!Screen.standby) return; updateStandbyText(); ui.postDelayed(this, 15_000) }
    }

    /** Wartezeit bis zum Standby neu starten (bei jeder Berührung). */
    private fun armIdle() {
        ui.removeCallbacks(idleRun)
        if (panel && Screen.standbyAuto(this) && !Screen.standby)
            ui.postDelayed(idleRun, Screen.standbyAfterMin(this) * 60_000L)
    }

    override fun onUserInteraction() { super.onUserInteraction(); armIdle() }

    fun setStandby(on: Boolean) {
        if (!::standbyView.isInitialized || Screen.standby == on) return
        Screen.standby = on
        standbyView.visibility = if (on) View.VISIBLE else View.GONE
        if (!panel) applyImmersive()   // ohne Panel-Modus verschwinden die Systemleisten nur, solange der Standby läuft
        ui.removeCallbacks(tickRun)
        if (on) { updateStandbyText(); ui.postDelayed(tickRun, 15_000) }
        Voice.refreshHa()   // Schalter „Standby“ in Home Assistant gleich nachziehen
        applyScreenSettings()
        if (!on) leaveDark()
        armIdle()
    }

    /**
     * Manche Geräte bleiben nach dem Standby dunkel, wenn die App die Helligkeit nur „freigibt“. Deshalb einmal
     * ausdrücklich den Wert des Geräts setzen und ihn gleich danach freigeben.
     */
    private fun leaveDark() {
        if (panel && Screen.brightness(this) > 0) return
        val system = try { android.provider.Settings.System.getInt(contentResolver, android.provider.Settings.System.SCREEN_BRIGHTNESS) } catch (_: Exception) { 128 }
        window.attributes = window.attributes.apply { screenBrightness = (system / 255f).coerceIn(0.3f, 1f) }
        ui.postDelayed({ if (!Screen.standby) applyScreenSettings() }, 500)
    }

    fun standbyConfigChanged() { applyScreenSettings(); updateStandbyText(); armIdle() }

    fun updateStandbyText() {
        if (!::standbyView.isInitialized) return
        val clock = Screen.standbyStyle(this) == "clock"
        standbyBox.visibility = if (clock) View.VISIBLE else View.INVISIBLE
        if (!clock) return
        val now = java.util.Date()
        val loc = java.util.Locale.getDefault()
        standbyClock.text = java.text.SimpleDateFormat("HH:mm", loc).format(now)
        standbyClock.typeface = StandbyFonts.typeface(Screen.standbyFont(this))
        standbyDate.text = java.text.SimpleDateFormat("EEEE, d. MMMM", loc).format(now)
        standbyDate.visibility = if (Screen.standbyDate(this)) View.VISIBLE else View.GONE
        val lines = Screen.standbyInfo(this)
        standbyInfo.text = lines.joinToString("\n")
        standbyInfo.visibility = if (lines.isEmpty()) View.GONE else View.VISIBLE
        // Größen nach der kürzeren Bildschirmseite: passt hochkant, quer, auf Tablet und Handy
        val dm = resources.displayMetrics
        val dp = dm.density
        val wDp = dm.widthPixels / dp
        val hDp = dm.heightPixels / dp
        // Quer auf kleinen Geräten begrenzt die Höhe: Uhr + Datum + Infos brauchen etwa das 2,3-Fache der Uhr
        val clockDp = minOf(minOf(wDp, hDp) * 0.2f, hDp / (if (lines.isEmpty()) 1.9f else 2.6f)).coerceIn(48f, 130f)
            .let { auto ->
                // Gewählte Größe, aber nie breiter oder höher als der Bildschirm (wie breit „00:00“ ist, hängt von der Schriftart ab)
                val ratio = standbyClock.paint.let { it.measureText("00:00") / it.textSize }.coerceIn(1.5f, 5f)
                val fits = minOf(wDp * 0.86f / ratio, hDp / (if (lines.isEmpty()) 1.7f else 2.4f))
                (auto * Screen.standbySize(this) / 100f).coerceAtMost(maxOf(auto, fits))
            }
        standbyClock.setTextSize(android.util.TypedValue.COMPLEX_UNIT_DIP, clockDp)
        standbyDate.setTextSize(android.util.TypedValue.COMPLEX_UNIT_DIP, (clockDp * 0.2f).coerceIn(12f, 52f))
        standbyInfo.setTextSize(android.util.TypedValue.COMPLEX_UNIT_DIP, (clockDp * 0.18f).coerceIn(12f, 46f))
        standbyInfo.maxWidth = (dm.widthPixels - 64 * dp).toInt()
        // Jede Minute ein Stück wandern, damit sich nichts einbrennt
        val m = java.util.Calendar.getInstance().get(java.util.Calendar.MINUTE)
        val step = minOf(wDp, hDp) * 0.02f * dp
        standbyBox.translationX = ((m % 5) - 2) * step
        standbyBox.translationY = ((m / 5 % 5) - 2) * step
    }

    override fun onConfigurationChanged(newConfig: android.content.res.Configuration) {
        super.onConfigurationChanged(newConfig)
        // Gedreht: Standby-Anzeige an die neue Form anpassen (nach dem Neu-Layout)
        ui.post { updateStandbyText() }
    }

    /** Einmalige Freigabe, damit Home Assistant den Bildschirm ausschalten (sperren) darf. */
    private fun askScreenAdmin() {
        android.app.AlertDialog.Builder(this)
            .setTitle(tr("Bildschirm aus Home Assistant ausschalten?", "Let Home Assistant turn off the screen?"))
            .setMessage(tr("Damit Home Assistant den Bildschirm ausschalten darf (z. B. wenn niemand im Raum ist), braucht HA-Droid die Android-Freigabe „Geräteadministrator“. Sie erlaubt nur das Sperren des Bildschirms, sonst nichts.\n\nEinschalten und Helligkeit gehen auch ohne.", "To let Home Assistant turn off the screen (e.g. when nobody is in the room), HA-Droid needs the Android “device admin” permission. It only allows locking the screen, nothing else.\n\nTurning on and brightness work without it."))
            .setPositiveButton(tr("Freigeben", "Allow")) { _, _ ->
                try {
                    startActivity(Intent(android.app.admin.DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN)
                        .putExtra(android.app.admin.DevicePolicyManager.EXTRA_DEVICE_ADMIN, Screen.admin(this))
                        .putExtra(android.app.admin.DevicePolicyManager.EXTRA_ADD_EXPLANATION,
                            tr("Nur damit Home Assistant den Bildschirm ausschalten kann.", "Only so that Home Assistant can turn off the screen.")))
                } catch (e: Exception) { AppLog.e(tr("Freigabe konnte nicht geöffnet werden", "Could not open the permission screen"), e) }
            }
            .setNegativeButton(tr("Später", "Later"), null)
            .show()
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus && (panel || Screen.standby)) applyImmersive()
    }

    override fun onDestroy() {
        if (isFinishing) setStandby(false)
        ui.removeCallbacksAndMessages(null)
        Screen.detach(this)
        super.onDestroy()
    }

    private val haUrl = "http://127.0.0.1:8123"
    private val zigbeeUrl = "http://127.0.0.1:${Zigbee.FRONTEND_PORT}"

    /** Zeigt Home Assistant (Standard), die Zigbee2MQTT- oder die ESPHome-Oberfläche in der App. */
    private fun showWeb(site: String = haUrl) {
        if (site != loadedSite) siteIsDown = false
        else if (siteIsDown) { ui.removeCallbacks(siteRetry); ui.post(siteRetry) }
        // Home Assistant noch nicht da: Startbildschirm statt Fehlerseite; [haCheck] lädt nach
        if (site == haUrl && !haReady) { loadedSite = haUrl; setHaReady(false); return }
        if (loadedSite != site || web.url?.startsWith(site) != true) { web.loadUrl(site); loadedSite = site }
        setHaReady(haReady)
    }

    private fun showLog(on: Boolean) {
        logBox.visibility = if (on) View.VISIBLE else View.GONE
        if (on) logScroll.post { logScroll.fullScroll(View.FOCUS_DOWN) }
    }

    /** Alles, was man selten braucht. */
    private fun showAdvanced() {
        val items = mutableListOf<Pair<String, () -> Unit>>()
        if (HaService.working) items += tr("Home Assistant stoppen", "Stop Home Assistant") to { askStop() }
        else items += tr("Home Assistant starten", "Start Home Assistant") to { startWithCheck() }
        if (haReady || panel) items += (if (panel) tr("Vollbild beenden", "Leave full screen") else tr("Vollbild (Wandpanel)", "Full screen (wall panel)")) to { setPanel(!panel) }
        if (Zigbee.enabled(Paths(this))) items += tr("Zigbee2MQTT öffnen", "Open Zigbee2MQTT") to { openZigbee() }
        items += tr("Zigbee-Funkstick flashen (ESP32-C6)", "Flash Zigbee radio (ESP32-C6)") to { askFlashEsp() }
        if (EspHome.enabled(Paths(this))) items += tr("ESPHome öffnen", "Open ESPHome") to { openEspHome() }
        items += tr("Hintergrundbetrieb erlauben", "Allow running in the background") to { askBatteryExemption(force = true) }
        items += tr("Protokoll ansehen", "Show log") to { showLog(true) }
        items += tr("Diagnose teilen", "Share diagnostics") to { askDiagnose() }
        items += tr("Hilfe", "Help") to { OnboardingActivity.start(this) }
        android.app.AlertDialog.Builder(this)
            .setTitle(tr("Erweitert", "Advanced"))
            .setItems(items.map { it.first }.toTypedArray()) { _, i -> items[i].second() }
            .setNegativeButton(tr("Schließen", "Close"), null)
            .show()
    }

    private fun askStop() {
        android.app.AlertDialog.Builder(this)
            .setTitle(tr("Home Assistant stoppen?", "Stop Home Assistant?"))
            .setMessage(tr("Automationen, Zigbee und der Zugriff von anderen Geräten sind aus, bis du hier wieder auf „Start“ tippst.",
                "Automations, Zigbee and access from other devices are off until you tap “Start” here again."))
            .setPositiveButton(tr("Stoppen", "Stop")) { _, _ -> launchedAt = 0L; HaService.stop(this) }
            .setNegativeButton(tr("Abbrechen", "Cancel"), null)
            .show()
    }

    private fun askDiagnose() {
        android.app.AlertDialog.Builder(this)
            .setTitle(tr("Diagnose teilen", "Share diagnostics"))
            .setMessage(tr("Erstellt eine Textdatei mit Geräte-Infos und dem Protokoll – für einen Fehlerbericht auf GitHub. " +
                "IP- und MAC-Adressen, Zigbee-Kennungen und E-Mail-Adressen werden unkenntlich gemacht; " +
                "bitte trotzdem kurz drüberschauen.\n\nDer Text liegt danach auch in der Zwischenablage. Verschickt wird nichts von selbst.",
                "Creates a text file with device info and the log – for a bug report on GitHub. " +
                "IP and MAC addresses, Zigbee IDs and e-mail addresses are masked; " +
                "please still have a quick look.\n\nThe text is also copied to the clipboard. Nothing is sent automatically."))
            .setPositiveButton(tr("Erstellen", "Create")) { _, _ ->
                try { Diagnose.share(this) } catch (e: Exception) { AppLog.e(tr("Diagnose fehlgeschlagen", "Diagnostics failed"), e) }
            }
            .setNegativeButton(tr("Abbrechen", "Cancel"), null)
            .show()
    }

    /** Kurzer Hinweis, den man bestätigt. */
    private fun say(title: String, text: String) {
        android.app.AlertDialog.Builder(this).setTitle(title).setMessage(text).setPositiveButton("OK", null).show()
    }

    private fun openZigbee() {
        if (Zigbee.enabled(Paths(this))) { showLog(false); showWeb(zigbeeUrl) }
        else say("Zigbee", tr("Zigbee ist noch nicht eingerichtet. Dafür brauchst du einen ESP32-C6: per USB-C anstecken, dann „Erweitert“ → „Zigbee-Funkstick flashen“.",
            "Zigbee is not set up yet. You need an ESP32-C6 for it: plug it in via USB-C, then “Advanced” → “Flash Zigbee radio”."))
    }

    /** ESP32-C6 am USB-C mit der Zigbee-Firmware bespielen. */
    private fun askFlashEsp() {
        if (EspFlasher.busy) showLog(true)
        if (EspFlasher.busy) { AppLog.i(tr("ESP: Flashen läuft bereits", "ESP: flashing is already in progress")); return }
        val found = EspFlasher.findDevice(this) != null
        android.app.AlertDialog.Builder(this)
            .setTitle(tr("ESP32-C6 flashen", "Flash ESP32-C6"))
            .setMessage(
                (if (found) tr("ESP am USB erkannt.\n\n", "ESP detected on USB.\n\n") else tr("Noch kein ESP erkannt – bitte per USB-C anstecken.\n\n", "No ESP detected yet – please plug it in via USB-C.\n\n")) +
                    tr("Die Zigbee-Firmware ${EspFlasher.FW_VERSION} wird aufgespielt. Was bisher auf dem ESP war, wird überschrieben.",
                        "The Zigbee firmware ${EspFlasher.FW_VERSION} will be written. Whatever is on the ESP now will be overwritten.")
            )
            .setPositiveButton(tr("Flashen", "Flash")) { _, _ ->
                val app = applicationContext
                showLog(true)   // dort steht der Fortschritt
                Thread({ EspFlasher(app).run() }, "esp-flash").start()
            }
            .setNegativeButton(tr("Abbrechen", "Cancel"), null)
            .show()
    }

    /** ESPHome Builder: eingeschaltet wird er in Home Assistant auf der Seite „Android-Einstellungen“ (Reiter „Verbindungen“). */
    private fun openEspHome() {
        when {
            EspHome.enabled(Paths(this)) && EspHome.state == "running" -> { showLog(false); showWeb(EspHome.URL) }
            !EspHome.enabled(Paths(this)) -> say("ESPHome", tr("ESPHome ist aus. Einschalten in Home Assistant: „Android-Einstellungen“ → „Verbindungen“ → „ESPHome Builder“.", "ESPHome is off. Turn it on in Home Assistant: “Android settings” → “Connections” → “ESPHome Builder”."))
            else -> say("ESPHome", tr("Noch nicht bereit", "Not ready yet") + (if (EspHome.detail.isNotEmpty()) ": ${EspHome.detail}" else "."))
        }
    }

    @SuppressLint("BatteryLife")
    private fun askBatteryExemption(force: Boolean) {
        val pm = getSystemService(PowerManager::class.java)
        if (force || !pm.isIgnoringBatteryOptimizations(packageName)) {
            try {
                startActivity(Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:$packageName")))
            } catch (_: Exception) {
                startActivity(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS))
            }
        }
    }

    override fun onStart() {
        super.onStart()
        armIdle()
        Screen.visible = true
        window.decorView.post { if (Screen.visible) HaService.touch(this) }   // Mikrofon und Kamera auch im Hintergrund
        checking = true; web.removeCallbacks(haCheck); web.post(haCheck)
        if (siteIsDown) { ui.removeCallbacks(siteRetry); ui.post(siteRetry) }
        AppLog.listen(logListener); AppLog.listenStatus(statusListener)
        refreshStart()
    }

    override fun onStop() {
        ui.removeCallbacks(idleRun)
        Screen.visible = false
        checking = false; web.removeCallbacks(haCheck); ui.removeCallbacks(siteRetry)
        AppLog.unlisten(logListener); AppLog.unlistenStatus(statusListener)
        if (!isChangingConfigurations) {
            Clock.activityHidden(this)
            if (!panel) setStandby(false)        // App verlassen: beim nächsten Öffnen nicht vor Schwarz stehen
        }
        super.onStop()
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (Screen.standby) { setStandby(false); return }
        if (logBox.visibility == View.VISIBLE) { showLog(false); return }
        val other = loadedSite?.takeIf { it != haUrl }
        if (other != null) {
            // ESPHome/Zigbee: innerhalb der Seite zurück, sonst zurück zu Home Assistant
            val h = web.copyBackForwardList()
            val prev = if (h.currentIndex > 0) h.getItemAtIndex(h.currentIndex - 1)?.url else null
            if (prev?.startsWith(other) == true) web.goBack() else showWeb()
        }
        else if (haReady && web.canGoBack()) web.goBack()
        else if (panel) Unit // im Panel bleibt Home Assistant stehen; verlassen über den Eckknopf
        else super.onBackPressed()
    }
}

/**
 * Lädt den Zusatz für die Seitenleiste (assets/hapocket/frontend/sidebar.js) nach. Home Assistant bindet ihn erst ein, wenn die
 * Erweiterung fertig geladen ist – beim Start ist die Seite schneller. Jeder Versuch mit eigener Adresse, sonst bliebe der Fehler gemerkt.
 */
private const val SIDEBAR_JS = """
(function t(n){
  if (window.__hapSidebar || n > 20) return;
  import('/hapocket_static/sidebar.js?t=' + n).catch(function(){ setTimeout(function(){ t(n + 1); }, 10000); });
})(0);
"""

/** Skript für [MainActivity.applyHaChrome]: blendet HA-Seitenleiste und Kopfzeile aus bzw. wieder ein. */
private const val PANEL_JS = """
(function(){
  if (!window.__hapPanel) {
    var on = false, timer = null;
    function sr(el) { return el && el.shadowRoot; }
    function add(root, id, css) {
      if (!root || root.getElementById(id)) return;
      var s = document.createElement('style'); s.id = id; s.textContent = css; root.appendChild(s);
    }
    function rm(root, id) { var s = root && root.getElementById(id); if (s) s.remove(); }
    function targets() {
      var ha = sr(document.querySelector('home-assistant'));
      var mr = sr(ha && ha.querySelector('home-assistant-main'));
      var drawer = mr && mr.querySelector('ha-drawer');
      // Aktuelle Seite: Dashboard (ha-panel-lovelace) oder neue Startseite (ha-panel-home), beide mit hui-root
      var res = mr && mr.querySelector('partial-panel-resolver');
      var panel = res && res.firstElementChild;
      var hui = sr(panel) && sr(panel).querySelector('hui-root');
      return { mr: mr, dr: sr(drawer), hr: sr(hui) };
    }
    // Am Redmi Pad mit HA 2026.11 ausgemessen: Seitenleiste steckt in .sidebar-shell, Platz hält .app-content frei
    var SIDE = 'ha-sidebar{display:none!important}ha-drawer{--ha-sidebar-width:0px!important;--mdc-drawer-width:0px!important}';
    var DRAW = '.sidebar-shell,.mdc-drawer{display:none!important}.app-content,.mdc-drawer-app-content{padding-inline-start:0!important;margin-inline-start:0!important;transition:none!important}';
    var HEAD = '.header,app-header,app-toolbar{display:none!important}#view{padding-top:0!important;min-height:100vh!important}:host{--header-height:0px!important}';
    function tick() {
      var t = targets();
      if (on) { add(t.mr, 'hapSide3', SIDE); add(t.dr, 'hapDraw3', DRAW); add(t.hr, 'hapHead3', HEAD); }
      else { rm(t.mr, 'hapSide3'); rm(t.dr, 'hapDraw3'); rm(t.hr, 'hapHead3'); }
    }
    window.__hapPanel = function(v) {
      on = v; tick();
      if (v && !timer) timer = setInterval(tick, 1000);
      if (!v && timer) { clearInterval(timer); timer = null; }
    };
  }
  window.__hapPanel(true);
})();
"""
