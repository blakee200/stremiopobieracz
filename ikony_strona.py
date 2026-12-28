"""Wspólne ikony i menu „⋯” dla całej strony. Style i skrypt wstawiane do PAGE.
Stały przycisk w HTML dostaje ikonę przez data-ic="nazwa", a jego tekst zostaje jako podpis dla czytnika i po najechaniu."""

CSS = r"""
.ic{display:inline-grid;place-items:center;flex:none;width:40px;padding:0}.ic.sm{width:34px}.it{display:inline-flex;align-items:center;gap:8px}.ic svg,.it svg{flex:none}.ic[data-n]:not([data-n=""]){position:relative}.ic[data-n]:not([data-n=""])::after{content:attr(data-n);position:absolute;top:-6px;right:-6px;min-width:18px;height:18px;padding:0 4px;border-radius:9px;background:var(--acc);color:#fff;font-size:12px;line-height:18px}.duo{display:inline-flex;gap:8px;flex:none}
.mnu{position:fixed;inset:auto;margin:0;padding:6px;width:max-content;max-width:calc(100vw - 16px);max-height:80vh;overflow:auto;color:inherit;background:var(--up);border:1px solid var(--line);border-radius:14px;box-shadow:0 16px 40px #000a}.mnu:popover-open{display:grid}.mnu>button,.mnu summary{height:42px;text-align:left;background:none}.mnu>button:hover:not(:disabled),.mnu summary:hover{background:#ffffff14}
.mnu .inf{padding:8px 14px 10px;margin-bottom:4px;border-bottom:1px solid #ffffff14;font-size:13px;line-height:1.5;color:var(--dim);max-width:320px;overflow-wrap:anywhere;white-space:pre-line}.mnu .fld{padding:6px 14px}.mnu .fld select{background:var(--bg)}.mnu .pop{position:static;width:min(380px,calc(100vw - 30px))!important;margin:0;border:0;box-shadow:none;background:none;padding:6px 14px 12px}
"""

JS = r"""
// ---------- ikony i menu ----------
// aplikacja na Maca (macos/) wczytuje te sama strone i sama pobiera pliki
const MAC=window.KOMADO_MAC?window.webkit?.messageHandlers?.komado:null,naMaca=t=>MAC?String(t).replace('na iPada lub Maca','na tego Maca').replace('Na iPada lub Maca','Na tego Maca'):t;
const UI=(()=>{const svg=(d,p='fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"')=>`<svg width="18" height="18" viewBox="0 0 24 24" ${p} aria-hidden="true">${d}</svg>`,FULL='fill="currentColor"',REMOTE=document.body.classList.contains('zdalnie');
const I={play:svg('<path d="M6 3.6v16.8a1 1 0 0 0 1.5.9l14-8.4a1 1 0 0 0 0-1.8l-14-8.4a1 1 0 0 0-1.5.9z"/>',FULL),down:svg('<path d="M12 4v11m-5-4.5 5 5 5-5M5 20h14"/>'),text:svg('<path d="M4 6h16M4 12h16M4 18h9"/>'),more:svg('<circle cx="5" cy="12" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="19" cy="12" r="2"/>',FULL),
 back:svg('<path d="M20 12H4m7-7-7 7 7 7"/>'),again:svg('<path d="M20 12a8 8 0 1 1-2.4-5.7L20 8.5M20 3.5v5h-5"/>'),filter:svg('<path d="M4 6h16M7 12h10M10 18h4"/>'),find:svg('<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>'),close:svg('<path d="M6 6l12 12M18 6 6 18"/>'),
 plus:svg('<path d="M12 5v14M5 12h14"/>'),mark:svg('<path d="M6 3.5h12v17l-6-4.5-6 4.5z"/>'),marked:svg('<path d="M6 3.5h12v17l-6-4.5-6 4.5z"/>','fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linejoin="round"'),pages:svg('<rect x="4" y="4" width="7" height="7" rx="1"/><rect x="13" y="4" width="7" height="7" rx="1"/><rect x="4" y="13" width="7" height="7" rx="1"/><rect x="13" y="13" width="7" height="7" rx="1"/>'),
 tune:svg('<path d="M3 7h10M19 7h2M3 17h2M11 17h10"/><circle cx="16" cy="7" r="2.5"/><circle cx="8" cy="17" r="2.5"/>'),full:svg('<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/>'),prev:svg('<path d="M18 5 8 12l10 7zM6 5v14"/>'),next:svg('<path d="m6 5 10 7-10 7zM18 5v14"/>')};
// sama ikona z podpisem dla czytnika i po najechaniu albo ikona z krotkim tekstem
const ico=(b,i,name)=>{name=naMaca(name);b.innerHTML=I[i];b.classList.add('ic');b.ariaLabel=b.title=name;return b},both=(b,i,text)=>{b.innerHTML=I[i];b.append(text);b.classList.add('it');return b};
// menu lezy w warstwie nad strona, wiec nie obcina go przewijana lista
let last=0;function menu(name,items,cls=''){if(REMOTE)items=items.filter(b=>!b.classList.contains('dom'));if(!items.length)return[];
 const m=el('div',{popover:'auto',className:'mnu',id:'mnu'+ ++last},...items),b=ico(el('button',{type:'button',className:cls,popoverTargetElement:m}),'more',name);b.dataset.mnu=m.id;return[b,m]}
document.addEventListener('beforetoggle',e=>{const m=e.target;if(!m.matches?.('.mnu'))return;if(e.newState!=='open'){for(const d of m.querySelectorAll('details[open]'))d.open=false;return}const r=document.querySelector(`[data-mnu="${m.id}"]`).getBoundingClientRect(),up=r.bottom>innerHeight*.6;
 Object.assign(m.style,{right:Math.max(8,Math.min(innerWidth-r.right,innerWidth-268))+'px',top:up?'auto':r.bottom+6+'px',bottom:up?innerHeight-r.top+6+'px':'auto'})},true);
const opened=()=>document.querySelector('.mnu:popover-open');
addEventListener('click',e=>e.target.closest?.('.mnu>button')?.parentNode.hidePopover());
addEventListener('scroll',e=>{const m=opened();if(m&&!m.contains(e.target))m.hidePopover()},true);
for(const b of document.querySelectorAll('[data-ic]'))ico(b,b.dataset.ic,b.ariaLabel||b.textContent.trim());
return{ico,both,menu,opened,I}})();
"""
