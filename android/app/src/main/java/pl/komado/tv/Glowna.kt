package pl.komado.tv

import android.content.Context
import android.content.Intent
import android.text.format.DateFormat
import android.view.Gravity
import android.view.KeyEvent
import android.view.View
import android.view.ViewGroup
import android.widget.LinearLayout
import androidx.leanback.widget.BaseGridView
import androidx.leanback.widget.HorizontalGridView
import androidx.leanback.widget.VerticalGridView
import androidx.recyclerview.widget.RecyclerView
import org.json.JSONObject
import java.io.File
import java.util.Date

/** Kafel na półce: co pokazać i co zrobić po wybraniu. */
class Rzecz(val klucz: String, val nazwa: String, val pod: String, val url: String, val czesc: Float = 0f, val ikona: Int = 0, val dostepny: Boolean = true,
            val zamiast: String = nazwa, val dluzej: (() -> Unit)? = null, val wybor: () -> Unit = {}, val klik: () -> Unit)

class Polka(val nazwa: String, val rzeczy: List<Rzecz>)

private class Trzymak(val kafel: Kafel) : RecyclerView.ViewHolder(kafel)

class Kafle(private val szer: Int, private val wys: Int) : RecyclerView.Adapter<RecyclerView.ViewHolder>() {
    var rzeczy: List<Rzecz> = emptyList()
        set(v) {
            val stare = field
            field = v
            // te same kafle odświeżamy na miejscu, żeby podświetlenie nie skakało
            if (stare.map { it.klucz } == v.map { it.klucz }) notifyItemRangeChanged(0, v.size, "tresc") else notifyDataSetChanged()
        }

    init { setHasStableIds(true) }

    override fun getItemId(i: Int) = rzeczy[i].klucz.hashCode().toLong()
    override fun getItemCount() = rzeczy.size
    override fun onCreateViewHolder(p: ViewGroup, t: Int): RecyclerView.ViewHolder = Trzymak(Kafel(p.context, szer, wys))
    override fun onBindViewHolder(h: RecyclerView.ViewHolder, i: Int) {
        val r = rzeczy[i]
        (h as Trzymak).kafel.apply {
            ustaw(r.nazwa, r.pod, r.url, r.zamiast, r.czesc, r.ikona, r.dostepny)
            setOnClickListener { r.klik() }
            setOnLongClickListener { (r.dluzej ?: r.klik)(); true }
            przyWyborze = r.wybor
            if (isFocused) r.wybor()
        }
    }
}

fun Context.pasKafli(k: Kafle, odstep: Int = 14) = HorizontalGridView(this).apply {
    adapter = k
    setItemSpacing(dp(odstep))
    setPadding(dp(MARGINES), dp(10), dp(MARGINES), dp(8))
    clipToPadding = false
    clipChildren = false
    itemAnimator = null
    setRowHeight(ROWNO)
}

private class RzadPolki(c: Context) : LinearLayout(c) {
    val tytul = c.napis(rozmiar = 16f, gruby = true).apply { setPadding(dp(MARGINES), 0, 0, 0) }
    val kafle = Kafle(112, 168)
    val pas = c.pasKafli(kafle)

    init {
        orientation = VERTICAL
        clipChildren = false
        clipToPadding = false
        layoutParams = ViewGroup.LayoutParams(PELNO, ROWNO)
        addView(tytul)
        addView(pas, LayoutParams(PELNO, dp(168 + 18 + 42)))
    }
}

private class Polki : RecyclerView.Adapter<RecyclerView.ViewHolder>() {
    var polki: List<Polka> = emptyList()
        set(v) {
            val te = field.map { it.nazwa } == v.map { it.nazwa }
            field = v
            if (te) notifyItemRangeChanged(0, v.size, "tresc") else notifyDataSetChanged()
        }

    init { setHasStableIds(true) }

    override fun getItemId(i: Int) = polki[i].nazwa.hashCode().toLong()
    override fun getItemCount() = polki.size
    override fun onCreateViewHolder(p: ViewGroup, t: Int): RecyclerView.ViewHolder = object : RecyclerView.ViewHolder(RzadPolki(p.context)) {}
    override fun onBindViewHolder(h: RecyclerView.ViewHolder, i: Int) = (h.itemView as RzadPolki).run {
        tytul.text = polki[i].nazwa
        kafle.rzeczy = polki[i].rzeczy
    }
}

fun MainActivity.ogladaj(id: String) = startActivity(Intent(this, OdtwarzaczActivity::class.java).putExtra("id", id))

/** Biblioteka: półki z plakatami, a u góry opis wybranego tytułu. */
class Glowna(a: MainActivity) : Ekran(a) {
    private val pamiec = File(a.filesDir, "biblioteka.json")
    private var dane = runCatching { JSONObject(pamiec.readText()) }.getOrNull()
    private var polaczony: Boolean? = null
    private var dziala = false
    private val zegar = a.napis(rozmiar = 17f, gruby = true)
    private val stan = a.napis(rozmiar = 13f, kolor = SZARY)
    private val tytul = a.napis(rozmiar = 28f, gruby = true, linie = 2)
    private val meta = a.napis(rozmiar = 13f, kolor = SZARY)
    private val opis = a.napis(rozmiar = 13f, linie = 3).apply { setLineSpacing(0f, 1.2f) }
    private val pobrane = a.przycisk("Pobrane", R.drawable.ic_pobierz) { a.otworz(ListaPobranych(a)) }
    private val komputer = a.przycisk("Komputer", R.drawable.ic_komputer) { oKomputerze() }
    private var nowa: Aktualizacja.Nowa? = null
    private val aktualizacja = a.przycisk("Nowa wersja", R.drawable.ic_pobierz) { nowa?.let { Aktualizacja.okno(a, it) } }.apply { visibility = View.GONE }
    private val adapter = Polki()
    private val lista = VerticalGridView(a).apply {
        adapter = this@Glowna.adapter
        clipChildren = false
        itemAnimator = null
        setItemSpacing(dp(6))
        windowAlignment = BaseGridView.WINDOW_ALIGN_NO_EDGE
        windowAlignmentOffset = 0
        windowAlignmentOffsetPercent = 0f
        itemAlignmentOffsetPercent = 0f
        setOnKeyInterceptListener { e ->
            val doGory = e.keyCode == KeyEvent.KEYCODE_DPAD_UP && selectedPosition <= 0
            if (doGory && e.action == KeyEvent.ACTION_DOWN) pobrane.requestFocus()
            doGory
        }
    }
    override val widok = a.kolumna(
        a.wiersz(a.napis("Komado", 17f, FIOLET2, true), stan.wymiar(0, ROWNO, 1f, lewo = 14), aktualizacja.wymiar(ROWNO, 34, prawo = 8), pobrane.wymiar(ROWNO, 34, prawo = 8), komputer.wymiar(ROWNO, 34, prawo = 16), zegar)
            .apply { setPadding(dp(MARGINES), dp(20), dp(MARGINES), 0) },
        a.kolumna(tytul, meta.wymiar(PELNO, ROWNO, gora = 5), opis.wymiar(PELNO, ROWNO, gora = 6)).apply { gravity = Gravity.BOTTOM; setPadding(dp(MARGINES), 0, 0, 0) }.wymiar(600, 160, dol = 12),
        lista.wymiar(PELNO, 0, 1f)
    )
    private val opisy = HashMap<String, JSONObject>()
    private var wybrany = ""
    private val naZmianePobranych: () -> Unit = { rysuj() }

    private val tik = object : Runnable {
        override fun run() {
            zegar.text = DateFormat.getTimeFormat(a).format(Date())
            sprawdzWersje()
            nowa?.let { Aktualizacja.zapytaj(a, it) }        // gdy wcześniej zasłaniało ją inne okno
            EKRAN.postDelayed(this, 5000)
        }
    }
    private val odswiez = object : Runnable {
        override fun run() = wczytaj()
    }

    override fun pokaz() {
        if (dziala) return
        dziala = true
        Pobrane.sluchacze.add(naZmianePobranych)
        tik.run()
        rysuj()
        if (Siec.polaczony) wczytaj()
    }

    private fun sprawdzWersje() = Aktualizacja.sprawdz(a) { n ->
        nowa = n
        aktualizacja.visibility = if (n != null) View.VISIBLE else View.GONE
        if (n != null && dziala) Aktualizacja.zapytaj(a, n)
    }

    override fun ukryj() {
        dziala = false
        Pobrane.sluchacze.remove(naZmianePobranych)
        EKRAN.removeCallbacks(tik)
        EKRAN.removeCallbacks(odswiez)
    }

    private fun wczytaj() {
        EKRAN.removeCallbacks(odswiez)
        wTle({
            Miejsca.wyslij()
            Siec.pytaj("/api/biblioteka", limit = 20000)
        }, { e ->
            if (e is Odmowa && e.kod == 401) {
                Siec.zapomnij()
                if (dziala) a.odNowa(Laczenie(a))
            } else {
                polaczony = false
                if (dziala) {
                    rysuj()
                    EKRAN.postDelayed(odswiez, 10000)
                }
            }
        }) { o ->
            polaczony = true
            if (o.toString() != dane.toString()) {
                dane = o
                opisy.clear()
                wTle({ zapiszBezpiecznie(pamiec, o.toString()) })
            }
            Pobieranie.uruchom(a)
            Pobrane.odswiezNapisy()
            if (dziala) {
                rysuj()
                EKRAN.postDelayed(odswiez, if (o.optBoolean("busy")) 5000 else 60000)
            }
        }
    }

    private fun rysuj() {
        val o = dane.takeIf { polaczony != false }
        val gotowe = Pobrane.lista().filter { it.gotowy }
        val polki = ArrayList<Polka>()
        fun polka(n: String, l: List<Rzecz>) { if (l.isNotEmpty()) polki.add(Polka(n, l)) }
        if (o != null) {
            polka("Oglądaj dalej", o.lista("recent").map { x ->
                val dur = x.optDouble("dur", 0.0)
                val pod = if (x.optString("kind") == "series") "S${x.optInt("season")}, odc. ${x.optInt("episode")}" else if (dur > 0) "Zostało ${((dur - x.optDouble("pos")) / 60).toInt().coerceAtLeast(1)} min" else ""
                val strona = { a.otworz(Tytul(a, x.getString("key"))) }
                // serial otwiera swoją stronę, bo tam widać, który odcinek jest następny; film gra od razu
                Rzecz(x.getString("key"), x.tekst("name"), pod, x.tekst("poster"), if (dur > 0) (x.optDouble("pos") / dur).toFloat() else 0f,
                    dluzej = strona, wybor = { wybierz(x.getString("key"), x, podpisOdcinka(x)) }) { if (x.optString("kind") == "series") strona() else a.ogladaj(x.getString("id")) }
            })
        }
        polka("Pobrane na dekoder", gotowe.groupBy { it.dane.tekst("key") }.values.map { l ->
            val x = l[0].dane
            Rzecz(x.tekst("key"), x.tekst("name"), if (x.optString("kind") == "series") odcinki(l.size) else rozmiarTekst(l.sumOf { it.rozmiar }), x.tekst("poster"), ikona = R.drawable.ic_pobierz,
                wybor = { wybierz(x.tekst("key"), x, "Na dekoderze, także bez komputera") }) { a.otworz(Tytul(a, x.tekst("key"))) }
        })
        if (o != null) {
            val wszystkie = o.lista("items")
            fun kafel(x: JSONObject) = Rzecz(x.getString("key"), x.tekst("name"), "", x.tekst("poster"), wybor = { wybierz(x.getString("key"), x, "") }) { a.otworz(Tytul(a, x.getString("key"))) }
            val porzadek = java.text.Collator.getInstance(java.util.Locale("pl"))
            fun rodzaj(k: String) = wszystkie.filter { it.optString("kind") == k }.sortedWith { p, q -> porzadek.compare(p.tekst("name"), q.tekst("name")) }.map(::kafel)
            if (wszystkie.size > 12) polka("Ostatnio dodane", wszystkie.sortedByDescending { it.optDouble("added") }.take(15).map(::kafel))
            polka("Filmy", rodzaj("movie"))
            polka("Seriale", rodzaj("series"))
        }
        val bylo = adapter.itemCount
        val mialFokus = lista.hasFocus()
        adapter.polki = polki
        if (polki.isNotEmpty() && (bylo == 0 || mialFokus) && !lista.hasFocus()) lista.post { if (widok.visibility == View.VISIBLE && widok.findFocus().let { it == null || it === pobrane && bylo == 0 }) lista.requestFocus() }
        stan.text = when {
            polaczony == false -> "Komputer jest wyłączony albo poza siecią"
            o?.optBoolean("busy") == true -> "Komputer przegląda bibliotekę…"
            else -> ""
        }
        val trwa = Pobrane.lista().firstOrNull { it.stan == "pobiera" || it.stan == "przygotowanie" }
        pobrane.text = if (trwa != null && trwa.rozmiar > 0) "Pobieranie ${trwa.procent}%" else "Pobrane"
        if (polki.isEmpty()) {
            wybrany = ""
            a.ustawTlo("")
            tytul.text = if (polaczony == false) "Brak połączenia z komputerem" else if (dane == null) "Wczytuję bibliotekę…" else "Biblioteka jest pusta"
            meta.text = ""
            opis.text = if (polaczony == false) "Włącz komputer z Komado. Filmy pobrane na dekoder pokażą się tutaj i zagrają też bez niego." else if (dane == null) "" else "Tu pojawią się filmy i seriale, które pobierzesz w Komado na komputerze."
        }
    }

    private fun odcinki(n: Int) = "$n " + if (n == 1) "odcinek" else if (n % 10 in 2..4 && n % 100 !in 12..14) "odcinki" else "odcinków"

    private fun wybierz(klucz: String, x: JSONObject, pod: String) {
        val nowy = "$klucz|$pod"
        if (wybrany == nowy) return
        wybrany = nowy
        tytul.text = x.tekst("name")
        meta.text = pod.ifEmpty { opisKrotki(x) }
        opisy[klucz]?.let { return pokazOpis(it, pod) }
        opis.text = x.tekst("description")
        if (x.tekst("background").isNotEmpty()) a.ustawTlo(x.tekst("background"))
        // przy szybkim przewijaniu nie pytamy o każdy plakat po drodze
        EKRAN.postDelayed({
            if (wybrany == nowy && polaczony == true) wTle({ Siec.pytaj("/api/pozycja", "key" to klucz) }) { o ->
                opisy[klucz] = o
                if (wybrany == nowy) pokazOpis(o, pod)
            }
        }, 220)
    }

    private fun pokazOpis(o: JSONObject, pod: String) {
        if (pod.isEmpty()) meta.text = opisKrotki(o)
        opis.text = o.tekst("description")
        a.ustawTlo(o.tekst("background"))
    }

    private fun oKomputerze() {
        a.menu("Komputer", listOf(
            Pozycja("Odśwież bibliotekę") { Pobrane.odswiezNapisy(true); wczytaj() },
            Pozycja("Połącz z innym komputerem") {
                Siec.zapomnij()
                pamiec.delete()
                a.odNowa(Laczenie(a))
            }), "${Siec.nazwa}: ${if (polaczony == true) "połączony" else "brak połączenia"}\nWersja aplikacji: ${BuildConfig.VERSION_NAME}")
    }
}

fun opisKrotki(x: JSONObject): String {
    val pliki = x.lista("files")
    return listOfNotNull(x.tekst("year").take(4), pliki.firstOrNull()?.optInt("minutes")?.takeIf { it > 0 && x.optString("kind") == "movie" }?.let { "$it min" },
        x.optJSONArray("genres")?.let { g -> (0 until minOf(3, g.length())).joinToString(", ") { g.getString(it) } },
        x.tekst("rating").takeIf { it.isNotEmpty() }?.let { "★ " + it.replace('.', ',') }).filter { it.isNotEmpty() }.joinToString("   ·   ")
}
