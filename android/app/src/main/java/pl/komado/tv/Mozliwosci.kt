package pl.komado.tv

import android.content.Context
import androidx.media3.common.AudioAttributes
import androidx.media3.common.Format
import androidx.media3.common.MimeTypes
import androidx.media3.common.util.UnstableApi
import androidx.media3.exoplayer.audio.AudioCapabilities
import androidx.media3.exoplayer.mediacodec.MediaCodecUtil
import org.json.JSONObject

/** Czy ten dekoder odtworzy plik bez przeliczania. Pytamy przed pobraniem, bo potem komputer może być wyłączony. */
@androidx.annotation.OptIn(UnstableApi::class)
object Mozliwosci {
    private val DZWIEK = mapOf("aac" to MimeTypes.AUDIO_AAC, "ac3" to MimeTypes.AUDIO_AC3, "eac3" to MimeTypes.AUDIO_E_AC3, "mp3" to MimeTypes.AUDIO_MPEG, "mp2" to MimeTypes.AUDIO_MPEG_L2,
        "flac" to MimeTypes.AUDIO_FLAC, "opus" to MimeTypes.AUDIO_OPUS, "vorbis" to MimeTypes.AUDIO_VORBIS, "dts" to MimeTypes.AUDIO_DTS, "truehd" to MimeTypes.AUDIO_TRUEHD)
    private val OBRAZ = mapOf("h264" to MimeTypes.VIDEO_H264, "hevc" to MimeTypes.VIDEO_H265, "av1" to MimeTypes.VIDEO_AV1, "vp9" to MimeTypes.VIDEO_VP9, "vp8" to MimeTypes.VIDEO_VP8,
        "mpeg4" to MimeTypes.VIDEO_MP4V, "mpeg2video" to MimeTypes.VIDEO_MPEG2)
    private val POJEMNIKI = setOf(".mkv", ".mp4", ".m4v", ".mov", ".webm", ".ts", ".avi")

    /** Ścieżka w języku wybranym w Ustawieniach na komputerze albo null. */
    fun wybranyDzwiek(film: JSONObject) = film.optInt("pref", -1).let { nr -> film.lista("audio").firstOrNull { nr >= 0 && it.optInt("i") == nr } }

    /** Ścieżka, która zagra bez pytania. */
    fun glownyDzwiek(film: JSONObject) = wybranyDzwiek(film) ?: film.lista("audio").let { l -> l.firstOrNull { it.optBoolean("main") } ?: l.firstOrNull() }

    fun dzwiek(c: Context, film: JSONObject): Boolean {
        val kodek = glownyDzwiek(film)?.optString("codec") ?: return true
        if (kodek.startsWith("pcm_")) return true
        val mime = DZWIEK[kodek] ?: return false
        if (runCatching { MediaCodecUtil.getDecoderInfos(mime, false, false).isNotEmpty() }.getOrDefault(false)) return true
        // dźwięk może iść nieprzeliczony do telewizora albo amplitunera
        val f = Format.Builder().setSampleMimeType(mime).setChannelCount(6).setSampleRate(48000).build()
        return AudioCapabilities.getCapabilities(c, AudioAttributes.DEFAULT, null).isPassthroughPlaybackSupported(f, AudioAttributes.DEFAULT)
    }

    fun obraz(film: JSONObject): Boolean {
        if (film.optString("ext") !in POJEMNIKI) return false
        val mime = OBRAZ[film.optString("video")] ?: return false
        val l = runCatching { MediaCodecUtil.getDecoderInfos(mime, false, false) }.getOrDefault(emptyList())
        if (film.optBoolean("bit10")) return when (mime) {
            // 10 bitów w H.264 nie zna prawie żaden dekoder, a w HEVC trzeba zapytać o profil Main 10
            MimeTypes.VIDEO_H264 -> false
            MimeTypes.VIDEO_H265 -> l.any { d -> d.profileLevels.any { it.profile == 2 || it.profile == 4096 } }
            else -> l.isNotEmpty()
        }
        return l.isNotEmpty()
    }
}
