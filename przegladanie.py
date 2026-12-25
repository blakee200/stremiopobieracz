"""Przeglądanie nowych tytułów na ekranie „Szukaj”: rzędy jak w Stremio oraz filtry gatunku, lat i oceny.

Filmy i seriale są z katalogów Cinemeta (tych samych, co w Stremio), a anime z AniList. Cinemeta umie zawęzić listę
albo do gatunku, albo do jednego roku, nigdy do obu naraz. Dlatego przy wybranych latach bierzemy pełne listy
z każdego roku i resztę filtrujemy oraz sortujemy sami.
"""
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import anime
import biblioteka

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
LOCK = threading.Lock()
STRONY = {}             # klucz -> (czas, wynik)
PRACOWNICY = ThreadPoolExecutor(16, thread_name_prefix="katalog")


def pamietaj(klucz, zrob):
    with LOCK:
        kiedy, wynik = STRONY.get(klucz, (0, None))
    if wynik is not None and time.time() - kiedy < PAMIEC:
        return wynik
    wynik = zrob()
    with LOCK:
        for k in [k for k, (t, _) in STRONY.items() if time.time() - t > PAMIEC]:
            del STRONY[k]
        STRONY[klucz] = (time.time(), wynik)
    return wynik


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


def strona(kind, katalog, gatunek, nr):
    """Jedna strona katalogu Cinemeta. gatunek to też rok, bo tak nazywa go katalog „year”."""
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
    return pamietaj((kind, katalog, gatunek, nr), zrob)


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
        l, sa = strona(kind, "top", gatunek, od // STRONA)
        return {"items": l, "next": od + STRONA if sa else None, "total": None}

    def zrob():
        if lata:
            l = [m for m in cale(kind, "year", range(lata[0], lata[1] + 1), STRON_ROKU) if lata[0] <= rok(m) <= lata[1]]
        else:
            l = cale(kind, "top", [gatunek], STRON_OGOLEM)
        return uloz([m for m in l if (not lata or not gatunek or gatunek in m["genres"]) and liczba(m["rating"]) >= ocena], kolejnosc)
    l = pamietaj(("lista", kind, gatunek, lata, ocena, kolejnosc), zrob)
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
    return pamietaj(("anime", gatunek, lata, ocena, kolejnosc, od), zrob)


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
#rs:empty{display:none}#pgf select{height:40px}#pgh,.rows{display:flex;flex-direction:column;gap:26px;padding-top:2px}.pgr{flex:none}#pgh .pgr{min-height:328px}
#lb{flex:1;display:flex;gap:22px;overflow:hidden}#lc{display:flex;flex-direction:column;gap:14px}#lc>*{flex:none}#ltg{flex:0 0 186px;overflow:auto;scrollbar-width:thin;padding:0 4px 18px 0;display:flex;flex-direction:column;gap:14px}#ltg>*{flex:none}#ltg h2{font-size:13px;color:var(--dim);padding:0 10px 4px}#ltb[aria-expanded=true]{border-color:var(--acc2)}
.tag{display:flex;width:100%;min-height:30px;padding:3px 10px;border-radius:8px;font-size:14px;align-items:center;border-color:transparent}.tag i{font-style:normal;color:var(--dim);margin-left:auto;padding-left:8px}.tag[aria-pressed=true] i{color:var(--fg)}
.pgr header{display:flex;align-items:center;gap:8px;padding:0 4px}.pgr h2{font-size:21px}.pgr .ar{width:36px;height:36px;padding:0;border-radius:50%;display:grid;place-items:center}
.pgl{display:flex;gap:16px;overflow:auto hidden;padding:10px 4px 6px;scrollbar-width:none}.pgl .tile{flex:none;width:158px}.pgl .tile b,.pgl .tile [lang]{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}.pgl .tile [lang]{-webkit-line-clamp:1}.pgl>p{min-height:237px}
@media(max-width:760px){#lb{display:block;overflow:visible;flex:none}#ltg{padding:0 0 16px;overflow:visible}#ltg>div{display:flex;flex-wrap:wrap;gap:6px}#ltg h2{width:100%;padding:0}.tag{width:auto;border-color:var(--line)}#pgh .pgr{min-height:250px}.pgl .tile{width:112px}.pgr .ar{display:none}#pgf select{flex:1 1 130px}}
"""

HTML = r"""<div class="row" id="pgf"><button type="button" id="pgb" data-ic="back" hidden>Wróć</button><span class="row" id="pgs"><select id="pgg" aria-label="Gatunek"></select><select id="pgy" aria-label="Lata"></select>
<select id="pgo" aria-label="Ocena"><option value="">Każda ocena</option><option value="6">Ocena od 6</option><option value="7">Ocena od 7</option><option value="8">Ocena od 8</option></select>
<select id="pgk" aria-label="Kolejność"><option value="">Najpopularniejsze</option><option value="oceny">Najlepiej oceniane</option><option value="nowe">Najnowsze</option></select></span></div>"""

HTML_DOL = r"""<div class="fill" id="pgh"></div><div class="fill" id="pga" hidden><h2 id="pgn"></h2><div class="grid" id="pgt" style="padding-top:12px"></div><p id="pgm" class="dim" role="status"></p><p style="padding:8px 4px"><button type="button" id="pgd" hidden>Pokaż więcej</button></p></div>"""

JS = r"""
// ---------- przegladanie po gatunkach i latach ----------
const GATUNKI=/*GATUNKI*/,PGG=/*DO_WYBORU*/,gatPl=g=>GATUNKI[g]||g;
const pgDec=y=>y<1930||y>=2000?`${y}-${y+9}`:`Lata ${y%100}. (${y}-${y+9})`,pgNow=new Date().getFullYear();
// naglowki dla filmow; przy serialach i anime gatunek idzie po myslniku
const PGM={Horror:'Horrory',Thriller:'Thrillery',Comedy:'Komedie',Drama:'Dramaty',Crime:'Kryminały',Western:'Westerny',Romance:'Romanse',Animation:'Animacje',Documentary:'Dokumenty',Action:'Filmy akcji','Sci-Fi':'Filmy science fiction',Fantasy:'Filmy fantasy',War:'Filmy wojenne',Adventure:'Filmy przygodowe',Family:'Filmy familijne',History:'Filmy historyczne',Biography:'Filmy biograficzne',Sport:'Filmy sportowe',Mystery:'Filmy z tajemnicą'},PGK={movie:'Filmy',series:'Seriale',anime:'Anime'};
let pgQ=false,pgRun=0,pgKey='',pgHome='',pgNext=null,pgSeen=new Set,pgBusy=false;
const pgHash=f=>'#przegladaj/'+[f.kind,f.g,f.y,f.o,f.k].map(x=>encodeURIComponent(x||'-')).join('/').replace(/(\/-)+$/,'');
function pgRead(){const[kind,g,y,o,k]=location.hash.slice(12).split('/').map(x=>{try{x=decodeURIComponent(x)}catch{x=''}return x==='-'?'':x});
 return{kind:PGG[kind]?kind:'movie',g:g||'',y:y||'',o:o||'',k:k||''}}
function pgTitle(f){const y=!f.y?'':f.y.length>4?+f.y.slice(0,4)<2000&&+f.y.slice(0,4)>=1930?` z lat ${f.y.slice(2,4)}.`:` z lat ${f.y}`:` z roku ${f.y}`;
 if(!f.g)return(y||f.o||f.k?PGK[f.kind]:'Popularne '+(f.kind==='anime'?'anime':PGK[f.kind].toLowerCase()))+y;
 return f.kind==='movie'&&PGM[f.g]?PGM[f.g]+y:PGK[f.kind]+y+' – '+gatPl(f.g).toLowerCase()}
const pgApi=(f,od)=>api('przegladaj?'+new URLSearchParams({kind:f.kind,g:f.g||'',y:f.y||'',o:f.o||'',k:f.k||'',od:od||0}));
function pgSel(f){$('kind').value=f.kind;sph();
 $('pgg').replaceChildren(el('option',{value:'',textContent:'Wszystkie gatunki'}),...PGG[f.kind].map(g=>[g,gatPl(g)]).sort((a,b)=>a[1].localeCompare(b[1],'pl')).map(([value,textContent])=>el('option',{value,textContent})));
 if(!$('pgy').options.length){const d=[],y=[];for(let i=Math.floor(pgNow/10)*10;i>=1920;i-=10)d.push(el('option',{value:`${i}-${i+9}`,textContent:pgDec(i)}));for(let i=pgNow;i>=1920;i--)y.push(el('option',{value:i,textContent:i}));
  $('pgy').append(el('option',{value:'',textContent:'Wszystkie lata'}),el('optgroup',{label:'Dekady'},...d),el('optgroup',{label:'Rok wydania'},...y))}
 for(const[i,k]of[['pgg','g'],['pgy','y'],['pgo','o'],['pgk','k']]){$(i).value=f[k];if($(i).selectedIndex<0)$(i).value=''}}
const pgPick=()=>({kind:$('kind').value,g:$('pgg').value,y:$('pgy').value,o:$('pgo').value,k:$('pgk').value});
function pgGo(){const f=pgPick();location.hash=f.g||f.y||f.o||f.k||location.hash.startsWith('#przegladaj')?pgHash(f):''}
// rzedy na start: kazdy wczytuje sie dopiero, gdy go widac
const pgRows=k=>{const g=x=>({kind:k,g:x}),y=x=>({kind:k,y:x});return k==='movie'?[{kind:k},{kind:'series'},g('Horror'),g('Thriller'),y('1990-1999'),y('1980-1989'),y('1970-1979'),g('Comedy'),g('Sci-Fi'),g('Crime'),g('Action'),g('Animation'),g('Fantasy'),g('Drama'),g('Romance'),g('War'),g('Western'),g('Documentary')]
 :k==='series'?[{kind:k},g('Crime'),g('Drama'),g('Horror'),g('Thriller'),g('Comedy'),g('Sci-Fi'),y('2000-2009'),y('1990-1999'),g('Fantasy'),g('Animation'),g('Documentary')]
 :[{kind:k},g('Action'),g('Horror'),g('Psychological'),g('Romance'),y('2000-2009'),y('1990-1999'),g('Slice of Life'),g('Sci-Fi'),g('Fantasy')]};
const pgEye=new IntersectionObserver(l=>{for(const x of l)if(x.isIntersecting){pgEye.unobserve(x.target);x.target.pgLoad()}});
// podpisany rzad plakatow ze strzalkami; tak samo wyglada biblioteka
function rowBox(name,all,n){const box=el('div',{className:'pgl'}),go=d=>box.scrollBy({left:d*box.clientWidth*.85,behavior:'smooth'}),
  ar=(d,t,p)=>{const b=el('button',{type:'button',className:'ar',title:t,hidden:true,onclick:()=>go(d)});b.setAttribute('aria-label',t+': '+name);b.innerHTML=`<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="${p}"/></svg>`;return b},
  l=ar(-1,'Wstecz','M10 3L5 8l5 5'),r=ar(1,'Dalej','M6 3l5 5-5 5'),a=all?[el('button',{type:'button',className:'bare sm',textContent:'Zobacz wszystko ›',ariaLabel:'Zobacz wszystko: '+name,onclick:all})]:[],
  s=el('section',{className:'pgr',ariaLabel:name},el('header',{},el('h2',{},name,...(n?[el('i',{textContent:n})]:[])),el('span',{className:'gap'}),l,r,...a),box);
 // najpierw odczyt, potem zmiana: przy wielu rzedach naraz przegladarka liczy uklad raz, a nie po kazdym rzedzie
 s.measure=()=>{const a=box.scrollLeft<4,b=box.scrollLeft+box.clientWidth>box.scrollWidth-4;return()=>{l.hidden=a;r.hidden=b}};box.onscroll=()=>s.measure()();s.box=box;return s}
const rowArrows=l=>l.filter(r=>r.box).map(r=>r.measure()).forEach(f=>f());
function pgRow(f){const s=rowBox(pgTitle(f),()=>location.hash=pgHash(f)),box=s.box;box.append(el('p',{className:'dim',textContent:'Wczytuję…'}));
 s.pgLoad=async()=>{try{const t=(await pgApi(f)).items.slice(0,30);if(!t.length)return s.remove();tiles(box,t,f.kind==='anime');box.onscroll()}
  catch(e){box.replaceChildren(el('p',{className:'row'},el('span',{className:'dim',textContent:'Nie udało się wczytać tej listy: '+e.message}),el('button',{type:'button',className:'sm',textContent:'Spróbuj ponownie',onclick:()=>{box.replaceChildren(el('p',{className:'dim',textContent:'Wczytuję…'}));s.pgLoad()}})))}};return s}
async function pgMore(first){if(pgBusy&&!first)return;const n=first?++pgRun:pgRun,f=pgRead();pgBusy=true;$('pgd').hidden=true;$('pgm').className='dim';$('pgm').textContent=f.y&&first?'Wczytuję wszystkie tytuły z tych lat…':'Wczytuję…';
 try{let r,l;do{r=await pgApi(f,pgNext||0);if(n!==pgRun)return;pgNext=r.next;l=r.items.filter(m=>!pgSeen.has(m.id));l.forEach(m=>pgSeen.add(m.id))}while(!l.length&&pgNext!==null);
  tiles($('pgt'),l,f.kind==='anime',true);if(r.total!==null)$('pgn').textContent=`${pgTitle(f)} (${r.total})`;$('pgm').textContent=pgSeen.size?'':'Nic nie pasuje do tych filtrów. Zmień lata, ocenę albo gatunek.';$('pgd').textContent='Pokaż więcej'}
 catch(e){if(n!==pgRun)return;$('pgm').className='err';$('pgm').textContent='Nie udało się wczytać listy: '+e.message;$('pgd').textContent='Spróbuj ponownie';pgNext??=0;pgFail=true}
 finally{if(n===pgRun){pgBusy=false;$('pgd').hidden=pgNext===null;pgEnd.unobserve($('pgd'));if(!pgFail)pgEnd.observe($('pgd'));pgFail=false}}}
let pgFail=false;
const pgEnd=new IntersectionObserver(l=>{if(l.some(x=>x.isIntersecting))pgMore()});$('pgd').onclick=()=>pgMore();
function pgShow(all){const f=all?pgRead():{kind:$('kind').value,g:'',y:'',o:'',k:''};if(all)pgQ=false;
 $('pgb').hidden=!all&&!pgQ;$('pgs').hidden=pgQ;$('results').hidden=!pgQ;$('rs').hidden=!pgQ;$('pgh').hidden=all||pgQ;$('pga').hidden=!all;if(pgQ)return;pgSel(f);
 if(!all){if(pgHome!==f.kind){pgHome=f.kind;pgEye.disconnect();$('pgh').replaceChildren(...pgRows(f.kind).map(pgRow));$('pgh').scrollTop=0;for(const s of $('pgh').children)pgEye.observe(s)}return}
 const k=pgHash(f);if(k===pgKey)return;pgKey=k;pgNext=null;pgSeen=new Set;$('pgt').replaceChildren();$('pgn').textContent=pgTitle(f);$('pga').scrollTop=0;pgMore(true)}
for(const i of['pgg','pgy','pgo','pgk'])$(i).onchange=pgGo;
$('kind').onchange=()=>{sph();if(pgQ)return;if(!location.hash.startsWith('#przegladaj'))return pgShow(false);const f=pgPick();if(!PGG[f.kind].includes(f.g))f.g='';location.hash=pgHash(f)};
$('pgb').onclick=()=>{pgQ=false;$('q').value='';if(location.hash.length>1)location.hash='';else view()};
"""
JS = (JS.replace("/*GATUNKI*/", json.dumps(GATUNKI, ensure_ascii=False)).replace("/*DO_WYBORU*/", json.dumps(DO_WYBORU)))
