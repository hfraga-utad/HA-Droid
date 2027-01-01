package de.drsilv.hapocket

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Typeface
import java.io.File

/**
 * Schriftarten für die Standby-Uhr: nur die, die das Gerät selbst mitbringt (die App liefert keine mit).
 * Namen kommen aus Androids Schriftlisten, dazu die üblichen. Unbekannte Namen zeichnet Android mit der
 * Standardschrift, und viele Namen meinen dieselbe Schrift – deshalb zählt nur, was anders aussieht.
 */
object StandbyFonts {
    const val DEFAULT = "sans-serif-thin"
    private val USUAL = listOf(
        DEFAULT, "sans-serif", "sans-serif-light", "sans-serif-medium", "sans-serif-black", "sans-serif-condensed",
        "sans-serif-condensed-light", "serif", "monospace", "serif-monospace", "casual", "cursive",
    )
    private val LISTS = listOf(
        "/system/etc/fonts.xml", "/system/etc/font_fallback.xml", "/product/etc/fonts_customization.xml", "/system_ext/etc/fonts_customization.xml",
    )
    private val TAG = Regex("<(?:family|family-list|alias)\\b[^>]*?\\sname=\"([^\"]+)\"")
    private val NAME = Regex("[A-Za-z0-9._-]{1,40}")

    /** Namen aus einer Android-Schriftliste (XML). */
    fun names(xml: String): List<String> = TAG.findAll(xml).map { it.groupValues[1] }.filter { NAME.matches(it) }.distinct().toList()

    val all: List<String> by lazy {
        val found = LISTS.flatMap { p -> try { names(File(p).readText()) } catch (_: Exception) { emptyList() } }
        val seen = HashSet<Int>()
        try { (USUAL + found.sorted()).distinct().filter { seen.add(look(it)) }.take(40) } catch (_: Exception) { listOf(DEFAULT) }
    }

    fun typeface(name: String): Typeface = Typeface.create(name, Typeface.NORMAL)

    /** Prüfzahl des Aussehens der Ziffern. */
    private fun look(name: String): Int {
        val bmp = Bitmap.createBitmap(420, 64, Bitmap.Config.ARGB_8888)
        Canvas(bmp).drawText("0123456789:", 4f, 48f, Paint(Paint.ANTI_ALIAS_FLAG).apply { textSize = 44f; typeface = typeface(name) })
        val px = IntArray(420 * 64)
        bmp.getPixels(px, 0, 420, 0, 0, 420, 64)
        bmp.recycle()
        return px.contentHashCode()
    }
}
