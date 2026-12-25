"""Zakładka „Wydajność” w Ustawieniach i pomiar płynności strony. Wstawiane do PAGE."""

# Działa cały czas, więc ma być lekki: nasłuchuje zdarzeń przeglądarki, a klatki liczy tylko podczas przewijania.
POMIAR = r"""
const POM=(()=>{
const TLO=/^(jobs|partie|update|miejsce|wydajnosc|state$)/,now=()=>performance.now();
let d,ekran='',wejscie=null,pierwszy=true,widac=0,od=document.hidden?0:now(),cos=false;
const nowe=()=>{d={ekrany:{},winne:{}};cos=false},E=()=>d.ekrany[ekran]||(d.ekrany[ekran]={reakcja:[],dane:[],klik:[],przewijanie:[0,0,0],zaciecia:[0,0,0]});
nowe();
// po dwoch klatkach zmiana jest juz na ekranie; w ukrytej karcie klatek nie ma, wiec pomiar przepada
const poRysowaniu=f=>requestAnimationFrame(()=>requestAnimationFrame(f));
const patrz=(type,f,o={})=>{try{if(PerformanceObserver.supportedEntryTypes.includes(type)){new PerformanceObserver(l=>l.getEntries().forEach(f)).observe({type,buffered:true,...o});return true}}catch{}return false};
function wejdz(n){ekran=n;const w=wejscie={t:now(),czeka:0,byly:false,e:E(),start:pierwszy};pierwszy=false;if(w.start||document.hidden)return;poRysowaniu(()=>{if(wejscie===w&&!document.hidden){w.e.reakcja.push(now()-w.t);cos=true}})}
// ekran jest gotowy, gdy skoncza sie zapytania wyslane tuz po wejsciu
function pytam(p){const w=wejscie;if(!w||w.start||TLO.test(p)||now()-w.t>80)return()=>{};w.czeka++;return()=>{if(!--w.czeka&&wejscie===w&&!document.hidden)poRysowaniu(()=>{if(wejscie===w&&!w.czeka&&!w.byly&&!document.hidden){w.byly=true;w.e.dane.push(now()-w.t);cos=true}})}}
// klikniecia i klawisze: od nacisniecia do narysowania skutku
const kliki=new Map;patrz('event',x=>{if(!x.interactionId)return;const s=kliki.get(x.interactionId);if(s){if(x.duration>s.l[s.i])s.l[s.i]=x.duration;return}
 const l=E().klik;kliki.set(x.interactionId,{l,i:l.push(x.duration)-1});if(kliki.size>50)kliki.delete(kliki.keys().next().value);cos=true},{durationThreshold:16});
// zaciecia: klatki dluzsze niz 50 ms i funkcje, ktore je wydluzyly
const wina=(n,ms)=>{const w=d.winne[n]||(d.winne[n]=[0,0,0]);w[0]++;w[1]+=ms;w[2]=Math.max(w[2],ms)};
const zaciecie=x=>{const z=E().zaciecia;z[0]++;z[1]+=x.duration;z[2]=Math.max(z[2],x.duration);cos=true;
 for(const s of x.scripts||[]){const skad=(s.invoker||'').replace(/https?:\S+/g,'wczytanie strony');wina(s.sourceFunctionName||skad||'skrypt',s.duration)}
 if(x.styleAndLayoutStart){const ms=x.startTime+x.duration-x.styleAndLayoutStart;if(ms>=16)wina('układ i rysowanie strony',ms)}};
patrz('long-animation-frame',zaciecie)||patrz('longtask',zaciecie);
let najwieksze=0;patrz('largest-contentful-paint',x=>najwieksze=x.startTime);
// plynnosc przewijania: ile klatek narysowano z tych, ktore ekran moglby pokazac
let ost=0,mierzy=false;const proby=[];
function klatki(){mierzy=true;const e=E(),dt=[];let p=0;const krok=t=>{if(document.hidden){mierzy=false;return}if(p)dt.push(t-p);p=t;if(now()-ost<150&&dt.length<3000)return requestAnimationFrame(krok);mierzy=false;
 if(dt.length<5)return;proby.push(...dt.slice(0,200));proby.splice(0,proby.length-400);const s=[...proby].sort((a,b)=>a-b),jedna=Math.min(34,Math.max(3,s[Math.floor(s.length/4)])),ms=dt.reduce((a,b)=>a+b,0),x=e.przewijanie;
 x[0]+=ms/1000;x[1]+=dt.length;x[2]+=Math.max(dt.length,ms/jedna);cos=true};requestAnimationFrame(krok)}
addEventListener('scroll',()=>{ost=now();if(!mierzy)klatki()},{capture:true,passive:true});
addEventListener('load',()=>setTimeout(()=>{const n=performance.getEntriesByType('navigation')[0],f=performance.getEntriesByName('first-contentful-paint')[0];if(!n||document.hidden)return;
 d.start={odpowiedz:n.responseStart,widac:najwieksze||f?.startTime||null,gotowe:n.loadEventEnd,kb:n.transferSize/1024};cos=true},1500));
function wyslij(){if(od){widac+=now()-od;od=document.hidden?0:now()}if(!cos)return;const b=JSON.stringify({...d,s:widac/1000});widac=0;nowe();kliki.clear();
 if(wejscie){wejscie.e=E()}fetch('/api/wydajnosc/strona',{method:'POST',keepalive:b.length<6e4,headers:{'X-Picker':'1'},body:b}).catch(()=>{})}
document.addEventListener('visibilitychange',()=>{if(document.hidden){wyslij();if(od){widac+=now()-od;od=0}}else od=now()});
addEventListener('pagehide',wyslij);setInterval(()=>{if(!document.hidden)wyslij()},12e4);
return{ekran:wejdz,pytam,wyslij}})();
"""

CSS = r"""
.pan:has(>#wy:not([hidden])){max-width:1240px}#wy{gap:18px}#wy .tabs{border-bottom:1px solid var(--line)}#wy h3{font-size:15px;font-weight:600;margin:0 0 8px}
.wyk{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}.wyk>div{background:var(--card);border-radius:12px;padding:12px 14px;display:grid;gap:2px;align-content:start}.wyk b{font-size:24px;font-weight:600;line-height:1.25}.wyk span,.wyk small{font-size:13px;color:var(--dim)}.wyk small.zle{color:var(--bad)}
.wyw{background:var(--card);border-radius:12px;padding:14px 16px}.wyw ul{margin:0;padding-left:18px;display:grid;gap:5px;font-size:14px}
.wyb{display:flex;gap:2px;height:24px}.wyb i{border-radius:3px;min-width:2px;background:var(--k)}.wyb.ma{height:10px}.wyl{display:grid;grid-template-columns:repeat(auto-fit,minmax(215px,1fr));gap:4px 22px;margin-top:10px;font-size:14px}.wyl div{display:flex;align-items:center;gap:8px}.wyl i{width:10px;height:10px;border-radius:3px;background:var(--k);flex:none}.wyl span{flex:1}
#wy table td{height:38px}#wy td:last-child{text-align:left}#wy .p{text-align:right}#wy th.p:last-child{padding-right:4px}#wy td.p:last-child{text-align:right}.wyt{overflow-x:auto}#wy table td:first-child{overflow-wrap:anywhere}
.wyd{display:flex;align-items:flex-end;gap:2px;height:110px;border-bottom:1px solid var(--line)}.wyd>div{flex:1;max-width:46px;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;font-size:12px;color:var(--dim)}.wyd i{width:100%;max-width:24px;border-radius:4px 4px 0 0;background:#338ced;min-height:2px}.wyo{display:flex;gap:2px;font-size:12px;color:var(--dim)}.wyo span{flex:1;max-width:46px;text-align:center;white-space:nowrap}
#wyq{position:fixed;z-index:30;pointer-events:none;background:var(--up);border:1px solid var(--line);border-radius:8px;padding:6px 10px;font-size:13px;max-width:300px;white-space:pre-line;box-shadow:0 8px 24px #000a}
"""

HTML = r"""<div class="stack" id="wy" hidden><div class="row"><h2>Wydajność</h2><span class="chips" id="wyo" role="group" aria-label="Okres"></span><span class="gap"></span><button type="button" id="wyr">Kopiuj raport</button><button class="bare" type="button" id="wyc">Wyczyść dane</button></div>
<div class="wyw" id="wyn" hidden></div><div class="tabs" id="wyz" role="tablist" aria-label="Co pokazać"></div><div class="stack" id="wyp" role="tabpanel" style="gap:22px"></div>
<p class="dim s">Pomiary zbierają się same podczas zwykłego używania i zostają na tym komputerze przez 60 dni. Raport możesz wkleić w rozmowie z Claude: nie ma w nim tytułów filmów. „Typowo” to wartość środkowa, więc pojedynczy wyjątek jej nie psuje.</p></div>"""

JS = r"""
const WYD=(()=>{
let d=null,dni=+localStorage.wydDni||7,co=localStorage.wydCo||'napisy',timer=0,last='',tip=null,pewny=0;
const KOL={plik:'#338ced',bazy:'#e76624',dzwiek:'#00a888',dopasowanie:'#d28e05',wbudowanie:'#e24d8b',inne:'#777188'},
 WYN={ok:'pasują',niepewne:'niepewne',brak:'nie znaleziono',blad:'błąd',limit:'limit bazy',anulowane:'anulowano'},RODZ={pobranie:'po pobraniu',naprawa:'naprawa',kontrola:'sprawdzenie'},
 EKR={szukaj:'Szukaj',tytul:'Serial i odcinki',watchlista:'Watchlista',seriale:'Seriale',biblioteka:'Biblioteka',pozycja:'Tytuł w bibliotece',kolekcje:'Kolekcje',zrzuty:'Zrzuty ekranu',mangi:'Mangi',czytaj:'Czytnik mang',historia:'Historia',podsumowanie:'Podsumowanie roku',rekomendacje:'Rekomendacje',obejrzane:'Obejrzane',napisy:'Napisy w bibliotece',pobieranie:'Pobieranie',ustawienia:'Ustawienia',ogladaj:'Odtwarzacz',tv:'Tryb telewizorowy'},
 API={jobs:'Stan pobierania',partie:'Stan partii',miejsce:'Wolne miejsce',update:'Sprawdzenie wersji',state:'Ustawienia',search:'Wyszukiwanie tytułu',przegladaj:'Przeglądanie',episodes:'Lista odcinków',opisy:'Polskie opisy',streams:'Szukanie źródeł',season:'Stan sezonu','zapis: season':'Stan sezonu',watchlist:'Watchlista',postep:'Obejrzane',obserwowane:'Nowe odcinki',biblioteka:'Biblioteka','zapis: biblioteka/odswiez':'Odświeżenie biblioteki','biblioteka/pozycja':'Tytuł w bibliotece','biblioteka/obejrzane':'Sprzątanie obejrzanych',historia:'Historia',podsumowanie:'Podsumowanie roku',rekomendacje:'Rekomendacje','rekomendacje/film':'Uzasadnienie rekomendacji','rekomendacje/listy':'Listy do quizu',kontrola:'Napisy w bibliotece','kontrola/pliki':'Sprawdzanie napisów pliku','odtwarzacz/film':'Start filmu w odtwarzaczu','zapis: zrzut':'Zapis zrzutu ekranu',zrzuty:'Galeria zrzutów','zrzuty/plik':'Obrazek w galerii zrzutów','odtwarzacz/odcinki':'Odcinki w odtwarzaczu','odtwarzacz/segmenty':'Openingi i endingi','odtwarzacz/ostatnie':'Ostatnio oglądane','zapis: odtwarzacz/pozycja':'Zapis miejsca w filmie','zapis: odtwarzacz/otworz':'Otwarcie filmu','tv/stan':'Stan telewizora','zapis: tv/szukaj':'Szukanie telewizorów','zapis: download':'Dodanie pobrania',zdalny:'Dostęp zdalny',gdzie:'Wybór folderu'},
 ma=x=>x!==null&&x!==undefined,sek=x=>!ma(x)?'–':x>0&&x<.95?Math.max(10,Math.round(x*100)*10)+' ms':x<10?dec(x.toFixed(1))+' s':x<90?Math.round(x)+' s':`${Math.floor(Math.round(x)/60)} min ${Math.round(x)%60} s`,ms=x=>!ma(x)?'–':x<1000?Math.round(x)+' ms':dec((x/1000).toFixed(1))+' s',pr=x=>ma(x)?x+'%':'–',
 plikow=n=>many(n,'plik','pliki','plików'),ocena=(x,dobrze,slabo,wiecej)=>!ma(x)?'':(wiecej?x>=dobrze:x<=dobrze)?'✓ dobrze':(wiecej?x>=slabo:x<=slabo)?'~ średnio':'! słabo',
 zmiana=(x,p)=>{if(!ma(x)||!p)return'';const r=Math.round(100*(x-p)/p);return Math.abs(r)<3?'bez zmian od poprzedniego okresu':`${Math.abs(r)}% ${r<0?'szybciej':'wolniej'} niż w poprzednim okresie`};
const kafel=(n,w,...pod)=>el('div',{},el('span',{textContent:n}),el('b',{textContent:w}),...pod.filter(Boolean).map(t=>el('small',{className:t[0]==='!'?'zle':'',textContent:t}))),kafle=(...k)=>el('div',{className:'wyk'},...k),
 sekcja=(t,...c)=>el('div',{},el('h3',{textContent:t}),...c),pusto=t=>el('p',{className:'dim',textContent:t});
// kolumny: [nagłówek, funkcja, liczba?]
const tabela=(kol,w)=>el('div',{className:'wyt'},el('table',{},el('thead',{},el('tr',{},...kol.map(([n,,p])=>el('th',{className:p?'p':'',textContent:n})))),el('tbody',{},...w.map(x=>el('tr',{},...kol.map(([,f,p])=>{const v=f(x);return el('td',{className:p?'p n':''},v instanceof Node?v:String(v))}))))));
const wiecej=(kol,w,n)=>{const b=el('div',{},tabela(kol,w.slice(0,n)));if(w.length>n)b.append(el('p',{style:'padding-top:10px'},el('button',{type:'button',className:'sm',textContent:`Pokaż wszystkie (${w.length})`,onclick:()=>b.replaceChildren(tabela(kol,w))})));return b};
function pasek(cz,skala,maly){const b=el('div',{className:'wyb'+(maly?' ma':'')});if(maly)b.style.width=Math.max(3,skala*100)+'%';const s=cz.filter(c=>c.s>0);b.setAttribute('role','img');b.setAttribute('aria-label',s.map(c=>`${c.nazwa}: ${sek(c.s)}`).join(', '));
 for(const c of s){const i=el('i');i.style.cssText=`flex:${c.s} 1 0;--k:${KOL[c.id]}`;i.dataset.tip=`${c.nazwa}\n${sek(c.s)}`;b.append(i)}return b}
const legenda=(cz,liczby)=>el('div',{className:'wyl'},...cz.map(c=>{const i=el('i');i.style.setProperty('--k',KOL[c.id]);return el('div',{},i,el('span',{textContent:c.nazwa}),...(liczby?[el('b',{className:'n',textContent:sek(c.s)}),el('span',{className:'dim n',style:'flex:0 0 38px;text-align:right',textContent:c.proc+'%'})]:[]))}));
function napisy_(n){const out=[],e=n.etapy,ok=n.wyniki.ok||0,raz=Object.values(n.wyniki).reduce((a,b)=>a+b,0)-(n.wyniki.anulowane||0);
 if(!n.ile&&!n.ostatnie.length)return[pusto('Nie ma jeszcze pomiarów napisów z tego okresu. Pierwszy pojawi się po następnym pobraniu z napisami.')];
 out.push(kafle(kafel('Typowy czas na plik',sek(n.typowo),zmiana(n.typowo,n.przedtem)||`z ${n.ile} ${n.ile===1?'pliku':'plików'}`,n.ile>1&&'najdłużej '+sek(n.najdluzej)),kafel('Napisy pasują',raz?Math.round(100*ok/raz)+'%':'–',raz&&`${ok} z ${raz}`,...Object.entries(n.wyniki).filter(([k])=>!['ok','anulowane'].includes(k)).map(([k,v])=>`${WYN[k]}: ${v}`)),
  kafel('Odczyt filmu z dysku',ma(n.odczyt)?Math.round(n.odczyt)+' MB/s':'–',ma(n.zapis)&&`wbudowanie: ${Math.round(n.zapis)} MB/s`,n.zawczasu&&`przeczytane zawczasu: ${n.zawczasu}`),kafel('Czekanie w kolejce',sek(n.czekal),'poza czasem na plik',n.drugi.ile&&`drugi silnik: ${n.drugi.ile} razy, śr. ${sek(n.drugi.s)}`,n.trzeci.ile&&`trzeci silnik: ${n.trzeci.ile} razy, śr. ${sek(n.trzeci.s)}`)));
 if(n.ile)out.push(sekcja('Na co schodzi czas, średnio na plik',pasek(e),legenda(e,true)));
 if(n.dni.length>1){const m=Math.max(...n.dni.map(x=>x.s));out.push(sekcja('Typowy czas na plik, dzień po dniu',el('div',{className:'wyd'},...n.dni.map((x,i)=>{const k=el('i');k.style.height=x.s/m*82+'%';const c=el('div',{},...(x.s===m||i===n.dni.length-1?[sek(x.s)]:[]),k);c.dataset.tip=`${dzien(x.dzien)}\n${sek(x.s)}, ${plikow(x.ile)}`;return c})),
  el('div',{className:'wyo'},...n.dni.map((x,i)=>el('span',{textContent:n.dni.length<=10||!i||i===n.dni.length-1?dzien(x.dzien):''})))))}
 if(n.bazy.length)out.push(sekcja('Bazy napisów',tabela([['Baza',x=>x.nazwa],['Pytana o pliki',x=>x.pliki,1],['Czas na plik',x=>sek(x.s),1],['Coś znalazła',x=>x.znalazla,1],['Dała pasujące',x=>x.wybrana,1],['Błędy',x=>x.bledy,1]],n.bazy)));
 if(n.kontrola.ile)out.push(pusto(`Sprawdzanie biblioteki: ${plikow(n.kontrola.ile)}, typowo ${sek(n.kontrola.typowo)} na plik.`));
 const naj=Math.max(...n.ostatnie.map(x=>x.s),1),cz=x=>e.map(c=>({...c,s:c.id==='inne'?Math.max(0,x.s-Object.values(x.kroki).reduce((a,b)=>a+b,0)):x.kroki[c.id]||0}));
 out.push(sekcja('Ostatnie pliki',wiecej([['Plik',x=>x.nazwa],['Kiedy',x=>el('span',{className:'dim n',textContent:new Date(x.t*1000).toLocaleString('pl',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})})],['Praca',x=>RODZ[x.co]],['Wynik',x=>x.co==='kontrola'&&x.wynik==='ok'?'sprawdzone':x.co==='naprawa'&&x.wynik==='ok'?'naprawione':WYN[x.wynik]+(x.bazy.length?`, ${x.bazy[0]}`:'')],['Czas',x=>sek(x.s),1],['Etapy',x=>{const w=el('div',{style:'width:clamp(90px,16vw,300px)'});w.append(pasek(cz(x),x.s/naj,true));return w}]],n.ostatnie,8)));
 return out}
const dzien=s=>{const[,m,x]=s.split('-');return`${+x}.${m}`};
function strona_(s,start){if(!s.ekrany.length&&!s.ile_startow)return[pusto('Nie ma jeszcze pomiarów strony z tego okresu. Pierwsze pojawią się po paru minutach używania.')];
 const out=[kafle(kafel('Wczytanie strony',ms(s.widac),ocena(s.widac,2500,4000),s.ile_startow&&many(s.ile_startow,'otwarcie','otwarcia','otwarć')),kafel('Reakcja na kliknięcie',ms(s.klik),ocena(s.klik,200,500),zmiana(s.klik,s.klik_przedtem)||s.ile_klik&&`trzy czwarte z ${s.ile_klik} jest szybszych`),
  kafel('Płynność przewijania',pr(s.plynnosc),ocena(s.plynnosc,95,85,true),ma(s.klatki)&&`${s.klatki} klatek na sekundę`),kafel('Zacięcia na 10 minut',ma(s.na10min)?dec(s.na10min):'–',s.zaciecia?`razem ${s.zaciecia}, czyli ${sek(s.zaciecia_s)}`:'bez zacięć',`z ${dec(s.minuty)} min używania`))];
 if(s.ekrany.length)out.push(sekcja('Ekran po ekranie',tabela([['Ekran',x=>EKR[x.nazwa]||x.nazwa],['Wejścia',x=>x.wejscia,1],['Pokazanie',x=>ms(x.reakcja),1],['Pełne dane',x=>ms(x.dane),1],['Kliknięcia',x=>ms(x.klik),1],['Płynność',x=>pr(x.plynnosc),1],['Zacięcia',x=>x.zaciecia,1],['Najdłuższe',x=>x.zaciecia?ms(x.najgorsze):'–',1]],s.ekrany),
  el('p',{className:'dim s',style:'padding-top:8px',textContent:'„Pokazanie” to czas do pierwszej zmiany po wejściu na ekran, a „Pełne dane” do chwili, gdy skończy się jego wczytywanie. Zacięcie to klatka dłuższa niż 50 ms.'})));
 if(s.winne.length)out.push(sekcja('Co zacina stronę',tabela([['Funkcja w kodzie strony',x=>x.nazwa],['Ile razy',x=>x.ile,1],['Razem',x=>ms(x.suma),1],['Najdłużej',x=>ms(x.max),1]],s.winne)));
 return out}
function zrodla_(z){const p=z.pobieranie,out=[kafle(kafel('Typowa szybkość pobierania',ma(p.typowo)?dec(p.typowo.toFixed(1))+' MB/s':'–',p.ile?`${plikow(p.ile)}, ${dec(p.gb)} GB`:'brak pobrań w tym okresie',ma(p.najlepiej)&&`najlepiej ${dec(p.najlepiej)} MB/s`),kafel('Uruchomienie aplikacji',sek(z.start.typowo),z.start.ile&&many(z.start.ile,'raz','razy','razy')))];
 const kol=n=>[[n,x=>x.nazwa],['Ile razy',x=>x.ile,1],['Typowo',x=>ms(x.typowo),1],['Wolne (co dwudzieste)',x=>ms(x.wolne),1],['Najdłużej',x=>ms(x.max),1],['Błędy',x=>x.bledy,1]];
 if(z.siec.length)out.push(sekcja('Dodatki i strony, z których korzysta aplikacja',tabela(kol('Skąd'),z.siec)));
 if(z.api.length)out.push(sekcja('Odpowiedzi aplikacji',wiecej(kol('Co'),z.api.map(x=>({...x,nazwa:API[x.nazwa]||x.nazwa})),12)));return out}
const ZAK={napisy:['Napisy',()=>napisy_(d.napisy)],strona:['Płynność strony',()=>strona_(d.strona)],zrodla:['Pobieranie i źródła',()=>zrodla_(d)]};
function show(){if(!ZAK[co])co='napisy';
 $('wyo').replaceChildren(...[[1,'Dziś'],[7,'7 dni'],[30,'30 dni']].map(([n,t])=>{const b=el('button',{type:'button',className:'chip',textContent:t,onclick:guard(async()=>{dni=n;localStorage.wydDni=n;await load(true);[...$('wyo').children].find(x=>x.getAttribute('aria-pressed')==='true')?.focus()})});b.setAttribute('aria-pressed',dni===n);return b}));
 $('wyz').replaceChildren(...Object.entries(ZAK).map(([k,[t]])=>{const b=el('button',{type:'button',role:'tab',textContent:t,onclick:()=>{co=k;localStorage.wydCo=k;show();$('wyz').querySelector('[aria-selected=true]').focus()}});b.setAttribute('aria-selected',co===k);return b}));
 const w=d.wnioski;$('wyn').hidden=!w.length;$('wyn').replaceChildren(el('h3',{textContent:'Co najbardziej warto poprawić'}),el('ul',{},...w.map(x=>el('li',{textContent:x.tekst.replace(/„([a-z]+)”/,(a,n)=>`„${EKR[n]||n}”`)}))));
 $('wyp').replaceChildren(...ZAK[co][1]());last=slad();dymek()}
// odświeżamy tylko wtedy, gdy zmieniło się to, co widać
const slad=()=>JSON.stringify([d.okres,d.wnioski,co==='napisy'?d.napisy:co==='strona'?d.strona:[d.siec,d.pobieranie]]);
async function load(all){clearTimeout(timer);d=await api('wydajnosc?dni='+dni);if(all||slad()!==last)show();if(location.hash==='#ustawienia/wydajnosc')timer=setTimeout(()=>document.hidden?enter():load().catch(()=>{}),15e3)}
const enter=()=>{clearTimeout(timer);timer=setTimeout(()=>load(true).catch(e=>msg(e.message,1)),0)};
function dymek(t,x,y){if(!t){tip?.remove();tip=null;return}if(!tip)document.body.append(tip=el('div',{id:'wyq'}));tip.textContent=t;const r=tip.getBoundingClientRect();tip.style.left=Math.max(8,Math.min(innerWidth-r.width-8,x+12))+'px';tip.style.top=(y-r.height-12<8?y+16:y-r.height-12)+'px'}
$('wyp').onpointermove=e=>dymek(e.target.closest('[data-tip]')?.dataset.tip,e.clientX,e.clientY);$('wyp').onpointerleave=()=>dymek();
$('wyr').onclick=guard(async()=>{const t=(await api('wydajnosc/raport?dni='+dni)).text;try{await navigator.clipboard.writeText(t)}catch{throw Error('Przeglądarka nie pozwoliła skopiować raportu. Kliknij stronę i spróbuj jeszcze raz.')}msg('Raport skopiowany. Wklej go w rozmowie.')});
$('wyc').onclick=guard(async()=>{const b=$('wyc');clearTimeout(pewny);if(b.textContent==='Wyczyść dane'){b.textContent='Na pewno wyczyścić?';pewny=setTimeout(()=>b.textContent='Wyczyść dane',4000);return}b.textContent='Wyczyść dane';await api('wydajnosc',{});await load(true);msg('Dane wyczyszczone.')});
return{enter,leave:()=>{clearTimeout(timer);dymek()}}})();
"""
