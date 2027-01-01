package app.ha.droid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.nio.file.Files

class SlimTest {
    @Test fun loeschtNurWasDoppeltOderFuerEntwicklerIst() {
        val root = Files.createTempDirectory("slim").toFile()
        val web = File(root, "usr/local/lib/python3.14/site-packages/web").apply { mkdirs() }
        val gone = listOf("a.js.map", "a.css.map", "a.js.br")
        val stay = listOf("a.js", "a.js.gz", "only.js.br", "world.map", "a.py")
        (gone + stay).forEach { File(web, it).writeText("12345") }
        val outside = File(root, "config/a.js.map").apply { parentFile!!.mkdirs(); writeText("x") }

        assertEquals(15L, Slim.run(root))
        gone.forEach { assertFalse(it, File(web, it).exists()) }
        stay.forEach { assertTrue(it, File(web, it).exists()) }
        assertTrue(outside.exists())

        File(web, "b.js.map").writeText("x")
        assertEquals("nur einmal je Version", 0L, Slim.run(root))
        root.deleteRecursively()
    }
}
