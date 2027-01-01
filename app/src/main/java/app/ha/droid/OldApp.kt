package app.ha.droid

import android.content.Context
import java.net.InetSocketAddress
import java.net.Socket

/**
 * HA-Droid bis 0.1.126 hatte andere Paketnamen. Android hält es für eine andere App, beide können also
 * nebeneinander installiert sein – benutzen aber dieselben Anschlüsse.
 */
object OldApp {
    private val PACKAGES = listOf("de.drsilv.hapocket", "app.hadroid")

    fun installed(ctx: Context): Boolean =
        PACKAGES.any { try { ctx.packageManager.getPackageInfo(it, 0); true } catch (_: Exception) { false } }

    /** Blockiert kurz – nicht im UI-Thread aufrufen. Antwortet Home Assistant, kann es nur das der alten App sein. */
    fun running(ctx: Context): Boolean = installed(ctx) && !HaService.haRuns &&
        try { Socket().use { it.connect(InetSocketAddress("127.0.0.1", 8123), 1000) }; true } catch (_: Exception) { false }
}
