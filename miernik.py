"""Wspólny miernik dopasowania napisów: jak dobrze kwestie pokrywają się z mową w filmie i z obcymi napisami z pliku.
Każdy silnik ocenia siebie po swojemu, więc ich ocen nie da się porównać; tu wszystkie wyniki przechodzą ten sam sprawdzian."""
import bisect
import random
import statistics

ODCHYLENIE_S = 0.6      # o tyle początek kwestii może się różnić od początku mowy, żeby jeszcze coś znaczył
CZESCI = 8              # na tyle części dzielimy film, żeby wykryć napisy pasujące tylko do kawałka
PROBY = [z * (3 + n * 0.77) for n in range(75) for z in (1, -1)]      # przypadkowe miejsca do porównania, od 3 do 60 s obok


def z_pliku_mowy(p):
    """Miejsca mowy znalezione przez LAPSE -> [(początek, koniec) w sekundach]"""
    wynik = []
    for l in p.read_text(errors="replace").splitlines()[1:]:
        x = l.split()
        if len(x) >= 2:
            wynik.append((int(x[0]) / 1000, int(x[1]) / 1000))
    return wynik


class Wzorzec:
    """Mowa albo napisy, do których porównujemy: ile z danego odcinka czasu jest zajęte i gdzie coś się zaczyna."""
    def __init__(self, odcinki):
        self.konce, self.suma, self.pocz = [], [0.0], []
        for a, b in sorted(odcinki):
            if self.konce and a <= self.konce[-1]:
                a = self.konce[-1]
                if b <= a:
                    continue
            else:
                self.pocz.append(a)
            self.konce.append(b)
            self.suma.append(self.suma[-1] + b - a)
        self.dl = [y - x for x, y in zip(self.suma, self.suma[1:])]
        self.starty = sorted({a for a, _ in odcinki})

    def zajete_do(self, t):
        i = bisect.bisect_left(self.konce, t)
        return self.suma[i] + (max(0.0, t - (self.konce[i] - self.dl[i])) if i < len(self.konce) else 0.0)

    def trafienie(self, a, b):
        """Od 0 do 1: połowa za to, że w tym czasie ktoś mówi, połowa za wspólny początek."""
        i = bisect.bisect_left(self.starty, a)
        obok = min((abs(a - x) for x in self.starty[max(0, i - 1):i + 1]), default=9)
        return (self.zajete_do(b) - self.zajete_do(a)) / (b - a) / 2 + max(0.0, 1 - obok / ODCHYLENIE_S) / 2


def _wyraznie(tablica):
    """O ile odchyleń wynik na miejscu jest lepszy niż w przypadkowych miejscach. tablica: kwestia -> [na miejscu, obok, obok...]"""
    if not tablica:
        return 0.0
    n = len(tablica)
    s = [sum(k) / n for k in zip(*tablica)]
    return (s[0] - statistics.fmean(s[1:])) / (statistics.pstdev(s[1:]) or 1.0)


def ustaw(kwestie, wzorzec, od, do, tempa=(1.0,)):
    """Gdzie najlepiej pasuje kawałek napisów liczony od zera, np. druga płyta filmu. -> (przesunięcie z zakresu od-do, tempo)"""
    def wynik(x):
        return sum(wzorzec.trafienie(a * x[1] + x[0], b * x[1] + x[0]) for a, b in probka)
    probka = kwestie[::len(kwestie) // 150 + 1]
    zgrubnie = [(od + n * .25, r) for r in tempa for n in range(int((do - od) / .25) + 1)]
    d, r = max(zgrubnie, key=wynik)
    probka = kwestie
    return max(((d + n * .05, r) for n in range(-8, 9)), key=wynik)


def zmierz(kwestie, odcinki):
    """kwestie, odcinki: [(początek, koniec)]. -> (wyrazistość, jaka część filmu to potwierdza)"""
    kwestie = [(a, b) for a, b in kwestie if b - a > 0.2]
    if len(kwestie) < 10 or len(odcinki) < 10:
        return 0.0, 0.0
    w = Wzorzec(odcinki)
    kwestie = [k for k in kwestie if k[0] < w.konce[-1] + 5]        # reszta wzorca nie sięga
    if len(kwestie) < 10:
        return 0.0, 0.0
    if len(kwestie) > 1200:
        kwestie = sorted(random.Random(1).sample(kwestie, 1200))
    t = [[w.trafienie(a + d, b + d) for d in (0.0, *PROBY)] for a, b in kwestie]
    ile = max(1, len(t) // CZESCI)
    czesci = [_wyraznie(t[i:i + ile]) > 1.5 for i in range(0, len(t) - ile // 2, ile)]
    return _wyraznie(t), sum(czesci) / len(czesci)


# ---------- scena przed openingiem ----------
WSTEP_S = 600           # opening zaczyna się najpóźniej w tej sekundzie
WSTEP_ZAKRES_S = 30     # o tyle scena przed openingiem może być przesunięta względem reszty odcinka
WSTEP_KROK_S = 0.1
WSTEP_MIN_S = 0.45       # mniejszej różnicy i tak nie widać


def _z(x):
    """Ile odchyleń od średniej ma każdy wynik; None = tu napisów nie da się postawić."""
    y = [v for v in x if v is not None]
    m, s = statistics.fmean(y), statistics.pstdev(y) or 1.0
    return [None if v is None else (v - m) / s for v in x]


def wstep(kwestie, odcinki, przerwa):
    """Napisy pasują do odcinka, ale scena przed openingiem może mieć inne przesunięcie, bo w innym wydaniu opening jest dłuższy,
    krótszy albo poprzedzony planszą. Szuka miejsca podziału i przesunięcia, przy którym początek pasuje lepiej.
    kwestie: już dopasowane do reszty odcinka, przerwa: najkrótsza cisza w napisach, w której może być podział.
    -> (ile kwestii przesunąć, o ile sekund, jak wyraźnie wygrywa z każdym innym miejscem) albo None"""
    w, n = Wzorzec(odcinki), sum(a < WSTEP_S for a, _ in kwestie)
    if len(kwestie) < 30 or n < 4 or len(odcinki) < 10:
        return None
    ile = round(WSTEP_ZAKRES_S / WSTEP_KROK_S)
    miejsca = [x * WSTEP_KROK_S for x in range(-ile, ile + 1)]

    def poczatek(a):
        i = bisect.bisect_left(w.starty, a)
        return max(0.0, 1 - min((abs(a - x) for x in w.starty[max(0, i - 1):i + 1]), default=9) / ODCHYLENIE_S)

    # dla każdego przesunięcia sumy po kolejnych kwestiach: ile w nich mowy i ile z nich zaczyna się razem z mową
    sumy = []
    for d in miejsca:
        mowa, starty = [0.0], [0.0]
        for a, b in kwestie[:n]:
            mowa.append(mowa[-1] + w.zajete_do(b + d) - w.zajete_do(a + d))
            starty.append(starty[-1] + poczatek(a + d))
        sumy.append((mowa, starty))
    najlepszy, koniec, dlugosc = None, 0.0, 0.0
    for i in range(1, min(n, len(kwestie) - 1) + 1):
        koniec, dlugosc = max(koniec, kwestie[i - 1][1]), dlugosc + kwestie[i - 1][1] - kwestie[i - 1][0]
        wolne = kwestie[i][0] - koniec
        if i < 4 or wolne < przerwa:
            continue
        od, do = kwestie[0][0] - 1, koniec + 1
        gesto = min(1.0, dlugosc / (do - od))
        # cisza między kwestiami też się liczy: tam nikt nie powinien mówić
        mowa = [m[i] - gesto * (w.zajete_do(do + d) - w.zajete_do(od + d)) for d, (m, _) in zip(miejsca, sumy)]
        starty = [s[i] for _, s in sumy]
        mozna = [d <= wolne + 0.3 and kwestie[0][0] + d > -0.5 for d in miejsca]        # nie na dalszych kwestiach i nie przed początkiem
        if sum(mozna) < ile // 2:
            continue
        razem = _z([None if a is None else a + b for a, b in zip(*(_z([v if t else None for v, t in zip(x, mozna)]) for x in (mowa, starty)))])
        x = max((j for j, v in enumerate(razem) if v is not None and abs(miejsca[j]) >= WSTEP_MIN_S), key=lambda j: razem[j])
        obok = max((v for j, v in enumerate(razem) if v is not None and abs(j - x) * WSTEP_KROK_S > 1.2), default=0.0)
        teraz = max((v for v in razem[ile - 2:ile + 3] if v is not None), default=0.0)
        surowy = mowa[x] - mowa[ile] + starty[x] - starty[ile]
        if najlepszy is None or surowy > najlepszy[0]:
            najlepszy = surowy, i, miejsca[x], min(razem[x] - obok, razem[x] - teraz)
    return najlepszy and najlepszy[1:]


def przed_znanym(kwestie, odcinki, opening, luz=1.5):
    """To samo co wstep(), gdy wiadomo, kiedy w filmie jest opening: (początek, koniec). Wtedy scena przed nim musi się zmieścić
    od zera do początku openingu, więc możliwych miejsc jest dużo mniej i wystarcza sam dźwięk.
    -> (ile kwestii przesunąć, o ile sekund, przewaga nad innymi miejscami na jedną kwestię) albo None"""
    od, do = opening
    n = sum(a < do - 2 for a, _ in kwestie)
    if len(kwestie) - n < 20:
        return None

    def miesci(i):      # tyle miejsca mają te kwestie między początkiem filmu a openingiem
        return od + luz - (max(b for _, b in kwestie[:i]) - kwestie[0][0]) + 0.3

    if n < 4:
        return None
    if miesci(n) < 0:       # za dużo tekstu na tę scenę: pewnie jest też tłumaczenie piosenki, od największej przerwy
        i = max((i for i in range(4, n - 7) if miesci(i) >= 0 and kwestie[n - 1][1] - kwestie[i][0] > (do - od) / 2),
                key=lambda i: kwestie[i][0] - kwestie[i - 1][1], default=None)
        if i is None or kwestie[i][0] - kwestie[i - 1][1] < 3:
            return None
        n = i
    k = kwestie[:n]
    pierwsza, ostatnia = k[0][0], max(b for _, b in k)
    w = Wzorzec([x for x in odcinki if x[0] < od])
    if len(w.starty) < 4:
        return None
    gesto = min(1.0, sum(b - a for a, b in k) / (ostatnia - pierwsza + 2))

    def wynik(d):
        s = -gesto * (w.zajete_do(ostatnia + 1 + d) - w.zajete_do(pierwsza - 1 + d)) / 2
        for a, b in k:
            i = bisect.bisect_left(w.starty, a + d)
            obok = min((abs(a + d - x) for x in w.starty[max(0, i - 1):i + 1]), default=9)
            s += (w.zajete_do(b + d) - w.zajete_do(a + d)) / 2 + max(0.0, 1 - obok / ODCHYLENIE_S)
        return s / n
    wyniki = [(wynik(d), d) for d in (-pierwsza - 0.3 + x * 0.05 for x in range(int(miesci(n) / 0.05) + 1))]
    if not wyniki:
        return None
    naj, d = max(wyniki)
    # obecne miejsce też musi wyraźnie przegrać, chyba że scena w ogóle się tam nie mieści
    obok = max((v for v, x in wyniki if abs(x - d) > 1.2 or abs(x) <= 0.2), default=0.0)
    return n, d, naj - obok
