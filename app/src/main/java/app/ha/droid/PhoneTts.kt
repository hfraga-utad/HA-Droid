package app.ha.droid

import android.content.Context
import android.os.Bundle
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.speech.tts.Voice as TtsVoice
import java.io.File
import java.util.Locale
import java.util.UUID
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/**
 * Sprachausgabe von Android für Home Assistant: Text → WAV-Datei in files/localvoice/tmp.
 * Nimmt nur Stimmen, die ohne Internet sprechen und schon installiert sind.
 * Alle Aufrufe warten auf Android, also nie im UI-Thread.
 */
object PhoneTts {
    private const val START_S = 10L
    private const val SPEAK_S = 45L

    private var tts: TextToSpeech? = null
    private var chosen: Pair<String, TtsVoice>? = null   // Sprache → Stimme; die Liste abzufragen dauert
    @Volatile private var used = ""                       // zuletzt gesprochene Sprache

    @Synchronized
    private fun engine(ctx: Context): TextToSpeech? {
        tts?.let { return it }
        val started = CountDownLatch(1)
        var ok = false
        val t = TextToSpeech(ctx.applicationContext) { status -> ok = status == TextToSpeech.SUCCESS; started.countDown() }
        if (!started.await(START_S, TimeUnit.SECONDS) || !ok) {
            t.shutdown()
            return null
        }
        return t.also { tts = it }
    }

    private fun drop() { tts?.shutdown(); tts = null; chosen = null }

    /** Stimme schon laden, während noch die Frage gesprochen wird. Nur wenn sie in Gebrauch ist. */
    fun warm(ctx: Context) {
        val lang = used
        if (lang.isEmpty()) return
        Thread({ try { synchronized(this) { engine(ctx)?.let { t -> voice(t, lang)?.let { t.voice = it } } } } catch (_: Exception) {} }, "tts-warm")
            .apply { isDaemon = true }.start()
    }

    private fun voice(t: TextToSpeech, lang: String): TtsVoice? {
        chosen?.let { if (it.first == lang) return it.second }
        return find(t, lang)?.also { chosen = lang to it }
    }

    private fun find(t: TextToSpeech, lang: String): TtsVoice? {
        val want = Locale.forLanguageTag(lang)
        if (want.language.isEmpty()) return null
        val all = try { t.voices } catch (_: Exception) { null } ?: return null
        return all.filter {
            it.locale.language == want.language && !it.isNetworkConnectionRequired &&
                TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED !in it.features.orEmpty()
        }.maxWithOrNull(compareBy({ it.locale.country == want.country }, { it.quality }))
    }

    @Synchronized
    fun available(ctx: Context, lang: String): Boolean =
        try { chosen = null; engine(ctx)?.let { voice(it, lang) } != null } catch (_: Exception) { false }

    @Synchronized
    fun speak(ctx: Context, paths: Paths, lang: String, text: String): File? {
        used = lang
        val since = System.currentTimeMillis()
        // Android beendet die Sprachausgabe manchmal, um Speicher zu sparen: dann neu verbinden und noch einmal
        return speakOnce(ctx, paths, lang, text)
            ?: if (System.currentTimeMillis() - since < 15_000) speakOnce(ctx, paths, lang, text) else null
    }

    private fun speakOnce(ctx: Context, paths: Paths, lang: String, text: String): File? {
        val t = engine(ctx) ?: return null
        val v = voice(t, lang) ?: return null
        if (text.isBlank()) return null
        val dir = File(paths.localVoice, "tmp").apply { mkdirs() }
        val id = UUID.randomUUID().toString()
        val file = File(dir, "$id.wav")
        val done = CountDownLatch(1)
        var ok = false
        t.voice = v
        t.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
            override fun onStart(utteranceId: String?) {}
            override fun onDone(utteranceId: String?) { if (utteranceId == id) { ok = true; done.countDown() } }
            @Deprecated("Deprecated in Java")
            override fun onError(utteranceId: String?) { if (utteranceId == id) done.countDown() }
            override fun onError(utteranceId: String?, errorCode: Int) { if (utteranceId == id) done.countDown() }
        })
        val queued = t.synthesizeToFile(text, Bundle(), file, id) == TextToSpeech.SUCCESS
        if (queued && done.await(SPEAK_S, TimeUnit.SECONDS) && ok && file.length() > 44) return file
        file.delete()
        // Nach einem Fehler beim nächsten Mal neu verbinden (z. B. Sprachausgabe wurde aktualisiert)
        drop()
        return null
    }
}
