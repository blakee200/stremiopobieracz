"""Zakładka „Rekomendacje”: propozycja z uzasadnieniem, quizy i listy tytułów. Style, elementy i skrypt wstawiane do PAGE."""

CSS = r"""
#rk{position:relative;border-radius:16px;overflow:hidden;background:var(--card);display:grid;grid-template-columns:minmax(150px,250px) minmax(0,1fr);gap:28px;padding:28px;align-items:start;max-width:1280px;isolation:isolate}
#rk .bg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:center 20%;opacity:.3;z-index:-1;mask-image:linear-gradient(90deg,#0003,#000)}
#rk h2{font-size:32px;font-weight:700;line-height:1.15;overflow-wrap:anywhere}#rk .stack{gap:16px;max-width:76ch}#rk ul{margin:0;padding:0;list-style:none;display:grid;gap:8px}#rk li{display:grid;grid-template-columns:20px 1fr;gap:8px}#rk li::before{content:"✓";color:var(--ok);font-weight:700}
#rk blockquote{margin:0;padding:10px 14px;background:#0b0a11b3;border-radius:10px;overflow-wrap:anywhere}#rk blockquote footer{margin-top:4px;font-size:13px;color:var(--dim)}#rk .main{height:46px;padding:0 24px}
#rq{max-width:820px;display:grid;gap:18px;padding:6px 4px 24px}#rq h2{font-size:26px}#rq progress{height:6px}#rq .o{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}#rq .o button{height:auto;min-height:68px;padding:12px 18px;text-align:left;white-space:normal;background:var(--card);border-color:var(--line)}#rq .o button:hover:enabled{border-color:var(--acc2);background:var(--up)}#rq .o small{display:block;font-weight:400;font-size:13px;color:var(--dim)}
#ra .grid{grid-template-columns:repeat(auto-fill,minmax(120px,150px))}#ra h2{margin:24px 0 10px}
#rl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:28px;max-width:1280px;align-items:start;padding-bottom:24px}#rl .stack{gap:12px}#rl ul{margin:0;padding:0;list-style:none}#rl li{display:flex;gap:12px;align-items:center;justify-content:space-between;padding:9px 0;border-bottom:1px solid var(--line)}#rl textarea{font:inherit;color:inherit;background:var(--up);border:1px solid var(--line);border-radius:10px;padding:10px 14px;width:100%;min-height:180px;resize:vertical}#rl input{width:100%}
@media(max-width:760px){#rk{grid-template-columns:minmax(0,1fr);padding:18px;gap:16px}#rk>.pst{width:120px}#rk h2{font-size:25px}#rq .o{grid-template-columns:minmax(0,1fr)}#rl textarea{font-size:16px}nav>button[data-v=rekomendacje]{font-size:0}nav>button[data-v=rekomendacje]::after{content:"Polecane";font-size:10.5px}}
"""

NAV = ('<button type="button" data-v="rekomendacje"><svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" '
       'stroke-linejoin="round" aria-hidden="true"><path d="M10 2.5l2.3 4.8 5.2.7-3.8 3.6.9 5.2-4.6-2.5-4.6 2.5.9-5.2L2.5 8l5.2-.7z"/></svg>Rekomendacje</button>')

HTML = r"""<section class="view" id="rek" hidden aria-label="Rekomendacje"><div class="row"><h1>Rekomendacje</h1><span class="tabs" role="tablist" aria-label="Rekomendacje"><button type="button" role="tab" data-r="">Propozycja</button><button type="button" role="tab" data-r="quiz">Quiz</button><button type="button" role="tab" data-r="listy">Listy</button></span></div>
<div class="row" id="rs_"><span class="chips" id="rd" role="group" aria-label="Dział"></span><span class="gap"></span><span class="chips" id="rz" role="group" aria-label="Skąd tytuły"></span></div>
<p class="dim s" id="rm" role="status"></p><div class="fill"><div id="rq" hidden></div><div id="rk" hidden></div><div id="ra"></div><div id="rl" hidden></div></div></section>"""

JS = r"""
// ---------- rekomendacje i quizy ----------
const REK=(()=>{
const SEC={film:['Filmy','film','filmy','filmów'],serial:['Seriale','serial','seriale','seriali'],anime:['Anime','tytuł','tytuły','tytułów']},SRC_={odkrycia:'Odkrycia',biblioteka:'Z biblioteki',watchlista:'Z watchlisty',ebert:'Great Movies Eberta',czan:'Z 4chana'};
const data={},at={},box=$('rk'),saved=(k,o,d)=>o[localStorage[k]]?localStorage[k]:d;let sec=saved('rekSec',SEC,'film'),src=saved('rekSrc',SRC_,'odkrycia'),tab='',shown='',n=0,lt=0;
const fit=k=>k==='ebert'?sec==='film':k!=='czan'||sec!=='serial',from=()=>fit(src)?src:'odkrycia';     // seriali z 4chana baza nie ma, a Ebert pisał o filmach
const call=(s,ids)=>api(`rekomendacje?section=${sec}&source=${s}`+(ids?'&ids='+ids.map(encodeURIComponent).join(','):'')),say=(t,e)=>{$('rm').textContent=t||'';$('rm').className=e?'err s':'dim s'};
const count=x=>many(x,...SEC[sec].slice(1)),min=m=>m>=60?Math.floor(m/60)+' godz.'+(m%60?' '+m%60+' min':''):m+' min';
// ile sezonow i odcinkow: zawsze przy serialu, na karcie i na kafelku
const size=f=>f.kind!=='series'?'':[f.seasons&&many(f.seasons,'sezon','sezony','sezonów'),f.episodes&&many(f.episodes,'odcinek','odcinki','odcinków')].filter(Boolean).join(', ');
const link=(t,h)=>el('a',{href:h,textContent:t}),btn=(t,f,c='')=>el('button',{type:'button',className:c,textContent:t,onclick:guard(f)});
const clear=()=>{n++;shown='';box.hidden=true;$('rq').hidden=true;$('rl').hidden=true;$('ra').replaceChildren();clearTimeout(lt)};
const note=(...c)=>{box.hidden=true;shown='';$('ra').replaceChildren(el('div',{className:'row'},...c))};
async function load(s,force){const k=sec+s;if(!data[k]||force||Date.now()-at[k]>3e5){say(sec==='film'?'Sprawdzam oceny na Letterboxd…':'Wybieram tytuły…');data[k]=await call(s);at[k]=Date.now()}say(data[k].error);return data[k]}
// ---- karta: tytul, powody i przyciski ----
function action(m){const get=()=>pick(m.kind,{id:m.id,name:m.name,year:m.year,poster:m.poster,runtime:m.minutes});
 if(m.local)return m.kind==='series'?btn('Wybierz odcinek',()=>location.hash='#biblioteka/'+encodeURIComponent(m.key),'main'):btn(m.pos>5?'Wznów od '+hms(m.pos):'Oglądaj',()=>watch(m.path),'main');
 return m.state==='busy'?btn('Pobiera się',()=>location.hash='#pobieranie','main'):btn('Pobierz',get,'main')}
async function card(f,more,fits=[]){const me=++n,m=await api(`rekomendacje/film?section=${sec}&key=`+encodeURIComponent(f.key));if(me!==n)return;shown=f.key;
 const end=m.kind==='movie'&&m.minutes?new Date(Date.now()+(m.minutes*60-(m.pos||0))*1e3).toLocaleTimeString('pl',{hour:'2-digit',minute:'2-digit'}):'',why=m.reasons.map(t=>[t]);
 if(fits.length)why.unshift(['Pasuje do odpowiedzi: '+fits.join(', ')+'.']);if(m.likes.length)why.push(['Trafia w Twoje ulubione gatunki: '+m.likes.map(gatPl).join(', ')+'.']);
 if(m.lists.length)why.push(['Jest na listach: ',...m.lists.flatMap((l,i)=>[i?', ':'',l.url?el('a',{href:l.url,target:'_blank',rel:'noreferrer',textContent:l.name}):l.name]),'.']);
 if(end)why.push([`Trwa ${min(m.minutes)}. ${m.local?'Włączony':'Gdyby zacząć'} teraz${m.local?' skończy':', skończy'} się około ${end}.`]);
 const bg=[];if(/^https?:/.test(m.background)){const i=el('img',{className:'bg',src:m.background,alt:''});i.onerror=()=>i.remove();bg.push(i)}
 const who=sec==='anime'?'':'reż. ';
 box.replaceChildren(...bg,pic(m),el('div',{className:'stack'},el('div',{},el('h2',{textContent:m.name}),...(size(m)?[el('b',{textContent:size(m)+(m.minutes?', po '+min(m.minutes):'')})]:[]),el('p',{className:'dim',textContent:[m.year,m.genres.slice(0,3).map(gatPl).join(', '),m.director.length&&who+m.director.slice(0,2).join(', '),m.cast.length&&'grają: '+m.cast.join(', ')].filter(Boolean).join('  ·  ')})),
  ...(m.description?[el('p',{textContent:m.description})]:[]),...(why.length?[el('b',{textContent:'Dlaczego warto'}),el('ul',{},...why.map(c=>el('li',{},el('span',{},...c))))]:[]),
  ...(m.warning?[el('p',{},el('b',{textContent:'Uwaga: '}),m.warning)]:[]),
  ...(m.reviews.length?[el('b',{textContent:'Popularne opinie z Letterboxd'}),...m.reviews.map(r=>el('blockquote',{lang:'en'},r.text,el('footer',{textContent:r.author+(r.stars?' '+r.stars:'')})))]:[]),
  el('div',{className:'row'},action(m),...more,...(m.local&&m.kind==='movie'?[btn('Szczegóły',()=>location.hash='#biblioteka/'+encodeURIComponent(m.key),'bare')]:[]),
  ...(m.essay?[el('a',{href:m.essay,target:'_blank',rel:'noreferrer',textContent:'Recenzja Rogera Eberta (po angielsku)'})]:[]),
  ...(m.kind==='movie'&&/^tt\d+$/.test(m.id)?[el('a',{href:'https://letterboxd.com/imdb/'+m.id+'/',target:'_blank',rel:'noreferrer',textContent:'Zobacz na Letterboxd'})]:[]))));box.hidden=false}
const row=(t,l,open)=>$('ra').replaceChildren(...(l.length?[el('h2',{textContent:t}),el('div',{className:'grid'},...l.map(f=>el('button',{type:'button',className:'tile',onclick:guard(async()=>{await open(f);box.scrollIntoView({block:'nearest'})})},pic(f),el('b',{textContent:f.name}),...(size(f)?[el('span',{className:'dim',textContent:size(f)})]:[]),el('span',{className:'dim',textContent:[f.year,f.lb?'★\u00a0'+dec(f.lb)+' Letterboxd':f.rating&&'★\u00a0'+dec(f.rating)+' '+f.by].filter(Boolean).join(', ')}))))]:[]));
// ---- propozycja: tytul na ekranie nie zmienia sie sam ----
async function offer(f){const at_=from(),r=data[sec+at_],l=r.items.filter(x=>!x.skipped),again=()=>offer();
 if(!r.items.length)return at_==='czan'||at_==='ebert'?note('Wszystko z tych list jest już obejrzane albo w bibliotece.'):at_==='watchlista'?r.linked?note('Na watchliście nie ma tu nic, czego jeszcze nie masz.'):note('Połącz watchlistę, a zaproponuję coś z niej.',link('Połącz','#ustawienia/watchlista')):note(r.watched?'Wszystko z tego działu biblioteki jest już obejrzane.':'W tym dziale biblioteki nie ma jeszcze nic.');
 f=f||l.find(x=>x.key===shown)||l[0];if(!f)return note('To już wszystkie propozycje na ten tydzień.',btn('Pokaż je od nowa',async()=>{await api('rekomendacje/pomin',{});await load(at_,true);await offer()},'main'));
 if(shown!==f.key)await card(f,l.length>1?[btn('Zaproponuj coś innego',async()=>{await api('rekomendacje/pomin',{key:f.key});f.skipped=true;await offer()})]:[]);
 if(shown===f.key)row('Następne w kolejce',l.filter(x=>x.key!==f.key).slice(0,8),x=>offer(x))}
// ---- quizy ----
// Odpowiedz: [tekst, opis, filtr, punkty]. Filtr odcina tytuly, punkty tylko zmieniaja ich kolejnosc.
const has=(...g)=>f=>f.genres.some(x=>g.includes(x)),tag=(...g)=>f=>f.tags.some(x=>g.includes(x)),not=t=>f=>!t(f),or=(...t)=>f=>t.some(x=>x(f)),and=(...t)=>f=>t.every(x=>x(f)),Y=f=>parseInt(f.year)||0,NOW=new Date().getFullYear(),plus=(t,x=1)=>f=>t(f)?x:0;
const MOOD=['Na co masz dziś ochotę?',['Coś do śmiechu','komedie',has('Comedy')],['Napięcie i dreszcze','thrillery, horrory, kryminały',has('Thriller','Horror','Mystery','Crime')],['Akcja i przygoda','także science fiction i fantasy',has('Action','Adventure','Sci-Fi','Fantasy','War','Western')],['Emocje','dramaty i romanse',has('Drama','Romance')]];
const YEARS=['Z jakich lat?',['Nowe','ostatnie 10 lat',f=>Y(f)>=NOW-10],['Trochę starsze','od 1990 roku',f=>Y(f)>=1990&&Y(f)<NOW-10],['Klasyka','sprzed 1990 roku',f=>Y(f)&&Y(f)<1990]];
const WHERE=['Skąd?',['Polska','od Wajdy i Zanussiego po Smarzowskiego',f=>f.region==='P'],['Europa','z Polską włącznie',f=>f.region==='E'||f.region==='P'],['Stany','',f=>f.region==='U'],['Azja','Japonia, Korea, Chiny, Indie, Iran i inne',f=>f.region==='A']];
const SURE=['Pewniak czy coś innego?',['Pewniak','najlepiej oceniane i najbliższe Twojemu gustowi',null,f=>f.gust],['Coś innego niż zwykle','dobre, ale spoza Twoich ulubionych gatunków',null,f=>1.5-2.5*f.gust-(f.show?1:0)+f.critics]];
const WITH=['Z kim oglądasz?',['Tylko ja','można sięgnąć po coś wymagającego',null,f=>f.critics*.8],['We dwoje','romanse, komedie i dramaty wyżej',null,plus(has('Romance','Comedy'))],['Ze znajomymi','komedie, akcja i dreszcze wyżej',null,plus(has('Comedy','Thriller','Horror','Action'))],['Z dziećmi','tylko kino familijne',and(has('Family'),not(has('Horror','Thriller','Crime','War')))]];
const NOPE=['Czego dziś nie chcesz?',['Przemocy i strachu','bez horrorów, wojny i kryminałów',not(has('Horror','Thriller','Crime','War'))],['Ciężkich dramatów','dramat tylko razem z komedią',f=>!has('Drama')(f)||has('Comedy')(f)],['Bardzo starych tytułów','od 1960 roku',f=>Y(f)>=1960],['Widowisk','bez kina akcji i fantasy',f=>!f.show]];
const LEN=f=>f.kind==='movie'?0:f.episodes;
const QUIZ={film:{p:[MOOD,['Ile masz czasu?',['Krótko','do 1 godz. 40 min',f=>f.minutes&&f.minutes<=100],['Normalny wieczór','do 2 godz. 15 min',f=>f.minutes&&f.minutes<=135],['Długi seans','ponad 2 godz. 15 min',f=>f.minutes>135]],YEARS],
  r:[WHERE,WITH,NOPE,['Ile masz w sobie skupienia?',['Pełne','kino, które wymaga uwagi',null,f=>f.critics+(f.minutes>130?.3:0)],['Wystarczy na dobrą historię','bez zmian w kolejności',null,()=>0],['Mało, to był długi dzień','lżejsze i krótsze wyżej',null,f=>(has('Comedy','Adventure','Family','Animation')(f)?1:0)+(f.minutes&&f.minutes<=110?.5:0)]],['Kogo dziś słuchamy?',['Krytyków','ankiety i nagrody festiwali',null,f=>f.critics*2.5],['Widzów','oceny z Letterboxd i IMDb',null,f=>((f.lb*2||parseFloat(f.rating)||6.5)-7)],['Mojego gustu','to, co zwykle Ci się podoba',null,f=>f.gust*3]]]},
 serial:{p:[MOOD,['Na jak długo?',['Miniserial','jeden sezon, do 10 odcinków',f=>f.seasons===1&&f.episodes<=10],['Na parę tygodni','do 40 odcinków',f=>f.episodes&&f.episodes<=40],['Na długo','ponad 40 odcinków',f=>f.episodes>40]],['Jak długi odcinek?',['Krótki','do 35 min',f=>f.minutes&&f.minutes<=35],['Średni','do 55 min',f=>f.minutes>35&&f.minutes<=55],['Prawie jak film','ponad 55 min',f=>f.minutes>55]]],
  r:[WHERE,['Zamknięta historia?',['Tylko zakończone','wiadomo, że jest finał',tag('Ended')],['Może jeszcze trwać','nowe odcinki mogą dojść',not(tag('Ended'))]],YEARS,WITH,NOPE]},
 anime:{p:[['Jaki klimat?',['Ciepło i spokój','codzienność i kojące historie',or(has('Slice of Life'),tag('Iyashikei'))],['Śmiech','komedie i parodie',or(has('Comedy'),tag('Parody'))],['Walka i przygoda','akcja, turnieje, wyprawy',or(has('Action','Adventure','Sports'),tag('Martial Arts','Super Power'))],['Zagadka i psychologia','tajemnice i gry umysłów',or(has('Mystery','Psychological','Thriller'),tag('Detective'))],['Wzruszenie','dramaty i romanse',has('Drama','Romance')]],
   ['Ile tego ma być?',['Film','na jeden wieczór',f=>f.kind==='movie'],['Krótka seria','do 13 odcinków',f=>LEN(f)>0&&LEN(f)<=13],['Średnia seria','od 14 do 50 odcinków',f=>LEN(f)>13&&LEN(f)<=50],['Długa seria','ponad 50 odcinków',f=>LEN(f)>50]],
   ['W jakim świecie?',['Szkoła','',or(tag('School'))],['Magia i inne światy','fantasy i isekai',or(has('Fantasy','Supernatural','Mahou Shoujo'),tag('Isekai'))],['Przyszłość','science fiction, kosmos, roboty',or(has('Sci-Fi','Mecha'),tag('Space','Cyberpunk','Post-Apocalyptic'))],['Dawne czasy','historyczne i wojskowe',tag('Historical','Military')]]],
  r:[['Jak ciężkie może być?',['Lekkie','bez tragedii, krwi i horroru',not(or(has('Horror'),tag('Tragedy','Gore')))],['Może zaboleć','z tragedią w tle',tag('Tragedy')],['Mroczne i brutalne','horror albo dużo krwi',or(has('Horror'),tag('Gore'))]],['Dla kogo pisane?',['Shounen','przygoda, przyjaźń, walka',tag('Shounen')],['Seinen','dla dorosłych widzów',tag('Seinen')],['Shoujo i josei','relacje i uczucia',tag('Shoujo','Josei')]],YEARS,['Czego dziś nie chcesz?',['Szkoły','',not(tag('School'))],['Romansu','',not(has('Romance'))],['Robotów','bez mecha',not(has('Mecha'))],['Fanserwisu','bez ecchi',not(has('Ecchi'))]]]}};
const SCOPE={wszystko:['Wszystko',()=>true],odkrycia:['Tylko odkrycia',f=>!f.local&&!f.wanted],biblioteka:['Tylko biblioteka',f=>f.local],watchlista:['Tylko watchlista',f=>f.wanted],ebert:['Tylko Great Movies Eberta',f=>f.ebert],czan:['Tylko z 4chana',f=>f.chan]};
let Q=[],mode='',all=[],hist=[],scope='wszystko';     // hist: [numer pytania, odpowiedz albo null]
const left=()=>hist.reduce((l,[,a])=>a&&a[2]?l.filter(a[2]):l,all);
async function quiz(){clear();const me=n,r=await load('wszystko');if(me!==n)return;hist=[];mode='';const cnt=k=>r.items.filter(SCOPE[k][1]).length;if(!fit(scope)||!cnt(scope))scope='wszystko';if(!r.items.length)return note('Nie ma tu jeszcze nic do wyboru.');
 const chips=el('span',{className:'chips'},...Object.entries(SCOPE).filter(([k])=>fit(k)).map(([k,[t]])=>{const b=btn(`${t} (${cnt(k)})`,()=>{scope=k;for(const x of chips.children)x.setAttribute('aria-pressed',x===b)},'chip');b.disabled=!cnt(k);b.setAttribute('aria-pressed',k===scope);return b}));
 const start=(m,t,d)=>{const q=QUIZ[sec],l=m==='r'?[...q.p,...q.r,SURE]:[...q.p,SURE];return el('button',{type:'button',onclick:guard(()=>{mode=m;Q=l;all=r.items.filter(SCOPE[scope][1]);return ask(0)})},t,el('small',{textContent:`${many(l.length,'pytanie','pytania','pytań')}, ${d}`}))};
 $('rq').replaceChildren(el('h2',{textContent:'Kilka pytań i zostaje jeden tytuł'}),el('p',{className:'dim',textContent:'Z czego wybierać?'}),chips,el('div',{className:'o'},start('p','Prosty quiz','na szybki wybór'),start('r','Rozbudowany quiz','gdy masz chwilę na dokładny wybór')));$('rq').hidden=false}
function ask(i){const l=left();while(i<Q.length&&!Q[i].slice(1).some(a=>!a[2]||(c=>c&&c<l.length)(l.filter(a[2]).length)))i++;if(i>=Q.length||l.length<2)return result();
 const q=Q[i],go=a=>{hist.push([i,a]);return ask(i+1)},gust=l.some(f=>f.gust);
 const o=q.slice(1).map(a=>{const c=a[2]?l.filter(a[2]).length:l.length,off=!c||a[0]==='Mojego gustu'&&!gust;return el('button',{type:'button',disabled:off,onclick:guard(()=>go(a))},a[0],el('small',{textContent:[a[0]==='Mojego gustu'&&!gust?'za mało wiem o tym, co lubisz':a[1],a[2]&&count(c)].filter(Boolean).join(', ')}))});
 o.push(el('button',{type:'button',onclick:guard(()=>go(null))},'Obojętnie',el('small',{textContent:'zostaje '+count(l.length)})));
 $('rq').replaceChildren(el('span',{className:'dim s',textContent:`Pytanie ${i+1} z ${Q.length}. W grze ${l.length===1?'jest':'są'} jeszcze: ${count(l.length)}.`}),el('progress',{max:Q.length,value:i,ariaLabel:'Postęp quizu'}),el('h2',{tabIndex:-1,textContent:q[0]}),el('div',{className:'o'},...o),
  el('div',{className:'row'},btn('Wstecz',()=>hist.length?ask(hist.pop()[0]):quiz(),'bare sm'),...(hist.length?[btn('Pokaż wynik już teraz',result,'bare sm')]:[])));$('rq').hidden=false;$('rq').querySelector('h2').focus()}
async function result(){const ans=hist.map(x=>x[1]).filter(Boolean),pts=f=>f.score+ans.reduce((s,a)=>s+(a[3]?a[3](f):0),0),by=l=>[...l].sort((a,b)=>pts(b)-pts(a)),me=(clear(),n);say('Wybieram…');
 let l=by(left()).slice(0,12);if(sec==='film'||l.some(f=>!f.local)){const r=await call('wszystko',l.map(f=>f.id||f.key));if(me!==n)return;data[sec+'wszystko']=r;at[sec+'wszystko']=Date.now();const keys=new Set(l.map(f=>f.key));l=by(r.items.filter(f=>keys.has(f.key)));say(r.error)}else say('');
 if(!l.length)return note('Wszystkie pasujące tytuły masz już w Jellyfinie.',btn('Powtórz quiz',quiz,'main'));
 const fits=ans.filter(a=>a[2]).map(a=>WHERE.includes(a)?a[0]:a[0].toLowerCase()),show=async f=>{const next=l[(l.indexOf(f)+1)%l.length];await card(f,[...(l.length>1?[btn('Następny pasujący',()=>show(next))]:[]),btn('Powtórz quiz',quiz)],fits);if(shown===f.key)row('Też pasują',l.filter(x=>x!==f).slice(0,8),show)};await show(l[0])}
// ---- listy ----
async function lists(r){const old=$('rl').querySelector('textarea'),me=n;r=r||await api('rekomendacje/listy');if(me!==n||tab!=='listy')return;clearTimeout(lt);
 const li=(t,c,...x)=>el('li',{},el('span',{},t),el('span',{className:'row'},el('span',{className:'dim',textContent:c}),...x)),num=c=>many(c,'tytuł','tytuły','tytułów');
 const mine=el('ul',{},...r.mine.map(x=>li(el('span',{},el('b',{textContent:x.name}),...(x.unknown.length?[el('span',{className:'dim s',textContent:' Nie rozpoznano: '+x.unknown.join(', ')})]:[])),num(x.count)+(x.left?`, jeszcze ${x.left}`:''),btn('Usuń',async()=>{const a=await api('rekomendacje/listy',{remove:x.id});for(const k in data)delete data[k];await lists(a)},'bare sm'))));
 const info=el('div',{className:'stack'},el('h2',{textContent:'Skąd biorą się propozycje'}),el('ul',{},li('Baza filmów: klasyka, nagrody, hity i polskie kino',num(r.base.film)),li('Baza seriali, oceny z IMDb',num(r.base.serial)),li('Baza anime, oceny z AniList',num(r.base.anime)),...r.kanon.map(k=>li(el('a',{href:k.url,target:'_blank',rel:'noreferrer',textContent:k.name}),num(k.count))),...r.letterboxd.map(k=>li(k.name,num(k.count)))),
  ...(r.linked?[]:[el('p',{className:'dim'},'Po połączeniu watchlisty z Letterboxd dojdą też Twoje listy i oceny widzów. ',link('Połącz','#ustawienia/watchlista'))]));
 const mineBox=[el('h2',{textContent:'Twoje listy'}),...(r.mine.length?[mine]:[el('p',{className:'dim',textContent:'Wklej tytuły z dowolnej listy, a trafią do propozycji i quizów.'})])];
 if(old){$('rl').firstChild.firstChild.replaceChildren(...mineBox);$('rl').lastChild.replaceWith(info)}
 else{const name=el('input',{id:'rln',placeholder:'Nazwa listy',ariaLabel:'Nazwa listy',maxLength:80}),text=el('textarea',{id:'rlt',ariaLabel:'Tytuły',placeholder:'Każdy tytuł w osobnym wierszu, najlepiej z rokiem:\nStalker (1979)\nPopiół i diament (1958)'});
  $('rl').replaceChildren(el('div',{className:'stack'},el('div',{className:'stack'},...mineBox),name,text,el('div',{},btn('Dodaj listę',async()=>{const a=await api('rekomendacje/listy',{name:name.value,text:text.value});name.value=text.value='';for(const k in data)delete data[k];await lists(a)},'main')),el('p',{className:'dim s',textContent:'Przyjmuje też plik CSV z eksportu Letterboxd, wklejony jako tekst. Sam link do listy nie wystarczy, bo Letterboxd nie pozwala aplikacjom pobierać swoich stron.'})),info)}
 $('rl').hidden=false;if(r.mine.some(x=>x.left))lt=setTimeout(()=>lists().catch(()=>{}),3e3);else if(old)for(const k in data)delete data[k]}
// ---- wejscie na ekran ----
const chip=(o,on,set)=>Object.entries(o).map(([k,t])=>{const b=btn(Array.isArray(t)?t[0]:t,async()=>{if(on===k)return;set(k);await enter()},'chip');b.setAttribute('aria-pressed',k===on);return b});
const enter=async k=>{const t=k===undefined?tab:['quiz','listy'].includes(k)?k:'',moved=k===undefined||t!==tab;tab=t;$('rs_').hidden=t==='listy';$('rz').hidden=t!=='';
 $('rd').replaceChildren(...chip(SEC,sec,x=>{localStorage.rekSec=sec=x}));$('rz').replaceChildren(...chip(Object.fromEntries(Object.entries(SRC_).filter(([k])=>fit(k))),from(),x=>{localStorage.rekSrc=src=x}));for(const b of $('rek').querySelectorAll('[data-r]'))b.setAttribute('aria-selected',b.dataset.r===t);
 if(moved)clear();try{if(t==='listy'){say('');return await lists()}if(t){if(moved)await quiz();return}const key=sec+from();await load(from());if(tab===t&&sec+from()===key)await offer()}catch(e){say('');throw e}};
for(const b of $('rek').querySelectorAll('[data-r]'))b.onclick=()=>{const h='#rekomendacje'+(b.dataset.r?'/'+b.dataset.r:'');if(location.hash===h)guard(enter)();else location.hash=h};
return{enter:guard(k=>enter(k||''))}})();
"""
