"""Ekran „Napisy w bibliotece”. Style, elementy i skrypt wstawiane do PAGE."""

CSS = r"""
#kn progress{max-width:560px}#knt td{vertical-align:middle}#knt td:nth-child(2) small,#knt td:nth-child(3) small{display:block;font-size:13px;overflow-wrap:anywhere}#knt td:first-child span{overflow-wrap:anywhere}
.spr{overflow-wrap:anywhere}.spr button{color:var(--fg);margin:2px 0 2px 6px}#li td:last-child{white-space:normal}#li td:last-child button{margin:2px 0}#li .sprw>td{text-align:left;height:auto;padding:0 0 10px}#li .sprw button{margin-left:6px}#li tr:has(+.sprw>td>.spr:not([hidden]))>td{border:0}#li .sprw:has(>td>.spr[hidden]){display:none}
"""

HTML = r"""<section class="view" id="kn" hidden aria-label="Napisy w bibliotece"><div class="row"><button type="button" id="knx">Wróć</button><h1>Napisy w bibliotece</h1><span class="gap"></span><button type="button" id="kns" class="main"></button></div>
<div class="stack" style="gap:8px"><p class="dim s" id="knm" role="status"></p><progress id="knp" aria-label="Postęp sprawdzania" hidden></progress><p class="dim s" id="knz"></p></div>
<div class="chips" id="knf" role="group" aria-label="Co pokazać"></div><div class="fill" id="knt"></div><div class="act" id="kngo" hidden></div></section>"""

JS = r"""
const KON=(()=>{
let d={items:[],later:[]},sel=new Set,kind='',max=100,timer=0,seen=new Set;
const LANG=()=>st.sub_lang==='pl'||!st.sub_lang?'polskich':'Twoich',
 K={przesuniete:'Przesunięte',obce:'Nie pasują',niepewne:'Niepewne',niepelne:'Niepełne',brak:'Brak napisów',osobno:'W osobnym pliku',zbedne:'Inne języki',blad:'Nie sprawdzono'},
 search=x=>x.kinds.some(k=>['brak','obce','niepewne','niepelne'].includes(k)),
 // niepewne moga byc dobre, wiec same sie nie zaznaczaja; po nieudanej probie tez nie
 auto=x=>!x.failed&&!x.kinds.some(k=>['niepewne','niepelne','blad'].includes(k)),
 what=x=>x.kinds.map(k=>k==='przesuniete'?!x.shift?'Napisy rozjeżdżają się z dźwiękiem':`Napisy ${x.shift>0?'spóźnione':'za wcześnie'} o ok. ${dec(Math.abs(x.shift).toFixed(1))} s`:k==='obce'?'Napisy nie pasują do dźwięku, raczej są do innego filmu':k==='niepewne'?'Nie wiem na pewno, czy napisy pasują':k==='niepelne'?'Napisy są tylko do części kwestii':k==='brak'?`Nie ma ${LANG()} napisów`:
  k==='osobno'?'Napisy są w osobnym pliku':k==='zbedne'?`Napisy w innych językach: ${x.langs.length>4?x.langs.slice(0,3).join(', ')+` i ${x.langs.length-3} więcej`:x.langs.join(', ')}`:x.error),
 plan=x=>{if(x.kinds.includes('blad'))return'Spróbuję przy następnym sprawdzaniu';const p=[];if(search(x))p.push('poszukam nowych napisów i wbuduję je');else if(x.kinds.includes('przesuniete'))p.push('przesunę napisy na miejsce'+(x.side.length?' i wbuduję je':''));else if(x.side.length)p.push('wbuduję je w film');
  if(x.extra)p.push('usunę inne języki');return p.join(', ').replace(/^./,c=>c.toUpperCase())},
 title=x=>x.name+(x.season!=null&&x.episode!=null?` S${String(x.season).padStart(2,'0')}E${String(x.episode).padStart(2,'0')}`:''),
 shown=()=>d.items.filter(x=>!kind||x.kinds.includes(kind)),can=x=>!x.waiting&&!x.kinds.includes('blad'),
 order=(co,paths)=>api('kontrola',{do:co,paths});
// znaki wodne w napisach znikaja same, w tle; tu widac postep i co zniklo
function marks(m){const p=$('knz'),b=(t,f)=>el('button',{type:'button',className:'sm',textContent:t,onclick:guard(f)}),f=p.contains(document.activeElement)&&document.activeElement.textContent;
 p.replaceChildren(`Znaki wodne w napisach (podpisy grup, adresy stron, reklamy) usuwam sam. Przejrzane: ${m.seen} z ${m.all}`+(m.clean?`, oczyszczone: ${m.clean}`:'')+(m.failed?`, spróbuję ponownie: ${m.failed}`:'')+'.'+(m.paused?' Wstrzymane.':m.file?` Teraz: ${m.file}.`:'')+' ',
  ...(m.clean||m.failed?[b('Co usunięto',removed),' ']:[]),...(m.paused?[b('Wznów',()=>mark('wznow'))]:m.seen<m.all?[b('Wstrzymaj',()=>mark('wstrzymaj'))]:[]));if(f)[...p.querySelectorAll('button')].find(x=>x.textContent===f)?.focus({preventScroll:true})}
const mark=async co=>{await api('znaki',{do:co});await load()};
async function removed(){const r=await api('znaki'),D=$('fix'),no=el('button',{type:'button',textContent:'Zamknij',onclick:()=>D.close()});
 D.replaceChildren(el('div',{className:'stack'},el('h2',{textContent:'Usunięte znaki wodne'}),el('div',{style:'max-height:55vh;overflow:auto'},el('table',{},el('tbody',{},...r.items.map(x=>el('tr',{},el('td',{textContent:title(x)}),el('td',{className:x.error?'err':'dim',style:'overflow-wrap:anywhere;white-space:normal',textContent:x.error?`Jeszcze nie: ${x.error}`:x.texts.join(' · ')})))))),
  el('p',{className:'dim s',textContent:'Napisy sprzed zmiany są spakowane w folderze danych aplikacji.'}),el('div',{className:'row'},el('span',{className:'gap'}),no)));D.showModal();no.focus()}
async function load(){clearTimeout(timer);const r=await api('kontrola?v='+(d.version||0));d={...d,...r};marks(r.marks);if(r.items)for(const x of r.items)if(!seen.has(x.path+x.kinds)){seen.add(x.path+x.kinds);if(auto(x))sel.add(x.path)}
 show(!!r.items);if(location.hash==='#napisy')timer=setTimeout(()=>load().catch(()=>{}),d.state||d.marks.file?1500:15000)}
function show(all){const l=d.items,run=d.state,b=$('kns'),m=$('knm'),p=$('knp');
 b.textContent=run?d.stopping?'Kończę…':'Zatrzymaj':d.ever?'Sprawdź ponownie':'Sprawdź bibliotekę';b.disabled=!!d.stopping;b.className=run||l.length?'':'main';
 const count=d.of?`${d.n} z ${d.of}`:'';
 m.className=d.error?'err s':'dim s';m.textContent=run?({przeglad:`Przeglądam pliki: ${count}`,sprawdzanie:`Porównuję napisy z dźwiękiem: ${count}`,naprawa:`Naprawiam, w kolejce: ${d.todo}`,plik:'Sprawdzam wybrany plik'}[run]||'Zaczynam')+(d.file?` · ${d.file}`:'')+(d.step?` · ${d.step}`:''):
  d.error||(!d.ever?'Sprawdzę każdy film i odcinek: czy ma napisy, czy są w środku pliku i czy pasują do dźwięku. Samo sprawdzanie niczego nie zmienia. Przy dużej bibliotece potrwa kilka godzin, ale działa w tle i zapamiętuje wyniki.':
  [`W porządku: ${many(d.good,'plik','pliki','plików')}.`,l.length?`Do poprawy: ${l.length}.`:'Nie ma nic do poprawy.',d.later.length?`Czekają na napisy: ${d.later.length}.`:'',d.unchecked?`Niesprawdzone: ${d.unchecked}.`:'',d.fixed?`Naprawione: ${d.fixed}.`:''].filter(Boolean).join(' '));
 const[a,z]=run==='naprawa'?[d.p_done,d.p_total]:[d.n,d.of];p.hidden=!run||!z;if(z){p.max=z;p.value=a}
 if(all)table()}
function table(){const l=d.items,n={},f=document.activeElement?.dataset?.k;for(const x of l)for(const k of x.kinds)n[k]=(n[k]||0)+1;if(d.later.length)n.czeka=d.later.length;if(kind&&!n[kind])kind='';if(!l.length&&n.czeka)kind='czeka';
 const have=new Set(l.filter(can).map(x=>x.path));sel=new Set([...sel].filter(p=>have.has(p)));
 const chip=(k,t,c)=>{const b=el('button',{type:'button',className:'chip',textContent:`${t} (${c})`,onclick:()=>{kind=k;max=100;table()}});b.dataset.k='f'+k;b.setAttribute('aria-pressed',kind===k);return b};
 $('knf').replaceChildren(...(l.length?[chip('','Wszystkie',l.length)]:[]),...(n.czeka?[chip('czeka','Czekają na napisy',n.czeka)]:[]),...(l.length?[...Object.keys(K).filter(k=>n[k]).map(k=>chip(k,K[k],n[k]))]:[]));
 const v=shown(),act=(x,t,f_,c='')=>{const b=el('button',{type:'button',className:c,textContent:t,onclick:guard(f_)});b.dataset.k=t+x.path;return b},y=$('knt').scrollTop;
 if(kind==='czeka'){waiting(act);$('knt').scrollTop=y;focus(f);return}
 const go=()=>{const s=v.filter(x=>sel.has(x.path)),a=$('knall');$('kngo').hidden=!l.length;if(a){const c=v.filter(can);a.checked=!!c.length&&s.length===c.length;a.indeterminate=!!s.length&&s.length<c.length}
  $('kngo').replaceChildren(el('span',{className:'grow',textContent:s.length?`Zaznaczono ${many(s.length,'plik','pliki','plików')}`:'Nic nie zaznaczono'}),el('button',{type:'button',className:'main',textContent:'Napraw zaznaczone',disabled:!s.length||d.stopping,onclick:()=>ask(s)}))};
 const box=(p,k,f_)=>{const b=el('input',{type:'checkbox',...p,onchange:e=>{f_(e.target.checked);go()}});b.dataset.k=k;return b};
 $('knt').replaceChildren(...(v.length?[el('table',{},el('thead',{},el('tr',{},el('th',{style:'width:34%'},el('label',{className:'ln'},box({id:'knall'},'all',on=>{for(const x of v)if(can(x))on?sel.add(x.path):sel.delete(x.path);table()}),'Tytuł')),el('th',{textContent:'Co jest nie tak'}),el('th',{className:'m2',textContent:'Co zrobię'}),el('th'))),
  el('tbody',{},...v.slice(0,max).map(x=>el('tr',{},el('td',{title:x.path},el('label',{},box({checked:sel.has(x.path),disabled:!can(x)},'c'+x.path,on=>sel[on?'add':'delete'](x.path)),...thumb(x.poster),el('span',{textContent:title(x)}))),
   el('td',{},...what(x).map(t=>el('div',{textContent:t})),...(x.failed?[el('small',{className:'err',textContent:'Nie naprawiono: '+x.failed})]:[])),el('td',{className:'dim m2',textContent:x.waiting?'W kolejce do naprawy':plan(x)}),
   el('td',{},act(x,'Oglądaj',()=>watch(x.path)),...(can(x)&&x.checked&&x.kinds.some(k=>['przesuniete','obce','niepewne','niepelne'].includes(k))?[' ',act(x,'Są dobre',async()=>{await order('dobre',[x.path]);await load()})]:[])))))),
  ...(v.length>max?[el('p',{style:'padding-top:12px'},el('button',{type:'button',textContent:`Pokaż więcej (${v.length-max})`,onclick:()=>{max+=100;table()}}))]:[])]:[]));
 $('knt').scrollTop=y;go();focus(f)}
const focus=f=>{if(f)[...$('kn').querySelectorAll('[data-k]')].find(b=>b.dataset.k===f)?.focus({preventScroll:true})};
// filmy, ktorym aplikacja sama poszuka napisow po odnowieniu limitu
function waiting(act){const l=d.later,free=l.filter(x=>!x.waiting);
 $('knt').replaceChildren(el('p',{className:'dim s',style:'padding:4px 0 8px',textContent:'Tych napisów nie udało się dodać z przejściowego powodu, np. przez dzienny limit bazy. Kinomat sam spróbuje jeszcze raz, gdy będzie włączony, i wbuduje napisy, które pasują.'}),
  el('table',{},el('thead',{},el('tr',{},el('th',{style:'width:30%',textContent:'Tytuł'}),el('th',{textContent:'Czemu nie ma napisów'}),el('th',{style:'width:150px',textContent:'Następna próba'}),el('th'))),
  el('tbody',{},...l.slice(0,max).map(x=>el('tr',{},el('td',{title:x.path},el('label',{},...thumb(x.poster),el('span',{textContent:title(x)}))),el('td',{className:'s',textContent:x.why}),el('td',{textContent:x.waiting?'Teraz, w kolejce':again(x.at).replace(/^./,c=>c.toUpperCase())}),
   el('td',{},...(x.waiting?[]:[act(x,'Spróbuj teraz',async()=>{await order('teraz',[x.path]);await load()}),' ',act(x,'Nie szukaj',async()=>{await order('odpusc',[x.path]);await load()})])))))),
  ...(l.length>max?[el('p',{style:'padding-top:12px'},el('button',{type:'button',textContent:`Pokaż więcej (${l.length-max})`,onclick:()=>{max+=100;table()}}))]:[]));
 $('kngo').hidden=!free.length;$('kngo').replaceChildren(el('span',{className:'grow'}),el('button',{type:'button',textContent:'Spróbuj teraz ze wszystkimi',disabled:!!d.stopping,onclick:guard(async()=>{await order('teraz',free.map(x=>x.path));await load()})}))}
function ask(s,done=load){const D=$('fix'),no=el('button',{type:'button',textContent:'Anuluj',onclick:()=>D.close()}),yes=el('button',{type:'button',className:'main',textContent:'Napraw'}),c=f=>s.filter(f).length,
 li=[[c(x=>x.kinds.includes('przesuniete')),'przesunę napisy na miejsce'],[c(search),'poszukam nowych napisów'],[c(x=>x.side.length),'wbuduję napisy w film, a osobny plik z napisami trafi do Kosza'],[c(x=>x.extra),'usunę napisy w innych językach, gdy film ma już dobre'],[c(x=>!x.mkv&&(x.side.length||x.extra||x.kinds.includes('przesuniete')||search(x))),'zamienię plik na MKV, a poprzedni trafi do Kosza']].filter(x=>x[0]);
 yes.onclick=guard(async()=>{yes.disabled=true;try{await order('napraw',s.map(x=>x.path))}finally{yes.disabled=false}for(const x of s)sel.delete(x.path);D.close();await done()});
 D.replaceChildren(el('div',{className:'stack'},el('h2',{textContent:`Naprawić ${many(s.length,'plik','pliki','plików')}?`}),el('ul',{style:'margin:0;padding-left:20px'},...li.map(([n,t])=>el('li',{textContent:`${many(n,'plik','pliki','plików')}: ${t}`}))),
  el('p',{className:'dim s',textContent:'Filmu nie trzeba pobierać od nowa. Obraz i dźwięk są kopiowane bez zmian, a plik jest podmieniany dopiero po sprawdzeniu gotowej kopii. Usuniętych ścieżek napisów nie da się przywrócić. Na czas pracy potrzeba na dysku miejsca na drugą kopię jednego filmu.'}),el('div',{className:'row'},el('span',{className:'gap'}),no,yes)));D.showModal();no.focus()}
$('knx').onclick=()=>location.hash='#biblioteka';$('knb').onclick=()=>location.hash='#napisy';
$('kns').onclick=guard(async()=>{await order(d.state?'stop':'sprawdz');await load()});
// przycisk i wynik przy jednym filmie albo odcinku w Bibliotece. watching: co jest teraz na ekranie
let one=0,watching=null;
function draw(f){const c=f.check,r=c.result,[b,p]=f.ui,bad=r?.kinds.length,send=(co)=>guard(async()=>{await order(co,[f.path]);await follow()});
 b.disabled=!f.there||!!c.now;b.textContent=c.now?c.now==='naprawa'?'Naprawiam…':c.now==='czeka'?'W kolejce…':'Sprawdzam…':'Sprawdź napisy';b.onclick=send('plik');
 const fit={dobre:'✓ Napisy pasują do dźwięku',obrazkowe:'Napisy są obrazkami, więc nie da się ich porównać z dźwiękiem',dubbing:'Bez napisów, ale dźwięk jest w Twoim języku'}[r?.verdict];
 p.hidden=!c.now&&!r;p.className='spr s '+(c.now||!bad&&r?.verdict!=='dobre'?'dim':fit?'own':'err');
 if(c.now)p.textContent=c.now==='czeka'?'W kolejce, zaraz zacznę':(c.step||'Zaczynam').replace(/^./,x=>x.toUpperCase());
 else if(r)p.replaceChildren([fit,...what(r)].filter(Boolean).join('. ')+(r.failed&&r.failed!==f.no_subs?.tekst?`. Nie naprawiono: ${r.failed}`:''),...(bad&&!r.kinds.includes('blad')?[' ',el('button',{type:'button',className:'sm',textContent:search(r)?'Poszukaj nowych napisów':'Napraw',disabled:!f.there,onclick:()=>ask([r],follow)})]:[]),
  ...(r.checked&&r.kinds.some(k=>['przesuniete','obce','niepewne','niepelne'].includes(k))?[' ',el('button',{type:'button',className:'sm',textContent:'Są dobre',title:'Obejrzałem i napisy pasują',onclick:send('dobre')})]:[]))}
async function follow(){clearTimeout(one);const w=watching;if(!w||libKey()!==w.key)return;const r=await api('kontrola/pliki?key='+encodeURIComponent(w.key));if(w!==watching||libKey()!==w.key)return;
 // po naprawie plik moze miec inna nazwe i inne napisy, wiec wtedy cala strona tytulu od nowa
 if(w.files.some(f=>!r[f.path]||f.check.now==='naprawa'&&!r[f.path].now)&&!document.querySelector('dialog[open]'))return w.again();
 for(const f of w.files)if(r[f.path]){const old=JSON.stringify(f.check);f.check=r[f.path];if(f.ui&&JSON.stringify(f.check)!==old)draw(f)}wait()}
const wait=()=>{clearTimeout(one);if(watching.files.some(f=>f.check.now))one=setTimeout(()=>follow().catch(()=>{one=setTimeout(()=>follow().catch(()=>{}),5000)}),1200)};
return{ui:f=>{f.ui=[el('button',{type:'button',title:'Porównaj napisy z dźwiękiem. Niczego to nie zmienia.'}),el('div',{role:'status'})];draw(f);return f.ui},watch:(key,files,again)=>{watching={key,files,again};wait()},
 enter:()=>load().catch(e=>msg(e.message,1)),leave:()=>clearTimeout(timer)}})();
"""
