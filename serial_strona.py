"""Strona serialu w Bibliotece: karty odcinków z ikonami i menu „⋯”. Style i skrypt wstawiane do PAGE."""

CSS = r"""
.ic{display:inline-grid;place-items:center;flex:none;width:40px;padding:0}.ic.sm{width:34px}.it{display:inline-flex;align-items:center;gap:8px}.ic svg,.it svg{flex:none}
.mnu{position:fixed;inset:auto;margin:0;padding:6px;width:max-content;max-width:calc(100vw - 16px);color:inherit;background:var(--up);border:1px solid var(--line);border-radius:14px;box-shadow:0 16px 40px #000a}.mnu:popover-open{display:grid}.mnu button{height:42px;text-align:left;background:none}.mnu button:hover:not(:disabled){background:#ffffff14}
#li .eps{container-type:inline-size}.duo{display:inline-flex;gap:8px}#li .eps_{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,460px),1fr));gap:10px;align-content:start}#li .ep .ds{max-width:none}#li .ep .ft{justify-content:flex-end;margin-top:4px}#li .ep .ft>:first-child:not(.ic){margin-right:auto}#li .ep .spr{grid-column:1/-1;max-width:none;padding:4px 2px 0}
.pl_{display:block;position:relative;width:100%;height:auto;padding:0;border:0;border-radius:8px}.pl_ .th{border-radius:inherit}.pl_ .th>svg{position:relative;box-sizing:content-box;padding:13px 11px 13px 15px;border-radius:50%;background:#0f0e15b8;color:#fff;transition:background .15s}.pl_:hover .th>svg{background:var(--acc)}.pl_ progress{position:absolute;left:0;right:0;bottom:0;height:4px;border-radius:0}
@container(max-width:459px){#li .ep{grid-template-columns:112px minmax(0,1fr);column-gap:11px}#li .ep .ft{grid-column:1/-1}#li .ep .pc{grid-row:1}}
@media(max-width:1050px){#li .two{grid-template-columns:150px minmax(0,1fr);gap:20px}}
@media(max-width:760px){#li .two{grid-template-columns:minmax(0,1fr);gap:14px}#li .hero{width:100%;justify-content:center}}
"""

JS = r"""
// ---------- strona serialu ----------
const SER=(()=>{const CAT={},svg=(d,p='fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"',s=18)=>`<svg width="${s}" height="${s}" viewBox="0 0 24 24" ${p} aria-hidden="true">${d}</svg>`;
const PLAY=svg('<path d="M6 3.6v16.8a1 1 0 0 0 1.5.9l14-8.4a1 1 0 0 0 0-1.8l-14-8.4a1 1 0 0 0-1.5.9z"/>','fill="currentColor"'),DOWN=svg('<path d="M12 4v11m-5-4.5 5 5 5-5M5 20h14"/>'),TEXT=svg('<path d="M4 6h16M4 12h16M4 18h9"/>'),DOTS=svg('<circle cx="5" cy="12" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="19" cy="12" r="2"/>','fill="currentColor"');
// sama ikona z podpisem dla czytnika i po najechaniu albo ikona z krotkim tekstem
const ico=(b,i,name)=>{b.innerHTML=i;b.classList.add('ic');b.ariaLabel=b.title=name;return b},both=(b,i,text)=>{b.innerHTML=i;b.append(text);b.classList.add('it');return b};
const down=(files,name,rest,text)=>{const b=OFL.button(files,name,rest,text?'':'sm');if(!text)return ico(b,DOWN,name);both(b,DOWN,text);b.ariaLabel=b.title=name;return b};
// menu lezy w warstwie nad strona, wiec nie obcina go przewijana lista
function menu(name,items,cls=''){const m=el('div',{popover:'auto',className:'mnu',onclick:e=>{if(e.target.closest('button'))m.hidePopover()}},...items),b=ico(el('button',{type:'button',className:cls,popoverTargetElement:m}),DOTS,name);
 m.addEventListener('beforetoggle',e=>{if(e.newState!=='open')return;const r=b.getBoundingClientRect(),up=r.bottom>innerHeight*.6;Object.assign(m.style,{right:Math.max(8,Math.min(innerWidth-r.right,innerWidth-268))+'px',top:up?'auto':r.bottom+6+'px',bottom:up?innerHeight-r.top+6+'px':'auto'})});return[b,m]}
addEventListener('scroll',()=>document.querySelector('.mnu:popover-open')?.hidePopover(),true);
const start=f=>f.watch.pos>5?'Wznów':'Oglądaj',nr=f=>f.season?`odcinek ${f.episode??'?'}`:'odcinek specjalny'+(f.episode==null?'':' '+f.episode);
function hero(m,path,many_){const f=nextUp(m,path);if(!f)return[];return[el('div',{className:'row'},both(el('button',{type:'button',className:'main hero',onclick:()=>watch(f.path)}),PLAY,start(f)+' '+(many_&&f.season?`sezon ${f.season}, `:'')+nr(f)+(f.watch.pos>5?', od '+hms(f.watch.pos):'')))]}
function card(m,f,hs,more){const done=f.watch.done||epSeen(hs,f.season,f.episode),th=el('div',{className:'th'}),pic=u=>{if(!/^https?:/.test(u))return;th.querySelector('img')?.remove();const i=el('img',{alt:'',loading:'lazy',src:u});i.onerror=()=>{i.remove();if(u!==m.background)pic(m.background)};th.prepend(i)};
 if(f.there)th.insertAdjacentHTML('beforeend',PLAY);if(f.watch.pos>5&&f.watch.dur)th.append(el('progress',{max:f.watch.dur,value:f.watch.pos,ariaLabel:'Obejrzano'}));
 const play=el('button',{type:'button',className:'pl_',disabled:!f.there,ariaLabel:`${start(f)} ${nr(f)}`+(f.watch.pos>5?' od '+hms(f.watch.pos):''),onclick:()=>watch(f.path)},th),tx=el('div',{className:'tx'},el('b',{title:f.path,textContent:(f.episode==null?'':f.episode+'. ')+(f.title||f.name)}),
  el('span',{className:'dim',textContent:[f.quality||'jakość nieznana',sz(f.size),f.watch.pos>5&&f.watch.dur&&`zostało ${Math.max(1,Math.round((f.watch.dur-f.watch.pos)/60))} min`].filter(Boolean).join(' · ')}),
  el('span',{className:'dim',textContent:[f.audio&&langs(f.audio.filter(x=>x!=='nieznany'),f.audio.length?'':'bez dźwięku'),f.subs&&(f.subs.length?'napisy: '+langs(f.subs):'bez napisów')].filter(Boolean).join(' · ')}),...(f.there?[]:[el('span',{className:'err',textContent:'dysk odłączony'})]));
 const sum=NOTKA.has(f)?[both(el('button',{type:'button',className:'sm',title:'Co się działo przed tym odcinkiem',disabled:!f.there,onclick:guard(()=>NOTKA.dialog(f.path))}),TEXT,'Podsumowanie')]:[];if(sum[0])sum[0].ariaLabel='Podsumowanie tego, co było przed: '+nr(f);
 f.info=e=>{pic(e.thumb||m.background);if(!e.overview)return;const d=tx.querySelector('.ds')||tx.appendChild(el('span',{className:'ds'}));d.textContent=d.title=e.overview};if(!m.id)pic(m.background);
 return el('div',{className:'ep'+(f.there?'':' off')},el('div',{className:'pc'},play,...(done?[el('span',{className:'bdg',textContent:'✓',title:'Obejrzany',role:'img',ariaLabel:'Obejrzany'})]:[])),tx,
  el('div',{className:'ft'},...sum,down([f],'Pobierz na iPada lub Maca: '+nr(f),m.files.filter(x=>x.season===f.season)),...menu('Więcej: '+nr(f),more(f),'sm')),f.ui[1])}
// zdjecia i opisy z katalogu dochodza po chwili, bez przerysowania listy
async function info(m,s,box){if(!m.id)return;const l=m.files.filter(f=>f.season===s),put=()=>{if(box.isConnected)for(const f of l)f.info((CAT[m.id]||[]).find(e=>e.season===s&&e.episode===f.episode)||{})};
 if(!CAT[m.id])try{const r=await api('episodes?id='+encodeURIComponent(m.id));if(r.length)CAT[m.id]=r}catch{}
 put();const cat=(CAT[m.id]||[]).filter(e=>e.season===s);if(cat.length&&await polishEps(cat,m.id,s))put()}
return{hero,menu,down,list(m,s,hs,more){const box=el('div',{className:'eps_'},...m.files.filter(f=>f.season===s).map(f=>card(m,f,hs,more)));queueMicrotask(()=>info(m,s,box));return el('div',{className:'eps'},box)}}})();
"""
