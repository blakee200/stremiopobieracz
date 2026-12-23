"""Napisy obrazkowe z Blu-ray (PGS) -> obrazki PNG z czasami, żeby dało się odczytać z nich tekst.

Każda wypowiedź to jeden mały, szary obrazek: bez pustego tła, z wierszami ustawionymi jeden pod drugim."""
import struct
import zlib

NAJDLUZEJ_S = 15        # napis, którego nic nie zdjęło z ekranu


def _wiersze(dane, szer, wys):
    """Kompresja RLE z Blu-ray -> wiersze z numerami kolorów."""
    wynik, w, n, ile = [], bytearray(), 0, len(dane)
    while n < ile and len(wynik) < wys:
        b = dane[n]
        n += 1
        if b:
            w.append(b)
            continue
        if n >= ile:
            break
        b = dane[n]
        n += 1
        if not b:
            wynik.append(bytes(w[:szer].ljust(szer, b"\0")))
            w = bytearray()
            continue
        dl = b & 63
        if b & 64:
            dl = dl << 8 | (dane[n] if n < ile else 0)
            n += 1
        kolor = 0
        if b & 128:
            kolor = dane[n] if n < ile else 0
            n += 1
        w += bytes([kolor]) * dl
    if w and len(wynik) < wys:
        wynik.append(bytes(w[:szer].ljust(szer, b"\0")))
    return wynik


def _png(wiersze):
    blok = lambda typ, d: struct.pack(">I", len(d)) + typ + d + struct.pack(">I", zlib.crc32(typ + d))
    return (b"\x89PNG\r\n\x1a\n" + blok(b"IHDR", struct.pack(">IIBBBBB", len(wiersze[0]), len(wiersze), 8, 0, 0, 0, 0))
            + blok(b"IDAT", zlib.compress(b"".join(b"\0" + w for w in wiersze), 6)) + blok(b"IEND", b""))


def _rysuj(obiekty, paleta):
    """Jasność tekstu na czarnym tle, z marginesem. -> PNG albo b"", gdy nic nie widać"""
    jasnosc = bytes(paleta.get(k, (0, 0))[0] * paleta.get(k, (0, 0))[1] // 255 for k in range(256))
    czesci = []
    for szer, wys, dane in obiekty:
        w = [x.translate(jasnosc) for x in _wiersze(dane, szer, wys)]
        while w and max(w[0]) < 40:
            w.pop(0)
        while w and max(w[-1]) < 40:
            w.pop()
        if w:
            lewy = min(len(x) - len(x.lstrip(bytes(range(40)))) for x in w)
            prawy = max(len(x.rstrip(bytes(range(40)))) for x in w)
            czesci.append([x[lewy:prawy] for x in w])
    if not czesci:
        return b""
    szer = max(len(w[0]) for w in czesci) + 24
    puste = [bytes(szer)] * 12
    return _png(puste + [x for w in czesci for x in [(bytes(12) + y).ljust(szer, b"\0") for y in w] + puste])


def z_pgs(b, przerwij=lambda: None):
    """Zawartość pliku .sup -> [(początek, koniec, PNG)] w sekundach. Ten sam napis nadany kilka razy, np. przy rozjaśnianiu, to jeden wpis."""
    n, obiekty, skladane, palety, wpisy = 0, {}, {}, {}, []       # wpisy: [początek, koniec|None, klucz, obiekty, paleta]
    ekran, zmiana = None, None
    while n + 13 <= len(b) and b[n:n + 2] == b"PG":
        pts, _, typ, dl = struct.unpack(">IIBH", b[n + 2:n + 13])
        d = b[n + 13:n + 13 + dl]
        n += 13 + dl
        if typ == 0x16 and len(d) >= 11:            # co ma być na ekranie
            if d[7] == 0x80:                        # nowa epoka: wszystko od początku
                obiekty, skladane, palety = {}, {}, {}
            uklad, m = [], 11
            for _ in range(d[10]):
                if m + 8 > len(d):
                    break
                nr, _okno, flagi, x, y = struct.unpack(">HBBHH", d[m:m + 8])
                uklad.append((y, x, nr))
                m += 16 if flagi & 0x80 else 8
            ekran = pts / 90000, d[9], [nr for _, _, nr in sorted(uklad)]
        elif typ == 0x14 and len(d) >= 2:           # kolory: numer, jasność, dwa składniki barwy, krycie
            palety.setdefault(d[0], {}).update({d[m]: (d[m + 1], d[m + 4]) for m in range(2, len(d) - 4, 5)})
        elif typ == 0x15 and len(d) >= 4:           # obrazek, czasem w kilku częściach
            nr = d[0] << 8 | d[1]
            if d[3] & 0x80 and len(d) >= 11:
                skladane[nr] = [d[7] << 8 | d[8], d[9] << 8 | d[10], bytearray(d[11:])]
            elif nr in skladane:
                skladane[nr][2] += d[4:]
            if d[3] & 0x40 and nr in skladane:
                szer, wys, dane = skladane.pop(nr)
                obiekty[nr] = szer, wys, bytes(dane)
        elif typ == 0x80 and ekran:                 # koniec opisu ekranu
            przerwij()
            czas, paleta, numery = ekran
            ekran = None
            widac = tuple(obiekty[x] for x in numery if x in obiekty)
            kolory = dict(palety.get(paleta) or {})
            krycie = sum(a for _, a in kolory.values())
            if zmiana and zmiana[2] == widac:
                if krycie > sum(a for _, a in zmiana[4].values()):
                    zmiana[4] = kolory
                continue
            if zmiana:
                zmiana[1] = czas
                zmiana = None
            if widac:
                poprzedni = wpisy[-1] if wpisy else None
                if poprzedni and poprzedni[2] == widac and czas - poprzedni[1] < 0.15:
                    zmiana = poprzedni
                else:
                    zmiana = [czas, None, widac, widac, kolory]
                    wpisy.append(zmiana)
    wynik = []
    for poczatek, koniec, _, co, kolory in wpisy:
        przerwij()
        png = _rysuj(co, kolory)
        if png:
            wynik.append((poczatek, min(koniec if koniec else poczatek + 4, poczatek + NAJDLUZEJ_S), png))
    return wynik
