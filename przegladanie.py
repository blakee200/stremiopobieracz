"""Przeglądanie nowych tytułów na ekranie „Szukaj”: rzędy jak w Stremio oraz filtry gatunku, lat i oceny.

Filmy i seriale są z katalogów Cinemeta (tych samych, co w Stremio), a anime z AniList. Cinemeta umie zawęzić listę
albo do gatunku, albo do jednego roku, nigdy do obu naraz. Dlatego przy wybranych latach bierzemy pełne listy
z każdego roku i resztę filtrujemy oraz sortujemy sami.
"""
import hashlib
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anime
import biblioteka
import plakaty

# wspólne dla całej aplikacji: nazwa z Cinemeta albo AniList -> polska
GATUNKI = {
    "Action": "Akcja", "Adventure": "Przygodowy", "Animation": "Animacja", "Anime": "Anime", "Biography": "Biograficzny",
    "Comedy": "Komedia", "Crime": "Kryminał", "Documentary": "Dokument", "Drama": "Dramat", "Ecchi": "Ecchi",
    "Family": "Familijny", "Fantasy": "Fantasy", "Film-Noir": "Film noir", "Game-Show": "Teleturniej", "History": "Historyczny",
    "Horror": "Horror", "Mahou Shoujo": "Magical girls", "Mecha": "Mecha", "Music": "Muzyczny", "Musical": "Musical",
    "Mystery": "Tajemnica", "News": "Wiadomości", "Psychological": "Psychologiczny", "Reality-TV": "Reality show",
    "Romance": "Romans", "Sci-Fi": "Science fiction", "Science Fiction": "Science fiction", "Short": "Krótkometrażowy",
    "Slice of Life": "Okruchy życia", "Sport": "Sportowy", "Sports": "Sportowy", "Supernatural": "Nadprzyrodzone",
    "Talk-Show": "Talk-show", "Thriller": "Thriller", "TV Movie": "Film telewizyjny", "War": "Wojenny", "Western": "Western"}
_FILMY = ("Action", "Adventure", "Animation", "Biography", "Comedy", "Crime", "Documentary", "Drama", "Family", "Fantasy", "History",
          "Horror", "Mystery", "Romance", "Sci-Fi", "Sport", "Thriller", "War", "Western")
DO_WYBORU = {
    "movie": _FILMY,
    "series": (*_FILMY, "Reality-TV", "Talk-Show", "Game-Show"),
    "anime": ("Action", "Adventure", "Comedy", "Drama", "Ecchi", "Fantasy", "Horror", "Mahou Shoujo", "Mecha", "Music", "Mystery",
              "Psychological", "Romance", "Sci-Fi", "Slice of Life", "Sports", "Supernatural", "Thriller")}
KOLEJNOSC = {"popularne": "POPULARITY_DESC", "oceny": "SCORE_DESC", "nowe": "START_DATE_DESC"}
STRONA = 50             # tyle tytułów naraz daje Cinemeta
STRON_ROKU = 24         # najwięcej stron z jednego roku (najdłuższe mają około 20); kończymy, gdy lista się skończy
STRON_OGOLEM = 20       # bez lat sortujemy tysiąc najpopularniejszych
ZNANE = 500             # przy ocenach najpierw znane tytuły, bo te z garstką głosów miewają 9,9
PAMIEC = 6 * 3600
PAMIEC_LAT = 3 * 86400  # listy z wybranych lat prawie się nie zmieniają, a jedna to setki zapytań
NA_DYSKU = 90 * 86400   # nieodświeżane tak długo znikają z dysku
LOCK = threading.Lock()
STRONY = {}             # klucz -> (czas, wynik)
PRACOWNICY = ThreadPoolExecutor(16, thread_name_prefix="katalog")
W_TLE = ThreadPoolExecutor(2, thread_name_prefix="katalog-tlo")     # osobno, bo odświeżanie samo zleca pracę PRACOWNIKOM
DYSK = {"folder": None}
ODSWIEZANE = {}         # klucz -> do kiedy nie zaczynać odświeżania (trwa albo właśnie się nie udało)

# rzędy na start, po kolei; strona dostaje je stąd, a aplikacja wczytuje je na zapas
RZEDY = {
    "all": [{"kind": "movie"}, {"kind": "series"}, {"kind": "anime"}, {"kind": "movie", "g": "Thriller"}, {"kind": "series", "g": "Crime"},
            {"kind": "anime", "g": "Action"}, {"kind": "movie", "g": "Sci-Fi"}, {"kind": "series", "g": "Comedy"}, {"kind": "movie", "g": "Horror"},
            {"kind": "movie", "y": "1990-1999"}, {"kind": "anime", "g": "Romance"}, {"kind": "movie", "g": "Comedy"}],
    "movie": [{}, {"g": "Horror"}, {"g": "Thriller"}, {"y": "1990-1999"}, {"y": "1980-1989"}, {"y": "1970-1979"},
              *({"g": g} for g in ("Comedy", "Sci-Fi", "Crime", "Action", "Animation", "Fantasy", "Drama", "Romance", "War", "Western", "Documentary"))],
    "series": [{}, *({"g": g} for g in ("Crime", "Drama", "Horror", "Thriller", "Comedy", "Sci-Fi")), {"y": "2000-2009"}, {"y": "1990-1999"},
               *({"g": g} for g in ("Fantasy", "Animation", "Documentary"))],
    "anime": [{}, *({"g": g} for g in ("Action", "Horror", "Psychological", "Romance")), {"y": "2000-2009"}, {"y": "1990-1999"},
              *({"g": g} for g in ("Slice of Life", "Sci-Fi", "Fantasy"))]}
RZEDY = {k: [{"kind": k, **r} for r in l] for k, l in RZEDY.items()}


def pamietaj(klucz, zrob):
    with LOCK:
        kiedy, wynik = STRONY.get(klucz, (0, None))
    if wynik is not None and time.time() - kiedy < PAMIEC:
        return wynik
    wynik = zrob()
    zapamietaj(klucz, time.time(), wynik)
    return wynik


def zapamietaj(klucz, kiedy, wynik):
    with LOCK:
        for k in [k for k, (t, _) in STRONY.items() if time.time() - t > PAMIEC]:
            del STRONY[k]
        STRONY[klucz] = (kiedy, wynik)


# ---------- listy na dysku ----------
def otworz(folder):
    DYSK["folder"] = Path(folder)
    try:
        for x in os.scandir(folder):
            if time.time() - x.stat().st_mtime > NA_DYSKU:
                os.remove(x.path)
    except OSError:
        pass


def plik(klucz):
    return DYSK["folder"] / (hashlib.sha1(repr(klucz).encode()).hexdigest() + ".json")


def z_dysku(klucz):
    try:
        d = json.loads(plik(klucz).read_text("utf-8"))
        return (d["czas"], d["wynik"]) if d["klucz"] == repr(klucz) else (0, None)
    except (OSError, ValueError, KeyError, TypeError):
        return 0, None


def nowa(klucz, zrob):
    wynik = zrob()
    zapamietaj(klucz, time.time(), wynik)
    if DYSK["folder"]:
        try:
            DYSK["folder"].mkdir(parents=True, exist_ok=True)
            tmp = plik(klucz).with_suffix(f".{threading.get_ident()}.tmp")
            tmp.write_text(json.dumps({"klucz": repr(klucz), "czas": time.time(), "wynik": wynik}, ensure_ascii=False), "utf-8")
            os.replace(tmp, plik(klucz))
        except OSError:     # pełny dysk: zostaje pamięć
            pass
    return wynik


def trzymaj(klucz, zrob, swieza=PAMIEC):
    """Jak pamietaj(), ale lista zostaje na dysku. Starą oddaje od razu, a w tle sprawdza, czy się nie zmieniła."""
    with LOCK:
        kiedy, wynik = STRONY.get(klucz, (0, None))
    if wynik is None and DYSK["folder"]:
        kiedy, wynik = z_dysku(klucz)
        if wynik is not None:
            zapamietaj(klucz, kiedy, wynik)
    if wynik is None:
        return nowa(klucz, zrob)
    if not 0 <= time.time() - kiedy < swieza:
        with LOCK:
            if ODSWIEZANE.get(klucz, 0) > time.time():
                return wynik
            ODSWIEZANE[klucz] = time.time() + 600       # po nieudanej próbie następna za 10 minut

        def praca():
            try:
                nowa(klucz, zrob)
                ODSWIEZANE.pop(klucz, None)
            except Exception as e:
                print("Katalog, odświeżanie:", type(e).__name__, e)
        W_TLE.submit(praca)
    return wynik


def zatrzymaj():
    """Bez tego zamykany program czekałby na wszystko, co jeszcze miało się pobrać."""
    for p in (W_TLE, PRACOWNICY):
        p.shutdown(wait=False, cancel_futures=True)


def na_zapas(przerwij=lambda: False):
    """Wczytuje rzędy ekranu „Szukaj”, zanim ktoś na niego wejdzie. Świeże listy nie wymagają żadnego zapytania."""
    zrobione = set()
    for zakladka, rzedy in RZEDY.items():
        for r in rzedy:
            if przerwij():
                return
            kind, g, y = r["kind"], r.get("g", ""), r.get("y", "")
            if (kind, g, y) in zrobione:
                continue
            zrobione.add((kind, g, y))
            lata = tuple(map(int, y.split("-"))) if y else None
            if y and zakladka != "all" and kind != "anime" and not plik(("lista", kind, g, lata, 0, "popularne")).exists():
                continue        # setki zapytań o listę, której może nikt nie otworzy
            try:
                for m in lista(kind, g, y)["items"][:30 if zakladka == "all" else 10]:
                    plakaty.zamow(m["poster"])
            except (OSError, ValueError, anime.BladAnime):
                pass
            time.sleep(1)


def rok(m):
    r = re.match(r"\d{4}", m["year"])
    return int(r.group(0)) if r else 0


def liczba(x):
    try:
        return float(x or 0)
    except (TypeError, ValueError):
        return 0.0


def skroc(kind, m):
    gatunki = ["Sci-Fi" if g == "Science Fiction" else g for g in biblioteka.lista(m.get("genres") or m.get("genre"))]
    return {"id": str(m["id"]), "kind": kind, "name": str(m.get("name") or "?"), "year": str(m.get("releaseInfo") or m.get("year") or ""),
            "poster": biblioteka.adres(m.get("poster")), "rating": str(m.get("imdbRating") or ""), "genres": gatunki,
            "pop": liczba(m.get("popularity"))}


def strona(kind, katalog, gatunek, nr, trwale=False):
    """Jedna strona katalogu Cinemeta. gatunek to też rok, bo tak nazywa go katalog „year”. trwale: z kopią na dysku, więc może być starsza."""
    dodatki = "&".join([f"genre={gatunek}"] * bool(gatunek) + [f"skip={nr * STRONA}"] * bool(nr))

    def zrob():
        for proba in (1, 2):
            try:
                metas = biblioteka.pobierz(f"/catalog/{kind}/{katalog}{'/' * bool(dodatki)}{dodatki}.json").get("metas") or []
                break
            except OSError:
                if proba == 2:
                    raise
        return [x for x in (skroc(kind, m) for m in metas if m.get("id")) if "Adult" not in x["genres"]], bool(metas)
    return (trzymaj if trwale else pamietaj)((kind, katalog, gatunek, nr), zrob)


def cale(kind, katalog, gatunki, najwiecej):
    """Wszystkie strony podanych list, po cztery naraz, aż każda się skończy."""
    out, zostaly = {}, list(gatunki)
    for od in range(0, najwiecej, 4):
        pary = [(g, nr) for g in zostaly for nr in range(od, min(od + 4, najwiecej))]
        wyniki = list(PRACOWNICY.map(lambda p: strona(kind, katalog, *p), pary))
        for lista_, _ in wyniki:
            out.update((m["id"], m) for m in lista_)
        koniec = {g for (g, _), (_, sa) in zip(pary, wyniki) if not sa}
        zostaly = [g for g in zostaly if g not in koniec]
        if not zostaly:
            break
    return list(out.values())


def uloz(l, kolejnosc):
    l = sorted(l, key=lambda m: -m["pop"])
    if kolejnosc == "nowe":
        return sorted(l, key=lambda m: -rok(m))
    if kolejnosc == "oceny":
        return [m for cz in (l[:ZNANE], l[ZNANE:]) for m in sorted(cz, key=lambda m: -liczba(m["rating"]))]
    return l


def z_cinemeta(kind, gatunek, lata, ocena, kolejnosc, od):
    if not lata and not ocena and kolejnosc == "popularne":
        l, sa = strona(kind, "top", gatunek, od // STRONA, True)
        return {"items": l, "next": od + STRONA if sa else None, "total": None}

    def zrob():
        if lata:
            l = [m for m in cale(kind, "year", range(lata[0], lata[1] + 1), STRON_ROKU) if lata[0] <= rok(m) <= lata[1]]
        else:
            l = cale(kind, "top", [gatunek], STRON_OGOLEM)
        return uloz([m for m in l if (not lata or not gatunek or gatunek in m["genres"]) and liczba(m["rating"]) >= ocena], kolejnosc)
    l = trzymaj(("lista", kind, gatunek, lata, ocena, kolejnosc), zrob, PAMIEC_LAT if lata and lata[1] < time.localtime().tm_year else PAMIEC)
    return {"items": l[od:od + STRONA], "next": od + STRONA if od + STRONA < len(l) else None, "total": len(l)}


def z_anilist(gatunek, lata, ocena, kolejnosc, od):
    def zrob():
        filtry = ["type: ANIME", "isAdult: false", "format_in: [TV, TV_SHORT, MOVIE, OVA, ONA, SPECIAL]", f"sort: {KOLEJNOSC[kolejnosc]}"]
        do = int(time.strftime("%Y%m%d")) + 1 if kolejnosc == "nowe" else 0      # bez zapowiedzi na przyszłe lata
        if lata:
            filtry.append(f"startDate_greater: {lata[0] - 1}1231")
            do = min(do or 99999999, (lata[1] + 1) * 10000 + 101)
        if do and not lata:
            filtry.append("startDate_greater: 19000101")        # wpisy bez daty to zapowiedzi
        if do:
            filtry.append(f"startDate_lesser: {do}")
        if gatunek:
            filtry.append(f"genre: {json.dumps(gatunek)}")
        if ocena:
            filtry.append(f"averageScore_greater: {ocena * 10 - 1}")
        d = anime.pytaj("query($p: Int) { Page(page: $p, perPage: 25) { pageInfo { hasNextPage } media(" + ", ".join(filtry) + ") { "
                        + anime.POLA + " } } }", p=od + 1).get("Page") or {}
        dalej = (d.get("pageInfo") or {}).get("hasNextPage")
        return {"items": anime.kafelki(d.get("media") or [], biblioteka.z_cinemeta), "next": od + 1 if dalej else None, "total": None}
    return trzymaj(("anime", gatunek, lata, ocena, kolejnosc, od), zrob)


def lista(kind="movie", gatunek="", lata="", ocena=0, kolejnosc="popularne", od=0):
    """Tytuły pasujące do filtrów, po stronie naraz: {"items", "next": od czego prosić dalej albo None, "total": ile razem albo None}.

    lata to rok („1975”) albo zakres („1970-1979”). Zły filtr daje ValueError."""
    m = re.fullmatch(r"((?:19|20)\d\d)(?:-((?:19|20)\d\d))?", lata or "", re.ASCII)
    zakres = (int(m.group(1)), int(m.group(2) or m.group(1))) if m else None
    if (kind not in DO_WYBORU or gatunek and gatunek not in DO_WYBORU[kind] or kolejnosc not in KOLEJNOSC or lata and not m
            or zakres and not 0 <= zakres[1] - zakres[0] < 10 or not 0 <= ocena <= 10 or od < 0):
        raise ValueError("nieznany filtr")
    if kind == "anime":
        return z_anilist(gatunek, zakres, ocena, kolejnosc, od)
    return z_cinemeta(kind, gatunek, zakres, ocena, kolejnosc, od)


CSS = r"""
#rs:empty{display:none}#results.stare{opacity:.45}#results{transition:opacity .15s;display:flex;flex-direction:column;gap:26px}
/* jeden pasek: pole, rodzaj i ciche filtry */
#sf{gap:10px 14px}.sq{position:relative;display:flex;flex:0 1 430px}.sq>svg{position:absolute;left:17px;top:13px;pointer-events:none;color:var(--dim)}#q{width:100%;height:44px;border-radius:22px;padding:0 46px;border-color:transparent;background:#ffffff14;transition:background-color .15s}#q:hover,#q:focus{background:#ffffff21}#q::placeholder{color:var(--dim)}#q:focus-visible{outline-width:1px;outline-offset:0}
#qx{position:absolute;right:4px;top:4px;width:36px;height:36px;border-radius:18px;background:none;color:var(--dim)}#qx:hover{color:var(--fg);background:#ffffff1f}#sf .tabs button{padding:0 11px}
#pgs{gap:2px;margin-left:auto}#pgs select{height:38px;border:0;background-color:transparent;border-radius:19px;padding:0 10px;color:var(--dim);cursor:pointer;field-sizing:content;max-width:210px;font-size:14px}#pgs select:hover{color:var(--fg);background-color:#ffffff14}#pgs select.on{color:var(--fg);font-weight:600;background-color:#ffffff1f}#pgs option,#pgs optgroup{background:var(--up);color:var(--fg);font-weight:400}
#pga>header{display:flex;align-items:center;gap:12px}#pgn{font-size:21px;font-weight:700;letter-spacing:-.01em}#pgb{border-radius:50%;background:#ffffff14}
/* rowne podpisy: tytul w rzedzie w jednej linii, dane zawsze w jednej */
#vs .pst{border-radius:12px}#vs .tile>.dim{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:13.5px}#vs .tile>.own{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}#vs .tile{position:relative}#vs .tile b{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}#pgh .tile b{-webkit-line-clamp:1}
#vs .pgr h2{font-size:20px;font-weight:700;letter-spacing:-.01em}#vs .pgr .bare{color:var(--dim)}#vs .pgr .bare:hover{color:var(--fg);background:none}#vs .pgr .ar{background:#ffffff14}#vs .pgl{gap:18px}#vs .pgl .tile{width:clamp(150px,11vw,220px)}#vs .grid{grid-template-columns:repeat(auto-fill,minmax(clamp(140px,10.5vw,210px),1fr));gap:24px 18px}
#pgh,.rows{display:flex;flex-direction:column;gap:26px;padding-top:2px}.pgr{flex:none}#pgh .pgr{min-height:calc(clamp(150px,11vw,220px)*1.5 + 108px)}
#lb{flex:1;display:flex;gap:22px;overflow:hidden}#lc{display:flex;flex-direction:column;gap:14px}#lc>*{flex:none}#ltg{flex:0 0 186px;overflow:auto;scrollbar-width:thin;padding:0 4px 18px 0;display:flex;flex-direction:column;gap:14px}#ltg>*{flex:none}#ltg h2{font-size:13px;color:var(--dim);padding:0 10px 4px}#ltb[aria-expanded=true]{border-color:var(--acc2)}
.tag{display:flex;width:100%;min-height:30px;padding:3px 10px;border-radius:8px;font-size:14px;align-items:center;border-color:transparent}.tag i{font-style:normal;color:var(--dim);margin-left:auto;padding-left:8px}.tag[aria-pressed=true] i{color:var(--fg)}
.pgr header{display:flex;align-items:center;gap:8px;padding:0 4px}.pgr h2{font-size:21px}.pgr .ar{width:36px;height:36px;padding:0;border-radius:50%;display:grid;place-items:center}
.pgl{display:flex;gap:16px;overflow:auto hidden;padding:10px 4px 6px;scrollbar-width:none}.pgl .tile{flex:none;width:158px}.pgl .tile b,.pgl .tile [lang]{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}.pgl .tile [lang]{-webkit-line-clamp:1}.pgl>p{min-height:237px}
@media(max-width:760px){#lb{display:block;overflow:visible;flex:none}#ltg{padding:0 0 16px;overflow:visible}#ltg>div{display:flex;flex-wrap:wrap;gap:6px}#ltg h2{width:100%;padding:0}.tag{width:auto;border-color:var(--line)}#pgh .pgr{min-height:250px}.pgl .tile{width:112px}.pgr .ar{display:none}.sq{flex:1 0 100%}#q{font-size:16px}#sf .tabs{overflow:auto;scrollbar-width:none;margin:0 -8px}#sf .tabs button{height:36px}#pgs{margin:0 -10px;flex:1 0 calc(100% + 20px);flex-wrap:nowrap;overflow:auto;scrollbar-width:none}#pgs select{flex:none}#vs .pgl{gap:12px}#vs .pgl .tile{width:124px}#vs .grid{grid-template-columns:repeat(auto-fill,minmax(100px,1fr));gap:18px 12px}}
"""

HTML = r"""<form class="row" id="sf" role="search"><span class="sq"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>
<input id="q" aria-label="Tytuł" placeholder="Tytuł filmu, serialu lub anime" autocomplete="off" spellcheck="false" enterkeyhint="search" autofocus><button type="button" id="qx" data-ic="close" hidden>Wyczyść</button></span>
<span class="tabs" id="kind" role="tablist" aria-label="Rodzaj"><button type="button" role="tab" data-k="all">Wszystko</button><button type="button" role="tab" data-k="movie">Filmy</button><button type="button" role="tab" data-k="series">Seriale</button><button type="button" role="tab" data-k="anime">Anime</button></span>
<span class="row" id="pgs"><select id="pgg" aria-label="Gatunek"></select><select id="pgy" aria-label="Lata"></select>
<select id="pgo" aria-label="Ocena"><option value="">Ocena</option><option value="6">Ocena od 6</option><option value="7">Ocena od 7</option><option value="8">Ocena od 8</option></select>
<select id="pgk" aria-label="Kolejność"><option value="">Najpopularniejsze</option><option value="oceny">Najlepiej oceniane</option><option value="nowe">Najnowsze</option></select></span></form>
<p class="dim" id="rs" role="status"></p><div class="fill" id="results" hidden></div>
<div class="fill" id="pgh"></div><div class="fill" id="pga" hidden><header><button type="button" id="pgb" data-ic="back">Wróć</button><h2 id="pgn"></h2></header><div class="grid" id="pgt" style="padding-top:16px"></div><p id="pgm" class="dim" role="status"></p><p style="padding:8px 4px"><button type="button" id="pgd" hidden>Pokaż więcej</button></p></div>"""

JS = r"""
// ---------- przegladanie po gatunkach i latach ----------
const GATUNKI=/*GATUNKI*/,PGG=/*DO_WYBORU*/,PGR=/*RZEDY*/,gatPl=g=>GATUNKI[g]||g;
const pgDec=y=>y<1930||y>=2000?`${y}-${y+9}`:`Lata ${y%100}. (${y}-${y+9})`,pgNow=new Date().getFullYear();
// naglowki dla filmow; przy serialach i anime gatunek idzie po myslniku
const PGM={Horror:'Horrory',Thriller:'Thrillery',Comedy:'Komedie',Drama:'Dramaty',Crime:'Kryminały',Western:'Westerny',Romance:'Romanse',Animation:'Animacje',Documentary:'Dokumenty',Action:'Filmy akcji','Sci-Fi':'Filmy science fiction',Fantasy:'Filmy fantasy',War:'Filmy wojenne',Adventure:'Filmy przygodowe',Family:'Filmy familijne',History:'Filmy historyczne',Biography:'Filmy biograficzne',Sport:'Filmy sportowe',Mystery:'Filmy z tajemnicą'},PGK={movie:'Filmy',series:'Seriale',anime:'Anime'};
let pgK='all',pgQ=false,pgRun=0,pgKey='',pgHome='',pgAt=0,pgNext=null,pgSeen=new Set,pgBusy=false;
const pgHash=f=>'#przegladaj/'+[f.kind,f.g,f.y,f.o,f.k].map(x=>encodeURIComponent(x||'-')).join('/').replace(/(\/-)+$/,'');
function pgRead(){const[kind,g,y,o,k]=location.hash.slice(12).split('/').map(x=>{try{x=decodeURIComponent(x)}catch{x=''}return x==='-'?'':x});
 return{kind:PGG[kind]?kind:'movie',g:g||'',y:y||'',o:o||'',k:k||''}}
function pgTitle(f){const y=!f.y?'':f.y.length>4?+f.y.slice(0,4)<2000&&+f.y.slice(0,4)>=1930?` z lat ${f.y.slice(2,4)}.`:` z lat ${f.y}`:` z roku ${f.y}`;
 if(!f.g)return(y||f.o||f.k?PGK[f.kind]:'Popularne '+(f.kind==='anime'?'anime':PGK[f.kind].toLowerCase()))+y;
 return f.kind==='movie'&&PGM[f.g]?PGM[f.g]+y:PGK[f.kind]+y+' – '+gatPl(f.g).toLowerCase()}
const pgApi=(f,od)=>api('przegladaj?'+new URLSearchParams({kind:f.kind,g:f.g||'',y:f.y||'',o:f.o||'',k:f.k||'',od:od||0}));
const pgTab=k=>{pgK=k;for(const b of $('kind').children)b.setAttribute('aria-selected',b.dataset.k===k)};
function pgSel(f){pgTab(f.kind);if($('pgs').hidden=f.kind==='all')return;
 $('pgg').replaceChildren(el('option',{value:'',textContent:'Gatunek'}),...PGG[f.kind].map(g=>[g,gatPl(g)]).sort((a,b)=>a[1].localeCompare(b[1],'pl')).map(([value,textContent])=>el('option',{value,textContent})));
 if(!$('pgy').options.length){const d=[],y=[];for(let i=Math.floor(pgNow/10)*10;i>=1920;i-=10)d.push(el('option',{value:`${i}-${i+9}`,textContent:pgDec(i)}));for(let i=pgNow;i>=1920;i--)y.push(el('option',{value:i,textContent:i}));
  $('pgy').append(el('option',{value:'',textContent:'Lata'}),el('optgroup',{label:'Dekady'},...d),el('optgroup',{label:'Rok wydania'},...y))}
 for(const[i,k]of[['pgg','g'],['pgy','y'],['pgo','o'],['pgk','k']]){$(i).value=f[k];if($(i).selectedIndex<0)$(i).value='';$(i).classList.toggle('on',!!$(i).value)}}
const pgPick=()=>({kind:pgK,g:$('pgg').value,y:$('pgy').value,o:$('pgo').value,k:$('pgk').value});
function pgGo(){const f=pgPick();location.hash=f.g||f.y||f.o||f.k||location.hash.startsWith('#przegladaj')?pgHash(f):''}
// rzedy na start: kazdy wczytuje sie, gdy do niego blisko; po kilku godzinach powstaja od nowa, bo listy mogly sie zmienic
const pgRows=k=>PGR[k];
const pgEye=new IntersectionObserver(l=>{for(const x of l)if(x.isIntersecting){pgEye.unobserve(x.target);x.target.pgLoad()}},{root:$('pgh'),rootMargin:'0px 0px 900px'});
// podpisany rzad plakatow ze strzalkami; tak samo wyglada biblioteka
function rowBox(name,all,n){const box=el('div',{className:'pgl'}),go=d=>box.scrollBy({left:d*box.clientWidth*.85,behavior:'smooth'}),
  ar=(d,t,p)=>{const b=el('button',{type:'button',className:'ar',title:t,hidden:true,onclick:()=>go(d)});b.setAttribute('aria-label',t+': '+name);b.innerHTML=`<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="${p}"/></svg>`;return b},
  l=ar(-1,'Wstecz','M10 3L5 8l5 5'),r=ar(1,'Dalej','M6 3l5 5-5 5'),a=all?[el('button',{type:'button',className:'bare sm',textContent:'Zobacz wszystko ›',ariaLabel:'Zobacz wszystko: '+name,onclick:all})]:[],
  s=el('section',{className:'pgr',ariaLabel:name},el('header',{},el('h2',{},name,...(n?[el('i',{textContent:n})]:[])),el('span',{className:'gap'}),l,r,...a),box);
 // najpierw odczyt, potem zmiana: przy wielu rzedach naraz przegladarka liczy uklad raz, a nie po kazdym rzedzie
 s.measure=()=>{const a=box.scrollLeft<4,b=box.scrollLeft+box.clientWidth>box.scrollWidth-4;return()=>{l.hidden=a;r.hidden=b}};box.onscroll=()=>s.measure()();s.box=box;return s}
const rowArrows=l=>l.filter(r=>r.box).map(r=>r.measure()).forEach(f=>f());
const pgBase=k=>k==='movie'?k:'series';
// tytul pokazany na poczatku jednego rzedu nie wraca w nastepnych; pelna lista jest pod „Zobacz wszystko”
let pgOld=new Set,pgTurn=Promise.resolve();
async function pgFresh(f){const seen=pgOld,wait=pgTurn;let done;pgTurn=new Promise(r=>done=r);try{let r=await pgApi(f),all=r.items;await wait;const fresh=()=>all.filter(m=>!seen.has(m.id));
  while(all.length&&fresh().length<12&&r.next!==null&&all.length<150){r=await pgApi(f,r.next);const ids=new Set(all.map(m=>m.id));all=all.concat(r.items.filter(m=>!ids.has(m.id)))}
  const l=(fresh().length<6?all:fresh()).slice(0,30);for(const m of l.slice(0,12))seen.add(m.id);return l}finally{done()}}
function pgRow(f){const s=rowBox(pgTitle(f),()=>location.hash=pgHash(f)),box=s.box;box.append(el('p',{className:'dim',textContent:'Wczytuję…'}));
 s.pgLoad=async()=>{try{const t=await pgFresh(f);if(!t.length)return s.remove();tiles(box,t,pgBase(f.kind));box.onscroll()}
  catch(e){box.replaceChildren(el('p',{className:'row'},el('span',{className:'dim',textContent:'Nie udało się wczytać tej listy: '+e.message}),el('button',{type:'button',className:'sm',textContent:'Spróbuj ponownie',onclick:()=>{box.replaceChildren(el('p',{className:'dim',textContent:'Wczytuję…'}));s.pgLoad()}})))}};return s}
async function pgMore(first){if(pgBusy&&!first)return;const n=first?++pgRun:pgRun,f=pgRead();pgBusy=true;$('pgd').hidden=true;$('pgm').className='dim';$('pgm').textContent=f.y&&first?'Wczytuję wszystkie tytuły z tych lat…':'Wczytuję…';
 try{let r,l;do{r=await pgApi(f,pgNext||0);if(n!==pgRun)return;pgNext=r.next;l=r.items.filter(m=>!pgSeen.has(m.id));l.forEach(m=>pgSeen.add(m.id))}while(!l.length&&pgNext!==null);
  tiles($('pgt'),l,pgBase(f.kind),true);if(r.total!==null)$('pgn').textContent=`${pgTitle(f)} (${r.total})`;$('pgm').textContent=pgSeen.size?'':'Nic nie pasuje do tych filtrów. Zmień lata, ocenę albo gatunek.';$('pgd').textContent='Pokaż więcej'}
 catch(e){if(n!==pgRun)return;$('pgm').className='err';$('pgm').textContent='Nie udało się wczytać listy: '+e.message;$('pgd').textContent='Spróbuj ponownie';pgNext??=0;pgFail=true}
 finally{if(n===pgRun){pgBusy=false;$('pgd').hidden=pgNext===null;pgEnd.unobserve($('pgd'));if(!pgFail)pgEnd.observe($('pgd'));pgFail=false}}}
let pgFail=false;
const pgEnd=new IntersectionObserver(l=>{if(l.some(x=>x.isIntersecting))pgMore()});$('pgd').onclick=()=>pgMore();
function pgShow(all){const f=all?pgRead():{kind:pgK,g:'',y:'',o:'',k:''};if(all)pgQ=false;
 $('pgs').hidden=pgQ;$('results').hidden=!pgQ;$('rs').hidden=!pgQ;$('pgh').hidden=all||pgQ;$('pga').hidden=!all;if(pgQ)return;pgSel(f);
 if(!all){if(pgHome!==f.kind||Date.now()-pgAt>216e5){pgHome=f.kind;pgAt=Date.now();pgOld=new Set;pgTurn=Promise.resolve();pgEye.disconnect();$('pgh').replaceChildren(...pgRows(f.kind).map(pgRow));$('pgh').scrollTop=0;for(const s of $('pgh').children)pgEye.observe(s)}return}
 const k=pgHash(f);if(k===pgKey)return;pgKey=k;pgNext=null;pgSeen=new Set;$('pgt').replaceChildren();$('pgn').textContent=pgTitle(f);$('pga').scrollTop=0;pgMore(true)}
for(const i of['pgg','pgy','pgo','pgk'])$(i).onchange=pgGo;
for(const b of $('kind').children)b.onclick=()=>{const k=b.dataset.k;if(k===pgK)return;pgTab(k);if(pgQ||$('q').value.trim())return qFind();if(k==='all'||!location.hash.startsWith('#przegladaj')){if(location.hash.length>1)location.hash='';else pgShow(false);return}
 const f={...pgPick(),kind:k};if(!PGG[k].includes(f.g))f.g='';location.hash=pgHash(f)};
$('pgb').onclick=()=>location.hash='';
// ---------- szukanie: w trakcie pisania, Enter od razu ----------
let qT=0,qNow='',qRun=0;
const qEnd=()=>{clearTimeout(qT);qRun++;qNow='';pgQ=false;$('q').value='';$('qx').hidden=true;$('rs').textContent=''};
async function qFind(){clearTimeout(qT);const q=$('q').value.trim(),k=pgK;if(!q)return;if(pgQ&&qNow===k+q)return;const n=++qRun,ok=()=>n===qRun&&pgQ;qNow=k+q;pgQ=true;serial=false;if(location.hash.length>1)location.hash='';else pgShow(false);
 const box=$('results'),rs=$('rs');rs.className='dim';rs.textContent='Szukam…';box.classList.add('stare');let r;
 try{r=await api(`search?kind=${k}&q=`+encodeURIComponent(q))}catch(e){if(!ok())return;qNow='';box.replaceChildren();rs.className='err';rs.textContent=e.message;return}finally{if(n===qRun)box.classList.remove('stare')}
 if(!ok())return;box.scrollTop=0;
 if(k!=='all')for(const m of r)m.kind??=k;
 const l=k==='all'?r:r.length?[{kind:k,items:r}]:[];
 box.replaceChildren(...l.map(g=>{if(k!=='all'){const b=el('div',{className:'grid'});tiles(b,g.items,pgBase(k));return b}const s=rowBox(PGK[g.kind],()=>{pgTab(g.kind);qFind()});tiles(s.box,g.items,pgBase(g.kind));return s}));
 for(const s of box.children)if(s.box){s.box.onscroll();s.querySelector('.bare').hidden=s.box.scrollWidth<=s.box.clientWidth+4}
 rs.replaceChildren(...(l.length?[]:[`Nic nie znalazłem dla „${q}”${k==='all'?'. Sprawdź pisownię albo wpisz tytuł po angielsku.':' w tej zakładce. '}`,...(k==='all'?[]:[el('button',{type:'button',className:'sm',textContent:'Szukaj wszędzie',onclick:()=>{pgTab('all');qFind()}})])]));
 const f=l.find(g=>g.kind==='movie');if(f&&(k==='movie'||l[0]===f))SAG.found(f.items,ok)}
$('sf').onsubmit=e=>{e.preventDefault();qFind()};
$('q').oninput=()=>{clearTimeout(qT);const v=$('q').value.trim();$('qx').hidden=!$('q').value;if(!v){if(pgQ){qEnd();pgShow(false)}return}if(v.length>2||/[^\x00-\u024f]/.test(v))qT=setTimeout(qFind,550)};
$('qx').onclick=()=>{const on=pgQ;qEnd();if(on)pgShow(false);$('q').focus()};
"""
JS = (JS.replace("/*GATUNKI*/", json.dumps(GATUNKI, ensure_ascii=False)).replace("/*DO_WYBORU*/", json.dumps(DO_WYBORU)).replace("/*RZEDY*/", json.dumps(RZEDY)))
