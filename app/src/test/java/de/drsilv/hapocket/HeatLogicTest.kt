package de.drsilv.hapocket

import de.drsilv.hapocket.HeatLogic.Level.*
import org.junit.Assert.assertEquals
import org.junit.Test

class HeatLogicTest {
    private val h = HeatLogic()
    private var now = 0L
    /** [s] Sekunden lang dieselbe Temperatur, alle 10 s eine Messung. */
    private fun hold(t: Float?, s: Int = 10, battery: Int? = 60): HeatLogic.Level {
        repeat(s / 10) { now += 10_000; h.feed(t, battery, now) }
        return h.level
    }

    @Test fun stufenUndAbkuehlen() {
        assertEquals(OK, hold(41.9f, 600))
        assertEquals(WARM, hold(42f))
        assertEquals(WARM, hold(41f, 600))   // noch nicht kühl genug
        assertEquals(OK, hold(40f))
        assertEquals(HOT, hold(45f))
        assertEquals(HOT, hold(41f, 600))
        assertEquals(OK, hold(39.5f))
    }

    @Test fun anhaltenErstNachEinerMinute() {
        assertEquals(HOT, hold(49f, 60))
        assertEquals(HOT, hold(47.9f))       // Ausreißer nach unten: von vorn zählen
        assertEquals(HOT, hold(49f, 60))
        assertEquals(REST, hold(49f))
        assertEquals(REST, hold(44f, 600))
        assertEquals(OK, hold(40f))
    }

    @Test fun alarmBei50NachZwanzigSekunden() {
        assertEquals(HOT, hold(50f, 20))
        assertEquals(HOT, hold(49.9f))       // unterbrochen: von vorn
        assertEquals(HOT, hold(50f, 20))
        assertEquals(ALARM, hold(50f))
        assertEquals(ALARM, hold(44f, 600))
        assertEquals(OK, hold(40f))
        hold(49f, 70); assertEquals(REST, h.level)
        assertEquals(ALARM, hold(51f, 30))
    }

    @Test fun fastLeerDarfWiederLaden() {
        hold(49f, 70); assertEquals(REST, h.level)
        assertEquals(REST, hold(44f, 60, battery = 10))
        assertEquals(WARM, hold(42.5f, 10, battery = 15))
        assertEquals(HOT, hold(45f, 10, battery = 15))
    }

    @Test fun unbekannteWerteAendernNichts() {
        assertEquals(OK, hold(null)); assertEquals(OK, hold(500f, 120))
        hold(46f); assertEquals(HOT, hold(null, 600)); assertEquals(HOT, hold(-273f))
    }
}
