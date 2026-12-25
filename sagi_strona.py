"""Zakładka „Kolekcje” w Bibliotece i wzmianka o sadze przy filmie. Style, elementy i skrypt wstawiane do PAGE."""

CSS = r"""
#sgl h2{margin:0 4px 12px}#sgl section{margin-bottom:26px}#sgl section>div{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(210px,45%),1fr));gap:20px 18px;padding:0 4px}
.sgk{all:unset;box-sizing:border-box;cursor:pointer;display:grid;gap:2px;align-content:start;font-size:14px;line-height:1.35}.sgk:hover{background:none}.sgk:focus-visible{outline:2px solid var(--acc2);outline-offset:4px;border-radius:10px}.sgk b{font-weight:600;margin-top:8px;overflow-wrap:anywhere}
.sgp{display:flex;aspect-ratio:3/2;border-radius:10px;overflow:hidden;background:var(--up)}.sgk:hover .sgp{outline:2px solid var(--fg)}.sgp img{flex:1 1 0;width:0;height:100%;object-fit:cover}.sgp img+img{border-left:2px solid var(--bg)}
#sge:empty{display:none}.sgk progress{margin-top:5px}.sgb{height:auto;min-height:34px;padding:6px 12px;white-space:normal;text-align:left;font-size:14px;line-height:1.3}
#sgt td:first-child .dim{display:block;font-size:13px}#sgt .nr{flex:none;width:24px;text-align:right;color:var(--dim);font-variant-numeric:tabular-nums}
@media(max-width:760px){#pf>summary{height:auto;min-height:40px;white-space:normal}.tabs{overflow:auto;scrollbar-width:none;max-width:100%}.tabs button{flex:none;padding:0 9px}#sg1 thead{display:none}#sgt tr{display:flex;flex-wrap:wrap;gap:2px 10px;align-items:center;padding:8px 0;border-bottom:1px solid #ffffff12}#sgt td{border:0;padding:0;height:auto;order:2}#sgt td:first-child{flex:1 1 60%;order:0}#sgt td:last-child{order:1}#sgt td:nth-child(2){margin-left:62px}}
"""

HTML = r"""<section class="view" id="sag" hidden aria-label="Kolekcje"><div id="sgl0" style="display:contents"><div class="row"><h1>Biblioteka</h1><span class="tabs" role="tablist" aria-label="Biblioteka"><button type="button" role="tab" aria-selected="false" data-h="biblioteka">Pobrane</button><button type="button" role="tab" aria-selected="true" data-h="kolekcje">Kolekcje</button><button type="button" role="tab" aria-selected="false" data-h="historia">Historia</button><button type="button" role="tab" aria-selected="false" data-h="podsumowanie">Podsumowanie</button><button type="button" role="tab" aria-selected="false" data-h="zrzuty">Zrzuty</button></span><input class="grow" id="sgq" type="search" aria-label="Szukaj sagi albo filmu" placeholder="Szukaj sagi albo filmu"></div>
<p class="dim s" id="sgm" role="status"></p><div class="fill" id="sgl"></div></div>
<div id="sg1" style="display:contents" hidden><div class="row" id="sgh"><button type="button" id="sgx" data-ic="back">Wróć</button><h1 id="sgn"></h1><span class="dim s" id="sgc" role="status"></span><span class="gap"></span><select id="sgo" aria-label="Kolejność"><option value="">W kolejności premier</option><option value="story">W kolejności wydarzeń</option></select><button type="button" class="main" id="sgf"></button><span id="sgs"><button type="button" data-ic="more" data-mnu="sgw" popovertarget="sgw">Zaznaczanie</button><div class="mnu" popover id="sgw"><button type="button" id="sga">Zaznacz wszystkie brakujące</button><button type="button" id="sgz">Zaznacz bez pobocznych</button><button type="button" id="sg0">Odznacz wszystkie</button></div></span></div>
<p class="dim s" id="sge" role="status"></p>
<div class="fill"><table><thead><tr><th style="width:38%">Film</th><th>Jakość</th><th class="m2">Rozmiar</th><th class="m2">Seedy</th><th class="hide">Dźwięk</th><th class="m2">Źródło</th><th></th></tr></thead><tbody id="sgt"></tbody></table></div><div class="act" id="sgg" hidden></div></div></section>
"""

JS = r"""
// ---------- kolekcje i sagi ----------
const SAG=(()=>{let all=[],S=null,sel=new Set,busy=new Set,run=0,T=0,near=false,was='';const on=()=>document.body.dataset.v==='kolekcje',key=()=>{try{return decodeURIComponent(location.hash.slice(10))}catch{return''}};
 const open=(id,back)=>{near=!!back;location.hash='#kolekcje/'+encodeURIComponent(id)},films=n=>many(n,'film','filmy','filmów');
 // ---------- lista ----------
 const card=s=>{const p=el('progress',{max:s.out||1,value:s.have});p.setAttribute('aria-label','Masz '+s.have+' z '+s.out);return el('button',{type:'button',className:'sgk',onclick:()=>open(s.id)},el('div',{className:'sgp'},...s.posters.map(u=>{const i=el('img',{src:u,alt:'',loading:'lazy'});i.onerror=()=>i.remove();return i})),el('b',{textContent:s.name}),
  el('span',{className:s.have&&s.have===s.out?'own':'dim',textContent:!s.have?films(s.out):s.have===s.out?'✓ masz wszystkie ('+s.out+')':`masz ${s.have} z ${s.out}`}),...(s.have&&s.have<s.out?[p]:[]))};
 function list(){const l=sift(all,$('sgq').value,s=>s.name+' '+s.titles),part=l.filter(s=>s.have&&s.have<s.out).sort((a,b)=>b.have/b.out-a.have/a.out),full=l.filter(s=>s.have&&s.have===s.out),rest=l.filter(s=>!s.have);
  $('sgl').replaceChildren(...[['Zaczęte',part],['Masz w całości',full],[part.length||full.length?'Pozostałe':'Wszystkie',rest]].filter(x=>x[1].length).map(([t,x])=>el('section',{},el('h2',{textContent:`${t} (${x.length})`}),el('div',{},...x.map(card)))),...(all.length&&!l.length?[el('p',{className:'dim',textContent:'Nie znam takiej sagi. Spróbuj tytułu jednego z filmów po angielsku.'})]:[]))}
 async function load(){const r=await api('sagi'),h=JSON.stringify(r);if(!on()||key())return;clearTimeout(T);if(h!==was||!$('sgl').children.length){was=h;all=r.items;list()}$('sgm').className=r.error?'err s':'dim s';
  $('sgm').textContent=r.error?'Nie udało się sprawdzić filmów w TMDB: '+r.error:r.busy?'Sprawdzam w TMDB, czy pozostałe filmy z biblioteki też należą do sag…':r.tmdb?'':'Znam najpopularniejsze sagi. Z kluczem TMDB (Ustawienia → Polskie opisy) rozpoznam też pozostałe.';if(r.busy)T=setTimeout(()=>load().catch(()=>{}),2000)}
 // ---------- jedna saga ----------
 const can=f=>f.id&&f.released&&!f.state,todo=()=>S.films.filter(can),order=()=>$('sgo').value&&S.story.length?S.story.map(i=>S.films[i]):S.films,when=f=>f.date?'premiera '+new Date(f.date+'T12:00').toLocaleDateString('pl',{day:'numeric',month:'long',year:'numeric'}):'zapowiedź';
 async function show(keep){const k=key(),r=await api('saga?id='+encodeURIComponent(k)+(keep?'&stan=1':''));if(!on()||key()!==k)return;const fresh=S?.id!==r.id;S=r;if(fresh&&!keep)sel=new Set(todo().map(f=>f.id));else sel=new Set([...sel].filter(i=>todo().some(f=>f.id===i)));
  $('sgn').textContent=r.name;$('sgo').hidden=!r.story.length;$('sgz').hidden=!r.films.some(f=>f.side&&can(f));if(r.error&&!keep){$('sge').className='err s';$('sge').textContent=r.error}draw()}
 function draw(){if(!on()||!S||S.id!==key())return;const t=todo(),out=S.films.filter(f=>f.released),have=out.filter(f=>f.state==='disk'||f.state==='jellyfin').length,soon=S.films.length-out.length,foc=document.activeElement?.id,picks=t.filter(f=>sel.has(f.id)).map(wpick).filter(Boolean),need=t.filter(f=>sel.has(f.id)&&!wsrc[f.id]);
  $('sgc').textContent=[have===out.length?`✓ masz wszystkie (${have})`:`masz ${have} z ${out.length}`,soon&&'w zapowiedziach: '+soon].filter(Boolean).join(', ');$('sgs').hidden=!t.length;
  $('sgf').hidden=!t.length;$('sgf').disabled=busy.size>0||!need.length;$('sgf').textContent=need.length?`Znajdź źródła (${need.length})`:'Znajdź źródła';
  $('sgt').replaceChildren(...order().map((f,i)=>{const own=f.state==='disk'||f.state==='jellyfin',got=wsrc[f.id],s=can(f)?wpick(f):null,c=el('input',{type:'checkbox',id:'s_'+f.id,checked:sel.has(f.id),disabled:!can(f),onchange:()=>{c.checked?sel.add(f.id):sel.delete(f.id);draw()}}),shelf_=onShelf('movie',f.id);c.setAttribute('aria-label',yr(f));
   const why=own?'':f.state==='busy'?'w kolejce pobierania':!f.released?when(f):busy.has(f.id)?'szukam…':s?s.addon+(s.ready||!s.note?'':' · '+s.note):!got?'':!got.length?'brak źródeł':got.some(x=>CAM.test(x.text+' '+x.filename)||CAM2.test(x.text+' '+x.filename))&&!got.some(wfit)?'tylko nagrania z kina albo nic nie spełnia warunków':unfit(got);
   return el('tr',{className:sel.has(f.id)?'on':''},el('td',{},el('label',{},c,el('span',{className:'nr',textContent:i+1+'.'}),...thumb(f.poster),el('span',{},yr(f),...(f.side?[el('span',{className:'dim',textContent:'film poboczny'})]:[]),...(seen({kind:'movie',id:f.id})?[el('span',{className:'own',textContent:'✓ obejrzane'})]:[])))),
    ...[s?s.quality||'nieznana':'',s?(s.bytes?sz(s.bytes):'?'):'',s?seedTxt(s):''].map((x,n)=>el('td',{className:'n'+(n?' m2':''),textContent:x})),el('td',{className:'hide',textContent:s?s.audio||'nie podano':''}),own?el('td',{},mark_(f)):el('td',{className:s?'m2':'dim',textContent:why}),
    el('td',{},...(shelf_?[el('button',{type:'button',textContent:'W bibliotece',onclick:()=>location.hash='#biblioteka/'+encodeURIComponent(shelf_.key)})]:can(f)?[el('button',{type:'button',textContent:s?'Zmień':'Źródła',onclick:guard(()=>pick('movie',f))})]:[])))}));
  const G=$('sgg');G.hidden=!picks.length;if(picks.length){if(!G.go)target(G,'movie_dir',get,()=>{},true);let b=$('sgd');if(!b)b=el('button',{type:'button',id:'sgd',className:'main',onclick:()=>G.go()});if(b.parentNode!==G)G.append(b);G.say(picks);b.disabled=busy.size>0;b.textContent=`Pobierz zaznaczone (${picks.length}, ${about_(picks)})`}
  if(foc?.startsWith('s_'))$(foc)?.focus()}
 const mark_=f=>mark(f.state==='jellyfin'?'':'✓ pobrane');
 async function find(){if(!st.addons?.length)throw Error('Dodaj najpierw dodatek ze źródłami w Ustawieniach.');const n=++run,l=order().filter(f=>can(f)&&sel.has(f.id)&&!wsrc[f.id]),errs=new Set,count=l.length;let done=0;$('sgg').go=null;$('sge').className='dim s';
  const say=()=>$('sge').textContent=`Sprawdzone filmy: ${done} z ${count}`;l.forEach(f=>busy.add(f.id));say();draw();
  const work=async()=>{for(let f;n===run&&(f=l.shift());){try{const r=await api('streams?kind=movie&id='+encodeURIComponent(f.id));if(n!==run)return;if(r.streams.length||!r.errors.length)wsrc[f.id]=r.streams;r.errors.forEach(x=>errs.add(x))}catch(x){if(n!==run)return;errs.add(x.message)}busy.delete(f.id);done++;say();draw()}};
  await Promise.all([work(),work()]);if(n!==run)return;$('sge').className=errs.size?'err s':'dim s';$('sge').textContent=errs.size?'Nie wszystko odpowiedziało: '+[...errs].join('; '):''}
 async function get(folder,sub,room_){let l=todo().filter(f=>sel.has(f.id)).map(f=>[f,wpick(f)]).filter(x=>x[1]);l=l.slice(0,await fit(room_,sub,l.map(x=>x[1])));if(!l.length)return;
  const r=await api('download',{folder,sub,items:l.map(([f,s])=>({stream:s.id,alts:spare(s,wsrc[f.id].filter(wfit),115/60,$('ws').value),info:{id:f.id,kind:'movie',title:f.name,year:f.year}}))});
  l.forEach(([f,s])=>{if(r.added.includes(s.id))sel.delete(f.id)});jobs();msg(`Dodano do kolejki: ${r.added.length}.`+(r.errors.length?' Pominięte: '+r.errors.join('; '):''),r.errors.length);await show(true)}
 // ---------- wzmianka przy filmie i w wynikach szukania ----------
 const btn=(s,t)=>el('button',{type:'button',className:'sgb',textContent:t+' ›',onclick:()=>{if($('dr').open)$('dr').close();open(s.id,true)}});
 async function note(box,id,ok=()=>true){box.hidden=true;box.replaceChildren();if(!/^tt\d+$/.test(id||''))return;let l;try{l=await api('sagi/film?ids='+id)}catch{return}if(!ok()||!l.length)return;
  box.replaceChildren(...l.map(s=>btn(s,`Część ${s.nr} z ${s.total}: ${s.name}`+(s.have?`, masz ${s.have}`:''))));box.hidden=false}
 async function found(r,ok){const ids=r.filter(m=>m.kind==='movie').slice(0,6).map(m=>m.id).filter(i=>/^tt\d+$/.test(i));if(!ids.length)return;let l;try{l=await api('sagi/film?ids='+ids.join(','))}catch{return}if(!ok())return;const u=[...new Map(l.map(s=>[s.id,s])).values()].slice(0,4);
  if(u.length)$('rs').replaceChildren(el('span',{className:'row'},el('span',{textContent:u.length>1?'Kolekcje:':'Kolekcja:'}),...u.map(s=>btn(s,`${s.name} (${films(s.total)})`))))}
 $('sgq').oninput=list;$('sgo').onchange=draw;$('sgf').onclick=guard(find);$('sgx').onclick=()=>near?history.back():location.hash='#kolekcje';
 $('sga').onclick=()=>{sel=new Set(todo().map(f=>f.id));draw()};$('sgz').onclick=()=>{sel=new Set(todo().filter(f=>!f.side).map(f=>f.id));draw()};$('sg0').onclick=()=>{sel=new Set;draw()};
 setInterval(()=>{if(on()&&key()&&!document.hidden&&!busy.size&&!$('dr').open&&!$('fix').open)show(true).catch(()=>{})},1e4);
 return{note,found,draw,line:id=>{const b=el('div',{className:'row'});note(b,id);return b},leave(){clearTimeout(T);run++;busy=new Set},
  enter(){const k=key();$('sgl0').hidden=!!k;$('sg1').hidden=!k;if(!k){near=false;return load().catch(e=>msg(e.message,1))}if(S?.id!==k){S=null;run++;busy=new Set;$('sgn').textContent='';$('sgc').textContent='Wczytuję…';$('sge').textContent='';$('sgt').replaceChildren();for(const i of['sgf','sgs','sgg','sgo'])$(i).hidden=true}
   show().catch(e=>{$('sgc').textContent='';msg(e.message,1)})}}})();
"""
