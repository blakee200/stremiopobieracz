"""Historia oglądania: co obejrzano w Jellyfinie i Stremio, zebrane w jedną listę.

Tylko odczyt. Lista jest w pamięci i odświeża się w tle, bo przy dużej bibliotece Stremio trzeba zapytać katalog o wiele seriali.
"""
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import anime
import jellyfin
import postep
from biblioteka import NUMER, adres

SWIEZA = 900
LOCK = threading.RLock()
ZRODLA = {}         # „Jellyfin” / „Stremio” -> ostatnio odczytane pozycje; gdy źródło milczy, zostają stare
STAN = {"czas": 0.0, "trwa": False, "blad": "", "wersja": 0}


def w_calosci(vid, odcinki):
    """Sezon anime z własnym numerem to część głównego tytułu."""
    return {"id": anime.glowny(vid), "episodes": {anime.w_serialu(vid, s, e)[1:] for s, e in odcinki}}


def z_jellyfin(dane, konto):
    wynik = []
    for x in jellyfin.historia(dane, konto):
        vid, odcinki = x["id"], x["episodes"]
        if vid.startswith("anilist:"):      # Jellyfin z wtyczką AniList trzyma każdy sezon anime jako osobny serial
            imdb, kitsu, sezon, od = (anime.mapa().get(int(vid[8:])) or ["", 0, 1, 0])[:4]
            if imdb:
                vid, odcinki = imdb, {(sezon if s == 1 else s, n + od if s == 1 else n) for s, n in odcinki}
            else:
                vid = f"kitsu:{kitsu}" if kitsu else ""
        wynik.append({**x, **w_calosci(vid, odcinki)})
    return wynik


def ze_stremio(klucz, katalog, notuj=None):
    """katalog(numer) -> odcinki serialu; notuj(pozycja, odcinki) dostaje wszystko, co obejrzane"""
    lista = [x for x in postep.stremio("datastoreGet", authKey=klucz, collection="libraryItem", ids=[], all=True)
             if x.get("type") in ("movie", "series")]

    def pozycja(x):
        vid, stan, odcinki = str(x.get("_id") or ""), x.get("state") or {}, set()
        if x["type"] == "movie":
            if not (stan.get("timesWatched") or stan.get("flaggedWatched")):
                return None
        else:
            odcinki = postep.obejrzane_odcinki(vid, stan.get("watched"), katalog if NUMER.fullmatch(vid) else lambda _: [])
            if not odcinki:
                return None
        if notuj:
            notuj(x, odcinki)
        return {**w_calosci(vid, odcinki), "kind": x["type"], "name": str(x.get("name") or "?"), "year": "", "poster": adres(x.get("poster")),
                "last": str(stan.get("lastWatched") or "")[:19]}

    with ThreadPoolExecutor(8) as ex:
        return [p for p in ex.map(pozycja, lista) if p]


def polacz(zrodla):
    """Ten sam tytuł z obu miejsc to jedna pozycja. Bez wspólnego numeru łączymy tylko zgodny tytuł i rok."""
    wynik, tytuly = {}, {}
    for zrodlo, lista in zrodla.items():
        for x in lista:
            tytul = (x["kind"], jellyfin.uprosc(x["name"]), jellyfin.rok(x["year"]))
            k = (x["kind"], x["id"]) if NUMER.fullmatch(x["id"]) else tytuly.get(tytul, tytul)
            w = wynik.setdefault(k, {"id": x["id"] if NUMER.fullmatch(x["id"]) else "", "kind": x["kind"], "name": x["name"], "year": x["year"],
                                     "poster": "", "last": "", "sources": [], "episodes": set()})
            if tytul[2]:
                tytuly.setdefault(tytul, k)
            w["year"], w["poster"], w["last"] = w["year"] or x["year"], w["poster"] or x["poster"], max(w["last"], x["last"])
            w["episodes"] |= x["episodes"]
            if zrodlo not in w["sources"]:
                w["sources"].append(zrodlo)
    for w in wynik.values():
        if not w["poster"] and w["id"].startswith("tt"):
            w["poster"] = f"https://images.metahub.space/poster/small/{w['id']}/img"        # stąd bierze plakaty Cinemeta
        w["episodes"] = [[s, sorted(n for z, n in w["episodes"] if z == s)] for s in sorted({s for s, _ in w["episodes"]}, key=lambda s: (s == 0, s))]
    return sorted(wynik.values(), key=lambda w: (w["last"], w["name"]), reverse=True)


def zapomnij():
    """Zmieniło się konto albo serwer: stara historia nie może zostać na ekranie."""
    with LOCK:
        ZRODLA.clear()
        STAN.update(czas=0.0, trwa=False, blad="", wersja=STAN["wersja"] + 1)


def cofnij(kind, vid, odcinki):
    """Zdjęto oznaczenie „obejrzane”: lista ma to pokazać od razu, zanim konta odpowiedzą."""
    with LOCK:
        for z, lista in ZRODLA.items():
            nowa = []
            for x in lista:
                if vid and (x["kind"], x["id"]) == (kind, vid):
                    x = {**x, "episodes": x["episodes"] - set(odcinki)}
                    if kind == "movie" or not x["episodes"]:
                        continue
                nowa.append(x)
            ZRODLA[z] = nowa


def odswiez(zrodla, wymus=False):
    """zrodla = {nazwa: funkcja zwracająca pozycje}. Czyta w tle."""
    with LOCK:
        if STAN["trwa"] or not zrodla or not wymus and 0 <= time.time() - STAN["czas"] < SWIEZA:
            return
        STAN["trwa"], wersja = True, STAN["wersja"]

    def czytaj():
        nowe, bledy = {}, []
        for nazwa, f in zrodla.items():
            try:
                nowe[nazwa] = f()
            except (anime.BladAnime, jellyfin.BladJellyfin) as e:
                bledy.append(str(e))
            except Exception as e:
                print("Historia:", nazwa, repr(e))
                bledy.append(f"Nie udało się odczytać historii z {nazwa}.")
        with LOCK:
            if wersja == STAN["wersja"]:
                ZRODLA.update(nowe)
                STAN.update(czas=time.time(), trwa=False, blad=" ".join(bledy))
    threading.Thread(target=czytaj, daemon=True).start()


def spis():
    with LOCK:
        return {"items": polacz(ZRODLA), "busy": STAN["trwa"], "error": STAN["blad"], "time": STAN["czas"]}
