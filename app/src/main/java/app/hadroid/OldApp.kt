package app.hadroid

import android.content.Context
import java.net.InetSocketAddress
import java.net.Socket

/**
 * HA-Droid bis 0.1.125 hatte einen anderen Paketnamen. Android hält es für eine andere App, beide können also
 * nebeneinander installiert sein – benutzen aber dieselben Anschlüsse.
 */
object OldApp {
    private const val PACKAGE = "de.drsilv.hapocket"

    fun installed(ctx: Context): Boolean =
        try { ctx.packageManager.getPackageInfo(PACKAGE, 0); true } catch (_: Exception) { false }

    /** Blockiert kurz – nicht im UI-Thread aufrufen. Antwortet Home Assistant, kann es nur das der alten App sein. */
    fun running(ctx: Context): Boolean = installed(ctx) && !HaService.haRuns &&
        try { Socket().use { it.connect(InetSocketAddress("127.0.0.1", 8123), 1000) }; true } catch (_: Exception) { false }
}
