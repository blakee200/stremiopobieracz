package pl.komado.tv

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import android.widget.ImageView
import java.io.File
import java.io.IOException
import java.security.MessageDigest
import java.util.concurrent.Executors

/** Plakaty i zdjęcia: z pamięci, z dysku dekodera, a na końcu z komputera albo z internetu. */
object Obrazy {
    private const val NAJWIECEJ = 80_000_000L
    private lateinit var folder: File
    private val watki = Executors.newFixedThreadPool(4)
    private val pamiec = object : LruCache<String, Bitmap>((Runtime.getRuntime().maxMemory() / 6).toInt()) {
        override fun sizeOf(k: String, b: Bitmap) = b.byteCount
    }

    fun otworz(c: Context) {
        folder = File(c.filesDir, "obrazy").apply { mkdirs() }
        watki.execute { sprzataj() }
    }

    private fun plik(url: String) = File(folder, MessageDigest.getInstance("SHA-1").digest(url.toByteArray()).joinToString("") { "%02x".format(it) })

    /** Wstawia obraz do [w]. [szer] to szerokość w pikselach; większy zostaje zmniejszony, żeby oszczędzać pamięć. */
    fun wstaw(w: ImageView, url: String, szer: Int, gotowe: (Boolean) -> Unit = {}) {
        w.tag = url
        val k = "$szer $url"
        val znany = pamiec.get(k)
        w.setImageBitmap(znany)
        if (znany != null || !url.startsWith("http")) return gotowe(znany != null)
        watki.execute {
            if (w.tag != url) return@execute        // karta pokazuje już inny film
            val b = runCatching { odczytaj(pobierz(url), szer) }.getOrNull()
            if (b != null) pamiec.put(k, b)
            EKRAN.post {
                if (w.tag == url) {
                    if (b != null) w.setImageBitmap(b)
                    gotowe(b != null)
                }
            }
        }
    }

    private fun odczytaj(p: File, szer: Int): Bitmap? {
        val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeFile(p.path, o)
        o.inSampleSize = 1
        while (o.outWidth / (o.inSampleSize * 2) >= szer) o.inSampleSize *= 2
        o.inJustDecodeBounds = false
        o.inPreferredConfig = Bitmap.Config.RGB_565
        return BitmapFactory.decodeFile(p.path, o)
    }

    /** Zapisuje obraz na dekoderze, jeśli go jeszcze nie ma. */
    fun pobierz(url: String): File {
        val p = plik(url)
        if (p.length() > 0) return p
        var skad = if (Siec.polaczony) Siec.url("/obraz", "u" to url) else url
        for (proba in 0..4) {
            val c = try {
                Siec.polaczenie(skad, 15000, skad != url && proba == 0).also { it.responseCode }
            } catch (e: IOException) {
                if (skad == url) throw e
                skad = url          // komputer wyłączony, ale internet może działać
                continue
            }
            try {
                if (c.responseCode in 300..399) {
                    skad = java.net.URL(java.net.URL(skad), c.getHeaderField("Location") ?: throw IOException()).toString()
                    continue
                }
                if (c.responseCode != 200) throw IOException("kod ${c.responseCode}")
                val tmp = File.createTempFile("obraz", ".tmp", folder)
                c.inputStream.use { we -> tmp.outputStream().use { we.copyTo(it) } }
                if (!tmp.renameTo(p)) throw IOException()
                return p
            } finally {
                c.disconnect()
            }
        }
        throw IOException("za dużo przekierowań")
    }

    /** Najstarsze znikają pierwsze, ale plakaty pobranych filmów zostają, bo bez internetu nie da się ich odzyskać. */
    private fun sprzataj() {
        val zostaw = Pobrane.lista().flatMap { listOf(it.dane.tekst("poster"), it.dane.tekst("background"), it.dane.optJSONObject("miniatura")?.tekst("thumb") ?: "") }.map { plik(it).name }.toSet()
        val l = folder.listFiles().orEmpty().sortedBy { it.lastModified() }
        var razem = l.sumOf { it.length() }
        for (f in l) {
            if (f.name.endsWith(".tmp")) f.delete()
            if (razem <= NAJWIECEJ) continue
            if (f.name !in zostaw) {
                razem -= f.length()
                f.delete()
            }
        }
    }
}
