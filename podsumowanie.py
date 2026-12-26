"""Podsumowanie roku: ile godzin, jakie gatunki i które tytuły.

Żadne źródło nie pamięta wszystkiego: Jellyfin gubi oglądanie razem ze skasowanym plikiem, Stremio zna datę tylko ostatniego odcinka,
a odtwarzacz Kinomatu nie zna plików, których już nie ma. Dlatego każde obejrzenie trafia do własnego dziennika i w nim zostaje.
"""
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import anime
import biblioteka
import historia
import jellyfin
import postep
from biblioteka import NUMER

LOCK = threading.RLock()
STAN = {"plik": None, "opisy": False, "anilist": 0.0, "czyta": False, "blad": ""}
# obejrzane: „rodzaj|tytuł|sezon|odcinek” -> {"min": minuty, "kto": {konto: {rok: data}}}; bez daty = obejrzane nie wiadomo kiedy
# Data ma tyle znaków, ile naprawdę wiadomo: sam rok, dzień albo dzień z godziną. Zawsze czas miejscowy.
DZIENNIK = {"obejrzane": {}, "tytuly": {}, "czytane": {}}
PROBY = {}          # tytuł -> kiedy ostatnio nie udało się pobrać opisu
HURT_ODSTEP = 60    # sekundy; trzy odcinki co chwilę to kliknięcie „oznacz jako obejrzane”, a nie oglądanie


def otworz(plik):
    with LOCK:
        STAN["plik"] = Path(plik)
        for v in DZIENNIK.values():
            v.clear()
        try:
            d = json.loads(STAN["plik"].read_text("utf-8"))
            for k, v in DZIENNIK.items():
                v.update(d.get(k) or {})
        except (OSError, ValueError, AttributeError, TypeError):
            pass


def zapisz():
    with LOCK:
        STAN["plik"].parent.mkdir(parents=True, exist_ok=True)
        tmp = STAN["plik"].with_suffix(".tmp")
        tmp.write_text(json.dumps(DZIENNIK, ensure_ascii=False), "utf-8")
        os.replace(tmp, STAN["plik"])


# ---------- zapisywanie ----------
def miejscowy(utc):
    """„2026-05-03T20:10:00” w UTC -> to samo w czasie miejscowym"""
    try:
        return datetime.fromisoformat(str(utc)[:19]).replace(tzinfo=timezone.utc).astimezone().strftime("%Y-%m-%dT%H:%M:%S")
    except (ValueError, OSError, OverflowError):
        return ""


def tytul(vid, name, year):
    return vid if NUMER.fullmatch(vid or "") else f"t:{jellyfin.uprosc(name)}:{jellyfin.rok(year) or ''}"


def poznaj(tid, name, year="", poster=""):
    t = DZIENNIK["tytuly"].setdefault(tid, {"name": name, "year": str(year or ""), "poster": poster or ""})
    if poster and not t["poster"]:
        t["poster"] = poster


def dopisz(konto, kind, tid, sezon, odcinek, kiedy, minuty=0):
    """-> czy coś się zmieniło. W danym roku zostaje pierwsza znana data, chyba że nowa jest dokładniejsza."""
    k = f"{kind}|{tid}|{sezon if kind == 'series' else ''}|{odcinek if kind == 'series' else ''}"
    w = DZIENNIK["obejrzane"].get(k)
    zmiana = w is None or konto not in w["kto"]
    w = DZIENNIK["obejrzane"].setdefault(k, {"min": 0, "kto": {}})
    daty = w["kto"].setdefault(konto, {})
    if kiedy and len(daty.get(kiedy[:4], "")) < len(kiedy):
        daty[kiedy[:4]] = kiedy
        zmiana = True
    if not w["min"] and 1 <= (minuty or 0) <= 900:
        w["min"] = round(minuty, 1)
        zmiana = True
    return zmiana


def z_kinomatu(n, dur, kiedy=None, zapis=True):
    """n = odtwarzacz.nazwa(...), dur w sekundach. Wołane po każdym obejrzanym do końca filmie albo odcinku."""
    if not n or n["kind"] == "series" and None in (n["season"], n["episode"]):
        return
    with LOCK:
        tid = tytul(n["id"], n["name"], n.get("year"))
        poznaj(tid, n["name"], n.get("year"), n.get("poster"))
        kiedy = time.time() if kiedy is None else kiedy
        data = datetime.fromtimestamp(kiedy).strftime("%Y-%m-%dT%H:%M:%S") if kiedy else ""
        if dopisz("Kinomat", n["kind"], tid, n["season"], n["episode"], data, dur / 60) and zapis:
            zapisz()


def cofnij(n):
    """Zdjęto oznaczenie „obejrzane”. Znika tylko świeży wpis, bo starszy to prawdziwe oglądanie, a nie pomyłka."""
    if not n or n["kind"] == "series" and None in (n["season"], n["episode"]):
        return
    with LOCK:
        serial = n["kind"] == "series"
        w = DZIENNIK["obejrzane"].get(f"{n['kind']}|{tytul(n['id'], n['name'], n.get('year'))}|{n['season'] if serial else ''}|{n['episode'] if serial else ''}")
        daty = (w or {"kto": {}})["kto"].get("Kinomat")
        if daty is None:
            return
        granica = datetime.fromtimestamp(time.time() - 86400).strftime("%Y-%m-%dT%H:%M:%S")
        for rok in [r for r, d in daty.items() if d > granica]:
            del daty[rok]
        if not daty:
            del w["kto"]["Kinomat"]
        zapisz()


def z_jellyfina(dane, konto):
    lista = jellyfin.obejrzenia(dane, konto)
    kto, zmiana = f"Jellyfin:{konto}", False
    with LOCK:
        for x in lista:
            vid, sezon, nr = x["id"], x["season"], x["episode"]
            if vid.startswith("anilist:"):
                imdb, kitsu, s, od = (anime.mapa().get(int(vid[8:])) or ["", 0, 1, 0])[:4]
                if imdb and x["kind"] == "series" and sezon == 1:
                    sezon, nr = s, nr + od
                vid = imdb or (f"kitsu:{kitsu}" if kitsu else "")
            tid = tytul(vid, x["name"], x["year"])
            if x["played"]:
                poznaj(tid, x["name"], x["year"])
                zmiana |= dopisz(kto, x["kind"], tid, sezon, nr, miejscowy(x["last"]) if x["last"] else "", x["minutes"])
            elif not x["last"]:     # cofnięte „obejrzane”; oglądanie od nowa też gasi znacznik, ale zostawia datę
                w = DZIENNIK["obejrzane"].get(f"{x['kind']}|{tid}|{'' if sezon is None else sezon}|{'' if nr is None else nr}")
                if w and w["kto"].pop(kto, None) is not None:
                    zmiana = True
        if zmiana:
            zapisz()


def ze_stremio(konto):
    """-> funkcja dla historia.ze_stremio: dostaje pozycję z biblioteki Stremio i jej obejrzane odcinki.
    Stremio zna tylko datę ostatniego odcinka. Pozostałe mają pewny rok, gdy serial dodano (albo odcinek wyszedł) w tym samym roku.
    Od drugiego odczytu wiadomo więcej: to, czego wcześniej nie było, obejrzano między odczytami."""
    kto = f"Stremio:{konto}"

    def notuj(x, odcinki):
        vid, stan = str(x.get("_id") or ""), x.get("state") or {}
        ostatnio = miejscowy(stan["lastWatched"]) if stan.get("lastWatched") else ""
        minuty = stan.get("duration")
        minuty = minuty / 60000 if isinstance(minuty, (int, float)) else 0
        tid, nazwa = tytul(vid, x.get("name"), ""), str(x.get("name") or "?")
        with LOCK:
            poznaj(tid, nazwa, "", biblioteka.adres(x.get("poster")))
            if x["type"] == "movie":
                return dopisz(kto, "movie", tid, None, None, ostatnio, minuty)
            lista = postep.LISTY.get(vid, (0, []))[1]
            wyszly = {(int(o["season"]), int(o["episode"])): (o["released"] or "", o["id"]) for o in lista}
            czytane = DZIENNIK["czytane"].get(f"{kto}|{vid}", "")
            znane = {k for k in odcinki if kto in (DZIENNIK["obejrzane"].get(f"series|{tid}|{k[0]}|{k[1]}") or {"kto": ()})["kto"]}
            nowe, zmiana = odcinki - znane, False
            for s, e in odcinki:
                wyszedl, wideo = wyszly.get((s, e), ("", ""))
                kiedy = ""
                if wideo and wideo == stan.get("video_id"):
                    kiedy = ostatnio
                elif czytane and (s, e) in nowe:
                    if ostatnio > czytane:
                        kiedy = ostatnio if len(nowe) == 1 else ostatnio[:4] if czytane[:4] == ostatnio[:4] else ""
                elif not czytane and ostatnio:
                    od = max(str(x.get("_ctime") or "")[:4], wyszedl[:4])
                    kiedy = od if od == ostatnio[:4] else ""
                zmiana |= dopisz(kto, "series", tid, s, e, kiedy, minuty)
            if lista and (not czytane or nowe):     # bez listy odcinków odczyt jest niepełny i nie ma czego porównywać
                DZIENNIK["czytane"][f"{kto}|{vid}"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                zmiana = True
            return zmiana
    return notuj


def z_anilist(nazwa, token=""):
    """Aktywność z AniList: „obejrzano odcinek 3 - 5” z datą. To, co wpisała tam sama aplikacja, już znamy z dokładniejszą datą."""
    uid = postep.konto_anilist(token)["id"] if token else (anime.pytaj("query($n: String) { User(name: $n) { id } }", n=nazwa).get("User") or {}).get("id")
    if not uid:
        raise anime.BladAnime(f"AniList nie pokazuje konta „{nazwa}”.")
    kto, mapa = f"AniList:{nazwa}", anime.mapa()
    teraz = int(time.time())
    od = DZIENNIK["czytane"].get(kto) or int(datetime(date.today().year - 1, 1, 1).timestamp())
    for strona in range(1, 101):
        p = anime.pytaj("query($u: Int, $a: Int, $p: Int) { Page(page: $p, perPage: 50) { pageInfo { hasNextPage } activities(userId: $u, type: ANIME_LIST, "
                        "createdAt_greater: $a, sort: ID) { ... on ListActivity { status progress createdAt media { id format duration episodes "
                        "title { english romaji } } } } } }", token=token, u=uid, a=od, p=strona).get("Page") or {}
        with LOCK:
            for a in p.get("activities") or []:
                m = a.get("media") or {}
                wpis = mapa.get(m.get("id"))
                if not wpis or a.get("status") not in ("watched episode", "rewatched episode", "completed"):
                    continue
                imdb, kitsu, sezon, przes, rodzaj = wpis
                nr = [int(x) for x in re.findall(r"\d+", str(a.get("progress") or ""))] or [m.get("episodes") or 0]
                # trzydzieści odcinków w jednym wpisie to przepisywanie starej listy, a nie oglądanie
                if a["status"] != "completed" and nr[-1] <= postep.ZAPISANE.get(f"anilist:{nazwa}:{m['id']}", 0) or nr[-1] - nr[0] >= 30:
                    continue
                if a["status"] == "completed" and postep.ZAPISANE.get(f"anilist:{nazwa}:{m['id']}"):
                    continue
                tid = imdb or (f"kitsu:{kitsu}" if kitsu else "")
                kiedy = datetime.fromtimestamp(a["createdAt"]).strftime("%Y-%m-%dT%H:%M:%S")
                t = m.get("title") or {}
                if rodzaj == "MOVIE" and tid:
                    poznaj(tid, t.get("english") or t.get("romaji") or "?")
                    dopisz(kto, "movie", tid, None, None, kiedy, m.get("duration"))
                elif rodzaj in anime.CIAGLE and tid and nr[-1]:
                    poznaj(tid, t.get("english") or t.get("romaji") or "?")
                    for n in range(nr[0], nr[-1] + 1):      # kilka odcinków w jednym wpisie: dzień pewny, godzina nie
                        dopisz(kto, "series", tid, sezon if imdb else 1, n + (przes if imdb else 0), kiedy if nr[0] == nr[-1] else kiedy[:10], m.get("duration"))
        if not (p.get("pageInfo") or {}).get("hasNextPage"):
            break
        time.sleep(postep.PRZERWA)
    with LOCK:
        DZIENNIK["czytane"][kto] = teraz - 3 * 86400       # AniList dopisuje kolejne odcinki do świeżych wpisów
        zapisz()


def odswiez_anilist(nazwa, token=""):
    """W tle, najwyżej raz na godzinę."""
    with LOCK:
        if STAN["czyta"] or not nazwa or 0 <= time.time() - STAN["anilist"] < 3600:
            return
        STAN.update(czyta=True, blad="")

    def czytaj():
        try:
            z_anilist(nazwa, token)
        except anime.BladAnime as e:
            STAN["blad"] = str(e)
        except Exception as e:
            print("Podsumowanie, AniList:", repr(e))
            STAN["blad"] = "Nie udało się odczytać aktywności z AniList."
        finally:
            STAN.update(czyta=False, anilist=time.time())
    threading.Thread(target=czytaj, daemon=True).start()


# ---------- opisy tytułów ----------
def minuty_z(opis):
    g, m = re.search(r"(\d+)\s*h", opis or ""), re.search(r"(\d+)\s*m", opis or "")
    return (int(g[1]) * 60 if g else 0) + (int(m[1]) if m else 0) or int((re.search(r"\d+", opis or "") or ["0"])[0])


def opis(tid):
    """Gatunki, czas trwania i plakat tytułu: z biblioteki albo z tego, co zapamiętano. Bez sieci."""
    with biblioteka.LOCK:
        o = biblioteka.DANE["opisy"].get(tid) if "opisy" in biblioteka.DANE else None
    t = DZIENNIK["tytuly"].get(tid) or {"name": "?", "year": "", "poster": ""}
    if o and o.get("name"):
        return {**skrot(o), "poster": o.get("poster") or t["poster"], "gotowe": True}
    return {"genres": [], "runtime": 0, "rating": "", "director": [], **t, "gotowe": bool(t.get("czas"))}


def skrot(o):
    return {"name": o["name"], "year": str(o.get("year") or "")[:4], "poster": o.get("poster") or "", "genres": o.get("genres") or [],
            "runtime": minuty_z(o.get("runtime")), "rating": o.get("rating") or "", "director": (o.get("director") or [])[:3]}


def uzupelnij(brak):
    """brak = [(rodzaj, tytuł)]. Pobiera opisy w tle, a tytułom bez numeru szuka numeru."""
    brak = [b for b in brak if time.time() - PROBY.get(b[1], 0) > 3600]
    with LOCK:
        if STAN["opisy"] or not brak:
            return
        STAN["opisy"] = True

    def jeden(b):
        kind, tid = b
        PROBY[tid] = time.time()
        try:
            t = DZIENNIK["tytuly"].get(tid) or {}
            vid = tid if NUMER.fullmatch(tid) else biblioteka.szukaj_numeru(kind, t.get("name", ""), str(t.get("year") or "")[:4])[0]
            o = biblioteka.pobierz_opis(kind, vid) if vid else None
        except (OSError, ValueError, KeyError, anime.BladAnime):
            return
        with LOCK:
            if o:
                nowy = skrot(o)
                nowy["poster"] = nowy["poster"] or t.get("poster", "")
                DZIENNIK["tytuly"][vid] = {**nowy, "czas": time.time()}
            if vid != tid:
                DZIENNIK["tytuly"][tid] = {**t, "id": vid, "czas": time.time()}

    def pobieraj():
        try:
            with ThreadPoolExecutor(8) as ex:
                list(ex.map(jeden, brak))
            zapisz()
        finally:
            STAN["opisy"] = False
    threading.Thread(target=pobieraj, daemon=True).start()


# ---------- liczenie ----------
def zbierz(konta):
    """Dziennik w numeracji głównych tytułów, tylko z podłączonych kont. -> {(rodzaj, tytuł, sezon, odcinek): {"min", "kto"}}"""
    out = {}
    with LOCK:
        for k, w in DZIENNIK["obejrzane"].items():
            kto = {a: d for a, d in w["kto"].items() if a in konta}
            if not kto:
                continue
            kind, tid, s, e = k.split("|")
            tid = (DZIENNIK["tytuly"].get(tid) or {}).get("id") or tid
            if kind == "series":
                tid, s, e = anime.w_serialu(tid, int(s), int(e))
            x = out.setdefault((kind, tid, s, e), {"min": 0, "kto": {}})
            x["min"] = x["min"] or w["min"]
            for a, d in kto.items():
                x["kto"][a] = {**d, **x["kto"].get(a, {})}
    # długie serie AniList liczy jednym ciągiem, a katalog dzieli na sezony: ten sam odcinek miałby dwa numery
    dzielone = {t for (kind, t, s, _), x in out.items() if kind == "series" and s > 1 and any(not a.startswith("AniList") for a in x["kto"])}
    dzielone = {t for t in dzielone if t.startswith("tt") and len({v[2] for v in list(anime.MAPA.values()) if v[0] == t and v[4] == "TV"}) == 1}
    for k in list(out):
        kto = out[k]["kto"]
        ani = [a for a in kto if a.startswith("AniList")]
        # data z AniList to często dzień uzupełniania listy, więc ustępuje każdemu innemu źródłu
        if ani and (len(ani) < len(kto) or k[0] == "series" and k[1] in dzielone):
            for a in ani:
                del kto[a]
            if not kto:
                del out[k]
    return out


def hurtem(wszystko):
    """Klucze oznaczone hurtem w danym koncie: co najmniej trzy odcinki tytułu w odstępach krótszych niż minuta. -> {(klucz, konto, rok)}"""
    grupy, out = {}, set()
    for k, x in wszystko.items():
        for a, daty in x["kto"].items():
            for rok, d in daty.items():
                if len(d) == 19:
                    grupy.setdefault((a, k[1] if k[0] == "series" else ""), []).append((datetime.fromisoformat(d), k, rok))
    for (a, _), l in grupy.items():
        l.sort(key=lambda x: x[0])
        ciag = []
        for x in [*l, None]:
            if ciag and (x is None or (x[0] - ciag[-1][0]).total_seconds() > HURT_ODSTEP):
                if len(ciag) >= 3:
                    out |= {(k, a, rok) for _, k, rok in ciag}
                ciag = []
            ciag.append(x)
    return out


def policz(konta, rok=0, z_hurtem=False):
    wszystko = zbierz(konta)
    hurt = hurtem(wszystko)
    lata, pominiete, wpisy = {}, 0, []
    for k, x in wszystko.items():
        po_latach = {}
        for a, daty in x["kto"].items():
            for r, d in daty.items():
                po_latach.setdefault(int(r), []).append((d, (k, a, r) in hurt))
        for r, daty in po_latach.items():
            pewne = [d for d, h in daty if not h]
            lata[r] = lata.get(r, 0) + bool(pewne or z_hurtem)
            if r == rok or not rok:
                if pewne:
                    wpisy.append((r, k, x, min(pewne, key=lambda d: (-len(d), d))))
                else:
                    wpisy.append((r, k, x, None))
    dzis = date.today()
    lata = sorted((r for r, n in lata.items() if 1990 < r <= dzis.year), reverse=True)
    rok = rok or (lata[0] if lata else dzis.year)
    tytuly, brak = {}, set()
    minuty = filmy = odcinki = anime_min = noc = z_godzina = bez_dnia = 0
    miesiace, dni, gatunki = [0] * 12, {}, {}
    for r, (kind, tid, s, e), x, d in wpisy:
        if r != rok:
            continue
        if d is None:
            pominiete += 1
            if not z_hurtem:
                continue
            d = str(rok)
        o = tytuly.get((kind, tid))
        if o is None:
            o = tytuly[kind, tid] = {**opis(tid), "kind": kind, "id": tid if NUMER.fullmatch(tid) else "", "minutes": 0, "episodes": 0}
            o["anime"] = anime.to_anime(tid, o["genres"])
            if not o["gotowe"]:
                brak.add((kind, tid))
        m = x["min"] or o["runtime"]
        minuty += m
        o["minutes"] += m
        if kind == "movie":
            filmy += 1
        else:
            odcinki += 1
            o["episodes"] += 1
        if o["anime"]:
            anime_min += m
        if len(d) > 4:
            miesiace[int(d[5:7]) - 1] += m
        else:
            bez_dnia += 1
        if len(d) == 19:
            t = datetime.fromisoformat(d)
            z_godzina += 1
            noc += t.hour >= 23 or t.hour < 4
            q = dni.setdefault((t - timedelta(hours=4)).date(), {"minutes": 0, "count": 0, "names": {}})     # seans po północy to wciąż ten sam wieczór
            q["minutes"] += m
            q["count"] += 1
            q["names"][o["name"]] = 1
    for o in tytuly.values():
        for g in {*o["genres"]} - {"Anime", "Animation" if o["anime"] else ""}:
            q = gatunki.setdefault(g, [0, 0])
            q[0] += o["minutes"]
            q[1] += 1
    seria, najdluzsza = [], []
    for d in sorted(dni):
        seria = seria + [d] if seria and d - seria[-1] == timedelta(days=1) else [d]
        najdluzsza = max(najdluzsza, seria, key=len)
    rekord = max(dni, key=lambda d: (dni[d]["minutes"], d), default=None)

    def pokaz(o):
        return {k: o[k] for k in ("id", "kind", "name", "year", "poster", "rating", "episodes")} | {"minutes": round(o["minutes"])}

    def ocena(o):
        try:
            return float(o["rating"])
        except ValueError:
            return 0.0
    seriale = sorted((o for o in tytuly.values() if o["kind"] == "series"), key=lambda o: (-o["minutes"], -o["episodes"], o["name"]))
    kino = sorted((o for o in tytuly.values() if o["kind"] == "movie"), key=lambda o: (-ocena(o), o["name"]))
    rezyserzy = {}
    for o in kino:
        for r in o["director"]:
            rezyserzy[r] = rezyserzy.get(r, 0) + 1
    rezyser = max(rezyserzy, key=lambda r: rezyserzy[r], default="")
    uzupelnij(brak)
    return {"year": rok, "years": lata, "today": dzis.isoformat() if rok == dzis.year else "", "minutes": round(minuty), "films": filmy, "episodes": odcinki,
            "shows": len(seriale), "anime": round(anime_min), "film_minutes": round(sum(o["minutes"] for o in kino)),
            "genres": [[g, round(m), n] for g, (m, n) in sorted(gatunki.items(), key=lambda x: (-x[1][0], x[0]))[:6]], "genre_count": len(gatunki),
            "series": [pokaz(o) for o in seriale[:5]], "movies": [pokaz(o) for o in kino[:12]],
            "director": [rezyser, rezyserzy[rezyser]] if rezyser and rezyserzy[rezyser] > 1 else None,
            "months": [round(m) for m in miesiace],
            "day": {"date": rekord.isoformat(), "minutes": round(dni[rekord]["minutes"]), "count": dni[rekord]["count"], "names": list(dni[rekord]["names"])[:3]} if rekord else None,
            "streak": {"days": len(najdluzsza), "from": najdluzsza[0].isoformat(), "to": najdluzsza[-1].isoformat()} if len(najdluzsza) > 2 else None,
            "night": round(100 * noc / z_godzina) if z_godzina >= 10 else None,
            "bulk": pominiete, "undated": bez_dnia, "waiting": len(brak) if STAN["opisy"] else 0,
            "busy": STAN["opisy"] or STAN["czyta"] or historia.STAN["trwa"], "error": STAN["blad"]}
