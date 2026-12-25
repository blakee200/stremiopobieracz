"""Ekran „Seriale”: odliczanie do premier, kalendarz obserwowanych i premiery anime sezonami. Style, elementy i skrypt wstawiane do PAGE."""

CSS = r"""
#obx:not([data-t=""]) :is(#om,#obf,#ogo,#or,#pf),#obx:not([data-t=kalendarz]) #klw,#obx:not([data-t=anime]) #kaw,#obx[data-t=anime] #ktm{display:none!important}
#ktm{display:flex;gap:12px;overflow:auto hidden;scrollbar-width:none;flex:none}.ktc{all:unset;box-sizing:border-box;cursor:pointer;flex:0 0 330px;display:grid;grid-template-columns:62px minmax(0,1fr);gap:0 14px;align-items:center;padding:10px;border-radius:12px;background:var(--card)}.ktc:hover{background:var(--up)}.ktc:focus-visible{outline:2px solid var(--acc2);outline-offset:-2px}
.ktc .pst{padding:4px;font-size:0;border-radius:7px}.ktc>span{display:grid;gap:2px;font-size:14px}.ktc b{font-weight:600;font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ktc strong{font-size:23px;font-weight:700;line-height:1.25;font-variant-numeric:tabular-nums}.ktc:first-child{background:linear-gradient(120deg,#3b2a78,var(--card) 85%)}
#klw,#kaw{flex:1;display:flex;flex-direction:column;gap:12px;overflow:hidden}.kln{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.kln h2{min-width:190px;text-align:center}.kln .ar{width:40px;padding:0;font-size:20px;line-height:1}
#klg{flex:1;display:grid;grid-template-columns:repeat(7,minmax(0,1fr));grid-template-rows:auto;grid-auto-rows:minmax(min-content,1fr);gap:4px;overflow:auto;scrollbar-width:thin;padding-bottom:14px}#klg>span{font-size:13px;color:var(--dim);padding:0 8px}
.kld{min-height:92px;background:var(--card);border-radius:8px;padding:6px;display:flex;flex-direction:column;gap:4px}.kld.out{background:#1b192680}.kld>i{font-style:normal;font-size:13px;color:var(--dim);padding:0 4px;min-width:22px;align-self:flex-start;text-align:center}.kld.now>i{background:var(--acc);color:#fff;font-weight:700;border-radius:6px}.kld>i small{display:none}
.kle{all:unset;box-sizing:border-box;cursor:pointer;width:100%;padding:4px 8px;border-radius:6px;background:var(--up);border-left:3px solid var(--acc2);font-size:13px;line-height:1.35;overflow-wrap:anywhere}.kle:hover{background:#343047}.kle:focus-visible{outline:2px solid var(--acc2)}.kle b{font-weight:600}.kle.old{border-color:var(--line);color:var(--dim)}
#kag{flex:1;overflow:auto;scrollbar-width:thin;padding-bottom:18px}#kag h3{font-size:18px;font-weight:600;margin:0;padding:6px 4px 10px}#kag .grid{padding-bottom:26px}
.kat{display:flex;flex-direction:column;gap:3px;font-size:14px;line-height:1.35}.kat .tile b{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}.kat .d{color:var(--acc2);font-weight:600}.kat>button:last-child{margin-top:auto;width:100%}.kat>button[aria-pressed=true]{background:none;border-color:var(--line)}
@media(max-width:760px){#otb .tabs{order:9;width:100%;overflow:auto}#otb .tabs button{flex:1;padding:0 8px}.ktc{flex-basis:290px}#klw,#kaw{flex:none;overflow:visible}.kln h2{flex:1;min-width:0}#klg{display:flex;flex-direction:column;overflow:visible}#klg>span,.kld.none{display:none}.kld{min-height:0}.kld>i{align-self:auto;text-align:left}.kld>i small{display:inline;font-size:13px}.kld.now>i{padding:2px 8px;align-self:flex-start}#kag{overflow:visible;flex:none}}
"""

TABS = r"""<span class="tabs" role="tablist" aria-label="Seriale" id="klt"><button type="button" role="tab" data-h="seriale">Odcinki</button><button type="button" role="tab" data-h="seriale/kalendarz">Kalendarz</button><button type="button" role="tab" data-h="seriale/anime">Premiery anime</button></span>"""

TIMER = r"""<div id="ktm" aria-label="Najbliższe premiery" hidden></div>"""

HTML = r"""<div id="klw"><div class="kln"><button type="button" class="ar" id="klp" aria-label="Poprzedni miesiąc">‹</button><h2 id="klm" aria-live="polite"></h2><button type="button" class="ar" id="kln" aria-label="Następny miesiąc">›</button><button type="button" id="kld">Dziś</button><span class="dim s" id="kls"></span></div>
<div id="klg"></div><p class="dim s" style="padding-bottom:12px">Godziny podajemy w Twoim czasie, a przy anime to emisja w Japonii. Sam dzień bez godziny znaczy, że dokładna pora nie jest znana. Dane: <a href="https://www.tvmaze.com" target="_blank" rel="noopener">TVmaze</a>, AniList i Cinemeta.</p></div>
<div id="kaw"><div class="kln"><button type="button" class="ar" id="kap" aria-label="Poprzedni sezon">‹</button><h2 id="kam" aria-live="polite"></h2><button type="button" class="ar" id="kan" aria-label="Następny sezon">›</button>
<select id="kaf" aria-label="Co pokazać"><option value="">Wszystkie</option><option value="nowe">Nowe tytuły</option><option value="dalej">Kolejne sezony</option><option value="film">Filmy</option></select><select id="kak" aria-label="Kolejność"><option value="">Według daty premiery</option><option value="pop">Najpopularniejsze</option></select><span class="dim s" id="kas" role="status"></span></div><div id="kag"></div></div>"""

JS = r"""
// ---------- kalendarz premier ----------
const KAL=(()=>{
const PORY=[['WINTER','Zima'],['SPRING','Wiosna'],['SUMMER','Lato'],['FALL','Jesień']],now=()=>Date.now()/1000,cap=s=>s[0].toUpperCase()+s.slice(1);
const mid=t=>{const d=new Date(t*1000);d.setHours(0,0,0,0);return d},ahead=t=>Math.round((mid(t)-mid(now()))/864e5),hm=t=>new Date(t*1000).toLocaleTimeString('pl',{hour:'numeric',minute:'2-digit'});
const dayName=t=>({'-1':'wczoraj',0:'dziś',1:'jutro'})[ahead(t)]||day(t),when=o=>dayName(o.at)+(o.hour?' o '+hm(o.at):'');
// kolejne odcinki tej samej premiery w jednym wpisie: S1E1–2
const nums=l=>`S${l[0].season}E${l[0].episode}`+(l.length>1?(l.at(-1).season===l[0].season?'–'+l.at(-1).episode:`–S${l.at(-1).season}E${l.at(-1).episode}`):'');
function group(l,key){const m=new Map;for(const o of l){const k=key(o);m.has(k)?m.get(k).push(o):m.set(k,[o])}return[...m.values()]}
const show=id=>ob.shows.find(s=>s.id===id),open=o=>guard(()=>pick('series',{...show(o.sid),season:o.season}));
let tab='',month=null,timers=[],due=0;
function left(o){const s=Math.max(0,Math.floor(o.at-now())),d=Math.floor(s/86400),p=x=>String(Math.floor(x)).padStart(2,'0');
 if(!o.hour){const n=ahead(o.at);return n<1?'dziś':n===1?'jutro':`za ${n} dni`}
 return(d?many(d,'dzień','dni','dni')+' ':'')+p(s%86400/3600)+':'+p(s%3600/60)+':'+p(s%60)}
function strip(){const seen=new Set,next=[];for(const l of group(ob.dates.filter(o=>o.at>now()),o=>o.sid+'/'+o.at))if(!seen.has(l[0].sid)){seen.add(l[0].sid);next.push(l)}
 timers=next.slice(0,8).map(l=>{const o=l[0],s=show(o.sid),t=el('strong',{textContent:left(o)});return{o,t,b:el('button',{type:'button',className:'ktc',onclick:open(o),title:l.map(x=>`S${x.season}E${x.episode} ${x.title}`).join('\n')},pic(s),el('span',{},el('b',{textContent:s.name}),t,el('span',{className:'dim',textContent:`${nums(l)}, ${when(o)}`})))}});
 $('ktm').hidden=!timers.length;$('ktm').replaceChildren(...timers.map(x=>x.b))}
setInterval(()=>{if(document.hidden||$('obx').hidden||tab==='anime')return;for(const x of timers)x.t.textContent=left(x.o);
 if(timers.some(x=>x.o.at<=now())&&now()-due>20){due=now();strip();oload().catch(()=>{})}},1000);
function grid(){const n=new Date;month??=new Date(n.getFullYear(),n.getMonth(),1);const y=month.getFullYear(),m=month.getMonth(),off=(month.getDay()+6)%7,len=new Date(y,m+1,0).getDate(),cells=Math.ceil((off+len)/7)*7;
 $('klm').textContent=cap(month.toLocaleDateString('pl',{month:'long',year:'numeric'}));
 const at=new Map(group(ob.dates,o=>+mid(o.at)).map(l=>[+mid(l[0].at),l])),out=['pon.','wt.','śr.','czw.','pt.','sob.','niedz.'].map(t=>el('span',{textContent:t}));let sum=0;
 for(let i=0;i<cells;i++){const d=new Date(y,m,1-off+i),l=at.get(+d)||[],inM=d.getMonth()===m;if(inM)sum+=l.length;
  out.push(el('div',{className:'kld'+(inM?'':' out')+(+d===+mid(now())?' now':'')+(l.length&&inM?'':' none')},el('i',{},String(d.getDate()),el('small',{textContent:d.toLocaleDateString('pl',{day:'numeric',month:'long'}).replace(/^\d+/,'')+', '+d.toLocaleDateString('pl',{weekday:'long'})})),
   ...group(l,o=>o.sid+'/'+o.at).map(g=>el('button',{type:'button',className:'kle'+(g[0].at<now()?' old':''),onclick:open(g[0]),title:g.map(x=>`S${x.season}E${x.episode} ${x.title}`).join('\n')},g[0].hour?hm(g[0].at)+' ':'',el('b',{textContent:show(g[0].sid).name}),' '+nums(g)))))}
 const first=ob.dates.find(o=>o.at>now());
 $('kls').textContent=!ob.shows.length?'Kliknij „Obserwuj” przy serialu, a jego premiery pojawią się tutaj.':sum?many(sum,'odcinek','odcinki','odcinków'):'W tym miesiącu nie ma premier.'+(first?` Najbliższa: ${show(first.sid).name}, ${when(first)}.`:'');
 $('klg').replaceChildren(...out)}
const go=n=>{month=new Date(month.getFullYear(),month.getMonth()+n,1);grid()};$('klp').onclick=()=>go(-1);$('kln').onclick=()=>go(1);$('kld').onclick=()=>{month=null;grid()};
// ---------- premiery anime ----------
// dwa tygodnie przed koncem sezonu ciekawszy jest juz nastepny
let part=(d=>({y:d.getFullYear(),i:Math.floor(d.getMonth()/3)}))(new Date(Date.now()+14*864e5)),ani=[],run=0,got='';
const FORMAT={TV:'serial',TV_SHORT:'krótki serial',ONA:'internetowe',OVA:'OVA',SPECIAL:'odcinek specjalny',MOVIE:'film'};
const start=m=>m.at??(m.date.length===10?new Date(m.date+'T12:00:00')/1000:0);
const label=m=>{if(m.kind!=='movie'&&m.next&&m.next.episode>1)return`Odc. ${m.next.episode}: ${when({at:m.next.at,hour:true})}`;const t=start(m);return t?(t<now()?'Od ':'')+when({at:t,hour:!!m.at}):m.date.length===7?cap(new Date(m.date+'-15T12:00:00').toLocaleDateString('pl',{month:'long',year:'numeric'})):'Data nieznana'};
const followed=m=>m.ids.find(follows);
async function real(m){const r=await api('anime/tytul?nr='+m.anilist);if(!m.ids.includes(r.id))m.ids.unshift(r.id);return r}
function tile(m){const f=el('button',{type:'button',className:'sm'}),lab=()=>{const on=!!followed(m);f.textContent=on?'✓ Obserwujesz':'Obserwuj';f.setAttribute('aria-pressed',on);f.ariaLabel=f.textContent+': '+m.name};lab();m.lab=lab;
 f.onclick=guard(async()=>{f.disabled=true;try{const id=followed(m);if(id)await ofollow(show(id),false);else{const r=await real(m);if(r.kind==='movie')return pick('movie',r);await ofollow(r,true)}}finally{f.disabled=false;lab()}});
 const b=el('button',{type:'button',className:'tile',onclick:guard(async()=>{if(b.busy)return;b.busy=true;$('kas').textContent='Otwieram „'+m.name+'”…';try{const h=location.hash,r=await real(m);if(location.hash===h)await pick(r.kind,r)}finally{b.busy=false;count()}})},pic(m),el('b',{textContent:m.name}));
 return el('div',{className:'kat'},b,el('span',{className:'d',textContent:label(m)}),el('span',{className:'dim',textContent:[m.sequel&&m.kind!=='movie'?'kolejny sezon':FORMAT[m.format],m.episodes>1&&many(m.episodes,'odcinek','odcinki','odcinków'),m.rating&&'★\u00a0'+dec(m.rating)].filter(Boolean).join(', ')}),...(m.kind==='movie'?[]:[f]))}
const fits_=()=>{const k=$('kaf').value;return ani.filter(m=>!k||(k==='film'?m.kind==='movie':m.kind!=='movie'&&m.sequel===(k==='dalej')))};
const count=()=>{$('kas').className='dim s';$('kas').textContent=many(fits_().length,'tytuł','tytuły','tytułów')};
function list(){const l=fits_(),box=$('kag'),g=(t,l)=>[...(t?[el('h3',{textContent:t})]:[]),el('div',{className:'grid'},...l.map(tile))];count();
 if($('kak').value)return box.replaceChildren(...g('',l));
 const key=m=>start(m)?new Date(start(m)*1000).toLocaleDateString('sv').slice(0,7):m.date.length===7?m.date:'9';
 l.sort((a,b)=>key(a).localeCompare(key(b))||(start(a)||9e12)-(start(b)||9e12)||b.popularity-a.popularity);
 box.replaceChildren(...group(l,key).flatMap(l=>g(key(l[0])==='9'?'Data jeszcze nieznana':cap(new Date(key(l[0])+'-15T12:00:00').toLocaleDateString('pl',{month:'long',year:'numeric'})),l)))}
async function season(){const n=++run,k=PORY[part.i][0]+part.y;$('kam').textContent=PORY[part.i][1]+' '+part.y;if(got===k)return list();
 ani=[];got='';$('kag').replaceChildren();$('kas').className='dim s';$('kas').textContent='Wczytuję premiery…';
 try{const r=await api(`anime/sezon?pora=${PORY[part.i][0]}&rok=${part.y}`);if(n!==run)return;ani=r;got=k;list();$('kag').scrollTop=0}
 catch(e){if(n!==run)return;$('kas').className='err s';$('kas').textContent=e.message;$('kag').replaceChildren(el('button',{type:'button',textContent:'Spróbuj ponownie',onclick:season}))}}
const turn=n=>{const i=part.i+n;part={y:part.y+Math.floor(i/4),i:(i+4)%4};season()};$('kap').onclick=()=>turn(-1);$('kan').onclick=()=>turn(1);
for(const i of['kaf','kak'])$(i).onchange=()=>{list();$('kag').scrollTop=0};
return{when,
 data(){strip();if(tab==='kalendarz')grid();for(const m of ani)m.lab?.()},
 enter(s){tab=['kalendarz','anime'].includes(s)?s:'';$('obx').dataset.t=tab;for(const b of $('klt').children)b.setAttribute('aria-selected',b.dataset.h==='seriale'+(tab&&'/'+tab));if(tab==='kalendarz')grid();else if(tab==='anime')season()}}})();
"""
