package pl.komado.tv

import android.content.Context
import android.content.Intent
import android.content.pm.PackageInfo
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.core.content.FileProvider
import org.json.JSONObject
import java.io.File
import java.io.IOException
import java.net.HttpURLConnection

/** Nowa wersja aplikacji: przychodzi z internetu, a gdy się nie da, z komputera. Instaluje ją Android, po potwierdzeniu pilotem. */
object Aktualizacja {
    class Nowa(val plik: File, val kod: Int, val nazwa: String)

    private const val CO_ILE = 30 * 60_000L
    private var sprawdzono = 0L

    private fun pamiec(c: Context) = c.getSharedPreferences("aktualizacja", Context.MODE_PRIVATE)
    /** Do Androida 6 instalator czyta zwykły plik, więc musi on leżeć poza prywatnym folderem. */
    private fun folder(c: Context) = if (Build.VERSION.SDK_INT >= 24) File(c.filesDir, "aktualizacja") else File(c.externalCacheDir ?: c.cacheDir, "aktualizacja")

    @Suppress("DEPRECATION")
    private fun opis(c: Context, p: File): Nowa? {
        val i: PackageInfo = c.packageManager.getPackageArchiveInfo(p.path, 0) ?: return null
        return if (i.packageName == c.packageName && i.versionCode > BuildConfig.VERSION_CODE) Nowa(p, i.versionCode, i.versionName ?: "") else null
    }

    /** Pobrana i gotowa do instalacji. Pliki starsze od zainstalowanej wersji są usuwane. */
    private fun gotowa(c: Context): Nowa? {
        val l = folder(c).listFiles().orEmpty().associateWith { if (it.name.endsWith(".apk")) opis(c, it) else null }
        val n = l.values.filterNotNull().maxByOrNull { it.kod }
        l.keys.forEach { if (it != n?.plik) it.delete() }
        return n
    }

    /** Szuka nowej wersji najwyżej co pół godziny i pobiera ją, zanim cokolwiek pokaże. Komputer może być wyłączony. */
    fun sprawdz(c: Context, gotowe: (Nowa?) -> Unit) {
        if (sprawdzono > 0 && System.currentTimeMillis() - sprawdzono in 0 until CO_ILE) return
        sprawdzono = System.currentTimeMillis()
        val app = c.applicationContext
        wTle({
            val stara = gotowa(app)
            val mam = maxOf(BuildConfig.VERSION_CODE, stara?.kod ?: 0)
            zInternetu(app, mam) ?: zKomputera(app, mam) ?: stara
        }) { gotowe(it) }
    }

    private fun zInternetu(c: Context, mam: Int) = runCatching {
        val kod = JSONObject(Siec.tekst(BuildConfig.WYDANIA + "wersja.json", limit = 10000, podpis = false)).getInt("code")
        if (kod > mam) pobierz(c, kod, Siec.polaczenie(BuildConfig.WYDANIA + "Komado.apk", 60000, false)) else null
    }.onFailure { sprawdzono -= CO_ILE - 5 * 60_000L }.getOrNull()          // bez internetu kolejna próba za 5 minut

    /** Starsze Komado na komputerze nie zna tego pytania i odpowiada błędem. */
    private fun zKomputera(c: Context, mam: Int) = runCatching {
        val kod = if (Siec.polaczony) Siec.pytaj("/api/wersja", limit = 20000).optInt("code") else 0
        if (kod > mam) pobierz(c, kod, Siec.polaczenie(Siec.url("/komado.apk"), 90000)) else null
    }.getOrNull()

    private fun pobierz(c: Context, kod: Int, s: HttpURLConnection): Nowa? {
        val f = folder(c).apply { mkdirs() }
        val tmp = File(f, "nowa.tmp")
        val p = File(f, "Komado-$kod.apk")
        try {
            if (s.responseCode != 200) throw IOException("kod ${s.responseCode}")
            s.inputStream.use { we -> tmp.outputStream().use { we.copyTo(it) } }
        } finally {
            s.disconnect()
        }
        if (!tmp.renameTo(p)) throw IOException("Nie mogę zapisać aktualizacji")
        return gotowa(c)
    }

    /** Okienko pokazuje się raz dla każdej wersji. Potem zostaje przycisk u góry. */
    fun zapytaj(a: MainActivity, n: Nowa) {
        if (pamiec(a).getInt("pokazana", 0) == n.kod || !a.hasWindowFocus()) return
        pamiec(a).edit().putInt("pokazana", n.kod).apply()
        okno(a, n)
    }

    fun okno(a: MainActivity, n: Nowa) {
        a.menu("Nowa wersja Komado ${n.nazwa}", listOf(Pozycja("Zainstaluj") { zainstaluj(a, n) }, Pozycja("Później") {}),
            "Masz wersję ${BuildConfig.VERSION_NAME}. Połączenie z komputerem i pobrane filmy zostaną. Po instalacji wybierz „Otwórz”.")
    }

    private fun wolno(c: Context) = Build.VERSION.SDK_INT < 26 || c.packageManager.canRequestPackageInstalls()

    private fun zainstaluj(a: MainActivity, n: Nowa) {
        if (!wolno(a)) {
            a.menu("Pozwól Komado instalować aktualizacje", listOf(Pozycja("Otwórz ustawienia") { ustawienia(a) }, Pozycja("Anuluj") {}),
                "Dekoder wymaga tego raz. Włącz zgodę przy Komado i wróć tu przyciskiem „Wstecz”. Jeśli Android zamknie przy tym Komado, otwórz je jeszcze raz.")
            return
        }
        pamiec(a).edit().remove("czeka").apply()
        val uri = if (Build.VERSION.SDK_INT >= 24) FileProvider.getUriForFile(a, a.packageName + ".pliki", n.plik) else Uri.fromFile(n.plik)
        val i = Intent(Intent.ACTION_VIEW).setDataAndType(uri, "application/vnd.android.package-archive").addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
        if (!otworz(a, i)) a.komunikat("Nie da się zainstalować", "Ten dekoder nie pozwala aplikacji uruchomić instalatora. Zainstaluj nową wersję przez Downloader, tak jak pierwszą.")
    }

    private fun ustawienia(a: MainActivity) {
        pamiec(a).edit().putLong("czeka", System.currentTimeMillis()).apply()
        val moje = Uri.parse("package:" + a.packageName)
        // nie każdy dekoder ma wszystkie ekrany ustawień
        val proby = (if (Build.VERSION.SDK_INT >= 26) listOf(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, moje), Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES)) else emptyList()) +
            listOf(Intent(Settings.ACTION_SECURITY_SETTINGS), Intent(Settings.ACTION_SETTINGS))
        if (proby.none { otworz(a, it) }) a.komunikat("Otwórz ustawienia dekodera", "Poszukaj tam „Nieznane źródła” i włącz zgodę przy Komado.")
    }

    private fun otworz(a: MainActivity, i: Intent) = try {
        a.startActivity(i)
        true
    } catch (e: RuntimeException) {         // brak takiego ekranu albo zakaz jego otwierania
        false
    }

    /** Po powrocie z ustawień instalacja idzie dalej sama, także gdy Android zamknął w tym czasie aplikację. */
    fun wrocil(a: MainActivity) {
        val kiedy = pamiec(a).getLong("czeka", 0)
        if (kiedy == 0L) return
        if (System.currentTimeMillis() - kiedy !in 0 until 10 * 60_000L) return pamiec(a).edit().remove("czeka").apply()
        if (!wolno(a)) return
        pamiec(a).edit().remove("czeka").apply()
        wTle({ gotowa(a.applicationContext) }) { if (it != null && !a.isFinishing) zainstaluj(a, it) }
    }
}
