package pl.komado.tv

import android.view.Gravity
import android.view.View
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONObject

/** Film albo serial: odtwarzanie, sezony, odcinki i pobieranie na dekoder. */
class Tytul(a: MainActivity, private val klucz: String) : Ekran(a) {
    private val tytul = a.napis(rozmiar = 30f, gruby = true, linie = 2)
    private val meta = a.napis(rozmiar = 13f, kolor = SZARY)
    private val opis = a.napis(rozmiar = 13f, linie = 4).apply { setLineSpacing(0f, 1.2f) }
    private val przyciski = a.wiersz()
    private val sezony = a.wiersz()
    private val kafle = Kafle(200, 113)
    private val pas = a.pasKafli(kafle, 16)
    private val podpowiedz = a.napis("Przytrzymaj OK na odcinku, żeby go pobrać albo usunąć z dekodera", 12f, SZARY)
    override val widok = a.kolumna(
        a.kolumna(tytul, meta.wymiar(PELNO, ROWNO, gora = 6), opis.wymiar(PELNO, ROWNO, gora = 8)).apply { gravity = Gravity.BOTTOM; setPadding(dp(MARGINES), 0, 0, 0) }.wymiar(600, 222),
        przyciski.apply { setPadding(dp(MARGINES), 0, dp(MARGINES), 0) }.wymiar(PELNO, ROWNO, gora = 16),
        HorizontalScrollView(a).apply { isHorizontalScrollBarEnabled = false; isFocusable = false; addView(sezony.apply { setPadding(dp(MARGINES), 0, dp(MARGINES), 0) }) }.wymiar(PELNO, ROWNO, gora = 10),
        pas.wymiar(PELNO, 113 + 18 + 44, gora = 4),
        podpowiedz.wymiar(PELNO, ROWNO, lewo = MARGINES)
    )
    private var dane: JSONObject? = null            // z komputera
    private var polaczony = false
    private var pliki: List<JSONObject> = emptyList()
    private val miniatury = HashMap<Pair<Int, Int>, JSONObject>()
    private var pytanoOMiniatury = false
    private var sezon: Int? = null
    private var pierwszyRaz = true
    private var dziala = false
    private val naZmiane: () -> Unit = { rysuj() }

    override fun pokaz() {
        if (dziala) return
        dziala = true
        Pobrane.sluchacze.add(naZmiane)
        rysuj()
        wTle({
            Miejsca.wyslij()
            Siec.pytaj("/api/pozycja", "key" to klucz)
        }, { e ->
            polaczony = false
            if (dziala) {
                rysuj()
                if (e is Odmowa && Pobrane.lista().none { it.dane.tekst("key") == klucz }) opis.text = e.message
            }
        }) { o ->
            polaczony = true
            dane = o
            if (dziala) rysuj()
            if (o.optString("kind") == "series" && !pytanoOMiniatury) {
                pytanoOMiniatury = true
                wTle({ Siec.pytajOListe("/api/miniatury", "key" to klucz).obiekty() }) { l ->
                    l.forEach { miniatury[it.optInt("season") to it.optInt("episode")] = it }
                    if (dziala) rysuj()
                }
            }
        }
    }

    override fun ukryj() {
        dziala = false
        Pobrane.sluchacze.remove(naZmiane)
    }

    private fun miejsce(f: JSONObject) = Miejsca.nowsze(f.getString("id"), f.optJSONObject("watch"))
    private fun wznow(f: JSONObject) = miejsce(f).optDouble("pos", 0.0).let { if (it > 5) "Wznów od ${zegar(it)}" else "Oglądaj" }
    private fun jest(f: JSONObject) = Pobrane.doOgladania(f.getString("id")) != null || polaczony && f.optBoolean("there", true)

    private fun rysuj() {
        val moje = Pobrane.lista().filter { it.dane.tekst("key") == klucz }
        val o = dane ?: moje.firstOrNull()?.dane
        if (o == null) {
            tytul.text = ""
            meta.text = "Wczytuję…"
            return
        }
        val serial = o.optString("kind") == "series"
        // bez komputera zostaje to, co jest na dekoderze
        val znane = dane?.lista("files").orEmpty()
        pliki = (if (polaczony) znane else emptyList()) + moje.filter { p -> p.gotowy && (!polaczony || znane.none { it.getString("id") == p.id }) }.map { it.dane }
            .sortedWith(compareBy({ it.optInt("season") }, { it.optInt("episode") }))
        if (!polaczony && pliki.isEmpty()) pliki = znane
        tytul.text = o.tekst("name")
        a.ustawTlo(o.tekst("background"))
        podpowiedz.visibility = if (serial && pliki.isNotEmpty()) View.VISIBLE else View.GONE
        if (serial) serial(o) else film(o)
        if (pierwszyRaz && przyciski.childCount > 0) {
            pierwszyRaz = false
            przyciski.getChildAt(0).requestFocus()
        }
    }

    /** Podmienia przyciski bez gubienia podświetlenia. */
    private fun ustaw(rzad: LinearLayout, l: List<TextView>) {
        val nr = (0 until rzad.childCount).firstOrNull { rzad.getChildAt(it).isFocused }
        val takie = rzad.childCount == l.size && l.indices.all { (rzad.getChildAt(it) as TextView).text.toString() == l[it].text.toString() }
        if (takie && nr != null) return
        rzad.removeAllViews()
        l.forEach { rzad.addView(it.wymiar(ROWNO, if (rzad === sezony) 32 else 40, prawo = 10)) }
        if (nr != null) rzad.getChildAt(nr.coerceAtMost(l.size - 1))?.requestFocus()
    }

    private fun film(o: JSONObject) {
        meta.text = opisKrotki(o)
        opis.text = o.tekst("description")
        val kilka = pliki.size > 1
        ustaw(przyciski, pliki.flatMap { f ->
            val id = f.getString("id")
            val jakosc = if (kilka) ", ${f.tekst("quality").ifEmpty { "nieznana jakość" }}" else ""
            listOf(a.przycisk(wznow(f) + jakosc + if (jest(f)) "" else " (niedostępny)", R.drawable.ic_graj, !kilka || f === pliki[0]) { if (jest(f)) a.ogladaj(id) else brak() }, przyciskPobierania(f))
        })
        sezony.removeAllViews()
        kafle.rzeczy = emptyList()
        pas.visibility = View.GONE
    }

    private fun brak() = a.komunikat("Tego filmu nie da się teraz włączyć", if (polaczony) "Dysk z tym filmem jest odłączony od komputera." else Siec.BRAK)

    private fun przyciskPobierania(f: JSONObject): TextView {
        val p = Pobrane.daj(f.getString("id"))
        return a.przycisk(when {
            p == null -> "Pobierz na dekoder"
            p.gotowy -> "Na dekoderze"
            p.stan == "blad" -> "Pobieranie nieudane"
            p.stan == "pobiera" && p.rozmiar > 0 -> "Pobieranie ${p.procent}%"
            else -> "W kolejce"
        }, if (p?.gotowy == true) R.drawable.ic_gotowe else R.drawable.ic_pobierz) { menuPliku(f) }
    }

    private fun nazwaPliku(f: JSONObject) = if (f.isNull("episode")) (dane ?: f).tekst("name") else podpisOdcinka(f)

    private fun menuPliku(f: JSONObject) {
        val p = Pobrane.daj(f.getString("id"))
        if (p != null) a.menuPobranego(p) else a.wyborPobierania(listOf(f), nazwaPliku(f), polaczony)
    }

    private fun serial(o: JSONObject) {
        val numery = pliki.map { it.optInt("season") }.distinct()
        val nastepny = nastepny()
        if (sezon == null || sezon !in numery) sezon = nastepny?.optInt("season") ?: numery.firstOrNull()
        val s = sezon
        val tuteraz = pliki.filter { it.optInt("season") == s }
        val doPobrania = tuteraz.filter { Pobrane.daj(it.getString("id")) == null && it.optBoolean("there", true) }.distinctBy { it.optInt("episode") }
        ustaw(przyciski, listOfNotNull(
            nastepny?.let { f -> a.przycisk("${wznow(f)}: " + (if (f.optInt("season") > 0) "sezon ${f.optInt("season")}, " else "") + "odcinek ${f.optInt("episode")}", R.drawable.ic_graj, true) { if (jest(f)) a.ogladaj(f.getString("id")) else brak() } },
            if (polaczony && doPobrania.isNotEmpty()) a.przycisk(if (doPobrania.size == tuteraz.size) "Pobierz sezon" else "Pobierz resztę sezonu", R.drawable.ic_pobierz) {
                a.wyborPobierania(doPobrania, "${o.tekst("name")}, " + if (s == 0) "odcinki specjalne" else "sezon $s", polaczony)
            } else null))
        ustaw(sezony, if (numery.size < 2) emptyList() else numery.map { n ->
            a.przycisk(if (n == 0) "Specjalne" else "Sezon $n", if (n == s) R.drawable.ic_gotowe else 0) { sezon = n; sezony.clearFocus(); rysujSezon(n) }
        })
        pas.visibility = View.VISIBLE
        val pierwsze = kafle.itemCount == 0
        kafle.rzeczy = tuteraz.map { f ->
            val nr = f.optInt("episode")
            val m = miniatury[f.optInt("season") to nr] ?: f.optJSONObject("miniatura") ?: Pobrane.daj(f.getString("id"))?.dane?.optJSONObject("miniatura")
            val w = miejsce(f)
            val p = Pobrane.daj(f.getString("id"))
            val dur = w.optDouble("dur", 0.0)
            val pod = listOfNotNull(f.optInt("minutes").takeIf { it > 0 }?.let { "$it min" }, if (w.optBoolean("done")) "obejrzany" else null,
                p?.let { if (it.gotowy) "na dekoderze" else if (it.stan == "pobiera") "pobieranie ${it.procent}%" else if (it.stan == "blad") "pobieranie nieudane" else "w kolejce" }).joinToString("  ·  ")
            val nazwa = "$nr. " + f.tekst("title").ifEmpty { m?.tekst("name") ?: "Odcinek $nr" }
            Rzecz(f.getString("id"), nazwa, pod, m?.tekst("thumb") ?: "", if (dur > 0) (w.optDouble("pos", 0.0) / dur).toFloat() else 0f,
                if (p?.gotowy == true) R.drawable.ic_pobierz else if (w.optBoolean("done")) R.drawable.ic_gotowe else 0, jest(f), "$nr", { menuPliku(f) },
                { opis.text = m?.tekst("overview")?.ifEmpty { null } ?: o.tekst("description"); meta.text = nazwa }) { if (jest(f)) a.ogladaj(f.getString("id")) else brak() }
        }
        if (pierwsze && nastepny != null) pas.selectedPosition = tuteraz.indexOfFirst { it === nastepny }.coerceAtLeast(0)
        if (!pas.hasFocus()) {
            meta.text = opisKrotki(o)
            opis.text = o.tekst("description")
        }
    }

    private fun rysujSezon(n: Int) {
        val nr = pliki.map { it.optInt("season") }.distinct().indexOf(n)
        serial(dane ?: pliki[0])
        pas.selectedPosition = 0
        sezony.getChildAt(nr)?.requestFocus()
    }

    /** Przerwany odcinek, a jeśli takiego nie ma, pierwszy po ostatnio obejrzanym. */
    private fun nastepny(): JSONObject? {
        val l = pliki.filter { it.optInt("season") > 0 }.ifEmpty { pliki }.distinctBy { it.optInt("season") to it.optInt("episode") }
        val ostatni = l.filter { miejsce(it).optLong("at") > 0 }.maxByOrNull { miejsce(it).optLong("at") } ?: return l.firstOrNull()
        return if (miejsce(ostatni).optDouble("pos", 0.0) > 5 || !miejsce(ostatni).optBoolean("done")) ostatni else l.getOrNull(l.indexOf(ostatni) + 1) ?: l.firstOrNull()
    }
}

/** Co i gdzie pobrać. Dla sezonu wybór dotyczy wszystkich odcinków. */
fun MainActivity.wyborPobierania(pliki: List<JSONObject>, nazwa: String, polaczony: Boolean) {
    if (!polaczony) {
        komunikat("Nie da się teraz pobrać", Siec.BRAK)
        return
    }
    val czekaj = menu(nazwa, listOf(Pozycja("Anuluj") {}), "Sprawdzam plik…")
    fun blad(e: Exception) {
        if (!czekaj.isShowing) return
        czekaj.dismiss()
        komunikat("Nie da się teraz pobrać", e.message ?: Siec.BRAK)
    }
    wTle({ Siec.pytaj("/api/film", "id" to pliki[0].getString("id")) to Siec.pytaj("/api/rozmiary", "id" to pliki[0].getString("id")).getJSONObject("sizes") }, ::blad) { (film, rozmiary) ->
        if (!czekaj.isShowing) return@wTle
        czekaj.dismiss()
        val ile = pliki.size
        val calosc = pliki.sumOf { it.optLong("size") }.let { if (it > 0) it else film.optLong("size") }
        val znaDzwiek = Mozliwosci.dzwiek(this, film)
        val znaObraz = Mozliwosci.obraz(film)
        val wersje = ArrayList<Triple<String, Int, Long>>()
        if (znaDzwiek && znaObraz) wersje.add(Triple("Oryginał", -1, calosc))
        else if (znaObraz && rozmiary.has("0")) wersje.add(Triple("Oryginalny obraz, dźwięk AAC", 0, calosc))
        for (q in listOf(1080, 720, 480)) {
            val r = rozmiary.optLong("$q")
            // przeliczony plik większy od oryginału nie ma sensu, chyba że oryginału dekoder nie odtworzy
            if (r > 0 && (wersje.isEmpty() || r * ile < calosc)) wersje.add(Triple("${q}p", q, r * ile))
        }
        val dyski = Pobrane.dyski(this)
        if (dyski.isEmpty()) return@wTle komunikat("Nie da się teraz pobrać", "Dekoder nie udostępnia miejsca na pliki.").let { }
        fun naDysk(d: Dysk) = menu(nazwa, wersje.map { (n, q, r) ->
            Pozycja("$n, ${if (q > 0) "ok. " else ""}${rozmiarTekst(r)}" + if (r > d.wolne) "  (za mało miejsca)" else "") {
                if (r > d.wolne) komunikat("Za mało miejsca", "Potrzeba ${rozmiarTekst(r)}, a na „${d.nazwa}” wolne jest ${rozmiarTekst(d.wolne)}. Wybierz mniejszą jakość, usuń coś z pobranych albo włóż do dekodera kartę microSD lub dysk USB, jeśli ma takie gniazdo.")
                else dodajDoPobrania(pliki, film, q, d)
            }
        }, "${d.opis}. Filmy z Komado zajmują ${rozmiarTekst(d.komado)}" + (d.dojdzie.let { if (it > 0) ", a w kolejce czeka jeszcze ${rozmiarTekst(it)}." else "." }) + (if (ile > 1) " Odcinków: $ile." else "") + if (wersje.any { it.second > 0 }) " Wersje 1080p i mniejsze najpierw przygotuje komputer." else "")
        if (dyski.size == 1) naDysk(dyski[0]) else menu("Gdzie zapisać?", dyski.map { d -> Pozycja(d.opis) { naDysk(d) } })
    }
}

private fun MainActivity.dodajDoPobrania(pliki: List<JSONObject>, pierwszy: JSONObject, q: Int, d: Dysk) {
    val opisy = wTleOpis
    wTle({
        pliki.map { f ->
            val o = if (f.getString("id") == pierwszy.getString("id")) pierwszy else Siec.pytaj("/api/film", "id" to f.getString("id"))
            val p = opisy.getOrPut(o.tekst("key")) { Siec.pytaj("/api/pozycja", "key" to o.tekst("key")) }
            for (k in listOf("description", "year", "rating", "genres")) o.put(k, p.opt(k))
            o.put("minutes", f.optInt("minutes"))
        }
    }, { komunikat("Nie udało się zacząć pobierania", it.message ?: Siec.BRAK) }) { l -> l.forEach { Pobrane.dodaj(this, it, q, d) } }
}

private val wTleOpis = java.util.concurrent.ConcurrentHashMap<String, JSONObject>()

fun MainActivity.menuPobranego(p: Pobrany) {
    val l = ArrayList<Pozycja>()
    if (p.gotowy && p.plik.exists()) l.add(Pozycja("Oglądaj") { ogladaj(p.id) })
    if (p.stan == "pobiera" || p.stan == "czeka" || p.stan == "przygotowanie") l.add(Pozycja("Wstrzymaj") { p.stan = "pauza"; Pobrane.zmiana() })
    if (p.stan == "pauza" || p.stan == "blad") l.add(Pozycja(if (p.stan == "blad") "Spróbuj ponownie" else "Wznów pobieranie") { p.dane.remove("error"); p.stan = "czeka"; Pobrane.zmiana(); Pobieranie.uruchom(this) })
    l.add(Pozycja(if (p.gotowy) "Usuń z dekodera" else "Anuluj pobieranie") {
        if (!p.gotowy) Pobrane.usun(p) else menu("Usunąć z dekodera?", listOf(Pozycja("Zostaw") {}, Pozycja("Usuń") { Pobrane.usun(p) }), "Plik na komputerze zostaje bez zmian.")
    })
    menu(p.dane.tekst("name") + if (p.dane.isNull("episode")) "" else ", " + podpisOdcinka(p.dane), l, p.opis)
}
