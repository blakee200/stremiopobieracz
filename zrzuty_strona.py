"""Zakładka „Zrzuty” w Bibliotece: galeria i podgląd na cały ekran. Style, elementy i skrypt wstawiane do PAGE."""

CSS = r"""
.zg{margin-bottom:26px}.zg h2{margin-bottom:10px}.zg>div{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(260px,45%),1fr));gap:12px}
.zi{height:auto;padding:0;display:block;background:var(--card);border-radius:12px;overflow:hidden;text-align:left;font-weight:400;font-size:13px}.zi:hover{background:var(--up)}.zi .o{display:block;aspect-ratio:16/9;background:#000}.zi img{display:block;width:100%;height:100%;object-fit:cover}.zi .t{display:block;padding:8px 12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#zrv{width:100vw;height:100vh;height:100dvh;max-width:none;max-height:none;background:#000}#zrv[open]{display:grid;grid-template-rows:auto minmax(0,1fr)}
#zrv .row{padding:10px max(14px,env(safe-area-inset-left))}#zrv b{flex:1 1 200px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#zrv .o{position:relative;min-height:0}#zrv img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}
#zrv .o button{position:absolute;top:50%;translate:0 -50%;width:52px;height:72px;padding:0;font-size:30px;background:#0009}#zrv .o button:hover{background:#000d}#zrl{left:10px}#zrr{right:10px}#zrv .tak{background:#b3364a;color:#fff}
"""

HTML = r"""<section class="view" id="zr" hidden aria-label="Zrzuty ekranu"><div class="row"><h1>Biblioteka</h1><span class="tabs" role="tablist" aria-label="Biblioteka"><button type="button" role="tab" aria-selected="false" data-h="biblioteka">Pobrane</button><button type="button" role="tab" aria-selected="false" data-h="kolekcje">Kolekcje</button><button type="button" role="tab" aria-selected="false" data-h="historia">Historia</button><button type="button" role="tab" aria-selected="false" data-h="podsumowanie">Podsumowanie</button><button type="button" role="tab" aria-selected="true" data-h="zrzuty">Zrzuty</button></span><span class="gap"></span><span class="dim s" id="zrn" role="status"></span></div><div class="fill" id="zrg"></div></section>
<dialog id="zrv" aria-label="Zrzut ekranu"><div class="row"><b id="zrt"></b><button type="button" class="main" id="zrs">Pobierz</button><button type="button" id="zrc">Kopiuj</button><button type="button" class="dom" id="zrp">Pokaż w folderze</button><button type="button" id="zru">Usuń</button><button type="button" id="zrz" data-ic="close">Zamknij</button></div><div class="o"><img id="zro" alt="Zrzut ekranu"><button type="button" id="zrl" aria-label="Poprzedni zrzut">‹</button><button type="button" id="zrr" aria-label="Następny zrzut">›</button></div></dialog>
"""

JS = r"""
// ---------- zrzuty ekranu ----------
const ZRZ=(()=>{let items=[],i=0,B=null,on=false,mark='',full='',askT=0;const box=$('zrg'),dlg=$('zrv'),small=new Map;
 // obrazki wymagaja naglowka aplikacji, wiec <img> nie moze ich pobrac samo
 const get=async(file,mini)=>{const r=await fetch('/api/zrzuty/plik?'+new URLSearchParams({file,...(mini?{mini}:{})}),{headers:{'X-Picker':'1'}});if(!r.ok)throw Error((await r.json()).error);return r.blob()};
 const copy=file=>navigator.clipboard.write([new ClipboardItem({'image/png':get(file)})]),CAN=!!(window.ClipboardItem&&navigator.clipboard?.write);
 const thumb=async(x,img)=>{const k=x.file+x.at;try{if(!small.has(k))small.set(k,URL.createObjectURL(await get(x.file,1)));img.src=small.get(k)}catch{}};
 const see=new IntersectionObserver(l=>{for(const e of l)if(e.isIntersecting){see.unobserve(e.target);thumb(e.target.x,e.target.querySelector('img'))}},{rootMargin:'300px'});
 const name=x=>x.file.split('/').pop().replace(/\.png$/i,'');
 async function load(){const r=await api('zrzuty'),k=JSON.stringify(r);if(k===mark)return;mark=k;const G=new Map;for(const x of r.items){const g=x.file.includes('/')?x.file.split('/')[0]:'Pozostałe';if(!G.has(g))G.set(g,[]);G.get(g).push(x)}
  items=[...G.values()].flat();$('zrn').textContent=items.length?many(items.length,'zrzut','zrzuty','zrzutów'):'';see.disconnect();
  box.replaceChildren(...(items.length?[...G].map(([g,l])=>el('div',{className:'zg'},el('h2',{textContent:g}),el('div',{},...l.map(x=>{const b=el('button',{type:'button',className:'zi',title:name(x),x,onclick:()=>show(items.indexOf(x))},el('span',{className:'o'},el('img',{alt:''})),el('span',{className:'t',textContent:name(x).startsWith(g+' ')?name(x).slice(g.length+1):name(x)}));see.observe(b);return b})))):[el('p',{className:'dim',textContent:'Nie masz jeszcze zrzutów. Zrobisz je w odtwarzaczu ikoną aparatu albo klawiszem Z.'})]))}
 const ask=y=>{clearTimeout(askT);$('zru').classList.toggle('tak',y);$('zru').textContent=y?'Usunąć na stałe?':'Usuń';if(y)askT=setTimeout(ask,4000,false)};
 async function show(n){i=n;const x=items[i],img=$('zro');B=null;ask(false);$('zrs').disabled=true;$('zrt').textContent=name(x);$('zrl').hidden=!i;$('zrr').hidden=i>=items.length-1;$('zrc').hidden=!CAN;img.removeAttribute('src');if(!dlg.open)dlg.showModal();
  await thumb(x,{set src(u){if(items[i]===x&&!B)img.src=u}});
  try{const b=await get(x.file);if(items[i]!==x||!dlg.open)return;B=b;if(full)URL.revokeObjectURL(full);img.src=full=URL.createObjectURL(b);$('zrs').disabled=false}catch(e){if(items[i]===x)msg(e.message,1)}}
 const go=d=>{if(items[i+d])show(i+d)};
 $('zrl').onclick=()=>go(-1);$('zrr').onclick=()=>go(1);$('zrz').onclick=()=>dlg.close();dlg.onkeydown=e=>{const d={ArrowLeft:-1,ArrowRight:1}[e.key];if(d){e.preventDefault();go(d)}};
 dlg.onclose=()=>{B=null;$('zro').removeAttribute('src');if(full){URL.revokeObjectURL(full);full=''}ask(false)};
 // na iPadzie i telefonie systemowe okno udostepniania pozwala od razu dodac obraz do Zdjec
 $('zrs').onclick=guard(async()=>{if(!B)return;const n=name(items[i])+'.png',f=new File([B],n,{type:'image/png'});if(matchMedia('(hover:none)').matches&&navigator.canShare?.({files:[f]})){try{await navigator.share({files:[f]});return}catch(e){if(e.name==='AbortError')return}}
  const a=el('a',{href:full,download:n});dlg.append(a);a.click();a.remove()});
 $('zrc').onclick=guard(async()=>{await copy(items[i].file);msg('Skopiowano.')});$('zrp').onclick=guard(()=>api('zrzut/pokaz',{file:items[i].file}));
 $('zru').onclick=guard(async()=>{if(!$('zru').classList.contains('tak'))return ask(true);await api('zrzut/usun',{file:items[i].file});const n=i;await load();if(items.length)show(Math.min(n,items.length-1));else dlg.close();msg('Usunięto.')});
 document.addEventListener('visibilitychange',()=>{if(on&&!document.hidden&&!dlg.open)load().catch(()=>{})});
 return{copy,CAN,enter(){on=true;load().catch(e=>msg(e.message,1))},leave(){on=false;if(dlg.open)dlg.close()}}})();
"""
