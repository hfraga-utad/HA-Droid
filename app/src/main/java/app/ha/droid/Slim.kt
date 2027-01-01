package app.ha.droid

import java.io.File
import java.io.IOException
import java.nio.file.FileVisitResult
import java.nio.file.Files
import java.nio.file.Path
import java.nio.file.SimpleFileVisitor
import java.nio.file.attribute.BasicFileAttributes

/**
 * Räumt nach dem Entpacken des offiziellen Images auf. Gelöscht wird nur, was nie eine Funktion hat:
 *  - Source-Maps (*.js.map, *.css.map): nur für die Entwicklerwerkzeuge des Browsers
 *  - Brotli-Kopien (*.br), wenn dieselbe Datei auch als *.gz da ist: Der Webserver nimmt dann die
 * Zusammen rund 170 MB (gemessen mit 2026.12.4). Alles andere bleibt, auch Treiber und Bibliotheken für Geräte,
 * die hier (noch) niemand hat. Ein Merker im Linux-Ordner sorgt dafür, dass es je Version nur einmal läuft.
 */
object Slim {
    private const val MARK = ".hadroid-slim"
    private val MAP = Regex(".*\\.(js|css)\\.map")

    /** Gibt die freigegebenen Bytes zurück, 0 wenn schon aufgeräumt. Fehler sind nie schlimm: Dann bleibt etwas liegen. */
    fun run(rootfs: File): Long {
        val mark = File(rootfs, MARK)
        if (mark.exists()) return 0
        var freed = 0L
        for (py in File(rootfs, "usr/local/lib").listFiles { f -> f.name.startsWith("python3") }.orEmpty()) {
            val dir = File(py, "site-packages")
            if (!dir.isDirectory) continue
            Files.walkFileTree(dir.toPath(), object : SimpleFileVisitor<Path>() {
                override fun visitFile(p: Path, a: BasicFileAttributes): FileVisitResult {
                    val name = p.fileName.toString()
                    val useless = a.isRegularFile && (MAP.matches(name) ||
                        name.endsWith(".br") && Files.isRegularFile(p.resolveSibling(name.removeSuffix(".br") + ".gz")))
                    if (useless) try { Files.delete(p); freed += a.size() } catch (_: IOException) {}
                    return FileVisitResult.CONTINUE
                }
                override fun visitFileFailed(p: Path, e: IOException) = FileVisitResult.CONTINUE
                override fun postVisitDirectory(d: Path, e: IOException?) = FileVisitResult.CONTINUE
            })
        }
        try { mark.writeText("1\n") } catch (_: IOException) {}
        return freed
    }
}
