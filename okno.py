"""Windows: własne okno i ikona w zasobniku (Komado.exe). Program okna uruchamia aplikację i podaje jej ustawienia
przez zmienne środowiskowe; bez niego aplikacja działa jak dotąd, w przeglądarce. Źródło okna: instalator/okno/Komado.cs."""
import json
import os
import shutil
import subprocess
from pathlib import Path

PROGRAM = Path(__file__).resolve().parent / "Komado.exe"
PROTOKOL = os.environ.get("PICKER_OKNO", "")    # np. „kinomat”: kinomat:pobieranie otwiera okno na ekranie „Pobieranie”
JEST = bool(PROTOKOL)
# Wersja testowa stoi obok zwykłej: ma własny port, folder i kopię ustawień, a do wspólnych plików i kont nie sięga sama
TEST = "PICKER_TEST" in os.environ
ID = "KomadoTest" if TEST else "StremioPicker"     # wpisy w rejestrze; stara nazwa zostaje, bo zmiana zrobiłaby duplikaty
# kolejkę i pliki na iPada prowadzi zwykły Kinomat, a kopie zapasowe napisów należą do niego
# listy i plakaty z „Szukaj” pobiorą się same, a zwykły Kinomat może je właśnie podmieniać
CHWILOWE = ("plakaty", "katalog", "*.tmp", "Komado.apk")
BEZ_KOPII = shutil.ignore_patterns(*CHWILOWE, "kolejka.*", "offline.json", "ikona.*", "dziennik.txt", "napisy_przed_czyszczeniem", "napisy_poprawione")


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
    shutil.copytree(skad, tmp, ignore=BEZ_KOPII if TEST else shutil.ignore_patterns(*CHWILOWE))
    ustawienia = tmp / "config.json"
    os.replace(ustawienia, tmp / "config.nowy")         # na końcu, więc przerwana kopia zacznie się od nowa
    shutil.copytree(tmp, cel, dirs_exist_ok=True)
    os.replace(cel / "config.nowy", cel / "config.json")
    shutil.rmtree(tmp, ignore_errors=True)
    return True


def _json(plik):
    try:
        d = json.loads(plik.read_text("utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _zapisz(plik, dane):
    tmp = plik.with_suffix(".tmp")
    tmp.write_text(json.dumps(dane, ensure_ascii=False), "utf-8")
    os.replace(tmp, plik)


def przejmij_testowa(cel):
    """Instalator odkłada tu dane usuniętej wersji testowej. Bierzemy z nich to, czego zwykła nie ma (mangi, postęp czytania),
    i nowsze miejsca w filmach. Ustawienia i klucze zostają zwykłe. Odłożony folder zostaje na dysku. -> czy coś było"""
    skad, po = cel / "z-wersji-testowej", cel / "wersja-testowa-kopia"
    if not skad.is_dir():
        return False
    for p in skad.glob("*.json"):
        if p.name not in ("config.json", "kolejka.json", "offline.json") and not (cel / p.name).exists():
            shutil.copy2(p, cel / p.name)
    nowe, moje = _json(skad / "odtwarzacz.json"), _json(cel / "odtwarzacz.json")
    for dzial, wpisy in nowe.items():
        tu = moje.setdefault(dzial, {})
        for k, v in wpisy.items():
            if k not in tu or dzial == "pozycje" and v.get("at", 0) > tu[k].get("at", 0):
                tu[k] = v
    if nowe:
        _zapisz(cel / "odtwarzacz.json", moje)
    folder, cfg = _json(skad / "config.json").get("manga_dir"), _json(cel / "config.json")
    if folder and cfg and not cfg.get("manga_dir"):
        _zapisz(cel / "config.json", {**cfg, "manga_dir": folder})
    for zbedne in ("okno", "plakaty", "katalog", "miniatury", "mangi-rozpakowane"):     # da się je pobrać albo zrobić od nowa
        shutil.rmtree(skad / zbedne, ignore_errors=True)
    shutil.rmtree(po, ignore_errors=True)
    os.replace(skad, po)
    return True


def ustaw_kopie(cfg):
    """Kopia nie może startować sama ani przejąć dostępu zdalnego, który prowadzi do zwykłego Kinomatu."""
    cfg.update(zdalny={}, dekoder={}, autostart=False, auto_install=False)
    return cfg
