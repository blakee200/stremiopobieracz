"""Rekomendacje: co obejrzeć i dlaczego. Tytuły są z biblioteki, z watchlisty, z bazy (kanon.py) i z list użytkownika.

Oceny i opinie widzów Letterboxd pochodzą z dodatku Stremboxd, którego link użytkownik wkleił do watchlisty. Aplikacja pyta
tylko o filmy, które chce zaproponować, i pamięta odpowiedzi. Bez dodatku albo bez oceny zostaje IMDb, i tak jest to podpisane.
"""
import csv
import functools
import json
import os
import re
import threading
import time
import unicodedata
import urllib.parse
import uuid
import zlib
from concurrent.futures import ThreadPoolExecutor

import biblioteka
import ebert
import kanon

DZIEN = 86400
STRONY = 5              # po 100 filmów: tyle ostatnich polubionych i obejrzanych wystarcza, żeby poznać gust
NARAZ = 12              # o oceny tylu najlepszych kandydatów pytamy jednym wejściem na ekran
NAJLISTA = 500          # tyle tytułów przyjmuje jedna wklejona lista
PRZERWA = 600           # po nieudanym pytaniu dodatek dostaje tyle sekund spokoju
TOP, POPULARNE = "Letterboxd: 500 najlepszych", "Letterboxd: popularne w tym tygodniu"
LOCK = threading.RLock()
SIEC = threading.Lock()     # dwie karty nie pytają dodatku o to samo
STAN = {"plik": None, "blad": "", "blad_czas": 0.0, "szuka": False, "szukal": 0.0}
DANE = {}
OPINIA = re.compile(r'^"(.+)" — (.+?)(?:\s+([★½]+))?$', re.S)
GATUNKI = {"Science Fiction": "Sci-Fi"}       # Letterboxd i Cinemeta nazywają je różnie
WIDOWISKA = {"Action", "Adventure", "Fantasy", "Sci-Fi"}
AZJA = set("""Japan|South Korea|China|Hong Kong|Taiwan|India|Iran|Thailand|Vietnam|Philippines|Indonesia|Israel|Lebanon|Turkey|Türkiye|Cambodia
|Malaysia|Singapore|Bangladesh|Pakistan|Nepal|Kazakhstan|Palestine|Mongolia|Bhutan|Iraq|Jordan|Saudi Arabia|Syria|Sri Lanka""".replace("\n", "").split("|"))
STANY = {"United States", "USA", "United States of America"}
EUROPA = set("""United Kingdom|UK|Ireland|France|Germany|West Germany|East Germany|Italy|Spain|Portugal|Netherlands|Belgium|Luxembourg|Switzerland
|Austria|Denmark|Sweden|Norway|Finland|Iceland|Czech Republic|Czechia|Czechoslovakia|Slovakia|Hungary|Romania|Bulgaria|Greece|Serbia|Yugoslavia|Croatia
|Slovenia|Bosnia and Herzegovina|North Macedonia|Montenegro|Albania|Estonia|Latvia|Lithuania|Ukraine|Belarus|Russia|Soviet Union|Georgia|Cyprus|Malta""".replace("\n", "").split("|"))


def puste():
    return {"filmy": {}, "gust": {"czas": 0.0, "lubiane": {}, "obejrzane": [], "listy": {}, "filmy": {}}, "pominiete": {}, "listy": {}, "kraje": {}}


def otworz(plik):
    DANE.clear()
    DANE.update(puste())
    STAN.update(plik=plik, blad="", blad_czas=0.0)
    try:
        d = json.loads(plik.read_text(encoding="utf-8"))
        DANE.update({k: {**DANE[k], **d[k]} for k in DANE if isinstance(d.get(k), dict)})
    except (OSError, ValueError, AttributeError):
        pass


def zapisz():
    with LOCK:
        tekst = json.dumps(DANE, ensure_ascii=False)
        tmp = STAN["plik"].with_suffix(".nowy")
        tmp.write_text(tekst, encoding="utf-8")
        os.replace(tmp, STAN["plik"])


def zapomnij():
    """Zmienił się link, więc może to być inne konto Letterboxd."""
    with LOCK:
        DANE.update({k: v for k, v in puste().items() if k in ("filmy", "gust")})
        STAN.update(blad="", blad_czas=0.0)
        zapisz()


# ---------- Letterboxd przez Stremboxd ----------
def srednia(plakat):
    """Dodatek dokleja średnią ocenę widzów do adresu plakatu: …/poster?url=…&rating=4.2"""
    try:
        x = float(urllib.parse.parse_qs(urllib.parse.urlparse(str(plakat or "")).query)["rating"][0])
    except (KeyError, ValueError):
        return 0.0
    return x if 0 < x <= 5 else 0.0


def gwiazdki(tekst):
    return tekst.count("★") + tekst.count("½") / 2


def gatunki(x):
    return [GATUNKI.get(str(g), str(g)) for g in x or []]


def minuty(x):
    """„1h 46min”, „2h” albo „106 min” -> 106"""
    m = re.fullmatch(r"(?:(\d+)\s*h)?\s*(?:(\d+)\s*(?:m\w*)?)?", str(x or "").strip())
    return int(m[1] or 0) * 60 + int(m[2] or 0) if m else 0


def region(kraje):
    """P Polska, E reszta Europy, U Stany, A Azja, - inne. Decyduje pierwszy kraj produkcji. "" = nie wiadomo."""
    k = str(kraje or "").split(",")[0].strip()
    return "" if not k else "P" if k == "Poland" else "A" if k in AZJA else "U" if k in STANY else "E" if k in EUROPA else "-"


def opinie(meta):
    wynik = []
    for x in meta.get("links") or []:
        m = OPINIA.match(str(x.get("name"))) if x.get("category") == "Letterboxd Popular Reviews" else None
        if m:
            wynik.append({"text": m[1].strip(), "author": m[2].strip(), "stars": m[3] or ""})
    return wynik


def film_z_meta(m):
    return {"id": str(m["id"]), "kind": "series" if m.get("type") == "series" else "movie", "name": str(m.get("name") or "?"),
            "year": str(m.get("year") or m.get("releaseInfo") or "")[:4], "director": [str(x) for x in m.get("director") or []],
            "genres": gatunki(m.get("genres")), "minutes": minuty(m.get("runtime"))}


def z_dodatku(baza, get):
    """Polubione, dziennik, 500 najlepszych, popularne i listy. Dodatek ma tylko te katalogi, które użytkownik w nim włączył."""
    sa = {str(c.get("id")): str(c.get("name") or "Lista") for c in get(f"{baza}/manifest.json").get("catalogs") or []}
    wlasne = [k for k in sa if k.startswith("letterboxd-list-")][:10]

    def katalog(nazwa):
        filmy, stron = {}, 2 if nazwa in wlasne else 1 if nazwa == "letterboxd-popular" else STRONY
        ile = 0
        for _ in range(stron if nazwa in sa else 0):
            metas = get(f"{baza}/catalog/movie/{nazwa}{f'/skip={ile}' if ile else ''}.json").get("metas") or []
            nowe = {str(m["id"]): m for m in metas if re.fullmatch(r"tt\d+", str(m.get("id"))) and str(m["id"]) not in filmy}
            if not nowe:
                break
            filmy.update(nowe)
            ile += len(metas)
        return filmy

    with ThreadPoolExecutor(4) as ex:
        lubiane, dziennik, top, popularne, *listy = ex.map(katalog, ("letterboxd-liked-films", "letterboxd-diary", "letterboxd-top250",
                                                                     "letterboxd-popular", *wlasne))
    # plakaty z dziennika mają doklejoną ocenę użytkownika, a nie średnią, więc stąd ich nie bierzemy
    wszystkie = {k: m for zbior in (popularne, *listy, top, lubiane) for k, m in zbior.items()}
    katalogi = {n: [*z] for n, z in [(TOP, top), (POPULARNE, popularne), *((f"Letterboxd: {sa[k]}", z) for k, z in zip(wlasne, listy))] if z}
    znane = {}
    for zrodlo in (dziennik, lubiane):
        for k, m in zrodlo.items():
            opis = str(m.get("description") or "") if zrodlo is dziennik else ""
            moja = re.search(r"My rating ([★½]+)", opis)
            znane[k] = {**film_z_meta(m), "moja": gwiazdki(moja[1]) if moja else znane.get(k, {}).get("moja", 0),
                        "serce": zrodlo is lubiane or "♥ Liked" in opis}
    return ({"czas": time.time(), "lubiane": znane, "obejrzane": [*dziennik], "listy": katalogi,
             "filmy": {k: film_z_meta(wszystkie[k]) for z in katalogi.values() for k in z}}, {k: srednia(m.get("poster")) for k, m in wszystkie.items()})


def o_filmie(baza, vid, get):
    m = get(f"{baza}/meta/movie/{vid}.json").get("meta") or {}
    return {"lb": srednia(m.get("poster")), "opinie": opinie(m), "czas": time.time()}


def odswiez(baza, numery, get):
    """Dopytuje dodatek o gust i o podane filmy. Każdy kłopot kończy się na tym, co już wiadomo."""
    if not baza:
        return
    with SIEC:
        teraz = time.time()
        if teraz - STAN["blad_czas"] < PRZERWA:
            return
        zmiana = False
        try:
            if teraz - DANE["gust"]["czas"] > DZIEN:
                gust, oceny = z_dodatku(baza, get)
                with LOCK:
                    DANE["gust"], zmiana = gust, True
                    for k, lb in oceny.items():
                        if lb:      # czas 0 = opinii jeszcze nie znamy
                            DANE["filmy"][k] = {"opinie": [], "czas": 0.0, **DANE["filmy"].get(k, {}), "lb": lb}

            def stary(k):
                f = DANE["filmy"].get(k) or {}
                return teraz - f.get("czas", 0) > (14 if f.get("lb") or f.get("opinie") else 1) * DZIEN
            brak = [k for k in dict.fromkeys(numery) if re.fullmatch(r"tt\d+", k) and stary(k)][:NARAZ]
            with ThreadPoolExecutor(4) as ex:
                for k, f in zip(brak, ex.map(lambda k: o_filmie(baza, k, get), brak)):
                    with LOCK:
                        f["lb"], zmiana = f["lb"] or DANE["filmy"].get(k, {}).get("lb", 0), True
                        DANE["filmy"][k] = f
            STAN.update(blad="", blad_czas=0.0)
        except (OSError, ValueError, TypeError, AttributeError, KeyError) as e:
            print("Rekomendacje:", type(e).__name__)      # bez treści, bo bywa w niej prywatny link
            STAN.update(blad="Letterboxd chwilowo nie odpowiada, więc część ocen może być z IMDb.", blad_czas=time.time())
        if zmiana:
            zapisz()


# ---------- wklejone listy tytułów ----------
def tytuly(tekst):
    """Tytuły po jednym w wierszu, najlepiej z rokiem, albo plik CSV z Letterboxd -> ([(tytuł, rok)], ile było linków)"""
    wiersze = [w.strip() for w in str(tekst).splitlines()]
    naglowek = next((i for i, w in enumerate(wiersze) if re.search(r"(^|,)Name,Year(,|$)", w)), None)
    if naglowek is not None:
        pary = [(str(w.get("Name") or "").strip(), str(w.get("Year") or "").strip()) for w in csv.DictReader(wiersze[naglowek:])]
        return [*dict.fromkeys(p for p in pary if p[0])], 0
    wynik, linki = [], 0
    for w in wiersze:
        if re.search(r"https?://|boxd\.it/|letterboxd\.com/", w):
            linki += 1
            continue
        w = re.sub(r"^(?:\d{1,4}[.)]|[-*•–])\s+", "", w)
        m = re.fullmatch(r"(.+?)\s*(?:\(((?:18|19|20)\d\d)\)|[,–—-]\s*((?:18|19|20)\d\d))", w)
        if re.search(r"\w", w):
            wynik.append((m[1].strip(), m[2] or m[3]) if m else (w, ""))
    return [*dict.fromkeys(wynik)], linki


def dodaj_liste(nazwa, tekst):
    """-> komunikat o błędzie albo "" """
    pary, linki = tytuly(tekst)
    if not pary:
        return ("Z samego linku nie odczytam tytułów, bo Letterboxd nie pozwala aplikacjom pobierać swoich stron. Wklej tytuły albo dodaj tę "
                "listę w Stremboxd." if linki else "Wklej tytuły, każdy w osobnym wierszu.")
    if len(pary) > NAJLISTA:
        return f"Lista może mieć najwyżej {NAJLISTA} tytułów, a ta ma {len(pary)}."
    with LOCK:
        DANE["listy"][uuid.uuid4().hex[:8]] = {"name": nazwa.strip()[:80] or "Moja lista", "todo": [list(p) for p in pary], "films": [], "unknown": []}
        zapisz()
    return ""


def usun_liste(numer):
    with LOCK:
        DANE["listy"].pop(numer, None)
        zapisz()


def rozpoznaj(szukaj, opis, bez_kraju=()):
    """W tle: dopasowuje wklejone tytuły i sprawdza, skąd są filmy z watchlisty. Bez internetu reszta czeka na następne wejście."""
    with LOCK:
        brak = [(k, v) for k, v in dict(bez_kraju).items() if v not in DANE["kraje"]][:300]
        if STAN["szuka"] or time.time() - STAN["szukal"] < 20 or not brak and not any(x["todo"] for x in DANE["listy"].values()):
            return
        STAN["szuka"] = True

    def jeden(p):
        for kind in ("movie", "series"):
            vid = szukaj(kind, p[0], p[1])[0]
            o = opis(kind, vid) if vid else None
            if o:
                return {"id": vid, "kind": kind, "name": o["name"], "year": o["year"][:4], "director": o["director"], "genres": gatunki(o["genres"]),
                        "minutes": minuty(o["runtime"]), "rating": o["rating"], "region": region(o.get("country")),
                        **dict(zip(("seasons", "episodes"), biblioteka.policz(o["episodes"])))}
        return None

    def praca():
        try:
            while True:
                with LOCK:
                    x = next((x for x in DANE["listy"].values() if x["todo"]), None)
                    porcja = x["todo"][:12] if x else []
                if not porcja:
                    break
                with ThreadPoolExecutor(6) as ex:
                    wynik = [*ex.map(jeden, porcja)]
                with LOCK:
                    del x["todo"][:len(porcja)]
                    for p, f in zip(porcja, wynik):
                        if not f:
                            x["unknown"].append(p[0] + (f" ({p[1]})" if p[1] else ""))
                        elif all(f["id"] != g["id"] for g in x["films"]):
                            x["films"].append(f)
                    zapisz()
            with ThreadPoolExecutor(6) as ex:
                for (vid, _), o in zip(brak, ex.map(lambda p: opis(p[1], p[0]), brak)):
                    DANE["kraje"][vid] = region((o or {}).get("country"))
            if brak:
                zapisz()
        except (OSError, ValueError, TypeError, AttributeError, KeyError) as e:
            print("Rekomendacje, rozpoznawanie:", type(e).__name__, e)
            STAN["szukal"] = time.time()
        finally:
            STAN["szuka"] = False
    threading.Thread(target=praca, daemon=True).start()


def listy():
    with LOCK:
        baza = [t for dzial in kanon.BAZA.values() for t in dzial.values()]
        return {"base": {k: len(v) for k, v in kanon.BAZA.items()},
                "kanon": [{"name": n + (" (4chan)" if k in kanon.CZAN else ""), "url": u, "count": sum(k in t["lists"] for t in baza)} for k, (n, u) in kanon.LISTY.items()],
                "letterboxd": [{"name": n, "count": len(z)} for n, z in DANE["gust"]["listy"].items()],
                "mine": [{"id": i, "name": x["name"], "count": len(x["films"]), "left": len(x["todo"]), "unknown": x["unknown"]}
                         for i, x in DANE["listy"].items()]}


def z_bazy(vid):
    return next((d[vid] for d in kanon.BAZA.values() if vid in d), None)


def z_4chana(vid):
    return bool(set((z_bazy(vid) or {"lists": {}})["lists"]) & kanon.CZAN)


def z_eberta(vid):
    return vid in ebert.RECENZJE


def skad(vid):
    """Na jakich listach jest ten tytuł -> [{"name", "url"}], najpierw krytycy"""
    with LOCK:
        wynik = [kanon.opis(k, v) for k, v in (z_bazy(vid) or {"lists": {}})["lists"].items()]
        wynik += [{"name": n, "url": ""} for n, z in DANE["gust"]["listy"].items() if vid in z]
        return wynik + [{"name": f"Twoja lista: {x['name']}", "url": ""} for x in DANE["listy"].values() if any(f["id"] == vid for f in x["films"])]


def odkrycia(dzial, to_anime):
    """Baza i listy, każdy tytuł raz. dzial: film, serial albo anime"""
    with LOCK:
        razem = {**kanon.BAZA[dzial]}
        for f in [*(f for x in DANE["listy"].values() for f in x["films"]), *DANE["gust"]["filmy"].values()]:
            if dzial == ("film" if f["kind"] == "movie" else "anime" if to_anime(f) else "serial") or dzial == "anime" and to_anime(f):
                razem.setdefault(f["id"], f)
        return [{"rating": "", "region": "", "seasons": 0, "episodes": 0, "tags": [], **{k: v for k, v in f.items() if k != "lists"}, "key": f["id"],
                 "poster": f"https://images.metahub.space/poster/small/{f['id']}/img" if f["id"].startswith("tt") else ""} for f in razem.values()]


def uzupelnij(f):
    """Kraj, cechy i liczba odcinków, których nie zna biblioteka ani watchlista."""
    b = z_bazy(f["id"]) or {}
    odcinki = f.get("episodes") or b.get("episodes", 0)
    minuty_ = f.get("minutes") or b.get("minutes", 0)
    if f["kind"] == "series" and minuty_ > 100 and odcinki > 1:       # przy miniserialach IMDb podaje czas całości
        minuty_ = round(minuty_ / odcinki)
    return {**f, "genres": gatunki(f.get("genres")) or b.get("genres", []), "director": f.get("director") or b.get("director", []),
            "region": "P" if "Polska" in b.get("tags", []) else f.get("region") or b.get("region") or DANE["kraje"].get(f["id"], ""), "tags": b.get("tags", []),
            "seasons": f.get("seasons") or b.get("seasons", 0), "episodes": odcinki, "minutes": minuty_,
            "rating": f.get("rating") or b.get("rating", "")}


# ---------- dobór ----------
CENIONE = {"palma", "lew", "ebert", "tezuka", "taisho", "eisner", "harvey"}


def lubi(f):
    return f["moja"] >= 4 or f["serce"] and not f["moja"]


def profil(obejrzane):
    """Ulubione gatunki: 0-1. Przy filmach decydują polubione z Letterboxd, a bez nich obejrzane tytuły z biblioteki."""
    wagi = {}
    if not obejrzane or obejrzane[0]["kind"] == "movie":
        for f in DANE["gust"]["lubiane"].values():
            for g in f["genres"]:
                wagi[g] = wagi.get(g, 0) + (1.5 if f["moja"] >= 4 else -1 if 0 < f["moja"] <= 2 else 1 if f["serce"] else 0)
    if not any(w > 0 for w in wagi.values()):
        wagi = {}
        for f in obejrzane:
            for g in gatunki(f["genres"]):
                wagi[g] = wagi.get(g, 0) + 1
    wagi.pop("Anime", None)
    if sum(w for w in wagi.values() if w > 0) < 5:        # z paru filmów nie widać gustu
        return {}
    szczyt = max(wagi.values())
    return {g: max(0, w) / szczyt for g, w in wagi.items()}


@functools.lru_cache(maxsize=1 << 14)
def osoba(nazwisko):
    """Letterboxd pisze „Kieślowski”, a Cinemeta „Kieslowski”."""
    x = unicodedata.normalize("NFKD", nazwisko.translate({ord("ł"): "l", ord("Ł"): "L"}))
    return "".join(c for c in x if not unicodedata.combining(c)).lower()


def rezyserzy():
    """reżyser (osoba()) -> jego filmy, które się podobały, od najlepiej ocenionego"""
    wynik = {}
    for f in sorted(DANE["gust"]["lubiane"].values(), key=lambda f: -f["moja"]):
        if lubi(f):
            for r in f["director"]:
                wynik.setdefault(osoba(r), []).append(f)
    return wynik


def liczba(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def przeplec(filmy, ile=60):
    """Układa kolejkę tak, żeby się nie zapętlała: widowiska najwyżej co trzeci tytuł, obok siebie różne dekady, regiony i twórcy."""
    reszta, wynik = sorted(filmy, key=lambda f: (-f["score"], f["name"])), []
    tworcy = {id(f): {*map(osoba, f["director"])} for f in reszta[:200 + ile]}      # dalej kolejka nie zagląda

    def kara(f):
        k = 3 * (f["show"] and any(x["show"] for x in wynik[-2:])) + 1.5 * any(tworcy[id(f)] & tworcy[id(x)] for x in wynik[-5:])
        if wynik:
            # nagrody dostają głównie mangi z Japonii, więc bez tego webtoony byłyby daleko w kolejce
            k += 2.5 * (f["kind"] == "manga" and len(wynik) > 1 and all(x["region"] == f["region"] for x in wynik[-2:]))
            k += 0.8 * (f["year"][:3] == wynik[-1]["year"][:3]) + 0.6 * bool(f["region"] and f["region"] == wynik[-1]["region"])
        return k
    while reszta and len(wynik) < ile:
        f = max(reszta[:200], key=lambda f: f["score"] - kara(f))
        reszta.remove(f)
        wynik.append(f)
    return wynik + reszta


def ocen(filmy, obejrzane, smak=None):
    """Tytuły z oceną dopasowania, od najlepszego. Podstawą jest ocena widzów, a krytycy, listy i gust ją przesuwają. smak: gatunek -> 0-1"""
    with LOCK:
        smak, znani, teraz, wynik = profil(obejrzane) if smak is None else smak, rezyserzy(), time.time(), []
        moje = {f["id"] for x in DANE["listy"].values() for f in x["films"]} | {
            k for n, z in DANE["gust"]["listy"].items() if n not in (TOP, POPULARNE) for k in z}
        for f in filmy:
            lb = (DANE["filmy"].get(f["id"], {}).get("lb") or f.get("lb") or 0) if f["kind"] == "movie" else 0
            g = [smak.get(x, 0) for x in f["genres"]]
            gust = sum(g) / len(g) if g else 0
            czan, uznanie = z_4chana(f["id"]), set((z_bazy(f["id"]) or {"lists": {}})["lists"]) - kanon.CZAN
            klasyka = "Klasyka" in f["tags"]
            krytycy = 1 if "ss" in uznanie else 0.6 if CENIONE & uznanie else 0.3 if uznanie else 0
            punkty = lb * 2 if lb else liczba(f["rating"]) - 0.4 if f["rating"] else 6.5
            punkty += krytycy + 0.3 * czan + 0.7 * klasyka + 0.9 * (f["id"] in moje) + 1.2 * gust + 0.8 * bool(f.get("wanted"))
            punkty += any(x["id"] != f["id"] for r in f["director"] for x in znani.get(osoba(r), ()))
            # codziennie trochę inna kolejność, ale w ciągu dnia stała
            punkty += zlib.crc32(f"{time.strftime('%Y-%m-%d')}{f['key']}".encode()) % 1000 / 1000 * 0.8
            show = bool(WIDOWISKA & set(f["genres"])) and "Anime" not in f["genres"] and f["id"] not in kanon.BAZA["anime"]
            wynik.append({**f, "year": str(f["year"])[:4], "lb": lb, "gust": round(gust, 3), "score": round(punkty, 3), "critics": krytycy, "chan": czan, "ebert": z_eberta(f["id"]), "show": show,
                          "skipped": teraz - DANE["pominiete"].get(f["key"], 0) < 7 * DZIEN})
        return przeplec(wynik)


def powody(film, obejrzane):
    """Argumenty za tytułem. Każdy wynika z danych, a czego nie wiadomo, tego tu nie ma."""
    ile = lambda x: f"{x:.1f}".replace(".", ",")
    with LOCK:
        f, smak, wynik = DANE["filmy"].get(film["id"]) or {}, profil(obejrzane), []
        lb, ocena = f.get("lb") or film.get("lb") or 0, liczba(film["rating"])
        if lb and film["kind"] == "movie":
            wynik.append(f"Średnia ocena widzów na Letterboxd: {ile(lb)} na 5.")
        elif ocena:
            wynik.append(f"Ocena na {film['by']}: {ile(ocena)} na 10.")
        znani = rezyserzy()
        for r in film["director"]:
            inny = next((x for x in znani.get(osoba(r), ()) if x["id"] != film["id"]), None)
            if inny:
                wynik.append(f"Reżyseria: {r}. „{inny['name']}” tego samego twórcy " + (
                    f"ma u Ciebie ocenę {ile(inny['moja'])} na 5." if inny["moja"] else "masz wśród polubionych."))
                break
        ulubione = [g for g in film["genres"] if smak.get(g, 0) >= 0.5]
        if film.get("wanted"):
            wynik.append("Jest na Twojej watchliście" + (", a plik masz już na dysku." if film["local"] else "."))
        miesiace = int((time.time() - film["added"]) / DZIEN / 30) if film.get("added") else 0
        if film["local"] and miesiace >= 1:
            wynik.append("Czeka w bibliotece od " + ("ponad miesiąca." if miesiace == 1 else f"ponad {miesiace} miesięcy." if miesiace < 12 else "ponad roku."))
        return {"lb": lb, "reasons": wynik, "likes": ulubione, "lists": skad(film["id"]),
                "essay": ebert.ADRES + ebert.RECENZJE[film["id"]] if z_eberta(film["id"]) else "", "warning": ebert.UWAGI.get(film["id"], ""),
                "reviews": (f.get("opinie") or []) if film["kind"] == "movie" else []}



def powody_mangi(m, smak, znane):
    """Jak powody(), ale o komiksie. znane: autor -> (tytuł, ocena 0-10) z przeczytanych na AniList"""
    wynik = [f"Ocena na AniList: {m['rating'].replace('.', ',')} na 10."] if m["rating"] else []
    for r in m["director"]:
        if osoba(r) in znane:
            tytul, ocena = znane[osoba(r)]
            wynik.append(f"{r}: „{tytul}” tego samego autorstwa ma u Ciebie ocenę {ocena:g} na 10.")
            break
    if m["wanted"]:
        wynik.append("Jest na Twojej liście planowanych" + (", a masz ją już na dysku." if m["local"] else "."))
    if m["status"] == "F":
        wynik.append("Historia jest skończona, więc nie trzeba czekać na dalszy ciąg.")
    return {"lb": 0, "reasons": wynik, "likes": [g for g in m["genres"] if smak.get(g, 0) >= 0.5], "lists": skad(m["id"]), "essay": "", "reviews": [],
            "warning": "Są tu sceny przemocy seksualnej." if "Sexual Violence" in m["tags"] else ""}


def pomin(klucz):
    """„Inny”: przez tydzień nie wracamy do tego tytułu. None = proponuj znowu wszystkie."""
    with LOCK:
        teraz = time.time()
        DANE["pominiete"] = {} if klucz is None else {**{k: t for k, t in DANE["pominiete"].items() if teraz - t < 7 * DZIEN}, klucz: teraz}
        zapisz()
