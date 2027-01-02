"""Odtwarzacz w przeglądarce: strumień z pliku na dysku, napisy, miejsce przerwania oraz openingi i endingi.

Przeglądarka nie czyta MKV ani dźwięku AC3/DTS, więc ffmpeg na bieżąco przepakowuje plik do MP4. Obraz zostaje bez zmian,
chyba że przeglądarka nie zna jego formatu. Nic nie zapisuje się na dysku, a oryginał jest tylko czytany.
"""
import contextlib
import json
import os
import random
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
from collections import OrderedDict
from pathlib import Path

import biblioteka
import napisy
import piosenki
import znaki

LOCK = threading.RLock()
DANE = {"pozycje": {}, "segmenty": {}, "przesuniecia": {}}
# pozycje:  ścieżka -> {"pos", "dur", "at", "done"}: gdzie przerwano i czy obejrzane do końca
# segmenty: ścieżka -> {"size", "mtime", "ile", "op", "ed"}: czas openingu i endingu; ile = z iloma odcinkami można było porównać
PO_OBEJRZENIU = []          # funkcje (nazwa(ścieżka), długość w sekundach) wołane, gdy coś obejrzano do końca
STAN = {"plik": None, "koder": None, "filtry": None}
SONDY = OrderedDict()       # (ścieżka, rozmiar, data) -> wynik ffprobe
ZAPAS = 10                  # sekundy dodane do czasów w strumieniu, żeby pierwsze klatki nie miały ujemnych
TEKSTOWE = {"subrip", "ass", "ssa", "mov_text", "webvtt", "text"}
HDR = {"smpte2084", "arib-std-b67"}
# mniejsza jakość do oglądania przez słabsze łącze: wysokość -> (szerokość, obraz kb/s, dźwięk kb/s)
JAKOSCI = {1080: (1920, 5000, 160), 720: (1280, 2500, 128), 480: (854, 1200, 96), 360: (640, 600, 96)}


jezyki_audio = lambda rodzaj: []            # aplikacja podstawia tu wybrane języki dźwięku, od najważniejszego
po_obejrzeniu = lambda sciezka: None       # aplikacja podstawia tu zapis na połączonych kontach


class BladOdtwarzacza(Exception):
    """Komunikat dla użytkownika."""


def otworz(plik):
    with LOCK:
        STAN["plik"] = Path(plik)
        for v in DANE.values():
            v.clear()
        try:
            d = json.loads(STAN["plik"].read_text("utf-8"))
            for k, v in DANE.items():
                v.update({s: x for s, x in (d.get(k) or {}).items() if isinstance(x, dict)})
        except (OSError, ValueError, AttributeError, TypeError):
            pass


def zapisz():
    with LOCK:
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(DANE, ensure_ascii=False), "utf-8")
        os.replace(tmp, STAN["plik"])


# ---------- ffmpeg ----------
def programy():
    """-> (ffmpeg, ffprobe) albo None, gdy trzeba je dopiero zainstalować"""
    if not biblioteka.ffprobe():
        return None
    return napisy.ffmpeg()


def proces(cmd, **k):
    return subprocess.Popen([str(c) for c in cmd], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), **k)


def wynik(cmd, limit=300):
    """-> wyjście programu; przy błędzie albo przekroczeniu czasu puste"""
    p = proces(cmd, stderr=subprocess.DEVNULL)
    try:
        return p.communicate(timeout=limit)[0]
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        return b""


def sonda(sciezka):
    st = os.stat(sciezka)
    k = (sciezka, st.st_size, st.st_mtime)
    with LOCK:
        if k in SONDY:
            SONDY.move_to_end(k)
            return SONDY[k]
    try:
        o = json.loads(wynik([programy()[1], "-v", "error", "-show_streams", "-show_format", "-show_chapters", "-of", "json", sciezka], 60) or b"{}")
    except ValueError:
        o = {}
    if not o.get("streams"):
        raise BladOdtwarzacza("Nie umiem odczytać tego pliku. Może być uszkodzony albo niedokończony.")
    with LOCK:
        SONDY[k] = o
        while len(SONDY) > 50:
            SONDY.popitem(last=False)
    return o


def liczba(x):
    try:
        return float(x or 0)
    except ValueError:
        return 0.0


def dlugosc(o):
    return liczba((o.get("format") or {}).get("duration"))


def poczatek(o):
    return liczba((o.get("format") or {}).get("start_time"))


def obraz(o):
    return next((s for s in o["streams"] if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")), None)


def kodek(v):
    """Nazwa formatu obrazu, o którą strona pyta przeglądarkę. Pusta = na pewno trzeba przekodować."""
    nazwa, profil, poziom = v.get("codec_name"), str(v.get("profile") or ""), int(v.get("level") or 0)
    dziesiec = "10" in str(v.get("pix_fmt"))
    if nazwa == "h264":
        p = {"Baseline": "4200", "Constrained Baseline": "42e0", "Main": "4d00", "High": "6400", "High 10": "6e00"}.get(profil)
        return f"avc1.{p}{max(poziom, 10):02x}" if p else ""
    if nazwa == "hevc":
        return f"hvc1.{'2.4' if dziesiec else '1.6'}.L{max(poziom, 30)}.B0" if profil in ("Main", "Main 10") else ""
    if nazwa == "av1":
        return f"av01.0.{min(max(poziom, 0), 23):02d}M.{'10' if dziesiec else '08'}"
    if nazwa == "vp9":
        return f"vp09.{'02' if dziesiec else '00'}.{poziom if poziom > 0 else 41}.{'10' if dziesiec else '08'}"
    return ""


def wysokosc(v):
    """Rozdzielczość w potocznej nazwie; film panoramiczny 1920x800 to nadal 1080p."""
    s, w = int(v.get("width") or 0), int(v.get("height") or 0)
    return next((q for q, a, b in ((2160, 3000, 1700), (1440, 2200, 1300), (1080, 1700, 900), (720, 1100, 650), (480, 750, 420)) if s >= a or w >= b), 360)


DODATKOWA = re.compile(r"(?i)comment|komentarz|audiodeskrypcja|descri")


oryginalne = lambda sciezka: []             # aplikacja: języki, w których powstał film


def ulubiony(sciezka, dzwiek):
    """Numer ścieżki w pierwszym z wybranych języków, który jest w pliku, albo -1. Bez wyboru: w oryginalnym. Komentarz twórców tylko z braku innej."""
    wybrane = jezyki_audio(biblioteka.rodzaj(sciezka))
    for j in [*wybrane, *(oryginalne(sciezka) if len(dzwiek) > 1 else [])]:
        pasuja = [a for a in dzwiek if a["lang"] == j]
        if pasuja:
            return min(pasuja, key=lambda a: (bool(DODATKOWA.search(a["title"])), not a["main"]))["i"]
    return -1


def opis(o, sciezka):
    """Ścieżki dźwięku i napisów do wyboru na stronie."""
    def tagi(s):
        return {k.lower(): str(v) for k, v in (s.get("tags") or {}).items()}

    def kod(s):
        k = tagi(s).get("language", "").lower()
        k = biblioteka.KODY.get(k, k)
        return "" if k == "und" else k

    v, dzwiek, sub = obraz(o), [], []
    if not v:
        raise BladOdtwarzacza("W tym pliku nie ma obrazu.")
    for s in o["streams"]:
        d = s.get("disposition") or {}
        if s.get("codec_type") == "audio":
            kan = int(s.get("channels") or 2)
            dzwiek.append({"i": s["index"], "lang": kod(s), "name": biblioteka.jezyk(s), "title": tagi(s).get("title", ""), "main": bool(d.get("default")),
                           "info": f"{str(s.get('codec_name') or '').upper()} {'mono' if kan == 1 else 'stereo' if kan == 2 else f'{kan - 1}.1' if kan in (6, 8) else kan}"})
        elif s.get("codec_type") == "subtitle":
            t = tagi(s).get("title", "")
            sub.append({"i": str(s["index"]), "lang": kod(s), "name": biblioteka.jezyk(s), "title": t, "main": bool(d.get("default")), "ok": s.get("codec_name") in TEKSTOWE,
                        "forced": bool(d.get("forced") or re.search(r"(?i)forced|wymuszone|signs", t))})
    for nr, p in enumerate(obok(sciezka)):
        k = p.suffixes[-2][1:].lower() if len(p.suffixes) > 1 else ""
        k = biblioteka.KODY.get(k, k)
        k = k if k in biblioteka.JEZYKI else ""
        sub.append({"i": f"x{nr}", "lang": k, "name": biblioteka.JEZYKI.get(k, ""), "title": "osobny plik", "main": False, "ok": True, "forced": False})
    return {"dur": dlugosc(o), "offset": poczatek(o) + ZAPAS, "codec": kodek(v), "height": wysokosc(v),
            "rate": round(liczba((o.get("format") or {}).get("bit_rate")) / 1000), "rates": {h: b + d for h, (_, b, d) in JAKOSCI.items()},
            "audio": dzwiek, "pref": ulubiony(sciezka, dzwiek), "subs": sub}


def obok(sciezka):
    p = Path(sciezka)
    try:
        return sorted(x for x in p.parent.iterdir() if x.suffix.lower() in (".srt", ".ass", ".ssa", ".vtt") and x.name.startswith(p.stem + "."))
    except OSError:
        return []


KODERY = ("h264_videotoolbox",) if sys.platform == "darwin" else ("h264_nvenc", "h264_qsv", "h264_amf")


def koder(ff, kbps=0):
    """Karta graficzna, jeśli umie, a jeśli nie, procesor. Sprawdzamy raz, krótką próbą. kbps = górna granica transferu"""
    if not STAN["koder"]:
        for k in KODERY:
            p = proces([ff, "-v", "error", "-f", "lavfi", "-i", "color=s=640x360:r=24:d=0.3", "-c:v", k, "-f", "null", "-"], stderr=subprocess.DEVNULL)
            try:
                p.communicate(timeout=20)
            except subprocess.TimeoutExpired:
                p.kill()
                p.communicate()
            if p.returncode == 0:
                STAN["koder"] = k
                break
        else:
            STAN["koder"] = "libx264"
    granica = ["-maxrate", f"{kbps or 12000}k", "-bufsize", f"{2 * (kbps or 12000)}k"]
    if STAN["koder"] == "libx264":
        return ["libx264", "-preset", "veryfast", "-crf", "23" if kbps else "21", *granica]
    return [STAN["koder"], "-b:v", f"{kbps * 85 // 100 or 8000}k", *granica]


def filtr_obrazu(ff, v, szer=1920):
    f = ["yadif=deint=interlaced", f"scale='min({szer},iw)':-2"]
    if v.get("color_transfer") in HDR:
        if STAN["filtry"] is None:
            STAN["filtry"] = wynik([ff, "-v", "error", "-filters"], 30).decode("utf-8", "replace")
        if " zscale " in STAN["filtry"]:        # bez tego obraz HDR byłby szary
            f.append("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv")
    return ",".join([*f, "format=yuv420p"])


def film(sciezka, od, dzwiek, przekoduj, jakosc=0):
    """Uruchamia ffmpeg, który od podanej sekundy wysyła MP4 w kawałkach. -> (proces, plik z błędami)"""
    o, ff = sonda(sciezka), programy()[0]
    v = obraz(o)
    if not v:
        raise BladOdtwarzacza("W tym pliku nie ma obrazu.")
    a = next((s for s in o["streams"] if s["index"] == dzwiek and s.get("codec_type") == "audio"), None)
    szer, kbps, kbps_dzwieku = JAKOSCI.get(jakosc) or (1920, 0, 0)
    przekoduj = przekoduj or bool(kbps)
    kanaly = min(int((a or {}).get("channels") or 2), 2 if kbps else 6)
    cmd = [ff, "-v", "error", "-nostdin"]
    if od > 0:
        cmd += [*([] if przekoduj else ["-noaccurate_seek"]), "-ss", f"{od:.3f}"]       # bez przekodowania zaczynamy od klatki kluczowej
    cmd += ["-copyts", "-i", sciezka, "-map", f"0:{v['index']}"]
    if a:
        cmd += ["-map", f"0:{a['index']}", "-c:a", "aac", "-ac", kanaly, "-ar", "48000",
                "-b:a", f"{kbps_dzwieku or (384 if kanaly > 2 else 192)}k", "-af", "aresample=async=1000"]
    if przekoduj:
        cmd += ["-vf", filtr_obrazu(ff, v, szer), "-c:v", *koder(ff, kbps), "-g", "48"]
    else:
        cmd += ["-c:v", "copy", *(["-tag:v", "hvc1"] if v.get("codec_name") == "hevc" else [])]
    cmd += ["-sn", "-dn", "-map_metadata", "-1", "-map_chapters", "-1", "-output_ts_offset", ZAPAS, "-max_muxing_queue_size", "4096",
            "-avoid_negative_ts", "disabled", "-use_editlist", "0", "-frag_duration", "1000000",
            "-movflags", "+frag_keyframe+empty_moov+default_base_moof+frag_discont", "-f", "mp4", "pipe:1"]
    bledy = tempfile.TemporaryFile()
    return proces(cmd, stderr=bledy), bledy


STRUMIENIE = {}             # karta przeglądarki -> (ffmpeg, połączenie)


def jeden_strumien(karta, p, polaczenie):
    """Po zerwaniu sieci stary strumień potrafi wisieć minutami i trzymać ffmpeg, a z nim kartę graficzną.
    Karta ogląda jeden film naraz, więc nowy strumień zamyka poprzedni."""
    if not karta:
        return
    with LOCK:
        stary = STRUMIENIE.get(karta)
        STRUMIENIE[karta] = (p, polaczenie)
    if stary:
        stary[0].kill()
        try:
            stary[1].shutdown(socket.SHUT_RDWR)
        except OSError:         # już zamknięte
            pass


def koniec_strumienia(p):
    """-> czy ten strumień zastąpił nowszy"""
    with LOCK:
        for k, x in STRUMIENIE.items():
            if x[0] is p:
                del STRUMIENIE[k]
                return False
    return True


def zglos_bledy(b):
    """Kłopoty z oglądaniem trafiają do dziennika aplikacji. Kody opisuje docs/instrukcja.md."""
    czysty = lambda x, n: re.sub(r"\s+", " ", str(x or ""))[:n]
    sekundy = lambda x: x if isinstance(x, (int, float)) and 0 <= x < 1e15 else 0      # nan też odpada
    bledy = b.get("bledy")
    for x in (bledy if isinstance(bledy, list) else [])[:20]:
        if isinstance(x, dict):     # zegar laptopa może się różnić, więc liczy się tylko, ile temu
            kiedy = time.time() - min(max(0.0, (sekundy(b.get("teraz")) - sekundy(x.get("czas"))) / 1000), 86400)
            print(f"Odtwarzacz, kod {czysty(x.get('kod'), 4)}, {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(kiedy))},",
                  f"{Path(czysty(x.get('plik'), 500).replace(chr(92), '/')).name}, {sekundy(x.get('pos')) // 60:.0f}:{sekundy(x.get('pos')) % 60:02.0f}, {czysty(x.get('jakosc'), 12)}: {czysty(x.get('opis'), 300)}")


def klatka(sciezka, t):
    """Jedna klatka z oryginalnego pliku jako PNG w pełnej rozdzielczości, bez napisów. t = czas tej klatki, liczony jak na pasku odtwarzacza."""
    v = obraz(sonda(sciezka))
    if not v:
        raise BladOdtwarzacza("W tym pliku nie ma obrazu.")
    ff = programy()[0]
    a, _, b = str(v.get("avg_frame_rate") or "").partition("/")
    klatki = liczba(a) / (liczba(b) or 1)
    od = max(0.0, t - (.5 / klatki if klatki > 0 else .01))      # pół klatki zapasu na zaokrąglenia czasu
    f = filtr_obrazu(ff, v, 99999).removesuffix(",format=yuv420p")
    # bez opisu kolorów ffmpeg liczy jak dla SD, a przeglądarka dla HD przyjmuje BT.709
    nieznane = v.get("color_space") in (None, "unknown") and int(v.get("height") or 0) >= 720
    f += f",scale='trunc(iw*if(sar,sar,1)/2)*2':ih{':in_color_matrix=bt709' if nieznane else ''},format=rgb24"
    b = wynik([ff, "-v", "error", "-nostdin", "-ss", f"{od:.3f}", "-i", sciezka, "-map", f"0:{v['index']}", "-frames:v", "1", "-vf", f,
               "-c:v", "png", "-f", "image2pipe", "pipe:1"], 60)
    if not b:
        raise BladOdtwarzacza("Nie udało się odczytać tej klatki.")
    return b


# ---------- napisy ----------
def czas(t):
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def kwestia(linia, start=0.0):
    """Linia „Dialogue: …” -> {"s", "e", "t", "top"} albo None, gdy to rysunek lub pusty tekst."""
    if not linia.startswith("Dialogue:"):
        return None
    pola = linia[9:].strip().split(",", 9)
    if len(pola) < 10:
        return None
    surowy = pola[9]
    tekst = re.sub(r"\{[^}]*\\p[1-9][^}]*\}.*?(?=\{[^}]*\\p0[^}]*\}|$)", "", surowy)
    tekst = re.sub(r"\{[^}]*\}", "", tekst).replace("\\N", "\n").replace("\\n", "\n").replace("\\h", " ")
    tekst = piosenki.pionowy(re.sub(r"</?(?:i|b|u|s|font)\b[^>]*>", "", tekst))
    tekst = "\n".join(x.strip() for x in tekst.split("\n") if x.strip())
    try:
        s, e = czas(pola[1]) - start, czas(pola[2]) - start
    except ValueError:
        return None
    if e <= s or e - s >= znaki.WISI_S:     # napis wiszący na ekranie całymi minutami to podpis grupy
        return None
    tekst = "\n".join(znaki.wiersze(tekst.split("\n"), s < znaki.SKRAJ_S)[0])
    if not tekst:
        return None
    return {"s": round(s, 2), "e": round(e, 2), "t": tekst, "top": bool(re.search(r"\\an?[789](?!\d)|\\pos|\\move", surowy))}


def w_piosence(k, seg):
    """Czy ta kwestia leci podczas openingu albo endingu."""
    return any(s and s[0] - .5 <= (k["s"] + k["e"]) / 2 <= s[1] + .5 for s in (seg.get("op"), seg.get("ed")))


def kwestie(linie, start=0.0, sciezka=None):
    """Słowa piosenek mają "top", żeby nie mieszały się z dialogami. "p" = to może być piosenka, jeśli trwa wtedy opening albo ending;
    gdy jego czas jest już znany (sciezka), "top" jest od razu, a strona i telewizor sprawdzają to jeszcze raz u siebie.
    Wiersze pliku ASS po kolei -> kwestie jak z kwestia(), ale piosenki pocięte na litery są znowu całymi wierszami,
    a ten sam tekst w kilku warstwach (obrys, poświata) jest tylko raz."""
    s, byly, seg = piosenki.Sklejacz(), {}, sciezka and gotowe(sciezka) or {}
    nuty = []

    def rozdziel(x):
        if "t" in x:
            return [{"s": round(x["a"] - start, 2), "e": round(x["z"] - start, 2), "t": x["t"], "top": True}]
        k = kwestia(x["linia"], start)
        if not k:
            return []
        dialog, piosenka = piosenki.rozdziel(k["t"])
        if piosenka:
            nuty.append(1)
            return [{**k, "t": piosenka, "top": True}] + ([{**k, "t": dialog}] if dialog else [])
        if not k["top"]:
            # SRT nie ma stylów; gdy piosenki są w nim oznaczone nutami, reszta to na pewno dialogi
            zwykly = nuty if s.wys == 288 and x["styl"] == "Default" else piosenki.DIALOG.search(x["styl"])
            if piosenki.styl_piosenki(x["styl"]):
                k["top"] = True
            elif not zwykly:
                k["p"] = 1
                k["top"] = w_piosence(k, seg)
        return [k]

    def oddaj(l):
        for k in (k for x in l for k in rozdziel(x)):
            bylo = byly.get((k["t"], k["top"]), -1e9)
            if k["e"] <= bylo + .05:
                continue
            if k["s"] < bylo:
                k["s"] = bylo
            byly[k["t"], k["top"]] = k["e"]
            yield k

    for linia in linie:
        linia = (linia.decode("utf-8", "replace") if isinstance(linia, bytes) else linia).rstrip("\r\n")
        if not linia.startswith("Dialogue:"):
            s.naglowek(linia)
            continue
        pola = linia[9:].strip().split(",", 9)
        try:
            k = {"a": czas(pola[1]), "z": czas(pola[2]), "styl": pola[3].strip(), "s": pola[9], "linia": linia}
        except (ValueError, IndexError):
            continue
        yield from oddaj(s.dodaj(k))
    yield from oddaj(s.koniec())


def napisy_od(sciezka, ktore, od):
    """Uruchamia ffmpeg, który wypisuje napisy od podanej sekundy. -> (proces, przesunięcie czasu)"""
    ff, o = programy()[0], sonda(sciezka)
    wspolne = ["-c:s", "ass", "-flush_packets", "1", "-f", "ass", "-ignore_readorder", "1", "pipe:1"]
    if ktore.startswith("x"):
        pliki = obok(sciezka)
        if not ktore[1:].isdigit() or int(ktore[1:]) >= len(pliki):
            raise BladOdtwarzacza("Nie widzę już tego pliku z napisami.")
        p = pliki[int(ktore[1:])]
        surowe = p.read_bytes()
        znaki = []
        if surowe[:2] not in (b"\xff\xfe", b"\xfe\xff"):        # UTF-16 ffmpeg rozpoznaje sam
            try:
                surowe.decode("utf-8")
            except UnicodeDecodeError:
                znaki = ["-sub_charenc", "CP1250"]
        return proces([ff, "-v", "error", "-nostdin", *znaki, "-i", p, "-map", "0:s:0", *wspolne], stderr=subprocess.DEVNULL), 0.0
    if not any(str(s["index"]) == ktore and s.get("codec_name") in TEKSTOWE for s in o["streams"]):
        raise BladOdtwarzacza("Tych napisów nie da się pokazać, bo są zapisane jako obrazki.")
    skad = ["-ss", f"{od:.3f}"] if od > 0 else []
    return proces([ff, "-v", "error", "-nostdin", *skad, "-copyts", "-i", sciezka, "-map", f"0:{ktore}", *wspolne], stderr=subprocess.DEVNULL), poczatek(o)


# ---------- co po czym ----------
def odcinki(sciezka):
    """Pobrane odcinki tego samego serialu po kolei, bez powtórek. -> [(sezon, odcinek, ścieżka)]"""
    with biblioteka.LOCK:
        w = biblioteka.DANE["pliki"].get(sciezka)
        if not w or w["kind"] != "series":
            return []
        pliki = next((p for p in biblioteka.grupy().values() if any(s == sciezka for s, _ in p)), [])
        lista = sorted((*biblioteka.miejsce(x), s) for s, x in pliki if None not in biblioteka.miejsce(x))
        moje = biblioteka.miejsce(w)
    out = {}
    for sezon, nr, s in lista:
        if (sezon, nr) == moje:
            s = sciezka
        elif not os.path.exists(s):
            continue
        out.setdefault((sezon, nr), s)
    return [(*k, s) for k, s in out.items()]


def nastepny(sciezka):
    l = odcinki(sciezka)
    i = next((i for i, x in enumerate(l) if x[2] == sciezka), None)
    if i is None or i + 1 >= len(l) or l[i][0] == 0 and l[i + 1][0] != 0:      # po odcinku specjalnym nie zaczynamy sezonu od nowa
        return None
    return l[i + 1][2]


def nazwa(sciezka):
    """-> co to jest: tytuł, plakat, sezon, odcinek i klucz pozycji w bibliotece"""
    with biblioteka.LOCK:
        w = biblioteka.DANE["pliki"].get(sciezka)
        if not w:
            return None
        vid = biblioteka.numer(w)
        o = biblioteka.DANE["opisy"].get(vid) or {}
        s, e = biblioteka.miejsce(w)
        tytul = next((n for a, b, n, _ in o.get("episodes", []) if (a, b) == (s, e)), "") if w["kind"] == "series" else ""
        return {"path": sciezka, "id": vid, "key": f"{w['kind']}|{vid}" if vid else biblioteka.klucz(w["kind"], w["title"], w["year"]), "kind": w["kind"],
                "name": o.get("name") or w["title"], "year": str(o.get("year") or w["year"] or "")[:4], "poster": o.get("poster", ""), "background": o.get("background", ""), "season": s, "episode": e, "title": tytul}


# ---------- ręczne przesunięcie napisów ----------
def znak_napisow(sciezka, ktore):
    """Rozmiar i data pliku, w którym są te napisy. Po ich podmianie albo poprawieniu stare przesunięcie już nie pasuje."""
    p = sciezka
    if ktore.startswith("x"):
        pliki = obok(sciezka)
        if not ktore[1:].isdigit() or int(ktore[1:]) >= len(pliki):
            return None
        p = pliki[int(ktore[1:])]
    try:
        st = os.stat(p)
    except OSError:
        return None
    return [st.st_size, st.st_mtime]


def przesuniecia(sciezka):
    """-> {napisy: sekundy}; dodatnie pokazują napisy później"""
    with LOCK:
        w = dict(DANE["przesuniecia"].get(sciezka) or {})
    return {k: x[0] for k, x in w.items() if x[1:] == znak_napisow(sciezka, k)}


def zapisz_przesuniecie(sciezka, ktore, ile):
    znak = znak_napisow(sciezka, ktore)
    if not ktore or not znak or not abs(ile) <= 60:
        return
    with LOCK:
        w = DANE["przesuniecia"].setdefault(sciezka, {})
        w.pop(ktore, None)
        if round(ile, 1):
            w[ktore] = [round(ile, 1), *znak]
        if not w:
            del DANE["przesuniecia"][sciezka]
        zapisz()


@contextlib.contextmanager
def te_same_czasy(sciezka):
    """Na czas podmiany pliku, w którym czasy zostają takie same: ręczne przesunięcia napisów i czasy openingu nadal pasują."""
    st, stare = os.stat(sciezka), przesuniecia(sciezka)
    yield
    nowe = os.stat(sciezka)
    with LOCK:
        for ktore, ile in stare.items():
            DANE["przesuniecia"][sciezka][ktore] = [ile, *(znak_napisow(sciezka, ktore) or [0, 0])]
        w = DANE["segmenty"].get(sciezka)
        if w and (w["size"], w["mtime"]) == (st.st_size, st.st_mtime):
            w.update(size=nowe.st_size, mtime=nowe.st_mtime)
        zapisz()


# ---------- gdzie przerwano ----------
def zapisz_pozycje(sciezka, pos, dur, koniec=False):
    if not (0 <= pos < 1e6 and 0 < dur < 1e6):
        return
    with LOCK:
        stara = DANE["pozycje"].get(sciezka) or {}
        koniec = koniec or pos > dur * .93
        DANE["pozycje"][sciezka] = {"pos": 0 if koniec else round(pos, 1), "dur": round(dur, 1), "at": time.time(), "done": koniec or stara.get("done", False),
                                    "end": koniec}
        zapisz()
    if koniec and not stara.get("end"):
        for f in PO_OBEJRZENIU:
            try:
                f(nazwa(sciezka), dur)
            except Exception as e:      # dodatki nie mogą zepsuć zapisania miejsca
                print("Po obejrzeniu:", repr(e))
        po_obejrzeniu(sciezka)


def nowsza(sciezka, temu):
    """Czy na komputerze jest nowsze miejsce niż to sprzed tylu sekund. Urządzenia bez połączenia przysyłają swoje później."""
    return (DANE["pozycje"].get(sciezka) or {}).get("at", 0) > time.time() - max(0.0, float(temu or 0)) + 2


def przenies(stara, nowa):
    """Plik ma nową ścieżkę, a miejsce oglądania, openingi i przesunięcie napisów zostają."""
    with LOCK:
        for v in DANE.values():
            if stara in v:
                v[nowa] = v.pop(stara)
        zapisz()


def pozycja(sciezka):
    with LOCK:
        p = DANE["pozycje"].get(sciezka) or {}
        return {"pos": p.get("pos", 0), "dur": p.get("dur", 0), "done": p.get("done", False)}


def oznacz(sciezki, tak, kiedy=None):
    """Ręczne „obejrzane” (tak) albo cofnięcie tego. Pomija pliki, które oglądano później niż kiedy.
    „Oglądaj dalej” przesuwa się tylko przy tytule, który już tam jest, i nigdy wstecz. -> [nazwa(ścieżka)] zmienionych plików"""
    kiedy, zmienione, nowe = kiedy or time.time(), [], []
    kolejnosc = lambda n: (n["season"] or 0, n["episode"] or 0)
    with LOCK:
        pliki = sorted((n for n in map(nazwa, dict.fromkeys(sciezki)) if n), key=kolejnosc)
        klucze, ostatnio = {n["key"] for n in pliki}, {}
        for s, p in DANE["pozycje"].items():
            n = nazwa(s) if p.get("at") else None
            if n and n["key"] in klucze and p["at"] > ostatnio.get(n["key"], (0,))[0]:
                ostatnio[n["key"]] = p["at"], n
        for i, n in enumerate(pliki):
            stara = DANE["pozycje"].get(n["path"]) or {}
            if stara.get("at", 0) > kiedy + 2:
                continue
            at, teraz = stara.get("at", 0), (ostatnio.get(n["key"]) or (0, None))[1]
            if tak and teraz and bool(teraz["season"]) == bool(n["season"]) and kolejnosc(n) >= kolejnosc(teraz):
                at = kiedy + i / 1000
            elif not tak and n["kind"] == "movie":      # cofnięcie nie wstawia filmu do „Oglądaj dalej”
                at = 0
            DANE["pozycje"][n["path"]] = {"pos": 0, "dur": stara.get("dur", 0), "at": at, "done": tak, "end": tak}
            zmienione.append(n)
            if tak and not stara.get("done"):
                nowe.append((n, stara.get("dur") or (biblioteka.DANE["pliki"].get(n["path"]) or {}).get("minutes", 0) * 60))
        zapisz()
    for n, dur in nowe:
        for f in PO_OBEJRZENIU:
            try:
                f(n, dur)
            except Exception as e:
                print("Po oznaczeniu:", repr(e))
    return zmienione


def obejrzane():
    """-> {klucz pozycji w bibliotece: [(sezon, odcinek)]}, co obejrzano w Komado albo oznaczono ręcznie"""
    with LOCK:
        lista = [nazwa(s) for s, p in DANE["pozycje"].items() if p.get("done")]
    out = {}
    for n in filter(None, lista):
        out.setdefault(n["key"], set()).add((n["season"], n["episode"]))
    return {k: sorted(v, key=str) for k, v in out.items()}


def zapomnij(klucz):
    """Usuwa tytuł z „Ostatnio oglądane”. Oznaczenie „obejrzany” zostaje."""
    with LOCK:
        for s, p in DANE["pozycje"].items():
            n = nazwa(s)
            if n and n["key"] == klucz:
                p.update(pos=0, at=0)
        zapisz()


def ostatnie(ile=12):
    """Od ostatnio oglądanych: przerwane filmy i odcinki, a po skończonym odcinku następny. Każdy tytuł raz."""
    with LOCK:
        lista = sorted(((p.get("at", 0), s, dict(p)) for s, p in DANE["pozycje"].items() if p.get("at")), reverse=True)
    out, byly = [], set()
    for _, s, p in lista:
        n = nazwa(s)
        if not n or n["key"] in byly:
            continue
        byly.add(n["key"])
        if p.get("end"):
            dalej = nastepny(s)
            if not dalej:
                continue
            n, q = nazwa(dalej), pozycja(dalej)
            if not n:
                continue
            p = {"pos": q["pos"], "dur": q["dur"]}
        if os.path.exists(n["path"]):
            out.append({**n, "pos": p["pos"], "dur": p["dur"]})
        if len(out) == ile:
            break
    return out


# ---------- openingi i endingi ----------
# Najpierw rozdziały zapisane w pliku. Gdy ich nie ma, porównujemy dźwięk z innymi odcinkami sezonu:
# wspólny fragment na początku to opening, a na końcu ending.
KROK = 256 * 4 / 8000       # sekundy na jeden wiersz odcisku
PASMA = 33
PROG = 13                   # tyle różnych bitów z 32 to jeszcze ten sam dźwięk; przypadkowe wiersze różnią się średnio szesnastoma
ODCISKI = OrderedDict()
ANALIZA = {"trwa": None}
BEZ_WYNIKU = set()          # pliki, których analiza się nie udała; do ponownego uruchomienia nie próbujemy
OP = re.compile(r"(?i)^\W*(?:op\d*|opening|opening (?:theme|song|credits)|czo[łl][óo]wka)\W*\d*$")
ED = re.compile(r"(?i)^\W*(?:ed\d*|ending|ending (?:theme|song|credits)|end credits|closing credits|closing|outro|credits|napisy ko[ńn]cowe)\W*\d*$")
WSTEP = re.compile(r"(?i)^\W*intro\W*$")
BEZ_NAZWY = re.compile(r"(?i)^\W*(?:(?:chapter|rozdzia[łl]|scene|kapitel)?\s*\d*|\d\d:\d\d:\d\d[.,:]\d+)\W*$")


def odcisk(sciezka, od, ile):
    """Dźwięk zamieniony na 32 bity co 0,128 s: czy różnica głośności sąsiednich pasm rośnie. Głośność i kodek nie mają znaczenia."""
    st = os.stat(sciezka)
    k = (sciezka, st.st_mtime, round(od, 3), round(ile))
    with LOCK:
        if k in ODCISKI:
            ODCISKI.move_to_end(k)
            return ODCISKI[k]
    b = wynik([programy()[0], "-v", "error", "-nostdin", "-ss", f"{od:.3f}", "-t", f"{ile:.3f}", "-i", sciezka, "-lavfi",
               "[0:a:0]aresample=8000,aformat=channel_layouts=mono,showspectrum=s=512x256:slide=fullframe:mode=combined:color=channel:saturation=0:scale=log:legend=0:overlap=0.5,"
               f"format=gray16le,scale=128:{PASMA}:flags=area", "-pix_fmt", "gray16le", "-f", "rawvideo", "pipe:1"])
    obrazek, los = 128 * PASMA, random.Random(str(k))
    pix = memoryview(b[:len(b) // (2 * obrazek) * 2 * obrazek]).cast("H")
    wiersze = []
    for i in range(0, len(pix), obrazek):
        pasma = [pix[i + p * 128:i + (p + 1) * 128] for p in range(PASMA)]
        wiersze.extend(zip(*pasma))
    wiersze = wiersze[:int(ile / KROK) + 1]
    out, poprz = bytearray(), None
    for w in wiersze:
        r = [a - b for a, b in zip(w, w[1:])]
        bity = 0
        if poprz is None or max(w) - min(w) < 2000:       # cisza pasowałaby do każdej innej ciszy
            bity = los.getrandbits(32)
        else:
            for a, b in zip(r, poprz):
                bity = bity << 1 | (a > b)
        out += bity.to_bytes(4, "little")
        poprz = r
    with LOCK:
        ODCISKI[k] = bytes(out)
        while len(ODCISKI) > 40:
            ODCISKI.popitem(last=False)
    return bytes(out)


def jedynki(n):
    return n.bit_count() if hasattr(n, "bit_count") else bin(n).count("1")


def wspolne(a, b, od=20, do=150):
    """Najdłuższy wspólny fragment dwóch odcisków. -> (początek, koniec) w sekundach pierwszego albo None"""
    na, nb, wyniki = len(a) // 4, len(b) // 4, []
    for s in range(-nb + 120, na - 120):        # o ile wierszy później fragment jest w pierwszym
        i, j = max(s, 0), max(-s, 0)
        n = min(na - i, nb - j)
        rozne = jedynki(int.from_bytes(a[4 * i:4 * (i + n)], "little") ^ int.from_bytes(b[4 * j:4 * (j + n)], "little"))
        wyniki.append(((16 * n - rozne) / n ** .5, s))
    naj = None
    for _, s in sorted(wyniki, reverse=True)[:6]:
        i, j = max(s, 0), max(-s, 0)
        suma, start, moj = 0, 0, (0, 0, 0)
        for x in range(min(na - i, nb - j)):
            if suma <= 0:
                suma, start = 0, x
            suma += PROG - jedynki(int.from_bytes(a[4 * (i + x):4 * (i + x) + 4], "little") ^ int.from_bytes(b[4 * (j + x):4 * (j + x) + 4], "little"))
            if suma > moj[0]:
                moj = suma, start, x + 1
        if moj[0] and od <= (moj[2] - moj[1]) * KROK <= do and (naj is None or moj[0] > naj[0]):
            naj = moj[0], (i + moj[1]) * KROK, (i + moj[2]) * KROK
    return naj and naj[1:]


def z_rozdzialow(o):
    """-> (pewne, prawdopodobne), oba jako {"op": [od, do], "ed": [od, do]}"""
    dur, start, pewne, moze = dlugosc(o), poczatek(o), {}, {}
    for c in o.get("chapters") or []:
        a, b = liczba(c.get("start_time")) - start, liczba(c.get("end_time")) - start
        n = next((str(v) for k, v in (c.get("tags") or {}).items() if k.lower() == "title"), "").strip()
        if not 10 <= b - a <= 600:
            continue
        if OP.match(n) and b - a <= 200:
            pewne.setdefault("op", [a, b])
        elif ED.match(n) and a > dur / 2:
            pewne["ed"] = [a, b]
        elif WSTEP.match(n) and b - a <= 120 or BEZ_NAZWY.match(n) and 88 <= b - a <= 92:       # typowa długość w anime
            moze.setdefault("op", [a, b]) if a < dur / 2 else moze.update(ed=[a, b])
    return pewne, moze


def analizuj(sciezka):
    o = sonda(sciezka)
    dur, st = dlugosc(o), os.stat(sciezka)
    pewne, moze = z_rozdzialow(o)
    lista = odcinki(sciezka)
    moj = next((x for x in lista if x[2] == sciezka), None)
    inne = sorted((x for x in lista if moj and x[0] == moj[0] and x[2] != sciezka), key=lambda x: (abs(x[1] - moj[1]), -x[1]))
    wyn = dict(pewne)
    if dur > 300 and any(s.get("codec_type") == "audio" for s in o["streams"]):
        for _, _, drugi in inne[:3]:
            if "op" in wyn and "ed" in wyn:
                break
            try:
                d2 = dlugosc(sonda(drugi))
                for co, ile in (("op", 600), ("ed", 480)):
                    if co in wyn or d2 <= 300:
                        continue
                    x, y = min(ile, dur / 2), min(ile, d2 / 2)
                    od, od2 = (0, 0) if co == "op" else (dur - x, d2 - y)
                    w = wspolne(odcisk(sciezka, od, x), odcisk(drugi, od2, y))
                    if w:
                        wyn[co] = [od + w[0], min(od + w[1], dur)]
            except (OSError, BladOdtwarzacza):      # drugi plik zniknął albo jest uszkodzony
                continue
    wyn = {**moze, **wyn}
    with LOCK:
        DANE["segmenty"][sciezka] = {"size": st.st_size, "mtime": st.st_mtime, "ile": len(inne),
                                     **{k: [round(max(0, a), 1), round(b, 1)] for k, (a, b) in wyn.items()}}
        zapisz()


def sasiednie(p):
    """Odcinki tego samego sezonu leżące obok, najbliższe najpierw. Świeżo pobranego pliku nie ma jeszcze w bibliotece."""
    moj = napisy.rozpoznaj(p)
    if moj["typ"] != "episode":
        return []
    lista = []
    for q in p.parent.iterdir():
        if q != p and q.suffix.lower() in napisy.WIDEO:
            i = napisy.rozpoznaj(q)
            if (i["typ"], i["sezon"], napisy.norm(i["tytul"])) == ("episode", moj["sezon"], napisy.norm(moj["tytul"])) and i["odcinek"] != moj["odcinek"]:
                lista.append((abs(i["odcinek"] - moj["odcinek"]), str(q)))
    return [s for _, s in sorted(lista)]


def opening_do_napisow(wideo, wzor):
    """Kiedy jest opening, dla dopasowania napisów. wzor: mały plik z dźwiękiem odcinka, żeby nie czytać całego filmu drugi raz.
    -> [początek, koniec] albo None"""
    try:
        sciezka = str(wideo)
        w, o = gotowe(sciezka), sonda(sciezka)
        pewne, moze = z_rozdzialow(o)
        op = (w or {}).get("op") or pewne.get("op")
        if op or dlugosc(o) <= 300:
            return op
        lista = odcinki(sciezka)
        moj = next((x for x in lista if x[2] == sciezka), None)
        inne = sorted((x for x in lista if moj and x[0] == moj[0] and x[2] != sciezka), key=lambda x: abs(x[1] - moj[1]))
        for drugi in ([s for _, _, s in inne] or sasiednie(Path(wideo)))[:3]:
            if napisy.przerwano():
                break
            try:
                x, y = min(600, dlugosc(o) / 2), min(600, dlugosc(sonda(drugi)) / 2)
                if y > 150 and (wsp := wspolne(odcisk(str(wzor), 0, x), odcisk(drugi, 0, y))):
                    return list(wsp)
            except (OSError, BladOdtwarzacza):
                continue
        return moze.get("op")
    except Exception as e:      # bez tego napisy i tak zostaną dopasowane, tylko mniej pewnie
        print("Opening do napisów:", type(e).__name__, e)
        return None


def gotowe(sciezka):
    """Zapisany wynik, jeśli jest aktualny. Gdy czegoś brakuje, a przybyło odcinków, warto porównać jeszcze raz."""
    try:
        st = os.stat(sciezka)
    except OSError:
        return None
    with LOCK:
        w = DANE["segmenty"].get(sciezka)
    if not w or (w["size"], w["mtime"]) != (st.st_size, st.st_mtime):
        return None
    if not ("op" in w and "ed" in w) and w["ile"] < 3:
        l = odcinki(sciezka)
        sezon = next((x[0] for x in l if x[2] == sciezka), None)
        if sum(x[0] == sezon for x in l) - 1 > w["ile"]:
            return None
    return w


def segmenty_z_gory(sciezki):
    """Dla iPada: szuka openingów od razu przy pobieraniu, bo potem może nie mieć połączenia."""
    def praca():
        for s in sciezki:
            while True:
                with LOCK:
                    if ANALIZA["trwa"] is None:
                        ANALIZA["trwa"] = s
                        break
                time.sleep(1)
            try:
                if s not in BEZ_WYNIKU and not gotowe(s):
                    analizuj(s)
            except Exception as e:
                print("Openingi:", type(e).__name__, e)
                with LOCK:
                    BEZ_WYNIKU.add(s)
            finally:
                with LOCK:
                    ANALIZA["trwa"] = None
    threading.Thread(target=praca, daemon=True).start()


def segmenty(sciezka):
    """-> {"busy", "op", "ed"}. Pierwsze pytanie zaczyna analizę w tle, a potem od razu sprawdza też następny odcinek."""
    w = gotowe(sciezka)

    def praca():
        try:
            for s in (sciezka, nastepny(sciezka)):
                if s and not gotowe(s):
                    analizuj(s)
        except Exception as e:      # bez openingu da się oglądać
            print("Openingi:", type(e).__name__, e)
            with LOCK:
                BEZ_WYNIKU.add(sciezka)
        finally:
            with LOCK:
                ANALIZA["trwa"] = None

    if ANALIZA["trwa"] is None and sciezka not in BEZ_WYNIKU and (not w or (n := nastepny(sciezka)) and n not in BEZ_WYNIKU and not gotowe(n)):
        with LOCK:
            wolne = ANALIZA["trwa"] is None
            if wolne:
                ANALIZA["trwa"] = sciezka
        if wolne:
            threading.Thread(target=praca, daemon=True).start()
    czekam = not w and sciezka not in BEZ_WYNIKU
    if not w:       # rozdziały znamy od razu, bez czekania na porównanie dźwięku
        w = z_rozdzialow(sonda(sciezka))[0]
    return {"busy": czekam, "op": w.get("op"), "ed": w.get("ed")}

