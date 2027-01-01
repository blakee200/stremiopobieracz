"""Znaki wodne w napisach: podpisy grup i tłumaczy, adresy stron z napisami i reklamy. Same zasady, bez pracy na filmach.

Dwa sposoby: po treści, np. „[Mioro-Subs]” albo „Tłumaczenie: Janek”, i po czasie, gdy ten sam tekst wisi na ekranie
przez dużą część odcinka. W razie wątpliwości tekst zostaje, bo lepszy jeden podpis za dużo niż brak kwestii."""
import re
from collections import Counter, defaultdict

import formaty
import piosenki

WERSJA = 2              # podnieś po zmianie zasad: biblioteka zostanie przejrzana jeszcze raz
WISI_S = 240            # nikt nie mówi jednej kwestii przez cztery minuty
WISI_RAZEM_S = 150      # znak pojawiający się z przerwami: tyle razem...
WISI_CZESC = 0.25       # ...i taka część odcinka
SKRAJ_S = 330           # podpisy tłumaczy są przed openingiem, w nim albo na końcu
MAKS_ROZNYCH = 40       # tyle różnych tekstów naraz to już nie znaki wodne, tylko pomyłka zasad

STRONY = (r"(?:open|pod|sub|yify|yts|addic7ed|napi|anime|hata|ansi|tv|legendas|sous|un|fan|grupa)[\w-]*(?:napisy|subs?|subtitles?|projekt|scene)[\w-]*\.(?:org|com|net|pl|eu|info|tv|xyz|io|me|co|to)"
          r"|(?:opensubtitles|osdb|napiprojekt|napisy24|animesub|kinomania|podnapisi|subscene|subdl|subsource|addic7ed|yts|yify\w*|tvsubtitles|ansi|animezone|hatak)\.(?:org|com|net|pl|eu|info|link|net|tv|mx|am|lt|me|si)")
STRONA = re.compile(rf"(?i)(?:\b|www\.)(?:{STRONY})\b")
ADRES = re.compile(r"(?i)(?:https?://|www\.|discord\.gg/|\b[\w-]+\.(?:pl|com|net|org|info|eu|gg|tv)\b)\S*|\S+@\S+\.\w{2,}")
REKLAMA = re.compile(r"""(?ix)
    \b(?:open\s?subtitles|napi\s?projekt|napisy24|animesub)\b.*\b(?:vip|reklam\w*|ads?|aplikacj\w+|app|pobran\w+|pobierz|download\w*)\b
  | \bzosta[ńn]\ (?:członkiem|użytkownikiem)\ vip\b | \bbecome\ (?:a\ )?vip\ member\b | \bremove\ all\ ads\b | \busun(?:ąć|)\ wszystkie\ reklamy\b
  | \badvertise\ your\ product\b | \bzareklamuj\ (?:swój|tutaj)\b | \brate\ this\ subtitle\b | \boceń\ te\ napisy\b | \bhelp\ other\ users\ to\ choose\ the\ best\ subtitles\b
  | \bnapisy\ (?:zostały\ )?(?:pobrane|ściągnięte)\ (?:z|ze|przy)\b | \bdarmowe\ napisy\b.*\bdo\b | \b(?:downloaded|subtitles)\ from\ (?:www\.|https?:)
  | \bsubskrybuj\b.*\b(?:discord|patreon|facebook)\b | \b(?:zapraszamy|dołącz)\b.*\b(?:discord\w*|facebook\w*|stronę|serwer\w*)\b.*\b(?:grup\w+|napis\w+|sub\w*)\b""")
# co ktoś zrobił przy napisach; po tym jest dwukropek albo „by”, „przez” i nazwa
ROLA = (r"(?:t[łl]umacz(?:enie|y[łl]a?|ka)?|przet[łl]umaczy[łl]a?|przek[łl]ad|napisy|korekta|korektor(?:ka)?|poprawki|synchro(?:nizacja)?|dopasowanie|timing|timer|typesett?ing|typesetter|typesetting"
        r"|edycja|karaoke|kara|efekty|fx|skrypt|stylizacja|uploader|release|kodowanie|enkoding|encoding|encod(?:e|er)|qc|raw|"
        r"translat(?:ion|ed|or)|subtitles?|subs|subbed|sync(?:hroni[sz]ed|ed)?|corrections?|corrected|edit(?:ed|ing|or)?|ripped|resync(?:ed)?)")
ROLA_DOPISEK = r"(?:\s+(?:ze?\s+s[łl]uchu|ze?\s+(?:j[ęe]zyka\s+)?(?:angielskiego|japo[ńn]skiego)|polskie|do\s+wersji|piosen\w+|tekstu|napis[óo]w|czasowa|jpn?|eng?))?"
ROLE = rf"{ROLA}{ROLA_DOPISEK}(?:\s*(?:,|/|&|\+|\bi\b|\boraz\b|\band\b)\s*{ROLA}{ROLA_DOPISEK})*"
PODPIS_ROLI = re.compile(rf"(?i:^\W*{ROLE})\s*(?P<jak>:|(?i:-?\s*\bby\b:?)|(?i:\bprzez\b:?)|(?i:(?:wykona[łl]a?|przygotowa[łl]a?|zrobi[łl]a?):?))\s*(?P<kto>\S.*)$")
WYKONANIE = re.compile(r"(?i)^\W*(?:polskie\s+)?(?:napisy|t[łl]umaczenie)\s+(?:zosta[łl][yo]\s+)?(?:wykonan|przygotowan|stworzon|zrobion|opracowan)[aey]\s+(?:przez|dla|by)\b")
SAMA_ROLA = re.compile(rf"(?i)^\W*{ROLE}\s*:\s*$")
SPOJNIK = {"i", "oraz", "and", "aka", "z", "the", "of", "from", "for", "dla", "from:"}
# człon nazwy grupy: Mioro-Subs, SubsPlease, DB-Subs, GrupaFansub, Erai-raws
CZLON = re.compile(r"^(?:[\w.'!]+[-_.])*(?:(?:[A-Z0-9][\w.'!]*)?(?i:fan)?(?i:sub(?:s|bers|ber|bing))|Subs[A-Z]\w*|(?i:\w*fansubs?\w*|\w*fansuberzy|\w+-raws|horriblesubs|subsplease))$")
NAWIAS = re.compile(r"[\[({<【]\s*([^\[\](){}<>【】]{2,45}?)\s*[\])}>】]")
TAGI = re.compile(r"\{[^}]*\}|</?[a-zA-Z][^<>]*>")


def goly(t):
    return re.sub(r"\s+", " ", TAGI.sub("", t)).strip()


def grupa(t, w_nawiasie=False):
    """Czy cały ten krótki tekst to nazwa grupy: „Mioro-Subs”, „SubsPlease”, „Good Fansubs Group”."""
    s = re.sub(r"^\W+|\W+$", "", t).split()
    if not 1 <= len(s) <= 4 or not any(CZLON.match(x) for x in s):
        return False
    if re.search(r"[?!,;…]|\.\.", t) and not w_nawiasie:       # „Subs!” to okręty podwodne
        return False
    if len(s) == 1:
        return not re.fullmatch(r"(?i)sub(?:s|ber|bers|bing)", s[0])
    return all(x[0].isupper() or x[0].isdigit() or x in "&+x-" or x.lower() in SPOJNIK or CZLON.match(x) for x in s)


def nazwy(t):
    """Czy to same nazwy albo pseudonimy, a nie zdanie: „Janek & Kasia_92”, „Jan Kowalski”."""
    t = ADRES.sub("X", t).strip()
    if len(t) > 70 or re.search(r"[?!…]|\.\.|[.]$", t):
        return False
    s = [x.strip("[](){}\"'„”.:|~*-=<>") for x in re.split(r"[\s,/&+]+", t)]
    s = [x for x in s if x]
    return 0 < len(s) <= 7 and all(x[0].isupper() or x[0].isdigit() or x.lower() in SPOJNIK or re.search(r"[\d_@.]", x) for x in s) \
        and any(x.lower() not in SPOJNIK for x in s)


def wiersz(t, skraj=False):
    """Czy ten wiersz to znak wodny. skraj: początek albo koniec odcinka, gdzie podpisują się tłumacze."""
    t = goly(t)
    if not re.search(r"\w", t):
        return False
    w = t.strip(" \t-–—~*=|♪♫#")
    if grupa(w, bool(NAWIAS.fullmatch(w))) or REKLAMA.search(w) or WYKONANIE.match(w):
        return True
    if STRONA.search(w):
        reszta = re.findall(r"\w+", STRONA.sub("", w))
        return len(reszta) <= 12
    m = PODPIS_ROLI.match(w.strip("[](){}<>"))
    if m and (ADRES.search(m["kto"]) or grupa(m["kto"])):
        return True
    if skraj:
        if m and nazwy(m["kto"]):
            return True
        return bool(ADRES.fullmatch(w.strip("[](){}<> ")))
    return False


def bez_dopisku(t):
    """„[Mioro-Subs] Dlaczego…” -> „Dlaczego…”. Tylko nawias na początku albo na końcu wiersza."""
    def zamien(m):
        return "" if grupa(m[1], True) or STRONA.fullmatch(m[1]) else m[0]
    p = NAWIAS.search(t)
    if not p:
        return t
    przed, po = goly(t[:p.start()]), None
    if not przed:
        t2 = t[:p.start()] + zamien(p) + t[p.end():]
        if t2 != t:
            return re.sub(r"^((?:<[^>]*>|\{[^}]*\})*)\s+", r"\1", t2)
    for po in NAWIAS.finditer(t):
        pass
    if po and not goly(t[po.end():]) and zamien(po) == "":
        return t[:po.start()].rstrip() + t[po.end():]
    return t


def wiersze(lista, skraj=False, wisi=()):
    """Wiersze jednej kwestii -> (te, które zostają, teksty usunięte)"""
    zostaja, usuniete, n = [], [], 0
    while n < len(lista):
        w, ile = lista[n], 1
        if skraj and n + 1 < len(lista) and SAMA_ROLA.match(goly(w)) and nazwy(goly(lista[n + 1])):
            ile = 2             # „Tłumaczenie:” i nazwa pod spodem
        if ile == 2 or goly(w) in wisi or wiersz(w, skraj):
            usuniete += [goly(x) for x in lista[n:n + ile]]
        else:
            nowy = bez_dopisku(w)
            if nowy != w:
                usuniete.append(goly(w)[:80])
            if goly(nowy) or nowy == w:
                zostaja.append(nowy)
        n += ile
    # zdanie reklamy złamane na dwa wiersze poznaje się dopiero w całości
    if zostaja and len(lista) <= 3 and len(goly(" ".join(lista))) < 160 and REKLAMA.search(goly(" ".join(lista))) and not any(re.match(r"\s*[-–—]", goly(x)) for x in zostaja):
        usuniete, zostaja = [goly(x) for x in lista], []
    return zostaja, usuniete


def wiszace(k):
    """[(początek, koniec, wiersze)] -> teksty, które są na ekranie podejrzanie długo"""
    odcinki, a0, z0 = defaultdict(list), min((x[0] for x in k), default=0), max((x[1] for x in k), default=0)
    for a, z, w in sorted(k, key=lambda x: x[0]):
        for t in {goly(x) for x in w}:
            if len(re.findall(r"[^\W\d_]", t)) < 3:
                continue
            o = odcinki[t]
            if o and a - o[-1][1] <= 3:
                o[-1][1] = max(o[-1][1], z)
            else:
                o.append([a, z])
    wynik = set()
    for t, o in odcinki.items():
        razem = sum(z - a for a, z in o)
        if max(z - a for a, z in o) >= WISI_S or razem >= WISI_RAZEM_S and razem >= WISI_CZESC * (z0 - a0):
            wynik.add(t)
    return wynik


def granice(k):
    """-> funkcja: czy kwestia zaczynająca się w tej chwili jest na skraju odcinka"""
    koniec = max((x[1] for x in k), default=0)
    return lambda a: a <= SKRAJ_S or a >= koniec - SKRAJ_S


def za_duzo(usuniete, wszystkie, wisi):
    rozne = {t for t in usuniete if t not in wisi}
    return len(rozne) > MAKS_ROZNYCH or len(rozne) > 0.3 * max(20, len(wszystkie))


def z_kwestii(k):
    """[(początek, koniec, tekst, ...)] z formaty.odczytaj -> to samo bez znaków wodnych"""
    pary = [(x[0], x[1], x[2].split("\n")) for x in k]
    wisi, skraj, wynik, usuniete = wiszace(pary), granice(pary), [], []
    for x, (a, _, w) in zip(k, pary):
        zostaja, u = wiersze(w, skraj(a), wisi)
        usuniete += u
        if not u:
            wynik.append(x)
        elif zostaja:
            wynik.append((*x[:2], "\n".join(domknij(zostaja, x[2])), *x[3:]))
    return k if za_duzo(usuniete, {t for *_, w in pary for t in w}, wisi) else wynik


def domknij(zostaja, bylo):
    """Kursywa otwarta w usuniętym wierszu nie może zniknąć ani zostać bez końca."""
    t = "\n".join(zostaja)
    a, z = len(re.findall(r"(?i)<i>", t)), len(re.findall(r"(?i)</i>", t))
    return (("<i>" if z > a else "") + t + ("</i>" if a > z else "")).split("\n")


# ---------- całe pliki ----------
CZAS_SRT = re.compile(r"(?m)^[ \t]*((?:\d+:)?\d+:\d\d[,.]\d{1,3})[ \t]*-->[ \t]*((?:\d+:)?\d+:\d\d[,.]\d{1,3})([^\n]*)$")


def bez_liter(k):
    """Piosenki rozbite na litery: wiersze, które da się złożyć, są znowu całe, a reszta liter znika. -> (kwestie, ile zmieniono)"""
    wynik, zostaly = [], 0
    for x in piosenki.wszystkie([{"a": a, "z": z, "styl": "", "s": "\n".join(w), "x": (a, z, w, c)} for a, z, w, c in k]):
        if "t" in x:
            wynik.append((x["a"], x["z"], [piosenki.z_nuta(x["t"])], (formaty.czas(x["a"]), formaty.czas(x["z"]), "")))
            continue
        a, z, w, c = x["x"]
        prosty = piosenki.pionowy(x["s"])
        zostaly += prosty == x["s"]
        wynik.append((a, z, w if prosty == x["s"] else [prosty], c))
    return wynik, len(k) - zostaly


def srt(t):
    """-> (tekst SRT bez znaków wodnych, Counter usuniętych tekstów). Czasy i znaczniki dialogów zostają co do znaku."""
    cz = CZAS_SRT.split(t)
    k = []
    for n in range(1, len(cz) - 3, 4):
        tekst = cz[n + 3].strip("\n")
        if n + 4 < len(cz):             # na końcu jest numer następnej kwestii
            tekst = re.sub(r"\n[ \t]*\d+[ \t]*$", "", "\n" + tekst.rstrip()).strip("\n")
        k.append((formaty.sekundy(cz[n]), formaty.sekundy(cz[n + 1]), [x for x in tekst.split("\n") if x.strip()], (cz[n], cz[n + 1], cz[n + 2])))
    k, litery = bez_liter(k)
    wisi, skraj, wynik, usuniete = wiszace([x[:3] for x in k]), granice(k), [], []
    poprzednia_cieta = False
    for a, z, w, c in k:
        zostaja, u = wiersze(w, skraj(a), wisi)
        usuniete += u
        if u:
            zostaja = domknij(zostaja, w) if zostaja else []
        if u and not zostaja:
            poprzednia_cieta = True
            continue
        # szyld dzielił jedną kwestię na kawałki; bez niego znowu jest jedna
        if wynik and (u or poprzednia_cieta) and wynik[-1][1] == zostaja and abs(a - wynik[-1][0]) < .002:
            wynik[-1][0], wynik[-1][2] = z, (wynik[-1][2][0], c[1], c[2])
        else:
            wynik.append([z, zostaja, c])
        poprzednia_cieta = bool(u)
    if za_duzo(usuniete, {t for _, _, w, _ in k for t in w}, wisi):
        wynik, usuniete = [[z, w, c] for _, z, w, c in k], []
    if not usuniete and not litery:
        return t, Counter()
    usuniete += ["(litery z piosenki)"] * litery
    return "\n".join(f"{n}\n{a} --> {z}{r}\n" + "\n".join(w) + "\n" for n, (_, w, (a, z, r)) in enumerate(wynik, 1)), Counter(usuniete)


def ass(t):
    """-> (tekst ASS bez znaków wodnych, Counter usuniętych tekstów). Zostają style, czcionki i pozycje."""
    pola, zdarzenia, k = [], False, []
    linie = t.split("\n")
    for nr, x in enumerate(linie):
        s = x.strip()
        if s.startswith("["):
            zdarzenia = s.lower() == "[events]"
        elif zdarzenia and s.startswith("Format:"):
            pola = [p.strip().lower() for p in s[7:].split(",")]
        elif zdarzenia and s.startswith("Dialogue:") and pola:
            c = s[9:].split(",", len(pola) - 1)
            w = dict(zip(pola, c))
            try:
                a, z = formaty.sekundy(w["start"]), formaty.sekundy(w["end"])
            except (KeyError, ValueError):
                continue
            if len(c) == len(pola):
                k.append((a, z, re.split(r"\\N", c[-1]), nr, s[:len(s) - len(c[-1])], bool(re.search(r"\\p[1-9]", c[-1]))))
    tekstowe = [x for x in k if not x[5]]
    wisi, skraj, usuniete, usun = wiszace([x[:3] for x in tekstowe]), granice(tekstowe), [], set()
    for a, z, w, nr, przed, rysunek in k:
        if rysunek:             # logo grupy narysowane kreskami
            if z - a >= WISI_S:
                usun.add(nr)
                usuniete.append("(rysunek)")
            continue
        zostaja, u = wiersze(w, skraj(a), wisi)
        usuniete += u
        if u and not zostaja:
            usun.add(nr)
        elif u:                 # znaczniki z usuniętego wiersza, np. kursywa albo pozycja, dotyczą też reszty
            pierwszy = re.match(r"(?:\{[^}]*\})*", w[0])[0]
            tekst = "\\N".join(zostaja)
            linie[nr] = przed + (tekst if tekst.startswith(pierwszy) else pierwszy + tekst)
    if not usuniete or za_duzo(usuniete, {t for _, _, w, *_ in tekstowe for t in w}, wisi):
        return t, Counter()
    return "\n".join(x for nr, x in enumerate(linie) if nr not in usun), Counter(usuniete)


def plik(b, rozszerzenie):
    """Zawartość pliku .srt albo .ass -> (nowa zawartość | None, gdy nie ma czego usuwać, Counter usuniętych tekstów)"""
    t = formaty.na_tekst(b)
    nowy, usuniete = (ass if rozszerzenie.lower() in (".ass", ".ssa") else srt)(t)
    return (nowy.encode("utf-8") if usuniete else None), usuniete
