"""Pobieranie długiego sezonu partiami: dobór źródeł do kolejnych odcinków.

Pętla partii (szukanie, pobranie, następna partia) jest w stremio_picker.py. Ten plik tylko wybiera.
Ocena źródeł musi być taka sama jak na stronie (rate, spare, release i same w PAGE):
zmieniając jedną, zmień też drugą.
"""
import math
import re

import zgodnosc

JAKOSC = {"2160p": 1, "1440p": .88, "1080p": .8, "720p": .55, "576p": .35, "480p": .3}
POTRZEBA = {"2160p": 10, "1440p": 4, "1080p": 2, "720p": 1, "576p": .6, "480p": .5}    # GB na godzinę
WAGI = {"mid": (.4, .3, .3), "pic": (.75, .2, .05), "small": (.2, .25, .55)}
STYLE = ("stremio", *WAGI)      # stremio = kolejność z dodatku (przy anime po lekkie_najpierw), bez oceny
LEKKIE = (150, 350, 600, 1000)  # MB na odcinek anime w 1080p: poniżej pierwszej liczby obraz jest już zbyt ściśnięty
MALO_SEEDOW = 3
CAM = re.compile(r"\b(hd)?cam(rip)?\b|telesync|\bhdts\b", re.I | re.A)
X265 = re.compile(r"x265|h\.?265|hevc|\bav1\b", re.I | re.A)
ODCINEK = re.compile(r"\bs\d+[ ._]?e\d+(?:v\d)?\b|\b\d{1,2}x\d{2,3}\b|\bs\d+ - \d{1,4}(?:v\d)?\b"
                     r"|\s-\s\d{1,4}(?:v\d)?(?=[\s.\[(]|$)|\be(?:p|pisode)?[ ._]?\d{1,4}(?:v\d)?\b", re.I | re.A)
TECHNICZNE = re.compile(r"\b(?:\d{3,4}p|4k|web(?:-?dl|-?rip)?|blu-?ray|b[dr]-?rip|bd|hdtv|dvd(?:rip)?|amzn|nf|cr|dsnp|hmax"
                        r"|x26[45]|h[ .]?26[45]|hevc|multi|dual)\b", re.I | re.A)


def ustawienia(d):
    """Wybory ze strony, sprawdzone. q = jakość kliknięta nad tabelą, None = automatycznie."""
    return {"styl": d.get("style") if d.get("style") in STYLE else "stremio",
            "max": d.get("max") if d.get("max") in JAKOSC else "",
            "seedy": max(0, int(d.get("seeds") or 0)), "polskie": bool(d.get("polish")),
            "q": d.get("q") if d.get("q") in (*JAKOSC, "") else None}


def progi(film):
    return [x * (4 if film else 1) for x in LEKKIE]         # film trwa tyle, co około cztery odcinki


def lekki(s, film=False):
    """Lekki plik 1080p z anime."""
    dol, gora = progi(film)[:2]
    return s["quality"] == "1080p" and not s["pack"] and dol <= s["bytes"] / 2 ** 20 <= gora


def lekkie_najpierw(zrodla, film=False):
    """Kolejność źródeł anime: najpierw 1080p, a w nim lekkie pliki (ok. 250 MB na odcinek). Reszta zostaje jak w dodatku.

    Rozmiar to preferencja, a nie limit: bez lekkiego wydania, które ktoś udostępnia, pierwsze jest większe 1080p.
    Judas (grupy.ULUBIONE) do 600 MB jest przed wszystkimi, a cięższy na początku swojego przedziału.
    W tym samym przedziale rozmiaru repacki są przed fansubami, a dalej decyduje dodatek, więc 260 MB nie wygrywa z 300 MB mającym więcej seedów."""
    prog = progi(film)

    def miejsce(s):
        if s.get("sezon"):      # inny albo niepewny sezon na sam koniec
            return 3 + (s["sezon"] == zgodnosc.ZLY), 0, 0, 0
        if s["quality"] != "1080p" or not s["ok"] or CAM.search(f"{s['text']} {s['filename']}"):
            return 2, 0, 0, 0
        mb = s["bytes"] / 2 ** 20
        # paczka podaje rozmiar całości, więc o wielkości odcinka nic nie wiadomo
        waga = len(prog) if s["pack"] or mb < prog[0] else sum(mb > x for x in prog[1:])
        return int(not s["ready"] and s["seeds_n"] is not None and s["seeds_n"] < MALO_SEEDOW), 0 if s["fav"] and waga <= 1 else waga, 0 if s["fav"] else 2 - s["repack"], waga
    return sorted(zrodla, key=miejsce)


def ocena(s, godziny, styl):
    if styl == "stremio":       # dodatkowe punkty za wydanie (najwyżej 1) nie zmieniają tej kolejności
        return 10000 - s["pos"]
    gb, t = s["bytes"] / 2 ** 30 / godziny, f"{s['text']} {s['filename']}"
    potrzeba = POTRZEBA.get(s["quality"], 1) * (.6 if X265.search(t) else 1)
    obraz = JAKOSC.get(s["quality"], .4) * (min(1, max(.4, math.sqrt(gb / potrzeba))) if gb else .8)
    if CAM.search(t):
        obraz *= .2
    seedy = 1 if s["ready"] else .3 if s["seeds_n"] is None else min(1, math.log1p(s["seeds_n"]) / math.log1p(100))
    w = WAGI[styl]
    return w[0] * obraz + w[1] * seedy + w[2] * (1 / (1 + gb / 4) if gb else .5) + (.1 if s.get("team") == 2 else 0)


def pasuje(s, u):
    return (s["ok"] and not s["pack"] and not s.get("other") and not s.get("sezon") and (not u["polskie"] or s["polish"])
            and (not u["max"] or JAKOSC.get(s["quality"], 0) <= JAKOSC[u["max"]])
            and (s["ready"] or s["seeds_n"] is None or s["seeds_n"] >= u["seedy"]))


def powod(zrodla):
    """Dlaczego żadne ze znalezionych źródeł nie wybrało się samo."""
    if all(s.get("other") for s in zrodla):
        return "nie ma wydań grup fansubowych ani repacków"
    if all(s.get("other") or s.get("sezon") for s in zrodla):
        return "żadne źródło nie potwierdza, że to ten sezon i odcinek"
    return "żadne źródło nie spełnia warunków"


def nazwa(s):
    n = s["filename"] or next((x for x in s["text"].split("\n") if ODCINEK.search(x)), "")
    n = re.sub(r"(?i)\.(mkv|mp4|avi|mov|webm|ts|m4v|wmv|mpe?g)$", "", n)
    return re.sub(r"(?i)[\[(][0-9a-f]{8}[\])]", "", n).replace("_", " ").strip()


def wydanie(s):
    """Nazwa bez numeru i tytułu odcinka, np. „oshi no ko|1080p web h 264 varyg”."""
    def czysto(x):
        return re.sub(r"[\W_]+", " ", re.sub(r"\b(repack\d?|proper)\b", "", x.lower())).strip()
    n = nazwa(s)
    m = ODCINEK.search(n)
    if not m:
        return ""
    po = n[m.end():]
    t = TECHNICZNE.search(po)
    tytul, koniec = czysto(n[:m.start()]), czysto(po[t.start():]) if t else ""
    return f"{tytul}|{koniec}" if tytul and (koniec or n.startswith("[")) else ""


def grupa(s):
    n = nazwa(s)
    m = re.match(r"\[([^\]]+)\]", n) or re.search(r"(?i)-([a-z\d]{2,})(?:\s*[\[(].*)?$", n)
    return m[1].lower() if m and not m[1].isdigit() else ""


def to_samo(zrodla, wzor):
    """Wydanie wskazane przez użytkownika: ten sam torrent, potem ta sama nazwa, potem ta sama grupa i jakość."""
    # niepewny sezon tylko wtedy, gdy użytkownik sam wybrał takie wydanie
    dobre = [s for s in zrodla if s["ok"] and not s["pack"] and (not s.get("sezon") or s["sezon"] == wzor.get("sezon") == zgodnosc.NIEPEWNY)]
    w, g = wydanie(wzor), grupa(wzor)
    for lista in ([s for s in dobre if wzor["torrent"] and s["torrent"] == wzor["torrent"] and s["quality"] == wzor["quality"]],
                  [s for s in dobre if w and wydanie(s) == w],
                  [s for s in dobre if g and grupa(s) == g and s["quality"] == wzor["quality"]]):
        if lista:
            return min(lista, key=lambda s: (s["addon"] != wzor["addon"], abs(s["bytes"] - wzor["bytes"])))
    return None


def wybierz(odcinki, u, wzor=None, poprzednia=""):
    """odcinki: [(godziny, źródła)] -> wybrane źródło albo None dla każdego.

    poprzednia = wydanie (bingeGroup) z wcześniejszej partii, żeby cały sezon był jednolity."""
    pasujace, ile = [[s for s in zrodla if pasuje(s, u)] for _, zrodla in odcinki], {}
    for lista in pasujace:
        for g in {s["group"] for s in lista} - {""}:
            ile[g] = ile.get(g, 0) + 1

    def najlepsze(lista, godziny):
        def punkty(s):
            n = ile.get(s["group"], 0)
            bonus = .08 if s["group"] and s["group"] == poprzednia else .08 * n / len(odcinki) if n > 1 else 0
            return ocena(s, godziny, u["styl"]) + bonus
        return max(lista, key=punkty, default=None)

    return [(wzor and to_samo(zrodla, wzor))
            or (u["q"] is not None and najlepsze([s for s in lista if s["quality"] == u["q"]], godziny))
            or najlepsze(lista, godziny) for (godziny, zrodla), lista in zip(odcinki, pasujace)]


def zapasowe(s, zrodla, godziny, u):
    """Na wypadek awarii: nie większa jakość, a polski dźwięk i napisy zostają, jeśli były."""
    w = wydanie(s)
    lista = [x for x in zrodla if pasuje(x, u) and x["id"] != s["id"]
             and not (x["torrent"] and x["torrent"] == s["torrent"] and x["addon"] == s["addon"])
             and (not s["polish"] or x["polish"]) and ("Polski" not in s["audio"] or "Polski" in x["audio"])
             and JAKOSC.get(x["quality"], 0) <= JAKOSC.get(s["quality"], 1) and (x["ready"] or x["seeds_n"] != 0)]
    lista.sort(key=lambda x: ocena(x, godziny, u["styl"]) + (1 if w and wydanie(x) == w else 0), reverse=True)
    return [x["id"] for x in lista[:5]]


def numery(lista):
    """[1, 2, 3, 7] -> „1–3, 7”"""
    out = []
    for n in sorted(set(lista)):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in out)
