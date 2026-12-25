"""Obserwowane seriale: które odcinki już wyszły, a nie ma ich jeszcze na dysku.

Sam niczego nie pobiera. Mówi tylko, które odcinki mają włączone autopobieranie; resztę robi stremio_picker.py.
"""
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import kalendarz

CO_ILE = 6 * 3600       # listy odcinków zmieniają się rzadko, a daty premier są w nich z góry
PO_BLEDZIE = 300
ZALEGLE = 26            # tyle brakujących odcinków pokazujemy od razu po dodaniu serialu
DOBA = 86400
KALENDARZ = 60, 400     # tyle dni wstecz i naprzód pokazuje kalendarz
AUTO_DNI = 14           # tak długo po premierze szukamy źródeł do autopobierania, potem odcinek czeka na kliknięcie

LOCK = threading.RLock()
STAN = {"plik": None, "trwa": False, "blad": "", "proba": 0.0}
# numer IMDb -> {"name", "year", "poster", "od": [sezon, odcinek], "zalatwione": [[sezon, odcinek]], "odcinki": [...], "czas",
#                 "glosno_od", "ogloszone": [[sezon, odcinek]], "auto_od", "zlecone": [[sezon, odcinek]], "dobor"}
# od = ostatni odcinek sprzed obserwowania; zalatwione = pobrane albo pominięte, więc nie wracają po usunięciu pliku
# glosno_od = powiadamiamy tylko o premierach od tej chwili; ogloszone = było już o nich powiadomienie
# auto_od = odcinki od tej chwili pobierają się same (brak = wyłączone); zlecone = były już w kolejce, więc drugi raz same nie ruszą
# dobor = jakość, seedy i reszta wyborów ze strony (partie.ustawienia)
SERIALE = {}


def otworz(plik):
    with LOCK:
        STAN["plik"] = Path(plik)
        SERIALE.clear()
        try:
            d = json.loads(STAN["plik"].read_text("utf-8"))
            SERIALE.update({k: v for k, v in d.items() if {"name", "od", "zalatwione", "odcinki", "czas"} <= set(v)})
            for s in SERIALE.values():      # zapisane, zanim aplikacja znała godziny: sprawdzamy od razu
                if any("hour" not in o for o in s["odcinki"]):
                    s["czas"] = 0.0
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError, TypeError):
            try:        # tej listy nie da się odtworzyć z dysku, więc zostaje kopia
                os.replace(STAN["plik"], STAN["plik"].with_suffix(".uszkodzone"))
            except OSError:
                pass


def zapisz():
    with LOCK:
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(SERIALE, ensure_ascii=False), "utf-8")
        os.replace(tmp, STAN["plik"])


def nr(o):
    return [o["season"], o["episode"]]


def wyszly(odcinki):
    teraz = time.time()
    return [o for o in odcinki if o["at"] and o["at"] <= teraz]


def zwykle(odcinki):
    """Bez odcinków specjalnych: mają przypadkowe daty i rzadko są tym, na co się czeka."""
    return sorted(({"id": o["id"], "season": int(o["season"]), "episode": int(o["episode"]), "title": o["name"],
                    "runtime": o["runtime"], "at": kalendarz.sekundy(o["at"]), "hour": bool(o.get("hour"))} for o in odcinki if int(o["season"]) > 0), key=nr)


def z_godzinami(nowe, stare):
    """Gdy źródło godzin akurat milczy, zostają te, które już znamy, chyba że katalog przesunął premierę."""
    znane = {tuple(nr(o)): o["at"] for o in stare if o.get("hour")}
    return [{**o, "at": t, "hour": True} if not o["hour"] and (t := znane.get(tuple(nr(o)))) and (not o["at"] or abs(o["at"] - t) < 3 * DOBA)
            else o for o in nowe]


def dodaj(serial, odcinki, mam):
    """Zaczyna od ostatniego odcinka, który już jest. Bez pobranych (albo przy dużych zaległościach) liczą się tylko nowe premiery."""
    odcinki = zwykle(odcinki)
    znane = [nr(o) for o in wyszly(odcinki)]
    ostatnie = znane[-ZALEGLE - 1:]
    sa = mam(serial, [{"season": s, "episode": e} for s, e in ostatnie])
    ostatni = max((n for n in ostatnie if tuple(n) in sa), default=znane[-1] if znane else [0, 0])
    with LOCK:
        SERIALE[serial["id"]] = {**{k: serial[k] for k in ("name", "year", "poster")}, "od": ostatni, "zalatwione": [],
                                 "odcinki": [o for o in odcinki if nr(o) > ostatni], "czas": time.time(),
                                 "glosno_od": time.time(), "ogloszone": []}
        zapisz()


def usun(vid):
    with LOCK:
        if SERIALE.pop(vid, None):
            zapisz()


def zalatw(vid, numery):
    """Pobrane albo pominięte odcinki przestają być nowe."""
    with LOCK:
        s = SERIALE.get(vid)
        nowe = [list(n) for n in numery if s and list(n) > s["od"] and list(n) not in s["zalatwione"]]
        if nowe:
            s["zalatwione"] += nowe
            zapisz()


def ustaw_auto(vid, wlacz, dobor):
    """Włączenie obejmuje też premiery z ostatniej doby, bo katalog często podaje samą datę. Starsze czekają na kliknięcie."""
    with LOCK:
        s = SERIALE.get(vid)
        if not s:
            return
        if not wlacz:
            s.pop("auto_od", None)
        else:
            s.setdefault("auto_od", time.time() - DOBA)
            s.setdefault("zlecone", [])
            s["dobor"] = dobor
        zapisz()


def ustaw_dobor(dobor):
    with LOCK:
        for s in SERIALE.values():
            if "auto_od" in s:
                s["dobor"] = dobor
        zapisz()


def samo(s, o):
    """Czy ten odcinek ma się pobrać bez kliknięcia"""
    return ("auto_od" in s and max(s["auto_od"], time.time() - AUTO_DNI * DOBA) <= o["at"] <= time.time()
            and nr(o) not in s["zalatwione"] + s["zlecone"])


def automatyczne():
    """-> [(serial, odcinki, dobór)] do pobrania bez pytania"""
    with LOCK:
        out = [({"id": vid, "name": s["name"], "year": s.get("year", "")},
                [dict(o) for o in wyszly(s["odcinki"]) if samo(s, o)], dict(s["dobor"])) for vid, s in SERIALE.items() if "auto_od" in s]
    return [x for x in out if x[1]]


def czeka_na_auto(vid, o):
    with LOCK:
        return vid in SERIALE and samo(SERIALE[vid], o)


def zlecone(vid, numery):
    """Odcinki trafiły do kolejki. O wyniku mówi powiadomienie z pobierania, więc „można pobrać” jest już zbędne."""
    with LOCK:
        s = SERIALE.get(vid)
        if s:
            for pole in ("zlecone", "ogloszone"):
                s.setdefault(pole, [])
                s[pole] += [list(n) for n in numery if list(n) not in s[pole]]
            zapisz()


def odswiez(pobierz, wymus=False):
    """Pobiera w tle listy odcinków starsze niż kilka godzin. Bez internetu zostają poprzednie."""
    with LOCK:
        teraz = time.time()
        if STAN["trwa"] or not wymus and STAN["blad"] and teraz - STAN["proba"] < PO_BLEDZIE:
            return
        stare = [k for k, s in SERIALE.items() if wymus or not 0 <= teraz - s["czas"] < CO_ILE]
        if not stare:
            return
        STAN.update(trwa=True, proba=teraz)
    bledy = []

    def jeden(vid):
        try:
            odcinki = zwykle(pobierz(vid))
        except Exception as e:
            bledy.append(e)
            return
        with LOCK:
            s = SERIALE.get(vid)
            if s and odcinki:       # pusta odpowiedź to chwilowy kłopot katalogu, a nie koniec serialu
                s["odcinki"] = z_godzinami([o for o in odcinki if nr(o) > s["od"]], s["odcinki"])
            if s:
                s["czas"] = time.time()

    def praca():
        try:
            with ThreadPoolExecutor(4) as ex:
                list(ex.map(jeden, stare))
            zapisz()
        except Exception as e:
            bledy.append(e)
        finally:
            STAN.update(trwa=False, blad="Nie udało się sprawdzić wszystkich seriali. Spróbuję ponownie później." if bledy else "")
    threading.Thread(target=praca, daemon=True).start()


def do_ogloszenia():
    """-> [(serial, odcinki)], które wyszły w czasie obserwowania i nie było o nich powiadomienia"""
    with LOCK:
        stare = [s for s in SERIALE.values() if "glosno_od" not in s]
        for s in stare:         # obserwowane, zanim aplikacja umiała powiadamiać: bez zaległych premier
            s.update(glosno_od=time.time(), ogloszone=[])
        if stare:
            zapisz()
        out = [({"id": vid, "name": s["name"], "year": s.get("year", "")},
                [dict(o) for o in wyszly(s["odcinki"]) if o["at"] >= s["glosno_od"] and nr(o) not in s["zalatwione"] + s["ogloszone"]])
               for vid, s in SERIALE.items()]
    return [(s, o) for s, o in out if o]


def ogloszone(vid, numery):
    with LOCK:
        if vid in SERIALE:
            SERIALE[vid]["ogloszone"] += [list(n) for n in numery]
            zapisz()


def spis(mam, w_toku):
    """-> seriale z datą następnego odcinka i odcinki do pobrania. w_toku = {(numer, sezon, odcinek)}"""
    with LOCK:
        seriale = json.loads(json.dumps(SERIALE))
    out, nowe, daty, teraz = [], [], [], time.time()
    for vid, s in seriale.items():
        serial = {"id": vid, **{k: s.get(k, "") for k in ("name", "year", "poster")}}
        czeka = [o for o in wyszly(s["odcinki"]) if nr(o) not in s["zalatwione"]]
        sa = mam(serial, czeka) if czeka else set()
        zalatw(vid, [nr(o) for o in czeka if tuple(nr(o)) in sa])
        czeka = [o for o in czeka if tuple(nr(o)) not in sa]
        nowe += [{**serial, **o, "sid": vid, "state": "busy" if (vid, *nr(o)) in w_toku else "", "auto": samo(s, o)} for o in czeka]
        daty += [{"sid": vid, **{k: o.get(k) for k in ("season", "episode", "title", "at", "hour")}} for o in s["odcinki"]
                 if o["at"] and teraz - KALENDARZ[0] * DOBA < o["at"] < teraz + KALENDARZ[1] * DOBA]
        dalej = min((o for o in s["odcinki"] if o["at"] and o["at"] > teraz), key=lambda o: o["at"], default=None)
        out.append({**serial, "new": len(czeka), "auto": "auto_od" in s,
                    "next": dalej and {**{k: dalej[k] for k in ("season", "episode", "at")}, "hour": bool(dalej.get("hour"))}})
    # najpierw seriale z najświeższą premierą, a w serialu odcinki po kolei
    swieze = {}
    for o in nowe:
        swieze[o["sid"]] = max(swieze.get(o["sid"], 0), o["at"])
    nowe.sort(key=lambda o: (-swieze[o["sid"]], o["sid"], nr(o)))
    out.sort(key=lambda s: (s["next"]["at"] if s["next"] else float("inf"), s["name"].casefold()))
    daty.sort(key=lambda o: (o["at"], o["sid"], nr(o)))
    return {"shows": out, "items": nowe, "dates": daty, "busy": STAN["trwa"], "error": STAN["blad"]}
