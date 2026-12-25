"""Anime: czy źródło to na pewno ten sezon i odcinek, o który prosiliśmy.

Dodatki dopasowują pliki po nazwie, a wydania anime często nie podają sezonu („[Grupa] Tytuł - 06”).
Na pytanie o S2E6 potrafią więc oddać szósty odcinek pierwszego sezonu, a aplikacja zapisałaby go jako S02E06.
Dlatego każde źródło dostaje ocenę: OK, NIEPEWNY (nazwa pasuje do kilku sezonów) albo ZLY (nazwa wskazuje inny odcinek).
Same wybierają się tylko źródła OK; pozostałe można wybrać ręcznie.
"""
import re
import unicodedata

OK, NIEPEWNY, ZLY = "", "niepewny", "zly"
OPIS = {NIEPEWNY: "nie wiadomo, czy to ten sezon", ZLY: "inny sezon lub odcinek"}

ROZSZERZENIE = re.compile(r"(?i)\.(?:mkv|mp4|avi|mov|webm|ts|m4v|wmv|mpe?g)$")
# „S02E06”, „S02E06-E07”, „2x06”
SXE = re.compile(r"(?i)(?<![a-z0-9])s(\d{1,2})[ ._-]*e(\d{1,4})(?:v\d)?(?:\s*-?\s*e(\d{1,4})|-(\d{1,4})(?![\dpi]))?(?![\d])|(?<![\w])(\d{1,2})x(\d{2,3})(?!\d)")
# „ - 06”, „E06”, „Episode 6”, „ 06 [1080p]”
SAM = re.compile(r"(?i)\s-\s(\d{1,4})(?:v\d)?(?=[\s\[(]|$)|(?<![a-z0-9])e(?:p|pisode)?[ .]?(\d{1,4})(?:v\d)?(?![a-z0-9])|(?<=\s)(\d{2,4})(?:v\d)?(?=\s*(?:[\[(]|$))")
ZAKRES = re.compile(r"(?i)(?<![a-z0-9])s(?:easons?)?\s*0*\d{1,2}\s*(?:-|~|\+|&|,|to|and)\s*(?:s(?:eason)?\s*)?0*\d{1,2}(?![\dpx])(?!\s*[\[(]\d{3,4}p)")
SEZON = (re.compile(r"(?i)\b(\d{1,2})(?:st|nd|rd|th)\s+season\b"), re.compile(r"(?i)\bseason\s*0*(\d{1,2})\b"),
         re.compile(r"(?i)(?<![a-z0-9])s0*(\d{1,2})(?![a-z0-9])"), re.compile(r"第\s*(\d{1,2})\s*期"))
RZYMSKIE = {"ii": 2, "iii": 3, "iv": 4}
CZESC = re.compile(r"(?i)\b(?:part|cour)\s*[2-9]\b|\b[2-9](?:nd|rd|th)\s+(?:part|cour)\b")
STATYSTYKI = re.compile("[👤👥💾⚙🌱🔗📅]")


def slowa(t):
    """Do porównywania tytułów całymi słowami: „World 2” nie może pasować do „World 26”."""
    t = "".join(z for z in unicodedata.normalize("NFKD", str(t or "")).casefold() if not unicodedata.combining(z))
    return " " + " ".join(re.sub(r"[\W_]+", " ", t.replace("'", "").replace("’", "")).split()) + " "


def czysta(nazwa):
    """Nazwa pliku bez folderu, rozszerzenia, podpisu grupy i kropek zamiast spacji."""
    n = ROZSZERZENIE.sub("", str(nazwa or "").replace("\\", "/").rsplit("/", 1)[-1].strip())
    n = re.sub(r"^\W*[\[【][^\]】]*[\]】]\s*", "", n)
    return re.sub(r"\s+", " ", re.sub(r"[_.]+", " ", n)).strip()


def sezon_w_tytule(t, wprost=False):
    """„Tytuł 2nd Season”, „Tytuł S2”, „Tytuł II”, „Tytuł 2” -> 2; None, gdy nie podano albo to paczka kilku sezonów.
    wprost: bez samej cyfry na końcu, bo bywa częścią tytułu"""
    t = re.sub(r"[_.]+", " ", str(t or ""))
    if ZAKRES.search(t):
        return None
    for wzor in SEZON:
        numery = {int(x) for x in wzor.findall(t)} - {0}
        if numery:
            return numery.pop() if len(numery) == 1 else None
    if wprost:
        return None
    m = re.search(r"\s([2-9]|II|III|IV)$", re.sub(r"[\s:,-]+$", "", CZESC.sub("", re.split(r"[\[(]", t, maxsplit=1)[0])))
    return (RZYMSKIE.get(m[1].lower()) or int(m[1])) if m else None


def odczyty(nazwa):
    """Co mówi nazwa: [(tytuł przed numerem, sezon albo None, pierwszy odcinek, ostatni)]"""
    n = czysta(nazwa)
    m = SXE.search(n)
    if m:
        s, e = (m[1], m[2]) if m[1] else (m[5], m[6])
        koniec = int(m[3] or m[4] or e)
        return [(n[:m.start()], int(s), int(e), koniec if int(e) <= koniec <= int(e) + 5 else int(e))]
    out = []
    for m in SAM.finditer(n):
        nr = int(m[1] or m[2] or m[3])
        if not (m[3] and 1950 <= nr <= 2100) and n[:m.start()].strip():       # rok na końcu tytułu
            out.append((n[:m.start()], sezon_w_tytule(n[:m.start()]), nr, nr))
    return out


def zawiera(tytuly, teksty):
    return any(slowa(t) in x for t in tytuly for x in teksty)


def cel(sezon, odcinek, liczby=None, od=0, wlasne=(), obce=(), nazwane=(), osobny=False):
    """O co prosimy, w postaci, którą można zapisać w kolejce pobierania.

    liczby: {sezon: (pierwszy numer, ostatni numer)} z katalogu; od: przesunięcie części w sezonie;
    wlasne: tytuły tylko tego sezonu; obce: tytuły następnego; nazwane: jak jeszcze numeruje się ten sezon.
    osobny: anime z własnym numerem, którego nie łączymy z głównym tytułem."""
    liczby = {s: list(x) for s, x in (liczby or {}).items() if s > 0}
    pierwszy, ostatni = liczby.get(sezon) or (1, 0)
    bez = None
    if sezon == 1 or pierwszy > 1:      # katalog sam numeruje bez przerwy
        bez = odcinek
    elif all(s in liczby for s in range(1, sezon)):
        bez = odcinek + sum(liczby[s][1] - liczby[s][0] + 1 for s in range(1, sezon))
    return {"s": sezon, "e": odcinek, "od": od, "bez": bez, "ile": ostatni, "sezony": sorted(liczby), "wlasne": list(wlasne), "obce": list(obce),
            "nazwane": [n for n in dict.fromkeys(nazwane) if n and n != sezon], "osobny": osobny}


def ocen(c, plik, opis=""):
    """plik: nazwa pliku, opis: tekst dodatku (nazwa torrenta, potem pliku)"""
    if not c["s"]:
        return OK       # odcinki specjalne każdy numeruje inaczej
    linie = [x for x in str(opis or "").split("\n") if x.strip() and not STATYSTYKI.search(x)]
    plik = plik or next((x for x in reversed(linie) if odczyty(x)), "")
    # paczka kilku sezonów nie mówi, z którego jest ten plik
    torrent = [czysta(x) for x in linie if czysta(x) != czysta(plik) and not ZAKRES.search(czysta(x)) and " + " not in x]
    odcinki = odczyty(plik)
    if not odcinki:         # „06.mkv” albo sam tytuł: zostaje nazwa torrenta
        odcinki = [(czysta(plik), sezon_w_tytule(czysta(plik)), None, None)]
    wyniki = [jeden(c, *o, torrent) for o in odcinki]
    return min(wyniki, key=(OK, NIEPEWNY, ZLY).index)


def jeden(c, tytul, sezon, a, b, torrent):
    e, w_czesci, pierwszy = c["e"], c["e"] - c["od"], c["s"] == 1 and not c["od"] and not c["osobny"]
    jest = lambda *numery: a is None or any(n is not None and a <= n <= b for n in numery)
    teksty = [slowa(t) for t in (tytul, *torrent)]
    wlasny = zawiera(c["wlasne"], teksty)
    if not wlasny and zawiera(c["obce"], teksty[:1]):
        return ZLY
    czesc = any(CZESC.search(t) for t in (tytul, *torrent))
    if sezon is None:       # sezon bywa tylko w nazwie torrenta
        znane = {sezon_w_tytule(t) for t in torrent} - {None}
        sezon = znane.pop() if len(znane) == 1 else None

    # numer liczony od początku serialu; katalog i grupy mogą się rozjechać o kilka odcinków w długich seriach
    def ciagly():
        return a is not None and c["s"] > 1 and a > c["ile"] and (
            c["bez"] is not None and abs(a - c["bez"]) <= (0 if c["bez"] < 200 else c["bez"] * .03))

    if sezon == c["s"] == 1 and c["osobny"] and not wlasny and jest(e):
        return NIEPEWNY
    if sezon == c["s"]:
        # druga część sezonu bywa liczona od jedynki, ale wtedy nazwa musi to mówić
        return OK if jest(e) or ciagly() or c["od"] and (czesc or wlasny) and jest(w_czesci) else ZLY
    if sezon in c["nazwane"] and jest(w_czesci):
        return OK if wlasny or sezon not in c["sezony"] else NIEPEWNY
    if sezon is not None:
        if sezon == 1 and (wlasny and jest(w_czesci) or ciagly()):      # sezon z własnym tytułem jako „S01E06”
            return OK
        return ZLY
    if wlasny:
        return OK if jest(w_czesci, e) or ciagly() else ZLY
    if pierwszy:
        return OK if jest(e) else ZLY
    if ciagly() or a is not None and jest(e) and c["bez"] == e and not c["osobny"]:
        return OK
    return NIEPEWNY if jest(e, w_czesci, c["bez"]) else ZLY
