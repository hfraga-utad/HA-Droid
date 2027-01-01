package de.drsilv.hapocket

import android.Manifest
import android.annotation.SuppressLint
import android.bluetooth.BluetoothManager
import android.bluetooth.le.BluetoothLeScanner
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanFilter
import android.bluetooth.le.ScanResult
import android.bluetooth.le.ScanSettings
import android.content.Context
import android.content.pm.PackageManager
import android.location.LocationManager
import android.os.Build
import android.os.ParcelUuid
import android.os.SystemClock
import org.json.JSONObject
import java.io.IOException
import java.io.OutputStream
import java.util.concurrent.ArrayBlockingQueue
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.TimeUnit

/**
 * Bluetooth-Sensoren über das Bluetooth des Handys (standardmäßig aus): hört mit, was BLE-Geräte aussenden, und
 * reicht es an Home Assistant weiter (GET /ble/stream, Gegenstück ble.py). Verbindet sich mit keinem Gerät.
 *
 * Päckchen: 2 Byte Länge, dann 6 Byte Adresse, 1 Byte Signalstärke, Rohdaten. Länge 0 = Lebenszeichen.
 *
 * Gesucht wird nur, solange Home Assistant mithört. Eigenheiten von Android:
 *  - Mit dunklem Bildschirm liefert eine Suche ohne Filter nichts (ab 8.1) → zweite Suche mit Filtern für verbreitete Sensoren.
 *  - Nach 10–30 Minuten stuft Android eine Suche herunter → vorher neu beginnen.
 *  - Mehr als 5 Starts in 30 s werden still ignoriert → zwischen zwei Versuchen warten.
 */
object BleScan {
    private const val PREFS = "hapocket"
    private const val RESTART_MS = 8 * 60_000L
    private const val RETRY_MS = 30_000L
    private const val ALIVE_MS = 10_000L
    /** Gleichbleibende Aussendungen höchstens so oft weitergeben. */
    private const val REPEAT_MS = 5_000L
    private const val RECENT_MS = 5 * 60_000L

    private class Seen(@Volatile var at: Long, @Volatile var data: ByteArray)

    private val frames = ArrayBlockingQueue<ByteArray>(500)
    private val seen = ConcurrentHashMap<String, Seen>()
    private val lock = Any()
    private var owner: Any? = null
    @Volatile private var running = false
    @Volatile private var lastError: String? = null

    private fun prefs(ctx: Context) = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
    fun enabled(ctx: Context) = prefs(ctx).getBoolean("ble_scan", false)
    private fun available(ctx: Context) = ctx.packageManager.hasSystemFeature(PackageManager.FEATURE_BLUETOOTH_LE)
    private fun granted(ctx: Context, p: String) = ctx.checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED

    /** Android zählt die Bluetooth-Suche als Standort; ab 12 kommt „Geräte in der Nähe“ dazu. */
    fun permissions(): Array<String> =
        if (Build.VERSION.SDK_INT >= 31) arrayOf(Manifest.permission.ACCESS_COARSE_LOCATION, "android.permission.BLUETOOTH_SCAN")
        else arrayOf(Manifest.permission.ACCESS_COARSE_LOCATION)

    fun hasPermission(ctx: Context) = permissions().all { granted(ctx, it) }

    /** Ohne „Immer zulassen“ kommt nichts an, sobald die App nicht zu sehen ist. */
    private fun hasBackground(ctx: Context) =
        Build.VERSION.SDK_INT < 29 || granted(ctx, "android.permission.ACCESS_BACKGROUND_LOCATION")

    @Suppress("DEPRECATION")
    private fun locationOn(ctx: Context): Boolean = try {
        if (Build.VERSION.SDK_INT >= 28) ctx.getSystemService(LocationManager::class.java).isLocationEnabled
        else android.provider.Settings.Secure.getInt(ctx.contentResolver, android.provider.Settings.Secure.LOCATION_MODE, 0) != 0
    } catch (_: Exception) { true }

    fun configure(ctx: Context, on: Boolean) {
        prefs(ctx).edit().putBoolean("ble_scan", on).apply()
        if (on) { if (!hasPermission(ctx)) Screen.askBle() } else stop()
    }

    /** Beendet den Strom (und mit ihm die Suche). */
    fun stop() { synchronized(lock) { owner = null } }

    private fun uuid16(hex: String) = ParcelUuid.fromString("0000$hex-0000-1000-8000-00805f9b34fb")

    /** Für den dunklen Bildschirm: verbreitete Sensoren, nach Dienst-Daten bzw. Hersteller. */
    private fun filters(): List<ScanFilter> {
        val services = listOf(
            "fe95",  // Xiaomi
            "fcd2",  // BTHome (Shelly BLU, eigene Sensoren)
            "181a",  // Xiaomi-Thermometer mit ATC-Firmware
            "181b", "181d",  // Waagen
            "fd3d", "0d00",  // SwitchBot
            "fdcd",  // Qingping
            "feaa",  // Eddystone
        ).map { ScanFilter.Builder().setServiceData(uuid16(it), byteArrayOf(), byteArrayOf()).build() }
        val makers = listOf(
            0x0499,  // Ruuvi
            0x0969,  // SwitchBot
            0xEC88, 0x0001,  // Govee
        ).map { ScanFilter.Builder().setManufacturerData(it, byteArrayOf(), byteArrayOf()).build() }
        // iBeacon: Apple mit Kennung 02 15 (sonst käme jedes iPhone)
        val beacon = ScanFilter.Builder().setManufacturerData(0x004C, byteArrayOf(0x02, 0x15), byteArrayOf(-1, -1)).build()
        return services + makers + beacon
    }

    private class Callback : ScanCallback() {
        @Volatile var failed: Int? = null
        override fun onScanResult(type: Int, r: ScanResult) = take(r)
        override fun onBatchScanResults(results: MutableList<ScanResult>) = results.forEach { take(it) }
        override fun onScanFailed(code: Int) { failed = code }
    }

    private fun take(r: ScanResult) {
        val address = r.device?.address ?: return
        val raw = trim(r.scanRecord?.bytes ?: return)
        if (raw.isEmpty()) return
        val now = SystemClock.elapsedRealtime()
        val old = seen[address]
        if (old != null && now - old.at < REPEAT_MS && old.data.contentEquals(raw)) return
        if (old == null) seen[address] = Seen(now, raw) else { old.at = now; old.data = raw }
        val f = frame(address, r.rssi, raw)
        // Kommt Home Assistant nicht hinterher, fällt das Älteste weg
        while (!frames.offer(f)) frames.poll()
    }

    /** Android hängt Nullen an. Ein Eintrag mit Länge 0 beendet die Daten. */
    internal fun trim(b: ByteArray): ByteArray {
        var i = 0
        while (i < b.size) {
            val n = b[i].toInt() and 0xFF
            if (n == 0 || i + 1 + n > b.size) break
            i += n + 1
        }
        return b.copyOf(i)
    }

    internal fun frame(address: String, rssi: Int, raw: ByteArray): ByteArray {
        val size = 7 + raw.size
        val out = ByteArray(2 + size)
        out[0] = (size shr 8).toByte(); out[1] = size.toByte()
        address.split(':').forEachIndexed { i, h -> out[2 + i] = h.toInt(16).toByte() }
        out[8] = rssi.coerceIn(-128, 127).toByte()
        raw.copyInto(out, 9)
        return out
    }

    private fun problem(ctx: Context): String? = when {
        !available(ctx) -> "no_bluetooth"
        !hasPermission(ctx) -> "no_permission"
        ctx.getSystemService(BluetoothManager::class.java)?.adapter?.isEnabled != true -> "bluetooth_off"
        !locationOn(ctx) -> "location_off"
        else -> null
    }

    /** Läuft im Thread der Anfrage und bleibt offen, bis Home Assistant auflegt oder ausgeschaltet wird. */
    @SuppressLint("MissingPermission")
    fun stream(ctx: Context, out: OutputStream) {
        val me = Any()
        synchronized(lock) { owner = me }
        frames.clear(); seen.clear()
        var scanner: BluetoothLeScanner? = null
        var active: List<Callback> = emptyList()
        var nextStart = 0L
        fun end() {
            for (c in active) try { scanner?.stopScan(c) } catch (_: Exception) {}
            active = emptyList(); running = false
        }
        try {
            out.write("HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\nConnection: close\r\n\r\n".toByteArray(Charsets.US_ASCII))
            out.flush()
            var alive = SystemClock.elapsedRealtime()
            while (synchronized(lock) { owner === me }) {
                val now = SystemClock.elapsedRealtime()
                val bad = problem(ctx) ?: active.firstNotNullOfOrNull { it.failed }?.let { "scan_failed_$it" }
                if (bad != null && active.isNotEmpty()) { end(); nextStart = now + RETRY_MS }
                if (bad != null) report(bad)
                else if (now >= nextStart) {
                    end()
                    nextStart = now + RESTART_MS
                    try {
                        scanner = ctx.getSystemService(BluetoothManager::class.java).adapter.bluetoothLeScanner
                            ?: throw IllegalStateException("bluetoothLeScanner")
                        val set = ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_BALANCED).build()
                        val all = Callback(); val known = Callback()
                        active = listOf(all, known)
                        scanner.startScan(null, set, all)
                        scanner.startScan(filters(), set, known)
                        running = true
                        report(null)
                    } catch (e: Exception) {
                        end(); nextStart = now + RETRY_MS
                        report("scan_failed"); AppLog.e(tr("Bluetooth-Sensoren: Suche startet nicht", "Bluetooth sensors: scan does not start"), e)
                    }
                }
                val f = frames.poll(2, TimeUnit.SECONDS)
                if (f != null) out.write(f)
                if (now - alive > ALIVE_MS) { out.write(byteArrayOf(0, 0)); alive = now }
                if (frames.isEmpty()) out.flush()
            }
        } catch (_: IOException) {
        } catch (_: InterruptedException) {
        } finally {
            end()
            synchronized(lock) { if (owner === me) owner = null }
        }
    }

    private fun report(error: String?) {
        if (error == lastError && error != null) return
        if (error != null) AppLog.i(tr("Bluetooth-Sensoren: $error", "Bluetooth sensors: $error"))
        else if (lastError != null) AppLog.i(tr("Bluetooth-Sensoren: Suche läuft", "Bluetooth sensors: scanning"))
        lastError = error
    }

    fun status(ctx: Context): JSONObject {
        val since = SystemClock.elapsedRealtime() - RECENT_MS
        seen.entries.removeIf { it.value.at < since }
        val on = enabled(ctx)
        return JSONObject()
            .put("available", available(ctx))
            .put("enabled", on)
            .put("running", running)
            .put("background", hasBackground(ctx))
            .put("devices", if (running) seen.size else 0)
            .put("error", (if (on) problem(ctx) ?: lastError else null) ?: JSONObject.NULL)
    }
}
