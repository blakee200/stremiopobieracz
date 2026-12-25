"""Kolekcje: czy film jest częścią sagi, co jeszcze do niej należy i w jakiej kolejności to oglądać.

Skład sag jest w sagi_baza.py i działa bez internetu. Z kluczem TMDB dochodzą sagi spoza tej listy i nowe części sag, które na niej są.
Saga zawsze wynika z numeru filmu, nigdy z podobnego tytułu. Dlatego remake albo film o tej samej nazwie do niej nie trafi.
"""
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import biblioteka
import tmdb
from sagi_baza import FILMY, SAGI

DZIEN = 86400
SWIEZE = 14 * DZIEN         # tyle pamiętamy odpowiedzi TMDB
NOWE_OD = "2026"            # do sagi z listy TMDB dokłada tylko części od tego roku; starszych nie ma na niej celowo
PLAKAT = "https://images.metahub.space/poster/small/{}/img"
LOCK = threading.RLock()
STAN = {"plik": None, "trwa": False, "blad": "", "blad_czas": 0.0}
DANE = {}
W_SAGACH = {}               # numer filmu -> klucze sag z listy, najkrótsza pierwsza („Spider-Man” przed całym Marvelem)
for _s in sorted(SAGI.values(), key=lambda s: len(s["films"])):
    for _f in _s["films"]:
        W_SAGACH.setdefault(_f, []).append(_s["id"])


def puste():
    return {"filmy": {}, "sagi": {}, "daty": {}}


def otworz(plik):
    with LOCK:
        DANE.clear()
        DANE.update(puste())
        STAN.update(plik=plik, trwa=False, blad="", blad_czas=0.0)
        try:
            d = json.loads(plik.read_text("utf-8"))
            DANE.update({k: d[k] for k in puste() if isinstance(d.get(k), dict)})
        except (OSError, ValueError, AttributeError):
            pass


def zapisz():
    with LOCK:
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(DANE, ensure_ascii=False), "utf-8")
        os.replace(tmp, STAN["plik"])


def swieze(x, ile=SWIEZE):
    return bool(x) and time.time() - x["czas"] < ile


# ---------- TMDB ----------
def nazwa_kolekcji(n):
    """„Obcy - kolekcja”, „Kolekcja Obcy” i „Alien Collection” -> sama nazwa"""
    czysta = re.sub(r"(?i)\s*(?:[-–—:]\s*|\()?\b(?:kolekcja|collection|seria)\b\)?\s*$|^\s*kolekcja\s*[-–—:]?\s*", "", n).strip(" -–—:„”\"")
    return czysta or n


def z_tmdb(klucz, nr):
    """Kolekcja z TMDB, od najstarszej części. Części bez daty to tylko plotki, więc odpadają."""
    k = tmdb.pobierz(klucz, f"/collection/{nr}", language="pl-PL")

    def film(p):
        m = tmdb.pobierz(klucz, f"/movie/{int(p['id'])}")
        imdb = str(m.get("imdb_id") or "")
        return {"id": imdb if biblioteka.IMDB.fullmatch(imdb) else "", "name": str(m.get("title") or p.get("title") or "?"), "year": p["release_date"][:4],
                "date": p["release_date"], "poster": f"https://image.tmdb.org/t/p/w342{p['poster_path']}" if p.get("poster_path") else ""}
    czesci = sorted((p for p in k.get("parts") or [] if re.fullmatch(r"\d{4}-\d\d-\d\d", p.get("release_date") or "")), key=lambda p: p["release_date"])
    with ThreadPoolExecutor(4) as ex:
        return {"name": nazwa_kolekcji(str(k.get("name") or "?")), "films": list(ex.map(film, czesci)), "czas": time.time()}


def sprawdz(klucz, imdb):
    """Pyta TMDB, czy film należy do kolekcji, i zapamiętuje odpowiedź. -> numer kolekcji albo 0"""
    if not klucz or not biblioteka.IMDB.fullmatch(imdb or ""):
        return 0
    with LOCK:
        znany = DANE["filmy"].get(imdb)
    if not swieze(znany):
        wyniki = tmdb.pobierz(klucz, f"/find/{imdb}", external_source="imdb_id").get("movie_results") or []
        m = tmdb.pobierz(klucz, f"/movie/{int(wyniki[0]['id'])}") if wyniki else {}
        znany = {"saga": int((m.get("belongs_to_collection") or {}).get("id") or 0), "czas": time.time()}
        with LOCK:
            DANE["filmy"][imdb] = znany
    nr = str(znany["saga"])
    if znany["saga"] and not swieze(DANE["sagi"].get(nr)):
        saga = z_tmdb(klucz, nr)
        with LOCK:
            DANE["sagi"][nr] = saga
    return znany["saga"]


def do_sprawdzenia(numery):
    """Filmy spoza listy, o które nie pytaliśmy jeszcze TMDB"""
    with LOCK:
        return [i for i in numery if biblioteka.IMDB.fullmatch(i or "") and i not in W_SAGACH and not swieze(DANE["filmy"].get(i))]


def sprawdz_wiele(klucz, numery):
    """W tle, po jednym filmie. Przy błędzie przerywa i czeka 10 minut, żeby nie zasypywać TMDB."""
    with LOCK:
        if STAN["trwa"] or not klucz or time.time() - STAN["blad_czas"] < 600:
            return
        numery = do_sprawdzenia(numery)
        if not numery:
            return
        STAN.update(trwa=True, blad="", blad_czas=0.0)

    def praca():
        try:
            for i in numery:
                sprawdz(klucz, i)
        except (tmdb.BladTMDB, KeyError, TypeError, ValueError, AttributeError) as e:
            STAN.update(blad=str(e) if isinstance(e, tmdb.BladTMDB) else "TMDB przysłało niezrozumiałą odpowiedź.", blad_czas=time.time())
        finally:
            STAN["trwa"] = False
            zapisz()
    threading.Thread(target=praca, daemon=True).start()


# ---------- sagi ----------
def wyszedl(f):
    dzis = date.today().isoformat()
    return f["date"] <= dzis if f["date"] else f["year"] < dzis[:4]


def film(imdb, poboczny=False):
    f = {**FILMY[imdb], **{k: v for k, v in (DANE["daty"].get(imdb) or {}).items() if k != "czas" and v}}
    return {**f, "poster": PLAKAT.format(imdb), "side": poboczny}


def saga(klucz):
    """{"id", "name", "films": w kolejności premier, "story": kolejność wydarzeń jako miejsca na liście albo []}; None = nie ma takiej"""
    with LOCK:
        if klucz in SAGI:
            s = SAGI[klucz]
            filmy = [film(i, i in s["side"]) for i in s["films"]]
            znane = set(s["films"])
            kolekcja = (DANE["filmy"].get(s["films"][0]) or {}).get("saga")
            nowe = (DANE["sagi"].get(str(kolekcja)) or {}).get("films", [])
            # kolekcja TMDB bywa inaczej podzielona, więc musi pokrywać się z sagą, zanim coś do niej dołoży
            if sum(f["id"] in znane for f in nowe) * 2 > len(nowe):
                filmy += [{**f, "poster": PLAKAT.format(f["id"]) if f["id"] and wyszedl(f) else f["poster"], "side": False} for f in nowe
                          if f["id"] not in znane and f["date"] >= NOWE_OD and (f["id"] or not any(z["name"] == f["name"] for z in filmy))]
            kolej = s["story"] + list(range(len(s["films"]), len(filmy))) if s["story"] else []
            return {"id": klucz, "name": s["name"], "films": filmy, "story": kolej}
        t = DANE["sagi"].get(klucz[5:]) if klucz.startswith("tmdb-") else None
        if not t or len(t["films"]) < 2:        # jeden film to jeszcze nie saga
            return None
        return {"id": klucz, "name": t["name"], "story": [],
                "films": [{**f, "poster": PLAKAT.format(f["id"]) if f["id"] and wyszedl(f) else f["poster"], "side": False} for f in t["films"]]}


def dla_filmu(imdb):
    """Klucze sag, do których należy film, od najkrótszej"""
    if imdb in W_SAGACH:
        return W_SAGACH[imdb]
    with LOCK:
        nr = (DANE["filmy"].get(imdb) or {}).get("saga")
    klucz = f"tmdb-{nr}"
    return [klucz] if nr and saga(klucz) else []


def wszystkie(numery):
    """Cała lista oraz sagi z TMDB, do których należą podane filmy"""
    klucze = list(SAGI) + sorted({k for i in numery for k in dla_filmu(i)} - set(SAGI))
    return [saga(k) for k in klucze]


def odswiez(klucz_tmdb, klucz):
    """Przed pokazaniem sagi: nowe daty zapowiedzi z Cinemeta i nowe części z TMDB. -> komunikat o błędzie albo "" """
    zmiana, blad = False, ""
    if klucz in SAGI:
        with LOCK:
            stare = [i for i in SAGI[klucz]["films"] if not wyszedl(film(i)) and not swieze(DANE["daty"].get(i), DZIEN)]
        for i in stare[:6]:
            try:
                m = biblioteka.pobierz(f"/meta/movie/{i}.json").get("meta") or {}
            except (OSError, ValueError):
                break       # zostają daty, które już mamy
            kiedy, rok = str(m.get("released") or "")[:10], re.match(r"\d{4}", str(m.get("releaseInfo") or m.get("year") or ""))
            with LOCK:
                DANE["daty"][i] = {"date": kiedy, "year": kiedy[:4] or (rok[0] if rok else ""), "czas": time.time()}
            zmiana = True
    if klucz_tmdb:
        pierwszy = SAGI[klucz]["films"][0] if klucz in SAGI else next((i for i, f in list(DANE["filmy"].items()) if f"tmdb-{f['saga']}" == klucz), "")
        with LOCK:
            znany = DANE["filmy"].get(pierwszy)
            nowe = not swieze(znany) or znany["saga"] and not swieze(DANE["sagi"].get(str(znany["saga"])))
        if nowe:
            try:
                sprawdz(klucz_tmdb, pierwszy)
                zmiana = True
            except tmdb.BladTMDB as e:
                blad = str(e)
            except (KeyError, TypeError, ValueError, AttributeError):
                blad = "TMDB przysłało niezrozumiałą odpowiedź."
    if zmiana:
        zapisz()
    return blad
