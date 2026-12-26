"""Ekran „Pomylone sezony”: odcinki, które są tym samym nagraniem co odcinek z wcześniejszego sezonu."""

HTML = r"""<section class="view" id="pm" hidden aria-label="Pomylone sezony"><div class="row"><button type="button" id="pmx" data-ic="back">Wróć</button><h1>Pomylone sezony</h1><span class="gap"></span><button type="button" id="pms" class="main"></button></div>
<div class="stack" style="gap:8px"><p class="dim s" id="pmm" role="status"></p><progress id="pmp" aria-label="Postęp sprawdzania" style="max-width:560px" hidden></progress></div><div class="fill" id="pmt"></div></section>"""

JS = r"""
const PML=(()=>{let d={items:[]},timer=0,last='';
const nr=f=>`S${String(f.season).padStart(2,'0')}E${String(f.episode).padStart(2,'0')}`,on=()=>location.hash==='#pomylone',
 order=async(co,ids)=>{await api('pomylone',{do:co,ids});await load()};
async function load(){clearTimeout(timer);d=await api('pomylone');show();if(on())timer=setTimeout(()=>load().catch(()=>{}),d.busy?1500:15000)}
function show(){const l=d.items,b=$('pms'),m=$('pmm'),p=$('pmp');
 b.textContent=d.busy?d.stopping?'Kończę…':'Zatrzymaj':d.ever?'Sprawdź ponownie':'Sprawdź anime';b.disabled=d.stopping;b.className=d.busy||l.length?'':'main';
 p.hidden=!d.busy||!d.of;if(d.of){p.max=d.of;p.value=d.n}
 m.className=d.error&&!d.busy?'err s':'dim s';
 m.textContent=d.busy?(d.of?`Porównuję dźwięk odcinków: ${d.n} z ${d.of}`:'Zaczynam')+(d.now?` · ${d.now}`:''):d.error||(!d.ever&&!d.checked?'Porównam dźwięk odcinków o tym samym numerze z różnych sezonów anime, np. S02E06 z S01E06. Jeśli to samo nagranie jest w dwóch sezonach, jeden plik jest pomylony. Sprawdzanie niczego nie usuwa.':
  [l.length?`Pomylone: ${many(l.length,'para','pary','par')}. Obejrzyj oba pliki i usuń ten, który jest w złym sezonie. Potem brakujący odcinek pobierzesz na stronie serialu.`:'Nie znalazłem pomylonych odcinków.',`Porównane: ${many(d.checked,'para','pary','par')}.`,d.left?`Do sprawdzenia: ${d.left}.`:'',d.failed?`Nie udało się porównać: ${d.failed}.`:'',
   d.alone?`${many(d.alone,'odcinka','odcinków','odcinków')} dalszych sezonów nie da się sprawdzić, bo nie masz odcinka o tym numerze z wcześniejszego.`:''].filter(Boolean).join(' '));
 const s=JSON.stringify(l);if(s===last)return;last=s;const y=$('pmt').scrollTop;
 const cell=(x,f)=>{const n=`„${x.name}” ${nr(f)}`,go=el('button',{type:'button',textContent:'Oglądaj',disabled:!f.there,onclick:()=>watch(f.path)}),del=el('button',{type:'button',textContent:'Usuń',disabled:!f.there,onclick:()=>libDel({files:[f]},[f],n,0,load)});go.ariaLabel='Oglądaj '+n;del.ariaLabel='Usuń '+n;
  return el('td',{title:f.path},el('div',{className:'row',style:'gap:8px'},el('b',{textContent:nr(f)}),el('span',{className:'dim',textContent:sz(f.size)}),go,del))};
 $('pmt').replaceChildren(...(l.length?[el('table',{},el('thead',{},el('tr',{},...['Tytuł','Zapisany jako','To samo nagranie co',''].map((t,i)=>el('th',{textContent:t,style:i?'':'width:30%'})))),
  el('tbody',{},...l.map(x=>el('tr',{},el('td',{},el('label',{style:'cursor:default'},...thumb(x.poster),el('span',{textContent:x.name}))),cell(x,x.file),cell(x,x.same),
   el('td',{},el('button',{type:'button',textContent:'To nie pomyłka',onclick:guard(()=>order('zostaw',[x.id]))}))))))]:[]));$('pmt').scrollTop=y}
$('pmx').onclick=()=>location.hash='#biblioteka';$('pmb').onclick=()=>location.hash='#pomylone';$('pms').onclick=guard(()=>order(d.busy?'stop':'sprawdz'));
return{enter:()=>load().catch(e=>msg(e.message,1)),leave:()=>clearTimeout(timer)}})();
"""
