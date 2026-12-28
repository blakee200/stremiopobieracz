"""Okno „Na iPada lub Maca” i lista gotowych plików na ekranie „Pobieranie”. Style i skrypt wstawiane do PAGE."""

CSS = r"""
#ofl{margin-bottom:26px}#ofl .job .top button{flex:none}#ofl .ofs{border:0;padding:16px 0 4px}#ofl .ofs b{font-size:16px}#ofl .ofi{padding-left:16px;border-left:2px solid var(--line)}.ofd .fld select{width:100%}.ofd .ln{align-items:flex-start}.ofd .ln input{margin-top:4px;flex:none}.ofd .ln small{display:block;font-size:13px;color:var(--dim)}
"""

JS = r"""
// ---------- na iPada i Maca ----------
const OFL=(()=>{let on=false,timer=0,mark='',items=[];const REMOTE=document.body.classList.contains('zdalnie'),saved=()=>{try{return JSON.parse(localStorage.offline||'{}')}catch{return{}}};
 // rest: caly sezon, do ktorego nalezy odcinek
 const button=(files,text='Na iPada lub Maca',rest=[],cls='')=>el('button',{type:'button',className:cls,textContent:naMaca(text),title:'Przygotuj plik do oglądania bez internetu',disabled:!files.some(f=>f.there),onclick:guard(()=>open(files.filter(f=>f.there),rest.filter(f=>f.there)))});
 const left=s=>s>=3600?`ok. ${Math.floor(s/3600)} godz. ${Math.round(s%3600/60)} min`:s>=90?`ok. ${Math.round(s/60)} min`:'ok. minuty';
 // jeden plik: pelny wybor. Kilka: wspolna jakosc, a dzwiek i napisy dobiera aplikacja
 // Mac: tylko jakosc. Oryginal idzie od razu, bo program ma wlasny odtwarzacz, a mniejszy plik komputer musi najpierw przeliczyc
 function forMac(files){const D=$('fix'),n=files.length,q=el('select',{},...[[0,'oryginalna, najszybciej'],[1080,'1080p'],[720,'720p, mniejszy plik'],[480,'480p, najmniejszy plik']].map(([v,t])=>el('option',{value:v,textContent:t}))),info=el('p',{className:'dim s'});
  q.onchange=()=>info.textContent=+q.value?'Komputer musi najpierw przeliczyć film, więc pobieranie ruszy później.':'Pobieranie rusza od razu.';q.onchange();
  D.replaceChildren(el('form',{className:'stack ofd',onsubmit:guard(async e=>{e.preventDefault();const x=await api('offline',{paths:files.map(f=>f.path),q:+q.value,burn:false,...(!+q.value&&window.KOMADO_MAC.oryginal?{orig:true}:{})});MAC.postMessage({co:'pobierz',ids:x.ids||[]});D.close();
    msg(`Pobieram na tego Maca${n>1?': '+many(n,'plik','pliki','plików'):''}. Postęp jest w zakładce „Na tym Macu”.`);if(on)load()})},
   el('h2',{textContent:'Na tego Maca'+(n>1?': '+many(n,'plik','pliki','plików'):'')}),el('label',{className:'fld'},'Jakość',q),info,
   el('div',{className:'row'},el('span',{className:'gap'}),el('button',{type:'button',textContent:'Anuluj',onclick:()=>D.close()}),el('button',{className:'main',textContent:'Pobierz'}))));D.showModal()}
 // wybor, czy napisy maja byc na stale w obrazie, jest tylko na telefonie i tablecie. iPad przedstawia sie jako Mac, ale ma ekran dotykowy
 const PHONE=navigator.maxTouchPoints>0&&/iPad|iPhone|Android|Macintosh/.test(navigator.userAgent);
 async function open(files,rest=[]){if(MAC)return forMac(files);const D=$('fix'),one=files.length===1,S=saved();let o=null;
  if(one){D.replaceChildren(el('p',{textContent:'Sprawdzam plik…'}));D.showModal();
   try{for(;;){o=await api('offline/opcje?path='+encodeURIComponent(files[0].path));if(!o.prepare)break;if(!D.open)return;D.replaceChildren(el('p',{textContent:'Przygotowuję odtwarzacz. Za pierwszym razem potrwa to chwilę…'}));await new Promise(r=>setTimeout(r,2000))}}
   catch(e){D.close();throw e}if(!D.open)return}
  const sel=(l,v)=>{const s=el('select',{},...l.map(([k,t])=>el('option',{value:k,textContent:t})));if(l.some(x=>String(x[0])===String(v)))s.value=v;return s},fld=(t,s)=>el('label',{className:'fld'},t,s);
  const named=(x,i)=>[x.name||'nieznany język',x.title,x.info,x.forced&&'tylko wymuszone',x.ok===false&&'obrazkowe'].filter(Boolean).join(', ');
  const subs=one?sel([...o.subs.map(x=>[x.i,named(x)]),['','bez napisów']],o.sub):null,audio=one&&o.audio.length>1?sel(o.audio.map(x=>[x.i,named(x)]),(o.audio.find(x=>x.i===o.pref)||o.audio.find(x=>x.main)||o.audio[0]).i):null;
  const r=(v,t,d)=>{const i=el('input',{type:'radio',name:'ofb',value:v,checked:(PHONE&&S.burn===false?'0':'1')===v,onchange:()=>quality()});return el('label',{className:'ln'},i,el('span',{},t,el('small',{textContent:d})))};
  const burn=r('1','Na stałe w obrazie','Widać je w każdym odtwarzaczu, a w anime zostają ozdobne style. Przygotowanie trwa dłużej.'),soft=r('0','Do włączenia w odtwarzaczu','Szybciej i bez zmiany obrazu, ale odtwarzacz musi umieć je pokazać.'),how=el('div',{role:'radiogroup',ariaLabel:'Jak dodać napisy',className:'stack',style:'gap:8px'},burn,soft);
  const q=el('select'),info=el('p',{className:'dim s'}),pic=()=>one&&o.subs.find(x=>x.i===subs.value)?.ok===false,burned=()=>(!one||!!subs.value)&&(burn.querySelector('input').checked||pic());
  function quality(){const keep=q.value||String(S.q??1080),names={0:'oryginalna',1080:'1080p',720:'720p, mniejszy plik',480:'480p, najmniejszy plik'};
   const l=(one?Object.keys(o.sizes).map(Number):[0,1080,720,480]).filter(x=>x||!burned()).sort((a,b)=>!a?-1:!b?1:b-a);
   q.replaceChildren(...l.map(x=>el('option',{value:x,textContent:one?(x?x+'p':`oryginalna, ${o.height}p`)+` (ok. ${big(o.sizes[x])})`:names[x]})));q.value=l.map(String).includes(keep)?keep:l.find(x=>x&&x<=1080)??l[0];
   how.hidden=!PHONE||one&&!subs.value;soft.querySelector('input').disabled=pic();if(pic())burn.querySelector('input').checked=true;
   info.textContent=one&&!o.sub&&!subs.value?'Ten plik nie ma '+(st.sub_lang==='pl'?'polskich':'Twoich')+' napisów. Możesz ich najpierw poszukać przyciskiem „Sprawdź napisy”.':pic()?'Te napisy są zapisane jako obrazki, więc da się je dodać tylko na stałe.':''}
  if(subs)subs.onchange=quality;quality();
  D.replaceChildren(el('form',{className:'stack ofd',onsubmit:guard(async e=>{e.preventDefault();const b=burn.querySelector('input').checked;localStorage.offline=JSON.stringify({burn:b,q:+q.value});
    const x=await api('offline',{paths:files.map(f=>f.path),q:+q.value,burn:b,...(one?{sub:subs.value,audio:audio?+audio.value:-1}:{})});D.close();if(location.hash==='#pobieranie')load();else location.hash='#pobieranie';msg(x.added?'Przygotowuję. Gdy plik będzie gotowy, pobierzesz go tutaj.':'Ten plik jest już na liście.')})},
   el('h2',{textContent:one?'Na iPada lub Maca':`Na iPada lub Maca: ${many(files.length,'plik','pliki','plików')}`}),el('p',{className:'dim s',textContent:'Komado zrobi osobny plik MP4, który obejrzysz bez internetu. Oryginał zostaje bez zmian.'}),
   ...(audio?[fld('Dźwięk',audio)]:[]),...(subs?[fld('Napisy',subs)]:[el('p',{className:'s',textContent:'Do każdego pliku trafią napisy w Twoim języku, jeśli je ma.'})]),how,fld('Jakość',q),info,
   el('div',{className:'row'},...(one&&rest.length>1?[el('button',{type:'button',textContent:`Cały sezon (${rest.length})`,title:'Przygotuj wszystkie pobrane odcinki tego sezonu',onclick:guard(()=>open(rest))})]:[]),el('span',{className:'gap'}),el('button',{type:'button',textContent:'Anuluj',onclick:()=>D.close()}),el('button',{className:'main',textContent:'Przygotuj'}))));if(!D.open)D.showModal()}
 const BUSY=x=>x.state==='robi'||x.state==='czeka';
 // aplikacja na Maca pobiera sama, takze po zamknieciu okna, i podaje tu stan swoich plikow: {id:{state,pct}}
 let mine={};window.komadoMac=m=>{mine=m;if(on&&!held)show()};
 const TU={czeka:'czeka na pobranie na tego Maca',siec:'czeka na połączenie',pauza:'pobieranie wstrzymane',gotowe:'jest na tym Macu',blad:'nie udało się pobrać na tego Maca'},onMac=x=>{const m=mine[x.id];return m&&(m.state==='pobiera'?`pobiera się na tego Maca: ${m.pct}%`:TU[m.state])};
 const take=x=>{if(MAC)return void MAC.postMessage({co:'pobierz',ids:[x.id]});const n=x.name.replace(/[<>:"/\\|?*%#]/g,' ')+x.ext,a=el('a',{href:'/offline/'+x.id+'/'+encodeURIComponent(n),download:n});document.body.append(a);a.click();a.remove()};
 // caly sezon: odcinki po kolei, bo przegladarka na iPadzie gubi kilka pobran zaczetych naraz. Nastepny rusza, gdy serwer wyslal poprzedni do konca
 // odcinek przygotowany dwa razy liczy sie raz (nowszy), a pobrane juz odcinki pomijamy, chyba ze pobrane sa wszystkie
 let run_=null;const todo=g=>{const l=[...new Map(items.filter(x=>x.group===g&&x.state!=='blad').map(x=>[x.path,x])).values()],fresh=l.filter(x=>MAC?!mine[x.id]||mine[x.id].state==='blad':!x.got);return fresh.length?fresh:l};
 function all(group){if(MAC)return void MAC.postMessage({co:'pobierz',ids:todo(group).map(x=>x.id)});run_={group,left:todo(group).map(x=>x.id),cur:null,done:0,bad:[],text:'Zaczynam'};run_.of=run_.left.length;step();show();load().catch(()=>{})}
 function step(){const r=run_;if(!r)return;const by=id=>items.find(x=>x.id===id);
  if(r.cur){const x=by(r.cur.id);if(x?.sending)r.cur.at=Date.now();
   if(x&&x.got>r.cur.got){r.done++;r.cur=null}
   else if(!x||!x.sending&&Date.now()-r.cur.at>12e3){r.bad.push(r.cur.name);r.cur=null}
   else{r.text=`Pobieram ${r.done+r.bad.length+1} z ${r.of}: ${x.name}. Zostaw ten ekran otwarty, a jeśli przeglądarka zapyta, potwierdź pobranie.`;return}}
  r.left=r.left.filter(id=>{const x=by(id);if(x&&x.state!=='blad')return true;r.bad.push(x?.name||'usunięty odcinek');return false});
  const next=r.left.map(by).find(x=>x.state==='gotowe');
  if(next){r.left=r.left.filter(id=>id!==next.id);r.cur={id:next.id,name:next.name,got:next.got||0,at:Date.now()};r.text=`Pobieram ${r.done+r.bad.length+1} z ${r.of}: ${next.name}. Zostaw ten ekran otwarty, a jeśli przeglądarka zapyta, potwierdź pobranie.`;take(next);return}
  if(r.left.length){r.text=`Pobrane ${r.done} z ${r.of}. Czekam, aż następny odcinek będzie gotowy. Zostaw ten ekran otwarty.`;return}
  run_=null;msg(r.bad.length?`Pobrane ${r.done} z ${r.of}. Nie udało się: ${r.bad.join(', ')}.`:`Pobrany cały sezon: ${many(r.done,'odcinek','odcinki','odcinków')}.`,r.bad.length)}
 function show(){const box=$('ofl');box.hidden=!items.length;if(!items.length)return box.replaceChildren();const y=document.activeElement?.id;
  const del=x=>el('button',{type:'button',className:'sm',id:'ofx'+x.id,textContent:x.state==='robi'||x.state==='czeka'?'Anuluj':'Usuń',title:'Usuwa tylko przygotowany plik. Oryginał zostaje.',onclick:guard(async()=>{await api('offline/usun',{id:x.id});await load()})});
  const get=x=>el('button',{type:'button',className:'sm main',id:'ofg'+x.id,textContent:x.got&&!MAC?'Pobierz ponownie':'Pobierz',onclick:()=>take(x)}),tak=x=>x.state==='gotowe'&&!(MAC&&mine[x.id]&&mine[x.id].state!=='blad');
  const row=x=>{const run=x.state==='robi',p=el('progress',{max:100,value:x.pct||0});p.setAttribute('aria-label','Postęp: '+x.name);
   return el('div',{className:'job'},el('div',{className:'top'},el('b',{className:'gap',textContent:x.name}),el('span',{className:run?'n':'n dim s',textContent:run?dec((x.pct||0).toFixed(1))+'%':x.state==='czeka'?'w kolejce':x.size?sz(x.size):''}),...(tak(x)?[get(x)]:[]),del(x)),...(run?[p]:[]),
    el('span',{className:x.error?'s err':'dim s',textContent:x.error||[x.note,run&&(x.eta?'zostało '+left(x.eta):x.pct?'':'zaczynam'),MAC?onMac(x):x.sending?'pobiera się':x.got&&'pobrany'].filter(Boolean).join(' · ')}))};
  const G=new Map;for(const x of items){const k=x.group||x.id;G.set(k,[...G.get(k)||[],x])}
  const head=(g,l)=>{const ok=l.filter(x=>x.state==='gotowe'),t=todo(g),n=t.length,part=n<new Set(l.map(x=>x.path)).size&&!t[0]?.got,have=MAC&&!t.some(x=>!mine[x.id]||mine[x.id].state==='blad');
   return el('div',{className:'job ofs'},el('div',{className:'top'},el('b',{className:'gap',textContent:g}),el('span',{className:'n dim s',textContent:[`gotowe ${ok.length} z ${l.length}`,ok.length&&sz(ok.reduce((a,x)=>a+x.size,0))].filter(Boolean).join(', ')}),
     have?'':run_?.group===g?el('button',{type:'button',className:'sm',id:'ofstop',textContent:'Zatrzymaj',title:'Nie zaczynaj następnych odcinków',onclick:()=>{run_=null;show()}}):el('button',{type:'button',className:'main',id:'ofa'+l[0].id,textContent:`${part?'Pobierz resztę sezonu':'Pobierz cały sezon'} (${n})`,disabled:!n||!!run_,onclick:()=>all(g)})),
    ...(run_?.group===g?[el('span',{className:'s',role:'status',textContent:run_.text})]:[]))};
  box.replaceChildren(el('h2',{textContent:MAC?'Na tego Maca':'Na iPada i Maca'}),el('p',{className:'dim s',textContent:MAC?'Pobrane filmy i odcinki są w zakładce „Na tym Macu” na górze okna. Obejrzysz je tam bez internetu.':(REMOTE?'Pobrany plik znajdziesz na iPadzie w aplikacji Pliki, w folderze przeglądarki, a na Macu w folderze Pobrane.':'Otwórz ten ekran na iPadzie albo Macu przez dostęp zdalny i kliknij „Pobierz”.')+' Gotowe pliki znikają stąd dobę po pobraniu, a niepobrane po tygodniu.'}),
   ...(MAC?[el('button',{type:'button',className:'sm',style:'margin-top:10px',textContent:'Otwórz „Na tym Macu”',onclick:()=>MAC.postMessage({co:'pokaz'})})]:REMOTE?[]:[el('a',{className:'s',href:'#ustawienia/zdalny',textContent:'Dostęp zdalny'})]),
   ...[...G].flatMap(([g,l])=>l[0].group&&l.length>1?[head(g,l),el('div',{className:'ofi'},...l.map(row))]:l.map(row)));
  if(y?.startsWith('of'))$(y)?.focus()}
 async function load(){clearTimeout(timer);try{items=await api('offline');step();const k=JSON.stringify([items,run_]);if(k!==mark&&!held){mark=k;show()}}finally{if(on||run_)timer=setTimeout(()=>load().catch(()=>{}),run_||items.some(BUSY)?1500:8000)}}
 return{button,open,enter(){on=true;load().catch(()=>{})},leave(){on=false;if(!run_)clearTimeout(timer)}}})();
"""
