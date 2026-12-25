"""Notatki „Streść poprzednio”: style i skrypt wstawiane do PAGE. Ta sama treść jest w odtwarzaczu, w Bibliotece i w trybie telewizorowym."""

CSS = r"""
#odre{position:absolute;z-index:2;inset:0;margin:auto;width:min(640px,calc(100% - 32px));height:fit-content;max-height:calc(100% - 32px);overflow:auto;background:#1b1926fa;border:1px solid var(--line);border-radius:16px;padding:22px;box-shadow:0 16px 60px #000c;user-select:text;-webkit-user-select:text}
#fix:has(.nt){width:min(640px,calc(100% - 32px))}.nt{display:grid;gap:16px}#odi .odsp{justify-self:start;margin:-4px 0 8px 191px}@media(max-width:760px){#odi .odsp{margin-left:143px}}.nt .tr{min-height:120px;display:grid;gap:10px;align-content:start;font-size:17px;line-height:1.6}.nt .tr p{margin:0;overflow-wrap:anywhere}.nt .tr .s{font-size:14px;line-height:1.45}
"""

JS = r"""
// ---------- streszczenia: co bylo przed odcinkiem ----------
const NOTKA=(()=>{
// pierwszy odcinek serialu nie ma czego streszczac
const has=f=>f.season>0&&f.episode!=null&&!(f.season===1&&f.episode<=1);
function fill(box,path,...foot){const out=el('div',{className:'tr'}),tabs=el('div',{className:'row'});out.setAttribute('role','status');let turn=0;
 const line=(t,c='dim s')=>el('p',{className:c,textContent:t}),button=(t,f)=>el('button',{type:'button',textContent:t,onclick:f});
 async function show(co,ok){const n=++turn;for(const b of tabs.children)b.setAttribute('aria-pressed',b.dataset.co===co);out.replaceChildren(line('Piszę streszczenie. Za pierwszym razem trwa to od kilku sekund do minuty…'));
  try{let r;for(;;){r=await api('notatka',{path,co,ok});if(n!==turn||!box.contains(out))return;if(!r.busy)break;await new Promise(f=>setTimeout(f,1000));if(n!==turn||!box.contains(out))return}
   if(r.confirm)return out.replaceChildren(line(r.confirm,''),el('div',{className:'row'},button('Pokaż mimo to',()=>show(co,true))));
   out.replaceChildren(...r.text.split(/\n+/).filter(Boolean).map(t=>line(t,'')),...(r.missing.length?[line((r.missing.length===1?'Bez odcinka ':'Bez odcinków ')+spans(r.missing)+', bo nie mam ich napisów ani opisów.')]:[]),...(r.note?[line(r.note)]:[]))}
  catch(e){if(n===turn)out.replaceChildren(line(e.message,'err'),el('div',{className:'row'},button('Spróbuj ponownie',()=>show(co,ok))))}}
 const name=el('h2',{textContent:'Poprzednio'});box.replaceChildren(el('div',{className:'nt'},name,tabs,out,el('div',{className:'row'},el('span',{className:'gap'}),...foot)));
 api('notatka?path='+encodeURIComponent(path)).then(r=>{if(!box.contains(out))return;if(!r.items)return out.replaceChildren(line('Przed tym odcinkiem nie ma czego streszczać.'));name.textContent='Poprzednio: '+r.name;
  tabs.append(...r.items.map(x=>{const b=button(x.label,()=>show(x.co));b.className='chip';b.dataset.co=x.co;return b}));show(r.items[0].co)}).catch(e=>out.replaceChildren(line(e.message,'err')))}
async function dialog(path){const D=$('fix'),x=el('button',{type:'button',className:'main',textContent:'Zamknij',onclick:()=>D.close()});fill(D,path,x);D.showModal();x.focus()}
return{has,fill,dialog}})();
"""
