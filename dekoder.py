"""Aplikacja Komado na dekoder z Android TV: biblioteka, filmy i pobieranie na dekoder po sieci domowej.

Działa na osobnym serwerze, wyłączonym, dopóki użytkownik go nie włączy. Wpuszcza tylko urządzenia, które sam sparował,
i tylko do oglądania: nie da się stąd niczego szukać, pobierać z internetu, usuwać ani zmieniać w ustawieniach.
Źródła aplikacji: android/.
"""
import hashlib
import ipaddress
import json
import os
import re
import secrets
import socket
import tempfile
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import aktualizacja
import biblioteka
import odtwarzacz
import offline
import okno
import plakaty
import przesylanie
import samsung

PORT = int(os.environ.get("PICKER_DEKODER_PORT", "8777" if okno.TEST else "8767"))     # stały, bo dekoder szuka komputera po porcie
PROSBA_S = 300              # tyle sekund jest ważna prośba o połączenie
NAJWIECEJ_PROSB = 5
LOCK = threading.RLock()
STAN = {"serwer": None, "chce": False, "pilnuje": False, "blad": "", "id": "", "gra": 0, "apk": None, "wersja": (0, {})}
SPAROWANE = []              # {"id", "name", "hash", "at"}; samego klucza nie zapisujemy
PROSBY = {}                 # sekret dekodera -> {"id", "name", "code", "at", "state", "token"}
SCIEZKI = {}                # numer pliku -> ścieżka; dekoder nie zna ścieżek na dysku
# podstawia aplikacja:
zapisz = lambda dane: None                  # dane = {"on", "id", "devices"}
powiadom = lambda nazwa, kod: None          # ktoś prosi o połączenie
odswiez = lambda: None                      # przegląd biblioteki, jeśli dawno go nie było
odcinki_z_sieci = lambda vid: []            # zdjęcia i opisy odcinków
ustawienia = lambda: {}                     # {"lang": język napisów, "token": klucz GitHuba}
odtwarzanie = lambda zmiana=None: {}         # język dźwięku i wygląd napisów, wspólne z odtwarzaczem na komputerze
zainstaluj = lambda: None                   # ffmpeg, gdy go nie ma
oznacz = lambda sciezki, tak, kiedy: None    # ręczne „obejrzane” albo jego cofnięcie
uzywane = lambda: None                      # ktoś korzysta z aplikacji

TYPY = {**przesylanie.MIME, ".mpg": "video/mpeg", ".mpeg": "video/mpeg", ".wmv": "video/x-ms-wmv"}
KOPIOWANE = {"subrip", "ass", "ssa", "hdmv_pgs_subtitle", "dvd_subtitle", "webvtt"}     # napisy, które mieszczą się w MKV bez zmian


class BladDekodera(Exception):
    """Komunikat dla użytkownika."""


# ---------- włączanie i parowanie ----------
def otworz(dane):
    """Ustawienia z poprzedniego uruchomienia. Serwer rusza tylko wtedy, gdy był włączony."""
    with LOCK:
        SPAROWANE[:] = [x for x in dane.get("devices") or [] if isinstance(x, dict) and {"id", "name", "hash"} <= set(x)]
        STAN["id"] = str(dane.get("id") or "") or secrets.token_hex(8)
    if dane.get("on"):
        wlacz(False)


def _zapisz():
    zapisz({"on": STAN["chce"], "id": STAN["id"], "devices": [dict(x) for x in SPAROWANE]})


def _sprobuj():
    """-> czy serwer działa. Port bywa chwilę zajęty, bo po aktualizacji kończy się jeszcze poprzednia kopia Komado."""
    with LOCK:
        if not STAN["chce"] or STAN["serwer"]:
            return True
        try:
            s = Serwer(("0.0.0.0", PORT), Obsluga)
        except OSError as e:
            if not STAN["blad"]:
                print(f"Dekoder: port {PORT}:", e)
            STAN["blad"] = f"Port {PORT} jest jeszcze zajęty. Komado próbuje dalej samo, zwykle trwa to do pół minuty. Jeśli to nie minie, uruchom ponownie komputer."
            return False
        STAN.update(serwer=s, blad="")
        threading.Thread(target=s.serve_forever, daemon=True).start()
        return True


def _pilnuj():
    nr = 0
    while True:
        time.sleep(2 if nr < 60 else 15)
        nr += 1
        with LOCK:
            if _sprobuj():
                STAN["pilnuje"] = False
                return


def wlacz(zapamietaj=True):
    with LOCK:
        STAN["chce"] = True
        if not _sprobuj() and not STAN["pilnuje"]:
            STAN["pilnuje"] = True
            threading.Thread(target=_pilnuj, daemon=True).start()
        if zapamietaj:
            _zapisz()


def wylacz(zapamietaj=True):
    """zapamietaj=False: tylko zwalnia port przed aktualizacją, nowa wersja włączy się sama."""
    with LOCK:
        s, STAN["serwer"] = STAN["serwer"], None
        STAN.update(chce=False, blad="")
        PROSBY.clear()
        if zapamietaj:
            _zapisz()
    if s:
        s.shutdown()
        s.server_close()
        s.rozlacz()


def stan():
    _stare_prosby()
    with LOCK:
        on = bool(STAN["serwer"])
        return {"on": on, "trying": STAN["chce"] and not on, "error": STAN["blad"], "devices": [{k: x.get(k) for k in ("id", "name", "at")} for x in SPAROWANE],
                "asks": [{k: p[k] for k in ("id", "name", "code")} for p in PROSBY.values() if p["state"] == "czeka"],
                "urls": [f"http://{a}:{PORT}" for a in sorted(przesylanie.adresy(), key=lambda a: not a.startswith("192.168."))
                         if ipaddress.ip_address(a).is_private] if on else [],
                "firewall": on and przesylanie.zapora_blokuje(PORT)}


def rozkaz(b):
    """Przyciski z ustawień na komputerze."""
    co, nr = b.get("do"), str(b.get("id") or "")
    if co == "on":
        wlacz()
    elif co == "off":
        wylacz()
    elif co == "firewall":
        przesylanie.odblokuj(PORT)
    elif co in ("tak", "nie"):
        with LOCK:
            p = next((p for p in PROSBY.values() if p["id"] == nr and p["state"] == "czeka"), None)
            if not p:
                raise BladDekodera("Ta prośba już wygasła. Połącz się na dekoderze jeszcze raz.")
            if co == "nie":
                p["state"] = "nie"
            else:
                p.update(state="tak", token=secrets.token_urlsafe(32))
                SPAROWANE.append({"id": secrets.token_hex(6), "name": p["name"], "hash": skrot(p["token"]), "at": time.time()})
                _zapisz()
    elif co == "usun":
        with LOCK:
            SPAROWANE[:] = [x for x in SPAROWANE if x["id"] != nr]
            _zapisz()
    else:
        raise BladDekodera("Nieznana operacja")
    return stan()


def skrot(token):
    return hashlib.sha256(token.encode()).hexdigest()


def znany(naglowek):
    """Czy to sparowane urządzenie."""
    typ, _, token = str(naglowek or "").partition(" ")
    if typ != "Bearer" or not token:
        return False
    h = skrot(token)
    with LOCK:
        return any(secrets.compare_digest(h, str(x["hash"])) for x in SPAROWANE)


def _stare_prosby():
    with LOCK:
        for s in [s for s, p in PROSBY.items() if time.time() - p["at"] > PROSBA_S]:
            del PROSBY[s]


def popros(nazwa):
    """Dekoder chce się połączyć. Ten sam kod widać na telewizorze i na komputerze, więc wiadomo, komu się pozwala."""
    _stare_prosby()
    nazwa = re.sub(r"[^\w .,()+-]", "", str(nazwa))[:40].strip() or "Dekoder"
    with LOCK:
        if sum(p["state"] == "czeka" for p in PROSBY.values()) >= NAJWIECEJ_PROSB:
            raise BladDekodera("Za dużo prób połączenia. Spróbuj za kilka minut.")
        sekret, kod = secrets.token_urlsafe(24), f"{secrets.randbelow(10000):04d}"
        PROSBY[sekret] = {"id": secrets.token_hex(6), "name": nazwa, "code": kod, "at": time.time(), "state": "czeka", "token": ""}
    threading.Thread(target=powiadom, args=(nazwa, kod), daemon=True).start()
    return {"secret": sekret, "code": kod}


def odpowiedz_na_prosbe(sekret):
    """Klucz wydajemy raz; potem prośba znika."""
    _stare_prosby()
    with LOCK:
        p = PROSBY.get(sekret)
        if not p:
            return {"state": "wygasla"}
        if p["state"] != "czeka":
            del PROSBY[sekret]
        return {"state": p["state"], "token": p["token"]}


# ---------- biblioteka ----------
def numer(sciezka):
    return hashlib.sha256(sciezka.encode("utf-8", "surrogatepass")).hexdigest()[:20]


def sciezka(nr):
    """Tylko pliki z biblioteki, które teraz widać na dysku."""
    nr = str(nr or "")
    if nr not in SCIEZKI or not biblioteka.zna(SCIEZKI[nr]):
        with biblioteka.LOCK:
            wszystkie = list(biblioteka.DANE["pliki"])
        SCIEZKI.clear()
        SCIEZKI.update({numer(s): s for s in wszystkie})
    s = SCIEZKI.get(nr)
    if not s or not os.path.isfile(s):
        raise BladDekodera("Nie widzę tego pliku. Mógł zostać usunięty albo przeniesiony, albo dysk jest odłączony.")
    return s


def spis():
    odswiez()
    l = biblioteka.spis()
    for x in l["items"]:
        x.pop("eps", None)
    return {"items": l["items"], "busy": l["busy"], "recent": [_bez_sciezki(x) for x in odtwarzacz.ostatnie()]}


def _bez_sciezki(x):
    x = dict(x)
    x["id"] = numer(x.pop("path"))
    return x


def miejsce(s):
    """Gdzie przerwano i kiedy (w milisekundach, jak na dekoderze)."""
    with odtwarzacz.LOCK:
        return {**odtwarzacz.pozycja(s), "at": round((odtwarzacz.DANE["pozycje"].get(s) or {}).get("at", 0) * 1000)}


def pozycja(klucz):
    p = biblioteka.pozycja(klucz)
    if not p:
        raise BladDekodera("Tej pozycji nie ma już w bibliotece.")
    for f in p["files"]:
        f["watch"] = miejsce(f["path"])
    p["files"] = [_bez_sciezki(f) for f in p["files"]]
    return {k: p[k] for k in ("key", "kind", "name", "year", "poster", "background", "description", "runtime", "rating", "genres", "files")}


def miniatury(klucz):
    p = biblioteka.pozycja(klucz)
    if not p or p["kind"] != "series" or not p["id"]:
        return []
    return [{"season": e["season"], "episode": e["episode"], "thumb": e.get("thumb") or "", "name": e.get("name") or "", "overview": e.get("overview") or ""}
            for e in odcinki_z_sieci(p["id"])]


def gotowy_odtwarzacz():
    if not odtwarzacz.programy():
        zainstaluj()
        raise BladDekodera("Komputer przygotowuje odtwarzacz. Potrwa to kilka minut, spróbuj potem jeszcze raz.")


def z_wybranym(x):
    """Aplikacje sprzed ustawień języka patrzą tylko na „main”, więc oznaczamy tak ścieżkę w wybranym języku."""
    return {**x, "audio": [{**a, "main": a["i"] == x["pref"]} for a in x["audio"]]} if x["pref"] >= 0 else x


def film(nr):
    """Wszystko, czego dekoder potrzebuje, żeby zagrać albo pobrać ten plik."""
    s = sciezka(nr)
    gotowy_odtwarzacz()
    o, n, dalej = odtwarzacz.sonda(s), odtwarzacz.nazwa(s), odtwarzacz.nastepny(s)
    x, v = odtwarzacz.opis(o, s), odtwarzacz.obraz(o)
    kodeki = {t["index"]: t.get("codec_name") or "" for t in o["streams"]}
    return {"id": nr, "key": n["key"], "kind": n["kind"], "name": n["name"], "title": n["title"], "season": n["season"], "episode": n["episode"],
            "poster": n["poster"], "background": n["background"], "size": os.path.getsize(s), "ext": Path(s).suffix.lower(), "dur": x["dur"], "height": x["height"], "rate": x["rate"],
            "video": kodeki[v["index"]], "bit10": "10" in str(v.get("pix_fmt")), "qualities": [q for q in odtwarzacz.JAKOSCI if q <= max(x["height"], 360)],
            "audio": [{**a, "codec": kodeki[a["i"]]} for a in z_wybranym(x)["audio"]], "pref": x["pref"], "subs": x["subs"], "lang": ustawienia().get("lang") or "pl",
            "delays": odtwarzacz.przesuniecia(s), "watch": miejsce(s), "next": numer(dalej) if dalej else ""}


def zapisz_miejsce(b):
    """Miejsce w filmie. Dekoder bez połączenia odkłada je na później, więc starsze niż to na komputerze pomijamy."""
    s, kiedy = sciezka(b.get("id")), time.time() - max(0.0, float(b.get("ago") or 0))
    with odtwarzacz.LOCK:
        if (odtwarzacz.DANE["pozycje"].get(s) or {}).get("at", 0) > kiedy + 2:
            return {}
    odtwarzacz.zapisz_pozycje(s, float(b["pos"]), float(b["dur"]), bool(b.get("end")))
    return {}


def oznacz_obejrzane(b):
    """Ręczne oznaczenie z telewizora, być może sprzed chwili, gdy nie było połączenia."""
    pliki, blad = [], None
    for nr in list(b["ids"])[:2000]:
        try:
            pliki.append(sciezka(nr))
        except BladDekodera as e:
            blad = e
    if blad and not pliki:
        raise blad
    oznacz(pliki, bool(b["on"]), time.time() - max(0.0, float(b.get("ago") or 0)))
    return {}


def napisy(nr, ktore, od=0.0):
    """Napisy tekstowe jako SRT, z czasem liczonym od podanej sekundy. Te z wnętrza filmu bierze dekoder, który pobrał go, zanim je dodano."""
    return przesylanie.plik_napisow(przesylanie.kwestie(sciezka(nr), str(ktore)), -od, False)


# ---------- strumień, gdy dekoder nie zna formatu ----------
def strumien(s, od, dzwiek, h264, jakosc):
    """ffmpeg wysyłający MKV od podanej sekundy, z czasem od zera i ze wszystkimi napisami z pliku. -> (proces, plik z błędami)"""
    o, ff = odtwarzacz.sonda(s), odtwarzacz.programy()[0]
    v, a = odtwarzacz.obraz(o), przesylanie.sciezka_dzwieku(o, dzwiek)
    if not v:
        raise BladDekodera("W tym pliku nie ma obrazu.")
    szer, kbps, kbps_dzwieku = odtwarzacz.JAKOSCI.get(jakosc) or (1920, 0, 0)
    h264 = h264 or bool(kbps)
    zapas = .14 if od > 0 and not h264 else 0       # patrz przesylanie.strumien
    cmd = [ff, "-v", "error", "-nostdin"]
    if od > 0:
        cmd += [*(["-noaccurate_seek"] if zapas else []), "-ss", f"{od + zapas:.3f}"]
    cmd += ["-i", s, "-map", f"0:{v['index']}"]
    if a:
        kan = min(int(a.get("channels") or 2), 2 if kbps else 6)
        cmd += ["-map", f"0:{a['index']}", "-c:a", "aac", "-ac", kan, "-ar", "48000", "-b:a", f"{kbps_dzwieku or (384 if kan > 2 else 192)}k",
                "-af", f"aresample=async=1000:first_pts={round(-zapas * 48000)}"]
    cmd += ["-vf", odtwarzacz.filtr_obrazu(ff, v, szer), "-c:v", *odtwarzacz.koder(ff, kbps), "-g", "48"] if h264 else ["-c:v", "copy"]
    for n, t in enumerate(sciezki_napisow(o)):
        cmd += ["-map", f"0:{t['index']}", f"-c:s:{n}", "copy" if t["codec_name"] in KOPIOWANE else "srt"]
    # bez krótszego przeplotu ffmpeg czekałby z wysyłaniem na najbliższy napis
    cmd += ["-dn", "-map_chapters", "-1", "-max_muxing_queue_size", "4096", "-max_interleave_delta", "500000", "-flush_packets", "1", "-f", "matroska", "pipe:1"]
    bledy = tempfile.TemporaryFile()
    return odtwarzacz.proces(cmd, stderr=bledy), bledy


def sciezki_napisow(o):
    return [t for t in o["streams"] if t.get("codec_type") == "subtitle" and t.get("codec_name") in KOPIOWANE | odtwarzacz.TEKSTOWE]


# ---------- mniejszy albo zgodny plik do pobrania ----------
def przygotuj(b):
    """Ta sama kolejka co „Na iPada lub Maca”: MP4 z napisami do włączenia. -> numer w kolejce"""
    s, q = sciezka(b.get("id")), int(b.get("q") or 0)
    if q and q not in odtwarzacz.JAKOSCI:
        raise BladDekodera("Nie znam takiej jakości.")
    nowy = offline.dodaj([s], ustawienia().get("lang") or "pl", "auto", int(b.get("audio", -1)), False, q)
    with offline.LOCK:
        x = next((x for x in reversed(offline.LISTA) if x["path"] == s and x["q"] == q and not x["burn"]), None)
        if not x:
            raise BladDekodera("Nie udało się zacząć przygotowywania pliku.")
        if nowy:
            x["tv"] = True
        return {"ready": x["id"]}


def przygotowany(nr):
    x = next((x for x in offline.lista() if secrets.compare_digest(x["id"].encode(), str(nr).encode())), None)
    if not x:
        raise BladDekodera("Tego pliku już nie ma na komputerze. Pobierz go jeszcze raz.")
    return {k: x.get(k) for k in ("state", "size", "error", "pct", "eta")}


def usun_przygotowany(nr):
    """Tylko pliki zrobione dla dekodera, żeby nie zniknął ten, który ktoś przygotował na iPada."""
    with offline.LOCK:
        moj = any(x["id"] == nr and x.get("tv") for x in offline.LISTA)
    if moj:
        offline.usun(nr)
    return {}


# ---------- plik instalacyjny ----------
def wersja():
    """Najnowsza wydana wersja: {"code", "name", "sha256"}. Puste, gdy nie wiadomo, bo nie było internetu."""
    do_kiedy, w = STAN["wersja"]
    if time.time() < do_kiedy:
        return w
    try:
        d = json.loads(aktualizacja.pytaj("contents/android/wersja.json", ustawienia().get("token"), "application/vnd.github.raw+json", 15))
        w, na = {"code": int(d["code"]), "name": str(d["name"]), "sha256": str(d["sha256"])}, 600
    except (aktualizacja.BladAktualizacji, ValueError, KeyError, TypeError):
        na = 60
    STAN["wersja"] = (time.time() + na, w)
    return w


def _aktualny(p):
    if not p.exists():
        return False
    w = wersja()
    return hashlib.sha256(p.read_bytes()).hexdigest() == w["sha256"] if w else time.time() - p.stat().st_mtime < 600


def apk():
    """Najnowsza aplikacja z GitHuba, a bez internetu ostatnio pobrana."""
    p = STAN["apk"]
    try:
        if not _aktualny(p):
            b = aktualizacja.pytaj("contents/android/Komado.apk", ustawienia().get("token"), "application/vnd.github.raw+json", 60)
            if b[:4] != b"PK\x03\x04":
                raise aktualizacja.BladAktualizacji("To, co przyszło z GitHuba, nie jest aplikacją.")
            tmp = p.with_suffix(".tmp")
            tmp.write_bytes(b)
            os.replace(tmp, p)
    except aktualizacja.BladAktualizacji as e:
        if not p.exists():
            raise BladDekodera(f"Nie udało się pobrać aplikacji. {e}")
    return p


STRONA = """<!DOCTYPE html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Komado na dekoder</title>
<body style="margin:0;min-height:100vh;display:grid;place-content:center;justify-items:center;gap:24px;background:#0b0a11;color:#f4f2fa;font:20px system-ui,sans-serif;text-align:center">
<h1 style="margin:0">Komado na Android TV</h1><a href="/komado.apk" autofocus style="padding:18px 36px;border-radius:14px;background:#7650ee;color:#fff;text-decoration:none;font-weight:700">Pobierz aplikację</a></body></html>"""


# ---------- serwer ----------
class Obsluga(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 60        # bezczynne połączenie; wysyłanie filmu ma własny limit

    def log_message(self, *a):
        pass

    def setup(self):
        super().setup()
        self.server.polaczenia.add(self.connection)

    def finish(self):
        self.server.polaczenia.discard(self.connection)
        super().finish()

    def wyslij(self, kod, dane, typ="application/json; charset=utf-8", **inne):
        b = dane if isinstance(dane, bytes) else dane.encode() if isinstance(dane, str) else json.dumps(dane, ensure_ascii=False).encode()
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(b)))
        for k, w in {"Cache_Control": "no-store", "Access_Control_Allow_Origin": "*", **inne}.items():      # Samsung: aplikacja to strona z innego adresu, a dostęp i tak daje dopiero klucz
            self.send_header(k.replace("_", "-"), w)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(b)

    def do_GET(self):
        self.obsluz({})

    do_HEAD = do_GET

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 <= n <= 100_000:
                raise ValueError
            b = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(b, dict):
                raise ValueError
        except ValueError:
            self.close_connection = True
            return self.wyslij(400, {"error": "Niezrozumiałe zapytanie"})
        self.obsluz(b)

    def obsluz(self, b):
        u = urllib.parse.urlsplit(self.path)
        a = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        co = ("POST" if self.command == "POST" else "GET", u.path)
        try:
            if not ipaddress.ip_address(self.client_address[0]).is_private:      # tylko sieć domowa, nawet gdy router coś przepuści
                return self.wyslij(403, {"error": "To działa tylko w sieci domowej."})
            if co == ("GET", "/"):
                return self.wyslij(200, STRONA, "text/html; charset=utf-8")
            if co == ("GET", "/komado.apk"):
                return self.plik(apk(), "application/vnd.android.package-archive", Content_Disposition='attachment; filename="Komado.apk"')
            if co == ("GET", "/api/hej"):
                return self.wyslij(200, {"app": "komado", "id": STAN["id"], "name": socket.gethostname()})
            if co == ("POST", "/api/paruj"):
                return self.wyslij(200, popros(b.get("name")))
            if co == ("GET", "/api/paruj"):
                return self.wyslij(200, odpowiedz_na_prosbe(a.get("secret") or ""))
            if co == ("GET", "/komado.wgt"):
                return self.wyslij(200, samsung.paczka(), "application/octet-stream", Content_Disposition='attachment; filename="Komado.wgt"')
            if co == ("GET", "/tv/wersja"):
                return self.wyslij(200, samsung.wersja())
            if co == ("GET", "/tv/app"):
                return self.wyslij(200, samsung.aplikacja())
            if not znany(self.headers.get("Authorization") or "Bearer " + a.get("k", "")):      # odtwarzacz Samsunga nie umie wysłać nagłówka
                return self.wyslij(401, {"error": "Ten dekoder nie jest już połączony z komputerem."})
            uzywane()
            if co == ("GET", "/plik"):
                s = sciezka(a.get("id"))
                return self.plik(s, TYPY.get(Path(s).suffix.lower(), "application/octet-stream"))
            if co == ("GET", "/strumien"):
                return self.na_biezaco(a)
            if co == ("GET", "/tv/strumien"):
                return self.na_biezaco(a, True)
            if co == ("GET", "/tv/napisy"):
                return self.napisy_po_kolei(a)
            if co == ("GET", "/przygotowany"):
                x = offline.plik(a.get("id") or "")
                if not x:
                    raise BladDekodera("Tego pliku już nie ma na komputerze. Pobierz go jeszcze raz.")
                return self.plik(x["file"], "video/mp4")
            if co == ("GET", "/napisy"):
                return self.wyslij(200, napisy(a.get("id"), a.get("s"), float(a.get("od") or 0)), "application/x-subrip")
            if co == ("GET", "/obraz"):
                return self.obraz(a.get("u") or "")
            f = DROGI.get(co)
            if not f:
                return self.wyslij(404, {"error": "Nie znam tej operacji. Zaktualizuj Komado na komputerze."})
            self.wyslij(200, f(b if co[0] == "POST" else a))
        except (ConnectionError, TimeoutError):     # przewinięto albo zamknięto film
            self.close_connection = True
        except (BladDekodera, odtwarzacz.BladOdtwarzacza, offline.BladOffline) as e:
            self.wyslij(400, {"error": str(e)})
        except (KeyError, ValueError, TypeError):
            self.wyslij(400, {"error": "Niezrozumiałe zapytanie"})
        except Exception as e:
            print("Dekoder:", type(e).__name__, e)
            self.close_connection = True
            self.wyslij(500, {"error": "Komputer nie poradził sobie z tym zapytaniem."})

    def obraz(self, url):
        """Plakat z dysku. Gdy go jeszcze nie ma, dekoder bierze go prosto ze źródła."""
        if not plakaty.dozwolony(url):
            return self.wyslij(404, b"", "text/plain")
        d = plakaty.daj(url)
        if d:
            return self.wyslij(200, d[0], d[1], Cache_Control="private, max-age=604800")
        self.wyslij(302, b"", "text/plain", Location=urllib.parse.quote(url, safe=":/?&=%+,;@~!$'()*"))

    def plik(self, sciezka_, typ, **inne):
        """Z częścią pliku (Range): do przewijania i wznawiania pobierania."""
        with open(sciezka_, "rb") as f:
            st = os.fstat(f.fileno())
            dl, znak = st.st_size, f'"{st.st_size:x}-{st.st_mtime_ns:x}"'
            # plik podmieniony w trakcie pobierania (np. z nowymi napisami) trzeba zacząć od nowa
            z = offline.zakres(self.headers.get("Range"), dl) if self.headers.get("If-Range", znak) == znak else None
            if z is False:
                return self.wyslij(416, b"", typ, Content_Range=f"bytes */{dl}")
            od, do = z or (0, dl - 1)
            self.send_response(206 if z else 200)
            naglowki = {"Content_Type": typ, "Content_Length": max(0, do - od + 1), "Accept_Ranges": "bytes", "ETag": znak, "Cache_Control": "private, no-cache", **inne}
            if z:
                naglowki["Content_Range"] = f"bytes {od}-{do}/{dl}"
            for k, w in naglowki.items():
                self.send_header(k.replace("_", "-"), str(w))
            self.end_headers()
            if self.command == "HEAD":
                return
            self.connection.settimeout(3600)        # wstrzymany film trzyma połączenie i nic nie czyta
            f.seek(od)
            zostalo = do - od + 1
            with Gra():
                while zostalo > 0 and (d := f.read(min(1 << 18, zostalo))):
                    self.wfile.write(d)
                    zostalo -= len(d)
            if zostalo > 0:         # plik skrócił się w trakcie
                self.close_connection = True
            self.connection.settimeout(self.timeout)

    def napisy_po_kolei(self, a):
        """Kwestie po jednej w wierszu: z dużego pliku czyta się je minutami, a pierwsze są potrzebne od razu."""
        kwestie = samsung.napisy(sciezka(a.get("id")), str(a.get("s") or ""), max(0.0, float(a.get("od") or 0)))
        try:
            k = next(kwestie)
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            while k:
                self.wfile.write(k)
                k = next(kwestie, None)
        finally:
            kwestie.close()

    def na_biezaco(self, a, na_samsunga=False):
        gotowy_odtwarzacz()
        co = sciezka(a.get("id")), max(0.0, float(a.get("t") or 0)), int(a.get("a") or -1), a.get("v") == "h264", int(a.get("q") or 0)
        p, log, typ = samsung.strumien(*co) if na_samsunga else (*strumien(*co), "video/x-matroska")
        try:
            d = p.stdout.read(1 << 12)
            if not d:
                raise BladDekodera("Nie udało się odczytać filmu od tego miejsca.")
            self.send_response(200)
            self.send_header("Content-Type", typ)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            self.connection.settimeout(3600)
            with Gra():
                while d and self.command != "HEAD":
                    self.wfile.write(d)
                    d = p.stdout.read1(1 << 18)
        finally:
            if p.poll() is None:
                p.kill()
            elif p.returncode:
                log.seek(0)
                print("Dekoder:", log.read()[-300:].decode("utf-8", "replace").strip())
            p.stdout.close()
            p.wait()
            log.close()


class Gra:
    """W trakcie wysyłania filmu komputer nie zasypia, a aplikacja nie uruchamia się ponownie sama."""
    def __enter__(self):
        with LOCK:
            STAN["gra"] += 1
        offline.nie_usypiaj(True)

    def __exit__(self, *a):
        offline.nie_usypiaj(False)
        with LOCK:
            STAN["gra"] -= 1


def trwa():
    return STAN["gra"] > 0


DROGI = {
    ("GET", "/api/biblioteka"): lambda a: spis(),
    ("GET", "/api/pozycja"): lambda a: pozycja(a["key"]),
    ("GET", "/api/miniatury"): lambda a: miniatury(a["key"]),
    ("GET", "/api/film"): lambda a: film(a["id"]),
    ("GET", "/api/wersja"): lambda a: {k: w for k, w in wersja().items() if k != "sha256"},
    ("GET", "/tv/film"): lambda a: {**film(a["id"]), "zna": samsung.co_zna(sciezka(a["id"]))},
    ("GET", "/tv/ustawienia"): lambda a: odtwarzanie(),
    ("POST", "/tv/ustawienia"): lambda b: odtwarzanie({k: b[k] for k in ("audio", "look") if k in b}),
    ("POST", "/tv/zapomnij"): lambda b: odtwarzacz.zapomnij(str(b["key"])) or {},
    ("POST", "/tv/obejrzane"): oznacz_obejrzane,
    ("POST", "/tv/dziennik"): lambda b: samsung.dziennik(b.get("linie") or []),
    ("GET", "/api/segmenty"): lambda a: odtwarzacz.segmenty(sciezka(a["id"])),
    ("GET", "/api/klatka"): lambda a: {"t": przesylanie.klatka(sciezka(a["id"]), float(a["t"]))},
    ("GET", "/api/rozmiary"): lambda a: z_wybranym(offline.opcje(sciezka(a["id"]), ustawienia().get("lang") or "pl")),
    ("GET", "/api/przygotowany"): lambda a: przygotowany(a["id"]),
    ("POST", "/api/przygotuj"): przygotuj,
    ("POST", "/api/przygotowany/usun"): lambda b: usun_przygotowany(str(b["id"])),
    ("POST", "/api/miejsce"): zapisz_miejsce,
    ("POST", "/api/przesuniecie"): lambda b: odtwarzacz.zapisz_przesuniecie(sciezka(b["id"]), str(b["s"]), float(b["delay"])) or {},
}


class Serwer(ThreadingHTTPServer):
    daemon_threads = True
    block_on_close = False
    allow_reuse_address = os.name != "nt"

    def __init__(self, *a):
        self.polaczenia = set()
        super().__init__(*a)

    def handle_error(self, *a):
        pass

    def rozlacz(self):
        """Po wyłączeniu nic już nie gra, także to, co zaczęło się wcześniej."""
        for c in list(self.polaczenia):
            try:
                c.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
