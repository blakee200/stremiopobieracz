"""Tryb telewizorowy: pełnoekranowa biblioteka i odtwarzanie z kanapy. Style, elementy i skrypt wstawiane do PAGE.

Nie ma tu szukania ani pobierania, tylko to, co już jest na dysku. Pada czyta przeglądarka (Gamepad API), więc nie
trzeba nic instalować. Skrypt przenosi podświetlenie do najbliższego elementu w danym kierunku, a listy wyboru
z odtwarzacza otwiera we własnym oknie, bo wbudowanych nie da się obsłużyć padem.
"""

CSS = r"""
#tvm{position:fixed;inset:0;z-index:9;display:flex;flex-direction:column;background:#0b0a11;overflow:hidden;font-size:18px}body.tv #up,body.tv #od .dom,body.tv #odtv details,body.tv #odw{display:none}body.tv.pad,body.tv.pad *{cursor:none!important}
#tvbg{position:absolute;inset:0 0 auto auto;width:72%;height:78%;object-fit:cover;object-position:center 20%;opacity:0;transition:opacity .35s;mask-image:linear-gradient(90deg,#0000,#000 55%),linear-gradient(#000 45%,#0000);mask-composite:intersect}#tvbg.on{opacity:.55}
#tvm>:not(#tvbg){position:relative}#tvh{display:flex;align-items:center;gap:12px;padding:26px 60px 0}#tvh .logo{padding:0;font-size:19px}#tvh button{background:#ffffff1a}#tvh time{font-size:22px;font-weight:600;margin-left:10px;font-variant-numeric:tabular-nums}
#tvi{padding:20px 60px 0;height:264px;flex:none;max-width:1060px;display:flex;flex-direction:column;justify-content:flex-end;gap:10px;text-shadow:0 1px 10px #000a}#tvi h1{font-size:44px;font-weight:700;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;flex:none}#tvi p{line-height:1.5;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden;flex:none}
#tvb_{padding:20px 60px 0;display:flex;gap:12px;flex-wrap:wrap}#tvb_:empty{display:none}#tvb_ button{height:54px;padding:0 26px;font-size:19px;border-radius:13px}#tvb_ .chip{height:46px;min-height:0;padding:0 20px;font-size:17px}#tvb_ i{flex-basis:100%}
#tvr{flex:1;overflow:hidden auto;scrollbar-width:none;padding:14px 0 30px;scroll-padding-top:14px}.tvs{padding-top:8px}.tvs:last-child{min-height:100%}.tvs h2{padding:0 60px;font-size:22px}
.tvl{display:flex;gap:20px;overflow:auto hidden;padding:18px 60px 14px;scrollbar-width:none}.tc{all:unset;box-sizing:border-box;cursor:pointer;flex:none;width:186px;display:grid;gap:8px;align-content:start;font-size:16px;line-height:1.3;transition:transform .14s}.tc.w{width:322px}.tc .pst,.tc .th{outline:0 solid #fff;border-radius:12px;box-shadow:0 8px 22px #0007}.tc b{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.tc progress{position:absolute;left:0;right:0;bottom:0;border-radius:0}.tc:disabled{opacity:.45}
body.tv .tc:focus{outline:none;transform:scale(1.07)}.tc:focus .pst,.tc:focus .th{outline:4px solid #fff}
body.tv :focus{outline:4px solid #fff;outline-offset:2px}body.tv #tvb_ button:focus,body.tv #tvh button:focus{background:#fff;color:#17141f;outline:none}body.tv #odi .oi:focus,body.tv #odp :focus,body.tv #odmn :focus,body.tv #odre :focus,body.tv #odtv :focus,body.tv #pk :focus{outline-offset:-1px}
#tvf{display:flex;gap:26px;padding:12px 60px 20px;font-size:16px;color:var(--dim);background:linear-gradient(#0000,#0b0a11 40%)}#tvf span{display:flex;gap:9px;align-items:center}body:not(.pad) #tvf{visibility:hidden}
.pb{display:inline-grid;place-items:center;min-width:26px;height:26px;padding:0 7px;border-radius:13px;background:var(--fg);color:#17141f;font-size:13px;font-weight:700;line-height:1;white-space:nowrap}
body.tv.pad #odc button:first-of-type::after{content:var(--px);display:inline-block;margin-left:9px;min-width:22px;padding:0 6px;border-radius:11px;background:#fff;color:#17141f;font-size:12px;font-weight:700;line-height:22px;text-align:center}
#pk{border:1px solid var(--line);border-radius:16px;background:var(--card);width:min(560px,calc(100% - 32px));max-height:calc(100% - 40px);padding:24px;overflow:hidden}#pk[open]{display:flex;flex-direction:column;gap:16px}#pk.wide{width:min(900px,calc(100% - 32px))}
#pk .l{overflow:auto;display:grid;gap:6px;padding:4px;scrollbar-width:thin}#pk .l button{height:auto;min-height:46px;padding:9px 14px;text-align:left;white-space:normal}#pk .l button[aria-current]{border-color:var(--acc2)}#pk .two2{display:grid;grid-template-columns:1fr 1.15fr;gap:32px;overflow:auto}#pk dl{display:grid;grid-template-columns:auto 1fr;gap:9px 14px;margin:0;align-content:start;align-items:center}#pk dt{display:flex;gap:4px}#pk dd{margin:0}#pk dl h2{grid-column:1/-1;font-size:16px}
@media(max-width:760px){nav>button[data-v=tv]{display:none}}
"""

NAV = ('<button type="button" data-v="tv"><svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" '
       'aria-hidden="true"><rect x="2" y="3.5" width="16" height="10.5" rx="1.5"/><path d="M7 17h6"/></svg>Tryb telewizorowy</button>')

HTML = r"""<div id="tvm" hidden><img id="tvbg" alt=""><div id="tvh"><div class="logo"><img src="/favicon.ico" alt="">Komado</div><span class="gap"></span><button type="button" id="tvg" hidden></button><button type="button" id="tvk">Sterowanie</button><button type="button" id="tve">Wyjdź</button><time id="tvc"></time></div>
<div id="tvi" aria-live="polite"></div><div id="tvb_"></div><div id="tvr"></div><div id="tvf" aria-hidden="true"></div></div>
<dialog id="pk"></dialog>"""

JS = r"""
// ---------- tryb telewizorowy i kontroler ----------
(()=>{
const pk=$('pk'),B=document.body,PL=()=>B.dataset.v==='ogladaj',TV=()=>B.classList.contains('tv');
// ---- nazwy przyciskow: Xbox, PlayStation albo Nintendo ----
const XB={a:'A',b:'B',x:'X',y:'Y',lb:'LB',rb:'RB',lt:'LT',rt:'RT',view:'View',menu:'Menu'};let L=XB,padId='';
function names(id){if(id===padId)return;padId=id;L=/054c|dualsense|dualshock|playstation|^wireless controller/i.test(id)?{a:'✕',b:'○',x:'□',y:'△',lb:'L1',rb:'R1',lt:'L2',rt:'R2',view:'Create',menu:'Options'}
 :/057e|nintendo|joy-con/i.test(id)?{a:'B',b:'A',x:'Y',y:'X',lb:'L',rb:'R',lt:'ZL',rt:'ZR',view:'−',menu:'+'}:XB;B.style.setProperty('--px',JSON.stringify(L.x));hint()}
const pb=t=>el('span',{className:'pb',textContent:t}),hint=()=>$('tvf').replaceChildren(...[[L.a,'wybierz'],[L.b,'wróć'],[L.lt+' '+L.rt,'przeskocz dalej'],[L.view,'sterowanie']].map(([k,t])=>el('span',{},pb(k),t)));
// ---- wejscie, wyjscie i wielkosc. Calosc jest projektowana na 1600x900 i skalowana do ekranu ----
const ZOOMS={0.85:'mniejsza',1:'zwykła',1.2:'większa'},zoom=()=>{const z=TV()?Math.max(.8,Math.min(innerWidth/1600,innerHeight/900,3))*(+localStorage.tvZoom||1):1;document.documentElement.style.zoom=z===1?'':z};
addEventListener('resize',zoom);let from='',shown_='',timer=0;
const wide=()=>{if(ODT.FS&&!ODT.fsEl())ODT.fsOn(document.documentElement).catch(()=>{})};
function set(v){if(v===TV())return;B.classList.toggle('tv',v);zoom();if(v)wide();else{B.classList.remove('pad');if(ODT.fsEl())ODT.fsOff().catch(()=>{})}}
function route(){const v=B.dataset.v;$('tvm').hidden=v!=='tv';clearInterval(timer);if(pk.open)pk.close();if(v==='tv'){set(true);from=location.hash;let n=0;timer=setInterval(()=>{clock();if(++n%10===0&&!key_()&&!document.hidden)home().catch(()=>{})},2000);clock();const k=key_();if(shown_!==k){shown_=k;$('tvi').replaceChildren();$('tvb_').replaceChildren();$('tvr').replaceChildren();back_('')}
  (k?item(k):home()).catch(e=>msg(e.message,1))}else if(v!=='ogladaj'){set(false);shown_=''}}
const key_=()=>decodeURIComponent(location.hash.slice(4)),leave=()=>location.hash='#biblioteka';
function clock(){$('tvc').textContent=new Date().toLocaleTimeString('pl',{hour:'2-digit',minute:'2-digit'});const g=$('tvg');g.hidden=$('tvp').hidden;g.textContent=$('tvo').textContent&&($('tvo').lastChild.textContent+', '+$('tvo').firstChild.textContent);g.onclick=()=>$('tvo').click()}
ODT.home=()=>TV()?from||'#tv':'';
// ---- opis i tlo podswietlonego tytulu ----
const full_=new Map;const details=async k=>{if(!full_.has(k)){const p=api('biblioteka/pozycja?key='+encodeURIComponent(k));full_.set(k,p);p.catch(()=>full_.delete(k))}return full_.get(k)};
function back_(u){const i=$('tvbg');if(i.dataset.u===u)return;i.dataset.u=u;i.classList.remove('on');if(!/^https?:/.test(u))return;const n=new Image;n.onload=()=>{if(i.dataset.u===u){i.src=u;i.classList.add('on')}};n.src=u}
const about=m=>[m.year,m.kind==='series'?many(new Set(m.files?.map(f=>f.season+'x'+f.episode)).size||m.have||1,'odcinek','odcinki','odcinków'):m.files?.[0].minutes?m.files[0].minutes+' min':m.runtime,m.genres?.slice(0,3).join(', '),m.rating&&'★\u00a0'+dec(m.rating)].filter(Boolean).join('  ·  ');
const info=(t,s,d)=>$('tvi').replaceChildren(el('h1',{textContent:t}),el('span',{className:'dim',textContent:s||''}),el('p',{textContent:d||''}));
let infoT=0,infoK='';function peek_(m,sub){infoK=m.key;clearTimeout(infoT);infoT=setTimeout(async()=>{try{const f=await details(m.key);if(infoK!==m.key||key_()||!TV())return;info(f.name,sub||about(f),f.description);back_(f.background)}catch{info(m.name,sub||about(m))}},$('tvi').firstChild?160:0)}
// ---- biblioteka ----
function card_(m,sub,open,seen_){const p=pic(m);if(m.pos>5&&m.dur)p.append(el('progress',{max:m.dur,value:m.pos}));if(seen_)p.append(el('span',{className:'bdg',title:'Obejrzane',textContent:'✓'}));
 const b=el('button',{type:'button',className:'tc',onclick:open},p,el('b',{textContent:m.name}));if(sub)b.append(el('span',{className:'dim',textContent:sub}));b.onfocus=()=>peek_(m,sub&&[sub,m.title].filter(Boolean).join(': '));b.onpointerenter=e=>{if(e.movementX||e.movementY)b.onfocus()};return b}
const row=(t,l)=>l.length?[el('section',{className:'tvs'},el('h2',{textContent:t}),el('div',{className:'tvl'},...l))]:[];
let homeH='';async function home(){await ODT.left;const[r,l]=await Promise.all([api('biblioteka'),api('odtwarzacz/ostatnie').catch(()=>[])]);if(!TV()||key_()||B.dataset.v!=='tv')return;shelf=r.items;
 const h=JSON.stringify([r.items,l,hist.items.length]);if(h===homeH&&$('tvr').firstChild)return;homeH=h;full_.clear();
 const go=m=>()=>location.hash='#tv/'+encodeURIComponent(m.key),tile=m=>card_(m,'',go(m),m.kind==='movie'&&(seen(m)||m.seen?.length)),by=k=>r.items.filter(m=>m.kind===k).sort((a,b)=>a.name.localeCompare(b.name,'pl')).map(tile);
 const x=[...$('tvr').querySelectorAll('.tvl')].map(e=>e.scrollLeft),y=$('tvr').scrollTop;
 $('tvr').replaceChildren(...row('Oglądaj dalej',l.map(m=>card_(m,m.kind==='series'?`Sezon ${m.season}, odcinek ${m.episode}`:m.dur?`Zostało ${Math.max(1,Math.round((m.dur-m.pos)/60))} min`:'',()=>watch(m.path)))),
  ...(r.items.length>12?row('Ostatnio dodane',[...r.items].sort((a,b)=>b.added-a.added).slice(0,15).map(tile)):[]),...row('Filmy',by('movie')),...row('Seriale',by('series')));
 [...$('tvr').querySelectorAll('.tvl')].forEach((e,i)=>e.scrollLeft=x[i]||0);$('tvr').scrollTop=y;
 if(!r.items.length){back_('');info(r.busy?'Wczytuję bibliotekę…':'Biblioteka jest pusta','','Tu pojawią się filmy i seriale, które pobierzesz w zwykłym widoku.')}}
// ---- film albo serial: tylko to, co jest na dysku ----
async function item(k){await ODT.left;full_.delete(k);const[m,rec]=await Promise.all([details(k),api('odtwarzacz/ostatnie').catch(()=>[])]);if(!TV()||key_()!==k||B.dataset.v!=='tv')return;const ser=m.kind==='series',hs=seen(m),play=f=>()=>watch(f.path),off=f=>f.there?'':' (dysk odłączony)';
 const intro=()=>info(m.name,about(m)+((hs||m.files.some(f=>f.watch.done))&&!ser?'  ·  ✓ obejrzany':''),m.description);intro();back_(m.background);
 const b=(t,f,c,o)=>el('button',{type:'button',textContent:t,className:c||'',onclick:f,disabled:!!o,onfocus:intro}),start=f=>f.watch.pos>5?'Wznów od '+hms(f.watch.pos):'Oglądaj';
 if(!ser){$('tvb_').replaceChildren(...m.files.map((f,i)=>b(start(f)+(m.files.length>1?', '+(f.quality||'nieznana jakość')+' ('+sz(f.size)+')':'')+off(f),play(f),i?'':'main',!f.there)));$('tvr').replaceChildren();return}
 const done=f=>f.watch.done||epSeen(hs,f.season,f.episode),next=nextUp(m,rec.find(x=>x.key===k)?.path),S=[...new Set(m.files.map(f=>f.season))],nm=s=>s?'Sezon '+s:'Specjalne';
 const show=(s,at)=>{item.s=[k,s];const l=m.files.filter(f=>f.season===s);for(const c of $('tvb_').querySelectorAll('.chip'))c.setAttribute('aria-pressed',c.textContent===nm(s));
  $('tvr').replaceChildren(el('section',{className:'tvs'},el('div',{className:'tvl'},...l.map(f=>{const e=cat.find(e=>e.season===f.season&&e.episode===f.episode)||{},th=el('div',{className:'th',textContent:f.episode??'?'});if(/^https?:/.test(e.thumb)){const i=el('img',{src:e.thumb,alt:'',loading:'lazy'});i.onerror=()=>i.remove();th.append(i)}
   if(f.watch.pos>5&&f.watch.dur)th.append(el('progress',{max:f.watch.dur,value:f.watch.pos}));if(done(f))th.append(el('span',{className:'bdg',title:'Obejrzany',textContent:'✓'}));const t=(f.episode??'?')+'. '+(f.title||e.name||f.name);
   return el('button',{type:'button',className:'tc w',disabled:!f.there,onclick:play(f),onfocus:()=>{rec_(f);info(m.name,t+(f.minutes?'  ·  '+f.minutes+' min':''),e.overview||m.description)}},th,el('b',{textContent:t+off(f)}))}))));
  const i=l.indexOf(next);if(at&&i>0){const c=$('tvr').querySelectorAll('.tc')[i];c.parentNode.scrollLeft=c.offsetLeft-c.parentNode.offsetLeft-60}pol(s)};
 let cat=[];const had=new Set,pol=async s=>{if(!st.tmdb||!m.id||!cat.length||had.has(s))return;had.add(s);try{for(const[n,d,t]of await api(`opisy?season=${s}&id=`+encodeURIComponent(m.id))){const e=cat.find(e=>e.season===s&&e.episode===n);if(e?.released&&Math.abs(Date.parse(e.released)-Date.parse(d))<=2*864e5)e.overview=t}}catch{}};
 let rf=null;const rb=b('',()=>NOTKA.dialog(rf.path).catch(e=>msg(e.message,1))),rec_=f=>{rf=f;rb.textContent=`Podsumowanie (przed odcinkiem ${f.episode})`;rb.hidden=!NOTKA.has(f)||!f.there};if(next)rec_(next);
 $('tvb_').replaceChildren(...(next?[b(start(next)+(next.season?`: sezon ${next.season}, odcinek ${next.episode}`:''),play(next),'main'),rb]:[]),...(S.length>1?[el('i'),...S.map(s=>b(nm(s),()=>show(s),'chip'))]:[]));
 const s0=item.s?.[0]===k&&S.includes(item.s[1])?item.s[1]:next?next.season:S[0];show(s0,true);
 if(m.id)api('episodes?id='+encodeURIComponent(m.id)).then(l=>{cat=l;if(l.length&&key_()===k&&TV()&&!PL())show(item.s[1],true)}).catch(()=>{})}
// ---- podswietlenie: pamietane osobno dla kazdego ekranu, zeby powrot trafial w to samo miejsce ----
const scope=()=>pk.open?pk:document.querySelector('dialog[open]')||(PL()?ODT.panel()||$('od'):$('tvm')),R=e=>(e.type==='checkbox'&&e.closest('label')||e).getBoundingClientRect();
const cands=s=>[...s.querySelectorAll('button,input,select,[tabindex="0"]')].filter(e=>!e.disabled&&e.id!=='odv2'&&e.checkVisibility({visibilityProperty:true})&&R(e).width>1);
const scrolls=e=>(e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1)&&/auto|scroll/.test(getComputedStyle(e).overflow);
function near(r,list,d,strict){const v=d==='up'||d==='down',s=d==='up'||d==='left'?-1:1;let best=null,top=1e9;
 for(const e of list){const b=R(e),[a1,a2,b1,b2,c1,c2,o1,o2]=v?[r.top,r.bottom,b.top,b.bottom,r.left,r.right,b.left,b.right]:[r.left,r.right,b.left,b.right,r.top,r.bottom,b.top,b.bottom];
  if(((b1+b2)-(a1+a2))/2*s<=Math.min(a2-a1,b2-b1)/2)continue;const gap=Math.max(0,o1-c2,c1-o2);if(strict&&gap>0)continue;
  const n=Math.max(0,s>0?b1-a2:a1-b2)*(v?3:1)+gap*2+Math.abs((o1+o2)-(c1+c2))*.08;if(n<top){top=n;best=e}}return best}
const mem=new Map;let last=null,key='',landT=0,soft=false;
const text=e=>e.id||e.textContent.slice(0,80)+(e.dataset.k||'')+(e.closest('.tvs')?.querySelector('h2')?.textContent||''),where=()=>{const s=scope();return s.id+(s.id==='tvm'?shown_:'')};
function focus(e){if(!e)return false;e.focus({preventScroll:true});const s=e.closest('.tvs');if(s){const x=e.parentNode,a=x.getBoundingClientRect(),b=e.getBoundingClientRect(),z=a.width/x.clientWidth;s.scrollIntoView({block:'start',behavior:'smooth'});if(b.left<a.left+50*z||b.right>a.right-50*z)x.scrollTo({left:e.offsetLeft-x.offsetLeft-(x.clientWidth-e.offsetWidth)/2,behavior:'smooth'})}else e.scrollIntoView({block:'nearest',inline:'nearest'});
 last={t:text(e),i:cands(scope()).indexOf(e)};mem.set(where(),last);return true}
const same=(l,m)=>m&&l.filter(e=>text(e)===m.t).sort((a,b)=>Math.abs(l.indexOf(a)-m.i)-Math.abs(l.indexOf(b)-m.i))[0];
const FIRST={pk:['[aria-current]','button'],odi:['.oi[aria-current]','.oi'],odtv:['#odtl button'],odp:['select'],odmn:['[aria-checked=true]'],odre:['.main','button'],tvm:['#tvb_ .main','.tc']};
function land(any){const s=scope(),l=cands(s);if(s.id==='od')return true;if(focus(same(l,mem.get(where()))))return true;for(const q of FIRST[s.id]||['button']){const e=l.find(e=>e.matches(q));if(e)return focus(e)}if(any)focus(l[0]);return false}
// ekrany doczytuja sie i przerysowuja same, wiec podswietlony element potrafi zniknac albo dopiero sie pojawic
function keep(){if(!TV())return;const k=where(),a=document.activeElement;if(k!==key){key=k;last=null;landT=performance.now();soft=true}if(scope().id==='od'){soft=false;return}
 if(soft){const t=performance.now()-landT;if(land(t>1500)||t>15000)soft=false;return}
 if(a&&a!==B&&scope().contains(a)&&a.checkVisibility()&&!a.disabled)return;const l=cands(scope());focus(same(l,last)||l[Math.min(last?.i??0,l.length-1)])}
function move(d){const s=scope(),l=cands(s),a=document.activeElement;soft=false;if(!l.includes(a))return land(true);const v=d==='up'||d==='down',f=d==='up'||d==='left'?-1:1;
 if(a.type==='range'&&!v){a.value=+a.value+f*(+a.step||1)*(run>12?5:1);a.dispatchEvent(new Event('input',{bubbles:true}));return}if(a.id==='odpas'&&!v)return ODT.by(f*10*boost());
 for(let p=a.parentElement;p;p=p===s?null:p.parentElement)if(p===s||scrolls(p)){const e=near(R(a),l.filter(e=>p.contains(e)),d,!v);if(e)return focus(e)}
 if(d==='up'&&s.id==='od')a.blur()}
const jump=f=>{if(PL())return;for(let i=0;i<6;i++)move(f)};
// ---- okna: lista wyboru, sterowanie, wyjscie ----
function open_(t,w,...c){pk.className=w?'wide':'';pk.replaceChildren(el('h2',{textContent:t}),...c);if(!pk.open)pk.showModal();mem.delete('pk');key=''}
pk.onclose=()=>{B.append($('msg'));if(PL())ODT.wake()};
const title=e=>(e.getAttribute('aria-label')||[...(e.closest('label')?.childNodes||[])].filter(n=>n!==e&&n.nodeName!=='OUTPUT').map(n=>n.textContent).join(' ')||'Wybierz').trim();
function choose(e,list,now){open_(title(e),false,el('div',{className:'l'},...list.map(([v,t,off])=>{const b=el('button',{type:'button',textContent:t,disabled:!!off,onclick:()=>{pk.close();if(v!==now){e.value=v;for(const x of['input','change'])e.dispatchEvent(new Event(x,{bubbles:true}))}}});if(v===now)b.setAttribute('aria-current','true');return b})))}
const COL=[['#ffffff','biały'],['#ffe95c','żółty'],['#d0d0d0','jasnoszary'],['#8fe3ff','błękitny'],['#9dff9d','zielony'],['#ffb870','pomarańczowy']];
function press(e){if(e.tagName==='SELECT')choose(e,[...e.options].map(o=>[o.value,o.textContent,o.disabled]),e.value);else if(e.type==='color')choose(e,COL,e.value);else if(e.id==='odpas')ODT.toggle();else if(e.type!=='range')e.click()}
function help(){const col=(h,l)=>el('dl',{},el('h2',{textContent:h}),...l.flatMap(([k,t])=>[el('dt',{},...k.map(pb)),el('dd',{textContent:t})])),z=+localStorage.tvZoom||1;
 open_('Sterowanie kontrolerem',true,el('div',{className:'two2'},col('Biblioteka',[[['✥'],'krzyżak albo lewa gałka: wybór'],[[L.a],'otwórz'],[[L.b],'wróć'],[[L.lt,L.rt],'przeskocz o 6 plakatów'],[[L.menu],'pauza filmu na telewizorze'],[[L.view],'ten spis']]),
  col('Film',[[[L.a],'pauza'],[['◀','▶'],'przewijanie, przytrzymaj, żeby przyspieszyć'],[['▲','▼'],'dźwięk, napisy i inne przyciski'],[[L.lb,L.rb],'30 sekund w tył i w przód'],[[L.lt,L.rt],'5 minut w tył i w przód'],[[L.x],'pomiń opening lub ending, włącz następny'],[[L.y],'spis odcinków'],[['Prawa gałka'],'głośność'],[[L.menu],'pełny ekran'],[[L.b],'wróć']])),
  el('div',{className:'row'},el('span',{className:'dim',textContent:'Wielkość:'}),...Object.entries(ZOOMS).sort((a,b)=>a[0]-b[0]).map(([k,t])=>{const b=el('button',{type:'button',className:'chip',textContent:t,onclick:()=>{localStorage.tvZoom=k;zoom();help()}});b.setAttribute('aria-pressed',+k===z);if(+k===z)b.setAttribute('aria-current','true');return b}),el('span',{className:'gap'}),el('button',{type:'button',textContent:'Zamknij',onclick:()=>pk.close()})))}
const bye=()=>open_('Wyjść z trybu telewizorowego?',false,el('div',{className:'row'},el('button',{type:'button',textContent:'Zostań',onclick:()=>pk.close()}),el('button',{type:'button',className:'main',textContent:'Wyjdź',onclick:()=>{pk.close();leave()}})));
$('tvk').onclick=help;$('tve').onclick=leave;
// ---- przyciski ----
function back(){const d=scope();if(d.tagName==='DIALOG')return d.close();if(PL())return d.id==='od'&&d.contains(document.activeElement)?document.activeElement.blur():ODT.esc();if(key_())location.hash='#tv';else bye()}
const enter_=()=>{const a=document.activeElement;soft=false;cands(scope()).includes(a)?press(a):land(true)};
const APP={a:enter_,b:back,lt:()=>jump('left'),rt:()=>jump('right'),view:()=>pk.open?pk.close():help(),menu:()=>{if(!$('tvp').hidden)$('tvb').click()}};
const FILM={a:()=>{const a=document.activeElement;if($('od').contains(a)&&a.checkVisibility())return press(a);const m=$('odm').querySelector('button.main');m?m.click():ODT.toggle()},b:back,x:()=>{const c=!$('odc').hidden&&$('odc').querySelector('button');c?c.click():ODT.skip()},y:ODT.list,lb:()=>ODT.by(-30),rb:()=>ODT.by(30),lt:()=>ODT.by(-300),rt:()=>ODT.by(300),view:help,menu:ODT.full};
const film=()=>scope().id==='od';
function dir(d){if(!film())return move(d);ODT.wake();if($('od').contains(document.activeElement))return move(d);if(d==='left'||d==='right')return ODT.arrow(d==='left'?-1:1,boost());
 focus(d==='up'&&[$('odc'),$('odm')].filter(e=>!e.hidden).map(e=>e.querySelector('button')).find(Boolean)||$('ody'))}
function act(k){if(film()){ODT.wake();return FILM[k]()}if(k==='y'&&ODT.panel()?.id==='odi')return ODT.list();APP[k]?.()}
// piloty i klawiatury bezprzewodowe dzialaja w bibliotece tak samo jak krzyzak
document.addEventListener('keydown',e=>{if(!TV()||PL()&&!pk.open||e.ctrlKey||e.altKey||e.metaKey)return;const d={ArrowUp:'up',ArrowDown:'down',ArrowLeft:'left',ArrowRight:'right'}[e.key];if(d){e.preventDefault();move(d)}else if(['Escape','Backspace','BrowserBack'].includes(e.key)){e.preventDefault();back()}});
let drift=0;addEventListener('mousemove',e=>{if((drift+=Math.abs(e.movementX)+Math.abs(e.movementY))>60)B.classList.remove('pad')},true);
// ---- odczyt kontrolera ----
const MAP=['a','b','x','y','lb','rb','lt','rt','view','menu'];let was={},held=null,nextT=0,run=0,volT=0,loop=0,keepT=0,mute=true;
const boost=()=>run>25?6:run>10?3:1;
function read(){const s={},p=navigator.getGamepads().filter(Boolean);let d=null,sy=0,id='';
 for(const g of p){MAP.forEach((k,i)=>{if(g.buttons[i]?.pressed||g.buttons[i]?.value>.6){s[k]=true;id=g.id}});
  // pady bez standardowego ukladu podaja krzyzak jako jedna os z osmioma pozycjami
  const h=g.mapping!=='standard'&&g.axes.length>9&&Math.abs(g.axes[9])<=1.05?Math.round((g.axes[9]+1)*3.5):-1,[x=0,y=0]=g.axes,q=i=>g.buttons[i]?.pressed;
  const n=q(12)||h===0?'up':q(13)||h===4?'down':q(14)||h===6?'left':q(15)||h===2?'right':Math.max(Math.abs(x),Math.abs(y))<(held?.35:.55)?null:Math.abs(x)>Math.abs(y)?x<0?'left':'right':y<0?'up':'down';if(n){d=n;id=g.id}
  if(g.mapping==='standard'&&Math.abs(g.axes[3]||0)>.5)sy=g.axes[3]}
 return{s,d,sy,id,n:p.length}}
function tick(t){const{s,d,sy,id,n}=read();if(!n){loop=0;return}loop=requestAnimationFrame(tick);
 // gdy okno jest w tle, pad steruje gra, a nie aplikacja; po powrocie najpierw trzeba puscic przyciski
 if(!document.hasFocus()){mute=true;return}if(mute){if(d||MAP.some(k=>s[k]))return;mute=false;was={};held=null}
 const hit=MAP.filter(k=>s[k]&&!was[k]),first=d&&d!==held;was=s;if(d!==held){held=d;run=0;nextT=t+(d?380:0)}
 if(B.dataset.v==='czytaj'){CZY.pad(hit,first?d:null,d);return}
 try{if(hit.length||first){names(id);drift=0;
   if(!TV()){if(!hit.length)return;B.classList.add('pad');if(PL())set(true);else{location.hash='#tv';wide();return}}B.classList.add('pad')}
  if(!TV())return;for(const k of hit)act(k);if(first)dir(d);else if(d&&t>=nextT){run++;nextT=t+(run>6?80:120);dir(d)}
  if(sy&&film()&&t>volT){volT=t+130;ODT.vol(sy<0?.05:-.05);ODT.wake()}
  if(t>keepT){keepT=t+100;keep()}}catch(e){console.error(e)}}
const go=()=>{if(!loop&&navigator.getGamepads?.().some(Boolean)){mute=false;loop=requestAnimationFrame(tick)}};
addEventListener('gamepadconnected',go);hint();addEventListener('hashchange',route);route();go();setInterval(()=>{if(TV()&&!loop)keep()},200);
})();
"""
