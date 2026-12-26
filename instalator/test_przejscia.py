"""Sprawdza na czystym Windowsie przejście z Kinomatu (kopia z ZIP-a) i wersji testowej na zwykłe Komado, a potem aktualizacje.

python test_przejscia.py Komado-instalator.exe folder_na_zrzuty Komado-Test-instalator.exe      (tylko GitHub Actions)"""
import http.server
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

import test_windows as t
from test_windows import FILMY, KONTO, LOKALNE, RUN, STARE, STARY, czekaj, ok, okna, procesy, pulpit, pytaj, rejestr, zdalnie, zrzut

ZWYKLY, TESTOWY = t.INSTALATOR, Path(sys.argv[3]).resolve()
APKA, TEST_APKA, TEST_DANE = LOKALNE / "Programs" / "Komado", LOKALNE / "Programs" / "Komado Test", LOKALNE / "Komado Test"
TEST = "http://127.0.0.1:8775/"
WERSJE = {"nr": "", "pliki": {}}
t.APKA, t.NOWE = APKA, STARE


class GitHub(http.server.BaseHTTPRequestHandler):
    """Podstawiony GitHub: oddaje wersję, którą test właśnie „wydał”."""

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.endswith("commits/main"):
            b = json.dumps({"sha": WERSJE["nr"], "commit": {"message": "Próbna wersja"}}).encode()
        else:
            q = io.BytesIO()
            with zipfile.ZipFile(q, "w") as z:
                for n, d in WERSJE["pliki"].items():
                    z.writestr("repo/" + n, d)
            b = q.getvalue()
        self.send_response(200)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


def wydaj(nr, wzor):
    """„Wydaje” obecny kod aplikacji pod nowym numerem."""
    pliki = {p.name: p.read_bytes() for w in wzor for p in t.REPO.glob(w)}
    WERSJE.update(nr=nr, pliki={**pliki, "wersja.txt": nr.encode()})


def zaktualizuj(folder, nr):
    pytaj(STARY + "api/update/check", {})
    ok("aplikacja widzi nową wersję", pytaj(STARY + "api/update")[1]["latest"] == nr[:7], pytaj(STARY + "api/update")[1])
    pytaj(STARY + "api/update/install", {})
    czekaj("nowa wersja na dysku", lambda: (folder / "wersja.txt").read_text().strip() == nr, 60)
    time.sleep(3)
    czekaj("aplikacja wraca po aktualizacji", lambda: pytaj(STARY + "api/update")[1].get("version") == nr[:7], 60)


def cel(ikona):
    return subprocess.run(["powershell", "-NoProfile", "-Command", "(New-Object -ComObject WScript.Shell).CreateShortcut($env:IKONA).TargetPath"],
                          env=dict(os.environ, IKONA=str(ikona)), capture_output=True, text=True).stdout.strip()


def zainstaluj(plik):
    t.INSTALATOR = plik
    t.zainstaluj()


def main():
    t.u32.SetProcessDPIAware()
    t.ZRZUTY.mkdir(parents=True, exist_ok=True)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 9400), GitHub)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    os.environ["PICKER_GITHUB"] = "http://127.0.0.1:9400"
    WERSJE["nr"] = t.STARA

    # Kinomat z miejscami w dwóch filmach i własnym plikiem notatek
    t.zwykly()
    filmy = []
    for n in ("Nosferatu (1922)", "Metropolis (1927)"):
        p = FILMY / "Filmy" / n / (n + ".mkv")
        p.parent.mkdir(parents=True)
        p.write_bytes(b"0" * 1000)
        filmy.append(str(p))
        # odtwarzacz przyjmuje tylko pliki, które widzi biblioteka
        czekaj("biblioteka widzi film", lambda: pytaj(STARY + "api/biblioteka/odswiez", {}) and pytaj(STARY + "api/biblioteka") and
               pytaj(STARY + "api/odtwarzacz/pozycja", {"path": str(p), "pos": 600, "dur": 5000})[0] == 200, 60)
    miejsca = lambda d: {Path(k).stem: v["pos"] for k, v in json.loads((d / "odtwarzacz.json").read_text("utf-8"))["pozycje"].items()}
    ok("Kinomat pamięta miejsca", miejsca(STARE) == {"Nosferatu (1922)": 600, "Metropolis (1927)": 600}, miejsca(STARE))
    (STARE / "notatki").mkdir(exist_ok=True)
    (STARE / "notatki" / "probka.json").write_text("{}")
    dodatki, stara_ikona = pytaj(STARY + "api/state")[1]["addons"], (pulpit() / "Kinomat.lnk").read_bytes()

    # wersja testowa: dalej obejrzany film i postęp w mandze, której Kinomat nie zna
    zainstaluj(TESTOWY)
    czekaj("wersja testowa działa", lambda: pytaj(TEST + "api/state")[0] == 200 and okna())
    czekaj("wersja testowa zapisuje miejsce", lambda: pytaj(TEST + "api/odtwarzacz/pozycja", {"path": filmy[0], "pos": 1200, "dur": 5000})[0] == 200, 60)
    manga = {"postep": {"Próba/Próba 01.cbz": {"n": 5}}, "serie": {}, "zakladki": {}}
    (TEST_DANE / "manga.json").write_text(json.dumps(manga), "utf-8")
    time.sleep(2)

    zainstaluj(ZWYKLY)
    czekaj("Komado działa na starym porcie", lambda: pytaj(STARY + "api/state")[0] == 200 and okna())
    stan = pytaj(STARY + "api/state")[1]
    ok("dodatki i klucze zostały", stan["addons"] == dodatki and not stan["warn"], stan["addons"], stan["warn"])
    ok("to Komado z instalatora", b"<title>Komado</title>" in pytaj(STARY)[1] and len(procesy("Komado.exe")) == 1)
    ok("notatki zostały", (STARE / "notatki" / "probka.json").exists())
    ok("nowsze miejsce w filmie z wersji testowej, drugie bez zmian", miejsca(STARE) == {"Nosferatu (1922)": 1200, "Metropolis (1927)": 600}, miejsca(STARE))
    ok("postęp w mandze przeniesiony", json.loads((STARE / "manga.json").read_text("utf-8"))["postep"] == manga["postep"])
    ok("wersja testowa usunięta, kopia jej danych została", not TEST_APKA.exists() and not TEST_DANE.exists() and not pytaj(TEST)[0]
       and (STARE / "wersja-testowa-kopia" / "config.json").exists())
    ok("dostęp zdalny bez ponownego włączania", pytaj(STARY + "api/state", naglowki=zdalnie)[0] == 200
       and pytaj(STARY + "api/state", naglowki={**zdalnie, "Tailscale-User-Login": "obcy@example.com"})[0] == 403)
    czekaj("start z Windowsem uruchamia Komado", lambda: rejestr(RUN, "StremioPicker") == f'"{APKA / "Komado.exe"}" --start', 30)
    ok("jedna ikona na pulpicie, do nowego programu", not (pulpit() / "Kinomat.lnk").exists() and cel(pulpit() / "Komado.lnk").lower() == str(APKA / "Komado.exe").lower(),
       cel(pulpit() / "Komado.lnk"))
    time.sleep(4)
    zrzut("przejscie")

    # aplikacja na telewizor ma swój port; poprzednia kopia nie może go trzymać po aktualizacji
    hej = lambda: pytaj("http://127.0.0.1:8767/api/hej")[0] == 200
    pytaj(STARY + "api/dekoder", {"do": "on"})
    czekaj("port dla telewizora działa", hej, 15)

    # aktualizacja z okienka podmienia pliki obok Komado.exe, a okno i ikona zostają
    nr = "a" * 40
    wydaj(nr, ("*.py",))
    zaktualizuj(APKA, nr)
    czekaj("po aktualizacji telewizor znów ma połączenie", lambda: hej() and pytaj(STARY + "api/dekoder")[1]["on"], 15)
    ok("po aktualizacji to samo okno", len(okna()) == 1 and len(procesy("Komado.exe")) == 1, okna())
    time.sleep(6)
    ok("okno nie zamyka się po aktualizacji", len(okna()) == 1 and pytaj(STARY + "api/state")[1]["addons"] == dodatki)
    zrzut("po-aktualizacji")

    zainstaluj(ZWYKLY)
    czekaj("ponowna instalacja działa", lambda: pytaj(STARY + "api/state")[0] == 200 and okna())
    ok("ponowna instalacja niczego nie gubi", pytaj(STARY + "api/state")[1]["addons"] == dodatki and miejsca(STARE)["Nosferatu (1922)"] == 1200)

    subprocess.run([str(APKA / "unins000.exe"), "/VERYSILENT", "/SUPPRESSMSGBOXES"])
    czekaj("odinstalowanie sprząta", lambda: not APKA.exists() and not (pulpit() / "Komado.lnk").exists() and not procesy("Komado.exe"), 60)
    ok("po odinstalowaniu zostają ustawienia i filmy, a autostart znika", (STARE / "config.json").exists() and all(map(os.path.exists, filmy)) and not rejestr(RUN, "StremioPicker"))

    # ktoś zostaje przy kopii z ZIP-a: aktualizuje ją z okienka i dalej używa przeglądarki
    (pulpit() / "Kinomat.lnk").write_bytes(stara_ikona)
    WERSJE["nr"] = t.STARA
    subprocess.Popen(["cmd", "/c", "start.bat"], cwd="C:\\stary", env=dict(os.environ, PICKER_NO_BROWSER="1"), stdin=subprocess.DEVNULL)
    czekaj("kopia z ZIP-a znów działa", lambda: pytaj(STARY + "api/state")[0] == 200)
    nr = "b" * 40
    wydaj(nr, ("*.py", "*.bat", "*.command", "README.md"))
    zaktualizuj(Path("C:/stary"), nr)
    ok("kopia z ZIP-a to też Komado", b"<title>Komado</title>" in pytaj(STARY)[1] and pytaj(STARY + "api/state")[1]["addons"] == dodatki)
    czekaj("ikona kopii z ZIP-a zmienia nazwę", lambda: (pulpit() / "Komado.lnk").exists() and not (pulpit() / "Kinomat.lnk").exists(), 30)
    ok("ikona kopii z ZIP-a uruchamia Pythona", cel(pulpit() / "Komado.lnk").lower().endswith("pythonw.exe"), cel(pulpit() / "Komado.lnk"))
    print("WSZYSTKO DZIAŁA")


if __name__ == "__main__":
    t.uruchom(main)
