"""Powiadomienia Windows o gotowych i nieudanych pobraniach. Bez instalowania czegokolwiek: wysyła je PowerShell."""
import base64
import os
import struct
import subprocess
from xml.sax.saxutils import escape, quoteattr

import okno
import skrot

DOSTEPNE = os.name == "nt"
ID = okno.ID        # pod tym wpisem Windows trzyma nazwę, ikonę i zgodę na powiadomienia

# treść idzie przez zmienne środowiskowe, żeby tytuł filmu nie mógł stać się częścią polecenia
KOD = ("$ErrorActionPreference='Stop';"
       "[void][Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime];"
       "[void][Windows.Data.Xml.Dom.XmlDocument,Windows.Data.Xml.Dom,ContentType=WindowsRuntime];"
       "$x=New-Object Windows.Data.Xml.Dom.XmlDocument;$x.LoadXml($env:SP_XML);"
       "$n=[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($env:SP_ID);"
       "$n.Show((New-Object Windows.UI.Notifications.ToastNotification $x));"
       # stan można sprawdzić dopiero po pierwszym powiadomieniu, wcześniej Windows nie zna aplikacji
       "try{$s=[string]$n.Setting}catch{$s='Enabled'};if($s -ne 'Enabled'){exit 3}")


class Wylaczone(OSError):
    """Windows ma wyłączone powiadomienia, ogólnie albo dla tej aplikacji."""


def czysty(tekst, ile):
    tekst = " ".join("".join(z if z.isprintable() else " " for z in str(tekst)).split())
    return tekst if len(tekst) <= ile else tekst[:ile - 1] + "…"


def xml(tytul, tresc, adres):
    return (f'<toast activationType="protocol" launch={quoteattr(adres)}><visual><binding template="ToastGeneric">'
            f"<text>{escape(czysty(tytul, 120))}</text><text>{escape(czysty(tresc, 300))}</text></binding></visual></toast>")


def najwieksza_ikona():
    """Największy obraz z pliku .ico; w naszej ikonie każdy jest osobnym PNG."""
    ico = skrot.IKONA
    dl, od = max(struct.unpack_from("<II", ico, 6 + 16 * i + 8) for i in range(struct.unpack_from("<H", ico, 4)[0]))
    return ico[od:od + dl]


def zarejestruj(folder):
    import winreg
    png = folder / "ikona.png"
    if not png.exists():
        folder.mkdir(parents=True, exist_ok=True)
        png.write_bytes(najwieksza_ikona())
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\AppUserModelId\{ID}") as k:
        winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, okno.NAZWA)
        winreg.SetValueEx(k, "IconUri", 0, winreg.REG_SZ, str(png))


def pokaz(folder, tytul, tresc, adres):
    """Kliknięcie powiadomienia otwiera adres w przeglądarce."""
    zarejestruj(folder)
    env = dict(os.environ, SP_ID=ID, SP_XML=xml(tytul, tresc, adres))
    p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand",
                        base64.b64encode(KOD.encode("utf-16-le")).decode()], env=env, timeout=60,
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    if p.returncode == 3:
        raise Wylaczone("Windows ma wyłączone powiadomienia. Włącz je w Ustawieniach Windows: System → Powiadomienia.")
    if p.returncode:
        raise OSError("Windows nie przyjął powiadomienia: " + p.stderr.strip()[:300])


def nowe_odcinki(odcinki):
    """Odcinki, które można już pobrać -> (tytuł, treść). Odcinek: name, season, episode, title."""
    opis = [f"{o['name']} S{o['season']}E{o['episode']}" for o in odcinki]
    if len(odcinki) == 1:
        return f"Nowy odcinek: {opis[0]}", f"{odcinki[0]['title']}. Możesz go już pobrać."
    return f"Nowe odcinki do pobrania: {len(odcinki)}", ", ".join(opis)


def podsumuj(wyniki):
    """Zakończone pobrania jednego filmu albo sezonu -> (tytuł, treść). Wynik: info, label, error, subs, tv."""
    zle = [w for w in wyniki if w["error"]]
    dobre = [w for w in wyniki if not w["error"]]
    uwagi = []
    if len(wyniki) == 1:
        w = wyniki[0]
        if zle:
            return f"Nie udało się: {w['label']}", w["error"][:1].upper() + w["error"][1:]
        tytul, tresc = f"Gotowe: {w['label']}", "Możesz oglądać."
    else:
        info = wyniki[0]["info"]
        tytul = f"{info.get('title')}, sezon {int(info['season'])}"
        tytul = f"Nie udało się: {tytul}" if not dobre else f"Gotowe z błędami: {tytul}" if zle else f"Gotowe: {tytul}"
        tresc = f"Pobrane odcinki: {len(dobre)} z {len(wyniki)}."
        if zle:
            uwagi.append("Nie udały się: " + ", ".join(str(n) for n in sorted({int(w["info"]["episode"]) for w in zle})) + ".")
    if any(w["subs"] == "niepewne" for w in dobre):
        uwagi.append("Napisy mogą nie pasować, sprawdź je w aplikacji.")
    bez = [w for w in dobre if w["subs"] == "brak" and w.get("why")]
    if bez and len(wyniki) == 1:
        uwagi.append("Bez napisów, powód jest w aplikacji.")
    elif bez:
        uwagi.append("Bez napisów: " + ", ".join(str(n) for n in sorted({int(w["info"]["episode"]) for w in bez})) + ". Powód jest w aplikacji.")
    if any(w["tv"].startswith("nie skopiowano") for w in dobre):
        uwagi.append("Kopiowanie na TV się nie udało.")
    return tytul, " ".join([tresc, *uwagi])
