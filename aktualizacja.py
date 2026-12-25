"""Aktualizacje aplikacji z GitHuba: sprawdzenie, instalacja, ponowne uruchomienie i powrót do starej wersji."""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

REPO = "blakee200/stremiopobieracz"
API = os.environ.get("PICKER_GITHUB", "https://api.github.com")
TU = Path(__file__).resolve().parent
KOPIA = TU / ".poprzednia"
ZLA = KOPIA / "zla_wersja.txt"          # wersja, która się nie uruchomiła, więc jej nie ponawiamy
WYMAGANE = {"stremio_picker.py", "anime.py", "biblioteka.py", "czcionka.py", "historia.py", "napisy.py", "obserwowane.py", "okno.py", "partie.py", "postep.py", "jellyfin.py", "powiadomienia.py", "skrot.py", "tmdb.py", "aktualizacja.py", "kalendarz.py", "kalendarz_strona.py", "premiery.py", "premiery_strona.py", "wersja.txt"}
PLIK = re.compile(r"[\w.-]+\.(?:py|bat|command|md|txt)")


class BladAktualizacji(Exception):
    pass


class PotrzebnyToken(BladAktualizacji):
    pass


def wersja():
    """Numer wersji wpisuje GitHub przy pakowaniu ZIP-a. None = kopia robocza z gita, której nie ruszamy."""
    try:
        t = (TU / "wersja.txt").read_text("utf-8").strip()
    except OSError:
        return None
    return t if re.fullmatch(r"[0-9a-f]{40}", t) and not (TU / ".git").exists() else None


def pytaj(sciezka, token, typ, timeout):
    r = urllib.request.Request(f"{API}/repos/{REPO}/{sciezka}", headers={"Accept": typ, "User-Agent": "StremioPicker"})
    if token:       # nie idzie dalej przy przekierowaniu na inny serwer
        r.add_unredirected_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as o:
            return o.read(30_000_000)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise PotrzebnyToken("GitHub odrzucił token. Mógł wygasnąć, wklej nowy.")
        if e.code == 404:
            raise PotrzebnyToken("Token nie ma dostępu do repo stremiopobieracz." if token
                                 else "Repo jest prywatne, więc potrzebny jest token GitHub.")
        if e.code in (403, 429):
            raise BladAktualizacji("GitHub chwilowo ogranicza zapytania albo token nie ma prawa „Contents: read”.")
        raise BladAktualizacji(f"GitHub odpowiedział błędem {e.code}.")
    except OSError:
        raise BladAktualizacji("Brak połączenia z GitHubem.")


def najnowsza(token=None, timeout=15):
    """-> (numer wersji, opis zmiany)"""
    try:
        d = json.loads(pytaj("commits/main", token, "application/vnd.github+json", timeout))
        nr, opis = d["sha"], d["commit"]["message"].splitlines()[0][:120]
    except (ValueError, KeyError, IndexError):
        raise BladAktualizacji("Niezrozumiała odpowiedź GitHuba.")
    if not re.fullmatch(r"[0-9a-f]{40}", nr):
        raise BladAktualizacji("Niezrozumiała odpowiedź GitHuba.")
    return nr, opis


def odrzucona(nr):
    try:
        return ZLA.read_text("utf-8").strip() == nr
    except OSError:
        return False


def zainstaluj(nr, token=None):
    """Podmienia pliki dopiero wtedy, gdy cała nowa wersja jest pobrana i sprawdzona."""
    nowe = {}
    try:
        with zipfile.ZipFile(io.BytesIO(pytaj(f"zipball/{nr}", token, "application/vnd.github+json", 60))) as z:
            for x in z.infolist():
                czesci = x.filename.split("/")
                if len(czesci) == 2 and PLIK.fullmatch(czesci[1]) and x.file_size < 5_000_000:
                    nowe[czesci[1]] = z.read(x)
    except zipfile.BadZipFile:
        raise BladAktualizacji("Pobrana aktualizacja jest uszkodzona.")
    if not WYMAGANE <= set(nowe) or nowe["wersja.txt"].decode("utf-8", "replace").strip() != nr:
        raise BladAktualizacji("Pobrana aktualizacja jest niekompletna.")
    for n, b in nowe.items():
        if n.endswith(".py"):
            try:
                compile(b, n, "exec")
            except (SyntaxError, ValueError):
                raise BladAktualizacji(f"Nowa wersja ma błąd w pliku {n}, zostaję przy obecnej.")
    try:
        KOPIA.mkdir(exist_ok=True)
        for q in KOPIA.iterdir():
            if q.is_file():
                q.unlink()
        for n in nowe:
            if (TU / n).exists():
                shutil.copy2(TU / n, KOPIA / n)
        for n, b in nowe.items():
            (TU / (n + ".nowy")).write_bytes(b)
        for n in nowe:
            if n.endswith(".command"):
                (TU / (n + ".nowy")).chmod(0o755)
            os.replace(TU / (n + ".nowy"), TU / n)
    except OSError as e:
        przywroc()
        raise BladAktualizacji(f"Nie mogę zapisać plików aplikacji: {e.strerror or e}")
    finally:
        for n in nowe:
            (TU / (n + ".nowy")).unlink(missing_ok=True)


def przywroc():
    for q in KOPIA.iterdir() if KOPIA.is_dir() else ():
        if q.is_file() and q != ZLA:
            shutil.copy2(q, TU / q.name)


def uruchom_nowa():
    """Uruchamia nową wersję w tym samym oknie. Jeśli od razu się wywróci, wraca do poprzedniej."""
    cmd, env, nr = [sys.executable, str(TU / "stremio_picker.py")], dict(os.environ, PICKER_UPDATED="1"), wersja()
    start = time.time()
    try:
        p = subprocess.Popen(cmd, env=env)
        try:        # w tle nie czekamy do końca, bo po każdej aktualizacji zostawałby dodatkowy proces
            kod = p.wait(25 if "PICKER_TLO" in env else None)
        except subprocess.TimeoutExpired:
            return 0
        if kod and time.time() - start < 20:
            print("Nowa wersja się nie uruchomiła, wracam do poprzedniej.")
            przywroc()
            ZLA.write_text(nr or "", encoding="utf-8")
            kod = subprocess.call(cmd, env=env)
    except KeyboardInterrupt:
        kod = 0
    return kod
