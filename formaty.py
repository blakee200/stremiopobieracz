"""Napisy pobrane z baz: wybór pliku z paczki i zamiana na czytelne SRT.

SRT, ASS/SSA, VTT, MicroDVD, MPL2 i TMPlayer. Zostają dialogi, tłumaczenia piosenek i szyldy; znikają efekty karaoke,
rysunki, japoński tekst piosenek łacinką i znaczniki. Naraz widać jedną kwestię, najwyżej w kilku krótkich wierszach.
"""
import io
import re
import statistics
import zipfile
from collections import Counter, defaultdict

import piosenki
import znaki

ROZSZERZENIA = (".srt", ".ass", ".ssa", ".sub", ".txt", ".vtt")
WIERSZ = 42             # tyle znaków mieści się w wierszu na telewizorze
CZESC = re.compile(r"(?i)[ ._\-(\[]*(?:cd|dvd|part|cz(?:[eę][sś][cć])?)[ ._]*(\d)\b\)?\]?")
TECHNICZNE = re.compile(r"(?i)^\W*(?:movie info\b.*|subedit b\..*|.*subedit\.(?:prv\.)?pl.*)$")
POLSKIE = re.compile("[ąćęłńśźżĄĆĘŁŃŚŹŻ]")
KLATKI = (24000 / 1001, 25.0, 30000 / 1001)


# ---------- tekst ----------
def na_tekst(b):
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16", "replace").replace("\r\n", "\n").replace("\r", "\n")
    try:
        t = b.decode("utf-8-sig")
        if re.search("Ĺ[‚›Ľş„]|Ä[…‡™]|Ăł", t):      # UTF-8 zapisane drugi raz, jakby było z Windowsa
            try:
                t = t.encode("cp1250").decode("utf-8")
            except UnicodeError:
                pass
    except UnicodeDecodeError:
        # ą, ś i ź mają w ISO-8859-2 inne kody niż w Windowsie; tam te bajty prawie nie występują
        iso, win = sum(b.count(x) for x in (b"\xb1", b"\xb6", b"\xbc")), sum(b.count(x) for x in (b"\xb9", b"\x9c", b"\x9f"))
        t = b.decode("iso-8859-2" if iso > win else "cp1250", "replace")
    return t.replace("\r\n", "\n").replace("\r", "\n")


def sekundy(x):
    return sum(float(a) * m for a, m in zip(reversed(x.strip().replace(",", ".").split(":")), (1, 60, 3600)))


def czas(t):
    ms = max(0, round(t * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def klatki(t):
    """Klatki na sekundę podane w samym pliku MicroDVD: "{1}{1}23.976" albo "movie info: ... 29.97fps"."""
    m = re.search(r"(?m)^\s*\{[01]\}\{[01]?\}\s*(\d\d(?:[.,]\d+)?)\s*$", t) or re.search(r"(?i)movie info:[^\n]*?(\d\d(?:[.,]\d+)?)\s*fps", t[:2000])
    f = float(m[1].replace(",", ".")) if m else 0
    if not 20 <= f <= 61:
        return None
    return next((k for k in KLATKI if abs(k - f) < 0.02), f)


def czy_microdvd(t):
    return len(re.findall(r"(?m)^\s*\{\d+\}\{\d*\}", t)) > 5


# ---------- odczyt ----------
def kursywa(t):
    """Z oznaczeń zostaje tylko kursywa, bo resztę wiele telewizorów pokazuje jako tekst."""
    t = re.sub(r"\{[^}]*?\\i([01])(?![a-z])[^}]*\}", lambda m: "<i>" if m[1] == "1" else "</i>", t)
    t = re.sub(r"\{[^}\n]*[\\:][^}\n]*\}", "", t)
    return re.sub(r"(?i)</?(?!i>)[a-z][^<>\n]{0,80}>", "", t)


def razem(w, v):
    return min(w["z"], v["z"]) - max(w["a"], v["a"]) > .5 * (w["z"] - w["a"])


def z_ass(t):
    """-> [(początek, koniec, tekst, szyld)]"""
    pola, wpisy, zdarzenie = ["layer", "start", "end", "style", "name", "marginl", "marginr", "marginv", "effect", "text"], [], []
    zdarzenia, naglowek = False, []
    for x in t.split("\n"):
        x = x.strip()
        if x.startswith("["):
            zdarzenia = x.lower() == "[events]"
        elif not zdarzenia:
            naglowek.append(x)
        elif x.startswith("Format:"):
            pola = [p.strip().lower() for p in x[7:].split(",")]
        elif x.startswith("Dialogue:"):
            w = dict(zip(pola, x[9:].split(",", len(pola) - 1)))
            try:
                a, z = sekundy(w["start"]), sekundy(w["end"])
            except (KeyError, ValueError):
                continue
            surowy = w.get("text", "")
            if z > a and not re.search(r"\\p[1-9]", surowy):        # \p to rysunki, nie tekst
                zdarzenie.append({"a": a, "z": z, "styl": w.get("style", "").strip(), "s": surowy})
    for w in piosenki.wszystkie(zdarzenie, naglowek):
        if "t" in w:            # piosenka złożona z liter albo sylab
            wpisy.append({"a": w["a"], "z": w["z"], "t": w["t"], "styl": w["styl"], "k": False, "pos": False, "klej": True, "piosenka": True})
        else:
            a, z, surowy = w["a"], w["z"], w["s"]
            tekst = re.sub(r"\{[^}]*\}", "", kursywa(surowy)).replace("\\h", " ").replace("\\n", " ")
            czesci = [c.strip() for c in re.sub(r"</?i>", "", tekst).split("\\N")]
            if len([c for c in czesci if c]) > 2 and all(len(c) <= 1 for c in czesci):      # napis pionowy, po literze w wierszu
                tekst = "".join(czesci)
            tekst = tekst.replace("\\N", "\n").strip()
            if re.sub(r"</?i>|\s", "", tekst):
                wpisy.append({"a": a, "z": z, "t": tekst, "styl": w["styl"], "k": bool(re.search(r"\\[kK][fo]?\d", surowy)),
                              "pos": bool(re.search(r"\\(?:pos|move|org)\(", surowy))})
    style = defaultdict(list)
    for w in wpisy:
        style[w["styl"]].append(w)
    zle = set()
    for s, l in style.items():
        sklejone = [w["t"] for w in l if "klej" in w]
        if any(POLSKIE.search(x) for x in sklejone):       # tłumaczenie piosenki, choćby styl nazywał się „karaoke”
            continue
        if len(sklejone) >= 3 and piosenki.lacinka(sklejone) and sum(any(v["styl"] != s and not v["pos"] and razem(w, v) for v in wpisy) for w in l) >= .6 * len(l):
            zle.add(s)          # wymowa, a obok jest tłumaczenie
            continue
        dl = [len(re.sub(r"</?i>|\s", "", w["t"])) for w in l]
        if re.search(r"(?i)roma(?:ji|n)?\b|romanji|kanji|japo[nń]|karaoke|\bjap\b", s.replace("_", " ").replace("~", " ")) or len(l) >= 8 and statistics.median(dl) <= 3:
            zle.add(s)          # japońskie słowa piosenki albo sylaby i litery z efektów
    # piosenka po japońsku bez zdradzającej nazwy stylu: ani jednej polskiej litery, a obok leci tłumaczenie
    for s, l in style.items():
        inne = [v for v in wpisy if v["styl"] != s and v["styl"] not in zle and not v["pos"]]
        if s not in zle and len(l) >= 4 and sum(len(w["t"]) for w in l) > 90 and not any(POLSKIE.search(w["t"]) for w in l) and any(POLSKIE.search(v["t"]) for v in inne):
            if sum(any(razem(w, v) for v in inne) for w in l) >= .7 * len(l):
                zle.add(s)
    reszta = [w for w in wpisy if w["styl"] not in zle]
    if not reszta:              # cały plik w stylu "karaoke" to po prostu zła nazwa stylu
        reszta = wpisy
    znaki = Counter()
    for w in reszta:
        znaki[w["styl"]] += 0 if w["pos"] else len(w["t"])
    glowny = znaki.most_common(1)[0][0] if znaki else ""
    zwykle = [w for w in reszta if not w["k"] and not w["pos"]]
    wynik = []
    for w in reszta:
        if w["k"] and not POLSKIE.search(w["t"]) and any(razem(w, v) for v in zwykle):
            continue            # to samo jest obok jako zwykłe tłumaczenie
        if w["pos"] and len(re.sub(r"\W", "", w["t"])) <= 2:
            continue            # pojedyncze litery z efektów
        if "piosenka" in w or piosenki.styl_piosenki(w["styl"]) and w["styl"] != glowny:      # w SRT nie ma stylów, więc piosenkę poznaje się po nutach
            wynik.append((w["a"], w["z"], piosenki.z_nuta(re.sub(r"</?i>", "", w["t"])), False))
            continue
        wynik.append((w["a"], w["z"], w["t"], w["pos"] and w["styl"] != glowny))
    return wynik


def odczytaj(b, fps=None):
    """-> [(początek, koniec, tekst, szyld)] po kolei"""
    t = na_tekst(b)
    linie, k = [x.strip() for x in t.split("\n") if x.strip()], []
    if re.search(r"(?mi)^\[events\]", t):
        k = z_ass(t)
    elif re.search(r"(?m)^\s*(?:\d+:)?\d+:\d\d[,.]\d{1,3}\s*-->", t):
        czesci = re.split(r"(?m)^\s*((?:\d+:)?\d+:\d\d[,.]\d{1,3})\s*-->\s*((?:\d+:)?\d+:\d\d[,.]\d{1,3})[^\n]*$", t)
        for n in range(1, len(czesci) - 2, 3):
            tekst = czesci[n + 2].strip("\n")
            if n + 3 < len(czesci):         # na końcu jest numer następnej kwestii
                tekst = re.sub(r"\n\s*\d+\s*$", "", "\n" + tekst.rstrip())
            k.append((sekundy(czesci[n]), sekundy(czesci[n + 1]), kursywa(tekst.replace("\\N", "\n")), False))
        k = [(w["a"], w["z"], piosenki.z_nuta(w["t"]) if "t" in w else piosenki.pionowy(w["s"]), False) for w in piosenki.wszystkie([{"a": a, "z": z, "styl": "", "s": t} for a, z, t, _ in k])]
    elif czy_microdvd(t):
        f = klatki(t) or fps or KLATKI[0]
        for x in linie:
            m = re.match(r"\{(\d+)\}\{(\d*)\}(.*)", x)
            if m and not (int(m[1]) <= 1 and re.fullmatch(r"\s*\d\d([.,]\d+)?\s*", m[3])):
                k.append((int(m[1]) / f, int(m[2]) / f if m[2] else None, ukosniki(re.sub(r"(?i)\{y:[^}]*i[^}]*\}", "/", m[3])), False))
    elif sum(bool(re.match(r"\[\d+\]\[\d*\]", x)) for x in linie) > 5:
        for x in linie:
            m = re.match(r"\[(\d+)\]\[(\d*)\](.*)", x)
            if m:
                k.append((int(m[1]) / 10, int(m[2]) / 10 if m[2] else None, ukosniki(m[3]), False))
    else:
        for x in linie:
            m = re.match(r"(\d{1,2}:\d\d:\d\d)(?:,(\d))?[:=]\s*(.*)", x) or re.match(r"(\d{1,2}:\d\d:\d\d)(),\s*(.*)", x)
            if m:
                a, tekst = sekundy(m[1]), ukosniki(m[3])
                if k and k[-1][0] == a and m[2] == "2":     # drugi wiersz tej samej kwestii
                    k[-1] = (a, None, k[-1][2] + "\n" + tekst, False)
                else:
                    k.append((a, None, tekst, False))
    k.sort(key=lambda x: x[0])
    wynik = []
    for n, (a, z, tekst, szyld) in enumerate(k):
        if z is None or z <= a:
            dalej = next((x[0] for x in k[n + 1:] if x[0] > a), a + 9)
            z = min(a + max(1.5, 0.07 * len(tekst)), dalej)
        tekst = re.sub(r"\{\d+\}\{\d*\}", " ", re.sub(r"\{(?:[^}\n]*[\\:][^}\n]*|\w)\}", "", tekst)).replace("\\", "")
        tekst = "\n".join(w for w in (re.sub(r"[ \t\u00a0]+", " ", w).strip() for w in tekst.split("\n"))
                          if re.sub(r"</?i>", "", w).strip() and not TECHNICZNE.match(w))
        if tekst:
            wynik.append((a, z, tekst, szyld))
    return znaki.z_kwestii(wynik)


def ukosniki(t):
    """Kursywa w starych formatach to "/" na początku wiersza."""
    wiersze = []
    for w in kursywa(t).split("|"):
        w = w.strip()
        if w.startswith("/"):
            w = w.strip("/").strip()
            w = f"<i>{w}</i>" if w else ""
        wiersze.append(w)
    return "\n".join(wiersze)


# ---------- wygląd ----------
def zlam(t):
    ile = max(2, -(-len(t) // WIERSZ))
    w = podziel(t, ile)
    return podziel(t, ile + 1) if max(map(len, w)) > WIERSZ and ile < 4 else w


def podziel(t, ile):
    """Dzieli długi tekst na możliwie równe wiersze, najchętniej po przecinku i nie po "w", "z", "i"."""
    slowa, wiersze = t.split(), []
    while ile > 1 and len(slowa) > 1:
        cel, naj = len(" ".join(slowa)) / ile, None
        for n in range(1, len(slowa)):
            a = " ".join(slowa[:n])
            kara = abs(len(a) - cel) + 100 * max(0, len(a) - WIERSZ)
            kara -= 5 * (a[-1] in ",.;:!?…")
            kara += 8 * (len(re.sub(r"\W", "", slowa[n - 1])) == 1)
            if naj is None or kara < naj[0]:
                naj = kara, n
        wiersze.append(" ".join(slowa[:naj[1]]))
        slowa, ile = slowa[naj[1]:], ile - 1
    return wiersze + [" ".join(slowa)]


def uloz(tekst):
    """Wiersze jednej kwestii: krótkie zostają, za długie są dzielone od nowa. Każda osoba (od myślnika) osobno."""
    pochyle = bool(re.match(r"\s*<i>", tekst))
    wiersze = [w.strip() for w in re.sub(r"</?i>", "", tekst).split("\n") if w.strip()]
    if len(wiersze) > 2 or any(len(w) > WIERSZ for w in wiersze):
        osoby = []
        for w in wiersze:
            if osoby and not re.match(r"[-–—]\s*\w", w):
                osoby[-1] += " " + w
            else:
                osoby.append(w)
        wiersze = [x for o in osoby for x in (zlam(o) if len(o) > WIERSZ else [o])]
    return [f"<i>{w}</i>" if pochyle else w for w in wiersze]


def bez_nakladania(k):
    """Naraz jedna kwestia: gdy kilka trwa jednocześnie, są pokazywane razem, szyldy na górze."""
    # drobne zachodzenie to niedokładność, a nie dwie osoby naraz
    k = sorted(k, key=lambda x: (x[0], x[1]))
    poprawione = []
    for n, (a, z, t, s) in enumerate(k):
        if not s:
            dalej = next((x[0] for x in k[n + 1:] if not x[3]), None)
            if dalej is not None and 0 < z - dalej <= .3 and dalej - a > .5:
                z = dalej
        poprawione.append((a, z, t, s))
    # ten sam tekst klatka po klatce albo w kilku warstwach
    laczone, ostatni = [], {}
    for a, z, t, s in poprawione:
        n = ostatni.get((t, s))
        if n is not None and a - laczone[n][1] <= .1:
            laczone[n][1] = max(laczone[n][1], z)
        else:
            ostatni[t, s] = len(laczone)
            laczone.append([a, z, t, s])
    granice = sorted({x for a, z, *_ in laczone for x in (a, z)})
    wynik, czynne, nr, widac = [], [], 0, Counter()
    for a, z in zip(granice, granice[1:]):
        while nr < len(laczone) and laczone[nr][0] <= a:
            czynne.append(laczone[nr])
            nr += 1
        czynne = [x for x in czynne if x[1] > a]
        if not czynne:
            continue
        rozne = [(x, piosenki.rozdziel(re.sub(r"</?i>", "", x[2]))) for x in czynne]
        spiew = [p for x, (_, p) in rozne if p][-2:]
        czynne_ = [x if not p else [*x[:2], d, x[3]] for x, (d, p) in rozne if d or not p]
        szyldy, dialog = [x for x in czynne_ if x[3]], [x for x in czynne_ if not x[3]]
        ulozone = [(uloz(x[2]), x) for x in dialog]
        # za dużo tekstu naraz: znika to, co było już widać najdłużej
        while len(ulozone) > 1 and sum(len(w) for w, _ in ulozone) > 4 and widac[id(ulozone[0][1])] >= 1:
            del ulozone[0]
        ulozone = ulozone[-3:]
        for _, x in ulozone:
            widac[id(x)] += z - a
        wiersze = [w for x, _ in ulozone for w in x]
        for x in szyldy[-2:]:
            w = " ".join(re.sub(r"</?i>", "", x[2]).split())
            w = w if re.match(r"[\[(]", w) else f"[{w}]"
            w = zlam(w) if len(w) > WIERSZ else [w]
            if len(wiersze) + len(w) <= 4 or not dialog:
                wiersze = w + wiersze
        wiersze = [f"♪ {w} ♪" for p in spiew for w in uloz(p)] + wiersze
        tekst = "\n".join(wiersze)
        if wynik and wynik[-1][2] == tekst and a - wynik[-1][1] < .001:
            wynik[-1][1] = z
        else:
            wynik.append([a, z, tekst])
    # mignięcia: krótki kawałek oddaje swój czas sąsiadowi, z którym się styka
    n = 0
    while n < len(wynik):
        a, z, _ = wynik[n]
        if z - a < .4:
            if n + 1 < len(wynik) and wynik[n + 1][0] - z < .001:
                wynik[n + 1][0] = a
                del wynik[n]
                continue
            if n and a - wynik[n - 1][1] < .001:
                wynik[n - 1][1] = z
                del wynik[n]
                continue
        n += 1
    return wynik


def zapisz(k):
    return "\n".join(f"{n}\n{czas(a)} --> {czas(z)}\n{t}\n" for n, (a, z, t) in enumerate(k, 1))


def czytelne(b, fps=None):
    """Dowolny plik z napisami -> uporządkowane SRT ("" = to nie są napisy)."""
    return zapisz(bez_nakladania(odczytaj(b, fps)))


# ---------- paczki ----------
def slowa(t):
    return set(re.findall(r"[a-z0-9]+", t.lower()))


def z_zip(b):
    """-> [(nazwa, zawartość)] plików, które mogą być napisami"""
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        return [(x.filename, z.read(x)) for x in z.infolist() if x.filename.lower().endswith(ROZSZERZENIA)
                and not x.filename.startswith("__MACOSX") and x.file_size < 10_000_000][:60]


def polacz(czesci, dlugosc):
    """Film na dwóch albo trzech płytach: czasy każdej liczą się od zera, a gdzie zaczyna się następna, wiadomo tylko mniej więcej."""
    razem, od, poczatki = [], 0.0, []
    zapas = 5.0
    if dlugosc:         # napisy końcowe są tylko na ostatniej płycie; przerwy między płytami dzielą się po równo
        suma = sum(c[-1][1] for c in czesci)
        zapas = min(60.0, max(1.0, (dlugosc - suma) / (len(czesci) + 2)))
    for c in czesci:
        poczatki.append(od)
        razem += [(a + od, z + od, t, s) for a, z, t, s in c]
        od += c[-1][1] + zapas
    return razem, poczatki


def wersje(b, odcinek=None, wydanie="", fps=None, dlugosc=0, nr_odcinka=lambda nazwa: None):
    """Wszystkie napisy z pobranego pliku, od najbardziej pasujących do wydania. W paczce bywają wersje do kilku wydań filmu,
    z różnymi czasami, wersja z efektami i plik „przeczytaj”. -> [(nazwa, srt, początki sklejonych płyt albo [])]"""
    pliki = z_zip(b) if b[:2] == b"PK" else [("", b)]
    if odcinek is not None and len(pliki) > 1:
        numery = {n: nr_odcinka(re.split(r"[\\/]", n)[-1].rsplit(".", 1)[0].replace("_", " ")) for n, _ in pliki}
        moje = [x for x in pliki if numery[x[0]] == odcinek]
        # plik bez numeru może być do tego odcinka, dopóki żaden inny nie ma numeru
        pliki = moje or ([] if any(v is not None for v in numery.values()) else pliki)
    gotowe = []
    for nazwa, tresc in pliki:
        k = odczytaj(tresc, fps)
        if len(k) >= 3:
            gotowe.append((nazwa, k, tresc))
    plyty = defaultdict(dict)
    if odcinek is None:
        for nazwa, k, _ in gotowe:
            m = CZESC.search(nazwa)
            if m:
                plyty[nazwa[:m.start()] + nazwa[m.end():]][int(m[1])] = k
    wynik = []
    for nazwa, c in plyty.items():
        if len(c) > 1 and sorted(c) == list(range(1, len(c) + 1)):
            wynik.append((nazwa, *polacz([c[n] for n in sorted(c)], dlugosc)))
    if not wynik:
        cel, pelne = slowa(wydanie), max((len(k) for _, k, _ in gotowe), default=0)
        def kolejnosc(x):
            s = slowa(x[0])
            return -10 * len(cel & s) + 25 * bool(s & {"karaoke", "efekty", "fx"}) + 200 * (len(x[1]) < pelne / 2) - len(x[1]) / 1000
        gotowe.sort(key=kolejnosc)
        wynik = [(n, k, []) for n, k, _ in gotowe]
        # stary format liczy klatki; bez podanej prędkości napisy mogły powstać do filmu z inną niż ten
        for n, k, tresc in gotowe[:1]:
            t = na_tekst(tresc)
            if czy_microdvd(t) and not klatki(t):
                wynik += [(f"{n} ({f:.2f} kl./s)".strip(), odczytaj(tresc, f), []) for f in KLATKI if abs(f - (fps or KLATKI[0])) > .1]
    znane, bez_powtorek = [], []
    for nazwa, k, plyty in wynik:
        a = [x[0] for x in k]
        if not any(len(a) == len(z) and max(abs(p - q) for p, q in zip(a, z)) < .15 for z in znane):
            znane.append(a)
            bez_powtorek.append((nazwa, zapisz(bez_nakladania(k)), plyty))
    return bez_powtorek
