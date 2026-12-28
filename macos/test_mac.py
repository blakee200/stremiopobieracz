"""Sprawdza Komado na Maca razem z prawdziwym stremio_picker.py: test_mac.py Komado.app(TESTY) nowsza.app(TESTY)
Pośrednik udaje Tailscale: dopisuje jego nagłówki, zwalnia i zrywa połączenia. Uruchamiać na macOS."""
import base64
import hashlib
import http.client
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import quote

REPO = Path(__file__).resolve().parent.parent
T = Path("/tmp/komado-test")
PORT, PROXY = 8799, 8800
ADRES = f"http://127.0.0.1:{PROXY}/"
SIEC = {"zyje": True, "tnij": 0, "wolno": 0, "zakresy": [], "konto": "ja@example.com"}
zle = []


def ok(nazwa, warunek, *info):
    print("ok " if warunek else "ZLE", nazwa, *(info if not warunek else ()), flush=True)
    if not warunek:
        zle.append(nazwa)


# ---------- udawany Tailscale ----------
class Posrednik(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def przekaz(self):
        self.close_connection = True
        if not SIEC["zyje"]:
            return
        cialo = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        h = {k: v for k, v in self.headers.items() if k.lower() not in ("connection",)}
        h |= {"X-Forwarded-Host": self.headers["Host"], "X-Forwarded-For": "100.64.0.2", "Tailscale-User-Login": SIEC["konto"]}
        c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=300)
        film = self.path.startswith("/offline/")
        try:
            c.request(self.command, self.path, cialo or None, h)
            r = c.getresponse()
            self.send_response(r.status)
            for k, v in r.getheaders():
                if k.lower() not in ("connection", "transfer-encoding", "date", "server"):
                    self.send_header(k, v)
            self.send_header("Connection", "close")
            self.end_headers()
            if film:
                SIEC["zakresy"].append(self.headers.get("Range"))
            ile = 0
            while SIEC["zyje"]:
                b = r.read1(65536)
                if not b:
                    return
                self.wfile.write(b)
                ile += len(b)
                if film and SIEC["wolno"]:
                    time.sleep(len(b) / SIEC["wolno"])
                if film and SIEC["tnij"] and ile > 700_000:
                    SIEC["tnij"] -= 1
                    return
        except OSError:
            pass
        finally:
            c.close()

    do_GET = do_POST = przekaz


class Wydania(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a):
        super().__init__(*a, directory=str(T / "wydania"))

    def log_message(self, *a):
        pass


# ---------- aplikacja ----------
NR = [int(time.time())]


def mac(co, limit=30, **k):
    NR[0] += 1
    f = T / "polecenia"
    (f / "tmp").write_text(json.dumps({"nr": NR[0], "co": co, **k}))
    os.replace(f / "tmp", f / "pytanie.json")
    koniec = time.time() + limit
    while time.time() < koniec:
        try:
            o = json.loads((f / "odpowiedz.json").read_text())
            if o["nr"] == NR[0]:
                if "blad" in o:
                    raise RuntimeError(o["blad"])
                return o["w"]
        except (OSError, ValueError):
            pass
        time.sleep(.05)
    raise TimeoutError(f"{co}: Komado nie odpowiada")


def czekaj(f, limit=60, co=.3):
    koniec = time.time() + limit
    w = None
    while time.time() < koniec:
        try:
            w = f()
            if w:
                return w
        except (RuntimeError, IndexError, KeyError):
            pass
        time.sleep(co)
    return w


def js(kod, **k):
    return mac("js", js=kod, **k)


def zrzut(nazwa):
    time.sleep(.8)
    p, j = T / f"{nazwa}.png", T / f"{nazwa}.jpg"
    subprocess.run(["screencapture", "-x", "-o", "-l", str(mac("stan")["okno"]), str(p)])
    if p.exists():
        subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "70", str(p), "--out", str(j)], capture_output=True)
        print("ZRZUT", nazwa, base64.b64encode(j.read_bytes()).decode(), flush=True)


def otworz(app):
    env = dict(os.environ, KOMADO_TEST=str(T / "polecenia"), KOMADO_DANE=str(T / "dane"), KOMADO_FILMY=str(T / "filmy"), KOMADO_ADRES=ADRES,
               KOMADO_WYDANIA="http://127.0.0.1:8801/", KOMADO_TAILSCALE=str(T / "tailscale"))
    return subprocess.Popen([str(app / "Contents/MacOS/Komado")], env=env, stdout=open(T / "mac.log", "a"), stderr=subprocess.STDOUT)


def komputer():
    env = dict(os.environ, PICKER_CONFIG=str(T / "pc/config.json"), PICKER_PORT=str(PORT), PICKER_NO_BROWSER="1", PYTHONDONTWRITEBYTECODE="1")
    return subprocess.Popen([sys.executable, "stremio_picker.py"], cwd=REPO, env=env, stdout=open(T / "pc.log", "a"), stderr=subprocess.STDOUT)


def pc(sciezka, dane=None):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=60)
    c.request("POST" if dane is not None else "GET", "/api/" + sciezka, json.dumps(dane) if dane is not None else None, {"X-Picker": "1"})
    return json.loads(c.getresponse().read())


def ffmpeg(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)


def media():
    s = T / "pc/m/Seriale/Test Show/Season 1"
    s.mkdir(parents=True)
    (T / "pc/m/Filmy").mkdir()
    (T / "pl.srt").write_text("".join(f"{i + 1}\n00:00:{3 * i + 1:02d},000 --> 00:00:{3 * i + 3:02d},000\nZażółć gęślą jaźń {i}\n\n" for i in range(19)))
    for n in (1, 2):
        ffmpeg("-f", "lavfi", "-i", f"testsrc2=s=1280x720:r=24:d=60,noise=alls={20 * n}:allf=t", "-f", "lavfi", "-i", f"sine=f={440 * n}:d=60", "-i", T / "pl.srt", "-map", 0, "-map", 1, "-map", 2,
               # pierwszy odcinek jest w AV1, którego procesory przed M3 nie odtwarzają sprzętowo
               *(["-c:v", "libsvtav1", "-preset", "11", "-pix_fmt", "yuv420p10le", "-b:v", "3M", "-c:a", "libopus"] if n == 1 else ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast", "-b:v", "3M", "-c:a", "aac"]), "-c:s", "copy", "-metadata:s:a:0", "language=eng", "-metadata:s:s:0", "language=pol", s / f"Test Show S01E0{n}.mkv")
    (T / "pc/config.json").write_text(json.dumps({"addons": [{"name": "T", "url": "http://127.0.0.1:9/manifest.json"}], "movie_dir": str(T / "pc/m/Filmy"), "series_dir": str(T / "pc/m/Seriale"),
                                                  "zdalny": {"host": f"127.0.0.1:{PROXY}", "login": SIEC["konto"]}}))


def main():
    app, nowsza = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    shutil.rmtree(T, ignore_errors=True)
    (T / "polecenia").mkdir(parents=True)
    (T / "wydania").mkdir()
    (T / "tailscale").write_text('#!/bin/sh\necho "Warning: test"\necho \'{"BackendState":"Running","Peer":{"a":{"DNSName":"dom.x.ts.net.","Online":true},"b":{"DNSName":"tel.x.ts.net.","Online":false}}}\'\n')
    (T / "tailscale").chmod(0o755)
    media()
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    for port, klasa in ((PROXY, Posrednik), (8801, Wydania)):
        threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", port), klasa).serve_forever, daemon=True).start()
    dom = komputer()
    procesy = [dom]
    try:
        testy(app, nowsza, procesy)
    finally:
        for p in procesy:
            p.kill()
        subprocess.run(["pkill", "-x", "Komado"])
        for l in ("mac.log", "pc.log"):
            print(f"--- {l}\n" + (T / l).read_text(errors="replace")[-3000:])
    print("bledow:", len(zle), zle)
    sys.exit(bool(zle))


def testy(app, nowsza, procesy):
    for _ in range(60):
        try:
            pc("state")
            break
        except OSError:
            time.sleep(1)
    m = otworz(app)
    procesy.append(m)
    ok("strona się wczytała", czekaj(lambda: mac("stan")["gotowa"], 90), mac("stan"))
    ok("strona wie, że jest na Macu i z daleka", czekaj(lambda: js("return !!MAC&&DALEKO")))
    ok("bezpieczny adres", [mac("adres", t=x) for x in ("dom.x.ts.net", " https://Dom.x.ts.net:443/#a", "https://dom.x.ts.net:8443", "http://dom.x.ts.net", "file:///etc", "dom")] ==
       ["https://dom.x.ts.net/", "https://dom.x.ts.net/", "https://dom.x.ts.net:8443/", "", "", ""])
    ok("urządzenia z Tailscale", mac("znajdz") == {"nazwy": ["dom.x.ts.net"]}, mac("znajdz"))
    czekaj(lambda: js("return (await api('biblioteka')).items.length") == 1, 60)
    klucz = js("return (await api('biblioteka')).items[0].key")
    js("location.hash='#biblioteka/'+encodeURIComponent(k)".replace("k)", json.dumps(klucz) + ")"))
    ok("przyciski mówią o tym Macu", czekaj(lambda: js("return !!document.querySelector('#li [aria-label*=\"na tego Maca\"]')&&!document.querySelector('#li [aria-label*=iPad]')")))
    zrzut("serial")

    # oglądanie z komputera w samym oknie
    e1 = str(T / "pc/m/Seriale/Test Show/Season 1/Test Show S01E01.mkv")
    czekaj(lambda: "sizes" in pc("offline/opcje?path=" + quote(e1)), 300, 2)       # za pierwszym razem komputer instaluje ffmpeg
    js(f"location.hash='#ogladaj/'+encodeURIComponent({json.dumps(e1)})")
    gra = czekaj(lambda: js("const v=document.querySelector('#od video');return v&&v.currentTime>2&&!v.paused"), 90)
    ok("film z komputera gra w oknie", gra, js("const v=document.querySelector('#od video'),b=v&&v.buffered,t=c=>window.MediaSource&&MediaSource.isTypeSupported('video/mp4; codecs=\"'+c+'\"');return v?[v.currentTime,v.paused,v.readyState,v.error&&v.error.message,b.length&&[b.start(0),b.end(0)],t('av01.0.05M.10'),t('avc1.64001f'),t('opus'),t('av01.0.05M.10, opus'),performance.getEntriesByType('resource').slice(-6).map(x=>x.name.slice(-140))]:0"))
    zrzut("odtwarzacz")
    js("location.hash='#pobieranie'")

    # cały sezon: przygotowanie na komputerze, pobieranie z zerwaniami
    SIEC.update(tnij=2, wolno=6_000_000)
    czekaj(lambda: js("OFL.open([1,2].map(n=>({path:p.replace('E01','E0'+n)})));return true".replace("p.replace", json.dumps(e1) + ".replace")))
    czekaj(lambda: js("return !!document.querySelector('.ofd .main')"))
    ok("w oknie jest tylko jakość", js("return document.querySelectorAll('.ofd select').length===1&&!document.querySelector('.ofd input')&&document.querySelector('.ofd select').value==='0'"))
    zrzut("okno-jakosc")
    teraz = time.time()
    js("document.querySelector('.ofd .main').click()")
    ok("oba odcinki na liście", czekaj(lambda: len(mac("stan")["lista"]) == 2), mac("stan")["lista"])
    czekaj(lambda: any(x["stan"] == "pobiera" and x["bajty"] for x in mac("stan")["lista"]), 120, .1)
    ok("oryginał rusza od razu", time.time() - teraz < 15, time.time() - teraz)
    mac("pobrane")
    zrzut("pobieranie")
    mac("komado")
    ok("strona pokazuje postęp", czekaj(lambda: "tego Maca" in js("return document.querySelector('#ofl').innerText"), 10), js("return document.querySelector('#ofl').innerText"))
    zrzut("strona-pobieranie")
    gotowe = lambda: all(x["stan"] == "gotowe" for x in mac("stan")["lista"])
    ok("sezon pobrany mimo zerwań", czekaj(gotowe, 180), mac("stan")["lista"])
    ok("wznawiał od miejsca zerwania", len([z for z in SIEC["zakresy"] if z]) >= 2 and SIEC["tnij"] == 0, SIEC["zakresy"])
    l = mac("stan")["lista"]
    na_pc = {x["id"]: x["file"] for x in json.loads((T / "pc/offline.json").read_text())}
    suma = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    ok("pliki takie same jak na komputerze", all(suma(T / "filmy" / x["plik"]) == suma(na_pc[x["id"]]) for x in l))
    ok("nazwy i folder sezonu", sorted(x["plik"] for x in l) == [f"Test Show, sezon 1/Test Show S01E0{n}.mkv" for n in (1, 2)], [x["plik"] for x in l])
    ok("nic nie zostało po pobieraniu", not os.listdir(T / "filmy/.pobieranie"))

    # ponowne uruchomienie w połowie pobierania
    SIEC["wolno"] = 1_500_000
    js("await api('offline',{paths:[p],q:720,burn:false}).then(x=>MAC.postMessage({co:'pobierz',ids:x.ids}))".replace("[p]", f"[{json.dumps(e1)}]"))
    czekaj(lambda: any(x["stan"] == "pobiera" and x["bajty"] > 1_000_000 for x in mac("stan")["lista"]), 120, .1)
    trzeci = mac("stan")["lista"][-1]["id"]
    m.kill()
    m.wait()
    SIEC.update(zakresy=[], wolno=0)
    m = otworz(app)
    procesy.append(m)
    ok("po zabiciu programu dokańcza od przerwanego miejsca", czekaj(gotowe, 60) and SIEC["zakresy"] and SIEC["zakresy"][0], SIEC["zakresy"])
    ok("wznowiony plik jest cały", suma(T / "filmy" / mac("stan")["lista"][-1]["plik"]) == suma({x["id"]: x["file"] for x in json.loads((T / "pc/offline.json").read_text())}[trzeci]))
    mac("graj", id=trzeci)
    ok("przeliczony MP4 też gra, z napisami", czekaj(lambda: 1 < mac("stan")["czas"] < 5 and mac("stan")["napisy"], 20, .1), mac("stan"))
    mac("stopfilm")
    mac("usun", id=trzeci)
    ok("usunięty z Maca, oryginał zostaje", len([p for p in (T / "filmy").rglob("*.mkv")]) == 2 and not list((T / "filmy").rglob("*.mp4")) and os.path.exists(e1))
    ok("odtwarzacz pobrał się sam", czekaj(lambda: mac("stan")["silnik"], 120), mac("stan")["silnik"])

    # bez internetu
    SIEC["zyje"] = False
    m.terminate()
    m.wait(20)
    m = otworz(app)
    procesy.append(m)
    ok("bez połączenia jest ekran z wyjaśnieniem", czekaj(lambda: "WidokBraku" in mac("stan")["ekran"], 40), mac("stan"))
    zrzut("brak")
    mac("pobrane")
    zrzut("na-tym-macu")
    l = sorted(mac("stan")["lista"], key=lambda x: x["nazwa"])
    mac("graj", id=l[0]["id"])
    ok("pobrany odcinek gra bez internetu", czekaj(lambda: mac("stan")["czas"] > 3, 30), mac("stan"))
    ok("polskie napisy same się włączyły", mac("stan")["napisy"] != "", mac("stan")["napisy"])
    zrzut("offline-film")
    p = T / "offline-film.png"
    jasnosc = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", "scale=64:36,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    ok("widać obraz, a nie czarne okno", jasnosc and sum(jasnosc) / len(jasnosc) > 30, sum(jasnosc) / max(1, len(jasnosc)))
    mac("przewin", t=30)
    czekaj(lambda: mac("stan")["czas"] > 32, 20)
    mac("stopfilm")
    p = next(x for x in mac("stan")["lista"] if x["id"] == l[0]["id"])
    ok("miejsce zapisane na Macu", 30 < p["pos"] < 45 and not p["wyslane"], p)
    mac("graj", id=l[0]["id"])
    ok("wznawia od tego miejsca", czekaj(lambda: mac("stan")["czas"] > 30, 20), mac("stan")["czas"])
    mac("przewin", t=58)
    ok("po odcinku włącza się następny", czekaj(lambda: mac("stan")["gra"] == l[1]["id"], 20), mac("stan"))
    czekaj(lambda: mac("stan")["czas"] > 12, 30)
    mac("stopfilm")

    # połączenie wraca
    mac("komado")
    SIEC["zyje"] = True
    ok("łączy się sam, gdy komputer wróci", czekaj(lambda: mac("stan")["gotowa"], 40), mac("stan"))
    ok("miejsca trafiły na komputer", czekaj(lambda: all(x["wyslane"] for x in mac("stan")["lista"]), 70), mac("stan")["lista"])
    o = {x["episode"]: x for x in pc("odtwarzacz/odcinki?path=" + quote(e1))}
    ok("na komputerze: pierwszy obejrzany, drugi zaczęty", o[1]["done"] and o[2]["pos"] > 10 and not o[2]["done"], o)
    pc("odtwarzacz/pozycja", {"path": e1.replace("E01", "E02"), "pos": 40, "dur": 60})
    time.sleep(1)
    mac("teraz")
    ok("nowsze miejsce z komputera wraca na Maca", czekaj(lambda: any(x["pos"] == 40 for x in mac("stan")["lista"]), 20), mac("stan")["lista"])
    pc("odtwarzacz/pozycja", {"path": e1.replace("E01", "E02"), "pos": 5, "dur": 60, "ago": 500})
    ok("starsze miejsce nie nadpisuje nowszego", {x["episode"]: x for x in pc("odtwarzacz/odcinki?path=" + quote(e1))}[2]["pos"] == 40)

    # okno
    mac("zamknij")
    s = mac("stan")
    ok("zamknięte okno nie wyłącza programu", not s["widoczne"] and not s["gotowa"], s)
    mac("otworz")
    ok("otwiera się znowu", czekaj(lambda: mac("stan")["gotowa"] and mac("stan")["widoczne"], 30))
    SIEC["konto"] = "obcy@example.com"
    js("location.reload()")
    ok("odmowa komputera jest opisana", czekaj(lambda: "WidokBraku" in mac("stan")["ekran"], 20), mac("stan"))
    SIEC["konto"] = "ja@example.com"
    czekaj(lambda: mac("stan")["gotowa"], 30)

    # aktualizacja
    zainst = T / "Komado.app"
    js(f"location.hash='#ogladaj/'+encodeURIComponent({json.dumps(e1)})")
    czekaj(lambda: js("const v=document.querySelector('#od video');return v&&v.currentTime>7"), 60)
    mac("wyjdz")
    ok("⌘Q zamyka program", czekaj(lambda: m.poll() is not None, 10))
    ok("miejsce z okna zapisane przy zamykaniu", {x["episode"]: x for x in pc("odtwarzacz/odcinki?path=" + quote(e1))}[1]["pos"] > 6)
    subprocess.run(["ditto", str(app), str(zainst)], check=True)
    zip_ = T / "wydania/Komado.zip"
    subprocess.run(["ditto", "-c", "-k", "--keepParent", str(nowsza), str(zip_)], check=True)
    wersja = {"code": 1000, "name": "10.0", "sha256": "0" * 64}
    (T / "wydania/wersja.json").write_text(json.dumps(wersja))
    m = otworz(zainst)
    procesy.append(m)
    czekaj(lambda: mac("stan")["gotowa"], 40)
    try:
        mac("aktualizuj")
        ok("odrzuca zły plik", False)
    except RuntimeError as e:
        ok("odrzuca zły plik", "niepoprawnie" in str(e), e)
    (T / "wydania/wersja.json").write_text(json.dumps(wersja | {"sha256": hashlib.sha256(zip_.read_bytes()).hexdigest()}))
    try:
        mac("aktualizuj", limit=8)
    except (TimeoutError, RuntimeError) as e:
        print("po poleceniu:", e)
    ok("stary proces się zakończył", czekaj(lambda: m.poll() is not None, 20))
    numer = subprocess.run(["plutil", "-extract", "CFBundleVersion", "raw", str(zainst / "Contents/Info.plist")], capture_output=True, text=True).stdout.strip()
    ok("program podmieniony", numer == "1000", numer)
    ok("nowa wersja się uruchomiła", czekaj(lambda: set(subprocess.run(["pgrep", "-f", str(zainst)], capture_output=True, text=True).stdout.split()) - {str(m.pid)}, 20))


if __name__ == "__main__":
    main()
