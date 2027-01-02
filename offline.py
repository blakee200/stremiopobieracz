"""Pliki do oglądania bez internetu na iPadzie i MacBooku: MP4 z napisami, gotowy do pobrania w przeglądarce.

iPad i Mac nie otwierają same MKV, więc ffmpeg robi osobny plik MP4. Oryginał jest tylko czytany. Gotowe pliki mają
końcówkę .kinomat, żeby Jellyfin i biblioteka nie wzięły ich za filmy, i po pewnym czasie znikają same.

Program na Maca (macos/) ma własny odtwarzacz, więc dostaje oryginał ("orig") bez przeliczania i bez drugiego pliku na dysku.
Tylko napisy z osobnego pliku albo przesunięte są najpierw wkładane do kopii MKV, co trwa kilka sekund.
"""
import ctypes
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import napisy
import odtwarzacz

LOCK = threading.RLock()
LISTA = []                  # {"id", "path", "name", "sub", "audio", "burn", "q", "state", "size", "file", "note", "error", "at", "got"}, dla Maca też "orig", "tag", "a", "s", "gpu", "kopia"
STAN = {"plik": None, "folder": None, "zainstaluj": None, "watek": None, "wysylane": 0}
WYSYLKI = {}                # id -> ile połączeń właśnie pobiera ten plik
TERAZ = {"id": "", "proces": None, "pct": 0.0, "eta": 0, "stop": False}
BUDZIK, BUDZIK_ORYGINALOW = threading.Event(), threading.Event()
KONCOWKA = ".kinomat"
PO_POBRANIU, BEZ_POBRANIA = 86400, 7 * 86400        # po ilu sekundach gotowy plik znika
CZCIONKI = (".ttf", ".otf", ".ttc")
W_TOKU = ("czeka", "robi")


class BladOffline(Exception):
    """Komunikat dla użytkownika."""


class Przerwane(Exception):
    pass


def otworz(plik, folder, zainstaluj):
    """folder() -> gdzie trzymać gotowe pliki, zainstaluj() instaluje ffmpeg. Przerwane przygotowanie zaczyna się od nowa po uruchom()."""
    STAN.update(plik=Path(plik), folder=folder, zainstaluj=zainstaluj)
    try:
        d = json.loads(STAN["plik"].read_text("utf-8"))
        LISTA[:] = [x for x in d if isinstance(x, dict) and {"id", "path", "name", "state", "file"} <= set(x)]
    except (OSError, ValueError, TypeError):
        pass
    for x in LISTA:
        if x["state"] == "robi":
            x["state"] = "czeka"


def zapisz():
    with LOCK:
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(LISTA, ensure_ascii=False), "utf-8")
        os.replace(tmp, STAN["plik"])


# ---------- co zrobić z plikiem ----------
def bez_zmian(v):
    """Czy iPad i Mac odtworzą ten obraz bez przeliczania."""
    return v.get("codec_name") in ("h264", "hevc") and bool(odtwarzacz.kodek(v)) and v.get("profile") != "High 10" and v.get("pix_fmt") in ("yuv420p", "yuvj420p", "yuv420p10le")


def wybierz_napisy(subs, jezyk):
    """Pełne napisy w moim języku, najpierw tekstowe. Napisy obrazkowe też się nadają, bo można je wtopić w obraz."""
    moje = [s for s in subs if s["lang"] == jezyk]
    l = sorted(moje, key=lambda s: (s["forced"], not s["ok"], not s["main"])) or [s for s in subs if not s["lang"] and s["ok"] and not s["forced"]]
    return l[0]["i"] if l else ""


def rozmiar(o, sciezka, q):
    """Szacunkowy rozmiar w bajtach; q = 0 to obraz bez zmian."""
    if not q:
        return os.path.getsize(sciezka)
    _, b, d = odtwarzacz.JAKOSCI[q]
    return int(odtwarzacz.dlugosc(o) * (obraz_kbps(o, b) + d) * 125)


def obraz_kbps(o, granica):
    """Z oszczędnego pliku nie robimy większego niż trzeba; H.264 potrzebuje ok. 1,5 raza więcej niż HEVC."""
    zrodlo = odtwarzacz.liczba((o.get("format") or {}).get("bit_rate")) / 1000
    return int(min(granica, max(500, zrodlo * 1.5))) if zrodlo else granica


def opcje(sciezka, jezyk):
    """Co można wybrać dla tego pliku."""
    o = odtwarzacz.sonda(sciezka)
    x = odtwarzacz.opis(o, sciezka)
    jakosci = [q for q in odtwarzacz.JAKOSCI if q <= max(x["height"], 360)]
    return {"audio": x["audio"], "pref": x["pref"], "subs": x["subs"], "sub": wybierz_napisy(x["subs"], jezyk), "height": x["height"], "copy": bez_zmian(odtwarzacz.obraz(o)),
            "sizes": {q: rozmiar(o, sciezka, q) for q in ([0] if bez_zmian(odtwarzacz.obraz(o)) else []) + jakosci}}


def plan(o, x, wtopic, q):
    """-> wysokość obrazu po przeliczeniu albo 0, gdy obraz zostaje bez zmian"""
    v, wys = odtwarzacz.obraz(o), x["height"]
    mozna = [k for k in odtwarzacz.JAKOSCI if k <= max(wys, 360)]
    cel = next((k for k in mozna if k <= q), mozna[-1]) if q else 0
    if not wtopic and bez_zmian(v) and (not cel or wys <= cel and x["rate"] and x["rate"] <= x["rates"][cel]):
        return 0
    return cel or mozna[0]


# ---------- napisy ----------
def zegar(t, srt=False):
    n = max(0, round(t * (1000 if srt else 100)))
    s, u = divmod(n, 1000 if srt else 100)
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d},{u:03d}" if srt else f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}.{u:02d}"


def linie_napisow(sciezka, ktore):
    """-> (wiersze pliku ASS, przesunięcie, które trzeba dodać do czasów)"""
    p, start = odtwarzacz.napisy_od(sciezka, ktore, 0)
    TERAZ["proces"] = p
    b = p.communicate()[0]
    sprawdz_stop()
    if p.returncode or b"Dialogue:" not in b:
        raise BladOffline("Nie udało się odczytać napisów z tego pliku. Wybierz inne napisy albo wersję bez nich.")
    return b.decode("utf-8", "replace").splitlines(), odtwarzacz.przesuniecia(sciezka).get(ktore, 0) - start


def przesun_ass(linie, ile):
    out = []
    for l in linie:
        if l.startswith("Dialogue:"):
            pola = l.split(",", 3)
            try:
                a, b = odtwarzacz.czas(pola[1]) + ile, odtwarzacz.czas(pola[2]) + ile
            except (ValueError, IndexError):
                continue
            if b <= 0:
                continue
            l = ",".join([pola[0], zegar(a), zegar(b), pola[3]])
        out.append(l)
    return "\n".join(out) + "\n"


def na_srt(linie, ile, sciezka=None):
    """Zwykły tekst bez nachodzących na siebie kwestii, bo w MP4 w jednej chwili może być tylko jedna."""
    kw = sorted((max(0.0, k["s"] + ile), k["e"] + ile, (not k["top"], nr), k["t"]) for nr, k in enumerate(odtwarzacz.kwestie(linie, 0.0, sciezka)) if k["e"] + ile > 0)
    granice, trwa, i, out = sorted({t for a, b, *_ in kw for t in (a, b)}), [], 0, []
    for a, b in zip(granice, granice[1:]):
        trwa = [k for k in trwa if k[1] > a]
        while i < len(kw) and kw[i][0] <= a:
            trwa.append(kw[i])
            i += 1
        t = "\n".join(dict.fromkeys(k[3] for k in sorted(trwa, key=lambda k: k[2])))
        if not t or b - a < .02:
            continue
        if out and out[-1][2] == t and a - out[-1][1] < .02:
            out[-1][1] = b
        else:
            out.append([a, b, t])
    return "".join(f"{n}\n{zegar(a, True)} --> {zegar(b, True)}\n{t}\n\n" for n, (a, b, t) in enumerate(out, 1))


def czcionki(ff, o, sciezka, folder):
    """Czcionki dołączone do pliku. Nazwy nadajemy sami, bo te z pliku mogą prowadzić poza folder."""
    folder.mkdir()
    cmd = []
    for s in o["streams"]:
        nazwa = next((str(v) for k, v in (s.get("tags") or {}).items() if k.lower() == "filename"), "")
        if s.get("codec_type") == "attachment" and nazwa.lower().endswith(CZCIONKI):
            cmd += [f"-dump_attachment:{s['index']}", folder / f"{s['index']}{nazwa[-4:].lower()}"]
    if cmd:
        odtwarzacz.wynik([ff, "-v", "error", "-nostdin", "-y", *cmd, "-i", sciezka], 60)


# ---------- przygotowanie ----------
def sprawdz_stop():
    if TERAZ["stop"]:
        raise Przerwane


def polecenie(ff, o, x, z, cel, wtopic, sub, out):
    """Cały wiersz poleceń ffmpeg. W jego folderze roboczym leżą już napisy.ass albo napisy.srt."""
    v = odtwarzacz.obraz(o)
    a = next((s for s in o["streams"] if s["index"] == (z["audio"] if z["audio"] >= 0 else x["pref"]) and s.get("codec_type") == "audio"), None) or \
        next((s for s in o["streams"] if s.get("codec_type") == "audio" and (s.get("disposition") or {}).get("default")), None) or \
        next((s for s in o["streams"] if s.get("codec_type") == "audio"), None)
    tekst = sub and sub["ok"]
    cmd = [ff, "-v", "error", "-nostdin", "-y", "-progress", "pipe:1", "-i", z["path"]]
    if tekst and not wtopic:
        cmd += ["-i", "napisy.srt"]
    if cel:
        szer, kbps, kbps_dzwieku = odtwarzacz.JAKOSCI[cel]
        f = odtwarzacz.filtr_obrazu(ff, v, szer)
        if wtopic and not tekst:        # napisy z Blu-ray to obrazki wielkości ekranu, a film bywa niższy
            f = f"[0:{sub['i']}]scale={v['width']}:-1[s];[0:{v['index']}][s]overlay=0:H-h:eof_action=pass,{f}[v]"
            cmd += ["-filter_complex", f, "-map", "[v]"]
        else:
            cmd += ["-map", f"0:{v['index']}", "-vf", f + (",subtitles=f=napisy.ass:fontsdir=czcionki" if wtopic else "")]
        cmd += ["-c:v", *odtwarzacz.koder(ff, obraz_kbps(o, kbps)), "-g", "96"]
    else:
        kbps_dzwieku = 0
        cmd += ["-map", f"0:{v['index']}", "-c:v", "copy", *(["-tag:v", "hvc1"] if v.get("codec_name") == "hevc" else [])]
    if a:
        kanaly = min(int(a.get("channels") or 2), 2 if cel else 6)
        cmd += ["-map", f"0:{a['index']}"]
        cmd += ["-c:a", "copy"] if a.get("codec_name") == "aac" and not cel else \
               ["-c:a", "aac", "-ac", kanaly, "-ar", "48000", "-b:a", f"{kbps_dzwieku or (384 if kanaly > 2 else 192)}k", "-af", "aresample=async=1000"]
        jezyk = napisy.KODY.get(next((d["lang"] for d in x["audio"] if d["i"] == a["index"]), ""))
        cmd += ["-metadata:s:a:0", f"language={jezyk}"] if jezyk else []
    if tekst and not wtopic:
        cmd += ["-map", "1:0", "-c:s", "mov_text", "-metadata:s:s:0", f"language={napisy.KODY.get(sub['lang'], 'und')}", "-disposition:s:0", "default"]
    return [*cmd, "-dn", "-map_metadata", "-1", "-map_chapters", "-1", "-metadata", f"title={z['name']}", "-max_muxing_queue_size", "4096",
            "-movflags", "+faststart", "-f", "mp4", out]


def przygotuj(z):
    if not os.path.isfile(z["path"]):
        raise BladOffline("Nie widzę już tego filmu. Mógł zostać usunięty albo przeniesiony, albo dysk jest odłączony.")
    if not odtwarzacz.programy():
        STAN["zainstaluj"]()
    ff = odtwarzacz.programy()[0]
    o = odtwarzacz.sonda(z["path"])
    x = odtwarzacz.opis(o, z["path"])
    ktore = wybierz_napisy(x["subs"], z["lang"]) if z["sub"] == "auto" else z["sub"]
    sub = next((s for s in x["subs"] if s["i"] == ktore), None)
    if ktore and not sub:
        raise BladOffline("Nie widzę już wybranych napisów. Przygotuj plik jeszcze raz.")
    wtopic = bool(sub) and (z["burn"] or not sub["ok"])
    cel = plan(o, x, wtopic, z["q"])
    z["note"] = ", ".join([f"{cel}p" if cel else f"oryginalny obraz {x['height']}p",
                           "bez napisów" if not sub else ("napisy w obrazie" if wtopic else "napisy do włączenia") + (f" ({sub['name']})" if sub["name"] else "")])
    folder = Path(STAN["folder"]())
    folder.mkdir(parents=True, exist_ok=True)
    potrzeba, wolne = rozmiar(o, z["path"], cel) * 1.03, shutil.disk_usage(folder).free
    if potrzeba > wolne:
        raise BladOffline(f"Za mało miejsca na dysku: potrzeba ok. {gb(potrzeba)}, a wolne jest {gb(wolne)}.")
    out = folder / f"{secrets.token_hex(8)}{KONCOWKA}"
    try:
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            if sub and sub["ok"]:
                linie, ile = linie_napisow(z["path"], ktore)
                if wtopic:
                    (tmp / "napisy.ass").write_text(przesun_ass(linie, ile), "utf-8")
                    czcionki(ff, o, z["path"], tmp / "czcionki")
                else:
                    (tmp / "napisy.srt").write_text(na_srt(linie, ile, z["path"]), "utf-8")
            sprawdz_stop()
            koduj(polecenie(ff, o, x, z, cel, wtopic, sub, out), tmp, odtwarzacz.dlugosc(o))
        gotowy = odtwarzacz.sonda(str(out))
        if odtwarzacz.dlugosc(gotowy) < odtwarzacz.dlugosc(o) * .97 - 2:
            raise BladOffline("Plik wyszedł krótszy niż film. Oryginał może być uszkodzony.")
        return out
    except BaseException:
        usun_plik(out)
        raise


# ---------- oryginał dla Maca ----------
def slad(sciezka):
    s = os.stat(sciezka)
    return s.st_size, s.st_mtime_ns


def oryginal(z):
    """Wybiera ścieżki i podaje plik z biblioteki takim, jaki jest. -> False, gdy najpierw trzeba do niego włożyć napisy."""
    if not os.path.isfile(z["path"]):
        raise BladOffline("Nie widzę już tego filmu. Mógł zostać usunięty albo przeniesiony, albo dysk jest odłączony.")
    if not odtwarzacz.programy():
        STAN["zainstaluj"]()
    rozmiar_, czas = slad(z["path"])
    o = odtwarzacz.sonda(z["path"])
    x = odtwarzacz.opis(o, z["path"])
    ktore = wybierz_napisy(x["subs"], z["lang"])
    nr = lambda typ, i: next((n for n, s in enumerate(s for s in o["streams"] if s.get("codec_type") == typ) if str(s["index"]) == str(i)), -1)
    sub = next((s for s in x["subs"] if s["i"] == ktore), None)
    opis = f"oryginał {x['height']}p, " + (("napisy" + (f" ({sub['name']})" if sub["name"] else "")) if sub else "bez napisów")
    dane = {"a": nr("audio", x["pref"]), "s": nr("subtitle", ktore) if sub else -1, "note": opis,
            "gpu": x["height"] > 1080 or odtwarzacz.obraz(o).get("color_transfer") in odtwarzacz.HDR}
    if sub and sub["ok"] and (dane["s"] < 0 or odtwarzacz.przesuniecia(z["path"]).get(ktore)):
        z.update(dane, kopia=ktore)
        return False
    z.update(dane, kopia="", file=z["path"], size=rozmiar_, tag=f"{z['id']}-{czas}", at=time.time(), state="gotowe")
    return True


def kopia_z_napisami(z):
    folder = Path(STAN["folder"]())
    folder.mkdir(parents=True, exist_ok=True)
    potrzeba, wolne = os.path.getsize(z["path"]) * 1.03, shutil.disk_usage(folder).free
    if potrzeba > wolne:
        raise BladOffline(f"Za mało miejsca na dysku: potrzeba ok. {gb(potrzeba)}, a wolne jest {gb(wolne)}.")
    o, out = odtwarzacz.sonda(z["path"]), folder / f"{secrets.token_hex(8)}{KONCOWKA}"
    try:
        with tempfile.TemporaryDirectory() as t:
            linie, ile = linie_napisow(z["path"], z["kopia"])
            (Path(t) / "napisy.ass").write_text(przesun_ass(linie, ile), "utf-8")
            sprawdz_stop()
            koduj([odtwarzacz.programy()[0], "-v", "error", "-nostdin", "-y", "-progress", "pipe:1", "-i", z["path"], "-i", "napisy.ass",
                   "-map", f"0:{odtwarzacz.obraz(o)['index']}", "-map", "0:a?", "-map", "1:0", "-map", "0:t?", "-c", "copy",
                   "-metadata:s:s:0", f"language={napisy.KODY.get(z['lang'], 'und')}", "-disposition:s:0", "default", "-f", "matroska", out], t, odtwarzacz.dlugosc(o))
        z["s"] = 0
        return out
    except BaseException:
        usun_plik(out)
        raise


def praca_oryginalow():
    """Osobno, żeby Mac nie czekał, aż skończy się przeliczanie filmu na iPada."""
    while True:
        with LOCK:
            z = next((x for x in LISTA if x["state"] == "czeka" and x.get("orig") and not x.get("kopia")), None)
        if not z:
            BUDZIK_ORYGINALOW.wait()
            BUDZIK_ORYGINALOW.clear()
            continue
        try:
            od_razu = oryginal(z)
        except Exception as e:
            od_razu = True
            print("Offline:", type(e).__name__, e)
            z.update(state="blad", error=str(e) if isinstance(e, (BladOffline, odtwarzacz.BladOdtwarzacza)) else f"Nie udało się przygotować pliku: {e}", at=time.time())
        zapisz()
        if not od_razu:
            BUDZIK.set()


def odswiez_oryginaly():
    """Plik w bibliotece mógł się zmienić po dodaniu, np. dostał napisy. Wtedy wybieramy ścieżki od nowa."""
    zmiana = False
    with LOCK:
        for x in LISTA:
            if x["state"] == "gotowe" and x["file"] == x["path"]:
                try:
                    rozmiar_, czas = slad(x["path"])
                except OSError:
                    continue
                if (rozmiar_, f"{x['id']}-{czas}") != (x["size"], x["tag"]):
                    x["state"], zmiana = "czeka", True
    if zmiana:
        uruchom()


def gb(n):
    return f"{n / 2 ** 30:.1f} GB".replace(".", ",")


def koduj(cmd, folder, dlugosc):
    nizej = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)     # nie zabieramy mocy odtwarzaczowi
    with tempfile.TemporaryFile() as bledy:
        p = subprocess.Popen([str(c) for c in cmd], cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=bledy, creationflags=nizej)
        TERAZ["proces"], poczatek = p, time.monotonic()
        if TERAZ["stop"]:
            p.kill()
        for linia in p.stdout:
            m = re.match(rb"out_time_us=(\d+)", linia)
            if m and dlugosc:
                u = min(1, int(m[1]) / 1e6 / dlugosc)
                TERAZ.update(pct=round(u * 100, 1), eta=round((time.monotonic() - poczatek) * (1 - u) / u) if u > .01 else 0)
        p.wait()
        p.stdout.close()
        sprawdz_stop()
        if p.returncode:
            bledy.seek(0)
            tekst = bledy.read()[-600:].decode("utf-8", "replace").strip()
            print("Offline:", tekst)
            if "No space left" in tekst or "ENOSPC" in tekst:
                raise BladOffline("Zabrakło miejsca na dysku.")
            raise BladOffline("Nie udało się przygotować pliku. Spróbuj innej jakości albo innych napisów.")


def nie_usypiaj(tak):
    """Windows: komputer nie zasypia, dopóki trwa ta praca. Dotyczy wątku, który to wywołał."""
    if os.name == "nt":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001 if tak else 0x80000000)


def praca():
    while True:
        with LOCK:
            z = next((x for x in sorted(LISTA, key=lambda x: not x.get("kopia")) if x["state"] == "czeka" and (x.get("kopia") or not x.get("orig"))), None)
            if z:
                z["state"] = "robi"
                TERAZ.update(id=z["id"], proces=None, pct=0.0, eta=0, stop=False)
        if not z:
            sprzataj()
            BUDZIK.wait(3600)
            BUDZIK.clear()
            continue
        nie_usypiaj(True)
        out, blad = None, ""
        try:
            out = kopia_z_napisami(z) if z.get("orig") else przygotuj(z)
        except Przerwane:
            pass
        except (BladOffline, odtwarzacz.BladOdtwarzacza) as e:
            blad = str(e)
        except Exception as e:
            print("Offline:", type(e).__name__, e)
            blad = f"Nie udało się przygotować pliku: {e}"
        nie_usypiaj(False)
        with LOCK:
            TERAZ.update(id="", proces=None)
            if not any(x is z for x in LISTA):      # usunięto w trakcie albo Mac chce oryginał
                if out:
                    usun_plik(out)
            elif out:
                z.update(state="gotowe", file=str(out), size=out.stat().st_size, tag=z["id"], at=time.time())
            elif blad:
                z.update(state="blad", error=blad, at=time.time())
            else:
                z["state"] = "czeka"        # aplikacja się wyłącza
            zapisz()
        if TERAZ["stop"] and any(x is z for x in LISTA):
            return


def uruchom():
    with LOCK:
        if STAN["watek"] is None:
            STAN["watek"] = threading.Thread(target=praca, daemon=True)
            STAN["watek"].start()
            threading.Thread(target=praca_oryginalow, daemon=True).start()
    BUDZIK.set()
    BUDZIK_ORYGINALOW.set()


def zatrzymaj():
    """Przy wyłączaniu aplikacji, żeby ffmpeg nie został sam."""
    przerwij()
    w = STAN["watek"]
    if w and TERAZ["id"]:
        w.join(5)


def przerwij():
    with LOCK:
        TERAZ["stop"] = True
        p = TERAZ["proces"]
    if p and p.poll() is None:
        p.kill()


def usun_plik(p):
    """Tylko pliki, które sami zrobiliśmy. Wpis dla Maca wskazuje na oryginał z biblioteki."""
    if Path(p).suffix != KONCOWKA:
        return
    try:
        Path(p).unlink(missing_ok=True)
        Path(p).parent.rmdir()      # tylko gdy pusty
    except OSError:
        pass


def sprzataj():
    """Usuwa stare gotowe pliki, wpisy bez pliku i to, co zostało po przerwanej pracy."""
    teraz = time.time()
    with LOCK:
        for x in [x for x in LISTA if x["state"] == "gotowe"]:
            stary = teraz - x["got"] > PO_POBRANIU if x["got"] else teraz - x["at"] > BEZ_POBRANIA
            if not STAN["wysylane"] and stary:
                usun_plik(x["file"])
                LISTA.remove(x)
        znane = {os.path.normcase(x["file"]) for x in LISTA if x["file"]}
        zapisz()
    try:
        for p in Path(STAN["folder"]()).glob("*" + KONCOWKA):
            if os.path.normcase(str(p)) not in znane:
                usun_plik(p)
    except OSError:     # dysk odłączony
        pass


# ---------- lista ----------
def tytul(sciezka):
    n = odtwarzacz.nazwa(sciezka)
    if not n:
        return Path(sciezka).stem
    if n["kind"] == "series" and n["season"] is not None and n["episode"] is not None:
        return f"{n['name']} S{n['season']:02d}E{n['episode']:02d}" + (f" {n['title']}" if n["title"] else "")
    return n["name"] + (f" ({n['year']})" if n["year"] else "")


def sezon(sciezka):
    """Podpis, pod którym odcinki jednego sezonu są na liście razem. Pusty dla filmu."""
    n = odtwarzacz.nazwa(sciezka)
    if not n or n["kind"] != "series" or n["season"] is None:
        return ""
    return f"{n['name']}, " + (f"sezon {n['season']}" if n["season"] else "odcinki specjalne")


def dodaj(sciezki, jezyk, sub="auto", audio=-1, burn=True, q=1080, orig=False):
    """orig: plik bez zmian dla programu na Maca. -> (ile plików doszło do kolejki, id wszystkich o które proszono); tych samych nie robimy drugi raz"""
    ile, idy = 0, []
    with LOCK:
        for s in sciezki:
            chce = {"path": s, "lang": jezyk, "sub": sub, "audio": audio, "burn": burn, "q": q, **({"orig": True} if orig else {})}
            stary = next((x for x in LISTA if {k: x.get(k) for k in chce} == chce and bool(x.get("orig")) == orig), None)
            czeka = next((x for x in LISTA if x["path"] == s and x["state"] in W_TOKU and not x.get("orig")), None) if orig and not stary else None
            if czeka:       # ten sam film czeka na przeliczenie, a Mac już go nie potrzebuje
                if TERAZ["id"] == czeka["id"]:
                    przerwij()
                LISTA[LISTA.index(czeka)] = {**czeka, **chce, "state": "czeka", "note": ""}
                idy.append(czeka["id"])
                ile += 1
                continue
            if stary and stary["state"] != "blad":
                idy.append(stary["id"])
                continue
            if stary:
                LISTA.remove(stary)
            LISTA.append({"id": secrets.token_urlsafe(18), **chce, "name": tytul(s), "group": sezon(s), "state": "czeka", "size": 0, "file": "", "note": "", "error": "", "at": time.time(), "got": 0})
            idy.append(LISTA[-1]["id"])
            ile += 1
        zapisz()
    uruchom()
    return ile, idy


def usun(id_):
    with LOCK:
        x = next((x for x in LISTA if x["id"] == id_), None)
        if not x:
            return
        LISTA.remove(x)
        if TERAZ["id"] == id_:
            przerwij()
        zapisz()
    if x["file"]:
        usun_plik(x["file"])


def przenies(stara, nowa):
    with LOCK:
        moje = [x for x in LISTA if x["path"] == stara]
        for x in moje:
            if x["file"] == stara:
                x["file"] = nowa
            x["path"] = nowa
        if moje:
            zapisz()


def miejsce(sciezka):
    """Gdzie skończyło się oglądanie. „ago” zamiast godziny, bo zegary dwóch komputerów mogą się różnić."""
    p = odtwarzacz.DANE["pozycje"].get(sciezka) or {}
    return {"pos": p.get("pos", 0), "dur": p.get("dur", 0), "done": p.get("done", False), "ago": max(0, round(time.time() - p["at"]))} if p.get("at") else None


def koncowka(x):
    return ".mp4" if not x.get("orig") else ".mkv" if x.get("kopia") else Path(x["path"]).suffix.lower()


def segmenty(sciezka):
    w = odtwarzacz.gotowe(sciezka)
    return {"seg": {"busy": False, "op": w.get("op"), "ed": w.get("ed")}} if w else {}


def lista(miejsca=False):
    """miejsca: dla aplikacji na Maca i iPada, które same odtwarzają pobrane pliki"""
    odswiez_oryginaly()
    with LOCK:
        for x in LISTA:
            if "group" not in x:        # wpis sprzed podziału na sezony
                x["group"] = sezon(x["path"])
        return [{**{k: x[k] for k in ("id", "path", "name", "group", "state", "size", "note", "error")}, "got": x["got"], "sending": bool(WYSYLKI.get(x["id"])), "ext": koncowka(x),
                 **({"orig": True, "tag": x.get("tag", ""), "a": x.get("a", -1), "s": x.get("s", -1), "gpu": x.get("gpu", False)} if x.get("orig") else {}),
                 **({"watch": miejsce(x["path"]), **segmenty(x["path"])} if miejsca else {}),
                 **({"pct": TERAZ["pct"], "eta": TERAZ["eta"]} if TERAZ["id"] == x["id"] else {})} for x in LISTA]


def trwa():
    return STAN["wysylane"] > 0 or any(x["state"] in W_TOKU for x in list(LISTA))


# ---------- pobieranie ----------
def plik(id_):
    odswiez_oryginaly()
    with LOCK:
        x = next((x for x in LISTA if x["state"] == "gotowe" and secrets.compare_digest(x["id"].encode(), str(id_).encode())), None)
    return x if x and os.path.isfile(x["file"]) else None


def zmienia_sie(id_):
    """Plik istnieje, ale trzeba go jeszcze przygotować. Pobieranie ma wtedy spróbować za chwilę."""
    with LOCK:
        return any(x["id"] == str(id_) and x["state"] in W_TOKU for x in LISTA)


def zakres(naglowek, rozmiar_):
    """Nagłówek Range -> (od, do włącznie), None = cały plik, False = zakres poza plikiem"""
    m = re.fullmatch(r"bytes=(\d*)-(\d*)", str(naglowek or "").strip())
    if not m or not (m[1] or m[2]):
        return None
    if not m[1]:
        return (max(0, rozmiar_ - int(m[2])), rozmiar_ - 1) if int(m[2]) else False
    a, b = int(m[1]), min(int(m[2] or rozmiar_ - 1), rozmiar_ - 1)
    return (a, b) if a <= b else False


def wyslij(x, od, do, pisz):
    """Wysyła część pliku. Doszło do ostatniego bajtu = uznajemy za pobrany."""
    with LOCK:
        STAN["wysylane"] += 1
        WYSYLKI[x["id"]] = WYSYLKI.get(x["id"], 0) + 1
    nie_usypiaj(True)
    try:
        with open(x["file"], "rb") as f:
            f.seek(od)
            zostalo = do - od + 1
            while zostalo > 0:
                b = f.read(min(1 << 18, zostalo))
                if not b:
                    return
                pisz(b)
                zostalo -= len(b)
        if do == x["size"] - 1 and do - od > 1:     # przeglądarka potrafi najpierw zapytać o dwa bajty
            with LOCK:
                x["got"] = time.time()
                zapisz()
    finally:
        nie_usypiaj(False)
        with LOCK:
            STAN["wysylane"] -= 1
            WYSYLKI[x["id"]] -= 1
