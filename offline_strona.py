"""Okno „Na iPada lub Maca” i lista gotowych plików na ekranie „Pobieranie”. Style i skrypt wstawiane do PAGE."""

CSS = r"""
#ofl{margin-bottom:26px}#ofl .job .top button{flex:none}.ofd .fld select{width:100%}.ofd .ln{align-items:flex-start}.ofd .ln input{margin-top:4px;flex:none}.ofd .ln small{display:block;font-size:13px;color:var(--dim)}
"""

JS = r"""
// ---------- na iPada i Maca ----------
const OFL=(()=>{let on=false,timer=0,mark='',items=[];const REMOTE=document.body.classList.contains('zdalnie'),saved=()=>{try{return JSON.parse(localStorage.offline||'{}')}catch{return{}}};
 const button=(files,text='Na iPada lub Maca')=>el('button',{type:'button',textContent:text,title:'Przygotuj plik do oglądania bez internetu',disabled:!files.some(f=>f.there),onclick:guard(()=>open(files.filter(f=>f.there)))});
 const left=s=>s>=3600?`ok. ${Math.floor(s/3600)} godz. ${Math.round(s%3600/60)} min`:s>=90?`ok. ${Math.round(s/60)} min`:'ok. minuty';
 // jeden plik: pelny wybor. Kilka: wspolna jakosc, a dzwiek i napisy dobiera aplikacja
 async function open(files){const D=$('fix'),one=files.length===1,S=saved();let o=null;
  if(one){D.replaceChildren(el('p',{textContent:'Sprawdzam plik…'}));D.showModal();
   try{for(;;){o=await api('offline/opcje?path='+encodeURIComponent(files[0].path));if(!o.prepare)break;if(!D.open)return;D.replaceChildren(el('p',{textContent:'Przygotowuję odtwarzacz. Za pierwszym razem potrwa to chwilę…'}));await new Promise(r=>setTimeout(r,2000))}}
   catch(e){D.close();throw e}if(!D.open)return}
  const sel=(l,v)=>{const s=el('select',{},...l.map(([k,t])=>el('option',{value:k,textContent:t})));if(l.some(x=>String(x[0])===String(v)))s.value=v;return s},fld=(t,s)=>el('label',{className:'fld'},t,s);
  const named=(x,i)=>[x.name||'nieznany język',x.title,x.info,x.forced&&'tylko wymuszone',x.ok===false&&'obrazkowe'].filter(Boolean).join(', ');
  const subs=one?sel([...o.subs.map(x=>[x.i,named(x)]),['','bez napisów']],o.sub):null,audio=one&&o.audio.length>1?sel(o.audio.map(x=>[x.i,named(x)]),(o.audio.find(x=>x.main)||o.audio[0]).i):null;
  const r=(v,t,d)=>{const i=el('input',{type:'radio',name:'ofb',value:v,checked:(S.burn===false?'0':'1')===v,onchange:()=>quality()});return el('label',{className:'ln'},i,el('span',{},t,el('small',{textContent:d})))};
  const burn=r('1','Na stałe w obrazie','Widać je w każdym odtwarzaczu, a w anime zostają ozdobne style. Przygotowanie trwa dłużej.'),soft=r('0','Do włączenia w odtwarzaczu','Szybciej i bez zmiany obrazu, ale odtwarzacz musi umieć je pokazać.'),how=el('div',{role:'radiogroup',ariaLabel:'Jak dodać napisy',className:'stack',style:'gap:8px'},burn,soft);
  const q=el('select'),info=el('p',{className:'dim s'}),pic=()=>one&&o.subs.find(x=>x.i===subs.value)?.ok===false,burned=()=>(!one||!!subs.value)&&(burn.querySelector('input').checked||pic());
  function quality(){const keep=q.value||String(S.q??1080),names={0:'oryginalna',1080:'1080p',720:'720p, mniejszy plik',480:'480p, najmniejszy plik'};
   const l=(one?Object.keys(o.sizes).map(Number):[0,1080,720,480]).filter(x=>x||!burned()).sort((a,b)=>!a?-1:!b?1:b-a);
   q.replaceChildren(...l.map(x=>el('option',{value:x,textContent:one?(x?x+'p':`oryginalna, ${o.height}p`)+` (ok. ${big(o.sizes[x])})`:names[x]})));q.value=l.map(String).includes(keep)?keep:l.find(x=>x&&x<=1080)??l[0];
   how.hidden=one&&!subs.value;soft.querySelector('input').disabled=pic();if(pic())burn.querySelector('input').checked=true;
   info.textContent=one&&!o.sub&&!subs.value?'Ten plik nie ma '+(st.sub_lang==='pl'?'polskich':'Twoich')+' napisów. Możesz ich najpierw poszukać przyciskiem „Sprawdź napisy”.':pic()?'Te napisy są zapisane jako obrazki, więc da się je dodać tylko na stałe.':''}
  if(subs)subs.onchange=quality;quality();
  D.replaceChildren(el('form',{className:'stack ofd',onsubmit:guard(async e=>{e.preventDefault();const b=burn.querySelector('input').checked;localStorage.offline=JSON.stringify({burn:b,q:+q.value});
    const x=await api('offline',{paths:files.map(f=>f.path),q:+q.value,burn:b,...(one?{sub:subs.value,audio:audio?+audio.value:-1}:{})});D.close();if(location.hash==='#pobieranie')load();else location.hash='#pobieranie';msg(x.added?'Przygotowuję. Gdy plik będzie gotowy, pobierzesz go tutaj.':'Ten plik jest już na liście.')})},
   el('h2',{textContent:one?'Na iPada lub Maca':`Na iPada lub Maca: ${many(files.length,'plik','pliki','plików')}`}),el('p',{className:'dim s',textContent:'Kinomat zrobi osobny plik MP4, który obejrzysz bez internetu. Oryginał zostaje bez zmian.'}),
   ...(audio?[fld('Dźwięk',audio)]:[]),...(subs?[fld('Napisy',subs)]:[el('p',{className:'s',textContent:'Do każdego pliku trafią napisy w Twoim języku, jeśli je ma.'})]),how,fld('Jakość',q),info,
   el('div',{className:'row'},el('span',{className:'gap'}),el('button',{type:'button',textContent:'Anuluj',onclick:()=>D.close()}),el('button',{className:'main',textContent:'Przygotuj'}))));if(!D.open)D.showModal()}
 function show(){const box=$('ofl');box.hidden=!items.length;if(!items.length)return box.replaceChildren();const y=document.activeElement?.id;
  const del=x=>el('button',{type:'button',className:'sm',id:'ofx'+x.id,textContent:x.state==='robi'||x.state==='czeka'?'Anuluj':'Usuń',title:'Usuwa tylko przygotowany plik. Oryginał zostaje.',onclick:guard(async()=>{await api('offline/usun',{id:x.id});await load()})});
  const get=x=>{const n=x.name.replace(/[<>:"/\\|?*%#]/g,' ')+'.mp4';return el('button',{type:'button',className:'sm main',id:'ofg'+x.id,textContent:x.got?'Pobierz ponownie':'Pobierz',onclick:()=>{const a=el('a',{href:'/offline/'+x.id+'/'+encodeURIComponent(n),download:n});document.body.append(a);a.click();a.remove()}})};
  box.replaceChildren(el('h2',{textContent:'Na iPada i Maca'}),el('p',{className:'dim s',textContent:(REMOTE?'Pobrany plik znajdziesz na iPadzie w aplikacji Pliki, w folderze przeglądarki, a na Macu w folderze Pobrane.':'Otwórz ten ekran na iPadzie albo Macu przez dostęp zdalny i kliknij „Pobierz”.')+' Gotowe pliki znikają stąd dobę po pobraniu, a niepobrane po tygodniu.'}),
   ...(REMOTE?[]:[el('a',{className:'s',href:'#ustawienia/zdalny',textContent:'Dostęp zdalny'})]),
   ...items.map(x=>{const run=x.state==='robi',p=el('progress',{max:100,value:x.pct||0});p.setAttribute('aria-label','Postęp: '+x.name);
    return el('div',{className:'job'},el('div',{className:'top'},el('b',{className:'gap',textContent:x.name}),el('span',{className:run?'n':'n dim s',textContent:run?dec((x.pct||0).toFixed(1))+'%':x.state==='czeka'?'w kolejce':x.size?sz(x.size):''}),...(x.state==='gotowe'?[get(x)]:[]),del(x)),...(run?[p]:[]),
     el('span',{className:x.error?'s err':'dim s',textContent:x.error||[x.note,run&&(x.eta?'zostało '+left(x.eta):x.pct?'':'zaczynam'),x.got&&'pobrany'].filter(Boolean).join(' · ')}))}));
  if(y?.startsWith('of'))$(y)?.focus()}
 async function load(){clearTimeout(timer);try{const r=await api('offline'),k=JSON.stringify(r);if(k!==mark&&!held){mark=k;items=r;show()}}finally{if(on)timer=setTimeout(()=>load().catch(()=>{}),items.some(x=>x.state==='robi'||x.state==='czeka')?1500:8000)}}
 return{button,open,enter(){on=true;load().catch(()=>{})},leave(){on=false;clearTimeout(timer)}}})();
"""
