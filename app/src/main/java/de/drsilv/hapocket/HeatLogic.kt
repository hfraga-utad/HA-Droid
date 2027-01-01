package de.drsilv.hapocket

/**
 * Hitzeschutz: reine Entscheidung ohne Android, damit sie sich prüfen lässt. Die Stufen steigen mit der
 * Akkutemperatur und fallen erst wieder, wenn der Akku deutlich abgekühlt ist (sonst schaltet es hin und her).
 */
class HeatLogic {
    enum class Level { OK, WARM, HOT, REST, ALARM }

    var level = Level.OK
        private set
    private var restSince = -1L
    private var alarmSince = -1L

    fun reset() { level = Level.OK; restSince = -1; alarmSince = -1 }

    /** [temp] in °C (null = unbekannt: nichts ändern), [battery] in %, [now] in ms (läuft nur vorwärts). */
    fun feed(temp: Float?, battery: Int?, now: Long): Level {
        if (temp == null || temp < -30f || temp > 150f) return level
        if (level != Level.OK && temp <= COOL) { reset(); return level }
        // Fast leer und nicht mehr zu heiß zum Laden: weitermachen, sonst geht das Gerät ganz aus
        if (level >= Level.HOT && temp < WARM + 1 && battery != null && battery <= LOW_BATTERY) { reset(); level = Level.WARM; return level }

        if (level < Level.WARM && temp >= WARM) level = Level.WARM
        if (level < Level.HOT && temp >= HOT) level = Level.HOT
        // Die letzten Stufen erst, wenn es so heiß bleibt: einzelne Ausreißer zählen nicht, und die Steckdose hat Zeit zum Abschalten
        restSince = if (temp >= REST) (if (restSince < 0) now else restSince) else -1
        if (level == Level.HOT && restSince >= 0 && now - restSince >= HOLD_MS) level = Level.REST
        alarmSince = if (temp >= ALARM) (if (alarmSince < 0) now else alarmSince) else -1
        if (level >= Level.HOT && alarmSince >= 0 && now - alarmSince >= ALARM_HOLD_MS) level = Level.ALARM
        return level
    }

    companion object {
        const val COOL = 40f      // ab hier gilt der Akku wieder als kühl
        const val WARM = 42f      // Hinweis
        const val HOT = 45f       // Laden stoppen (Steckdose, macht die Erweiterung)
        const val REST = 48f      // Weckwort, Kamera, ESPHome anhalten
        const val ALARM = 50f     // alles klingelt, danach pausiert auch Home Assistant
        const val HOLD_MS = 60_000L
        const val ALARM_HOLD_MS = 20_000L
        const val LOW_BATTERY = 15
    }
}
