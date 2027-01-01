package de.drsilv.hapocket

import org.junit.Assert.assertEquals
import org.junit.Test

class TextsTest {
    private val t = Texts("pt", mapOf("Stop" to "Parar", "{0}: layer {1}/{2} (5 %)" to "{0}: camada {1} de {2} (5 %)", "Failed: {0}" to "Falhou: {0}"))

    @Test fun genauUndUnbekannt() {
        assertEquals("Parar", t.find("Stop"))
        assertEquals("Stopp", t.find("Stopp"))
    }

    @Test fun platzhalter() {
        assertEquals("HA: camada 2 de 22 (5 %)", t.find("HA: layer 2/22 (5 %)"))
        assertEquals("Falhou: a\n\$1 b", t.find("Failed: a\n\$1 b"))
    }
}
