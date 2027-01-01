"""Oryginalny dźwięk: w jakim języku powstał tytuł, które źródła mają tylko dubbing albo lektora i usuwanie takich ścieżek z pobranego pliku.

Źródła znają język tylko z nazwy, więc odpada to, co na pewno jest samym dubbingiem. Resztę rozstrzyga gotowy plik: gdy nie ma w nim
oryginału, aplikacja bierze następne źródło, a gdy jest obok lektora albo dubbingu, zostaje tylko oryginał.
"""
import http.client
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import napisy
import tmdb
import wydajnosc

TVMAZE = os.environ.get("PICKER_TVMAZE", "https://api.tvmaze.com")
WIKIDATA = os.environ.get("PICKER_WIKIDATA", "https://www.wikidata.org/w/api.php")
DZIEN = 86400
LOCK = threading.RLock()
STAN = {"plik": None}
ZNANE = {}              # numer IMDb -> {"kody": [...], "pewne": bool, "czas": kiedy}

# kod: (kody ścieżek w plikach, nazwa angielska, numer w Wikidata, kraje mówiące tylko tym językiem)
JEZYKI = {
    "en": ("eng", "English", "Q1860", "United States, USA, United Kingdom, UK, Australia, New Zealand, Ireland"), "ja": ("jpn", "Japanese", "Q5287", "Japan"),
    "ko": ("kor", "Korean", "Q9176", "South Korea"), "zh": ("chi zho cmn yue cn", "Chinese Mandarin Cantonese", "Q7850 Q9192 Q9186 Q727694", "China, Taiwan, Hong Kong"),
    "fr": ("fre fra", "French", "Q150", "France"), "de": ("ger deu", "German", "Q188", "Germany, West Germany, East Germany, Austria"),
    "it": ("ita", "Italian", "Q652", "Italy"), "es": ("spa", "Spanish", "Q1321", "Spain, Mexico, Argentina, Chile, Colombia, Uruguay, Peru"),
    "pt": ("por", "Portuguese", "Q5146", "Brazil, Portugal"), "pl": ("pol", "Polish", "Q809", "Poland"), "ru": ("rus", "Russian", "Q7737", "Russia, Soviet Union"),
    "uk": ("ukr", "Ukrainian", "Q8798", "Ukraine"), "cs": ("cze ces", "Czech", "Q9056", "Czech Republic, Czechia"), "sk": ("slo slk", "Slovak", "Q9058", "Slovakia"),
    "sv": ("swe", "Swedish", "Q9027", "Sweden"), "da": ("dan", "Danish", "Q9035", "Denmark"), "no": ("nor nob nno nb nn", "Norwegian", "Q9043 Q25167", "Norway"),
    "fi": ("fin", "Finnish", "Q1412", "Finland"), "is": ("ice isl", "Icelandic", "Q294", "Iceland"), "nl": ("dut nld", "Dutch", "Q7411", "Netherlands"),
    "tr": ("tur", "Turkish", "Q256", "Turkey, Türkiye"), "hi": ("hin", "Hindi", "Q1568", ""), "ta": ("tam", "Tamil", "Q5885", ""), "te": ("tel", "Telugu", "Q8097", ""),
    "ar": ("ara", "Arabic", "Q13955", "Egypt"), "he": ("heb iw", "Hebrew", "Q9288", "Israel"), "fa": ("per fas", "Persian", "Q9168", "Iran"),
    "hu": ("hun", "Hungarian", "Q9067", "Hungary"), "ro": ("rum ron", "Romanian", "Q7913", "Romania"), "el": ("gre ell", "Greek", "Q9129 Q36510", "Greece"),
    "th": ("tha", "Thai", "Q9217", "Thailand"), "id": ("ind", "Indonesian", "Q9240", "Indonesia"), "vi": ("vie", "Vietnamese", "Q9199", "Vietnam"),
    "bg": ("bul", "Bulgarian", "Q7918", "Bulgaria"), "sr": ("srp", "Serbian", "Q9299", "Serbia"), "hr": ("hrv", "Croatian", "Q6654", "Croatia")}
KODY = {x: k for k, v in JEZYKI.items() for x in (k, *v[0].split())}
NAZWY = {x.lower(): k for k, v in JEZYKI.items() for x in v[1].split()}
Q = {x: k for k, v in JEZYKI.items() for x in v[2].split()}
KRAJE = {x.strip(): k for k, v in JEZYKI.items() for x in v[3].split(",") if x.strip()}
SWOJE = {"es": r"latino|castellano", "fr": r"truefrench|vf[fqi]?"}      # to samo słowo, ale film powstał w tym języku
# nazwy z opisu źródła (LANGS w stremio_picker.py)
OPISY = {"Polski": "pl", "Polski (lektor)": "pl", "Polski (dubbing)": "pl", "Angielski": "en", "Niemiecki": "de", "Francuski": "fr", "Hiszpański": "es",
         "Włoski": "it", "Portugalski": "pt", "Rosyjski": "ru", "Ukraiński": "uk", "Czeski": "cs", "Japoński": "ja", "Koreański": "ko", "Chiński": "zh", "Hindi": "hi"}
KILKA = {"Multi", "Dwa języki"}


# ---------- język oryginału ----------
def otworz(plik):
    with LOCK:
        STAN["plik"] = Path(plik)
        ZNANE.clear()
        try:
            d = json.loads(STAN["plik"].read_text("utf-8"))
            ZNANE.update({k: v for k, v in d.items() if isinstance(v.get("kody"), list) and "pewne" in v and "czas" in v})
        except (OSError, ValueError, AttributeError):
            pass


def _zapisz():
    try:
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(ZNANE), "utf-8")
        os.replace(tmp, STAN["plik"])
    except (OSError, AttributeError):
        pass


def _json(nazwa, url):
    r = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "StremioPicker"})
    for zostalo in (2, 1, 0):
        try:
            with wydajnosc.siec(nazwa), urllib.request.urlopen(r, timeout=8) as o:
                return json.loads(o.read(5_000_000).decode("utf-8"))
        except urllib.error.HTTPError as e:     # Wikidata bywa przeciążona i prosi o powtórzenie za chwilę
            ile = str(e.headers.get("Retry-After") or "")
            if e.code != 429 or not zostalo or not ile.isdigit() or int(ile) > 3:
                raise
            time.sleep(int(ile) + .5)


def z_tmdb(kind, vid, klucz):
    if not klucz:
        return []
    w = tmdb.pobierz(klucz, f"/find/{vid}", external_source="imdb_id").get("tv_results" if kind == "series" else "movie_results") or []
    k = KODY.get(str(w[0].get("original_language") or "")) if w else None
    return [k] if k else []


def z_tvmaze(kind, vid, klucz):
    if kind != "series":
        return []
    try:
        k = NAZWY.get(str(_json("TVmaze", f"{TVMAZE}/lookup/shows?imdb={vid}").get("language") or "").lower())
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return []
        raise
    return [k] if k else []


def z_wikidata(kind, vid, klucz):
    def pytaj(**p):
        return _json("Wikidata", f"{WIKIDATA}?{urllib.parse.urlencode({**p, 'format': 'json'})}")
    s = pytaj(action="query", list="search", srsearch=f"haswbstatement:P345={vid}", srlimit=1)["query"]["search"]
    if not s:
        return []
    c = pytaj(action="wbgetclaims", entity=s[0]["title"], property="P364").get("claims", {}).get("P364") or []
    kody = [Q.get(((x["mainsnak"].get("datavalue") or {}).get("value") or {}).get("id")) for x in c if x.get("rank") != "deprecated"]
    return list(dict.fromkeys(kody)) if all(kody) else []       # jednego z języków nie znamy, więc lepiej nie zgadywać


def kolejnosc(kody, kraj):
    """Wikidata podaje wszystkie języki, którymi mówi się w filmie („Pianista”: niemiecki, angielski…). Główny jest pierwszy, a pozostałe też
    liczą się jako oryginał, bo lepiej zostawić jeden dubbing za dużo, niż usunąć właściwą ścieżkę."""
    jezyki = [KRAJE.get(x) for x in kraj]
    glowny = jezyki[0] if len(set(jezyki)) == 1 else "en" if "en" in jezyki else None
    return sorted(kody, key=lambda k: k != glowny)


def oryginalny(kind, vid, anime=False, kraje=lambda: "", klucz=""):
    """-> (kody języków, w których powstał tytuł, czy to pewne). Puste = nie wiadomo, wtedy nic nie jest ukrywane ani usuwane.
    kraje(): kraje produkcji z katalogu, np. „Japan, United States”"""
    if not re.fullmatch(r"tt\d+", vid):
        return (["ja"], True) if anime else ([], False)
    with LOCK:
        z = ZNANE.get(vid)
        if z and (z["pewne"] or time.time() - z["czas"] < DZIEN):
            return z["kody"], z["pewne"]
    awaria = False
    try:
        kraj = [x.strip() for x in kraje().split(",") if x.strip()]
    except Exception as e:
        print("Kraj produkcji:", type(e).__name__)
        kraj = []
    if anime and (not kraj or "Japan" in kraj):
        kody, pewne = ["ja"], True
    else:       # także chińskie i koreańskie animacje z listy anime
        kody, pewne = [], True
        for skad in (z_tmdb, z_tvmaze, z_wikidata):
            try:
                kody = skad(kind, vid, klucz)
            except (tmdb.BladTMDB, OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError) as e:
                awaria = True
                print("Język oryginału:", skad.__name__, type(e).__name__)
            if kody:
                kody = kolejnosc(kody, kraj)
                break
        if not kody:    # sam kraj to wskazówka, bo np. „Listy z Iwo Jimy” są z USA, a po japońsku
            znane, pewne = {KRAJE.get(x) for x in kraj}, False
            kody = [*znane] if len(znane) == 1 and None not in znane else []
    with LOCK:
        if kraj or not anime:
            ZNANE[vid] = {"kody": kody, "pewne": pewne, "czas": time.time() - (DZIEN - 600 if awaria and not pewne else 0)}     # po awarii pytamy znowu za 10 minut
            _zapisz()
    return kody, pewne


# ---------- źródła ----------
DUB = re.compile(r"(?i)\b(?:\w{0,3}dub(?:bed|bing|s)?|dublado|doblado|doblaje|doppiato|synchro(?:nisiert)?|truefrench|latino|castellano|vf[fqi]?)\b")
LEKTOR = re.compile(r"(?i)\blektor")
# „GERMAN DL” to dwa języki, VO i VOSTFR to oryginał; „WEB-DL” nic nie znaczy
RAZEM = re.compile(r"\bVO(?:ST\w*)?\b|\bVOSE\b|(?<!WEB[ -])(?<!WEB)\bDL\b|(?i:\b(?:dual|dwa j[eę]zyki|2 ?audio|tri[ -]?audio|triple[ -]?audio|multi[ -]?(?:audio|lang\w*|dub\w*))\b)")


def zastepczy(s, kody, anime=False):
    """Czy źródło ma na pewno tylko dubbing albo lektora. s: opis ze stremio_picker.describe"""
    audio = [x for x in s["audio"].split(", ") if x]
    t = re.sub(r"[._]", " ", f"{s['text']}\n{s['filename']}")
    if not kody or KILKA & set(audio) or RAZEM.search(t):
        return False
    jezyki = {OPISY[x] for x in audio if x in OPISY}
    if jezyki & set(kody) or any(re.search(rf"\b(?:{'|'.join(f'{JEZYKI[k][1]} {JEZYKI[k][0]}'.upper().split())})\b", t) for k in kody):
        return False
    if any(k in SWOJE and re.search(rf"(?i)\b(?:{SWOJE[k]})\b", t) for k in kody):
        return False
    if "en" in kody and re.search(r"(?i)\beng?(?:lish)?[ -]*dub", t) or "pl" in kody and LEKTOR.search(t):
        return False
    if DUB.search(t) or LEKTOR.search(t):
        return True
    napisy_ = {OPISY.get(x) for x in s["subs"].split(", ")}
    if "Multi" in s["subs"] or anime and (s.get("team") == 2 or s.get("repack")):
        return False        # „[ENG][POR-BR]” przy znanych grupach to języki napisów
    # sam angielski przy obcym filmie też bywa językiem napisów, więc rozstrzygnie pobrany plik
    return bool(jezyki - napisy_ - {"en"})


# ---------- pobrany plik ----------
DODATKOWA = re.compile(r"(?i)comment|komentarz|audiodeskrypcja|descri")
W_TYTULE = re.compile(r"(?i)\b(?:lektor\w*|dub(?:bed|bing)?|voice[ -]?over)\b")


def sciezki(p):
    """-> [(numer, kod języka albo "", tytuł)] ścieżek dźwięku"""
    wynik = []
    for nr, typ, _, jezyk, tytul, _ in napisy.sciezki(p)[1]:
        if typ == "audio":
            j = re.split(r"[-_]", jezyk)[0]
            wynik.append((nr, KODY.get(j, "" if j in ("", "und", "mis", "mul", "zxx") else j), tytul))
    return wynik


def podziel(lista, kody):
    """-> (oryginał, zbędne). Ścieżka bez podpisu nie trafia do żadnej grupy, a bez oryginału nic nie jest zbędne."""
    zbedna = lambda x: x[1] and x[1] not in kody or "pl" not in kody and bool(re.search(r"(?i)\blektor", x[2])) or not x[1] and bool(W_TYTULE.search(x[2]))
    oryginal = [x for x in lista if x[1] in kody and not zbedna(x)]
    return (oryginal, [x for x in lista if zbedna(x)]) if any(not DODATKOWA.search(x[2]) for x in oryginal) else ([], [])


def bez_oryginalu(lista, kody):
    """Czy w pliku na pewno nie ma oryginału. MKV bez podpisu udaje angielski, więc sam angielski niczego nie dowodzi, chyba że to dubbing."""
    return bool(kody and lista) and not podziel(lista, kody)[0] and all(x[1] and x[1] not in kody and (x[1] != "en" or W_TYTULE.search(x[2])) for x in lista)


def zostaw_oryginal(p, kody):
    """Usuwa z pliku lektora i dubbing, gdy jest oryginał; reszta jest kopiowana bez zmian. -> ile ścieżek usunięto"""
    format_ = {".mkv": "matroska", ".mp4": "mp4", ".m4v": "mp4"}.get(p.suffix.lower())
    oryginal, zbedne = podziel(sciezki(p), kody)
    if not zbedne or not format_:
        return 0
    if p.stat().st_size * 1.02 > napisy.shutil.disk_usage(p.parent).free:
        raise napisy.BladApi("za mało miejsca na dysku na kopię filmu")
    ff, fp = napisy.ffmpeg()
    precz, zostaje = {x[0] for x in zbedne}, [x[0] for x in sciezki(p) if x not in zbedne]
    pierwsza = min((x for x in oryginal if not DODATKOWA.search(x[2])), key=lambda x: kody.index(x[1]))[0]
    kolej = [pierwsza] + [n for n in zostaje if n != pierwsza]
    cmd = [ff, "-v", "error", "-nostdin", "-y", "-fflags", "+genpts", "-i", p, "-map", "0:v"]
    for nr in kolej:
        cmd += ["-map", f"0:{nr}"]
    cmd += ["-map", "0:s?"] + ["-map", "0:t?"] * (format_ == "matroska") + ["-c", "copy", "-map_metadata", "0", "-map_chapters", "0"]
    for n in range(len(kolej)):
        cmd += [f"-disposition:a:{n}", "default" if not n else "0"]
    tmp, we = p.with_name(p.stem + ".tworzenie"), napisy.info(fp, p)
    napisy.mow("zostawiam tylko oryginalny dźwięk...")
    try:
        r = napisy.ffmpeg_z_postepem([*cmd, "-max_interleave_delta", "0", "-f", format_, tmp], tmp, we[1], p.stat().st_size, napisy.postep)
        wy = napisy.info(fp, tmp) if tmp.exists() else ([], 0)
        if r.returncode or wy[0].count("audio") != len(kolej) or any(wy[0].count(t) != we[0].count(t) for t in ("video", "subtitle")) \
                or wy[1] < we[1] - max(30, .01 * we[1]):
            raise napisy.BladApi(f"nie udało się usunąć dubbingu: {r.stderr.strip()[-200:]}")
        os.replace(tmp, p)
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
    return len(precz)
