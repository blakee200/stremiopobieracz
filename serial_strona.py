"""Strona serialu w Bibliotece: karty odcinków z ikonami i menu „⋯”. Style i skrypt wstawiane do PAGE."""

CSS = r"""
#li .eps{container-type:inline-size}#li .eps_{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,460px),1fr));gap:10px;align-content:start}#li .ep .ds{max-width:none}#li .ep .ft{justify-content:flex-end;margin-top:4px}#li .ep .ft>:first-child:not(.ic){margin-right:auto}#li .ep .spr{grid-column:1/-1;max-width:none;padding:4px 2px 0}
.pl_{display:block;position:relative;width:100%;height:auto;padding:0;border:0;border-radius:8px}.pl_ .th{border-radius:inherit}.pl_ .th>svg{position:relative;box-sizing:content-box;padding:13px 11px 13px 15px;border-radius:50%;background:#0f0e15b8;color:#fff;transition:background .15s}.pl_:hover .th>svg{background:var(--acc)}.pl_ progress{position:absolute;left:0;right:0;bottom:0;height:4px;border-radius:0}
@container(max-width:459px){#li .ep{grid-template-columns:112px minmax(0,1fr);column-gap:11px}#li .ep .ft{grid-column:1/-1}#li .ep .pc{grid-row:1}}
@media(max-width:1050px){#li .two{grid-template-columns:150px minmax(0,1fr);gap:20px}}
@media(max-width:760px){#li .two{grid-template-columns:minmax(0,1fr);gap:14px}#li .hero{width:100%;justify-content:center}}
"""

JS = r"""
// ---------- strona serialu ----------
const SER=(()=>{const CAT={},{ico,both,menu,I}=UI;
const down=(files,name,rest,text)=>{const b=OFL.button(files,name,rest,text?'':'sm');if(!text)return ico(b,'down',name);both(b,'down',text);b.ariaLabel=b.title=name;return b};
const start=f=>f.watch.pos>5?'Wznów':'Oglądaj',nr=f=>f.season?`odcinek ${f.episode??'?'}`:'odcinek specjalny'+(f.episode==null?'':' '+f.episode);
const tracks=f=>[f.audio&&langs(f.audio.filter(x=>x!=='nieznany'),f.audio.length?'':'bez dźwięku'),f.subs&&(f.subs.length?'napisy: '+langs(f.subs):'bez napisów')].filter(Boolean).join(' · '),facts=f=>[f.quality||'jakość nieznana',sz(f.size),tracks(f)].filter(Boolean).join(' · ');
function hero(m,path,many_){const f=nextUp(m,path);if(!f)return[];return[el('div',{className:'row'},both(el('button',{type:'button',className:'main hero',onclick:()=>watch(f.path)}),'play',start(f)+' '+(many_&&f.season?`sezon ${f.season}, `:'')+nr(f)+(f.watch.pos>5?', od '+hms(f.watch.pos):'')))]}
function card(m,f,hs,more){const done=f.watch.done||epSeen(hs,f.season,f.episode),th=el('div',{className:'th'}),pic=u=>{if(!/^https?:/.test(u))return;th.querySelector('img')?.remove();const i=el('img',{alt:'',loading:'lazy',src:u});i.onerror=()=>{i.remove();if(u!==m.background)pic(m.background)};th.prepend(i)};
 if(f.there)th.insertAdjacentHTML('beforeend',I.play);if(f.watch.pos>5&&f.watch.dur)th.append(el('progress',{max:f.watch.dur,value:f.watch.pos,ariaLabel:'Obejrzano'}));
 const play=el('button',{type:'button',className:'pl_',disabled:!f.there,ariaLabel:`${start(f)} ${nr(f)}`+(f.watch.pos>5?' od '+hms(f.watch.pos):''),onclick:()=>watch(f.path)},th),tx=el('div',{className:'tx'},el('b',{title:f.path,textContent:(f.episode==null?'':f.episode+'. ')+(f.title||f.name)}),
  el('span',{className:'dim',textContent:[f.quality||'jakość nieznana',sz(f.size),f.watch.pos>5&&f.watch.dur&&`zostało ${Math.max(1,Math.round((f.watch.dur-f.watch.pos)/60))} min`].filter(Boolean).join(' · ')}),
  el('span',{className:'dim',textContent:tracks(f)}),...(f.there?[]:[el('span',{className:'err',textContent:'dysk odłączony'})]));
 const sum=NOTKA.has(f)?[both(el('button',{type:'button',className:'sm',title:'Co się działo przed tym odcinkiem',disabled:!f.there,onclick:guard(()=>NOTKA.dialog(f.path))}),'text','Podsumowanie')]:[];if(sum[0])sum[0].ariaLabel='Podsumowanie tego, co było przed: '+nr(f);
 f.info=e=>{pic(e.thumb||m.background);if(!e.overview)return;const d=tx.querySelector('.ds')||tx.appendChild(el('span',{className:'ds'}));d.textContent=d.title=e.overview};if(!m.id)pic(m.background);
 return el('div',{className:'ep'+(f.there?'':' off')},el('div',{className:'pc'},play,...(done?[el('span',{className:'bdg',textContent:'✓',title:'Obejrzany',role:'img',ariaLabel:'Obejrzany'})]:[])),tx,
  el('div',{className:'ft'},...sum,down([f],'Pobierz na iPada lub Maca: '+nr(f),m.files.filter(x=>x.season===f.season)),...menu('Więcej: '+nr(f),more(f),'sm')),f.ui[1])}
// zdjecia i opisy z katalogu dochodza po chwili, bez przerysowania listy
async function info(m,s,box){if(!m.id)return;const l=m.files.filter(f=>f.season===s),put=()=>{if(box.isConnected)for(const f of l)f.info((CAT[m.id]||[]).find(e=>e.season===s&&e.episode===f.episode)||{})};
 if(!CAT[m.id])try{const r=await api('episodes?id='+encodeURIComponent(m.id));if(r.length)CAT[m.id]=r}catch{}
 put();const cat=(CAT[m.id]||[]).filter(e=>e.season===s);if(cat.length&&await polishEps(cat,m.id,s))put()}
return{hero,down,facts,list(m,s,hs,more){const box=el('div',{className:'eps_'},...m.files.filter(f=>f.season===s).map(f=>card(m,f,hs,more)));queueMicrotask(()=>info(m,s,box));return el('div',{className:'eps'},box)}}})();
"""
