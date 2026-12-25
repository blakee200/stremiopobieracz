"""Windows: ikona na pulpicie, start razem z systemem i działanie w tle, bez okna terminala."""
import base64
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import okno

TU = Path(__file__).resolve().parent
APKA = TU / "stremio_picker.py"
BEZ_OKNA = 0x08000000       # CREATE_NO_WINDOW
W_TLE = os.name == "nt" and ("PICKER_TLO" in os.environ or Path(sys.executable).name.lower() == "pythonw.exe")


class CichyPopen(subprocess.Popen):
    """Bez tego każdy ffmpeg i pip uruchomiony z aplikacji w tle otwierałby na chwilę czarne okno."""

    def __init__(self, *a, **k):
        k["creationflags"] = k.get("creationflags", 0) | BEZ_OKNA
        super().__init__(*a, **k)


def wejdz_w_tlo(folder):
    """Komunikaty idą do pliku, a programy pomocnicze nie pokazują okien."""
    os.environ["PICKER_TLO"] = "1"
    zwykly = Path(sys.executable).with_name("python.exe")
    if zwykly.exists():     # pythonw nie nadaje się do uruchamiania narzędzi konsolowych
        sys.executable = str(zwykly)
    subprocess.Popen = CichyPopen
    try:
        folder.mkdir(parents=True, exist_ok=True)
        log = folder / "dziennik.txt"
        stary = log.exists() and log.stat().st_size > 1_000_000
        sys.stdout = sys.stderr = open(log, "w" if stary else "a", encoding="utf-8", buffering=1)
        print(time.strftime("\n--- %Y-%m-%d %H:%M:%S"))
    except OSError:
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")


def przejdz_w_tlo(url):
    """Uruchamia aplikację drugi raz, bez okna, i czeka, aż odpowie. -> kod wyjścia; 0 = działa w tle."""
    p = subprocess.Popen([sys.executable, str(APKA)], env=dict(os.environ, PICKER_TLO="1"), creationflags=BEZ_OKNA,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        time.sleep(0.25)
        if p.poll() is not None:
            return p.returncode
        try:
            urllib.request.urlopen(url, timeout=2).close()
            return 0
        except OSError:
            pass
    p.kill()
    return 1


def autostart(wlacz):
    """Wpis w rejestrze bieżącego użytkownika. Wyłączenie w Menedżerze zadań Windows trzyma osobno i też działa."""
    import winreg
    cel = okno.PROGRAM if okno.JEST else Path(sys.executable).with_name("pythonw.exe")
    polecenie = f'"{cel}" --start' if okno.JEST else f'"{cel}" "{APKA}" --start'
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
        if wlacz and cel.exists():
            winreg.SetValueEx(k, okno.ID, 0, winreg.REG_SZ, polecenie)
        else:
            try:
                winreg.DeleteValue(k, okno.ID)
            except FileNotFoundError:
                pass


def powershell(kod, **zmienne):
    # ścieżki przez zmienne środowiskowe, żeby znaki specjalne nie trafiły do polecenia
    p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", kod], env=dict(os.environ, **zmienne),
                       timeout=60, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    if p.returncode:
        raise OSError("Ikona na pulpicie nie powstała: " + p.stderr.strip()[:300])
    return p.stdout.strip()


# W grudniu 2026 aplikacja nazywała się kolejno Stremio Picker, Kinomat i Komado. W poleceniach: $n = nowa ikona, $s = stare.
PULPIT = ("$ErrorActionPreference='Stop';$p=[Environment]::GetFolderPath('Desktop');"
          "$n=Join-Path $p 'Komado.lnk';"
          "$s=@('Kinomat.lnk','Stremio Picker.lnk'|%{Join-Path $p $_}|?{Test-Path -LiteralPath $_});")


def zrob_ikone(folder):
    """Ikona na pulpicie, raz dla danego położenia aplikacji i Pythona: usuniętej nie przywraca.
    -> "nowa", "nazwa" (stara ikona dostała nową nazwę) albo "" (bez zmian)"""
    cel = Path(sys.executable).with_name("pythonw.exe")
    if okno.JEST:       # ikonę Komado.exe zakłada instalator
        return ""
    znak, stary = folder / "ikona.txt", f"{cel}\n{APKA}"
    opis = stary + "\nKomado"
    bylo = znak.read_text("utf-8") if znak.exists() else ""
    if not cel.exists() or bylo == opis:
        return ""
    if bylo in (stary, stary + "\nKinomat"):       # to samo miejsce, zmienia się tylko nazwa
        jest = powershell(PULPIT + "if($s){Move-Item -LiteralPath $s[0] -Destination $n -Force;'tak'}")
        znak.write_text(opis, "utf-8")
        return "nazwa" if jest == "tak" else ""
    ico = folder / "ikona.ico"
    ico.write_bytes(IKONA)
    powershell(PULPIT + "$k=(New-Object -ComObject WScript.Shell).CreateShortcut($n);"
               "$k.TargetPath=$env:SP_CEL;$k.Arguments='\"'+$env:SP_APKA+'\"';$k.WorkingDirectory=$env:SP_TU;"
               "$k.IconLocation=$env:SP_ICO+',0';$k.Save();if($s){Remove-Item -LiteralPath $s}",
               SP_CEL=str(cel), SP_APKA=str(APKA), SP_TU=str(TU), SP_ICO=str(ico))
    znak.write_text(opis, "utf-8")
    return "nowa"


IKONA = base64.b64decode(
    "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")
