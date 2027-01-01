package de.drsilv.hapocket

import android.app.admin.DeviceAdminReceiver
import android.app.admin.DevicePolicyManager
import android.content.ComponentName
import android.content.Context
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import java.lang.ref.WeakReference

/**
 * Bildschirm für den Wandpanel-Betrieb, steuerbar aus Home Assistant:
 * an (aufwecken), aus (sperren – braucht die Geräteadministrator-Freigabe), Helligkeit, "bleibt an".
 * Helligkeit und "bleibt an" wirken, solange HA-Droid im Vordergrund ist (Panel-Modus).
 */
object Screen {
    private const val PREFS = "hapocket"
    private val main = Handler(Looper.getMainLooper())
    private var activityRef: WeakReference<MainActivity>? = null

    /** Ist die App gerade zu sehen (Bildschirm an, im Vordergrund)? */
    @Volatile var visible = false

    fun attach(a: MainActivity) { activityRef = WeakReference(a) }
    fun detach(a: MainActivity) { if (activityRef?.get() === a) activityRef = null }
    private val activity get() = activityRef?.get()

    private fun prefs(ctx: Context) = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    /** Helligkeit 1–255, oder -1 = wie vom System eingestellt. */
    fun brightness(ctx: Context): Int = prefs(ctx).getInt("screen_brightness", -1)
    fun keepOn(ctx: Context): Boolean = prefs(ctx).getBoolean("screen_keep_on", false)
    fun panelMode(ctx: Context): Boolean = prefs(ctx).getBoolean("panel_mode", false)
    fun setPanelMode(ctx: Context, on: Boolean) = prefs(ctx).edit().putBoolean("panel_mode", on).apply()

    fun isOn(ctx: Context): Boolean = ctx.getSystemService(PowerManager::class.java).isInteractive

    fun admin(ctx: Context) = ComponentName(ctx, ScreenAdmin::class.java)
    fun canTurnOff(ctx: Context): Boolean =
        ctx.getSystemService(DevicePolicyManager::class.java).isAdminActive(admin(ctx))

    @Suppress("DEPRECATION")
    fun turnOn(ctx: Context) {
        val pm = ctx.getSystemService(PowerManager::class.java)
        val wl = pm.newWakeLock(
            PowerManager.SCREEN_BRIGHT_WAKE_LOCK or PowerManager.ACQUIRE_CAUSES_WAKEUP or PowerManager.ON_AFTER_RELEASE,
            "HAPocket::screen",
        )
        wl.acquire(3000)
        main.post { activity?.setStandby(false); activity?.applyScreenSettings() }
    }

    fun turnOff(ctx: Context): Boolean {
        if (!canTurnOff(ctx)) {
            AppLog.i(tr("Bildschirm: Ausschalten nicht erlaubt – am Gerät „Erweitert“ → „Vollbild“ öffnen und die Freigabe erteilen", "Screen: turning it off is not allowed – on the device open “Advanced” → “Full screen” and grant the permission"))
            return false
        }
        ctx.getSystemService(DevicePolicyManager::class.java).lockNow()
        return true
    }

    /** 1–255; 0 = wieder wie vom Gerät eingestellt. */
    fun setBrightness(ctx: Context, value: Int) {
        prefs(ctx).edit().apply { if (value <= 0) remove("screen_brightness") else putInt("screen_brightness", value.coerceAtMost(255)) }.apply()
        main.post { activity?.applyScreenSettings() }
    }

    fun setKeepOn(ctx: Context, on: Boolean) {
        prefs(ctx).edit().putBoolean("screen_keep_on", on).apply()
        main.post { activity?.applyScreenSettings() }
    }

    // ---- Standby im Panel-Modus: schwarzes Bild (wahlweise gedimmte Uhr + Infos) bei kleinster Helligkeit.
    // Der Bildschirm bleibt technisch an, damit ein Antippen ihn sofort weckt (ein wirklich
    // ausgeschalteter Bildschirm reagiert nicht auf Berührung).
    @Volatile var standby = false
    fun standbyAuto(ctx: Context): Boolean = prefs(ctx).getBoolean("standby_auto", false)
    fun standbyAfterMin(ctx: Context): Int = prefs(ctx).getInt("standby_after_min", 2)
    fun standbyStyle(ctx: Context): String = prefs(ctx).getString("standby_style", "clock") ?: "clock"
    fun standbyDate(ctx: Context): Boolean = prefs(ctx).getBoolean("standby_date", true)
    /** Größe der Standby-Schrift in % der automatischen Größe. */
    fun standbySize(ctx: Context): Int = prefs(ctx).getInt("standby_size", 100)
    /** Schriftart der Uhr im Standby (Name einer Schrift des Geräts, siehe [StandbyFonts]). */
    fun standbyFont(ctx: Context): String = prefs(ctx).getString("standby_font", null) ?: StandbyFonts.DEFAULT
    /** Helligkeit im Standby in %; 1 = kleinste Stufe (0 schaltet bei manchen Geräten ganz ab). */
    fun standbyBrightness(ctx: Context): Int = prefs(ctx).getInt("standby_brightness", 1)
    fun standbyInfo(ctx: Context): List<String> =
        (prefs(ctx).getString("standby_info", "") ?: "").split('\n').filter { it.isNotBlank() }.take(3)

    /** Home-Assistant-Seite neu laden. false: Die App ist gerade nicht offen (lädt beim Öffnen ohnehin frisch). */
    fun reloadPage(): Boolean {
        if (activity == null) return false
        main.post { activity?.reloadPage() }
        return true
    }

    /** Öffnet einen Teil der App ([MainActivity.open]). false: Die App ist gerade nicht zu sehen. */
    fun open(what: String): Boolean {
        if (!visible || activity == null) return false
        main.post { activity?.open(what) }
        return true
    }

    /** Vollbild (Wandpanel) ein/aus; ist die App zu, gilt es beim nächsten Öffnen. */
    fun requestPanel(ctx: Context, on: Boolean) {
        setPanelMode(ctx, on)
        main.post { activity?.setPanel(on) }
    }

    fun requestStandby(on: Boolean) { main.post { activity?.setStandby(on) } }
    /** Mikrofon-Erlaubnis fürs Weckwort erfragen (geht nur, wenn die App gerade offen ist). */
    fun askMic() { main.post { activity?.askMic() } }
    /** Kamera-Erlaubnis für den Bewegungsmelder erfragen. */
    fun askCamera() { main.post { activity?.askCamera() } }

    fun askBle() { main.post { activity?.askBle() } }
    /** Animation zum Weckwort zeigen (nur sichtbar, wenn die App gerade im Vordergrund ist). */
    fun wakeAnimation(ms: Long = 6000) { main.post { activity?.showWakeAnimation(ms) } }
    fun hideWakeAnimation() { main.post { activity?.hideWakeAnimation() } }
    /** Text unter der Animation neu setzen (verstandene Frage, Antwort). */
    fun voiceText() { main.post { activity?.updateVoiceText() } }
    /** Timer-Anzeige / Klingeln neu zeichnen. */
    fun timersChanged() { main.post { activity?.updateClock() } }
    fun inForeground(): Boolean = activity?.hasWindowFocus() == true

    fun setStandbyConfig(ctx: Context, auto: Boolean?, afterMin: Int?, style: String?, date: Boolean? = null, size: Int? = null, brightness: Int? = null,
                         font: String? = null) {
        prefs(ctx).edit().apply {
            auto?.let { putBoolean("standby_auto", it) }
            afterMin?.let { putInt("standby_after_min", it.coerceIn(1, 120)) }
            style?.let { if (it == "black" || it == "clock") putString("standby_style", it) }
            date?.let { putBoolean("standby_date", it) }
            size?.let { putInt("standby_size", it.coerceIn(50, 200)) }
            brightness?.let { putInt("standby_brightness", it.coerceIn(1, 100)) }
            font?.let { if (it in StandbyFonts.all) putString("standby_font", it) }
        }.apply()
        main.post { activity?.standbyConfigChanged() }
    }

    fun setStandbyInfo(ctx: Context, lines: List<String>) {
        prefs(ctx).edit().putString("standby_info", lines.take(3).joinToString("\n") { it.take(60) }).apply()
        main.post { activity?.updateStandbyText() }
    }
}

/** Geräteadministrator nur für "Bildschirm sperren" (force-lock) – sonst keine Rechte. */
class ScreenAdmin : DeviceAdminReceiver()
