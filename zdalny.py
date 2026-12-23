"""Dostęp zdalny: aplikacja otwierana z innego urządzenia przez prywatną sieć Tailscale.

Aplikacja dalej słucha tylko na 127.0.0.1. Połączenia z sieci Tailscale odbiera program Tailscale na tym
komputerze (`tailscale serve`), przekazuje je tutaj i dopisuje w nagłówku, kto się łączy.
"""
import email.header
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

PORTY = (443, 8443, 10000)      # pierwszy wolny; nie ruszamy tego, co ktoś już udostępnia przez Tailscale
ZGODA = re.compile(r"https://login\.tailscale\.com/\S+")
CZEKAJ = 600                    # tyle sekund na kliknięcie zgody na stronie Tailscale
ZAMEK = threading.Lock()
WLASCICIEL = {}                 # {"host": adres bez https://, "login": konto Tailscale}; puste = wyłączone
PRACA = {"trwa": False, "link": "", "blad": ""}


class BladZdalny(Exception):
    """Błąd z komunikatem dla użytkownika."""


# ---------- kto pyta ----------
def z_sieci(naglowki):
    """Tailscale zawsze dopisuje X-Forwarded-Host. Sam Host nie wystarczy, bo może go podać ten, kto się łączy."""
    return any(n.lower().startswith(("x-forwarded-", "tailscale-")) for n in naglowki.keys())


def wpuscic(naglowki):
    """Tylko urządzenia zalogowane na to samo konto, i tylko przez prywatną sieć (Funnel jest publiczny)."""
    login = naglowki.get("Tailscale-User-Login") or ""
    if "=?" in login:
        login = str(email.header.make_header(email.header.decode_header(login)))
    return bool(WLASCICIEL and login and login == WLASCICIEL["login"] and "Tailscale-Funnel-Request" not in naglowki
                and (naglowki.get("Host") or "").lower() == WLASCICIEL["host"])


# ---------- program Tailscale ----------
def program():
    """Zaraz po instalacji Tailscale nie ma go jeszcze w PATH działającej aplikacji, stąd stałe miejsca."""
    miejsca = [os.environ.get("PICKER_TAILSCALE"), shutil.which("tailscale")]
    if os.name == "nt":
        miejsca.append(Path(os.environ.get("ProgramFiles") or r"C:\Program Files") / "Tailscale" / "tailscale.exe")
    elif sys.platform == "darwin":
        miejsca.append("/Applications/Tailscale.app/Contents/MacOS/Tailscale")
    return next((str(m) for m in miejsca if m and os.path.isfile(m)), "")


def proces(*a):
    return subprocess.Popen([program(), *a], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            env=dict(os.environ, TAILSCALE_BE_CLI="1"), encoding="utf-8", errors="replace")


def polecenie(*a, limit=15):
    p = proces(*a)
    try:
        tekst = p.communicate(timeout=limit)[0]
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        raise BladZdalny("Tailscale nie odpowiada. Uruchom go ponownie.")
    return p.returncode, tekst.strip()


def zapytaj(*a):
    kod, tekst = polecenie(*a)
    try:
        return json.loads(tekst[tekst.index("{"):]) if "{" in tekst else {}     # przed JSON-em bywa ostrzeżenie
    except ValueError:
        raise BladZdalny("Niezrozumiała odpowiedź Tailscale. Zaktualizuj ten program.")


def konto():
    """-> (nazwa komputera w sieci, login) albo None, gdy Tailscale nie jest połączony"""
    s = zapytaj("status", "--json", "--peers=false")
    ja = s.get("Self") or {}
    nazwa = (ja.get("DNSName") or "").rstrip(".").lower()
    login = ((s.get("User") or {}).get(str(ja.get("UserID"))) or {}).get("LoginName") or ""
    if s.get("BackendState") != "Running" or not nazwa or not login:
        return None
    return nazwa, login


def adres(nazwa, port):
    return nazwa if port == 443 else f"{nazwa}:{port}"


def cel(uslugi, nazwa, port):
    """Co jest teraz udostępnione pod tym portem. "" = nic, None = coś innego niż zwykła strona."""
    strony = ((uslugi.get("Web") or {}).get(f"{nazwa}:{port}") or {}).get("Handlers") or {}
    if not strony:
        return None if str(port) in (uslugi.get("TCP") or {}) else ""
    return (strony.get("/") or {}).get("Proxy") if list(strony) == ["/"] else None


def nasz(port):
    return f"http://127.0.0.1:{port}"


def gdzie(port, nazwa):
    """-> port HTTPS, pod którym Tailscale udostępnia tę aplikację, albo None"""
    u = zapytaj("serve", "status", "--json")
    return next((p for p in PORTY if cel(u, nazwa, p) == nasz(port)), None)


def stan(port):
    """state: brak (nie ma programu) | rozlaczony | wylaczony | wlaczony"""
    w = {"state": "brak", "url": "", "login": "", "busy": PRACA["trwa"], "link": PRACA["link"], "error": PRACA["blad"]}
    if not program():
        return w
    k = konto()
    if not k:
        return w | {"state": "rozlaczony"}
    w["login"] = k[1]
    p = gdzie(port, k[0]) if WLASCICIEL else None
    if p and WLASCICIEL == {"host": adres(k[0], p), "login": k[1]}:
        return w | {"state": "wlaczony", "url": f"https://{adres(k[0], p)}/"}
    return w | {"state": "wylaczony"}


# ---------- włącznik ----------
def wlacz(port, zapisz):
    """Działa w tle, bo za pierwszym razem Tailscale czeka na zgodę na swojej stronie. zapisz(dane) po udanym włączeniu."""
    if not program():
        raise BladZdalny("Najpierw zainstaluj Tailscale na tym komputerze.")
    k = konto()
    if not k:
        raise BladZdalny("Otwórz Tailscale na tym komputerze i zaloguj się.")
    u = zapytaj("serve", "status", "--json")
    https = next((p for p in PORTY if cel(u, k[0], p) == nasz(port)), None) or next((p for p in PORTY if cel(u, k[0], p) == ""), None)
    if not https:
        raise BladZdalny("Tailscale udostępnia już inne programy na wszystkich portach, których mogę użyć (443, 8443, 10000).")
    with ZAMEK:
        if PRACA["trwa"]:
            return
        PRACA.update(trwa=True, link="", blad="")

    def praca():
        try:
            p = proces("serve", "--bg", f"--https={https}", nasz(port))
            straznik = threading.Timer(CZEKAJ, p.kill)
            straznik.start()
            tekst = []
            try:
                for linia in p.stdout:
                    tekst.append(linia.strip())
                    link = ZGODA.search(linia)
                    if link:
                        PRACA["link"] = link[0]
                kod = p.wait()
            finally:
                straznik.cancel()
            if gdzie(port, k[0]) == https:
                dane = {"host": adres(k[0], https), "login": k[1]}
                zapisz(dane)
                WLASCICIEL.update(dane)
                PRACA["link"] = ""
            elif PRACA["link"]:
                PRACA["blad"] = "Tailscale czeka na Twoją zgodę. Otwórz jego stronę, zgódź się i kliknij „Włącz” jeszcze raz."
            else:
                PRACA["blad"] = "Tailscale odmówił: " + (next((t for t in reversed(tekst) if t), "") or f"kod {kod}")
        except Exception as e:
            PRACA["blad"] = str(e)
        finally:
            PRACA["trwa"] = False
    threading.Thread(target=praca, daemon=True).start()


def wylacz(port, zapisz):
    """Najpierw przestajemy wpuszczać, więc błąd Tailscale niczego nie zostawia otwartego."""
    WLASCICIEL.clear()
    PRACA.update(link="", blad="")
    zapisz({})
    k = konto() if program() else None
    https = gdzie(port, k[0]) if k else None
    if https:
        kod, tekst = polecenie("serve", f"--https={https}", "--set-path=/", "off")
        if kod:
            raise BladZdalny(f"Aplikacja nie wpuszcza już nikogo z zewnątrz, ale Tailscale zgłosił błąd: {tekst[-200:]}")
