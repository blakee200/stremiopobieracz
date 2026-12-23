"""Pomiary wydajności: napisy krok po kroku, płynność strony, odpowiedzi aplikacji, dodatki i pobieranie.

Wszystko zostaje w jednym pliku obok ustawień i nigdzie nie jest wysyłane. Zapis jest rzadki i mały,
żeby samo mierzenie nie spowalniało aplikacji.
"""
import contextlib
import json
import math
import os
import platform
import re
import statistics
import threading
import time
import urllib.error
from datetime import date, datetime, timedelta

import aktualizacja
import napisy

LOCK = threading.RLock()
DNI = 60                # tyle dni trzymamy, żeby porównać ostatnie 30 z poprzednimi
NAJWYZEJ = {"napisy": 1500, "pobrania": 1000, "strona": 3000, "starty": 200}
ZAPIS_CO = float(os.environ.get("PICKER_WYDAJNOSC_ZAPIS", "30"))
MALO = 5                # z mniejszej liczby pomiarów nie wyciągamy wniosków ani porównań
STAN = {"plik": None, "zapis": None}
ETAPY = {"plik": "Napisy z pliku filmu", "bazy": "Szukanie w bazach", "dzwiek": "Odczyt dźwięku", "dopasowanie": "Dopasowanie do dźwięku",
         "tlumaczenie": "Tłumaczenie z angielskiego", "wbudowanie": "Wbudowanie w film", "inne": "Pozostałe"}
WYNIKI = {"ok": "pasują", "niepewne": "niepewne", "brak": "nie znaleziono", "blad": "błąd", "limit": "limit bazy", "anulowane": "anulowano"}
TERAZ = threading.local()       # plik, nad którym pracuje ten wątek; czytanie na zapas w tle się nie liczy


def puste():
    return {"napisy": [], "pobrania": [], "strona": [], "starty": [], "dni": {}}


DANE = puste()


def otworz(plik):
    with LOCK:
        STAN["plik"] = plik
        DANE.clear()
        DANE.update(puste())
        try:
            d = json.loads(plik.read_text("utf-8"))
            DANE.update({k: d[k] for k, v in puste().items() if isinstance(d.get(k), type(v))})
        except (OSError, ValueError, AttributeError):
            pass


def zapisz():
    with LOCK:
        if STAN["zapis"]:
            STAN["zapis"].cancel()
            STAN["zapis"] = None
        granica = time.time() - DNI * 86400
        for k, ile in NAJWYZEJ.items():
            DANE[k] = [x for x in DANE[k] if x["t"] > granica][-ile:]
        for d in [d for d in DANE["dni"] if d < date.fromtimestamp(granica).isoformat()]:
            del DANE["dni"][d]
        tekst = json.dumps(DANE, ensure_ascii=False, separators=(",", ":"))
        try:
            STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
            tmp = STAN["plik"].with_suffix(".tmp")
            tmp.write_text(tekst, "utf-8")
            os.replace(tmp, STAN["plik"])
        except OSError as e:        # pomiary to dodatek, nie mogą nikomu przeszkodzić
            print("Pomiary wydajności:", e)


def _pozniej():
    if STAN["plik"] and not STAN["zapis"]:
        STAN["zapis"] = threading.Timer(ZAPIS_CO, zapisz)
        STAN["zapis"].daemon = True
        STAN["zapis"].start()


def wyczysc():
    with LOCK:
        DANE.clear()
        DANE.update(puste())
        zapisz()


def _dopisz(co, wpis):
    with LOCK:
        DANE[co].append({"t": round(time.time()), "v": (aktualizacja.wersja() or "")[:7], **wpis})
        _pozniej()


# ---------- napisy ----------
@contextlib.contextmanager
def plik(co, nazwa, czekal=0.0):
    """Praca nad napisami jednego filmu. co: 'pobranie' | 'naprawa' | 'kontrola'. W oddanym słowniku ustaw „wynik”."""
    r = {"co": co, "nazwa": str(nazwa)[:120], "wynik": "ok", "czekal": round(czekal, 1), "kroki": {}, "bazy": {}}
    TERAZ.praca, start = r, time.monotonic()
    try:
        yield r
    except napisy.Przerwane:
        r["wynik"] = "anulowane"
        raise
    except Exception:
        if r["wynik"] == "ok":
            r["wynik"] = "blad"
        raise
    finally:
        TERAZ.praca = None
        r["s"] = round(time.monotonic() - start, 2)
        r["kroki"] = {k: round(v, 2) for k, v in r["kroki"].items()}
        for b in r["bazy"].values():
            b["s"] = round(b["s"], 2)
        _dopisz("napisy", r)


@contextlib.contextmanager
def mierz(krok, baza=None):
    """Jeden krok pracy nad bieżącym plikiem. W oddanym słowniku można policzyć: znalezione, pobrane, drugi, mb."""
    r, m, start = getattr(TERAZ, "praca", None), {}, time.monotonic()
    try:
        yield m
    except (napisy.BladApi, napisy.Limit):
        m["bledy"] = 1
        raise
    finally:
        if r is not None:
            s = time.monotonic() - start
            r["kroki"][krok] = r["kroki"].get(krok, 0) + s
            if baza:
                b = r["bazy"].setdefault(baza, {"s": 0})
                b["s"] += s
                for k in ("znalezione", "pobrane", "bledy"):
                    if m.get(k):
                        b[k] = b.get(k, 0) + m[k]
            for k in ("drugi", "trzeci"):
                if m.get(k):
                    r[k] = round(r.get(k, 0) + m[k], 2)
            if m.get("mb"):         # przeczytane z dysku albo zapisane; z tego liczymy szybkość dysku
                r.setdefault("dysk", {})[krok] = [round(m["mb"]), round(s, 2)]
            if m.get("zawczasu") and "dzwiek" not in r.get("dysk", {}):
                r["zawczasu"] = True


def wynik(co):
    """Gdy praca kończy się komunikatem, ale nie awarią, np. nie ma napisów w bazach."""
    r = getattr(TERAZ, "praca", None)
    if r is not None:
        r["wynik"] = co


def wybrana(baza):
    r = getattr(TERAZ, "praca", None)
    if r is not None and baza in r["bazy"]:
        r["bazy"][baza]["wybrana"] = 1


# ---------- liczniki na dzień ----------
def _licz(grupa, nazwa, ms, blad=False):
    """[ile, suma ms, najdłużej, błędy, {przedział: ile}]; przedziały rosną o 25%, co wystarcza do mediany i p95."""
    ms = max(0.0, ms)
    with LOCK:
        g = DANE["dni"].setdefault(date.today().isoformat(), {}).setdefault(grupa, {})
        if nazwa not in g and len(g) >= 150:
            return
        x = g.setdefault(nazwa, [0, 0, 0, 0, {}])
        nr = str(max(0, math.ceil(math.log(ms, 1.25))) if ms > 1 else 0)
        x[0] += 1
        x[1] = round(x[1] + ms, 1)
        x[2] = round(max(x[2], ms), 1)
        x[3] += bool(blad)
        x[4][nr] = x[4].get(nr, 0) + 1
        _pozniej()


def api(nazwa, sekundy, blad=False):
    _licz("api", nazwa, sekundy * 1000, blad)


@contextlib.contextmanager
def siec(nazwa):
    """Zapytanie do zewnętrznej strony albo dodatku."""
    start, blad = time.monotonic(), True
    try:
        yield
        blad = False
    except urllib.error.HTTPError as e:
        blad = e.code != 404        # „nie ma takiego tytułu” to zwykła odpowiedź
        raise
    finally:
        _licz("siec", nazwa, (time.monotonic() - start) * 1000, blad)


def pobranie(bajty, sekundy, naraz):
    if bajty > 20_000_000 and sekundy > 1:
        _dopisz("pobrania", {"mb": round(bajty / 1e6), "s": round(sekundy, 1), "naraz": naraz})


def uruchomiono(sekundy):
    _dopisz("starty", {"s": round(sekundy, 2)})


# ---------- strona ----------
def _liczba(x, do):
    return round(min(max(float(x), 0), do), 1) if isinstance(x, (int, float)) and math.isfinite(x) else None


def _liczby(x, ile, do):
    return [n for n in (_liczba(y, do) for y in (x if isinstance(x, list) else [])[:ile]) if n is not None]


def strona(d, zdalnie=False):
    """Paczka pomiarów z przeglądarki. Zostają tylko znane pola i rozsądne liczby."""
    w = {"zdalnie": bool(zdalnie), "s": _liczba(d.get("s"), 86400) or 0, "ekrany": {}, "winne": {}}
    if isinstance(d.get("start"), dict):
        w["start"] = {k: _liczba(d["start"].get(k), 600_000) for k in ("odpowiedz", "widac", "gotowe", "kb")}
    for n, e in list((d.get("ekrany") or {}).items())[:20]:
        if not re.fullmatch(r"[a-z]{1,20}", n) or not isinstance(e, dict):
            continue
        p = _liczby(e.get("przewijanie"), 3, 1e7)
        w["ekrany"][n] = {"reakcja": _liczby(e.get("reakcja"), 100, 60_000), "dane": _liczby(e.get("dane"), 100, 600_000), "klik": _liczby(e.get("klik"), 200, 60_000),
                          "przewijanie": p if len(p) == 3 else [0, 0, 0], "zaciecia": (_liczby(e.get("zaciecia"), 3, 1e7) + [0, 0, 0])[:3]}
    for n, x in list((d.get("winne") or {}).items())[:40]:
        x = _liczby(x, 3, 1e7)
        if len(x) == 3:
            w["winne"][str(n)[:80]] = x
    _dopisz("strona", w)


# ---------- zestawienie ----------
def procent(lista, p):
    """Wartość, poniżej której mieści się p% pomiarów."""
    s = sorted(lista)
    return s[min(len(s) - 1, max(0, math.ceil(p / 100 * len(s)) - 1))] if s else None


def _mediana(lista):
    return round(statistics.median(lista), 2) if lista else None


def _srednia(lista):
    return round(sum(lista) / len(lista), 2) if lista else None


def _z_licznika(x, p):
    cel, mam = p / 100 * x[0], 0
    for nr, ile in sorted(((int(a), b) for a, b in x[4].items())):
        mam += ile
        if mam >= cel:
            return round(min(x[2], 1.25 ** (nr - 0.5)))
    return round(x[2])


def _razem(dni, grupa):
    """Liczniki z wielu dni w jednym."""
    out = {}
    for d in dni:
        for n, x in DANE["dni"].get(d, {}).get(grupa, {}).items():
            y = out.setdefault(n, [0, 0, 0, 0, {}])
            y[0], y[1], y[2], y[3] = y[0] + x[0], y[1] + x[1], max(y[2], x[2]), y[3] + x[3]
            for nr, ile in x[4].items():
                y[4][nr] = y[4].get(nr, 0) + ile
    return sorted(({"nazwa": n, "ile": x[0], "typowo": _z_licznika(x, 50), "wolne": _z_licznika(x, 95), "max": round(x[2]), "bledy": x[3], "suma": round(x[1])}
                   for n, x in out.items()), key=lambda x: -x["suma"])


def szukane(r):
    """Pełna droga: szukanie w bazach i dopasowanie. Samo wbudowanie albo brak napisów zaniżałyby czas."""
    return r["co"] != "kontrola" and "dopasowanie" in r["kroki"] and "bazy" in r["kroki"] and r["wynik"] in ("ok", "niepewne")


def _dysk(lista, krok):
    return _mediana([mb / s for r in lista for mb, s in [r.get("dysk", {}).get(krok, (0, 0))] if s > 0.5 and mb > 50])


def _napisy(lista, przedtem):
    pelne = [r for r in lista if szukane(r)]
    n, etapy = len(pelne), []
    for k, nazwa in ETAPY.items():
        s = [r["kroki"].get(k, 0) if k != "inne" else max(0, r["s"] - sum(r["kroki"].values())) for r in pelne]
        etapy.append({"id": k, "nazwa": nazwa, "s": _srednia(s) or 0})
    calosc = sum(e["s"] for e in etapy) or 1
    for e in etapy:
        e["proc"] = round(100 * e["s"] / calosc)
    bazy = {}
    for r in lista:
        for b, x in r["bazy"].items():
            y = bazy.setdefault(b, {"nazwa": b, "pliki": 0, "s": 0, "znalazla": 0, "wybrana": 0, "bledy": 0})
            y["pliki"] += 1
            y["s"] += x["s"]
            y["znalazla"] += bool(x.get("znalezione"))
            y["wybrana"] += bool(x.get("wybrana"))
            y["bledy"] += bool(x.get("bledy"))
    for y in bazy.values():
        y["s"] = round(y["s"] / y["pliki"], 1)
    po_dniach = {}
    for r in pelne:
        po_dniach.setdefault(date.fromtimestamp(r["t"]).isoformat(), []).append(r["s"])
    stare, kontrola = [r["s"] for r in przedtem if szukane(r)], [r["s"] for r in lista if r["co"] == "kontrola" and r["wynik"] == "ok"]
    drugi, trzeci = ([r[k] for r in pelne if r.get(k)] for k in ("drugi", "trzeci"))
    return {"ile": n, "typowo": _mediana([r["s"] for r in pelne]), "najdluzej": max((r["s"] for r in pelne), default=None),
            "przedtem": _mediana(stare) if min(len(stare), n) >= MALO else None,
            "wyniki": {k: ile for k in WYNIKI if (ile := sum(r["wynik"] == k for r in lista if r["co"] == "pobranie" or r["co"] == "naprawa" and "bazy" in r["kroki"]))}, "etapy": etapy,
            "czekal": _mediana([r["czekal"] for r in pelne if r["co"] == "pobranie"]), "odczyt": _dysk(lista, "dzwiek"), "zapis": _dysk(lista, "wbudowanie"),
            "zawczasu": sum(bool(r.get("zawczasu")) for r in pelne), "drugi": {"ile": len(drugi), "s": _srednia(drugi)}, "trzeci": {"ile": len(trzeci), "s": _srednia(trzeci)},
            "bazy": sorted(bazy.values(), key=lambda x: (-x["wybrana"], -x["pliki"])), "kontrola": {"ile": len(kontrola), "typowo": _mediana(kontrola)},
            "dni": [{"dzien": d, "s": _mediana(s), "ile": len(s)} for d, s in sorted(po_dniach.items())],
            "ostatnie": [{**{k: r[k] for k in ("t", "co", "nazwa", "s", "wynik", "kroki")}, "bazy": [b for b, x in r["bazy"].items() if x.get("wybrana")]}
                         for r in reversed(lista[-25:])]}


def _strona(lista, przedtem):
    def klik(l):
        return [x for r in l for e in r["ekrany"].values() for x in e["klik"]]

    ekrany, winne = {}, {}
    for r in lista:
        for n, e in r["ekrany"].items():
            y = ekrany.setdefault(n, {"reakcja": [], "dane": [], "klik": [], "przewijanie": [0, 0, 0], "zaciecia": [0, 0, 0]})
            for k in ("reakcja", "dane", "klik"):
                y[k] += e[k]
            y["przewijanie"] = [a + b for a, b in zip(y["przewijanie"], e["przewijanie"])]
            z, z2 = y["zaciecia"], e["zaciecia"]
            y["zaciecia"] = [z[0] + z2[0], z[1] + z2[1], max(z[2], z2[2])]
        for n, x in r["winne"].items():
            y = winne.setdefault(n, [0, 0, 0])
            winne[n] = [y[0] + x[0], y[1] + x[1], max(y[2], x[2])]

    def plynnosc(p):        # [sekundy, narysowane klatki, klatki, które zmieściłyby się w tym czasie]
        return min(100, round(100 * p[1] / p[2])) if p[2] >= 30 else None

    starty, kliki, stare = [r["start"] for r in lista if r.get("start")], klik(lista), klik(przedtem)
    suma = [sum(e["przewijanie"][i] for e in ekrany.values()) for i in range(3)]
    sek, zac = sum(r["s"] for r in lista), [sum(e["zaciecia"][i] for e in ekrany.values()) for i in range(2)]
    return {"minuty": round(sek / 60, 1), "ile_startow": len(starty),
            **{k: _mediana([s[k] for s in starty if s.get(k) is not None]) for k in ("odpowiedz", "widac", "gotowe", "kb")},
            "klik": procent(kliki, 75), "ile_klik": len(kliki), "klik_przedtem": procent(stare, 75) if min(len(stare), len(kliki)) >= 20 else None,
            "plynnosc": plynnosc(suma), "klatki": round(suma[1] / suma[0]) if suma[0] > 0.5 else None, "przewijal": round(suma[0]),
            "zaciecia": round(zac[0]), "zaciecia_s": round(zac[1] / 1000, 1), "na10min": round(zac[0] / (sek / 600), 1) if sek >= 60 else None,
            "ekrany": sorted(({"nazwa": n, "wejscia": len(e["reakcja"]), "reakcja": _mediana(e["reakcja"]), "dane": _mediana(e["dane"]), "klik": procent(e["klik"], 75),
                               "plynnosc": plynnosc(e["przewijanie"]), "zaciecia": round(e["zaciecia"][0]), "najgorsze": e["zaciecia"][2]} for n, e in ekrany.items()),
                             key=lambda x: (-x["zaciecia"], -x["wejscia"])),
            "winne": sorted(({"nazwa": n, "ile": round(x[0]), "suma": round(x[1]), "max": round(x[2])} for n, x in winne.items()), key=lambda x: -x["suma"])[:10]}


def _pl(x, miejsca=1):
    return f"{x:.{miejsca}f}".replace(".", ",").removesuffix(",0")


def _wnioski(z):
    """Najważniejsze rzeczy do poprawy, od największej. Tylko z dostatecznej liczby pomiarów."""
    n, s, w = z["napisy"], z["strona"], []
    if n["ile"] >= MALO:
        e = max(n["etapy"], key=lambda e: e["s"])
        t = f"Przy napisach najdłużej trwa: {e['nazwa'].lower()}, średnio {_pl(e['s'])} s na plik ({e['proc']}% czasu)."
        if e["id"] == "dzwiek" and n["odczyt"]:
            t += f" Aplikacja czyta wtedy cały film z dysku, z szybkością ok. {round(n['odczyt'])} MB/s."
        w.append(["napisy", t])
    for b in n["bazy"]:
        if b["pliki"] >= MALO and b["bledy"] / b["pliki"] >= 0.3:
            w.append(["napisy", f"Baza {b['nazwa']} zgłosiła błąd przy {b['bledy']} z {b['pliki']} plików."])
        elif b["pliki"] >= 2 * MALO and not b["wybrana"] and b["s"] >= 1:
            w.append(["napisy", f"Baza {b['nazwa']} nie dała pasujących napisów do żadnego z {b['pliki']} plików, a zajmuje średnio {_pl(b['s'])} s na plik."])
    if s["klik"] and s["ile_klik"] >= 20 and s["klik"] > 200:
        w.append(["strona", f"Strona wolno reaguje na kliknięcia: co czwarte czeka ponad {round(s['klik'])} ms."])
    for e in s["ekrany"]:
        if e["plynnosc"] is not None and e["plynnosc"] < 85:
            w.append(["strona", f"Przewijanie nie jest płynne na ekranie „{e['nazwa']}”: rysuje się {e['plynnosc']}% klatek."])
    for x in z["siec"]:
        if x["ile"] >= MALO and x["bledy"] / x["ile"] >= 0.3:
            w.append(["zrodla", f"{x['nazwa']}: {x['bledy']} z {x['ile']} zapytań się nie udało."])
        elif x["ile"] >= MALO and x["typowo"] > 4000:
            w.append(["zrodla", f"{x['nazwa']} odpowiada wolno, zwykle po {_pl(x['typowo'] / 1000)} s."])
    return [{"gdzie": a, "tekst": b} for a, b in w[:6]]


def zestawienie(dni=7):
    dni = dni if dni in (1, 7, 30) else 7
    dzis = date.today()
    od = datetime.combine(dzis - timedelta(days=dni - 1), datetime.min.time()).timestamp()
    wczesniej = datetime.combine(dzis - timedelta(days=2 * dni - 1), datetime.min.time()).timestamp()
    with LOCK:
        teraz = {k: [x for x in DANE[k] if x["t"] >= od] for k in NAJWYZEJ}
        przed = {k: [x for x in DANE[k] if wczesniej <= x["t"] < od] for k in NAJWYZEJ}
        daty = [(dzis - timedelta(days=i)).isoformat() for i in range(dni)]
        z = {"okres": dni, "napisy": _napisy(teraz["napisy"], przed["napisy"]), "strona": _strona(teraz["strona"], przed["strona"]),
             "api": _razem(daty, "api"), "siec": _razem(daty, "siec")}
        p = teraz["pobrania"]
        z["pobieranie"] = {"ile": len(p), "typowo": _mediana([x["mb"] / x["s"] for x in p]), "najlepiej": max((round(x["mb"] / x["s"], 1) for x in p), default=None),
                           "gb": round(sum(x["mb"] for x in p) / 1000, 1)}
        z["start"] = {"ile": len(teraz["starty"]), "typowo": _mediana([x["s"] for x in teraz["starty"]])}
        z["od"] = min([x["t"] for k in NAJWYZEJ for x in DANE[k][:1]], default=None)
    z["wnioski"] = _wnioski(z)
    return z


def raport(dni=7):
    """Tekst do wklejenia w rozmowie. Bez tytułów filmów."""
    z = zestawienie(dni)
    n, s, p = z["napisy"], z["strona"], z["pobieranie"]
    j = lambda x, jedn="": "brak danych" if x is None else f"{x}{jedn}"
    w = [f"# Kinomat: wydajność, dni: {z['okres']}", f"Wersja {(aktualizacja.wersja() or 'robocza')[:7]}, {platform.system()} {platform.release()}, "
         f"Python {platform.python_version()}, wątki procesora: {os.cpu_count()}", "", "## Napisy",
         f"Pliki: {n['ile']}, typowo {j(n['typowo'], ' s')}, najdłużej {j(n['najdluzej'], ' s')}, poprzednio {j(n['przedtem'], ' s')}, czekanie w kolejce {j(n['czekal'], ' s')}",
         f"Odczyt z dysku {j(n['odczyt'], ' MB/s')}, wbudowanie {j(n['zapis'], ' MB/s')}, dźwięk gotowy zawczasu: {n['zawczasu']}, "
         f"drugi silnik: {n['drugi']['ile']} razy, średnio {j(n['drugi']['s'], ' s')}",
         f"trzeci silnik (angielskie napisy z pliku): {n['trzeci']['ile']} razy, średnio {j(n['trzeci']['s'], ' s')}",
         "Wyniki: " + (", ".join(f"{WYNIKI[k]} {v}" for k, v in n["wyniki"].items()) or "brak danych"),
         f"Kontrola biblioteki: {n['kontrola']['ile']} plików, typowo {j(n['kontrola']['typowo'], ' s')}"]
    w += [f"- {e['nazwa']}: {e['s']} s ({e['proc']}%)" for e in n["etapy"]] if n["ile"] else []
    w += [f"- baza {b['nazwa']}: pliki {b['pliki']}, {b['s']} s na plik, znalazła {b['znalazla']}, wybrana {b['wybrana']}, błędy {b['bledy']}" for b in n["bazy"]]
    w += ["", "## Strona", f"Czas użycia {s['minuty']} min, wczytanie: odpowiedź {j(s['odpowiedz'], ' ms')}, widać {j(s['widac'], ' ms')}, gotowa {j(s['gotowe'], ' ms')}, {j(s['kb'], ' kB')}",
          f"Reakcja na kliknięcie (p75) {j(s['klik'], ' ms')} z {s['ile_klik']}, płynność przewijania {j(s['plynnosc'], '%')} ({j(s['klatki'], ' klatek/s')}), "
          f"zacięcia {s['zaciecia']}, razem {s['zaciecia_s']} s"]
    w += [f"- {e['nazwa']}: wejścia {e['wejscia']}, reakcja {j(e['reakcja'], ' ms')}, dane {j(e['dane'], ' ms')}, klik {j(e['klik'], ' ms')}, płynność {j(e['plynnosc'], '%')}, "
          f"zacięcia {e['zaciecia']}, najgorsze {e['najgorsze']} ms" for e in s["ekrany"]]
    w += [f"- zacina: {x['nazwa']}, {x['ile']} razy, razem {x['suma']} ms, najdłużej {x['max']} ms" for x in s["winne"]]
    for tytul, lista in (("Odpowiedzi aplikacji", z["api"][:25]), ("Strony i dodatki", z["siec"])):
        w += ["", "## " + tytul] + [f"- {x['nazwa']}: {x['ile']} razy, typowo {x['typowo']} ms, p95 {x['wolne']} ms, najdłużej {x['max']} ms, błędy {x['bledy']}" for x in lista]
    w += ["", "## Pobieranie i start", f"Pobrane pliki: {p['ile']}, {p['gb']} GB, typowo {j(p['typowo'], ' MB/s')}, najlepiej {j(p['najlepiej'], ' MB/s')}",
          f"Uruchomienie aplikacji: typowo {j(z['start']['typowo'], ' s')} ({z['start']['ile']} razy)"]
    return "\n".join(w)
