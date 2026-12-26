package pl.komado.tv

import android.app.Dialog
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.EditText
import android.widget.LinearLayout

/** Pierwsze uruchomienie: znajduje komputer i prosi go o zgodę. */
class Laczenie(a: MainActivity) : Ekran(a) {
    private val tytul = a.napis("Szukam komputera z Komado…", 28f, gruby = true, linie = 2).apply { gravity = Gravity.CENTER }
    private val kod = a.napis("", 64f, FIOLET2, true).apply { letterSpacing = .15f; visibility = View.GONE }
    private val opis = a.napis("", 16f, SZARY, linie = 6).apply { gravity = Gravity.CENTER; setLineSpacing(0f, 1.25f) }
    private val przyciski = a.wiersz()
    override val widok = a.kolumna(tytul.wymiar(PELNO, ROWNO), kod.wymiar(ROWNO, ROWNO, gora = 14), opis.wymiar(560, ROWNO, gora = 16), przyciski.wymiar(ROWNO, ROWNO, gora = 26)).apply {
        gravity = Gravity.CENTER
        setPadding(dp(MARGINES), 0, dp(MARGINES), 0)
    }
    private var nr = 0          // każda próba ma swój numer, więc odpowiedzi ze starej są pomijane
    private var dziala = false

    init {
        przyciski("Wpisz adres" to { wpisz() })
    }

    private fun przyciski(vararg l: Pair<String, () -> Unit>) {
        przyciski.removeAllViews()
        val wszystkie = l.toList() + if (Pobrane.lista().isNotEmpty()) listOf("Pobrane na dekoder" to { a.otworz(ListaPobranych(a)) }) else emptyList()
        wszystkie.forEach { (t, f) -> przyciski.addView(a.przycisk(t) { f() }.wymiar(ROWNO, 40, lewo = 6, prawo = 6)) }
        if (a.biezacy == null || a.biezacy === this) przyciski.requestFocus()
    }

    override fun pokaz() {
        if (dziala) return
        dziala = true
        szukaj()
    }

    override fun ukryj() {
        dziala = false
        nr++
    }

    private fun szukaj() {
        val ja = ++nr
        kod.visibility = View.GONE
        tytul.text = "Szukam komputera z Komado…"
        opis.text = "Na komputerze otwórz Komado → Ustawienia → „Komado na dekoder” i kliknij „Włącz”.\nDekoder i komputer muszą być w tej samej sieci domowej."
        fun jeszczeRaz() { if (ja == nr) EKRAN.postDelayed({ if (ja == nr) szukaj() }, 3000) }
        wTle({ Siec.szukaj() }, { jeszczeRaz() }) { l ->
            if (ja != nr) return@wTle
            when (l.size) {
                0 -> jeszczeRaz()
                1 -> popros(l[0])
                else -> {
                    tytul.text = "Który komputer?"
                    opis.text = "Komado działa na kilku komputerach."
                    przyciski(*l.map { k -> k.nazwa to { popros(k) } }.toTypedArray())
                }
            }
        }
    }

    private fun popros(k: Komputer) {
        val ja = ++nr
        fun blad(e: Exception) {
            if (ja != nr) return
            kod.visibility = View.GONE
            tytul.text = "Nie udało się połączyć"
            opis.text = if (e is Odmowa) e.message else "Komputer przestał odpowiadać."
            przyciski("Spróbuj ponownie" to { szukaj() }, "Wpisz adres" to { wpisz() })
        }
        wTle({ Siec.popros(k) }, ::blad) { o ->
            if (ja != nr) return@wTle
            tytul.text = "Zezwól na połączenie na komputerze"
            kod.text = o.getString("code")
            kod.visibility = View.VISIBLE
            opis.text = "Komputer: ${k.nazwa}\nW Komado otwórz Ustawienia → „Komado na dekoder”, sprawdź, czy kod jest taki sam, i kliknij „Zezwól”."
            przyciski("Wpisz inny adres" to { wpisz() })
            fun sprawdz() {
                wTle({ Siec.odpowiedz(k, o.getString("secret")) }, ::blad) { w ->
                    if (ja != nr) return@wTle
                    when (w.optString("state")) {
                        "czeka" -> EKRAN.postDelayed({ if (ja == nr) sprawdz() }, 1500)
                        "tak" -> {
                            Siec.zapamietaj(k, w.getString("token"))
                            a.odNowa(Glowna(a))
                        }
                        "nie" -> blad(Odmowa("Połączenie zostało odrzucone na komputerze.", 0))
                        else -> blad(Odmowa("Nikt nie zezwolił na połączenie przez 5 minut.", 0))
                    }
                }
            }
            sprawdz()
        }
    }

    private fun wpisz() {
        val d = Dialog(a, R.style.Okno)
        val pole = EditText(a).apply {
            hint = "np. 192.168.1.20"
            inputType = InputType.TYPE_CLASS_PHONE
            imeOptions = EditorInfo.IME_ACTION_DONE
            textSize = 22f
            setTextColor(JASNY)
            setHintTextColor(SZARY)
        }
        fun gotowe() {
            val t = pole.text.toString().trim().removePrefix("http://").trimEnd('/').replace(',', '.')
            if (t.isEmpty()) return
            d.dismiss()
            val host = if (':' in t) t else "$t:${Siec.PORT}"
            val ja = ++nr
            kod.visibility = View.GONE
            tytul.text = "Łączę się z $t…"
            opis.text = ""
            wTle({ Siec.hej(host) }) { k ->
                if (ja != nr) return@wTle
                if (k != null) popros(k) else {
                    tytul.text = "Pod tym adresem nie ma Komado"
                    opis.text = "Adres znajdziesz na komputerze w Ustawieniach, w „Komado na dekoder”. Jeśli jest dobry, dekoder może blokować zapora Windows: kliknij tam „Odblokuj w zaporze”."
                    przyciski("Wpisz adres" to { wpisz() }, "Szukaj" to { szukaj() })
                }
            }
        }
        pole.setOnEditorActionListener { _, _, _ -> gotowe(); true }
        d.setContentView(a.kolumna(a.napis("Adres komputera", 22f, gruby = true), pole.wymiar(PELNO, ROWNO, gora = 10), a.przycisk("Połącz", glowny = true) { gotowe() }.wymiar(ROWNO, 40, gora = 14)).apply {
            gravity = Gravity.CENTER_HORIZONTAL
            background = ksztalt(KARTA, 16)
            setPadding(dp(28), dp(24), dp(28), dp(24))
        })
        d.window!!.setLayout(a.dp(420), LinearLayout.LayoutParams.WRAP_CONTENT)
        d.window!!.setGravity(Gravity.TOP or Gravity.CENTER_HORIZONTAL)
        d.show()
        pole.requestFocus()
    }
}
