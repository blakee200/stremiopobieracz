"""Obejrzane anime: co widziano w Jellyfinie, Stremio i Kinomacie, zapisuje się na AniList. Jest tu też zapis do Stremio.

Zapis na AniList idzie tylko w górę: postęp nigdy nie maleje, a ukończonych i oglądanych od nowa wpisów nie ruszamy.
"""
import base64
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

import anime
import wydajnosc
from anime import BladAnime

STREMIO = os.environ.get("PICKER_STREMIO_API", "https://api.strem.io")
PRZERWA = float(os.environ.get("PICKER_POSTEP_PRZERWA", "2.2"))     # AniList przyjmuje ok. 30 zapytań na minutę
LOCK = threading.RLock()
STAN = {"plik": None}
ZAPISANE = {}       # „anilist:konto:numer” -> odcinek, który już zapisaliśmy; ręcznie cofnięty postęp nie wraca
WPISY = {}          # numer AniList -> (czas, wpis z liczbą odcinków)
LISTY = {}          # numer serialu -> (czas, odcinki z katalogu)
POLA = "id format episodes title { english romaji } nextAiringEpisode { episode }"


def otworz(plik):
    with LOCK:
        STAN["plik"] = Path(plik)
        ZAPISANE.clear()
        try:
            ZAPISANE.update({str(k): int(v) for k, v in json.loads(STAN["plik"].read_text("utf-8")).items()})
        except (OSError, ValueError, AttributeError, TypeError):
            pass


def zapamietaj(klucz, odcinek):
    with LOCK:
        ZAPISANE[klucz] = odcinek
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(ZAPISANE), "utf-8")
        os.replace(tmp, STAN["plik"])


# ---------- Stremio ----------
def stremio(metoda, **tresc):
    r = urllib.request.Request(f"{STREMIO}/api/{metoda}", json.dumps(tresc).encode(),
                               {"Content-Type": "application/json", "User-Agent": "StremioPicker"})
    try:
        with wydajnosc.siec("Konto Stremio"), urllib.request.urlopen(r, timeout=40) as o:
            d = json.loads(o.read(60_000_000).decode("utf-8"))
    except (OSError, ValueError):
        raise BladAnime("Stremio nie odpowiada. Spróbuj później.") from None
    if d.get("error") or d.get("result") is None:
        raise BladAnime("Stremio odrzuciło logowanie. Sprawdź e-mail i hasło." if metoda == "login"
                        else "Sesja Stremio wygasła. Zaloguj się ponownie w Ustawieniach, w „Obejrzane”.")
    return d["result"]


def zaloguj_stremio(email, haslo):
    """-> klucz sesji; samego hasła nigdzie nie zapisujemy"""
    d = stremio("login", email=email, password=haslo, facebook=False)
    if not d.get("authKey"):
        raise BladAnime("Stremio odrzuciło logowanie. Sprawdź e-mail i hasło.")
    return str(d["authKey"])


def w_kolejnosci(lista):
    """Odcinki tak, jak układa je Stremio w swoim zapisie."""
    return sorted(lista, key=lambda o: (o["season"], o["episode"], o["released"]))


def obejrzane_wideo(pole, kolejnosc):
    """Rozpakowuje zapis Stremio „{ostatnie obejrzane wideo}:{jego pozycja}:{bity}”. kolejnosc = numery wideo tak, jak układa je Stremio.
    -> lista numerów albo None, gdy zapisu nie da się odczytać"""
    try:
        kotwica, dlugosc, bity = str(pole).rsplit(":", 2)
        przesuniecie = int(dlugosc) - 1 - kolejnosc.index(kotwica)
        bajty = zlib.decompress(base64.b64decode(bity))
    except (ValueError, zlib.error):
        return None
    if przesuniecie < 0:        # lista odcinków się zmieniła i nie wiadomo, które bity są czyje
        return None
    return [v for i, v in enumerate(kolejnosc)
            if (i + przesuniecie) // 8 < len(bajty) and bajty[(i + przesuniecie) // 8] >> (i + przesuniecie) % 8 & 1]


def obejrzane_odcinki(vid, pole, odcinki):
    """-> {(sezon, odcinek)}. Gdy katalog nie zna serialu, zostaje chociaż ostatni obejrzany odcinek."""
    if not pole:
        return set()
    lista = w_kolejnosci(z_katalogu(vid, odcinki))
    if lista:
        sa = set(obejrzane_wideo(pole, [o["id"] for o in lista]) or [])
        return {(int(o["season"]), int(o["episode"])) for o in lista if o["id"] in sa}
    ostatni = re.match(r".+?:(\d+):(\d+):\d+:[^:]*$", str(pole))
    return {(int(ostatni[1]), int(ostatni[2]))} if ostatni else set()


def ze_stremio(klucz, odcinki):
    """-> [(rodzaj, numer, sezon, odcinek)] tylko dla anime"""
    znane = {v[0] for v in anime.mapa().values() if v[0]}
    wynik = []
    for x in stremio("datastoreGet", authKey=klucz, collection="libraryItem", ids=[], all=True):
        vid, stan = str(x.get("_id") or ""), x.get("state") or {}
        if vid not in znane and not anime.KITSU.fullmatch(vid):
            continue
        if x.get("type") == "movie":
            if stan.get("timesWatched") or stan.get("flaggedWatched"):
                wynik.append(("movie", vid, None, None))
        elif stan.get("watched"):
            wynik += [("series", vid, s, e) for s, e in obejrzane_odcinki(vid, stan["watched"], odcinki)]
    return wynik


def spakuj_wideo(obejrzane, kolejnosc):
    """Odwrotność obejrzane_wideo"""
    bity, ostatni = bytearray((len(kolejnosc) + 7) // 8), 0
    for i, v in enumerate(kolejnosc):
        if v in obejrzane:
            bity[i // 8] |= 1 << i % 8
            ostatni = i
    return f"{kolejnosc[ostatni]}:{ostatni + 1}:{base64.b64encode(zlib.compress(bytes(bity))).decode()}"


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(t))


def zapisz_stremio(klucz, w, odcinki):
    """Oznacza film albo odcinek jako obejrzany w Stremio, a z „cofnij” zdejmuje oznaczenie. w = {"kind", "id", "name", "season", "episode", "at"}, odcinki(numer) -> lista
    z katalogu Stremio. Zmieniamy tylko świeżo odczytany wpis, a resztę jego pól odsyłamy bez zmian. -> czy coś zapisano"""
    vid, serial, cofnij = w["id"], w["kind"] == "series", bool(w.get("cofnij"))
    if not re.fullmatch(r"tt\d+", vid):     # tytuły spoza Cinemeta mają w Stremio różne numery, zależnie od dodatku
        return False
    lista = w_kolejnosci(odcinki(vid)) if serial else []
    teraz = next((i for i, o in enumerate(lista) if (o["season"], o["episode"]) == (w["season"], w["episode"])), None)
    if serial and not lista:
        raise BladAnime("Katalog Stremio nie odpowiada. Spróbuję później.")
    if serial and teraz is None:
        return False
    x = next((x for x in stremio("datastoreGet", authKey=klucz, collection="libraryItem", ids=[vid], all=False) if x.get("_id") == vid), None)
    if not x and cofnij:
        return False
    if not x:       # tak samo zapisuje Stremio, gdy ogląda się coś spoza biblioteki: jest w historii, a do biblioteki nie trafia
        x = {"_id": vid, "name": w["name"], "type": w["kind"], "poster": f"https://images.metahub.space/poster/small/{vid}/img", "posterShape": "poster",
             "removed": True, "temp": True, "_ctime": iso(time.time()),
             "state": {"lastWatched": None, "timeWatched": 0, "timeOffset": 0, "overallTimeWatched": 0, "timesWatched": 0, "flaggedWatched": 0,
                       "duration": 0, "video_id": None, "watched": None, "noNotif": False},
             "behaviorHints": {"defaultVideoId": None if serial else vid, "featuredVideoId": None, "hasScheduledVideos": serial}}
    s = x["state"] = dict(x.get("state") or {})
    if serial:
        kolejnosc = [o["id"] for o in lista]
        juz = obejrzane_wideo(s["watched"], kolejnosc) if s.get("watched") else []
        if juz is None or (kolejnosc[teraz] in juz) != cofnij:      # nieczytelnej historii nie nadpisujemy, żeby jej nie skasować
            return False
        s["watched"] = spakuj_wideo({*juz} ^ {kolejnosc[teraz]}, kolejnosc)
        if not cofnij and s.get("video_id") == kolejnosc[teraz]:       # „Kontynuuj oglądanie” przechodzi na następny odcinek
            nast = next((o for o in lista[teraz + 1:] if w["season"] and o["released"] and o["released"] <= time.strftime("%Y-%m-%d")), None)
            s.update(timeOffset=1 if nast else 0, timeWatched=0, flaggedWatched=0, overallTimeWatched=(s.get("overallTimeWatched") or 0) + (s.get("timeWatched") or 0))
            if nast:
                s["video_id"] = nast["id"]
    else:
        if bool(s.get("timesWatched") or s.get("flaggedWatched")) != cofnij:
            return False
        s.update({"timesWatched": 0, "flaggedWatched": 0} if cofnij else {"timesWatched": 1, "timeOffset": 0})
    if not cofnij:
        s["lastWatched"] = max(str(s.get("lastWatched") or ""), iso(w["at"]))
    x["_mtime"] = iso(time.time())
    stremio("datastorePut", authKey=klucz, collection="libraryItem", changes=[x])
    return True


def z_katalogu(vid, odcinki):
    czas, lista = LISTY.get(vid, (0, []))
    if time.time() - czas > 6 * 3600:
        try:
            lista = odcinki(vid)
        except Exception:       # jeden serial bez odpowiedzi nie zatrzymuje reszty; spróbujemy następnym razem
            return lista
        LISTY[vid] = time.time(), lista
    return lista


# ---------- numeracja ----------
def wpisy(numery):
    """Liczba odcinków z AniList, po 50 naraz."""
    brak = [n for n in numery if time.time() - WPISY.get(n, (0,))[0] > 86400]
    for i in range(0, len(brak), 50):
        d = anime.pytaj("query($i: [Int]) { Page(perPage: 50) { media(id_in: $i, type: ANIME) { " + POLA + " } } }", i=brak[i:i + 50])
        for m in (d.get("Page") or {}).get("media") or []:
            WPISY[m["id"]] = time.time(), m
        if len(brak) > 50:
            time.sleep(PRZERWA)
    return {n: WPISY[n][1] for n in numery if n in WPISY}


def wyszlo(m):
    """Ile odcinków już wyszło; None = nie wiadomo"""
    nast = (m.get("nextAiringEpisode") or {}).get("episode")
    return nast - 1 if nast else m.get("episodes")


def na_postep(widziane, odcinki):
    """[(rodzaj, numer, sezon, odcinek)] -> {numer AniList: ostatni obejrzany odcinek}. Czego nie da się przypisać na pewno, pomijamy."""
    lista, po_imdb, po_kitsu = anime.mapa(), {}, {}
    for n, v in lista.items():
        if v[0]:
            po_imdb.setdefault(v[0], []).append((n, v))
        if v[1]:
            po_kitsu.setdefault(v[1], n)
    waga = {"TV": 0, "ONA": 1, "OVA": 2}
    trafienia, dlugie = {}, {}

    def dodaj(n, odcinek):
        trafienia.setdefault(n, set()).add(odcinek)

    for rodzaj, vid, sezon, nr in {*widziane}:
        if vid.startswith(("kitsu:", "anilist:")):
            n = int(vid.split(":")[1])
            n = po_kitsu.get(n) if vid[0] == "k" else n
            if n in lista and sezon in (None, 1):
                dodaj(n, nr or 1)
            continue
        # sezon spoza IMDb, dołączony do głównego tytułu przez anime.seria
        dolaczone = [(w[2], int(k[6:])) for k, w in list(anime.SERIE.items()) if w[0] == vid and w[1] == sezon and nr and w[2] < nr]
        if dolaczone:
            od, kitsu = max(dolaczone)
            if po_kitsu.get(kitsu) in lista:
                dodaj(po_kitsu[kitsu], nr - od)
            continue
        moje = po_imdb.get(vid, [])
        if rodzaj == "movie":
            filmy = [n for n, v in moje if v[4] == "MOVIE"]
            if len(filmy) == 1:
                dodaj(filmy[0], 1)
            continue
        if not sezon:           # odcinki specjalne każdy katalog numeruje inaczej
            continue
        serie = [(n, v) for n, v in moje if v[4] in waga]
        pasuja = [(v[3], -waga[v[4]], -n) for n, v in serie if v[2] == sezon and v[3] < nr]
        glowne = [n for n, v in serie if v[4] == "TV"]
        if len({v[2] for _, v in serie if v[4] == "TV"}) == 1 and len(glowne) == 1:
            dlugie.setdefault((vid, glowne[0]), set()).add((sezon, nr))
        elif pasuja:
            od, _, n = max(pasuja)
            dodaj(-n, nr - od)
    znane = wpisy({*trafienia, *(n for _, n in dlugie)})
    for (vid, n), pary in dlugie.items():
        ile = wyszlo(znane.get(n) or {})
        if all(s == 1 for s, _ in pary) and (not ile or max(e for _, e in pary) <= ile):
            for _, e in pary:
                dodaj(n, e)
            continue
        # serial podzielony na sezony tylko w katalogu: liczymy od początku, ale jedynie gdy zgadza się liczba odcinków
        dzis = time.strftime("%Y-%m-%d")
        kolejne = sorted((int(o["season"]), int(o["episode"])) for o in z_katalogu(vid, odcinki)
                         if int(o["season"]) > 0 and o["released"] and o["released"] <= dzis)
        if ile and len(kolejne) == ile:
            for i, para in enumerate(kolejne, 1):
                if para in pary:
                    dodaj(n, i)
    wynik = {}
    for n, numery in trafienia.items():
        m = znane.get(n)
        dobre = [e for e in numery if m and e <= (wyszlo(m) or 0)]
        if dobre and len(dobre) == len(numery):     # odcinek spoza zakresu znaczy, że numeracja się rozjechała
            wynik[n] = max(dobre)
    return wynik


# ---------- AniList ----------
def konto_anilist(token):
    v = anime.pytaj("query { Viewer { id name } }", token=token).get("Viewer")
    if not v:
        raise BladAnime("AniList odrzucił logowanie. Skopiuj cały kod jeszcze raz.")
    return v


def stan_anilist(token):
    """-> {numer AniList: (status, postęp)}"""
    d = anime.pytaj("query($n: Int) { MediaListCollection(userId: $n, type: ANIME) { lists { entries { mediaId status progress } } } }",
                    token=token, n=konto_anilist(token)["id"]).get("MediaListCollection")
    if d is None:       # bez pewnej odpowiedzi nie wolno niczego zapisać
        raise BladAnime("AniList nie pokazał Twojej listy. Spróbuję później.")
    return {e["mediaId"]: (e["status"], e["progress"] or 0) for l in d.get("lists") or [] for e in l.get("entries") or []}


def zapisz_anilist(token, m, odcinek, status):
    if not anime.pytaj("mutation($m: Int, $p: Int, $s: MediaListStatus) { SaveMediaListEntry(mediaId: $m, progress: $p, status: $s) { id } }",
                       token=token, m=m["id"], p=odcinek, s=status).get("SaveMediaListEntry"):
        raise BladAnime("AniList nie zapisał odcinka. Spróbuję później.")


def plan(konto, postepy, stan, swieze=False):
    """Co trzeba dopisać. swieze = obejrzane przed chwilą, więc liczy się nawet po ręcznym cofnięciu postępu. -> [{"id", "title", "from", "to", "status", "key"}]"""
    out = []
    for n, odcinek in postepy.items():
        m = WPISY[n][1]
        status, jest = stan.get(n, ("", 0))
        klucz = f"anilist:{konto}:{n}"
        if status in ("COMPLETED", "REPEATING") or odcinek <= max(jest, 0 if swieze else ZAPISANE.get(klucz, 0)):
            continue
        koniec = m.get("episodes") and odcinek >= m["episodes"]
        t = m.get("title") or {}
        out.append({"id": n, "title": t.get("english") or t.get("romaji") or "?", "from": jest, "to": odcinek, "key": klucz,
                    "status": "COMPLETED" if koniec else status if status in ("DROPPED", "PAUSED") else "CURRENT"})
    return sorted(out, key=lambda x: x["title"].casefold())
