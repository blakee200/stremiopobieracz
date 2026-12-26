"""Biblioteka: co jest pobrane, z plakatami i opisami. Działa na plikach z dysku, bez żadnego serwera."""
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anime
import napisy
import tmdb
import wydajnosc
import zgodnosc

CINEMETA = os.environ.get("PICKER_CINEMETA", "https://v3-cinemeta.strem.io")
DZIEN = 86400
OBOK = {".srt", ".ass", ".ssa", ".sub", ".idx", ".vtt", ".nfo"}      # napisy i opis, które znikają razem z filmem
IMDB = re.compile(r"tt\d{5,10}")
NUMER = re.compile(r"tt\d{5,10}|kitsu:\d+")       # kitsu: tylko anime, którego nie ma w IMDb
# „[Grupa] One Piece - 1100”: długie anime mają numery ponad 999, których zwykłe rozpoznawanie nie łapie
DLUGIE = re.compile(r"^\[[^\]]+\]\s*(.+?)\s+-\s+(1[0-8]\d\d)(?:v\d)?(?=\s|\[|\(|$)")
WERSJA_PLIKU = re.compile(r" - wersja \d+$")        # tak aplikacja nazywa drugą kopię tego samego
JAKOSC = re.compile(r"(?i)\b(2160p|4k|1440p|1080p|720p|576p|480p)\b")
JEZYKI = {"pl": "polski", "en": "angielski", "de": "niemiecki", "fr": "francuski", "es": "hiszpański", "it": "włoski",
          "ja": "japoński", "ko": "koreański", "ru": "rosyjski", "uk": "ukraiński", "cs": "czeski", "zh": "chiński",
          "pt": "portugalski"}
KODY = {"pol": "pl", "eng": "en", "ger": "de", "deu": "de", "fre": "fr", "fra": "fr", "spa": "es", "ita": "it", "jpn": "ja",
        "kor": "ko", "rus": "ru", "ukr": "uk", "cze": "cs", "ces": "cs", "chi": "zh", "zho": "zh", "por": "pt"}

LOCK = threading.RLock()
SKAN = threading.Lock()         # jeden przegląd folderów naraz
STAN = {"plik": None, "czas": 0.0, "trwa": False, "krok": "", "blad": "", "jeszcze_raz": False}
# pliki:   ścieżka -> co to jest i jakie ma ścieżki
# pobrane: ścieżka -> dokładne dane z pobierania (pewniejsze niż nazwa pliku)
# numery:  tytuł z nazwy -> numer IMDb (anime też kitsu:…) albo "" (szukano, brak); reczne = wybór użytkownika;
#          sezon i od = miejsce wpisu anime w całym serialu; v = szukane już także w bazie anime
# opisy:   numer IMDb -> plakat, opis, odcinki
# polskie: numer IMDb -> polski opis z TMDB albo "" (szukano, brak)
# zostaw:  ścieżki obejrzanych plików, których użytkownik nie chce usuwać
DANE = {}
klucz_tmdb = lambda: ""      # aplikacja podstawia tu odczyt klucza z ustawień; bez klucza opisy są angielskie
WERSJA_MAM = [0]
MAM = {}         # spis dla ma(): (numer, sezon, odcinek) -> ścieżki; pusty = trzeba zbudować


def puste():
    return {"pliki": {}, "pobrane": {}, "numery": {}, "opisy": {}, "polskie": {}, "foldery": [], "zostaw": []}


def otworz(plik):
    """Wczytuje zapisaną bibliotekę. Uszkodzony plik nie jest problemem, bo wszystko da się odtworzyć z dysku."""
    with LOCK:
        STAN["plik"] = Path(plik)
        DANE.clear()
        MAM.clear()
        DANE.update(puste())
        try:
            d = json.loads(STAN["plik"].read_text("utf-8"))
            DANE.update({k: d[k] for k, v in puste().items() if isinstance(d.get(k), type(v))})
        except (OSError, ValueError, AttributeError):
            pass


def zapisz():
    with LOCK:
        MAM.clear()
        tekst = json.dumps(DANE, ensure_ascii=False)
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            f.write(tekst)
        os.replace(tmp, STAN["plik"])


# ---------- rozpoznawanie ----------
def norm(t):
    return napisy.norm(t) or re.sub(r"\W+", " ", t).casefold().strip()      # tytuł bez liter łacińskich


def klucz(kind, tytul, rok):
    return f"{kind}|{norm(tytul)}|{rok or ''}"


def z_nazwy(p):
    """Rozpoznaje plik po nazwie i folderze."""
    stem = WERSJA_PLIKU.sub("", p.stem)
    m = DLUGIE.match(stem.replace("_", " "))
    if m and not napisy.ODC.search(stem):
        return {"kind": "series", "title": m[1], "year": "", "season": 1, "episode": int(m[2])}
    i = napisy.rozpoznaj(p.with_name(stem + p.suffix))
    serial = i["typ"] == "episode"
    tytul, rok = i["tytul"] or p.stem, i["rok"]
    if serial and not rok:
        folder = p.parent.parent if napisy.SEZON_DIR.match(p.parent.name) else p.parent
        t2, r2 = napisy.tytul_rok(folder.name)
        if r2 and norm(t2) == norm(tytul):
            rok = r2
    return {"kind": "series" if serial else "movie", "title": tytul, "year": str(rok or ""),
            "season": i["sezon"], "episode": i["odcinek"]}


def numer_obok(p, serial):
    """Numer IMDb z nazwy folderu ([imdbid-tt…]) albo z pliku .nfo, który zostawia np. Jellyfin."""
    foldery = [p.parent, p.parent.parent] if serial else [p.parent]
    for n in [p.name, *(f.name for f in foldery)]:
        m = re.search(r"(?i)[\[{(]imdb(?:id)?[-=](tt\d{5,10})[\]})]", n)
        if m:
            return m[1]
    for nfo in [f / "tvshow.nfo" for f in foldery] if serial else [p.with_suffix(".nfo"), p.parent / "movie.nfo"]:
        try:
            with open(nfo, encoding="utf-8", errors="replace") as f:
                t = f.read(300_000)
        except OSError:
            continue
        m = re.search(r"(?i)<uniqueid[^>]*type=[\"']imdb[\"'][^>]*>\s*(tt\d{5,10})|<(?:imdbid|imdb_id|id)>\s*(tt\d{5,10})", t)
        if m:
            return m[1] or m[2]
    return ""


def dodaj(sciezka, info, dodatkowe=None):
    """Zapamiętuje, co pobrano pod tą ścieżką. Dane z wyszukiwarki są pewniejsze niż zgadywanie z nazwy."""
    serial = info.get("kind") == "series"
    m = re.match(r"\d{4}", str(info.get("year") or ""))
    wpis = {"kind": "series" if serial else "movie", "title": str(info.get("title") or ""), "year": m[0] if m else "",
            "season": int(info["season"]) if serial else None, "episode": int(info["episode"]) if serial else None,
            "id": info["id"] if NUMER.fullmatch(str(info.get("id") or "")) else "", **(dodatkowe or {})}
    with LOCK:
        DANE["pobrane"][str(sciezka)] = wpis
        try:
            opis_pliku(Path(sciezka))
        except OSError:
            return
        zapisz()


def opis_pliku(p):
    """Wpis o jednym pliku. Bez zmian rozmiaru i daty zostaje poprzedni."""
    s, st = str(p), p.stat()
    with LOCK:
        stary, znane = DANE["pliki"].get(s), DANE["pobrane"].get(s)
    if stary and stary["size"] == st.st_size and stary["mtime"] == st.st_mtime and bool(znane) == stary["pewne"] \
            and not (not znane and stary["season"] == 1 and fansub(p) and napisy.rozpoznaj(p)["sezon"] != 1) \
            and not (stary["kind"] == "movie" and not znane and DLUGIE.match(p.stem.replace("_", " "))):
        return stary
    if znane:
        co = {k: znane[k] for k in ("kind", "title", "year", "season", "episode", "id")}
    else:
        co = z_nazwy(p)
        co["id"] = numer_obok(p, co["kind"] == "series")
    m = JAKOSC.search(p.stem)
    wpis = {**co, "size": st.st_size, "mtime": st.st_mtime, "pewne": bool(znane), "added": (stary or {}).get("added") or st.st_mtime,
            "quality": (znane or {}).get("quality") or (m[1].lower().replace("4k", "2160p") if m else "")}
    with LOCK:
        DANE["pliki"][s] = wpis
        if znane and znane["id"]:       # po zmianie nazwy folderu nadal wiadomo, co to jest
            k = klucz(co["kind"], co["title"], co["year"])
            if not DANE["numery"].get(k, {}).get("reczne"):
                DANE["numery"][k] = {"id": znane["id"], "czas": time.time()}
    return wpis


def numer(wpis):
    """Numer całego serialu albo filmu: sezon anime z własnym numerem należy do głównego tytułu."""
    vid = numer_wlasny(wpis)
    return anime.glowny(vid) if wpis["kind"] == "series" else vid


def numer_wlasny(wpis):
    """Numer IMDb pliku: wybór użytkownika, potem dane z pobierania, na końcu wyszukiwanie po nazwie."""
    n = DANE["numery"].get(klucz(wpis["kind"], wpis["title"], wpis["year"])) or {}
    return n["id"] if n.get("reczne") else wpis["id"] or n.get("id", "")


def fansub(sciezka):
    """Nazwa w stylu „[Grupa] Tytuł - 05”, czyli prawie na pewno anime."""
    stem = Path(sciezka).stem.replace("_", " ")
    return not napisy.ODC.search(stem) and bool(DLUGIE.match(stem) or stem.startswith("[") and napisy.ANIME.match(stem))


def miejsce(w):
    """Sezon i odcinek w numeracji katalogu. Anime bywa podpisane tytułem sezonu albo numerem liczonym od początku serialu."""
    s, e = w["season"], w["episode"]
    vid = numer_wlasny(w)
    if w["kind"] == "series" and anime.glowny(vid) != vid:
        return anime.w_serialu(vid, s, e)[1:]
    if w["kind"] != "series" or w["pewne"] or s != 1:
        return s, e
    n = DANE["numery"].get(klucz(w["kind"], w["title"], w["year"])) or {}
    if not n.get("reczne") and n.get("id") == numer(w) and (n.get("sezon", 1), n.get("od", 0)) != (1, 0):
        return n["sezon"], e + n["od"]
    z_tytulu = zgodnosc.sezon_w_tytule(w["title"], wprost=True)      # „Tytuł 2nd Season - 06”, którego nie zna baza anime
    if (z_tytulu or 1) > 1 and norm(w["title"]) != norm((DANE["opisy"].get(numer(w)) or {}).get("name") or ""):
        return z_tytulu, e
    o = DANE["opisy"].get(numer(w)) or {}
    # przy seriach bez osobnych wpisów na sezony katalogi dzielą odcinki różnie i łatwo pomylić się o jeden
    if len(o.get("sezony") or []) > 1:
        ile = {}
        for sezon, nr, *_ in o["episodes"]:
            if sezon > 0:
                ile[sezon] = max(ile.get(sezon, 0), nr)
        if e > ile.get(1, e):
            reszta = e
            for sezon in sorted(ile):
                if sezon not in o["sezony"]:
                    break
                if reszta <= ile[sezon]:
                    return sezon, reszta
                reszta -= ile[sezon]
    return s, e


def ma(info):
    """Czy ten film albo odcinek jest pobrany? Bez sieci, ale sprawdza, czy plik nadal istnieje."""
    serial, vid = info.get("kind") == "series", str(info.get("id") or "")
    if not NUMER.fullmatch(vid):
        return False
    with LOCK:
        if WERSJA_MAM[0] != anime.WERSJA[0]:        # doszło przypisanie sezonu do serialu
            MAM.clear()
            WERSJA_MAM[0] = anime.WERSJA[0]
        if not MAM:
            for s, w in DANE["pliki"].items():
                MAM.setdefault((w["kind"], numer(w), *miejsce(w)), []).append(s)
        pliki = MAM.get(("series", *anime.w_serialu(vid, int(info["season"]), int(info["episode"]))) if serial else ("movie", vid, None, None), [])
    return any(os.path.exists(s) for s in pliki)


def nazwa(vid):
    """(nazwa, rok) znanego serialu albo None"""
    o = DANE["opisy"].get(vid)
    return (o["name"], o["year"]) if o and o.get("name") else None


def foldery_serialu(vid):
    """Foldery, w których jest już ten serial, od najlepszego. -> [(folder nadrzędny, nazwa)]"""
    znalezione = {}
    with LOCK:
        tytul = norm((DANE["opisy"].get(vid) or {}).get("name") or "")
        for s, w in DANE["pliki"].items():
            if w["kind"] == "series" and numer(w) == vid:
                p = Path(s).parent
                znalezione.setdefault(p.parent if napisy.SEZON_DIR.match(p.name) else p, []).append((miejsce(w)[0], norm(w["title"])))
    dobre = []
    for p, pliki in znalezione.items():
        nazwa, sezony = norm(napisy.tytul_rok(p.name)[0]), {s for s, _ in pliki}
        # folder nazwany tytułem jednego sezonu nie nadaje się na folder całego serialu
        if (nazwa == tytul or nazwa in {t for _, t in pliki} and (1 in sezony or len(sezony) > 1)) and p.is_dir():
            dobre.append((nazwa == tytul, len(pliki), str(p.parent), p.name))
    return [d[2:] for d in sorted(dobre, reverse=True)]


def folder_serialu(folder, vid):
    """Nazwa folderu z tym serialem bezpośrednio w wybranym folderze, żeby nowy sezon nie założył drugiego obok. "" = brak."""
    folder = os.path.normcase(os.path.normpath(folder))
    return next((n for f, n in foldery_serialu(vid) if os.path.normcase(os.path.normpath(f)) == folder), "")


# ---------- plakaty i opisy ----------
def pobierz(adres):
    r = urllib.request.Request(CINEMETA + adres, headers={"User-Agent": "Mozilla/5.0 (StremioPicker/1.0)", "Accept": "application/json"})
    with wydajnosc.siec("Cinemeta"), urllib.request.urlopen(r, timeout=20) as o:
        return json.loads(o.read(30_000_000).decode("utf-8"))


def lista(x):
    return [str(v) for v in x if v][:8] if isinstance(x, list) else [v.strip() for v in str(x or "").split(",") if v.strip()][:8]


def adres(x):
    return x if isinstance(x, str) and x.startswith(("https://", "http://")) else ""


def szukaj_numeru(kind, tytul, rok, wydanie=True):
    """Ten sam tytuł i rok (±1). Wyszukiwarka zna też tytuły polskie i oryginalne („Diuna” -> „Dune”), więc
    inny tytuł jest dobry, gdy zgadza się rok i to jedno z dwóch pierwszych trafień. Zły plakat jest gorszy niż żaden,
    dlatego przy filmie nazwa musi wyglądać na film (wydanie), a nie na prywatne nagranie.
    -> (numer albo "", czy tytuł zgadza się dokładnie)"""
    metas = pobierz(f"/catalog/{kind}/top/search={urllib.parse.quote(tytul, safe='')}.json").get("metas") or []
    dobre = []
    for m in metas:
        if IMDB.fullmatch(str(m.get("id"))) and norm(str(m.get("name") or "")) == norm(tytul):
            r = re.match(r"\d{4}", str(m.get("releaseInfo") or m.get("year") or ""))
            dobre.append((abs(int(r[0]) - int(rok)) if r and rok else 0 if not rok else 9, m["id"]))
    if rok:
        dobre = sorted((d for d in dobre if d[0] <= 1), key=lambda d: d[0])
    elif kind == "movie" and len(dobre) > 1:
        return "", True
    if dobre:
        return dobre[0][1], True
    for m in metas[:2 if rok else 1] if kind == "series" or rok and wydanie else ():
        if IMDB.fullmatch(str(m.get("id"))) and (not rok or str(m.get("releaseInfo") or m.get("year") or "")[:4] == str(rok)):
            return m["id"], False
    return "", False


def rozpoznaj_tytul(kind, tytul, rok, wydanie, z_grupa):
    """-> wpis do DANE["numery"] albo None, gdy baza anime milczy i warto spróbować później"""
    def z_anime():
        a = anime.rozpoznaj(tytul, rok, kind == "movie", z_cinemeta)
        return a and {"id": a["id"], "sezon": a["season"], "od": a["offset"]}

    blad = False
    try:
        if z_grupa:         # sam tytuł „One Piece” w Cinemeta to najpierw serial aktorski
            a = z_anime()
            if a:
                return a
    except anime.BladAnime:
        blad = True
    vid, dokladny = szukaj_numeru(kind, tytul, rok, wydanie)
    if not dokladny and not z_grupa and (kind == "series" or wydanie):
        try:
            a = z_anime()
            if a:
                return a
        except anime.BladAnime:
            blad = True
    return None if blad and (z_grupa or not vid) else {"id": vid}


def pobierz_opis(kind, vid):
    """Opis z odcinkami także tych sezonów, których nie ma jeszcze Cinemeta."""
    o = opis_z_sieci(kind, vid)
    for k, sezon, od in anime.dodatkowe(vid) if o and kind == "series" else ():
        try:
            a = anime.opis(k)
        except anime.BladAnime:
            continue
        o["episodes"] = sorted(o["episodes"] + [[sezon, e + od, n, kiedy] for _, e, n, kiedy in (a or {}).get("episodes", [])])
    return o


def opis_z_sieci(kind, vid):
    """Opis z Cinemeta. Braki przy anime uzupełnia AniList."""
    if anime.KITSU.fullmatch(vid):
        try:
            return anime.opis(vid)
        except anime.BladAnime as e:
            raise OSError(str(e))
    o = z_cinemeta(kind, vid)
    if not o or not (o["description"] and o["poster"]) and (not o["genres"] or "Animation" in o["genres"]):
        try:
            a = anime.opis(vid)
        except anime.BladAnime:
            a = None
        if a and not o:
            o = {**a, "kind": kind, "episodes": []}
        elif a:
            o.update({k: o[k] or a[k] for k in ("poster", "background", "description", "genres", "runtime")})
    if o and kind == "series" and "Animation" in o["genres"]:
        try:
            o["sezony"] = anime.sezony(vid)
        except anime.BladAnime:
            pass
    return o and {"country": "", **o}


def z_cinemeta(kind, vid):
    m = pobierz(f"/meta/{kind}/{vid}.json").get("meta") or {}
    if not m.get("name"):
        return None
    odc = []
    for v in m.get("videos") or [] if kind == "series" else []:
        nr = v.get("episode", v.get("number"))
        if v.get("season") is not None and nr is not None:
            odc.append([int(v["season"]), int(nr), str(v.get("name") or v.get("title") or ""),
                        str(v.get("released") or v.get("firstAired") or "")[:10]])
    return {"kind": kind, "name": str(m["name"]), "year": str(m.get("releaseInfo") or m.get("year") or ""),
            "poster": adres(m.get("poster")), "background": adres(m.get("background")),
            "description": str(m.get("description") or ""), "genres": lista(m.get("genres") or m.get("genre")),
            "cast": lista(m.get("cast")), "director": lista(m.get("director")), "runtime": str(m.get("runtime") or ""),
            "rating": str(m.get("imdbRating") or ""), "country": str(m.get("country") or ""), "episodes": sorted(odc), "czas": time.time()}


anime.katalog_seriali = z_cinemeta
napisy.tytuly_anime = anime.do_napisow
napisy.czy_anime = lambda i: anime.to_anime(str(i.get("imdb") or ""), i.get("gatunki") or ())


def pobierz_polski(tmdb_klucz, kind, vid):
    tekst = tmdb.opis(tmdb_klucz, kind, vid) if IMDB.fullmatch(vid) else ""
    with LOCK:
        DANE["polskie"][vid] = {"tekst": tekst, "czas": time.time()}


def uzupelnij_polskie():
    """Polskie opisy, jeśli jest klucz. -> komunikat o błędzie albo "" """
    k, bledy = klucz_tmdb(), []
    if not k:
        return ""

    def pobierz_jeden(x):
        if bledy:
            return
        try:
            pobierz_polski(k, *x)
        except tmdb.BladTMDB as e:
            bledy.append(str(e))

    with LOCK:
        teraz, brak = time.time(), {}
        for w in DANE["pliki"].values():
            vid = numer(w)
            p = DANE["polskie"].get(vid)
            # brakujący opis ktoś może dopisać, więc o niego pytamy częściej
            if vid and (not p or teraz - p["czas"] > (60 if p["tekst"] else 7) * DZIEN):
                brak[vid] = (w["kind"], vid)
    STAN["krok"] = "pobieram polskie opisy"
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(pobierz_jeden, brak.values()))
    return "Polskie opisy: " + bledy[0] if bledy else ""


def uzupelnij_opisy():
    """Szuka brakujących numerów i opisów. Bez internetu biblioteka działa dalej na tym, co ma."""
    bledy = []

    def bezpiecznie(f):
        def g(x):
            if bledy:       # po pierwszym błędzie sieci nie ma sensu pytać o resztę
                return
            try:
                f(x)
            except (OSError, ValueError, TypeError, AttributeError) as e:
                if not isinstance(e, urllib.error.HTTPError) or e.code >= 500 or e.code == 429:
                    bledy.append(e)
        return g

    def szukaj(x):
        n = rozpoznaj_tytul(*x)
        if n:
            with LOCK:
                DANE["numery"][klucz(*x[:3])] = {**n, "czas": time.time(), "v": 2}

    def opisz(x):
        o = pobierz_opis(*x)
        if o:
            with LOCK:
                DANE["opisy"][x[1]] = o

    with LOCK:
        teraz, szukane = time.time(), {}
        for s, w in DANE["pliki"].items():
            k = klucz(w["kind"], w["title"], w["year"])
            n = DANE["numery"].get(k)
            # prywatnych nagrań („IMG_1234”) nie wysyłamy do wyszukiwarki: film musi mieć rok albo jakość w nazwie
            film = w["year"] or w["quality"] or napisy.SMIECI.search(Path(s).stem) or w["pewne"]
            z_grupa = fansub(s)
            # wpisy sprzed bazy anime sprawdzamy jeszcze raz: nierozpoznane i te, które wyglądają na anime
            od_nowa = n and "v" not in n and not n.get("reczne") and not w["id"] and (z_grupa or not n["id"])
            if w["title"] and (w["kind"] == "series" or film) and (od_nowa or not numer(w) and (
                    not n or not n.get("reczne") and teraz - n["czas"] > 7 * DZIEN)):
                wydanie = bool(napisy.SMIECI.search(Path(s).stem) or w["year"] and f"({w['year']})" in s)
                szukane[k] = (w["kind"], w["title"], w["year"], wydanie, z_grupa)
    with ThreadPoolExecutor(4) as ex:
        STAN["krok"] = "rozpoznaję tytuły"
        list(ex.map(bezpiecznie(szukaj), szukane.values()))
        with LOCK:
            kitsu = {v for v in map(numer_wlasny, DANE["pliki"].values()) if anime.KITSU.fullmatch(v)}
        for vid in kitsu:       # po kolei, bo AniList ogranicza liczbę zapytań
            try:
                anime.sprawdz_serie(vid)
            except anime.BladAnime:
                break
        with LOCK:
            teraz, opisy = time.time(), {}
            for w in DANE["pliki"].values():
                vid = numer(w)
                o = DANE["opisy"].get(vid)
                if vid and (not o or "country" not in o and IMDB.fullmatch(vid) or teraz - o["czas"] > (3 if w["kind"] == "series" else 60) * DZIEN
                            or teraz - o["czas"] > 3600 and {s for _, s, _ in anime.dodatkowe(vid)} - {e[0] for e in o["episodes"]}):
                    opisy[vid] = (w["kind"], vid)
        STAN["krok"] = "pobieram plakaty i opisy"
        list(ex.map(bezpiecznie(opisz), opisy.values()))
    blad = "Nie udało się pobrać części plakatów i opisów. Spróbuję ponownie później." if bledy else ""
    STAN["blad"] = " ".join(x for x in (blad, uzupelnij_polskie()) if x)


# ---------- ścieżki dźwięku i napisów ----------
def ffprobe():
    """Tylko jeśli już jest; biblioteka niczego nie instaluje."""
    try:
        if napisy._FFMPEG or shutil.which("ffprobe") or napisy.silnik_gotowy():
            return napisy.ffmpeg()[1]
    except Exception:
        pass
    return None


def jezyk(st):
    k = str({a.lower(): b for a, b in (st.get("tags") or {}).items()}.get("language") or "").lower()
    k = KODY.get(k, k)
    return JEZYKI.get(k, "" if k in ("", "und") else k)


def zbadaj_pliki():
    prog = None
    with LOCK:
        do_zbadania = [s for s, w in DANE["pliki"].items() if "audio" not in w and os.path.exists(s)]
    if do_zbadania:
        prog = ffprobe()
    if not prog:
        return
    STAN["krok"] = "sprawdzam dźwięk i napisy w plikach"
    for nr, s in enumerate(do_zbadania):
        try:
            r = subprocess.run([prog, "-v", "error", "-show_entries",
                                "stream=codec_type,width,height:stream_tags=language:stream_disposition=attached_pic:format=duration",
                                "-of", "json", s], capture_output=True, timeout=60, stdin=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            o = json.loads(r.stdout or b"{}")
        except (OSError, ValueError, subprocess.SubprocessError):
            o = {}
        st = o.get("streams") or []
        jez = lambda typ: list(dict.fromkeys(jezyk(x) or "nieznany" for x in st if x.get("codec_type") == typ))
        obraz = next((x for x in st if x.get("codec_type") == "video" and not (x.get("disposition") or {}).get("attached_pic")), {})
        szer, wys = obraz.get("width") or 0, obraz.get("height") or 0
        with LOCK:
            w = DANE["pliki"].get(s)
            if w is None:
                continue
            obok = [x.suffixes[-2][1:].lower() for x in Path(s).parent.glob("*.srt")
                    if x.name.startswith(Path(s).stem + ".") and len(x.suffixes) > 1]
            w.update(audio=jez("audio"), subs=jez("subtitle"), minutes=round(float((o.get("format") or {}).get("duration") or 0) / 60))
            w["subs"] += [n for n in dict.fromkeys(JEZYKI.get(KODY.get(k, k)) for k in obok) if n and n not in w["subs"]]
            if szer:
                w["quality"] = next((q for q, a, b in (("2160p", 3000, 1700), ("1440p", 2200, 1300), ("1080p", 1700, 900),
                                                      ("720p", 1100, 650), ("576p", 0, 540)) if szer >= a and a or wys >= b), "480p")
        if nr % 25 == 24:
            zapisz()


# ---------- przegląd folderów ----------
def foldery(obecne):
    """Foldery biblioteki: te z ustawień i wszystkie, do których aplikacja wcześniej pobierała."""
    with LOCK:
        for f in obecne:
            if f and f not in DANE["foldery"]:
                DANE["foldery"].append(f)
        return list(DANE["foldery"])


def zmien_folder(folder, dodaj_go):
    with LOCK:
        DANE["foldery"] = [f for f in DANE["foldery"] if f != folder] + [folder] * dodaj_go
        zapisz()


def pod(sciezka, folder):
    try:
        return os.path.commonpath([os.path.normcase(sciezka), os.path.normcase(folder)]) == os.path.normcase(os.path.normpath(folder))
    except ValueError:      # inny dysk
        return False


def przeglad(foldery):
    """Cały przegląd: pliki, numery, opisy, ścieżki. Folder z odłączonego dysku nie znika z biblioteki."""
    STAN["krok"] = "przeglądam foldery"
    foldery = [str(f) for f in foldery]
    dostepne = [f for f in foldery if os.path.isdir(f)]
    sa = set()
    for p in napisy.pliki_wideo(dostepne):
        try:
            opis_pliku(p)
            sa.add(str(p))
        except OSError:
            pass
    with LOCK:
        for s in list(DANE["pliki"]):
            if s in sa:
                continue
            if not any(pod(s, f) for f in foldery) or any(pod(s, f) for f in dostepne) and not os.path.exists(s):
                del DANE["pliki"][s]
                zapomnij_zostawiony(s)
                if not os.path.exists(s) and any(pod(s, f) for f in dostepne):
                    DANE["pobrane"].pop(s, None)
        zapisz()
    uzupelnij_opisy()
    zapisz()
    zbadaj_pliki()
    zapisz()


def odswiez(ktore, wymus=False):
    """Uruchamia przegląd w tle. ktore: funkcja, żeby powtórka widziała aktualne ustawienia."""
    with LOCK:
        if STAN["trwa"]:
            STAN["jeszcze_raz"] = STAN["jeszcze_raz"] or wymus
            return
        if not wymus and time.time() - STAN["czas"] < 300:
            return
        STAN["trwa"] = True

    def praca():
        while True:
            STAN["jeszcze_raz"] = False
            try:
                with SKAN:
                    przeglad(ktore())
                try:
                    anime.mapa()        # po niej spis() poznaje anime
                except anime.BladAnime:
                    pass
            except Exception as e:
                STAN["blad"] = f"Przegląd biblioteki się nie udał: {type(e).__name__}"
                print("Biblioteka:", type(e).__name__, e)
            with LOCK:
                STAN["czas"] = time.time()
                if not STAN["jeszcze_raz"]:
                    STAN.update(trwa=False, krok="")
                    return
    threading.Thread(target=praca, daemon=True).start()


# ---------- dane dla strony ----------
def grupy():
    """Pliki zebrane w filmy i seriale. Serial z dwóch folderów jest jedną pozycją, jeśli ma ten sam numer."""
    g = {}
    for s, w in DANE["pliki"].items():
        vid = numer(w)
        g.setdefault(vid and f"{w['kind']}|{vid}" or klucz(w["kind"], w["title"], w["year"]), []).append((s, w))
    return g


def spis():
    with LOCK:
        out = []
        for k, pliki in grupy().items():
            w = pliki[0][1]
            vid = numer(w)
            o = DANE["opisy"].get(vid) or {}
            odc = {miejsce(x) for _, x in pliki}
            out.append({"key": k, "id": vid, "kind": w["kind"], "name": o.get("name") or w["title"], "year": o.get("year") or w["year"],
                        "poster": o.get("poster", ""), "rating": o.get("rating", ""), "genres": o.get("genres", []),
                        "size": sum(x["size"] for _, x in pliki), "added": max(x["added"] for _, x in pliki),
                        "anime": anime.to_anime(vid or "", o.get("genres", [])), "have": len(odc) if w["kind"] == "series" else 1,
                        "eps": sorted(o for o in odc if None not in o) if w["kind"] == "series" else []})
        return {"items": out, "busy": STAN["trwa"], "step": STAN["krok"], "error": STAN["blad"]}


def policz(odcinki):
    """Ile sezonów i odcinków już wyszło, bez odcinków specjalnych -> (sezony, odcinki)"""
    wyszly = [s for s, _, _, kiedy in odcinki or [] if s > 0 and kiedy and kiedy <= time.strftime("%Y-%m-%d")]
    return len(set(wyszly)), len(wyszly)


def rodzaj_wpisu(w):
    vid = numer(w) or ""
    return "anime" if anime.to_anime(vid, (DANE["opisy"].get(vid) or {}).get("genres", [])) else "serial" if w["kind"] == "series" else "film"


def rodzaj(sciezka):
    """-> „film”, „serial” albo „anime”, tak jak dzieli je Biblioteka (film anime to też anime)"""
    with LOCK:
        w = DANE["pliki"].get(sciezka)
        return rodzaj_wpisu(w) if w else "film"


def jezyki_dzwieku():
    """Języki dźwięku, które naprawdę są w plikach -> {rodzaj: [{"code", "name", "count"}]}, od najczęstszych"""
    kody, ile = {n: k for k, n in JEZYKI.items()}, {"film": Counter(), "serial": Counter(), "anime": Counter()}
    with LOCK:
        for w in DANE["pliki"].values():
            ile[rodzaj_wpisu(w)].update({n for n in w.get("audio") or [] if n not in ("nieznany", "mul", "mis", "zxx")})
    return {r: [{"code": kody.get(n, n), "name": n, "count": x} for n, x in sorted(c.items(), key=lambda p: (-p[1], p[0]))] for r, c in ile.items()}


def do_rekomendacji():
    """Pobrane tytuły z tym, co potrzebne do rekomendacji. files: (ścieżka, sezon, odcinek), przy filmach od największego."""
    with LOCK:
        out = []
        for k, pliki in grupy().items():
            w, serial = pliki[0][1], pliki[0][1]["kind"] == "series"
            o = DANE["opisy"].get(numer(w)) or {}
            m = re.search(r"\d+", o.get("runtime", ""))
            files = [(s, *miejsce(x)) for s, x in sorted(pliki, key=lambda p: (miejsce(p[1])[0] or 999, miejsce(p[1])[1] or 0) if serial else -p[1]["size"])]
            out.append({"key": k, "id": numer(w), "kind": w["kind"], "name": o.get("name") or w["title"], "year": o.get("year") or w["year"],
                        "poster": o.get("poster", ""), "rating": o.get("rating", ""), "genres": o.get("genres", []), "director": o.get("director", []),
                        "country": o.get("country", ""), **dict(zip(("seasons", "episodes"), policz(o.get("episodes")))),
                        "minutes": (0 if serial else max((x.get("minutes") or 0 for _, x in pliki), default=0)) or (int(m[0]) if m else 0),
                        "added": max(x["added"] for _, x in pliki), "files": files})
        return out


def sciezki(k):
    with LOCK:
        return [s for s, _ in grupy().get(k) or []]


def pozycja(k):
    polskie = bool(klucz_tmdb())
    with LOCK:
        pliki = grupy().get(k)
        if not pliki:
            return None
        w = pliki[0][1]
        vid = numer(w)
        o = DANE["opisy"].get(vid) or {}
        out = {**{x: o.get(x, "") for x in ("poster", "background", "description", "runtime", "rating")},
               **{x: o.get(x, []) for x in ("genres", "cast", "director")},
               "key": k, "id": vid, "kind": w["kind"], "name": o.get("name") or w["title"], "year": o.get("year") or w["year"],
               "guess": w["title"], "files": [], "missing": [], "count": policz(o.get("episodes"))}
        if polskie:
            out["description"] = (DANE["polskie"].get(vid) or {}).get("tekst") or out["description"]
        dzis, sa, tytuly = time.strftime("%Y-%m-%d"), set(), {(s, e): n for s, e, n, _ in o.get("episodes", [])}
        gdzie = {s: miejsce(x) for s, x in pliki}
        for s, x in sorted(pliki, key=lambda p: (gdzie[p[0]][0] == 0, gdzie[p[0]][0] or 0, gdzie[p[0]][1] or 0, p[0])):
            sezon, nr = gdzie[s]
            sa.add((sezon, nr))
            out["files"].append({"path": s, "name": Path(s).name, "size": x["size"], "quality": x["quality"], "season": sezon,
                                 "episode": nr, "title": tytuly.get((sezon, nr), ""),
                                 "audio": x.get("audio"), "subs": x.get("subs"), "minutes": x.get("minutes") or 0,
                                 "there": os.path.exists(s)})
        # brakujące liczymy tylko w sezonach, z których coś już jest; reszta to po prostu niepobrane sezony
        sezony = {s for s, _ in sa}
        out["missing"] = [{"season": s, "episode": e, "title": n} for s, e, n, kiedy in o.get("episodes", [])
                          if s in sezony and (s, e) not in sa and kiedy and kiedy <= dzis]
        out["other"] = sorted({s for s, *_ , kiedy in o.get("episodes", []) if s and s not in sezony and kiedy and kiedy <= dzis})
        return out


def popraw(k, vid):
    """Użytkownik wskazał właściwy tytuł. Pusty numer = zostaw bez dopasowania. -> nowy klucz pozycji"""
    with LOCK:
        pliki = grupy().get(k)
        if not pliki:
            return None
        kind = pliki[0][1]["kind"]
        for _, w in pliki:
            DANE["numery"][klucz(w["kind"], w["title"], w["year"])] = {"id": vid, "czas": time.time(), "reczne": True}
    if vid and vid not in DANE["opisy"]:
        o = pobierz_opis(kind, vid)
        if o:
            with LOCK:
                DANE["opisy"][vid] = o
    if vid and vid not in DANE["polskie"] and klucz_tmdb():
        try:
            pobierz_polski(klucz_tmdb(), kind, vid)
        except tmdb.BladTMDB:       # zostaje opis angielski, a następny przegląd spróbuje ponownie
            pass
    zapisz()
    vid = anime.glowny(vid) if kind == "series" else vid
    return f"{kind}|{vid}" if vid else klucz(kind, pliki[0][1]["title"], pliki[0][1]["year"])


# ---------- sprzątanie obejrzanych ----------
def zapomnij_zostawiony(sciezka):
    if sciezka in DANE["zostaw"]:
        DANE["zostaw"].remove(sciezka)


def zostaw(sciezki):
    """Tych plików nie proponujemy więcej do usunięcia. None = proponuj znowu wszystkie."""
    with LOCK:
        DANE["zostaw"] = [] if sciezki is None else sorted({*DANE["zostaw"], *(s for s in sciezki if s in DANE["pliki"])})
        zapisz()


def do_sprawdzenia():
    """-> {ścieżka: co to jest}, tylko pliki, które teraz widać na dysku"""
    with LOCK:
        pliki = {s: {**{k: w[k] for k in ("kind", "title", "year", "season", "episode", "added")}, "id": numer(w)}
                 for s, w in DANE["pliki"].items()}
    return {s: w for s, w in pliki.items() if os.path.exists(s)}


def do_usuniecia(obejrzane):
    """Obejrzane pliki zebrane w filmy i sezony, od największych. obejrzane = {ścieżka: data}"""
    with LOCK:
        wynik, zostawione = [], 0
        for k, pliki in grupy().items():
            o = DANE["opisy"].get(numer(pliki[0][1])) or {}
            for sezon in sorted({miejsce(w)[0] for _, w in pliki}, key=lambda s: s or 0):
                razem = [(s, w) for s, w in pliki if miejsce(w)[0] == sezon]
                moje = [(s, w) for s, w in razem if s in obejrzane]
                zostawione += sum(s in DANE["zostaw"] for s, _ in moje)
                moje = sorted(((s, w) for s, w in moje if s not in DANE["zostaw"]), key=lambda p: (miejsce(p[1])[1] or 0, p[0]))
                if moje:
                    wynik.append({"key": k, "kind": moje[0][1]["kind"], "name": o.get("name") or moje[0][1]["title"],
                                  "year": o.get("year") or moje[0][1]["year"], "poster": o.get("poster", ""), "season": sezon,
                                  "episodes": sorted({miejsce(w)[1] for _, w in moje if w["episode"] is not None}),
                                  "total": len({miejsce(w)[1] for _, w in razem}), "size": sum(w["size"] for _, w in moje),
                                  "last": max(obejrzane[s] for s, _ in moje),
                                  "files": [{"path": s, "size": w["size"], "there": True} for s, w in moje]})
        return {"items": sorted(wynik, key=lambda x: -x["size"]), "kept": zostawione}


class OperacjaNaPliku(ctypes.Structure):       # SHFILEOPSTRUCTW
    _fields_ = [("okno", ctypes.c_void_p), ("co", ctypes.c_uint), ("skad", ctypes.c_wchar_p), ("dokad", ctypes.c_wchar_p),
                ("flagi", ctypes.c_ushort), ("przerwano", ctypes.c_int), ("nazwy", ctypes.c_void_p), ("tytul", ctypes.c_wchar_p)]


def do_kosza(p):
    """Przenosi plik do Kosza. Na dysku bez Kosza (pendrive, sieć) system usuwa go od razu."""
    if os.name == "nt":
        op = OperacjaNaPliku(co=3, skad=str(p) + "\0", flagi=0x0040 | 0x0010 | 0x0004 | 0x0400)    # Kosz, bez pytań i okien
        ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    elif sys.platform == "darwin":
        subprocess.run(["osascript", "-e", "on run argv", "-e", 'tell application "Finder" to delete (POSIX file (item 1 of argv) as alias)',
                        "-e", "end run", str(p)], capture_output=True, timeout=60)
    else:
        os.remove(p)
    if os.path.exists(p):
        raise OSError("plik jest zajęty albo chroniony")


def usun(sciezka):
    """Usuwa film z dysku i z biblioteki, razem z jego napisami i pustym folderem. False = pliku nie widać."""
    p = Path(sciezka)
    if not zna(sciezka) or p.suffix.lower() not in napisy.WIDEO or not p.is_file():
        return False
    for proba in range(4):
        try:
            do_kosza(p)
            break
        except OSError:
            if proba == 3:
                raise
            time.sleep(0.5)     # plik mógł być akurat sprawdzany
    with LOCK:
        DANE["pliki"].pop(sciezka, None)
        DANE["pobrane"].pop(sciezka, None)
        zapomnij_zostawiony(sciezka)
        korzenie = {os.path.normcase(os.path.normpath(f)) for f in DANE["foldery"]}
        zapisz()
    try:
        reszta = [x for x in p.parent.iterdir() if x.is_file()]
        if not any(x.stem == p.stem and x.suffix.lower() in napisy.WIDEO for x in reszta):
            for x in reszta:
                if x.name.startswith(p.stem + ".") and x.suffix.lower() in OBOK:
                    do_kosza(x)
        f = p.parent
        while any(pod(str(f), k) for k in korzenie) and os.path.normcase(str(f)) not in korzenie:
            f.rmdir()           # usuwa tylko pusty folder
            f = f.parent
    except OSError:
        pass
    return True


def zna(sciezka):
    with LOCK:
        return sciezka in DANE["pliki"]


def pokaz(sciezka, w_folderze=False):
    """Otwiera plik wideo w domyślnym odtwarzaczu albo zaznacza go w folderze."""
    if Path(sciezka).suffix.lower() not in napisy.WIDEO or not os.path.isfile(sciezka):
        return False
    odslon(sciezka, w_folderze)
    return True


def odslon(sciezka, w_folderze):
    if os.name == "nt":
        if w_folderze:
            subprocess.Popen(f'explorer /select,"{sciezka}"')
        else:
            os.startfile(sciezka)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", *(["-R"] if w_folderze else []), sciezka])
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(sciezka) if w_folderze else sciezka])
