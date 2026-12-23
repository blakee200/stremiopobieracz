"""TMDB: polskie opisy filmów i seriali. Wymaga darmowego klucza, który użytkownik wkleja w Ustawieniach."""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

import wydajnosc

API = os.environ.get("PICKER_TMDB", "https://api.themoviedb.org")


class BladTMDB(Exception):
    """Błąd z komunikatem dla użytkownika."""


def pobierz(klucz, sciezka, **parametry):
    # TMDB daje dwa klucze: krótki idzie w adresie, a długi (token odczytu) w nagłówku
    krotki = len(klucz) == 32
    if krotki:
        parametry["api_key"] = klucz
    r = urllib.request.Request(f"{API}/3{sciezka}?{urllib.parse.urlencode(parametry)}",
                               headers={"Accept": "application/json", "User-Agent": "StremioPicker"})
    if not krotki:
        r.add_unredirected_header("Authorization", f"Bearer {klucz}")
    try:
        with wydajnosc.siec("TMDB"), urllib.request.urlopen(r, timeout=15) as o:
            dane = json.loads(o.read(5_000_000).decode("utf-8"))
    except urllib.error.HTTPError as e:     # komunikaty bez adresu, bo jest w nim klucz
        if e.code in (401, 403):
            raise BladTMDB("TMDB odrzuciło klucz. Sprawdź go w Ustawieniach, w „Polskie opisy”.") from None
        raise BladTMDB(f"TMDB odpowiedziało błędem {e.code}. Spróbuj ponownie później.") from None
    except ValueError:
        raise BladTMDB("TMDB przysłało niezrozumiałą odpowiedź. Spróbuj ponownie później.") from None
    except OSError:
        raise BladTMDB("Nie udało się połączyć z TMDB. Sprawdź internet i spróbuj ponownie.") from None
    if not isinstance(dane, dict):
        raise BladTMDB("TMDB przysłało niezrozumiałą odpowiedź. Spróbuj ponownie później.")
    return dane


def sprawdz(klucz):
    """Sprawdza wklejony klucz, zanim zostanie zapisany."""
    if not re.fullmatch(r"[0-9a-fA-F]{32}|[\w-]+\.[\w-]+\.[\w-]+", klucz, re.ASCII):
        raise BladTMDB("To nie wygląda na klucz TMDB. Skopiuj „Klucz API” albo „Token dostępu do odczytu API”.")
    pobierz(klucz, "/authentication")


def opis(klucz, kind, imdb):
    """Polski opis albo "", gdy TMDB go nie ma."""
    wyniki = pobierz(klucz, f"/find/{imdb}", external_source="imdb_id", language="pl-PL").get(
        "tv_results" if kind == "series" else "movie_results") or []
    return str(wyniki[0].get("overview") or "").strip() if wyniki else ""


def odcinki(klucz, imdb, sezon):
    """[[numer, data, polski opis]] odcinków sezonu, tylko tych, które mają polski opis."""
    wyniki = pobierz(klucz, f"/find/{imdb}", external_source="imdb_id").get("tv_results") or []
    if not wyniki:
        return []
    dane = pobierz(klucz, f"/tv/{int(wyniki[0]['id'])}/season/{int(sezon)}", language="pl-PL")
    return [[o["episode_number"], o["air_date"], o["overview"].strip()] for o in dane.get("episodes") or []
            if o.get("episode_number") is not None and o.get("air_date") and (o.get("overview") or "").strip()]
