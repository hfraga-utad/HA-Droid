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
 * (die Erweiterung schaltet die Steckdose) → alles anhalten, was heizt. Ausschalten kann eine App das Gerät nicht.
 * Läuft in der App, damit er auch ohne Home Assistant wirkt.
 */
object Heat {
    private const val CHANNEL = "heat"
    private const val NOTIF_ID = 31
    private const val TICK_MS = 10_000L
    private const val PUSH_MS = 15_000L          // so lange hat Home Assistant noch für Steckdose und Nachricht

    private val logic = HeatLogic()
    @Volatile private var thread: Thread? = null
    @Volatile private var temp: Float? = null
    @Volatile var resting = false; private set

    private fun prefs(ctx: Context) = ctx.getSharedPreferences("hapocket", Context.MODE_PRIVATE)
    fun enabled(ctx: Context) = prefs(ctx).getBoolean("heat", true)

    fun setEnabled(ctx: Context, on: Boolean) = prefs(ctx).edit().putBoolean("heat", on).apply()

    fun status(ctx: Context): JSONObject = JSONObject()
        .put("enabled", enabled(ctx))
        .put("state", logic.level.name.lowercase())
        .put("resting", resting)

    /** [rest] hält alles an (true) oder startet es wieder (false); liefert false, wenn das gerade nicht geht. */
    fun start(ctx: Context, rest: (Boolean) -> Boolean) {
        stop()
        logic.reset(); resting = false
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

    private fun tick(ctx: Context, rest: (Boolean) -> Boolean) {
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
            Voice.refreshHa()                    // Home Assistant soll gleich reagieren, nicht erst beim nächsten Abruf
        }
        val want = level >= HeatLogic.Level.REST
        if (want != resting) {
            if (want) Thread.sleep(PUSH_MS)
            if (rest(want)) resting = want
        }
    }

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
                else -> tr("Der Akku ist zu heiß$t", "The battery is too hot$t") to
                    tr("Ladegerät abziehen. Home Assistant pausiert, bis das Gerät abgekühlt ist.", "Unplug the charger. Home Assistant is paused until the device has cooled down.")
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
