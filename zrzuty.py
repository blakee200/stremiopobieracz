"""Zrzuty ekranu z odtwarzacza: folder, nazwy i zapis plików PNG."""
import base64
import binascii
import hashlib
import os
import re
from pathlib import Path

PNG = b"\x89PNG\r\n\x1a\n"


class BladZrzutu(Exception):
    """Komunikat dla użytkownika."""


def obrazy():
    """Systemowy folder „Obrazy”. Na Windowsie bywa przeniesiony, np. do OneDrive, więc pytamy rejestr."""
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                p = os.path.expandvars(winreg.QueryValueEx(k, "My Pictures")[0])
            if os.path.isdir(p):
                return Path(p)
        except OSError:
            pass
    return Path.home() / "Pictures"


def domyslny(foldery):
    """„Zrzuty ekranu” obok folderów z filmami i serialami, np. E:\\Jellyfin\\Zrzuty ekranu. Gdy leżą w różnych miejscach, w Obrazach."""
    obok = {os.path.normcase(os.path.dirname(os.path.normpath(f))): os.path.dirname(os.path.normpath(f)) for f in foldery}
    return os.path.join(*obok.values(), "Zrzuty ekranu") if len(obok) == 1 else str(obrazy() / "Zrzuty ekranu")


def przygotuj(folder):
    """Tworzy folder, jeśli go nie ma, i sprawdza, czy da się w nim zapisywać."""
    if not os.path.isabs(folder):
        raise BladZrzutu("Podaj pełną ścieżkę folderu na zrzuty, np. D:\\Zrzuty.")
    try:
        os.makedirs(folder, exist_ok=True)
        ok = os.access(folder, os.W_OK)
    except OSError:
        ok = False
    if not ok:
        raise BladZrzutu(f"Nie mogę zapisywać w folderze na zrzuty: {folder}. Podłącz dysk albo wybierz inny folder w Ustawieniach, w „Zrzuty ekranu”.")


def zapisz(folder, seria, nazwa, dane):
    """Zapisuje obraz ze strony (PNG w base64) w podfolderze serii i nie nadpisuje wcześniejszych. -> „seria/plik.png”"""
    try:
        b = base64.b64decode(str(dane), validate=True)
    except (binascii.Error, ValueError):
        b = b""
    if not b.startswith(PNG):
        raise BladZrzutu("Nie udało się zrobić zrzutu.")
    przygotuj(os.path.join(folder, seria))
    for nr in range(1, 1000):
        p = Path(folder) / seria / (nazwa + (f" ({nr})" if nr > 1 else "") + ".png")
        try:
            with open(p, "xb") as f:
                f.write(b)
            return f"{seria}/{p.name}"
        except FileExistsError:
            continue
        except OSError as e:
            p.unlink(missing_ok=True)       # niedokończony plik, np. gdy zabrakło miejsca
            raise BladZrzutu(f"Nie udało się zapisać zrzutu: {e.strerror or e}.")
    raise BladZrzutu("Jest już za dużo zrzutów z tego miejsca.")


def lista(folder):
    """Od najnowszych: [{"file": „seria/plik.png”, "at", "size"}]. Podfoldery tylko pierwszego poziomu."""
    out = []

    def dodaj(f, przed):
        try:
            for x in os.scandir(f):
                if x.name.lower().endswith(".png") and x.is_file():
                    st = x.stat()
                    out.append({"file": przed + x.name, "at": round(st.st_mtime, 3), "size": st.st_size})
                elif not przed and x.is_dir(follow_symlinks=False) and not x.name.startswith("."):
                    dodaj(x.path, x.name + "/")
        except OSError:     # folder jeszcze nie powstał albo dysk jest odłączony
            pass

    dodaj(folder, "")
    return sorted(out, key=lambda x: -x["at"])


def sciezka(folder, plik):
    """Tylko obraz leżący wprost w folderze na zrzuty albo w podfolderze serii."""
    czesci = str(plik).split("/")
    p = Path(folder, *czesci)
    if len(czesci) > 2 or any(re.search(r"[\\:]", c) or c in ("", ".", "..") for c in czesci) or p.suffix.lower() != ".png" or not p.is_file():
        raise BladZrzutu("Nie widzę już tego zrzutu. Mógł zostać usunięty albo przeniesiony, albo dysk jest odłączony.")
    return str(p)


def usun(folder, plik):
    p = Path(sciezka(folder, plik))
    try:
        p.unlink()
        if "/" in plik and not any(p.parent.iterdir()):
            p.parent.rmdir()
    except OSError as e:
        if p.exists():
            raise BladZrzutu(f"Nie udało się usunąć zrzutu: {e.strerror or e}.")


def miniatura(pamiec, sciezka_, rob):
    """Mały JPEG do galerii, zapamiętany na dysku. rob(ścieżka) go tworzy. -> bajty albo b"", gdy się nie udało"""
    st = os.stat(sciezka_)
    p = Path(pamiec) / (hashlib.sha1(f"{sciezka_}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest() + ".jpg")
    try:
        return p.read_bytes()
    except OSError:
        b = rob(sciezka_)
    if b:
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_suffix(f".{os.urandom(4).hex()}")
            tmp.write_bytes(b)
            os.replace(tmp, p)
        except OSError:     # galeria działa też bez pamięci
            pass
    return b
