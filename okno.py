"""Windows: własne okno i ikona w zasobniku (Kinomat.exe). Program okna uruchamia aplikację i podaje jej ustawienia
przez zmienne środowiskowe; bez niego aplikacja działa jak dotąd, w przeglądarce. Źródło okna: instalator/okno/Kinomat.cs."""
import os
import shutil
import subprocess
from pathlib import Path

PROGRAM = Path(__file__).resolve().parent / "Kinomat.exe"
PROTOKOL = os.environ.get("PICKER_OKNO", "")    # np. „kinomat”: kinomat:pobieranie otwiera okno na ekranie „Pobieranie”
JEST = bool(PROTOKOL)
# Wersja testowa stoi obok zwykłej: ma własny port, folder i kopię ustawień, a do wspólnych plików i kont nie sięga sama
TEST = "PICKER_TEST" in os.environ
NAZWA = "Kinomat Test" if TEST else "Kinomat"
ID = "KinomatTest" if TEST else "StremioPicker"     # wpisy w rejestrze; stara nazwa zostaje, bo zmiana zrobiłaby duplikaty
# kolejkę i pliki na iPada prowadzi zwykły Kinomat, a kopie zapasowe napisów należą do niego
BEZ_KOPII = shutil.ignore_patterns("kolejka.*", "offline.json", "ikona.*", "dziennik.txt", "*.tmp", "napisy_przed_czyszczeniem", "napisy_poprawione")


def adres(url, ekran):
    return f"{PROTOKOL}:{ekran}" if JEST else f"{url}#{ekran}"


def koniec():
    """Aplikacja wyłączona na stronie: ikona w zasobniku ma zniknąć razem z nią."""
    if JEST and PROGRAM.exists():
        subprocess.Popen([str(PROGRAM), "--koniec"])


def zrodla_danych():
    """Zwykły folder i ten, w którym chowa go Python ze Sklepu Microsoft."""
    lokalne = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    yield lokalne / "stremiopobieracz"
    yield from sorted(lokalne.glob("Packages/PythonSoftwareFoundation.*/LocalCache/Local/stremiopobieracz"))


def skopiuj_dane(cel):
    """Przy pierwszym uruchomieniu: wersja testowa bierze kopię ustawień i historii, a zwykła przenosi je tylko z Pythona
    ze Sklepu Microsoft, bo resztę ma już u siebie. Oryginał jest tylko czytany. -> czy skopiowano"""
    if (cel / "config.json").exists():
        return False
    skad = next((p for p in zrodla_danych() if (p / "config.json").exists()), None)
    if not skad or skad == cel:
        return False
    tmp = cel.with_name(cel.name + ".kopia")
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(skad, tmp, ignore=BEZ_KOPII if TEST else None)
    ustawienia = tmp / "config.json"
    os.replace(ustawienia, tmp / "config.nowy")         # na końcu, więc przerwana kopia zacznie się od nowa
    shutil.copytree(tmp, cel, dirs_exist_ok=True)
    os.replace(cel / "config.nowy", cel / "config.json")
    shutil.rmtree(tmp, ignore_errors=True)
    return True


def ustaw_kopie(cfg):
    """Kopia nie może startować sama ani przejąć dostępu zdalnego, który prowadzi do zwykłego Kinomatu."""
    cfg.update(zdalny={}, autostart=False, auto_install=False)
    return cfg
