package pl.komado.tv

import android.content.Context
import android.view.View
import android.view.ViewGroup
import android.widget.LinearLayout
import androidx.leanback.widget.VerticalGridView
import androidx.recyclerview.widget.RecyclerView

private class WierszPobranego(c: Context) : LinearLayout(c) {
    val tytul = c.napis(rozmiar = 15f, gruby = true)
    val stan = c.napis(rozmiar = 12f, kolor = SZARY, linie = 2)
    val pasek = Pasek(c)

    init {
        orientation = VERTICAL
        isFocusable = true
        layoutParams = ViewGroup.LayoutParams(PELNO, ROWNO)
        setPadding(dp(18), dp(10), dp(18), dp(10))
        addView(tytul)
        addView(stan.wymiar(PELNO, ROWNO, gora = 2))
        addView(pasek.wymiar(PELNO, 3, gora = 6))
        setOnFocusChangeListener { _, _ -> kolory() }
        kolory()
    }

    private fun kolory() {
        background = ksztalt(if (isFocused) JASNY else 0x18FFFFFF, 10)
        tytul.setTextColor(if (isFocused) CIEMNY else JASNY)
        stan.setTextColor(if (isFocused) 0xFF55506A.toInt() else SZARY)
    }
}

/** Wszystko, co jest albo będzie na dekoderze. */
class ListaPobranych(a: MainActivity) : Ekran(a) {
    private var l: List<Pobrany> = emptyList()
    private val miejsce = a.napis(rozmiar = 13f, kolor = SZARY)
    private val pusto = a.napis("Nic tu jeszcze nie ma. Wybierz film albo odcinek i „Pobierz na dekoder”, a obejrzysz go też przy wyłączonym komputerze.", 15f, SZARY, linie = 4)
    private val adapter = object : RecyclerView.Adapter<RecyclerView.ViewHolder>() {
        override fun getItemCount() = l.size
        override fun getItemId(i: Int) = l[i].id.hashCode().toLong()
        override fun onCreateViewHolder(p: ViewGroup, t: Int): RecyclerView.ViewHolder = object : RecyclerView.ViewHolder(WierszPobranego(p.context)) {}
        override fun onBindViewHolder(h: RecyclerView.ViewHolder, i: Int) = (h.itemView as WierszPobranego).run {
            val p = l[i]
            tytul.text = p.dane.tekst("name") + if (p.dane.isNull("episode")) "" else ", " + podpisOdcinka(p.dane)
            stan.text = p.opis
            pasek.visibility = if (p.gotowy) View.GONE else View.VISIBLE
            if (!p.gotowy) pasek.czesc = p.procent / 100f
            setOnClickListener { a.menuPobranego(p) }
        }
    }.apply { setHasStableIds(true) }
    private val lista = VerticalGridView(a).apply {
        adapter = this@ListaPobranych.adapter
        itemAnimator = null
        setItemSpacing(dp(8))
        clipToPadding = false
        setPadding(dp(MARGINES), dp(6), dp(MARGINES), dp(30))
    }
    override val widok = a.kolumna(
        a.kolumna(a.napis("Pobrane na dekoder", 28f, gruby = true), miejsce.wymiar(PELNO, ROWNO, gora = 4)).apply { setPadding(dp(MARGINES), dp(26), dp(MARGINES), dp(10)) },
        pusto.apply { setPadding(dp(MARGINES), dp(20), dp(MARGINES), 0) },
        lista.wymiar(PELNO, 0, 1f)
    )
    private val naZmiane: () -> Unit = { rysuj() }

    override fun pokaz() {
        a.ustawTlo("")
        Pobrane.sluchacze.add(naZmiane)
        rysuj()
        lista.requestFocus()
    }

    override fun ukryj() { Pobrane.sluchacze.remove(naZmiane) }

    private fun rysuj() {
        val kolejnosc = listOf("pobiera", "przygotowanie", "czeka", "pauza", "blad", "gotowe")
        val nowa = Pobrane.lista().sortedWith(compareBy({ kolejnosc.indexOf(it.stan) }, { it.dane.tekst("name") }, { it.dane.optInt("season") }, { it.dane.optInt("episode") }))
        val te = nowa.map { it.id } == l.map { it.id }
        l = nowa
        if (te) adapter.notifyItemRangeChanged(0, l.size, "stan") else adapter.notifyDataSetChanged()
        pusto.visibility = if (l.isEmpty()) View.VISIBLE else View.GONE
        miejsce.text = Pobrane.dyski(a).joinToString("   ·   ") { "${it.nazwa}: wolne ${rozmiarTekst(it.wolne)}" }
    }
}
