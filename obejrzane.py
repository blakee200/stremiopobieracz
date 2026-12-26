"""Obejrzane w odtwarzaczu Kinomatu zapisuje się na połączonych kontach: AniList, Jellyfin i Stremio.

Tu jest tylko kolejka. Czeka na dysku, więc nic nie ginie, gdy serwis milczy albo aplikacja się zamknie. Do kolejki trafia
to, co obejrzano od włączenia tej funkcji; starszych pozycji nie dopisujemy bez pytania.
"""
import json
import os
import threading
import time
from pathlib import Path

LOCK = threading.RLock()
RUCH = threading.Event()            # coś doszło do kolejki albo zmieniły się konta
DANE = {"kolejka": [], "zapisane": []}
# kolejka:  {"kind", "id", "name", "year", "season", "episode", "path", "file": (sezon, odcinek) z nazwy pliku, "at", "gdzie": [serwisy], "proby", "od"}
#           „cofnij” = zdjąć oznaczenie; „razem” = [(sezon, odcinek)] oznaczone naraz, dla AniList, które liczy tylko postęp
# zapisane: {"kind", "name", "season", "episode", "at", "gdzie": [serwisy]}, najnowsze pierwsze
STAN = {"plik": None, "bledy": {}}
WAZNE = 30 * 86400                  # po miesiącu nieudanych prób rezygnujemy
PRZERWY = (60, 300, 900, 3600)      # sekundy do kolejnych prób


def otworz(plik):
    with LOCK:
        STAN["plik"] = Path(plik)
        STAN["bledy"] = {}
        try:
            d = json.loads(STAN["plik"].read_text("utf-8"))
        except (OSError, ValueError):
            d = {}
        for k in DANE:
            v = d.get(k) if isinstance(d, dict) else None
            DANE[k] = [x for x in v if isinstance(x, dict) and "gdzie" in x and "at" in x] if isinstance(v, list) else []


def zapisz():
    with LOCK:
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(DANE, ensure_ascii=False), "utf-8")
        os.replace(tmp, STAN["plik"])


def dodaj(wpis, serwisy):
    if not serwisy:
        return
    with LOCK:
        # ten sam odcinek obejrzany jeszcze raz, zanim zapisał się poprzedni
        DANE["kolejka"] = [x for x in DANE["kolejka"] if x["path"] != wpis["path"]]
        DANE["kolejka"].append({"at": time.time(), **wpis, "gdzie": list(serwisy), "proby": 0, "od": 0})
        zapisz()
    RUCH.set()


def zapomnij_razem(vid, odcinki):
    """Cofnięto oznaczenie, zanim zapisało się na AniList."""
    with LOCK:
        for x in list(DANE["kolejka"]):
            if x.get("razem") and x["id"] == vid:
                x["razem"] = [p for p in x["razem"] if tuple(p) not in odcinki]
                if not x["razem"]:
                    DANE["kolejka"].remove(x)
        zapisz()


def ponow():
    """Zmieniło się konto albo ustawienie, więc nie ma na co czekać."""
    with LOCK:
        STAN["bledy"] = {}
        for x in DANE["kolejka"]:
            x.update(proby=0, od=0)
    RUCH.set()


def wyczysc():
    with LOCK:
        DANE["kolejka"], STAN["bledy"] = [], {}
        zapisz()


def przetworz(serwisy, opisz=str):
    """serwisy = {nazwa: funkcja(wpis) -> czy coś zapisała}. Serwisu, którego już nie ma, nie próbujemy.
    Gdy jeden milczy, reszta idzie dalej, a on wróci przy następnej próbie. opisz(błąd) -> tekst dla użytkownika. -> czy coś zapisano"""
    teraz, milczy, bledy, zapisano = time.time(), set(), {}, False
    with LOCK:
        lista = list(DANE["kolejka"])
    for x in lista:
        if x.get("od", 0) > teraz:
            continue
        zostaje, udane = [], []
        for s in x["gdzie"]:
            if s not in serwisy or teraz - x["at"] > WAZNE:
                continue
            if s in milczy:
                zostaje.append(s)
                continue
            try:
                if serwisy[s](x):
                    udane.append(s)
            except Exception as e:
                milczy.add(s)
                bledy[s] = opisz(e)
                zostaje.append(s)
        with LOCK:
            if udane:
                zapisano = True
            if udane and not x.get("cofnij"):
                wpis = {k: x[k] for k in ("kind", "name", "season", "episode", "at")}
                stary = next((z for z in DANE["zapisane"] if all(z.get(k) == v for k, v in wpis.items())), None)
                if stary:       # reszta serwisów zapisała to wcześniej
                    stary["gdzie"] += udane
                else:
                    DANE["zapisane"] = [{**wpis, "gdzie": udane}, *DANE["zapisane"]][:30]
            if x in DANE["kolejka"]:        # w międzyczasie mógł zostać zastąpiony albo wyczyszczony
                if zostaje:
                    x.update(gdzie=zostaje, proby=x["proby"] + 1, od=time.time() + PRZERWY[min(x["proby"], len(PRZERWY) - 1)])
                else:
                    DANE["kolejka"].remove(x)
            zapisz()
    with LOCK:
        czekaja = {s for x in DANE["kolejka"] for s in x["gdzie"]}
        STAN["bledy"] = {s: b for s, b in {**STAN["bledy"], **bledy}.items() if s in czekaja}
    return zapisano


def stan():
    with LOCK:
        return {"waiting": len(DANE["kolejka"]), "error": " ".join(dict.fromkeys(STAN["bledy"].values())),
                "saved": [{k: x[k] for k in ("kind", "name", "season", "episode", "gdzie")} for x in DANE["zapisane"][:10]]}
