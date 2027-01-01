package de.drsilv.hapocket

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.os.SystemClock
import org.json.JSONObject

/**
 * Hitzeschutz: liest alle 10 s die Akkutemperatur und handelt in Stufen ([HeatLogic]): Hinweis → Laden stoppen
 * (die Erweiterung schaltet die Steckdose) → Weckwort, Kamera und ESPHome anhalten → Alarm am Gerät, in Home Assistant
 * und auf den Handys, danach pausiert auch Home Assistant. Ausschalten kann eine App das Gerät nicht.
 * Läuft in der App, damit er auch ohne Home Assistant wirkt.
 */
object Heat {
    private const val CHANNEL = "heat"
    private const val NOTIF_ID = 31
    private const val TICK_MS = 10_000L
    /** So lange läuft Home Assistant nach dem Alarm weiter: Abruf bis 30 s + 90 s Alarm (heat.py) + Reserve. */
    private const val ALARM_RUN_MS = 150_000L

    private val logic = HeatLogic()
    @Volatile private var thread: Thread? = null
    @Volatile private var temp: Float? = null
    /** 0 = alles läuft, 1 = Weckwort/Kamera/ESPHome aus, 2 = auch Home Assistant aus */
    @Volatile private var step = 0
    @Volatile private var alarmAt = 0L
    @Volatile private var testing = false
    private val ringing get() = Clock.ringing != null && Clock.ringKind == KIND
    const val KIND = "heat"

    private fun prefs(ctx: Context) = ctx.getSharedPreferences("hapocket", Context.MODE_PRIVATE)
    fun enabled(ctx: Context) = prefs(ctx).getBoolean("heat", true)

    fun setEnabled(ctx: Context, on: Boolean) = prefs(ctx).edit().putBoolean("heat", on).apply()

    fun status(ctx: Context): JSONObject = JSONObject()
        .put("enabled", enabled(ctx))
        .put("state", logic.level.name.lowercase())
        .put("resting", step == 2)
        .put("alarm", ringing)
        .put("alarm_test", ringing && testing)

    /** [rest] bringt das Gerät auf die Stufe 0–2 ([step]); liefert false, wenn das gerade nicht geht. */
    fun start(ctx: Context, rest: (Int) -> Boolean) {
        stop()
        logic.reset(); step = 0
        val app = ctx.applicationContext
        thread = Thread({
            while (thread === Thread.currentThread()) {
                try {
                    tick(app, rest)
                    Thread.sleep(TICK_MS)
                } catch (_: InterruptedException) { break } catch (e: Exception) {
                    AppLog.e(tr("Hitzeschutz: Fehler", "Heat protection: error"), e)
                    try { Thread.sleep(TICK_MS) } catch (_: InterruptedException) { break }
                }
            }
        }, "heat").apply { isDaemon = true; start() }
    }

    fun stop() { val t = thread; thread = null; t?.interrupt() }

    private fun tick(ctx: Context, rest: (Int) -> Boolean) {
        val bat = ctx.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        val t = bat?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, Int.MIN_VALUE)?.takeIf { it != Int.MIN_VALUE }?.let { it / 10f }
        val l = bat?.getIntExtra(BatteryManager.EXTRA_LEVEL, -1) ?: -1
        val s = bat?.getIntExtra(BatteryManager.EXTRA_SCALE, 100) ?: 100
        temp = t
        val now = SystemClock.elapsedRealtime()
        val before = logic.level
        if (enabled(ctx)) logic.feed(t, if (l >= 0 && s > 0) l * 100 / s else null, now) else logic.reset()
        val level = logic.level
        if (level != before) {
            AppLog.i(tr("Hitzeschutz: Akku $t °C, Stufe $before → $level", "Heat protection: battery $t °C, level $before → $level"))
            notify(ctx, level)
            if (level == HeatLogic.Level.ALARM) { alarmAt = now; alarm(ctx, test = false) }
            else if (before == HeatLogic.Level.ALARM && ringing && !testing) Clock.stop(ctx, auto = true)
            Voice.refreshHa()                    // Home Assistant soll gleich reagieren, nicht erst beim nächsten Abruf
        }
        val want = when {
            level < HeatLogic.Level.REST -> 0
            level == HeatLogic.Level.ALARM && now - alarmAt >= ALARM_RUN_MS -> 2
            else -> 1
        }
        if (want != step && rest(want)) step = want
    }

    /** Klingelt am Gerät. Dass Alarm ist, sieht die Erweiterung im Status und löst Sirenen, Lichter und Handys aus. */
    fun alarm(ctx: Context, test: Boolean) {
        if (test && logic.level == HeatLogic.Level.ALARM) return      // der echte Alarm geht vor
        testing = test
        Clock.ring(ctx, KIND, if (test) tr("Hitzealarm (Test)", "Heat alarm (test)")
            else tr("Akku zu heiß (${temp ?: "?"} °C) – Ladegerät abziehen, nachsehen!", "Battery too hot (${temp ?: "?"} °C) – unplug the charger and check!"), test = test)
        Voice.refreshHa()
    }

    fun stopAlarm(ctx: Context) { if (ringing) Clock.stop(ctx) }

    private fun notify(ctx: Context, level: HeatLogic.Level) {
        try {
            val nm = ctx.getSystemService(NotificationManager::class.java)
            if (level == HeatLogic.Level.OK) { nm.cancel(NOTIF_ID); return }
            nm.createNotificationChannel(NotificationChannel(CHANNEL, tr("Hitzeschutz", "Heat protection"), NotificationManager.IMPORTANCE_HIGH))
            val t = temp?.let { " ($it °C)" } ?: ""
            val (title, text) = when (level) {
                HeatLogic.Level.WARM -> tr("Der Akku wird warm$t", "The battery is getting warm$t") to
                    tr("Bitte für Luft sorgen: aus der Sonne nehmen, Hülle ab.", "Please give it some air: out of the sun, case off.")
                HeatLogic.Level.HOT -> tr("Der Akku ist heiß$t", "The battery is hot$t") to
                    tr("Ladegerät abziehen, wenn es noch lädt.", "Unplug the charger if it is still charging.")
                HeatLogic.Level.REST -> tr("Der Akku ist sehr heiß$t", "The battery is very hot$t") to
                    tr("Ladegerät abziehen. Weckwort, Kamera und ESPHome pausieren.", "Unplug the charger. Wake word, camera and ESPHome are paused.")
                else -> tr("Der Akku ist zu heiß$t", "The battery is too hot$t") to
                    tr("Ladegerät abziehen und nachsehen! Home Assistant pausiert gleich, bis das Gerät abgekühlt ist.", "Unplug the charger and check! Home Assistant is about to pause until the device has cooled down.")
            }
            val b = Notification.Builder(ctx, CHANNEL)
                .setSmallIcon(R.drawable.ic_stat_hapocket)
                .setContentTitle(title).setContentText(text)
                .setStyle(Notification.BigTextStyle().bigText(text))
                .setCategory(Notification.CATEGORY_ALARM)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setContentIntent(PendingIntent.getActivity(ctx, 0, Intent(ctx, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE))
            nm.notify(NOTIF_ID, b.build())
        } catch (e: Exception) { AppLog.e(tr("Hitzeschutz: Hinweis nicht möglich", "Heat protection: could not show the notification"), e) }
    }
}
