"""Piosenki z efektami karaoke: z pojedynczych liter i sylab rozrzuconych po ekranie powstają z powrotem zwykłe wiersze.

W openingach i endingach każda litera bywa osobną kwestią z własnym miejscem na obrazie. Bez tych miejsc litery stają
jedna pod drugą. Tu są układane z powrotem według położenia, a przerwy między słowami wynikają z odstępów.
Gdy słów nie da się odtworzyć (zostały same litery bez miejsc i bez spacji), taki wiersz znika."""
import re
import statistics
from collections import defaultdict, deque

PRZERWA = .4            # tyle po ostatniej literze wiersz jest na pewno skończony
CO_ILE = 5              # co tyle sekund napisów oddajemy gotowe wiersze, żeby odtwarzacz nie czekał na koniec piosenki
DLUGIE = 14             # dłuższy kawałek to słowo albo szyld, a nie część efektu
CJK = re.compile("[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uff66-\uff9f]")
SPACJA = .27            # szerokość przerwy między słowami
SPOLGLOSKA = re.compile("(?i)[bcćdfghjklłmnńpqrsśtvxyźż]")
LICZBA = r"\s*(-?\d*\.?\d+)\s*"
POS = re.compile(rf"\\pos\({LICZBA},{LICZBA}\)")
MOVE = re.compile(rf"\\move\({LICZBA},{LICZBA},{LICZBA},{LICZBA}[,)]")
RYSUNEK = re.compile(r"\\p[1-9]")
# szerokości liter w częściach wysokości pisma; w różnych krojach proporcje są podobne
SZEROKOSCI = {z: w for w, l in ((.22, "ijl'|.,:;!"), (.28, "ftI /\\()[]-łł"), (.35, "r\"*"), (.5, "ckszvxyJćśźżky"), (.56, "abdeghnopquL?0123456789ąęńóöü"),
                                (.63, "FTZŻŹŁ"), (.67, "ABEKPSVXYĄĘŚ"), (.73, "CDHNRUĆŃwÜ"), (.79, "GOQÓÖ"), (.84, "mM"), (.95, "W")) for z in l}


def szerokosc(t):
    return sum(1 if CJK.match(z) else SZEROKOSCI.get(z, .56) for z in t)


def goly(t):
    return re.sub(r"</?[a-zA-Z][^<>\n]{0,80}>", "", re.sub(r"\{[^}]*\}", "", t)).replace("\\h", " ").replace("\u00a0", " ")


def ile(t):
    return len(re.findall(r"\w", t))


def norma(t):
    return re.sub(r"\W", "", t.lower())


def pionowy(t):
    """Napis ustawiony pionowo, z jedną literą w każdym wierszu -> zwykły wiersz. Inny tekst zostaje bez zmian."""
    w = [x.strip() for x in goly(t).split("\n")]
    while w and not w[0]:
        del w[0]
    while w and not w[-1]:
        del w[-1]
    if len([x for x in w if x]) > 2 and all(len(x) <= 1 for x in w) and sum(map(ile, w)) > 2:
        return re.sub(r" +", " ", "".join(x or " " for x in w))
    return t


NUTA = "♪♫♬"
STYL = re.compile(r"(?i)(?<![a-z])(?:op|ed|opening|ending|songs?|insert|lyrics?|kara|karaoke|romaji|piosenk[aię]|tekst piosenki|(?:op|ed)(?:pl|eng?|jp|tl|rom\w*|kara))\d*(?![a-z])")
DIALOG = re.compile(r"(?i)default|main|dial|ital|flash|narr|think|thought|mysl|myśl|top|alt|sign|szyld|tyt|title|norm")


def styl_piosenki(s):
    s = re.sub(r"(?<=[a-z])(?=[A-Z])|[_~\-.]", " ", s)
    return bool(STYL.search(s)) and not re.search(r"(?i)sign|szyld|title|tyt|credit", s)


def z_nuta(t):
    """Tak piosenka jest oznaczona w SRT, gdzie nie ma stylów: z nutą na początku i na końcu."""
    t = t.strip()
    return t if t[:1] in NUTA else f"♪ {t} ♪"


def bez_nut(t):
    return "\n".join(x for x in (w.strip(f"{NUTA} \t") for w in t.split("\n")) if x)


def rozdziel(t):
    """Kwestia z nutami -> (dialog, piosenka). Bez nut: (t, "")"""
    if not t or not any(z in t for z in NUTA):
        return t, ""
    wiersze, dialog, piosenka, n = t.split("\n"), [], [], 0
    while n < len(wiersze):
        w = wiersze[n].strip()
        if w[:1] not in NUTA or not w:
            dialog.append(wiersze[n])
            n += 1
            continue
        k = n
        while w[-1] not in NUTA or len(w) < 2:      # piosenka w kilku wierszach ma drugą nutę dopiero na końcu
            k += 1
            if k >= len(wiersze) or wiersze[k].strip()[:1] in NUTA:
                k = n
                break
            w = wiersze[k].strip() or " "
        piosenka += wiersze[n:k + 1]
        n = k + 1
    return "\n".join(dialog).strip(), bez_nut("\n".join(piosenka))


def lacinka(wiersze):
    """Czy to japońskie słowa zapisane naszymi literami."""
    s = [x for w in wiersze for x in re.findall(r"[^\W\d_]+", w.lower())]
    return len(s) >= 6 and sum(bool(re.fullmatch(r"(?:(?:[kstnhmrgzdbpjfwyv]|[kgnhbpmrsjtc]y|sh|ch|ts|kk|ss|tt|pp|ssh|tch|cch|tts)?[aeiouāīūēō]|n)+", x)) for x in s) >= .85 * len(s)


def wspolne(a, b):
    """Jaka część krótszego z dwóch kawałków przypada na czas drugiego."""
    krotszy = min(a["z"] - a["a"], b["z"] - b["a"])
    return (min(a["z"], b["z"]) - max(a["a"], b["a"])) / max(krotszy, .01)


class Sklejacz:
    """dodaj() przyjmuje kwestie od najwcześniejszej i oddaje gotowe, koniec() oddaje resztę.
    Kwestia: {"a", "z", "styl", "s": surowy tekst ze znacznikami}. Wynik: ta sama kwestia albo {"a", "z", "styl", "t"} ze sklejonym wierszem."""

    def __init__(self):
        self.wys, self.style, self.pola = 288.0, {}, []
        self.litery, self.luzne = [], []
        self.zwykle, self.ostatnie = deque(maxlen=60), deque(maxlen=20)
        self.skale = defaultdict(lambda: deque(maxlen=400))
        self.nr, self.sprawdzone, self.od = 0, 0.0, {}

    def naglowek(self, x):
        m = re.match(r"(?i)PlayResY:\s*(\d+)", x)
        if m and int(m[1]):
            self.wys = float(m[1])
        elif x.startswith("Format:") and not self.style:
            self.pola = [p.strip().lower() for p in x[7:].split(",")]
        elif x.startswith("Style:"):
            w = dict(zip(self.pola, [p.strip() for p in x[6:].split(",")]))
            try:
                self.style[w["name"].lstrip("*")] = float(w.get("fontsize") or 0), int(w.get("alignment") or 2)
            except (KeyError, ValueError):
                pass

    # ---------- przyjmowanie ----------
    def dodaj(self, k):
        self.nr += 1
        out = self._oddaj(k["a"])
        surowy = k["s"].replace("\n", "\\N")
        if RYSUNEK.search(surowy):
            return [*out, k]
        tekst = re.sub(r"\\[Nn]", "\n", goly(surowy))
        t, p, m = tekst.strip(), POS.search(surowy), MOVE.search(surowy)
        if (p or m) and t and "\n" not in t and not re.search(r"\s", t) and len(t) <= DLUGIE:
            styl = k["styl"].lstrip("*")
            fs, an = self.style.get(styl, (0, 2))
            n, w = re.findall(r"\\an([1-9])", surowy), re.findall(r"\\fs(\d+\.?\d*)", surowy)
            fs = float(w[0]) if w and float(w[0]) else fs or self.wys / 15
            punkty = [(float(p[1]), float(p[2]))] if p else [(float(m[3]), float(m[4])), (float(m[1]), float(m[2]))]
            self.litery.append({"a": k["a"], "z": k["z"], "t": t, "spacja": (tekst[:1].isspace(), tekst[-1:].isspace()), "styl": styl, "p": punkty,
                                "fs": fs, "an": int(n[0]) if n else an, "nr": self.nr, "k": k})
            return out
        wiersze = [x.strip() for x in t.split("\n") if x.strip()]
        if not (p or m) and wiersze and (len(wiersze) == 1 and len(t) <= 5 or len(wiersze) > 1 and all(ile(x) <= 1 and len(x) <= 2 for x in wiersze)):
            self.luzne.append({"a": k["a"], "z": k["z"], "t": tekst, "wiersze": wiersze, "styl": k["styl"], "nr": self.nr, "k": k})
            return out
        if t:
            self.zwykle.append((k["a"], k["z"], norma(t)))
        return [*out, k]

    def _oddaj(self, teraz):
        out = []
        if self.luzne and (teraz > max(x["z"] for x in self.luzne[-40:]) + PRZERWA or len(self.luzne) > 3000):
            out += self._luzne()
        if self.litery and (teraz - self.sprawdzone > CO_ILE or teraz < self.sprawdzone):
            self.sprawdzone = teraz
            out += self._litery(teraz - PRZERWA)
        return out

    def koniec(self):
        return self._luzne() + self._litery(float("inf"))

    # ---------- litery z miejscem na obrazie ----------
    def _litery(self, granica):
        """Wiersze, które skończyły się przed podaną chwilą. Reszta czeka na dalsze litery."""
        if not self.litery:
            return []
        grupy = self._grupy(self._miejsca())
        duze = [g for g in grupy if len(g["l"]) >= 3]
        for g in duze:          # stary wiersz odlatuje, gdy nowy już wlatuje; bez efektów wystarczy jeden naraz
            for n in duze:
                if n["styl"] == g["styl"] and abs(n["y"] - g["y"]) < .5 * g["l"][0]["fs"] and 0 < g["z"] - n["a"] <= 1.6 and n["a"] - g["a"] > .5 * (g["z"] - g["a"]):
                    g["do"] = min(g.get("do", 1e9), (g["z"] + n["a"]) / 2)
                    self.od[min(s["e"][0]["nr"] for s in n["l"])] = g["do"]
        gotowe, self.litery = [g for g in grupy if g["z"] < granica], [e for g in grupy if g["z"] >= granica for s in g["l"] for e in s["e"]]
        self.litery.sort(key=lambda e: e["nr"])
        udane, reszta = [], []
        rzedy = [self._rzad(g) for g in gotowe]         # najpierw wszystkie, bo z wielu wierszy lepiej widać, jak szerokie są przerwy
        for g, r in zip(gotowe, rzedy):
            w = self._wiersz(g, r and self._slowa(g["styl"], *r))
            if w:
                udane.append(w)
            else:
                reszta += g["l"]
        pion = []
        for s in sorted(reszta, key=lambda s: (s["a"], s["nr"])):       # litery jedna pod drugą także na obrazie
            g = next((g for g in pion if g["styl"] == s["styl"] and abs(g["l"][0]["x"] - s["x"]) < .3 * s["fs"] and wspolne(g["l"][0], s) >= .5), None)
            if g:
                g["l"].append(s)
                g["a"], g["z"] = min(g["a"], s["a"]), max(g["z"], s["z"])
            else:
                pion.append({"styl": s["styl"], "a": s["a"], "z": s["z"], "l": [s]})
        slowa = []
        for g in pion:
            w = self._wiersz(g, self._kolumna(g))
            if w:
                udane.append(w)
            else:               # pojedyncze litery to resztki efektów, a słowa to szyldy
                slowa += [s for s in g["l"] if ile(s["t"]) > 1]
        out = []
        for w in sorted(udane, key=lambda w: w["a"]):
            n = norma(w["t"])
            if CJK.search(w["t"]) and 2 * len(CJK.findall(w["t"])) >= ile(w["t"]):      # japońskie znaki, a tłumaczenie i wymowa są osobno
                continue
            if any(n in t and min(w["z"], z) - max(w["a"], a) > .5 * min(w["z"] - w["a"], z - a) for a, z, t in self.zwykle):
                continue            # cały wiersz jest obok jako zwykła kwestia
            self.ostatnie = deque((x for x in self.ostatnie if x[1] > w["a"] - 60), 20)
            if any(n in t and w["z"] <= z + .6 and w["a"] >= a - .6 for a, z, t in self.ostatnie):
                continue            # druga warstwa albo resztka tego samego wiersza
            self.ostatnie.append((w["a"], w["z"], n))
            out.append(w)
        wiersze = [*self.zwykle, *self.ostatnie]
        zwykle = [e["k"] for s in slowa if not any(norma(s["t"]) in t and min(s["z"], z) - max(s["a"], a) > 0 for a, z, t in wiersze) for e in s["e"]]
        return sorted(out + zwykle, key=lambda k: k["a"])

    def _miejsca(self):
        """Ta sama litera w tym samym miejscu, przed podświetleniem, w trakcie i po, to jedno miejsce w wierszu."""
        blisko, otwarte, wynik = max(1.0, self.wys / 480), defaultdict(list), []
        for e in sorted(self.litery, key=lambda e: (e["a"], e["nr"])):
            klucz, naj, s = (e["styl"], e["t"]), 9e9, None
            otwarte[klucz] = [s for s in otwarte[klucz] if e["a"] - s["z"] <= .12]
            for m in otwarte[klucz]:
                odl = min(max(abs(x - u), abs(y - v)) for x, y in e["p"] for u, v in m["w"])
                # bywa, że litera drży, klatka po klatce; kiedy indziej ta sama litera obok należy już do następnego wiersza
                drzy = len(e["p"]) == 1 and abs(e["a"] - m["z"]) <= .05
                # częściowe zachodzenie na siebie to wylatujący stary wiersz i wlatujący nowy, a nie ta sama litera
                razem = e["a"] >= m["z"] - .05 or e["z"] <= m["z"] + .05 or abs(e["a"] - m["od"]) <= .05
                if razem and odl < naj and odl <= (.14 * e["fs"] if drzy else blisko):
                    naj, s = odl, m
            if not s:
                s = {"a": e["a"], "z": e["z"], "t": e["t"], "styl": e["styl"], "fs": e["fs"], "an": e["an"], "nr": e["nr"], "w": {}, "e": [], "spacja": e["spacja"]}
                otwarte[klucz].append(s)
                wynik.append(s)
            s["z"], s["od"] = max(s["z"], e["z"]), e["a"]
            s["e"].append(e)
            s["spacja"] = s["spacja"][0] or e["spacja"][0], s["spacja"][1] or e["spacja"][1]
            for p in e["p"]:        # litera wlatuje i wylatuje, więc jej miejsce to to, w którym jest najdłużej
                p = next((q for q in s["w"] if abs(p[0] - q[0]) <= blisko and abs(p[1] - q[1]) <= blisko), p)
                s["w"][p] = s["w"].get(p, 0) + (e["z"] - e["a"]) / len(e["p"])
        for s in wynik:
            s["x"], s["y"] = max(s["w"], key=s["w"].get)
            if s["w"][s["x"], s["y"]] < .5 * sum(s["w"].values()) and all(len(e["p"]) == 1 for e in s["e"]):       # litera drży
                s["x"], s["y"] = (sum(p[n] * w for p, w in s["w"].items()) / sum(s["w"].values()) for n in (0, 1))
        return wynik

    def _grupy(self, miejsca):
        """Litery na jednej wysokości i w jednym czasie."""
        grupy, otwarte = [], defaultdict(list)
        for s in sorted(miejsca, key=lambda s: (s["a"], s["nr"])):
            otwarte[s["styl"]] = l = [g for g in otwarte[s["styl"]] if s["a"] - g["z"] <= .35]
            naj = None
            for g in l:
                pierwsza, ostatnia = g["l"][0], g["l"][-1]
                dalej = s["x"] > ostatnia["x"]
                if min(abs(s["y"] - g["y"]), abs(s["y"] - ostatnia["y"]) if dalej else 1e9) > .4 * s["fs"]:
                    continue
                o = wspolne(pierwsza, s)
                if o < .5 and dalej:
                    o = max(o, wspolne(ostatnia, s))
                    if o < .5 and g["kolejno"] and len(s["t"]) <= 5 and len(ostatnia["t"]) <= 5 and s["a"] - ostatnia["z"] <= .35 and s["x"] - ostatnia["x"] > .3 * s["fs"] * min(szerokosc(s["t"]), szerokosc(ostatnia["t"])):
                        o = .5          # tylko podświetlana sylaba, po kolei jedna za drugą
                if o >= .5 and (naj is None or o > naj[0]):
                    naj = o, g
            if naj:
                g = naj[1]
                g["kolejno"] = g["kolejno"] and wspolne(g["l"][-1], s) < .5
                g["l"].append(s)
                g["a"], g["z"] = min(g["a"], s["a"]), max(g["z"], s["z"])
            else:
                g = {"styl": s["styl"], "y": s["y"], "a": s["a"], "z": s["z"], "l": [s], "kolejno": True}
                grupy.append(g)
                l.append(g)
        return grupy

    def _rzad(self, g):
        wybrane = []
        for s in sorted(g["l"], key=lambda s: (-round(s["z"] - s["a"], 1), -len(s["t"]), s["nr"])):
            w = .72 * s["fs"] * szerokosc(s["t"])
            lewa = s["x"] - w * {1: 0, 2: .5, 0: 1}[s["an"] % 3]
            if all(min(lewa + w, p) - max(lewa, l) < .5 * min(w, p - l) for l, p, _ in wybrane):
                wybrane.append((lewa, lewa + w, s))
        l = [s for *_, s in sorted(wybrane, key=lambda x: x[2]["x"])]
        znane = self.skale[g["styl"]]           # ten styl był już rozbity na kawałki, więc krótki wiersz też jest z piosenki
        if len(l) < (2 if len(znane) >= 8 else 3) or len(l) == 3 and max(len(s["t"]) for s in l) > 4 and len(znane) < 8 or len({s["t"] for s in l}) < 2:
            return None
        # ile miejsca zajmuje para sąsiadów, gdy nie ma między nimi przerwy
        udzial = {1: (1, 0), 2: (.5, .5), 0: (0, 1)}
        pary = []
        for s, n in zip(l, l[1:]):
            pary.append((n["x"] - s["x"], szerokosc(s["t"]) * udzial[s["an"] % 3][0] + szerokosc(n["t"]) * udzial[n["an"] % 3][1]))
        znane.extend((d / l[0]["fs"], e, len(s["t"])) for (d, e), s in zip(pary, l))
        return l, pary

    def _slowa(self, styl, l, pary):
        znane = self.skale[styl]
        skala, blad = self._skala(znane, (0, SPACJA))
        slowami = statistics.mean(x[2] for x in znane) > 2.5 and self._skala(znane, (SPACJA,))[1] < 1.5 * blad + .01 * len(znane)     # każdy kawałek to całe słowo
        zapas = [d / (skala * l[0]["fs"]) - e for d, e in pary]
        pewne = [slowami or s["spacja"][1] or n["spacja"][0] for s, n in zip(l, l[1:])]
        przerwy = [p or z > SPACJA / 2 and not (CJK.search(s["t"]) or CJK.search(n["t"])) for p, z, s, n in zip(pewne, zapas, l, l[1:])]
        for n, s in enumerate(l):       # sama spółgłoska to nie słowo, tylko szersza litera
            obok = [i for i in (n - 1, n) if 0 <= i < len(przerwy)]
            if SPOLGLOSKA.fullmatch(s["t"]) and all(przerwy[i] and not pewne[i] for i in obok):
                przerwy[min(obok, key=zapas.__getitem__)] = False
        return l[0]["t"] + "".join(" " * bool(p) + s["t"] for p, s in zip(przerwy, l[1:]))

    @staticmethod
    def _skala(pary, przerwy):
        """Prawdziwa wielkość pisma: taka, przy której każdy odstęp to albo sąsiednie litery, albo litery i jedna spacja. -> (wielkość, błąd)"""
        def blad(s):
            return sum(min(.2, *(abs(d / s - e - p) for p in przerwy), .2) for d, e, _ in pary)
        naj = min((n / 50 for n in range(20, 76)), key=lambda s: (blad(s), s))
        naj = min((naj + n / 200 for n in range(-3, 4)), key=blad)
        return naj, blad(naj)

    def _kolumna(self, g):
        l = []
        for s in sorted(g["l"], key=lambda s: s["y"]):
            if len(s["t"]) > 2:
                return None
            if not l or s["y"] - l[-1]["y"] > .3 * s["fs"]:
                l.append(s)
        if len(l) < 4:
            return None
        odstepy = [n["y"] - s["y"] for s, n in zip(l, l[1:])]
        zwykly = statistics.median_low(odstepy)
        return l[0]["t"] + "".join(" " * (o > 1.5 * zwykly) + n["t"] for o, n in zip(odstepy, l[1:]))

    def _wiersz(self, g, tekst):
        if not tekst or ile(tekst) < (2 if len(self.skale[g["styl"]]) >= 8 else 3):
            return None
        tekst = re.sub(r"\s+([,.!?;:…])", r"\1", re.sub(r"\s+", " ", tekst)).strip()
        tekst = re.sub(r"([,;!?])(?=[^\W\d_])", r"\1 ", tekst)
        return {"a": self.od.pop(min(s["e"][0]["nr"] for s in g["l"]), g["a"]), "z": g.get("do", g["z"]), "styl": g["styl"], "t": tekst}

    # ---------- litery bez miejsca na obrazie ----------
    def _luzne(self):
        """W SRT z efektów zostają same litery. Da się je złożyć, gdy są po kolei i zachowały spacje."""
        lista, self.luzne, out, skupiska = self.luzne, [], [], []
        for e in lista:
            if skupiska and e["a"] - skupiska[-1]["z"] <= .15:
                skupiska[-1]["l"].append(e)
                skupiska[-1]["z"] = max(skupiska[-1]["z"], e["z"])
            else:
                skupiska.append({"z": e["z"], "l": [e]})
        for s in skupiska:
            l = s["l"]
            stosy = [e for e in l if len(e["wiersze"]) > 1]
            if len(stosy) >= 3 and len(stosy) >= .5 * len(l):       # litery zapisane już wcześniej jedna pod drugą
                out += [e["k"] for e in l if len(e["wiersze"]) == 1 and ile(e["t"]) > 2]
                continue
            l1 = [e for e in l if len(e["wiersze"]) == 1]
            if len(l1) < 5 or statistics.median(ile(e["t"]) for e in l1) > 3 or self._naraz(l1)[0] < 4:
                out += [e["k"] for e in l]
                continue
            out += [e["k"] for e in l if len(e["wiersze"]) > 1]
            while l1:
                pierwsza = l1[0]
                wiersz, dalej = [pierwsza], []
                for e in l1[1:]:
                    (wiersz if wspolne(pierwsza, e) >= .5 or not dalej and wspolne(wiersz[-1], e) >= .5 else dalej).append(e)
                l1 = dalej
                _, kiedy = self._naraz(wiersz)
                t = [e["t"].strip("\n") for e in wiersz if e["a"] <= kiedy < e["z"]]
                while len(t) > 3 and len(t) % 2 == 0 and (t[:len(t) // 2] == t[len(t) // 2:] or t[::2] == t[1::2]):      # dwie warstwy
                    t = t[:len(t) // 2] if t[:len(t) // 2] == t[len(t) // 2:] else t[::2]
                tekst = re.sub(r"\s+", " ", "".join(t)).strip()
                if ile(tekst) >= 3 and (" " in tekst or ile(tekst) <= 6) and not CJK.search(tekst):
                    w = {"a": min(e["a"] for e in wiersz), "z": max(e["z"] for e in wiersz), "styl": pierwsza["styl"], "t": tekst}
                    if not any(norma(tekst) in t and z > w["a"] and a < w["z"] for a, z, t in self.zwykle):
                        out.append(w)
        return sorted(out, key=lambda k: k["a"])

    @staticmethod
    def _naraz(l):
        """-> (ile najwięcej kawałków widać w jednej chwili, pierwsza taka chwila)"""
        zmiany, n, naj = sorted([(e["a"], 1) for e in l] + [(e["z"], -1) for e in l]), 0, (0, 0.0)
        for i, (t, d) in enumerate(zmiany):
            n += d
            if d > 0 and n > naj[0]:
                naj = n, t
        return naj


def wszystkie(k, naglowek=()):
    """Cała lista kwestii naraz. Kwestie, których nie trzeba zmieniać, wracają jako te same obiekty."""
    s, out = Sklejacz(), []
    for x in naglowek:
        s.naglowek(x)
    for x in sorted(k, key=lambda x: x["a"]):
        out += s.dodaj(x)
    return sorted(out + s.koniec(), key=lambda x: x["a"])
