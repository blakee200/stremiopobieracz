"""Ustawienia → „Komado na dekoder”: włącznik, instalacja, zgoda na połączenie i lista dekoderów. Wstawiane do PAGE."""

HTML = r"""<div class="stack" id="dk"><h2>Komado na dekoder</h2><p class="dim s">Aplikacja na dekoder albo przystawkę z Android TV. Oglądasz na niej filmy z tego komputera, sterujesz pilotem i możesz pobrać plik na dekoder, żeby obejrzeć go przy wyłączonym komputerze.</p>
<p id="dkm" role="status">Sprawdzam…</p><div class="row dom" id="dkb"></div><div id="dka" class="stack"></div>
<div id="dki" class="s stack" hidden><h2>Instalacja</h2><p>1. Zainstaluj na dekoderze „Downloader by AFTVnews” ze sklepu Google Play.</p><p>2. Wpisz w nim ten adres i wybierz „Pobierz aplikację”:</p><p><b id="dku" style="font-size:20px;user-select:all"></b></p><p>3. Pozwól Downloaderowi instalować aplikacje, gdy dekoder o to zapyta.</p><p>4. Otwórz Komado na dekoderze i zezwól tutaj na połączenie. Kod na telewizorze i na tej stronie musi być taki sam.</p><p class="dim">Dekoder musi być w tej samej sieci domowej. Można też skopiować plik <a href="https://github.com/blakee200/stremiopobieracz/raw/main/android/Komado.apk">Komado.apk</a> na pendrive i otworzyć go na dekoderze menedżerem plików.</p></div>
<div id="dkl" class="stack"></div></div>"""

JS = r"""const DEK=(()=>{let t=0,k='';const here=()=>location.hash==='#ustawienia/dekoder',go=(b,ok)=>guard(async()=>{show(await api('dekoder',b));if(ok)msg(ok)}),btn=(x,b,ok,c='')=>el('button',{type:'button',className:c,textContent:x,onclick:go(b,ok)});
function show(r){clearTimeout(t);$('dkst').textContent=r.on?r.asks.length?'prośba o połączenie':r.devices.length?'połączony':'włączone':'wyłączone';const n=JSON.stringify(r);if(n!==k){k=n;
 $('dkm').className=r.error&&!r.on?'err':'';$('dkm').textContent=r.on?r.firewall?'Włączone, ale zapora Windows może nie wpuścić dekodera.':'Włączone. Komputer czeka na dekoder w sieci domowej.':r.error||'Wyłączone. Nikt z sieci domowej nie ma dostępu do filmów.';
 $('dkb').replaceChildren(...(r.on?[...(r.firewall?[btn('Odblokuj w zaporze',{do:'firewall'},'Zapora odblokowana.','main')]:[]),btn('Wyłącz',{do:'off'},'Dekoder nie ma już dostępu do filmów.')]:[btn('Włącz',{do:'on'},'','main')]));
 $('dka').replaceChildren(...r.asks.map(a=>el('div',{className:'row dom'},el('span',{className:'grow'},el('b',{textContent:a.name}),' chce się połączyć. Kod na telewizorze: ',el('b',{textContent:a.code,style:'font-size:20px'})),btn('Zezwól',{do:'tak',id:a.id},'Dekoder połączony.','main'),btn('Odrzuć',{do:'nie',id:a.id}))));
 $('dki').hidden=!r.on;$('dku').textContent=r.urls.join('  albo  ')||'Nie widzę sieci domowej. Sprawdź połączenie komputera.';
 $('dkl').replaceChildren(...(r.devices.length?[el('h2',{textContent:'Połączone dekodery'}),...r.devices.map(d=>el('div',{className:'row'},el('span',{className:'grow',textContent:d.name}),btn('Odłącz',{do:'usun',id:d.id},'Dekoder odłączony.','dom')))]:[]))}
 if(here())t=setTimeout(load,2000)}
async function load(){try{show(await api('dekoder'))}catch(e){k='';$('dkm').className='err';$('dkm').textContent=e.message;clearTimeout(t);if(here())t=setTimeout(load,8000)}}
load();return{enter:load}})();"""
