"""Mangi i webtoony: folder z seriami, strony z CBZ, CBR, EPUB, PDF i folderów z obrazkami, postęp czytania, AniList.

Każdy tom albo rozdział to jeden plik lub folder z obrazkami, a jego kluczem jest ścieżka względem folderu na mangi.
Postęp, zakładki i ustawienia serii leżą w manga.json na komputerze, więc są wspólne dla wszystkich urządzeń.
"""
import hashlib
import html
import importlib
import json
import os
import platform
import posixpath
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import zipfile
import zlib
from collections import OrderedDict
from pathlib import Path

import anime

OBRAZKI = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".bmp", ".jfif"}
ARCHIWA = {".cbz", ".zip", ".cbr", ".rar", ".cb7", ".7z"}
KSIAZKI = ARCHIWA | {".epub", ".pdf"}
MAKS_STRONA = 150 * 2**20
LOCK = threading.RLock()
STAN = {"plik": None}
DANE = {"postep": {}, "serie": {}, "zakladki": {}}
TOMY = OrderedDict()        # (ścieżka, rozmiar, czas) -> strony i rozdziały
ROZPAKOWUJE = threading.Lock()
RUCH = threading.Event()    # jest coś do sprawdzenia albo zapisania na AniList
SZUKA = {"trwa": False, "blad": ""}


class BladMangi(Exception):
    """Komunikat dla użytkownika."""


def otworz(plik):
    STAN["plik"] = Path(plik)
    try:
        d = json.loads(STAN["plik"].read_text("utf-8"))
        for k in DANE:
            DANE[k] = d.get(k) or {}
    except FileNotFoundError:
        pass
    except (OSError, ValueError, AttributeError):       # uszkodzony plik odkładamy, zamiast go nadpisać
        try:
            os.replace(STAN["plik"], STAN["plik"].with_suffix(".uszkodzony"))
        except OSError:
            pass


def zapisz():
    with LOCK:
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(DANE, ensure_ascii=False), "utf-8")
        os.replace(tmp, STAN["plik"])


# ---------- nazwy, serie i kolejność ----------
NAWIASY = re.compile(r"\([^()]*\)|\[[^\[\]]*\]|\{[^{}]*\}")
LICZBA = r"[ ._-]*(\d{1,4}(?:[.,]\d{1,2})?)(?:\s*[-–]\s*(?:c|ch|v)?\.?(\d{1,4}(?:\.\d{1,2})?))?(?!\d)"
TOM = re.compile(r"(?i)(?<![^\W_])(?:volume|vol|tom|tome|v|t)" + LICZBA)
ROZDZIAL = re.compile(r"(?i)(?<![^\W_])(?:chapter|chap|chp|ch|c|rozdzia[łl]|rozdz|rozdział|episode|ep|odcinek|odc)" + LICZBA)
NUMER = re.compile(r"(?:^|[\s_#-])#?(\d{1,4}(?:\.\d{1,2})?)(?:\s*-\s*(\d{1,4}(?:\.\d{1,2})?))?\s*$")


def naturalnie(s):
    """Strona 2 przed stroną 10."""
    return [(0, int(x), "") if x.isdigit() and x.isascii() else (1, 0, x) for x in re.split(r"([0-9]+)", str(s).casefold()) if x]


def bez_nawiasow(nazwa):
    s = nazwa
    while (n := NAWIASY.sub(" ", s)) != s:
        s = n
    return re.sub(r"\s+", " ", s.replace("_", " ")).strip(" .-") or nazwa


def liczby(m):
    if not m:
        return None
    a = float(m[1].replace(",", "."))
    b = float(m[2]) if m[2] else a
    return (a, b if b > a else a)


def numery(nazwa, seria=""):
    """-> (tom, rozdział), każdy jako (od, do) albo None"""
    s = bez_nawiasow(nazwa)
    if seria and s.casefold().startswith(seria.casefold()):      # „20th Century Boys” albo „Mob Psycho 100” to nie numer
        s = s[len(seria):]
    tom, roz = liczby(TOM.search(s)), liczby(ROZDZIAL.search(s))
    if not tom and not roz:
        roz = liczby(NUMER.search(s))
    return tom or liczby(TOM.search(nazwa)), roz        # tom bywa też w nawiasie: „c001-008 (v01)”


def nazwa_serii(nazwa):
    """„[Grupa] Berserk v01 (2003) (Digital)” -> „Berserk”"""
    s = bez_nawiasow(nazwa)
    znaki = [m for m in (TOM.search(s), ROZDZIAL.search(s)) if m and s[:m.start()].strip(" .,-–—#:")] or [m for m in [NUMER.search(s)] if m and s[:m.start()].strip(" .,-–—#:")]
    if znaki:
        s = s[:min(m.start() for m in znaki)]
    return re.sub(r"\s+", " ", s).strip(" .,-–—#:") or bez_nawiasow(nazwa)


def ile(x):
    return "–".join(f"{n:g}".replace(".", ",") for n in dict.fromkeys(x))


def etykieta(nazwa, seria):
    tom, roz = numery(nazwa, seria)
    czesci = [f"Tom {ile(tom)}"] if tom else []
    if roz:
        czesci.append(("Rozdziały " if roz[0] != roz[1] else "Rozdział ") + ile(roz))
    if czesci:
        return czesci[0] if len(czesci) == 1 else czesci[0] + ", " + czesci[1].lower()
    s = bez_nawiasow(nazwa)
    if s.casefold().startswith(seria.casefold()) and len(s) > len(seria):
        s = s[len(seria):].strip(" .,-–—_:") or s
    return s


def kolejnosc(tomy):
    """Po numerach rozdziałów, gdy mają je wszystkie, potem po tomach, a w ostateczności po nazwach."""
    if all(x["ch"] for x in tomy):
        return sorted(tomy, key=lambda x: (x["ch"], naturalnie(x["file"])))
    if all(x["vol"] for x in tomy):
        return sorted(tomy, key=lambda x: (x["vol"], x["ch"] or (0, 0), naturalnie(x["file"])))
    return sorted(tomy, key=lambda x: naturalnie(x["file"]))


def _ukryty(nazwa):
    return nazwa.startswith((".", "__MACOSX")) or nazwa.endswith(".part")


def _zbierz(folder, wzgl, glebiej):
    """-> [(ścieżka względna, rodzaj, rozmiar, czas)]"""
    pliki, obrazki, foldery = [], [], []
    try:
        for x in os.scandir(folder):
            if _ukryty(x.name):
                continue
            if x.is_dir(follow_symlinks=False):
                foldery.append(x)
            elif x.is_file():
                e = os.path.splitext(x.name)[1].lower()
                if e in KSIAZKI:
                    st = x.stat()
                    pliki.append((wzgl + x.name, e[1:], st.st_size, st.st_mtime))
                elif e in OBRAZKI:
                    obrazki.append(x)
    except OSError:
        return []
    # pojedyncza okładka obok tomów nie jest rozdziałem
    if obrazki and wzgl and not (len(obrazki) < 3 and (pliki or foldery)):
        st = [x.stat() for x in obrazki]
        pliki.append((wzgl.rstrip("/"), "folder", sum(s.st_size for s in st), max(s.st_mtime for s in st)))
    if glebiej:
        for d in foldery:
            pliki += _zbierz(d.path, wzgl + d.name + "/", glebiej - 1)
    return pliki


def serie(folder):
    """-> {nazwa serii: [tomy w kolejności]}. Seria to podfolder, a luźne pliki łączymy po nazwie."""
    grupy, nazwy = {}, {}
    try:
        wpisy = sorted(os.scandir(folder), key=lambda x: (not x.is_dir(), naturalnie(x.name)))
    except OSError:
        return {}
    for x in wpisy:
        if _ukryty(x.name):
            continue
        if x.is_dir(follow_symlinks=False):
            lista, nazwa = _zbierz(x.path, x.name + "/", 4), x.name
        elif x.is_file() and os.path.splitext(x.name)[1].lower() in KSIAZKI:
            st = x.stat()
            lista, nazwa = [(x.name, os.path.splitext(x.name)[1][1:].lower(), st.st_size, st.st_mtime)], nazwa_serii(os.path.splitext(x.name)[0])
        else:
            continue
        if lista:
            grupy.setdefault(nazwy.setdefault(anime.uprosc(nazwa) or nazwa, nazwa), []).extend(lista)
    out = {}
    for nazwa, lista in grupy.items():
        tomy = []
        for plik, rodzaj, rozmiar, czas in lista:
            czesci = plik.split("/")
            rdzen = czesci[-1] if rodzaj == "folder" else os.path.splitext(czesci[-1])[0]
            tom, roz = numery(rdzen, nazwa)
            if not tom and len(czesci) > 2:         # Seria/Tom 1/Rozdział 3.cbz
                tom = numery(czesci[-2], nazwa)[0]
            tekst = etykieta(rdzen, nazwa)
            if tom and not tekst.startswith("Tom "):
                tekst = f"Tom {ile(tom)}, " + (tekst[0].lower() + tekst[1:] if roz else tekst)
            tomy.append({"file": plik, "title": tekst, "kind": rodzaj, "size": rozmiar, "at": round(czas), "vol": tom, "ch": roz})
        out[nazwa] = kolejnosc(tomy)
    return out


def sciezka(folder, plik):
    """Tylko tom leżący w folderze na mangi."""
    czesci = str(plik or "").split("/")
    p = Path(folder, *czesci)
    if any(c in ("", ".", "..") or re.search(r"[\\:\x00]", c) or _ukryty(c) for c in czesci) \
            or not (p.is_dir() or p.is_file() and p.suffix.lower() in KSIAZKI):
        raise BladMangi("Nie widzę już tego pliku. Mógł zostać usunięty albo przeniesiony, albo dysk jest odłączony.")
    if not p.resolve().is_relative_to(Path(folder).resolve()):
        raise BladMangi("Ten plik leży poza folderem na mangi.")
    return p


# ---------- obrazki ----------
def rodzaj_obrazu(b):
    if b.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if b.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if b.startswith(b"RIFF") and b[8:12] == b"WEBP":
        return "image/webp"
    if b.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if b[4:8] == b"ftyp" and b[8:12] in (b"avif", b"avis", b"mif1"):
        return "image/avif"
    if b.startswith(b"BM"):
        return "image/bmp"
    return ""


def wymiary(b):
    """Szerokość i wysokość z początku pliku, bez dekodowania. (0, 0), gdy się nie da."""
    try:
        typ = rodzaj_obrazu(b)
        if typ == "image/png":
            return struct.unpack(">II", b[16:24])
        if typ == "image/gif":
            return struct.unpack("<HH", b[6:10])
        if typ == "image/bmp":
            w, h = struct.unpack("<ii", b[18:26])
            return w, abs(h)
        if typ == "image/webp":
            if b[12:16] == b"VP8X":
                return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
            if b[12:16] == b"VP8L":
                n = int.from_bytes(b[21:25], "little")
                return (n & 0x3FFF) + 1, (n >> 14 & 0x3FFF) + 1
            w, h = struct.unpack("<HH", b[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if typ == "image/avif":
            i = b.find(b"ispe")
            return struct.unpack(">II", b[i + 8:i + 16]) if i > 0 else (0, 0)
        if typ == "image/jpeg":
            i, obrot = 2, False
            while i + 9 < len(b):
                if b[i] != 0xFF:
                    i += 1
                    continue
                znak = b[i + 1]
                if znak == 0xFF:
                    i += 1
                elif znak == 1 or 0xD0 <= znak <= 0xD8:
                    i += 2
                elif 0xC0 <= znak <= 0xCF and znak not in (0xC4, 0xC8, 0xCC):
                    h, w = struct.unpack(">HH", b[i + 5:i + 9])
                    return (h, w) if obrot else (w, h)
                else:
                    n = struct.unpack(">H", b[i + 2:i + 4])[0]
                    if znak == 0xE1:
                        obrot = obrot or _obrocony(b[i + 4:i + 2 + n])
                    i += 2 + n
    except (struct.error, IndexError):
        pass
    return 0, 0


def _obrocony(exif):
    """Czy EXIF każe obrócić zdjęcie o 90 stopni. Przeglądarka robi to sama, więc wymiary muszą się zgadzać."""
    if not exif.startswith(b"Exif\0\0"):
        return False
    t = exif[6:]
    p = "<" if t[:2] == b"II" else ">"
    ifd = struct.unpack(p + "I", t[4:8])[0]
    for i in range(min(struct.unpack(p + "H", t[ifd:ifd + 2])[0], 64)):
        tag, _, _, w = struct.unpack(p + "HHIH", t[ifd + 2 + 12 * i:ifd + 12 + 12 * i])
        if tag == 0x112:
            return w in (5, 6, 7, 8)
    return False


# ---------- RAR i 7z: rozpakowuje je program „tar” z Windowsa i Maca ----------
def rozpakowany(p):
    """Archiwum, którego Python nie czyta, rozpakowujemy raz do pamięci podręcznej; zostaje kilka ostatnich."""
    st = os.stat(p)
    kat = STAN["plik"].with_name("mangi-rozpakowane")
    cel = kat / hashlib.sha1(f"{p}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest()
    with ROZPAKOWUJE:
        if not cel.is_dir():
            kat.mkdir(parents=True, exist_ok=True)
            for x in sorted((x for x in kat.iterdir() if x.is_dir()), key=lambda x: x.stat().st_mtime)[:-4]:
                shutil.rmtree(x, ignore_errors=True)
            tmp = Path(tempfile.mkdtemp(prefix="tmp", dir=kat))
            try:
                # w System32, bo „tar” z Gita nie zna RAR-a
                program = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "tar.exe") if os.name == "nt" else shutil.which("bsdtar") or "tar"
                try:
                    # plik przez wejście, a folder jako bieżący, bo ten „tar” gubi polskie znaki w ścieżkach
                    with open(p, "rb") as f:
                        proc = subprocess.Popen([program, "-xf", "-"], cwd=tmp, stdin=f, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    kod = proc.wait(600)
                except OSError:
                    kod = 1
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    kod = 1
                if kod or not any(x.suffix.lower() in OBRAZKI for x in tmp.rglob("*")):
                    raise BladMangi("Nie udało się otworzyć tego archiwum RAR albo 7z. Rozpakuj je i dodaj folder z obrazkami albo zapisz je jako CBZ.")
                os.replace(tmp, cel)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
    os.utime(cel)
    return cel


# ---------- PDF: pypdfium2 z pypi.org, pobierany przy pierwszym PDF-ie ----------
PDFIUM = "5.16.0"
KOLA = {        # (system, procesor) -> (folder na files.pythonhosted.org, końcówka nazwy, suma SHA-256)
    ("Windows", "amd64"): ("9d/52/65bdecbc4f7114ec841e10d919226f2e159aee0437ca8f0453d3292389ab", "win_amd64", "20b6c37a2e88c2f8a446f4c64fa782fb55851202026bff743583be7ea7be47dc"),
    ("Windows", "arm64"): ("f7/fa/36bb3ac5865351cf82b9be0d89f686fd126bdac721d4d28a05c9d49e1586", "win_arm64", "b16e74ee74b5390c96d446d8cb56ebb4f7056c4755ec4ea6a16e637515a21e59"),
    ("Darwin", "arm64"): ("34/56/8e55c332025b3eff83ed8807157aea0a0e7c5c19ead960abbdc9229f757a", "macosx_13_0_arm64", "c5da8b7dda11331208dc5678f06184ed87444078dd3cdc9830aa56c4f9c427cc"),
    ("Darwin", "x86_64"): ("dd/6d/9420e5bbb72d1caf0335a6419be9c72cedc2e51fb53990bed034a97b5009", "macosx_13_0_x86_64", "65aeda7bb1baa9b445b4a5e0312ad2e753f0d0b54f3a44628f7fdbf7c2b1cdd1"),
    ("Linux", "x86_64"): ("20/28/d021e6719da9ebceb75703cf14f7a497aca52e6540061cee6c3194108fd5", "manylinux_2_17_x86_64.manylinux2014_x86_64", "0e3db86fab2a61f32fee081bad893fd7935bf2ff48f1dadd4d38d53d27058e75"),
}
PDF_LOCK = threading.RLock()        # PDFium nie jest przystosowany do pracy w kilku wątkach
PDFY = OrderedDict()                # ostatnio otwarte dokumenty


def pdfium():
    with PDF_LOCK:
        if "pypdfium2" in sys.modules:
            return sys.modules["pypdfium2"]
        cel = STAN["plik"].with_name(f"pdfium-{PDFIUM}")
        if not cel.is_dir():
            # maszyna procesu, a nie komputera: 64-bitowy Python dla Intela działa też na Windowsie i Macu z ARM
            proc = platform.machine().lower() if struct.calcsize("P") == 8 else ""
            if os.name == "nt" and proc:
                import sysconfig
                proc = "arm64" if sysconfig.get_platform() == "win-arm64" else "amd64"
            kolo = KOLA.get((platform.system(), proc))
            if not kolo:
                raise BladMangi("Na tym komputerze nie otworzę PDF-ów. Zapisz mangę jako CBZ albo EPUB.")
            url = f"https://files.pythonhosted.org/packages/{kolo[0]}/pypdfium2-{PDFIUM}-py3-none-{kolo[1]}.whl"
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Kinomat"}), timeout=60) as o:
                    dane = o.read(40_000_000)
            except OSError:
                raise BladMangi("Czytanie PDF-ów wymaga jednorazowego pobrania małego dodatku (ok. 4 MB), a internet nie odpowiada. Spróbuj ponownie za chwilę.") from None
            if hashlib.sha256(dane).hexdigest() != kolo[2]:
                raise BladMangi("Dodatek do PDF-ów pobrał się z błędem. Spróbuj ponownie.")
            cel.parent.mkdir(parents=True, exist_ok=True)
            tmp = Path(tempfile.mkdtemp(prefix="pdfium-tmp", dir=cel.parent))
            try:
                kolo_plik = tmp / "kolo.zip"
                kolo_plik.write_bytes(dane)
                with zipfile.ZipFile(kolo_plik) as z:
                    z.extractall(tmp)
                kolo_plik.unlink()
                os.replace(tmp, cel)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        sys.path.append(str(cel))
        try:
            return importlib.import_module("pypdfium2")
        except Exception as e:
            raise BladMangi(f"Dodatek do PDF-ów nie działa na tym komputerze ({e}). Zapisz mangę jako CBZ albo EPUB.") from None


def _pdf(p):
    """Otwarty dokument; wołać pod PDF_LOCK. Czytamy go z pamięci, żeby nie blokować pliku na Windowsie."""
    st = os.stat(p)
    k = (str(p), st.st_size, st.st_mtime_ns)
    if k not in PDFY:
        lib = pdfium()
        try:
            PDFY[k] = lib.PdfDocument(Path(p).read_bytes())
        except lib.PdfiumError as e:
            raise BladMangi("Ten PDF jest zabezpieczony hasłem." if "assword" in str(e) else "Ten PDF jest uszkodzony i nie da się go otworzyć.") from None
        while len(PDFY) > 2:
            PDFY.popitem(last=False)[1].close()
    PDFY.move_to_end(k)
    return PDFY[k]


def _pdf_strona(p, n, szer, jpeg):
    with PDF_LOCK:
        strona = _pdf(p)[n]
        try:
            w, h = strona.get_size()
            skala = min(szer / w, 12000 / h, (24e6 / (w * h)) ** .5)
            bmp = strona.render(scale=skala, rev_byteorder=True, prefer_bgrx=False)
            surowe, sz, wy, krok, kanaly = bytes(bmp.buffer), bmp.width, bmp.height, bmp.stride, bmp.n_channels
            bmp.close()
        finally:
            strona.close()
    wiersz = sz * kanaly
    if krok != wiersz:
        surowe = b"".join(surowe[i * krok:i * krok + wiersz] for i in range(wy))
    b = jpeg(surowe, sz, wy, kanaly)
    return b or _png(surowe, sz, wy, kanaly)


def _png(surowe, w, h, kanaly):
    def blok(typ, d):
        return struct.pack(">I", len(d)) + typ + d + struct.pack(">I", zlib.crc32(typ + d))
    n = w * kanaly
    linie = b"".join(b"\0" + surowe[i * n:i * n + n] for i in range(h))
    return b"\x89PNG\r\n\x1a\n" + blok(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2, 4: 6}[kanaly], 0, 0, 0)) + blok(b"IDAT", zlib.compress(linie, 1)) + blok(b"IEND", b"")


# ---------- strony tomu ----------
def _rozdzialy_z_folderow(nazwy):
    """Kilka folderów w jednym archiwum to rozdziały tomu."""
    spis, ostatni = [], None
    for i, n in enumerate(nazwy):
        f = posixpath.dirname(n)
        if f != ostatni:
            spis.append([bez_nawiasow(posixpath.basename(f)) or "Początek", i])
            ostatni = f
    return spis if len(spis) > 1 else []


def _komiks(xml):
    """ComicInfo.xml: kierunek czytania i zakładki z rozdziałami"""
    rtl = {"yesandrighttoleft": True, "no": False}.get((re.search(r"<Manga>\s*(\w+)", xml) or [0, ""])[1].lower())
    spis = []
    for s in re.findall(r"<Page\b[^>]*>", xml):
        nr, tekst = re.search(r'\bImage="(\d+)"', s), re.search(r'\bBookmark="([^"]+)"', s)
        if nr and tekst:
            spis.append([html.unescape(tekst[1]), int(nr[1])])
    return rtl, spis


def _epub(z):
    """-> (nazwy obrazków, rtl, spis). Strona EPUB-a z mangą to dokument z jednym obrazkiem."""
    def tekst(n):
        try:
            i = z.getinfo(n)
        except KeyError:
            return ""
        return z.read(i).decode("utf-8", "replace") if i.file_size < 20_000_000 else ""

    def atr(znacznik, nazwa):
        m = re.search(rf"""(?<![\w-]){nazwa}\s*=\s*(?:"([^"]*)"|'([^']*)')""", znacznik)
        return html.unescape(m[1] if m[1] is not None else m[2]) if m else ""

    def dolacz(skad, dokad):
        return posixpath.normpath(posixpath.join(posixpath.dirname(skad), urllib.parse.unquote(dokad.split("#")[0])))

    opf = atr((re.search(r"<(?:\w+:)?rootfile\b[^>]*>", tekst("META-INF/container.xml")) or [""])[0], "full-path")
    o = tekst(opf)
    if not o:
        raise BladMangi("Ten EPUB jest uszkodzony i nie da się go otworzyć.")
    if "META-INF/encryption.xml" in z.namelist() and "META-INF/rights.xml" in z.namelist():
        raise BladMangi("Ten EPUB jest zabezpieczony przez sklep (DRM), więc czytnik go nie otworzy.")
    poz = {atr(x, "id"): x for x in re.findall(r"<(?:\w+:)?item\b[^>]*>", o)}
    grzbiet = (re.search(r"<(?:\w+:)?spine\b[^>]*>", o) or [""])[0]
    nazwy, dokumenty, znaki, sa = [], {}, 0, set(z.namelist())
    for ref in re.findall(r"<(?:\w+:)?itemref\b[^>]*>", o):
        x = poz.get(atr(ref, "idref"))
        if not x:
            continue
        plik = dolacz(opf, atr(x, "href"))
        dokumenty[plik] = len(nazwy)
        if atr(x, "media-type").startswith("image/"):
            nazwy.append(plik)
            continue
        t = tekst(plik)
        cialo = re.sub(r"(?s)<(script|style|head)\b.*?</\1>", "", t)
        znaki += len(re.sub(r"\s+|<[^>]*>", "", cialo))
        for tag in re.findall(r"<(?:\w+:)?(?:img|image)\b[^>]*>", cialo):
            n = dolacz(plik, atr(tag, "src") or atr(tag, "xlink:href") or atr(tag, "href"))
            if n in sa and os.path.splitext(n)[1].lower() in OBRAZKI and (not nazwy or nazwy[-1] != n):
                nazwy.append(n)
    if not nazwy or znaki > 400 * len(nazwy):
        raise BladMangi("To książka z tekstem, a czytnik pokazuje mangi i komiksy złożone z obrazków.")
    spis, nav, ncx = [], next((x for x in poz.values() if "nav" in atr(x, "properties").split()), ""), poz.get(atr(grzbiet, "toc"), "")
    if nav:
        plik = dolacz(opf, atr(nav, "href"))
        t = tekst(plik)
        toc = re.search(r"""(?s)<nav\b[^>]*["']toc["'][^>]*>(.*?)</nav>""", t)
        wpisy = [(atr(a, "href"), b) for a, b in re.findall(r"(?s)(<a\b[^>]*>)(.*?)</a>", toc[1] if toc else "")]
    else:
        plik = dolacz(opf, atr(ncx, "href")) if ncx else ""
        wpisy = [(atr(b, "src"), a) for a, b in re.findall(r"(?s)<(?:\w+:)?text>(.*?)</(?:\w+:)?text>.*?(<(?:\w+:)?content\b[^>]*>)", (tekst(plik) if plik else "").partition("navMap")[2])]
    for href, nazwa in wpisy:
        n, nazwa = dokumenty.get(dolacz(plik, href)), re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", "", nazwa))).strip()
        if n is not None and nazwa:
            spis.append([nazwa, min(n, len(nazwy) - 1)])
    return nazwy, {"rtl": True, "ltr": False}.get(atr(grzbiet, "page-progression-direction")), spis


def tom(p):
    """-> {"pages": [[szer, wys]], "rtl": None albo kierunek z pliku, "toc": [[nazwa, strona]], "strip": webtoon, "zip"/"dir"/"names"}"""
    p = Path(p)
    st = os.stat(p)
    k = (str(p), st.st_size, st.st_mtime_ns)
    with LOCK:
        if k in TOMY:
            TOMY.move_to_end(k)
            return TOMY[k]
    t = _czytaj_tom(p)
    znane = [(w, h) for w, h in t["pages"] if w and h]
    # webtoon to wysokie paski; pierwsza i ostatnia strona bywają zwykłymi planszami
    t["strip"] = len(znane) > 0 and sorted(h / w for w, h in znane)[len(znane) // 2] > 2.2
    t["toc"] = [x for x in t["toc"] if 0 <= x[1] < len(t["pages"])]
    with LOCK:
        TOMY[k] = t
        while len(TOMY) > 40:
            TOMY.popitem(last=False)
    return t


def _czytaj_tom(p):
    if p.suffix.lower() == ".pdf" and p.is_file():
        with PDF_LOCK:
            d = _pdf(p)
            strony = [list(d.get_page_size(i)) for i in range(len(d))]
            try:
                spis = [[x.get_title(), x.get_dest().get_index()] for x in d.get_toc(max_depth=2) if x.get_dest() and x.get_dest().get_index() is not None]
            except Exception:       # zepsuty spis nie przeszkadza w czytaniu
                spis = []
        if not strony:
            raise BladMangi("Ten PDF nie ma stron.")
        return {"pages": strony, "rtl": None, "toc": spis, "names": None}
    folder = p if p.is_dir() else None
    if not folder and not zipfile.is_zipfile(p):
        with open(p, "rb") as f:
            glowa = f.read(8)
        if not glowa.startswith((b"Rar!", b"7z\xbc\xaf")):
            raise BladMangi("Ten plik jest uszkodzony albo nie jest komiksem.")
        folder = rozpakowany(p)
    rtl, spis = None, []
    if folder:
        # w zwykłym folderze tylko obrazki leżące wprost, bo podfoldery to osobne rozdziały
        gdzie = [x for x in (folder.iterdir() if folder == p else folder.rglob("*")) if x.suffix.lower() in OBRAZKI and not any(_ukryty(c) for c in x.relative_to(folder).parts) and x.is_file()]
        nazwy = sorted((x.relative_to(folder).as_posix() for x in gdzie), key=naturalnie)
        info = folder / "ComicInfo.xml"
        if info.is_file():
            rtl, spis = _komiks(info.read_text("utf-8", "replace"))

        def poczatek(n, ile_):
            with open(folder / n, "rb") as f:
                return f.read(ile_)
        strony = _wymiary_stron(nazwy, poczatek)
    else:
        try:
            with zipfile.ZipFile(p) as z:
                if p.suffix.lower() == ".epub":
                    nazwy, rtl, spis = _epub(z)
                else:
                    nazwy = sorted((i.filename for i in z.infolist() if not i.is_dir() and os.path.splitext(i.filename)[1].lower() in OBRAZKI
                                    and not any(_ukryty(c) for c in i.filename.split("/"))), key=naturalnie)
                    info = next((n for n in z.namelist() if n.rsplit("/", 1)[-1].lower() == "comicinfo.xml"), None)
                    if info and z.getinfo(info).file_size < 5_000_000:
                        rtl, spis = _komiks(z.read(info).decode("utf-8", "replace"))

                def poczatek(n, ile_):
                    with z.open(n) as f:
                        return f.read(ile_)
                strony = _wymiary_stron(nazwy, poczatek)
        except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError):
            raise BladMangi("Ten plik jest uszkodzony i nie da się go otworzyć. Skopiuj go jeszcze raz.") from None
        except RuntimeError:
            raise BladMangi("To archiwum jest zabezpieczone hasłem.") from None
    if not nazwy:
        raise BladMangi("W tym pliku nie ma stron z obrazkami.")
    return {"pages": strony, "rtl": rtl, "toc": spis or _rozdzialy_z_folderow(nazwy), "names": nazwy, "dir": str(folder) if folder else ""}


def _wymiary_stron(nazwy, poczatek):
    out = []
    for n in nazwy:
        w, h = wymiary(poczatek(n, 1 << 16))
        if not (w and h):       # duży nagłówek, np. z profilem kolorów i miniaturą
            w, h = wymiary(poczatek(n, 1 << 21))
        out.append([w, h])
    return out


def strona(p, n, jpeg, szer=1800):
    """-> (bajty obrazka, typ)"""
    p, t = Path(p), tom(p)
    if not 0 <= n < len(t["pages"]):
        raise BladMangi("Nie ma takiej strony.")
    if t["names"] is None:
        b = _pdf_strona(p, n, szer, jpeg)
        return b, rodzaj_obrazu(b)
    nazwa = t["names"][n]
    try:
        if t["dir"]:
            q = Path(t["dir"], nazwa)
            b = q.read_bytes() if q.stat().st_size <= MAKS_STRONA else b""
        else:
            with zipfile.ZipFile(p) as z:
                b = z.read(nazwa) if z.getinfo(nazwa).file_size <= MAKS_STRONA else b""
    except (zipfile.BadZipFile, zlib.error, EOFError):
        raise BladMangi("Ta strona jest uszkodzona w pliku.") from None
    typ = rodzaj_obrazu(b)
    if not typ:
        raise BladMangi("Ta strona jest uszkodzona albo zapisana w nieznanym formacie.")
    return b, typ


# ---------- dodawanie i usuwanie ----------
def pozycja(folder, a, czysc):
    """Gdzie zapisać przysłany plik. a: name, series, chapter (dla pojedynczych obrazków)"""
    nazwa = str(a.get("name") or "").replace("\\", "/").rsplit("/", 1)[-1]
    rdzen, konc = os.path.splitext(nazwa)
    konc = konc.lower()
    if konc not in KSIAZKI | OBRAZKI:
        raise BladMangi(f"{nazwa}: tego formatu czytnik nie zna. Dodaj CBZ, CBR, EPUB, PDF, ZIP albo folder z obrazkami.")
    if konc in OBRAZKI and not str(a.get("chapter") or "").strip():
        raise BladMangi("Podaj nazwę rozdziału dla tych obrazków.")
    seria = str(a.get("series") or "").strip() or nazwa_serii(str(a.get("chapter") or rdzen))
    seria = next((x for x in _foldery(folder) if anime.uprosc(x) and anime.uprosc(x) == anime.uprosc(seria)), None) or czysc(seria)
    cel = Path(folder, seria.lstrip(".") or "Manga")
    if konc in OBRAZKI:
        cel /= czysc(str(a["chapter"]).strip()).lstrip(".") or "Rozdział"
    return cel / ((czysc(rdzen).lstrip(".") or "strona") + konc)


def _foldery(folder):
    try:
        return [x.name for x in os.scandir(folder) if x.is_dir(follow_symlinks=False)]
    except OSError:
        return []


def przyjmij(cel, czytaj, rozmiar):
    """Zapisuje przysłany plik kawałkami i sprawdza, czy da się go czytać. -> (ścieżka, czy już był)"""
    if rozmiar <= 0:
        raise BladMangi(f"{cel.name}: plik jest pusty.")
    try:
        cel.parent.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(cel.parent).free < rozmiar + 200 * 2**20:
            raise BladMangi("Za mało miejsca na dysku z mangami.")
        fd, tmp = tempfile.mkstemp(prefix=".dodaje", suffix=".part", dir=cel.parent)
    except OSError as e:
        raise BladMangi(f"Nie mogę zapisywać w folderze na mangi: {cel.parent} ({e.strerror or e}). Sprawdź, czy dysk jest podłączony.") from None
    try:
        zostalo, suma = rozmiar, hashlib.sha256()
        with os.fdopen(fd, "wb") as f:
            while zostalo:
                b = czytaj(min(1 << 20, zostalo))
                if not b:
                    raise BladMangi(f"{cel.name}: przesyłanie zostało przerwane.")
                f.write(b)
                suma.update(b)
                zostalo -= len(b)
        for nr in range(1, 200):
            p = cel if nr == 1 else cel.with_name(f"{cel.stem} ({nr}){cel.suffix}")
            if not p.exists():
                break
            if p.is_file() and p.stat().st_size == rozmiar and _suma(p) == suma.digest():
                return p, True
        if cel.suffix.lower() in OBRAZKI:
            with open(tmp, "rb") as f:
                if not rodzaj_obrazu(f.read(32)):
                    raise BladMangi(f"{cel.name}: to nie jest obrazek.")
        else:
            _sprawdz(tmp, cel)
        os.replace(tmp, p)
        return p, False
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
        try:        # po nieudanym pliku nie zostaje pusty folder serii
            cel.parent.rmdir()
        except OSError:
            pass


def _suma(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").digest()


def _sprawdz(tmp, cel):
    with open(tmp, "rb") as f:
        glowa = f.read(1024)
    if cel.suffix.lower() == ".pdf":
        if b"%PDF" not in glowa:
            raise BladMangi(f"{cel.name}: to nie jest poprawny PDF.")
        return
    if glowa.startswith((b"Rar!", b"7z\xbc\xaf")):
        return
    try:
        with zipfile.ZipFile(tmp) as z:
            if cel.suffix.lower() == ".epub":
                _epub(z)
            elif not any(os.path.splitext(n)[1].lower() in OBRAZKI for n in z.namelist()):
                raise BladMangi("w środku nie ma stron z obrazkami.")
    except zipfile.BadZipFile:
        raise BladMangi(f"{cel.name}: plik jest uszkodzony.") from None
    except BladMangi as e:
        raise BladMangi(f"{cel.name}: {e}") from None


def usun(folder, pliki):
    """Kasuje tomy z dysku. Z folderu z obrazkami znikają tylko obrazki, a puste foldery po nich."""
    bledy = []
    for plik in pliki:
        try:
            p = sciezka(folder, plik)
            if p.is_dir():
                for x in list(p.iterdir()):
                    if x.is_file() and (x.suffix.lower() in OBRAZKI or x.name == "ComicInfo.xml"):
                        x.unlink()
                rodzic = p
            else:
                p.unlink()
                rodzic = p.parent
            while rodzic != Path(folder) and not any(rodzic.iterdir()):
                rodzic.rmdir()
                rodzic = rodzic.parent
            with LOCK:
                DANE["postep"].pop(plik, None)
                DANE["zakladki"].pop(plik, None)
        except BladMangi as e:
            bledy.append(f"{plik}: {e}")
        except OSError as e:
            bledy.append(f"{plik}: {e.strerror or e}")
    zapisz()
    return bledy


# ---------- postęp, zakładki, ustawienia ----------
def zapisz_postep(plik, n, czesc, ile_stron, koniec):
    with LOCK:
        x = DANE["postep"].setdefault(plik, {})
        x.update(p=max(0, min(n, ile_stron - 1)), f=round(min(1.0, max(0.0, czesc)), 4), n=ile_stron, at=round(time.time(), 1))
        nowy = koniec and not x.get("done")
        if koniec:
            x["done"] = True
        zapisz()
    if nowy:
        RUCH.set()
    return x


def oznacz(pliki, przeczytane):
    with LOCK:
        for plik in pliki:
            if przeczytane:
                x = DANE["postep"].setdefault(plik, {"p": 0, "f": 0, "n": 0})
                x.update(done=True, p=0, f=0)
                x.setdefault("at", 0)       # ręczne oznaczenie nie przesuwa serii w „Czytaj dalej”
            else:
                DANE["postep"].pop(plik, None)
        zapisz()
    if przeczytane:
        RUCH.set()


USTAWIENIA = {"mode": ("", "one", "two", "strip"), "rtl": (None, True, False), "fit": ("", "width", "orig"), "crop": (False, True), "shift": (False, True), "gap": (False, True)}


def ustaw(seria, zmiany):
    with LOCK:
        u = DANE["serie"].setdefault(seria, {}).setdefault("set", {})
        for k, v in zmiany.items():
            if k in USTAWIENIA and v in USTAWIENIA[k]:
                u[k] = v
        zapisz()
        return u


def zakladka(plik, n):
    """Dodaje albo zdejmuje. -> zakładki tomu"""
    with LOCK:
        z = set(DANE["zakladki"].get(plik) or [])
        z ^= {n}
        if z:
            DANE["zakladki"][plik] = sorted(z)
        else:
            DANE["zakladki"].pop(plik, None)
        zapisz()
        return sorted(z)


# ---------- AniList: okładki, opisy i zapis przeczytanych ----------
POLA = "id format countryOfOrigin title { romaji english native } synonyms chapters volumes status averageScore startDate { year } genres description(asHtml: false) coverImage { extraLarge } siteUrl"


def skrot(m):
    t = m.get("title") or {}
    opis = html.unescape(re.sub(r"<[^>]*>", "", m.get("description") or "")).strip()
    url = str((m.get("coverImage") or {}).get("extraLarge") or "")
    return {"id": m["id"], "title": t.get("english") or t.get("romaji") or t.get("native") or "?", "romaji": t.get("romaji") or "",
            "year": (m.get("startDate") or {}).get("year") or "", "country": m.get("countryOfOrigin") or "", "chapters": m.get("chapters") or 0, "volumes": m.get("volumes") or 0,
            "status": m.get("status") or "", "score": m.get("averageScore") or 0, "genres": (m.get("genres") or [])[:6], "text": re.sub(r"\n{3,}", "\n\n", opis)[:3000],
            "cover": url if url.startswith("https://") else ""}


def szukaj(tekst):
    d = anime.pytaj("query($t: String) { Page(perPage: 12) { media(search: $t, type: MANGA, format_not: NOVEL) { " + POLA + " } } }", t=tekst)
    return [m for m in (d.get("Page") or {}).get("media") or [] if m]


def dopasuj(nazwa):
    """Tylko pewne trafienie: ten sam tytuł albo synonim. -> wpis albo None"""
    cel = anime.uprosc(nazwa)
    return next((skrot(m) for m in szukaj(nazwa) if cel and cel in {anime.uprosc(t) for t in anime.tytuly(m)}), None)


def powiaz(seria, nr):
    """Ręczny wybór; nr 0 = bez AniList"""
    al = {}
    if nr:
        m = anime.pytaj("query($n: Int) { Media(id: $n, type: MANGA) { " + POLA + " } }", n=nr).get("Media")
        if not m:
            raise BladMangi("AniList nie zna tej mangi.")
        al = skrot(m)
    with LOCK:
        s = DANE["serie"].setdefault(seria, {})
        s.update(al=al, tried=time.time())
        zapisz()
    RUCH.set()


def brakuje(nazwy):
    """Serie bez okładki z AniList, których dawno nie szukaliśmy."""
    return [n for n in nazwy if "al" not in DANE["serie"].get(n, {}) and time.time() - DANE["serie"].get(n, {}).get("tried", 0) > 7 * 86400]


LISTY = {"klucz": None, "czas": 0.0, "dane": {}}
LISTY_LOCK = threading.Lock()


def listy(token="", nazwa="", swieze=False):
    """Lista mang z konta AniList -> {numer: {status, progress, volumes, score 0-100, title, cover, chapters}}. Bez tokenu czyta publiczną listę."""
    if not (token or nazwa):
        return {}
    with LISTY_LOCK:
        k = (bool(token), nazwa)
        if LISTY["klucz"] == k and not swieze and time.time() - LISTY["czas"] < 600:
            return LISTY["dane"]
        konto = {"i": anime.pytaj("query { Viewer { id } }", token=token)["Viewer"]["id"]} if token else {"n": nazwa}
        d = anime.pytaj("query($n: String, $i: Int) { MediaListCollection(userName: $n, userId: $i, type: MANGA) { lists { entries { mediaId status progress progressVolumes updatedAt score(format: POINT_100) "
                        "media { title { english romaji native } chapters coverImage { large } } } } } }", token=token, **konto).get("MediaListCollection")
        if d is None:
            raise anime.BladAnime("AniList nie pokazał Twojej listy mang. Sprawdź, czy konto istnieje i lista jest publiczna.")
        out = {}
        for e in (e for l in d.get("lists") or [] for e in l.get("entries") or []):
            m = e.get("media") or {}
            url = str((m.get("coverImage") or {}).get("large") or "")
            out[e["mediaId"]] = {"status": e.get("status") or "", "progress": e.get("progress") or 0, "volumes": e.get("progressVolumes") or 0, "score": e.get("score") or 0, "at": e.get("updatedAt") or 0,
                                 "title": next(iter(anime.tytuly(m)), "?"), "chapters": m.get("chapters") or 0, "cover": url if url.startswith("https://") else ""}
        LISTY.update(klucz=k, czas=time.time(), dane=out)
        return out


def zapisz_wpis(token, nr, **pola):
    """pola: status, progress, progressVolumes"""
    typy = {"status": "MediaListStatus", "progress": "Int", "progressVolumes": "Int"}
    pola = {k: v for k, v in pola.items() if k in typy}
    if not anime.pytaj("mutation($m: Int, " + ", ".join(f"${k}: {typy[k]}" for k in pola) + ") { SaveMediaListEntry(mediaId: $m, " + ", ".join(f"{k}: ${k}" for k in pola) + ") { id } }",
                       token=token, m=nr, **pola).get("SaveMediaListEntry"):
        raise anime.BladAnime("AniList nie zapisał zmiany. Spróbuj później.")
    LISTY["czas"] = 0.0


NA_DYSKU = {}       # nazwa serii -> liczba tomów, z ostatniego przeglądu folderu


def na_dysku():
    """-> {numer AniList: {name, count, done}} dla serii z folderu na mangi"""
    out = {}
    for nazwa, tomy in list(NA_DYSKU.items()):
        nr = ((DANE["serie"].get(nazwa) or {}).get("al") or {}).get("id")
        if nr:
            out[nr] = {"name": nazwa, "count": len(tomy), "done": sum(bool((DANE["postep"].get(f) or {}).get("done")) for f in tomy)}
    return out


def przeczytane(tomy):
    """-> (rozdział, tom), do których doszło czytanie"""
    roz = tom_ = 0
    for x in tomy:
        if not (DANE["postep"].get(x["file"]) or {}).get("done"):
            continue
        if x["ch"]:
            roz = max(roz, int(x["ch"][1]))
        elif x["vol"]:
            tom_ = max(tom_, int(x["vol"][1]))
    return roz, tom_


def z_anilist(konto, wszystkie, moje):
    """To, co na AniList jest przeczytane, oznaczamy też tutaj. Tylko gdy postęp tam urósł, żeby ręczne odznaczenie nie wracało."""
    zmiana = False
    with LOCK:
        for nazwa, tomy in wszystkie.items():
            s = DANE["serie"].get(nazwa) or {}
            nr = (s.get("al") or {}).get("id")
            e, klucz = moje.get(nr), f"{konto}:{nr}"
            if not e:
                continue
            teraz, bylo = [e["progress"], e["volumes"]], (s.get("seen") or {}).get(klucz) or [0, 0]
            if teraz == bylo:
                continue
            for x in tomy:
                if x["ch"] and bylo[0] < x["ch"][1] <= teraz[0] or x["vol"] and not x["ch"] and bylo[1] < x["vol"][1] <= teraz[1]:
                    p = DANE["postep"].setdefault(x["file"], {"p": 0, "f": 0, "n": 0, "at": 0})
                    p["done"] = True
            s.setdefault("seen", {})[klucz] = teraz
            zmiana = True
        if zmiana:
            zapisz()


def na_anilist(token, konto, wszystkie, moje, przerwa=2.2):
    """Zapisuje przeczytane rozdziały. Postęp na AniList nigdy nie maleje, a ukończonych i czytanych od nowa nie ruszamy."""
    for nazwa, tomy in wszystkie.items():
        s = DANE["serie"].get(nazwa) or {}
        nr = (s.get("al") or {}).get("id")
        roz, tom_ = przeczytane(tomy)
        klucz = f"{konto}:{nr}"
        if not nr or not (roz or tom_) or (s.get("sent") or {}).get(klucz) == [roz, tom_]:
            continue
        e = moje.get(nr) or {}
        # numeracja z pliku bywa inna niż na AniList, więc nie wychodzimy poza znaną liczbę
        r, t = min(roz, s["al"].get("chapters") or roz), min(tom_, s["al"].get("volumes") or tom_)
        if e.get("status") not in ("COMPLETED", "REPEATING") and (r > e.get("progress", 0) or t > e.get("volumes", 0)):
            koniec = r and r == s["al"].get("chapters") or t and t == s["al"].get("volumes")
            pola = {k: v for k, v, b in (("progress", r, e.get("progress", 0)), ("progressVolumes", t, e.get("volumes", 0))) if v > b}
            zapisz_wpis(token, nr, status="COMPLETED" if koniec else "CURRENT", **pola)
            time.sleep(przerwa)
        with LOCK:
            s = DANE["serie"].setdefault(nazwa, {})
            s.setdefault("sent", {})[klucz] = [roz, tom_]
            # własnego zapisu nie bierzemy potem za zmianę zrobioną na AniList
            s.setdefault("seen", {})[klucz] = [max(r, e.get("progress", 0)), max(t, e.get("volumes", 0))]
            zapisz()


def pilnuj(koniec, folder, konto):
    """Wątek w tle. konto() -> (token, nazwa, czy synchronizować)"""
    RUCH.set()      # pierwszy przegląd od razu, bo z NA_DYSKU korzystają też Rekomendacje
    while not koniec():
        RUCH.wait(600)
        RUCH.clear()
        try:
            wszystkie = serie(folder())
            NA_DYSKU.clear()
            NA_DYSKU.update({n: [x["file"] for x in l] for n, l in wszystkie.items()})
            nowe = brakuje(wszystkie)
            SZUKA.update(trwa=bool(nowe), blad="")
            for nazwa in nowe:
                al = dopasuj(nazwa)
                with LOCK:
                    s = DANE["serie"].setdefault(nazwa, {})
                    s["tried"] = time.time()
                    if al and "al" not in s:
                        s["al"] = al
                    zapisz()
                time.sleep(2.2)
            SZUKA["trwa"] = False
            token, konto_, synchro = konto()
            if token and synchro and wszystkie:
                moje = listy(token, konto_, swieze=True)        # przed zapisem zawsze świeży stan
                z_anilist(konto_, wszystkie, moje)
                na_anilist(token, konto_, wszystkie, moje)
        except Exception as e:      # spróbujemy znowu za 10 minut
            SZUKA.update(trwa=False, blad=str(e) if isinstance(e, anime.BladAnime) else "")
            print("Mangi, AniList:", e)


# ---------- widoki dla strony ----------
def lista(folder):
    out = []
    for nazwa, tomy in serie(folder).items():
        s = DANE["serie"].get(nazwa) or {}
        al = s.get("al") or {}
        post = [DANE["postep"].get(x["file"]) or {} for x in tomy]
        ost = max((p.get("at") or 0 for p in post), default=0)
        out.append({"name": nazwa, "title": al.get("title") or "", "cover": al.get("cover", ""), "file": tomy[0]["file"], "count": len(tomy), "done": sum(bool(p.get("done")) for p in post),
                    "added": max(x["at"] for x in tomy), "read": ost, "next": nastepny(tomy) if ost else None})
    return sorted(out, key=lambda x: naturalnie(x["name"]))


def nastepny(tomy):
    """Co czytać dalej: zaczęty tom, a gdy ostatni jest skończony, pierwszy nieprzeczytany po nim."""
    post = [DANE["postep"].get(x["file"]) or {} for x in tomy]
    i = max(range(len(tomy)), key=lambda n: post[n].get("at") or 0)
    if post[i].get("done") or not post[i]:
        i = next((n for n in [*range(i, len(tomy)), *range(i)] if not post[n].get("done")), None)
        if i is None:
            return None
    p = post[i]
    return {"file": tomy[i]["file"], "title": tomy[i]["title"], "page": p.get("p", 0), "pages": p.get("n", 0)}


def seria(folder, nazwa):
    tomy = serie(folder).get(nazwa)
    if not tomy:
        raise BladMangi("Tej serii nie ma już w folderze na mangi.")
    s = DANE["serie"].get(nazwa) or {}
    items = []
    for x in tomy:
        p = DANE["postep"].get(x["file"]) or {}
        items.append({**{k: x[k] for k in ("file", "title", "kind", "size", "at")}, "page": p.get("p", 0), "pages": p.get("n", 0), "done": bool(p.get("done")), "read": p.get("at", 0),
                      "marks": DANE["zakladki"].get(x["file"]) or []})
    return {"name": nazwa, "al": s.get("al") or None, "set": s.get("set") or {}, "items": items, "next": nastepny(tomy)}


def otwarty(folder, plik):
    """Wszystko, czego czytnik potrzebuje na start"""
    p = sciezka(folder, plik)
    t = tom(p)
    nazwa, tomy = next(((n, l) for n, l in serie(folder).items() if any(x["file"] == plik for x in l)), (plik, [{"file": plik, "title": p.stem}]))
    i = next(n for n, x in enumerate(tomy) if x["file"] == plik)
    s = DANE["serie"].get(nazwa) or {}
    x = DANE["postep"].get(plik) or {}
    kraj = (s.get("al") or {}).get("country")
    od_nowa = x.get("done") and x.get("p", 0) >= len(t["pages"]) - 2       # skończony tom otwieramy od początku
    return {"file": plik, "series": nazwa, "title": tomy[i]["title"], "pages": t["pages"], "toc": t["toc"], "strip": t["strip"],
            "rtl": t["rtl"] if t["rtl"] is not None else kraj not in ("KR", "CN", "TW") and not t["strip"],
            "set": s.get("set") or {}, "marks": DANE["zakladki"].get(plik) or [], "page": 0 if od_nowa else min(x.get("p", 0), len(t["pages"]) - 1), "frac": 0 if od_nowa else x.get("f", 0),
            "at": x.get("at", 0), "done": bool(x.get("done")), "nr": i, "items": [{"file": y["file"], "title": y["title"], "done": bool((DANE["postep"].get(y["file"]) or {}).get("done"))} for y in tomy]}
