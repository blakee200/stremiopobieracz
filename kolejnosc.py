"""Czy tekst napisów stoi przy właściwych kwestiach. Czasy mogą idealnie pasować do dźwięku, a tekst i tak być o jedną kwestię obok:
tłumacz gubi wtedy wiersz i cała reszta odcinka się przesuwa. Zdradza to długość: długie zdania trafiają na krótkie wypowiedzi i odwrotnie."""
import math
import re

import formaty

PRZESUNIECIA = (-3, -2, -1, 0, 1, 2, 3)
PEWNE = 40.0            # od tej przewagi tekst na pewno jest przestawiony
NA_KWESTIE = 0.25       # i tyle musi przypadać na każdą przestawioną; w napisach z tysiącem szyldów i karaoke przewaga rośnie z samej liczby
ZMIANA = 9.0            # tyle kosztuje każde miejsce, w którym coś wypadło, żeby przypadek nie wystarczył


def ile_tekstu(t):
    return len(re.sub(r"[\W_]", "", re.sub(r"</?i>|<br>", " ", t)))


def _miara(x):
    n = len(x)
    sr = sum(x) / n
    odch = math.sqrt(sum((v - sr) ** 2 for v in x) / n) or 1.0
    return [max(-2.5, min(2.5, (v - sr) / odch)) for v in x]


def zbadaj(miejsca, dlugosci, zwiazek=0.7, powtorka=lambda a, b: False):
    """miejsca: ile tekstu powinno być przy każdej kwestii (z czasu trwania albo z oryginału), dlugosci: ile go jest.
    powtorka(a, b): czy teksty o tych numerach są takie same. -> (przewaga nad obecnym ustawieniem, [skąd wziąć tekst: 0 = stąd, -1 = sprzed kwestii])"""
    n = len(miejsca)
    if n < 20 or n != len(dlugosci):
        return 0.0, [0] * n
    a, b = _miara([math.log(max(0.0, x) + 0.3) for x in miejsca]), _miara([math.log(x + 3) for x in dlugosci])

    def koszt(j, g):
        return (b[j + g] - zwiazek * a[j]) ** 2 / (2 * (1 - zwiazek * zwiazek)) if 0 <= j + g < n else 1.0

    def przejscie(h, g, j):
        if g == h:
            return 0.0
        # zgubiony wiersz tłumacz często nadrabia, powtarzając inny
        if g == h + 1 and 0 <= j + h < n and (j + h > 0 and powtorka(j + h, j + h - 1) or j + g < n and powtorka(j + h, j + g)):
            return 2.0
        return ZMIANA + 2 * abs(g - h)

    stan, zero, skad = [koszt(0, g) + (ZMIANA if g else 0) for g in PRZESUNIECIA], koszt(0, 0), []
    for j in range(1, n):
        zero += koszt(j, 0)
        nowy, wybor = [], []
        for g in PRZESUNIECIA:
            w, nr = min((s + przejscie(h, g, j), nr) for nr, (s, h) in enumerate(zip(stan, PRZESUNIECIA)))
            nowy.append(w + koszt(j, g))
            wybor.append(nr)
        stan = nowy
        skad.append(wybor)
    stan = [s + 4 * max(0, -g) for s, g in zip(stan, PRZESUNIECIA)]        # na końcu wypadłby tekst
    nr = min(range(len(stan)), key=stan.__getitem__)
    przewaga, droga = zero - stan[nr], [nr]
    for wybor in reversed(skad):
        nr = wybor[nr]
        droga.append(nr)
    return przewaga, [PRZESUNIECIA[x] for x in reversed(droga)]


def przestawiony(przewaga, droga, prog=PEWNE):
    return przewaga >= max(prog, NA_KWESTIE * sum(map(bool, droga)))


def kwestie(srt):
    """Gotowe napisy, w których nakładające się kwestie są już połączone -> [[początek, koniec, tekst, szyld]] każda osobno."""
    wynik, czynne, koniec = [], [], -9.0
    for a, z, tekst, _ in formaty.odczytaj(srt if isinstance(srt, bytes) else srt.encode()):
        if a - koniec > 0.011:
            czynne = []
        koniec, teraz, wiersze, n = z, [], tekst.split("\n"), 0
        while n < len(wiersze) and wiersze[n][:1] in ("[", "♪"):      # szyldy i piosenki są nad dialogiem
            k = n if wiersze[n][0] == "♪" else next((k for k in range(n, len(wiersze)) if wiersze[k].endswith("]")), None)
            if k is None:
                break
            szyld = "\n".join(wiersze[n:k + 1])
            w = next((x for x in czynne if x[3] and x[2] == szyld), None)
            if w:
                w[1] = z
            else:
                w = [a, z, szyld, True]
                wynik.append(w)
            teraz.append(w)
            n = k + 1
        reszta = "\n".join(wiersze[n:])
        for w in czynne:
            if reszta and not w[3] and (reszta == w[2] or reszta.startswith(w[2] + "\n")):
                w[1] = z
                teraz.append(w)
                reszta = reszta[len(w[2]) + 1:]
        if reszta:
            wynik.append([a, z, reszta, False])
            teraz.append(wynik[-1])
        czynne = teraz
    return wynik


def popraw(srt):
    """Napisy z tekstem obok właściwych kwestii -> poprawione SRT. "" = tekst jest na miejscu albo nie wiadomo na pewno."""
    k = kwestie(srt)
    przewaga, droga = zbadaj([z - a for a, z, *_ in k], [ile_tekstu(x[2]) for x in k], powtorka=lambda a, b: k[a][2] == k[b][2])
    if not przestawiony(przewaga, droga):
        return ""
    nowe, poprzedni = [], None
    for (a, z, _, szyld), j in zip(k, range(len(k))):
        nr = j + droga[j]
        if not 0 <= nr < len(k):
            continue
        t = k[nr][2]
        if nr == poprzedni and a - nowe[-1][1] > 0.3:       # tekst na dwa miejsca: zostaje w tym, gdzie lepiej pasuje długością
            ile = 0.06 * ile_tekstu(t) + 0.5
            if abs(nowe[-1][1] - nowe[-1][0] - ile) <= abs(z - a - ile):
                continue
            nowe.pop()
        poprzedni = nr
        if not szyld:
            t = re.sub(r"^\[(.*)\]$", r"\1", t, flags=re.S)
        nowe.append((a, z, t, szyld))
    return formaty.zapisz(formaty.bez_nakladania(nowe))
