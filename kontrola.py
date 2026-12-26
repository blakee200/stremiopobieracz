"""Sprawdzanie napisów w całej bibliotece: czy są, czy siedzą w pliku i czy pasują do dźwięku. Naprawa na życzenie.

Najpierw szybki przegląd (same nagłówki plików), potem dokładny: dźwięk każdego filmu porównany z napisami.
Wyniki są zapamiętane, więc następnym razem sprawdzane są tylko nowe i zmienione pliki.
Obraz i dźwięk nigdy nie są zmieniane, a film jest podmieniany dopiero po sprawdzeniu gotowej kopii."""
import contextlib
import hashlib
import json
import os
import re
import shutil
import tempfile
import threading
import time
from pathlib import Path

import biblioteka
import kolejnosc
import napisy
import wydajnosc

LOCK = threading.RLock()
SZUKANIE = 4        # podnieś, gdy aplikacja znajdzie napisy, których dawniej nie widziała albo źle czytała (3: AnimeSub.info, 4: angielskie z obrazków): pliki bez napisów spróbują jeszcze raz
DANE = {"pliki": {}, "powody": {}, "w_toku": False, "szukanie": SZUKANIE}       # ścieżka -> wynik; powody: czemu nie ma napisów; w_toku: sprawdzanie przerwane zamknięciem aplikacji
STAN = {"plik": None, "trwa": "", "nr": 0, "ile": 0, "sciezka": "", "blad": "", "wersja": 1, "praca": None, "czas": 0.0, "zrobione": 0}
NAPRAWY, RECZNE, STOP = [], [], [False]          # RECZNE: pliki wskazane przyciskiem „Sprawdź napisy” przy filmie albo odcinku
PRZERWY = (1, 3, 12, 24, 24, 24)            # co ile godzin próbować, gdy źródło nie odpowiada; potem koniec prób
DLUGO_S = 20 * 3600                         # po takim czekaniu na bazę anime dostaje napisy przetłumaczone
OBOK = {".srt", ".ass", ".ssa", ".sub", ".vtt", ".txt"}
OBRAZKI = {"hdmv_pgs_subtitle", "dvd_subtitle", "dvb_subtitle", "xsub"}
DOBRE = ("dobre", "obrazkowe", "dubbing")   # film da się oglądać, więc obce języki są zbędne
SILNIKI = 6                                 # wersja oceny: 3 = obce napisy z filmu, 5 = osobno scena przed openingiem, 6 = sceny, które weszły na siebie
SZUKAJ = ("brak", "obce", "niepewne", "niepelne")       # potrzebne są nowe napisy
NAZWY = {"polski": "pl", "polskie": "pl", "polish": "pl", "english": "en", "angielski": "en", "angielskie": "en", "german": "de", "deutsch": "de",
         "french": "fr", "spanish": "es", "italian": "it", "czech": "cs"}

# podstawia aplikacja
jezyk = lambda: "pl"
zrodla = lambda: []
tlumacz = lambda: ""                                # klucz do tłumaczenia anime z angielskiego
bez_klucza = lambda: []                             # zaznaczone źródła, których nie można sprawdzić
zmieniono = lambda stara, nowa: None                # plik ma nową zawartość albo nazwę
zajety = lambda sciezka: False                      # czy plik jest właśnie pobierany albo przerabiany
dodano = lambda sciezka: None                       # ten plik ma już napisy
po_pracy = lambda: None                             # biblioteka powinna odczytać pliki na nowo


@contextlib.contextmanager
def kolej(praca):
    """Aplikacja wpuszcza tu na zmianę z napisami nowych pobrań. Oddaje False, gdy anulowano."""
    yield True


class Blad(Exception):
    """Błąd z komunikatem dla użytkownika."""


class BrakNapisow(Blad):
    """Źródła sprawdzone, ale nie ma w nich dobrych napisów. Treść mówi dlaczego, a ponow, czy warto jeszcze raz."""
    def __init__(self, tekst, ponow=None):
        super().__init__(tekst)
        self.ponow = ponow


# ---------- zapamiętane wyniki ----------
def otworz(plik):
    with LOCK:
        STAN["plik"] = Path(plik)
        DANE.update(pliki={}, powody={}, w_toku=False)
        try:
            d = json.loads(STAN["plik"].read_text("utf-8"))
            if isinstance(d.get("pliki"), dict):
                DANE.update(pliki=d["pliki"], powody=d.get("powody") or {}, w_toku=bool(d.get("w_toku")))
                for w in DANE["powody"].values():
                    ze_starej_wersji(w)
                    if (d.get("szukanie", 1) < 3 and re.search(r"nie ma [^.:]* w: [^.]*AnimeSub\.info|AnimeSub\.info: (?:są napisy|pobrany plik|w paczce|uszkodzona)", w["tekst"])
                            or d.get("szukanie", 1) < 4 and "Nie ma też angielskich napisów" in w["tekst"]) and not w.get("czeka"):
                        w.update(czeka=time.time(), od=time.time(), proby=0, bazy=[])
        except (OSError, ValueError, AttributeError):
            pass


def zapisz(teraz=True):
    with LOCK:
        STAN["wersja"] += 1
        if not teraz and time.monotonic() - STAN["czas"] < 5:
            return
        STAN["czas"] = time.monotonic()
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(DANE, ensure_ascii=False), "utf-8")
        os.replace(tmp, STAN["plik"])


def ze_starej_wersji(w):
    """Powody zapisane, zanim aplikacja umiała próbować sama. Te przejściowe też mają się doczekać."""
    if ", spróbuj jutro" in w["tekst"] or ", spróbuj później" in w["tekst"]:
        w["tekst"] = w["tekst"].replace(", spróbuj jutro", "").replace(", spróbuj później", "")
        bazy = re.findall(r"([\w.]+): (?:są napisy \(\d+\), ale )?dzienny limit", w["tekst"])
        if bazy or napisy.przejsciowy(w["tekst"]):
            w.update(czeka=time.time(), od=time.time(), proby=0, bazy=bazy)


def zapamietaj_powod(sciezka, tekst="", ponow=None, obok=None, niepewne=False):
    """Czemu ten plik nie ma napisów. Bez tekstu: napisy już są albo powód przestał być aktualny.
    ponow: przeszkoda jest przejściowa (patrz napisy.do_ponowienia), więc aplikacja sama spróbuje jeszcze raz.
    ponow["w_filmie"]: film ma własne napisy, ale nie są dobre. obok: napisy mają być w osobnym pliku; niepewne: obok filmu leżą napisy, które mogą nie pasować."""
    with LOCK:
        stary = DANE["powody"].pop(str(sciezka), None)
        if tekst and (DANE["pliki"].get(str(sciezka)) or {}).get("ocena") == "dobre":     # ocena pliku, który był tu przed ponownym pobraniem
            wyrzuc_poprawione(DANE["pliki"].pop(str(sciezka)))
        if tekst:
            w = DANE["powody"][str(sciezka)] = {"tekst": tekst, "kiedy": time.strftime("%Y-%m-%d"), "obok": bool(obok), "niepewne": niepewne}
            if ponow:
                stare = stary if stary and stary.get("czeka") else {}
                w.update(od=stare.get("od") or time.time(), proby=stare.get("proby", 0), bazy=ponow["limit"],
                         obok=stare.get("obok", False) if obok is None else obok, niepewne=niepewne,
                         w_filmie=ponow.get("w_filmie") or stare.get("w_filmie", False))
                odloz(w, ponow["kiedy"])
        if tekst or stary:
            zapisz()


def odloz(w, kiedy=0):
    """Ustala następną próbę: po odnowieniu limitu, a gdy źródło nie odpowiadało, po coraz dłuższej przerwie."""
    teraz = time.time()
    if w["bazy"]:
        # gdy baza nie podała godziny, przyjmujemy północ UTC; kilka minut zapasu na różnicę zegarów
        kiedy = kiedy or (teraz // 86400 + 1) * 86400
        w.update(czeka=min(max(kiedy, teraz) + 300, teraz + 25 * 3600), proby=0)
    elif w["proby"] < len(PRZERWY):
        w.update(czeka=teraz + PRZERWY[w["proby"]] * 3600, proby=w["proby"] + 1)
    else:
        w.pop("czeka", None)


def czekajace():
    """-> {ścieżka: powód} plików, którym aplikacja sama poszuka napisów. Od najdłużej czekających."""
    with LOCK, biblioteka.LOCK:
        return {s: w for s, w in sorted(DANE["powody"].items(), key=lambda x: x[1].get("od", 0))
                if w.get("czeka") and s in biblioteka.DANE["pliki"] and (DANE["pliki"].get(s) or {}).get("ocena") != "dobre"}


def ponow_czekajace():
    """Wywoływane co minutę: pliki, na które przyszła pora, trafiają do kolejki naprawy."""
    if STOP[0] and STAN["trwa"] or not zrodla():
        return
    pora = [s for s, w in czekajace().items() if w["czeka"] <= time.time() and not zajety(s) and os.path.isfile(s)]
    with LOCK:
        nowe = [s for s in pora if s not in NAPRAWY and s != STAN["sciezka"]]
        NAPRAWY.extend(nowe)
        if nowe:
            STAN["wersja"] += 1
            uruchom()


def ponow_anime():
    """Tłumaczenie właśnie włączono: anime, dla którego polskich napisów nie było, spróbuje jeszcze raz."""
    with LOCK, biblioteka.LOCK:
        for s, w in DANE["powody"].items():
            if not w.get("czeka") and (b := biblioteka.DANE["pliki"].get(s)):
                vid = biblioteka.numer(b) or ""
                if napisy.czy_anime({"imdb": vid, "gatunki": (biblioteka.DANE["opisy"].get(vid) or {}).get("genres")}):
                    # powody z wcześniejszych wersji nie mówią osobno, że obok filmu leżą niepewne napisy
                    w.update(czeka=time.time(), od=time.time(), proby=0, bazy=[], niepewne=w.get("niepewne") or bool(re.search(r"są napisy \(\d+\)", w["tekst"])),
                             w_filmie=w.get("w_filmie") or w["tekst"].startswith("w filmie są już napisy"))
        zapisz()


def odloz_reszte(sciezka):
    """Limit znowu wyczerpany: pozostałe pliki czekające na tę samą bazę nie próbują po kolei na darmo."""
    with LOCK:
        w = DANE["powody"].get(sciezka) or {}
        if not w.get("czeka") or not w["bazy"]:
            return
        for s in list(NAPRAWY):
            x = DANE["powody"].get(s) or {}
            if x.get("czeka") and set(x["bazy"]) & set(w["bazy"]):
                x["czeka"] = w["czeka"]
                NAPRAWY.remove(s)


def powod(sciezka):
    with LOCK:
        return dict(DANE["powody"].get(str(sciezka)) or {})


def przenies_powod(stara, nowa):
    with LOCK:
        if stara in DANE["powody"]:
            DANE["powody"][nowa] = DANE["powody"].pop(stara)
            zapisz()


def poprawione(sciezka, rozszerzenie):
    """Tu czekają napisy już przesunięte na miejsce, żeby naprawa nie liczyła wszystkiego drugi raz."""
    f = STAN["plik"].with_name("napisy_poprawione")
    f.mkdir(parents=True, exist_ok=True)
    return f / (hashlib.sha1(str(sciezka).encode()).hexdigest()[:20] + rozszerzenie)


def wyrzuc_poprawione(e):
    if e and e.get("poprawione"):
        with contextlib.suppress(OSError):
            Path(e["poprawione"]).unlink(missing_ok=True)


# ---------- co jest w pliku i obok niego ----------
def kod(x):
    x = re.split(r"[-_]", x.lower())[0]
    x = biblioteka.KODY.get(x, x)
    return NAZWY.get(x, "" if x in ("und", "mis", "mul", "zxx") else x)


def na_pewno_obcy(tekst, moj):
    """Długi tekst bez zwykłych słów mojego języka, np. węgierski, którego zgadnij() nie zna."""
    s = re.findall(r"[^\W\d_]+", tekst.lower())
    return moj in napisy.SLOWA and len(s) > 300 and sum(x in napisy.SLOWA[moj] for x in s) / len(s) < 0.05


def napisy_obok(p, folder):
    """Pliki z napisami do tego filmu. folder: lista plików z tego samego folderu.
    -> [(plik, człon nazwy z językiem, czy nazwa zgadza się z filmem)]"""
    filmy = [x for x in folder if x.suffix.lower() in napisy.WIDEO]
    wynik, i = [], napisy.rozpoznaj(p)
    for q in folder:
        if q.suffix.lower() not in OBOK or q.suffix.lower() == ".sub" and q.with_suffix(".idx") in folder:
            continue
        moj = max((v for v in filmy if q.name.startswith(v.stem + ".")), key=lambda v: len(v.stem), default=None)
        if moj:
            if moj.stem == p.stem:
                wynik.append((q, q.name[len(p.stem):-len(q.suffix)].strip(".").lower(), True))
        elif q.suffix.lower() != ".txt":
            # stare napisy często mają inną nazwę niż film; dopasowanie i tak sprawdzi dźwięk
            j = napisy.rozpoznaj(q)
            ten_odcinek = i["typ"] == j["typ"] == "episode" and (i["sezon"], i["odcinek"]) == (j["sezon"], j["odcinek"]) \
                and sum((r["sezon"], r["odcinek"]) == (i["sezon"], i["odcinek"]) for r in map(napisy.rozpoznaj, filmy)) == 1
            if ten_odcinek or len(filmy) == 1 and i["typ"] == "movie":
                wynik.append((q, "", False))
    return [x for x in wynik if not re.search(r"forced|wymuszone", x[1])]


def odcisk(p, obok):
    st = p.stat()
    return [st.st_size, st.st_mtime, sorted([q.name, q.stat().st_size, q.stat().st_mtime] for q, *_ in obok)]


def zawartosc(p, folder=None):
    """Szybki przegląd jednego pliku: ścieżki, napisy obok i to, czego nie trzeba sprawdzać z dźwiękiem."""
    moj, obok = jezyk(), napisy_obok(p, folder if folder is not None else list(p.parent.iterdir()))
    sek, sciezki = napisy.sciezki(p, lambda: STOP[0])
    e = {"odcisk": odcisk(p, obok), "jezyk": moj, "silniki": SILNIKI, "minuty": sek / 60, "obok": [], "napisy": [], "ocena": "", "o_ile": 0, "skad": None, "blad": "",
         "audio": sorted({kod(j) for _, typ, _, j, *_ in sciezki if typ == "audio"})}
    for nr, typ, format_, j, tytul, wymuszone in sciezki:
        if typ == "subtitle":
            j = kod(j) or next((NAZWY[s] for s in re.findall(r"\w+", tytul.lower()) if s in NAZWY), "")
            e["napisy"].append({"nr": nr, "format": format_, "jezyk": j, "wymuszone": wymuszone})
    for q, czlon, pewne in obok:
        try:
            srt = napisy.na_srt(q.read_bytes()) if q.stat().st_size < 10_000_000 else ""
        except (OSError, ValueError, IndexError):
            continue
        ile = len(re.findall("-->", srt))
        if ile >= 5:
            podpis = next((k for k in map(kod, czlon.split(".")) if k in biblioteka.JEZYKI), "")
            e["obok"].append({"plik": q.name, "jezyk": napisy.zgadnij(napisy.tresc(srt)) or podpis or moj, "pewne": pewne, "ile": ile})
    if not kandydaci(e):
        e["ocena"] = bez_kandydatow(e)
    return e


def kandydaci(e):
    """Napisy, które mogą być tymi właściwymi: najpierw z filmu, potem z plików obok."""
    return ([("film", n) for n in e["napisy"] if n["format"] in napisy.TEKSTOWE and not n["wymuszone"] and n["jezyk"] in (e["jezyk"], "")]
            + [("obok", o) for o in sorted(e["obok"], key=lambda o: not o["pewne"]) if o["jezyk"] == e["jezyk"]])


def wyjmij(wzor, e, n, dokad):
    """Jedna ścieżka napisów z małego pliku z dźwiękiem."""
    return napisy.wyjmij(wzor, [(x["nr"], x["format"]) for x in e["napisy"]], n["nr"], dokad)


def porownaj(wzor, plik, srt, t, e, p, nr):
    """Ocena jednych napisów. Dźwięk potwierdza tylko czasy, więc tekst przy złych kwestiach trzeba poprawić przed porównaniem."""
    popr = kolejnosc.popraw(srt) if plik.suffix == ".srt" else ""
    if popr:
        plik = t / f"tekst{nr}.srt"
        plik.write_text(popr, encoding="utf-8")
    wynik = napisy.sprawdz(wzor, plik, t, e["jezyk"], p)
    return ("przesuniete", 0.0, plik) if popr and wynik[0] == "dobre" else wynik


def dokladnie(p, e):
    """Porównuje napisy z dźwiękiem i zapisuje w e najlepszy wynik."""
    wzor, najlepszy = napisy.dzwiek(p), None
    napisy.WOLNY_DYSK.set()
    napisy.mow("sprawdzam, czy napisy pasują do dźwięku...")
    ranga = {"dobre": 4, "przesuniete": 3, "niepewne": 2, "obce": 1, "niepelne": 0}
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        lista, teksty = kandydaci(e), {}
        for skad, n in lista:       # ścieżki bywają bez podpisu albo podpisane źle, więc najpierw wszystkie rozpoznajemy
            if skad == "film" and (plik := wyjmij(wzor, e, n, t)):
                teksty[n["nr"]] = plik, napisy.na_srt(plik.read_bytes())
                tekst = napisy.tresc(teksty[n["nr"]][1])
                n["jezyk"] = napisy.zgadnij(tekst) or n["jezyk"] or ("nierozpoznany" if na_pewno_obcy(tekst, e["jezyk"]) else "")
        for nr, (skad, n) in enumerate(lista):
            if skad == "film":
                plik, srt = teksty.get(n["nr"], (None, ""))
                if n["jezyk"] not in (e["jezyk"], "") or not srt:
                    continue
                ile = srt.count("-->")
                if ile < max(5, 3 * e["minuty"]):       # same szyldy albo wstawki w obcym języku
                    wynik = ("niepelne", 0.0, None)
                else:
                    wynik = porownaj(wzor, plik, srt, t, e, p, nr)
            else:
                zrodlo = p.with_name(n["plik"])
                ass = zrodlo.suffix.lower() in (".ass", ".ssa")
                plik = t / f"obok{nr}{'.ass' if ass else '.srt'}"
                b = zrodlo.read_bytes()
                srt = czysty_tekst(b) if ass else napisy.na_srt(b, napisy.obraz(p)[0])
                plik.write_text(srt, encoding="utf-8")
                wynik = porownaj(wzor, plik, srt, t, e, p, nr)
                if not n["pewne"] and wynik[0] not in ("dobre", "przesuniete"):
                    continue        # plik o innej nazwie, najwyraźniej do czegoś innego
            if najlepszy is None or ranga[wynik[0]] > ranga[najlepszy[0][0]]:
                najlepszy = wynik, skad, n
            if wynik[0] == "dobre":
                break
        if not najlepszy:
            e.update(ocena=bez_kandydatow(e), o_ile=0, skad=None)
            return
        (ocena, o_ile, popr), skad, n = najlepszy
        e.update(ocena=ocena, o_ile=round(o_ile, 1) if abs(o_ile) < 900 else 0, skad=[skad, n["nr"] if skad == "film" else n["plik"]])
        if popr:
            cel = poprawione(p, popr.suffix)
            shutil.copyfile(popr, cel)
            e["poprawione"] = str(cel)


def bez_kandydatow(e):
    wlasne = [n for n in e["napisy"] if n["jezyk"] == e["jezyk"] and n["format"] in OBRAZKI and not n["wymuszone"]]
    return "obrazkowe" if wlasne else "dubbing" if e["jezyk"] in e["audio"] else "brak"


def czysty_tekst(b):
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        b = b.decode("utf-16", "replace").encode("utf-8")
    return napisy.na_tekst(b)


# ---------- wnioski ----------
def zbedne(e):
    """Ścieżki napisów w innych językach. Nieznany język nie jest zbędny."""
    return [n for n in e["napisy"] if n["jezyk"] not in (e["jezyk"], "")]


def osobne(e):
    """Pliki obok filmu, które znikną, gdy napisy będą w środku."""
    uzyty = e["skad"][1] if e["skad"] and e["skad"][0] == "obok" else ""
    return [o["plik"] for o in e["obok"] if o["jezyk"] == e["jezyk"] and (o["pewne"] or o["plik"] == uzyty)]


def te_same_napisy(s, stary):
    """Z napisów zniknęły tylko znaki wodne, więc wynik porównania z dźwiękiem zostaje. stary: [rozmiar, data, ...] pliku sprzed zmiany."""
    p = Path(s)
    with LOCK:
        e = DANE["pliki"].get(s)
        if e and e["odcisk"][:2] == stary[:2]:
            e["odcisk"] = json.loads(json.dumps(odcisk(p, napisy_obok(p, list(p.parent.iterdir())))))
            zapisz()


def problemy(e):
    if e["blad"]:
        return ["blad"]
    w = [e["ocena"]] if e["ocena"] and e["ocena"] not in DOBRE else []
    if osobne(e):
        w.append("osobno")
    if e["ocena"] in DOBRE and zbedne(e):
        w.append("zbedne")
    return w


# ---------- naprawa ----------
def napraw(p, e):
    """Jeden film. Zmienia tylko napisy; obraz i dźwięk są kopiowane 1:1. -> (nowa ścieżka, uwaga)"""
    swiezy = odcisk(p, napisy_obok(p, list(p.parent.iterdir())))
    if json.loads(json.dumps(swiezy)) != json.loads(json.dumps(e["odcisk"])):
        raise Blad("ten plik zmienił się od sprawdzenia, sprawdź bibliotekę jeszcze raz")
    with tempfile.TemporaryDirectory() as t:
        t, nowe, tytul = Path(t), None, ""
        if e["ocena"] in SZUKAJ:
            nowe, tytul = szukaj(p, t)
            if e.get("osobno"):     # tak użytkownik wybrał przy pobieraniu
                shutil.copyfile(nowe, napisy.cel(p, e["jezyk"]))
                return p, ""
        elif e["ocena"] == "przesuniete":
            nowe = Path(e.get("poprawione") or "")
            if not nowe.is_file():
                raise Blad("brakuje przygotowanych napisów, sprawdź bibliotekę jeszcze raz")
        elif e["skad"] and e["skad"][0] == "obok":
            b, ass = p.with_name(e["skad"][1]).read_bytes(), Path(e["skad"][1]).suffix.lower() in (".ass", ".ssa")
            nowe = t / ("napisy.ass" if ass else "napisy.srt")
            nowe.write_text(czysty_tekst(b) if ass else napisy.na_srt(b, napisy.obraz(p)[0]), encoding="utf-8")
        # zostają: napisy w moim języku (przy nowych tylko wymuszone i obrazkowe) i te, których języka nie znamy
        glowne = e["skad"][1] if e["skad"] and e["skad"][0] == "film" else None
        zostaw = [n for n in e["napisy"] if n["jezyk"] in (e["jezyk"], "") and not
                  (nowe and (n["nr"] == glowne or n["jezyk"] == e["jezyk"] and n["format"] in napisy.TEKSTOWE and not n["wymuszone"]))]
        zostaw.sort(key=lambda n: (n["nr"] != glowne, n["wymuszone"], n["nr"]))
        niepotrzebne, out = osobne(e), p
        if nowe or len(zostaw) != len(e["napisy"]):
            out, n = p.with_suffix(".mkv"), 2
            while out != p and out.exists():
                out, n = p.with_name(f"{p.stem} - wersja {n}.mkv"), n + 1
            napisy.wbuduj(p, nowe, out, e["jezyk"], [(x["nr"], x["format"]) for x in zostaw], tytul=tytul)
    uwagi = []
    if out != p:
        with biblioteka.SKAN:
            try:
                biblioteka.do_kosza(p)
            except OSError:
                out.unlink()
                raise Blad("film jest otwarty w innym programie, zamknij go i spróbuj ponownie")
            zmieniono(str(p), str(out))
    elif nowe or len(zostaw) != len(e["napisy"]):
        zmieniono(str(p), str(p))
    for n in niepotrzebne:
        try:
            if p.with_name(n).exists():
                biblioteka.do_kosza(p.with_name(n))
        except OSError:
            uwagi.append(f"nie udało się usunąć {n}")
    return out, "; ".join(uwagi)


def szukaj(p, t):
    """Nowe napisy z baz, dopasowane do dźwięku, a dla anime w ostateczności przetłumaczone. Pliki obok filmu zostają takie, jakie były.
    -> (plik, tytuł ścieżki)"""
    bazy = zrodla()
    if not bazy:
        raise Blad("żadne źródło napisów nie jest gotowe, uzupełnij je w Ustawieniach")
    with biblioteka.LOCK:
        w = biblioteka.DANE["pliki"].get(str(p))
        if not w:
            raise Blad("tego pliku nie ma już w bibliotece")
        vid, serial = biblioteka.numer(w), w["kind"] == "series"
        o = biblioteka.DANE["opisy"].get(vid) or {}
        sezon, odcinek = biblioteka.miejsce(w)
        tytul, rok = o.get("name") or w["title"], re.match(r"\d{4}", o.get("year") or w["year"] or "")
    co = {"typ": "episode" if serial else "movie", "tytul": tytul, "rok": int(rok[0]) if rok else None, "sezon": sezon, "odcinek": odcinek,
          "imdb": vid, "wydanie": p.stem}
    if o.get("genres"):
        co["gatunki"] = o["genres"]
    cel, k = napisy.cel(p, jezyk()), {"jezyk": jezyk(), "pominiete": bez_klucza(), "gemini": tlumacz(), "dlugo": time.time() - (powod(p).get("od") or time.time()) > DLUGO_S}
    zapas = cel.read_bytes() if cel.exists() else None
    czas = (cel.stat().st_atime, cel.stat().st_mtime) if zapas is not None else None
    try:
        wynik = napisy.obsluz(p, k, bazy, nadpisz=True, opis_pliku=co, wbudowane=False)
        if wynik == "ok":
            shutil.copyfile(cel, t / "nowe.srt")
            return t / "nowe.srt", napisy.tytul_napisow(k)
    finally:
        if zapas is not None:
            cel.write_bytes(zapas)
            os.utime(cel, czas)
        else:
            cel.unlink(missing_ok=True)
    wydajnosc.wynik(wynik)
    raise BrakNapisow(k["powod"], k["ponow"])


# ---------- praca w tle ----------
def folder_plikow(p, pamiec):
    if p.parent not in pamiec:
        pamiec[p.parent] = [x for x in p.parent.iterdir() if x.suffix.lower() in OBOK | napisy.WIDEO | {".idx"}]
    return pamiec[p.parent]


def do_powtorki(e):
    """Wynik ze starszej wersji oceny, który może się teraz zmienić."""
    stare = e.get("silniki", 2)
    if e["ocena"] in ("dobre", "przesuniete"):      # tylko odcinki, bo filmy nie mają sceny przed openingiem
        return stare < SILNIKI and e["minuty"] < 70
    return e["ocena"] in ("niepewne", "obce") and stare < 3 and any(n["jezyk"] != e["jezyk"] and not n["wymuszone"] for n in e["napisy"])


def aktualny(e, p, folder):
    return bool(e) and e["jezyk"] == jezyk() and not do_powtorki(e) and json.loads(json.dumps(odcisk(p, napisy_obok(p, folder)))) == e["odcisk"]


def przeniesiony(p):
    """Wynik pliku, który ktoś przeniósł do innego folderu: rozmiar i data zostają te same."""
    st = p.stat()
    for s, e in DANE["pliki"].items():
        if e["odcisk"][:2] == [st.st_size, st.st_mtime] and not os.path.exists(s):
            return s
    return None


def szybki_przeglad():
    """-> pliki do porównania z dźwiękiem"""
    with biblioteka.LOCK:
        spis = sorted(biblioteka.DANE["pliki"].items(), key=lambda x: (napisy.norm(x[1]["title"]), x[1]["season"] or 0, x[1]["episode"] or 0))
    pamiec, dalej = {}, []
    STAN.update(ile=len(spis), nr=0)
    for nr, (s, _) in enumerate(spis, 1):
        if STOP[0]:
            raise napisy.Przerwane
        p = Path(s)
        STAN.update(nr=nr, sciezka=s)
        if not p.is_file() or zajety(s):
            continue        # odłączony dysk albo plik w trakcie pobierania
        try:
            with LOCK:
                stary = s if s in DANE["pliki"] else przeniesiony(p)
                e = DANE["pliki"].pop(stary) if stary else None
                if e:
                    DANE["pliki"][s] = e
            if not aktualny(e, p, folder_plikow(p, pamiec)) or e["blad"]:
                wyrzuc_poprawione(e)
                e = zawartosc(p, folder_plikow(p, pamiec))
            with LOCK:
                DANE["pliki"][s] = e
            if not e["ocena"]:
                dalej.append(s)
        except (OSError, ValueError, napisy.BladApi) as x:
            st = p.stat() if p.exists() else None
            with LOCK:
                DANE["pliki"][s] = pusty([st.st_size, st.st_mtime, []] if st else [0, 0, []], str(x))
        zapisz(False)
    with LOCK:
        for s in set(DANE["pliki"]) - {s for s, _ in spis}:       # usunięte z biblioteki
            wyrzuc_poprawione(DANE["pliki"].pop(s))
        for s in set(DANE["powody"]) - {s for s, _ in spis}:
            if not zajety(s):
                del DANE["powody"][s]
    zapisz()
    return dalej


def pusty(slad, blad):
    return {"odcisk": slad, "jezyk": jezyk(), "minuty": 0, "obok": [], "napisy": [], "ocena": "", "o_ile": 0, "skad": None, "blad": blad, "audio": []}


def nowa_praca():
    p = {"status": "przegląd", "cancel": STOP[0], "step": "", "check": "", "plan": [], "at": 0, "p_done": 0, "p_total": 0, "speed": 0, "since": time.time(), "path": ""}
    STAN["praca"] = p
    return p


def powod_bledu(x):
    if isinstance(x, (Blad, napisy.BladApi, OSError, ValueError)):
        return str(x)
    print("Kontrola napisów:", type(x).__name__, x)
    return f"błąd w aplikacji ({type(x).__name__}: {x})"


def sprawdz_jeden(s, nastepny):
    praca, p = nowa_praca(), Path(s)
    praca["path"] = s
    with kolej(praca) as moge:
        if not moge:
            raise napisy.Przerwane
        with LOCK:
            e = DANE["pliki"].get(s)
        if not e or e["ocena"] or not p.is_file():       # z oceną: w międzyczasie ktoś sprawdził ten plik ręcznie
            return
        if nastepny:
            threading.Thread(target=napisy.z_wyprzedzeniem, args=(Path(nastepny), lambda: STOP[0]), daemon=True).start()
        napisy.WOLNY_DYSK.clear()
        try:
            with wydajnosc.plik("kontrola", p.stem):
                dokladnie(p, e)
        except napisy.Przerwane:
            raise
        except Exception as x:      # kłopot z jednym plikiem nie może przerwać sprawdzania reszty
            e["blad"] = powod_bledu(x)
        finally:
            napisy.WOLNY_DYSK.set()
            napisy.posprzataj(p)
        zapisz(False)


def sprawdz_recznie(s):
    """Plik wskazany przez użytkownika: od nowa, nawet gdy ma już wynik. Stary wynik zostaje, dopóki nie ma nowego."""
    praca, p = nowa_praca(), Path(s)
    praca["path"] = s
    with kolej(praca) as moge:
        if not moge:
            raise napisy.Przerwane
        with LOCK:
            stary = DANE["pliki"].get(s)
        try:
            if zajety(s):
                raise Blad("ten plik jest jeszcze w pobieraniu")
            if not p.is_file():
                raise Blad("nie widzę tego pliku, może dysk jest odłączony")
            napisy.przygotuj_silnik()
            napisy.ffmpeg()
            e = zawartosc(p)
            if not e["ocena"]:
                with wydajnosc.plik("kontrola", p.stem):
                    dokladnie(p, e)
        except napisy.Przerwane:
            raise
        except Exception as x:      # błąd musi być widać przy pliku, inaczej zostałby tam stary wynik
            st = p.stat() if p.is_file() else None
            e = pusty([st.st_size, st.st_mtime, []] if st else [0, 0, []], powod_bledu(x))
        finally:
            napisy.WOLNY_DYSK.set()
            napisy.posprzataj(p)
        if stary and stary.get("naprawione"):
            e["naprawione"] = stary["naprawione"]
        if stary and stary.get("poprawione") != e.get("poprawione"):
            wyrzuc_poprawione(stary)
        with LOCK:
            DANE["pliki"][s] = e
        zapisz()


def do_uzupelnienia(p, w):
    """Świeży opis pliku, który czekał na napisy. None, gdy w międzyczasie ktoś je dodał."""
    napisy.przygotuj_silnik()
    e = zawartosc(p)
    obok = [o for o in e["obok"] if o["jezyk"] == e["jezyk"]]
    if w.get("niepewne") and obok:
        e.update(ocena="niepewne", skad=["obok", next((o for o in obok if o["pewne"]), obok[0])["plik"]])
    elif e["ocena"] in DOBRE or e["ocena"] == "brak":      # DOBRE bez porównania z dźwiękiem to obrazkowe albo dubbing
        e["ocena"] = "brak"
    elif w.get("w_filmie") and not obok:
        e.update(ocena="obce", skad=["film", kandydaci(e)[0][1]["nr"]])
    else:
        return None
    return {**e, "osobno": w.get("obok", False)}


def napraw_jeden(s):
    praca, p = nowa_praca(), Path(s)
    praca["path"] = s
    with LOCK:
        e, czeka = DANE["pliki"].get(s), powod(s)
    if not czeka.get("czeka"):
        czeka = None
    if not e and not czeka:
        return
    with kolej(praca) as moge:
        if not moge:
            raise napisy.Przerwane
        try:
            if zajety(s):
                raise Blad("ten plik jest jeszcze w pobieraniu")
            if not p.is_file():
                raise Blad("nie widzę tego pliku, może dysk jest odłączony")
            if czeka:
                stary, e = e, do_uzupelnienia(p, czeka)
                if not e:
                    zapamietaj_powod(s)
                    dodano(s)
                    return
                e = {**(stary or {}), **e}
            with wydajnosc.plik("naprawa", p.stem):
                out, uwaga = napraw(p, e)
            nowy = zawartosc(out)
            if nowy["ocena"] == "":         # napisy właśnie przeszły sprawdzenie, nie trzeba drugiego
                nowy.update(ocena="dobre", skad=["film", kandydaci(nowy)[0][1]["nr"]] if kandydaci(nowy)[0][0] == "film" else ["obok", kandydaci(nowy)[0][1]["plik"]])
            nowy.update(naprawione=time.time(), nieudane=uwaga)
            wyrzuc_poprawione(e)
            with LOCK:
                DANE["pliki"].pop(s, None)
                DANE["pliki"][str(out)] = nowy
            zapamietaj_powod(s)
            zapamietaj_powod(out)
            dodano(str(out))
        except (napisy.Limit, napisy.Niedostepne, BrakNapisow) as x:
            if p.is_file() and e["odcisk"][:2] != [p.stat().st_size, p.stat().st_mtime]:       # z anime zniknęło „Signs & Songs”
                with contextlib.suppress(napisy.BladApi, OSError, ValueError):
                    nowy = zawartosc(p)
                    with LOCK:
                        DANE["pliki"][s] = nowy
                    zmieniono(s, s)
            nieudane(s, str(x))
            zapamietaj_powod(s, str(x), x.ponow, niepewne=bool(czeka and czeka.get("niepewne")))
            odloz_reszte(s)
        except (Blad, napisy.BladApi, OSError, ValueError) as x:
            nieudane(s, "plik jest otwarty w innym programie" if isinstance(x, PermissionError) else str(x))
            with LOCK:
                if czeka and s in DANE["powody"]:       # powód zostaje, a próba powtórzy się za jakiś czas
                    DANE["powody"][s]["bazy"] = []
                    odloz(DANE["powody"][s])
        zapisz()


def nieudane(s, tekst):
    with LOCK:
        if s in DANE["pliki"]:
            DANE["pliki"][s]["nieudane"] = tekst


def pracuj():
    """Jeden wątek na wszystko. Naprawa i pliki wskazane ręcznie mają pierwszeństwo przed dalszym sprawdzaniem."""
    koniec = False
    try:
        dalej, przejrzane = [], not DANE["w_toku"]
        while True:
            with LOCK:
                s = NAPRAWY.pop(0) if NAPRAWY else None
                reczny = RECZNE.pop(0) if RECZNE and not s else None
                if not s and not reczny and przejrzane and not dalej:
                    STAN.update(trwa="", sciezka="", praca=None)
                    DANE["w_toku"], koniec = False, True
                    break
                STAN["wersja"] += 1
                STAN["sciezka"] = s or reczny or STAN["sciezka"]
                STAN["trwa"] = "naprawa" if s else "plik" if reczny else "sprawdzanie" if przejrzane else "przeglad"
            if STOP[0]:
                raise napisy.Przerwane
            if s:
                napraw_jeden(s)
                STAN["zrobione"] += 1
            elif reczny:
                sprawdz_recznie(reczny)
            elif not przejrzane:
                nowa_praca()
                with kolej(STAN["praca"]) as moge:
                    if not moge:
                        raise napisy.Przerwane
                    napisy.przygotuj_silnik()       # razem z nim jest ffmpeg
                    napisy.ffmpeg()
                dalej, przejrzane = szybki_przeglad(), True
                STAN.update(nr=0, ile=len(dalej))
            else:
                s = dalej.pop(0)
                STAN.update(nr=STAN["nr"] + 1, sciezka=s)
                sprawdz_jeden(s, dalej[0] if dalej else None)
    except napisy.Przerwane:
        pass
    except Exception as e:
        STAN["blad"] = f"Sprawdzanie się przerwało: {e or type(e).__name__}"
        print("Kontrola napisów:", type(e).__name__, e)
    finally:
        with LOCK:
            if not koniec:
                NAPRAWY.clear()
                RECZNE.clear()
                DANE["w_toku"] = False
                STAN.update(trwa="", sciezka="", praca=None)
        zapisz()
        if STOP[0]:
            napisy.posprzataj()
        po_pracy()


def uruchom():
    with LOCK:
        if STAN["trwa"]:
            return
        STOP[0] = False
        STAN.update(trwa="zaczynam", blad="", nr=0, ile=0, zrobione=0)
    threading.Thread(target=pracuj, daemon=True).start()


def rozkaz(co, sciezki=()):
    with LOCK:
        if co == "sprawdz":
            if STAN["trwa"]:
                raise Blad("Poczekaj, aż skończy się to, co trwa.")
            DANE["w_toku"] = True
            zapisz()
            uruchom()
        elif co == "stop":
            STOP[0] = True
            for s in [*NAPRAWY, STAN["sciezka"]]:       # inaczej ruszyłyby znowu za minutę
                w = DANE["powody"].get(s) or {}
                if w.get("czeka"):
                    w["czeka"] = max(w["czeka"], time.time() + 3 * 3600)
            NAPRAWY.clear()
            RECZNE.clear()
            zapisz()
            if STAN["praca"]:
                STAN["praca"]["cancel"] = True
        elif co == "plik":          # przycisk przy jednym filmie albo odcinku
            if STOP[0] and STAN["trwa"]:
                raise Blad("Poczekaj chwilę, kończę poprzednią pracę.")
            for s in sciezki:
                if not biblioteka.zna(s) or not os.path.isfile(s):
                    raise Blad("Nie widzę tego pliku. Mógł zostać usunięty albo przeniesiony, albo dysk jest odłączony.")
                if zajety(s):
                    raise Blad("Ten plik jest jeszcze w pobieraniu.")
                if s not in RECZNE and stan_pliku(s)["now"] == "":
                    RECZNE.append(s)
            STAN["wersja"] += 1
            if RECZNE:
                uruchom()
        elif co == "napraw":
            if STOP[0] and STAN["trwa"]:
                raise Blad("Poczekaj chwilę, kończę poprzednią pracę.")
            for s in sciezki:
                e = DANE["pliki"].get(s)
                if e and s not in NAPRAWY and problemy(e) and not e["blad"]:
                    e["nieudane"] = ""
                    NAPRAWY.append(s)
            STAN["wersja"] += 1
            if NAPRAWY:
                uruchom()
        elif co == "teraz":         # nie czekaj na odnowienie limitu
            if STOP[0] and STAN["trwa"]:
                raise Blad("Poczekaj chwilę, kończę poprzednią pracę.")
            if not zrodla():
                raise Blad("Żadne źródło napisów nie jest gotowe, uzupełnij je w Ustawieniach.")
            moje = [s for s in czekajace() if s in sciezki and s != STAN["sciezka"]]
            NAPRAWY.extend(s for s in moje if s not in NAPRAWY)
            STAN["wersja"] += 1
            if NAPRAWY:
                uruchom()
        elif co == "odpusc":        # powód zostaje przy filmie, ale aplikacja nie szuka już sama
            for s in sciezki:
                DANE["powody"].get(s, {}).pop("czeka", None)
                if s in NAPRAWY:
                    NAPRAWY.remove(s)
            zapisz()
        elif co == "dobre":         # użytkownik obejrzał i napisy pasują
            for s in sciezki:
                e = DANE["pliki"].get(s)
                if e and e["ocena"] in ("przesuniete", "niepewne", "obce", "niepelne"):
                    wyrzuc_poprawione(e)
                    e.pop("poprawione", None)
                    e.update(ocena="dobre", o_ile=0, nieudane="", silniki=SILNIKI)
                    zapamietaj_powod(s)
            zapisz()


def naprawia():
    return bool(NAPRAWY) or STAN["trwa"] == "naprawa"


def wznow():
    """Po ponownym uruchomieniu aplikacji kończy sprawdzanie, które ktoś zaczął."""
    if DANE["w_toku"]:
        uruchom()


def wniosek(s, e):
    """Wynik jednego pliku dla strony."""
    return {"path": s, "kinds": problemy(e), "shift": e["o_ile"], "langs": sorted({biblioteka.JEZYKI.get(n["jezyk"], n["jezyk"]) for n in zbedne(e)}), "extra": len(zbedne(e)),
            "side": osobne(e), "error": e["blad"], "mkv": s.lower().endswith(".mkv"), "checked": bool(e["ocena"])}


def stan_pliku(s):
    """Wynik i postęp przy filmie albo odcinku. now: '' | 'czeka' | 'plik' | 'sprawdzanie' | 'naprawa'"""
    with LOCK:
        teraz, praca, e = STAN["trwa"] if STAN["sciezka"] == s else "", STAN["praca"] or {}, DANE["pliki"].get(s)
        teraz = teraz if teraz in ("plik", "sprawdzanie", "naprawa") else "czeka" if s in RECZNE or s in NAPRAWY else ""
        out = {"now": teraz, "step": praca.get("step", "") if teraz not in ("", "czeka") else "", "result": None}
        try:        # wynik pliku, który się od tamtej pory zmienił, nic już nie mówi
            st = os.stat(s)
            if e and (e["ocena"] or e["blad"]) and e["jezyk"] == jezyk() and e["odcisk"][:2] == [st.st_size, st.st_mtime]:
                out["result"] = {**wniosek(s, e), "verdict": e["ocena"], "failed": e.get("nieudane") or ""}
        except OSError:
            pass
        return out


def stany(sciezki):
    return {s: stan_pliku(s) for s in sciezki}


def spis(wersja=0):
    """Dane dla strony. Lista tylko wtedy, gdy zmieniła się od podanej wersji."""
    with LOCK, biblioteka.LOCK:
        praca = STAN["praca"] or {}
        out = {"version": STAN["wersja"], "state": STAN["trwa"], "n": STAN["nr"], "of": STAN["ile"], "error": STAN["blad"], "todo": len(NAPRAWY), "done": STAN["zrobione"],
               "file": Path(STAN["sciezka"]).name, "step": praca.get("step", ""), "p_done": praca.get("p_done", 0), "p_total": praca.get("p_total", 0), "stopping": bool(STAN["trwa"]) and STOP[0]}
        if wersja == STAN["wersja"]:
            return out
        items, dobre, czeka, czekaja = [], 0, 0, set(NAPRAWY) | ({STAN["sciezka"]} if STAN["trwa"] == "naprawa" else set())
        for klucz, pliki in biblioteka.grupy().items():
            o = biblioteka.DANE["opisy"].get(biblioteka.numer(pliki[0][1])) or {}
            for s, w in pliki:
                e = DANE["pliki"].get(s)
                if not e:
                    czeka += 1
                    continue
                kto, sezon_odc = problemy(e), biblioteka.miejsce(w)
                if not kto:
                    dobre, czeka = dobre + bool(e["ocena"]), czeka + (not e["ocena"])
                    continue
                items.append({**wniosek(s, e), "key": klucz, "name": o.get("name") or w["title"], "season": sezon_odc[0], "episode": sezon_odc[1], "poster": o.get("poster", ""),
                              "failed": e.get("nieudane") or ("brak" in kto and powod(s).get("tekst")) or "", "waiting": s in czekaja})
        items.sort(key=lambda x: (napisy.norm(x["name"]), x["season"] or 0, x["episode"] or 0))
        lista = []
        for s, w in czekajace().items():
            b = biblioteka.DANE["pliki"][s]
            o, sezon_odc = biblioteka.DANE["opisy"].get(biblioteka.numer(b)) or {}, biblioteka.miejsce(b)
            lista.append({"path": s, "name": o.get("name") or b["title"], "season": sezon_odc[0], "episode": sezon_odc[1], "poster": o.get("poster", ""),
                          "why": w["tekst"], "at": w["czeka"], "waiting": s in czekaja})
        lista.sort(key=lambda x: (napisy.norm(x["name"]), x["season"] or 0, x["episode"] or 0))
        return {**out, "items": items, "later": lista, "good": dobre, "unchecked": czeka, "fixed": sum(bool(e.get("naprawione")) for e in DANE["pliki"].values()), "ever": bool(DANE["pliki"])}
