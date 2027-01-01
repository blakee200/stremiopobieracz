"""Komado na telewizor Samsung: powłoka instalowana na telewizorze (CONFIG, INDEX, START) i właściwa aplikacja (JS, CSS).

JS i CSS telewizor pobiera z GitHuba (tizen/app.json) albo z komputera, więc ich zmiana nie wymaga ponownej instalacji. Zmiana w CONFIG, INDEX albo START już tak:
podnieś wtedy POWLOKA, a aplikacja poprosi o wgranie nowego pliku. Pilot, AVPlay i pliki: developer.samsung.com/smarttv.
"""
WERSJA = "1.13"
NUMER = 14          # podnoś przy każdej zmianie JS albo CSS, a potem uruchom tizen/buduj.py: telewizor bierze wersję o najwyższym numerze
POWLOKA = 1
ADRES = "https://raw.githubusercontent.com/blakee200/stremiopobieracz/main/tizen/"

CONFIG = """<?xml version="1.0" encoding="UTF-8"?>
<widget xmlns="http://www.w3.org/ns/widgets" xmlns:tizen="http://tizen.org/ns/widgets" id="https://github.com/blakee200/stremiopobieracz" version="1.0.%d" viewmodes="maximized">
    <access origin="*" subdomains="true"/>
    <tizen:application id="KomadoTvPl.Komado" package="KomadoTvPl" required_version="5.0"/>
    <content src="index.html"/>
    <feature name="http://tizen.org/feature/screen.size.all"/>
    <icon src="icon.png"/>
    <name>Komado</name>
    <tizen:allow-mixed-content>true</tizen:allow-mixed-content>
    <tizen:content-security-policy>default-src * 'unsafe-inline' 'unsafe-eval' data: blob: file:; object-src *</tizen:content-security-policy>
    <tizen:privilege name="http://tizen.org/privilege/internet"/>
    <tizen:privilege name="http://tizen.org/privilege/tv.inputdevice"/>
    <tizen:privilege name="http://tizen.org/privilege/download"/>
    <tizen:privilege name="http://tizen.org/privilege/filesystem.read"/>
    <tizen:privilege name="http://tizen.org/privilege/filesystem.write"/>
    <tizen:privilege name="http://tizen.org/privilege/mediastorage"/>
    <tizen:privilege name="http://tizen.org/privilege/externalstorage"/>
    <tizen:privilege name="http://developer.samsung.com/privilege/network.public"/>
    <tizen:privilege name="http://developer.samsung.com/privilege/productinfo"/>
    <tizen:profile name="tv-samsung"/>
    <tizen:setting screen-orientation="landscape" context-menu="disable" background-support="disable" encryption="disable" install-location="auto" hwkey-event="enable"/>
</widget>
""" % POWLOKA

INDEX = """<!DOCTYPE html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=1920"><title>Komado</title>
<style>html,body{margin:0;width:1920px;height:1080px;overflow:hidden;background:#0b0a11;color:#f4f2fa;font-family:SamsungOne,"Tizen Sans",Roboto,sans-serif}#czekaj{position:absolute;inset:0;display:grid;place-content:center;font-size:34px;font-weight:700;color:#b09cff}</style>
<script src="$WEBAPIS/webapis/webapis.js"></script><script src="wersja.js"></script></head>
<body><div id="czekaj">Komado</div><script src="start.js"></script></body></html>
"""

START = r"""// Powłoka: bierze najnowszy kod z internetu albo z komputera, a bez połączenia uruchamia ostatnio pobrany albo ten z instalacji.
(function(){
'use strict';
var L=window.localStorage,K=window.KOMADO={powloka:%d,numer:0,skad:'',uwagi:[]};
function daj(k){try{return JSON.parse(L.getItem(k)||'null')}catch(e){return null}}
function zostaw(k,v){try{L.setItem(k,JSON.stringify(v));return true}catch(e){K.uwagi.push('pamiec: '+e.message);return false}}
// kod, który dwa razy z rzędu nie doszedł do pierwszego ekranu, jest odkładany
var proba=daj('proba'),zly=daj('zly')||0;
if(proba&&proba.ile>=2){zly=proba.numer;zostaw('zly',zly);L.removeItem('proba');proba=null}
K.dziala=function(){L.removeItem('proba');var c=document.getElementById('czekaj');if(c)c.remove()};
function plik(url,ms,ok){var x=new XMLHttpRequest(),juz=false;function r(o){if(!juz){juz=true;ok(o)}}
 x.open('GET',url);x.timeout=ms;x.onload=function(){var o=null;try{o=JSON.parse(x.responseText)}catch(e){}r(x.status===200&&o&&o.numer?o:null)};x.onerror=x.ontimeout=function(){r(null)};
 try{x.send()}catch(e){r(null)}}
function wbudowany(){K.numer=window.WBUDOWANA;K.skad='instalacja';
 var l=document.createElement('link');l.rel='stylesheet';l.href='app.css';document.head.appendChild(l);
 var s=document.createElement('script');s.src='app.js';document.body.appendChild(s)}
function uruchom(x){if(!x||!x.js||x.numer===zly||x.numer<=window.WBUDOWANA)return wbudowany();
 zostaw('proba',{numer:x.numer,ile:proba&&proba.numer===x.numer?proba.ile+1:1});K.numer=x.numer;K.skad=x.skad||'?';
 var st=document.createElement('style');st.textContent=x.css;document.head.appendChild(st);
 // zaczęta aplikacja mogła już coś narysować, więc po błędzie zaczynamy od czystej strony; ten kod jest już odłożony
 try{(0,eval)(x.js)}catch(e){K.uwagi.push('nowy kod: '+e.message);zostaw('zly',x.numer);L.removeItem('proba');location.reload()}}
var pc=daj('komputer'),mam=daj('kod'),ile=Math.max(window.WBUDOWANA,mam&&mam.numer!==zly?mam.numer:0),zrodla=[['internet','%s','wersja.json','app.json']];
if(pc&&pc.host)zrodla.push(['komputer','http://'+pc.host+'/tv/','wersja','app']);
var nowe=[],czeka=zrodla.length,poszlo=false;
function wybierz(){if(poszlo)return;poszlo=true;nowe.sort(function(a,b){return b.numer-a.numer});pobierz()}
function pobierz(){var n=nowe.shift();if(!n)return uruchom(mam);plik(n.url,12000,function(o){if(!o||!o.js||o.numer<=ile)return pobierz();o.skad=n.skad;zostaw('kod',o);uruchom(o)})}
zrodla.forEach(function(z){plik(z[1]+z[2]+'?t='+Date.now(),3500,function(o){if(o&&o.numer>ile&&o.numer!==zly&&(o.powloka||1)<=K.powloka)nowe.push({numer:o.numer,skad:z[0],url:z[1]+z[3]+'?t='+o.numer});if(!--czeka)wybierz()})});
setTimeout(wybierz,4000);
})();
""" % (POWLOKA, ADRES)

CSS = r"""*{box-sizing:border-box;margin:0}:root{--tlo:#0b0a11;--karta:#1b1926;--jasny:#f4f2fa;--ciemny:#17141f;--szary:#aaa5bd;--fiolet:#7650ee;--fiolet2:#b09cff}
html,body{width:1920px;height:1080px;overflow:hidden;background:var(--tlo);color:var(--jasny);font-family:SamsungOne,"Tizen Sans",Roboto,"Segoe UI",sans-serif;font-size:26px;line-height:1.35}
body.film,html.film{background:transparent}body.film .ekran,body.film #tlo{visibility:hidden}
button{font:inherit;color:inherit;border:0;background:none;text-align:left}[hidden]{display:none!important}svg{display:block;flex:none}
#tlo{position:absolute;inset:0}#tlo i{position:absolute;right:0;top:0;width:1300px;height:732px;background:center/cover no-repeat;opacity:0;transition:opacity .5s;will-change:opacity}#tlo i.jest{opacity:.62}#tlo::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,var(--tlo) 33%,#0b0a1166 62%,#0b0a1122),linear-gradient(0deg,var(--tlo) 34%,#0b0a1100 68%)}
.ekran{position:absolute;inset:0;display:flex;flex-direction:column}.ekran:not(.gora){display:none}
.f{outline:0}
.p{display:inline-flex;align-items:center;gap:14px;height:72px;padding:0 30px;border-radius:16px;background:#ffffff24;font-weight:600;white-space:nowrap}.p svg{width:30px;height:30px}.p.m{height:58px;padding:0 24px;font-size:24px}.p.gl{background:var(--fiolet)}.p.on{background:var(--jasny);color:var(--ciemny);transform:scale(1.04)}
html.lekko *{scroll-behavior:auto!important}html.lekko #tlo i{transition:none}html.lekko .k.on{transform:none}
.rz{display:flex;gap:18px}.dim{color:var(--szary)}
/* biblioteka */
.pas0{display:flex;align-items:center;gap:16px;padding:38px 90px 0}.pas0 b{color:var(--fiolet2);font-size:32px}.pas0 .st{flex:1;color:var(--szary);font-size:24px}.zeg{font-size:32px;font-weight:700;margin-left:14px}
.op{height:304px;padding-left:90px;width:1210px;display:flex;flex-direction:column;justify-content:flex-end}.op h1{font-size:54px;line-height:1.12;font-weight:700;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.op .me{color:var(--szary);margin-top:10px;min-height:34px}.op .tr{margin-top:12px;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.polki,.wie,.okno .l,.kafle{position:relative;scroll-behavior:smooth;scrollbar-width:none;will-change:transform}.polki::-webkit-scrollbar,.wie::-webkit-scrollbar,.okno .l::-webkit-scrollbar,.kafle::-webkit-scrollbar{display:none}
.polki{flex:1;margin-top:18px;overflow:hidden auto}.polki::after{content:"";display:block;height:560px}.polka h2{font-size:30px;padding:6px 90px 0}
.kafle{display:flex;gap:26px;overflow:auto hidden;padding:20px 90px 16px}.kafle::after{content:"";flex:none;width:1500px}
.k{position:relative;flex:none;width:208px}.k .o{position:relative;height:312px;border-radius:14px;overflow:hidden;background:var(--karta);display:grid;place-items:center;text-align:center;padding:14px;font-weight:600;color:var(--szary);font-size:24px}.k img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.k .n{margin-top:12px;font-size:23px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.k .d{font-size:20px;color:var(--szary);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-height:27px}.k.on{transform:scale(1.07);z-index:2}.k.on .o{box-shadow:0 0 0 5px var(--jasny)}.k .c{position:absolute;left:0;right:0;bottom:0;height:8px;background:#0009}.k .c i{display:block;height:100%;background:var(--fiolet2)}.k .z{position:absolute;right:10px;top:10px;padding:7px;border-radius:50%;background:#17141fe6;color:#fff}.k .z svg{width:22px;height:22px}.k.nie{opacity:.45}.k .zw{position:absolute;left:12px;top:12px;width:44px;height:44px;border:3px solid #fff;border-radius:11px;background:#17141fb3;font:700 30px/38px sans-serif;text-align:center;color:var(--ciemny)}.k.tak .zw{background:var(--fiolet2);border-color:var(--fiolet2)}.k.tak:not(.on) .o{box-shadow:0 0 0 4px var(--fiolet2)}
.k.od{width:372px}.k.od .o{height:209px;font-size:60px}
/* tytuł */
.tyt .op{height:470px}.tyt .op h1{font-size:62px}.tyt .op .tr{-webkit-line-clamp:4}.tyt .rz{padding:30px 90px 0}.tyt .rz:not(.s){gap:14px}.tyt .rz:not(.s) .p{padding:0 22px;gap:11px}.tyt .rz.s{padding-top:22px;flex-wrap:nowrap;overflow:hidden}.pod{padding:4px 90px 0;font-size:22px;color:var(--szary)}
/* pobrane */
.naz{padding:54px 90px 20px}.naz h1{font-size:54px}.pams{display:flex;gap:60px;margin-top:22px}.pam{flex:1;max-width:1100px}.pam .dim{font-size:23px}.pa{display:flex;height:14px;border-radius:7px;overflow:hidden;background:#ffffff1f;margin:10px 0}.pa .ko{background:var(--fiolet2)}.pa .in{background:#8d889f}.ile{color:var(--fiolet2)}.wie{flex:1;overflow:hidden auto;padding:0 90px}.w{display:block;width:100%;padding:20px 32px;margin:8px 0;border-radius:16px;background:#ffffff18}.w b,.w small{display:block}.w small{font-size:22px;color:var(--szary)}.w .c{height:6px;border-radius:3px;background:#ffffff26;margin-top:12px}.w .c i{display:block;height:100%;border-radius:3px;background:var(--fiolet2)}.zn .w{position:relative;padding-left:100px}.zn .w::before{content:'';position:absolute;left:32px;top:50%;width:36px;height:36px;margin-top:-20px;border:3px solid #8d889f;border-radius:10px;box-sizing:border-box;font:700 26px/30px sans-serif;text-align:center;color:#fff}.zn .w.tak::before{content:'✓';background:var(--fiolet2);border-color:var(--fiolet2);color:var(--ciemny)}.w.on{background:var(--jasny);color:var(--ciemny)}.w.on small{color:#55506a}
/* łączenie */
.lacz{align-items:center;justify-content:center;text-align:center;gap:30px;padding:0 200px}.lacz h1{font-size:58px}.kod{font-size:130px;font-weight:800;letter-spacing:.15em;color:var(--fiolet2);line-height:1;padding-left:.15em}.lacz p{font-size:30px;color:var(--szary);white-space:pre-line;max-width:1200px;line-height:1.5}
/* okno */
#okna>div{position:absolute;inset:0;background:#000000a6;display:flex;justify-content:flex-end;z-index:20}.okno{width:720px;height:100%;background:#151320f5;padding:64px 44px;display:flex;flex-direction:column}.okno h2{font-size:38px;line-height:1.2}.okno p{margin-top:14px;color:var(--szary);font-size:24px;white-space:pre-line}.okno .l{margin-top:26px;overflow:hidden auto;flex:1}.okno .x{display:flex;align-items:center;gap:16px;width:100%;min-height:72px;padding:12px 24px;border-radius:14px;margin-bottom:6px}.okno .x svg{width:30px;height:30px}.okno .x.on{background:var(--jasny);color:var(--ciemny)}
.klaw{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:26px}.klaw .p{justify-content:center;font-size:34px;height:84px}.adr{font-size:46px;font-weight:700;margin-top:22px;min-height:64px;color:var(--fiolet2)}
#dymek{position:absolute;left:50%;bottom:64px;transform:translateX(-50%);max-width:1300px;padding:20px 36px;border-radius:18px;background:#f4f2fa;color:#17141f;font-weight:600;z-index:30}
/* odtwarzacz */
#av{position:absolute;left:0;top:0;width:1920px;height:1080px}#od{position:absolute;inset:0;z-index:5}#od.zaslona{background:#000}
#od .gora_{position:absolute;left:0;right:0;top:0;padding:48px 90px 100px;display:flex;align-items:flex-start;background:linear-gradient(#000c,#0000)}#od .gora_ div{flex:1}#od .gora_ b{display:block;font-size:42px}#od .gora_ span{color:#d6d2e4}
#od .dol{position:absolute;left:0;right:0;bottom:0;padding:120px 90px 48px;background:linear-gradient(0deg,#000e,#0009 60%,#0000)}.os{display:flex;align-items:center;gap:20px;font-variant-numeric:tabular-nums}.pasek{position:relative;flex:1;height:56px}.pasek i{position:absolute;top:50%;height:8px;margin-top:-4px;border-radius:4px;left:0}.pasek .t0{right:0;background:#ffffff40}.pasek .te{background:var(--jasny)}.pasek .fr{background:var(--fiolet2)}.pasek .g{width:20px;height:20px;margin:-10px 0 0 -10px;border-radius:50%;background:var(--jasny)}.pasek.on{transform:none}.pasek.on i{height:12px;margin-top:-6px}.pasek.on .g{width:32px;height:32px;margin:-16px 0 0 -16px}
#od .dol .rz{margin-top:12px}#od .prz{flex:1}#pom{position:absolute;right:90px;bottom:290px}#sr{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);padding:18px 44px;border-radius:26px;background:#000000b3;font-size:58px;font-weight:700}
/* karta następnego odcinka i czarna zasłona między odcinkami */
#kn{position:absolute;right:90px;bottom:84px;width:620px;border-radius:22px;overflow:hidden;background:#1b1926f2;animation:kn .4s ease-out}@keyframes kn{from{opacity:0;transform:translateY(40px)}}#od.widac #kn{bottom:300px}#kn .o{position:relative;height:300px;background:#0d0b14}#kn .o img,#zc img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}#kn .o:empty{display:none}#kn .t{padding:20px 28px 0}#kn small,#zc small{display:block;font-size:22px;color:var(--szary)}#kn b{display:block;font-size:32px;line-height:1.25;margin:2px 0}#kn .rz{padding:18px 28px 26px}#kn .p{position:relative;overflow:hidden}#kn .p span{position:relative}#kn .wy{position:absolute;left:0;top:0;bottom:0;width:0;background:#ffffff40;transition:width .15s linear}#kn .on .wy{background:#7650ee55}
#zc{position:absolute;inset:0;background:#000;opacity:0;pointer-events:none;transition:opacity .4s}#od.przejscie #zc{opacity:1}#zc img{opacity:.35}#zc div{position:absolute;left:90px;bottom:90px;max-width:1300px}#zc b{display:block;font-size:54px;line-height:1.2}#zc span{font-size:30px;color:#d6d2e4}#od.przejscie #na,#od.przejscie #kn{display:none}#od.przejscie #kr{left:auto;right:90px;top:auto;bottom:90px;width:64px;height:64px;margin:0;border-width:7px}
#kr{position:absolute;left:50%;top:50%;width:104px;height:104px;margin:-52px;border:10px solid #ffffff30;border-top-color:#fff;border-radius:50%;animation:kr 1s linear infinite}@keyframes kr{to{transform:rotate(1turn)}}
#na{position:absolute;left:120px;right:120px;bottom:76px;text-align:center;white-space:pre-line;font-weight:600;font-size:58px;line-height:1.25;color:#fff;-webkit-text-stroke:0;text-shadow:3px 0 2px #000,-3px 0 2px #000,0 3px 2px #000,0 -3px 2px #000,2px 2px 2px #000,-2px 2px 2px #000,2px -2px 2px #000,-2px -2px 2px #000,0 4px 12px #000}#na .gg{position:fixed;left:120px;right:120px;top:70px}.nl{-webkit-box-decoration-break:clone;box-decoration-break:clone;padding:0 .22em;border-radius:.12em}#od.widac #na{bottom:290px!important}
/* ustawienia */
.ust{flex:1;display:flex;min-height:0}.ust .wie{flex:none;width:960px;padding:0 0 60px 90px}.ust .wie h2{font-size:32px;margin:26px 0 10px}.ust .wie h2:first-child{margin-top:0}.ust .w{display:flex;justify-content:space-between;gap:30px;margin:6px 0;padding:18px 30px}.ust .w small{font-size:25px;text-align:right}.pog{padding:0 90px 0 60px;flex:1}.pog p{margin-top:18px;font-size:23px;line-height:1.5}.pod_{position:relative;width:810px;height:456px;border-radius:18px;overflow:hidden;background:linear-gradient(160deg,#3d5a80,#98a9bd 55%,#e0c9a6);text-align:center;font-weight:600;line-height:1.25}.pod_ div{position:absolute;left:0;right:0}
"""

JS = r"""// Komado na telewizorze Samsung. Pilot, biblioteka, odtwarzacz AVPlay i pobieranie na telewizor.
(function(){
'use strict';
const WERSJA='%WERSJA%',ADRES='%ADRES%';
document.body.insertAdjacentHTML('beforeend','<div id="tlo"><i></i><i></i></div><div id="ekrany"></div><div id="od" hidden></div><div id="okna"></div><div id="dymek" hidden></div>');
const K=window.KOMADO||(window.KOMADO={uwagi:[]}),TZ=window.tizen,WA=window.webapis,$=i=>document.getElementById(i);
const ls={daj(k,w){try{const x=JSON.parse(localStorage.getItem(k));return x===null?w:x}catch(e){return w}},zap(k,v){try{localStorage.setItem(k,JSON.stringify(v));return true}catch(e){log('zapis '+k+': '+e.name);return false}},usun(k){localStorage.removeItem(k)}};
function el(t,p,...d){const e=document.createElement(t);for(const k in p||{}){const v=p[k];if(k==='cls')e.className=v;else if(k==='st')e.style.cssText=v;else if(k in e)e[k]=v;else e.setAttribute(k,v)}e.append(...d.flat().filter(x=>x!==null&&x!==undefined&&x!==false));return e}
const sv=(d,p)=>`<svg viewBox="0 0 24 24" ${p||'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'}>${d}</svg>`,PEL='fill="currentColor"';
const IK={graj:sv('<path d="M6 3.6v16.8a1 1 0 0 0 1.5.9l14-8.4a1 1 0 0 0 0-1.8l-14-8.4a1 1 0 0 0-1.5.9z"/>',PEL),pauza:sv('<path d="M6 4h4v16H6zM14 4h4v16h-4z"/>',PEL),pobierz:sv('<path d="M12 4v11m-5-4.5 5 5 5-5M5 20h14"/>'),ok:sv('<path d="m5 12.5 4.5 4.5L19 7.5"/>'),komp:sv('<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>'),dalej:sv('<path d="m6 5 10 7-10 7zM18 5v14"/>'),lista:sv('<path d="M4 6h16M4 12h16M4 18h16"/>'),napisy:sv('<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 11h4M14 11h3M7 15h7"/>'),dzwiek:sv('<path d="M4 9v6h4l5 4V5L8 9zM16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/>'),jakosc:sv('<path d="M3 7h10M19 7h2M3 17h2M11 17h10"/><circle cx="16" cy="7" r="2.5"/><circle cx="8" cy="17" r="2.5"/>')};
const ik=n=>{const s=el('span',{});s.innerHTML=IK[n];return s.firstChild};
const dwa=n=>String(n).padStart(2,'0'),zegar=t=>{t=Math.max(0,Math.floor(t));const h=Math.floor(t/3600),m=Math.floor(t/60)%60;return(h?h+':'+dwa(m):m)+':'+dwa(t%60)},godz=d=>d.getHours()+':'+dwa(d.getMinutes());
const gb=b=>b>=1e9?(b/1e9).toFixed(1).replace('.',',')+' GB':Math.max(1,Math.round(b/1e6))+' MB',odcinki=n=>n+(n===1?' odcinek':n%10>1&&n%10<5&&(n%100<12||n%100>14)?' odcinki':' odcinków');
const podpis=x=>x.episode===null||x.episode===undefined?'':(x.season>0?`S${x.season}, odc. ${x.episode}`:`Odcinek ${x.episode}`)+(x.title?': '+x.title:'');
const krotko=x=>[String(x.year||'').slice(0,4),x.kind==='movie'&&x.files&&x.files[0]&&x.files[0].minutes?x.files[0].minutes+' min':'',(x.genres||[]).slice(0,3).join(', '),x.rating?'★ '+String(x.rating).replace('.',','):''].filter(Boolean).join('   ·   ');
const mus=(f,w)=>{try{return f()}catch(e){return w}};

// ---------- dziennik: na telewizorze nie da się podejrzeć błędów, więc idą na komputer ----------
const DZ=[];let dzT=0;
function log(t){DZ.push(new Date().toISOString().slice(11,19)+' '+t);if(DZ.length>200)DZ.shift();if(PC&&!dzT)dzT=setTimeout(wyslijDz,3000)}
function wyslijDz(){dzT=0;if(!PC||!DZ.length)return Promise.resolve();const l=DZ.splice(0,40);return pyt('/tv/dziennik',null,{linie:l}).then(()=>{if(DZ.length&&!dzT)dzT=setTimeout(wyslijDz,1000)},()=>{DZ.unshift(...l)})}
window.addEventListener('error',e=>log('BLAD '+e.message+' '+(e.lineno||'')+':'+(e.colno||'')));window.addEventListener('unhandledrejection',e=>log('BLAD '+(e.reason&&(e.reason.stack||e.reason.message)||e.reason)));

// ---------- komputer ----------
const PORTY=[8767,8777],BRAK='Nie mam połączenia z komputerem. Sprawdź, czy jest włączony i czy działa na nim Komado.';
let PC=ls.daj('komputer',null);
class Odmowa extends Error{constructor(t,k){super(t);this.kod=k}}
function pytaj(url,tresc,limit){return new Promise((ok,zle)=>{const x=new XMLHttpRequest();x.open(tresc?'POST':'GET',url);x.timeout=limit||15000;x.onload=()=>{let o=null;try{o=JSON.parse(x.responseText)}catch(e){}if(x.status===200&&o!==null)ok(o);else zle(new Odmowa(o&&o.error||'Komputer odpowiedział błędem '+x.status+'.',x.status))};x.onerror=x.ontimeout=()=>zle(new Error(BRAK));x.send(tresc?JSON.stringify(tresc):null)})}
const adr=(p,a)=>'http://'+PC.host+p+'?'+Object.entries({...a,k:PC.token}).map(([k,v])=>k+'='+encodeURIComponent(v)).join('&');
const pyt=(p,a,tresc,limit)=>PC?pytaj(adr(p,a),tresc,limit):Promise.reject(new Error(BRAK));
const obraz=u=>!u?'':/^file:|^wgt-/.test(u)?u:PC?adr('/obraz',{u}):u;
const hej=async(host,ms)=>{const o=await pytaj('http://'+host+'/api/hej',null,ms||1500);if(o.app!=='komado')throw Error('nie Komado');return{host,id:o.id,nazwa:o.name}};
const mojIp=()=>mus(()=>WA.network.getIp(),'')||'';
/** Pyta po kolei wszystkie adresy w sieci domowej, bo aplikacja na telewizorze nie może rozesłać pytania do wszystkich naraz. */
async function szukajPc(stop,id){const ip=mojIp(),m=/^(\d+\.\d+\.\d+)\.(\d+)$/.exec(ip);if(!m){log('szukanie: brak adresu telewizora „'+ip+'”');return[]}
 for(const port of PORTY){const kol=[],wyn=[];for(let i=1;i<255;i++)if(i!=m[2])kol.push(i);
  await Promise.all(Array.from({length:40},async()=>{while(kol.length&&!stop()&&!(id&&wyn.length)){const n=kol.shift();try{const k=await hej(m[1]+'.'+n+':'+port);if((!id||k.id===id)&&!wyn.some(x=>x.id===k.id))wyn.push(k)}catch(e){}}}));
  if(wyn.length||stop())return wyn}return[]}
let odszukano=0;
async function odszukaj(){if(!PC||Date.now()-odszukano<60000)return false;odszukano=Date.now();const l=await szukajPc(()=>!!ODT.id,PC.id);if(!l.length||!PC||l[0].host===PC.host)return false;PC.host=l[0].host;ls.zap('komputer',PC);log('komputer ma nowy adres '+PC.host);return true}

// ---------- pilot: rzędy [data-rz], a w nich elementy .f ----------
let FOK=null;const EKR=[],okna=()=>$('okna').children;
const warstwa=()=>okna().length?okna()[okna().length-1]:ODT.id?$('od'):EKR.length?EKR[EKR.length-1].w:document.body;
const widac=e=>e.offsetParent!==null||e.getClientRects().length>0;
const rzedy=w=>[...w.querySelectorAll('[data-rz]')].filter(r=>widac(r)&&r.querySelector('.f'));
function fok(e,szybko){if(FOK===e&&e&&e.classList.contains('on'))return;if(FOK)FOK.classList.remove('on');FOK=e||null;if(!e)return;e.classList.add('on');const r=e.closest('[data-rz]');if(r){r._ost=e;r._nr=[...r.querySelectorAll('.f')].indexOf(e)}przewin(e,szybko);if(e._wybor)e._wybor()}
const bezAnim=(e,f)=>{const s=e.style.scrollBehavior;e.style.scrollBehavior='auto';f();e.style.scrollBehavior=s};
function przewin(e,szybko){const pas=e.closest('.kafle,.rz.s'),pion=e.closest('.polki,.wie,.l');const rob=(x,f)=>szybko?bezAnim(x,f):f();
 if(pas){const cel=e.offsetLeft-(pas.classList.contains('kafle')?0:pas.offsetLeft)-90;rob(pas,()=>{pas.scrollLeft=pas.classList.contains('kafle')?cel:Math.max(0,cel-600)})}
 if(pion){const c=pion.classList.contains('polki')?e.closest('.polka'):e;rob(pion,()=>{if(pion.classList.contains('polki'))pion.scrollTop=c.offsetTop;else{const g=c.offsetTop;if(g-pion.scrollTop<80)pion.scrollTop=Math.max(0,g-80);else if(g+c.offsetHeight-pion.scrollTop>pion.clientHeight-80)pion.scrollTop=g+c.offsetHeight-pion.clientHeight+80}})}}
const wRzedzie=r=>r._ost&&r._ost.isConnected&&widac(r._ost)?r._ost:[...r.querySelectorAll('.f')].filter(widac)[Math.max(0,r._nr||0)]||r.querySelector('.f');
function popraw(){const w=warstwa();if(FOK&&FOK.isConnected&&w.contains(FOK)&&widac(FOK))return;const r=rzedy(w);if(w===$('od')&&!ODT.widac())return fok(null);const d=w.querySelector('[data-start]');fok(d&&widac(d)?d:w._fok&&w._fok.isConnected?w._fok:r.length?wRzedzie(r.find(x=>x._ost&&x._ost.isConnected)||r[0]):null,true)}
function ruch(k){if(!FOK||!FOK.isConnected)return popraw();const r=FOK.closest('[data-rz]');if(!r)return;
 if((k==='lewo'||k==='prawo')&&FOK._boki)return FOK._boki(k==='prawo'?1:-1);
 if(k==='lewo'||k==='prawo'){const l=[...r.querySelectorAll('.f')].filter(widac),n=l[l.indexOf(FOK)+(k==='prawo'?1:-1)];if(n)fok(n);return}
 const siatka=+r.dataset.kol;if(siatka){const l=[...r.querySelectorAll('.f')],n=l[l.indexOf(FOK)+(k==='dol'?siatka:-siatka)];if(n)return fok(n)}
 const l=rzedy(warstwa()),n=l[l.indexOf(r)+(k==='dol'?1:-1)];if(n)fok(wRzedzie(n))}
const guzik=(t,i,f,c)=>{const b=el('button',{cls:'f p '+(c||'')},i?ik(i):null,el('span',{},t));b._klik=f;return b};
const rzad=(...l)=>el('div',{cls:'rz','data-rz':''},...l);
document.addEventListener('mousemove',e=>{const f=e.target.closest&&e.target.closest('.f');if(f&&f!==FOK&&warstwa().contains(f)){if(FOK)FOK.classList.remove('on');FOK=f;f.classList.add('on');if(f._wybor)f._wybor()}});
document.addEventListener('click',e=>{const f=e.target.closest&&e.target.closest('.f');if(f&&f._klik)f._klik();else if(ODT.id&&!okna().length)ODT.widac()?ODT.schowaj():ODT.pokaz()});

const KLAW={37:'lewo',38:'gora',39:'prawo',40:'dol',13:'ok',10009:'wstecz',27:'wstecz',8:'wstecz',415:'graj',19:'pauza',10252:'grajpauza',32:'grajpauza',413:'stop',417:'przod',412:'tyl',10233:'nast',10232:'pop',10221:'napisy',10182:'wyjdz'};
/** Bez animacji, gdy tak wybrano albo gdy telewizor sam nie nadąża: w co najmniej 8 z 12 ostatnich ruchów mniej niż 30 klatek na sekundę. */
const Plynnosc={l:[],trwa:false,wolny:ls.daj('wolny',false),
 ustaw(){document.documentElement.classList.toggle('lekko',UST.ruch==='nie'||UST.ruch==='auto'&&this.wolny)},
 zmierz(){if(this.trwa||this.wolny||UST.ruch!=='auto')return;this.trwa=true;const t=performance.now();let n=0;const f=()=>{n++;const d=performance.now()-t;if(d<300)return requestAnimationFrame(f);this.trwa=false;if(document.hidden||ODT.id)return;this.l.push(d/n);if(this.l.length>12)this.l.shift();if(this.l.length===12&&this.l.filter(x=>x>33).length>=8){this.wolny=true;ls.zap('wolny',true);log('menu bez animacji, klatka co '+Math.round(this.l.reduce((a,b)=>a+b)/12)+' ms');this.ustaw()}};requestAnimationFrame(f)}};
let wcis=null,dlugo=0;
function klawisz(e){const k=KLAW[e.keyCode],w=okna().length?okna()[okna().length-1]:null;if(!k){if(w&&w._cyfra&&e.keyCode>=48&&e.keyCode<58){w._cyfra(String(e.keyCode-48));e.preventDefault()}return}e.preventDefault();
 if(k==='wyjdz')return zamknijApke();
 if(k!=='ok'){clearTimeout(dlugo);wcis=null}
 if(!w&&ODT.id&&ODT.klawisz(k,e.repeat))return;
 if(k==='wstecz'){if(e.repeat)return;if(w)return w._zamknij(true);if(ODT.id)return ODT.zamknij();const e_=EKR[EKR.length-1];if(e_&&e_.wstecz&&e_.wstecz())return;return cofnij()}
 if(k==='ok'){if(e.repeat||wcis)return;wcis=FOK;const f=FOK;if(f&&f._dlugo)dlugo=setTimeout(()=>{wcis=null;if(FOK===f)f._dlugo()},650);return}
 if(['lewo','prawo','gora','dol'].includes(k)){ostKlaw=Date.now();ruch(k);if(!ODT.id)Plynnosc.zmierz()}}
document.addEventListener('keydown',klawisz);
document.addEventListener('keyup',e=>{if(KLAW[e.keyCode]!=='ok')return;clearTimeout(dlugo);const f=wcis;wcis=null;if(f&&f===FOK&&f.isConnected&&f._klik)f._klik()});

// ---------- ekrany i okna ----------
function otworz(e){const s=EKR[EKR.length-1];if(s){s.w._fok=FOK;s.ukryj&&s.ukryj();s.w.classList.remove('gora')}EKR.push(e);$('ekrany').append(e.w);e.w.classList.add('gora');e.pokaz&&e.pokaz();popraw()}
function cofnij(){if(EKR.length<2)return menu('Zamknąć Komado?',[{t:'Zostań'},{t:'Zamknij',f:zamknijApke}]);const e=EKR.pop();e.ukryj&&e.ukryj();e.w.remove();wroc()}
function wroc(){const s=EKR[EKR.length-1];s.w.classList.add('gora');s.pokaz&&s.pokaz();const f=s.w._fok;if(f&&f.isConnected)fok(f,true);else popraw()}
function odNowa(e){while(EKR.length){const s=EKR.pop();s.ukryj&&s.ukryj();s.w.remove()}otworz(e)}
function zamknijApke(){if(ODT.id)ODT.zamknij();Promise.race([Miejsca.wyslij(),new Promise(r=>setTimeout(r,800))]).finally(()=>mus(()=>TZ.application.getCurrentApplication().exit()))}
/** l: {t, i:ikona, na:zaznaczone, f, zostaw}. Zwraca funkcję zamykającą. */
function menu(tytul,l,uwaga,poZamknieciu){const lista=el('div',{cls:'l'}),o=el('div',{},el('div',{cls:'okno'},el('h2',{},tytul),uwaga?el('p',{},uwaga):null,lista)),skad=FOK;let jest=true;
 o._zamknij=wst=>{if(!jest)return;jest=false;o.remove();if(skad&&skad.isConnected&&warstwa().contains(skad)&&widac(skad))fok(skad,true);else popraw();if(poZamknieciu)poZamknieciu(wst)};
 for(const x of l){const b=el('button',{cls:'f x'},x.na?ik('ok'):x.i?ik(x.i):null,el('span',{},x.t));if(x.na)b.setAttribute('data-start','');b._klik=()=>{if(!x.zostaw)o._zamknij(false);if(x.f)x.f()};lista.append(el('div',{'data-rz':''},b))}
 $('okna').append(o);popraw();return o._zamknij}
const komunikat=(t,u)=>menu(t,[{t:'OK'}],u);
function dymek(t,ms){const d=$('dymek');d.textContent=t;d.hidden=false;clearTimeout(dymek.t);dymek.t=setTimeout(()=>{d.hidden=true},ms||4000)}
/** Kadr zmienia się dopiero, gdy pilot się zatrzyma: rozkodowanie i przenikanie dużego obrazu spowalnia ruch po półkach. */
let tloT=0,tloU='',ostKlaw=0;function tlo(u){u=obraz(u||'');if(u===tloU)return;tloU=u;clearTimeout(tloT);tloT=setTimeout(()=>{const[a,b]=$('tlo').children,nowe=a.classList.contains('jest')?b:a,stare=nowe===a?b:a;if(!u)return stare.classList.remove('jest');const i=new Image();const poka=()=>{if(tloU!==u)return;nowe.style.backgroundImage=`url("${u}")`;nowe.classList.add('jest');stare.classList.remove('jest')};i.src=u;i.decode().then(poka,()=>{})},Math.max(160,ostKlaw+450-Date.now()))}

/** Kafle na półce odświeżamy na miejscu, żeby podświetlenie nie skakało. */
function kafel(x,cls){const o=el('div',{cls:'o'}),n=el('div',{cls:'n'}),d=el('div',{cls:'d'}),k=el('div',{cls:'f k '+(cls||'')},o,n,d);k._ust=y=>{k._klik=y.klik;k._dlugo=y.dlugo;k._wybor=y.wybor;const s=JSON.stringify([y.n,y.d,y.img,y.c,y.z,y.nie,y.zam,y.zazn]);if(k._s===s)return;k._s=s;k.classList.toggle('nie',!!y.nie);n.textContent=y.n;d.textContent=y.d||'';o.replaceChildren(y.zam||y.n);if(y.img){const i=el('img',{loading:'lazy',alt:''});i.onerror=()=>i.remove();i.src=obraz(y.img);o.append(i)}if(y.c>0)o.append(el('div',{cls:'c'},el('i',{st:`width:${Math.min(100,y.c*100)}%`})));if(y.z)o.append(el('span',{cls:'z'},ik(y.z)));k.classList.toggle('tak',!!y.zazn);if(y.zazn!==undefined)o.append(el('span',{cls:'zw'},y.zazn?'✓':''))};k._ust(x);return k}
function kafle(pas,l,cls){const stare=new Map([...pas.children].map(k=>[k._id,k])),nowe=l.map(x=>{let k=stare.get(x.id);if(k)k._ust(x);else k=kafel(x,cls);k._id=x.id;return k});if(nowe.length!==pas.children.length||nowe.some((k,i)=>pas.children[i]!==k))pas.replaceChildren(...nowe)}

// ---------- miejsce w filmie: najpierw na telewizorze, a na komputer, gdy jest połączenie ----------
const Miejsca={d:ls.daj('miejsca',{}),teraz:null,
 zapisz(id,pos,dur,koniec){if(!(dur>0)||pos<0)return;const end=koniec||pos>dur*.93,st=this.d[id];this.d[id]={pos:end?0:pos,dur,at:Date.now(),end,done:end||!!(st&&st.done),sent:false,...(end&&this.doUsuniecia(id)?{kasuj:true}:{})};const l=Object.keys(this.d);if(l.length>400)for(const k of l.filter(k=>this.d[k].sent).sort((a,b)=>this.d[a].at-this.d[b].at).slice(0,100))delete this.d[k];ls.zap('miejsca',this.d)},
 nowsze(id,pc){const t=this.d[id];return t&&(!pc||!t.sent)?t:pc||{}},
 /** Ręczne „obejrzane” (on) albo cofnięcie. Bez połączenia czeka jak każde inne miejsce; [gr] trzyma razem to, co oznaczono naraz. */
 oznacz(l,on){const gr=Date.now();l.forEach((f,i)=>{const st=this.d[f.id]||{};this.d[f.id]={pos:0,dur:st.dur||(f.watch&&f.watch.dur)||(f.minutes||0)*60||f.dur||0,at:gr+i,end:on,done:on,sent:false,gr,...(on&&this.doUsuniecia(f.id)?{kasuj:true}:{})}});ls.zap('miejsca',this.d);return this.wyslij()},
 async slij(l){const[id,x]=l[0],ago=(Date.now()-x.at)/1000,jedno=(id,x)=>pyt('/api/miejsce',null,{id,pos:x.end?x.dur||60:x.pos,dur:x.dur||60,end:x.end,ago},6000);if(!x.gr)return jedno(id,x);
  try{await pyt('/tv/obejrzane',null,{ids:l.map(y=>y[0]),on:x.end,ago},15000)}catch(e){if(e.kod!==404)throw e;/* starsze Komado na komputerze */if(!x.end)return dymek('Żeby cofać oznaczenie, zaktualizuj Komado na komputerze.',7000);for(const[i,y]of l)await jedno(i,y)}},
 wyslij(){if(this.teraz)return this.teraz;return this.teraz=(async()=>{for(;;){const n=Object.entries(this.d).filter(([,x])=>!x.sent).sort((a,b)=>a[1].at-b[1].at);if(!n.length)return;const l=n[0][1].gr?n.filter(y=>y[1].gr===n[0][1].gr):[n[0]],at=l.map(y=>y[1].at);let nieZna=false;
   try{await this.slij(l)}catch(e){if(e.kod!==400)return;nieZna=true}l.forEach(([id],i)=>{const x=this.d[id];if(x&&x.at===at[i]){x.sent=true;if(nieZna)delete x.kasuj}});ls.zap('miejsca',this.d)}})().finally(()=>{this.teraz=null;this.sprzatnij()})},
 /** Tylko odcinki pobrane na telewizor. O usunięciu decyduje chwila obejrzenia, więc odcinek obejrzany wcześniej i pobrany znowu zostaje. */
 doUsuniecia(id){const p=Pobrane.daj(id);return UST.usuwaj&&!!p&&p.stan==='gotowe'&&p.film.kind==='series'},
 /** Usuwa z telewizora obejrzane kopie, dopiero gdy komputer zapisał obejrzenie i odcinek już nie gra. Plików na komputerze nie dotyka. */
 sprzatnij(){const l=[];clearTimeout(this.t);for(const id in this.d){const x=this.d[id];if(!x.kasuj||!x.sent)continue;if(id===ODT.id){this.t=setTimeout(()=>this.sprzatnij(),3000);continue}delete x.kasuj;if(this.doUsuniecia(id))l.push(Pobrane.daj(id))}if(!l.length)return;ls.zap('miejsca',this.d);const b=l.reduce((s,p)=>s+(p.jest||0),0);log('usunięte po obejrzeniu: '+l.map(p=>p.id).join(', '));Pobrane.usunWiele(l);if(!ODT.id)dymek(`Usunięte z telewizora po obejrzeniu: ${l.length===1?podpis(l[0].film):odcinki(l.length)}${b?' ('+gb(b)+')':''}.`,6000)}};
/** Pozycja menu przy filmie, odcinku albo sezonie. */
const oznaczanie=(l,co,on,potem)=>({t:`Oznacz ${co} jako ${on?'':'nie'}obejrzan${/^odcinki/.test(co)?'e':'y'}`,i:on?'ok':'',f:()=>{const w=Miejsca.oznacz(l,on);dymek(on?'Oznaczone jako obejrzane.':'Oznaczone jako nieobejrzane.');if(potem)potem(w)}});

// ---------- pliki na telewizorze ----------
const FS=()=>TZ&&TZ.filesystem;
const Pliki={
 pisz(p,t){return mus(()=>{const f=FS().openFile(p,'w');f.writeString(t);f.close();return true},false)},
 czytaj(p){return mus(()=>{const f=FS().openFile(p,'r'),t=f.readString();f.close();return t},'')},
 jest(p){return mus(()=>FS().pathExists(p),false)},
 usun(p){return new Promise(r=>{if(!p||!this.jest(p))return r();mus(()=>FS().deleteFile(p,r,r),r())})},
 uri(p){return /^file:/.test(p)?p:mus(()=>FS().toURI(p),p)},
 dyski(){return new Promise(ok=>{const wyn=[{kat:'wgt-private',nazwa:'Pamięć telewizora',wolne:-1}];const t=setTimeout(()=>ok(wyn),4000),koniec=()=>{clearTimeout(t);ok(wyn)};
  const rozm=()=>{try{TZ.systeminfo.getPropertyValue('STORAGE',s=>{const u=[...s.units],w=u.filter(x=>!x.isRemovable&&x.type==='INTERNAL'),z=u.filter(x=>x.isRemovable||x.type!=='INTERNAL');const wpisz=(d,u)=>{if(d&&u&&u.availableCapacity>=0){d.wolne=u.availableCapacity;d.razem=u.capacity>=u.availableCapacity?u.capacity:0}};wpisz(wyn[0],w.sort((a,b)=>b.availableCapacity-a.availableCapacity)[0]);wyn.slice(1).forEach((d,i)=>wpisz(d,z[i]));koniec()},e=>{log('pojemnosc: '+e.name);koniec()})}catch(e){log('pojemnosc: '+e.name);koniec()}};
  try{FS().listStorages(l=>{for(const s of l)if(/^removable/.test(s.label)&&s.state==='MOUNTED')wyn.push({kat:s.label+'/Komado',glowny:s.label,nazwa:'Dysk USB',wolne:-1});rozm()},()=>rozm())}catch(e){rozm()}})}};

/** Pobrane na telewizor. Stany: czeka, przygotowanie, pobiera, pauza, blad, gotowe. q: -1 oryginał, 0 obraz bez zmian z dźwiękiem AAC, reszta to wysokość obrazu. */
const Pobrane={l:ls.daj('pobrane',[]),sl:new Set,trwa:null,sprawdzone:0,
 /** Które napisy skopiować: w wybranym języku i domyślne, a do tego pełne angielskie i pełne w języku domyślnych, bo domyślne bywają same „Signs & Songs”. */
 doKopii(film){const moj=film.lang||'pl',gl=film.subs.find(x=>x.main),waga=x=>x.i[0]==='x'||x.lang===moj?0:!x.forced&&(!x.lang||x.main||x.lang==='en'||gl&&x.lang===gl.lang)?1:!x.lang||x.main?2:3;
  return film.subs.filter(x=>x.ok&&waga(x)<3).sort((a,b)=>waga(a)-waga(b)).slice(0,6)},
 /** Kopiuje napisy tekstowe na telewizor. -> {ścieżka: plik} */
 async napisyDo(p,film,l=this.doKopii(film)){const w={},nr=Date.now().toString(36);
  for(const x of l)try{const t=await tekst(adr('/tv/napisy',{id:p.id,s:x.i}),600000);if(t.includes('"koniec"')){const f='wgt-private/'+p.id+'-'+x.i+'-'+nr+'.txt';if(Pliki.pisz(f,t))w[x.i]=f}}catch(e){log('napisy do pobranego: '+e.message)}return w},
 /** Napisy na komputerze mogły się zmienić po pobraniu filmu: przybyło tłumaczenie albo poprawiono czasy. -> czy są nowe */
 async odswiez(p){if(p.sprawdza||!PC)return false;Object.defineProperty(p,'sprawdza',{value:true,configurable:true});try{const f=await pyt('/tv/film',{id:p.id},null,30000),zn=o=>JSON.stringify([o.size,o.subs]);if(zn(f)===zn(p.film)){if(JSON.stringify(f.delays)!==JSON.stringify(p.film.delays)){p.film.delays=f.delays;this.zmiana()}return await this.dokopiuj(p)}
   // odcinek pobrany na komputer od nowa może być innym wydaniem, a wtedy jego napisy nie pasują do starej kopii
   const w=o=>JSON.stringify([o.video,o.height,o.audio.map(x=>[x.lang,x.info])]);if(Math.abs(f.dur-p.film.dur)>2||w(f)!==w(p.film))return false;
   const n=await this.napisyDo(p,f),ma=Object.keys(n).length;if(!this.l.includes(p)||!ma&&f.subs.some(x=>x.ok)){for(const x of Object.values(n))await Pliki.usun(x);return false}
   const stare=Object.values(p.napisy||{});p.napisy=n;p.film={...p.film,subs:f.subs,delays:f.delays,lang:f.lang,size:f.size};this.zmiana();for(const x of stare)await Pliki.usun(x);log('nowe napisy do pobranego '+p.id);return true}catch(e){return false}finally{delete p.sprawdza}},
 /** Filmy pobrane starszą wersją aplikacji nie mają wszystkich napisów. Próbujemy raz na uruchomienie. -> czy coś doszło */
 async dokopiuj(p){const l=this.doKopii(p.film).filter(x=>!(p.napisy||{})[x.i]);if(!l.length||p.dokopiowane)return false;Object.defineProperty(p,'dokopiowane',{value:true,configurable:true});
  const n=await this.napisyDo(p,p.film,l);if(!Object.keys(n).length)return false;if(!this.l.includes(p)){for(const x of Object.values(n))await Pliki.usun(x);return false}p.napisy={...p.napisy,...n};this.zmiana();log('brakujące napisy do pobranego '+p.id);return true},
 async odswiezWszystkie(){if(Date.now()-this.sprawdzone<1800000)return;this.sprawdzone=Date.now();for(const p of[...this.l])if(p.stan==='gotowe'&&!ODT.id)await this.odswiez(p)},
 daj(id){return this.l.find(p=>p.id===id)},gotowy(id){const p=this.daj(id);return p&&p.stan==='gotowe'&&this.jestPlik(p)?p:null},
 jestPlik(p){if(p._j===undefined||Date.now()-p._jt>5000){Object.defineProperties(p,{_j:{value:Pliki.jest(p.plik),configurable:true},_jt:{value:Date.now(),configurable:true}})}return p._j},
 zmiana(cicho){if(!cicho)ls.zap('pobrane',this.l);for(const f of this.sl)f()},
 opis(p){return p.stan==='gotowe'?(this.jestPlik(p)?gb(p.jest||p.rozmiar)+(p.q>0?`, ${p.q}p`:''):'Dysk z tym plikiem nie jest podłączony'):p.stan==='pobiera'?`Pobieranie: ${gb(p.jest)} z ${gb(p.rozmiar)}`:p.stan==='przygotowanie'?`Komputer przygotowuje plik${p.pct?`: ${Math.round(p.pct)}%`:''}`:p.stan==='blad'?p.blad||'Nie udało się pobrać':p.stan==='pauza'?'Wstrzymane':'Czeka w kolejce'},
 proc(p){return p.stan==='przygotowanie'?p.pct||0:p.rozmiar?Math.min(100,(p.jest||0)/p.rozmiar*100):0},
 dodaj(film,q,dysk){if(this.daj(film.id))return;this.l.push({id:film.id,film,q,kat:dysk.kat,glowny:dysk.glowny||'',stan:'czeka',rozmiar:q<0?film.size:0,jest:0,plik:'',napisy:{}});this.zmiana();this.rusz()},
 usun(p){return this.usunWiele([p])},
 /** Najpierw wszystkie znikają z listy, żeby kolejka nie zaczęła pobierać czegoś, co też jest do usunięcia. */
 async usunWiele(l){for(const p of l)if(this.trwa===p){p.stop=true;if(p.nr!==undefined)mus(()=>TZ.download.cancel(p.nr))}this.l=this.l.filter(x=>!l.includes(x));this.zmiana();
  for(const p of l){for(const f of[p.plik,...Object.values(p.napisy||{}),p.plakat,p.kadr])await Pliki.usun(f);if(p.przyg)pyt('/api/przygotowany/usun',null,{id:p.przyg}).catch(()=>{})}this.zmiana()},
 wstrzymaj(p){const byl=p.stan;p.stan='pauza';if(this.trwa===p&&byl==='pobiera'){mus(()=>TZ.download.pause(p.nr))}this.zmiana()},
 wznow(p){p.blad='';if(this.trwa===p&&p.nr!==undefined){p.stan='pobiera';try{TZ.download.resume(p.nr)}catch(e){p.stan='czeka'}}else p.stan='czeka';this.zmiana();this.rusz()},
 start(){for(const p of this.l){delete p.stop;delete p.nr;if(['pobiera','przygotowanie'].includes(p.stan))p.stan='czeka'}this.rusz()},
 async rusz(){if(this.trwa||!PC)return;const p=this.l.find(x=>x.stan==='czeka');if(!p)return;this.trwa=p;try{await this.pobierz(p);log('pobrano '+p.plik)}catch(e){if(!p.stop){if(e.message===BRAK&&p.stan!=='pauza'){p.stan='czeka';this.pauzaSieci=Date.now()}else if(p.stan!=='pauza'){p.stan='blad';p.blad=e.message}log('pobieranie: '+e.message)}}
  this.trwa=null;delete p.nr;this.zmiana();if(this.l.some(x=>x.stan==='czeka'))setTimeout(()=>this.rusz(),Date.now()-(this.pauzaSieci||0)<5000?30000:500)},
 plikiem(p,url,nazwa,postep){return new Promise((ok,zle)=>{let nr;const r=new TZ.DownloadRequest(url,p.kat,nazwa);nr=TZ.download.start(r,{onprogress:(i,a,b)=>postep&&postep(a,b),onpaused(){},oncanceled:()=>zle(new Error('Pobieranie anulowane.')),oncompleted:(i,sc)=>ok(sc),onfailed:(i,e)=>{log('download '+e.name+' '+e.message+' '+p.kat);zle(new Error(/Network|Timeout/i.test(e.name+e.message)?BRAK:'Telewizor przerwał pobieranie ('+(e.message||e.name)+'). Najczęściej znaczy to brak miejsca.'))}});if(postep)p.nr=nr})},
 async pobierz(p){if(!TZ||!TZ.download)throw Error('Ten telewizor nie pozwala aplikacjom pobierać plików.');await Pliki.usun(p.plik);p.plik='';p.jest=0;
  if(p.glowny&&!Pliki.jest(p.kat))await new Promise((ok,zle)=>{try{FS().createDirectory(p.kat,true,ok,e=>zle(new Error('Telewizor nie pozwala zapisywać na tym dysku USB. Wybierz pamięć telewizora.')))}catch(e){zle(new Error('Telewizor nie pozwala zapisywać na tym dysku USB. Wybierz pamięć telewizora.'))}});
  let url;if(p.q>=0){p.stan='przygotowanie';this.zmiana();p.przyg=(await pyt('/api/przygotuj',null,{id:p.id,q:p.q,audio:p.audio===undefined?-1:p.audio})).ready;for(;;){const x=await pyt('/api/przygotowany',{id:p.przyg});if(p.stop||p.stan==='pauza')throw Error('stop');if(x.state==='blad')throw Error(x.error||'Komputer nie przygotował pliku.');if(x.state==='gotowe'){p.rozmiar=x.size;break}p.pct=x.pct||0;this.zmiana(true);await new Promise(r=>setTimeout(r,2000))}url=adr('/przygotowany',{id:p.przyg})}
  else{p.rozmiar=p.film.size;url=adr('/plik',{id:p.id})}
  if(p.stop)throw Error('stop');p.stan='pobiera';this.zmiana();let ost=0;
  const nazwa=p.id+(p.q>=0?'.mp4':p.film.ext);p.plik=await this.plikiem(p,url,nazwa,(a,b)=>{p.jest=a;if(b>0)p.rozmiar=b;if(Date.now()-ost>900){ost=Date.now();this.zmiana(true)}});
  if(p.stop){await Pliki.usun(p.plik);throw Error('stop')}p.jest=p.rozmiar;
  p.napisy=await this.napisyDo(p,p.film);
  p.seg=await pyt('/api/segmenty',{id:p.id}).catch(()=>null);const sam={...p,kat:'wgt-private'};
  for(const[k,u]of[['plakat',p.film.poster],['kadr',p.film.background]])if(u)p[k]=await this.plikiem(sam,obraz(u),p.id+'-'+k+'.jpg').catch(()=>'');
  p.stan='gotowe';if(p.przyg)pyt('/api/przygotowany/usun',null,{id:p.przyg}).catch(()=>{})}};
const tekst=(url,ms)=>new Promise((ok,zle)=>{const x=new XMLHttpRequest();x.open('GET',url);x.timeout=ms;x.onload=()=>x.status===200?ok(x.responseText):zle(new Error('błąd '+x.status));x.onerror=x.ontimeout=()=>zle(new Error(BRAK));x.send()});
const plikow=n=>n+(n===1?' plik':n%10>1&&n%10<5&&(n%100<12||n%100>14)?' pliki':' plików');
/** Ile miejsca zajmują filmy z Komado na danym dysku. */
const zKomado=d=>Pobrane.l.filter(p=>p.kat===d.kat&&(p.plik||p.stan==='pobiera'||p.nr!==undefined)).reduce((s,p)=>s+(p.jest||0),0);
const wolneZ=d=>d.wolne<0?'telewizor nie podał wolnego miejsca':`wolne ${gb(d.wolne)}${d.razem?' z '+gb(d.razem):''}`;
function pamiec(d){const k=zKomado(d),pr=x=>`width:${Math.max(0,Math.min(100,x/d.razem*100))}%`;
 return el('div',{cls:'pam'},el('b',{},d.nazwa),d.razem?el('div',{cls:'pa'},el('i',{cls:'ko',st:pr(k)}),el('i',{cls:'in',st:pr(d.razem-d.wolne-k)})):null,el('div',{cls:'dim'},wolneZ(d).replace(/^./,c=>c.toUpperCase()),d.razem&&d.razem-d.wolne-k>5e7?`  ·  inne aplikacje i system ${gb(d.razem-d.wolne-k)}`:'',k?el('span',{cls:'ile'},`  ·  filmy z Komado ${gb(k)}`):'  ·  nie ma tu jeszcze filmów z Komado'))}
const obrazPob=(p,k)=>p[k]?Pliki.uri(p[k]):p.film[k==='kadr'?'background':'poster'];

// ---------- łączenie z komputerem ----------
function Laczenie(){let nr=0,dziala=false;const t=el('h1',{}),k=el('div',{cls:'kod',hidden:true}),o=el('p',{}),g=el('div',{cls:'rz','data-rz':'',st:'justify-content:center'});
 const guziki=(...l)=>{g.replaceChildren(...l.map(([a,f,c])=>guzik(a,'',f,c)),...(Pobrane.l.length?[guzik('Pobrane na telewizor','pobierz',()=>otworz(ListaPobranych()))]:[]));popraw()};
 const mow=(a,b,kod)=>{t.textContent=a;o.textContent=b||'';k.hidden=!kod;k.textContent=kod||''};
 async function szukaj(){const ja=++nr;mow('Szukam komputera z Komado…','Na komputerze otwórz Komado → Ustawienia → „Komado na Samsunga” i kliknij „Włącz”.\nTelewizor i komputer muszą być w tej samej sieci domowej.');guziki(['Wpisz adres',wpisz]);
  const l=await szukajPc(()=>ja!==nr);if(ja!==nr)return;if(!l.length)return void setTimeout(()=>{if(ja===nr)szukaj()},3000);if(l.length===1)return popros(l[0]);mow('Który komputer?','Komado działa na kilku komputerach.');guziki(...l.map(x=>[x.nazwa,()=>popros(x)]))}
 async function popros(x){const ja=++nr;const zle=u=>{if(ja===nr){mow('Nie udało się połączyć',u);guziki(['Spróbuj ponownie',szukaj,'gl'],['Wpisz adres',wpisz])}};
  try{const m=mus(()=>WA.productinfo.getRealModel(),'')||'';const r=await pytaj('http://'+x.host+'/api/paruj',{name:('Samsung '+m).trim()});if(ja!==nr)return;
   mow('Zezwól na połączenie na komputerze',`Komputer: ${x.nazwa}\nW Komado otwórz Ustawienia → „Komado na Samsunga”, sprawdź, czy kod jest taki sam, i kliknij „Zezwól”.`,r.code);guziki(['Wpisz inny adres',wpisz]);
   for(;;){await new Promise(z=>setTimeout(z,1500));if(ja!==nr)return;const w=await pytaj('http://'+x.host+'/api/paruj?secret='+encodeURIComponent(r.secret));if(ja!==nr)return;
    if(w.state==='tak'){PC={host:x.host,id:x.id,nazwa:x.nazwa,token:w.token};ls.zap('komputer',PC);log('połączono, '+opisTv());odNowa(Glowna());sprawdzWersje(true);return}
    if(w.state==='nie')return zle('Połączenie zostało odrzucone na komputerze.');if(w.state!=='czeka')return zle('Nikt nie zezwolił na połączenie przez 5 minut.')}}
  catch(e){zle(e instanceof Odmowa?e.message:'Komputer przestał odpowiadać.')}}
 function wpisz(){let a=(mojIp().match(/^\d+\.\d+\.\d+\./)||[''])[0];const p=el('div',{cls:'adr'}),rys=()=>{p.textContent=a||'np. 192.168.1.20'},dod=c=>{if(a.length<21)a+=c;rys()};rys();
  const o=el('div',{},el('div',{cls:'okno'},el('h2',{},'Adres komputera'),el('p',{},'Znajdziesz go na komputerze w Ustawieniach, w „Komado na Samsunga”.'),p,el('div',{cls:'klaw','data-rz':'','data-kol':'3'},...['1','2','3','4','5','6','7','8','9','.','0'].map(c=>guzik(c,'',()=>dod(c))),guzik('⌫','',()=>{a=a.slice(0,-1);rys()})),el('div',{cls:'rz','data-rz':'',st:'margin-top:22px'},guzik('Połącz','',gotowe,'gl'),guzik('Anuluj','',()=>o._zamknij()))));
  o._cyfra=dod;o._zamknij=()=>{o.remove();popraw()};$('okna').append(o);popraw();
  async function gotowe(){o._zamknij();const h=a.includes(':')?a:a+':'+PORTY[0],ja=++nr;mow(`Łączę się z ${a}…`);try{const x=await hej(h,6000);if(ja===nr)popros(x)}catch(e){if(ja===nr){mow('Pod tym adresem nie ma Komado','Jeśli adres jest dobry, telewizor może blokować zapora Windows. Na komputerze, w „Komado na Samsunga”, kliknij „Odblokuj w zaporze”.');guziki(['Wpisz adres',wpisz],['Szukaj',szukaj])}}}}
 return{w:el('div',{cls:'ekran lacz'},t,k,o,g),pokaz(){if(!dziala){dziala=true;tlo('');szukaj()}},ukryj(){dziala=false;nr++}}}

// ---------- biblioteka ----------
const opisTv=()=>[mus(()=>WA.productinfo.getRealModel(),''),'Tizen '+mus(()=>TZ.systeminfo.getCapability('http://tizen.org/feature/platform.version'),'?'),'aplikacja '+WERSJA,'kod '+(K.numer||'?')+' ('+(K.skad||'?')+')','powłoka '+(K.powloka||'?'),...(K.uwagi||[])].filter(Boolean).join(', ');
function Glowna(){let d=ls.daj('biblioteka',null),jest=null,dziala=false,t0=0,t1=0,wyb='';const opisy={};
 const st=el('span',{cls:'st'}),zg=el('span',{cls:'zeg'}),h=el('h1',{}),me=el('div',{cls:'me'}),tr=el('div',{cls:'tr'}),pol=el('div',{cls:'polki'}),bp=guzik('Pobrane','pobierz',()=>otworz(ListaPobranych()),'m'),bk=guzik('Komputer','komp',oKomputerze,'m'),bu=guzik('Ustawienia','jakosc',()=>otworz(Ustawienia()),'m');
 const w=el('div',{cls:'ekran'},el('div',{cls:'pas0','data-rz':''},el('b',{},'Komado'),st,bp,bk,bu,zg),el('div',{cls:'op'},h,me,tr),pol);
 async function wczytaj(){clearTimeout(t1);let o;try{Miejsca.wyslij();o=await pyt('/api/biblioteka',null,null,20000)}catch(e){
   if(e.kod===401){PC=null;ls.usun('komputer');if(dziala){odNowa(Laczenie())}return}jest=false;if(dziala){rysuj();t1=setTimeout(wczytaj,10000)}if(await odszukaj()&&dziala)wczytaj();return}
  jest=true;const s=JSON.stringify(o);if(s!==JSON.stringify(d)){d=o;for(const k in opisy)delete opisy[k];ls.zap('biblioteka',o)}Pobrane.rusz();Pobrane.odswiezWszystkie();if(!dziala)return;rysuj();t1=setTimeout(wczytaj,o.busy?5000:60000);sprawdzWersje()}
 const wybierz=(x,pod)=>{const n=x.key+'|'+pod;if(wyb===n)return;wyb=n;h.textContent=x.name;const p=o=>{me.textContent=pod||krotko(o);tr.textContent=o.description||'';tlo(o.background)};p(opisy[x.key]||x);if(!opisy[x.key])setTimeout(()=>{if(wyb===n&&jest)pyt('/api/pozycja',{key:x.key}).then(o=>{opisy[x.key]=o;if(wyb===n)p(o)},()=>{})},220)};
 function naGuziku(){const tw=Pobrane.trwa;bp.lastChild.textContent=tw&&tw.rozmiar&&tw.stan==='pobiera'?`Pobieranie ${Math.floor(Pobrane.proc(tw))}%`:'Pobrane';}
 function rysuj(){const o=jest===false?null:d,P=[],pl=(n,l)=>{if(l.length)P.push([n,l])},tyt=x=>()=>otworz(Tytul(x.key));
  if(o)pl('Oglądaj dalej',o.recent.map(x=>{const se=x.kind==='series';return{id:x.key,n:x.name,d:se?`S${x.season}, odc. ${x.episode}`:x.dur>0?`Zostało ${Math.max(1,Math.floor((x.dur-x.pos)/60))} min`:'',img:x.poster,c:x.dur>0?x.pos/x.dur:0,klik:se?tyt(x):()=>ODT.graj(x.id),dlugo:()=>menuDalej(x,se,tyt(x)),wybor:()=>wybierz(x,podpis(x))}}));
  const gr={};for(const p of Pobrane.l)if(p.stan==='gotowe')(gr[p.film.key]=gr[p.film.key]||[]).push(p);
  pl('Pobrane na telewizor',Object.values(gr).map(l=>{const x=l[0].film;return{id:x.key,n:x.name,d:x.kind==='series'?odcinki(l.length):gb(l[0].jest),img:obrazPob(l[0],'plakat'),z:'pobierz',klik:tyt(x),wybor:()=>wybierz({...x,background:obrazPob(l[0],'kadr')},'Na telewizorze, także bez komputera')}}));
  if(o){const kf=x=>({id:x.key,n:x.name,img:x.poster,klik:tyt(x),wybor:()=>wybierz(x,'')}),por=new Intl.Collator('pl').compare,ro=k=>o.items.filter(x=>x.kind===k).sort((a,b)=>por(a.name,b.name)).map(kf);
   if(o.items.length>12)pl('Ostatnio dodane',[...o.items].sort((a,b)=>(b.added||0)-(a.added||0)).slice(0,15).map(kf));pl('Filmy',ro('movie'));pl('Seriale',ro('series'))}
  const pusto=!pol.children.length,stare=new Map([...pol.children].map(x=>[x._n,x]));const nowe=P.map(([n,l])=>{let x=stare.get(n);if(!x){x=el('div',{cls:'polka'},el('h2',{},n),el('div',{cls:'kafle','data-rz':''}));x._n=n}kafle(x.lastChild,l);return x});if(nowe.length!==pol.children.length||nowe.some((x,i)=>pol.children[i]!==x))pol.replaceChildren(...nowe);
  st.textContent=jest===false?'Komputer jest wyłączony albo poza siecią':o&&o.busy?'Komputer przegląda bibliotekę…':'';
  naGuziku();
  if(!P.length){wyb='';tlo('');h.textContent=jest===false?'Brak połączenia z komputerem':d?'Biblioteka jest pusta':'Wczytuję bibliotekę…';me.textContent='';tr.textContent=jest===false?'Włącz komputer z Komado. Filmy pobrane na telewizor pokażą się tutaj i zagrają też bez niego.':d?'Tu pojawią się filmy i seriale, które pobierzesz w Komado na komputerze.':''}
  if(EKR[EKR.length-1]&&EKR[EKR.length-1].w===w){if(P.length&&pusto&&(!FOK||!FOK.isConnected||FOK===bp)&&!okna().length&&!ODT.id)fok(pol.querySelector('.f'),true);else popraw()}}
 const menuDalej=(x,se,otw)=>menu(x.name,[{t:se?'Wszystkie odcinki':'Szczegóły',i:'lista',f:otw},oznaczanie([x],se?`odcinek ${x.episode}`:'film',true,async w=>{await w;if(dziala)wczytaj()}),{t:'Usuń z „Oglądaj dalej”',f:()=>menu('Usunąć z „Oglądaj dalej”?',[{t:'Zostaw'},{t:'Usuń',f:()=>zDalej(x)}],'„'+x.name+'” zniknie z tej listy także na komputerze. Pliki zostają.')}]);
 /** Najpierw idą miejsca z telewizora: wysłane później dodałyby ten tytuł z powrotem. */
 async function zDalej(x){try{await Miejsca.wyslij();await pyt('/tv/zapomnij',null,{key:x.key})}catch(e){return komunikat('Nie udało się usunąć',e.message)}
  if(d){d={...d,recent:d.recent.filter(y=>y.key!==x.key)};ls.zap('biblioteka',d)}dymek('Usunięte z „Oglądaj dalej”.');if(dziala){rysuj();wczytaj()}}
 async function oKomputerze(){const dy=(await Pliki.dyski()).filter(x=>x.wolne>=0).map(x=>`${x.nazwa}: ${wolneZ(x)}`).join('\n');menu('Komputer',[{t:'Odśwież bibliotekę',f:wczytaj},{t:'Sprawdź nową wersję aplikacji',f:()=>sprawdzWersje(false,true)},{t:'Wyślij dziennik na komputer',f:async()=>{log(opisTv());await wyslijDz();dymek(DZ.length?BRAK:'Wysłane. Dziennik jest w Komado na komputerze.')}},{t:'Połącz z innym komputerem',f:()=>{PC=null;ls.usun('komputer');ls.usun('biblioteka');odNowa(Laczenie())}}],`${PC?PC.nazwa:''}: ${jest===false?'brak połączenia':'połączony'}\nWersja aplikacji: ${WERSJA}${dy?'\n'+dy:''}`)}
 /** Sam postęp pobierania zmienia tylko przycisk, bez przeglądania wszystkich półek. */
 let pobS='';const z=()=>{const s=Pobrane.l.map(p=>p.id+p.stan+(p.stan==='gotowe'?p.jest:'')).join();if(s===pobS)return naGuziku();pobS=s;rysuj()};
 return{w,pokaz(){if(dziala)return;dziala=true;Pobrane.sl.add(z);wyb='';const c=()=>{zg.textContent=godz(new Date)};c();t0=setInterval(c,5000);rysuj();if(FOK&&FOK._wybor)FOK._wybor();wczytaj();Styl.wczytaj()},ukryj(){dziala=false;Pobrane.sl.delete(z);clearInterval(t0);clearTimeout(t1)}}}

/** Nowy kod pobierze powłoka, więc wystarczy uruchomić aplikację ponownie. Nie przerywamy filmu ani pobierania. */
let wersjaT=0;
async function sprawdzWersje(odRazu,reczne){if(!reczne&&!odRazu&&Date.now()-wersjaT<300000)return;wersjaT=Date.now();
 const l=(await Promise.all([ADRES+'wersja.json?t='+Date.now(),PC&&'http://'+PC.host+'/tv/wersja'].filter(Boolean).map(u=>pytaj(u,null,6000).catch(e=>{if(reczne)log('wersja: '+u.slice(0,40)+' '+(e.kod||e.message));return null})))).filter(v=>v&&v.numer).sort((a,b)=>b.numer-a.numer),v=l[0];
 if(!v){if(reczne)komunikat('Nie mogę sprawdzić wersji','Telewizor nie ma teraz połączenia ani z internetem, ani z komputerem.');return}
 if(v.numer<=(K.numer||0)){if(reczne)dymek(`Masz najnowszą wersję (${WERSJA}).`);return}
 if((v.powloka||1)>(K.powloka||0)){if(reczne||ls.daj('powloka',0)!==v.powloka&&!ODT.id&&!okna().length){ls.zap('powloka',v.powloka);komunikat('Potrzebna ponowna instalacja','Ta zmiana wymaga jednorazowego wgrania nowego pliku Komado.wgt z komputera, tak jak za pierwszym razem. Do tego czasu aplikacja działa po staremu.')}return}
 if(ls.daj('zly',0)===v.numer){if(reczne)komunikat('Nowa wersja się nie uruchomiła','Telewizor wrócił do poprzedniej. Wyślij dziennik na komputer i zgłoś to.');return}
 if(ODT.id||okna().length||Pobrane.trwa&&!reczne)return;dymek('Uruchamiam nową wersję Komado…');log('nowa wersja '+v.numer);await wyslijDz();setTimeout(()=>{if(!ODT.id)location.reload()},1200)}

// ---------- film albo serial ----------
/** „Zaznacz odcinki” włącza zaznaczanie (zn): OK zaznacza kolejne odcinki, a przyciski nad nimi działają na wszystkie naraz. */
function Tytul(klucz){let zn=null,d=null,jest=false,pliki=[],sezon=null,dziala=false,raz=true,pyt1=false,t1=0;const mini={};
 const h=el('h1',{}),me=el('div',{cls:'me'}),tr=el('div',{cls:'tr'}),gu=el('div',{cls:'rz','data-rz':''}),se=el('div',{cls:'rz s','data-rz':''}),pas=el('div',{cls:'kafle','data-rz':''}),pod=el('div',{cls:'pod'});
 const w=el('div',{cls:'ekran tyt'},el('div',{cls:'op'},h,me,tr),gu,se,pas,pod);
 const gdzie=f=>Miejsca.nowsze(f.id,f.watch),wznow=f=>gdzie(f).pos>5?'Wznów od '+zegar(gdzie(f).pos):'Oglądaj',dost=f=>!!Pobrane.gotowy(f.id)||jest&&f.there!==false;
 const graj=f=>dost(f)?ODT.graj(f.id):komunikat('Tego filmu nie da się teraz włączyć',jest?'Dysk z tym filmem jest odłączony od komputera.':BRAK);
 const pobierz=f=>{const p=Pobrane.daj(f.id);p?menuPobranego(p):wyborPobierania([f],f.episode==null?(d||f).name:podpis(f),jest)};
 const znak=(l,co)=>{const on=!l.every(f=>gdzie(f).done);return oznaczanie(pliki.filter(f=>l.some(x=>(x.season||0)===(f.season||0)&&x.episode===f.episode)),co,on,async w=>{rysuj();await w;if(dziala)wczytaj()})};
 const menuPl=f=>{const p=Pobrane.daj(f.id),z=znak([f],'odcinek');if(p)return menuPobranego(p,z);menu((d||f).name+', '+podpis(f),[{t:'Pobierz na telewizor',i:'pobierz',f:()=>pobierz(f)},z])};
 function tryb(x){const skad=gu.contains(FOK);zn=x;rysuj();if(dziala&&skad&&!okna().length&&!pas.hidden)fok(wRzedzie(pas),true);gu._ost=null;gu._nr=0}
 const przelacz=f=>{zn.has(f.id)?zn.delete(f.id):zn.add(f.id);rysuj()};
 function usunZn(l){menu(`Usunąć z telewizora: ${odcinki(l.length)}?`,[{t:'Zostaw'},{t:'Usuń',f:()=>{tryb(null);Pobrane.usunWiele(l);dymek('Usunięte z telewizora: '+odcinki(l.length)+'.')}}],'Pliki na komputerze zostają bez zmian.')}
 /** Przyciski dla zaznaczonych odcinków. */
 function guzikiZn(o,tu){const l=tu.filter(f=>zn.has(f.id)),by=new Set,dp=l.filter(f=>!Pobrane.daj(f.id)&&f.there!==false&&!by.has(f.episode)&&by.add(f.episode)),na=l.map(f=>Pobrane.daj(f.id)).filter(Boolean),nic=()=>komunikat('Nic nie jest zaznaczone','Najedź na odcinek i naciśnij OK, żeby go zaznaczyć.'),ob=l.length?znak(l,'odcinki'):null;
  return[(dp.length||!l.length)&&{t:`Pobierz (${dp.length})`,i:'pobierz',gl:1,f:()=>dp.length?wyborPobierania(dp,`${o.name}, ${dp.length>1?odcinki(dp.length):podpis(dp[0])}`,jest,()=>tryb(null)):nic()},{t:ob?ob.t.replace('odcinki ',''):'Oznacz jako obejrzane',i:ob?ob.i:'ok',f:ob?()=>{tryb(null);ob.f()}:nic},na.length&&{t:`Usuń z telewizora (${na.length})`,f:()=>usunZn(na)},{t:l.length===tu.length?'Odznacz wszystko':'Zaznacz wszystko',f:()=>{zn=new Set(l.length===tu.length?[]:tu.map(f=>f.id));rysuj()}},{t:'Anuluj',f:()=>tryb(null)}].filter(Boolean)}
 const ustaw=(r,l)=>{const byl=[...r.children],nr=byl.indexOf(FOK),s=l.map(x=>x.t+(x.i||'')).join('|');if(r._s===s){byl.forEach((b,i)=>{b._klik=l[i].f});return}r._s=s;r._ost=null;r.replaceChildren(...l.map(x=>guzik(x.t,x.i,x.f,(r===se?'m ':'')+(x.gl?'gl':''))));if(nr>=0)fok(r.children[Math.min(nr,l.length-1)],true)};
 function nast(){let l=pliki.filter(f=>f.season>0);if(!l.length)l=pliki;const by=new Set;l=l.filter(f=>{const k=f.season+'x'+f.episode;return by.has(k)?false:by.add(k)});const o=l.filter(f=>gdzie(f).at>0).sort((a,b)=>gdzie(b).at-gdzie(a).at)[0];if(!o)return l.find(f=>!gdzie(f).done)||l[0];return gdzie(o).pos>5||!gdzie(o).done?o:l[l.indexOf(o)+1]||l[0]}
 function rysuj(){const moje=Pobrane.l.filter(p=>p.film.key===klucz),o=d||moje[0]&&moje[0].film;if(!o){me.textContent='Wczytuję…';return}const serial=o.kind==='series',zPc=d?d.files:[];
  pliki=[...(jest?zPc:[]),...moje.filter(p=>p.stan==='gotowe'&&(!jest||!zPc.some(f=>f.id===p.id))).map(p=>p.film)].sort((a,b)=>(a.season||0)-(b.season||0)||(a.episode||0)-(b.episode||0));if(!jest&&!pliki.length)pliki=zPc;
  h.textContent=o.name;tlo(jest||!moje[0]?o.background:obrazPob(moje[0],'kadr'));pod.hidden=!serial||!pliki.length;const opis=()=>{me.textContent=krotko(o);tr.textContent=o.description||''};
  if(!serial){opis();if(pliki.some(f=>gdzie(f).done))me.textContent+='   ·   obejrzany';se.hidden=pas.hidden=true;const kilka=pliki.length>1;ustaw(gu,[...pliki.flatMap(f=>{const p=Pobrane.daj(f.id);return[{t:wznow(f)+(kilka?`, ${f.quality||'nieznana jakość'}`:'')+(dost(f)?'':' (niedostępny)'),i:'graj',gl:!kilka||f===pliki[0],f:()=>graj(f)},{t:!p?'Pobierz na telewizor':p.stan==='gotowe'?'Na telewizorze':p.stan==='blad'?'Pobieranie nieudane':p.stan==='pobiera'&&p.rozmiar?`Pobieranie ${Math.floor(Pobrane.proc(p))}%`:p.stan==='pauza'?'Wstrzymane':'W kolejce',i:p&&p.stan==='gotowe'?'ok':'pobierz',f:()=>pobierz(f)}]}),...(pliki.length?[znak(pliki,'film')]:[])])}
  else{const nr=[...new Set(pliki.map(f=>f.season||0))],n=nast();if(sezon===null||!nr.includes(sezon))sezon=n?n.season||0:nr[0];const tu=pliki.filter(f=>(f.season||0)===sezon);if(zn){for(const id of zn)if(!tu.some(f=>f.id===id))zn.delete(id);if(!tu.length)zn=null}const by=new Set,dp=tu.filter(f=>!Pobrane.daj(f.id)&&f.there!==false&&!by.has(f.episode)&&by.add(f.episode));
   pod.textContent=zn?'OK zaznacza odcinek, strzałka w górę prowadzi do przycisków, Wstecz kończy zaznaczanie':'Przytrzymaj OK na odcinku, żeby go pobrać, usunąć z telewizora albo oznaczyć jako obejrzany. Kilka naraz: „Zaznacz odcinki”';
   ustaw(gu,zn?guzikiZn(o,tu):[n&&{t:`${wznow(n)}: ${n.season>0?`sezon ${n.season}, `:''}odcinek ${n.episode}`,i:'graj',gl:1,f:()=>graj(n)},jest&&dp.length&&{t:dp.length===tu.length?'Pobierz sezon':'Pobierz resztę',i:'pobierz',f:()=>wyborPobierania(dp,`${o.name}, ${sezon?'sezon '+sezon:'odcinki specjalne'}`,jest)},tu.length>1&&{t:'Zaznacz odcinki',i:'ok',f:()=>tryb(new Set)},jest&&tu.length&&znak(tu,sezon?'sezon':'odcinki specjalne')].filter(Boolean));
   // przy zaznaczaniu sezony znikają, a przyciski schodzą na ich miejsce, tuż nad odcinki
   if(zn&&!se.hidden){gu.style.paddingTop=30+se.offsetHeight+'px';se.hidden=true}else if(!zn){gu.style.paddingTop='';se.hidden=nr.length<2}ustaw(se,nr.length<2?[]:nr.map(s=>({t:s?'Sezon '+s:'Specjalne',i:s===sezon?'ok':'',f:()=>{sezon=s;pas._ost=null;pas._nr=0;rysuj();pas.scrollLeft=0}})));
   const pierw=!pas.children.length;pas.hidden=!tu.length;
   kafle(pas,tu.map(f=>{const p=Pobrane.daj(f.id),m=mini[f.season+'x'+f.episode]||p&&p.film.mini||{},g=gdzie(f),n=`${f.episode}. ${f.title||m.name||'Odcinek '+f.episode}`;return{id:f.id,n,d:[f.minutes>0?f.minutes+' min':'',g.done?'obejrzany':'',p?p.stan==='gotowe'?'na telewizorze':p.stan==='pobiera'?`pobieranie ${Math.floor(Pobrane.proc(p))}%`:p.stan==='blad'?'pobieranie nieudane':p.stan==='pauza'?'wstrzymane':'w kolejce':''].filter(Boolean).join('  ·  '),img:m.thumb||'',zam:String(f.episode),c:g.dur>0?(g.pos||0)/g.dur:0,z:p&&p.stan==='gotowe'?'pobierz':g.done?'ok':'',nie:!dost(f),zazn:zn?zn.has(f.id):undefined,klik:()=>zn?przelacz(f):graj(f),dlugo:()=>menuPl(f),wybor:()=>{me.textContent=n;tr.textContent=m.overview||o.description||''}}}),'od');
   if(pierw&&n&&tu.includes(n)){pas._nr=tu.indexOf(n);const k=pas.children[pas._nr];if(k)bezAnim(pas,()=>{pas.scrollLeft=k.offsetLeft-90})}
   if(!pas.contains(FOK))opis();else if(FOK._wybor)FOK._wybor()}
  if(raz&&gu.children.length&&EKR[EKR.length-1].w===w&&!okna().length){raz=false;fok(gu.children[0],true)}else if(EKR[EKR.length-1].w===w)popraw()}
 async function wczytaj(){clearTimeout(t1);try{await Promise.race([Miejsca.wyslij(),new Promise(r=>setTimeout(r,2000))]);d=await pyt('/api/pozycja',{key:klucz});jest=true}catch(e){jest=false;if(dziala){if(!e.kod)t1=setTimeout(wczytaj,10000);rysuj();if(e.kod&&!Pobrane.l.some(p=>p.film.key===klucz))me.textContent=e.message;else if(!d&&!Pobrane.l.some(p=>p.film.key===klucz))me.textContent=BRAK}return}
  if(dziala)rysuj();if(d.kind==='series'&&!pyt1){pyt1=true;pyt('/api/miniatury',{key:klucz},null,30000).then(l=>{for(const m of l)mini[m.season+'x'+m.episode]=m;if(dziala)rysuj()},()=>{pyt1=false})}}
 const z=()=>rysuj();
 return{w,wstecz(){if(!zn)return false;tryb(null);return true},pokaz(){if(dziala)return;dziala=true;Pobrane.sl.add(z);rysuj();wczytaj()},ukryj(){dziala=false;clearTimeout(t1);Pobrane.sl.delete(z)}}}

const glowny=f=>f.audio.find(a=>a.i===f.pref)||f.audio.find(a=>a.main)||f.audio[0];
async function wyborPobierania(pliki,nazwa,jest,potem){if(!jest)return komunikat('Nie da się teraz pobrać',BRAK);let anul=false;const zam=menu(nazwa,[{t:'Anuluj'}],'Sprawdzam plik…',()=>{anul=true});
 let f,r,dy;try{[f,r,dy]=await Promise.all([pyt('/tv/film',{id:pliki[0].id},null,60000),pyt('/api/rozmiary',{id:pliki[0].id},null,60000),Pliki.dyski()])}catch(e){if(!anul){zam();komunikat('Nie da się teraz pobrać',e.message)}return}if(anul)return;zam();
 const ile=pliki.length,cal=pliki.reduce((s,x)=>s+(x.size||0),0)||f.size,gl=glowny(f),zd=!gl||f.zna.dzwiek.includes(gl.i),W=[];
 if(f.zna.obraz&&zd)W.push(['Oryginał',-1,cal]);else if(f.zna.obraz&&'0'in r.sizes)W.push(['Oryginalny obraz, dźwięk AAC',0,cal]);for(const q of[1080,720,480]){const s=(r.sizes[q]||0)*ile;if(s>0&&(!W.length||s<cal))W.push([q+'p',q,s])}
 const wg=UST.pobieranie,bez=wg==='pytaj'||!W.length?null:wg<0?W[0]:W.find(v=>v[1]===wg)||W[0];
 const na=x=>{if(bez&&!(x.wolne>=0&&bez[2]>x.wolne))return dodajPob(pliki,f,bez[1],x,bez[0],potem);menu(nazwa,W.map(([n,q,s])=>({t:`${n}, ${q>0?'ok. ':''}${gb(s)}${x.wolne>=0&&s>x.wolne?'  (za mało miejsca)':''}`,f:()=>{if(x.wolne>=0&&s>x.wolne)return komunikat('Za mało miejsca',`Potrzeba ${gb(s)}, a na „${x.nazwa}” wolne jest ${gb(x.wolne)}. Wybierz mniejszą jakość, usuń coś z pobranych albo podłącz do telewizora dysk USB.`);dodajPob(pliki,f,q,x,'',potem)}})),`${x.nazwa}: ${wolneZ(x)}${zKomado(x)?', filmy z Komado '+gb(zKomado(x)):''}.`+(ile>1?` Odcinków: ${ile}.`:'')+(W.some(v=>v[1]>0)?' Wersje 1080p i mniejsze najpierw przygotuje komputer.':'')+' Pobieranie trwa, dopóki Komado jest otwarte na telewizorze.'+(bez?` Wybrana w Ustawieniach wersja (${bez[0]}) się nie zmieści.`:''))};
 if(!W.length)return komunikat('Nie da się pobrać','Komputer nie umie przygotować tego pliku dla telewizora.');dy.length===1?na(dy[0]):menu('Gdzie zapisać?',dy.map(x=>({t:x.nazwa+', '+wolneZ(x),f:()=>na(x)})))}
async function dodajPob(pliki,pierw,q,dysk,opis,potem){if(potem)potem();if(pliki.length>1)dymek(`Dodaję do pobierania: ${odcinki(pliki.length)}…`,60000);try{const poz=await pyt('/api/pozycja',{key:pierw.key}),mi=pierw.kind==='series'?await pyt('/api/miniatury',{key:pierw.key},null,30000).catch(()=>[]):[];for(const x of pliki){const f=x.id===pierw.id?pierw:await pyt('/tv/film',{id:x.id},null,60000);for(const k of['description','year','rating','genres'])f[k]=poz[k];f.minutes=x.minutes;f.quality=x.quality;f.mini=mi.find(m=>m.season===f.season&&m.episode===f.episode)||null;Pobrane.dodaj(f,q,dysk)}dymek(opis?`Dodane do pobierania: ${opis}. Jakość zmienisz w Ustawieniach.`:'Dodane do pobierania.')}catch(e){$('dymek').hidden=true;komunikat('Nie udało się zacząć pobierania',e.message)}}
function menuPobranego(p,znak){const l=[],g=p.stan==='gotowe';if(g&&Pobrane.gotowy(p.id))l.push({t:'Oglądaj',i:'graj',f:()=>ODT.graj(p.id)});if(['pobiera','czeka','przygotowanie'].includes(p.stan))l.push({t:'Wstrzymaj',i:'pauza',f:()=>Pobrane.wstrzymaj(p)});if(['pauza','blad'].includes(p.stan))l.push({t:p.stan==='blad'?'Spróbuj ponownie':'Wznów pobieranie',i:'pobierz',f:()=>Pobrane.wznow(p)});
 if(znak)l.push(znak);else if(g){const d=Miejsca.nowsze(p.id,p.film.watch).done;l.push(oznaczanie([p.film],p.film.kind==='series'?'odcinek':'film',!d))}
 l.push({t:g?'Usuń z telewizora':'Anuluj pobieranie',f:()=>g?menu('Usunąć z telewizora?',[{t:'Zostaw'},{t:'Usuń',f:()=>Pobrane.usun(p)}],'Plik na komputerze zostaje bez zmian.'):Pobrane.usun(p)});menu(p.film.name+(p.film.episode==null?'':', '+podpis(p.film)),l,Pobrane.opis(p))}
/** „Zaznacz” (albo przytrzymanie OK) włącza wybieranie: wtedy OK zaznacza pliki, a „Usuń zaznaczone” kasuje je naraz. */
function ListaPobranych(){let miT=0,miS='',miI=0,zn=null;const gu=el('div',{cls:'rz','data-rz':'',st:'margin-top:24px'}),mi=el('div',{cls:'pams'}),li=el('div',{cls:'wie'}),pu=el('p',{cls:'dim',st:'padding:20px 90px'},'Nic tu jeszcze nie ma. Wybierz film albo odcinek i „Pobierz na telewizor”, a obejrzysz go też przy wyłączonym komputerze.'),kol=['pobiera','przygotowanie','czeka','pauza','blad','gotowe'],w=el('div',{cls:'ekran'},el('div',{cls:'naz'},el('h1',{},'Pobrane na telewizor'),mi,gu),pu,li),b1=guzik('Zaznacz','ok',()=>zn?usunZn():tryb(new Set)),b2=guzik('Zaznacz wszystko','',()=>{zn=new Set(zn.size<Pobrane.l.length?Pobrane.l:[]);rysuj()}),b3=guzik('Anuluj','',()=>tryb(null));gu.append(b1,b2,b3);
 const pierwszy=()=>li.firstChild?li.firstChild.firstChild:b1;
 function tryb(x){zn=x;rysuj();if(!FOK||gu.contains(FOK))fok(zn||!li.firstChild?pierwszy():b1,true)}
 const klik=p=>{if(!zn)return menuPobranego(p);zn.has(p)?zn.delete(p):zn.add(p);rysuj()};
 function usunZn(){const l=Pobrane.l.filter(p=>zn.has(p)),n=l.length;if(!n)return komunikat('Nic nie jest zaznaczone','Najedź na film albo odcinek i naciśnij OK, żeby go zaznaczyć.');menu(`Usunąć z telewizora: ${plikow(n)}?`,[{t:'Zostaw'},{t:'Usuń',f:()=>{tryb(null);Pobrane.usunWiele(l);dymek('Usunięte z telewizora: '+plikow(n)+'.')}}],`${zwolni(l)}Pliki na komputerze zostają bez zmian.`)}
 const zwolni=l=>{const b=l.reduce((s,p)=>s+(p.jest||0),0);return b?`Zwolni się ${gb(b)}. `:''};
 function rysuj(){if(zn)for(const p of zn)if(!Pobrane.l.includes(p))zn.delete(p);if(!Pobrane.l.length)zn=null;gu.hidden=!Pobrane.l.length;if(gu.hidden&&gu.contains(FOK))fok(null);b2.hidden=b3.hidden=!zn;b1.firstChild.style.display=zn?'none':'';b1.lastChild.textContent=zn?`Usuń zaznaczone (${zn.size})`:'Zaznacz';b2.lastChild.textContent=zn&&zn.size===Pobrane.l.length?'Odznacz wszystko':'Zaznacz wszystko';li.classList.toggle('zn',!!zn);
  const l=[...Pobrane.l].sort((a,b)=>kol.indexOf(a.stan)-kol.indexOf(b.stan)||a.film.name.localeCompare(b.film.name,'pl')||(a.film.season||0)-(b.film.season||0)||(a.film.episode||0)-(b.film.episode||0)),st=new Map([...li.children].map(x=>[x._p,x]));
  const n=l.map(p=>{let x=st.get(p);if(!x){const b=el('button',{cls:'f w'},el('b',{},p.film.name+(p.film.episode==null?'':', '+podpis(p.film))),el('small',{}),el('div',{cls:'c'},el('i',{})));b._klik=()=>klik(p);b._dlugo=()=>{if(!zn)tryb(new Set([p]));else klik(p)};x=el('div',{'data-rz':''},b);x._p=p}const b=x.firstChild;b.classList.toggle('tak',!!zn&&zn.has(p));b.children[1].textContent=Pobrane.opis(p);b.children[2].hidden=p.stan==='gotowe';b.children[2].firstChild.style.width=Pobrane.proc(p)+'%';return x});
  if(n.length!==li.children.length||n.some((x,i)=>li.children[i]!==x)){const nr=[...li.children].findIndex(x=>x.contains(FOK));li.replaceChildren(...n);if(nr>=0&&!okna().length&&n.length&&!li.contains(FOK))fok(n[Math.min(nr,n.length-1)].firstChild,true)}pu.hidden=!!l.length}
 const miejsce=()=>{const s=Pobrane.l.map(p=>p.id+p.stan).join();if(s===miS&&Date.now()-miT<3000)return;miS=s;miT=Date.now();Pliki.dyski().then(l=>mi.replaceChildren(...l.map(pamiec)))};
 const z=()=>{rysuj();miejsce()};return{w,wstecz(){if(!zn)return false;tryb(null);return true},pokaz(){tlo('');Pobrane.sl.add(z);miT=0;z();if(!w._fok&&li.firstChild)fok(pierwszy(),true);clearInterval(miI);miI=setInterval(miejsce,5000)},ukryj(){Pobrane.sl.delete(z);clearInterval(miI)}}}

// ---------- ustawienia: dźwięk i styl napisów wspólne z komputerem, wielkość napisów i jakość pobierania tylko na telewizorze ----------
const LOOK={size:100,pos:6,color:'#ffffff',bg:'outline',font:'sans'};
const Styl={l:{...LOOK,...ls.daj('styl',{})},czeka:ls.daj('stylCzeka',0),jez:ls.daj('jezyki',null),stan:'',t:0,sl:new Set,
 zmiana(){ls.zap('styl',this.l);ls.zap('stylCzeka',this.czeka);ODT.styl();for(const f of this.sl)f()},
 ustaw(k,v){this.l[k]=v;this.czeka=Date.now();this.zmiana();clearTimeout(this.t);this.t=setTimeout(()=>this.wyslij(),700)},
 przyjmij(r){this.jez={langs:r.langs,audio:r.audio,names:r.names,busy:r.busy};ls.zap('jezyki',this.jez);this.stan='jest';if(r.look&&!this.czeka)this.l={...LOOK,...r.look};this.zmiana()},
 async wyslij(){const c=this.czeka;if(!c||!PC)return;try{const r=await pyt('/tv/ustawienia',null,{look:this.l});if(this.czeka===c)this.czeka=0;this.przyjmij(r)}catch(e){if(e.kod===400&&this.czeka===c)this.czeka=0;log('styl napisów: '+e.message)}},
 async wczytaj(){if(!PC)return;try{if(this.czeka)await this.wyslij();this.przyjmij(await pyt('/tv/ustawienia'))}catch(e){this.stan=e.kod===404?'stary':'brak';for(const f of this.sl)f()}},
 async jezyki(rodz,l){try{this.przyjmij(await pyt('/tv/ustawienia',null,{audio:{[rodz]:l}}))}catch(e){komunikat('Nie udało się zapisać',e.message)}},
 /** Wygląd napisów na elemencie; x zmniejsza wszystko na podglądzie. */
 na(e,x){const o=this.l,d=e.style,p=n=>(n*x).toFixed(2)+'px';d.fontSize=p(58*UST.wielkosc);d.color=o.color;d.fontFamily={serif:'Georgia,"Noto Serif",serif',mono:'"Droid Sans Mono",Consolas,monospace'}[o.font]||'inherit';d.fontWeight=o.font==='bold'?800:600;d.bottom=p(11+10.8*o.pos);
  const br=[[3,0],[-3,0],[0,3],[0,-3],[2,2],[-2,2],[2,-2],[-2,-2]].map(([a,b])=>`${p(a)} ${p(b)} ${p(2)} #000`);d.textShadow=o.bg==='outline'?[...br,`0 ${p(4)} ${p(12)} #000`].join():o.bg==='shadow'?`${p(3)} ${p(5)} ${p(9)} #000,0 0 ${p(17)} #000c`:'none';
  for(const s of e.querySelectorAll('.nl'))s.style.background=o.bg==='half'?'#0009':o.bg==='black'?'#000':'none'}};
const WYBORY={wielkosc:['Wielkość',[[.8,'małe'],[1,'zwykłe'],[1.25,'duże'],[1.5,'bardzo duże']]],color:['Kolor',[['#ffffff','biały'],['#ffe45c','żółty'],['#f5e6c8','kremowy'],['#c8c8c8','szary']]],bg:['Tło',[['outline','obrys liter'],['shadow','cień'],['half','półprzezroczyste'],['black','czarne'],['none','brak']]],font:['Czcionka',[['sans','zwykła'],['bold','pogrubiona'],['serif','szeryfowa'],['mono','maszynowa']]],pos:['Odległość od dołu',[[2,'mała'],[6,'zwykła'],[11,'większa'],[17,'duża'],[25,'bardzo duża']]]};
const wartosc=k=>k==='wielkosc'?UST.wielkosc:Styl.l[k],opisW=k=>(WYBORY[k][1].find(o=>o[0]===wartosc(k))||[0,k==='pos'?wartosc(k)+'%':'własny'])[1],ustawW=(k,v)=>{if(k!=='wielkosc')return Styl.ustaw(k,v);UST.wielkosc=v;zapUst();Styl.zmiana()};
const menuStylu=M=>M('Wygląd napisów',Object.entries(WYBORY).map(([k,[n,l]])=>({t:`${n}: ${opisW(k)}`,f:()=>M(n,l.map(([v,t])=>({t:t[0].toUpperCase()+t.slice(1),na:v===wartosc(k),f:()=>{ustawW(k,v);menuStylu(M)}})))})));
const POBIERANIE=[['pytaj','pytaj za każdym razem'],[-1,'oryginał'],[1080,'1080p'],[720,'720p'],[480,'480p']];
function Ustawienia(){const p=el('div',{},el('span',{cls:'nl'},'Tak będą wyglądać napisy')),li=el('div',{cls:'wie'}),info=el('p',{cls:'dim'}),w=el('div',{cls:'ekran'},el('div',{cls:'naz'},el('h1',{},'Ustawienia')),el('div',{cls:'ust'},li,el('div',{cls:'pog'},el('div',{cls:'pod_'},p),info))),W=[];
 const rzadU=(n,opis,klik,boki)=>{const o=el('small',{}),b=el('button',{cls:'f w'},el('b',{},n),o);b._klik=klik;if(boki)b._boki=boki;W.push(()=>{const t=opis();o.textContent=boki?`‹  ${t}  ›`:t});li.append(el('div',{'data-rz':''},b))};
 const nazwaJ=c=>{const j=Styl.jez;for(const l of Object.values(j.langs))for(const x of l)if(x.code===c)return x.name;return j.names[c]||c};
 const niema=()=>Styl.stan==='stary'?'Najpierw zainstaluj nową wersję Komado na komputerze.':BRAK;
 li.append(el('h2',{},'Język dźwięku'));
 for(const[k,n]of[['film','Filmy'],['serial','Seriale'],['anime','Anime']])rzadU(n,()=>{const a=Styl.jez&&Styl.jez.audio[k]||[];return Styl.jez?a.length?a.map(nazwaJ).join(', potem '):'jak w pliku':'…'},()=>{if(Styl.stan!=='jest')return komunikat('Nie da się teraz zmienić języka',niema());const j=Styl.jez,a=j.audio[k]||[],l=j.langs[k]||[];
   if(!l.length&&!a.length)return komunikat(n,j.busy?'Komputer sprawdza jeszcze pliki w bibliotece. Spróbuj za chwilę.':'W bibliotece nie ma jeszcze plików z podanym językiem dźwięku.');
   const poz=(i,bez)=>[...l.map(x=>x.code),...a.filter(c=>!l.some(x=>x.code===c))].filter(c=>c!==bez).map(c=>({c,t:nazwaJ(c),na:a[i]===c}));
   const drugi=c=>{const r=poz(1,c);if(r.length)menu(`${n}: drugi język`,[{t:'Brak',na:!a[1]||a[1]===c,f:()=>Styl.jezyki(k,[c])},...r.map(x=>({t:x.t,na:x.na,f:()=>Styl.jezyki(k,[c,x.c])}))],'Włączy się, gdy w pliku nie ma pierwszego.')};
   menu(`${n}: pierwszy język`,[{t:'Jak w pliku',na:!a[0],f:()=>Styl.jezyki(k,[])},...poz(0).map(x=>({t:x.t,na:x.na,f:()=>{Styl.jezyki(k,[x.c,...a.slice(1).filter(c=>c!==x.c)]);drugi(x.c)}}))],'Lista pokazuje tylko języki z Twojej biblioteki.')});
 li.append(el('h2',{},'Wygląd napisów'));
 for(const[k,[n,l]]of Object.entries(WYBORY)){const o=d=>{const i=l.findIndex(x=>x[0]===wartosc(k));ustawW(k,l[i<0?0:(i+d+l.length)%l.length][0])};rzadU(n,()=>opisW(k),()=>o(1),o)}
 li.append(el('h2',{},'Pobieranie na telewizor'));
 rzadU('Jakość',()=>(POBIERANIE.find(x=>x[0]===UST.pobieranie)||POBIERANIE[0])[1],()=>menu('Jakość pobierania',POBIERANIE.map(([v,t])=>({t:t[0].toUpperCase()+t.slice(1),na:UST.pobieranie===v,f:()=>{UST.pobieranie=v;zapUst();rys()}})),'Gdy film ma niższą jakość niż wybrana, pobierze się w swojej. Gdy zabraknie miejsca, Komado i tak zapyta.'));
 rzadU('Usuwaj obejrzane odcinki',()=>UST.usuwaj?'tak':'nie',()=>{UST.usuwaj=!UST.usuwaj;zapUst();rys()});
 li.append(el('h2',{},'Menu'));const RUCH=[['auto','automatycznie'],['tak','zawsze'],['nie','wyłączone']];
 rzadU('Animacje',()=>RUCH.find(x=>x[0]===UST.ruch)[1]+(UST.ruch==='auto'&&Plynnosc.wolny?' (wyłączone)':''),()=>menu('Animacje w menu',RUCH.map(([v,t])=>({t:t[0].toUpperCase()+t.slice(1),na:UST.ruch===v,f:()=>{UST.ruch=v;if(v==='auto'){Plynnosc.wolny=false;Plynnosc.l=[];ls.zap('wolny',false)}zapUst();Plynnosc.ustaw();rys()}})),'Wyłączone przyspieszają menu na wolniejszym telewizorze. Na filmy nie mają wpływu.'));
 function rys(){for(const f of W)f();Styl.na(p,810/1920);info.textContent='Język dźwięku i wygląd napisów są wspólne z komputerem. Wielkość napisów i ustawienia pobierania dotyczą tylko tego telewizora. Obejrzany odcinek znika tylko z pobranych na telewizor, plik na komputerze zostaje.'+(Styl.czeka&&Styl.stan==='brak'?' Zmiany wyślę na komputer, gdy będzie włączony.':'')}
 return{w,pokaz(){tlo('');Styl.sl.add(rys);rys();Styl.wczytaj()},ukryj(){Styl.sl.delete(rys)}}}

// ---------- odtwarzacz ----------
const AV=()=>WA&&WA.avplay,UST=ls.daj('ustawienia',{dzwiek:'',napisy:'auto',wielkosc:1,pomijaj:true,jakosc:0}),zapUst=()=>ls.zap('ustawienia',UST);if(UST.pobieranie===undefined)UST.pobieranie='pytaj';if(UST.usuwaj===undefined)UST.usuwaj=true;if(!UST.ruch)UST.ruch='auto';
const ODT=(()=>{
let film=null,lok=null,id='',gen=0,strumien=false,h264=false,jakosc=0,baza=0,dl=0,audio=-1,sub='',opoz=0,kw=[],kwStan='',kwOd=0,kwX=null,seg={},pomin={},zerw=0,cel=null,celT=0,zapT=0,chT=0,srT=0,tik=0,gra=false,chceGrac=true,bufor=false,ruszyl=false,skokTrwa=false,ostRuch=0,ostCzas=-1,koniec=false,ladT=0,wersjaLad=0,startDo=null,skokZly=0,P=null,idzie=false,zostan=false,odl=null,odlT=0;
const stan=()=>mus(()=>AV().getState(),'NONE');
const od=$('od'),h=el('b',{}),pt=el('span',{}),zg=el('span',{st:'font-size:30px'}),cz=el('span',{}),ko=el('span',{}),te=el('i',{cls:'te'}),gg=el('i',{cls:'g'}),frs=el('span',{}),pasek=el('div',{cls:'f pasek'},el('i',{cls:'t0'}),te,frs,gg),na=el('div',{id:'na'}),sr=el('div',{id:'sr',hidden:true}),kr=el('div',{id:'kr'});
const bg=guzik('Pauza','pauza',()=>przelacz(),'m'),bn=guzik('Następny','dalej',()=>nastepny(),'m'),bo=guzik('Odcinki','lista',()=>odcinkiM(),'m'),bs=guzik('Napisy','napisy',()=>menuNapisow(),'m'),bd=guzik('Dźwięk','dzwiek',()=>menuDzwieku(),'m'),bj=guzik('Jakość','jakosc',()=>menuJakosci(),'m'),po=guzik('','dalej',()=>pominF(),'gl');
const wy=el('i',{cls:'wy'}),k1=guzik('Odtwórz teraz','graj',()=>skonczony(),'m gl'),k2=guzik('Zostań tutaj','',()=>{zostan=true;karta(false)},'m'),knO=el('div',{cls:'o'}),knB=el('b',{}),knS=el('small',{}),kn=el('div',{id:'kn',hidden:true},knO,el('div',{cls:'t'},el('small',{},'Następny odcinek'),knB,knS),el('div',{cls:'rz','data-rz':''},k1,k2)),zc=el('div',{id:'zc'});k1.prepend(wy);
const gora=el('div',{cls:'gora_',hidden:true},el('div',{},h,pt),zg),dol=el('div',{cls:'dol',hidden:true},el('div',{cls:'os','data-rz':''},cz,pasek,ko),el('div',{cls:'rz','data-rz':''},bg,bn,el('span',{cls:'prz'}),bo,bs,bd,bj)),pom=el('div',{id:'pom','data-rz':'',hidden:true},po);
od.append(zc,na,kr,gora,dol,sr,pom,kn);pasek._klik=()=>przelacz();
const widac_=()=>!dol.hidden;
function pokaz(naPasek){gora.hidden=dol.hidden=false;od.classList.add('widac');rysuj();if(naPasek!==false&&(!FOK||!od.contains(FOK)||FOK===po||kn.contains(FOK)))fok(pasek);clearTimeout(chT);chT=setTimeout(()=>{if(gra&&!okna().length)schowaj();else pokaz(false)},4500)}
function schowaj(){clearTimeout(chT);gora.hidden=dol.hidden=true;od.classList.remove('widac');if(!okna().length)fok(!kn.hidden?k1:pom.hidden?null:po)}
function srodek(t){sr.textContent=t;sr.hidden=false;clearTimeout(srT);srT=setTimeout(()=>{sr.hidden=true},900)}
const wygasz=tak=>mus(()=>WA.appcommon.setScreenSaver(tak?WA.appcommon.AppCommonScreenSaverState.SCREEN_SAVER_ON:WA.appcommon.AppCommonScreenSaverState.SCREEN_SAVER_OFF));
const graStan=g=>{if(gra===g)return;gra=g;wygasz(!g);bg.replaceChildren(ik(g?'pauza':'graj'),el('span',{},g?'Pauza':'Odtwarzaj'));if(!g)zapisz()};
function rozbierz(){gen++;clearTimeout(ladT);skokTrwa=ruszyl=false;startDo=null;od.classList.remove('zaslona');mus(()=>AV().stop());mus(()=>AV().close())}
const surowy=()=>mus(()=>AV().getCurrentTime(),0)/1000;
const teraz=()=>cel!==null?cel:baza+(ruszyl?surowy():0);

function graj(nowe){if(!AV())return komunikat('Nie mogę odtworzyć filmu','Na tym urządzeniu nie ma odtwarzacza Samsunga.');document.body.classList.add('film');document.documentElement.classList.add('film');od.hidden=false;if(!$('av'))document.body.prepend(el('object',{id:'av',type:'application/avplayer'}));const s=EKR[EKR.length-1];if(!id&&s){s.w._fok=FOK;s.ukryj&&s.ukryj()}wczytaj(nowe);clearInterval(tik);tik=setInterval(krok,120)}
async function wczytaj(nowe){const nr=++wersjaLad;rozbierz();przerwijNapisy();id=nowe;film=null;lok=Pobrane.gotowy(nowe);seg={};pomin={};baza=dl=zerw=0;koniec=strumien=h264=false;cel=null;kw=[];jakosc=lok?0:UST.jakosc;const z=P&&P.id===nowe?P.film:null,cicho=idzie;P=null;idzie=zostan=false;karta(false);pom.hidden=true;kr.hidden=false;na.replaceChildren();h.textContent='';pt.textContent='';
 if(lok){gotowy(lok.film,Miejsca.nowsze(nowe,lok.film.watch),cicho);if(await Pobrane.odswiez(lok)&&nr===wersjaLad&&lok){const a=audio,wyb=sub&&(film.subs.find(s=>s.i===sub)||{}).lang;film=lok.film;domyslne(film);audio=a;if(film.lang!==wyb||!kw.length)dymek('Są nowe napisy do tego filmu.');wczytajNapisy(teraz())}return}
 if(z)return gotowy(z,Miejsca.nowsze(nowe,z.watch),cicho);
 try{await Miejsca.wyslij();const o=await pyt('/tv/film',{id:nowe},null,60000);if(nr===wersjaLad)gotowy(o,Miejsca.nowsze(nowe,o.watch),cicho)}catch(e){if(nr===wersjaLad)blad(e.message)}}
function gotowy(o,g,cicho){film=o;dl=o.dur||0;h.textContent=o.name;pt.textContent=podpis(o);const s=o.kind==='series';bn.hidden=!nastId();bo.hidden=!s;bj.hidden=!!lok;domyslne(o);if(jakosc&&jakosc>=o.height)jakosc=0;ustalTryb();const p=g.pos||0;ruszaj(p>5&&p<dl-10?p:0);fragmenty(wersjaLad,0);if(!cicho)pokaz(false);fok(null)}
/** Od razu wiadomo, czego telewizor nie zna, więc nie trzeba czekać na jego błąd. */
function ustalTryb(){const z=film.zna;if(lok){strumien=h264=false;return}h264=!z.obraz;strumien=jakosc>0||h264||audio>=0&&!z.dzwiek.includes(audio)}
async function fragmenty(nr,raz){let s=lok?lok.seg||{}:await pyt('/api/segmenty',{id}).catch(()=>null);if(nr!==wersjaLad||!s)return;seg=s;frs.replaceChildren(...['op','ed'].filter(k=>s[k]&&dl).map(k=>el('i',{cls:'fr',st:`left:${s[k][0]/dl*100}%;width:${(s[k][1]-s[k][0])/dl*100}%`})));if(s.busy&&raz<40)setTimeout(()=>{if(nr===wersjaLad)fragmenty(nr,raz+1)},5000)}
const napisyDost=()=>film.subs.filter(s=>s.ok&&(!lok||lok.napisy[s.i]));
/** Ręczny wybór przy tym tytule, potem języki z Ustawień na komputerze. Napisy jak na komputerze: do polskiego dźwięku tylko napisy wymuszone, do obcego pełne. */
function domyslne(o){const pref=o.audio.some(x=>x.i===o.pref),a=UST.dzwiek&&(!pref||UST.dzwiekKey===o.key)&&o.audio.find(x=>x.lang===UST.dzwiek)||glowny(o);audio=lok&&lok.q>=0||!a?-1:a.i;const s=napisyDost(),j=o.lang||'pl',z=(l,w)=>s.find(x=>x.lang===l&&!!x.forced===w),t=UST.napisyKey===o.key?UST.napisy:'auto';
 const n=t==='off'?null:t!=='auto'?z(t,false)||z(t,true)||z(j,false):a&&a.lang===j?z(j,true):z(j,false)||s.find(x=>x.main&&!x.forced)||s.find(x=>!x.lang&&!x.forced);sub=n?n.i:'';opoz=o.delays&&o.delays[sub]||0;}

// ---------- napisy rysujemy sami: przesuwanie i wielkość działają od razu, także dla napisów z wnętrza pliku ----------
function przerwijNapisy(){if(kwX){const x=kwX;kwX=null;x.abort()}kwStan=''}
function wczytajNapisy(t){przerwijNapisy();kw=[];na.replaceChildren();if(!sub)return;const dopisz=s=>{for(const l of s.split('\n'))if(l){const k=mus(()=>JSON.parse(l));if(!k)continue;if(k.koniec)kwStan='calosc';else kw.push(k)}};
 if(lok){dopisz(Pliki.czytaj(lok.napisy[sub]));kw.sort((a,b)=>a.s-b.s);kwOd=0;kwStan='calosc';return}
 kwOd=sub[0]==='x'?0:Math.max(0,t-15);kwStan='trwa';const x=kwX=new XMLHttpRequest();let do_=0;x.open('GET',adr('/tv/napisy',{id,s:sub,od:kwOd}));
 x.onprogress=x.onload=e=>{if(kwX!==x)return;const r=x.responseText,k=r.lastIndexOf('\n')+1;if(k>do_){if(x.status===200)dopisz(r.slice(do_,k));do_=k;kw.sort((a,b)=>a.s-b.s)}if(e.type==='load'){kwX=null;if(kwStan!=='calosc'){kwStan='blad';log('napisy '+x.status+' '+r.slice(-200))}}};x.onerror=()=>{if(kwX===x){kwX=null;kwStan='blad'}};x.send()}
/** Po przewinięciu: czy to, co już wczytane, obejmuje nowe miejsce. */
function sprawdzNapisy(t){if(!sub||lok)return;const ost=kw.length?kw[kw.length-1].s:kwOd;if(t<kwOd||kwStan==='blad'||kwStan==='trwa'&&t>ost+60)wczytajNapisy(t)}
/** p = piosenka, jeśli trwa opening albo ending */
const uGory=x=>x.top||!!x.p&&[seg.op,seg.ed].some(g=>g&&(x.s+x.e)/2>=g[0]-.5&&(x.s+x.e)/2<=g[1]+.5);
let naS='';function rysujNapisy(t){let l=[];if(sub&&kw.length){t-=opoz;let a=0,b=kw.length;while(a<b){const m=(a+b)>>1;kw[m].s<=t?a=m+1:b=m}for(let i=Math.max(0,a-80);i<a;i++)if(kw[i].e>t)l.push(kw[i])}const s=l.map(x=>(uGory(x)?'^':'')+x.t).join('\n~');if(s===naS)return;naS=s;const g=l.filter(uGory),d=l.filter(x=>!uGory(x));const nl=l=>el('span',{cls:'nl'},l.map(x=>x.t).join('\n'));na.replaceChildren(...(g.length?[el('div',{cls:'gg'},nl(g))]:[]),...(d.length?[nl(d)]:[]));Styl.na(na,1)}

// ---------- AVPlay ----------
/** Oryginał gra w całości i da się w nim przewijać. Strumień komputer liczy od [baza], więc przewinięcie zaczyna go od nowa. */
async function ruszaj(t,grac){if(grac!==undefined)chceGrac=grac;else chceGrac=true;rozbierz();const g=gen;cel=t;kr.hidden=false;sprawdzNapisy(t);if(sub&&!kwStan)wczytajNapisy(t);
 if(t>=1&&skokZly>1&&!lok)strumien=true;if(!strumien){baza=0;return wlacz(lok?Pliki.uri(lok.plik):adr('/plik',{id}),t)}
 let b=t;if(!h264&&!jakosc&&t>0)try{b=(await pyt('/api/klatka',{id,t},null,30000)).t}catch(e){if(g===gen)blad(e.message);return}
 if(g!==gen)return;baza=b;wlacz(adr('/tv/strumien',{id,t:b,a:audio,v:h264?'h264':'',q:jakosc}),0)}
function wlacz(url,od_){const g=gen,av=AV();const zle=n=>{if(g===gen)problem(n)};
 try{av.open(url);av.setListener({onbufferingstart:()=>{if(g===gen){bufor=true;kr.hidden=false}},onbufferingcomplete:()=>{if(g===gen){bufor=false;ostRuch=Date.now();if(ruszyl)kr.hidden=true}},onstreamcompleted:()=>{if(g===gen)doszedl()},onerror:zle,onerrormsg:(n,m)=>log('avplay '+n+' '+m)});
  av.setDisplayRect(0,0,1920,1080);mus(()=>av.setDisplayMethod('PLAYER_DISPLAY_MODE_LETTER_BOX'));if(od_>=1){startDo=od_;od.classList.add('zaslona')}
  ladT=setTimeout(()=>zle('timeout'),strumien?60000:40000);
  av.prepareAsync(()=>{if(g!==gen)return;clearTimeout(ladT);try{av.play();mus(()=>av.setSilentSubtitle(true));if(startDo!==null)doMiejsca(g);else if(wybierzDzwiek())ruszylo()}catch(e){zle(e.name)}},e=>zle(e&&e.name||'prepare'))}catch(e){zle(e.name)}}
function ruszylo(){ruszyl=true;startDo=null;cel=null;bufor=false;ostRuch=Date.now();kr.hidden=true;od.classList.remove('zaslona','przejscie');if(chceGrac)graStan(true);else{AV().pause();graStan(false)}rysuj()}
const czekajMs=ms=>new Promise(r=>setTimeout(r,ms));
/** Wznowienie od środka. Telewizor zacina się na dobre, gdy przewija się go przed startem albo woła coś w trakcie przewijania, więc film najpierw naprawdę rusza (za czarną zasłoną), potem wybieramy dźwięk, a na końcu przewijamy. */
async function doMiejsca(g){let x=surowy();for(let i=0;surowy()-x<.15;i++){if(i>150)return void problem('stoi');await czekajMs(100);if(g!==gen)return}
 const przed=mus(()=>AV().getCurrentStreamInfo(),[]).find(y=>y.type==='AUDIO');try{if(!wybierzDzwiek())return}catch(e){return void problem(e.name)}const po_=mus(()=>AV().getCurrentStreamInfo(),[]).find(y=>y.type==='AUDIO');if(przed&&po_&&przed.index!==po_.index)await czekajMs(500);if(g!==gen)return;
 for(;;){const t=startDo,ok=await przewin(t);if(ok===null)return;if(!ok)return void nieDoszlo(t);if(startDo===t)return ruszylo()}}
function wybierzDzwiek(){if(strumien||audio<0||film.audio.length<2)return true;const T=mus(()=>AV().getTotalTrackInfo(),[]).filter(x=>x.type==='AUDIO').sort((a,b)=>a.index-b.index),zn=film.audio.filter(a=>film.zna.dzwiek.includes(a.i));if(T.length<2)return zn.length<2||film.audio[0].i===audio||zlyDzwiek('ścieżek: '+T.length);
 const l=T.length===film.audio.length?film.audio:T.length===zn.length?zn:null,x=l&&T[l.findIndex(a=>a.i===audio)];if(!x)return zlyDzwiek('nie pasują: '+T.length+' z '+film.audio.length);const ter=mus(()=>AV().getCurrentStreamInfo(),[]).find(y=>y.type==='AUDIO');if(ter&&ter.index===x.index)return true;try{AV().setSelectTrack('AUDIO',x.index);return true}catch(e){return zlyDzwiek(e.name)}}
/** Telewizor nie przełączył ścieżki, więc wybraną wyśle komputer. */
function zlyDzwiek(p){log('dźwięk: '+p);if(lok)return true;strumien=true;ruszaj(teraz(),chceGrac);return false}
async function problem(n){const t=teraz(),g=++gen;clearTimeout(ladT);log(`odtwarzanie: ${n}, ${lok?'pobrany':strumien?h264?'h264':'kopia':'oryginał'}, ${film&&film.video} ${film&&film.ext}, ${zegar(t)}`);rozbierz();const g2=gen;cel=t;kr.hidden=false;
 let jest=true;try{await pytaj('http://'+PC.host+'/api/hej',null,4000)}catch(e){jest=false}if(g2!==gen)return;
 if(lok){if(!Pliki.jest(lok.plik))return blad('Nie mogę odczytać pliku. Sprawdź, czy dysk jest podłączony do telewizora.');if(!jest)return n==='przewijanie'?blad('Telewizor nie przewinął tego pliku. Włącz komputer z Komado, to wyśle go od tego miejsca, albo oglądaj od początku.',true):blad('Telewizor nie poradził sobie z tym plikiem. Włącz komputer z Komado, to go przeliczy.');lok=null;try{const o=await pyt('/tv/film',{id});if(g2!==gen)return;film=o;domyslne(o);bj.hidden=false;kwStan='';strumien=true;h264=false;return ruszaj(t)}catch(e){return blad(e.message)}}
 if(!jest){if(zerw++<3){setTimeout(()=>{if(g2===gen)ruszaj(t)},2500);return}return blad(BRAK)}
 if(/CONNECTION|timeout|stoi/i.test(n)&&zerw++<(n==='stoi'?1:2))return ruszaj(t);
 if(!strumien){strumien=true;return ruszaj(t)}if(!h264){h264=true;return ruszaj(t)}blad('Telewizor nie poradził sobie z tym plikiem ('+n+').')}
function doszedl(){const t=teraz();if(dl>0&&t<dl-15&&(strumien||t<dl*.9)){if(zerw++<4)ruszaj(t);else blad(BRAK)}else skonczony()}

// ---------- w trakcie ----------
function krok(){if(!film)return;const t=teraz(),S=Date.now();if(ruszyl&&gra&&!bufor&&!skokTrwa&&cel===null){if(Math.abs(t-ostCzas)>.05){ostCzas=t;ostRuch=S}else if(S-ostRuch>20000){ostRuch=S;return void problem('stoi')}}
 if(!dl&&ruszyl&&!skokTrwa&&!strumien)dl=mus(()=>AV().getDuration(),0)/1000;if(gra&&ruszyl&&t>1&&S-zapT>10000)zapisz();if(zerw&&ruszyl&&!skokTrwa&&surowy()>40&&S-ostRuch<1000&&gra)zerw=strumien?zerw:0;if(ruszyl)rysujNapisy(t);if(widac_())rysuj();fragment(t)}
const ust=(e,t)=>{if(e.textContent!==t)e.textContent=t};
function rysuj(){const t=teraz(),p=dl?Math.min(100,t/dl*100)+'%':'0%';te.style.width=p;gg.style.left=p;ust(cz,zegar(t));ust(ko,zegar(dl));const d=new Date;ust(zg,godz(d)+(dl?'   ·   koniec o '+godz(new Date(+d+(dl-t)*1000)):''))}
const wSr=(k,t)=>seg[k]&&t>=seg[k][0]&&t<seg[k][1]-1;
/** Opis następnego odcinka i jego zdjęcie, wczytane, zanim będą potrzebne. Drugiego filmu telewizor z góry nie otworzy, bo ma jeden odtwarzacz. */
async function przygotuj(n){const x=P={id:n,film:null,img:'',tyt:''},p=Pobrane.gotowy(n);if(p){x.film=p.film;x.img=p.film.mini&&obraz(p.film.mini.thumb)||obraz(obrazPob(p,'kadr'));x.tyt=p.film.title||p.film.mini&&p.film.mini.name||''}
 else try{const o=await pyt('/tv/film',{id:n},null,60000);x.img=obraz(o.background);x.tyt=o.title;x.film=o;if(P!==x)return;rysujKarte();const m=(await pyt('/api/miniatury',{key:o.key},null,30000)).find(m=>m.season===o.season&&m.episode===o.episode);if(m){if(m.thumb)x.img=obraz(m.thumb);x.tyt=x.tyt||m.name}}catch(e){log('następny odcinek: '+e.message)}
 if(P===x)rysujKarte()}
const zdj=(e,u)=>{if(e._u===u)return;e._u=u;const st=e.querySelector('img');if(st)st.remove();if(u){const i=el('img',{alt:''});i.onerror=()=>i.remove();i.src=u;e.prepend(i)}};
const ktory=f=>f?(f.season>0?`sezon ${f.season}, `:'')+`odcinek ${f.episode}`:'';
function rysujKarte(){const f=P&&P.film;zdj(knO,P?P.img:'');ust(knB,P&&P.tyt||(f||film).name);ust(knS,ktory(f))}
function karta(tak){if(kn.hidden===!tak)return;const mial=kn.contains(FOK);if(tak)rysujKarte();else odl=null;kn.hidden=!tak;if(okna().length)return;if(tak&&!widac_())fok(k1);else if(mial)fok(widac_()?pasek:null)}
/** Karta następnego odcinka: 8 s od początku endingu, a gdy go nie znamy albo pomijanie jest wyłączone, odlicza do końca odcinka. */
function nastKarta(t,doK){const n=nastId(),ed=seg.ed&&dl-seg.ed[1]<15?seg.ed[0]:0,kon=dl-Math.min(15,dl/10);if(!n||!dl||!ruszyl)return karta(false);if(t>=(ed||kon)-60&&(!P||P.id!==n))przygotuj(n);
 if(cel!==null||skokTrwa)return;if(!doK&&t<kon){zostan=false;return karta(false)}if(zostan)return;const S=Date.now(),krotko=doK&&UST.pomijaj;if(odl===null||odl.krotko!==krotko){odl={krotko,ile:krotko?8:Math.max(1,dl-t),z:0};odl.z=odl.ile;odlT=S}
 if(gra&&!bufor&&!okna().length)odl.z-=Math.min(1,(S-odlT)/1000);odlT=S;if(!krotko)odl.z=dl-t;ust(k1.lastChild,`Odtwórz teraz (${Math.max(0,Math.ceil(odl.z))})`);wy.style.width=Math.max(0,Math.min(100,100-odl.z/odl.ile*100))+'%';karta(true);if(krotko&&odl.z<=0)skonczony()}
/** Opening i ending pomijają się same. Po cofnięciu zamiast skoku pojawia się przycisk. */
function fragment(t){if(idzie)return;const k=ruszyl?['op','ed'].find(k=>wSr(k,t)):null,ost=k==='ed'&&dl-seg.ed[1]<15,doK=ost&&!!nastId();nastKarta(t,doK);if(idzie)return;if(k&&!pomin[k]&&cel===null&&gra&&!skokTrwa&&UST.pomijaj&&!ost){pomin[k]=1;pominF();return srodek(k==='op'?'Opening pominięty':'Ending pominięty')}
 const n=!k||doK?'':k==='op'?'Pomiń opening':'Pomiń ending';if(n===(pom.hidden?'':po.lastChild.textContent))return;const mial=FOK===po;po.lastChild.textContent=n;pom.hidden=!n;if(okna().length)return;if(n&&!widac_())fok(po);else if(mial)fok(widac_()?pasek:null)}
function pominF(){const t=teraz(),k=['op','ed'].find(k=>wSr(k,t));if(!k)return;const d=seg[k][1];if(k==='ed'&&dl-d<15)skonczony();else przewinDo(d)}
function przelacz(){if(!ruszyl||skokTrwa)return;try{if(gra){AV().pause();graStan(false);chceGrac=false}else{AV().play();ostRuch=Date.now();chceGrac=true;graStan(true)}}catch(e){log('pauza: '+e.name)}pokaz(false)}
function przewinDo(t){t=Math.max(0,Math.min(t,Math.max(0,dl-2)));sprawdzNapisy(t);na.replaceChildren();naS='';if(startDo!==null){startDo=cel=t;return}if(strumien||!ruszyl)return void ruszaj(t,chceGrac);if(skokTrwa){cel=t;clearTimeout(celT);celT=setTimeout(()=>przewinDo(t),400);return}
 const g=gen;cel=t;kr.hidden=false;przewin(t).then(ok=>{if(g!==gen||ok===null)return;if(!ok)return void nieDoszlo(cel===null?t:cel);if(cel===t)cel=null;kr.hidden=true;ostRuch=Date.now();rysuj()})}
/** Jedno przewinięcie AVPlay. Dopóki trwa, nie wolno wołać niczego innego. -> '' albo nazwa błędu, null gdy film już zamknięto */
function skocz(co,ms){const g=gen;return new Promise(r=>{let byl=false;const kon=w=>{if(byl)return;byl=true;clearTimeout(t);r(g===gen?w:null)},t=setTimeout(()=>kon('cisza'),12000);try{AV()[co](ms,()=>kon(''),e=>kon(e&&e.name||'błąd'))}catch(e){kon(e.name||'wyjątek')}})}
/** Przewija i sprawdza, czy film naprawdę jest w nowym miejscu, bo telewizor potrafi zgłosić sukces i zostać tam, gdzie był. -> true, false albo null, gdy film zamknięto */
async function przewin(t){const g=gen,skad=surowy();skokTrwa=true;const dotarl=async()=>{if(Math.abs(t-skad)<=30)return true;for(let i=0;i<16;i++){const x=surowy();if(Math.abs(x-t)<=Math.max(15,Math.min(60,Math.abs(t-skad)/2))&&Math.abs(x-t)<Math.abs(skad-t))return true;await czekajMs(200);if(g!==gen)return null}return false};
 let w=await skocz('seekTo',Math.max(1000,Math.round(t*1000)));if(w===null)return null;if(!w&&chceGrac&&stan()!=='PLAYING')mus(()=>AV().play());let ok=w?false:await dotarl();if(ok===null)return null;
 if(!ok&&w!=='cisza'){const r=t-surowy();log(`przewijanie ${zegar(skad)} do ${zegar(t)}: ${w||'zostało na '+zegar(surowy())}, próbuję skokiem`);w=await skocz(r<0?'jumpBackward':'jumpForward',Math.round(Math.abs(r)*1000));if(w===null)return null;if(!w&&chceGrac&&stan()!=='PLAYING')mus(()=>AV().play());ok=w?false:await dotarl();if(ok===null)return null}
 skokTrwa=false;if(ok)skokZly=0;else{skokZly++;log(`przewijanie do ${zegar(t)} nieudane: ${w||'zostało na '+zegar(surowy())}`)}return ok}
/** Telewizor nie umie przewinąć tego pliku, więc komputer wyśle go od wybranego miejsca. */
function nieDoszlo(t){cel=t;problem('przewijanie')}
let powt=0;/** Przytrzymany przycisk przyspiesza: 10 s, potem 30 s i minuta na krok. */
function przesun(k,rep){if(!film||!dl)return;powt=rep?powt+1:0;const s=powt>25?60:powt>8?30:10;cel=Math.max(0,Math.min(dl-2,teraz()+k*s));srodek(zegar(cel));pokaz();clearTimeout(celT);const c=cel;celT=setTimeout(()=>{if(cel===c)przewinDo(c)},550)}
function zapisz(end){const t=teraz();if(!film||!ruszyl||!end&&t<5||dl<=0)return;zapT=Date.now();Miejsca.zapisz(id,t,dl,end);Miejsca.wyslij()}
const pobOdc=()=>Pobrane.l.filter(p=>p.stan==='gotowe'&&film&&p.film.key===film.key).map(p=>p.film).sort((a,b)=>a.season-b.season||a.episode-b.episode);
function nastId(){if(!film||film.kind!=='series')return'';if(!lok||film.next&&Pobrane.gotowy(film.next))return film.next||'';const f=pobOdc().find(x=>x.season*1e4+x.episode>film.season*1e4+film.episode);return f?f.id:''}
function nastepny(){if(idzie)return;const n=nastId();if(!n)return zamknij();zapisz();przejdz(n)}
function skonczony(){if(koniec||idzie)return;koniec=true;zapisz(true);const n=nastId();if(n)przejdz(n);else zamknij()}
/** Obraz łagodnie ciemnieje, a do startu następnego odcinka widać jego tytuł. */
async function przejdz(n){const nr=wersjaLad;idzie=true;const x=P&&P.id===n?P:null,f=x&&x.film;zc._u='';zc.replaceChildren(el('div',{},el('small',{},'Następny odcinek'),el('b',{},x&&x.tyt||film.name),el('span',{},ktory(f))));zdj(zc,x?x.img:'');karta(false);schowaj();od.classList.add('przejscie');await czekajMs(gra&&ruszyl?420:0);if(nr===wersjaLad&&id)wczytaj(n)}
function zamknij(){if(!id)return;if(!koniec)zapisz();clearInterval(tik);clearTimeout(celT);clearTimeout(chT);wersjaLad++;rozbierz();przerwijNapisy();graStan(false);wygasz(true);id='';film=null;cel=null;while(okna().length)okna()[0].remove();P=null;idzie=zostan=false;karta(false);od.classList.remove('przejscie');schowaj();od.hidden=true;pom.hidden=true;const a=$('av');if(a)a.remove();document.body.classList.remove('film');document.documentElement.classList.remove('film');wroc()}
function blad(t,odPocz){rozbierz();idzie=false;od.classList.remove('przejscie');kr.hidden=true;graStan(false);const m=teraz();let znowu=false;menu('Nie mogę odtworzyć filmu',[{t:'Spróbuj ponownie',f:()=>{znowu=true;zerw=0;if(film){ustalTryb();ruszaj(m)}else wczytaj(id)}},...(odPocz?[{t:'Oglądaj od początku',f:()=>{znowu=true;zerw=0;ruszaj(0)}}]:[]),{t:'Wróć'}],t,()=>setTimeout(()=>{if(!znowu)zamknij()},0))}

// ---------- menu ----------
const naz=o=>{const n=[o.name||'Nieznany język',o.info,o.title,o.forced?'wymuszone':''].filter(Boolean).join(', ');return n[0].toUpperCase()+n.slice(1)},M=(t,l,u)=>menu(t,l,u,()=>{if(id&&film)pokaz(false)});
async function odcinkiM(){const nr=wersjaLad;let l;try{l=(await pyt('/api/pozycja',{key:film.key},null,5000)).files.filter(f=>f.there!==false)}catch(e){l=pobOdc()}if(nr!==wersjaLad)return;const by=new Set;M('Odcinki',l.filter(f=>{const k=f.season+'x'+f.episode;return by.has(k)?false:by.add(k)}).map(f=>({t:podpis(f),na:f.id===id,f:()=>{if(f.id!==id){zapisz();wczytaj(f.id)}}})))}
function menuDzwieku(){if(!film)return;if(lok&&lok.q>=0)return komunikat('Dźwięk','Pobrana wersja ma jedną ścieżkę dźwięku.');M('Dźwięk',film.audio.map(a=>({t:naz(a),na:a.i===audio,f:()=>{if(a.i===audio)return;const t=teraz(),byl=strumien;audio=a.i;UST.dzwiek=a.lang;UST.dzwiekKey=film.key;zapUst();if(!ruszyl&&startDo!==null)return void ruszaj(t,chceGrac);if(skokTrwa){ustalTryb();return void ruszaj(t,chceGrac)}if(lok)return void wybierzDzwiek();ustalTryb();if(byl||strumien)ruszaj(t,chceGrac);else if(ruszyl){if(!gra){mus(()=>AV().play());chceGrac=true;graStan(true)}wybierzDzwiek()}}})))}
/** Obcy język wybrany z braku polskiego nie jest pamiętany, więc gdy polskie się pojawią, włączą się same. */
function menuNapisow(){if(!film)return;const l=napisyDost(),pl=film.lang||'pl',obr=film.subs.length-film.subs.filter(s=>s.ok).length,wyb=s=>{sub=s?s.i:'';opoz=film.delays&&film.delays[sub]||0;UST.napisy=!s?'off':s.lang===pl||l.some(x=>x.lang===pl&&!x.forced)?s.lang||'auto':'auto';UST.napisyKey=film.key;zapUst();naS='';wczytajNapisy(teraz())};
 M('Napisy',[{t:'Wyłączone',na:!sub,f:()=>wyb(null)},...l.map(s=>({t:naz(s),na:s.i===sub,f:()=>wyb(s)})),...(sub?[{t:'Przesuń napisy…',f:menuPrzes}]:[]),{t:'Wygląd napisów…',f:()=>menuStylu(M)}],obr?`Napisy zapisane jako obrazki (${obr}) nie dają się tu włączyć.`:'')}
function menuPrzes(){const p=x=>{opoz=Math.round(Math.max(-60,Math.min(60,opoz+x))*10)/10;film.delays={...film.delays,[sub]:opoz};if(lok)Pobrane.zmiana();srodek(`Napisy ${opoz>0?'+':''}${opoz.toFixed(1).replace('.',',')} s`);if(!lok||lok.q<0)pyt('/api/przesuniecie',null,{id,s:sub,delay:opoz}).catch(()=>{})};M('Przesuń napisy',[...[[-1,'Wcześniej o 1 s'],[-.1,'Wcześniej o 0,1 s'],[.1,'Później o 0,1 s'],[1,'Później o 1 s']].map(([x,t])=>({t,zostaw:true,f:()=>p(x)})),{t:'Gotowe'}],'Film gra dalej, więc od razu widać, czy napisy pasują.')}
function menuJakosci(){if(!film)return;const u=q=>{const t=teraz();jakosc=q;UST.jakosc=q;zapUst();ustalTryb();ruszaj(t,chceGrac)};M('Jakość',[{t:`Oryginał, ${film.height}p`,na:!jakosc,f:()=>u(0)},...film.qualities.filter(q=>q<film.height).map(q=>({t:q+'p',na:q===jakosc,f:()=>u(q)})),{t:'Pomijanie openingów: '+(UST.pomijaj?'samo':'przyciskiem'),f:()=>{UST.pomijaj=!UST.pomijaj;zapUst()}}],'Mniejsza jakość pomaga, gdy film się zacina przez słabe Wi-Fi. Obraz przelicza wtedy komputer.')}

function klawisz(k,rep){
 if(k==='grajpauza'){if(!rep)przelacz();return true}if(k==='graj'){if(!gra)przelacz();return true}if(k==='pauza'){if(gra)przelacz();return true}if(k==='stop'){zamknij();return true}if(k==='przod'||k==='tyl'){przesun(k==='przod'?1:-1,rep);return true}if(k==='nast'){if(!rep&&nastId())nastepny();return true}if(k==='pop')return true;if(k==='napisy'){if(!rep)menuNapisow();return true}
 if(k==='wstecz'){if(rep)return true;if(widac_()&&film&&gra){schowaj();return true}return false}
 if(idzie)return true;const naK=kn.contains(FOK);if(naK&&(k==='lewo'||k==='prawo'||k==='ok'))return false;const wolny=!widac_()||FOK===pasek||!FOK;if((k==='lewo'||k==='prawo')&&wolny){przesun(k==='prawo'?1:-1,rep);return true}
 if(k==='ok'&&FOK!==po&&wolny){if(!rep){const g=gra;przelacz();if(g&&!gra)srodek('Pauza');pokaz()}return true}
 if(!widac_()&&(k==='gora'||k==='dol')){pokaz();return true}if(widac_())pokaz(false);return false}
return{graj,klawisz,zamknij,pokaz,schowaj,styl(){naS='';if(id)Styl.na(na,1)},widac:widac_,get id(){return id},stan:()=>({t:teraz(),gra,strumien,h264,jakosc,audio,sub,lok:!!lok,napisow:kw.length,kwStan,tekst:na.textContent,cel})}})();

// ---------- start ----------
for(const k of['MediaPlay','MediaPause','MediaPlayPause','MediaStop','MediaFastForward','MediaRewind','MediaTrackNext','MediaTrackPrevious','Caption','0','1','2','3','4','5','6','7','8','9'])mus(()=>TZ.tvinputdevice.registerKey(k));
// po przejściu do innej aplikacji telewizor zatrzymuje skrypt, więc film kończymy w zapisanym miejscu
document.addEventListener('visibilitychange',()=>{if(document.hidden)ODT.zamknij();else{odszukano=0;Pobrane.rusz();const s=EKR[EKR.length-1];if(s){s.ukryj&&s.ukryj();s.pokaz&&s.pokaz();popraw()}}});
if(K.uwagi.length)log(K.uwagi.join(', '));
Plynnosc.ustaw();Pobrane.start();otworz(PC?Glowna():Laczenie());
K.test={Plynnosc,ODT,Pobrane,Miejsca,get fok(){return FOK},ustawFok:fok,EKR};if(K.dziala)K.dziala();
})();
""".replace("%WERSJA%", WERSJA).replace("%ADRES%", ADRES)
