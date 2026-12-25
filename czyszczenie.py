"""Przegląd napisów w całej bibliotece i usuwanie z nich znaków wodnych. Zasady są w znaki.py, tu jest praca na plikach.

Działa samo, w tle, po jednym pliku. Każdy plik jest czytany raz, a potem dopiero, gdy się zmieni albo zmienią się zasady.
Obraz, dźwięk, czasy i pozostałe ścieżki są kopiowane bez zmian, a film jest podmieniany dopiero po sprawdzeniu gotowej kopii.
Napisy sprzed czyszczenia zostają spakowane w folderze aplikacji."""
import contextlib
import gzip
import hashlib
import json
import os
import shutil
import tempfile
import threading
import time
from pathlib import Path

import biblioteka
import kontrola
import napisy
import odtwarzacz
import znaki

LOCK = threading.RLock()
DANE = {"pliki": {}, "wstrzymane": False}       # ścieżka -> {"slad", "v", "ile", "teksty", "blad"}
STAN = {"plik": None, "praca": None, "teraz": "", "zapis": False, "ile": 0, "czas": 0.0, "dokladnie": -1e9}
PONOW = {}                          # ścieżka -> kiedy spróbować jeszcze raz, np. gdy film był otwarty
PONOW_S = 1800
TEKSTOWE = {"subrip": ".srt", "ass": ".ass", "ssa": ".ass"}
OBOK = (".srt", ".ass", ".ssa")
OGLADANIE_S = 90                    # tyle po ostatnim ruchu w odtwarzaczu dysk jest tylko dla niego

zajete = lambda: False              # aplikacja: teraz nie zaczynaj, np. trwa przesyłanie na telewizor


def otworz(plik):
    with LOCK:
        STAN["plik"] = Path(plik)
        DANE.update(pliki={}, wstrzymane=False)
        try:
            d = json.loads(STAN["plik"].read_text("utf-8"))
            if isinstance(d.get("pliki"), dict):
                DANE.update(pliki=d["pliki"], wstrzymane=bool(d.get("wstrzymane")))
        except (OSError, ValueError, AttributeError):
            pass


def zapisz(teraz=True):
    with LOCK:
        if not teraz and time.monotonic() - STAN["czas"] < 5:
            return
        STAN["czas"] = time.monotonic()
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(DANE, ensure_ascii=False), "utf-8")
        os.replace(tmp, STAN["plik"])


def slad(s):
    st = os.stat(s)
    return [st.st_size, st.st_mtime, [[q.name, q.stat().st_size, q.stat().st_mtime] for q in odtwarzacz.obok(s) if q.suffix.lower() in OBOK]]


def do_przejrzenia():
    """Najpierw tytuły oglądane ostatnio, potem najnowsze w bibliotece."""
    with biblioteka.LOCK:
        spis = {s: w.get("added") or 0 for s, w in biblioteka.DANE["pliki"].items()}
        znane = {s: [w["size"], w["mtime"]] for s, w in biblioteka.DANE["pliki"].items()}
        grupy = [[s for s, _ in l] for l in biblioteka.grupy().values()]
    with odtwarzacz.LOCK:
        ogladane = {s: w.get("at") or 0 for s, w in odtwarzacz.DANE["pozycje"].items()}
    kiedy = {s: max(ogladane.get(x, 0) for x in l) for l in grupy for s in l}
    wynik, dokladnie = [], time.monotonic() - STAN["dokladnie"] > 3600        # częściej nie ma po co budzić dysku
    if dokladnie:
        STAN["dokladnie"] = time.monotonic()
    for s in sorted(spis, key=lambda s: (-kiedy.get(s, 0), -spis[s], s)):
        with LOCK:
            w = DANE["pliki"].get(s)
        if w and not dokladnie and w["v"] == znaki.WERSJA and w["slad"][:2] == znane[s]:
            continue
        try:
            if PONOW.get(s, 0) <= time.time() and not (w and w["v"] == znaki.WERSJA and w["slad"] == slad(s)) \
                    and time.time() - os.path.getmtime(s) > 60 and not kontrola.zajety(s):
                wynik.append(s)
        except OSError:
            pass            # odłączony dysk
    with LOCK:
        for s in set(DANE["pliki"]) - set(spis):
            if not os.path.exists(s) and os.path.isdir(os.path.dirname(s)):
                del DANE["pliki"][s]
    return wynik


def ktos_oglada():
    with odtwarzacz.LOCK:
        return any(time.time() - (w.get("at") or 0) < OGLADANIE_S for w in odtwarzacz.DANE["pozycje"].values())


def przejrzyj():
    """Wywoływane co minutę. Wraca, gdy nie ma już nic do przejrzenia albo trzeba ustąpić miejsca."""
    with LOCK:
        if STAN["praca"] or DANE["wstrzymane"] or not odtwarzacz.programy():
            return          # ffmpeg instaluje się razem z pierwszymi napisami
        STAN["praca"] = {}
    try:
        zmienione, lista = False, do_przejrzenia()
        for nr, s in enumerate(lista):
            STAN["ile"] = len(lista) - nr
            if DANE["wstrzymane"] or zajete() or ktos_oglada():
                break
            praca = STAN["praca"] = {"status": "znaki", "cancel": False, "step": "", "check": "", "plan": [], "at": 0, "p_done": 0, "p_total": 0,
                                     "speed": 0, "since": time.time(), "path": s}
            with kontrola.kolej(praca) as moge:
                if not moge:
                    break
                STAN["teraz"] = s
                try:
                    if os.path.isfile(s) and not kontrola.zajety(s):
                        zmienione = jeden(s) or zmienione
                except napisy.Przerwane:
                    break
                except (napisy.BladApi, OSError, ValueError) as e:
                    PONOW[s] = time.time() + PONOW_S
                    opis = "plik jest otwarty w innym programie" if isinstance(e, PermissionError) else str(e)
                    print("Znaki wodne:", Path(s).name, opis)
                    with LOCK:
                        DANE["pliki"][s] = {**(DANE["pliki"].get(s) or {"ile": 0, "teksty": []}), "slad": [], "v": 0, "blad": opis}
                finally:
                    STAN["teraz"] = ""
            zapisz(False)
        else:
            STAN["ile"] = 0
        if zmienione:
            kontrola.po_pracy()
    finally:
        STAN.update(praca=None, teraz="")
        zapisz()


def kopia(s, nazwa, b):
    """Napisy sprzed czyszczenia, na wypadek pomyłki zasad."""
    f = STAN["plik"].with_name("napisy_przed_czyszczeniem")
    f.mkdir(parents=True, exist_ok=True)
    cel = f / f"{Path(s).stem[:80]}.{hashlib.sha1(s.encode()).hexdigest()[:8]}.{nazwa}.gz"
    if not cel.exists():            # pierwsza kopia jest tą prawdziwą
        cel.write_bytes(gzip.compress(b))


def jeden(s):
    """Jeden film: napisy obok i w środku. -> czy coś się zmieniło"""
    p, teksty, ile, stary = Path(s), {}, 0, slad(s)
    napisy.mow("szukam znaków wodnych w napisach...")
    with tempfile.TemporaryDirectory() as t, odtwarzacz.te_same_czasy(s):
        nowe = {}
        if p.suffix.lower() == ".mkv":
            nowe, zdjete = z_filmu(p, Path(t))
            for u in zdjete:
                teksty.update(u)
                ile += sum(u.values())
        if nowe:
            podmien(p, nowe)
        for q in odtwarzacz.obok(s):
            if q.suffix.lower() in OBOK and q.stat().st_size < 10_000_000:
                b = q.read_bytes()
                czyste, u = znaki.plik(b, q.suffix)
                if czyste and (b"-->" if q.suffix.lower() == ".srt" else b"Dialogue:") in czyste:
                    kopia(s, "obok" + q.name[len(p.stem):], b)
                    tmp = q.with_name(q.name + ".tworzenie")
                    try:
                        tmp.write_bytes(czyste)
                        os.replace(tmp, q)
                    finally:
                        tmp.unlink(missing_ok=True)
                    teksty.update(u)
                    ile += sum(u.values())
    if ile:
        kontrola.te_same_napisy(s, stary)
        kontrola.zmieniono(s, s)
    with LOCK:
        w = DANE["pliki"].get(s) or {}
        DANE["pliki"][s] = {"slad": slad(s), "v": znaki.WERSJA, "ile": w.get("ile", 0) + ile, "teksty": list(dict.fromkeys([*w.get("teksty", []), *teksty]))[:30], "blad": ""}
    PONOW.pop(s, None)
    return bool(ile)


def z_filmu(p, t):
    """-> ({numer ścieżki: plik bez znaków wodnych}, [usunięte teksty])"""
    lista = [(x[0], TEKSTOWE[x[2]]) for x in napisy.sciezki(p)[1] if x[1] == "subtitle" and x[2] in TEKSTOWE]
    if not lista:
        return {}, []
    cmd = [napisy.ffmpeg()[0], "-v", "error", "-nostdin", "-y", "-i", p]
    for nr, r in lista:
        cmd += ["-map", f"0:{nr}", "-c", "copy", "-f", r[1:], t / f"{nr}{r}"]
    rozmiar = p.stat().st_size
    r = napisy.ffmpeg_z_postepem(cmd, t / f"{lista[0][0]}{lista[0][1]}", napisy.info(napisy.ffmpeg()[1], p)[1], rozmiar, napisy.postep)
    if r.returncode:
        raise napisy.BladApi(f"nie udało się odczytać napisów: {r.stderr.strip()[-200:]}")
    nowe, zdjete = {}, []
    for nr, r in lista:
        q = t / f"{nr}{r}"
        b = q.read_bytes() if q.exists() else b""
        czyste, u = znaki.plik(b, r)
        if czyste and (b"-->" if r == ".srt" else b"Dialogue:") in czyste:      # ścieżki z samym podpisem nie da się zapisać pustej
            kopia(str(p), f"{nr}{r}", b)
            nowe[nr] = t / f"czyste{nr}{r}"
            nowe[nr].write_bytes(czyste)
            zdjete.append(u)
    return nowe, zdjete


def podmien(p, nowe):
    """Ten sam film z tymi samymi ścieżkami w tej samej kolejności, tylko wskazane napisy mają nową treść."""
    ff, fp = napisy.ffmpeg()
    if p.stat().st_size * 1.02 > shutil.disk_usage(p.parent).free:
        raise napisy.BladApi("za mało miejsca na dysku na kopię filmu")
    r = napisy.uruchom([fp, "-v", "error", "-show_entries", "stream=index,codec_type:stream_disposition", "-of", "json", p], limit=napisy.LIMIT_S)
    st = [x for x in json.loads(r.stdout or "{}").get("streams") or [] if x.get("codec_type") in ("video", "audio", "subtitle", "attachment")]
    cmd, kolej_plikow = [ff, "-v", "error", "-nostdin", "-y", "-fflags", "+genpts", "-i", p], list(nowe)
    for nr in kolej_plikow:
        cmd += ["-i", nowe[nr]]
    opisy = []
    for n, x in enumerate(st):
        nr = x["index"]
        cmd += ["-map", f"{kolej_plikow.index(nr) + 1}:0" if nr in nowe else f"0:{nr}"]
        # opisy ścieżek trzeba podać przy każdej, bo jedno wskazanie wyłącza kopiowanie pozostałych
        opisy += [f"-map_metadata:s:{n}", f"0:s:{nr}"]
        if x["codec_type"] != "attachment":
            opisy += [f"-disposition:{n}", "+".join(k for k, v in (x.get("disposition") or {}).items() if v) or "0"]
    tmp, we = p.with_name(p.stem + ".tworzenie"), napisy.info(fp, p)
    napisy.mow("usuwam znaki wodne z napisów...")
    STAN["zapis"] = True
    try:
        r = napisy.ffmpeg_z_postepem([*cmd, "-c", "copy", *opisy, "-map_metadata", "0", "-map_chapters", "0", "-max_interleave_delta", "0", "-f", "matroska", tmp],
                                     tmp, we[1], p.stat().st_size, napisy.postep)
        wy = napisy.info(fp, tmp) if tmp.exists() else ([], 0)
        if r.returncode or [t for t in wy[0] if t != "data"] != [x["codec_type"] for x in st] or wy[1] < we[1] - max(30, .01 * we[1]) \
                or tmp.stat().st_size < .97 * p.stat().st_size - 2_000_000:
            raise napisy.BladApi(f"nie udało się zapisać czystych napisów: {r.stderr.strip()[-200:]}")
        os.replace(tmp, p)
    finally:
        STAN["zapis"] = False
        with contextlib.suppress(OSError):
            tmp.unlink(missing_ok=True)


# ---------- dla strony ----------
def zapisuje():
    """Kopia filmu jest w trakcie tworzenia, więc aplikacja nie powinna się teraz zamykać."""
    return STAN["zapis"]


def rozkaz(co):
    with LOCK:
        DANE["wstrzymane"] = co == "wstrzymaj"
        if DANE["wstrzymane"] and STAN["praca"]:
            STAN["praca"]["cancel"] = True
        zapisz()
    if not DANE["wstrzymane"]:
        PONOW.clear()
        threading.Thread(target=przejrzyj, daemon=True).start()


def stan():
    with LOCK, biblioteka.LOCK:
        pliki = {s: DANE["pliki"][s] for s in biblioteka.DANE["pliki"] if s in DANE["pliki"]}
        return {"paused": DANE["wstrzymane"], "file": Path(STAN["teraz"]).name if STAN["teraz"] else "", "all": len(biblioteka.DANE["pliki"]),
                "seen": sum(w["v"] == znaki.WERSJA for w in pliki.values()), "clean": sum(bool(w["ile"]) for w in pliki.values()),
                "failed": sum(bool(w["blad"]) for w in pliki.values())}


def lista():
    """Co i skąd usunięto, od ostatnio zmienionych."""
    with LOCK, biblioteka.LOCK:
        out = []
        for s, w in DANE["pliki"].items():
            b = biblioteka.DANE["pliki"].get(s)
            if b and (w["ile"] or w["blad"]):
                o, (sezon, odcinek) = biblioteka.DANE["opisy"].get(biblioteka.numer(b)) or {}, biblioteka.miejsce(b)
                out.append({"name": o.get("name") or b["title"], "season": sezon, "episode": odcinek, "texts": w["teksty"], "error": w["blad"]})
        return {"items": sorted(out, key=lambda x: (napisy.norm(x["name"]), x["season"] or 0, x["episode"] or 0))}
