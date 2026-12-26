package pl.komado.tv

import android.content.Context
import org.json.JSONObject
import java.io.File
import java.io.IOException

fun zapiszBezpiecznie(p: File, tresc: String) {
    val tmp = File(p.path + ".tmp")
    tmp.writeText(tresc)
    if (!tmp.renameTo(p)) throw IOException("Nie mogę zapisać ${p.name}")
}

/** Gdzie przerwano oglądanie. Najpierw zapis na dekoderze, a na komputer trafia, gdy tylko jest połączenie. */
object Miejsca {
    private lateinit var plik: File
    private var dane = JSONObject()         // numer pliku -> {pos, dur, at, end, done, sent}

    fun otworz(c: Context) {
        plik = File(c.filesDir, "miejsca.json")
        dane = runCatching { JSONObject(plik.readText()) }.getOrDefault(JSONObject())
    }

    @Synchronized
    fun zapisz(id: String, pos: Double, dur: Double, koniec: Boolean) {
        if (dur <= 0 || pos < 0) return
        val end = koniec || pos > dur * .93
        val done = end || dane.optJSONObject(id)?.optBoolean("done") == true
        dane.put(id, JSONObject().put("pos", if (end) 0.0 else pos).put("dur", dur).put("at", System.currentTimeMillis()).put("end", end).put("done", done).put("sent", false))
        zachowaj()
    }

    @Synchronized
    fun daj(id: String): JSONObject? = dane.optJSONObject(id)

    /** Miejsce z komputera, chyba że na dekoderze jest nowsze, jeszcze niewysłane. */
    fun nowsze(id: String, zKomputera: JSONObject?): JSONObject {
        val tu = daj(id)
        return if (tu != null && (zKomputera == null || !tu.optBoolean("sent"))) tu else zKomputera ?: JSONObject()
    }

    private fun zachowaj() = runCatching { zapiszBezpiecznie(plik, dane.toString()) }

    @Synchronized
    private fun czekajace() = dane.keys().asSequence().toList().mapNotNull { k -> dane.optJSONObject(k)?.takeIf { !it.optBoolean("sent") }?.let { k to JSONObject(it.toString()) } }

    @Synchronized
    private fun wyslane(id: String, at: Long) {
        val x = dane.optJSONObject(id) ?: return
        if (x.optLong("at") == at) x.put("sent", true)
        zachowaj()
    }

    private val wysylanie = Any()

    /** Wołać w tle. Błąd sieci zostawia resztę na następny raz. */
    fun wyslij() = synchronized(wysylanie) {
        if (!Siec.polaczony) return@synchronized
        for ((id, x) in czekajace().sortedBy { it.second.optLong("at") }) {
            val at = x.optLong("at")
            try {
                val pos = if (x.optBoolean("end")) x.optDouble("dur") else x.optDouble("pos")
                Siec.wyslij("/api/miejsce", JSONObject().put("id", id).put("pos", pos).put("dur", x.optDouble("dur")).put("end", x.optBoolean("end"))
                    .put("ago", (System.currentTimeMillis() - at) / 1000.0))
            } catch (e: Odmowa) {
                if (e.kod != 400) return@synchronized       // 400: tego pliku nie ma już na komputerze
            } catch (e: IOException) {
                return@synchronized
            }
            wyslane(id, at)
        }
    }
}
