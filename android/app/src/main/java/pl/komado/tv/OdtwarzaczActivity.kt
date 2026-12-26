package pl.komado.tv

import android.app.Activity
import android.app.Dialog
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Bundle
import android.text.format.DateFormat
import android.view.Gravity
import android.view.KeyEvent
import android.view.View
import android.view.WindowManager
import android.widget.FrameLayout
import android.widget.ProgressBar
import android.widget.TextView
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.MimeTypes
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.common.TrackSelectionOverride
import androidx.media3.common.Tracks
import androidx.media3.common.util.UnstableApi
import androidx.media3.datasource.DefaultDataSource
import androidx.media3.datasource.DefaultHttpDataSource
import androidx.media3.exoplayer.DefaultLoadControl
import androidx.media3.exoplayer.DefaultRenderersFactory
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.ForwardingRenderer
import androidx.media3.exoplayer.Renderer
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import androidx.media3.exoplayer.text.TextOutput
import androidx.media3.ui.CaptionStyleCompat
import androidx.media3.ui.PlayerView
import org.json.JSONObject
import java.io.File
import java.util.Date

/** Pasek filmu z zaznaczonym openingiem i endingiem. */
class PasekFilmu(c: Context) : View(c) {
    var dlugosc = 0.0
    var pozycja = 0.0
    var bufor = 0.0
    var fragmenty: List<Pair<Double, Double>> = emptyList()
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)

    override fun onDraw(k: Canvas) {
        if (dlugosc <= 0) return
        val gr = dp(if (isFocused) 6 else 4).toFloat()
        val y = height / 2f
        val r = dp(8).toFloat()
        val szer = width - 2 * r
        fun kreska(od: Double, dl: Double, kolor: Int) {
            p.color = kolor
            k.drawRoundRect(r + (szer * (od / dlugosc).coerceIn(0.0, 1.0)).toFloat(), y - gr / 2, r + (szer * (dl / dlugosc).coerceIn(0.0, 1.0)).toFloat(), y + gr / 2, gr / 2, gr / 2, p)
        }
        kreska(0.0, dlugosc, 0x40FFFFFF)
        kreska(0.0, bufor, 0x55FFFFFF)
        kreska(0.0, pozycja, JASNY)
        fragmenty.forEach { (a, b) -> kreska(a, b, FIOLET2) }
        p.color = JASNY
        k.drawCircle(r + (szer * (pozycja / dlugosc).coerceIn(0.0, 1.0)).toFloat(), y, dp(if (isFocused) 8 else 5).toFloat(), p)
    }
}

@androidx.annotation.OptIn(UnstableApi::class)
class OdtwarzaczActivity : Activity() {
    private lateinit var obraz: PlayerView
    private lateinit var panel: View
    private lateinit var gora: View
    private lateinit var tytul: TextView
    private lateinit var podtytul: TextView
    private lateinit var zegarek: TextView
    private lateinit var czas: TextView
    private lateinit var dlugoscTekst: TextView
    private lateinit var pasek: PasekFilmu
    private lateinit var graj: TextView
    private lateinit var dalej: TextView
    private lateinit var kolejny: TextView
    private lateinit var kreci: ProgressBar
    private lateinit var srodek: TextView
    private lateinit var ustawienia: android.content.SharedPreferences

    private var gracz: ExoPlayer? = null
    private var film: JSONObject? = null
    private var lokalny: Pobrany? = null
    private var id = ""
    private var ladowanie = 0               // numer wczytywania; odpowiedzi na starsze są pomijane

    // Oryginalny plik gra w całości i da się w nim przewijać. Strumień komputer liczy od [baza], więc przewinięcie zaczyna go od nowa.
    private var strumien = false
    private var h264 = false
    private var jakosc = 0
    private var baza = 0.0
    private var dlugosc = 0.0
    private var audio = -1                  // numer ścieżki w pliku
    private var napisy = ""                 // "" = wyłączone
    @Volatile private var opoznienieUs = 0L
    private var wybrano = false             // czy ścieżki są już ustawione
    private var fragmenty = JSONObject()
    private var pominiety = ""              // co już pominięto, żeby po cofnięciu nie skakać drugi raz
    private var zerwane = 0
    private var cel: Double? = null         // dokąd przewijamy; skok następuje chwilę po ostatnim naciśnięciu
    private var ostatniZapis = 0L
    private var okno: Dialog? = null
    private var koniec = false

    override fun onCreate(b: Bundle?) {
        super.onCreate(b)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        ustawienia = getSharedPreferences("odtwarzacz", MODE_PRIVATE)
        zbuduj()
        wczytaj(intent.getStringExtra("id") ?: return finish())
    }

    // ---------- wygląd ----------
    private fun zbuduj() {
        obraz = PlayerView(this).apply {
            useController = false
            isFocusable = false
            setShutterBackgroundColor(Color.BLACK)
            setShowBuffering(PlayerView.SHOW_BUFFERING_NEVER)
        }
        wygladNapisow()
        tytul = napis(rozmiar = 22f, gruby = true)
        podtytul = napis(rozmiar = 14f, kolor = SZARY)
        zegarek = napis(rozmiar = 14f)
        gora = wiersz(kolumna(tytul, podtytul).wymiar(0, ROWNO, 1f), zegarek).apply {
            setPadding(dp(MARGINES), dp(24), dp(MARGINES), dp(50))
            background = GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, intArrayOf(0xCC000000.toInt(), 0))
        }
        czas = napis(rozmiar = 13f)
        dlugoscTekst = napis(rozmiar = 13f)
        pasek = PasekFilmu(this).apply {
            isFocusable = true
            setOnFocusChangeListener { _, _ -> invalidate() }
            contentDescription = "Pasek filmu"
        }
        fun ikonowy(t: String, i: Int, f: () -> Unit) = przycisk(t, i) { f() }.wymiar(ROWNO, 38, prawo = 8)
        graj = ikonowy("Pauza", R.drawable.ic_pauza) { przelacz() }
        kolejny = ikonowy("Następny", R.drawable.ic_dalej) { nastepny() }
        val rzad = wiersz(graj, kolejny, View(this).wymiar(0, 1, 1f), ikonowy("Odcinki", R.drawable.ic_lista) { odcinki() }.also { it.tag = "odcinki" }, ikonowy("Napisy", R.drawable.ic_napisy) { menuNapisow() },
            ikonowy("Dźwięk", R.drawable.ic_dzwiek) { menuDzwieku() }, ikonowy("Jakość", R.drawable.ic_jakosc) { menuJakosci() }.also { it.tag = "jakosc" })
        panel = kolumna(wiersz(czas.wymiar(ROWNO, ROWNO, prawo = 4), pasek.wymiar(0, 28, 1f), dlugoscTekst.wymiar(ROWNO, ROWNO, lewo = 4)), rzad.wymiar(PELNO, ROWNO, gora = 6)).apply {
            setPadding(dp(MARGINES), dp(60), dp(MARGINES), dp(24))
            background = GradientDrawable(GradientDrawable.Orientation.BOTTOM_TOP, intArrayOf(0xE6000000.toInt(), 0x99000000.toInt(), 0))
        }
        dalej = przycisk("", R.drawable.ic_dalej, true) { pomin() }.apply { visibility = View.GONE }
        kreci = ProgressBar(this)
        srodek = napis(rozmiar = 30f, gruby = true).apply { setPadding(dp(22), dp(10), dp(22), dp(10)); background = ksztalt(0xB3000000.toInt(), 14); visibility = View.GONE }
        setContentView(FrameLayout(this).apply {
            setBackgroundColor(Color.BLACK)
            addView(obraz, FrameLayout.LayoutParams(PELNO, PELNO))
            addView(kreci, FrameLayout.LayoutParams(dp(54), dp(54), Gravity.CENTER))
            addView(gora, FrameLayout.LayoutParams(PELNO, ROWNO, Gravity.TOP))
            addView(panel, FrameLayout.LayoutParams(PELNO, ROWNO, Gravity.BOTTOM))
            addView(srodek, FrameLayout.LayoutParams(ROWNO, ROWNO, Gravity.CENTER))
            addView(dalej, FrameLayout.LayoutParams(ROWNO, dp(42), Gravity.BOTTOM or Gravity.END).apply { setMargins(0, 0, dp(MARGINES), dp(140)) })
            setOnClickListener { if (widac()) schowaj() else pokaz() }
            isFocusable = false         // klikalne tło zabierałoby pilotowi wybór i nie dałoby się dojść do przycisków
        })
        schowaj()
    }

    private fun wygladNapisow() = obraz.subtitleView?.run {
        setApplyEmbeddedStyles(false)
        setStyle(CaptionStyleCompat(Color.WHITE, Color.TRANSPARENT, Color.TRANSPARENT, CaptionStyleCompat.EDGE_TYPE_OUTLINE, Color.BLACK, null))
        setFractionalTextSize(.0533f * ustawienia.getFloat("napisy", 1f))
        setBottomPaddingFraction(.07f)
    }

    private fun widac() = panel.visibility == View.VISIBLE
    private val chowaj = Runnable { if (gracz?.isPlaying == true && okno?.isShowing != true) schowaj() else pokaz(false) }

    private fun pokaz(naPasek: Boolean = true) {
        gora.visibility = View.VISIBLE
        panel.visibility = View.VISIBLE
        zegar()
        if (naPasek && currentFocus.let { it == null || it === dalej }) pasek.requestFocus()
        EKRAN.removeCallbacks(chowaj)
        EKRAN.postDelayed(chowaj, 4500)
    }

    private fun schowaj() {
        EKRAN.removeCallbacks(chowaj)
        gora.visibility = View.GONE
        panel.visibility = View.GONE
        if (dalej.visibility == View.VISIBLE) dalej.requestFocus() else currentFocus?.clearFocus()
    }

    private fun naSrodku(t: String) {
        srodek.text = t
        srodek.visibility = View.VISIBLE
        EKRAN.removeCallbacks(zgasSrodek)
        EKRAN.postDelayed(zgasSrodek, 900)
    }

    private val zgasSrodek = Runnable { srodek.visibility = View.GONE }

    // ---------- wczytywanie ----------
    private fun wczytaj(nowy: String) {
        val nr = ++ladowanie
        zwolnij()
        id = nowy
        film = null
        Pobrane.ogladany = nowy
        lokalny = Pobrane.doOgladania(nowy)
        fragmenty = JSONObject()
        pominiety = ""
        baza = 0.0
        dlugosc = 0.0
        zerwane = 0
        koniec = false
        strumien = false
        h264 = false
        jakosc = if (lokalny == null) ustawienia.getInt("jakosc", 0) else 0
        dalej.visibility = View.GONE
        kreci.visibility = View.VISIBLE
        val l = lokalny
        if (l != null) return gotowy(l.dane, Miejsca.nowsze(id, l.dane.optJSONObject("watch")))
        wTle({
            Miejsca.wyslij()
            Siec.pytaj("/api/film", "id" to nowy)
        }, { if (nr == ladowanie) blad(it.message ?: Siec.BRAK) }) { o ->
            if (nr == ladowanie) gotowy(o, Miejsca.nowsze(nowy, o.optJSONObject("watch")))
        }
    }

    private fun gotowy(o: JSONObject, gdzie: JSONObject) {
        film = o
        dlugosc = o.optDouble("dur", 0.0)
        tytul.text = o.tekst("name")
        podtytul.text = podpisOdcinka(o)
        podtytul.visibility = if (podtytul.text.isEmpty()) View.GONE else View.VISIBLE
        val serial = o.optString("kind") == "series"
        kolejny.visibility = if (serial && nastepneId().isNotEmpty()) View.VISIBLE else View.GONE
        panel.findViewWithTag<View>("odcinki").visibility = if (serial) View.VISIBLE else View.GONE
        panel.findViewWithTag<View>("jakosc").visibility = if (lokalny == null) View.VISIBLE else View.GONE
        domyslneSciezki(o)
        if (jakosc > 0 && jakosc >= o.optInt("height")) jakosc = 0
        strumien = jakosc > 0
        val pos = gdzie.optDouble("pos", 0.0)
        ruszaj(if (pos > 5 && pos < dlugosc - 10) pos else 0.0)
        wczytajFragmenty(ladowanie, 0)
        pokaz(false)
    }

    private fun wczytajFragmenty(nr: Int, raz: Int) {
        fun wstaw(s: JSONObject) {
            fragmenty = s
            pasek.fragmenty = listOf("op", "ed").mapNotNull { s.optJSONArray(it) }.map { it.getDouble(0) to it.getDouble(1) }
        }
        val l = lokalny
        if (l != null) return wstaw(l.dane.optJSONObject("seg") ?: JSONObject())
        wTle({ Siec.pytaj("/api/segmenty", "id" to id) }) { s ->
            if (nr != ladowanie) return@wTle
            wstaw(s)
            if (s.optBoolean("busy") && raz < 40) EKRAN.postDelayed({ if (nr == ladowanie) wczytajFragmenty(nr, raz + 1) }, 5000)
        }
    }

    /** Te same zasady co w odtwarzaczu na komputerze: do polskiego dźwięku tylko napisy wymuszone, do obcego pełne. */
    private fun domyslneSciezki(o: JSONObject) {
        val a = o.lista("audio")
        // ręczny wybór wygrywa z językami z Ustawień na komputerze tylko przy tym samym tytule
        val chce = if (Mozliwosci.wybranyDzwiek(o) == null || ustawienia.getString("dzwiekTytul", "") == o.tekst("key")) ustawienia.getString("dzwiek", "")!! else ""
        val moj = a.firstOrNull { chce.isNotEmpty() && it.tekst("lang") == chce } ?: Mozliwosci.glownyDzwiek(o)
        audio = moj?.optInt("i") ?: -1
        val s = o.lista("subs").filter { it.optBoolean("ok") || lokalny == null || lokalny?.q == -1 }
        val jezyk = o.tekst("lang").ifEmpty { "pl" }
        fun z(j: String, wymuszone: Boolean) = s.filter { it.tekst("lang") == j && it.optBoolean("forced") == wymuszone }.let { l -> l.firstOrNull { it.optBoolean("ok") } ?: l.firstOrNull() }
        // wybór napisów dotyczy tylko tego tytułu, w następnym znowu pierwsze są polskie
        val tryb = if (ustawienia.getString("napisyTytul", "") == o.tekst("key")) ustawienia.getString("napisyJezyk", "auto")!! else "auto"
        val n = when {
            tryb == "off" -> null
            tryb != "auto" -> z(tryb, false) ?: z(tryb, true) ?: z(jezyk, false)
            moj?.tekst("lang") == jezyk -> z(jezyk, true)
            else -> z(jezyk, false) ?: s.firstOrNull { it.optBoolean("main") && !it.optBoolean("forced") } ?: s.firstOrNull { it.tekst("lang").isEmpty() && !it.optBoolean("forced") }
        }
        napisy = n?.tekst("i") ?: ""
        opoznienie(o.optJSONObject("delays")?.optDouble(napisy, 0.0) ?: 0.0)
    }

    private fun opoznienie(s: Double) { opoznienieUs = (s * 1e6).toLong() }

    // ---------- gracz ----------
    /** Napisy rysuje ten sam odtwarzacz, tylko z przesuniętym zegarem, więc przesuwanie działa od razu i w każdym formacie. */
    private inner class Fabryka : DefaultRenderersFactory(this@OdtwarzaczActivity) {
        override fun buildTextRenderers(c: Context, o: TextOutput, l: android.os.Looper, tryb: Int, out: ArrayList<Renderer>) {
            val swoje = ArrayList<Renderer>()
            super.buildTextRenderers(c, o, l, tryb, swoje)
            swoje.forEach { out.add(Przesuniete(it)) }
        }
    }

    private inner class Przesuniete(r: Renderer) : ForwardingRenderer(r) {
        override fun render(positionUs: Long, elapsedRealtimeUs: Long) = super.render(positionUs - opoznienieUs, elapsedRealtimeUs)
    }

    private fun gracz(): ExoPlayer = gracz ?: run {
        val http = DefaultHttpDataSource.Factory().setConnectTimeoutMs(5000).setReadTimeoutMs(40000).setDefaultRequestProperties(mapOf("Authorization" to "Bearer ${Siec.token}"))
        // przy dużych filmach zapas liczymy w megabajtach, bo dekodery mają mało pamięci
        val zapas = DefaultLoadControl.Builder().setBufferDurationsMs(20000, 60000, 1500, 4000)
            .setTargetBufferBytes((Runtime.getRuntime().maxMemory() * 2 / 5).coerceAtMost(120L shl 20).toInt()).setPrioritizeTimeOverSizeThresholds(false).build()
        ExoPlayer.Builder(this, Fabryka().setEnableDecoderFallback(true)).setMediaSourceFactory(DefaultMediaSourceFactory(DefaultDataSource.Factory(this, http))).setLoadControl(zapas)
            .setAudioAttributes(AudioAttributes.Builder().setUsage(C.USAGE_MEDIA).setContentType(C.AUDIO_CONTENT_TYPE_MOVIE).build(), true).setHandleAudioBecomingNoisy(true).build().also {
                gracz = it
                obraz.player = it
                it.addListener(sluchacz)
            }
    }

    private fun zwolnij() {
        obraz.player = null
        gracz?.release()
        gracz = null
    }

    private fun teraz() = cel ?: (baza + (gracz?.currentPosition ?: 0) / 1000.0)

    /** Zaczyna od podanej sekundy w obecnym trybie. */
    private fun ruszaj(t: Double, graj: Boolean = true) {
        val nr = ladowanie
        cel = t
        kreci.visibility = View.VISIBLE
        if (!strumien) return wlacz(t, 0.0, graj)
        gracz?.stop()
        if (h264 || jakosc > 0 || t <= 0) return wlacz(0.0, t, graj)
        // bez przeliczania obrazu strumień może zacząć się tylko od klatki kluczowej
        wTle({ Siec.pytaj("/api/klatka", "id" to id, "t" to t).getDouble("t") }, { if (nr == ladowanie) blad(it.message ?: Siec.BRAK) }) { k ->
            if (nr == ladowanie && cel == t) wlacz(0.0, k, graj)
        }
    }

    private fun wlacz(od: Double, nowaBaza: Double, graj: Boolean) {
        val o = film ?: return
        val l = lokalny.takeIf { !strumien }
        baza = nowaBaza
        cel = null
        wybrano = false
        val zewnetrzne = o.lista("subs").filter { it.tekst("i").startsWith("x") }.mapNotNull { s ->
            val i = s.tekst("i")
            val skad = if (l != null) l.dane.lista("obok").firstOrNull { it.tekst("i") == i }?.let { Uri.fromFile(File(it.getString("file"))) } else Uri.parse(Siec.url("/napisy", "id" to id, "s" to i, "od" to baza))
            skad?.let { MediaItem.SubtitleConfiguration.Builder(it).setId(i).setMimeType(MimeTypes.APPLICATION_SUBRIP).setLanguage(s.tekst("lang").ifEmpty { null }).build() }
        }
        val adres = when {
            l != null -> Uri.fromFile(l.plik)
            strumien -> Uri.parse(Siec.url("/strumien", "id" to id, "t" to baza, "a" to audio, "v" to if (h264) "h264" else "", "q" to jakosc))
            else -> Uri.parse(Siec.url("/plik", "id" to id))
        }
        gracz().run {
            trackSelectionParameters = trackSelectionParameters.buildUpon().clearOverrides().setTrackTypeDisabled(C.TRACK_TYPE_TEXT, true).build()
            setMediaItem(MediaItem.Builder().setUri(adres).setSubtitleConfigurations(zewnetrzne).build(), (od * 1000).toLong())
            prepare()
            playWhenReady = graj
        }
    }

    private fun grupy(t: Tracks, typ: Int) = t.groups.filter { it.type == typ }
    private fun zewnetrzna(g: Tracks.Group) = g.getTrackFormat(0).id.orEmpty().substringAfterLast(':').startsWith("x")

    /** Ścieżka z pliku o numerze z opisu komputera. Kolejność jest ta sama, a gdy odtwarzacz którąś pominął, decyduje numer w pliku. */
    private fun znajdz(grupy: List<Tracks.Group>, sciezki: List<JSONObject>, i: String): Tracks.Group? {
        val ktora = sciezki.indexOfFirst { it.tekst("i") == i }
        if (ktora < 0) return null
        if (grupy.size == sciezki.size) return grupy[ktora]
        return grupy.firstOrNull { it.getTrackFormat(0).id.orEmpty().substringAfterLast(':') == "${(i.toIntOrNull() ?: -5) + 1}" }
            ?: grupy.firstOrNull { it.getTrackFormat(0).language.orEmpty().take(2) == sciezki[ktora].tekst("lang") && sciezki[ktora].tekst("lang").isNotEmpty() }
    }

    private fun wybierzSciezki(t: Tracks) {
        val o = film ?: return
        val g = gracz ?: return
        if (t.isEmpty) return
        if (!strumien) {
            val ob = grupy(t, C.TRACK_TYPE_VIDEO).firstOrNull()
            if (ob == null || !ob.isTrackSupported(0)) return przelicz(true, "obrazu")
        }
        val p = g.trackSelectionParameters.buildUpon().clearOverrides()
        if (!strumien && o.lista("audio").isNotEmpty()) {
            val a = znajdz(grupy(t, C.TRACK_TYPE_AUDIO), o.lista("audio"), "$audio")
            if (a == null || !a.isTrackSupported(0)) return przelicz(false, "dźwięku")
            p.addOverride(TrackSelectionOverride(a.mediaTrackGroup, 0))
        }
        val teksty = grupy(t, C.TRACK_TYPE_TEXT)
        val n = if (napisy.isEmpty()) null else if (napisy.startsWith("x")) teksty.firstOrNull { it.getTrackFormat(0).id.orEmpty().substringAfterLast(':') == napisy }
            else znajdz(teksty.filterNot(::zewnetrzna), o.lista("subs").filterNot { it.tekst("i").startsWith("x") }, napisy)
        p.setTrackTypeDisabled(C.TRACK_TYPE_TEXT, n == null)
        if (n != null) p.addOverride(TrackSelectionOverride(n.mediaTrackGroup, 0))
        wybrano = true
        g.trackSelectionParameters = p.build()
    }

    /** Dekoder nie zna formatu, więc resztę robi komputer: najpierw sam dźwięk, a w razie potrzeby też obraz. */
    private fun przelicz(obrazTez: Boolean, czego: String) {
        val t = teraz()
        if (h264 || strumien && !obrazTez) return blad("Dekoder nie poradził sobie z tym plikiem.")
        fun wlaczStrumien(o: JSONObject?) {
            if (o != null) film = o             // w pobranym pliku mogą być inne ścieżki niż na komputerze
            strumien = true
            h264 = obrazTez
            ruszaj(t)
        }
        if (lokalny == null) return wlaczStrumien(null)
        val nr = ladowanie
        gracz?.stop()
        wTle({ Siec.pytaj("/api/film", "id" to id) }, { if (nr == ladowanie) blad("Dekoder nie zna formatu $czego w tym pliku. Włącz komputer z Komado, to go przeliczy, albo pobierz film jeszcze raz w wersji 1080p.") }) { o ->
            if (nr == ladowanie) {
                lokalny = null
                domyslneSciezki(o)
                wlaczStrumien(o)
            }
        }
    }

    private val sluchacz = object : Player.Listener {
        override fun onTracksChanged(t: Tracks) { if (!wybrano) wybierzSciezki(t) }

        override fun onPlaybackStateChanged(s: Int) {
            kreci.visibility = if (s == Player.STATE_BUFFERING) View.VISIBLE else View.GONE
            if (s == Player.STATE_ENDED) {
                val t = teraz()
                // zerwany strumień wygląda jak koniec filmu
                if (strumien && dlugosc > 0 && t < dlugosc - 15) {
                    if (zerwane++ < 4) ruszaj(t) else blad(Siec.BRAK)
                } else skonczony()
            }
        }

        override fun onIsPlayingChanged(gra: Boolean) {
            graj.text = if (gra) "Pauza" else "Odtwarzaj"
            graj.ikona(if (gra) R.drawable.ic_pauza else R.drawable.ic_graj)
            EKRAN.removeCallbacks(tik)
            tik.run()
            if (!gra) zapisz()
        }

        override fun onPlayerError(e: PlaybackException) {
            val siec = e.errorCode in 2000..2999
            when {
                siec && lokalny != null -> blad("Nie mogę odczytać pliku. Sprawdź, czy dysk jest podłączony do dekodera.")
                siec && zerwane++ < 3 -> { val t = teraz(); EKRAN.postDelayed({ if (gracz != null && !koniec) ruszaj(t) }, 2000) }
                siec -> blad(Siec.BRAK)
                strumien && !h264 -> { h264 = true; ruszaj(teraz()) }
                else -> przelicz(true, "obrazu")
            }
        }
    }

    // ---------- w trakcie ----------
    private val tik = object : Runnable {
        override fun run() {
            krok()
            if (gracz != null) EKRAN.postDelayed(this, 500)
        }
    }

    private fun krok() {
        val g = gracz ?: return
        val t = teraz()
        if (dlugosc <= 0 && g.duration != C.TIME_UNSET && !strumien) dlugosc = g.duration / 1000.0
        if (g.isPlaying && t > 1) {
            if (System.currentTimeMillis() - ostatniZapis > 10000) zapisz()
            if (zerwane > 0 && g.currentPosition > 30000) zerwane = 0
        }
        pasek.dlugosc = dlugosc
        pasek.pozycja = t
        pasek.bufor = baza + g.bufferedPosition / 1000.0
        if (widac()) {
            pasek.invalidate()
            czas.zmien(zegar(t))
            dlugoscTekst.zmien(zegar(dlugosc))
            zegar()
        }
        fragment(t)
    }

    /** Bez zmiany treści nie rusza ekranu, bo zegar chodzi dwa razy na sekundę, także w czasie pauzy. */
    private fun TextView.zmien(t: String) { if (text.toString() != t) text = t }

    private fun zegar() {
        val f = DateFormat.getTimeFormat(this)
        val zostalo = ((dlugosc - teraz()) * 1000).toLong()
        zegarek.zmien(f.format(Date()) + if (dlugosc > 0) "   ·   koniec o ${f.format(Date(System.currentTimeMillis() + zostalo))}" else "")
    }

    private fun wSrodku(k: String, t: Double) = fragmenty.optJSONArray(k)?.let { t >= it.getDouble(0) && t < it.getDouble(1) - 1 } == true

    /** Opening i ending pomijają się same, tak jak w odtwarzaczu na komputerze. Cofnięcie pokazuje przycisk zamiast skoku. */
    private fun fragment(t: Double) {
        val k = listOf("op", "ed").firstOrNull { wSrodku(it, t) }
        val doKonca = k == "ed" && dlugosc - fragmenty.getJSONArray("ed").getDouble(1) < 15
        val nast = nastepneId().isNotEmpty()
        if (k != null && k !in pominiety && cel == null && gracz?.isPlaying == true && ustawienia.getBoolean("pomijaj", true) && !(doKonca && !nast)) {
            pominiety += k
            pomin()
            return naSrodku(if (k == "op") "Opening pominięty" else "Ending pominięty")
        }
        val napisPrzycisku = if (k == null) "" else if (doKonca && nast) "Następny odcinek" else if (k == "op") "Pomiń opening" else "Pomiń ending"
        if (napisPrzycisku == (if (dalej.visibility == View.VISIBLE) dalej.text.toString() else "")) return
        val mial = dalej.isFocused
        dalej.text = napisPrzycisku
        dalej.visibility = if (napisPrzycisku.isEmpty()) View.GONE else View.VISIBLE
        if (napisPrzycisku.isNotEmpty() && !widac()) dalej.requestFocus() else if (mial && widac()) pasek.requestFocus()
    }

    private fun pomin() {
        val t = teraz()
        val k = listOf("op", "ed").firstOrNull { wSrodku(it, t) } ?: return
        val do_ = fragmenty.getJSONArray(k).getDouble(1)
        if (k == "ed" && dlugosc - do_ < 15) skonczony() else przewin(do_)
    }

    private fun przelacz() {
        val g = gracz ?: return
        if (g.isPlaying) g.pause() else g.play()
        pokaz(false)
    }

    private fun przewin(t: Double) {
        val g = gracz ?: return
        val nowy = t.coerceIn(0.0, (dlugosc - 2).coerceAtLeast(0.0))
        if (strumien) ruszaj(nowy, g.playWhenReady) else {
            cel = null
            g.seekTo((nowy * 1000).toLong())
        }
    }

    private val skocz = Runnable { cel?.let { przewin(it) } }

    /** Przytrzymany przycisk przyspiesza: 10 s, potem 30 s i minuta na krok. */
    private fun przesun(kier: Int, powtorzenia: Int) {
        if (gracz == null || dlugosc <= 0) return
        val krok = if (powtorzenia > 25) 60 else if (powtorzenia > 8) 30 else 10
        cel = (teraz() + kier * krok).coerceIn(0.0, dlugosc - 2)
        naSrodku(zegar(cel!!))
        pokaz()
        krok()
        EKRAN.removeCallbacks(skocz)
        EKRAN.postDelayed(skocz, 550)
    }

    private fun zapisz(end: Boolean = false) {
        val t = teraz()
        if (film == null || !end && t < 5 || dlugosc <= 0) return
        ostatniZapis = System.currentTimeMillis()
        Miejsca.zapisz(id, t, dlugosc, end)
        wTle({ Miejsca.wyslij() })
    }

    // ---------- odcinki ----------
    private fun nastepneId(): String {
        val o = film ?: return ""
        if (o.optString("kind") != "series") return ""
        val zKomputera = o.tekst("next")
        if (lokalny == null || zKomputera.isNotEmpty() && Pobrane.doOgladania(zKomputera) != null) return zKomputera
        return pobraneOdcinki().firstOrNull { it.optInt("season") * 10000 + it.optInt("episode") > o.optInt("season") * 10000 + o.optInt("episode") }?.getString("id") ?: ""
    }

    private fun pobraneOdcinki() = Pobrane.lista().filter { it.gotowy && it.dane.tekst("key") == film?.tekst("key") }.map { it.dane }.sortedWith(compareBy({ it.optInt("season") }, { it.optInt("episode") }))

    private fun nastepny() {
        val n = nastepneId()
        if (n.isEmpty()) return finish()
        zapisz()
        wczytaj(n)
    }

    private fun skonczony() {
        if (koniec) return
        koniec = true
        zapisz(true)
        val n = nastepneId()
        if (n.isEmpty()) finish() else wczytaj(n)
    }

    private fun odcinki() {
        val nr = ladowanie
        fun lista(l: List<JSONObject>) {
            if (nr != ladowanie || isFinishing) return
            pokazMenu("Odcinki", l.distinctBy { it.optInt("season") to it.optInt("episode") }.map { f ->
                Pozycja(podpisOdcinka(f), f.getString("id") == id) { if (f.getString("id") != id) { zapisz(); wczytaj(f.getString("id")) } }
            })
        }
        wTle({ Siec.pytaj("/api/pozycja", "key" to film!!.tekst("key"), limit = 5000).lista("files") }, { lista(pobraneOdcinki()) }) { lista(it.filter { f -> f.optBoolean("there", true) }) }
    }

    // ---------- menu ----------
    private fun pokazMenu(t: String, l: List<Pozycja>, uwaga: String = "") {
        okno?.dismiss()
        if (!isFinishing) okno = menu(t, l, uwaga) { pokaz() }
    }

    private fun nazwaSciezki(o: JSONObject) = listOf(o.tekst("name").ifEmpty { "Nieznany język" }.replaceFirstChar { it.uppercase() }, o.tekst("info"), o.tekst("title"), if (o.optBoolean("forced")) "wymuszone" else "").filter { it.isNotEmpty() }.joinToString(", ")

    private fun menuDzwieku() {
        val o = film ?: return
        pokazMenu("Dźwięk", o.lista("audio").map { a ->
            Pozycja(nazwaSciezki(a), a.optInt("i") == audio) {
                val t = teraz()
                audio = a.optInt("i")
                ustawienia.edit().putString("dzwiek", a.tekst("lang")).putString("dzwiekTytul", o.tekst("key")).apply()
                if (strumien) ruszaj(t) else gracz?.let { wybierzSciezki(it.currentTracks) }
            }
        })
    }

    private fun menuNapisow() {
        val o = film ?: return
        val dostepne = o.lista("subs").filter { it.optBoolean("ok") || lokalny == null || lokalny?.q == -1 }
        fun wybierz(s: JSONObject?) {
            napisy = s?.tekst("i") ?: ""
            opoznienie(o.optJSONObject("delays")?.optDouble(napisy, 0.0) ?: 0.0)
            // obcy język wzięty z braku polskiego nie może zostać, gdy w następnym odcinku polskie już są
            val zBraku = s != null && s.tekst("lang") != o.tekst("lang").ifEmpty { "pl" } && dostepne.none { it.tekst("lang") == o.tekst("lang").ifEmpty { "pl" } && !it.optBoolean("forced") }
            ustawienia.edit().putString("napisyTytul", o.tekst("key")).putString("napisyJezyk", if (s == null) "off" else if (zBraku) "auto" else s.tekst("lang").ifEmpty { "auto" }).apply()
            gracz?.let { wybierzSciezki(it.currentTracks) }
        }
        pokazMenu("Napisy", listOf(Pozycja("Wyłączone", napisy.isEmpty()) { wybierz(null) }) + dostepne.map { s -> Pozycja(nazwaSciezki(s), s.tekst("i") == napisy) { wybierz(s) } } +
            (if (napisy.isEmpty()) emptyList() else listOf(Pozycja("Przesuń napisy…") { menuPrzesuniecia() })) + Pozycja("Wielkość napisów…") { menuWielkosci() })
    }

    private fun menuPrzesuniecia() {
        fun przesun(o_ile: Double) {
            val s = ((opoznienieUs / 1e6 + o_ile).coerceIn(-60.0, 60.0) * 10).let { Math.round(it) / 10.0 }
            opoznienie(s)
            film?.let { f -> f.put("delays", (f.optJSONObject("delays") ?: JSONObject()).put(napisy, s)) }
            if (lokalny != null) Pobrane.zmiana()
            naSrodku("Napisy ${if (s > 0) "+" else ""}${"%.1f".format(s).replace('.', ',')} s")
            val dane = JSONObject().put("id", id).put("s", if (napisy.endsWith("e")) napisy.drop(1).dropLast(1) else napisy).put("delay", s)
            if (lokalny?.q ?: -1 < 0) wTle({ Siec.wyslij("/api/przesuniecie", dane) })
        }
        pokazMenu("Przesuń napisy", listOf(-1.0 to "Wcześniej o 1 s", -.1 to "Wcześniej o 0,1 s", .1 to "Później o 0,1 s", 1.0 to "Później o 1 s").map { (x, t) -> Pozycja(t, zostaw = true) { przesun(x) } } + Pozycja("Gotowe") {},
            "Film gra dalej, więc od razu widać, czy napisy pasują.")
    }

    private fun menuWielkosci() = pokazMenu("Wielkość napisów", listOf(.8f to "Małe", 1f to "Zwykłe", 1.25f to "Duże", 1.5f to "Bardzo duże").map { (x, t) ->
        Pozycja(t, ustawienia.getFloat("napisy", 1f) == x) { ustawienia.edit().putFloat("napisy", x).apply(); wygladNapisow() }
    })

    private fun menuJakosci() {
        val o = film ?: return
        val l = o.optJSONArray("qualities")?.let { q -> (0 until q.length()).map { q.getInt(it) } }.orEmpty().filter { it < o.optInt("height") }
        fun ustaw(q: Int) {
            val t = teraz()
            jakosc = q
            strumien = q > 0
            h264 = false
            ustawienia.edit().putInt("jakosc", q).apply()
            ruszaj(t)
        }
        pokazMenu("Jakość", listOf(Pozycja("Oryginał, ${o.optInt("height")}p", jakosc == 0) { ustaw(0) }) + l.map { q -> Pozycja("${q}p", jakosc == q) { ustaw(q) } } +
            Pozycja("Pomijanie openingów: " + if (ustawienia.getBoolean("pomijaj", true)) "samo" else "przyciskiem") { ustawienia.edit().putBoolean("pomijaj", !ustawienia.getBoolean("pomijaj", true)).apply() },
            "Mniejsza jakość pomaga, gdy film się zacina przez słabe Wi-Fi. Obraz przelicza wtedy komputer.")
    }

    private fun blad(t: String) {
        kreci.visibility = View.GONE
        gracz?.pause()
        val miejsce = teraz()
        okno?.dismiss()
        if (isFinishing) return
        var ponow = false
        okno = menu("Nie mogę odtworzyć filmu", listOf(Pozycja("Spróbuj ponownie") { ponow = true; if (film != null) { zerwane = 0; ruszaj(miejsce) } else wczytaj(id) }, Pozycja("Wróć") {}), t) { if (!ponow) finish() }
    }

    // ---------- pilot ----------
    override fun dispatchKeyEvent(e: KeyEvent): Boolean {
        val k = e.keyCode
        val dol = e.action == KeyEvent.ACTION_DOWN
        val g = gracz
        when (k) {
            KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE, KeyEvent.KEYCODE_HEADSETHOOK -> { if (dol && e.repeatCount == 0) przelacz(); return true }
            KeyEvent.KEYCODE_MEDIA_PLAY -> { if (dol) g?.play(); return true }
            KeyEvent.KEYCODE_MEDIA_PAUSE -> { if (dol) { g?.pause(); pokaz() }; return true }
            KeyEvent.KEYCODE_MEDIA_STOP -> { if (dol) finish(); return true }
            KeyEvent.KEYCODE_MEDIA_FAST_FORWARD -> { if (dol) przesun(1, e.repeatCount); return true }
            KeyEvent.KEYCODE_MEDIA_REWIND -> { if (dol) przesun(-1, e.repeatCount); return true }
            KeyEvent.KEYCODE_MEDIA_NEXT -> { if (dol && e.repeatCount == 0 && nastepneId().isNotEmpty()) nastepny(); return true }
            KeyEvent.KEYCODE_CAPTIONS -> { if (dol && e.repeatCount == 0) menuNapisow(); return true }
            KeyEvent.KEYCODE_BACK -> if (widac() && film != null && g?.isPlaying == true) { if (!dol) schowaj(); return true }
        }
        val strzalka = k == KeyEvent.KEYCODE_DPAD_LEFT || k == KeyEvent.KEYCODE_DPAD_RIGHT
        val ok = k == KeyEvent.KEYCODE_DPAD_CENTER || k == KeyEvent.KEYCODE_ENTER
        if (strzalka && (!widac() || pasek.isFocused || currentFocus == null)) {
            if (dol) przesun(if (k == KeyEvent.KEYCODE_DPAD_RIGHT) 1 else -1, e.repeatCount)
            return true
        }
        if (ok && !dalej.isFocused && (!widac() || pasek.isFocused || currentFocus == null)) {
            if (dol && e.repeatCount == 0) {
                val gra = g?.isPlaying == true
                przelacz()
                if (gra) naSrodku("Pauza")
                pokaz()
            }
            return true
        }
        if (!widac() && (k == KeyEvent.KEYCODE_DPAD_UP || k == KeyEvent.KEYCODE_DPAD_DOWN || k == KeyEvent.KEYCODE_MENU)) {
            if (dol) pokaz()
            return true
        }
        if (dol && widac()) pokaz(false)
        return super.dispatchKeyEvent(e)
    }

    override fun onStop() {
        zapisz()
        Pobrane.ogladany = ""
        ladowanie++
        EKRAN.removeCallbacks(tik)
        EKRAN.removeCallbacks(chowaj)
        EKRAN.removeCallbacks(skocz)
        okno?.dismiss()
        zwolnij()
        super.onStop()
        finish()        // po powrocie z ekranu głównego film zaczyna się od zapisanego miejsca
    }
}
