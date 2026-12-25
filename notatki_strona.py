"""Notatki „Co było ostatnio”: style i skrypt wstawiane do PAGE. Ta sama treść jest w odtwarzaczu, w Bibliotece i w trybie telewizorowym."""

CSS = r"""
#odre{position:absolute;z-index:2;inset:0;margin:auto;width:min(640px,calc(100% - 32px));height:fit-content;max-height:calc(100% - 32px);overflow:auto;background:#1b1926fa;border:1px solid var(--line);border-radius:16px;padding:22px;box-shadow:0 16px 60px #000c;user-select:text;-webkit-user-select:text}
#fix:has(.nt){width:min(640px,calc(100% - 32px))}.nt{display:grid;gap:16px}.nt .tr{min-height:120px;display:grid;gap:10px;align-content:start;font-size:17px;line-height:1.6}.nt .tr p{margin:0;overflow-wrap:anywhere}.nt .tr .s{font-size:14px;line-height:1.45}
"""

JS = r"""
// ---------- notatki: co bylo ostatnio ----------
const NOTKA=(()=>{
function fill(box,path,after,info,...foot){const out=el('div',{className:'tr'}),tabs=el('div',{className:'row'});out.setAttribute('role','status');let turn=0;
 const line=(t,c='dim s')=>el('p',{className:c,textContent:t}),button=(t,f)=>el('button',{type:'button',textContent:t,onclick:f});
 async function show(co,ok){const n=++turn;for(const b of tabs.children)b.setAttribute('aria-pressed',b.dataset.co===co);out.replaceChildren(line('Piszę notatkę. Za pierwszym razem trwa to od kilku sekund do minuty…'));
  try{let r;for(;;){r=await api('notatka',{path,co,after,ok});if(n!==turn||!box.contains(out))return;if(!r.busy)break;await new Promise(f=>setTimeout(f,1000));if(n!==turn||!box.contains(out))return}
   if(r.confirm)return out.replaceChildren(line(r.confirm,''),el('div',{className:'row'},button('Pokaż mimo to',()=>show(co,true))));
   out.replaceChildren(...r.text.split(/\n+/).filter(Boolean).map(t=>line(t,'')),...(r.missing.length?[line((r.missing.length===1?'Bez odcinka ':'Bez odcinków ')+spans(r.missing)+', bo nie mam ich napisów ani opisów.')]:[]),...(r.note?[line(r.note)]:[]))}
  catch(e){if(n===turn)out.replaceChildren(line(e.message,'err'),el('div',{className:'row'},button('Spróbuj ponownie',()=>show(co,ok))))}}
 tabs.append(...info.items.map(x=>{const b=button(x.label,()=>show(x.co));b.className='chip';b.dataset.co=x.co;return b}));
 box.replaceChildren(el('div',{className:'nt'},el('h2',{textContent:'Co było ostatnio: '+info.name}),tabs,out,el('div',{className:'row'},el('span',{className:'gap'}),...foot)));show(info.items[0].co)}
async function dialog(key){const r=await api('notatka?key='+encodeURIComponent(key));if(!r.items)return msg('Nie mam zapisane, że oglądasz ten serial, więc nie ma jeszcze czego przypominać.');
 const D=$('fix'),x=el('button',{type:'button',className:'main',textContent:'Zamknij',onclick:()=>D.close()});fill(D,r.path,r.after,r,x);D.showModal();x.focus()}
return{fill,dialog}})();
"""
