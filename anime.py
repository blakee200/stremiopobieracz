"""Anime: wyszukiwanie po japońsku, angielsku i w romaji oraz opisy z AniList (bez konta i klucza).

AniList ma osobny wpis na każdy sezon, a Stremio jeden numer IMDb na cały serial. Łączy je lista Fribb/anime-lists.
Anime bez numeru IMDb dostaje numer Kitsu (kitsu:123), który rozumie część dodatków, np. Torrentio.
"""
import html
import json
import os
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

import wydajnosc

ANILIST = os.environ.get("PICKER_ANILIST", "https://graphql.anilist.co")
ANIZIP = os.environ.get("PICKER_ANIZIP", "https://api.ani.zip")
LISTA = os.environ.get("PICKER_ANIME_LISTA", "https://raw.githubusercontent.com/Fribb/anime-lists/master/anime-list-mini.json")
KITSU = re.compile(r"kitsu:\d+")
SWIEZA = 3 * 86400          # nowe anime dochodzą do listy na bieżąco
LOCK = threading.RLock()
STAN = {"plik": None, "czas": 0.0, "proba": 0.0, "przerwa": 0.0}
MAPA = {}       # numer AniList -> [imdb, kitsu, sezon, przesunięcie odcinków, rodzaj]
ZNANE = {"czas": 0.0, "imdb": set()}        # numery IMDb z tej listy
POLA = """id format episodes duration averageScore popularity description(asHtml: false) genres synonyms bannerImage
 title { romaji english native } coverImage { extraLarge } startDate { year month day }
 nextAiringEpisode { episode airingAt }
 relations { edges { relationType node { id format title { romaji english native } } } }"""
CIAGLE = ("TV", "TV_SHORT", "ONA")      # sezonem serialu może być tylko to, a nie film albo dodatek
# „kitsu:…” -> [numer całego serialu albo "", sezon, przesunięcie odcinków, czy Cinemeta ma ten sezon, czas]
SERIE = {}
WERSJA = [0]    # rośnie po każdej zmianie w SERIE
WPISY = {}      # numer AniList -> wpis poprzedniego sezonu
katalog_nazwa = lambda vid: ""                  # aplikacja podstawia tu nazwę całego serialu
katalog_seriali = lambda kind, imdb: None       # biblioteka podstawia tu opisy z Cinemeta


class BladAnime(Exception):
    """Błąd z komunikatem dla użytkownika."""


def otworz(plik):
    with LOCK:
        STAN.update(plik=Path(plik), czas=0.0, proba=0.0, przerwa=0.0)
        MAPA.clear()
        SERIE.clear()
        WPISY.clear()
        try:
            d = json.loads(plik_serii().read_text("utf-8"))
            SERIE.update({k: v for k, v in d.items() if KITSU.fullmatch(k) and isinstance(v, list) and len(v) == 5})
        except (OSError, ValueError, AttributeError):
            pass
        NOWE.clear()
        BRAK.clear()
        try:
            NOWE.update({int(k): v for k, v in json.loads(plik_nowych().read_text("utf-8")).items() if isinstance(v, list) and len(v) == 2})
        except (OSError, ValueError, AttributeError):
            pass


def plik_serii():
    return STAN["plik"].with_name("anime-sezony.json")


# ---------- źródła ----------
def pytaj(zapytanie, token="", **zmienne):
    if time.time() < STAN["przerwa"]:
        raise BladAnime("Baza anime (AniList) ma chwilowo za dużo zapytań. Spróbuj ponownie za minutę.")
    r = urllib.request.Request(ANILIST, json.dumps({"query": zapytanie, "variables": zmienne}).encode(),
                               {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "StremioPicker"})
    if token:
        r.add_unredirected_header("Authorization", "Bearer " + token)
    try:
        with wydajnosc.siec("AniList"), urllib.request.urlopen(r, timeout=20) as o:
            dane = json.loads(o.read(10_000_000).decode("utf-8")).get("data")
    except urllib.error.HTTPError as e:
        if e.code == 404:       # tak AniList mówi, że nie ma takiego wpisu
            return {}
        if token and e.code in (400, 401, 403):
            raise BladAnime("AniList odrzucił logowanie. Zaloguj się ponownie w Ustawieniach, w „Obejrzane”.") from None
        if e.code == 429:
            czekaj = str(e.headers.get("Retry-After") or "")
            STAN["przerwa"] = time.time() + (min(int(czekaj), 300) if czekaj.isdigit() else 60)
            raise BladAnime("Baza anime (AniList) ma chwilowo za dużo zapytań. Spróbuj ponownie za minutę.") from None
        raise BladAnime(f"Baza anime (AniList) odpowiedziała błędem {e.code}. Spróbuj później albo szukaj jako Film lub Serial.") from None
    except (OSError, ValueError, AttributeError):
        raise BladAnime("Baza anime (AniList) nie odpowiada. Spróbuj później albo szukaj jako Film lub Serial.") from None
    return dane or {}


def skroc(lista):
    """Z listy zostaje tylko to, co potrzebne. Pierwszy wpis danego numeru wygrywa."""
    out = {}
    for x in lista:
        imdb = x.get("imdb_id") or ""
        imdb = str((imdb[0] if imdb else "") if isinstance(imdb, list) else imdb)
        if x.get("anilist_id") and (x.get("kitsu_id") or imdb):
            sezon, od = (x.get(k) if isinstance(x.get(k), dict) else {} for k in ("season", "episode_offset"))
            skad = "tvdb" if "tvdb" in sezon else "tmdb"        # Cinemeta liczy sezony tak jak TVDB
            sezon, od = sezon.get(skad), od.get(skad)
            out.setdefault(int(x["anilist_id"]), [imdb if re.fullmatch(r"tt\d{5,10}", imdb) else "", int(x.get("kitsu_id") or 0),
                                                  sezon if isinstance(sezon, int) else 1, od if isinstance(od, int) else 0,
                                                  str(x.get("type") or "")])
    return out


def mapa():
    """Lista numerów z dysku, odświeżana co kilka dni. Bez internetu wystarcza stara."""
    global MAPA
    with LOCK:
        if not MAPA:
            try:
                d = json.loads(STAN["plik"].read_text("utf-8"))
                MAPA = z_nowymi({int(k): v for k, v in d["mapa"].items()})
                STAN["czas"] = float(d["czas"])
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                pass
        teraz = time.time()
        if MAPA and (0 <= teraz - STAN["czas"] < SWIEZA or teraz - STAN["proba"] < 3600):
            return MAPA
        STAN["proba"] = teraz
        try:
            with wydajnosc.siec("Lista anime (GitHub)"), urllib.request.urlopen(urllib.request.Request(LISTA, headers={"User-Agent": "StremioPicker"}), timeout=40) as o:
                nowa = skroc(json.loads(o.read(60_000_000).decode("utf-8")))
            if not nowa:
                raise ValueError("pusta lista")
        except (OSError, ValueError, AttributeError, TypeError):
            if MAPA:
                return MAPA
            raise BladAnime("Nie udało się pobrać listy anime z GitHuba. Sprawdź internet i spróbuj ponownie.") from None
        MAPA = z_nowymi(nowa)
        STAN["czas"] = teraz
        try:
            STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
            tmp = STAN["plik"].with_suffix(".tmp")
            tmp.write_text(json.dumps({"czas": teraz, "mapa": MAPA}), "utf-8")
            os.replace(tmp, STAN["plik"])
        except OSError:
            pass
        return MAPA


def na_liscie(vid):
    """Czy numer jest na liście anime. Pobiera ją, gdy jeszcze jej nie ma, ale po nieudanej próbie nie częściej niż co 10 minut."""
    if KITSU.fullmatch(vid):
        return True
    if not MAPA and time.time() - STAN["proba"] < 600:
        raise BladAnime("Lista anime jest chwilowo niedostępna.")
    mapa()
    return to_anime(vid, ())


def to_anime(vid, gatunki):
    """Czy tytuł jest anime. Nic nie pobiera, więc przed wczytaniem listy mapa() zna tylko oczywiste przypadki."""
    if KITSU.fullmatch(vid) or "Anime" in gatunki:
        return True
    if ZNANE["czas"] != STAN["czas"]:
        ZNANE.update(czas=STAN["czas"], imdb={v[0] for v in list(MAPA.values()) if v[0]})
    # wersje aktorskie bywają pod tym samym numerem, a te nie są animacją
    return vid in ZNANE["imdb"] and (not gatunki or "Animation" in gatunki)


def sezony(imdb):
    """Sezony, które mają na liście własny wpis. Wieloletnie serie, np. One Piece, mają jeden na wszystko."""
    return sorted({v[2] for v in mapa().values() if v[0] == imdb and v[2]})


# ---------- wpis z AniList ----------
def uprosc(t):
    """Do porównywania tytułów: bez wielkości liter, znaków i kresek nad literami (ō = o), ale z japońskim pismem."""
    t = unicodedata.normalize("NFKD", str(t or "")).casefold()
    return "".join(z for z in unicodedata.normalize("NFC", re.sub("[\u0300-\u036f]", "", t)) if z.isalnum())


def tytuly(m):
    t = m.get("title") or {}
    return [x for x in (t.get("english"), t.get("romaji"), t.get("native"), *(m.get("synonyms") or [])) if x]


def film(m):
    return m.get("format") == "MOVIE"


def dzien(sekundy):
    return datetime.fromtimestamp(sekundy, timezone.utc).strftime("%Y-%m-%d")


def odcinki(m):
    """[[sezon, odcinek, tytuł, data]]. AniList nie ma tytułów odcinków, a daty zna tylko dla części."""
    d, nast = m.get("startDate") or {}, m.get("nextAiringEpisode") or {}
    premiera = f"{d['year']}-{d.get('month') or 1:02d}-{d.get('day') or 1:02d}" if d.get("year") else ""
    daty = {x["episode"]: dzien(x["airingAt"]) for x in (m.get("airingSchedule") or {}).get("nodes") or []}
    if nast:
        daty[nast["episode"]] = dzien(nast["airingAt"])
    ile = max(m.get("episodes") or 0, nast.get("episode") or 0)
    out = []
    for n in range(1, ile + 1):
        # odcinki po następnym jeszcze nie wyszły, nawet gdy nie znamy ich dat
        zapas = dzien(nast["airingAt"] + (n - nast["episode"]) * 7 * 86400) if nast and n > nast["episode"] else premiera
        out.append([1, n, f"Odcinek {n}", daty.get(n) or zapas])
    return out


def czysty_opis(m):
    t = re.sub(r"(?i)<br\s*/?>", "\n", str(m.get("description") or ""))
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    t = re.sub(r"(?is)\n\s*(?:\(source:.*?\)|\[written by .*?\]|notes?:.*)", "", "\n" + t)
    return re.sub(r"\s+", " ", t).strip()


def na_opis(m):
    """Wpis w takim samym kształcie, w jakim biblioteka trzyma opisy z Cinemeta."""
    return {"kind": "movie" if film(m) else "series", "name": (tytuly(m) or ["?"])[0], "year": str((m.get("startDate") or {}).get("year") or ""),
            "poster": (m.get("coverImage") or {}).get("extraLarge") or "", "background": m.get("bannerImage") or "",
            "description": czysty_opis(m), "genres": ["Anime", *(m.get("genres") or [])][:8], "cast": [], "director": [],
            "runtime": f"{m['duration']} min" if m.get("duration") else "",
            "rating": f"{m['averageScore'] / 10:.1f}" if m.get("averageScore") else "",
            "episodes": [] if film(m) else odcinki(m), "czas": time.time()}


def opis(vid):
    """Opis po numerze kitsu:… albo tt…; None, gdy tego anime nie ma na liście."""
    lista = mapa()
    if KITSU.fullmatch(vid):
        nr = next((k for k, v in lista.items() if v[1] == int(vid[6:])), None)
    else:       # pierwszy sezon opisuje cały serial
        sezony = sorted((v[2] or 99, v[3], k) for k, v in lista.items() if v[0] == vid)
        nr = sezony[0][2] if sezony else None
    if nr is None:
        return None
    m = pytaj("query($id: Int) { Media(id: $id, type: ANIME) { " + POLA + " airingSchedule(perPage: 50) { nodes { episode airingAt } } } }",
              id=nr).get("Media")
    return na_opis(m) if m else None


def opis_glowny(vid):
    m = wpis(next(k for k, v in mapa().items() if v[1] == int(vid[6:])))
    return na_opis(m) if m else None


def szczegoly(vid):
    """Tytuły, opisy i kadry odcinków, których nie ma AniList: {odcinek: {...}}. To dodatek, więc bez niego zwraca {}."""
    r = urllib.request.Request(f"{ANIZIP}/mappings?kitsu_id={int(vid[6:])}", headers={"Accept": "application/json", "User-Agent": "StremioPicker"})
    try:
        with wydajnosc.siec("ani.zip"), urllib.request.urlopen(r, timeout=8) as o:
            lista = json.loads(o.read(10_000_000).decode("utf-8")).get("episodes") or {}
        out = {}
        for n, x in lista.items():
            if n.isdigit():     # odcinki specjalne mają numery typu „S1”
                tytul = (x.get("title") or {}).get("en")
                out[int(n)] = {"overview": str(x.get("overview") or "").strip(), "thumb": str(x.get("image") or ""),
                               **({"name": tytul.replace("`", "'")} if tytul else {})}
        return out
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


# ---------- kalendarz ----------
PORY = ("WINTER", "SPRING", "SUMMER", "FALL")
SEZONY = {}         # (pora, rok) -> (czas, lista)
NOWE = {}           # świeże anime spoza listy z GitHuba: numer AniList -> [numer Kitsu, rodzaj]; zostaje na dysku
BRAK = {}           # numer AniList, którego nie zna też Kitsu -> kiedy sprawdzono
KITSU_API = os.environ.get("PICKER_KITSU", "https://kitsu.io/api/edge")


def emisje(vid):
    """Godziny emisji w Japonii: {(sezon, odcinek): sekundy} w numeracji całego serialu."""
    lista = mapa()
    po_kitsu = {v[1]: k for k, v in lista.items() if v[1]}
    wpisy = {}      # numer AniList -> (sezon, przesunięcie)
    if KITSU.fullmatch(vid):
        if int(vid[6:]) in po_kitsu:
            wpisy[po_kitsu[int(vid[6:])]] = 1, 0
    else:
        wpisy = {k: (v[2] or 1, v[3]) for k, v in lista.items() if v[0] == vid}
    with LOCK:
        reszta = [(k, w[1], w[2]) for k, w in SERIE.items() if w[0] == vid]
    for kitsu, sezon, od in reszta:     # sezony bez własnego numeru IMDb, także te, które Cinemeta już ma
        if int(kitsu[6:]) in po_kitsu:
            wpisy.setdefault(po_kitsu[int(kitsu[6:])], (sezon, od))
    if not wpisy:
        return {}
    # w długiej serii pierwsza strona to dawne odcinki, dlatego najbliższe są osobno
    d = pytaj("query($ids: [Int]) { Page(perPage: 50) { media(id_in: $ids, type: ANIME) { id format bylo: airingSchedule(perPage: 50) "
              "{ nodes { episode airingAt } } bedzie: airingSchedule(notYetAired: true, perPage: 50) { nodes { episode airingAt } } } } }",
              ids=sorted(wpisy, reverse=True)[:50])
    return {(wpisy[m["id"]][0], x["episode"] + wpisy[m["id"]][1]): x["airingAt"] for m in (d.get("Page") or {}).get("media") or []
            if m.get("format") != "MOVIE" for pole in ("bylo", "bedzie") for x in (m.get(pole) or {}).get("nodes") or []}


def sezon(pora, rok):
    """Wszystkie anime z sezonu, od najpopularniejszych. Nie łączy ich z Cinemeta, bo to setki zapytań; robi to po_anilist."""
    if pora not in PORY or not 1950 <= rok <= 2100:
        raise ValueError("nieznany sezon")
    czas, out = SEZONY.get((pora, rok), (0, None))
    if out is not None and 0 <= time.time() - czas < 3 * 3600:
        return out
    wpisy = {}
    for strona in range(1, 9):
        d = pytaj("query($p: Int, $s: MediaSeason, $r: Int) { Page(page: $p, perPage: 50) { pageInfo { hasNextPage } "
                  "media(season: $s, seasonYear: $r, type: ANIME, isAdult: false, sort: POPULARITY_DESC) { popularity "
                  "pierwszy: airingSchedule(perPage: 1) { nodes { episode airingAt } } " + POLA + " } } }", p=strona, s=pora, r=rok).get("Page") or {}
        wpisy.update((m["id"], m) for m in d.get("media") or [] if m.get("format") != "MUSIC")
        if not (d.get("pageInfo") or {}).get("hasNextPage"):
            break
    out = []
    for m in wpisy.values():
        o, d, nast = na_opis({**m, "episodes": 0}), m.get("startDate") or {}, m.get("nextAiringEpisode") or {}
        pierwszy = next((x["airingAt"] for x in (m.get("pierwszy") or {}).get("nodes") or [] if x["episode"] == 1), None)
        out.append({"anilist": m["id"], "kind": o["kind"], "name": o["name"], "native": (m.get("title") or {}).get("native") or "",
                    "romaji": (m.get("title") or {}).get("romaji") or "", "poster": o["poster"], "description": o["description"],
                    "genres": o["genres"][1:], "rating": o["rating"], "popularity": m.get("popularity") or 0, "format": m.get("format") or "",
                    "episodes": m.get("episodes") or 0, "duration": m.get("duration") or 0, "at": pierwszy,
                    "date": "-".join(f"{d[k]:02d}" for k in ("year", "month", "day") if d.get(k)) if d.get("year") and (d.get("month") or not d.get("day")) else "",
                    "sequel": any(e["relationType"] == "PREQUEL" for e in (m.get("relations") or {}).get("edges") or []),
                    "next": {"episode": nast["episode"], "at": nast["airingAt"]} if nast else None})
    SEZONY[pora, rok] = time.time(), out
    return out


def numery(nr):
    """Pod jakimi numerami Kinomat może znać to anime. Bez sieci."""
    z = MAPA.get(nr) or ["", 0]
    kitsu = f"kitsu:{z[1]}" if z[1] else ""
    return [x for x in dict.fromkeys((z[0], kitsu and glowny(kitsu), kitsu)) if x]


def plik_nowych():
    return STAN["plik"].with_name("anime-nowe.json")


def miejsce(m):
    """Wpis z listy numerów. Świeżo zapowiedziane anime dochodzą do niej z opóźnieniem, więc wtedy pytamy Kitsu."""
    global MAPA
    z = mapa().get(m["id"])
    teraz = time.time()
    if z or teraz - BRAK.get(m["id"], 0) < 86400 or teraz < STAN.get("kitsu", 0):
        return z
    r = urllib.request.Request(f"{KITSU_API}/mappings?" + urllib.parse.urlencode(
        {"filter[externalSite]": "anilist/anime", "filter[externalId]": m["id"], "include": "item"}),
        headers={"Accept": "application/vnd.api+json", "User-Agent": "StremioPicker"})
    try:
        with wydajnosc.siec("Kitsu"), urllib.request.urlopen(r, timeout=8) as o:
            kitsu = next((int(x["id"]) for x in json.loads(o.read(5_000_000).decode("utf-8")).get("included") or [] if x.get("type") == "anime"), 0)
    except (OSError, ValueError, AttributeError, TypeError, KeyError):
        STAN["kitsu"] = teraz + 600
        return None
    if not kitsu:
        BRAK[m["id"]] = teraz
        return None
    with LOCK:
        NOWE[m["id"]] = [kitsu, m.get("format") or ""]
        MAPA = z_nowymi(MAPA)       # nowy słownik, bo inne wątki mogą właśnie przeglądać stary
        try:
            tmp = plik_nowych().with_suffix(".tmp")
            tmp.write_text(json.dumps(NOWE), "utf-8")
            os.replace(tmp, plik_nowych())
        except OSError:
            pass
        return MAPA[m["id"]]


def z_nowymi(lista):
    return {**{k: ["", v[0], 1, 0, v[1]] for k, v in NOWE.items()}, **lista}


def po_anilist(nr, katalog):
    """Numer AniList -> tytuł do otwarcia i obserwowania albo None, gdy nie znają go jeszcze bazy używane przez dodatki."""
    m = wpis(nr)
    p = polacz(m, katalog) if m else None
    if not p:
        return None
    return {"id": p["id"], "kind": p["kind"], "name": p["opis"]["name"], "year": p["opis"]["year"],
            "poster": p["opis"]["poster"] or na_opis(m)["poster"], "season": p["season"] or 1}


# ---------- kolejne sezony ----------
# Nowe sezony często nie mają jeszcze numeru IMDb, tylko własny numer Kitsu. Bez tego każdy byłby osobnym serialem.
def rdzen(t):
    """Tytuł bez oznaczenia sezonu i części"""
    t = re.sub(r"(?i)[\s:,-]*\b(?:(?:part|cour)\s*\d+|\d+(?:st|nd|rd|th)\s+(?:cour|part)|(?:the\s+)?final season)\b.*$", "", t)
    t = re.sub(r"(?i)[\s:,-]*(?:\b\d+(?:st|nd|rd|th)\s+season\b|\bseason\s*\d+\b|\bS\d{1,2}\b|第\s*\d+\s*期).*$", "", t)
    return re.sub(r"\s+(?:\d{1,2}|II|III|IV|V|VI)$", "", t).strip() or t


def podobne(a, b):
    """Czy to ten sam serial. Kontynuacja pod zupełnie innym tytułem zostaje osobno."""
    for x in {uprosc(rdzen(t)) for t in tytuly(a)}:
        for y in {uprosc(rdzen(t)) for t in tytuly(b)}:
            n = len(os.path.commonprefix([x, y]))
            if n >= max(4 if x.isascii() else 2, .6 * min(len(x), len(y))):
                return True
    return False


def numer_w_tytule(m):
    """-> (sezon z tytułu albo None, czy to dalsza część tego samego sezonu)"""
    glowne = [t for t in (m.get("title") or {}).values() if t]
    czesc = any(re.search(r"(?i)\b(?:part|cour)\s*[2-9]|\b[2-9](?:nd|rd|th)\s+(?:cour|part)\b", t) for t in glowne)
    for wzor in (r"(?i)\b(\d{1,2})(?:st|nd|rd|th)\s+season\b", r"(?i)\bseason\s*(\d{1,2})\b", r"第\s*(\d{1,2})\s*期", r"\bS(\d{1,2})\b",
                 r"\s([2-9])$"):
        for t in glowne:
            x = re.search(wzor, re.sub(r"(?i)[\s:,-]+(?:part|cour)\s*\d.*$", "", t))
            if x and int(x[1]) > 0:
                return int(x[1]), czesc
    return None, czesc


def wpis(nr):
    if nr not in WPISY:
        WPISY[nr] = pytaj("query($id: Int) { Media(id: $id, type: ANIME) { " + POLA + " } }", id=nr).get("Media") or {}
    return WPISY[nr]


def poprzedni(m):
    """Poprzedni sezon. Film między sezonami tylko przeskakujemy."""
    x, byly = m, {m["id"]}
    for _ in range(4):
        wczesniej = [e["node"] for e in (x.get("relations") or {}).get("edges") or [] if e["relationType"] == "PREQUEL" and e["node"]["id"] not in byly]
        ciagle = [n for n in wczesniej if n.get("format") in CIAGLE]
        if ciagle:
            return next((n for n in ciagle if podobne(m, n)), None)
        if not wczesniej:
            return None
        byly.add(wczesniej[0]["id"])
        x = wpis(wczesniej[0]["id"])
    return None


def dni(a, b):
    try:
        return abs((date.fromisoformat(a) - date.fromisoformat(b)).days)
    except ValueError:
        return 9999


def ustal_sezon(m):
    """-> (numer serialu, sezon, przesunięcie, czy Cinemeta go ma) albo None, gdy to pierwszy sezon"""
    lista, dalsze, x, korzen, znane = mapa(), [m], m, None, []
    while len(dalsze) < 15:
        n = poprzedni(x)
        if not n or n["id"] in {d["id"] for d in dalsze}:
            break
        z, x = lista.get(n["id"]), wpis(n["id"])
        if not x:
            break
        if z and z[0]:
            o = katalog_seriali("series", z[0])
            if o and o["episodes"]:
                korzen, znane, sezon, ile = z[0], o["episodes"], z[2] or 1, z[3] + (x.get("episodes") or 0)
                break
        dalsze.append(x)
    if not korzen:
        pierwszy = dalsze.pop()
        z = lista.get(pierwszy["id"])
        if not dalsze or not z or not z[1]:
            return None
        korzen, sezon, ile = f"kitsu:{z[1]}", 1, pierwszy.get("episodes") or 0
    od = 0
    for x in reversed(dalsze):
        nr, czesc = numer_w_tytule(x)
        if czesc and ile and nr in (None, sezon):
            od = ile
        else:
            sezon, od, ile = nr if nr and nr > sezon else sezon + 1, 0, 0
        ile += x.get("episodes") or 0
    d = m.get("startDate") or {}
    start = f"{d['year']}-{d['month']:02d}-{d['day']:02d}" if d.get("year") and d.get("month") and d.get("day") else ""
    # data premiery wskazuje miejsce w Cinemeta pewniej niż liczenie sezonów
    pasuje = min(((dni(kiedy, start), s, e) for s, e, _, kiedy in znane if s > 0 and dni(kiedy, start) <= 2), default=None)
    if pasuje:
        return korzen, pasuje[1], pasuje[2] - 1, True
    moj = [(e, kiedy) for s, e, _, kiedy in znane if s == sezon]
    if moj and od:
        od = max(od, max(e for e, _ in moj))
    elif moj:
        if all(not kiedy or dni(kiedy, start) <= 60 for _, kiedy in moj):
            return korzen, sezon, 0, True
        sezon = max(s for s, *_ in znane) + 1
    # krótkie dodatki internetowe też mają „poprzednika”, a nie są kolejnym sezonem
    if m.get("episodes") == 1 or m.get("format") == "ONA" and numer_w_tytule(m) == (None, False):
        return None
    return korzen, sezon, od, False


def seria(m):
    """Miejsce anime z numerem Kitsu w całym serialu: wpis z SERIE albo None. Bez odpowiedzi AniList zostaje to, co już wiadomo."""
    z = mapa().get(m["id"])
    if not z or not z[1] or m.get("format") not in CIAGLE:
        return None
    vid = f"kitsu:{z[1]}"
    stare = SERIE.get(vid)
    if not stare or not stare[3] and not 0 <= time.time() - stare[4] < SWIEZA:
        try:
            nowe = ustal_sezon(m)
        except (BladAnime, OSError, ValueError, TypeError, KeyError, AttributeError):
            return stare if stare and stare[0] else None
        # numer sezonu jest już w nazwach pobranych plików, więc zmienia go tylko Cinemeta
        w = [*nowe, time.time()] if nowe and (nowe[3] or not stare or not stare[0]) else [*(stare or ["", 0, 0, False])[:4], time.time()]
        with LOCK:
            SERIE[vid] = w
            WERSJA[0] += 1
            try:
                plik_serii().parent.mkdir(parents=True, exist_ok=True)
                tmp = plik_serii().with_suffix(".tmp")
                tmp.write_text(json.dumps(SERIE), "utf-8")
                os.replace(tmp, plik_serii())
            except OSError:
                pass
        stare = w
    return stare if stare[0] else None


def sprawdz_serie(vid):
    """To samo dla samego numeru kitsu:…, np. pobranego dawniej jako osobny serial."""
    w = SERIE.get(vid)
    if w and (w[3] or 0 <= time.time() - w[4] < SWIEZA):
        return
    nr = next((k for k, v in mapa().items() if v[1] == int(vid[6:])), None)
    m = nr and wpis(nr)
    if m:
        seria(m)


def glowny(vid):
    """Numer całego serialu. Bez sieci."""
    w = SERIE.get(vid)
    return w[0] if w and w[0] else vid


def w_serialu(vid, sezon, odcinek):
    """(numer, sezon, odcinek) w numeracji całego serialu. Bez sieci."""
    w = SERIE.get(vid)
    if not w or not w[0]:
        return vid, sezon, odcinek
    return (w[0], w[1], odcinek + w[2]) if sezon == 1 and odcinek is not None else (w[0], sezon, odcinek)


def dodatkowe(vid):
    """Sezony tego serialu, których nie ma Cinemeta. -> [(numer Kitsu, sezon, przesunięcie)]"""
    with LOCK:
        return sorted(((k, w[1], w[2]) for k, w in SERIE.items() if w[0] == vid and not w[3]), key=lambda x: x[1:])


def wpis_sezonu(vid, sezon, odcinek):
    """-> (numer AniList wpisu z tym odcinkiem albo None, ile odcinków sezonu jest przed tym wpisem)"""
    lista, od = mapa(), 0
    dalszy = [x for x in dodatkowe(vid) if x[1] == sezon and x[2] < (odcinek or 0)]
    if dalszy:
        vid, sezon, od = dalszy[-1][0], 1, dalszy[-1][2]
    if KITSU.fullmatch(vid):
        return next((k for k, v in lista.items() if v[1] == int(vid[6:])), None) if sezon in (None, 1) else None, od
    od, nr = max(((v[3], k) for k, v in lista.items() if v[0] == vid and v[2] == sezon and v[3] < odcinek and v[4] != "MOVIE"),
                 default=(0, None), key=lambda x: (x[0], -x[1]))
    return nr, od


def do_zrodel(vid, sezon, odcinek):
    """Po czym poznać wydania tego sezonu: miejsce w całym serialu i tytuły. Bez AniList zostają same numery.
    vid „kitsu:…” ma numerację jednego sezonu (sezon = 1).  -> argumenty zgodnosc.cel i "id" całego serialu"""
    korzen, s, e = w_serialu(vid, sezon, odcinek)
    if KITSU.fullmatch(vid):
        nr, od = next((k for k, v in mapa().items() if v[1] == int(vid[6:])), None), e - odcinek
    else:
        nr, od = wpis_sezonu(vid, sezon, odcinek)
    out = {"id": korzen, "sezon": s, "odcinek": e, "od": od, "wlasne": [], "obce": [], "nazwane": [], "osobny": False}
    if not nr:
        return out
    if not KITSU.fullmatch(korzen):     # AniList liczy sezony po kolei, a katalog bywa podzielony inaczej
        miejsca = sorted({(v[2], v[3]) for v in mapa().values() if v[0] == korzen and v[2] > 0 and v[4] in CIAGLE})
        if (s, od) in miejsca:
            out["nazwane"].append(miejsca.index((s, od)) + 1)
    try:
        m = wpis(nr)
    except BladAnime:
        return out
    if not m:
        return out
    nazwy = lambda x: [re.sub(r"\s*\(TV\)$", "", t) for t in (x.get("title") or {}).values() if t]
    obok = lambda typ: [t for x in (m.get("relations") or {}).get("edges") or [] if x["relationType"] == typ and x["node"].get("format") in CIAGLE
                        for t in nazwy(x["node"])]
    slowami = lambda t: " " + " ".join(re.sub(r"[\W_]+", " ", t.casefold()).split()) + " "
    # tytuł, który zawiera się w tytule sąsiedniego sezonu, niczego nie rozstrzyga
    rozne = lambda lista, inne: [t for t in dict.fromkeys(lista) if len(uprosc(t)) >= 4 and not any(slowami(t) in slowami(i) for i in inne)]
    wczesniej, numer = obok("PREQUEL"), numer_w_tytule(m)[0]
    if KITSU.fullmatch(korzen) and (wczesniej or (numer or 1) > 1):
        out.update(osobny=True, sezon=numer or s)
    if od or out["sezon"] > 1 or wczesniej:
        out["wlasne"] = rozne(nazwy(m), [*wczesniej, katalog_nazwa(korzen)])
    out["obce"] = rozne(obok("SEQUEL"), nazwy(m))
    out["nazwane"].append(numer)
    return out


def do_napisow(i):
    """Tytuły dokładnie tego sezonu (albo filmu) z AniList i numer odcinka liczony w tym sezonie. None = nie wiadomo."""
    vid, sezon, odcinek = str(i.get("imdb") or ""), i["sezon"], i["odcinek"]
    if not vid:
        return None
    try:
        if i["typ"] == "episode" or KITSU.fullmatch(vid):
            nr, od = wpis_sezonu(vid, sezon, odcinek)
        else:
            nr, od = next((k for k, v in mapa().items() if v[0] == vid and v[4] == "MOVIE"), None), 0
        m = wpis(nr) if nr else None
    except (BladAnime, OSError, ValueError, TypeError):
        return None
    if not m:
        return None
    t = m.get("title") or {}
    return [x for x in (t.get("romaji"), t.get("english"), *(m.get("synonyms") or [])) if x], odcinek and odcinek - od


# ---------- wyszukiwanie ----------
def znajdz(tekst):
    d = pytaj("query($s: String) { Page(perPage: 25) { media(search: $s, type: ANIME, isAdult: false, sort: SEARCH_MATCH) { "
              + POLA + " } } }", s=tekst)
    return [m for m in (d.get("Page") or {}).get("media") or [] if m.get("format") != "MUSIC"]


def wpisy(numery):
    """Najwyżej 50 wpisów po numerach AniList"""
    d = pytaj("query($i: [Int]) { Page(perPage: 50) { media(id_in: $i, type: ANIME, isAdult: false) { " + POLA + " } } }", i=numery)
    return [m for m in (d.get("Page") or {}).get("media") or [] if m.get("format") != "MUSIC"]


def polacz(m, katalog):
    """Wpis AniList -> {"kind", "id", "opis", "season", "offset"} albo None, gdy żaden dodatek nie zna tego anime.

    katalog(kind, imdb) zwraca opis z Cinemeta albo None. Jego nazwa jest nazwą całego serialu, a nie jednego sezonu,
    więc wszystkie sezony trafiają do jednego folderu."""
    z = miejsce(m)
    if not z:
        return None
    imdb, kitsu, sezon, od = z[:4]
    if imdb:
        for kind in ("movie", "series") if film(m) else ("series", "movie"):
            try:
                o = katalog(kind, imdb)
            except (OSError, ValueError, TypeError, AttributeError):
                return {"kind": "movie" if film(m) else "series", "id": imdb, "opis": na_opis(m), "season": sezon, "offset": od}
            if not o or kind == "series" and not o["episodes"]:
                continue
            if film(m) and kind == "series" and kitsu:
                break       # film wpisany pod numerem serialu: osobny numer Kitsu wskazuje dokładnie ten film
            return {"kind": kind, "id": imdb, "opis": o, "season": sezon, "offset": od}
    w = seria(m) if kitsu else None
    if w:
        try:
            o = katalog("series", w[0]) if w[0].startswith("tt") else opis_glowny(w[0])
        except (OSError, ValueError, TypeError, AttributeError, BladAnime):
            o = None
        if o:
            return {"kind": "series", "id": w[0], "opis": o, "season": w[1], "offset": w[2]}
    return {"kind": "movie" if film(m) else "series", "id": f"kitsu:{kitsu}", "opis": na_opis(m), "season": 1, "offset": 0} if kitsu else None


def kafelki(wpisy, katalog, szukane=""):
    mapa()
    with ThreadPoolExecutor(8) as ex:
        pary = [(m, p) for m, p in zip(wpisy, ex.map(lambda m: polacz(m, katalog), wpisy)) if p]
    out = {}
    # reklamówki i kilkuminutowe dodatki, których nie ma w IMDb, na koniec
    for m, p in sorted(pary, key=lambda x: x[1]["id"].startswith("kitsu:") and 0 < (x[0].get("duration") or 0) < 10):
        t, o = m.get("title") or {}, p["opis"]
        w = out.setdefault((p["kind"], p["id"]), {"id": p["id"], "kind": p["kind"], "name": o["name"], "year": o["year"],
                                                  "poster": o["poster"] or na_opis(m)["poster"], "rating": o.get("rating", ""), "native": "", "sezon": 999})
        if p["season"] and p["season"] < w["sezon"] or not w["native"]:     # japoński tytuł bierzemy z pierwszego sezonu
            w.update(native=t.get("native") or "", sezon=p["season"] or 999)
        if szukane and "season" not in w and p["kind"] == "series" and szukane in map(uprosc, tytuly(m)):
            w["season"] = p["season"]       # ktoś wpisał tytuł konkretnego sezonu
    return [{k: v for k, v in w.items() if k != "sezon"} for w in out.values()]


def rozpoznaj(tytul, rok, jest_film, katalog):
    """Tytuł z nazwy pliku -> {"id", "season", "offset"} albo None. Tylko dokładny tytuł, bo zły plakat jest gorszy niż żaden."""
    szukane = uprosc(tytul)
    if len(szukane) < 2:
        return None
    dobre = []
    for m in znajdz(tytul):
        start = (m.get("startDate") or {}).get("year")
        if szukane in map(uprosc, tytuly(m)) and film(m) == jest_film and not (rok and start and abs(int(rok) - start) > 1):
            dobre.append(m)
    if jest_film and not rok and len(dobre) > 1:
        return None
    for m in sorted(dobre, key=lambda m: m.get("format") not in ("TV", "MOVIE")):
        p = polacz(m, katalog)
        if p and p["kind"] == ("movie" if jest_film else "series"):
            return {k: p[k] for k in ("id", "season", "offset")}
    return None


# ---------- listy użytkownika ----------
KATALOG = {}        # (rodzaj, imdb) -> (czas, skrót opisu z Cinemeta), żeby odświeżenie listy nie pytało o wszystko od nowa


def z_pamiecia(katalog):
    def szukaj_w(kind, imdb):
        czas, o = KATALOG.get((kind, imdb), (0, None))
        if time.time() - czas > 86400:
            o = katalog(kind, imdb)
            o = o and {**{k: o[k] for k in ("name", "year", "poster", "runtime")}, "episodes": bool(o["episodes"])}
            KATALOG[kind, imdb] = time.time(), o
        return o
    return szukaj_w


def lista_anilist(nazwa, token=""):
    """-> [(wpis AniList, czy właśnie ogląda, ile odcinków obejrzał)]. Bez logowania profil musi być publiczny."""
    d = pytaj("query($n: String) { MediaListCollection(userName: $n, type: ANIME, status_in: [CURRENT, PLANNING], sort: ADDED_TIME_DESC) "
              "{ lists { isCustomList entries { status progress updatedAt media { " + POLA + " } } } } }", token=token, n=nazwa).get("MediaListCollection")
    if not d:
        raise BladAnime(f"AniList nie pokazuje listy użytkownika „{nazwa}”. Sprawdź nazwę i to, czy profil jest publiczny.")
    return [(e["media"], e["status"] == "CURRENT", e.get("progress") or 0) for e in sorted(
        (e for l in d.get("lists") or [] if not l.get("isCustomList") for e in l.get("entries") or []),
        key=lambda e: e["status"] == "CURRENT" and -(e.get("updatedAt") or 0))]


def lista(nazwa, katalog, token=""):
    """Lista z AniList, najpierw to, co jest właśnie oglądane. -> (pozycje dla watchlisty, oglądane z postępem)"""
    wpisy = {}
    for m, oglada, postep in lista_anilist(nazwa, token):
        wpisy.setdefault(m["id"], (m, oglada, postep))
    wpisy = sorted(wpisy.values(), key=lambda x: not x[1])
    mapa()
    katalog, out, teraz = z_pamiecia(katalog), {}, []
    with ThreadPoolExecutor(8) as ex:
        for (m, oglada, postep), p in zip(wpisy, ex.map(lambda x: polacz(x[0], katalog), wpisy)):
            if oglada:
                nast = m.get("nextAiringEpisode") or {}
                teraz.append({"id": p["id"] if p else "", "kind": p["kind"] if p else "", "name": (tytuly(m) or ["?"])[0], "show": p["opis"]["name"] if p else "",
                              "year": p["opis"]["year"] if p else "", "poster": na_opis(m)["poster"], "progress": postep, "total": m.get("episodes"),
                              "aired": nast["episode"] - 1 if nast.get("episode") else m.get("episodes"), "next_at": nast.get("airingAt"),
                              "season": p["season"] if p else None, "offset": p["offset"] if p else 0, "anilist": m["id"]})
            if p and p["id"] not in out:        # kilka sezonów jednego serialu to jedna pozycja
                o = p["opis"]
                czas = re.match(r"\d+", str(m.get("duration") or ""))
                out[p["id"]] = {"id": p["id"], "kind": p["kind"], "name": o["name"], "year": o["year"], "poster": o["poster"] or na_opis(m)["poster"],
                                "runtime": int(czas[0]) if czas else 0, "season": p["season"], "watching": oglada,
                                **{k: na_opis(m)[k] for k in ("genres", "rating")}, "episodes": 0 if film(m) else m.get("episodes") or 0}
    return list(out.values()), teraz
