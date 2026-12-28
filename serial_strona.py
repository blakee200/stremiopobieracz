"""Strona serialu w Bibliotece: karty odcinków z ikonami i menu „⋯”. Style i skrypt wstawiane do PAGE."""

CSS = r"""
.film{display:flex;flex-direction:column;gap:22px}.film>*{flex:none}.film>.hero_{min-height:clamp(320px,62vh,720px)}.film.ser>.hero_{min-height:clamp(300px,50vh,640px)}.film p{max-width:72ch}.film dl{display:grid;grid-template-columns:auto 1fr;gap:6px 22px;margin:8px 0 0;font-size:14px}.film dt{color:var(--dim)}.film dd{margin:0;overflow-wrap:anywhere}.film .plik .dim{white-space:pre-line;overflow-wrap:anywhere}.plik .czyn{display:flex;gap:10px;align-items:center}
.sez{gap:4px 6px}.sez .chip,.sez .chip[aria-pressed=true]{border:0;background:none;padding:0 12px;font-size:19px;font-weight:700}.sez .chip:first-child{padding-left:0}.sez .chip[aria-pressed=false],.sez .chip.brak{color:#ffffff80;font-weight:600}.sez .chip:hover{color:#fff}.sez .chip.brak svg{width:15px}.sez .bare{color:#ffffffc4}
#li .eps{container-type:inline-size}#li .eps_{display:grid;grid-template-columns:repeat(auto-fill,minmax(clamp(260px,18.5vw,400px),1fr));gap:26px 20px;align-content:start}
#li .ep,#li .ep:hover{display:block;padding:0;border:0;background:none;position:relative}#li .ep .tx{padding-top:11px}#li .ep b{font-size:15.5px}#li .ep .ds{color:#ffffffb0;margin-top:2px}#li .ep .th{border-radius:12px}#li .ep .spr{max-width:none;padding:4px 0 0}
.pl_,.pl_:hover{display:block;position:relative;width:100%;height:auto;padding:0;border:0;border-radius:12px;background:none}.pl_ .th::after{content:"";position:absolute;inset:0;background:linear-gradient(#0000 45%,#000a);transition:opacity .2s}.pl_ .th>svg{position:absolute;z-index:1;left:12px;bottom:12px;box-sizing:content-box;padding:10px 9px 10px 11px;border-radius:50%;background:#fff;color:#111;transition:opacity .2s}.pl_ progress{position:absolute;z-index:1;left:0;right:0;bottom:0;height:4px;border-radius:0;background:#ffffff4d}.pl_ progress::-webkit-progress-bar{background:#ffffff4d}.pl_ progress::-webkit-progress-value{background:#fff}
#li .ep .ft{position:absolute;right:12px;bottom:12px;gap:8px;transition:opacity .2s}#li .ep .ft .ic{width:38px;height:38px;background:#2a2a30d9}#li .ep .ft .ic:hover:not(:disabled){background:#4a4a52}
@media(hover:hover){#li .ep:not(:hover,:focus-within,:has(.mnu:popover-open)) :is(.ft,.pl_ .th>svg,.pl_ .th::after){opacity:0}#li .ep:not(:hover,:focus-within,:has(.mnu:popover-open)) .pl_ .th::after{opacity:0}}
@container(max-width:520px){#li .eps_{grid-template-columns:minmax(0,1fr);gap:20px}#li .ep,#li .ep:hover{display:grid;grid-template:auto 1fr/132px minmax(0,1fr);gap:4px 13px}#li .ep .pc{display:contents}#li .ep .pl_{grid-area:1/1;align-self:start}#li .ep .tx{grid-area:1/2;padding:0}#li .ep .ft{position:static;grid-area:2/2;justify-content:flex-start}#li .ep .spr{grid-column:1/-1}#li .ep .bdg{right:auto;left:7px}.pl_ .th>svg{left:7px;bottom:9px;width:14px;height:14px}}
.wybp{position:sticky;bottom:14px;z-index:3;display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:12px 14px;border-radius:14px;background:#24222f;box-shadow:0 8px 30px #000a}.wybp[hidden]{display:none}.wybp button{background:#3a3749}.wybp button:hover{background:#4a465c}
#li .ep.wyb .ft{display:none}#li .ep .wy{position:absolute;left:-6px;top:-6px;z-index:2;width:calc(100% + 12px);height:calc(100% + 12px);padding:0;border:2px solid #0000;border-radius:16px;background:none}#li .ep .wy:hover{border-color:#ffffff40}#li .ep .wy[aria-checked=true]{border-color:var(--acc2);background:#7650ee26}#li .ep .wy::before{content:"";position:absolute;left:16px;top:16px;width:26px;height:26px;box-sizing:border-box;border:2px solid #fff;border-radius:8px;background:#000a}#li .ep .wy[aria-checked=true]::before{content:"✓";display:grid;place-items:center;background:var(--acc);border-color:var(--acc);color:#fff;font:700 16px/1 system-ui}
@media(max-width:760px){.film>.hero_{min-height:56vh}.film.ser>.hero_{min-height:46vh}.sez{flex-wrap:nowrap;overflow:auto;scrollbar-width:none}.sez>*{flex:none}.film .hero_ .main.hero{flex:0 1 auto}}
"""

JS = r"""
// ---------- strona serialu ----------
const SER=(()=>{const CAT={},{ico,both,menu,I}=UI;
const down=(files,name,rest,text)=>{name=naMaca(name);const b=OFL.button(files,name,rest,text?'':'sm');if(!text)return ico(b,'down',name);both(b,'down',text);b.ariaLabel=b.title=name;return b};
const start=f=>f.watch.pos>5?'Wznów':'Oglądaj',nr=f=>f.season?`odcinek ${f.episode??'?'}`:'odcinek specjalny'+(f.episode==null?'':' '+f.episode);
const tracks=f=>[f.audio&&langs(f.audio.filter(x=>x!=='nieznany'),f.audio.length?'':'bez dźwięku'),f.subs&&(f.subs.length?'napisy: '+langs(f.subs):'bez napisów')].filter(Boolean).join(' · '),facts=f=>[f.quality||'jakość nieznana',sz(f.size),tracks(f)].filter(Boolean).join(' · ');
// dane techniczne pliku na gorze menu
const inf=f=>el('div',{className:'inf',textContent:[[f.quality||'jakość nieznana',sz(f.size)].join(' · '),tracks(f),f.name].filter(Boolean).join('\n')});
const note=f=>NOTKA.has(f)?[ico(el('button',{type:'button',disabled:!f.there,onclick:guard(()=>NOTKA.dialog(f.path))}),'text','Podsumowanie tego, co było przed: '+nr(f))]:[];
function hero(f,many_){if(!f)return[];return[both(el('button',{type:'button',className:'main hero',onclick:()=>watch(f.path)}),'play',start(f)+' '+(many_&&f.season?`sezon ${f.season}, `:'')+nr(f)),...note(f)]}
function card(m,f,hs,more){const done=f.watch.done||epSeen(hs,f.season,f.episode),th=el('div',{className:'th'}),pic=u=>{if(!/^https?:/.test(u))return;th.querySelector('img')?.remove();const i=el('img',{alt:'',loading:'lazy',src:u});i.onerror=()=>{i.remove();if(u!==m.background)pic(m.background)};th.prepend(i)};
 if(f.there)th.insertAdjacentHTML('beforeend',I.play);if(f.watch.pos>5&&f.watch.dur)th.append(el('progress',{max:f.watch.dur,value:f.watch.pos,ariaLabel:'Obejrzano'}));
 const play=el('button',{type:'button',className:'pl_',disabled:!f.there,ariaLabel:`${start(f)} ${nr(f)}`+(f.watch.pos>5?' od '+hms(f.watch.pos):''),onclick:()=>watch(f.path)},th),tx=el('div',{className:'tx'},el('b',{title:f.path,textContent:(f.episode==null?'':f.episode+'. ')+(f.title||f.name)}),
  ...[f.watch.pos>5&&f.watch.dur&&`zostało ${Math.max(1,Math.round((f.watch.dur-f.watch.pos)/60))} min`,f.subs&&!f.subs.length&&'bez napisów'].filter(Boolean).slice(0,2).map(t=>el('span',{className:'dim',textContent:t})),...(f.there?[]:[el('span',{className:'err',textContent:'dysk odłączony'})]));
 f.info=e=>{pic(e.thumb||m.background);if(!e.overview)return;const d=tx.querySelector('.ds')||tx.appendChild(el('span',{className:'ds'}));d.textContent=d.title=e.overview};if(!m.id)pic(m.background);
 return f.card=el('div',{className:'ep'+(f.there?'':' off')},el('div',{className:'pc'},play,...(done?[el('span',{className:'bdg',textContent:'✓',title:'Obejrzany',role:'img',ariaLabel:'Obejrzany'})]:[]),
  el('div',{className:'ft'},...note(f),down([f],'Pobierz na iPada lub Maca: '+nr(f),m.files.filter(x=>x.season===f.season)),...menu('Więcej: '+nr(f),more(f)))),tx,f.ui[1])}
// zdjecia i opisy z katalogu dochodza po chwili, bez przerysowania listy
const catalog=async id=>{if(!CAT[id])try{const r=await api('episodes?id='+encodeURIComponent(id));if(r.length)CAT[id]=r}catch{}return CAT[id]||[]};
// polskie opisy sezonu pobieraja sie raz, takze gdy prosza o nie naraz strona serialu i Biblioteka
const POL=new Map,polished=(l,id,s)=>{const k=id+'|'+s;if(!l.length)return false;if(!POL.has(k))POL.set(k,polishEps(l,id,s).then(r=>r||(POL.delete(k),false)));return POL.get(k)};
async function about(id,s,n){const l=(await catalog(id)).filter(e=>e.season===s);await polished(l,id,s);return l.find(e=>e.episode===n)?.overview||''}
async function info(m,s,box){if(!m.id)return;const l=m.files.filter(f=>f.season===s),put=()=>{if(box.isConnected)for(const f of l)f.info((CAT[m.id]||[]).find(e=>e.season===s&&e.episode===f.episode)||{})};
 await catalog(m.id);put();const cat=(CAT[m.id]||[]).filter(e=>e.season===s);if(await polished(cat,m.id,s))put()}
// zaznaczanie kilku odcinkow: przycisk nad lista i pasek z tym, co mozna z nimi zrobic. acts(zaznaczone) -> przyciski
function pick(l,acts){const on=new Set,bar=el('div',{className:'wybp',role:'toolbar',ariaLabel:'Zaznaczone odcinki',hidden:true}),btn=el('button',{type:'button',className:'bare',textContent:'Zaznacz odcinki',onclick:()=>mode(bar.hidden)});
 const draw=()=>{for(const f of l)f.box?.setAttribute('aria-checked',on.has(f));const s=l.filter(f=>on.has(f)),all=s.length===l.length;
  bar.replaceChildren(el('b',{className:'gap',role:'status',textContent:s.length?`Zaznaczone: ${s.length}`:'Kliknij odcinki, które chcesz zaznaczyć'}),el('button',{type:'button',textContent:all?'Odznacz wszystkie':'Zaznacz wszystkie',onclick:()=>{on.clear();if(!all)l.forEach(f=>on.add(f));draw()}}),...(s.length?acts(s):[]),el('button',{type:'button',textContent:'Gotowe',onclick:()=>{mode(false);btn.focus()}}))};
 const mode=y=>{bar.hidden=!y;on.clear();btn.textContent=y?'Zakończ zaznaczanie':'Zaznacz odcinki';for(const f of l){f.box?.remove();f.box=null;f.card.classList.toggle('wyb',y);for(const x of f.card.children)x.inert=y;if(y){f.box=el('button',{type:'button',className:'wy',role:'checkbox',ariaLabel:nr(f)+(f.title?', '+f.title:''),onclick:()=>{on[on.has(f)?'delete':'add'](f);draw()}});f.card.append(f.box)}}if(y)draw()};
 return[btn,bar]}
return{hero,down,pick,facts,inf,about,list(m,s,hs,more){const box=el('div',{className:'eps_'},...m.files.filter(f=>f.season===s).map(f=>card(m,f,hs,more)));queueMicrotask(()=>info(m,s,box));return el('div',{className:'eps'},box)}}})();
"""
