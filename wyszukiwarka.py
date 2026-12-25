"""Wyszukiwanie wyrozumiałe dla literówek i brakujących znaków, z kolejnością według trafności i popularności.

Cinemeta sama radzi sobie z literówkami i polskimi tytułami, a AniList nie: „hells paradise” bez apostrofu nic w nim nie
daje. Dlatego anime szukamy w obu, a numery z Cinemeta zamieniamy na wpisy AniList.
"""
import math
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher

import anime
import biblioteka
import przegladanie

LITERY = str.maketrans("łŁøØđĐ·", "lLoOdD ")
PRZEWAGA = 5            # najwyżej tyle razy mniej znany może być dokładny tytuł, który trafia na początek
NAJWIECEJ_ANIME = 25
PRACOWNICY = ThreadPoolExecutor(12, thread_name_prefix="szukanie")
PRACOWNICY_GRUP = ThreadPoolExecutor(6, thread_name_prefix="szukanie-grupa")      # osobno, bo czekają na tamtych


def klucz(t):
    """„Hell’s Paradise” i „hells paradise” albo „WALL·E” i „walle” to to samo."""
    return anime.uprosc(re.sub(r"(?i)^the\s+(?=\S)", "", str(t or "").strip()).translate(LITERY))


def podobne(a, b):
    """0-1; przy krótkich słowach jedna litera zmienia znaczenie, więc tam tylko równość."""
    if a == b:
        return 1.0
    return SequenceMatcher(None, a, b, autojunk=False).ratio() if min(len(a), len(b)) >= 5 else 0.0


def trafnosc(tekst, tytuly):
    """Jak dobrze wpisany tekst pasuje do któregoś z tytułów: 1 = ten sam tytuł, .9 = jego początek, 0 = nic wspólnego"""
    k, naj = klucz(tekst), 0.0
    if not k:
        return naj
    for t in tytuly:
        c = klucz(t)
        if not c:
            continue
        if c == k:
            return 1.0
        poczatek = klucz(re.split(r":|\s[-–~]", str(t))[0])
        if poczatek == k:
            w = .95
        elif len(k) >= 3 and re.match(re.escape(k) + r"(?!\w)", " ".join(map(klucz, str(t).split()))):
            w = .9
        else:
            p = max(podobne(k, c), podobne(k, poczatek))
            w = .9 * p if p >= .85 else .7 if len(k) >= 3 and k in c else 0
        naj = max(naj, w)
    return naj


# ---------- filmy i seriale ----------
def cinemeta(kind, tekst):
    metas = biblioteka.pobierz(f"/catalog/{kind}/top/search={urllib.parse.quote(tekst, safe='')}.json").get("metas") or []
    return [{"id": str(m["id"]), "kind": kind, "name": str(m.get("name") or "?"), "year": str(m.get("releaseInfo") or m.get("year") or ""),
             "poster": biblioteka.adres(m.get("poster"))} for m in metas if m.get("id")]


def popularnosc(m):
    """Popularność z Cinemeta. Wyniki szukania jej nie podają, więc pytamy tylko o tytuły, przy których coś zmienia."""
    def zrob():
        return przegladanie.liczba((biblioteka.pobierz(f"/meta/{m['kind']}/{m['id']}.json").get("meta") or {}).get("popularity"))
    try:
        return przegladanie.pamietaj(("popularność", m["kind"], m["id"]), zrob)
    except (OSError, ValueError, TypeError, AttributeError):
        return 0.0


def po_kolei(tekst, wyniki):
    """Cinemeta układa wyniki dobrze, ale czasem dokładny tytuł jest niżej („walle” -> „WALL·E”). Na początek trafia
    wtedy, gdy nie jest dużo mniej znany niż pierwszy wynik."""
    if not wyniki or trafnosc(tekst, [wyniki[0]["name"]]) == 1:
        return wyniki
    te_same = [m for m in wyniki if trafnosc(tekst, [m["name"]]) == 1][:4]
    if not te_same:
        return wyniki
    pop = list(PRACOWNICY.map(popularnosc, [wyniki[0], *te_same]))
    ile, m = max(zip(pop[1:], te_same), key=lambda x: x[0])
    return [m, *(x for x in wyniki if x is not m)] if ile and ile * PRZEWAGA >= pop[0] else wyniki


def szukaj(kind, tekst):
    """Filmy albo seriale"""
    return przegladanie.pamietaj(("szukaj", kind, tekst.casefold()), lambda: po_kolei(tekst, cinemeta(kind, tekst)))


# ---------- anime ----------
def szukaj_anime(tekst, katalog):
    """Jeden kafelek na serial. Szuka w AniList i w Cinemeta, a układa według trafności i popularności w AniList."""
    return przegladanie.pamietaj(("szukaj", "anime", tekst.casefold()), lambda: znajdz_anime(tekst, katalog))


def znajdz_anime(tekst, katalog):
    zapytania = [PRACOWNICY.submit(szukaj, k, tekst) for k in ("series", "movie")]
    blad, wpisy = None, {}
    try:
        wpisy = {m["id"]: m for m in anime.znajdz(tekst)}
    except anime.BladAnime as e:
        blad = e
    z_cinemeta = {}
    for z in zapytania:
        try:
            for i, m in enumerate(z.result()):
                # dalsze wyniki bywają przypadkowe, ale pierwszy może być po polsku, więc nazwy nie da się porównać
                if i == 0 or trafnosc(tekst, [m["name"]]) >= .7:
                    z_cinemeta[m["id"]] = m
        except (OSError, ValueError, TypeError, AttributeError):
            pass        # samo AniList też wystarczy
    mapa = anime.mapa()
    nowe = [nr for i in z_cinemeta for nr, v in mapa.items() if v[0] == i and nr not in wpisy][:50]
    if nowe and not blad:
        try:
            wpisy.update((m["id"], m) for m in anime.wpisy(nowe))
        except anime.BladAnime as e:
            blad = e
    if blad and not wpisy:      # AniList nie odpowiada albo ma dość zapytań: zostaje to, co znalazła Cinemeta
        znane = {v[0] for v in mapa.values()}
        kafelki = [{**m, "rating": "", "native": ""} for i, m in z_cinemeta.items() if i in znane]
        if kafelki:
            return kafelki
        raise blad

    def ocena(m):
        c = z_cinemeta.get((mapa.get(m["id"]) or [""])[0])
        pasuje = max(trafnosc(tekst, anime.tytuly(m)), .5 if c else 0, trafnosc(tekst, [c["name"]]) - .05 if c else 0)
        return pasuje + .1 * math.log10(1 + (m.get("popularity") or 0))
    return anime.kafelki(sorted(wpisy.values(), key=ocena, reverse=True), katalog, anime.uprosc(tekst))[:NAJWIECEJ_ANIME]


# ---------- wszystko naraz ----------
def szukaj_wszedzie(tekst, katalog):
    """[{"kind", "items"}]: filmy, seriale i anime osobno, najpierw grupa z najlepszym i najbardziej znanym trafieniem"""
    zadania = {"anime": PRACOWNICY_GRUP.submit(szukaj_anime, tekst, katalog), **{k: PRACOWNICY_GRUP.submit(szukaj, k, tekst) for k in ("movie", "series")}}
    grupy, bledy = {}, []
    for k, z in zadania.items():
        try:
            grupy[k] = z.result()
        except (anime.BladAnime, OSError, ValueError, TypeError, AttributeError) as e:
            bledy.append(e)
    if len(bledy) == len(zadania):
        raise bledy[-1]
    anime_ = {m["id"] for m in grupy.get("anime", ())}
    grupy = {k: l if k == "anime" else [m for m in l if m["id"] not in anime_] for k, l in grupy.items()}
    grupy = {k: l for k, l in grupy.items() if l}
    pop = dict(zip(grupy, PRACOWNICY.map(lambda l: popularnosc(l[0]), grupy.values())))

    def ocena(k):
        m = grupy[k][0]
        return trafnosc(tekst, [m["name"], m.get("native")]) + .25 * math.log10(max(pop[k], .01))
    return [{"kind": k, "items": grupy[k]} for k in sorted(grupy, key=ocena, reverse=True)]
