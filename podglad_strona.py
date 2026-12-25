"""Podgląd po najechaniu na plakat w Bibliotece i na kartę „Ostatnio oglądane”. Style i skrypt wstawiane do PAGE."""

CSS = r"""
#hv{position:fixed;z-index:9;font-size:14px;line-height:1.4}#hv>i{position:absolute;inset:0;border-radius:14px;box-shadow:0 18px 50px #000c}#hv>div{position:relative;overflow:hidden;border-radius:14px;background:var(--up);cursor:pointer}#hv.wait button{pointer-events:none}
#hv .art{position:relative;aspect-ratio:16/9;background:var(--line);overflow:hidden}#hv .art img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 22%;transition:opacity .25s}#hv .art::after{content:"";position:absolute;inset:45% 0 0;background:linear-gradient(#0000,var(--up))}
#hv .gh{position:absolute;z-index:2;object-fit:cover;pointer-events:none}#hv .bd{display:grid;gap:8px;padding:2px 16px 16px;position:relative}#hv .bd>b{font-size:18px;font-weight:700;line-height:1.25;overflow-wrap:anywhere}#hv .bd>p{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden;color:var(--dim)}#hv progress{height:4px;flex:1;background:var(--line)}
#hv .pl{display:flex;align-items:center;gap:8px;background:#fff;color:#14121d;font-weight:700}#hv .pl:hover{background:#ddd9ea}#hv .row button:not(.pl){background:#ffffff1f}#hv .row button:not(.pl):hover{background:#ffffff33}
#hv.lo_>i,#hv.lo_>div{border-radius:0 0 14px 14px}#hv.lo_ .bd{padding:10px 12px 14px}.lo.hvo{border-radius:12px 12px 0 0}#hv.gora>i,#hv.gora>div{border-radius:14px 14px 0 0}.lo.hvo.gora{border-radius:0 0 12px 12px}
"""

# .tile i .lo maja w polu m dane tytulu; po tym skrypt poznaje, co pod kursorem da sie obejrzec
JS = r"""
(()=>{
const WAIT=380,CALM=matchMedia('(prefers-reduced-motion:reduce)'),EASE='cubic-bezier(.2,.8,.2,1)';
let box=null,at=null,want=null,openT=0,shutT=0,px=0,py=0;
const over=t=>{const e=t.closest?.('.tile,.lo');return e?.m?.key&&!t.closest('.x')?e:null},mine=t=>!!box&&(box.contains(t)||t.closest?.('.tile,.lo')?.m?.key===at.m.key),ms=n=>CALM.matches?0:n;
const forget=()=>{clearTimeout(openT);want=null};
function shut(now){forget();clearTimeout(shutT);shutT=0;if(!box)return;const b=box;box=null;at.classList.remove('hvo');b.style.pointerEvents='none';if(now||!ms(1))return b.remove();
 b.lastChild.animate([{clipPath:'inset(0 round 14px)'},{clipPath:b.from}],{duration:170,easing:'ease-in',fill:'forwards'});b.animate([{opacity:1},{opacity:0}],{duration:170,easing:'ease-in',fill:'forwards'}).onfinish=()=>b.remove()}
const image=(u,p)=>el('img',{src:u,alt:'',draggable:false,onerror:e=>e.target.remove(),...p}),web=u=>/^https?:/.test(u||'');
function fill(m,f,card){const ser=m.kind==='series',w=f?.watch,art=el('div',{className:'art'}),more=()=>location.hash='#biblioteka/'+encodeURIComponent(m.key);
 if(web(m.poster))art.append(image(m.poster));if(web(m.background))art.append(image(m.background,{style:'opacity:0',onload:e=>e.target.style.opacity=1}));
 const play=el('button',{type:'button',className:'pl',disabled:!f,onclick:e=>{e.stopPropagation();watch(f.path)}});play.innerHTML='<svg width="14" height="16" viewBox="0 0 14 16" fill="currentColor" aria-hidden="true"><path d="M1 1.2v13.6a.8.8 0 0 0 1.2.7l11.2-6.8a.8.8 0 0 0 0-1.4L2.2.5A.8.8 0 0 0 1 1.2z"/></svg>';play.append(!f?'Dysk odłączony':w.pos>5?'Wznów od '+hms(w.pos):'Oglądaj');
 const ep=ser&&f?(f.season?`Sezon ${f.season}, odcinek ${f.episode??'?'}`:'Odcinek specjalny')+(f.title?': '+f.title:''):'',bar=el('progress',{max:w?.dur||1,value:w?.pos||0,ariaLabel:'Obejrzano'}),n=new Set(m.files.map(f=>f.season+'x'+f.episode)).size;
 const facts=[m.year,ser?many(n,'odcinek','odcinki','odcinków'):m.files[0].minutes?m.files[0].minutes+' min':'',m.genres.slice(0,2).map(gatPl).join(', '),m.rating&&'★\u00a0'+dec(m.rating)].filter(Boolean).join('  ·  ');
 return el('div',{onclick:more},...(card?[]:[art]),el('div',{className:'bd'},...(card?[]:[el('b',{textContent:m.name})]),...(ep&&!(card&&!f.title)?[el('span',{textContent:ep})]:[]),
  ...(!card&&w?.pos>5&&w.dur?[el('div',{className:'row dim'},bar,`zostało ${Math.max(1,Math.round((w.dur-w.pos)/60))} min`)]:[]),
  el('div',{className:'row'},play,el('button',{type:'button',textContent:ser?'Odcinki':'Szczegóły',onclick:e=>{e.stopPropagation();more()}})),el('span',{className:'dim',textContent:facts}),...(m.description?[el('p',{textContent:m.description})]:[])))}
async function show(e){const key=e.m.key,late=new Promise(r=>openT=setTimeout(r,WAIT));let m,rec;
 try{[m,rec]=await Promise.all([api('biblioteka/pozycja?key='+encodeURIComponent(key)),api('odtwarzacz/ostatnie').catch(()=>[]),late])}catch{return}
 if(want!==e||!e.isConnected||document.querySelector('dialog[open]')||document.hidden)return;
 shut(true);const card=e.matches('.lo'),r=(card?e:e.querySelector('.pst')).getBoundingClientRect(),z=document.querySelector('main').getBoundingClientRect(),w=card?r.width+20:Math.min(Math.max(350,r.width*2.1),450,z.width-16);
 const c=fill(m,nextUp(m,card?e.m.path:rec.find(x=>x.key===key)?.path),card),b=el('div',{id:'hv',className:'wait'+(card?' lo_':'')},el('i'),c);b.style.width=w+'px';b.style.visibility='hidden';document.body.append(b);
 // plakat zostaje pod obrazkiem, a nie pod przyciskami, zeby szybkie klikniecie nie wlaczylo filmu
 const h=b.offsetHeight,x=card?r.left-10:Math.max(z.left+8,Math.min(r.left+r.width/2-w/2,z.right-8-w)),up=card&&r.bottom+h>z.bottom,y=card?up?r.top-h:r.bottom:Math.max(z.top+8,Math.min(r.top-14,z.bottom-8-h));
 // karta rozwija sie w dol, a gdy brakuje tam miejsca, w gore; nigdy nie zaslania swojego „x”
 if(card&&y<z.top)return b.remove();b.classList.toggle('gora',up);
 b.style.left=x+'px';b.style.top=y+'px';b.style.visibility='';box=b;at=e;b.home=r;
 const pad=v=>Math.max(0,v)+'px';b.from=card?up?'inset(100% 0 0 0 round 0)':'inset(0 0 100% 0 round 0)':`inset(${pad(r.top-y)} ${pad(x+w-r.right)} ${pad(y+h-r.bottom)} ${pad(r.left-x)} round 10px)`;
 if(card){e.classList.add('hvo');e.classList.toggle('gora',up);e.querySelector('.go')?.removeAttribute('title')}
 else if(web(m.poster)&&ms(1)){const g=image(m.poster,{className:'gh'});Object.assign(g.style,{left:r.left-x+'px',top:r.top-y+'px',width:r.width+'px',height:r.height+'px'});c.append(g);g.style.transformOrigin='0 0';g.animate([{transform:'none'},{transform:`translate(${x-r.left}px,${y-r.top}px) scale(${w/r.width})`}],{duration:340,easing:EASE,fill:'forwards'});g.animate([{opacity:1},{opacity:0}],{duration:300,easing:'ease-in',fill:'forwards'}).onfinish=()=>g.remove()}
 b.firstChild.animate([{opacity:0},{opacity:1}],{duration:ms(340),easing:'ease-in'});if(ms(1))c.querySelector('.bd').animate([{opacity:0,transform:'translateY(10px)'},{opacity:1,transform:'none'}],{duration:240,delay:130,easing:EASE,fill:'backwards'});
 c.animate([{clipPath:b.from},{clipPath:card?`inset(0 round ${up?'14px 14px 0 0':'0 0 14px 14px'})`:'inset(0 round 14px)'}],{duration:ms(340),easing:EASE}).onfinish=()=>b.classList.remove('wait')}
addEventListener('pointermove',e=>{if(e.pointerType!=='mouse'||e.screenX===px&&e.screenY===py)return;px=e.screenX;py=e.screenY;
 if(box){if(mine(e.target)){clearTimeout(shutT);shutT=0;return forget()}if(!shutT)shutT=setTimeout(shut,140)}
 const t=e.buttons?null:over(e.target);if(t===want)return;forget();if(t){want=t;show(t)}},{passive:true});
document.documentElement.addEventListener('pointerleave',()=>shut());
addEventListener('pointerdown',e=>{forget();if(box&&!box.contains(e.target))shut()},true);
// podglad lezy nad lista, wiec kolko myszy musi trafic do listy pod nim
addEventListener('wheel',e=>{forget();if(!box)return;if(box.contains(e.target)&&!e.ctrlKey)$('lc').scrollBy(0,e.deltaY*(e.deltaMode?30:1));shut()},{passive:true});
addEventListener('scroll',()=>{if(!box||!at.isConnected)return;const r=(at.matches('.lo')?at:at.querySelector('.pst')).getBoundingClientRect();if(Math.abs(r.top-box.home.top)+Math.abs(r.left-box.home.left)>4)shut()},true);
addEventListener('keydown',e=>{if(e.key==='Escape')shut()});addEventListener('hashchange',()=>shut(true));
})();
"""
