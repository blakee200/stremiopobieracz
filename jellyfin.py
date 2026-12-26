"""Jellyfin: co już jest w bibliotece, gdzie leżą jej foldery i odświeżanie po pobraniu.

Każda funkcja dostaje dane = {"url": adres serwera, "klucz": klucz API}. Puste dane = Jellyfin niepodłączony.
"""
import json
import os
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

import wydajnosc

PAMIEC = 60             # przez tyle sekund nie pytamy drugi raz o to samo
ZAMEK = threading.Lock()
WYNIKI = {}             # (adres, klucz, pytanie) -> (kiedy, odpowiedź)


class BladJellyfin(Exception):
    """Błąd z komunikatem dla użytkownika. kod = odpowiedź HTTP, jeśli serwer odpowiedział"""
    kod = 0


def otworz(dane, sciezka, parametry=None, tresc=None, timeout=15, metoda=None):
    """-> (adres po przekierowaniach, odpowiedź JSON albo None)"""
    url = dane["url"] + sciezka + ("?" + urllib.parse.urlencode(parametry) if parametry else "")
    r = urllib.request.Request(url, method=metoda, headers={"Accept": "application/json", "User-Agent": "StremioPicker"},
                               data=None if tresc is None else json.dumps(tresc).encode())
    if tresc is not None:
        r.add_header("Content-Type", "application/json")
    if dane.get("klucz"):       # nie idzie dalej przy przekierowaniu na inny serwer
        r.add_unredirected_header("Authorization", f'MediaBrowser Token="{dane["klucz"]}"')
    try:
        with wydajnosc.siec("Jellyfin"), urllib.request.urlopen(r, timeout=timeout) as o:
            t = o.read()
            return o.geturl(), json.loads(t) if t else None
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise BladJellyfin("Jellyfin odrzucił klucz API. Utwórz nowy i wklej go ponownie.")
        blad = BladJellyfin(f"Jellyfin odpowiedział błędem {e.code}.")
        blad.kod = e.code
        raise blad
    except ValueError:
        raise BladJellyfin("Pod tym adresem nie ma Jellyfina.")
    except OSError:
        raise BladJellyfin("Jellyfin nie odpowiada. Sprawdź adres i czy serwer jest włączony.")


def popraw_adres(adres):
    adres = adres.strip()
    if "://" not in adres:
        adres = "http://" + adres
    try:
        u = urllib.parse.urlsplit(adres)
        u.port      # zły port zgłasza ValueError
    except ValueError:
        u = None
    if not u or u.scheme not in ("http", "https") or not u.hostname or u.username or re.search(r"\s", adres):
        raise BladJellyfin("Podaj adres serwera, np. http://127.0.0.1:8096")
    # adres skopiowany z przeglądarki kończy się na /web/#/home
    return f"{u.scheme}://{u.netloc}{re.sub(r'/web(/.*)?$', '', u.path).rstrip('/')}"


def polacz(adres, klucz):
    """Sprawdza adres i klucz. -> dane do zapisania"""
    if not re.fullmatch(r"[0-9A-Za-z_-]{16,128}", klucz):
        raise BladJellyfin("To nie wygląda na klucz API Jellyfina.")
    url = popraw_adres(adres)
    koniec, info = otworz({"url": url}, "/System/Info/Public")
    if not isinstance(info, dict) or not info.get("Version"):
        raise BladJellyfin("Pod tym adresem nie ma Jellyfina.")
    nowy = koniec.split("/System/Info/Public")[0]       # np. serwer przekierował z http na https
    if urllib.parse.urlsplit(nowy).hostname != urllib.parse.urlsplit(url).hostname:
        raise BladJellyfin("Ten adres przekierowuje na inny serwer. Wpisz adres docelowy.")
    dane = {"url": nowy, "klucz": klucz}
    foldery(dane)       # wymaga ważnego klucza
    return dane


def foldery(dane):
    """-> {"movie": [foldery z filmami], "series": [foldery z serialami]}, tak jak widzi je serwer"""
    wynik = {"movie": [], "series": []}
    for b in otworz(dane, "/Library/VirtualFolders")[1] or []:
        typ = str(b.get("CollectionType") or "").lower()
        for rodzaj, pasuje in (("movie", ("movies", "", "mixed")), ("series", ("tvshows", "", "mixed"))):
            if typ in pasuje:
                wynik[rodzaj] += b.get("Locations") or []
    return wynik


def zapytaj(dane, **parametry):
    """Lista z biblioteki, zapamiętana na chwilę."""
    klucz = (dane["url"], dane["klucz"], tuple(sorted(parametry.items())))
    with ZAMEK:
        kiedy, wynik = WYNIKI.get(klucz, (0, None))
        if wynik is None or time.monotonic() - kiedy > PAMIEC:
            try:
                wynik = (otworz(dane, "/Items", {"Recursive": "true", "EnableImages": "false", "EnableTotalRecordCount": "false",
                                                 **parametry}, timeout=20)[1] or {}).get("Items") or []
            except BladJellyfin as e:       # wyłączony serwer nie może spowalniać każdego kliknięcia
                wynik = e
            WYNIKI[klucz] = (time.monotonic(), wynik)
        if isinstance(wynik, BladJellyfin):
            raise BladJellyfin(str(wynik))
        return wynik


def zapomnij():
    with ZAMEK:
        WYNIKI.clear()


def uprosc(tytul):
    t = re.sub(r"(?<=.)\s*\(\d{4}\).*$", "", str(tytul or ""))      # bez metadanych tytułem jest nazwa folderu z rokiem
    t = unicodedata.normalize("NFKD", t.lower().replace("ł", "l").replace("&", "and"))
    return "".join(z for z in t if z.isalnum())


def rok(x):
    m = re.match(r"\d{4}", str(x or ""))
    return int(m.group(0)) if m else None


def pasujace(dane, typ, co, **konto):
    """Pozycje z biblioteki, które są tym filmem albo serialem. co = {"id": imdb, "title", "year"}"""
    imdb, tytul, lata = str(co.get("id") or ""), uprosc(co.get("title")), rok(co.get("year"))
    wynik = []
    for x in zapytaj(dane, IncludeItemTypes="Series" if typ == "series" else "Movie", Fields="ProviderIds,OriginalTitle,Path", **konto):
        ma = next((str(v) for k, v in (x.get("ProviderIds") or {}).items() if k.lower() == "imdb" and v), "")
        if ma and imdb.startswith("tt"):
            if ma == imdb:
                wynik.append(x)
        # bez numeru IMDb zostaje tytuł i rok, bo sam tytuł mają też remaki
        elif tytul and tytul in (uprosc(x.get("Name")), uprosc(x.get("OriginalTitle"))):
            inny = x.get("ProductionYear")
            if lata and inny and abs(lata - inny) <= 1:
                wynik.append(x)
    return wynik


def te_same_sciezki(dane):
    """Czy serwer widzi pliki pod tymi samymi ścieżkami co ta aplikacja, więc można sprawdzić dysk zamiast mu wierzyć."""
    klucz = (dane["url"], dane["klucz"], "te same ścieżki")
    with ZAMEK:
        kiedy, wynik = WYNIKI.get(klucz, (0, None))
    if wynik is None or time.monotonic() - kiedy > PAMIEC:
        miejsca = sum(foldery(dane).values(), [])
        tutaj = urllib.parse.urlsplit(dane["url"]).hostname in ("127.0.0.1", "localhost", "::1")
        # E:\... z serwera na tym komputerze to nasza ścieżka także wtedy, gdy dysk jest odłączony
        wynik = any(os.path.isdir(m) for m in miejsca) or tutaj and any(os.path.splitdrive(m)[0] for m in miejsca)
        with ZAMEK:
            WYNIKI[klucz] = (time.monotonic(), wynik)
    return wynik


def ma_plik(dane, x):
    """Czy plik tej pozycji istnieje. Jellyfin trzyma wpisy po skasowanych plikach, np. nie czyści ich, gdy folder
    biblioteki jest pusty. Gdy serwer ma inne ścieżki (inny komputer, Docker), zostaje jego słowo."""
    if x.get("LocationType") == "Virtual":
        return False
    return not x.get("Path") or os.path.exists(x["Path"]) or not te_same_sciezki(dane)


def pliki_serialu(dane, serial):
    """Odcinki z biblioteki, które naprawdę mają plik"""
    return [x for s in pasujace(dane, "series", serial)
            for x in zapytaj(dane, ParentId=s["Id"], IncludeItemTypes="Episode", IsMissing="false", Fields="Path") if ma_plik(dane, x)]


def posiadane(dane, typ, co):
    """Czy ten film albo choć jeden odcinek serialu jest w bibliotece i na dysku"""
    return bool(pliki_serialu(dane, co)) if typ == "series" else any(ma_plik(dane, x) for x in pasujace(dane, typ, co))


def odcinki(dane, serial):
    """-> {(sezon, odcinek)}, które mają plik"""
    wynik = set()
    for x in pliki_serialu(dane, serial):
        sezon, nr = x.get("ParentIndexNumber"), x.get("IndexNumber")
        if sezon is not None and nr is not None:
            wynik |= {(sezon, n) for n in range(nr, max(nr, x.get("IndexNumberEnd") or nr) + 1)}
    return wynik


def konta(dane):
    """-> [{"id", "name"}], bez wyłączonych"""
    lista = [u for u in otworz(dane, "/Users")[1] or [] if not (u.get("Policy") or {}).get("IsDisabled")]
    return [{"id": u["Id"], "name": u.get("Name") or "?"} for u in lista]


def sciezka_id(p):
    return os.path.normcase(os.path.normpath(p))


def obejrzane(dane, konto, pliki):
    """Które z tych plików to konto obejrzało do końca. pliki = {ścieżka: {"kind", "id", "title", "year", "season", "episode", "added"}}
    -> {ścieżka: data ostatniego oglądania albo ""}. Ulubione, oglądane właśnie od nowa i pobrane ponownie po obejrzeniu
    się nie liczą."""
    filmy = zapytaj(dane, userId=konto, IncludeItemTypes="Movie", Fields="ProviderIds,OriginalTitle,Path")
    odc = zapytaj(dane, userId=konto, IncludeItemTypes="Episode", IsMissing="false", Fields="Path")
    seriale = zapytaj(dane, userId=konto, IncludeItemTypes="Series", Fields="ProviderIds,OriginalTitle,Path")
    lubiane = {s["Id"] for s in seriale if (s.get("UserData") or {}).get("IsFavorite")}
    po_sciezce = {sciezka_id(x["Path"]): x for x in filmy + odc if x.get("Path")}
    po_numerze = {}
    for x in odc:
        nr = x.get("IndexNumber")
        if nr is not None and x.get("LocationType") != "Virtual":
            for n in range(nr, max(nr, x.get("IndexNumberEnd") or nr) + 1):
                po_numerze.setdefault((x.get("SeriesId"), x.get("ParentIndexNumber"), n), []).append(x)

    def widziane(x):
        u = x.get("UserData") or {}
        return bool(u.get("Played")) and not u.get("PlaybackPositionTicks") and not u.get("IsFavorite") and x.get("SeriesId") not in lubiane

    wynik, znane = {}, {}
    for p, w in pliki.items():
        x = po_sciezce.get(sciezka_id(p))
        if x:
            trafione = [x]
        else:       # serwer na innym komputerze albo w Dockerze widzi te pliki pod inną ścieżką
            k = (w["kind"], w["id"], w["title"], w["year"])
            if k not in znane:
                znane[k] = pasujace(dane, w["kind"], w, userId=konto)
            trafione = znane[k]
            if w["kind"] == "series":
                trafione = [o for s in trafione for o in po_numerze.get((s["Id"], w["season"], w["episode"]), [])]
        if trafione and all(widziane(x) for x in trafione):
            kiedy = max(str(x["UserData"].get("LastPlayedDate") or "")[:19] for x in trafione)      # czas UTC
            if not kiedy or kiedy >= time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(w["added"])):
                wynik[p] = kiedy[:10]
    return wynik


def zaznacz(dane, konto, w):
    """Oznacza film albo odcinek jako obejrzany na tym koncie, a z „cofnij” zdejmuje oznaczenie. w = {"kind", "path", "id", "title", "year", "miejsca": [(sezon, odcinek)], "at"}
    -> czy coś się zmieniło; czego nie ma w bibliotece Jellyfina, tego nie da się oznaczyć"""
    typ = "Episode" if w["kind"] == "series" else "Movie"
    x = next((x for x in zapytaj(dane, userId=konto, IncludeItemTypes=typ, Fields="Path") if x.get("Path") and sciezka_id(x["Path"]) == sciezka_id(w["path"])), None)
    trafione = [x] if x else pasujace(dane, w["kind"], w, userId=konto)
    if not x and typ == "Episode":      # serwer na innym komputerze widzi ten plik pod inną ścieżką
        odc = [o for s in trafione for o in zapytaj(dane, userId=konto, ParentId=s["Id"], IncludeItemTypes="Episode", IsMissing="false")]
        for sezon, nr in w["miejsca"]:
            trafione = [o for o in odc if nr is not None and o.get("ParentIndexNumber") == sezon and o.get("IndexNumber") is not None
                        and o["IndexNumber"] <= nr <= (o.get("IndexNumberEnd") or o["IndexNumber"])]
            if trafione:
                break
    cofnij = bool(w.get("cofnij"))
    nowe = [o for o in trafione if bool((o.get("UserData") or {}).get("Played")) == cofnij]
    for o in nowe:
        kiedy = {} if cofnij else {"datePlayed": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(w["at"]))}
        metoda = "DELETE" if cofnij else "POST"
        try:
            otworz(dane, f"/UserPlayedItems/{o['Id']}", {"userId": konto, **kiedy}, metoda=metoda)
        except BladJellyfin as e:
            if e.kod not in (404, 405):
                raise
            otworz(dane, f"/Users/{konto}/PlayedItems/{o['Id']}", kiedy, metoda=metoda)      # Jellyfin starszy niż 10.9
    if nowe:
        zapomnij()
    return bool(nowe)


def widziane(dane, konto):
    """Wszystko, co to konto obejrzało. -> [(rodzaj, numer IMDb albo "anilist:…", sezon, odcinek)]"""
    def numer(x):
        n = {k.lower(): str(v) for k, v in (x.get("ProviderIds") or {}).items() if v}
        return n.get("imdb") or (f"anilist:{n['anilist']}" if n.get("anilist", "").isdigit() else "")

    seriale = {x["Id"]: numer(x) for x in zapytaj(dane, userId=konto, IncludeItemTypes="Series", Fields="ProviderIds")}
    wynik = [("movie", numer(x), None, None) for x in zapytaj(dane, userId=konto, IncludeItemTypes="Movie", Fields="ProviderIds", IsPlayed="true")]
    for x in zapytaj(dane, userId=konto, IncludeItemTypes="Episode", IsPlayed="true"):
        nr, sezon = x.get("IndexNumber"), x.get("ParentIndexNumber")
        if nr is not None and sezon is not None:
            wynik += [("series", seriale.get(x.get("SeriesId"), ""), sezon, n) for n in range(nr, max(nr, x.get("IndexNumberEnd") or nr) + 1)]
    return [w for w in wynik if w[1]]


def obejrzenia(dane, konto):
    """Każdy film i odcinek osobno, także nieobejrzane, żeby było widać cofnięte oznaczenie.
    -> [{"kind", "id", "name", "year", "season", "episode", "minutes", "last": data UTC, "played"}]"""
    def wspolne(x, z):
        n = {k.lower(): str(v) for k, v in (z.get("ProviderIds") or {}).items() if v}
        u = x.get("UserData") or {}
        return {"id": n.get("imdb") or (f"anilist:{n['anilist']}" if n.get("anilist", "").isdigit() else ""), "name": z.get("Name") or "?",
                "year": str(z.get("ProductionYear") or ""), "season": None, "episode": None, "minutes": (x.get("RunTimeTicks") or 0) / 6e8,
                "last": str(u.get("LastPlayedDate") or "")[:19], "played": bool(u.get("Played"))}

    wynik = [{**wspolne(x, x), "kind": "movie"} for x in zapytaj(dane, userId=konto, IncludeItemTypes="Movie", Fields="ProviderIds,OriginalTitle,Path")]
    seriale = {x["Id"]: x for x in zapytaj(dane, userId=konto, IncludeItemTypes="Series", Fields="ProviderIds,OriginalTitle,Path")}
    for x in zapytaj(dane, userId=konto, IncludeItemTypes="Episode", IsMissing="false", Fields="Path"):
        s, nr, sezon = seriale.get(x.get("SeriesId")), x.get("IndexNumber"), x.get("ParentIndexNumber")
        if s and nr is not None and sezon is not None:
            numery = range(nr, max(nr, x.get("IndexNumberEnd") or nr) + 1)
            w = wspolne(x, s)
            wynik += [{**w, "kind": "series", "season": sezon, "episode": n, "minutes": w["minutes"] / len(numery)} for n in numery]
    return wynik


def historia(dane, konto):
    """Obejrzane filmy i seriale z nazwami i datami. -> [{"id", "kind", "name", "year", "poster", "last", "episodes": {(sezon, odcinek)}}]"""
    def wpis(x, kind):
        n = {k.lower(): str(v) for k, v in (x.get("ProviderIds") or {}).items() if v}
        return {"id": n.get("imdb") or (f"anilist:{n['anilist']}" if n.get("anilist", "").isdigit() else ""), "kind": kind,
                "name": x.get("Name") or "?", "year": str(x.get("ProductionYear") or ""), "poster": "", "last": kiedy(x), "episodes": set()}

    def kiedy(x):
        return str((x.get("UserData") or {}).get("LastPlayedDate") or "")[:19]

    wynik = [wpis(x, "movie") for x in zapytaj(dane, userId=konto, IncludeItemTypes="Movie", Fields="ProviderIds", IsPlayed="true")]
    seriale = {x["Id"]: {**wpis(x, "series"), "last": ""} for x in zapytaj(dane, userId=konto, IncludeItemTypes="Series", Fields="ProviderIds")}
    for x in zapytaj(dane, userId=konto, IncludeItemTypes="Episode", IsPlayed="true"):
        s, nr, sezon = seriale.get(x.get("SeriesId")), x.get("IndexNumber"), x.get("ParentIndexNumber")
        if s and nr is not None and sezon is not None:
            s["episodes"] |= {(sezon, n) for n in range(nr, max(nr, x.get("IndexNumberEnd") or nr) + 1)}
            s["last"] = max(s["last"], kiedy(x))
    return wynik + [s for s in seriale.values() if s["episodes"]]


def wewnatrz(sciezka, folder):
    a, b = (os.path.normcase(os.path.normpath(x)) for x in (sciezka, folder))
    return a == b or a.startswith(b.rstrip(os.sep) + os.sep)


def folder_serialu(dane, folder, serial):
    """Nazwa folderu, w którym biblioteka już trzyma ten serial, żeby nie powstał drugi obok."""
    for s in pasujace(dane, "series", serial):
        p = str(s.get("Path") or "")
        if p and os.path.isdir(p) and wewnatrz(p, folder) and wewnatrz(folder, os.path.dirname(p)):
            return os.path.basename(os.path.normpath(p))
    return ""


def odswiez(dane, plik, rodzaj="Created"):
    """Mówi serwerowi o nowym albo usuniętym pliku. -> krótki opis dla użytkownika"""
    miejsca = sum(foldery(dane).values(), [])
    if any(wewnatrz(plik, m) for m in miejsca):
        otworz(dane, "/Library/Media/Updated", tresc={"Updates": [{"Path": os.path.normpath(plik), "UpdateType": rodzaj}]})
        opis = "za chwilę będzie w Jellyfin"
    elif any(os.path.isdir(m) for m in miejsca):
        return "folder jest poza biblioteką Jellyfin"
    else:       # serwer na innym komputerze widzi te pliki pod inną ścieżką, więc szuka ich sam
        otworz(dane, "/Library/Refresh", metoda="POST")
        opis = "Jellyfin przegląda bibliotekę"
    zapomnij()
    return opis


def zrzuty(dane, folder, plik, rodzaj, dodaj):
    """Folder ze zrzutami jako biblioteka zdjęć i wiadomość o nowym albo usuniętym pliku. dodaj = wolno założyć bibliotekę.
    -> czy serwer ma ten folder; gdy działa gdzie indziej i go nie widzi, nic nie robimy"""
    nazwa = "Zrzuty ekranu"
    if not te_same_sciezki(dane):
        return False
    folder, biblioteki = os.path.normpath(folder), otworz(dane, "/Library/VirtualFolders")[1] or []
    if not any(wewnatrz(folder, m) for b in biblioteki for m in b.get("Locations") or []):
        if not dodaj:
            return False
        if any(b.get("Name") == nazwa for b in biblioteki):     # zmieniono folder w ustawieniach
            otworz(dane, "/Library/VirtualFolders/Paths", {"refreshLibrary": "true"}, {"Name": nazwa, "PathInfo": {"Path": folder}}, timeout=60)
        else:
            otworz(dane, "/Library/VirtualFolders", {"name": nazwa, "collectionType": "homevideos", "refreshLibrary": "true"},
                   {"LibraryOptions": {"EnablePhotos": True, "EnableRealtimeMonitor": True, "PathInfos": [{"Path": folder}]}}, timeout=60)
    otworz(dane, "/Library/Media/Updated", tresc={"Updates": [{"Path": os.path.normpath(plik), "UpdateType": rodzaj}]})
    return True
