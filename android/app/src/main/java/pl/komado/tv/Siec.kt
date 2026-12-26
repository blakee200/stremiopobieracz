package pl.komado.tv

import android.content.Context
import android.content.SharedPreferences
import android.os.Build
import android.os.Handler
import android.os.Looper
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.Inet4Address
import java.net.InetSocketAddress
import java.net.NetworkInterface
import java.net.Socket
import java.net.URL
import java.net.URLEncoder
import java.util.concurrent.Callable
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors

val EKRAN = Handler(Looper.getMainLooper())
private val WATKI: ExecutorService = Executors.newCachedThreadPool()

/** Praca w tle, a potem wynik na ekranie. Bez [blad] błędy są pomijane. */
fun <T> wTle(praca: () -> T, blad: (Exception) -> Unit = {}, gotowe: (T) -> Unit = {}) {
    WATKI.execute {
        try {
            val w = praca()
            EKRAN.post { gotowe(w) }
        } catch (e: Exception) {
            EKRAN.post { blad(e) }
        }
    }
}

fun JSONArray.obiekty(): List<JSONObject> = (0 until length()).mapNotNull { optJSONObject(it) }
fun JSONObject.lista(k: String): List<JSONObject> = optJSONArray(k)?.obiekty() ?: emptyList()
/** optString zwraca „null” jako tekst, gdy w odpowiedzi jest null. */
fun JSONObject.tekst(k: String): String = if (isNull(k)) "" else optString(k)

/** Odpowiedź komputera z komunikatem dla użytkownika. */
class Odmowa(tresc: String, val kod: Int) : IOException(tresc)

data class Komputer(val adres: String, val id: String, val nazwa: String)

/** Rozmowa z Komado na komputerze (dekoder.py). */
object Siec {
    const val PORT = 8767
    const val BRAK = "Nie mam połączenia z komputerem. Sprawdź, czy jest włączony i czy działa na nim Komado."
    private lateinit var pamiec: SharedPreferences

    fun otworz(c: Context) {
        pamiec = c.applicationContext.getSharedPreferences("komputer", Context.MODE_PRIVATE)
    }

    val token get() = pamiec.getString("token", "") ?: ""
    val nazwa get() = pamiec.getString("nazwa", "") ?: ""
    private val adres get() = pamiec.getString("adres", "") ?: ""
    private val id get() = pamiec.getString("id", "") ?: ""
    val polaczony get() = token.isNotEmpty()

    fun zapamietaj(k: Komputer, token: String) =
        pamiec.edit().putString("adres", k.adres).putString("id", k.id).putString("nazwa", k.nazwa).putString("token", token).apply()

    fun zapomnij() = pamiec.edit().clear().apply()

    fun url(droga: String, vararg pola: Pair<String, Any>, host: String = adres) =
        "http://$host$droga" + if (pola.isEmpty()) "" else pola.joinToString("&", "?") { (k, w) -> k + "=" + URLEncoder.encode(w.toString(), "UTF-8") }

    fun polaczenie(adres: String, limit: Int = 15000, podpis: Boolean = true): HttpURLConnection =
        (URL(adres).openConnection() as HttpURLConnection).apply {
            connectTimeout = 4000
            readTimeout = limit
            instanceFollowRedirects = false
            if (podpis && polaczony) setRequestProperty("Authorization", "Bearer $token")
        }

    /** GET albo, gdy jest [dane], POST. Zwraca treść odpowiedzi. */
    fun tekst(adres: String, dane: JSONObject? = null, limit: Int = 15000, podpis: Boolean = true): String {
        val p = polaczenie(adres, limit, podpis)
        try {
            if (dane != null) {
                p.requestMethod = "POST"
                p.doOutput = true
                p.setRequestProperty("Content-Type", "application/json")
                p.outputStream.use { it.write(dane.toString().toByteArray()) }
            }
            val kod = p.responseCode
            val tresc = (if (kod < 400) p.inputStream else p.errorStream)?.use { it.readBytes().toString(Charsets.UTF_8) } ?: ""
            if (kod >= 400) throw Odmowa(runCatching { JSONObject(tresc).getString("error") }.getOrDefault("Komputer odpowiedział błędem $kod."), kod)
            return tresc
        } finally {
            p.disconnect()
        }
    }

    fun pytaj(droga: String, vararg pola: Pair<String, Any>, limit: Int = 60000) = JSONObject(zNowymAdresem { tekst(url(droga, *pola), null, limit) })
    fun pytajOListe(droga: String, vararg pola: Pair<String, Any>) = JSONArray(zNowymAdresem { tekst(url(droga, *pola), null, 60000) })
    fun wyslij(droga: String, dane: JSONObject) = JSONObject(zNowymAdresem { tekst(url(droga), dane, 60000) })

    private var szukano = 0L

    /** Router potrafi dać komputerowi nowy adres. Wtedy szukamy tego samego komputera jeszcze raz. */
    private fun <T> zNowymAdresem(f: () -> T): T {
        try {
            return f()
        } catch (e: Odmowa) {
            throw e
        } catch (e: IOException) {
            if (!odszukaj()) throw IOException(BRAK)
            return f()
        }
    }

    @Synchronized
    private fun odszukaj(): Boolean {
        if (hej(adres)?.id == id) return true
        if (System.currentTimeMillis() - szukano < 20000) return false
        val k = szukaj().firstOrNull { it.id == id }
        szukano = System.currentTimeMillis()
        if (k != null) pamiec.edit().putString("adres", k.adres).apply()
        return k != null
    }

    fun hej(host: String): Komputer? = try {
        val p = polaczenie(url("/api/hej", host = host), 3000, false)
        try {
            val o = JSONObject(p.inputStream.use { it.readBytes().toString(Charsets.UTF_8) })
            if (o.optString("app") == "komado") Komputer(host, o.getString("id"), o.optString("name")) else null
        } finally {
            p.disconnect()
        }
    } catch (e: Exception) {
        null
    }

    /** Pyta wszystkie adresy w sieci domowej, bo router potrafi nie przepuszczać zapytań do wszystkich naraz. */
    fun szukaj(): List<Komputer> {
        val moje = NetworkInterface.getNetworkInterfaces()?.toList().orEmpty().filter { runCatching { it.isUp && !it.isLoopback }.getOrDefault(false) }
            .flatMap { it.inetAddresses.toList() }.filter { it is Inet4Address && it.isSiteLocalAddress }.mapNotNull { it.hostAddress }
        val cele = moje.flatMap { ja -> (1..254).map { ja.substringBeforeLast('.') + "." + it }.filter { it != ja } }.distinct()
        val pula = Executors.newFixedThreadPool(48)
        try {
            return pula.invokeAll(cele.map { ip ->
                Callable {
                    val otwarty = try {
                        Socket().use { it.connect(InetSocketAddress(ip, PORT), 700) }
                        true
                    } catch (e: IOException) {
                        false
                    }
                    if (otwarty) hej("$ip:$PORT") else null
                }
            }).mapNotNull { it.get() }.distinctBy { it.id }
        } finally {
            pula.shutdown()
        }
    }

    fun popros(k: Komputer) = JSONObject(tekst(url("/api/paruj", host = k.adres), JSONObject().put("name", "${Build.MANUFACTURER} ${Build.MODEL}")))
    fun odpowiedz(k: Komputer, sekret: String) = JSONObject(tekst(url("/api/paruj", "secret" to sekret, host = k.adres)))
}
