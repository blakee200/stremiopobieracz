"""Wygląd Biblioteki, strony serialu i filmu: duży kadr w tle, logo tytułu i kolor tła wzięty z kadru. Style i skrypt wstawiane do PAGE."""

HTML = r"""<div id="kadr" aria-hidden="true"></div>"""

CSS = r"""
/* kadr lezy pod trescia i przewija sie razem z nia (KADR.move) */
#lib{position:relative;isolation:isolate}#kadr{position:absolute;z-index:-1;inset:0 0 auto;height:min(78vh,900px);pointer-events:none;overflow:hidden}
#kadr img{position:absolute;right:0;top:0;width:min(100%,2300px);height:100%;object-fit:cover;object-position:50% 20%;-webkit-mask:linear-gradient(90deg,#0000,#0003 22%,#0009 42%,#000 66%),linear-gradient(#0009,#000 16%,#000 52%,#0000);-webkit-mask-composite:source-in;mask:linear-gradient(90deg,#0000,#0003 22%,#0009 42%,#000 66%),linear-gradient(#0009,#000 16%,#000 52%,#0000);mask-composite:intersect}
#kadr img.jasny{opacity:.55}#kadr img.plakat{filter:blur(38px);opacity:.5}
.lot{position:fixed;z-index:8;object-fit:cover;pointer-events:none;border-radius:12px}
/* naglowek z logo; nazwa zostaje w tekscie dla czytnika */
.lg_{font-size:clamp(32px,3.4vw,54px);font-weight:700;line-height:1.1;letter-spacing:-.02em;overflow-wrap:anywhere}.lg_.czeka{visibility:hidden}.lg_ img{display:block;max-width:min(100%,430px);max-height:clamp(84px,15vh,150px)}.lg_.jest span{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.hero_{display:flex;flex-direction:column;justify-content:flex-end;align-items:flex-start;gap:14px;max-width:620px;flex:none}.hero_ p{font-size:16px;line-height:1.55;text-wrap:pretty}.hero_ .mt{font-size:14.5px;font-weight:500;color:#ffffffc4}.hero_ .czyn{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:6px}.hero_ .zost{font-size:14px;color:#ffffffb0;margin-left:4px}
.hero_ .main.hero{height:50px;border-radius:25px;padding:0 26px 0 22px;font-size:16px;font-weight:700;gap:11px}.hero_ .ic{width:50px;height:50px;border-radius:50%}
#lib .ic,#lib .szk{background:#ffffff1f}#lib .ic:hover:not(:disabled),#lib .szk:hover:not(:disabled){background:#ffffff38}#lib .ic{border-radius:50%}#lib>#ll>.row>.ic,#li>.row>.ic{width:42px;height:42px}.szk{border-radius:21px;height:42px;padding:0 20px}
/* Biblioteka */
.view h1:has(+:is(.tabs[aria-label=Biblioteka],#lk)){position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}.view h1+.tabs[aria-label=Biblioteka]{margin-left:-14px}
/* glowny podzial: rodzaj, duzy i zawsze widoczny */
#lk{display:flex;gap:8px}#lk button,#lmo{height:46px;border-radius:23px;border-color:transparent;background:#ffffff1f;-webkit-backdrop-filter:blur(16px) brightness(.62);backdrop-filter:blur(16px) brightness(.62)}#lk button{padding:0 20px;font-size:18px;font-weight:700}#lk i{font-style:normal;font-weight:500;font-size:14px;color:#ffffffc4;margin-left:8px}#lk i:empty{display:none}#lk button:hover:not(:disabled),#lmo:hover{background:#ffffff38}#lk button[aria-pressed=true],#lk button[aria-pressed=true]:hover{background:#fff;color:#14121c}#lk button[aria-pressed=true] i{color:#14121cb0}
#lmo{display:inline-flex;align-items:center;gap:7px;padding:0 16px;color:#ffffffd9}
.tabs button,.tabs button[aria-selected=true]{border-bottom:0}.tabs button:hover{background:none}.tabs button[aria-selected=true]{font-weight:700}
#lq{flex:0 1 250px;height:42px;border-radius:21px;padding:0 18px;border-color:transparent;background:#ffffff1f}#lq::placeholder{color:#ffffffc4}#lq,#ltb,[data-mnu=lmn],#li>.row>:is(.ic,.szk){-webkit-backdrop-filter:blur(16px) brightness(.62);backdrop-filter:blur(16px) brightness(.62)}#ltb[aria-expanded=true]{border-color:transparent;background:#ffffff38}
#lc #lm{order:9}#lc #lm.err,#lc #lm.pusto{order:0}#lh{min-height:clamp(280px,43vh,500px);padding-bottom:10px}#lh p{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden}.szuka #lh,.szuka #lo{display:none}
#lo h2,#lib .pgr h2{font-size:20px;font-weight:700;letter-spacing:-.01em}#lib .pgr h2 i{font-style:normal;font-weight:500;font-size:15px;color:var(--dim);margin-left:9px;letter-spacing:0}#lib .pgr .bare{color:var(--dim)}#lib .pgr .bare:hover{color:var(--fg);background:none}#lib .pst{border-radius:12px}
#lib .pgl{gap:18px}#lib .pgl .tile{width:clamp(150px,12vw,240px)}#lib .grid{grid-template-columns:repeat(auto-fill,minmax(clamp(140px,11vw,220px),1fr))}
#lo>div{grid-auto-columns:clamp(236px,19.5vw,400px);gap:20px;padding:10px;margin:0 -10px}#lo h2{margin:0}#lib #lc{margin-left:-10px;padding-left:10px}#lib .pgr{margin-left:-4px}#lib .grid{padding-left:0}
.lo,.lo:hover{background:none}.lo .go,.lo .go:hover{display:block;padding:0;background:none}.lo .th{border-radius:12px}.lo .go b{display:block;margin-top:10px;font-size:15px}.lo .th progress{position:absolute;inset:auto 0 0;border-radius:0;background:#ffffff4d}.lo .th progress::-webkit-progress-bar{background:#ffffff4d}.lo .th progress::-webkit-progress-value{background:#fff}.lo .th progress::-moz-progress-bar{background:#fff}
.lo .x,.lo .x:hover{top:8px;right:8px;width:36px;height:36px;border-radius:18px;background:#000a;color:#fff;font-size:22px}.lo .x:hover{background:#000}.lo .x.tak,.lo .x.tak:hover{height:36px;font-size:14px}
.lo.hvo{background:var(--up);box-shadow:0 0 0 10px var(--up)}@media(hover:hover){.lo .x{opacity:0}.lo:hover .x,.lo .x:focus-visible,.lo .x.tak{opacity:1}}
#kadr img,.hero_{animation:kadr .45s ease-out backwards}@keyframes kadr{from{opacity:0}}@media(prefers-reduced-motion:reduce){#kadr img,.hero_{animation:none}}
/* gdy tekst lezy na calej szerokosci kadru, obraz gasnie z gory na dol */
@media(max-width:1280px){#lq{flex-basis:120px}}
@media(max-width:1180px){#kadr img{-webkit-mask:linear-gradient(#000b,#000 12%,#0009 34%,#0004 58%,#0000);mask:linear-gradient(#000b,#000 12%,#0009 34%,#0004 58%,#0000)}}
@media(max-width:760px){#kadr{height:min(64vh,560px)}.hero_ .czyn{gap:8px}.hero_ .main.hero{height:46px;padding:0 18px 0 15px;font-size:15px;gap:9px}.hero_ .ic{width:44px;height:44px}.hero_ .zost{margin-left:0}#ll>.row>.gap{display:none}#lib #lc{margin-left:0;padding-left:0}.lg_ img{max-width:min(76vw,300px);max-height:92px}#lh{min-height:42vh}.hero_{gap:11px}.hero_ p{font-size:15px}
#lk{flex:1 0 100%;order:2;gap:6px}#lk button{flex:1 1 auto;height:44px;padding:0 6px;font-size:16px}#lk i{display:none}#lmo{height:42px;padding:0 13px}#lq{flex:1 1 90px}#lib .pgl{gap:12px}#lib .pgl .tile{width:124px}#lib .grid{grid-template-columns:repeat(auto-fill,minmax(100px,1fr))}#lo>div{grid-auto-columns:min(64vw,270px);gap:14px}}
"""

JS = r"""
// ---------- kadr, logo i kolor tla ----------
const KADR=(()=>{const box=$('kadr'),LOGO=new Map,CALM=matchMedia('(prefers-reduced-motion:reduce)'),web=u=>/^https?:/.test(u||'');let now='',from=null;
// anonymous pozwala odczytac piksele; serwer, ktory tego nie wspiera, dostaje drugie, zwykle zapytanie
const load=(u,cors=true)=>new Promise((ok,no)=>{const i=new Image;if(cors)i.crossOrigin='anonymous';i.onload=()=>ok(i);i.onerror=()=>cors?load(u,false).then(ok,no):no(new Error('brak obrazka'));i.src=u});
function pixels(i,w,h){const c=el('canvas',{width:w,height:h}),x=c.getContext('2d',{willReadFrequently:true});x.drawImage(i,0,0,w,h);return[c,x,x.getImageData(0,0,w,h)]}
// kolor kadru, bardzo przyciemniony, zostaje tlem calej strony
function tone(i){try{const d=pixels(i,32,18)[2].data;let r=0,g=0,b=0,n=0,l=0;for(let k=0;k<d.length;k+=4){const M=Math.max(d[k],d[k+1],d[k+2]),m=Math.min(d[k],d[k+1],d[k+2]),w=1+(M-m)/16;r+=d[k]*w;g+=d[k+1]*w;b+=d[k+2]*w;n+=w;l+=(M+m)/2}
 r/=n;g/=n;b/=n;const M=Math.max(r,g,b),m=Math.min(r,g,b),c=M-m,h=!c?0:M===r?((g-b)/c+6)%6:M===g?(b-r)/c+2:(r-g)/c+4;return{bg:`hsl(${Math.round(h*60)} ${Math.round(Math.min(28,c/(M||1)*50))}% 6%)`,light:l/(d.length/4)>150}}catch{return{bg:'',light:false}}}
const tint=c=>c?document.body.style.setProperty('--tlo',c):document.body.style.removeProperty('--tlo');
const hide=()=>{box.hidden=!libKey()&&$('lc').classList.contains('szuka')};
function move(){const s=libKey()?document.querySelector('#li .film'):$('lc');box.style.transform=`translateY(${-(s?.scrollTop||0)}px)`}
// klikniety plakat rosnie do rozmiaru kadru
function fly(){const f=from;from=null;if(!f||Date.now()-f.at>2500||CALM.matches)return;const r=box.getBoundingClientRect(),g=el('img',{src:f.src,alt:'',className:'lot'});Object.assign(g.style,{left:f.r.left+'px',top:f.r.top+'px',width:f.r.width+'px',height:f.r.height+'px'});document.body.append(g);
 g.animate([{opacity:1},{opacity:.5,offset:.45},{left:r.left+'px',top:r.top+'px',width:r.width+'px',height:r.height+'px',opacity:0}],{duration:420,easing:'cubic-bezier(.3,.7,.2,1)',fill:'forwards'}).onfinish=()=>g.remove()}
async function set(m){hide();move();const u=web(m.background)?m.background.replace('/background/medium/','/background/big/'):'',k=m.key+u;if(k===now)return;now=k;fly();let i=null,p=false;
 if(u)i=await load(u).catch(()=>null);if(!i&&web(m.poster)){p=true;i=await load(m.poster).catch(()=>null)}if(now!==k)return;
 if(!i){box.replaceChildren();return tint('')}const t=tone(i);i.alt='';i.className=p?'plakat':t.light?'jasny':'';box.replaceChildren(i);tint(t.bg)}
function clear(){now='';box.replaceChildren();tint('')}
// logo bez pustych brzegow; calkiem czarne zamienia sie w biale, bo tlo jest ciemne
async function logo(id){const i=await load(`https://images.metahub.space/logo/medium/${id}/img`);const w=i.naturalWidth,h=i.naturalHeight,[c,x,I]=pixels(i,w,h),d=I.data;let l=w,r=0,t=h,b=0,n=0,lit=0;
 for(let y=0;y<h;y++)for(let q=0;q<w;q++){const k=(y*w+q)*4;if(d[k+3]<24)continue;if(q<l)l=q;if(q>r)r=q;if(y<t)t=y;if(y>b)b=y;n++;if(Math.max(d[k],d[k+1],d[k+2])>95)lit++}
 if(!n)return'';if(lit<n*.04){for(let k=0;k<d.length;k+=4)d[k]=d[k+1]=d[k+2]=255;x.putImageData(I,0,0)}
 const o=el('canvas',{width:r-l+1,height:b-t+1});o.getContext('2d').drawImage(c,-l,-t);return o.toDataURL()}
function title(tagName,m){const h=el(tagName,{className:'lg_'},el('span',{textContent:m.name}));if(!/^tt\d+$/.test(m.id||''))return h;h.classList.add('czeka');
 if(!LOGO.has(m.id))LOGO.set(m.id,logo(m.id).catch(()=>''));
 Promise.race([LOGO.get(m.id),new Promise(r=>setTimeout(r,1500,''))]).then(u=>{h.classList.remove('czeka');if(u){h.prepend(el('img',{src:u,alt:''}));h.classList.add('jest')}});return h}
const left=(pos,dur)=>pos>5&&dur?[el('span',{className:'zost',textContent:`zostało ${Math.max(1,Math.round((dur-pos)/60))} min`})]:[];
// pierwszy z ostatnio ogladanych tytulow na gorze Biblioteki
let last='';function shelf_(x){const H=$('lh');H.hidden=!x;if(!x){last='';if(!libKey())clear();return}if(!libKey())set(x);const j=JSON.stringify(x);if(j===last)return;last=j;
 const ser=x.kind==='series',p=el('p',{className:'dsc'}),open=()=>location.hash='#biblioteka/'+encodeURIComponent(x.key);
 H.replaceChildren(title('h2',x),...(ser?[el('div',{className:'mt',textContent:(x.season?`Sezon ${x.season}, odcinek ${x.episode??'?'}`:'Odcinek specjalny')+(x.title?': '+x.title:'')})]:[]),p,
  el('div',{className:'czyn'},UI.both(el('button',{type:'button',className:'main hero',onclick:()=>watch(x.path)}),'play',x.pos>5?'Wznów':'Oglądaj'),
   ...(ser&&NOTKA.has(x)?[UI.ico(el('button',{type:'button',onclick:guard(()=>NOTKA.dialog(x.path))}),'text','Podsumowanie tego, co było przed tym odcinkiem')]:[]),
   ...UI.menu('Więcej: '+x.name,[el('button',{type:'button',textContent:ser?'Wszystkie odcinki':'Szczegóły',onclick:open}),el('button',{type:'button',textContent:`Oznacz ${ser?'odcinek':'film'} jako obejrzany`,onclick:guard(async()=>{await api('biblioteka/oznacz',{paths:[x.path],on:true});recent(await api('odtwarzacz/ostatnie'));msg((ser?'Odcinek':'Film')+' oznaczony jako obejrzany.')})}),el('button',{type:'button',textContent:'Usuń z ostatnio oglądanych',onclick:guard(async()=>recent(await api('odtwarzacz/zapomnij',{key:x.key})))})]),...left(x.pos,x.dur)));
 (async()=>{let t=ser&&x.id?await SER.about(x.id,x.season,x.episode).catch(()=>''):'';if(!t)t=(await api('biblioteka/pozycja?key='+encodeURIComponent(x.key))).description;p.textContent=t||''})().catch(()=>{})}
addEventListener('click',e=>{const t=e.target.closest?.('#lg .tile,#hv'),i=t&&[...t.querySelectorAll('.pst img,.art img')].at(-1);if(i)from={r:i.getBoundingClientRect(),src:i.src,at:Date.now()}},true);
$('lib').addEventListener('scroll',e=>{if(e.target===$('lc')||e.target.matches?.('.film'))move()},true);
return{set,clear,hide,move,title,left,shelf:shelf_}})();
"""
