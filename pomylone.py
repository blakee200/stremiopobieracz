"""Pomylone sezony: odcinki anime zapisane w dalszym sezonie, które są tym samym nagraniem co odcinek o tym numerze z wcześniejszego.

Dawniej źródło „Tytuł - 06” mogło trafić na dysk jako S02E06, choć to był szósty odcinek pierwszego sezonu.
Nazwa pliku tego nie pokaże, dlatego porównujemy dźwięk dwóch fragmentów ze środka. Niczego nie usuwamy sami.
"""
import json
import os
import threading
from pathlib import Path

import anime
import biblioteka
import odtwarzacz

LOCK = threading.RLock()
zainstaluj = lambda: None       # aplikacja podstawia tu pobranie ffmpeg
DANE = {"pary": {}, "zostaw": [], "bylo": False}      # znak pary -> czy to to samo nagranie (None = nie udało się porównać)
STAN = {"plik": None, "trwa": False, "stop": False, "nr": 0, "ile": 0, "teraz": "", "blad": ""}
FRAGMENT = 60           # sekundy
MIEJSCA = (.4, .65)     # część odcinka: z dala od openingu, endingu i streszczenia
ROZNICA = 120           # ten sam odcinek z innego wydania może mieć inną planszę na końcu, ale nie jest o tyle dłuższy
PROG = .4               # część różnych bitów: to samo nagranie w innym kodeku ma do 0,33, a dwa różne co najmniej 0,48


def otworz(plik):
    with LOCK:
        STAN["plik"] = Path(plik)
        DANE.update(pary={}, zostaw=[], bylo=False)
        try:
            d = json.loads(STAN["plik"].read_text("utf-8"))
            DANE.update({k: d[k] for k, v in list(DANE.items()) if isinstance(d.get(k), type(v))})
        except (OSError, ValueError, AttributeError):
            pass


def zapisz():
    with LOCK:
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(DANE, ensure_ascii=False), "utf-8")
        os.replace(tmp, STAN["plik"])


def znak(a, b):
    """Para plików. Podmieniony plik ma inny rozmiar albo datę, więc porównamy go od nowa."""
    return "|".join(f"{x['path']}?{x['size']}?{x['mtime']}" for x in (a, b))


def pary():
    """-> (pary do porównania, ile odcinków dalszych sezonów nie ma odpowiednika we wcześniejszym)"""
    out, bez = [], 0
    with biblioteka.LOCK:
        for klucz, pliki in biblioteka.grupy().items():
            vid = biblioteka.numer(pliki[0][1])
            o = biblioteka.DANE["opisy"].get(vid) or {}
            if pliki[0][1]["kind"] != "series" or not anime.to_anime(vid or "", o.get("genres", [])):
                continue
            tytul = {"key": klucz, "name": o.get("name") or pliki[0][1]["title"], "poster": o.get("poster", "")}
            miejsca = {}
            for s, w in pliki:
                sezon, nr = biblioteka.miejsce(w)
                if sezon and nr is not None:
                    miejsca.setdefault((sezon, nr), []).append({"path": s, "size": w["size"], "mtime": w["mtime"], "season": sezon, "episode": nr})
            for (sezon, nr), moje in sorted(miejsca.items()):
                wczesniejsze = [x for z in range(1, sezon) for x in miejsca.get((z, nr), [])]
                bez += len(moje) if sezon > 1 and not wczesniejsze else 0
                out += [(tytul, x, y) for x in moje for y in wczesniejsze]
    return out, bez


def podobienstwo(a, b):
    """Najmniejsza część różnych bitów krótszego odcisku przyłożonego gdziekolwiek do dłuższego."""
    na, nb = len(a) // 4, len(b) // 4
    if na < FRAGMENT / odtwarzacz.KROK * .8 or nb < na:
        raise ValueError("nie da się odczytać dźwięku")
    x, y, maska = int.from_bytes(a, "little"), int.from_bytes(b, "little"), (1 << 32 * na) - 1
    return min(odtwarzacz.jedynki(x ^ (y >> 32 * i & maska)) for i in range(nb - na + 1)) / (32 * na)


def to_samo(a, b):
    """Czy dwa pliki to ten sam odcinek. Kodek, głośność i małe przesunięcie nie mają znaczenia."""
    da, db = (odtwarzacz.dlugosc(odtwarzacz.sonda(x)) for x in (a, b))
    if min(da, db) < 3 * FRAGMENT or abs(da - db) > ROZNICA:
        return False
    zapas = abs(da - db) + 10
    for m in MIEJSCA:
        od = da * m
        start = max(0, od - zapas)
        drugi = odtwarzacz.odcisk(b, start, od - start + FRAGMENT + zapas)
        # odcisk ma wiersz co 0,128 s, więc druga próba jest o pół wiersza dalej: któraś z nich trafi wystarczająco równo
        if not any(podobienstwo(odtwarzacz.odcisk(a, od + x, FRAGMENT), drugi) <= PROG for x in (0, odtwarzacz.KROK / 2)):
            return False
    return True


def pracuj():
    try:
        lista = [x for x in pary()[0] if znak(*x[1:]) not in DANE["pary"]]
        STAN.update(ile=len(lista))
        for n, (tytul, a, b) in enumerate(lista):
            if STAN["stop"]:
                return
            STAN.update(nr=n, teraz=f"{tytul['name']} S{a['season']:02d}E{a['episode']:02d}")
            if not (os.path.exists(a["path"]) and os.path.exists(b["path"])):       # odłączony dysk: spróbujemy następnym razem
                continue
            try:
                wynik = to_samo(a["path"], b["path"])
            except (OSError, ValueError, odtwarzacz.BladOdtwarzacza):
                wynik = None
            with LOCK:
                DANE["pary"][znak(a, b)] = wynik
                if wynik or n % 10 == 9:
                    zapisz()
        with LOCK:
            DANE["bylo"] = True
            # wyniki usuniętych i podmienionych plików nie są już potrzebne; na odłączonym dysku pliki zostają w bibliotece
            zyja = {znak(*x[1:]) for x in pary()[0]}
            DANE["pary"] = {k: v for k, v in DANE["pary"].items() if k in zyja}
            DANE["zostaw"] = [k for k in DANE["zostaw"] if k in zyja]
    except Exception as e:
        print("Pomylone sezony:", type(e).__name__, e)
        STAN["blad"] = "Sprawdzanie przerwał błąd. Kliknij „Sprawdź” jeszcze raz."
    finally:
        with LOCK:
            try:
                zapisz()
            except OSError:
                pass
            STAN.update(trwa=False, stop=False, teraz="")


def rozkaz(co, znaki=()):
    if co == "sprawdz":
        if not odtwarzacz.programy():
            zainstaluj()
            raise odtwarzacz.BladOdtwarzacza("Komputer przygotowuje narzędzie do odczytu dźwięku. Potrwa to kilka minut, spróbuj potem jeszcze raz.")
        with LOCK:
            if STAN["trwa"]:
                return
            for k in [k for k, v in DANE["pary"].items() if v is None]:     # nieudane jeszcze raz
                del DANE["pary"][k]
            STAN.update(trwa=True, stop=False, nr=0, ile=0, teraz="", blad="")
        threading.Thread(target=pracuj, daemon=True).start()
    elif co == "stop":
        STAN["stop"] = STAN["trwa"]
    elif co == "zostaw":
        with LOCK:
            DANE["zostaw"] = list(dict.fromkeys(DANE["zostaw"] + [k for k in znaki if k in DANE["pary"]]))
            zapisz()


def spis():
    lista, bez = pary()
    with LOCK:
        wyniki = [(znak(a, b), t, a, b) for t, a, b in lista]
        plik = lambda x: {**{k: x[k] for k in ("path", "size", "season", "episode")}, "there": os.path.exists(x["path"])}
        return {"items": [{**t, "id": k, "file": plik(a), "same": plik(b)} for k, t, a, b in wyniki if DANE["pary"].get(k) and k not in DANE["zostaw"]],
                "busy": STAN["trwa"], "stopping": STAN["stop"], "n": STAN["nr"], "of": STAN["ile"], "now": STAN["teraz"], "error": STAN["blad"], "ever": DANE["bylo"],
                "left": sum(k not in DANE["pary"] for k, *_ in wyniki), "failed": sum(DANE["pary"].get(k, 0) is None for k, *_ in wyniki),
                "checked": sum(DANE["pary"].get(k) is not None for k, *_ in wyniki), "alone": bez}
