package pl.komado.tv

import android.app.Dialog
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Outline
import android.graphics.Paint
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.StateListDrawable
import android.text.TextUtils
import android.view.Gravity
import android.view.KeyEvent
import android.view.View
import android.view.ViewGroup
import android.view.ViewOutlineProvider
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import org.json.JSONObject

const val TLO = 0xFF0B0A11.toInt()
const val KARTA = 0xFF1B1926.toInt()
const val JASNY = 0xFFF4F2FA.toInt()
const val CIEMNY = 0xFF17141F.toInt()
const val SZARY = 0xFFAAA5BD.toInt()
const val FIOLET = 0xFF7650EE.toInt()
const val FIOLET2 = 0xFFB09CFF.toInt()
const val MARGINES = 40         // brzeg ekranu; starsze telewizory ucinają kilka procent obrazu

const val ROWNO = ViewGroup.LayoutParams.WRAP_CONTENT
const val PELNO = ViewGroup.LayoutParams.MATCH_PARENT

fun Context.dp(x: Number) = (x.toFloat() * resources.displayMetrics.density + .5f).toInt()
fun View.dp(x: Number) = context.dp(x)

fun Context.napis(t: CharSequence = "", rozmiar: Float = 14f, kolor: Int = JASNY, gruby: Boolean = false, linie: Int = 1) = TextView(this).apply {
    text = t
    textSize = rozmiar
    setTextColor(kolor)
    if (gruby) typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
    maxLines = linie
    ellipsize = TextUtils.TruncateAt.END
}

fun Context.kolumna(vararg v: View) = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; v.forEach { addView(it) } }
fun Context.wiersz(vararg v: View) = LinearLayout(this).apply { gravity = Gravity.CENTER_VERTICAL; v.forEach { addView(it) } }
fun <T : View> T.wymiar(szer: Int, wys: Int, waga: Float = 0f, lewo: Int = 0, gora: Int = 0, prawo: Int = 0, dol: Int = 0): T {
    fun r(x: Int) = if (x > 0) dp(x) else x
    layoutParams = LinearLayout.LayoutParams(r(szer), r(wys), waga).apply { setMargins(dp(lewo), dp(gora), dp(prawo), dp(dol)) }
    return this
}

fun View.zaokragl(r: Int) {
    outlineProvider = object : ViewOutlineProvider() {
        override fun getOutline(v: View, o: Outline) = o.setRoundRect(0, 0, v.width, v.height, dp(r).toFloat())
    }
    clipToOutline = true
}

fun View.ksztalt(kolor: Int, r: Int, obwodka: Int = 0) = GradientDrawable().apply {
    setColor(kolor)
    cornerRadius = dp(r).toFloat()
    if (obwodka != 0) setStroke(dp(2), obwodka)
}

/** Podświetlony przycisk jest biały, więc widać go z drugiego końca pokoju. */
fun Context.przycisk(t: String, ikona: Int = 0, glowny: Boolean = false, klik: (View) -> Unit) = napis(t, 14f, gruby = true).apply {
    isFocusable = true
    gravity = Gravity.CENTER_VERTICAL
    setPadding(dp(14), 0, dp(14), 0)
    minHeight = dp(36)
    background = StateListDrawable().apply {
        addState(intArrayOf(android.R.attr.state_focused), ksztalt(JASNY, 9))
        addState(intArrayOf(), ksztalt(if (glowny) FIOLET else 0x24FFFFFF, 9))
    }
    if (ikona != 0) ikona(ikona)
    fun kolory() {
        val k = if (isFocused) CIEMNY else JASNY
        setTextColor(k)
        compoundDrawables[0]?.setTint(k)
    }
    setOnFocusChangeListener { _, _ -> kolory() }
    kolory()
    setOnClickListener(klik)
}

fun TextView.ikona(nr: Int) {
    val d = if (nr == 0) null else context.getDrawable(nr)!!.mutate().apply { setBounds(0, 0, dp(18), dp(18)); setTint(if (isFocused) CIEMNY else JASNY) }
    setCompoundDrawables(d, null, null, null)
    compoundDrawablePadding = if (text.isEmpty()) 0 else dp(7)
}

/** Cienki pasek obejrzanej części. */
class Pasek(c: Context) : View(c) {
    var czesc = 0f
        set(v) { field = v; visibility = if (v > 0) VISIBLE else INVISIBLE; invalidate() }
    private val p = Paint()
    override fun onDraw(k: Canvas) {
        p.color = 0x99000000.toInt()
        k.drawRect(0f, 0f, width.toFloat(), height.toFloat(), p)
        p.color = FIOLET2
        k.drawRect(0f, 0f, width * czesc, height.toFloat(), p)
    }
}

/** Plakat albo zdjęcie odcinka z podpisem. */
class Kafel(c: Context, private val szer: Int, private val wys: Int) : LinearLayout(c) {
    private val obraz = ImageView(c).apply { scaleType = ImageView.ScaleType.CENTER_CROP }
    private val zastepczy = c.napis(rozmiar = 13f, gruby = true, kolor = SZARY, linie = 4).apply { gravity = Gravity.CENTER; setPadding(dp(8), dp(8), dp(8), dp(8)) }
    private val pasek = Pasek(c)
    private val znaczek = ImageView(c).apply { setPadding(dp(3), dp(3), dp(3), dp(3)); background = ksztalt(0xE617141F.toInt(), 10); visibility = GONE }
    private val ramka = View(c)
    private val tytul = c.napis(rozmiar = 12f, gruby = true)
    private val podpis = c.napis(rozmiar = 11f, kolor = SZARY)
    var przyWyborze: () -> Unit = {}

    init {
        orientation = VERTICAL
        isFocusable = true
        isLongClickable = true
        layoutParams = ViewGroup.LayoutParams(dp(szer), ROWNO)
        val f = FrameLayout(c).apply {
            background = ksztalt(KARTA, 8)
            zaokragl(8)
            addView(zastepczy, FrameLayout.LayoutParams(PELNO, PELNO))
            addView(obraz, FrameLayout.LayoutParams(PELNO, PELNO))
            addView(pasek, FrameLayout.LayoutParams(PELNO, dp(4), Gravity.BOTTOM))
            addView(znaczek, FrameLayout.LayoutParams(dp(20), dp(20), Gravity.TOP or Gravity.END).apply { setMargins(0, dp(5), dp(5), 0) })
            addView(ramka, FrameLayout.LayoutParams(PELNO, PELNO))
        }
        addView(f, LayoutParams(PELNO, dp(wys)))
        addView(tytul.wymiar(PELNO, ROWNO, gora = 6))
        addView(podpis.wymiar(PELNO, ROWNO, gora = 1))
        setOnFocusChangeListener { _, jest ->
            ramka.background = if (jest) ksztalt(0, 8, JASNY).apply { setStroke(dp(3), JASNY) } else null
            animate().scaleX(if (jest) 1.07f else 1f).scaleY(if (jest) 1.07f else 1f).setDuration(130).start()
            if (jest) przyWyborze()
        }
    }

    fun ustaw(nazwa: String, pod: String, url: String, zamiast: String = nazwa, czesc: Float = 0f, ikona: Int = 0, dostepny: Boolean = true) {
        tytul.text = nazwa
        podpis.text = pod
        podpis.visibility = if (pod.isEmpty()) GONE else VISIBLE
        zastepczy.text = zamiast
        pasek.czesc = czesc
        znaczek.visibility = if (ikona == 0) GONE else VISIBLE
        if (ikona != 0) znaczek.setImageResource(ikona)
        alpha = if (dostepny) 1f else .45f
        contentDescription = if (pod.isEmpty()) nazwa else "$nazwa, $pod"
        zastepczy.visibility = VISIBLE
        Obrazy.wstaw(obraz, url, dp(szer)) { jest -> zastepczy.visibility = if (jest) INVISIBLE else VISIBLE }
    }
}

class Pozycja(val tekst: String, val wybrana: Boolean = false, val zostaw: Boolean = false, val akcja: () -> Unit)

/** Lista do wyboru po prawej stronie ekranu. [Pozycja.zostaw] = po kliknięciu lista zostaje otwarta. */
fun Context.menu(tytul: String, pozycje: List<Pozycja>, uwaga: String = "", zamkniete: () -> Unit = {}): Dialog {
    val d = Dialog(this, R.style.Okno)
    var pierwszy: View? = null
    val l = kolumna().apply { setPadding(dp(4), dp(4), dp(4), dp(4)) }
    pozycje.forEach { p ->
        val b = przycisk(p.tekst, if (p.wybrana) R.drawable.ic_gotowe else 0) { if (!p.zostaw) d.dismiss(); p.akcja() }.apply { maxLines = 2; setPadding(dp(14), dp(8), dp(14), dp(8)) }
        l.addView(b.wymiar(PELNO, ROWNO, dol = 6))
        if (pierwszy == null || p.wybrana) pierwszy = b
    }
    val panel = kolumna(napis(tytul, 19f, gruby = true, linie = 3).wymiar(PELNO, ROWNO, lewo = 4, prawo = 4, dol = 8)).apply {
        background = ksztalt(0xF5151320.toInt(), 0)
        setPadding(dp(22), dp(28), dp(22), dp(20))
        if (uwaga.isNotEmpty()) addView(napis(uwaga, 13f, SZARY, linie = 9).wymiar(PELNO, ROWNO, lewo = 4, prawo = 4, dol = 12))
        addView(ScrollView(context).apply { addView(l); isVerticalScrollBarEnabled = false; isFocusable = false }, LinearLayout.LayoutParams(PELNO, 0, 1f))
    }
    d.setContentView(FrameLayout(this).apply {
        setOnClickListener { d.dismiss() }
        addView(panel, FrameLayout.LayoutParams(dp(330), PELNO, Gravity.END))
    })
    d.window!!.setLayout(PELNO, PELNO)
    d.window!!.setDimAmount(.45f)
    // przytrzymany OK, który otworzył menu, nie może od razu czegoś w nim wybrać
    var puszczony = false
    d.setOnKeyListener { _, k, e ->
        val ok = k == KeyEvent.KEYCODE_DPAD_CENTER || k == KeyEvent.KEYCODE_ENTER
        if (ok && e.action == KeyEvent.ACTION_DOWN && e.repeatCount == 0) puszczony = true
        ok && !puszczony
    }
    d.setOnDismissListener { zamkniete() }
    d.show()
    pierwszy?.requestFocus()
    return d
}

fun Context.komunikat(tytul: String, tresc: String) = menu(tytul, listOf(Pozycja("Zamknij") {}), tresc)

fun zegar(s: Double): String {
    val n = s.toLong().coerceAtLeast(0)
    return if (n >= 3600) "%d:%02d:%02d".format(n / 3600, n / 60 % 60, n % 60) else "%d:%02d".format(n / 60, n % 60)
}

fun podpisOdcinka(o: JSONObject): String = if (o.isNull("season") || o.isNull("episode")) o.tekst("title") else
    (if (o.optInt("season") > 0) "Sezon ${o.optInt("season")}, odcinek ${o.optInt("episode")}" else "Odcinek specjalny ${o.optInt("episode")}") + o.tekst("title").let { if (it.isEmpty()) "" else ": $it" }

fun jasniej(k: Int, a: Int) = Color.argb(a, Color.red(k), Color.green(k), Color.blue(k))
