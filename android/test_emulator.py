"""Aplikacja na dekoder na emulatorze Android TV, połączona z prawdziwym Komado na tym komputerze.

Użycie: python3 android/test_emulator.py app-release.apk 999.apk 1000.apk [folder na zrzuty]
Bez folderu zrzuty idą do logu jako base64, bo artefaktów przebiegu nie da się stąd pobrać."""
import base64
import hashlib
import http.server
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
APK, NOWSZE, FOLDER = sys.argv[1], sys.argv[2:4], Path(sys.argv[4]) if len(sys.argv) > 4 else None
T = Path(tempfile.mkdtemp())
G = "http://127.0.0.1:8765/api/"
wyniki = []


def ok(co, warunek, szczegoly=""):
    wyniki.append(bool(warunek))
    print("OK " if warunek else "ŹLE", co, "" if warunek else szczegoly, flush=True)
    if not warunek:
        zrzut("blad-" + re.sub(r"\W+", "-", co))


def adb(*a, limit=60):
    return subprocess.run(["adb", *a], capture_output=True, timeout=limit).stdout


def sh(*a):
    return adb("shell", *a).decode("utf-8", "replace")


def klawisz(*k, przerwa=.5, dlugo=False):
    for x in k:
        sh("input", "keyevent", *(["--longpress"] if dlugo else []), "KEYCODE_" + x)
        time.sleep(przerwa)


def przytrzymaj():
    """Przytrzymany OK. Na Androidzie 9 „input” puszcza klawisz od razu, więc tam to samo robi przycisk menu."""
    if int(sh("getprop", "ro.build.version.sdk")) < 30:
        klawisz("MENU", przerwa=4)
    else:
        klawisz("DPAD_CENTER", dlugo=True, przerwa=4)


def zrzut(nazwa):
    from PIL import Image
    b = adb("exec-out", "screencap", "-p")
    try:
        i = Image.open(io.BytesIO(b)).convert("RGB")
    except OSError:
        return print("Brak zrzutu", nazwa)
    if FOLDER:
        FOLDER.mkdir(exist_ok=True)
        return i.save(FOLDER / f"{nazwa}.png")
    w = io.BytesIO()
    i.resize((1280, 720)).save(w, "WEBP", quality=80)
    t = base64.b64encode(w.getvalue()).decode()
    print(f"ZRZUT {nazwa}")
    for n in range(0, len(t), 20000):
        print(t[n:n + 20000])
    print("ZRZUT_KONIEC", flush=True)


def ekran():
    """-> (teksty na ekranie, tekst albo opis podświetlonego elementu)"""
    for _ in range(4):
        sh("rm", "-f", "/sdcard/u.xml")
        sh("uiautomator", "dump", "/sdcard/u.xml")
        b = adb("exec-out", "cat", "/sdcard/u.xml")
        try:
            w = list(ET.fromstring(b).iter("node"))
            break
        except ET.ParseError:
            time.sleep(1)
    else:
        return [], ""
    f = next((n for n in w if n.get("focused") == "true"), None)
    return [n.get("text") for n in w if n.get("text")], (f.get("text") or f.get("content-desc") or f.get("class")) if f is not None else ""


def czekaj(tekst, sekundy=30):
    koniec = time.time() + sekundy
    while True:
        t, f = ekran()
        if any(tekst in x for x in t) or tekst in f:
            return True
        if time.time() > koniec:
            print("  na ekranie:", t, "| wybrane:", f)
            return False
        time.sleep(1)


def idz(tekst, klawisz_, ile=12):
    """Naciska strzałkę, aż podświetlony będzie element z tym tekstem."""
    for _ in range(ile):
        f = ekran()[1]
        if tekst in f:
            return True
        klawisz(klawisz_, przerwa=.4)
    f = ekran()[1]
    if tekst not in f:
        print("  wybrane:", f)
    return tekst in f


def api(p, b=None):
    r = urllib.request.Request(G + p, json.dumps(b).encode() if b is not None else None, {"X-Picker": "1", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=60))


def pozycja(plik):
    try:
        return json.loads((T / "odtwarzacz.json").read_text("utf-8"))["pozycje"].get(str(plik)) or {}
    except (OSError, ValueError):
        return {}


def gra_od(plik, sekunda, limit=60):
    """Czeka, aż dekoder zgłosi komputerowi, że film doszedł dalej niż podana sekunda."""
    koniec = time.time() + limit
    while time.time() < koniec:
        p = pozycja(plik)
        if p.get("pos", 0) > sekunda or p.get("end"):
            return p
        time.sleep(1)
    print("  miejsce:", pozycja(plik), sh("logcat", "-d", "-t", "60", "ExoPlayerImplInternal:*", "ExoPlayerImpl:*", "AndroidRuntime:*", "*:S")[-3000:])
    return {}


def film(cel, *a):
    cel.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a), str(cel)], check=True)
    return cel


def srt(nazwa, tekst, ile=30):
    z = lambda t: f"00:{t // 60:02d}:{t % 60:02d},000"
    p = T / nazwa
    p.write_text("".join(f"{i + 1}\n{z(4 * i + 1)} --> {z(4 * i + 4)}\n{tekst} {4 * i + 1}\n\n" for i in range(ile)), "utf-8")
    return p


def biblioteka():
    pl, en = srt("pl.srt", "Zażółć gęślą jaźń, sekunda"), srt("en.srt", "English line, second")
    (T / "rozdzialy.txt").write_text(";FFMETADATA1\n[CHAPTER]\nTIMEBASE=1/1\nSTART=0\nEND=20\ntitle=Start\n[CHAPTER]\nTIMEBASE=1/1\nSTART=20\nEND=60\ntitle=Opening\n[CHAPTER]\nTIMEBASE=1/1\nSTART=60\nEND=120\ntitle=Odcinek\n")
    obraz = lambda r="1280x720", s=120: ["-f", "lavfi", "-i", f"testsrc2=s={r}:r=24:d={s}", "-f", "lavfi", "-i", f"sine=f=300:d={s}"]
    h264 = ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-g", "48"]
    napisy_ = ["-i", pl, "-i", en, "-map", "0", "-map", "1", "-map", "2", "-map", "3", "-metadata:s:s:0", "language=pol", "-metadata:s:s:1", "language=eng", "-metadata:s:a:0", "language=eng"]
    s = T / "Seriale" / "The Beverly Hillbillies (1962)" / "Season 1"
    f = T / "Filmy"
    d = {"e1": film(s / "The Beverly Hillbillies S01E01.mkv", *obraz(), *napisy_, *h264, "-c:a", "ac3", "-ac", "6", "-c:s", "srt"),
         "e2": film(s / "The Beverly Hillbillies S01E02.mkv", *obraz(), "-i", T / "rozdzialy.txt", "-map", "0", "-map", "1", "-map_chapters", "2", *h264, "-c:a", "aac", "-metadata:s:a:0", "language=eng"),
         "e3": film(s / "The Beverly Hillbillies S01E03.mkv", *obraz(), "-map", "0", "-map", "1", *h264, "-c:a", "aac"),
         "nos": film(f / "Nosferatu (1922).mkv", *obraz(), *napisy_, *h264, "-c:a", "aac", "-c:s", "ass"),
         "met": film(f / "Metropolis (1927).mkv", *obraz("320x240", 60), "-map", "0", "-map", "1", "-c:v", "ffv1", "-c:a", "aac")}
    (s / "The Beverly Hillbillies S01E02.pl.srt").write_bytes(pl.read_bytes())
    for n in ("The General (1926)", "Charade (1963)", "Night of the Living Dead (1968)", "His Girl Friday (1940)", "Safety Last! (1923)", "The Kid (1921)"):
        film(f / f"{n}.mkv", *obraz("640x360", 20), "-map", "0", "-map", "1", *h264, "-c:a", "aac")
    return d


class GitHub(http.server.BaseHTTPRequestHandler):
    """Udaje GitHuba z wydaną aplikacją na dekoder."""
    pliki = {}

    def log_message(self, *a):
        pass

    def do_GET(self):
        b = self.pliki.get(self.path.rsplit("/", 1)[-1])
        self.send_response(200 if b else 404)
        self.send_header("Content-Length", str(len(b or b"")))
        self.end_headers()
        self.wfile.write(b or b"")


def wersja():
    return int((re.search(r"versionCode=(\d+)", sh("dumpsys", "package", "pl.komado.tv")) or [0, 0])[1])


def wydaj(kod, plik):
    b = Path(plik).read_bytes()
    GitHub.pliki = {"Komado.apk": b, "wersja.json": json.dumps({"code": kod, "name": "9.9", "sha256": hashlib.sha256(b).hexdigest()}).encode()}


def potwierdz(nazwa):
    """Okno instalatora Androida: wybiera „Install” albo „Update”."""
    zrzut(nazwa)
    print("  ", ekran())
    for k in ("DPAD_DOWN", "DPAD_RIGHT", "DPAD_RIGHT", "DPAD_LEFT", "DPAD_LEFT"):
        if re.search("install|update", ekran()[1], re.I):
            break
        klawisz(k)
    klawisz("DPAD_CENTER", przerwa=12)
    zrzut(nazwa + "-po")
    print("  ", ekran())


def komado():
    return subprocess.Popen([sys.executable, str(REPO / "stremio_picker.py")], stdout=open(T / "log", "a"), stderr=subprocess.STDOUT,
                            env={**os.environ, "PICKER_CONFIG": str(T / "config.json"), "PICKER_NO_BROWSER": "1", "PICKER_GITHUB": "http://127.0.0.1:9400"})


def od_nowa():
    """Aplikacja od ekranu głównego, z tym samym połączeniem i pobranymi plikami."""
    sh("am", "force-stop", "pl.komado.tv")
    sh("am", "start", "-W", "-n", "pl.komado.tv/.MainActivity")


def main():
    d = biblioteka()
    (T / "config.json").write_text(json.dumps({"addons": [{"name": "T", "url": "http://127.0.0.1:9/manifest.json"}], "movie_dir": str(T / "Filmy"), "series_dir": str(T / "Seriale"), "anime_dir": str(T / "Anime")}))
    threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 9400), GitHub).serve_forever, daemon=True).start()
    p = komado()
    for _ in range(60):
        try:
            if len(api("biblioteka")["items"]) == 9 and not api("biblioteka")["busy"]:
                break
        except OSError:
            pass
        time.sleep(1)
    sh("settings", "put", "global", "window_animation_scale", "0")
    print(adb("install", "-r", APK, limit=180).decode())
    adb("logcat", "-c")
    ok("ikona na ekranie telewizora", "pl.komado.tv" in sh("cmd", "package", "query-activities", "--brief", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.LEANBACK_LAUNCHER"))

    # ---------- łączenie ----------
    od_nowa()
    ok("bez komputera czeka", czekaj("Szukam komputera", 20))
    api("dekoder", {"do": "on"})
    ta_sama_siec = "10.0.2." in sh("ip", "-4", "addr")
    if ta_sama_siec:
        ok("znajduje komputer i pokazuje kod", czekaj("Zezwól na połączenie", 40))
    else:       # emulator z Androidem 9 ma osobną sieć Wi-Fi, więc komputer nie jest w tej samej podsieci
        print("  ", sh("ip", "-4", "addr"))
        klawisz("DPAD_CENTER", przerwa=2)
        sh("input", "text", "10.0.2.2")
        klawisz("ENTER", przerwa=1)
        ok("łączy się po wpisaniu adresu i pokazuje kod", czekaj("Zezwól na połączenie", 40))
    prosba = api("dekoder")["asks"][0]
    ok("ten sam kod", prosba["code"] in ekran()[0], prosba)
    zrzut("laczenie")
    api("dekoder", {"do": "tak", "id": prosba["id"]})
    ok("biblioteka", czekaj("Filmy", 40))
    time.sleep(6)
    zrzut("biblioteka")
    print("  ", ekran())

    # ---------- film: oryginał z napisami ----------
    ok("wybór filmu pilotem", idz("Nosferatu", "DPAD_RIGHT"))
    klawisz("DPAD_CENTER", przerwa=2)
    ok("strona filmu", czekaj("Oglądaj") and czekaj("Pobierz na dekoder"))
    zrzut("film")
    klawisz("DPAD_CENTER", przerwa=9)
    zrzut("odtwarzacz-oryginal")
    ok("oryginał gra", gra_od(d["nos"], 9))
    klawisz("DPAD_RIGHT", "DPAD_RIGHT", "DPAD_RIGHT", przerwa=.1)
    ok("przewijanie", gra_od(d["nos"], 40, 25))
    time.sleep(1)
    klawisz("DPAD_CENTER", przerwa=1)
    zrzut("odtwarzacz-pasek")
    ok("pauza", czekaj("Odtwarzaj", 10))
    ok("przyciski na dole", idz("Napisy", "DPAD_DOWN", 1) or idz("Napisy", "DPAD_RIGHT", 6))
    klawisz("DPAD_CENTER", przerwa=1)
    ok("lista napisów", czekaj("Angielski", 10) and czekaj("Przesuń napisy", 5))
    zrzut("napisy")
    ok("angielskie napisy na życzenie", idz("Angielski", "DPAD_DOWN", 3))
    klawisz("DPAD_CENTER", "BACK", przerwa=1.5)
    ok("wznawianie", czekaj("Wznów od 0:4", 15) or czekaj("Wznów od 0:5", 5))

    # ---------- formaty, których dekoder nie zna ----------
    od_nowa()
    ok("jest „Oglądaj dalej”", czekaj("Oglądaj dalej", 40))
    klawisz("DPAD_DOWN", przerwa=1)
    ok("drugi film", idz("Metropolis", "DPAD_RIGHT"))
    klawisz("DPAD_CENTER", przerwa=2)
    klawisz("DPAD_CENTER", przerwa=12)
    zrzut("odtwarzacz-przeliczony")
    ok("obraz przeliczany przez komputer", gra_od(d["met"], 9))
    klawisz("DPAD_RIGHT", "DPAD_RIGHT", przerwa=.1)
    ok("przewijanie strumienia", gra_od(d["met"], 32, 30))
    klawisz("BACK", przerwa=2)
    klawisz("BACK", przerwa=2)

    # ---------- serial ----------
    od_nowa()
    czekaj("Seriale", 40)
    klawisz("DPAD_DOWN", "DPAD_DOWN", przerwa=1.2)
    ok("półka seriali", idz("Beverly", "DPAD_DOWN", 3))
    klawisz("DPAD_CENTER", przerwa=6)
    ok("strona serialu", czekaj("sezon 1, odcinek 1") and czekaj("Pobierz sezon"))
    zrzut("serial")
    klawisz("DPAD_CENTER", przerwa=12)
    zrzut("odtwarzacz-ac3")
    ok("dźwięk przeliczany przez komputer", gra_od(d["e1"], 9))
    klawisz("DPAD_CENTER", przerwa=1)
    idz("Napisy", "DPAD_DOWN", 1) or idz("Napisy", "DPAD_RIGHT", 6)
    klawisz("DPAD_CENTER", przerwa=1)
    ok("w innym tytule napisy znowu polskie", "Polski" in ekran()[1], ekran())
    klawisz("BACK", przerwa=1)
    klawisz("MEDIA_NEXT", przerwa=2)
    ok("następny odcinek", gra_od(d["e2"], 9))
    ok("opening pominięty", gra_od(d["e2"], 60, 25))
    time.sleep(1)
    zrzut("odtwarzacz-po-openingu")
    klawisz("BACK", przerwa=2.5)

    # ---------- pobieranie ----------
    ok("odcinek na stronie serialu", czekaj("Wznów", 20))
    od_nowa()
    czekaj("Oglądaj dalej", 40)
    ok("serial pierwszy w „Oglądaj dalej”", "Beverly" in ekran()[1], ekran())
    klawisz("DPAD_CENTER", przerwa=4)
    ok("„Oglądaj dalej” otwiera stronę serialu", czekaj("Pobierz sezon", 15) and czekaj("Wznów", 5))
    klawisz("DPAD_DOWN", przerwa=1)
    ok("odcinek drugi", idz("2. ", "DPAD_RIGHT", 3) or idz("2. ", "DPAD_LEFT", 3))
    przytrzymaj()
    ok("wybór jakości", czekaj("Oryginał", 20))
    zrzut("pobieranie-wybor")
    klawisz("DPAD_CENTER", przerwa=3)
    ok("odcinek pobrany", czekaj("na dekoderze", 60))
    zrzut("serial-pobrany")
    klawisz("DPAD_LEFT", przerwa=1)
    ok("odcinek pierwszy", idz("1. ", "DPAD_LEFT", 2))
    przytrzymaj()
    ok("przy AC3 zgodna wersja", czekaj("dźwięk AAC", 20))
    klawisz("DPAD_CENTER", przerwa=3)
    klawisz("BACK", przerwa=2)
    ok("przycisk pobranych", idz("Pobr", "DPAD_UP", 5) or idz("Pobr", "DPAD_LEFT", 3) or idz("Pobr", "DPAD_RIGHT", 3))
    klawisz("DPAD_CENTER", przerwa=2)
    zrzut("pobrane")
    koniec = time.time() + 90
    while time.time() < koniec and sum("MB" in x and "wolne" not in x and "z " not in x for x in ekran()[0]) < 2:
        time.sleep(2)
    print("  ", ekran()[0])
    zrzut("pobrane-gotowe")
    t = " ".join(ekran()[0])
    ok("pamięć urządzenia", re.search(r"Pamięć dekodera: wolne [\d,]+ GB z [\d,]+ GB", t) and re.search(r"Filmy z Komado: 1\d\d MB", t), t)

    # ---------- napisy dodane na komputerze po pobraniu ----------
    Path(str(d["e2"]).replace(".mkv", ".en.srt")).write_bytes((T / "en.srt").read_bytes())
    od_nowa()
    czekaj("Oglądaj dalej", 40)
    time.sleep(12)

    # ---------- bez komputera ----------
    p.terminate()
    p.wait()
    od_nowa()
    czekaj("Komputer jest wyłączony", 60)       # do tego czasu widać bibliotekę z poprzedniego razu
    ok("bez komputera zostają pobrane", czekaj("Pobrane na dekoder", 10) and not any("Nosferatu" in x for x in ekran()[0]))
    zrzut("bez-komputera")
    ok("pobrany serial", idz("Beverly", "DPAD_DOWN", 3))
    klawisz("DPAD_CENTER", przerwa=2)
    ok("dalszy ciąg odcinka", czekaj("odcinek 2", 15))
    zrzut("serial-bez-komputera")
    klawisz("DPAD_CENTER", przerwa=8)
    zrzut("odtwarzacz-bez-komputera")
    klawisz("DPAD_CENTER", przerwa=1)
    idz("Napisy", "DPAD_DOWN", 1) or idz("Napisy", "DPAD_RIGHT", 6)
    klawisz("DPAD_CENTER", przerwa=1)
    ok("pobrany odcinek ma napisy dodane później", czekaj("Angielski", 10))
    zrzut("napisy-dodane")
    klawisz("BACK", przerwa=1)
    klawisz("MEDIA_PLAY", przerwa=7)
    bylo = pozycja(d["e2"]).get("pos", 0)
    klawisz("DPAD_RIGHT", przerwa=7)            # pasek zdąży się schować, więc „Wstecz” od razu kończy film
    klawisz("BACK", przerwa=2)
    ok("po filmie wraca na stronę serialu", czekaj("Wznów", 15) or czekaj("Oglądaj", 5))
    ok("komputer nic jeszcze nie wie", pozycja(d["e2"]).get("pos", 0) == bylo)
    wydaj(999, NOWSZE[0])
    p = komado()
    time.sleep(6)
    od_nowa()
    ok("po włączeniu komputera dostaje miejsce z dekodera", gra_od(d["e2"], bylo + 5, 40), (bylo, pozycja(d["e2"])))

    # ---------- aktualizacja: najpierw z komputera, a potem z internetu przy wyłączonym komputerze ----------
    ok("okienko nowej wersji", czekaj("Nowa wersja Komado", 60))
    zrzut("aktualizacja")
    klawisz("DPAD_CENTER", przerwa=2)
    ok("prosi o zgodę na instalowanie", czekaj("Pozwól Komado", 10))
    zrzut("aktualizacja-zgoda")
    klawisz("DPAD_CENTER", przerwa=4)
    zrzut("aktualizacja-ustawienia")
    print("  ", ekran())
    sh("appops", "set", "pl.komado.tv", "REQUEST_INSTALL_PACKAGES", "allow")
    klawisz("BACK", przerwa=5)
    if not any("Komado" in x for x in ekran()[0]):      # Android 11 zamyka aplikację, której zmienia się tę zgodę
        print("   Android zamknął aplikację, otwieram ją jeszcze raz")
        sh("am", "start", "-W", "-n", "pl.komado.tv/.MainActivity")
        time.sleep(5)
    potwierdz("aktualizacja-instalator")
    ok("nowa wersja zainstalowana", wersja() == 999, wersja())
    od_nowa()
    ok("po aktualizacji połączenie zostaje", czekaj("Oglądaj dalej", 60))
    time.sleep(5)
    ok("nie proponuje tej samej wersji", not any("Nowa wersja" in x for x in ekran()[0]))
    p.terminate()
    p.wait()
    wydaj(1000, NOWSZE[1])
    od_nowa()
    ok("nowa wersja z internetu bez komputera", czekaj("Nowa wersja Komado", 60))
    klawisz("DPAD_CENTER", przerwa=5)
    potwierdz("aktualizacja-z-internetu")
    ok("wersja z internetu zainstalowana", wersja() == 1000, wersja())
    p = komado()
    time.sleep(6)

    # ---------- odłączenie ----------
    for x in api("dekoder")["devices"]:
        api("dekoder", {"do": "usun", "id": x["id"]})
    od_nowa()
    ok("odłączony dekoder prosi o połączenie od nowa", czekaj("Zezwól na połączenie" if ta_sama_siec else "Szukam komputera", 60))
    awarie = sh("logcat", "-d", "-b", "crash")
    ok("bez awarii", "pl.komado.tv" not in awarie, awarie[-4000:])
    p.terminate()
    print((T / "log").read_text("utf-8")[-1500:])
    print(sum(wyniki), "z", len(wyniki))
    return 0 if all(wyniki) else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        zrzut("wyjatek")
        print(sh("logcat", "-d", "-b", "crash")[-4000:])
        raise
