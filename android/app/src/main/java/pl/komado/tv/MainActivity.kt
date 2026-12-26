package pl.komado.tv

import android.app.Activity
import android.app.Application
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.Gravity
import android.view.KeyEvent
import android.view.View
import android.widget.FrameLayout
import android.widget.ImageView

/** Jeden ekran aplikacji. Poprzednie zostają w pamięci, więc powrót trafia w to samo miejsce. */
abstract class Ekran(val a: MainActivity) {
    abstract val widok: View
    private var ostatni: View? = null
    open fun pokaz() {}
    open fun ukryj() {}
    fun zapamietajWybor() { ostatni = widok.findFocus() }
    fun przywrocWybor() { if (ostatni?.requestFocus() != true) widok.requestFocus() }
}

class MainActivity : Activity() {
    private lateinit var tlo: ImageView
    private lateinit var miejsce: FrameLayout
    private val ekrany = ArrayList<Ekran>()
    private var naWierzchu = false

    override fun onCreate(b: Bundle?) {
        super.onCreate(b)
        tlo = ImageView(this).apply { scaleType = ImageView.ScaleType.CENTER_CROP; alpha = 0f }
        miejsce = FrameLayout(this)
        val m = resources.displayMetrics
        val szer = m.widthPixels * 7 / 10
        setContentView(FrameLayout(this).apply {
            setBackgroundColor(TLO)
            addView(tlo, FrameLayout.LayoutParams(szer, szer * 9 / 16, Gravity.TOP or Gravity.END))
            addView(cien(GradientDrawable.Orientation.LEFT_RIGHT), FrameLayout.LayoutParams(szer, szer * 9 / 16, Gravity.TOP or Gravity.END))
            addView(cien(GradientDrawable.Orientation.BOTTOM_TOP), FrameLayout.LayoutParams(szer, szer * 9 / 16, Gravity.TOP or Gravity.END))
            addView(miejsce, FrameLayout.LayoutParams(PELNO, PELNO))
        })
        otworz(if (Siec.polaczony) Glowna(this) else Laczenie(this))
        Pobieranie.uruchom(this)
    }

    private fun cien(o: GradientDrawable.Orientation) = View(this).apply { background = GradientDrawable(o, intArrayOf(TLO, 0x660B0A11, Color.TRANSPARENT)) }

    /** Kadr z filmu w rogu ekranu. */
    fun ustawTlo(url: String) {
        if (tlo.tag == url) return
        tlo.animate().cancel()
        tlo.alpha = 0f
        Obrazy.wstaw(tlo, url, 1280) { jest -> if (jest) tlo.animate().alpha(.6f).setDuration(300).start() }
    }

    val biezacy get() = ekrany.lastOrNull()

    fun otworz(e: Ekran) {
        biezacy?.let { it.zapamietajWybor(); it.ukryj(); it.widok.visibility = View.GONE }
        ekrany.add(e)
        miejsce.addView(e.widok, FrameLayout.LayoutParams(PELNO, PELNO))
        e.widok.requestFocus()
        if (naWierzchu) e.pokaz()
    }

    fun wroc() {
        val e = ekrany.removeAt(ekrany.lastIndex)
        e.ukryj()
        miejsce.removeView(e.widok)
        biezacy?.let { it.widok.visibility = View.VISIBLE; it.przywrocWybor(); it.pokaz() }
    }

    fun odNowa(e: Ekran) {
        ekrany.forEach { it.ukryj() }
        ekrany.clear()
        miejsce.removeAllViews()
        ustawTlo("")
        otworz(e)
    }

    override fun onResume() {
        super.onResume()
        naWierzchu = true
        biezacy?.pokaz()
        wTle({ Miejsca.wyslij() })
        Aktualizacja.wrocil(this)
    }

    override fun onPause() {
        naWierzchu = false
        biezacy?.ukryj()
        super.onPause()
    }

    override fun onKeyDown(k: Int, e: KeyEvent): Boolean {
        if (k == KeyEvent.KEYCODE_MENU) return currentFocus?.performLongClick() ?: false
        return super.onKeyDown(k, e)
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (ekrany.size > 1) wroc() else @Suppress("DEPRECATION") super.onBackPressed()
    }
}

/** Pobieranie działa też bez otwartego ekranu, więc dane wczytuje sama aplikacja. */
class Aplikacja : Application() {
    override fun onCreate() {
        super.onCreate()
        Siec.otworz(this)
        Miejsca.otworz(this)
        Pobrane.otworz(this)
        Obrazy.otworz(this)
    }
}
