"""Dokładne godziny premier odcinków.

Cinemeta podaje dzień, ale godzina jest w niej umowna, a dzień bywa przesunięty. Godziny seriali ma TVmaze (bez klucza),
a anime AniList. Gdy żadne z nich nie zna godziny, odcinek zostaje z samym dniem i strona nie udaje, że wie więcej.
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

import anime
import wydajnosc

TVMAZE = os.environ.get("PICKER_TVMAZE", "https://api.tvmaze.com")
DOBA = 86400
TOLERANCJA = 3 * DOBA      # większa różnica dni to inna numeracja odcinków, a nie dokładniejsza data
PAMIEC = {}                 # numer serialu -> (czas, godziny)
NUMERY = {}                 # numer IMDb -> (numer TVmaze albo 0, czas)
# Godziny z polskich zapowiedzi, gdy TVmaze zna tylko dzień: numer IMDb -> {(sezon, odcinek): chwila UTC}
OGLOSZONE = {
    "tt13918446": {(1, 1): "2026-12-25T08:00:00Z", (1, 2): "2026-12-25T08:00:00Z",       # Harry Potter, HBO Max w Polsce
                   (1, 3): "2027-01-04T01:00:00Z", (1, 4): "2027-01-11T01:00:00Z", (1, 5): "2027-01-18T01:00:00Z",
                   (1, 6): "2027-01-25T01:00:00Z", (1, 7): "2027-02-01T01:00:00Z", (1, 8): "2027-02-08T01:00:00Z"}}


def sekundy(tekst):
    """„2026-09-27T14:15:00.000Z” albo sama data -> sekundy; brak daty -> None"""
    try:
        d = datetime.fromisoformat(str(tekst or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def pobierz(sciezka):
    r = urllib.request.Request(TVMAZE + sciezka, headers={"Accept": "application/json", "User-Agent": "StremioPicker"})
    for proba in (1, 2):
        try:
            with wydajnosc.siec("TVmaze"), urllib.request.urlopen(r, timeout=15) as o:
                return json.loads(o.read(20_000_000).decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code != 429 or proba == 2:     # 429 = za dużo pytań w ciągu 10 sekund
                raise
            time.sleep(10)


def z_tvmaze(imdb):
    """{(sezon, odcinek): sekundy}, tylko tam, gdzie TVmaze zna godzinę. Bez niej wpisuje południe, więc takie pomijamy."""
    nr, czas = NUMERY.get(imdb, (0, 0))
    if not nr and time.time() - czas > DOBA:
        nr = int((pobierz("/lookup/shows?" + urllib.parse.urlencode({"imdb": imdb})) or {}).get("id") or 0)
        NUMERY[imdb] = nr, time.time()
    out = {}
    for o in (pobierz(f"/shows/{nr}/episodes") or []) if nr else []:
        t = sekundy(o.get("airstamp")) if o.get("airtime") else None
        if t and o.get("season") and o.get("number"):
            out[int(o["season"]), int(o["number"])] = t
    return out


def godziny(vid):
    """Pamiętane przez godzinę, bo wejście na ekran „Seriale” sprawdza wszystkie obserwowane naraz."""
    czas, znane = PAMIEC.get(vid, (0, {}))
    if time.time() - czas > 3600:
        znane = zapytaj(vid)
        if znane is None:
            return {}
        PAMIEC[vid] = time.time(), znane
    return znane


def zapytaj(vid):
    try:
        czy_anime = anime.na_liscie(vid)
    except anime.BladAnime:
        czy_anime = False
    try:
        return anime.emisje(vid) if czy_anime else z_tvmaze(vid)
    except (anime.BladAnime, OSError, ValueError, TypeError, AttributeError) as e:
        print("Godziny premier:", type(e).__name__)
        return None


def ogloszone(vid):
    return {k: sekundy(v) for k, v in OGLOSZONE.get(vid, {}).items()}


def uscisl(vid, odcinki):
    """Lista odcinków z dokładnymi godzinami: „hour” mówi, czy godzina jest prawdziwa, czy znamy tylko dzień."""
    if not odcinki:
        return []
    znane, out = {**godziny(vid), **ogloszone(vid)}, []
    for o in odcinki:
        t, stare = znane.get((int(o["season"]), int(o["episode"]))), sekundy(o["at"])
        if stare is not None and 0 <= stare < DOBA:     # Cinemeta wpisuje kolejne sekundy 1970 roku, gdy nie zna daty
            o, stare = {**o, "at": ""}, None
        ok = bool(t) and (stare is None or abs(t - stare) <= TOLERANCJA)
        out.append({**o, "at": datetime.fromtimestamp(t, timezone.utc).isoformat(), "hour": True} if ok else {**o, "hour": False})
    return out
