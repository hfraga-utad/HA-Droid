package de.drsilv.hapocket

import org.junit.Assert.assertArrayEquals
import org.junit.Test

class BleScanTest {
    @Test fun nullenAmEndeFallenWeg() {
        val data = byteArrayOf(2, 1, 6, 3, 9, 65, 66)
        assertArrayEquals(data, BleScan.trim(data + ByteArray(20)))
        assertArrayEquals(byteArrayOf(2, 1, 6), BleScan.trim(byteArrayOf(2, 1, 6, 30, 1)))  // abgeschnittener Eintrag
        assertArrayEquals(ByteArray(0), BleScan.trim(ByteArray(62)))
    }

    @Test fun paeckchenWieInBlePy() {
        assertArrayEquals(
            byteArrayOf(0, 10, 0xA4.toByte(), 0xC1.toByte(), 0x38, 1, 2, 3, (-60).toByte(), 2, 1, 6),
            BleScan.frame("A4:C1:38:01:02:03", -60, byteArrayOf(2, 1, 6)))
    }
}
