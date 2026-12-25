"""Plakaty na dysku, żeby ekrany nie pobierały tych samych obrazków z internetu za każdym razem.

Strona prosi o plakat aplikację. Gdy jest na dysku, dostaje go od razu. Gdy go nie ma, przeglądarka jest odsyłana prosto
do źródła, a aplikacja w tle zapisuje kopię na następny raz, więc nigdy nie jest wolniej niż bez kopii."""
import hashlib
import os
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# tylko strony z plakatami, z których korzystają katalogi; aplikacja nie może służyć do pobierania czegokolwiek
SKAD = {"images.metahub.space", "live.metahub.space", "episodes.metahub.space", "image.tmdb.org", "s4.anilist.co", "media.kitsu.app", "media.kitsu.io"}
SWIEZY = 30 * 86400             # po tylu dniach sprawdzamy, czy plakat się nie zmienił; do tego czasu i tak widać stary
NAJWIECEJ = 400_000_000         # bajtów na dysku; najdawniej pobrane znikają pierwsze
PRZERWA = 6 * 3600              # po nieudanym pobraniu
STAN = {"folder": None, "zapisane": 0}
LOCK = threading.Lock()
W_TOKU, PONOW = set(), {}
PRACOWNICY = ThreadPoolExecutor(3, thread_name_prefix="plakaty")


def otworz(folder):
    STAN["folder"] = Path(folder)
    PRACOWNICY.submit(sprzataj)


def dozwolony(url):
    try:
        u = urllib.parse.urlsplit(url)
        return u.scheme == "https" and u.netloc in SKAD
    except ValueError:
        return False


class _Przekierowanie(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not dozwolony(newurl):
            raise OSError("plakat przeniesiony na nieznaną stronę")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


SIEC = []       # wczytanie certyfikatów trwa, więc dopiero przy pierwszym pobraniu


def rodzaj(b):
    if b[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "image/webp"
    return "image/gif" if b[:4] == b"GIF8" else ""


def plik(url):
    return STAN["folder"] / (hashlib.sha1(url.encode("utf-8", "replace")).hexdigest() + ".img")


def pobierz(url):
    try:
        if not SIEC:
            SIEC.append(urllib.request.build_opener(_Przekierowanie))
        r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (StremioPicker/1.0)"})
        with SIEC[0].open(r, timeout=20) as o:
            b = o.read(5_000_001)
        if not rodzaj(b) or len(b) > 5_000_000:
            raise OSError("to nie jest plakat")
        p = plik(url)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_bytes(b)
        os.replace(tmp, p)
        STAN["zapisane"] += 1
        if STAN["zapisane"] % 500 == 0:
            sprzataj()
    except Exception:       # brak kopii niczego nie psuje: przeglądarka weźmie plakat ze źródła
        PONOW[url] = time.time() + PRZERWA
    finally:
        with LOCK:
            W_TOKU.discard(url)


def zamow(url):
    """Kopia w tle, jeśli jej nie ma albo jest stara."""
    if not STAN["folder"] or not dozwolony(url) or PONOW.get(url, 0) > time.time():
        return
    try:
        if time.time() - plik(url).stat().st_mtime < SWIEZY:
            return
    except OSError:
        pass
    with LOCK:
        if url in W_TOKU or len(W_TOKU) > 3000:
            return
        W_TOKU.add(url)
    try:
        PRACOWNICY.submit(pobierz, url)
    except RuntimeError:        # program się zamyka
        pass


def daj(url):
    """-> (obraz, typ) z dysku albo None. Brakujący i dawno pobrany zamawia w tle."""
    if not STAN["folder"]:
        return None
    try:
        b = plik(url).read_bytes()
    except OSError:
        b = b""
    zamow(url)
    return (b, rodzaj(b)) if rodzaj(b) else None


def zatrzymaj():
    """Bez tego zamykany program czekałby na wszystkie zamówione plakaty."""
    PRACOWNICY.shutdown(wait=False, cancel_futures=True)


def sprzataj():
    """Pilnuje rozmiaru folderu."""
    try:
        pliki = sorted((x.stat().st_mtime, x.stat().st_size, x.path) for x in os.scandir(STAN["folder"]))
    except OSError:
        return
    razem = sum(r for _, r, _ in pliki)
    for _, r, p in pliki:
        if razem <= NAJWIECEJ:
            break
        try:
            os.remove(p)
            razem -= r
        except OSError:
            pass
