package de.drsilv.hapocket

import java.util.Locale

/**
 * Texte der App. Deutsch und Englisch stehen nebeneinander im Code; weitere Sprachen werden über den englischen Text in
 * `resources/lang/<sprache>.json` nachgeschlagen ({0}, {1} … = eingesetzte Werte). Was dort fehlt, bleibt englisch –
 * Protokollzeilen mit Absicht. Neue Texte immer mit tr(…) anlegen; `scripts/check-i18n.py` zeigt, was fehlt.
 */
object I18n {
    private val lang: String get() = Locale.getDefault().language
    val de: Boolean get() = lang == "de"

    @Volatile private var table: Texts? = null

    fun translate(en: String): String {
        val l = lang
        if (l == "en") return en
        val t = table?.takeIf { it.lang == l } ?: Texts.load(l).also { table = it }
        return t.find(en)
    }
}

/** Übersetzungen einer Sprache: englischer Text → Text, mit Platzhaltern {0}, {1} … */
class Texts(val lang: String, all: Map<String, String>) {
    private class Pattern(val start: String, val regex: Regex, val text: String)

    private val exact = all.filterKeys { !PLACE.containsMatchIn(it) }
    private val patterns = all.filterKeys { PLACE.containsMatchIn(it) }.map { (en, text) ->
        val parts = en.split(PLACE)
        Pattern(parts.first(), Regex(parts.joinToString("(.*?)") { Regex.escape(it) }, RegexOption.DOT_MATCHES_ALL), text)
    }

    fun find(en: String): String {
        exact[en]?.let { return it }
        for (p in patterns) {
            if (!en.startsWith(p.start)) continue
            val m = p.regex.matchEntire(en) ?: continue
            return PLACE.replace(p.text) { m.groupValues.getOrElse(it.groupValues[1].toInt() + 1) { "" } }
        }
        return en
    }

    companion object {
        private val PLACE = Regex("\\{(\\d)\\}")

        fun load(lang: String): Texts {
            val all = HashMap<String, String>()
            try {
                Texts::class.java.getResourceAsStream("/lang/$lang.json")?.use { s ->
                    val o = org.json.JSONObject(s.readBytes().toString(Charsets.UTF_8))
                    for (k in o.keys()) all[k] = o.getString(k)
                }
            } catch (_: Exception) { /* dann bleibt es englisch */ }
            return Texts(lang, all)
        }
    }
}

fun tr(de: String, en: String): String = if (I18n.de) de else I18n.translate(en)

/** Zustände, die an mehreren Stellen verglichen werden. */
object St {
    val RUNNING: String get() = tr("Home Assistant läuft", "Home Assistant is running")
    val STOPPED: String get() = tr("Gestoppt", "Stopped")
}
