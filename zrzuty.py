"""Zrzuty ekranu z odtwarzacza: folder, nazwy i zapis plików PNG."""
import base64
import binascii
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


def domyslny():
    return str(obrazy() / "Kinomat")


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


def zapisz(folder, nazwa, dane):
    """Zapisuje obraz ze strony (PNG w base64) i nie nadpisuje wcześniejszych. -> nazwa pliku"""
    try:
        b = base64.b64decode(str(dane), validate=True)
    except (binascii.Error, ValueError):
        b = b""
    if not b.startswith(PNG):
        raise BladZrzutu("Nie udało się zrobić zrzutu.")
    przygotuj(folder)
    for nr in range(1, 1000):
        p = Path(folder) / (nazwa + (f" ({nr})" if nr > 1 else "") + ".png")
        try:
            with open(p, "xb") as f:
                f.write(b)
            return p.name
        except FileExistsError:
            continue
        except OSError as e:
            p.unlink(missing_ok=True)       # niedokończony plik, np. gdy zabrakło miejsca
            raise BladZrzutu(f"Nie udało się zapisać zrzutu: {e.strerror or e}.")
    raise BladZrzutu("Jest już za dużo zrzutów z tego miejsca.")


def sciezka(folder, plik):
    """Tylko obraz leżący wprost w folderze na zrzuty."""
    p = Path(folder) / str(plik)
    if re.search(r'[/\\:]', str(plik)) or p.suffix.lower() != ".png" or not p.is_file():
        raise BladZrzutu("Nie widzę już tego zrzutu. Mógł zostać usunięty albo przeniesiony.")
    return str(p)
