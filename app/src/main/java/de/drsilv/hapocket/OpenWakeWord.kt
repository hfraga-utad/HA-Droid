package de.drsilv.hapocket

import org.tensorflow.lite.DataType
import org.tensorflow.lite.Interpreter
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Weckwörter im Format openWakeWord (das nimmt auch die App Dicio). Drei Modelle hintereinander:
 * Ton → Mel-Spektrum (8 Zeilen je 80 ms) → Merkmale aus den letzten 76 Zeilen → Übereinstimmung aus den letzten n Merkmalen.
 * Die ersten beiden sind für alle Weckwörter gleich und liegen in /config/hapocket/wakeword/openwakeword (wakewords.py).
 */
class OpenWakeWord(mel: ByteArray, embedding: ByteArray, wake: ByteArray) : AutoCloseable {
    private val melNet = net(withInputShape(mel, 1, CONTEXT + CHUNK))
    private val embNet = net(embedding).apply { resizeInput(0, intArrayOf(1, MEL_ROWS, MEL_BANDS, 1)) }
    private val wakeNet = net(wake)
    private val history: Int

    private val audio = FloatArray(CONTEXT + CHUNK)
    private var filled = CONTEXT
    private val melRows = FloatArray(MEL_ROWS * MEL_BANDS)
    private val features: FloatArray
    private var runs = 0

    private val melIn: ByteBuffer; private val melOut: ByteBuffer
    private val embIn: ByteBuffer; private val embOut: ByteBuffer
    private val wakeIn: ByteBuffer; private val wakeOut: ByteBuffer

    init {
        for (n in listOf(melNet, embNet, wakeNet)) n.allocateTensors()
        val shape = wakeNet.getInputTensor(0).shape()                // [1, n, 96]
        require(shape.size == 3 && shape[2] == FEATURES && wakeNet.getInputTensor(0).dataType() == DataType.FLOAT32) {
            tr("Dieses openWakeWord-Modell passt nicht", "This openWakeWord model does not fit")
        }
        history = shape[1]
        features = FloatArray(history * FEATURES)
        fun input(n: Interpreter) = direct(n.getInputTensor(0).numBytes())
        fun output(n: Interpreter) = direct(n.getOutputTensor(0).numBytes())
        melIn = input(melNet); melOut = output(melNet)
        embIn = input(embNet); embOut = output(embNet)
        wakeIn = input(wakeNet); wakeOut = output(wakeNet)
        reset()
    }

    fun reset() {
        audio.fill(0f); filled = CONTEXT
        melRows.fill(1f); features.fill(0f); runs = 0
    }

    /** Ton anfügen. Alle 80 ms kommt eine Übereinstimmung (0–1) zurück, sonst null. */
    fun feed(pcm: ShortArray): Float? {
        var p: Float? = null
        for (s in pcm) {
            audio[filled++] = s.toFloat()
            if (filled == audio.size) {
                p = step()
                audio.copyInto(audio, 0, CHUNK, CHUNK + CONTEXT)
                filled = CONTEXT
            }
        }
        return p
    }

    private fun step(): Float? {
        run(melNet, audio, melIn, melOut)
        val fresh = melOut.remaining() / 4
        melRows.copyInto(melRows, 0, fresh, melRows.size)
        for (i in melRows.size - fresh until melRows.size) melRows[i] = melOut.float / 10f + 2f

        run(embNet, melRows, embIn, embOut)
        features.copyInto(features, 0, FEATURES, features.size)
        for (i in features.size - FEATURES until features.size) features[i] = embOut.float

        run(wakeNet, features, wakeIn, wakeOut)
        return if (++runs <= SETTLE) null else wakeOut.float
    }

    private fun run(n: Interpreter, values: FloatArray, input: ByteBuffer, output: ByteBuffer) {
        input.rewind(); input.asFloatBuffer().put(values)
        output.rewind()
        n.run(input, output)
        output.rewind()
    }

    override fun close() { melNet.close(); embNet.close(); wakeNet.close() }

    companion object {
        const val CUTOFF = 0.5f
        private const val CHUNK = 1280        // 80 ms
        private const val CONTEXT = 480       // 30 ms davor, damit die Mel-Zeilen nahtlos anschließen
        private const val MEL_ROWS = 76
        private const val MEL_BANDS = 32
        private const val FEATURES = 96
        private const val SETTLE = 5

        private fun direct(bytes: Int) = ByteBuffer.allocateDirect(bytes).order(ByteOrder.nativeOrder())
        private fun net(model: ByteArray) =
            Interpreter(direct(model.size).apply { put(model); rewind() }, Interpreter.Options().setNumThreads(1))

        /**
         * Trägt die Eingabegröße direkt in die Modell-Datei ein (FlatBuffer: subgraphs[0].tensors[inputs[0]].shape).
         * Das Mel-Modell steht ab Werk auf [1, 1], und der Interpreter reserviert schon beim Anlegen den Speicher dafür:
         * „BytesRequired number of elements overflowed“. resizeInput() käme also zu spät.
         */
        internal fun withInputShape(model: ByteArray, vararg shape: Int): ByteArray {
            val out = model.copyOf()
            val b = ByteBuffer.wrap(out).order(ByteOrder.LITTLE_ENDIAN)
            fun ref(pos: Int) = pos + b.getInt(pos)
            fun field(table: Int, index: Int): Int {
                val vtable = table - b.getInt(table)
                return table + b.getShort(vtable + 4 + 2 * index)
            }
            fun item(vector: Int, index: Int) = vector + 4 + 4 * index
            val graph = ref(item(ref(field(ref(0), 2)), 0))
            val input = b.getInt(item(ref(field(graph, 1)), 0))
            val dims = ref(field(ref(item(ref(field(graph, 0)), input)), 0))
            require(b.getInt(dims) == shape.size) { tr("Dieses openWakeWord-Modell passt nicht", "This openWakeWord model does not fit") }
            shape.forEachIndexed { i, n -> b.putInt(item(dims, i), n) }
            return out
        }

        /** Erwartet das Modell openWakeWord-Merkmale (statt der 40 von microWakeWord)? */
        fun fits(shape: IntArray) = shape.size == 3 && shape[2] == FEATURES

        /** Die Empfindlichkeit der Seite gilt für microWakeWord; openWakeWord schlägt schon bei kleineren Werten an. */
        fun cutoff(chosen: Float) = when {
            chosen <= 0f -> CUTOFF
            chosen >= 0.95f -> 0.8f
            chosen >= 0.85f -> 0.35f
            else -> 0.2f
        }
    }
}
