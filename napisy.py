#!/usr/bin/env python3
"""Automat do napisów: znajduje film/odcinek w bibliotece, pobiera napisy
z OpenSubtitles.com i synchronizuje je z dźwiękiem przez AutoSubSync.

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
import getpass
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
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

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
MAKS_PROB = 3            # ile różnych napisów wypróbować na jeden plik
ZGODNOSC_S = 0.5         # o tyle sekund mogą się różnić oba silniki
PONOW_PO_S = 24 * 3600   # po porażce tryb automatyczny czeka dobę


class Limit(Exception):
    """Wyczerpany dzienny limit pobrań."""


class BladApi(Exception):
    pass


class Przerwane(Exception):
    """Użytkownik anulował."""


# Program, który używa tego pliku jako modułu, może podstawić własne funkcje.
mow = print                     # komunikaty o postępie
przerwano = lambda: False       # czy przerwać pracę


def uruchom(cmd):
    """Uruchamia program; po anulowaniu zamyka go razem z podprocesami."""
    p = subprocess.Popen([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                         start_new_session=os.name != "nt")
    while True:
        try:
            out, err = p.communicate(timeout=0.5)
            return subprocess.CompletedProcess(cmd, p.returncode, out, err)
        except subprocess.TimeoutExpired:
            if not przerwano():
                continue
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        raise Przerwane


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


def przygotuj_silnik():
    gotowy = SILNIK / "gotowe.txt"
    if gotowy.exists() and assy().exists():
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
    k["api_key"] = input("Klucz API OpenSubtitles: ").strip()
    k["login"] = input("Login OpenSubtitles (Enter = bez logowania): ").strip()
    k["haslo"] = getpass.getpass("Hasło (nie widać go podczas pisania): ") if k["login"] else ""
    KONFIG.write_text(json.dumps(k, ensure_ascii=False, indent=2), encoding="utf-8")
    if os.name != "nt":
        KONFIG.chmod(0o600)
    print(f"Zapisano w {KONFIG}\n")
    return k


# ---------- rozpoznawanie plików ----------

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
        t, s = m[1], int(sd[1]) if sd else 1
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
                tresc = e.read().decode("utf-8", "replace")[:300]
                if e.code == 406:
                    raise Limit(tresc)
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


# ---------- synchronizacja ----------

def synchronizuj(wideo, wej, wyj, silnik, wbudowane=False):
    """-> None (nie udało się) | True (pewne) | False (silnik sam nie jest pewny)"""
    r = uruchom([assy(), "sync", wideo, wej, "-o", wyj, "-t", silnik, "--encoding", "utf_8", "--json",
                 "--embedded-subtitles" if wbudowane else "--no-embedded-subtitles"])
    for l in reversed(r.stdout.splitlines()):
        if l.startswith("{"):
            o = json.loads(l)
            if o.get("ok") and wyj.exists() and czasy(wyj):
                return not o.get("needs_review")
            break
    return None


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


def dopasuj(wideo, srt, tmp):
    """Synchronizuje dwoma niezależnymi silnikami. -> (plik|None, rozjazd)"""
    a, b, c = (tmp / f"{srt.stem}.{x}.srt" for x in ("ff", "la", "em"))
    # sam dźwięk: inaczej silnik mógłby wzorować się na obcych, przesuniętych napisach z pliku
    wzor = tmp / "dzwiek.wav"
    if not wzor.exists():
        uruchom([ffmpeg()[0], "-v", "error", "-y", "-i", wideo, "-map", "0:a:0", "-ac", "1",
                 "-ar", "16000", "-af", "aresample=async=1:first_pts=0", wzor])
        if not wzor.exists():
            raise BladApi("Nie udało się odczytać dźwięku z pliku wideo.")
    ff, la = synchronizuj(wzor, srt, a, "ffsubsync"), synchronizuj(wzor, srt, b, "lapse")
    if ff is None:
        return (b if la is not None else None), 999.0
    if la and rozjazd(a, b) <= ZGODNOSC_S:
        return a, rozjazd(a, b)
    # druga szansa: wzorzec z innych napisów wbudowanych w plik
    if "subtitle" in info(ffmpeg()[1], wideo)[0] and synchronizuj(wideo, srt, c, "lapse", wbudowane=True):
        return a, rozjazd(a, c)
    return a, 999.0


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
    r = uruchom([ffprobe, "-v", "error", "-show_entries", "stream=codec_type:format=duration", "-of", "json", p])
    o = json.loads(r.stdout or "{}")
    typy = [x.get("codec_type") for x in o.get("streams", [])]
    return typy, float(o.get("format", {}).get("duration") or 0)


KODY = {"pl": "pol", "en": "eng", "de": "ger", "fr": "fre", "es": "spa", "it": "ita",
        "cs": "cze", "uk": "ukr", "ja": "jpn"}


def z_pliku(p, jezyk, dokad):
    """Pełne napisy w tym języku, które już są w pliku wideo: mają właściwe czasy i nie zużywają limitu."""
    r = uruchom([ffmpeg()[1], "-v", "error", "-select_streams", "s", "-show_entries",
                 "stream=index,codec_name:stream_tags=language,title:stream_disposition=forced:format=duration",
                 "-of", "json", p])
    o = json.loads(r.stdout or "{}")
    minuty = float(o.get("format", {}).get("duration") or 0) / 60
    for st in o.get("streams", []):
        t = {k.lower(): v for k, v in (st.get("tags") or {}).items()}
        if (t.get("language", "").lower() not in (jezyk, KODY.get(jezyk)) or st["disposition"]["forced"]
                or re.search(r"(?i)forced|wymuszone", t.get("title", ""))
                or st["codec_name"] not in ("subrip", "ass", "ssa", "mov_text", "webvtt", "text")):
            continue
        uruchom([ffmpeg()[0], "-v", "error", "-y", "-i", p, "-map", f"0:{st['index']}", "-c:s", "srt", dokad])
        if dokad.exists() and len(czasy(dokad)) >= max(5, 3 * minuty):
            return True
    return False


def wbuduj(p, srt, out, jezyk):
    """Kopiuje obraz i dźwięk 1:1, usuwa wszystkie napisy i wstawia jedne nowe. out może być równe p."""
    out.parent.mkdir(parents=True, exist_ok=True)
    if p.stat().st_size * 1.02 > shutil.disk_usage(out.parent).free:
        raise BladApi("Za mało miejsca na dysku na plik z napisami.")
    ff, fp = ffmpeg()
    tmp = out.with_name(out.stem + ".tworzenie")
    mow("  tworzę plik z wbudowanymi napisami...")
    try:
        r = uruchom([ff, "-v", "error", "-y", "-fflags", "+genpts", "-i", p, "-sub_charenc", "UTF-8", "-i", srt,
                     "-map", "0:v", "-map", "0:a?", "-map", "1:0", "-c", "copy", "-c:s", "srt",
                     "-map_metadata", "0", "-map_chapters", "0", "-max_interleave_delta", "0",
                     "-metadata:s:s:0", f"language={KODY.get(jezyk, 'und')}", "-disposition:s:0", "default",
                     "-f", "matroska", tmp])
        we, wy = info(fp, p), info(fp, tmp) if tmp.exists() else ([], 0)
        if not (r.returncode == 0 and wy[0].count("subtitle") == 1
                and all(wy[0].count(t) == we[0].count(t) for t in ("video", "audio"))
                and wy[1] >= we[1] - max(30, 0.01 * we[1])):    # obce napisy bywają dłuższe niż film
            raise BladApi(f"Nie udało się utworzyć pliku z napisami: {r.stderr.strip()[-300:]}")
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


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


def obsluz(p, k, api, nadpisz=False, wlasne=None, opis_pliku=None):
    """-> 'ok' | 'niepewne' | 'brak' | 'pominiete'"""
    jezyk = k["jezyk"]
    mow(f"\n> {p.name}")
    if not nadpisz and ma_napisy(p, jezyk):
        mow("  obok filmu leżą już napisy w tym języku (użyj --nadpisz, żeby zrobić od nowa)")
        return "pominiete"
    out = cel(p, jezyk)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        najlepszy = None
        if wlasne:
            srt = t / "wlasne.srt"
            srt.write_text(na_tekst(Path(wlasne).read_bytes()), encoding="utf-8")
            kandydaci = [(0, None, False, Path(wlasne).name)]
        else:
            if z_pliku(p, jezyk, t / "wbudowane.srt"):
                shutil.copyfile(t / "wbudowane.srt", out)
                mow("  OK: użyte napisy, które były już w pliku wideo")
                return "ok"
            i = opis_pliku or rozpoznaj(p)
            opis = i["tytul"] + (f" S{i['sezon']:02}E{i['odcinek']:02}" if i["typ"] == "episode"
                                 else f" ({i['rok']})" if i["rok"] else "")
            kandydaci = api.szukaj(p, i, jezyk)
            mow(f"  rozpoznane jako: {opis}; znalezionych napisów: {len(kandydaci)}")
        for nr, (_, fid, hash_ok, wydanie) in enumerate(kandydaci[:MAKS_PROB], 1):
            if fid is not None:
                srt = t / f"{nr}.srt"
                try:
                    zostalo = api.pobierz(fid, srt)
                except Limit:
                    if najlepszy:
                        break
                    raise
                mow(f"  [{nr}] {wydanie} (pobrań na dziś zostało: {zostalo})")
            if not czasy(srt):
                mow("      to nie jest poprawny plik SRT, pomijam")
                continue
            if hash_ok:
                shutil.copyfile(srt, out)
                mow(f"  OK: napisy zrobione dokładnie pod ten plik -> {out.name}")
                return "ok"
            mow("      synchronizuję z dźwiękiem...")
            wynik, r = dopasuj(p, srt, t)
            if wynik and r <= ZGODNOSC_S:
                shutil.copyfile(wynik, out)
                mow(f"  OK: zsynchronizowane, oba silniki zgodne co do {r:.2f} s -> {out.name}")
                return "ok"
            mow("      silniki nie są zgodne, wynik niepewny")
            if wynik and (najlepszy is None or r < najlepszy[1]):
                najlepszy = (wynik, r)
        if najlepszy:
            shutil.copyfile(najlepszy[0], out)
            mow(f"  ? Zapisane, ale sprawdź: {out.name} może nie trafiać w dialogi")
            return "niepewne"
    mow("  Nie znalazłem pasujących napisów")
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
    api = OpenSubtitles(k)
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
                    api.token = None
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
        sys.exit("Dzienny limit pobrań z OpenSubtitles wyczerpany. Spróbuj jutro.")
    except BladApi as e:
        sys.exit(str(e))
    except KeyboardInterrupt:
        print("\nKoniec.")


if __name__ == "__main__":
    main()
