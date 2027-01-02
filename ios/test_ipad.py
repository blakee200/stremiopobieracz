"""Sprawdza Komado na iPada na symulatorze razem z prawdziwym stremio_picker.py: test_ipad.py Komado.app(TESTY)
Pośrednik udający Tailscale i sterowanie przez pliki są wspólne z macos/test_mac.py."""
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "macos"))
import test_mac as tm
from test_mac import SIEC, T, czekaj, ffmpeg, ok, pc

ipad, ID = tm.mac, "pl.komado.ipad"


def sim(*a, **k):
    return subprocess.run(["xcrun", "simctl", *map(str, a)], capture_output=True, text=True, **k)


def zrzut(nazwa):
    time.sleep(1)
    p, j = T / f"{nazwa}.png", T / f"{nazwa}.jpg"
    sim("io", "booted", "screenshot", p)
    subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "70", str(p), "--out", str(j)], capture_output=True)
    print("ZRZUT", nazwa, base64.b64encode(j.read_bytes()).decode(), flush=True)
    return p


def jasnosc(p, kadr):
    """Średnia jasność wycinka zrzutu"""
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", f"{kadr},scale=64:36,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    return sum(b) / max(1, len(b))


def otworz():
    env = dict(os.environ, **{"SIMCTL_CHILD_" + k: v for k, v in {"KOMADO_TEST": str(T / "polecenia"), "KOMADO_ADRES": tm.ADRES, "KOMADO_WYDANIA": "http://127.0.0.1:8801/"}.items()})
    r = subprocess.run(["xcrun", "simctl", "launch", "--terminate-running-process", f"--stdout={T}/ipad.log", f"--stderr={T}/ipad.err", "booted", ID], env=env, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr)


def stan():
    return ipad("stan")


def wpis(nazwa):
    return next(x for x in stan()["lista"] if nazwa in x["nazwa"])


def media():
    s = T / "pc/m/Seriale/Test Show"
    (T / "pc/m/Filmy").mkdir(parents=True)
    (T / "pl.srt").write_text("".join(f"{i + 1}\n00:00:{3 * i + 1:02d},000 --> 00:00:{3 * i + 3:02d},500\nZażółć gęślą jaźń {i}\n\n" for i in range(19)))
    (T / "roz").write_text(";FFMETADATA1\n" + "".join(f"[CHAPTER]\nTIMEBASE=1/1\nSTART={a}\nEND={b}\ntitle={n}\n" for a, b, n in ((0, 10, "Wstęp"), (10, 25, "Opening"), (25, 45, "Część A"), (45, 60, "Ending"))))
    obraz = {1: ["-c:v", "libsvtav1", "-preset", "11", "-pix_fmt", "yuv420p10le", "-b:v", "3M", "-c:a", "libopus"],
             2: ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast", "-b:v", "3M", "-c:a", "ac3"],
             3: ["-c:v", "libx265", "-x265-params", "log-level=error", "-preset", "ultrafast", "-pix_fmt", "yuv420p10le", "-b:v", "3M", "-c:a", "flac"]}
    for n, (sezon, nr) in {1: (1, 1), 2: (1, 2), 3: (2, 1)}.items():
        f = s / f"Season {sezon}"
        f.mkdir(parents=True, exist_ok=True)
        ffmpeg("-f", "lavfi", "-i", f"testsrc2=s=1280x720:r=24:d=60,noise=alls={20 * n}:allf=t", "-f", "lavfi", "-i", f"sine=f={440 * n}:d=60", "-i", T / "pl.srt", "-f", "ffmetadata", "-i", T / "roz",
               "-map", 0, "-map", 1, "-map", 2, "-map_chapters", 3, *obraz[n], "-c:s", "ass" if n == 1 else "copy", "-metadata:s:a:0", "language=jpn", "-metadata:s:s:0", "language=pol", f / f"Test Show S0{sezon}E0{nr}.mkv")
    ffmpeg("-f", "lavfi", "-i", "color=c=white:s=1280x720:r=24:d=40", "-i", T / "pl.srt", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast", "-c:s", "copy", "-metadata:s:s:0", "language=pol", T / "Własny + film.mkv")
    (T / "pc/config.json").write_text(json.dumps({"addons": [{"name": "T", "url": "http://127.0.0.1:9/manifest.json"}], "movie_dir": str(T / "pc/m/Filmy"), "series_dir": str(T / "pc/m/Seriale"),
                                                  "zdalny": {"host": f"127.0.0.1:{tm.PROXY}", "login": SIEC["konto"]}}))


def main():
    shutil.rmtree(T, ignore_errors=True)
    (T / "polecenia").mkdir(parents=True)
    (T / "wydania").mkdir()
    (T / "wydania/wersja.json").write_text('{"code": 1000, "name": "10.0"}')
    media()
    ThreadingHTTPServer.allow_reuse_address = True
    for port, klasa in ((tm.PROXY, tm.Posrednik), (8801, tm.Wydania)):
        threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), klasa).serve_forever, daemon=True).start()
    dom = tm.komputer()
    try:
        r = sim("install", "booted", sys.argv[1])
        ok("instaluje się", r.returncode == 0, r.stderr)
        for _ in range(60):
            try:
                pc("state")
                break
            except OSError:
                time.sleep(1)
        testy()
    finally:
        dom.kill()
        for l in ("ipad.log", "ipad.err", "pc.log"):
            if (T / l).exists():
                print(f"--- {l}\n" + (T / l).read_text(errors="replace")[-4000:])
        print(sim("spawn", "booted", "log", "show", "--last", "10m", "--style", "compact", "--predicate", 'process == "Komado" AND eventMessage CONTAINS "Komado:"').stdout[-3000:])
        for p in Path.home().glob("Library/Logs/DiagnosticReports/Komado*"):
            print(f"--- {p.name}\n" + p.read_text(errors="replace")[:6000])
    print("bledow:", len(tm.zle), tm.zle)
    sys.exit(bool(tm.zle))


def testy():
    otworz()
    ok("aplikacja działa", czekaj(stan, 90))
    ok("bezpieczny adres", [ipad("adres", a=x) for x in ("dom.x.ts.net", " https://Dom.x.ts.net:443/#a", "https://dom.x.ts.net:8443", "http://dom.x.ts.net", "file:///etc", "dom")] ==
       ["https://dom.x.ts.net/", "https://dom.x.ts.net/", "https://dom.x.ts.net:8443/", "", "", ""])
    czekaj(lambda: len(pc("biblioteka")["items"]) == 1, 60)
    klucz = pc("biblioteka")["items"][0]["key"]
    pliki = [x["path"] for x in pc("biblioteka/pozycja?key=" + tm.quote(klucz))["files"]]
    czekaj(lambda: "sizes" in pc("offline/opcje?path=" + tm.quote(pliki[0])), 300, 2)      # za pierwszym razem komputer instaluje ffmpeg
    ipad("karta", k="komputer")
    zrzut("biblioteka")
    l = ipad("tytul", k="series")
    ok("biblioteka z komputera", len(l) == 1 and l[0]["have"] == 3, l)
    ok("ścieżki odcinków", ipad("pozycja", k=klucz) == pliki, pliki)
    zrzut("serial")

    # pobieranie z zerwaniem i zabitą aplikacją
    SIEC.update(tnij=1, wolno=6_000_000)
    ipad("zamow", pliki=pliki)
    ok("trzy odcinki na liście", len(stan()["lista"]) == 3)
    czekaj(lambda: any(x["bajty"] > 1_000_000 for x in stan()["lista"]), 60)
    ipad("karta", k="pobrane")
    zrzut("pobieranie")
    drugi = stan()["lista"][1]["id"]
    ipad("wstrzymaj", id=drugi)
    time.sleep(2)
    ok("wstrzymany czeka", next(x for x in stan()["lista"] if x["id"] == drugi)["stan"] == "pauza")
    ipad("wznow", id=drugi)
    time.sleep(3)
    print([x["opis"] for x in stan()["lista"]])
    print("zakresy przed zamknięciem:", SIEC["zakresy"], [(x["stan"], x["bajty"]) for x in stan()["lista"]])
    sim("terminate", "booted", ID)
    time.sleep(8)
    print("zakresy po zamknięciu:", SIEC["zakresy"])
    otworz()
    gotowe = lambda: len(stan()["lista"]) == 3 and all(x["stan"] == "gotowe" for x in stan()["lista"])
    ok("wszystko pobrane mimo zerwania i zamknięcia", czekaj(gotowe, 150), stan()["lista"])
    print("zakresy:", SIEC["zakresy"])
    filmy = Path(stan()["filmy"])
    suma = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest() if Path(p).is_file() else p
    print("w tle od ostatniego otwarcia:", stan()["wTle"])
    ok("pliki takie same jak na komputerze", all(suma(filmy / x["plik"]) == suma(x["path"]) for x in stan()["lista"]))
    ok("foldery sezonów", sorted(x["plik"] for x in stan()["lista"]) == ["Test Show, sezon 1/Test Show S01E01.mkv", "Test Show, sezon 1/Test Show S01E02.mkv", "Test Show, sezon 2/Test Show S02E01.mkv"])
    ok("czasy openingów zapisane", czekaj(lambda: all(x["segmenty"] and x["opening"] == [10, 25] and x["ending"] == [45, 60] for x in stan()["lista"]), 40), stan()["lista"])
    SIEC["wolno"] = 0

    # bez internetu
    SIEC["zyje"] = False
    otworz()
    czekaj(stan, 60)
    ok("lista zostaje bez połączenia", gotowe())
    zrzut("na-ipadzie")
    ipad("graj", id=wpis("S01E01")["id"])
    ok("AV1 z ASS gra bez internetu", czekaj(lambda: stan()["czas"] > 4, 40), stan())
    ok("polskie napisy same włączone", "ol" in stan()["napisy"], stan())
    ok("opening pominięty", czekaj(lambda: stan()["czas"] > 24 and stan()["karta"] == "pominieto opening", 20, .1), stan())
    zrzut("pominiety-opening")       # karta „Cofnij” jest 7 s, dlatego wcześniej nie ma tu innych zrzutów
    ipad("cofnij")
    ok("cofnij wraca do openingu", czekaj(lambda: 10 <= stan()["czas"] < 20 and stan()["karta"] == "pomin opening", 10, .1), stan())
    ipad("obroc", poziomo=True)
    time.sleep(1)
    ipad("pokaz")
    p = zrzut("odtwarzacz")
    ok("widać obraz", jasnosc(p, "crop=iw/2:ih/4") > 30, jasnosc(p, "crop=iw/2:ih/4"))
    ipad("skocz", t=43)
    ok("odliczanie na endingu", czekaj(lambda: stan()["karta"].startswith("nastepny") and "S01E02" in stan()["karta"] and "-1" not in stan()["karta"], 15, .1), stan())
    zrzut("nastepny")
    ok("włącza się następny", czekaj(lambda: "S01E02" in stan()["nazwa"] and stan()["czas"] > 2, 25, .2), stan())
    x = wpis("S01E01")
    ok("pierwszy obejrzany, do wysłania", x["obejrzane"] and x["pos"] == 0 and not x["wyslane"], x)
    ok("napisy SRT i dźwięk AC3", "ol" in stan()["napisy"] and stan()["odtwarza"], stan())
    ipad("ustaw", k="opening", w=False)
    ipad("skocz", t=12)
    ok("bez samego pomijania jest przycisk", czekaj(lambda: stan()["karta"] == "pomin opening", 10, .1), stan())
    ipad("ustaw", k="opening", w=True)
    ipad("dalej")
    ok("następny z kolejnego sezonu, HEVC", czekaj(lambda: "S02E01" in stan()["nazwa"] and stan()["czas"] > 2, 25, .2), stan())
    ipad("skocz", t=30)
    czekaj(lambda: stan()["czas"] > 32, 15)
    ipad("zamknij")
    ok("miejsce zapisane", 30 < wpis("S02E01")["pos"] < 42, wpis("S02E01"))
    ipad("graj", id=wpis("S02E01")["id"])
    ok("wznawia od tego miejsca", czekaj(lambda: 30 < stan()["czas"] < 45 and stan()["odtwarza"], 20), stan())
    ipad("skocz", t=57)
    ok("po ostatnim odcinku wraca do listy", czekaj(lambda: not stan()["gra"], 20), stan())

    # własny plik
    ipad("otworz", plik=str(T / "Własny + film.mkv"))
    czekaj(lambda: stan()["odtwarza"], 10, .1)
    ok("plik z iPada gra z polskimi napisami", czekaj(lambda: stan()["czas"] > 1 and "ol" in stan()["napisy"], 20), stan())
    ipad("skocz", t=4.5)
    czekaj(lambda: 4.5 < stan()["czas"] < 6, 10, .1)
    ipad("pauza")
    # białe tło: napisy z czarną obwódką poznajemy po ciemnych punktach na dole
    for s in (100, 180):
        ipad("skala", t=s)
        czekaj(lambda: stan()["odtwarza"], 10, .1)
        ipad("skocz", t=7.5)
        time.sleep(2.2)
        zrzut(f"napisy-{s}")
    ok("wielkość SRT do zmiany", not stan()["stalaWielkosc"], stan())
    ipad("graj", id=wpis("S01E01")["id"])        # a tu napisy ASS
    czekaj(lambda: stan()["odtwarza"] and stan()["czas"] > 0.5, 20, .1)
    ok("wielkość ASS ustalona w pliku", czekaj(lambda: stan()["stalaWielkosc"], 10), stan())
    ipad("skocz", t=28.5)        # obejrzany odcinek zaczęty od nowa: na komputerze ma zostać obejrzany
    czekaj(lambda: stan()["czas"] > 30, 10, .1)
    ipad("zamknij")
    wlasny = wpis("Własny")
    ok("własny plik na liście", wlasny["wlasny"] and wlasny["wyslane"], wlasny)
    shutil.copy(T / "Własny + film.mkv", filmy / "Wrzucony.mkv")
    otworz()
    czekaj(stan, 60)
    ok("plik wrzucony do folderu sam się pojawia", any(x["nazwa"] == "Wrzucony" for x in stan()["lista"]))
    ipad("usun", id=wlasny["id"])
    ok("usuwanie kasuje plik", not (filmy / wlasny["plik"]).exists() and (T / "Własny + film.mkv").exists())
    ipad("otworz", plik=str(T / "pl.srt"))
    (T / "zly.txt").write_text("x")
    ipad("otworz", plik=str(T / "zly.txt"))
    ok("zły plik jest opisany", stan()["blad"] == "To nie jest plik wideo.", stan()["blad"])

    # połączenie wraca
    SIEC["zyje"] = True
    otworz()
    ok("miejsca trafiły na komputer", czekaj(lambda: all(x["wyslane"] for x in stan()["lista"]), 60), stan()["lista"])
    o = {(x["season"], x["episode"]): x for x in pc("odtwarzacz/odcinki?path=" + tm.quote(pliki[0]))}
    ok("na komputerze pierwszy jest obejrzany", o[1, 1]["done"], o)
    ok("wie o nowej wersji", czekaj(lambda: stan()["nowa"] == "10.0", 15), stan()["nowa"])
    zrzut("koniec")
    SIEC["konto"] = "obcy@example.com"
    ipad("teraz")
    ok("odmowa komputera jest opisana", czekaj(lambda: "Dostęp zdalny" in stan()["siec"], 20), stan()["siec"])


if __name__ == "__main__":
    main()
