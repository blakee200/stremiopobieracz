#!/usr/bin/env python3
"""Automat do napisów: znajduje film/odcinek w bibliotece, pobiera napisy
z wybranych baz i synchronizuje je z dźwiękiem silnikiem LAPSE (z AutoSubSync).

  python napisy.py "Dune"                 film
  python napisy.py "Dark s01e03"          jeden odcinek
  python napisy.py "Dark s01"             cały sezon
  python napisy.py "E:\\Filmy\\film.mkv"    konkretny plik
  python napisy.py --wszystko             wszystko, co nie ma jeszcze napisów
  python napisy.py --obserwuj             działa w tle i obsługuje nowe pliki
  python napisy.py "Dune" --napisy x.srt  własne napisy, tylko synchronizacja
  python napisy.py "https://.../film.mkv" pobiera plik z bezpośredniego linku

Gdy pliku nie ma na dysku, skrypt szuka go po nazwie na Twoim koncie Real-Debrid.
Wynik: plik MKV w folderze "Gotowe", z wbudowanymi tylko tymi napisami.
Oryginał zostaje nietknięty. --bez-eksportu tworzy sam plik .srt.
"""
import argparse
import contextlib
import datetime
import functools
import getpass
import hashlib
import html
import http.client
import http.cookiejar
import json
import os
import re
import shutil
import signal
import ssl
import statistics
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import formaty
import miernik
import obrazki
import tlumacz
import zgodnosc
import znaki

MAC = sys.platform == "darwin"
if MAC and not ssl.get_default_verify_paths().cafile and os.path.exists("/etc/ssl/cert.pem"):
    os.environ["SSL_CERT_FILE"] = "/etc/ssl/cert.pem"   # Python z python.org nie ma na Macu certyfikatów

TU = Path(__file__).resolve().parent
SILNIK = Path(os.environ.get("NAPISYNC_SILNIK", Path.home() / ".napisync" / "venv"))
KONFIG = TU / "napisy_config.json"
STAN = TU / "napisy_stan.json"
API = os.environ.get("OPENSUBTITLES_API", "https://api.opensubtitles.com/api/v1")
AGENT = "NapisyAutomat v1.0"
WIDEO = {".mkv", ".mp4", ".avi", ".m4v", ".mov", ".ts", ".webm", ".wmv"}
MAKS_PROB = 3            # ile różnych napisów wypróbować z jednej bazy
MAKS_WERSJI = 6          # ile razy w sumie, bo w jednej paczce bywa kilka wersji do różnych wydań
ZGODA = 0.7              # taka część filmu musi potwierdzać wynik; przy wyciętych scenach mniej znaczy, że pasuje tylko kawałek
PEWNE = 7.0              # od takiego wyniku wspólnego miernika napisy na pewno pasują; obce mają do 5, dobre od 7,5
PEWNA_CZESC = 0.8        # i taka część filmu musi to potwierdzać
WSTEP_NAPISY = 1.0       # tak wyraźnie musi wygrywać nowe miejsce sceny przed openingiem, gdy porównujemy z obcymi napisami z filmu
WSTEP_MOWA = 1.5         # i gdy mamy tylko dźwięk, w którym łatwiej o przypadek
WSTEP_ZNANY = 0.12       # przewaga na jedną kwestię, gdy wiadomo, kiedy jest opening
WSTEP_MAKS_S = 4200      # filmy są dłuższe i nie mają openingu
ZGODNOSC_S = 0.5         # o tyle sekund mogą się różnić oba silniki
BEZ_ZMIAN_S = 0.3        # napisy pod ten plik zostawiamy bez zmian, gdy silnik przesunąłby je o mniej
MOWA = SILNIK.parent / "mowa"       # dźwięk z filmu na czas pracy i zapamiętane miejsca mowy
MOWA_DNI = 7             # po tylu dniach zapamiętana mowa jest usuwana
PONOW_PO_S = 24 * 3600   # po porażce tryb automatyczny czeka dobę
CZUWAJ_S = float(os.environ.get("NAPISYNC_CZUWAJ", "180"))     # co tyle sekund sprawdzamy, czy krok się posuwa
LIMIT_S = float(os.environ.get("NAPISYNC_LIMIT", "600"))       # dla programów, które nie podają postępu


class Limit(Exception):
    """Wyczerpany dzienny limit pobrań. kiedy: czas odnowienia albo 0, gdy baza go nie podała."""
    ponow = None

    def __init__(self, tekst="", kiedy=0):
        super().__init__(tekst)
        self.kiedy = kiedy


class BladApi(Exception):
    pass


class Zawieszone(BladApi):
    """Program pomocniczy przestał się posuwać i został zamknięty."""


class Niedostepne(BladApi):
    """Żadna baza nie odpowiedziała poprawnie, więc nie wiadomo, czy napisy istnieją."""
    ponow = None


class Przerwane(Exception):
    """Użytkownik anulował."""


# Program, który używa tego pliku jako modułu, może podstawić własne funkcje.
mow = print                     # komunikaty o postępie
przerwano = lambda: False       # czy przerwać pracę
postep = lambda ile, z_ilu: None    # postęp zapisu pliku w bajtach
sprawdzone = lambda: None       # długi krok przeszedł kontrolę: posuwa się
mierz = lambda krok, baza=None: contextlib.nullcontext({})      # pomiar czasu kroku
wybrana = lambda baza: None     # z tej bazy są napisy, które pasują


def uruchom(cmd, ruch=None, limit=None, stop=None, srod=None):
    """Uruchamia program; po anulowaniu zamyka go razem z podprocesami.
    ruch() zwraca ślad postępu: wolna praca trwa dalej, a gdy ślad stoi przez CZUWAJ_S, program jest zamykany.
    limit: najdłuższy czas w sekundach dla programu, który postępu nie podaje.
    stop: własny warunek przerwania dla pracy w tle, która nie należy do bieżącego filmu."""
    koniec = stop or przerwano
    p = subprocess.Popen([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", env=srod,
                         start_new_session=os.name != "nt",
                         creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))      # nie zabieramy mocy odtwarzaczowi
    # liczymy własne tyknięcia, a nie zegar, żeby uśpienie komputera nie wyglądało na zawieszenie
    trwa, kontrola, slad = 0.0, CZUWAJ_S, ruch and ruch()
    while True:
        try:
            out, err = p.communicate(timeout=0.5)
            return subprocess.CompletedProcess(cmd, p.returncode, out, err)
        except subprocess.TimeoutExpired:
            trwa += 0.5
            stoi = bool(limit and trwa >= limit)
            if ruch and trwa >= kontrola:
                kontrola, nowy = trwa + CZUWAJ_S, ruch()
                stoi, slad = stoi or nowy == slad, nowy
                if not stoi and not stop:
                    sprawdzone()
            if not stoi and not koniec():
                continue
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, signal.SIGKILL)
        try:
            p.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            pass        # program czeka na dysk, który nie odpowiada; nie czekamy razem z nim
        if koniec():
            raise Przerwane
        raise Zawieszone("program do dźwięku i napisów przestał odpowiadać, a dysk mógł być zajęty")


def od_nowa(krok):
    """Zawieszony krok uruchamia jeszcze raz; drugie zawieszenie kończy pracę nad tym plikiem."""
    try:
        return krok()
    except Zawieszone:
        mow("      ten krok stanął, zaczynam go od nowa...")
        return krok()


# ---------- instalacja AutoSubSync ----------

def python_silnika():
    return SILNIK / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def assy():
    return python_silnika().with_name("assy-cli.exe" if os.name == "nt" else "assy-cli")


def znajdz_pythona():
    """AutoSubSync działa na Pythonie 3.10-3.14."""
    kandydaci = [[sys.executable]]
    for w in ("3.13", "3.12", "3.11", "3.14", "3.10"):
        if os.name == "nt":
            kandydaci.append(["py", "-" + w])
        else:
            kandydaci += [[f"/opt/homebrew/bin/python{w}"], [f"/usr/local/bin/python{w}"], [f"/usr/bin/python{w}"],
                          [f"/Library/Frameworks/Python.framework/Versions/{w}/bin/python3"]]
    test = "import sys,struct;sys.exit(not((3,10)<=sys.version_info[:2]<=(3,14) and struct.calcsize('P')==8))"
    for k in kandydaci:
        try:
            if subprocess.run(k + ["-c", test], capture_output=True).returncode == 0:
                return k
        except OSError:
            pass
    raise BladApi("Synchronizacja wymaga Pythona 3.10-3.14 (64-bit). Zainstaluj 3.13 z python.org i spróbuj ponownie.")


def silnik_gotowy():
    """Silnik korzysta z Pythona, z którego powstał. Gdy ktoś go odinstaluje, trzeba zainstalować silnik od nowa."""
    if not ((SILNIK / "gotowe.txt").exists() and assy().exists()):
        return False
    try:
        dom = re.search(r"(?m)^home\s*=\s*(.+?)\s*$", (SILNIK / "pyvenv.cfg").read_text("utf-8", "replace"))
    except OSError:
        return False
    return not dom or os.path.isdir(dom[1])


def przygotuj_silnik():
    gotowy = SILNIK / "gotowe.txt"
    if silnik_gotowy():
        return
    mow("Instaluję AutoSubSync (tylko za pierwszym razem, kilka minut)...")
    r = uruchom(znajdz_pythona() + ["-m", "venv", "--clear", SILNIK])
    if r.returncode == 0:
        r = uruchom([python_silnika(), "-m", "pip", "install", "--disable-pip-version-check", "assy"])
    if r.returncode or not assy().exists():
        raise BladApi("Nie udało się zainstalować AutoSubSync: " + (r.stderr or r.stdout).strip()[-300:])
    gotowy.write_text("ok", encoding="utf-8")


# ---------- konfiguracja ----------

DOMYSLNY = Path(r"E:\Jellyfin") if os.name == "nt" else Path.home() / "Movies"


def wczytaj_konfig():
    if KONFIG.exists():
        return json.loads(KONFIG.read_text(encoding="utf-8"))
    print("Pierwsze uruchomienie. Klucz API: https://www.opensubtitles.com/consumers\n")
    k = {}
    k["biblioteka"] = [input(f"Folder z filmami [{DOMYSLNY}]: ").strip().strip('"') or str(DOMYSLNY)]
    k["gotowe"] = input(rf"Folder na gotowe pliki [{TU / 'Gotowe'}]: ").strip().strip('"') or str(TU / "Gotowe")
    k["rd_token"] = input("Token Real-Debrid z https://real-debrid.com/apitoken (Enter = pomiń): ").strip()
    k["jezyk"] = input("Język napisów [pl]: ").strip().lower() or "pl"
    k["api_key"] = input("Klucz API OpenSubtitles (Enter = pomiń, zostaną AnimeSub.info i NapiProjekt): ").strip()
    k["login"] = input("Login OpenSubtitles (Enter = bez logowania): ").strip() if k["api_key"] else ""
    k["haslo"] = getpass.getpass("Hasło (nie widać go podczas pisania): ") if k["login"] else ""
    KONFIG.write_text(json.dumps(k, ensure_ascii=False, indent=2), encoding="utf-8")
    if os.name != "nt":
        KONFIG.chmod(0o600)
    print(f"Zapisano w {KONFIG}\n")
    return k


# ---------- rozpoznawanie plików ----------

@functools.lru_cache(maxsize=1 << 15)      # te same tytuły wracają przy każdym spisie biblioteki
def norm(s):
    s = s.replace("ł", "l").replace("Ł", "L")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s.replace("'", "")).strip()


ODC = re.compile(r"(?i)(?<![a-z0-9])s(\d{1,2})[ ._-]*e(\d{1,3})|(?<!\d)(\d{1,2})x(\d{2,3})(?!\d)")
ANIME = re.compile(r"^(?:\[[^\]]*\]\s*)?(.+?)\s+-\s+(\d{1,3})(?:v\d)?(?=\s|\[|\(|$)")
SEZON_DIR = re.compile(r"(?i)^(?:season|sezon|series|s)[ ._-]*(\d{1,2})$")
SMIECI = re.compile(r"(?i)\b(2160p|1080p|720p|480p|4k|uhd|bluray|blu-ray|bdrip|brrip|"
                    r"web-?dl|webrip|web|hdtv|dvdrip|x26[45]|h26[45]|hevc|remux|multi)\b")


def czysc(s):
    s = re.sub(r"^\[[^\]]*\]\s*", "", s)
    s = re.sub(r"\[[^\]]*\]|\{[^}]*\}", " ", s)
    s = re.sub(r"[._]+", " ", s)
    return re.sub(r"\s+", " ", s).strip(" -([")


def sezon_folderu(p, tytul):
    """„Tytuł S2”, „Tytuł 2nd Season [1080p]” jako nazwa folderu z plikami „Tytuł - 06”."""
    n = zgodnosc.czysta(p.parent.name)
    if not norm(tytul) or not norm(n).startswith(norm(tytul)) or zgodnosc.sezon_w_tytule(tytul):
        return 1
    return zgodnosc.sezon_w_tytule(n) or 1


def tytul_rok(s):
    s = czysc(s)
    # ostatni rok w nazwie, ale nie na samym początku ("2012 (2009)", "1917")
    lata = [m for m in re.finditer(r"(?<!\d)(19\d\d|20\d\d)(?!\d)", s) if m.start() > 0]
    if lata:
        return s[:lata[-1].start()].strip(" -(["), int(lata[-1].group(1))
    m = SMIECI.search(s)
    return (s[:m.start()] if m and m.start() else s).strip(" -(["), None


def rozpoznaj(p):
    """-> dict(typ, tytul, rok, sezon, odcinek)"""
    m = ODC.search(p.stem)
    if m:
        sezon, odc = (int(x) for x in ((m[1], m[2]) if m[1] else (m[3], m[4])))
        tytul, rok = tytul_rok(p.stem[:m.start()]) if m.start() else ("", None)
        if not tytul:
            f = p.parent.parent if SEZON_DIR.match(p.parent.name) else p.parent
            tytul, rok = tytul_rok(f.name)
        return dict(typ="episode", tytul=tytul, rok=rok, sezon=sezon, odcinek=odc)
    m = ANIME.match(p.stem.replace("_", " "))
    if m:
        sd = SEZON_DIR.match(p.parent.name)
        t, s = m[1], int(sd[1]) if sd else sezon_folderu(p, tytul_rok(m[1])[0])
        ms = re.search(r"(?i)\s+S(\d{1,2})$", t)
        if ms:
            t, s = t[:ms.start()], int(ms[1])
        tytul, rok = tytul_rok(t)
        return dict(typ="episode", tytul=tytul, rok=rok, sezon=s, odcinek=int(m[2]))
    tytul, rok = tytul_rok(p.stem)
    if rok is None:                         # np. "Film (2020)/film.mkv"
        t2, r2 = tytul_rok(p.parent.name)
        if r2:
            tytul, rok = t2, r2
    return dict(typ="movie", tytul=tytul, rok=rok, sezon=None, odcinek=None)


def pliki_wideo(foldery):
    for f in foldery:
        if not Path(f).is_dir():
            print(f"! Nie widzę folderu {f}")
            continue
        for d, podfoldery, nazwy in os.walk(f):
            podfoldery[:] = [x for x in podfoldery if x.lower() not in
                             ("sample", "extras", "featurettes", "trailers")]
            for n in sorted(nazwy):
                p = Path(d) / n
                if p.suffix.lower() in WIDEO and not re.search(r"(?i)\b(sample|trailer)\b", p.stem):
                    yield p


def filtruj(zapytanie, pliki):
    """pliki: pary (ścieżka, cokolwiek). Zwraca pasujące pary."""
    sezon = odc = None
    m = re.search(r"(?i)\bs(\d{1,2})(?:\s*e(\d{1,3}))?\s*$", zapytanie)
    if m:
        sezon, odc = int(m[1]), int(m[2]) if m[2] else None
        zapytanie = zapytanie[:m.start()]
    slowa = norm(zapytanie).split()
    wynik = []
    for p, dane in pliki:
        i = rozpoznaj(p)
        if sezon is not None and i["sezon"] != sezon:
            continue
        if odc is not None and i["odcinek"] != odc:
            continue
        gdzie = set(norm(f"{p.parent.parent.name} {p.parent.name} {p.stem}").split())
        if slowa and all(s in gdzie for s in slowa):
            wynik.append((norm(i["tytul"]) == " ".join(slowa), (p, dane)))
    # "Dune" nie powinno łapać też "Dune Part Two", jeśli jest dokładne trafienie
    dokladne = [p for d, p in wynik if d]
    return dokladne or [p for _, p in wynik]


def znajdz(zapytanie, foldery):
    p = Path(zapytanie.strip('"'))
    if p.is_file():
        return [p]
    return [p for p, _ in filtruj(zapytanie, ((x, None) for x in pliki_wideo(foldery)))]


def cel(p, jezyk):
    return p.with_name(f"{p.stem}.{jezyk}.srt")


def ma_napisy(p, jezyk):
    kody = {jezyk} | ({"pol", "polish"} if jezyk == "pl" else {"eng", "english"} if jezyk == "en" else set())
    for q in p.parent.iterdir():
        if q.suffix.lower() in (".srt", ".ass", ".ssa", ".sub", ".vtt") and q.name.startswith(p.stem + "."):
            if set(q.name[len(p.stem):].lower().split(".")) & kody:
                return True
    return False


# ---------- OpenSubtitles ----------

def moviehash(p):
    n = p.stat().st_size
    if n < 131072:
        return None
    h = n
    with open(p, "rb") as f:
        for poz in (0, n - 65536):
            f.seek(poz)
            h += sum(struct.unpack("<8192Q", f.read(65536)))
    return f"{h & 0xFFFFFFFFFFFFFFFF:016x}"


def odnowienie(tresc="", po=None):
    """Kiedy baza odnowi limit: z jej odpowiedzi albo z nagłówka Retry-After. 0 = nie podała."""
    m = re.search(r'"reset_time_utc"\s*:\s*"([^"]+)"', tresc)
    try:
        if m:
            czas = datetime.datetime.fromisoformat(m[1].replace("Z", "+00:00"))
            return (czas if czas.tzinfo else czas.replace(tzinfo=datetime.timezone.utc)).timestamp()
        return time.time() + int(po) if po else 0
    except ValueError:
        return 0


class OpenSubtitles:
    def __init__(self, k):
        self.k, self.token, self.baza = k, None, API

    def _zapytaj(self, metoda, sciezka, params=None, dane=None):
        url = self.baza + sciezka
        if params:
            url += "?" + urllib.parse.urlencode(sorted(params.items()))
        nagl = {"Api-Key": self.k["api_key"], "User-Agent": AGENT, "Accept": "application/json"}
        if self.token:
            nagl["Authorization"] = "Bearer " + self.token
        if dane is not None:
            nagl["Content-Type"] = "application/json"
            dane = json.dumps(dane).encode()
        for proba in range(4):
            try:
                r = urllib.request.Request(url, dane, nagl, method=metoda)
                with urllib.request.urlopen(r, timeout=30) as o:
                    return json.load(o)
            except urllib.error.HTTPError as e:
                tresc = e.read().decode("utf-8", "replace")
                if e.code == 406:
                    raise Limit(tresc[:300], odnowienie(tresc))
                tresc = tresc[:300]
                if e.code in (429, 500, 502, 503, 504) and proba < 3:
                    time.sleep(2 * (proba + 1))
                    continue
                raise BladApi(f"OpenSubtitles zwróciło {e.code}: {tresc}")
            except (urllib.error.URLError, TimeoutError) as e:
                if proba == 3:
                    raise BladApi(f"Brak połączenia z OpenSubtitles: {e}")
                time.sleep(2 * (proba + 1))

    def zaloguj(self):
        if self.token or not self.k.get("login"):
            return
        o = self._zapytaj("POST", "/login", dane={"username": self.k["login"], "password": self.k["haslo"]})
        self.token = o["token"]
        host = o.get("base_url")
        if host and "OPENSUBTITLES_API" not in os.environ:
            self.baza = f"https://{host}/api/v1"

    def szukaj(self, p, i, jezyk):
        podst = {"languages": jezyk, "type": i["typ"]}
        if i["typ"] == "episode":
            podst.update(season_number=i["sezon"], episode_number=i["odcinek"])
        dane = []
        h = moviehash(p)
        if h:
            dane += self._zapytaj("GET", "/subtitles", {"languages": jezyk, "moviehash": h}).get("data", [])
        m = re.fullmatch(r"tt0*(\d+)", i.get("imdb") or "")
        if m:       # dokładny identyfikator, więc nie trzeba porównywać tytułów
            pole = "parent_imdb_id" if i["typ"] == "episode" else "imdb_id"
            po_id = self._zapytaj("GET", "/subtitles", {**podst, pole: int(m[1])}).get("data", [])
            for d in po_id:
                d["pewny_tytul"] = True
            dane += po_id
        if not m or not po_id:
            par = {**podst, "query": i["tytul"].lower()}
            if i["typ"] == "movie" and i["rok"]:
                par["year"] = i["rok"]
            dane += self._zapytaj("GET", "/subtitles", par).get("data", [])
        wydanie, widziane, wynik = set(norm(i.get("wydanie") or p.stem).split()), set(), []
        for d in dane:
            a = d["attributes"]
            if len(a.get("files") or []) != 1:      # pomijamy napisy na 2 płyty
                continue
            fid = a["files"][0]["file_id"]
            hash_ok = bool(a.get("moviehash_match"))
            if fid in widziane or not (hash_ok or d.get("pewny_tytul") or self._pasuje(a.get("feature_details") or {}, i)):
                continue
            widziane.add(fid)
            punkty = (1000 * hash_ok
                      + 10 * len(wydanie & set(norm(a.get("release") or "").split()))
                      + 5 * bool(a.get("from_trusted"))
                      - 60 * bool(a.get("ai_translated") or a.get("machine_translated"))
                      - 8 * bool(a.get("hearing_impaired"))
                      + min(a.get("download_count") or 0, 5000) / 500)
            wynik.append((punkty, fid, hash_ok, a.get("release") or "?"))
        return sorted(wynik, key=lambda x: -x[0])

    @staticmethod
    def _pasuje(f, i):
        """Odrzuca podobne, ale inne tytuły."""
        if i["typ"] == "episode":
            if (f.get("season_number"), f.get("episode_number")) != (i["sezon"], i["odcinek"]):
                return False
            nazwy = [f.get("parent_title")]
        else:
            if i["rok"] and f.get("year") and abs(int(f["year"]) - i["rok"]) > 1:
                return False
            if i["rok"] and f.get("year"):
                return True                 # rok się zgadza; tytuł może być po polsku
            nazwy = [f.get("title"), f.get("movie_name")]
        a = set(norm(i["tytul"]).split())
        for n in filter(None, nazwy):
            b = set(norm(re.sub(r"^\d{4} - ", "", n)).split())
            if a and b and len(a & b) / len(a | b) >= 0.5:
                return True
        return False

    def pobierz(self, fid, dokad):
        self.zaloguj()
        o = self._zapytaj("POST", "/download", dane={"file_id": fid, "sub_format": "srt"})
        r = urllib.request.Request(o["link"], headers={"User-Agent": AGENT})
        try:
            with urllib.request.urlopen(r, timeout=60) as f:
                surowe = f.read()
        except OSError as e:
            raise BladApi(f"Nie udało się pobrać pliku napisów: {e}")
        dokad.write_text(na_tekst(surowe), encoding="utf-8")
        return o.get("remaining")


def na_tekst(b):
    for kod in ("utf-8-sig", "cp1250"):
        try:
            return b.decode(kod).replace("\r\n", "\n")
        except UnicodeDecodeError:
            pass
    return b.decode("latin-1").replace("\r\n", "\n")


# ---------- formaty napisów ----------

def _czas(t):
    ms = max(0, round(t * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def na_srt(b, fps=None):
    """SRT, ASS/SSA, VTT, MicroDVD, MPL2 i TMPlayer -> SRT."""
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        b = b.decode("utf-16", "replace").encode("utf-8")
    t = na_tekst(b)
    fps = formaty.klatki(t) or fps
    linie, kwestie = [x.strip() for x in t.split("\n") if x.strip()], []
    h = lambda x: sum(float(a) * m for a, m in zip(reversed(x.replace(",", ".").split(":")), (1, 60, 3600)))
    if "[Events]" in t:
        for x in linie:
            if x.startswith("Dialogue:"):
                c = x[9:].split(",", 9)
                if len(c) == 10 and not re.search(r"\\p[1-9]", c[9]):      # \\p to rysunki, nie tekst
                    kwestie.append((h(c[1].strip()), h(c[2].strip()), re.sub(r"\{[^}]*\}", "", c[9]).replace("\\N", "\n").replace("\\n", "\n").replace("\\h", " ")))
    elif t.lstrip().startswith("WEBVTT"):
        for m in re.finditer(r"((?:\d+:)?\d\d:\d\d\.\d{3})\s*-->\s*((?:\d+:)?\d\d:\d\d\.\d{3})[^\n]*\n(.*?)(?:\n\s*\n|\Z)", t, re.S):
            kwestie.append((h(m[1]), h(m[2]), m[3]))
    elif re.search(r"(?m)^\s*\d+:\d\d:\d\d[,.]\d{3}\s*-->", t):
        return t
    elif linie and re.match(r"\{\d+\}\{\d*\}", linie[0]):
        for x in linie:
            m = re.match(r"\{(\d+)\}\{(\d*)\}(.*)", x)
            if m:
                if int(m[1]) <= 1 and re.fullmatch(r"\d\d([.,]\d+)?", m[3].strip()):
                    fps = float(m[3].replace(",", "."))
                    continue
                f = fps or 23.976
                kwestie.append((int(m[1]) / f, int(m[2]) / f if m[2] else None, re.sub(r"\{[^}]*\}", "", m[3])))
    elif linie and re.match(r"\[\d+\]\[\d*\]", linie[0]):
        for x in linie:
            m = re.match(r"\[(\d+)\]\[(\d*)\](.*)", x)
            if m:
                kwestie.append((int(m[1]) / 10, int(m[2]) / 10 if m[2] else None, m[3]))
    else:
        for x in linie:
            m = re.match(r"(\d{1,2}:\d\d:\d\d)[:=,]\s*(.*)", x)
            if m:
                kwestie.append((h(m[1]), None, m[2]))
    wynik, kwestie = [], sorted(kwestie, key=lambda x: x[0])
    for n, (a, z, tekst) in enumerate(kwestie):
        if z is None or z <= a:
            z = min(a + max(1.5, 0.07 * len(tekst)), kwestie[n + 1][0] if n + 1 < len(kwestie) else a + 9)
        tekst = "\n".join(w for w in (re.sub(r"^/", "", w.strip()) for w in tekst.replace("|", "\n").split("\n")) if w)
        if tekst and z > a:
            wynik.append(f"{len(wynik) + 1}\n{_czas(a)} --> {_czas(z)}\n{tekst}\n")
    return "\n".join(wynik)


def nr_odcinka(nazwa):
    m = ODC.search(nazwa)
    if m:
        return int(m[2] or m[4])
    m = re.search(r"(?i)(?:\bep?(?:isode)?|\bodc(?:inek)?|#|\s-)[ ._]*(\d{1,3})(?!\d)", nazwa)
    return int(m[1]) if m else None


def z_paczki(b, odcinek=None, wydanie="", fps=None, dlugosc=0):
    """Sprawdza paczkę -> [(nazwa, srt, początki sklejonych płyt albo [])], od najbardziej pasujących do wydania."""
    if b[:4] == b"Rar!" or b[:2] == b"7z":
        raise BladApi("napisy są w archiwum RAR/7z, którego nie obsługuję")
    try:
        wynik = formaty.wersje(b, odcinek, wydanie, fps, dlugosc, nr_odcinka)
    except (zipfile.BadZipFile, zlib.error, EOFError, RuntimeError, NotImplementedError):
        raise BladApi("uszkodzona paczka z napisami")
    if not wynik:
        raise BladApi("w paczce nie ma napisów do tego odcinka" if b[:2] == b"PK" else "pobrany plik nie zawiera napisów")
    return wynik


# ---------- pozostałe bazy ----------

CINEMETA = os.environ.get("PICKER_CINEMETA", "https://v3-cinemeta.strem.io")
NAZWY = {"pl": "Polish", "en": "English", "de": "German", "fr": "French", "es": "Spanish", "it": "Italian",
         "cs": "Czech", "uk": "Ukrainian", "ja": "Japanese", "nl": "Dutch", "sv": "Swedish", "ru": "Russian"}


def adres(domyslny):
    """W testach wszystkie bazy można skierować na jeden serwer."""
    t = os.environ.get("NAPISYNC_TEST")
    return t + "/" + re.sub(r"^https?://", "", domyslny) if t else domyslny


class Baza:
    """Wspólne części: zapytania z ponawianiem i zapis do SRT."""
    nazwa, jezyki, klucze = "", None, ()

    def __init__(self, k):
        self.k = k

    @functools.cached_property
    def siec(self):
        """Dopiero przy pierwszym zapytaniu, bo wczytanie certyfikatów trwa, a często pytamy tylko, czy baza ma klucz."""
        return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def dotyczy(self, i):
        """Czy w tej bazie w ogóle może być taki tytuł."""
        return True

    def dziala(self, jezyk):
        return all(self.k.get(x) for x in self.klucze) and (self.jezyki is None or jezyk in self.jezyki)

    def pytaj(self, url, params=None, dane=None, sekret=None, brak_ok=False):
        """sekret: nagłówki z kluczem, nie są wysyłane dalej przy przekierowaniu na inny serwer."""
        if params:
            url += "?" + urllib.parse.urlencode(params)
        r = urllib.request.Request(url, urllib.parse.urlencode(dane).encode() if dane else None, {"User-Agent": AGENT})
        for a, b in (sekret or {}).items():
            r.add_unredirected_header(a, b)
        for proba in range(3):
            if przerwano():
                raise Przerwane
            try:
                with self.siec.open(r, timeout=20) as o:
                    return o.read(20_000_000)
            except urllib.error.HTTPError as e:
                if e.code == 404 and brak_ok:
                    return b""
                if e.code in (401, 403) and self.klucze:
                    raise BladApi(f"{self.nazwa}: klucz lub login odrzucony ({e.code})")
                if e.code == 429 and proba == 2:
                    raise Limit(self.nazwa, odnowienie(po=e.headers.get("Retry-After")))
                if e.code < 500 and e.code != 429:
                    raise BladApi(f"{self.nazwa}: błąd {e.code}")
            except (OSError, http.client.HTTPException):
                pass
            if proba < 2:
                time.sleep(2 * (proba + 1))
        raise BladApi(f"{self.nazwa}: strona nie odpowiada")

    def json(self, *a, **b):
        t = self.pytaj(*a, **b)
        try:
            return json.loads(t) if t else {}
        except ValueError:
            raise BladApi(f"{self.nazwa}: niezrozumiała odpowiedź")

    def pobierz(self, co, dokad):
        """Zapisuje najlepszą wersję, a pozostałe z tego samego pliku zostawia w self.wersje."""
        self.wersje = z_paczki(self.plik(co), self.odcinek, " ".join(self.wydanie), self.fps, self.dlugosc)
        dokad.write_text(self.wersje[0][1], encoding="utf-8")

    def szukaj(self, p, i, jezyk):
        self.odcinek, self.fps, self.dlugosc = i["odcinek"], *obraz(p)
        self.wydanie = set(norm(i.get("wydanie") or p.stem).split())
        return sorted(self.lista(p, i, jezyk), key=lambda x: -x[0])

    def punkty(self, opis):
        return 10 * len(self.wydanie & set(norm(opis or "").split()))


def obraz(p):
    """-> (klatki na sekundę, długość w s)"""
    r = uruchom([ffmpeg()[1], "-v", "error", "-select_streams", "v:0", "-show_entries",
                 "stream=avg_frame_rate:format=duration", "-of", "json", p], limit=LIMIT_S)
    o = json.loads(r.stdout or "{}")
    a, _, b = ((o.get("streams") or [{}])[0].get("avg_frame_rate") or "0/1").partition("/")
    return (float(a) / float(b or 1) if float(b or 1) else 0) or None, float(o.get("format", {}).get("duration") or 0)


def te_same(a, b):
    a, b = norm(a or ""), norm(b or "")
    return bool(a) and a == b


def bez_znacznikow(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


czy_anime = lambda i: "Anime" in (i.get("gatunki") or ())       # biblioteka podstawia dokładniejsze sprawdzenie
tytuly_anime = lambda i: None      # biblioteka podstawia tu tytuły z AniList -> (tytuły tego sezonu, numer odcinka w nim)


def lacinski(t):
    """Tytuł, z którego norm() nie zgubi większości znaków, np. japońskich."""
    return len(norm(t).replace(" ", "")) > .6 * sum(z.isalnum() for z in t)


def doslownie(t):
    """Do porównań, w których "K-On!" i "K-On!!" to różne sezony."""
    return re.sub(r"\s+", " ", re.sub("[`´‘’]", "'", t)).strip().casefold()


class AnimeSub(Baza):
    nazwa, jezyki = "AnimeSub.info", ("pl",)
    URL = adres("https://animesub.info")
    NA_MINUTE = 25          # strona przyjmuje 30 zapytań na minutę
    RUCH, KIEDY, WYNIKI = threading.Lock(), [], {}

    def pytaj(self, *a, **b):
        """Czeka na swoją kolej, zamiast trafiać w limit strony."""
        while True:
            if przerwano():
                raise Przerwane
            with self.RUCH:
                teraz = time.monotonic()
                self.KIEDY[:] = [x for x in self.KIEDY if teraz - x < 60]
                if len(self.KIEDY) < self.NA_MINUTE:
                    self.KIEDY.append(teraz)
                    break
            time.sleep(.5)
        return super().pytaj(*a, **b)

    @staticmethod
    def tytuly(i):
        """Każdy sezon ma tam osobny wpis, np. "Tytuł II" albo "Tytuł 2nd Season"."""
        t, s = i["tytul"], i["sezon"] or 1
        if s == 1:
            return [t, t + " Season 1", t + " TV"]
        rz = ("", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x")
        kon = {1: "st", 2: "nd", 3: "rd"}.get(s if s < 20 else s % 10, "th")
        return [f"{t} {x}" for x in (s, f"s{s}", f"s{s:02}", f"season {s}", f"{s}{kon} season", rz[s] if s < 11 else s)]

    def dotyczy(self, i):
        return not i.get("gatunki") or bool({"Animation", "Anime"} & set(i["gatunki"]))

    def karty(self, tytul):
        """Wyniki wyszukiwania -> [(adres wpisu, nazwy, czy to film)]. Pamiętane przez godzinę, bo cały sezon pyta o to samo."""
        stare = self.WYNIKI.get(tytul)
        if stare and time.monotonic() - stare[0] < 3600:
            return stare[1]
        t = self.pytaj(self.URL + "/szukaj", {"q": tytul}, brak_ok=True).decode("utf-8", "replace")
        wynik = {}
        for slug, karta in re.findall(r'(?is)<a\b[^>]*href="[^"]*/anime/([\w-]+)"[^>]*>(.*?)</a>', t):
            h = re.search(r"(?is)<h\d[^>]*>(.*?)</h\d>", karta)
            jako = re.search(r"znaleziono jako:\s*(.+?)(?:\s+\d+\s+(?:napis|odc)|$)", bez_znacznikow(karta))
            rodzaj = re.search(r"(?i)>\s*(Film|Serial TV|TV Special|Special|OVA|ONA)\s*</span>", karta)
            w = wynik.setdefault(slug, (slug, set(), rodzaj[1].lower() == "film" if rodzaj else slug.endswith("-film")))
            w[1].update(x for x in (bez_znacznikow(h[1]) if h else bez_znacznikow(karta), jako[1] if jako else "") if norm(x))
        self.WYNIKI[tytul] = time.monotonic(), list(wynik.values())
        return self.WYNIKI[tytul][1]

    def wpisy(self, i):
        """Podaje po kolei (adres wpisu, numer odcinka w tym wpisie), od najpewniejszych."""
        serial, dalszy = i["typ"] == "episode", (i["sezon"] or 1) > 1
        warianty, pytania = [(self.tytuly(i), i["odcinek"])], [i["tytul"]]
        inne = tytuly_anime(i)
        if inne:
            t = [x for x in inne[0] if lacinski(x) and not (dalszy and doslownie(x) == doslownie(i["tytul"]))]
            warianty.insert(0, (t, inne[1]))
            pytania += t[:3]
        zadane, podane = set(), set()
        for pytanie in pytania:
            if doslownie(pytanie) in zadane:
                continue
            zadane.add(doslownie(pytanie))
            karty = [k for k in self.karty(pytanie) if k[2] != serial]
            for tytuly, odcinek in warianty:
                dokladne, luzne = {doslownie(x) for x in tytuly}, {norm(x) for x in tytuly}
                trafione = {norm(n) for _, nazwy, _ in karty for n in nazwy if doslownie(n) in dokladne}
                if dalszy:      # "K-On!" to pierwszy sezon, choć po uproszczeniu brzmi jak "K-On!!"
                    trafione.add(norm(i["tytul"]))
                for slug, nazwy, _ in karty:
                    if (slug, odcinek) not in podane and any(doslownie(n) in dokladne or norm(n) in luzne - trafione for n in nazwy):
                        podane.add((slug, odcinek))
                        yield slug, odcinek
        if serial and dalszy and i.get("wczesniej"):        # wszystkie sezony w jednym wpisie, z numerami bez przerwy
            for slug, odcinek in self.wpisy({**i, "sezon": 1, "odcinek": i["odcinek"] + i["wczesniej"]}):
                yield slug, odcinek

    def lista(self, p, i, jezyk):
        serial, wynik, self.numery = i["typ"] == "episode", [], {}
        for slug, odcinek in self.wpisy(i):
            if wynik:
                break
            t = self.pytaj(f"{self.URL}/anime/{slug}", {"odcinek": odcinek} if serial else None, brak_ok=True).decode("utf-8", "replace")
            pocz = 0
            for m in re.finditer(rf'href="[^"]*/anime/{re.escape(slug)}/napisy/([\w-]+)/pobierz"', t):
                opis, pocz = bez_znacznikow(t[pocz:m.start()] + ">"), m.end()
                if serial and not re.match(rf"odc-0*{odcinek}(?!\d)", m[1]):
                    continue
                opis = re.split(r"\b(?:Odcinek \d+|Film|Special|OVA)\b", opis)[-1][-200:]        # bez menu strony: wydanie, autor, data
                razy = re.search(r"(\d+)\s+pobra", opis)
                obce = set(norm(i["tytul"]).split()) | {str(odcinek), str(i.get("rok"))}
                trafne = 10 * len((self.wydanie & set(norm(opis).split())) - obce)
                url = f"{self.URL}/anime/{slug}/napisy/{m[1]}/pobierz"
                self.numery[url] = odcinek
                wynik.append((min(int(razy[1]) if razy else 0, 5000) / 100 + trafne - 60 * bool(re.search(r"\bAI\b", opis)), url, False, f"{m[1]} (AnimeSub.info)"))
        return wynik

    def pobierz(self, co, dokad):
        self.odcinek = self.numery.get(co, self.odcinek)        # w paczce numery są takie jak na stronie
        super().pobierz(co, dokad)

    def plik(self, co):
        b = self.pytaj(co)
        if b.lstrip()[:15].lower().startswith((b"<!doctype", b"<html")):
            raise BladApi("AnimeSub.info: zamiast napisów przyszła strona")
        return b


class NapiProjekt(Baza):
    nazwa, jezyki = "NapiProjekt", ("pl",)
    URL = adres("https://www.napiprojekt.pl")

    def lista(self, p, i, jezyk):
        with open(p, "rb") as f:
            skrot = hashlib.md5(f.read(10 * 1024 * 1024)).hexdigest()
        wynik = [(1000, skrot, False, "dobrane do pliku (NapiProjekt)")]
        self.gotowe = {skrot: self.tresc(skrot)}
        if not self.gotowe[skrot]:
            wynik = []
        try:
            wynik += self.katalog(i, skrot)
        except BladApi:
            if not wynik:
                raise
        return wynik

    def katalog(self, i, skrot):
        serial = i["typ"] == "episode"
        t = self.pytaj(self.URL + "/ajax/search_catalog.php", dane={"queryString": i["tytul"], "queryKind": 1 if serial else 2,
                       "queryYear": i["rok"] or "", "associate": ""}).decode("utf-8", "replace")
        strona = None
        for blok in re.split(r"greyBoxCatcher", t)[1:]:
            a = re.search(r'(?is)<a\b[^>]*href="napisy-(\d+[^"]*)"[^>]*>(.*?)</a>', blok)
            if not a:
                continue
            nazwa, rok = bez_znacznikow(a[2]), re.search(r"\b(19\d\d|20\d\d)\s*r?\W*$", bez_znacznikow(a[2]))
            if rok:
                nazwa = nazwa[:rok.start()].rstrip(" -(")
            if not serial and rok and i["rok"] and abs(int(rok[1]) - i["rok"]) > 1:
                continue
            nazwa = next((n for n in [re.sub(r"\s*\(.*", "", nazwa)] + re.findall(r"\(([^()]*)\)", nazwa) if te_same(n, i["tytul"])), "")
            if (i.get("imdb") and re.search(rf"imdb\.com/title/{re.escape(i['imdb'])}\b", blok)) or te_same(nazwa, i["tytul"]):
                strona = a[1]
                break
        if not strona:
            return []
        odc = f"-s{i['sezon']:02}e{i['odcinek']:02}" if serial else ""
        t = self.pytaj(f"{self.URL}/napisy1,7,0-dla-{urllib.parse.quote(strona)}{odc}", brak_ok=True).decode("utf-8", "replace")
        wynik = []
        for tr, reszta in re.findall(r'(?is)<tr[^>]*title="([^"]*)"[^>]*>(.*?)</tr>', t):
            m = re.search(r'href="napiprojekt:([0-9a-f]{32})"', reszta)
            if not m or m[1] == skrot:
                continue
            czas = re.search(r"\b(\d{1,2}):(\d\d):(\d\d)\b", bez_znacznikow(reszta))
            roznica = abs(int(czas[1]) * 3600 + int(czas[2]) * 60 + int(czas[3]) - self.dlugosc) if czas else 999
            ai = re.search(r"(?i)maszynow|automat|chatgpt|\b(si|ai)\b", bez_znacznikow(html.unescape(tr)))
            wynik.append((max(0, 50 - roznica) - 60 * bool(ai), m[1], False, "NapiProjekt, " + (czas[0] if czas else "?")))
        return wynik

    def tresc(self, skrot):
        b = []
        for i, m, a in zip((14, 3, 6, 8, 2), (2, 2, 5, 4, 3), (0, 13, 16, 11, 5)):     # suma kontrolna NapiProjektu
            t = a + int(skrot[i], 16)
            b.append(f"{int(skrot[t:t + 2], 16) * m:x}"[-1])
        x = self.pytaj(self.URL + "/unit_napisy/dl.php", {"v": "dreambox", "kolejka": "false", "nick": "", "pass": "",
                       "napios": "Linux", "l": "PL", "f": skrot, "t": "".join(b)})
        return b"" if x[:4] == b"NPc0" else x

    def plik(self, co):
        return self.gotowe.get(co) or self.tresc(co)


class Napisy24(Baza):
    nazwa, jezyki, klucze = "Napisy24", ("pl",), ("n24_login", "n24_haslo")
    URL = adres("https://napisy24.pl")

    def lista(self, p, i, jezyk):
        h = moviehash(p)
        if not h:
            return []
        b = self.pytaj(self.URL + "/run/CheckSubAgent.php", dane={
            "postAction": "CheckSub", "ua": self.k["n24_login"], "ap": self.k["n24_haslo"], "fs": p.stat().st_size,
            "fh": h, "fn": i.get("wydanie") or p.name, "n24pref": 1})
        stan, _, self.paczka = b.partition(b"||")
        if stan[:5] == b"login":
            raise BladApi("Napisy24: login lub hasło odrzucone")
        return [(1000, "plik", False, "dobrane do pliku (Napisy24)")] if stan[:4] == b"OK-2" else []

    def plik(self, co):
        return self.paczka


class SubDL(Baza):
    nazwa, klucze = "SubDL", ("subdl",)
    URL, PLIKI = adres("https://api.subdl.com"), adres("https://dl.subdl.com")

    def lista(self, p, i, jezyk):
        serial = i["typ"] == "episode"
        q = {"api_key": self.k["subdl"], "languages": jezyk.upper(), "type": "tv" if serial else "movie",
             "unpack": 1, "releases": 1, "subs_per_page": 30}
        q.update({"imdb_id": i["imdb"]} if str(i.get("imdb") or "").startswith("tt") else {"film_name": norm(i["tytul"])})
        if serial:
            q.update(season_number=i["sezon"], episode_number=i["odcinek"])
        elif i["rok"]:
            q["year"] = i["rok"]
        o, wynik = self.json(self.URL + "/api/v1/subtitles", q, brak_ok=True), []
        if not o.get("status") and re.search(r"(?i)api.?key", str(o.get("error") or o.get("message") or "")):
            raise BladApi("SubDL: klucz odrzucony")
        for x in o.get("subtitles") or []:
            url, opis = x.get("url"), str(x.get("release_name") or x.get("name") or "")
            if serial and x.get("episode") not in (i["odcinek"], str(i["odcinek"])):
                moje = [f for f in x.get("unpack_files") or [] if (nr_odcinka(str(f.get("name"))) or f.get("episode")) == i["odcinek"]]
                url = moje[0].get("url") if moje else url if x.get("full_season") else None
            if url:
                ai = x.get("ai_translated")
                wynik.append((self.punkty(opis) - 8 * bool(x.get("hi")) - 60 * bool(ai), url, False, opis + " (SubDL)"))
        return wynik

    def plik(self, co):
        url = urllib.parse.urljoin(self.PLIKI + "/", co.lstrip("/")) if not re.match(r"https?:", co) else co
        host = urllib.parse.urlsplit(url).hostname or ""
        swoj = url.startswith(self.PLIKI) or host == "subdl.com" or host.endswith(".subdl.com")
        return self.pytaj(url, sekret={"x-api-key": self.k["subdl"]} if swoj else None)


class SubSource(Baza):
    nazwa, jezyki, klucze = "SubSource", tuple(NAZWY), ("subsource",)
    URL = adres("https://api.subsource.net") + "/api/v1"

    def lista(self, p, i, jezyk):
        sek, serial = {"X-API-Key": self.k["subsource"]}, i["typ"] == "episode"
        q = {"season": i["sezon"]} if serial else {}
        filmy, po_id = [], str(i.get("imdb") or "").startswith("tt")
        if po_id:
            filmy = self.json(self.URL + "/movies/search", {"searchType": "imdb", "imdb": i["imdb"], **q}, sekret=sek, brak_ok=True).get("data") or []
        if not filmy:
            po_id = False
            filmy = self.json(self.URL + "/movies/search", {"searchType": "text", "q": i["tytul"].lower(), **q}, sekret=sek, brak_ok=True).get("data") or []
        filmy = [f for f in filmy if (po_id or te_same(f.get("title"), i["tytul"]) and (not i["rok"] or serial or str(f.get("releaseYear")) == str(i["rok"])))
                 and (not serial or f.get("season") in (None, i["sezon"]))]
        if not filmy:
            return []
        q = {"language": NAZWY[jezyk].lower(), "limit": 100, "movieId": filmy[0]["movieId"]}
        if serial:
            q.update(seasonNumber=i["sezon"], episodeNumber=i["odcinek"])
        wynik = []
        for x in self.json(self.URL + "/subtitles", q, sekret=sek, brak_ok=True).get("data") or []:
            wyd = x.get("releaseInfo") or []
            opis = " ".join(map(str, wyd)) if isinstance(wyd, list) else str(wyd)
            m = ODC.search(opis)
            if x.get("foreignParts") or serial and m and (int(m[1] or m[3]), int(m[2] or m[4])) != (i["sezon"], i["odcinek"]):
                continue
            wynik.append((self.punkty(opis) - 8 * bool(x.get("hearingImpaired")), x["subtitleId"], False, opis[:80] + " (SubSource)"))
        return wynik

    def plik(self, co):
        return self.pytaj(f"{self.URL}/subtitles/{int(co)}/download", sekret={"X-API-Key": self.k["subsource"]})


class SubVault(Baza):
    nazwa, jezyki = "SubVault", tuple(NAZWY)
    URL = adres("https://api.subvault.tv")

    def dotyczy(self, i):
        return i["typ"] == "episode" and bool(i.get("tvdb"))

    def lista(self, p, i, jezyk):
        wynik = []
        for s in self.json(f"{self.URL}/shows/external/tvdb/{int(i['tvdb'])}", brak_ok=True).get("shows") or []:
            o = self.json(f"{self.URL}/subtitles/get/{urllib.parse.quote(str(s['id']))}/{i['sezon']}/{i['odcinek']}/{NAZWY[jezyk]}", brak_ok=True)
            for x in o.get("matchingSubtitles") or []:
                if x.get("completed"):
                    wynik.append((self.punkty(x.get("version")) - 8 * bool(x.get("hearingImpaired")), x["downloadUri"], False, f"{x.get('version')} (SubVault)"))
        return wynik

    def plik(self, co):
        return self.pytaj(self.URL + "/" + co.lstrip("/"))


class Jimaku(Baza):
    nazwa, jezyki, klucze = "Jimaku", ("ja",), ("jimaku",)
    URL = adres("https://jimaku.cc") + "/api"

    def lista(self, p, i, jezyk):
        sek, serial = {"Authorization": self.k["jimaku"]}, i["typ"] == "episode"
        tyt = i["tytul"] + (f" {i['sezon']}" if serial and i["sezon"] > 1 else "")
        for anime in ("true", "false"):
            for w in self.json(self.URL + "/entries/search", {"query": tyt, "anime": anime}, sekret=sek, brak_ok=True) or []:
                nazwy = [re.sub(r"(?i)\bseason\s+(\d)|\b(\d)(?:nd|rd|th) season", r"\1\2", str(w.get(n) or "")) for n in ("name", "english_name", "japanese_name")]
                if any(te_same(n, tyt) for n in nazwy):
                    pl = self.json(f"{self.URL}/entries/{int(w['id'])}/files", {"episode": i["odcinek"]} if serial else None, sekret=sek, brak_ok=True) or []
                    return [(self.punkty(f["name"]) + 5 * f["name"].endswith(".srt"), f["url"], False, f["name"] + " (Jimaku)")
                            for f in pl if f["name"].lower().endswith((".srt", ".ass", ".ssa", ".vtt", ".zip"))
                            and not re.search(r"(?i)whisper", f["name"])]
        return []

    def plik(self, co):
        if not re.match(r"https?://", co):
            raise BladApi("Jimaku: nieprawidłowy adres pliku")
        return self.pytaj(co)


OpenSubtitles.nazwa, OpenSubtitles.jezyki, OpenSubtitles.klucze = "OpenSubtitles", None, ("api_key",)
OpenSubtitles.dziala, OpenSubtitles.dotyczy = Baza.dziala, Baza.dotyczy
BAZY = {"animesub": AnimeSub, "napiprojekt": NapiProjekt, "napisy24": Napisy24, "opensubtitles": OpenSubtitles,
        "subdl": SubDL, "subsource": SubSource, "subvault": SubVault, "jimaku": Jimaku}      # w tej kolejności
DOMYSLNE = ["animesub", "napiprojekt", "opensubtitles"]


def zrodla(k, wybrane, jezyk):
    return [b for b in (BAZY[x](k) for x in BAZY if x in wybrane) if b.dziala(jezyk)]


def bez_klucza(k, wybrane, jezyk):
    """Nazwy zaznaczonych źródeł, których nie sprawdzamy, bo brakuje klucza albo loginu."""
    return [b.nazwa for b in (BAZY[x](k) for x in BAZY if x in wybrane)
            if not b.dziala(jezyk) and (b.jezyki is None or jezyk in b.jezyki)]


def krotki_blad(nazwa, e):
    """Komunikat bazy bez surowej odpowiedzi serwera."""
    e = str(e)
    if e.startswith(nazwa + ": "):
        return e[len(nazwa) + 2:]
    m = re.search(r"zwróciło (\d+)", e)
    if m:
        return "klucz lub login odrzucony" if m[1] in ("401", "403") else f"błąd {m[1]}"
    return "brak połączenia" if e.startswith("Brak połączenia") else e


def powod(raport, i, jezyk, pominiete=()):
    """Dlaczego nie ma dobrych napisów, zdaniami dla użytkownika.
    raport: po jednym wpisie na sprawdzoną bazę {"baza", "stan", "ile", "proby", "opis"}, stan:
    'brak' | 'niepewne' | 'niepasuja' | 'zle' (nie dało się użyć plików) | 'blad' | 'limit'."""
    czyje = "polskich napisów" if jezyk == "pl" else f"napisów w języku „{jezyk}”"
    co = "odcinka" if i["typ"] == "episode" else "filmu"
    puste, zdania = [r["baza"] for r in raport if r["stan"] == "brak"], []
    if puste:
        zdania.append(f"nie ma {czyje} do tego {co} w: {', '.join(puste)}")
    for r in raport:
        ile, zadne = r["ile"], "żadne nie pasują" if r["proby"] >= r["ile"] else f"sprawdzone ({r['proby']}) nie pasują"
        opis = {"niepewne": f"są napisy ({ile}), ale nie ma pewności, że pasują do tego pliku",
                "niepasuja": f"są napisy ({ile}), ale {zadne} do tego pliku",
                "zle": f"są napisy ({r['ile']}), ale nie da się ich użyć" + (f": {r['opis']}" if r["opis"] else ""),
                "limit": (f"są napisy ({r['ile']}), ale " if r["ile"] else "") + "dzienny limit jest wyczerpany",
                "blad": r["opis"]}.get(r["stan"])
        if opis:
            zdania.append(f"{r['baza']}: {opis}")
    if pominiete:
        zdania.append(f"Nie sprawdzam, bo brakuje klucza: {', '.join(pominiete)}")
    if not raport:
        zdania.insert(0, "żadne z włączonych źródeł nie ma napisów do takich tytułów")
    elif len(puste) == len(raport) and not pominiete:
        zdania.append("Szukanie od razu jeszcze raz nic nie da")
    elif "niepasuja" in (stany := {r["stan"] for r in raport}) and stany <= {"brak", "niepasuja"}:
        zdania.append(f"Pomóc może inne wydanie tego {co}")
    return ". ".join(zdania) + "."


def przejsciowy(opis):
    """Czy to kłopot, który sam mija. Zły klucz albo uszkodzony plik nie mija."""
    return bool(re.search(r"(?i)nie odpowiada|brak połączenia|niezrozumiała odpowiedź|błąd (429|5\d\d)|nie udało się (pobrać|zainstalować)|przestał się posuwać", str(opis)))


def do_ponowienia(raport):
    """Co przeszkodziło tylko na jakiś czas -> {"limit": [bazy], "kiedy": odnowienie limitu albo 0} albo None."""
    limit = [r for r in raport if r["stan"] == "limit"]
    if limit or any(r["stan"] in ("blad", "zle") and przejsciowy(r["opis"]) for r in raport):
        return {"limit": [r["baza"] for r in limit], "kiedy": min((r["kiedy"] for r in limit if r["kiedy"]), default=0)}
    return None


W_FILMIE = {"niepewne": "w filmie są już napisy w tym języku, ale nie ma pewności, że pasują", "obce": "w filmie są już napisy w tym języku, ale nie pasują do dźwięku",
            "niepelne": "w filmie są już napisy w tym języku, ale niepełne",
            "obrazkowe": "w filmie są już napisy w tym języku, ale jako obrazki, których odtwarzacz Komado nie pokaże"}


def uzupelnij(i):
    """Gatunki (czy to anime), numer TVDB i liczba odcinków we wcześniejszych sezonach z opisu serialu."""
    if i["typ"] == "episode" and str(i.get("imdb") or "").startswith("tt") and ("gatunki" not in i or (i["sezon"] or 1) > 1 and "Animation" in i["gatunki"]):
        try:
            m = Baza({}).json(f"{CINEMETA}/meta/series/{i['imdb']}.json", brak_ok=True).get("meta") or {}
            i.update(gatunki=m.get("genres") or m.get("genre") or i.get("gatunki") or [], tvdb=m.get("tvdb_id"),
                     wczesniej=sum(0 < (v.get("season") or 0) < (i["sezon"] or 1) for v in m.get("videos") or []))
        except (BladApi, Limit):
            pass
    return i


# ---------- język napisów ----------
SLOWA = {"pl": "nie to się jest że na do co jak ale tak czy mnie już tylko jestem żeby", "en": "the you and is it that what this are have not with for your was",
         "de": "ich nicht das ist und der die sie wir ein haben mit was auf", "es": "que no es una por los para está pero qué las como con",
         "fr": "je vous est pas que les une dans pour des c'est nous mais", "it": "che non è una per sono cosa mi ho il di come",
         "cs": "že je to se jsem jak ale není co tak jsi být", "pt": "que não uma você para com está isso mas ele por"}
SLOWA = {k: set(v.split()) for k, v in SLOWA.items()}


def zgadnij(tekst):
    """Język napisów po najczęstszych słowach. "" = nie wiadomo"""
    s = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", tekst.lower())
    wynik = sorted(((sum(x in v for x in s) / max(1, len(s)), k) for k, v in SLOWA.items()), reverse=True)
    return wynik[0][1] if len(s) > 60 and wynik[0][0] > 0.08 and wynik[0][0] > 1.5 * wynik[1][0] else ""


def tresc(srt):
    return re.sub(r"(?m)^\s*\d+\s*$|^.*-->.*$|<[^>]*>|\{[^}]*\}", "", srt)


# ---------- synchronizacja ----------

_LAPSE = None
TEKSTOWE = ("subrip", "ass", "ssa", "webvtt", "mov_text", "text")
W_DZWIEKU = ("subrip", "ass", "ssa", "webvtt", "mov_text", "hdmv_pgs_subtitle", "dvd_subtitle")     # te napisy trafiają do małego pliku z dźwiękiem
ODCZYT = threading.Lock()       # dysk czyta naraz jeden film
WOLNY_DYSK = threading.Event()  # bieżący film jest już przeczytany, można czytać następny
WOLNY_DYSK.set()


def lapse():
    """-> (program LAPSE, środowisko, czy ma dokładny wykrywacz mowy). Instaluje go AutoSubSync."""
    global _LAPSE
    if not _LAPSE:
        r = uruchom([python_silnika(), "-c", "import os, sys, sysconfig;"
                     "sys.path.insert(0, os.path.join(sysconfig.get_path('purelib'), 'main'));"
                     "from resources import lapse_download as l; p = l.installed(None);"
                     "p = p if l.current_version(p) else l.download();"
                     "print(p); print(os.path.join(sysconfig.get_path('purelib'), 'PyQt6', 'Qt6', 'bin'))"], limit=LIMIT_S)
        linie = r.stdout.strip().splitlines()
        if r.returncode or len(linie) < 2 or not Path(linie[-2]).is_file():
            raise BladApi("Nie udało się pobrać silnika LAPSE: " + (r.stderr or r.stdout).strip()[-200:])
        prog, srod = linie[-2], {**os.environ, "LAPSE_CACHE": str(MOWA)}
        dokladny = uruchom([prog, "--vad"], limit=60, srod=srod).returncode == 0
        if not dokladny and os.name == "nt":    # bywa, że w Windowsie brakuje bibliotek, które są w Qt
            z_qt = {**srod, "PATH": linie[-1] + os.pathsep + srod.get("PATH", "")}
            if uruchom([prog, "--vad"], limit=60, srod=z_qt).returncode == 0:
                srod, dokladny = z_qt, True
        _LAPSE = prog, srod, dokladny
    return _LAPSE


def pamiec_mowy(wzor):
    """Tu LAPSE zapisuje miejsca mowy znalezione w tym filmie. Osobny folder, bo nazwy plików w nim wymyśla sam."""
    return MOWA / wzor.stem if wzor.parent == MOWA else MOWA


def silnikiem(wzor, *reszta, **opcje):
    """Uruchamia LAPSE."""
    prog, srod, _ = lapse()
    return uruchom([prog, wzor, *reszta], limit=LIMIT_S, srod={**srod, "LAPSE_CACHE": str(pamiec_mowy(wzor))}, **opcje)


def lapsem(wzor, wej, wyj, *tryb):
    """wzor: film, sam dźwięk albo inne napisy. -> (plik|None, ocena: 'solid' | 'unsure' | 'nothing', pewność, jaka część filmu to potwierdza)"""
    with mierz("dopasowanie"):
        r = od_nowa(lambda: silnikiem(wzor, wej, *tryb, "--output", wyj, "--no-backup", "--no-embedded", "--encoding", "utf8", "--json"))
    for l in reversed(r.stdout.splitlines()):
        if l.startswith("{"):
            o = json.loads(l)
            plik = Path(o.get("output") or wyj)     # niepewny wynik trafia do pliku obok
            if plik.is_file() and plik != wej:
                return plik, o.get("verdict") or "nothing", float(o.get("sigma") or 0), float(o.get("agreement", 1))
            break
    return None, "nothing", 0.0, 0.0


def ffsubsync(wzor, wej, wyj, stop=None):
    """Drugi silnik, przez AutoSubSync. -> plik|None"""
    r = od_nowa(lambda: uruchom([assy(), "sync", wzor, wej, "-o", wyj, "-t", "ffsubsync", "--encoding", "utf_8", "--json",
                                 "--no-embedded-subtitles"], limit=LIMIT_S, stop=stop))
    for l in reversed(r.stdout.splitlines()):
        if l.startswith("{"):
            return wyj if json.loads(l).get("ok") and wyj.exists() and czasy(wyj) else None
    return None


def czas_odczytu(p):
    """Tyle sekund może zająć przeczytanie całego pliku z bardzo wolnego dysku (5 MB/s)."""
    return p.stat().st_size / 5e6


def czasy(p):
    return [int(a) * 3600 + int(b) * 60 + int(c) + int(d) / 1000 for a, b, c, d in
            re.findall(r"(?m)^\s*(\d+):(\d\d):(\d\d)[,.](\d{3})\s*-->", p.read_text(encoding="utf-8-sig", errors="replace"))]


def rozjazd(a, b):
    """Typowa różnica czasu (s) między dwiema wersjami tych samych napisów."""
    x, y = czasy(a), czasy(b)
    if not x or abs(len(x) - len(y)) > 0.05 * len(x):
        return 999.0
    r = sorted(abs(p - q) for p, q in zip(x, y))
    return max(statistics.median(r), r[int(0.8 * (len(r) - 1))])


def plik_dzwieku(wideo):
    st = wideo.stat()
    return MOWA / (hashlib.sha1(f"{wideo}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest()[:20] + ".mkv")


def dzwiek(wideo, stop=None):
    with mierz("dzwiek") as m:
        return _dzwiek(wideo, stop, m)


def _dzwiek(wideo, stop, m):
    """Mały plik z samym dźwiękiem i napisami z filmu. Film jest czytany raz i po kolei, bo to trwa najdłużej,
    a silnik czyta z wielu miejsc naraz, co na dysku talerzowym byłoby wolne. stop: praca w tle."""
    wzor, koniec = plik_dzwieku(wideo), stop or przerwano
    while not ODCZYT.acquire(timeout=0.5):
        if koniec():
            raise Przerwane
    czesc = wzor.with_suffix(".czesc")
    try:
        if wzor.exists():
            m["zawczasu"] = True
            return wzor
        MOWA.mkdir(parents=True, exist_ok=True)
        if not stop:
            mow("      odczytuję dźwięk z filmu...")
        r = uruchom([ffmpeg()[1], "-v", "error", "-show_entries", "stream=index,codec_type,codec_name,channels:stream_tags=title"
                     ":format=duration", "-of", "json", wideo], limit=LIMIT_S, stop=stop)
        o = json.loads(r.stdout or "{}")
        st = o.get("streams") or []
        audio = [x for x in st if x.get("codec_type") == "audio"]
        if not audio:
            raise BladApi("Ten plik nie ma dźwięku.")
        opis = lambda x: " ".join(str(v) for v in (x.get("tags") or {}).values())
        a = next((x for x in audio if not re.search(r"(?i)comment|komentarz|audiodeskrypcja|descri", opis(x))), audio[0])
        cmd = [ffmpeg()[0], "-v", "error", "-y", "-i", wideo, "-map", f"0:{a['index']}"]
        for x in st:
            if x.get("codec_type") == "subtitle" and x.get("codec_name") in W_DZWIEKU:
                cmd += ["-map", f"0:{x['index']}"]
        cmd += ["-c", "copy"]
        for n, x in enumerate(x for x in st if x.get("codec_type") == "subtitle" and x.get("codec_name") in W_DZWIEKU):
            if x["codec_name"] == "mov_text":       # MKV nie przyjmuje napisów w formacie z MP4
                cmd += [f"-c:s:{n}", "srt"]
        if a.get("codec_name") not in ("aac", "ac3", "eac3", "mp3", "opus", "vorbis"):     # DTS i dźwięk bezstratny zajęłyby gigabajty
            cmd += ["-c:a", "ac3", "-b:a", "448k", "-ac", str(min(6, int(a.get("channels") or 2)))]
        r = od_nowa(lambda: ffmpeg_z_postepem(cmd + ["-f", "matroska", czesc], czesc, float((o.get("format") or {}).get("duration") or 0),
                                              wideo.stat().st_size, (lambda *_: None) if stop else postep, stop))
        if r.returncode or not czesc.exists():
            raise BladApi("Nie udało się odczytać dźwięku z pliku wideo: " + r.stderr.strip()[-200:])
        os.replace(czesc, wzor)
        m["mb"] = wideo.stat().st_size / 1e6
        return wzor
    finally:
        ODCZYT.release()
        if not stop:
            postep(0, 0)
        try:
            czesc.unlink(missing_ok=True)
        except OSError:
            pass


def z_wyprzedzeniem(wideo, stop):
    """W tle, gdy poprzedni film jest dopasowywany: czyta dźwięk następnego i szuka w nim mowy. Nic nie zgłasza."""
    try:
        while not WOLNY_DYSK.wait(0.5):
            if stop():
                return
        wzor = dzwiek(wideo, stop)
        with tempfile.TemporaryDirectory() as t:
            proba = Path(t) / "proba.srt"
            proba.write_text("".join(f"{n}\n00:{n:02}:00,000 --> 00:{n:02}:02,000\nx\n\n" for n in range(1, 13)), encoding="utf-8")
            silnikiem(wzor, proba, "nosplit", "--dry-run", "--no-embedded", "--json", "--threads", max(1, (os.cpu_count() or 2) // 2), stop=stop)
    except (BladApi, Przerwane, OSError, ValueError):
        pass            # film i tak przejdzie zwykłą drogą


def posprzataj(wideo=None):
    """Usuwa dźwięk skończonego filmu i pozostałości starsze niż MOWA_DNI."""
    try:
        if wideo:
            plik_dzwieku(wideo).unlink(missing_ok=True)
        for q in MOWA.iterdir():
            if time.time() - q.stat().st_mtime > (1 if q.suffix in (".mkv", ".czesc") else MOWA_DNI) * 86400:
                shutil.rmtree(q) if q.is_dir() else q.unlink()
    except OSError:
        pass


def pakiety(wzor, nr):
    """Kiedy na ekranie są napisy obrazkowe (z Blu-ray albo DVD): sam obrazek jest zbędny, wystarczą czasy pakietów."""
    r = uruchom([ffmpeg()[1], "-v", "error", "-select_streams", str(nr), "-show_entries", "packet=pts_time,duration_time,size", "-of", "json", wzor], limit=LIMIT_S)
    pak = sorted((float(x["pts_time"]), float(x.get("duration_time") or 0), int(x["size"])) for x in json.loads(r.stdout or "{}").get("packets", []) if "pts_time" in x)
    kwestie, trwa = [], False
    for n, (t, d, rozmiar) in enumerate(pak):
        if rozmiar < 100:       # pusty pakiet tylko zdejmuje poprzedni napis z ekranu
            trwa = False
            continue
        dalej = pak[n + 1][0] if n + 1 < len(pak) else t + 3
        koniec = min(t + d if d else dalej, dalej, t + 10)
        if trwa and t - kwestie[-1][1] < 0.05 and t - pak[n - 1][0] < 0.2:      # napis pojawia się stopniowo
            kwestie[-1][1] = koniec
        else:
            kwestie.append([t, koniec])
        trwa = True
    return "".join(f"{n}\n{_czas(a)} --> {_czas(b)}\nnapis\n\n" for n, (a, b) in enumerate(kwestie, 1))


def wzorce(wzor, jezyk, tmp):
    """Napisy w innych językach z małego pliku z dźwiękiem, które mogą być wzorcem czasu. Najpierw angielskie, najpierw tekstowe.
    Tekst w moim języku odpada, bo to jego czasy są podejrzane. -> [(plik .srt, język)]"""
    dlugosc, lista = sciezki(wzor)
    wynik = []
    for nr, typ, format_, kod, tytul, wymuszone in lista:
        if typ != "subtitle" or wymuszone or re.search(r"(?i)\bsigns?\b|\bsongs?\b|comment|komentarz", tytul):
            continue
        out = tmp / f"wzorzec{nr}.srt"
        if format_ in TEKSTOWE:
            uruchom([ffmpeg()[0], "-v", "error", "-y", "-copyts", "-i", wzor, "-map", f"0:{nr}", "-c:s", "srt", out], limit=LIMIT_S)
            tekst = tresc(out.read_text(encoding="utf-8", errors="replace")) if out.exists() else ""
            j = zgadnij(tekst) or next((k for k, v in {**KODY, "de": "deu", "fr": "fra", "cs": "ces"}.items() if kod in (k, v)), KODY.get(kod) or kod)
            if j in ("", "und", jezyk):     # bez podpisu i nie do poznania: to mogą być te złe napisy
                continue
        else:
            out.write_text(pakiety(wzor, nr), encoding="utf-8")
            j = "en" if kod in ("en", "eng") else kod
        ile = len(czasy(out)) if out.exists() else 0
        if ile >= max(20, 3 * dlugosc / 60):        # mniej mają same szyldy albo wstawki
            wynik.append((j != "en", format_ not in TEKSTOWE, -ile, out, j))
    return [(x[3], x[4]) for x in sorted(wynik, key=lambda x: x[:3])]


def z_napisow(wzor, wej, wyj, jezyk, uzyte):
    """Trzeci silnik: dopasowuje napisy do angielskich (albo innych obcych), które już są w filmie.
    Pomaga, gdy dźwięk nie wystarcza: muzyka, hałas, śpiew, mało dialogów. uzyte: tu dopisuje wzorce. -> plik|None, gdy jest pewny"""
    if "subtitle" not in info(ffmpeg()[1], wzor)[0]:
        return None
    tmp = wyj.parent
    for wzorzec, j in wzorce(wzor, jezyk, tmp)[:3]:
        mow(f"      dopasowuję do napisów z filmu ({'angielskie' if j == 'en' else j or 'inny język'})...")
        # napisy z filmu też bywają przesunięte; gdy dźwięk mówi to wyraźnie, najpierw poprawiamy je
        popr, ocena, _, zgoda = lapsem(wzor, wzorzec, tmp / f"{wzorzec.stem}.popr.srt")
        if popr and ocena == "solid" and zgoda >= ZGODA and rozjazd(wzorzec, popr) > ZGODNOSC_S:
            wzorzec = popr
        uzyte.append(wzorzec)
        for tryb in ((), ("split",)):       # drugi raz tylko wtedy, gdy pasuje kawałek filmu: szukamy wyciętych scen
            plik, ocena, _, zgoda = lapsem(wzorzec, wej, wyj, *tryb)
            if ocena == "solid" and zgoda >= ZGODA:
                uzyte[:] = [wzorzec]
                return plik
            if ocena == "nothing":
                break
    return None


def kwestie(p):
    """-> [(początek, koniec)] w sekundach"""
    s = lambda x: sum(float(a) * m for a, m in zip(x.replace(",", ".").split(":"), (3600, 60, 1)))
    return [(s(a), s(b)) for a, b in re.findall(r"(?m)^\s*(\d+:\d\d:\d\d[,.]\d+)\s*-->\s*(\d+:\d\d:\d\d[,.]\d+)", na_srt(p.read_bytes()))]


def porownaj(wzor, wej, srt, pierwszy, ocena, tmp, jezyk):
    """Główny silnik nie jest pewny: pozostałe dwa ruszają jednocześnie, a wspólny miernik wybiera najlepszy wynik.
    wej: napisy (.srt albo .ass), srt: to samo jako .srt, pierwszy: wynik głównego silnika albo None.
    -> (plik, ocena: 'solid' | 'unsure' | 'nothing', wynik miernika)"""
    mow("      wynik do potwierdzenia, sprawdzam dwoma pozostałymi...")
    uzyte, pewny, czas = [], threading.Event(), {}

    def drugi():
        start = time.monotonic()
        try:
            return ffsubsync(wzor, srt, tmp / f"{srt.stem}.ff.srt", lambda: pewny.is_set() or przerwano())
        except Przerwane:
            if przerwano():
                raise
            return None         # trzeci jest już pewny, nie ma na co czekać
        finally:
            czas["drugi"] = time.monotonic() - start

    def trzeci():
        start = time.monotonic()
        try:
            p = z_napisow(wzor, wej, tmp / f"{wej.stem}.em{wej.suffix}", jezyk, uzyte)
            if p:
                pewny.set()
            return p
        finally:
            if uzyte:
                czas["trzeci"] = time.monotonic() - start

    with mierz("dopasowanie") as m, ThreadPoolExecutor(2) as pula:
        prace, wyniki, blad = [pula.submit(trzeci), pula.submit(drugi)], [], None
        for x in prace:
            try:
                wyniki.append(x.result())
            except (BladApi, OSError, ValueError) as e:       # jeden silnik może zawieść, dopóki jest wynik drugiego
                wyniki.append(None)
                blad = e
        m.update(czas)
        if isinstance(blad, Zawieszone) and not any(wyniki):
            raise blad
        z_filmu, ff = wyniki
        odniesienia = [kwestie(x) for x in uzyte[:1]]
        for x in sorted(pamiec_mowy(wzor).glob("*.spans"))[:1]:
            odniesienia.append(miernik.z_pliku_mowy(x))
        if pierwszy:
            pierwszy_srt = tmp / f"{srt.stem}.pierwszy.srt"
            pierwszy_srt.write_text(na_srt(pierwszy.read_bytes()), encoding="utf-8")
        zgodne = bool(pierwszy and ff and ocena == "unsure" and rozjazd(pierwszy_srt, ff) <= ZGODNOSC_S)
        lista = []
        for nr, p in enumerate((z_filmu, pierwszy, ff if wej.suffix == ".srt" else None, wej)):       # na końcu napisy bez zmian
            if p:
                pomiary = [miernik.zmierz(kwestie(p), o) for o in odniesienia]
                pewne = nr == 0 or nr == 1 and ocena == "solid" or zgodne and nr in (1, 2) or any(w >= PEWNE and c >= PEWNA_CZESC for w, c in pomiary)
                lista.append((pewne, sum(w for w, _ in pomiary), -nr, p, max((w for w, _ in pomiary), default=0.0)))
    pewne, _, nr, p, wynik = max(lista, key=lambda x: x[:3])
    mow(f"      najlepszy wynik: {('napisy z filmu', 'silnik główny', 'silnik drugi', 'bez zmian')[-nr]}, miernik {wynik:.1f}")
    if pewne:
        return p, "solid", wynik
    # bez dokładnego wykrywacza mowy „nothing” nie dowodzi, że napisy są obce
    return p, "nothing" if ocena == "nothing" and wynik < PEWNE and lapse()[2] else "unsure", wynik


CZAS_KWESTII = re.compile(r"(?m)^(?P<przed>\s*)(?P<a>\d+:\d\d:\d\d,\d+)(?P<mid>\s*-->\s*)(?P<b>\d+:\d\d:\d\d,\d+)"
                          r"|^(?P<przed2>Dialogue:[^,\n]*,\s*)(?P<a2>\d+:\d\d:\d\d\.\d+)(?P<mid2>\s*,\s*)(?P<b2>\d+:\d\d:\d\d\.\d+)")


def opening(wideo, wzor):
    """Kiedy w odcinku jest opening albo czołówka -> [początek, koniec] w sekundach | None. Aplikacja podstawia tu wykrywanie z odtwarzacza."""
    return None


def zapisz_czasy(tekst, nowe, out):
    """nowe: (początek, koniec) po kolei dla każdej kwestii, None = bez zmian"""
    nr = iter(nowe)

    def zapis(t, ass):
        cs = max(0, round(t * 100))
        return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}" if ass else formaty.czas(t)

    def nowy(m):
        x = next(nr)
        if x is None:
            return m[0]
        ass = m["a"] is None
        return (m["przed2"] if ass else m["przed"]) + zapis(x[0], ass) + (m["mid2"] if ass else m["mid"]) + zapis(x[1], ass)
    with open(out, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write(CZAS_KWESTII.sub(nowy, tekst))


def przed_openingiem(wzor, wej, wynik, tmp, jezyk, wideo=None):
    """Napisy pasują, ale silnik przesuwa cały odcinek naraz, a krótka scena przed openingiem nie zmienia jego oceny.
    Dlatego sprawdzamy ją osobno. wej: napisy sprzed dopasowania, wynik: po nim. -> poprawiony plik|None, gdy nic nie trzeba"""
    tekst = wynik.read_text(encoding="utf-8-sig", errors="surrogateescape")
    s = lambda x: sum(float(a) * m for a, m in zip(x.replace(",", ".").split(":"), (3600, 60, 1)))
    czasy_z = lambda t: [(s(m["a"] or m["a2"]), s(m["b"] or m["b2"])) for m in CZAS_KWESTII.finditer(t)]
    po, przed = czasy_z(tekst), czasy_z(wej.read_text(encoding="utf-8-sig", errors="surrogateescape"))
    # silnik obcina do zera kwestie, które wypadły przed początkiem filmu; ich prawdziwe miejsce widać z reszty
    if len(po) == len(przed):
        cale = sorted((x[0], y[0]) for x, y in zip(przed, po) if y[0] > 0.05)
        if len(cale) > 20:
            (x1, y1), (x2, y2) = cale[0], cale[len(cale) // 2]
            tempo = (y2 - y1) / (x2 - x1) if x2 - x1 > 60 else 1.0
            if not 0.94 < tempo < 1.07:
                tempo = 1.0
            po = [y if y[0] > 0.05 else tuple(y1 + (v - x1) * tempo for v in x) for x, y in zip(przed, po)]
    k = sorted({x for x in po if 0.2 < x[1] - x[0] < 12})       # bez pojedynczych klatek karaoke i długich szyldów
    if not k or k[-1][1] > WSTEP_MAKS_S:
        return None
    znalezione = None
    for wzorzec, _ in wzorce(wzor, jezyk, tmp)[:2] if "subtitle" in info(ffmpeg()[1], wzor)[0] else []:
        obce = kwestie(wzorzec)
        w, czesc = miernik.zmierz(k, obce)
        if w >= PEWNE and czesc >= ZGODA:       # te napisy same są na swoim miejscu, więc rozstrzygają
            znalezione = miernik.wstep(k, obce, 3), WSTEP_NAPISY
            break
    if not znalezione:
        mowa = [x for p in sorted(pamiec_mowy(wzor).glob("*.spans"))[:1] for x in miernik.z_pliku_mowy(p)]
        # znany opening zawęża możliwe miejsca tak, że wystarcza sam dźwięk
        op = opening(wideo, wzor) if wideo and mowa else None
        znalezione = (miernik.przed_znanym(k, mowa, op), WSTEP_ZNANY) if op else (miernik.wstep(k, mowa, 40), WSTEP_MOWA)
    if not znalezione[0] or znalezione[0][2] < znalezione[1] or abs(znalezione[0][1]) < miernik.WSTEP_MIN_S:
        return None
    ile, o_ile, _ = znalezione[0]
    granica = k[ile][0] - 0.01
    out = tmp / f"{wynik.stem}.wstep{wynik.suffix}"
    zapisz_czasy(tekst, [(a + o_ile, b + o_ile) if a < granica else None for a, b in po], out)
    mow(f"      scena przed openingiem była {'za wcześnie' if o_ile > 0 else 'spóźniona'} o {abs(o_ile):.1f} s, przesuwam ją osobno".replace(".", ",", 1))
    return out


def zachodza(srt):
    """Dwie sceny naraz w napisach .srt: odcinek jest przecięty w złym miejscu. Szyldy mogą się nakładać na dialog."""
    szyld = lambda t: all(w.startswith("[") or w.endswith("]") for w in t.split("\n"))
    return miernik.sceny_na_sobie([x[:2] for x in sorted(formaty.odczytaj(srt.read_bytes()), key=lambda x: x[:2]) if not szyld(x[2])])


def popraw_podzialy(wzor, wej, wynik, tmp):
    """Silnik przesunął części odcinka osobno, ale mógł go przeciąć w złym miejscu. wej: napisy sprzed dopasowania. -> poprawiony plik|None"""
    tekst = wynik.read_text(encoding="utf-8-sig", errors="surrogateescape")
    s = lambda x: sum(float(a) * m for a, m in zip(x.replace(",", ".").split(":"), (3600, 60, 1)))
    czasy_z = lambda t: [(s(m["a"] or m["a2"]), s(m["b"] or m["b2"])) for m in CZAS_KWESTII.finditer(t)]
    po = czasy_z(tekst)
    mowa = [x for p in sorted(pamiec_mowy(wzor).glob("*.spans"))[:1] for x in miernik.z_pliku_mowy(p)]
    nowe = miernik.podzialy(czasy_z(wej.read_text(encoding="utf-8-sig", errors="surrogateescape")), po, mowa)
    if not nowe:
        return None
    out = tmp / f"{wynik.stem}.podzial{wynik.suffix}"
    zapisz_czasy(tekst, [x if abs(x[0] - y[0]) > 0.02 else None for x, y in zip(nowe, po)], out)
    mow("      część napisów została przy złej scenie, poprawiam miejsce podziału")
    return out


def rozstaw_plyty(wzor, srt, tmp, plyty):
    """Napisy z kilku płyt: każda trafia tam, gdzie najlepiej pokrywa się z mową, zawsze po poprzedniej."""
    lapsem(wzor, srt, tmp / f"{srt.stem}.mowa.srt")         # przy okazji zapisuje miejsca mowy
    mowa = [x for p in sorted(pamiec_mowy(wzor).glob("*.spans"))[:1] for x in miernik.z_pliku_mowy(p)]
    k = kwestie(srt)
    if len(mowa) < 10:
        return
    mow("      napisy są na kilku płytach, ustawiam każdą osobno...")
    wzorzec, nowe, koniec, tempa = miernik.Wzorzec(mowa), [], None, (1.0, 25 / 23.976, 23.976 / 25)
    for od, do in zip(plyty, [*plyty[1:], float("inf")]):
        czesc = [(a - od, z - od) for a, z in k if od <= a < do]
        zakres = (-60.0, 90.0) if koniec is None else (koniec - czesc[0][0] - 1, koniec + 240)
        d, tempo = miernik.ustaw(czesc, wzorzec, *zakres, tempa)
        nowe += [(max(0.0, a * tempo + d), max(0.1, z * tempo + d)) for a, z in czesc]
        koniec, tempa = nowe[-1][1], (tempo,)
    po_kolei = iter(nowe)
    srt.write_text(re.sub(r"(?m)^\d+:\d\d:\d\d,\d+ --> \d+:\d\d:\d\d,\d+$", lambda m: " --> ".join(map(formaty.czas, next(po_kolei))),
                          srt.read_text(encoding="utf-8")), encoding="utf-8")


def dopasuj(wideo, srt, tmp, jezyk, plyty=()):
    """Dopasowuje napisy do dźwięku, a gdy główny silnik nie jest pewny, wybiera najlepszy z trzech wyników.
    plyty: gdzie zaczynają się kolejne płyty, gdy napisy są sklejone z kilku.
    -> (plik|None, ocena: 'solid' | 'unsure' | 'nothing', pewność)"""
    wzor = dzwiek(wideo)
    WOLNY_DYSK.set()
    mow("      dopasowuję napisy do dźwięku...")
    try:
        if plyty:
            rozstaw_plyty(wzor, srt, tmp, plyty)
        plik, ocena, pewnosc, zgoda = lapsem(wzor, srt, tmp / f"{srt.stem}.la.srt")
    except Zawieszone:
        raise
    except BladApi as e:        # bez głównego silnika zostaje drugi, ale jemu samemu nie ufamy
        mow(f"      ! {e}")
        return ffsubsync(wzor, srt, tmp / f"{srt.stem}.ff.srt"), "unsure", 0.0
    if ocena != "solid" or zgoda < ZGODA:
        plik, ocena, pewnosc = porownaj(wzor, srt, srt, plik, ocena, tmp, jezyk)
    if plik:
        plik = popraw_podzialy(wzor, srt, plik, tmp) or plik
    if ocena == "solid":
        plik = przed_openingiem(wzor, srt, plik, tmp, jezyk, wideo) or plik
        if zachodza(plik) and not zachodza(srt):
            ocena = "unsure"
    return plik, ocena, pewnosc


def sprawdz(wzor, plik, tmp, jezyk, wideo=None):
    """Czy te napisy (.srt albo .ass) pasują do dźwięku, a gdy on nie wystarcza, do obcych napisów z filmu. wzor: wynik dzwiek().
    -> (ocena: 'dobre' | 'przesuniete' | 'niepewne' | 'obce', o ile sekund spóźnione (minus = za wcześnie), poprawiony plik|None)"""
    wyj, srt, po = tmp / f"{plik.stem}.popr{plik.suffix}", tmp / f"{plik.stem}.przed.srt", tmp / f"{plik.stem}.po.srt"
    with mierz("dopasowanie"):
        r = od_nowa(lambda: silnikiem(wzor, plik, "--output", wyj, "--no-backup", "--no-embedded", "--encoding", "utf8", "--json"))
    o = next((json.loads(l) for l in reversed(r.stdout.splitlines()) if l.startswith("{")), None)
    glucho = o is None      # np. w dźwięku nie słychać mowy; zostają obce napisy z filmu
    o = o or {}
    ocena, wynik = o.get("verdict") or "nothing", Path(o.get("output") or wyj)
    if not wynik.is_file():
        wynik = plik        # nic by się nie przesunęło
    elif not glucho:
        wynik = popraw_podzialy(wzor, plik, wynik, tmp) or wynik
    srt.write_text(na_srt(plik.read_bytes()), encoding="utf-8")
    po.write_text(na_srt(wynik.read_bytes()), encoding="utf-8")
    roznica, zgoda = rozjazd(srt, po), float(o.get("agreement", 1))
    dobre = ocena == "unsure" and roznica <= ZGODNOSC_S      # przypadek nie trafiłby akurat w obecne miejsce
    if not dobre and (ocena != "solid" or zgoda < ZGODA):
        nowy, ocena, _ = porownaj(wzor, plik, srt, None if glucho else wynik, ocena, tmp, jezyk)
        if ocena == "solid":
            po.write_text(na_srt(nowy.read_bytes()), encoding="utf-8")
            roznica, wynik = rozjazd(srt, po), nowy
        elif glucho:
            raise BladApi("w tym filmie nie słychać mowy, więc nie ma do czego porównać napisów" if "No speech" in r.stderr
                          else "silnik nie odczytał tych napisów: " + r.stderr.strip()[-200:])
    if dobre or ocena == "solid":
        # dźwięk ocenia cały odcinek naraz, więc krótkiej sceny obok nie słychać; widać ją za to w samych napisach
        if plik.suffix == ".srt" and zachodza(po):
            return "niepewne", 0.0, None
        if dobre or roznica <= ZGODNOSC_S:      # reszta odcinka zostaje dokładnie tam, gdzie była
            wstep = przed_openingiem(wzor, plik, plik, tmp, jezyk, wideo)
            return ("przesuniete", 0.0, wstep) if wstep else ("dobre", 0.0, None)
        a, b = czasy(srt), czasy(po)
        return "przesuniete", statistics.median(x - y for x, y in zip(a, b)), przed_openingiem(wzor, plik, wynik, tmp, jezyk, wideo) or wynik
    return "niepewne" if ocena == "unsure" or roznica <= ZGODNOSC_S else "obce", 0.0, None


# ---------- pobieranie z linku i eksport ----------

def pobierz_plik(url, folder):
    folder.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(req, timeout=60) as o:
            nazwa = o.headers.get_filename() or urllib.parse.unquote(Path(urllib.parse.urlsplit(o.url).path).name)
            nazwa = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", nazwa).strip(" .")
            if Path(nazwa).suffix.lower() not in WIDEO:
                sys.exit("Ten link nie prowadzi bezpośrednio do pliku wideo.")
            out, razem, mam = folder / nazwa, int(o.headers.get("Content-Length") or 0), 0
            if out.exists() and out.stat().st_size == razem:
                print(f"Już pobrane: {nazwa}")
                return out
            if razem > shutil.disk_usage(folder).free:
                sys.exit("Za mało miejsca na dysku.")
            czesc, ost = out.with_name(nazwa + ".part"), 0
            with open(czesc, "wb") as f:
                while b := o.read(1 << 20):
                    f.write(b)
                    mam += len(b)
                    if razem and time.time() - ost > 1:
                        ost = time.time()
                        print(f"\r  pobieram {nazwa}: {100 * mam // razem}%", end="", flush=True)
            if razem and mam != razem:
                sys.exit("\nPobieranie przerwane, uruchom jeszcze raz.")
    except OSError as e:
        sys.exit(f"\nNie udało się pobrać pliku: {e}")
    os.replace(czesc, out)
    print(f"\r  pobrane: {nazwa}          ")
    return out


RD = os.environ.get("REALDEBRID_API", "https://api.real-debrid.com/rest/1.0")


def rd(k, sciezka, dane=None):
    r = urllib.request.Request(RD + sciezka, urllib.parse.urlencode(dane).encode() if dane else None,
                               {"Authorization": "Bearer " + k["rd_token"], "User-Agent": AGENT})
    try:
        with urllib.request.urlopen(r, timeout=30) as o:
            return json.loads(o.read() or b"[]")
    except urllib.error.HTTPError as e:
        if e.code == 401:
            sys.exit("Real-Debrid odrzucił token. Popraw \"rd_token\" w napisy_config.json.")
        raise BladApi(f"Real-Debrid zwrócił {e.code}: {e.read().decode('utf-8', 'replace')[:200]}")
    except OSError as e:
        raise BladApi(f"Brak połączenia z Real-Debrid: {e}")


def z_real_debrid(zapytanie, k):
    """Szuka po nazwie wśród plików, które są już na koncie użytkownika, i pobiera je."""
    slowa = set(norm(re.sub(r"(?i)\bs\d{1,2}(\s*e\d{1,3})?\s*$", "", zapytanie)).split())
    pliki, strona = [], 1
    while True:
        lista = rd(k, f"/torrents?limit=100&page={strona}")
        for t in lista:
            if t.get("status") != "downloaded" or not slowa <= set(norm(t["filename"]).split()):
                continue
            t = rd(k, f"/torrents/info/{t['id']}")
            wybrane = [f for f in t["files"] if f.get("selected")]
            if len(wybrane) != len(t["links"]):
                print(f"  ! {t['filename']}: spakowane w archiwum, pomijam")
                continue
            for f, link in zip(wybrane, t["links"]):
                sc = Path(t["filename"]) / f["path"].lstrip("/")
                if sc.suffix.lower() in WIDEO and not re.search(r"(?i)\b(sample|trailer)\b", sc.stem):
                    pliki.append((sc, link))
        if len(lista) < 100:
            break
        strona += 1
    wynik, widziane = [], set()
    for sc, link in filtruj(zapytanie, pliki):      # najnowsze są pierwsze
        i = rozpoznaj(sc)
        klucz = (norm(i["tytul"]), i["rok"], i["sezon"], i["odcinek"])
        if klucz not in widziane:
            widziane.add(klucz)
            wynik.append((sc, link))
    print(f"Na Real-Debrid pasuje plików: {len(wynik)}")
    for sc, link in sorted(wynik):
        yield pobierz_plik(rd(k, "/unrestrict/link", {"link": link})["download"], TU / "Pobrane")


_FFMPEG = None


def ffmpeg():
    global _FFMPEG
    if not _FFMPEG:
        a, b = shutil.which("ffmpeg"), shutil.which("ffprobe")
        if not (a and b):       # wersja instalowana razem z AutoSubSync
            r = uruchom([python_silnika(), "-c", "from static_ffmpeg import run;"
                         "print('\\n'.join(run.get_or_fetch_platform_executables_else_raise()))"])
            linie = r.stdout.strip().splitlines()
            if r.returncode or len(linie) < 2:
                raise BladApi("Nie udało się pobrać ffmpeg: " + r.stderr.strip()[-200:])
            a, b = linie[-2:]
        _FFMPEG = a, b
    return _FFMPEG


def info(ffprobe, p):
    r = uruchom([ffprobe, "-v", "error", "-show_entries", "stream=codec_type:format=duration", "-of", "json", p], limit=LIMIT_S)
    o = json.loads(r.stdout or "{}")
    typy = [x.get("codec_type") for x in o.get("streams", [])]
    return typy, float(o.get("format", {}).get("duration") or 0)


KODY = {"pl": "pol", "en": "eng", "de": "ger", "fr": "fre", "es": "spa", "it": "ita",
        "cs": "cze", "uk": "ukr", "ja": "jpn"}


def sciezki(p, stop=None):
    """Ścieżki dźwięku i napisów w pliku -> (długość w s, [(numer, 'audio' | 'subtitle', format, język, tytuł, czy wymuszone)])"""
    r = uruchom([ffmpeg()[1], "-v", "error", "-show_entries", "stream=index,codec_type,codec_name:stream_tags=language,title"
                 ":stream_disposition=forced:format=duration", "-of", "json", p], limit=LIMIT_S, stop=stop)
    o, wynik = json.loads(r.stdout or "{}"), []
    if not o.get("streams"):
        raise BladApi("nie mogę odczytać tego pliku, może być uszkodzony")
    for st in o["streams"]:
        if st.get("codec_type") in ("audio", "subtitle"):
            t = {k.lower(): str(v) for k, v in (st.get("tags") or {}).items()}
            tytul = t.get("title", "")
            wynik.append((st["index"], st["codec_type"], st.get("codec_name") or "", t.get("language", "").lower(), tytul,
                          bool((st.get("disposition") or {}).get("forced")) or bool(re.search(r"(?i)forced|wymuszone", tytul))))
    return float(o.get("format", {}).get("duration") or 0), wynik


def moj_jezyk(kod, tytul, jezyk):
    """Czy ścieżka jest podpisana jako mój język. None: nie ma podpisu, więc rozstrzyga treść."""
    kod = re.split(r"[-_]", kod)[0]
    if kod not in ("", "und", "mis", "mul", "zxx"):
        return kod in (jezyk, KODY.get(jezyk))
    return True if jezyk == "pl" and re.search(r"(?i)\b(pl|pol|polish|polski|polskie)\b", tytul) else None


def szyldy(tytul):
    """Czy ścieżka ma tylko tłumaczenie napisów na ekranie i piosenek („Signs & Songs”), bez dialogów."""
    return bool(re.search(r"(?i)\bsigns?\b|\bsongs?\b", tytul)) and not re.search(r"(?i)\bfull\b|\bdialog|\bcomplete\b", tytul)


def bez_szyldow(p):
    """Anime bez polskich napisów: gdy w pliku są pełne napisy, ścieżki „Signs & Songs” w tym samym języku tylko przeszkadzają,
    bo odtwarzacz często włącza je same. Usuwa je, a pełne włączają się domyślnie. -> czy coś zmieniono"""
    if p.suffix.lower() != ".mkv":
        return False
    lista = [x for x in sciezki(p)[1] if x[1] == "subtitle"]
    kod = lambda x: next((d for d, trzy in KODY.items() if trzy == x[3]), re.split(r"[-_]", x[3])[0])
    if any(moj_jezyk(x[3], x[4], "pl") for x in lista):
        return False
    pelne = [x for x in lista if not szyldy(x[4]) and not x[5] and not re.search(r"(?i)comment|komentarz", x[4])]
    zbedne = [x for x in lista if szyldy(x[4]) and any(kod(x) == kod(y) for y in pelne)]
    if not zbedne:
        return False
    pierwsza = next((x for x in pelne if kod(x) == "en"), pelne[0])
    zostaw = [pierwsza] + [x for x in lista if x not in zbedne and x != pierwsza]
    mow("  usuwam ścieżkę „Signs & Songs”, zostają pełne napisy")
    wbuduj(p, None, p, "", [(x[0], x[2]) for x in zostaw])
    return True


def wyjmij(wzor, napisy_filmu, nr, dokad):
    """Jedna ścieżka napisów z małego pliku z dźwiękiem. napisy_filmu: [(numer w filmie, format)] po kolei. -> plik .srt albo .ass|None"""
    formaty = [(n, f) for n, f in napisy_filmu if f in W_DZWIEKU]
    ktora = [n for n, _ in formaty].index(nr)
    ass = formaty[ktora][1] in ("ass", "ssa")
    out = dokad / f"film{nr}{'.ass' if ass else '.srt'}"
    uruchom([ffmpeg()[0], "-v", "error", "-y", "-copyts", "-i", wzor, "-map", f"0:s:{ktora}", "-c:s", "ass" if ass else "srt", out], limit=LIMIT_S)
    return out if out.exists() else None


def z_filmu(p, jezyk, tmp):
    """Pełne napisy w moim języku, które już są w filmie, porównane z dźwiękiem. Nie zużywają limitu baz.
    -> (ocena, plik|None, [(numer, format)]), ocena: 'dobre' | 'przesuniete' (plik jest już poprawiony) | 'niepewne' | 'obce' | 'niepelne'
    | 'obrazkowe' | '' (nie ma ich). Przy 'dobre' na liście są ścieżki, które mają zostać w filmie, najpierw ta sprawdzona."""
    sek, wszystkie = sciezki(p)
    lista = [(nr, f, moj_jezyk(kod, tytul, jezyk), wymuszone) for nr, typ, f, kod, tytul, wymuszone in wszystkie if typ == "subtitle"]
    kandydaci = [(nr, moj) for nr, f, moj, wymuszone in lista if f in TEKSTOWE and f in W_DZWIEKU and moj is not False and not wymuszone]
    najlepszy = ("obrazkowe" if any(moj and f not in TEKSTOWE and not wymuszone for _, f, moj, wymuszone in lista) else "", None, [])
    if not kandydaci:
        return najlepszy
    wzor, zle = dzwiek(p), set()
    WOLNY_DYSK.set()
    kolejnosc = ["", "obrazkowe", "niepelne", "obce", "niepewne", "przesuniete"]
    for nr, moj in sorted(kandydaci, key=lambda x: not x[1]):       # najpierw podpisane
        plik = wyjmij(wzor, [x[:2] for x in lista], nr, tmp)
        srt = na_srt(plik.read_bytes()) if plik else ""
        j = zgadnij(tresc(srt))
        if j != jezyk and (j or not moj):
            zle.add(nr)         # inny język albo nie wiadomo jaki
            continue
        if srt.count("-->") < max(5, 3 * sek / 60):     # same szyldy albo wstawki w obcym języku
            ocena, wynik = "niepelne", None
        else:
            mow("  w filmie są już napisy, sprawdzam, czy pasują do dźwięku...")
            try:
                ocena, _, wynik = sprawdz(wzor, plik, tmp, jezyk, p)
            except Zawieszone:
                raise
            except BladApi as e:        # np. nie słychać mowy
                mow(f"      ! {e}")
                ocena, wynik = "niepewne", None
        if ocena == "dobre":
            zostaw = [(n, f) for n, f, m, _ in lista if n == nr or m and n not in zle]
            return ocena, plik, sorted(zostaw, key=lambda x: x[0] != nr)
        if ocena != "niepelne":
            zle.add(nr)
        if kolejnosc.index(ocena) > kolejnosc.index(najlepszy[0]):
            najlepszy = ocena, wynik or plik, []
    return najlepszy


Z_WZORU = 0.3            # od takiej części dosłownych kwestii mówimy, że to polskie napisy z bazy, a nie tłumaczenie automatu


def tytul_napisow(k):
    """Nazwa ścieżki w filmie, żeby było widać, skąd są napisy."""
    t = k.get("tlumaczenie")
    return "" if not t else "Polski (tłumaczenie automatyczne)" if t == "angielskiego" else f"Polski ({t}, dopasowane automatycznie)"


def angielskie_z_filmu(p, tmp):
    """Pełne angielskie napisy tekstowe z pliku. Są zgrane z obrazem, bo pochodzą z tego samego wydania. -> zawartość pliku albo b\"\""""
    sek, wszystkie = sciezki(p)
    lista = [x for x in wszystkie if x[1] == "subtitle"]
    pasuja = [x for x in lista if x[2] in TEKSTOWE and x[2] in W_DZWIEKU and not x[5] and moj_jezyk(x[3], "", "en") is not False
              and not szyldy(x[4]) and not re.search(r"(?i)comment|komentarz", x[4])]
    if not pasuja:
        return ""
    wzor = dzwiek(p)
    WOLNY_DYSK.set()
    # wersja dla niesłyszących i napisy do angielskiego dubbingu różnią się od oryginału, więc są na końcu
    for x in sorted(pasuja, key=lambda x: bool(re.search(r"(?i)\b(sdh|cc|dub\w*|closed)\b", x[4]))):
        plik = wyjmij(wzor, [(y[0], y[2]) for y in lista], x[0], tmp)
        dane = plik.read_bytes() if plik else b""
        teksty = tlumacz.kwestie(dane)[2]
        if len(teksty) >= max(5, 3 * sek / 60) and zgadnij("\n".join(teksty)) == "en":
            return dane
    return b""


def angielskie_z_obrazkow(p, k):
    """Angielskie napisy z Blu-ray są w pliku jako obrazki. Są zgrane z obrazem, a tekst odczytuje z nich Gemini. -> SRT albo b\"\""""
    sek, wszystkie = sciezki(p)
    lista = [x for x in wszystkie if x[1] == "subtitle"]
    pasuja = [x for x in lista if x[2] == "hdmv_pgs_subtitle" and not x[5] and moj_jezyk(x[3], "", "en")
              and not szyldy(x[4]) and not re.search(r"(?i)comment|komentarz", x[4])]
    if not pasuja:
        return b""
    wzor = dzwiek(p)
    WOLNY_DYSK.set()

    def przerwij():
        if przerwano():
            raise Przerwane
    for x in sorted(pasuja, key=lambda x: bool(re.search(r"(?i)\b(sdh|cc|dub\w*|closed)\b", x[4]))):
        ktora = [y[0] for y in lista if y[2] in W_DZWIEKU].index(x[0])
        with tempfile.TemporaryDirectory() as t:
            sup = Path(t) / "film.sup"
            uruchom([ffmpeg()[0], "-v", "error", "-y", "-copyts", "-i", wzor, "-map", f"0:s:{ktora}", "-c", "copy", sup], limit=LIMIT_S)
            klatki = obrazki.z_pgs(sup.read_bytes(), przerwij) if sup.exists() else []
        if len(klatki) < max(5, 3 * sek / 60):
            continue
        mow("  odczytuję angielskie napisy z obrazków...")
        krok = [0]

        def ruch(ile, z_ilu):
            if (nowy := min(99, 100 * ile // z_ilu) // 5) > krok[0]:
                krok[0] = nowy
                sprawdzone()
                mow(f"  odczytuję angielskie napisy z obrazków, gotowe {5 * nowy}%")
        with mierz("tlumaczenie"):
            srt = tlumacz.przepisz(klatki, k["gemini"], przerwij, ruch)
        if zgadnij(tresc(srt)) == "en":
            return srt.encode()
    return b""


def angielskie_z_baz(p, i, bazy, tmp):
    """Gdy film nie ma angielskich napisów: z baz, ale tylko pewnie dopasowane do dźwięku. -> zawartość pliku albo b\"\""""
    for nr, baza in enumerate(b for b in bazy if (b.jezyki is None or "en" in b.jezyki) and b.dotyczy(i)):
        try:
            mow(f"  szukam angielskich napisów w {baza.nazwa}...")
            for n, (_, fid, *_r) in enumerate(baza.szukaj(p, i, "en")[:MAKS_PROB]):
                srt = tmp / f"en{nr}_{n}.srt"
                try:
                    baza.pobierz(fid, srt)
                except BladApi as e:
                    mow(f"  ! {e}")
                    continue
                if czasy(srt) and zgadnij(tresc(srt.read_text(encoding="utf-8"))) in ("en", ""):
                    wynik, ocena, _ = dopasuj(p, srt, tmp, "en")
                    if ocena == "solid":
                        return wynik.read_bytes()
        except Zawieszone:
            raise
        except (BladApi, Limit) as e:
            mow(f"  ! {baza.nazwa}: {e or 'dzienny limit wyczerpany'}")
    return b""


def z_angielskiego(p, i, k, bazy, tmp, odrzucone):
    """Ostatnia deska ratunku dla anime. odrzucone: polskie napisy pod inną wersję odcinka [(baza, plik)], ich tekst jest wzorem.
    -> polski SRT albo "", gdy nie ma z czego tłumaczyć. k["tlumaczenie"]: skąd są te napisy"""
    angielskie = angielskie_z_filmu(p, tmp) or angielskie_z_obrazkow(p, k) or angielskie_z_baz(p, i, bazy, tmp)
    if not angielskie:
        return ""
    wzor, skad = b"", ""
    for baza, plik in sorted(odrzucone, key=lambda x: x[0] != AnimeSub.nazwa):      # przy remisie zostaje kolejność bazy
        if zgadnij(tresc(na_srt(plik.read_bytes()))) == "pl":
            wzor, skad = plik.read_bytes(), baza
            break
    praca = f"ustawiam polskie napisy z {skad} według angielskich" if wzor else "tłumaczę napisy z angielskiego"
    mow(f"  {praca}...")
    krok = [0]

    def ruch(ile, z_ilu):
        if (nowy := min(99, 100 * ile // z_ilu) // 5) > krok[0]:
            krok[0] = nowy
            sprawdzone()
            mow(f"  {praca}, gotowe {5 * nowy}%")

    def przerwij():
        if przerwano():
            raise Przerwane
    with mierz("tlumaczenie"):
        wynik, czesc = tlumacz.przetlumacz(angielskie, k["gemini"], i["tytul"] + (f", season {i['sezon']}, episode {i['odcinek']}" if i["typ"] == "episode" else ""), przerwij, ruch, wzor)
    if zgadnij(tresc(wynik)) not in ("pl", ""):
        raise tlumacz.Blad("Gemini nie przetłumaczyło napisów na polski", True)
    if wzor:
        mow(f"  dosłownie z polskich napisów: {czesc:.0%} kwestii")
    k["tlumaczenie"] = skad if czesc >= Z_WZORU else "angielskiego"
    return wynik


def przetlumaczone(p, i, k, bazy, tmp, w_filmie, odrzucone):
    """z_angielskiego(), a gdy się nie uda, dopisuje do k["powod"] dlaczego i do k["ponow"], kiedy znowu warto."""
    try:
        wynik = z_angielskiego(p, i, k, bazy, tmp, odrzucone)
        if not wynik:
            k["powod"] += " Nie ma też angielskich napisów, które można przetłumaczyć."
        return wynik
    except tlumacz.Limit as e:
        k["powod"] += " Tłumaczenie z angielskiego: dzienny limit Gemini jest wyczerpany."
        k["ponow"] = {"limit": ["Gemini"], "kiedy": e.kiedy, "w_filmie": w_filmie}
    except (tlumacz.Blad, BladApi) as e:
        k["powod"] += f" Tłumaczenie z angielskiego: {e}."
        if getattr(e, "przejsciowy", False) or przejsciowy(e):
            k["ponow"] = {"limit": [], "kiedy": 0, "w_filmie": w_filmie}
    return ""


def bez_przerobki(p, zostaw, jezyk):
    """Czy film jest już taki, jaki ma być: tylko te ścieżki napisów, a pierwsza jest podpisana i włącza się sama."""
    r = uruchom([ffmpeg()[1], "-v", "error", "-select_streams", "s", "-show_entries", "stream=index:stream_tags=language:stream_disposition=default", "-of", "json", p], limit=LIMIT_S)
    st = json.loads(r.stdout or "{}").get("streams") or []
    glowna = next((x for x in st if x["index"] == zostaw[0][0]), {})
    kod = next((str(v).lower() for k, v in (glowna.get("tags") or {}).items() if k.lower() == "language"), "")
    return {x["index"] for x in st} == {nr for nr, _ in zostaw} and bool(moj_jezyk(kod, "", jezyk)) and bool((glowna.get("disposition") or {}).get("default"))


def ffmpeg_z_postepem(cmd, plik, dlugosc, rozmiar, zglos, stop=None):
    """Uruchamia ffmpeg i co sekundę zgłasza postęp liczony z czasu filmu (rozmiar wyniku bywa inny niż źródła)."""
    koniec = threading.Event()
    with tempfile.TemporaryDirectory() as t:
        dziennik = Path(t) / "postep.txt"

        def ruch():
            try:
                return re.findall(r"(?:out_time_us|total_size)=(\d+)", dziennik.read_text(errors="replace"))[-2:]
            except OSError:
                return []

        def licz():
            while not koniec.wait(1):
                try:
                    czas = re.findall(r"out_time_us=(\d+)", dziennik.read_text(errors="replace"))
                    if czas and dlugosc:
                        zglos(int(rozmiar * min(1, int(czas[-1]) / 1e6 / dlugosc)), rozmiar)
                    else:
                        zglos(min(plik.stat().st_size, rozmiar), rozmiar)
                except OSError:
                    pass
        zglos(0, rozmiar)
        w = threading.Thread(target=licz, daemon=True)
        w.start()
        try:
            return uruchom([cmd[0], "-progress", dziennik, *cmd[1:]], ruch, stop=stop)
        finally:
            koniec.set()
            w.join()


def wbuduj(p, srt, out, jezyk, zostaw=(), podpisz=False, tytul=""):
    """Kopiuje obraz i dźwięk 1:1, usuwa napisy i wstawia jedne nowe (.srt albo .ass w UTF-8). out może być równe p.
    zostaw: ścieżki napisów z filmu, które mają zostać, jako pary (numer, format); srt=None: bez nowych napisów.
    podpisz: pierwsza z tych ścieżek jest w moim języku, choć film może tego nie mówić. tytul: nazwa nowych napisów."""
    out.parent.mkdir(parents=True, exist_ok=True)
    if p.stat().st_size * 1.02 > shutil.disk_usage(out.parent).free:
        raise BladApi("Za mało miejsca na dysku na plik z napisami.")
    ff, fp = ffmpeg()
    tmp, czyste = out.with_name(out.stem + ".tworzenie"), None
    mow("  tworzę plik z wbudowanymi napisami...")
    we = info(fp, p)
    try:
        ass, zostaw = bool(srt) and Path(srt).suffix.lower() in (".ass", ".ssa"), list(zostaw)
        formaty = (["ass" if ass else "subrip"] if srt else []) + [f for _, f in zostaw]
        cmd = [ff, "-v", "error", "-y", "-fflags", "+genpts", "-i", p]
        if srt and (nowe := znaki.plik(Path(srt).read_bytes(), Path(srt).suffix)[0]):
            fd, czyste = tempfile.mkstemp(Path(srt).suffix)
            with open(fd, "wb") as f:
                f.write(nowe)
            srt = czyste
        if srt:
            cmd += ([] if ass else ["-sub_charenc", "UTF-8"]) + ["-i", srt]
        cmd += ["-map", "0:v", "-map", "0:a?"] + ["-map", "1:0"] * bool(srt)
        for nr, _ in zostaw:
            cmd += ["-map", f"0:{nr}"]
        if any(f in ("ass", "ssa") for _, f in zostaw):
            cmd += ["-map", "0:t?"]         # czcionki do ozdobnych napisów
        cmd += ["-c", "copy"]
        for n, f in enumerate(formaty):
            if f in ("mov_text", "text") or f == "subrip" and srt and not n:
                cmd += [f"-c:s:{n}", "srt"]
        if srt or podpisz:
            cmd += ["-metadata:s:s:0", f"language={KODY.get(jezyk, 'und')}"]
        if srt and tytul:
            cmd += ["-metadata:s:s:0", f"title={tytul}"]
        cmd += ["-map_metadata", "0", "-map_chapters", "0", "-max_interleave_delta", "0"]
        cmd += ["-disposition:s:0", "default"] * bool(formaty) + ["-f", "matroska", tmp]
        with mierz("wbudowanie") as m:
            r = od_nowa(lambda: ffmpeg_z_postepem(cmd, tmp, we[1], p.stat().st_size, postep))
            m["mb"] = p.stat().st_size / 1e6
        mow("  sprawdzam gotowy plik...")
        wy = info(fp, tmp) if tmp.exists() else ([], 0)
        if not (r.returncode == 0 and wy[0].count("subtitle") == len(formaty)
                and all(wy[0].count(t) == we[0].count(t) for t in ("video", "audio"))
                and wy[1] >= we[1] - max(30, 0.01 * we[1])):    # obce napisy bywają dłuższe niż film
            raise BladApi(f"Nie udało się utworzyć pliku z napisami: {r.stderr.strip()[-300:]}")
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
        if czyste:
            Path(czyste).unlink(missing_ok=True)


def eksportuj(p, srt, k):
    out = Path(k.get("gotowe") or TU / "Gotowe") / (p.stem + ".mkv")
    if out.exists() and out.samefile(p):
        mow("  ! Folder na gotowe pliki musi być inny niż folder filmu")
        return False
    try:
        wbuduj(p, srt, out, k["jezyk"])
    except (BladApi, OSError) as e:
        mow(f"  ! {e}")
        return False
    mow(f"  GOTOWE: {out}")
    return True


# ---------- kopia na telewizor (Samsung od 2018 r.: bez DTS) ----------

ZLY_DZWIEK = {"dts", "truehd", "mlp", "flac", "wmapro", "wmalossless", "alac", "ape", "tta", "wavpack"}


def na_telewizor(p, folder, podfolder, postep):
    """Kopiuje film z napisami na dysk USB; dźwięk, którego telewizor nie odtworzy, zamienia na Dolby Digital Plus.
    postep(ile, z_ilu). -> uwagi dla użytkownika"""
    if not Path(folder).is_dir():
        raise BladApi("nie widzę dysku do telewizora, podłącz go i spróbuj ponownie")
    r = uruchom([ffmpeg()[1], "-v", "error", "-show_streams", "-of", "json", p])
    st = json.loads(r.stdout or "{}").get("streams") or []
    audio = [x.get("codec_name") for x in st if x.get("codec_type") == "audio"]
    zle, uwagi = [n for n, c in enumerate(audio) if c in ZLY_DZWIEK], []
    if any(d.get("dv_profile") == 5 for x in st for d in x.get("side_data_list") or []):
        uwagi.append("to Dolby Vision bez HDR10, na tym telewizorze kolory będą złe, wybierz inną wersję")
    cel_dir, rozmiar = Path(folder) / podfolder, p.stat().st_size
    if rozmiar * 1.02 > shutil.disk_usage(folder).free:
        raise BladApi("za mało miejsca na dysku do telewizora")
    cel_dir.mkdir(parents=True, exist_ok=True)
    out = cel_dir / (p.stem + (".mkv" if zle else p.suffix))
    if out.exists() and out.samefile(p):
        raise BladApi("ten plik już jest na dysku do telewizora")
    tmp = out.with_name(out.stem + ".kopiowanie")
    try:
        if zle:
            mow("zamieniam dźwięk na Dolby Digital Plus i kopiuję na dysk do telewizora...")
            cmd = [ffmpeg()[0], "-v", "error", "-y", "-i", p, "-map", "0:v", "-map", "0:a", "-map", "0:s?", "-c", "copy"]
            if any(x.get("codec_name") == "mov_text" for x in st):
                cmd += ["-c:s", "srt"]
            for n in zle:
                kanaly = int([x for x in st if x.get("codec_type") == "audio"][n].get("channels") or 2)
                cmd += [f"-c:a:{n}", "eac3", f"-b:a:{n}", "640k" if kanaly > 2 else "256k"] + ([f"-ac:a:{n}", "6"] if kanaly > 6 else [])
            r = ffmpeg_z_postepem(cmd + ["-max_interleave_delta", "0", "-f", "matroska", tmp],
                                  tmp, info(ffmpeg()[1], p)[1], rozmiar, postep)
            typy = info(ffmpeg()[1], tmp)[0] if tmp.exists() else []
            if r.returncode or typy.count("audio") != len(audio):
                if tmp.exists() and tmp.stat().st_size >= 4_290_000_000 and rozmiar > 4_290_000_000:
                    raise OSError(27, "")
                raise BladApi("zamiana dźwięku się nie udała: " + r.stderr.strip()[-200:])
            uwagi.append("dźwięk zamieniony na Dolby Digital Plus")
        else:
            mow("kopiuję na dysk do telewizora...")
            ile = 0
            with open(p, "rb") as a, open(tmp, "wb") as b:
                while kawalek := a.read(8 << 20):
                    if przerwano():
                        raise Przerwane
                    b.write(kawalek)
                    ile += len(kawalek)
                    postep(ile, rozmiar)
                b.flush()
                os.fsync(b.fileno())
        os.replace(tmp, out)
        for q in p.parent.iterdir():        # napisy w osobnym pliku muszą mieć tę samą nazwę
            if q.suffix.lower() in (".srt", ".ass") and q.name.startswith(p.stem + "."):
                shutil.copyfile(q, cel_dir / q.name)
    except OSError as e:
        if e.errno in (27, 22) and rozmiar > 4_290_000_000:
            raise BladApi("dysk ma format FAT32, który nie przyjmuje plików ponad 4 GB. Sformatuj go jako exFAT (to usuwa jego zawartość)")
        raise BladApi(f"nie udało się skopiować na dysk do telewizora: {e.strerror or e}")
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
    return uwagi


# ---------- całość ----------

def zrob(p, k, api, nadpisz=False, wlasne=None, eksport=True):
    """Napisy + eksport. Niepewnych napisów nie wbudowuje."""
    srt = cel(p, k["jezyk"])
    if not nadpisz and not wlasne and srt.exists():
        print(f"\n> {p.name}\n  używam istniejących napisów {srt.name}")
        w = "ok"
    else:
        w = obsluz(p, k, api, nadpisz or bool(wlasne), wlasne)
    if w == "niepewne" and eksport:
        print("    Nie wbudowuję. Jeśli napisy są dobre, uruchom to samo jeszcze raz.")
    if w == "ok" and eksport and not eksportuj(p, srt, k):
        return "blad"
    return w


def obsluz(p, k, bazy, nadpisz=False, wlasne=None, opis_pliku=None, wbudowane=True):
    """bazy: lista źródeł, sprawdzane po kolei. -> 'ok' | 'niepewne' | 'brak' | 'pominiete'
    wbudowane=False: napisy z filmu są złe, więc ich nie używa.
    Przy 'niepewne' k["ocena"] mówi, jak bardzo: 'unsure' (mogą pasować) albo 'nothing' (raczej nie pasują).
    Przy 'brak' i 'niepewne' k["powod"] wyjaśnia, co było w każdej bazie. Limit i BladApi niosą to samo w treści.
    k["ponow"] mówi wtedy, czy warto spróbować jeszcze raz (patrz do_ponowienia); wyjątki mają to samo w polu ponow.
    k["pominiete"]: nazwy źródeł bez klucza, tylko do tego wyjaśnienia.
    k["z_filmu"] przy 'ok': napisy były już w filmie, 'dobre' albo 'przesuniete' (obok filmu leżą poprawione).
    k["zostaw"] przy 'dobre': ścieżki napisów dla wbuduj().
    k["gemini"]: klucz do tłumaczenia anime z angielskiego, gdy polskich nie ma. Przy przejściowym kłopocie z bazą czekamy na nią,
    chyba że trwa to długo (k["dlugo"]). k["tlumaczenie"] przy 'ok': "angielskiego" albo nazwa bazy, której polski tekst ustawiono według angielskich."""
    WOLNY_DYSK.clear()
    try:
        wynik = _obsluz(p, k, bazy, nadpisz, wlasne, opis_pliku, wbudowane)
        if wynik in ("ok", "niepewne"):
            out = cel(p, k["jezyk"])
            if czyste := znaki.plik(out.read_bytes(), out.suffix)[0]:
                out.write_bytes(czyste)
        return wynik
    finally:
        WOLNY_DYSK.set()
        posprzataj(p)


def _obsluz(p, k, bazy, nadpisz, wlasne, opis_pliku, wbudowane):
    jezyk = k["jezyk"]
    mow(f"\n> {p.name}")
    if not nadpisz and ma_napisy(p, jezyk):
        mow("  obok filmu leżą już napisy w tym języku (użyj --nadpisz, żeby zrobić od nowa)")
        return "pominiete"
    out = cel(p, jezyk)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        najlepszy, raport, licznik, moje, odrzucone = None, [], 0, "", []
        if not wlasne:
            if wbudowane:
                moje, plik, zostaw = z_filmu(p, jezyk, t)
                if moje in ("dobre", "przesuniete"):
                    out.write_text(formaty.czytelne(plik.read_bytes()) if plik.suffix.lower() == ".ass" else na_srt(plik.read_bytes()), encoding="utf-8")
                    k.update(z_filmu=moje, zostaw=zostaw)
                    mow("  OK: napisy, które były już w filmie, " + ("pasują" if moje == "dobre" else "są przesunięte na właściwe miejsce"))
                    return "ok"
                if moje == "niepewne":      # wygrywają z niepewnymi z baz, bo są z tego samego wydania
                    (t / "z_filmu.srt").write_text(formaty.czytelne(plik.read_bytes()) if plik.suffix.lower() == ".ass" else na_srt(plik.read_bytes()), encoding="utf-8")
                    najlepszy = t / "z_filmu.srt", (True, float("inf"))
            with mierz("bazy"):
                i = uzupelnij(opis_pliku or rozpoznaj(p))
            mow("  rozpoznane jako: " + i["tytul"] + (f" S{i['sezon']:02}E{i['odcinek']:02}" if i["typ"] == "episode"
                                                      else f" ({i['rok']})" if i["rok"] else ""))
        for baza in [None] if wlasne else [b for b in bazy if b.dotyczy(i)]:
            r = {"baza": baza.nazwa if baza else "", "stan": "brak", "ile": 0, "proby": 0, "opis": ""}
            raport.append(r)
            try:
                if wlasne:
                    kandydaci = [(0, None, False, Path(wlasne).name)]
                else:
                    mow(f"  szukam w {baza.nazwa}...")
                    with mierz("bazy", baza.nazwa) as m:
                        kandydaci = baza.szukaj(p, i, jezyk)
                        m["znalezione"] = len(kandydaci)
                    mow(f"  {baza.nazwa}: znalezionych napisów: {len(kandydaci)}")
                r.update(ile=len(kandydaci), stan="zle" if kandydaci else "brak")
                kolejka, dopasowania = [(*x[1:], None) for x in kandydaci[:MAKS_PROB]], 0
                while kolejka and dopasowania < MAKS_WERSJI:
                    fid, hash_ok, wydanie, wersja = kolejka.pop(0)
                    licznik += 1
                    srt, plyty = t / f"{licznik}.srt", ()
                    if wersja:          # inny plik z tej samej paczki
                        nazwa, tresc, _ = wersja
                        srt.write_text(tresc, encoding="utf-8")
                        mow(f"  [{licznik}] inna wersja z tej samej paczki: {nazwa}")
                    elif wlasne:
                        srt.write_text(na_srt(Path(wlasne).read_bytes(), obraz(p)[0]), encoding="utf-8")
                    else:
                        try:
                            with mierz("bazy", baza.nazwa) as m:
                                zostalo = baza.pobierz(fid, srt)
                                m["pobrane"] = 1
                            wersje = getattr(baza, "wersje", None) or [None]
                            kolejka[:0] = [(fid, hash_ok, wydanie, x) for x in wersje[1:4]]
                            plyty = wersje[0][2] if wersje[0] else ()
                        except BladApi as e:        # jeden zły plik nie skreśla całej bazy
                            r["opis"] = krotki_blad(baza.nazwa, e)
                            mow(f"  ! {e}")
                            continue
                        mow(f"  [{licznik}] {wydanie}" + (f" (pobrań na dziś zostało: {zostalo})" if zostalo is not None else ""))
                    if not czasy(srt):
                        mow("      to nie są poprawne napisy, pomijam")
                        continue
                    wynik, ocena, pewnosc = dopasuj(p, srt, t, jezyk, plyty) if plyty else dopasuj(p, srt, t, jezyk)
                    dopasowania += 1
                    r["proby"] += not wersja
                    if r["stan"] != "niepewne":
                        r["stan"] = "niepewne" if ocena == "unsure" else "niepasuja"
                    if hash_ok and ocena != "nothing" and (ocena == "unsure" or rozjazd(srt, wynik) <= BEZ_ZMIAN_S and not re.search(r"\.(?:wstep|podzial)", wynik.name)):
                        shutil.copyfile(srt, out)
                        wybrana(baza and baza.nazwa)
                        mow(f"  OK: napisy zrobione dokładnie pod ten plik -> {out.name}")
                        return "ok"
                    if ocena == "solid":
                        shutil.copyfile(wynik, out)
                        wybrana(baza and baza.nazwa)
                        mow(f"  OK: zsynchronizowane, pewność {pewnosc:.0f} -> {out.name}")
                        return "ok"
                    odrzucone.append((baza.nazwa if baza else "", srt))
                    mow("      te napisy nie pasują na pewno, " + ("wynik niepewny" if ocena == "unsure" else "raczej są do innego filmu"))
                    if hash_ok:
                        wynik = srt
                    klucz = (ocena == "unsure", pewnosc)
                    if wynik and (najlepszy is None or klucz > najlepszy[1]):
                        najlepszy = (wynik, klucz)
            except Limit as e:
                r.update(stan="limit", kiedy=e.kiedy)
                mow(f"  ! {baza.nazwa}: dzienny limit wyczerpany")
            except Zawieszone:
                raise       # kłopot jest z plikiem albo dyskiem, więc następna baza by nie pomogła
            except BladApi as e:
                r.update(stan="blad", opis=krotki_blad(baza.nazwa if baza else "", e))
                mow(f"  ! {e}")
        if not wlasne:
            k.update(powod=powod(raport, i, jezyk, k.get("pominiete") or ()), ponow=do_ponowienia(raport))
            if moje:
                k["powod"] = f"{W_FILMIE[moje]}. {k['powod']}"
                if k["ponow"]:
                    k["ponow"]["w_filmie"] = True
            if jezyk == "pl" and moje not in ("niepewne", "obrazkowe") and (not k["ponow"] or k.get("dlugo")) and czy_anime(i):
                k["powod"] = k["powod"].replace(" Szukanie od razu jeszcze raz nic nie da.", "")
                if not k.get("gemini"):
                    k["powod"] += " Aplikacja może przetłumaczyć angielskie: włącz tłumaczenie anime w Ustawieniach, w sekcji „Napisy”."
                else:
                    if polskie := przetlumaczone(p, i, k, bazy, t, bool(moje), odrzucone):
                        out.write_text(polskie, encoding="utf-8")
                        k["ponow"] = None
                        mow(f"  OK: napisy z {k['tlumaczenie']}, w czasach angielskich -> {out.name}")
                        return "ok"
        if najlepszy:
            shutil.copyfile(najlepszy[0], out)
            k["ocena"] = "unsure" if najlepszy[1][0] else "nothing"
            mow(f"  ? Zapisane, ale sprawdź: {out.name} " + ("może nie trafiać w dialogi" if najlepszy[1][0] else "raczej nie pasuje do tego filmu"))
            return "niepewne"
    if not wlasne and jezyk == "pl" and not moje and czy_anime(i):
        try:
            bez_szyldow(p)
        except (BladApi, OSError) as e:         # np. plik jest właśnie oglądany; następna próba zrobi to samo
            mow(f"  ! {e}")
    stany = {r["stan"] for r in raport}
    if "limit" in stany or stany == {"blad"} and not wlasne:
        e = (Limit if "limit" in stany else Niedostepne)(k["powod"])
        e.ponow = k["ponow"]
        raise e
    mow("  Nie znalazłem pasujących napisów" + ("" if wlasne else ": " + k["powod"]))
    return "brak"


def stan_wczytaj():
    try:
        return json.loads(STAN.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def przebieg(k, api, eksport=True):
    """Jedno przejście po całej bibliotece."""
    stan = stan_wczytaj()
    for p in list(pliki_wideo(k["biblioteka"])):
        try:
            if ma_napisy(p, k["jezyk"]) or time.time() - p.stat().st_mtime < 120:
                continue        # gotowe albo plik jeszcze się kopiuje
            if time.time() - stan.get(str(p), 0) < PONOW_PO_S:
                continue
            if zrob(p, k, api, eksport=eksport) == "brak":
                stan[str(p)] = time.time()
                STAN.write_text(json.dumps(stan, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            print(f"  ! {p.name}: {e}")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("tytul", nargs="*")
    a.add_argument("--wszystko", action="store_true")
    a.add_argument("--obserwuj", action="store_true")
    a.add_argument("--nadpisz", action="store_true")
    a.add_argument("--bez-eksportu", action="store_true")
    a.add_argument("--napisy", metavar="PLIK.srt")
    o = a.parse_args()
    k = wczytaj_konfig()
    api = zrodla(k, k.get("zrodla") or DOMYSLNE, k["jezyk"])
    try:
        przygotuj_silnik()
        if o.obserwuj:
            print("Obserwuję bibliotekę. Ctrl+C kończy.")
            while True:
                try:
                    przebieg(k, api, not o.bez_eksportu)
                    time.sleep(60)
                except Limit:
                    print("  Dzienny limit pobrań wyczerpany, wracam za godzinę")
                    time.sleep(3600)
                except BladApi as e:
                    print(f"  ! {e}; próbuję znowu za 10 minut")
                    api = zrodla(k, k.get("zrodla") or DOMYSLNE, k["jezyk"])
                    time.sleep(600)
        if o.wszystko:
            przebieg(k, api, not o.bez_eksportu)
            return
        pyt = " ".join(o.tytul) or input("Tytuł, plik albo bezpośredni link: ").strip()
        if not pyt:
            return
        if re.match(r"https?://", pyt):
            znalezione = [pobierz_plik(pyt, TU / "Pobrane")]
        else:
            znalezione = znajdz(pyt, k["biblioteka"] + ([str(TU / "Pobrane")] if (TU / "Pobrane").exists() else []))
            if not znalezione and k.get("rd_token"):
                print("Nie ma na dysku, szukam na Real-Debrid...")
                znalezione = list(z_real_debrid(pyt, k))
        if not znalezione:
            sys.exit(f"Nie ma pliku pasującego do \"{pyt}\" ani na dysku, ani na koncie Real-Debrid. "
                     "Wpisz tytuł tak, jak nazywa się plik.")
        if o.napisy and len(znalezione) > 1:
            sys.exit("Do --napisy wskaż jeden plik, pasuje kilka:\n  " + "\n  ".join(p.name for p in znalezione))
        if len(znalezione) > 1:
            print(f"Pasuje {len(znalezione)} plików.")
        wyniki = [zrob(p, k, api, o.nadpisz, o.napisy, not o.bez_eksportu) for p in znalezione]
        if len(wyniki) > 1:
            print(f"\nGotowe: {wyniki.count('ok')}, do sprawdzenia: {wyniki.count('niepewne')}, "
                  f"bez napisów: {wyniki.count('brak')}, pominięte: {wyniki.count('pominiete')}, błędy: {wyniki.count('blad')}")
    except Limit:
        sys.exit("Dzienny limit pobrań napisów wyczerpany. Spróbuj jutro.")
    except BladApi as e:
        sys.exit(str(e))
    except KeyboardInterrupt:
        print("\nKoniec.")


if __name__ == "__main__":
    main()
