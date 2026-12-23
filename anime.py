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
from datetime import datetime, timezone
from pathlib import Path

ANILIST = os.environ.get("PICKER_ANILIST", "https://graphql.anilist.co")
MAL = os.environ.get("PICKER_MAL", "https://api.myanimelist.net")
LISTA = os.environ.get("PICKER_ANIME_LISTA", "https://raw.githubusercontent.com/Fribb/anime-lists/master/anime-list-mini.json")
KITSU = re.compile(r"kitsu:\d+")
SWIEZA = 3 * 86400          # nowe anime dochodzą do listy na bieżąco
LOCK = threading.RLock()
STAN = {"plik": None, "czas": 0.0, "proba": 0.0, "przerwa": 0.0}
MAPA = {}       # numer AniList -> [imdb, kitsu, sezon, przesunięcie odcinków, rodzaj, mal]
POLA = """id format episodes duration averageScore description(asHtml: false) genres synonyms bannerImage
 title { romaji english native } coverImage { extraLarge } startDate { year month day }
 nextAiringEpisode { episode airingAt }"""


class BladAnime(Exception):
    """Błąd z komunikatem dla użytkownika."""


def otworz(plik):
    with LOCK:
        STAN.update(plik=Path(plik), czas=0.0, proba=0.0, przerwa=0.0)
        MAPA.clear()


# ---------- źródła ----------
def pytaj(zapytanie, token="", **zmienne):
    if time.time() < STAN["przerwa"]:
        raise BladAnime("Baza anime (AniList) ma chwilowo za dużo zapytań. Spróbuj ponownie za minutę.")
    r = urllib.request.Request(ANILIST, json.dumps({"query": zapytanie, "variables": zmienne}).encode(),
                               {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "StremioPicker"})
    if token:
        r.add_unredirected_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(r, timeout=20) as o:
            dane = json.loads(o.read(10_000_000).decode("utf-8")).get("data")
    except urllib.error.HTTPError as e:
        if e.code == 404:       # tak AniList mówi, że nie ma takiego wpisu
            return {}
        if token and e.code in (400, 401, 403):
            raise BladAnime("AniList odrzucił logowanie. Zaloguj się ponownie w Ustawieniach, w „Obejrzane anime”.") from None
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
                                                  str(x.get("type") or ""), int(x.get("mal_id") or 0)])
    return out


def mapa():
    """Lista numerów z dysku, odświeżana co kilka dni. Bez internetu wystarcza stara."""
    with LOCK:
        if not MAPA:
            try:
                d = json.loads(STAN["plik"].read_text("utf-8"))
                MAPA.update({int(k): v for k, v in d["mapa"].items()})
                STAN["czas"] = float(d["czas"])
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                pass
        teraz = time.time()
        if MAPA and (0 <= teraz - STAN["czas"] < SWIEZA or teraz - STAN["proba"] < 3600):
            return MAPA
        STAN["proba"] = teraz
        try:
            with urllib.request.urlopen(urllib.request.Request(LISTA, headers={"User-Agent": "StremioPicker"}), timeout=40) as o:
                nowa = skroc(json.loads(o.read(60_000_000).decode("utf-8")))
            if not nowa:
                raise ValueError("pusta lista")
        except (OSError, ValueError, AttributeError, TypeError):
            if MAPA:
                return MAPA
            raise BladAnime("Nie udało się pobrać listy anime z GitHuba. Sprawdź internet i spróbuj ponownie.") from None
        MAPA.clear()
        MAPA.update(nowa)
        STAN["czas"] = teraz
        try:
            STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
            tmp = STAN["plik"].with_suffix(".tmp")
            tmp.write_text(json.dumps({"czas": teraz, "mapa": MAPA}), "utf-8")
            os.replace(tmp, STAN["plik"])
        except OSError:
            pass
        return MAPA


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


def na_opis(m):
    """Wpis w takim samym kształcie, w jakim biblioteka trzyma opisy z Cinemeta."""
    t = re.sub(r"(?i)<br\s*/?>", "\n", str(m.get("description") or ""))
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    t = re.sub(r"(?is)\n\s*(?:\(source:.*?\)|\[written by .*?\]|notes?:.*)", "", "\n" + t)
    return {"kind": "movie" if film(m) else "series", "name": (tytuly(m) or ["?"])[0], "year": str((m.get("startDate") or {}).get("year") or ""),
            "poster": (m.get("coverImage") or {}).get("extraLarge") or "", "background": m.get("bannerImage") or "",
            "description": re.sub(r"\s+", " ", t).strip(), "genres": ["Anime", *(m.get("genres") or [])][:8], "cast": [], "director": [],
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


# ---------- wyszukiwanie ----------
def znajdz(tekst):
    d = pytaj("query($s: String) { Page(perPage: 25) { media(search: $s, type: ANIME, isAdult: false, sort: SEARCH_MATCH) { "
              + POLA + " } } }", s=tekst)
    return [m for m in (d.get("Page") or {}).get("media") or [] if m.get("format") != "MUSIC"]


def polacz(m, katalog):
    """Wpis AniList -> {"kind", "id", "opis", "season", "offset"} albo None, gdy żaden dodatek nie zna tego anime.

    katalog(kind, imdb) zwraca opis z Cinemeta albo None. Jego nazwa jest nazwą całego serialu, a nie jednego sezonu,
    więc wszystkie sezony trafiają do jednego folderu."""
    z = mapa().get(m["id"])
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
    return {"kind": "movie" if film(m) else "series", "id": f"kitsu:{kitsu}", "opis": na_opis(m), "season": 1, "offset": 0} if kitsu else None


def szukaj(tekst, katalog):
    """Wyniki dla strony: jeden kafelek na serial, nawet gdy AniList ma osobny wpis na każdy sezon."""
    wpisy = znajdz(tekst)
    mapa()
    with ThreadPoolExecutor(8) as ex:
        pary = [(m, p) for m, p in zip(wpisy, ex.map(lambda m: polacz(m, katalog), wpisy)) if p]
    out, szukane = {}, uprosc(tekst)
    # reklamówki i kilkuminutowe dodatki, których nie ma w IMDb, na koniec
    for m, p in sorted(pary, key=lambda x: x[1]["id"].startswith("kitsu:") and 0 < (x[0].get("duration") or 0) < 10):
        t, o = m.get("title") or {}, p["opis"]
        w = out.setdefault((p["kind"], p["id"]), {"id": p["id"], "kind": p["kind"], "name": o["name"], "year": o["year"],
                                                  "poster": o["poster"] or na_opis(m)["poster"], "native": "", "sezon": 999})
        if p["season"] and p["season"] < w["sezon"] or not w["native"]:     # japoński tytuł bierzemy z pierwszego sezonu
            w.update(native=t.get("native") or "", sezon=p["season"] or 999)
        if "season" not in w and p["kind"] == "series" and szukane in map(uprosc, tytuly(m)):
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


def lista_anilist(nazwa):
    """-> [(wpis AniList, czy właśnie ogląda)] z publicznego profilu"""
    d = pytaj("query($n: String) { MediaListCollection(userName: $n, type: ANIME, status_in: [CURRENT, PLANNING], sort: ADDED_TIME_DESC) "
              "{ lists { isCustomList entries { status media { " + POLA + " } } } } }", n=nazwa).get("MediaListCollection")
    if not d:
        raise BladAnime(f"AniList nie pokazuje listy użytkownika „{nazwa}”. Sprawdź nazwę i to, czy profil jest publiczny.")
    return [(e["media"], e["status"] == "CURRENT") for l in d.get("lists") or [] if not l.get("isCustomList") for e in l.get("entries") or []]


def lista_mal(nazwa, klucz):
    """To samo z MyAnimeList. Stamtąd bierzemy tylko numery, a resztę zna AniList."""
    numery = {}
    for status in ("watching", "plan_to_watch"):
        for od in range(0, 10_000, 1000):
            r = urllib.request.Request(f"{MAL}/v2/users/{urllib.parse.quote(nazwa, safe='')}/animelist?"
                                       + urllib.parse.urlencode({"status": status, "sort": "list_updated_at", "limit": 1000, "offset": od}),
                                       headers={"Accept": "application/json", "User-Agent": "StremioPicker"})
            r.add_unredirected_header("X-MAL-CLIENT-ID", klucz)
            try:
                with urllib.request.urlopen(r, timeout=30) as o:
                    d = json.loads(o.read(20_000_000).decode("utf-8"))
                numery.update({int(x["node"]["id"]): status == "watching" for x in d["data"]})
            except urllib.error.HTTPError as e:
                if e.code in (400, 401):
                    raise BladAnime("MyAnimeList odrzucił Client ID. Skopiuj go jeszcze raz.") from None
                if e.code in (403, 404):
                    raise BladAnime(f"MyAnimeList nie pokazuje listy użytkownika „{nazwa}”. Sprawdź nazwę i to, czy lista jest publiczna.") from None
                raise BladAnime(f"MyAnimeList odpowiedział błędem {e.code}. Spróbuj później.") from None
            except (OSError, ValueError, KeyError, TypeError):
                raise BladAnime("MyAnimeList nie odpowiada. Spróbuj później.") from None
            if not (d.get("paging") or {}).get("next"):
                break
    wpisy, wszystkie = {}, list(numery)
    for i in range(0, len(wszystkie), 50):
        d = pytaj("query($i: [Int]) { Page(perPage: 50) { media(idMal_in: $i, type: ANIME) { idMal " + POLA + " } } }", i=wszystkie[i:i + 50])
        wpisy.update({m["idMal"]: m for m in (d.get("Page") or {}).get("media") or []})
    return [(wpisy[n], numery[n]) for n in wszystkie if n in wpisy]


def listy(konta, katalog):
    """Połączone listy z AniList i MyAnimeList, najpierw to, co jest właśnie oglądane. -> pozycje dla watchlisty"""
    wpisy = {}
    for m, oglada in [*(lista_anilist(konta["anilist"]) if konta.get("anilist") else []),
                      *(lista_mal(konta["mal"], konta["klucz"]) if konta.get("mal") else [])]:
        wpisy[m["id"]] = m, oglada or wpisy.get(m["id"], (m, False))[1]
    wpisy = sorted(wpisy.values(), key=lambda x: not x[1])
    mapa()
    katalog, out = z_pamiecia(katalog), {}
    with ThreadPoolExecutor(8) as ex:
        for (m, oglada), p in zip(wpisy, ex.map(lambda x: polacz(x[0], katalog), wpisy)):
            if p and p["id"] not in out:        # kilka sezonów jednego serialu to jedna pozycja
                o = p["opis"]
                czas = re.match(r"\d+", str(m.get("duration") or ""))
                out[p["id"]] = {"id": p["id"], "kind": p["kind"], "name": o["name"], "year": o["year"], "poster": o["poster"] or na_opis(m)["poster"],
                                "runtime": int(czas[0]) if czas else 0, "season": p["season"], "watching": oglada, "anime": True}
    return list(out.values())
