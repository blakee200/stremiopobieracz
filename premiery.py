"""Premiery dla Ciebie: nowe i nadchodzące filmy, seriale, anime i mangi, które pasują do gustu użytkownika.

Dwa razy na dobę zbiera kandydatów: filmy i seriale z Cinemeta (a z kluczem TMDB także zapowiedzi na dalsze miesiące, polskie daty
i opisy), anime i mangę z AniList. Gust bierze z biblioteki, z polubionych na Letterboxd i z list na AniList. Każdy powód wynika z danych.
"""
import json
import math
import os
import re
import threading
import time
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import anime
import biblioteka
import kanon
import rekomendacje
import tmdb

DZIALY = ("film", "serial", "anime", "manga")
CO_ILE = 12 * 3600
PO_BLEDZIE = 1800
WSTECZ = {"film": 60, "serial": 60, "anime": 100, "manga": 100}      # tyle dni po premierze tytuł jest jeszcze nowością
NAPRZOD = {"film": 270, "serial": 180, "anime": 200, "manga": 400}
SZCZEGOLY = 45          # o tyle tytułów z każdego działu dopytujemy TMDB
TWORCOW = 15            # tylu ulubionych reżyserów sprawdzamy w TMDB
NAJWIECEJ = 40
LOCK = threading.RLock()
ZBIERA = threading.Lock()
RUCH = threading.Event()
STAN = {"plik": None, "trwa": False, "proba": 0.0}
DANE = {}
GATUNKI_TMDB = {28: "Action", 12: "Adventure", 16: "Animation", 35: "Comedy", 80: "Crime", 99: "Documentary", 18: "Drama", 10751: "Family",
                14: "Fantasy", 36: "History", 27: "Horror", 10402: "Music", 9648: "Mystery", 10749: "Romance", 878: "Sci-Fi", 53: "Thriller",
                10752: "War", 37: "Western", 10759: "Action", 10762: "Family", 10763: "News", 10764: "Reality-TV", 10765: "Sci-Fi",
                10767: "Talk-Show", 10768: "War"}
POMIJANE = {"Talk-Show", "Reality-TV", "News", "Game-Show", "Adult", "Short"}
POLA = """id format status episodes popularity averageScore genres siteUrl description(asHtml: false) title { romaji english }
 coverImage { extraLarge } startDate { year month day } trailer { id site }
 staff(perPage: 4, sort: RELEVANCE) { edges { role node { id name { full } } } }
 relations { edges { relationType node { id type title { romaji english } } } }"""


def puste():
    return {"czas": {}, "zebrane": {}, "znane": {}, "ukryte": [], "listy": {}, "osoby": {}, "bledy": {}}


def otworz(plik):
    with LOCK:
        DANE.clear()
        DANE.update(puste())
        STAN.update(plik=plik, proba=0.0)
        try:
            d = json.loads(plik.read_text("utf-8"))
            DANE.update({k: d[k] for k, v in puste().items() if isinstance(d.get(k), type(v))})
        except (OSError, ValueError, AttributeError):
            pass


def zapisz():
    with LOCK:
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(DANE, ensure_ascii=False), "utf-8")
        os.replace(tmp, STAN["plik"])


# ---------- daty ----------
def zakres(dzial, dzis=None):
    dzis = dzis or date.today()
    return (dzis - timedelta(WSTECZ[dzial])).isoformat(), (dzis + timedelta(NAPRZOD[dzial])).isoformat()


def w_oknie(kiedy, dzial):
    """Data bywa niepełna („2027” albo „2027-03”), wtedy liczy się tylko to, co wiadomo."""
    od, do = zakres(dzial)
    return bool(kiedy) and od[:len(kiedy)] <= kiedy <= do[:len(kiedy)]


def data_anilist(d):
    d = d or {}
    return "-".join([f"{d['year']}", *([f"{d['month']:02d}"] if d.get("month") else []),
                     *([f"{d['day']:02d}"] if d.get("month") and d.get("day") else [])]) if d.get("year") else ""


def wyszlo(kiedy):
    return len(kiedy) == 10 and kiedy <= date.today().isoformat()


# ---------- źródła filmów i seriali ----------
def miejsca(lista):
    """Popularność każde źródło liczy po swojemu, więc zostaje z niej tylko miejsce w kolejce: 1 = najpopularniejszy, 0 = ostatni."""
    lista = sorted(lista, key=lambda x: -x["pop"])
    for i, x in enumerate(lista):
        x["pop"] = round(1 - i / len(lista), 3)
    return lista


def z_cinemeta(dzial):
    kind = "movie" if dzial == "film" else "series"
    od, do = zakres(dzial)
    strony = [f"/catalog/{kind}/top{f'/skip={n * 50}' if n else ''}.json" for n in range(4)]
    strony += [f"/catalog/{kind}/year/genre={r}{f'&skip={n * 50}' if n else ''}.json" for r in range(int(od[:4]), int(do[:4]) + 1) for n in range(12)]

    def strona(adres):
        try:
            return biblioteka.pobierz(adres).get("metas") or []
        except OSError:     # pojedyncza zadyszka przy tylu stronach to nic dziwnego
            time.sleep(1)
            return biblioteka.pobierz(adres).get("metas") or []
    with ThreadPoolExecutor(6) as ex:
        metas = {str(m["id"]): m for s in ex.map(strona, strony) for m in s if m.get("id")}
    out = []
    for vid, m in metas.items():
        kiedy, gatunki = str(m.get("released") or "")[:10], rekomendacje.gatunki(biblioteka.lista(m.get("genres") or m.get("genre")))
        if not biblioteka.IMDB.fullmatch(vid) or not w_oknie(kiedy, dzial) or anime.to_anime(vid, gatunki):
            continue
        zwiastun = next((str(t.get("source")) for t in m.get("trailers") or [] if t.get("source")), "")
        out.append({"key": vid, "id": vid, "name": str(m.get("name") or "?"), "date": kiedy, "genres": gatunki, "poster": biblioteka.adres(m.get("poster")),
                    "description": str(m.get("description") or ""), "director": biblioteka.lista(m.get("director")),
                    "rating": str(m.get("imdbRating") or ""), "trailer": zwiastun, "pop": rekomendacje.liczba(m.get("popularity"))})
    return miejsca(out)


def polska_data(m):
    """Najwcześniejsza polska data: w kinie, w streamingu albo w telewizji. "" = TMDB jej nie zna."""
    pl = next((k for k in (m.get("release_dates") or {}).get("results") or [] if k.get("iso_3166_1") == "PL"), {})
    return min((str(d["release_date"])[:10] for d in pl.get("release_dates") or [] if d.get("release_date") and d.get("type") != 1), default="")


def z_tmdb(dzial, klucz, tworcy=()):
    """Zapowiedzi z polskimi tytułami i opisami. Filmy ulubionych reżyserów bierzemy nawet wtedy, gdy mało kto o nich mówi."""
    film, (od, do) = dzial == "film", zakres(dzial)
    if film:
        pytanie = {"region": "PL", "release_date.gte": od, "release_date.lte": do, "with_release_type": "2|3|4"}
    else:
        pytanie = {"first_air_date.gte": od, "first_air_date.lte": do, "without_genres": "10763,10764,10766,10767"}
    adres = "/movie" if film else "/tv"

    def odkryj(n):
        return tmdb.pobierz(klucz, "/discover" + adres, language="pl-PL", sort_by="popularity.desc", page=n, **pytanie).get("results") or []

    def rezysera(nazwisko):
        k = rekomendacje.osoba(nazwisko)
        if k not in DANE["osoby"]:
            ludzie = tmdb.pobierz(klucz, "/search/person", query=nazwisko).get("results") or []
            DANE["osoby"][k] = next((p["id"] for p in ludzie if rekomendacje.osoba(str(p.get("name"))) == k and p.get("known_for_department") == "Directing"), 0)
        if not DANE["osoby"][k]:
            return []
        filmy = tmdb.pobierz(klucz, f"/person/{DANE['osoby'][k]}/movie_credits", language="pl-PL").get("crew") or []
        return [f for f in filmy if f.get("job") == "Director" and od <= str(f.get("release_date") or "") <= do]

    def szczegoly(x):
        m = tmdb.pobierz(klucz, f"{adres}/{int(x['id'])}", language="pl-PL", include_video_language="pl,en",
                         append_to_response="credits,external_ids,videos,release_dates" if film else "external_ids,videos")
        kiedy = film and polska_data(m) or str(m.get("release_date" if film else "first_air_date") or "")[:10]
        gatunki = list(dict.fromkeys(GATUNKI_TMDB[g["id"]] for g in m.get("genres") or [] if g.get("id") in GATUNKI_TMDB))
        imdb = str((m.get("external_ids") or {}).get("imdb_id") or "")
        klipy = [v for v in (m.get("videos") or {}).get("results") or [] if v.get("site") == "YouTube" and v.get("type") in ("Trailer", "Teaser")]
        return {"key": imdb or f"tmdb:{x['id']}", "id": imdb, "name": str(m.get("title") or m.get("name") or "?"),
                "native": str(m.get("original_title") or m.get("original_name") or ""), "date": kiedy, "genres": gatunki,
                "poster": f"https://image.tmdb.org/t/p/w342{m['poster_path']}" if m.get("poster_path") else "", "description": str(m.get("overview") or ""),
                "director": [str(p["name"]) for p in (m.get("credits") or {}).get("crew") or [] if p.get("job") == "Director"],
                "rating": f"{m['vote_average']:.1f}" if (m.get("vote_count") or 0) >= 30 else "", "by": "TMDB",
                "trailer": str(klipy[0].get("key") or "") if klipy else "", "seria": str((m.get("belongs_to_collection") or {}).get("name") or ""),
                "url": f"https://www.themoviedb.org{adres}/{x['id']}", "pop": rekomendacje.liczba(m.get("popularity")),
                "japonskie": m.get("original_language") == "ja" and "Animation" in gatunki}
    with ThreadPoolExecutor(6) as ex:
        znalezione = [x for s in ex.map(odkryj, range(1, 5)) for x in s][:SZCZEGOLY]
        ulubionych = [x for s in ex.map(rezysera, tworcy if film else ()) for x in s]
        wszystkie = {x["id"]: x for x in [*znalezione, *ulubionych] if not x.get("adult")}
        out = [x for x in ex.map(szczegoly, wszystkie.values()) if w_oknie(x["date"], dzial) and not x.pop("japonskie")]
    return miejsca(out)


def nowe_sezony(seriale):
    """Kolejne sezony seriali, które użytkownik ma albo ogląda. seriale: [{"id", "name"}]"""
    def jeden(s):
        try:
            o = biblioteka.z_cinemeta("series", s["id"])
        except (OSError, ValueError, TypeError, AttributeError):
            return []
        return [{"key": f"{s['id']}:{sezon}", "id": s["id"], "name": o["name"], "season": sezon, "date": kiedy, "genres": rekomendacje.gatunki(o["genres"]),
                 "poster": o["poster"], "description": o["description"], "director": [], "rating": o["rating"], "trailer": "", "pop": 1}
                for sezon, odc, _, kiedy in (o or {}).get("episodes") or [] if sezon > 1 and odc == 1 and w_oknie(kiedy, "serial")]
    with ThreadPoolExecutor(6) as ex:
        return [x for l in ex.map(jeden, seriale) for x in l]


def zloz(cinemeta, zapowiedzi):
    """Ten sam tytuł z obu źródeł to jedna pozycja: polskie dane z TMDB, a reżyser i ocena z IMDb z Cinemeta."""
    razem = {x["key"]: x for x in cinemeta}
    for x in zapowiedzi:
        c = razem.get(x["key"])
        if c:
            x = {**c, **{k: v for k, v in x.items() if v}, "director": x["director"] or c["director"], "pop": max(x["pop"], c["pop"])}
            if c["rating"]:
                x.update(rating=c["rating"], by="IMDb")
        razem[x["key"]] = x
    return list(razem.values())


# ---------- AniList ----------
def sezony(dzis=None):
    """Bieżący i dwa następne sezony anime: [("WINTER", 2027), ...]"""
    dzis = dzis or date.today()
    n = dzis.year * 4 + (dzis.month - 1) // 3
    return [(("WINTER", "SPRING", "SUMMER", "FALL")[x % 4], x // 4) for x in range(n, n + 3)]


def z_anilist(dzial):
    if dzial == "anime":
        strony = [f"type: ANIME, season: {s}, seasonYear: {r}, format_in: [TV, TV_SHORT, MOVIE, OVA, ONA]" for s, r in sezony()]
    else:       # bez countryOfOrigin listę zajmują niemal same koreańskie webtoony
        od, do = (int(x.replace("-", "")) for x in zakres("manga"))
        strony = [f"type: MANGA, countryOfOrigin: JP, format_in: [MANGA, ONE_SHOT], startDate_greater: {od}, startDate_lesser: {do}",
                  "type: MANGA, countryOfOrigin: JP, format_in: [MANGA, ONE_SHOT], status: NOT_YET_RELEASED"]
    out = {}
    for filtr in strony:
        d = anime.pytaj("query { Page(perPage: 50) { media(" + filtr + ", isAdult: false, sort: POPULARITY_DESC) { " + POLA + " } } }")
        for m in (d.get("Page") or {}).get("media") or []:
            kiedy, t, z = data_anilist(m.get("startDate")), m.get("title") or {}, m.get("trailer") or {}
            if dzial == "anime" and not w_oknie(kiedy, dzial):      # manga bez daty to nadal zapowiedź
                continue
            relacje = [[e["relationType"], e["node"]["type"], e["node"]["id"], anime.tytuly(e["node"])[0] if anime.tytuly(e["node"]) else "?"]
                       for e in (m.get("relations") or {}).get("edges") or [] if e["relationType"] not in ("CHARACTER", "OTHER")]
            ludzie = [[e["node"]["id"], e["node"]["name"]["full"], e["role"].strip()] for e in (m.get("staff") or {}).get("edges") or []]
            out[m["id"]] = {"key": f"anilist:{m['id']}", "anilist": m["id"], "id": "", "name": t.get("english") or t.get("romaji") or "?",
                            "native": t.get("romaji") or "", "date": kiedy, "genres": m.get("genres") or [], "poster": (m.get("coverImage") or {}).get("extraLarge") or "",
                            "description": anime.na_opis(m)["description"], "director": [], "rating": f"{m['averageScore'] / 10:.1f}" if m.get("averageScore") else "",
                            "by": "AniList", "trailer": z.get("id") or "" if z.get("site") == "youtube" else "", "url": m.get("siteUrl") or "",
                            "format": m.get("format") or "", "relacje": relacje, "ludzie": ludzie, "pop": m.get("popularity") or 0}
    return miejsca(list(out.values()))


def listy_anilist(nazwa, token=""):
    """Co użytkownik ogląda i czyta: {"ANIME": [...], "MANGA": [...]}. Wpis: [numer, stan, ocena 0-10, gatunki, autorzy]"""
    out = {}
    for typ, ludzie in (("ANIME", ""), ("MANGA", " staff(perPage: 3, sort: RELEVANCE) { edges { role node { id } } }")):
        d = anime.pytaj("query($n: String) { MediaListCollection(userName: $n, type: " + typ + ") { lists { isCustomList entries { status score(format: POINT_10) "
                        "media { id genres" + ludzie + " } } } } }", token=token, n=nazwa).get("MediaListCollection") or {}
        out[typ] = [[e["media"]["id"], e["status"], e.get("score") or 0, e["media"].get("genres") or [],
                     [s["node"]["id"] for s in (e["media"].get("staff") or {}).get("edges") or [] if autor(s["role"])]]
                    for l in d.get("lists") or [] if not l.get("isCustomList") for e in l.get("entries") or []]
    return out


def autor(rola):
    return bool(re.match(r"(?i)\s*(story|art\b|original (story|creator))", rola))


# ---------- zbieranie ----------
def zbierz(klucz="", seriale=(), konto="", token=""):
    """Odświeża wszystkie działy. Kłopot z jednym źródłem zostawia w tym dziale to, co było."""
    with ZBIERA:
        STAN.update(trwa=True, proba=time.time())
        try:
            tworcy = sorted(rekomendacje.rezyserzy().items(), key=lambda x: -sum(max(1, f["moja"] - 2) for f in x[1]))
            tworcy = [next(r for r in f[0]["director"] if rekomendacje.osoba(r) == k) for k, f in tworcy[:TWORCOW]]
            if konto:
                try:
                    DANE["listy"] = {"konto": konto, **listy_anilist(konto, token)}
                except anime.BladAnime as e:
                    print("Premiery, listy AniList:", e)
            else:
                DANE["listy"] = {}
            for dzial in DZIALY:
                bledy, wynik = [], None
                try:
                    if dzial in ("anime", "manga"):
                        wynik = z_anilist(dzial)
                    else:
                        zrodla = []
                        for zrodlo in (lambda: z_cinemeta(dzial), lambda: z_tmdb(dzial, klucz, tworcy) if klucz else []):
                            try:
                                zrodla.append(zrodlo())
                            except tmdb.BladTMDB as e:
                                zrodla.append([])
                                bledy.append(str(e))
                            except (urllib.error.URLError, OSError):
                                zrodla.append([])
                                bledy.append("Katalog Stremio chwilowo nie odpowiada.")
                        if any(zrodla):
                            wynik = zloz(*zrodla) + (nowe_sezony(seriale) if dzial == "serial" else [])
                except anime.BladAnime as e:
                    bledy.append(str(e))
                except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
                    print("Premiery:", dzial, type(e).__name__, e)
                    bledy.append("Nie udało się odczytać nowych premier.")
                with LOCK:
                    DANE["bledy"][dzial] = " ".join(bledy)
                    if wynik is not None:
                        pierwszy = dzial not in DANE["zebrane"]     # za pierwszym razem wszystko byłoby „nowe”
                        for x in wynik:
                            DANE["znane"].setdefault(x["key"], 0 if pierwszy else time.time())
                        if len(DANE["zebrane"].get(dzial) or []) and len(bledy):    # część źródeł milczy: nie gubimy tego, co z nich mieliśmy
                            nowe = {x["key"] for x in wynik}
                            wynik += [x for x in DANE["zebrane"][dzial] if x["key"] not in nowe]
                        DANE["zebrane"][dzial] = wynik
                        if not bledy:
                            DANE["czas"][dzial] = time.time()
            with LOCK:
                sa = {x["key"] for l in DANE["zebrane"].values() for x in l}
                DANE["znane"] = {k: t for k, t in DANE["znane"].items() if k in sa}
                zapisz()
        finally:
            STAN["trwa"] = False


def czeka():
    """Ile sekund do następnego zbierania; 0 = już pora."""
    teraz = time.time()
    if teraz - STAN["proba"] < PO_BLEDZIE:
        return PO_BLEDZIE - (teraz - STAN["proba"])
    najstarszy = min((DANE["czas"].get(d, 0) for d in DZIALY), default=0)
    return max(0, CO_ILE - (teraz - najstarszy))


# ---------- gust ----------
def smak(wpisy):
    """[(gatunki, waga)] -> {gatunek: 0-1}. {} = za mało danych, żeby mówić o guście."""
    wagi = {}
    for gatunki, waga in wpisy:
        for g in set(gatunki) - {"Anime", "Animation"}:
            wagi[g] = wagi.get(g, 0) + waga
    if sum(w for w in wagi.values() if w > 0) < 5:
        return {}
    szczyt = max(wagi.values())
    return {g: round(max(0, w) / szczyt, 3) for g, w in wagi.items()}


def waga_wpisu(stan, ocena):
    if stan == "DROPPED" or 0 < ocena <= 5:
        return -1
    return 1.5 if ocena >= 8 else 0.5 if stan == "PLANNING" else 1


def profil(dzial, obejrzane, mam=()):
    """Ulubione gatunki w dziale. obejrzane i mam: tytuły z biblioteki z polem genres."""
    wpisy = [(rekomendacje.gatunki(f["genres"]), 1) for f in obejrzane] + [(rekomendacje.gatunki(f["genres"]), 0.5) for f in mam]
    if dzial == "film":
        wpisy += [(f["genres"], 1.5 if f["moja"] >= 4 else -1 if 0 < f["moja"] <= 2 else 1 if f["serce"] else 0) for f in rekomendacje.DANE["gust"]["lubiane"].values()]
    if dzial in ("anime", "manga"):
        listy = DANE["listy"]
        czytane = smak([(w[3], waga_wpisu(w[1], w[2])) for w in listy.get("MANGA") or []]) if dzial == "manga" else {}
        if czytane:
            return czytane
        wpisy += [(w[3], waga_wpisu(w[1], w[2])) for w in listy.get("ANIME") or []]
    return smak(wpisy)


def rdzen(tytul):
    """„Diuna: Część trzecia” i „Diuna 2” -> „diuna”: po tym poznajemy kolejne części"""
    t = re.split(r":| – | - ", str(tytul))[0]
    t = re.sub(r"(?i)^(the|a)\s+|\s+(part|część|vol\.?|chapter)\s+\w+$|\s+(\d{1,2}|[IVX]+)$", "", t.strip())
    return rekomendacje.osoba(t).strip()


def mistrzowie():
    """reżyser -> film z list krytyków, najwyżej na nich notowany"""
    wynik = {}
    for f in kanon.BAZA["film"].values():
        uznanie = set(f["lists"]) - kanon.CZAN
        if uznanie:
            for r in f["director"]:
                k = rekomendacje.osoba(r)
                if k not in wynik or len(uznanie) > wynik[k][0]:
                    wynik[k] = (len(uznanie), f["name"])
    return {k: nazwa for k, (_, nazwa) in wynik.items()}


def po_polsku(gatunki):
    from przegladanie import GATUNKI
    return ", ".join(GATUNKI.get(g, g).lower() for g in gatunki)


RELACJE = {"PREQUEL": "Kontynuacja", "PARENT": "Dodatek do", "SEQUEL": "Wcześniejsza część historii", "SIDE_STORY": "Z tego samego świata co",
           "SPIN_OFF": "Z tego samego świata co", "ALTERNATIVE": "Inna wersja", "SUMMARY": "Z tego samego świata co"}


def dopasuj(dzial, obejrzane=(), mam=(), chce=(), numery_anime=()):
    """Najciekawsze premiery działu, każda z powodami. chce: numery z watchlisty, numery_anime: numery AniList anime z biblioteki."""
    with LOCK:
        wszystkie = [dict(x) for x in DANE["zebrane"].get(dzial) or []]
        ukryte, znane, listy = set(DANE["ukryte"]), dict(DANE["znane"]), DANE["listy"]
    gust = profil(dzial, obejrzane, mam)
    chce, mam_id = set(chce), {f["id"] for f in [*obejrzane, *mam] if f["id"]}
    lubiani, uznani = (rekomendacje.rezyserzy(), mistrzowie()) if dzial == "film" else ({}, {})
    znane_serie = {}
    if dzial == "film":
        for f in [*mam, *obejrzane, *(f for f in rekomendacje.DANE["gust"]["lubiane"].values() if rekomendacje.lubi(f))]:
            if len(rdzen(f["name"])) >= 4:
                znane_serie[rdzen(f["name"])] = f
    ogladane = {w[0]: w for w in listy.get("ANIME") or []}
    for n in numery_anime:
        ogladane.setdefault(n, [n, "CURRENT", 0, [], []])
    czytane = {w[0]: w for w in listy.get("MANGA") or []}
    autorzy = {a for w in czytane.values() if waga_wpisu(w[1], w[2]) >= 1 for a in w[4]}
    wynik = []
    for x in wszystkie:
        jest = wyszlo(x["date"])
        if x["key"] in ukryte or POMIJANE & set(x["genres"]) or x["date"] and not w_oknie(x["date"], dzial):
            continue
        if not x.get("season") and x["id"] and x["id"] in mam_id:
            continue
        g = [gust.get(k, 0) for k in x["genres"]]
        trafia, ocena = sum(g) / len(g) if g else 0, rekomendacje.liczba(x["rating"]) if jest else 0      # przed premierą oceny są zmyślone
        powody, punkty, mocny = [], 2 * trafia + 1.2 * x["pop"] + (0.5 * (ocena - 6.5) if ocena else 0), False
        if x.get("season"):
            powody.append(f"Nowy sezon ({x['season']}.) serialu, który masz w bibliotece albo oglądasz.")
            punkty, mocny = punkty + 4, True
        if x["id"] and x["id"] in chce or x.get("anilist") in ogladane and ogladane[x["anilist"]][1] == "PLANNING" and dzial == "anime":
            powody.append("Jest na Twojej watchliście.")
            punkty, mocny = punkty + 2.5, True
        elif dzial == "manga" and x["anilist"] in czytane:
            continue        # już czyta albo świadomie odłożył
        for r in x["director"]:
            k = rekomendacje.osoba(r)
            if k in lubiani:
                f = lubiani[k][0]
                powody.append(f"Reżyseria: {r}. " + (f"„{f['name']}” ma u Ciebie ocenę {f['moja']:g} na 5.".replace(".5 na", ",5 na") if f["moja"] else f"„{f['name']}” masz wśród polubionych."))
                punkty, mocny = punkty + 2.5, True
                break
            if k in uznani:
                powody.append(f"Reżyseria: {r}, na listach krytyków z filmem „{uznani[k]}”.")
                punkty, mocny = punkty + 1.3, mocny or trafia >= 0.3
                break
        seria = {rdzen(x["name"]), rdzen(x.get("native") or ""), rdzen(re.sub(r"(?i)\s*(\(?kolekcja\)?|collection|[-–] kolekcja)\s*$", "", x.get("seria") or ""))} & set(znane_serie)
        if seria:
            f = znane_serie[seria.pop()]
            if x.get("seria") or set(f["genres"]) & set(x["genres"]):
                powody.append(f"Po tytule wygląda na kolejną część serii, z której znasz „{f['name']}”.")
                punkty, mocny = punkty + 2, True
        porzucone = False
        for rodzaj, typ, nr, tytul in x.get("relacje") or []:
            w, manga = (ogladane if typ == "ANIME" else czytane).get(nr), typ == "MANGA"
            if not w:
                continue
            if waga_wpisu(w[1], w[2]) < 0:
                porzucone = True
                continue
            if w[1] == "PLANNING":
                continue
            if rodzaj in ("ADAPTATION", "SOURCE"):
                powody.append(f"Anime na podstawie mangi, którą znasz: „{tytul}”." if manga and dzial == "anime" else f"Ta sama historia co w anime, które znasz: „{tytul}”.")
            elif rodzaj in RELACJE:
                powody.append(f"{RELACJE[rodzaj]}: „{tytul}”, {'tę mangę' if manga else 'to anime'} już znasz.")
            else:
                continue
            punkty, mocny = punkty + 3, True
            break
        if porzucone and not mocny:
            continue
        tworca = next((nazwa for nr, nazwa, rola in x.get("ludzie") or [] if nr in autorzy and autor(rola)), "")
        if tworca:
            powody.append(f"Autor: {tworca}. Na AniList masz inną mangę tej osoby.")
            punkty, mocny = punkty + 2, True
        ulubione = [k for k in x["genres"] if gust.get(k, 0) >= 0.5]
        if ulubione:
            powody.append(f"Gatunki, po które sięgasz najczęściej: {po_polsku(ulubione)}.")
        # sam gatunek to za mało, więc tytuł musi być też głośny i niezły
        if not mocny and (gust and (trafia < 0.4 or not ulubione) or x["pop"] < 0.5 or 0 < ocena < 6):
            continue
        if jest and ocena >= 7:
            powody.append(f"Ocena na {x.get('by') or 'IMDb'}: {str(round(ocena, 1)).replace('.', ',')} na 10.")
        wynik.append({**{k: x.get(k, "") for k in ("key", "id", "name", "native", "date", "poster", "rating", "trailer", "url", "season", "anilist", "format")},
                      "genres": x["genres"], "director": x["director"][:2], "description": x["description"][:600], "out": jest, "by": x.get("by") or "IMDb",
                      "new": 0 <= time.time() - znane.get(x["key"], 0) < 7 * 86400, "reasons": powody, "score": round(punkty, 3)})
    wynik.sort(key=lambda x: (-x["score"], x["name"]))
    return wynik[:NAJWIECEJ], bool(gust)


def ukryj(klucz):
    """„Nie dla mnie”: None = pokaż znowu wszystkie."""
    with LOCK:
        DANE["ukryte"] = [] if klucz is None else [*dict.fromkeys([*DANE["ukryte"], klucz])][-500:]
        zapisz()
