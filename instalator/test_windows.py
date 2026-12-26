"""Sprawdza instalator „Komado” na czystym Windowsie: obok działającego, zwykłego Kinomatu.

python test_windows.py instalator.exe folder_na_zrzuty      (GitHub Actions; na zwykłym komputerze nie uruchamiać,
bo podstawia własne ustawienia w %LOCALAPPDATA%\\stremiopobieracz)"""
import base64
import contextlib
import ctypes
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
import winreg
import zipfile
from ctypes import wintypes
from pathlib import Path

INSTALATOR, ZRZUTY = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
REPO = Path(__file__).resolve().parent.parent
LOKALNE = Path(os.environ["LOCALAPPDATA"])
STARE, NOWE = LOKALNE / "stremiopobieracz", LOKALNE / "Komado Test"
APKA = LOKALNE / "Programs" / "Komado Test"
STARY, NOWY = "http://127.0.0.1:8765/", "http://127.0.0.1:8775/"
KONTO = {"host": "dom.tail1234.ts.net", "login": "ktos@example.com"}
FILMY = Path("C:/filmy test")
STARA = "fce9d797ae19b95282c8ccabd5560b157a36ef03"       # ostatni Kinomat z ZIP-a, bez okna
u32 = ctypes.windll.user32


def ok(co, warunek, *szczegoly):
    print("OK  " if warunek else "ZLE ", co, *szczegoly, flush=True)
    if not warunek:
        zrzut("blad")
        for d in (STARE, NOWE):
            if (d / "dziennik.txt").exists():
                print("---", d, (d / "dziennik.txt").read_text("utf-8", "replace")[-3000:])
        sys.exit(1)


def pytaj(url, dane=None, naglowki=()):
    r = urllib.request.Request(url, None if dane is None else json.dumps(dane).encode(), {"X-Picker": "1", **dict(naglowki)})
    try:
        with urllib.request.urlopen(r, timeout=60) as o:
            t = o.read()
            return o.status, json.loads(t) if o.headers["Content-Type"].startswith("application/json") else t
    except urllib.error.HTTPError as e:
        return e.code, {}
    except OSError:
        return 0, {}


def czekaj(co, f, s=60):
    k = time.time() + s
    while time.time() < k:
        w = f()
        if w:
            return w
        time.sleep(0.5)
    ok(co, False, "za długo")


def zrzut(nazwa):
    """Zmniejszony obraz ekranu, także w dzienniku (base64), bo stamtąd najłatwiej go odczytać."""
    ZRZUTY.mkdir(parents=True, exist_ok=True)
    plik = ZRZUTY / (nazwa + ".jpg")
    subprocess.run(["powershell", "-NoProfile", "-Command", "Add-Type -A System.Windows.Forms,System.Drawing;$s=[Windows.Forms.Screen]::PrimaryScreen.Bounds;"
                    "$b=New-Object Drawing.Bitmap $s.Width,$s.Height;[Drawing.Graphics]::FromImage($b).CopyFromScreen(0,0,0,0,$b.Size);$b.Save($env:PLIK,[Drawing.Imaging.ImageFormat]::Jpeg)"],
                   env=dict(os.environ, PLIK=str(plik)))
    if plik.exists():
        print(f"ZRZUT {nazwa} {base64.b64encode(plik.read_bytes()).decode()}", flush=True)


def okna():
    """Widoczne okna procesu Komado.exe -> [(uchwyt, tytuł)]"""
    wynik, pidy = [], set(procesy("Komado.exe"))

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def kazde(h, _):
        pid, t = wintypes.DWORD(), ctypes.create_unicode_buffer(300)
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value in pidy and u32.IsWindowVisible(h) and u32.GetWindowTextW(h, t, 300):
            wynik.append((h, t.value))
        return True
    u32.EnumWindows(kazde, 0)
    return wynik


def kliknij(nazwa, prawy=False):
    """Klika element paska zadań o tej nazwie, tak jak myszą. -> czy go znalazł"""
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Add-Type -A UIAutomationClient,UIAutomationTypes;$A=[Windows.Automation.AutomationElement];"
                        "foreach($e in $A::RootElement.FindAll('Descendants',(New-Object Windows.Automation.PropertyCondition $A::NameProperty,$env:NAZWA))){"
                        "if($e.Current.ClassName -like 'SystemTray*'){$b=$e.Current.BoundingRectangle;\"$([int]($b.X+$b.Width/2)) $([int]($b.Y+$b.Height/2))\";break}}"],
                       env=dict(os.environ, NAZWA=nazwa), capture_output=True, text=True)
    xy = r.stdout.split()
    if len(xy) != 2:
        return False
    u32.SetCursorPos(int(xy[0]), int(xy[1]))
    for f in (8, 16) if prawy else (2, 4):
        u32.mouse_event(f, 0, 0, 0, 0)
    time.sleep(1.5)
    return True


def procesy(nazwa):
    t = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {nazwa}", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace").stdout
    return [int(l.split('","')[1]) for l in t.splitlines() if l.startswith('"')]


def rejestr(klucz, nazwa):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, klucz) as k:
            return winreg.QueryValueEx(k, nazwa)[0]
    except OSError:
        return None


RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
pulpit = lambda: Path(subprocess.run(["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"], capture_output=True, text=True).stdout.strip())
zdalnie = {"X-Forwarded-Host": KONTO["host"], "Tailscale-User-Login": KONTO["login"], "Host": KONTO["host"]}


# ---------- zwykły Kinomat, taki jak dziś u użytkownika ----------
def zwykly():
    subprocess.run(["git", "-C", str(REPO), "archive", "--format=zip", "-o", "C:\\stary.zip", STARA], check=True)
    shutil.unpack_archive("C:\\stary.zip", "C:\\stary")
    for d in ("Filmy", "Seriale", "Anime"):
        (FILMY / d).mkdir(parents=True)
    kod = ("import stremio_picker as s,json,sys;c=s.load_config();c.update(json.loads(sys.argv[1]));s.save_config(c);"
           "s.JOBS['x']={'id':'x','status':'błąd','error':'e','cancel':False,'path':'','part':'C:/nic.part','url':'','name':'n','info':{}};s.QUEUE_READ.append(1);s.save_queue()")
    cfg = {"movie_dir": str(FILMY / "Filmy"), "series_dir": str(FILMY / "Seriale"), "anime_dir": str(FILMY / "Anime"), "zdalny": KONTO,
           "addons": [{"url": "https://przyklad.test/tajny-klucz/manifest.json", "name": "Przykład"}], "autostart": True, "notify": False}
    subprocess.run([sys.executable, "-c", kod, json.dumps(cfg)], cwd="C:\\stary", check=True)
    (STARE / "kolejka.json").unlink(missing_ok=True)        # wpis służył tylko do sprawdzenia, że zapis działa
    subprocess.Popen(["cmd", "/c", "start.bat"], cwd="C:\\stary", env=dict(os.environ, PICKER_NO_BROWSER="1"), stdin=subprocess.DEVNULL)
    czekaj("zwykły Kinomat startuje", lambda: pytaj(STARY + "api/state")[0] == 200)
    czekaj("zwykły ma ikonę i autostart", lambda: rejestr(RUN, "StremioPicker") and (pulpit() / "Kinomat.lnk").exists())


def slad():
    """Wszystko, czego wersja testowa nie może ruszyć."""
    return {"config": hashlib.sha256((STARE / "config.json").read_bytes()).hexdigest(), "autostart": rejestr(RUN, "StremioPicker"),
            "ikona": hashlib.sha256((pulpit() / "Kinomat.lnk").read_bytes()).hexdigest(), "nazwa": rejestr(r"Software\Classes\AppUserModelId\StremioPicker", "DisplayName"),
            "zdalny": pytaj(STARY + "api/state", naglowki=zdalnie)[0], "dziala": pytaj(STARY + "api/state")[0]}


def zainstaluj():
    p = subprocess.run([str(INSTALATOR), "/VERYSILENT", "/SUPPRESSMSGBOXES", f"/LOG={ZRZUTY / 'instalacja.log'}"], timeout=600)
    ok("instalator kończy się dobrze", p.returncode == 0, p.returncode)


def filmy():
    """Prawdziwa instalacja silnika napisów Pythonem z paczki, a potem dwa krótkie filmy."""
    py = APKA / "python" / "python.exe"
    r = subprocess.run([str(py), "-c", "import napisy;napisy.przygotuj_silnik();print(napisy.ffmpeg()[0])"], cwd=APKA, capture_output=True, text=True, errors="replace")
    ok("silnik napisów instaluje się Pythonem z paczki", r.returncode == 0, r.stderr[-800:])
    ff = r.stdout.strip().splitlines()[-1]
    (FILMY / "a.srt").write_text("1\n00:00:01,000 --> 00:00:20,000\nZażółć gęślą jaźń\n", "utf-8")
    for nazwa, k in (("Nosferatu (1922)", ["libx264", "-pix_fmt", "yuv420p"]), ("Metropolis (1927)", ["libx265", "-pix_fmt", "yuv420p10le"])):
        d = FILMY / "Filmy" / nazwa
        d.mkdir()
        subprocess.run([ff, "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=24:d=60", "-f", "lavfi", "-i", "sine=d=60", "-i", str(FILMY / "a.srt"), "-c:v", k[0],
                        "-preset", "ultrafast", *k[1:], "-c:a", "aac", "-c:s", "srt", "-metadata:s:s:0", "language=pol", str(d / (nazwa + ".mkv"))], check=True)


def mangi(p):
    """Czytnik na pliku CBZ, dział „Mangi” w Rekomendacjach i dodatek do PDF-ów."""
    folder = FILMY / "Mangi" / "Próba"
    folder.mkdir(parents=True, exist_ok=True)
    obrazek = p.screenshot(type="png")
    with zipfile.ZipFile(folder / "Próba 01.cbz", "w") as z:
        for n in range(1, 4):
            z.writestr(f"{n:03}.png", obrazek)
    p.evaluate("location.hash='#mangi'")
    time.sleep(3)
    ok("Mangi: seria z dysku jest na półce", "Próba" in p.inner_text("body"))
    zrzut("mangi")
    p.evaluate("location.hash='#mangi/'+encodeURIComponent('Próba')")
    plik = czekaj("Mangi: plik w serii", lambda: (pytaj(NOWY + "api/manga/seria?" + urllib.parse.urlencode({"name": "Próba"}))[1].get("items") or [{}])[0].get("file"), 20)
    p.evaluate("f=>location.hash='#czytaj/'+encodeURIComponent(f)", plik)
    czekaj("Mangi: czytnik pokazuje stronę", lambda: p.evaluate("[...document.images].some(i=>i.complete&&i.naturalWidth>300&&i.getBoundingClientRect().height>200)"), 20)
    ok("Mangi: czytnik działa", True)
    zrzut("czytnik")
    monitor = (0, 0, u32.GetSystemMetrics(0), u32.GetSystemMetrics(1))
    h = okna()[0][0]
    p.bring_to_front()
    p.keyboard.press("f")
    czekaj("Mangi: F daje pełny ekran", lambda: prostokat(h) == monitor, 10)
    p.keyboard.press("f")
    czekaj("Mangi: F zamyka pełny ekran", lambda: prostokat(h) != monitor, 10)
    p.evaluate("location.hash='#mangi'")
    time.sleep(1)
    with p.expect_file_chooser(timeout=10000) as okno_plikow:
        p.click("#mgadd")
    kopia = Path("C:/Druga 01.cbz")
    shutil.copy(folder / "Próba 01.cbz", kopia)
    okno_plikow.value.set_files(str(kopia))
    p.locator("#mgd button.main").click(timeout=10000)      # okienko pyta jeszcze o nazwę serii
    czekaj("Mangi: „Dodaj plik” dodaje plik", lambda: any("Druga" in str(x) for x in pytaj(NOWY + "api/manga")[1]["items"]), 20)
    upusc = p.evaluate_handle("""async()=>{const d=new DataTransfer(),b=await (await fetch('/api/manga/strona?'+new URLSearchParams({file:'%s',n:0}),{headers:{'X-Picker':'1'}})).blob();
        d.items.add(new File([b],'Trzecia 01.png',{type:'image/png'}));return d}""" % plik.replace("\\", "\\\\"))
    p.keyboard.press("Escape")
    ok("Mangi: strona przyjmuje upuszczany plik", p.evaluate("d=>{const e=new DragEvent('dragover',{bubbles:true,cancelable:true,dataTransfer:d});document.getElementById('mg').dispatchEvent(e);return e.defaultPrevented}", upusc))
    p.evaluate("location.hash='#rekomendacje'")
    p.locator("#rek").get_by_text("Mangi", exact=True).first.click(timeout=15000)
    time.sleep(6)
    ok("Rekomendacje: dział Mangi coś proponuje", len(p.inner_text("#rk")) > 80, p.inner_text("#rk")[:200].replace("\n", " "))
    zrzut("rekomendacje-mangi")
    kod = "import pathlib,manga;manga.STAN['plik']=pathlib.Path(r'%s');print(manga.pdfium().__name__)" % (NOWE / "manga.json")
    w = subprocess.run([str(APKA / "python" / "python.exe"), "-c", kod], cwd=APKA, capture_output=True, text=True, errors="replace")
    ok("Mangi: dodatek do PDF-ów działa", "pypdfium2" in w.stdout, w.stderr[-600:])


def port_podgladu():
    with contextlib.suppress(OSError), urllib.request.urlopen("http://127.0.0.1:9333/json/version", timeout=3):
        return True


def strona(pw):
    czekaj("podgląd okna odpowiada", port_podgladu, 30)       # ramka okna pokazuje się, zanim wystartuje silnik strony
    b = pw.chromium.connect_over_cdp("http://127.0.0.1:9333")
    return b, czekaj("strona w oknie", lambda: next((p for c in b.contexts for p in c.pages if p.url.startswith(NOWY)), None))


def odtwarzacz(p):
    for tytul in ("Nosferatu", "Metropolis"):
        plik = str(next((FILMY / "Filmy").rglob(tytul + "*.mkv")))
        p.evaluate("p=>location.hash='#ogladaj/'+encodeURIComponent(p)", plik)
        gra = "[...document.querySelectorAll('video')].some(v=>v.currentTime>2&&!v.paused&&v.videoWidth>0)"
        czekaj(f"film gra sam, bez kliknięcia: {tytul}", lambda: p.evaluate(gra), 90)
        ok(f"film gra: {tytul}", True)
        zrzut("film-" + tytul)
        p.evaluate("location.hash='#biblioteka'")
        time.sleep(2)
    print("kodeki:", p.evaluate("""()=>Object.fromEntries(['avc1.640028','hvc1.1.6.L120.B0','hvc1.2.4.L120.B0','av01.0.08M.08','vp09.00.40.08']
        .map(k=>[k,MediaSource.isTypeSupported('video/mp4; codecs="'+k+'"')]))"""), "pad:", p.evaluate("typeof navigator.getGamepads"))


def prostokat(h):
    r = wintypes.RECT()
    u32.GetWindowRect(h, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def main():
    from playwright.sync_api import sync_playwright
    u32.SetProcessDPIAware()
    ZRZUTY.mkdir(parents=True, exist_ok=True)
    zwykly()
    przed = slad()
    ok("zwykły działa, także przez nagłówki Tailscale", przed["dziala"] == przed["zdalny"] == 200, przed)
    os.environ["KOMADO_WEBVIEW"] = "--remote-debugging-port=9333"

    zainstaluj()
    czekaj("wersja testowa startuje", lambda: pytaj(NOWY + "api/state")[0] == 200)
    stan = pytaj(NOWY + "api/state")[1]
    ok("ustawienia skopiowane i odszyfrowane", stan["addons"] and "warn" in stan and not stan["warn"], stan["addons"], stan["warn"])
    ok("strona w wersji testowej nazywa się Komado", b"<title>Komado</title>" in pytaj(NOWY)[1] and b"Kinomat" not in pytaj(NOWY)[1])
    akt = pytaj(NOWY + "api/update")[1]
    ok("bez aktualizacji z main i bez autostartu", not akt["available"] and not akt["autostart"] and not rejestr(RUN, "KomadoTest"), akt)
    ok("nie przejmuje dostępu zdalnego", pytaj(NOWY + "api/state", naglowki=zdalnie)[0] == 403)
    ok("kolejka nie jest kopiowana", not (NOWE / "kolejka.json").exists())
    ok("ikony na pulpicie i w menu Start", (pulpit() / "Komado.lnk").exists() and (Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Komado.lnk").exists())
    ok("bez przeglądarki", not procesy("msedge.exe"), procesy("msedge.exe"))
    h, tytul = czekaj("okno się pokazuje", okna)[0]
    ok("tytuł okna", tytul == "Komado", tytul)

    filmy()
    pytaj(NOWY + "api/biblioteka")
    with sync_playwright() as pw:
        b, p = strona(pw)
        p.evaluate("location.hash='#biblioteka'")
        time.sleep(8)
        zrzut("okno")
        odtwarzacz(p)
        mangi(p)
        ekran = (u32.GetSystemMetrics(0), u32.GetSystemMetrics(1))
        zwykle = prostokat(h)
        s = p.context.new_cdp_session(p)
        pelny = lambda x: s.send("Runtime.evaluate", {"expression": x, "userGesture": True})
        pelny("document.documentElement.requestFullscreen()")
        czekaj("pełny ekran zajmuje cały monitor", lambda: prostokat(h) == (0, 0, *ekran), 10)
        zrzut("pelny-ekran")
        pelny("document.exitFullscreen()")
        czekaj("powrót z pełnego ekranu", lambda: prostokat(h) == zwykle, 10)
        ok("pełny ekran i powrót", True)
        p.evaluate("localStorage.proba='1'")
        film = str(next((FILMY / "Filmy").rglob("Nosferatu*.mkv")))
        p.evaluate("p=>location.hash='#ogladaj/'+encodeURIComponent(p)", film)
        time.sleep(8)
        # zamknięcie krzyżykiem
        u32.PostMessageW(h, 0x10, 0, 0)
        czekaj("okno znika", lambda: not okna(), 15)
    time.sleep(6)
    ok("po zamknięciu okna aplikacja działa w tle", procesy("Komado.exe") and pytaj(NOWY + "api/state")[0] == 200)
    zrzut("po-zamknieciu")
    poz = json.loads((NOWE / "odtwarzacz.json").read_text("utf-8"))["pozycje"]
    ok("zamknięcie okna zapisuje miejsce w filmie", any("Nosferatu" in k and (v.get("pos") or v.get("t") or 0) > 1 for k, v in poz.items()), poz)

    # ikona przy zegarze
    ok("strzałka ukrytych ikon", kliknij("Show Hidden Icons"))
    zrzut("zasobnik")
    ok("ikona w zasobniku", kliknij("Komado", prawy=True))
    zrzut("zasobnik-menu")
    u32.keybd_event(27, 0, 0, 0)
    u32.keybd_event(27, 0, 2, 0)
    time.sleep(1)
    if not kliknij("Komado"):
        kliknij("Show Hidden Icons")
        kliknij("Komado")
    h = czekaj("kliknięcie ikony otwiera okno", okna, 20)[0][0]
    ok("okno z zasobnika jest na wierzchu", u32.GetForegroundWindow() == h)
    time.sleep(5)
    zrzut("z-zasobnika")
    u32.PostMessageW(h, 0x10, 0, 0)
    czekaj("okno znika znowu", lambda: not okna(), 15)

    # powiadomienie, potem drugie kliknięcie ikony
    os.startfile("komado-test:pobieranie")
    czekaj("powiadomienie otwiera okno", okna, 30)
    with sync_playwright() as pw:
        b, p = strona(pw)
        czekaj("na ekranie Pobieranie", lambda: p.evaluate("location.hash") == "#pobieranie", 20)
        ok("okno pamięta ustawienia widoku", p.evaluate("localStorage.proba") == "1")
        os.startfile("komado-test:ustawienia")
        czekaj("drugie powiadomienie przełącza ekran", lambda: p.evaluate("location.hash") == "#ustawienia", 20)
        subprocess.run([str(APKA / "Komado.exe")])
        ok("jedno okno i jeden program", len(okna()) == 1 and len(procesy("Komado.exe")) == 1, okna())

    ok("zwykły Kinomat nietknięty", slad() == przed, slad())
    zainstaluj()        # ponowna instalacja na działającą wersję
    czekaj("po ponownej instalacji działa", lambda: pytaj(NOWY + "api/state")[0] == 200 and okna())
    ok("ustawienia zostały", pytaj(NOWY + "api/state")[1]["addons"])

    # dostęp zdalny w nowej wersji: to samo konto wchodzi, obce nie
    pytaj(NOWY + "api/quit", {})
    czekaj("wyłączenie", lambda: not procesy("Komado.exe") and not pytaj(NOWY)[0], 30)
    subprocess.run([str(APKA / "python" / "python.exe"), "-c", "import json,sys,stremio_picker as s;s.save_remote(json.loads(sys.argv[1]))", json.dumps(KONTO)],
                   cwd=APKA, env=dict(os.environ, PICKER_DANE=str(NOWE)), check=True)
    subprocess.run(["cmd", "/c", "start", "", str(APKA / "Komado.exe")])
    czekaj("dostęp zdalny działa w przeglądarce", lambda: pytaj(NOWY + "api/state", naglowki=zdalnie)[0] == 200)
    k, strona_ = pytaj(NOWY, naglowki=zdalnie)
    ok("dostęp zdalny: strona dla mojego konta, odmowa dla obcego", k == 200 and b"<title>Komado" in strona_
       and pytaj(NOWY + "api/state", naglowki={**zdalnie, "Tailscale-User-Login": "obcy@example.com"})[0] == 403)

    # „Wyłącz aplikację” na stronie
    pytaj(NOWY + "api/quit", {})
    czekaj("wyłączenie na stronie zamyka też ikonę", lambda: not procesy("Komado.exe") and not pytaj(NOWY)[0], 30)
    subprocess.run(["cmd", "/c", "start", "", str(APKA / "Komado.exe"), "--start"])
    czekaj("start z Windowsem", lambda: pytaj(NOWY + "api/state")[0] == 200)
    time.sleep(3)
    ok("start z Windowsem nie otwiera okna", not okna())

    subprocess.run([str(APKA / "unins000.exe"), "/VERYSILENT", "/SUPPRESSMSGBOXES"])
    czekaj("odinstalowanie sprząta", lambda: not APKA.exists() and not NOWE.exists() and not (pulpit() / "Komado.lnk").exists() and not procesy("Komado.exe"), 60)
    ok("wpisy w rejestrze znikają", rejestr(r"Software\Classes\komado-test", "URL Protocol") is None)
    ok("filmy zostają", len(list((FILMY / "Filmy").rglob("*.mkv"))) == 2)
    ok("zwykły Kinomat nietknięty do końca", slad() == przed, slad())
    print("WSZYSTKO DZIAŁA")


def uruchom(f):
    try:
        f()
    except Exception:
        traceback.print_exc()
        print(subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process|?{$_.Name -match 'webview|Komado'}|%{$_.CommandLine}"], capture_output=True, text=True).stdout[:3000])
        print("okna:", okna())
        ok("bez wyjątków", False)


if __name__ == "__main__":
    uruchom(main)
