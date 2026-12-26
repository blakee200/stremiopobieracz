package pl.komado.tv

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.net.wifi.WifiManager
import android.os.Build
import android.os.Environment
import android.os.PowerManager
import android.os.StatFs
import android.os.storage.StorageManager
import android.system.ErrnoException
import android.system.OsConstants
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.IOException
import java.io.RandomAccessFile

class Dysk(val nazwa: String, val folder: File) {
    val wolne get() = runCatching { StatFs(folder.path).availableBytes }.getOrDefault(0L)
    val calosc get() = runCatching { StatFs(folder.path).totalBytes }.getOrDefault(0L)
    private val moje get() = Pobrane.lista().filter { it.plik.parentFile == folder }
    /** Filmy z Komado, razem z niedokończonymi. */
    val komado get() = moje.sumOf { if (it.gotowy) it.rozmiar else it.jest }
    /** Ile jeszcze dojdzie z kolejki. Rozmiaru wersji, których komputer nie przygotował, nie znamy. */
    val dojdzie get() = moje.filter { !it.gotowy && it.stan != "blad" }.sumOf { (it.rozmiar - it.jest).coerceAtLeast(0) }
    val opis get() = "$nazwa: wolne ${rozmiarTekst(wolne)} z ${rozmiarTekst(calosc)}"
}

/** Jeden film albo odcinek na dekoderze. [dane] to opis z komputera (/api/film), dzięki któremu da się oglądać bez niego. */
class Pobrany(val dane: JSONObject) {
    val id: String get() = dane.getString("id")
    val q get() = dane.optInt("q", -1)              // -1: plik z dysku bez zmian, 0: oryginalny obraz z nowym dźwiękiem, inaczej wysokość obrazu
    val plik get() = File(dane.getString("file"))
    val czesc get() = File(plik.path + ".part")
    var stan: String                                // czeka | przygotowanie | pobiera | pauza | blad | gotowe
        get() = dane.optString("state")
        set(v) { dane.put("state", v) }
    val gotowy get() = stan == "gotowe"
    val rozmiar get() = dane.optLong("bytes")
    var jest = 0L                                   // ile bajtów już jest, na bieżąco
    var uwaga = ""

    val opis: String
        get() = when (stan) {
            "gotowe" -> if (plik.exists()) rozmiarTekst(rozmiar) else "Dysk odłączony"
            "czeka" -> "Czeka w kolejce"
            "przygotowanie" -> uwaga.ifEmpty { "Komputer przygotowuje plik" }
            "pobiera" -> uwaga.ifEmpty { "Pobieranie: ${procent}%, ${rozmiarTekst(jest)} z ${rozmiarTekst(rozmiar)}" }
            "pauza" -> "Wstrzymane: ${procent}%"
            else -> dane.tekst("error").ifEmpty { "Nie udało się pobrać." }
        }
    val procent get() = if (rozmiar > 0) (jest * 100 / rozmiar).toInt().coerceIn(0, 100) else 0
}

fun rozmiarTekst(b: Long) = if (b >= 1L shl 30) "%.1f GB".format(b / 1073741824.0).replace('.', ',') else "${b / 1048576} MB"

object Pobrane {
    private lateinit var plik: File
    private val wpisy = ArrayList<Pobrany>()
    val sluchacze = LinkedHashSet<() -> Unit>()

    fun otworz(c: Context) {
        plik = File(c.filesDir, "pobrane.json")
        synchronized(this) {
            wpisy.clear()
            runCatching { JSONArray(plik.readText()).obiekty() }.getOrDefault(emptyList()).forEach { o ->
                wpisy.add(Pobrany(o).apply {
                    if (stan == "pobiera" || stan == "przygotowanie") stan = "czeka"
                    jest = if (gotowy) rozmiar else czesc.length()
                })
            }
        }
    }

    @Synchronized
    fun lista(): List<Pobrany> = wpisy.toList()
    fun daj(id: String) = lista().firstOrNull { it.id == id }
    fun doOgladania(id: String) = daj(id)?.takeIf { it.gotowy && it.plik.exists() }

    fun zmiana(zapisz: Boolean = true) {
        if (zapisz) synchronized(this) {
            runCatching { zapiszBezpiecznie(plik, JSONArray(wpisy.map { it.dane }).toString()) }
        }
        EKRAN.post { sluchacze.toList().forEach { it() } }
    }

    fun dyski(c: Context): List<Dysk> {
        val sm = c.getSystemService(Context.STORAGE_SERVICE) as StorageManager
        return c.getExternalFilesDirs("filmy").filterNotNull().filter { runCatching { Environment.getExternalStorageState(it) }.getOrNull() == Environment.MEDIA_MOUNTED }
            .mapIndexed { i, f ->
                val nazwa = if (i > 0 && Build.VERSION.SDK_INT >= 24) runCatching { sm.getStorageVolume(f)?.getDescription(c) }.getOrNull() else null
                Dysk(if (i == 0) "Pamięć dekodera" else nazwa ?: "Karta lub dysk USB", f)
            }
    }

    /** Dopisuje do kolejki i zaczyna pobieranie. */
    fun dodaj(c: Context, film: JSONObject, q: Int, dysk: Dysk) {
        val o = JSONObject(film.toString())
        val id = o.getString("id")
        daj(id)?.let { usun(it) }
        o.put("q", q).put("naKomputerze", slad(o)).put("state", "czeka").put("bytes", if (q < 0) o.optLong("size") else 0L).put("added", System.currentTimeMillis())
            .put("file", File(dysk.folder, id + if (q < 0) o.optString("ext", ".mkv") else ".mp4").path)
        synchronized(this) { wpisy.add(Pobrany(o)) }
        zmiana()
        Pobieranie.uruchom(c)
    }

    // ---------- napisy dodane na komputerze już po pobraniu filmu ----------
    @Volatile var ogladany = ""             // tego pliku nie zmieniamy, bo odtwarzacz ma już wczytane jego napisy
    private var napisyO = 0L

    /** Po czym poznać, że na komputerze zmieniły się napisy: rozmiar filmu i lista ścieżek. */
    private fun slad(film: JSONObject) = "${film.optLong("size")} ${film.optJSONArray("subs")}"

    /** Porównuje pobrane filmy z komputerem i dokłada napisy, których nie miały. Najwyżej co pół godziny, chyba że [teraz]. */
    fun odswiezNapisy(teraz: Boolean = false) {
        if (!teraz && napisyO > 0 && System.currentTimeMillis() - napisyO in 0 until 30 * 60_000L) return
        napisyO = System.currentTimeMillis()
        wTle({ lista().filter { it.gotowy && it.plik.exists() }.forEach { p -> runCatching { nowszeNapisy(p) } } })
    }

    private fun nowszeNapisy(p: Pobrany) {
        val film = Siec.pytaj("/api/film", "id" to p.id)
        val teraz = slad(film)
        if (p.dane.tekst("naKomputerze") == teraz) return
        val jezyki = setOf(film.tekst("lang").ifEmpty { "pl" }, "en")
        val wPliku = p.dane.lista("subs").filterNot { it.tekst("i").startsWith("x") }
        // w oryginale o tym samym rozmiarze ścieżki z wnętrza filmu są te same, nowe mogą być tylko osobne pliki
        val tenSam = p.q < 0 && film.optLong("size") == p.dane.optLong("size")
        val nowe = film.lista("subs").filter { s -> s.optBoolean("ok") && (s.tekst("i").startsWith("x") || !tenSam && s.tekst("lang") in jezyki) }
        val znacznik = System.currentTimeMillis()
        val opoznienia = JSONObject((p.dane.optJSONObject("delays") ?: JSONObject()).toString())
        val obok = JSONArray()
        val sciezki = JSONArray()
        for (s in nowe) {
            val i = s.tekst("i")
            val moje = if (i.startsWith("x")) i else "x${i}e"           // „x” oznacza plik obok filmu
            val f = File("${p.plik.path}.$moje.$znacznik.srt")
            f.writeText(Siec.tekst(Siec.url("/napisy", "id" to p.id, "s" to i), null, 180000))
            obok.put(JSONObject().put("i", moje).put("file", f.path))
            sciezki.put(JSONObject(s.toString()).put("i", moje).put("title", "z komputera"))
            film.optJSONObject("delays")?.let { d -> if (d.has(i)) opoznienia.put(moje, d.getDouble(i)) else opoznienia.remove(moje) }
        }
        wPliku.forEach { sciezki.put(it) }
        EKRAN.post {
            if (ogladany == p.id || daj(p.id) !== p) {
                obok.obiekty().forEach { File(it.getString("file")).delete() }
                napisyO = 0
                return@post
            }
            val stare = p.dane.lista("obok")
            p.dane.put("obok", obok).put("subs", sciezki).put("delays", opoznienia).put("naKomputerze", teraz)
            zmiana()
            stare.forEach { File(it.getString("file")).delete() }
        }
    }

    fun usun(p: Pobrany) {
        synchronized(this) { wpisy.remove(p) }
        p.stan = "usuniete"
        zmiana()
        wTle({
            p.plik.delete()
            p.czesc.delete()
            p.dane.lista("obok").forEach { File(it.getString("file")).delete() }
            val r = p.dane.tekst("ready")
            if (r.isNotEmpty()) Siec.wyslij("/api/przygotowany/usun", JSONObject().put("id", r))
        })
    }

    fun nastepny() = lista().firstOrNull { it.stan == "czeka" }
    fun wToku() = lista().any { it.stan == "czeka" || it.stan == "pobiera" || it.stan == "przygotowanie" }
}

/** Pobiera po kolei, także gdy aplikacja jest w tle. Po zerwaniu połączenia zaczyna od miejsca, w którym skończył. */
class Pobieranie : Service() {
    companion object {
        fun uruchom(c: Context) {
            if (!Pobrane.wToku()) return
            val i = Intent(c, Pobieranie::class.java)
            runCatching { if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i) else c.startService(i) }
        }
    }

    private class Stop : Exception()
    private class Blad(tresc: String) : Exception(tresc)

    private var watek: Thread? = null

    override fun onBind(i: Intent?) = null

    override fun onStartCommand(i: Intent?, flagi: Int, nr: Int): Int {
        try {
            startForeground(1, powiadomienie("Pobieranie na dekoder"))
        } catch (e: Exception) {        // system nie pozwala zacząć w tle; ruszy po otwarciu aplikacji
            stopSelf()
            return START_NOT_STICKY
        }
        if (watek?.isAlive != true) watek = Thread { praca() }.apply { start() }
        return START_STICKY
    }

    override fun onDestroy() {
        watek?.interrupt()
        super.onDestroy()
    }

    private fun powiadomienie(tekst: String): Notification {
        val m = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val b = if (Build.VERSION.SDK_INT >= 26) {
            m.createNotificationChannel(NotificationChannel("pobieranie", "Pobieranie", NotificationManager.IMPORTANCE_LOW))
            Notification.Builder(this, "pobieranie")
        } else @Suppress("DEPRECATION") Notification.Builder(this)
        val otworz = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        return b.setSmallIcon(R.drawable.ic_pobierz).setContentTitle("Komado").setContentText(tekst).setContentIntent(otworz).setOngoing(true).build()
    }

    private fun praca() {
        val budzik = (getSystemService(Context.POWER_SERVICE) as PowerManager).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "komado:pobieranie")
        @Suppress("DEPRECATION")
        val wifi = (applicationContext.getSystemService(Context.WIFI_SERVICE) as? WifiManager)?.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "komado")
        budzik.acquire(12 * 3600_000L)
        runCatching { wifi?.acquire() }
        try {
            while (true) {
                val p = Pobrane.nastepny() ?: break
                p.uwaga = ""
                try {
                    jeden(p)
                } catch (e: Stop) {         // usunięte albo wstrzymane
                } catch (e: InterruptedException) {
                    if (p.stan != "usuniete") p.stan = "czeka"
                    break
                } catch (e: Exception) {
                    if (p.stan != "usuniete") {
                        p.stan = "blad"
                        p.dane.put("error", powod(e))
                    }
                }
                Pobrane.zmiana()
            }
        } finally {
            if (budzik.isHeld) budzik.release()
            runCatching { wifi?.release() }
        }
        EKRAN.post { if (Pobrane.nastepny() == null) stopSelf() else uruchom(this) }
    }

    private fun powod(e: Exception): String {
        val kod = generateSequence<Throwable>(e) { it.cause }.filterIsInstance<ErrnoException>().firstOrNull()?.errno
        return when {
            kod == OsConstants.ENOSPC -> "Zabrakło miejsca. Usuń coś z pobranych i spróbuj ponownie."
            kod == OsConstants.EFBIG -> "Ten dysk jest sformatowany jako FAT32 i nie zmieści pliku ponad 4 GB. Sformatuj go jako exFAT albo wybierz mniejszą jakość."
            kod != null || e is java.io.FileNotFoundException -> "Nie mogę zapisać pliku. Sprawdź, czy dysk jest podłączony."
            e is Blad || e is Odmowa -> e.message!!
            else -> "Nie udało się pobrać pliku."
        }
    }

    private fun sprawdz(p: Pobrany) {
        if (p.stan == "usuniete" || p.stan == "pauza") throw Stop()
    }

    private fun jeden(p: Pobrany) {
        p.stan = "pobiera"
        Pobrane.zmiana()
        var proby = 0
        while (true) {
            sprawdz(p)
            val przed = p.jest
            try {
                if (p.q >= 0) przygotuj(p)
                pobierz(p)
                break
            } catch (e: IOException) {
                if (e is Odmowa && (e.kod == 400 || e.kod == 401 || e.kod == 404) || e is java.io.FileNotFoundException || generateSequence<Throwable>(e) { it.cause }.any { it is ErrnoException && it.errno in ZAPIS }) throw e
                proby = if (p.jest > przed) 0 else proby + 1
                sprawdz(p)
                p.uwaga = "Czekam na połączenie z komputerem (${p.procent}%)"
                Pobrane.zmiana(false)
                Thread.sleep(if (proby < 5) 3000L else 30000L)
                p.uwaga = ""
            }
        }
        dodatki(p)
        sprawdz(p)
        if (!p.czesc.renameTo(p.plik)) throw Blad("Nie mogę zapisać pliku. Sprawdź, czy dysk jest podłączony.")
        val r = p.dane.tekst("ready")
        if (r.isNotEmpty()) {
            p.dane.remove("ready")
            runCatching { Siec.wyslij("/api/przygotowany/usun", JSONObject().put("id", r)) }
        }
        p.stan = "gotowe"
    }

    private val ZAPIS = setOf(OsConstants.ENOSPC, OsConstants.EFBIG, OsConstants.EIO, OsConstants.EROFS, OsConstants.ENOENT, OsConstants.EACCES)

    /** Komputer robi osobny plik MP4: mniejszy albo z dźwiękiem, który dekoder zna. */
    private fun przygotuj(p: Pobrany) {
        p.stan = "przygotowanie"
        if (p.dane.tekst("ready").isEmpty()) {
            val opcje = Siec.pytaj("/api/rozmiary", "id" to p.id)
            p.dane.put("ready", Siec.wyslij("/api/przygotuj", JSONObject().put("id", p.id).put("q", p.q)).getString("ready"))
            // w gotowym pliku jest jedna ścieżka dźwięku i najwyżej jedne napisy
            val a = Mozliwosci.glownyDzwiek(opcje)
            val s = opcje.lista("subs").firstOrNull { it.optString("i") == opcje.tekst("sub") && it.optBoolean("ok") }
            p.dane.put("audio", JSONArray(listOfNotNull(a))).put("subs", JSONArray(listOfNotNull(s?.put("i", "0")))).put("delays", JSONObject())
            Pobrane.zmiana()
        }
        while (true) {
            sprawdz(p)
            val s = Siec.pytaj("/api/przygotowany", "id" to p.dane.tekst("ready"))
            when (s.optString("state")) {
                "gotowe" -> {
                    p.dane.put("bytes", s.getLong("size"))
                    p.uwaga = ""
                    p.stan = "pobiera"
                    return
                }
                "blad" -> {
                    p.dane.remove("ready")
                    throw Blad(s.tekst("error").ifEmpty { "Komputer nie przygotował pliku." })
                }
                else -> p.uwaga = if (s.has("pct")) "Komputer przygotowuje plik: ${s.optDouble("pct").toInt()}%" else "Czeka na komputerze na swoją kolej"
            }
            Pobrane.zmiana(false)
            Thread.sleep(2000)
        }
    }

    private fun pobierz(p: Pobrany) {
        val adres = if (p.q >= 0) Siec.url("/przygotowany", "id" to p.dane.tekst("ready")) else Siec.url("/plik", "id" to p.id)
        p.czesc.parentFile?.mkdirs()
        p.jest = p.czesc.length()
        if (p.rozmiar in 1..p.jest) return
        val dysk = Dysk("", p.czesc.parentFile!!)
        if (dysk.wolne < p.rozmiar - p.jest + (200L shl 20)) throw Blad("Za mało miejsca: plik ma ${rozmiarTekst(p.rozmiar)}, a wolne jest ${rozmiarTekst(dysk.wolne)}.")
        val c = try {
            Siec.pytaj("/api/hej", limit = 5000)            // po zmianie adresu komputera odnajduje go na nowo
            Siec.polaczenie(adres, 60000)
        } catch (e: Odmowa) {
            throw e
        }
        try {
            val znak = p.dane.tekst("etag")
            if (p.jest > 0 && znak.isNotEmpty()) {
                c.setRequestProperty("Range", "bytes=${p.jest}-")
                c.setRequestProperty("If-Range", znak)
            }
            val kod = c.responseCode
            if (kod == 416) {
                p.czesc.delete()
                throw IOException("plik się zmienił")
            }
            if (kod !in 200..299) throw Odmowa(runCatching { JSONObject(c.errorStream.use { it.readBytes().toString(Charsets.UTF_8) }).getString("error") }.getOrDefault("Komputer odpowiedział błędem $kod."), kod)
            if (kod == 200) p.jest = 0                      // inny plik niż przedtem, więc od początku
            val calosc = p.jest + (c.getHeaderField("Content-Length")?.toLongOrNull() ?: throw IOException())
            p.dane.put("bytes", calosc).put("etag", c.getHeaderField("ETag") ?: "")
            Pobrane.zmiana()
            RandomAccessFile(p.czesc, "rw").use { f ->
                f.setLength(p.jest)
                f.seek(p.jest)
                c.inputStream.use { we ->
                    val b = ByteArray(1 shl 18)
                    var kiedy = 0L
                    while (true) {
                        val n = we.read(b)
                        if (n < 0) break
                        f.write(b, 0, n)
                        p.jest += n
                        val t = System.currentTimeMillis()
                        if (t - kiedy > 1000) {
                            kiedy = t
                            sprawdz(p)
                            Pobrane.zmiana(false)
                            (getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager).notify(1, powiadomienie("${p.dane.tekst("name")}: ${p.procent}%"))
                        }
                    }
                }
            }
            if (p.jest < calosc) throw IOException("przerwane")
        } finally {
            c.disconnect()
        }
    }

    /** Osobne pliki z napisami, opening i ending, plakaty. Bez nich film i tak da się obejrzeć. */
    private fun dodatki(p: Pobrany) {
        if (p.q < 0) {
            val obok = p.dane.lista("subs").filter { it.optString("i").startsWith("x") }.mapNotNull { s ->
                runCatching {
                    val f = File(p.plik.path + "." + s.getString("i") + ".srt")
                    f.writeText(Siec.tekst(Siec.url("/napisy", "id" to p.id, "s" to s.getString("i")), null, 60000))
                    JSONObject().put("i", s.getString("i")).put("file", f.path)
                }.getOrNull()
            }
            p.dane.put("obok", JSONArray(obok))
        }
        for (proba in 0..20) {
            val s = runCatching { Siec.pytaj("/api/segmenty", "id" to p.id) }.getOrNull() ?: break
            p.dane.put("seg", s)
            if (!s.optBoolean("busy")) break
            sprawdz(p)
            p.uwaga = "Sprawdzam opening i ending"
            Pobrane.zmiana(false)
            Thread.sleep(3000)
        }
        p.uwaga = ""
        if (p.dane.optString("kind") == "series") runCatching {
            Siec.pytajOListe("/api/miniatury", "key" to p.dane.tekst("key")).obiekty()
                .firstOrNull { it.optInt("season") == p.dane.optInt("season") && it.optInt("episode") == p.dane.optInt("episode") }
                ?.let { p.dane.put("miniatura", it) }
        }
        for (u in listOf(p.dane.tekst("poster"), p.dane.tekst("background"), p.dane.optJSONObject("miniatura")?.tekst("thumb") ?: "")) u.takeIf { it.startsWith("http") }?.let { runCatching { Obrazy.pobierz(it) } }
    }
}
