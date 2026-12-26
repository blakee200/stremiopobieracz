"""Komado na telewizory Samsung (Tizen): kod aplikacji, plik do instalacji, strumień dla odtwarzacza telewizora i napisy.

Zainstalowana paczka to tylko mała powłoka. Właściwy kod (samsung_strona.py) telewizor bierze przy każdym uruchomieniu
z GitHuba (tizen/app.json) albo z tego komputera, zależnie od tego, gdzie jest nowszy, więc instaluje się ją tylko raz.
Serwer, parowanie i biblioteka są wspólne z aplikacją na dekoder (dekoder.py).
"""
import io
import json
import struct
import tempfile
import zipfile

import odtwarzacz
import przesylanie
import samsung_strona as strona
import skrot


def wersja():
    return {"numer": strona.NUMER, "wersja": strona.WERSJA, "powloka": strona.POWLOKA}


def aplikacja():
    return {**wersja(), "js": strona.JS, "css": strona.CSS}


def ikona():
    """Największy obrazek z ikony programu (w środku .ico to zwykły PNG)."""
    b = skrot.IKONA
    ile = struct.unpack("<3H", b[:6])[2]
    wpisy = [struct.unpack("<4B2H2I", b[6 + 16 * n:22 + 16 * n]) for n in range(ile)]
    _, *_, dl, od = max(wpisy, key=lambda w: w[0] or 256)
    return b[od:od + dl]


def paczka():
    """Komado.wgt do wgrania na telewizor. Podpisuje ją dopiero program instalujący, certyfikatem dla tego telewizora."""
    bufor = io.BytesIO()
    with zipfile.ZipFile(bufor, "w", zipfile.ZIP_DEFLATED) as z:
        for nazwa, tresc in (("config.xml", strona.CONFIG), ("index.html", strona.INDEX), ("start.js", strona.START),
                             ("app.js", strona.JS), ("app.css", strona.CSS), ("wersja.js", f"window.WBUDOWANA={strona.NUMER};"), ("icon.png", ikona())):
            z.writestr(zipfile.ZipInfo(nazwa, (2026, 1, 1, 0, 0, 0)), tresc, zipfile.ZIP_DEFLATED)
    return bufor.getvalue()


def co_zna(s):
    """Czy telewizor odtworzy oryginał: obraz i każda ścieżka dźwięku osobno. DTS, TrueHD i FLAC musi przeliczyć komputer."""
    o = odtwarzacz.sonda(s)
    v = odtwarzacz.obraz(o) or {}
    rodzaj = "." + s.rsplit(".", 1)[-1].lower()
    return {"obraz": rodzaj in przesylanie.MIME and v.get("codec_name") in przesylanie.SAMSUNG_OBRAZ and not (v.get("codec_name") == "h264" and "10" in str(v.get("pix_fmt"))),
            "dzwiek": [a["index"] for a in o["streams"] if a.get("codec_type") == "audio" and a.get("codec_name") in przesylanie.SAMSUNG_DZWIEK]}


def strumien(s, od, dzwiek, h264, jakosc):
    """ffmpeg wysyłający film od podanej sekundy, z czasem od zera: oryginalny obraz z dźwiękiem Dolby Digital albo H.264.
    -> (proces, plik z błędami, typ)"""
    o, ff = odtwarzacz.sonda(s), odtwarzacz.programy()[0]
    v, a = odtwarzacz.obraz(o), przesylanie.sciezka_dzwieku(o, dzwiek)
    if not v:
        raise odtwarzacz.BladOdtwarzacza("W tym pliku nie ma obrazu.")
    szer, kbps, kbps_dzwieku = odtwarzacz.JAKOSCI.get(jakosc) or (1920, 0, 0)
    h264 = h264 or bool(kbps)
    zapas = .14 if od > 0 and not h264 else 0       # patrz przesylanie.strumien
    cmd = [ff, "-v", "error", "-nostdin"]
    if od > 0:
        cmd += [*(["-noaccurate_seek"] if zapas else []), "-ss", f"{od + zapas:.3f}"]
    cmd += ["-i", s, "-map", f"0:{v['index']}"]
    if a:
        kan = min(int(a.get("channels") or 2), 2 if kbps else 6)
        cmd += ["-map", f"0:{a['index']}", "-c:a", "ac3", "-ac", kan, "-ar", "48000", "-b:a", f"{kbps_dzwieku or (640 if kan > 2 else 256)}k",
                "-af", f"aresample=async=1000:first_pts={round(-zapas * 48000)}"]
    cmd += ["-vf", odtwarzacz.filtr_obrazu(ff, v, szer), "-c:v", *odtwarzacz.koder(ff, kbps), "-g", "48"] if h264 else ["-c:v", "copy"]
    _, pojemnik, typ = przesylanie.pojemnik(v, "h264" if h264 else "kopia")
    cmd += ["-sn", "-dn", "-map_metadata", "-1", "-map_chapters", "-1", "-max_muxing_queue_size", "4096"]
    if pojemnik == "mpegts":        # bez tego ffmpeg zaczyna czas od 1,4 s i napisy byłyby przesunięte
        cmd += ["-muxdelay", "0", "-muxpreload", "0"]
    bledy = tempfile.TemporaryFile()
    return odtwarzacz.proces([*cmd, "-flush_packets", "1", "-f", pojemnik, "pipe:1"], stderr=bledy), bledy, "video/mp2t" if pojemnik == "mpegts" else typ


def napisy(s, ktore, od=0.0):
    """Kwestie po jednej, od razu gdy ffmpeg na nie trafi. Czas liczony od początku filmu."""
    proc, start = odtwarzacz.napisy_od(s, ktore, od)
    try:
        for linia in proc.stdout:
            k = odtwarzacz.kwestia(linia.decode("utf-8", "replace").rstrip("\r\n"), start)
            if k:
                yield json.dumps(k, ensure_ascii=False).encode() + b"\n"
        yield b'{"koniec":1}\n'
    finally:
        proc.kill()
        proc.stdout.close()
        proc.wait()


def dziennik(linie):
    """Kłopoty zgłoszone przez telewizor trafiają do dziennika aplikacji, bo na telewizorze nie da się ich podejrzeć."""
    for x in list(linie)[:40]:
        print("Samsung:", "".join(z if z.isprintable() else " " for z in str(x))[:400])
    return {}
