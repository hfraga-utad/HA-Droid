package app.ha.droid

import android.content.Context
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.os.PowerManager
import org.json.JSONObject

/**
 * Spielt Radio und andere Töne aus dem Netz auf diesem Gerät (media_player der Erweiterung, „Spiel Radio …“).
 * Kostet nur etwas, solange etwas läuft. Hört oder spricht der Sprachassistent, oder klingelt es, ist das Radio so lange still.
 */
object Radio {
    enum class State { IDLE, BUFFERING, PLAYING, PAUSED }

    @Volatile var state = State.IDLE; private set
    @Volatile var title = ""; private set
    private var url = ""
    private var player: MediaPlayer? = null
    private var ducked = false
    private val lock = Any()

    private fun prefs(ctx: Context) = ctx.getSharedPreferences("hapocket", Context.MODE_PRIVATE)
    fun volume(ctx: Context): Int = prefs(ctx).getInt("radio_volume", 80)

    fun setVolume(ctx: Context, percent: Int) {
        prefs(ctx).edit().putInt("radio_volume", percent.coerceIn(0, 100)).apply()
        synchronized(lock) { level(ctx) }
    }

    /** Ohren hören logarithmisch: 50 % soll sich auch wie die Hälfte anhören. */
    private fun level(ctx: Context) {
        val v = if (ducked) 0f else (volume(ctx) / 100f).let { it * it }
        try { player?.setVolume(v, v) } catch (_: Exception) {}
    }

    fun play(ctx: Context, address: String, name: String) {
        val app = ctx.applicationContext
        val full = if (address.startsWith("/")) "http://127.0.0.1:8123$address" else address
        if (!full.startsWith("http://") && !full.startsWith("https://")) return
        synchronized(lock) {
            release()
            url = full; title = name; state = State.BUFFERING
            val mp = MediaPlayer()
            player = mp
            try {
                mp.setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
                mp.setWakeMode(app, PowerManager.PARTIAL_WAKE_LOCK)
                mp.setOnPreparedListener { synchronized(lock) { if (player === it) { ducked = Voice.state != Voice.State.IDLE || Clock.ringing != null; level(app); it.start(); state = State.PLAYING } }; Voice.refreshHa() }
                mp.setOnCompletionListener { ended(it) }
                mp.setOnErrorListener { p, what, extra ->
                    AppLog.i(tr("Radio: Wiedergabe fehlgeschlagen ($what/$extra)", "Radio: playback failed ($what/$extra)")); ended(p); true
                }
                mp.setDataSource(full)
                mp.prepareAsync()
                AppLog.i(tr("Radio: spiele „$name“", "Radio: playing “$name”"))
            } catch (e: Exception) {
                release()
                AppLog.e(tr("Radio: Wiedergabe nicht möglich", "Radio: playback not possible"), e)
            }
        }
    }

    private fun ended(p: MediaPlayer) {
        synchronized(lock) { if (player === p) release() }
        Voice.refreshHa()
    }

    fun pause() = synchronized(lock) { if (state == State.PLAYING) { try { player?.pause(); state = State.PAUSED } catch (_: Exception) {} } }

    /** Weiter; Radio läuft live, darum neu verbinden statt an der alten Stelle weiterzuspielen. */
    fun resume(ctx: Context) {
        val (again, name) = synchronized(lock) { if (state == State.PAUSED) url to title else return }
        play(ctx, again, name)
    }

    fun stop() = synchronized(lock) { release() }

    private fun release() {
        player?.let { try { it.release() } catch (_: Exception) {} }
        player = null; state = State.IDLE; title = ""
    }

    /** Still, solange zugehört, gesprochen oder geklingelt wird. */
    fun duck(ctx: Context?) {
        if (ctx == null || state == State.IDLE) return
        synchronized(lock) { ducked = Voice.state != Voice.State.IDLE || Clock.ringing != null; level(ctx) }
    }

    fun status(ctx: Context): JSONObject = JSONObject().put("state", state.name.lowercase()).put("title", title).put("volume", volume(ctx))
}
