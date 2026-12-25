"""Widok „Premiery” w zakładce „Rekomendacje”. Style i skrypt wstawiane do PAGE."""

CSS = r"""
#pr{display:grid;gap:14px;align-content:start;padding-bottom:24px}#pr h2{margin-top:8px}.prl{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,430px),1fr));gap:16px}
.prc{position:relative;display:grid;grid-template-columns:120px minmax(0,1fr);gap:16px;padding:14px;border-radius:14px;background:var(--card);align-items:start}.prc>.stack{gap:8px;min-height:100%}.prc .hd{position:absolute;top:6px;right:6px;width:36px;height:36px;padding:0;font-size:22px;line-height:1;color:var(--dim)}.prc h3{margin:0;padding-right:28px;font-size:18px;line-height:1.25;overflow-wrap:anywhere}.prc ul{margin:0;padding:0;list-style:none;display:grid;gap:4px;font-size:14px}.prc li{display:grid;grid-template-columns:18px 1fr;gap:4px}.prc li::before{content:"✓";color:var(--ok);font-weight:700}
.prc .op{margin:0;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden}.prc .row{margin-top:auto}.prc .nw{background:var(--acc);color:#fff;border-radius:6px;padding:1px 8px;font-size:13px;font-weight:600;vertical-align:2px}
@media(max-width:760px){.prc{grid-template-columns:88px minmax(0,1fr);gap:12px;padding:12px}}
"""

JS = r"""
// ---------- premiery pod gust ----------
const PREM=(()=>{
const SEC={film:'Filmy',serial:'Seriale',anime:'Anime',manga:'Manga'},FORM={MOVIE:'film',ONA:'seria internetowa',OVA:'OVA',ONE_SHOT:'jeden rozdział'};let sec=SEC[localStorage.premSec]?localStorage.premSec:'film',t=0,run=0;
const btn=(x,f,c='sm')=>el('button',{type:'button',className:c,textContent:x,onclick:guard(f)}),out=(x,h)=>el('a',{href:h,target:'_blank',rel:'noreferrer',textContent:x});
const day=d=>{const p=d.split('-').map(Number);if(!d)return'data nieznana';if(p.length===1)return p[0]+' rok';const w=new Date(p[0],p[1]-1,p[2]||1);if(p.length===2)return w.toLocaleDateString('pl',{month:'long',year:'numeric'});
 const n=Math.round((w-new Date().setHours(0,0,0,0))/864e5),s=w.toLocaleDateString('pl',{day:'numeric',month:'long',year:'numeric'});return s+(n===0?' (dziś)':n===1?' (jutro)':n===-1?' (wczoraj)':n>0&&n<60?` (za ${n} dni)`:'')};
const open=async m=>{if(sec!=='anime')return pick(sec==='film'?'movie':'series',{id:m.id,name:m.name,year:m.date.slice(0,4),poster:m.poster,season:m.season||undefined});
 msg('Szukam w katalogu…');const a=await api('premiery/anime?nr='+m.anilist);msg();return pick(a.kind,a)};
const acts=m=>[...(sec==='film'?m.out&&m.id?[btn('Pokaż źródła',()=>open(m),'main sm')]:[]:sec==='serial'?m.id?[btn('Otwórz',()=>open(m),'main sm')]:[]:sec==='anime'?[btn('Otwórz',()=>open(m),'main sm')]:[]),
 ...(/^[\w-]{6,20}$/.test(m.trailer)?[out('Zwiastun','https://www.youtube.com/watch?v='+m.trailer)]:[]),...(/^https:/.test(m.url)?[out(m.url.includes('anilist')?'AniList':'TMDB',m.url)]:sec==='film'&&m.id?[out('Letterboxd','https://letterboxd.com/imdb/'+m.id+'/')]:[])];
const hide=m=>{const b=btn('×',async()=>{await api('premiery',{hide:m.key});await load()},'bare hd');b.title='Nie dla mnie';b.setAttribute('aria-label','Nie dla mnie: '+m.name);return b};
const card=m=>el('article',{className:'prc'},hide(m),pic(m),el('div',{className:'stack'},el('div',{},el('h3',{},m.name,...(m.season?[`, sezon ${m.season}`]:[]),...(m.new?[' ',el('span',{className:'nw',textContent:'Nowe'})]:[])),
 el('span',{textContent:(m.out?'Od ':'')+day(m.date)}),el('div',{className:'dim s',textContent:[FORM[m.format],m.genres.slice(0,3).map(gatPl).join(', '),m.director.length&&'reż. '+m.director.join(', ')].filter(Boolean).join('  ·  ')})),
 ...(m.reasons.length?[el('ul',{},...m.reasons.map(x=>el('li',{},el('span',{textContent:x}))))]:[]),...(m.description?[el('p',{className:'dim s op',textContent:m.description})]:[]),el('div',{className:'row'},...acts(m))));
const part=(name,l)=>l.length?[el('h2',{textContent:name}),el('div',{className:'prl'},...l.map(card))]:[];
async function load(){clearTimeout(t);const me=++run,r=await api('premiery?section='+sec);if(me!==run||$('pr').hidden)return;
 const s=[];if(r.busy)s.push(r.items.length?'Odświeżam listę…':'Zbieram premiery. Za pierwszym razem trwa to około minuty…');else if(r.error)s.push(r.error);
 if(!r.taste&&r.items.length)s.push('Za mało wiem jeszcze o Twoim guście w tym dziale, więc na razie są tu głównie najgłośniejsze tytuły.');
 $('rm').className='dim s';$('rm').textContent=s.join(' ');
 const c=Object.entries(SEC).map(([k,x])=>{const b=btn(x,async()=>{if(k===sec)return;localStorage.premSec=sec=k;$('pr').replaceChildren();await load()},'chip');b.setAttribute('aria-pressed',k===sec);return b});
 $('rd').replaceChildren(...c);const up=r.items.filter(m=>!m.out),now=r.items.filter(m=>m.out),no=!r.items.length&&!r.busy;
 $('pr').replaceChildren(...(no?[el('p',{className:'dim',textContent:r.error?'Nie mam teraz nic do pokazania.':'Nic z najbliższych premier nie pasuje do Twojego gustu.'})]:[]),...(!r.tmdb&&(sec==='film'||sec==='serial')?[el('p',{},'Katalog Stremio prawie nie zna zapowiedzi. Premiery na kolejne miesiące, polskie daty i opisy dojdą po wklejeniu darmowego klucza TMDB w ',el('a',{href:'#ustawienia/opisy',textContent:'Ustawieniach'}),'.')]:[]),...part('Nadchodzą',up),...part('Już wyszły',now),
  el('div',{className:'row dim s'},el('span',{textContent:r.time?'Zebrano '+new Date(r.time*1e3).toLocaleString('pl',{day:'numeric',month:'long',hour:'2-digit',minute:'2-digit'})+'.':''}),...(r.busy?[]:[btn('Zbierz teraz',async()=>{await api('premiery',{refresh:true});await load()},'bare sm')]),...(r.hidden?[btn('Przywróć ukryte',async()=>{await api('premiery',{hide:null});await load()},'bare sm')]:[])));
 if(r.busy)t=setTimeout(()=>{if(!$('pr').hidden&&!$('rek').hidden)load().catch(()=>{})},3e3)}
return{enter:async()=>{$('pr').hidden=false;$('rm').textContent='Wczytuję…';await load()},leave(){clearTimeout(t);run++;$('pr').hidden=true}}})();
"""
