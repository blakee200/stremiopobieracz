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
