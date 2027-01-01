"""Strona odtwarzacza: style, elementy i skrypt, które stremio_picker.py wstawia do PAGE."""

CSS = r"""
body[data-v=ogladaj] #up,body[data-v=ogladaj] #ub{display:none}
#od{position:fixed;inset:0;z-index:10;background:#000;overflow:hidden;container-type:size;-webkit-user-select:none;user-select:none;touch-action:manipulation}#od.idle{cursor:none}
#odv{position:absolute;inset:0;width:100%;height:100%}
#od .odh{position:absolute;left:0;right:0;transition:opacity .2s;padding:16px 22px;display:grid;gap:10px}#od.idle .odh{opacity:0;pointer-events:none}
#odt{top:0;background:linear-gradient(#000c,#0000);padding-bottom:50px!important;display:flex!important;align-items:center;gap:14px!important}#odt b{font-size:17px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#odb{bottom:0;background:linear-gradient(#0000,#000d);padding-top:60px!important;pointer-events:none}#od:not(.idle) #odb>*{pointer-events:auto}#odt button{background:#ffffff1f}#odt button:hover{background:#ffffff38}#odb .row{gap:4px}
#odb button{position:relative;width:46px;height:46px;padding:0;border:0;border-radius:50%;background:none;color:#fff;display:grid;place-items:center;filter:drop-shadow(0 0 2px #0008)}#odb button:hover,#odb button[aria-expanded=true]{background:#ffffff26}#odb button:disabled{opacity:.4;background:none}#odb svg{width:28px;height:28px}#ody svg{width:36px!important;height:36px!important}
#odb button::after{content:attr(aria-label);position:absolute;bottom:calc(100% + 32px);left:50%;transform:translateX(-50%);padding:5px 10px;border-radius:6px;background:#000d;font-size:13px;font-weight:500;line-height:1.3;white-space:nowrap;pointer-events:none;display:none}#ody::after,#odo::after{left:0!important;transform:none!important}#odzr::after,#ode::after,#odt4::after,#odw::after{left:auto!important;right:0;transform:none!important}#odb button:focus-visible::after,body.pad #odb button:focus::after{display:block}#odb button[aria-expanded=true]::after,#odb button:disabled::after{display:none}
#odkb.on::before{content:"";position:absolute;left:12px;right:12px;bottom:6px;height:3px;border-radius:2px;background:var(--acc2)}#odqb b{padding:3px 5px;border:2px solid;border-radius:5px;font-size:12px;font-weight:800;line-height:1}#odb #odqb{width:auto;min-width:46px;padding:0 6px;border-radius:23px}
.odvo{display:flex;align-items:center}.odvo #odv2{width:0;opacity:0;transition:width .15s,opacity .15s}.odvo:focus-within #odv2{width:84px;opacity:1;margin-right:8px}#odd{margin-left:8px}#odz{margin-left:8px}
#odmn{position:absolute;z-index:1;right:22px;bottom:118px;min-width:250px;max-width:min(460px,calc(100% - 44px));max-height:calc(100% - 200px);overflow:auto;background:#1b1926f7;border-radius:14px;padding:8px 0;box-shadow:0 16px 40px #000a}#odmn h2{padding:8px 18px 10px;font-size:15px}#odmn button{width:100%;height:auto;min-height:42px;padding:9px 20px 9px 48px;border:0;border-radius:0;background:none;text-align:left;white-space:normal;font-size:15px;font-weight:500;position:relative}#odmn button:hover,#odmn button:focus-visible{background:#ffffff1f}#odmn button:disabled{opacity:.45}#odmn [aria-checked=true]::before{content:"";position:absolute;left:21px;top:13px;width:6px;height:12px;border:solid #fff;border-width:0 2.5px 2.5px 0;transform:rotate(45deg)}
#odmn .odso{border-top:1px solid var(--line);margin-top:8px;padding:12px 18px 6px;display:grid;gap:10px}#odmn .odso output{font-variant-numeric:tabular-nums;font-weight:600}#odmn .odso .bs{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}#odmn .odso button{min-height:42px;padding:0 6px;border-radius:10px;background:#ffffff1f;text-align:center;white-space:nowrap}#odmn .odso button:hover{background:#ffffff38}
#odv2{width:96px;padding:0;height:24px;accent-color:#fff;background:none;border:0}
#odpas{position:relative;height:22px;cursor:pointer;touch-action:none}#odpas i{position:absolute;top:8px;height:6px;border-radius:3px;left:0;background:#ffffff38}#odpas .all{right:0}#odpas .buf{background:#ffffff4d}#odpas .pos{background:#fff}#odpas .seg{background:#8f63ff;top:6px;height:10px;border-radius:3px}#odpas .dot{width:14px;height:14px;top:4px;margin-left:-7px;border-radius:50%;background:#fff}
#odx{position:absolute;bottom:24px;transform:translateX(-50%);background:#000d;padding:2px 8px;border-radius:6px;font-size:13px;pointer-events:none;white-space:nowrap}
.ods{position:absolute;left:4%;right:4%;display:grid;gap:.15em;justify-items:center;text-align:center;pointer-events:none;line-height:1.3}.ods span{white-space:pre-line;overflow-wrap:anywhere;padding:0 .3em;border-radius:.15em}
#odm{position:absolute;inset:0;display:grid;place-content:center;justify-items:center;gap:14px;text-align:center;pointer-events:none;padding:20px;font-size:17px;text-shadow:0 0 4px #000,0 0 12px #000}#odm button{text-shadow:none;pointer-events:auto}#odm .spin{width:46px;height:46px;border:4px solid #ffffff33;border-top-color:#fff;border-radius:50%;animation:odspin 1s linear infinite}@keyframes odspin{to{transform:rotate(1turn)}}
#odf{position:absolute;top:18%;left:50%;transform:translateX(-50%);background:#000b;padding:8px 18px;border-radius:22px;font-size:18px;font-weight:600;pointer-events:none}
#odc{position:absolute;right:26px;bottom:130px;max-width:min(420px,calc(100% - 52px));background:#1b1926f2;border:1px solid var(--line);border-radius:14px;padding:14px;display:grid;gap:10px;box-shadow:0 12px 40px #000a}#odc b{overflow-wrap:anywhere}
#odc:has(.odnk){width:min(380px,calc(100% - 52px));padding:0;overflow:hidden;gap:0;animation:odnk .35s ease-out}@keyframes odnk{from{opacity:0;transform:translateY(24px)}}.odnk .th{position:relative;aspect-ratio:16/9;max-height:34cqh;width:100%;background:#0d0b14 center/cover;overflow:hidden}.odnk .th img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.odnk .tx{display:grid;gap:3px;padding:12px 14px 4px}.odnk .row{padding:10px 14px 14px}
.odnk .main{position:relative;overflow:hidden;flex:1}.odnk .main i{position:absolute;inset:0;background:#ffffff40;transform-origin:left;transform:scaleX(0);transition:transform .25s linear}.odnk .main span{position:relative}
#odv{transition:opacity .4s}.ods{transition:bottom .2s,opacity .4s}#od.cien #odv,#od.cien .ods{opacity:0}#od.cien .spin{opacity:0;animation:odspin 1s linear infinite,odpok 0s .6s forwards}@keyframes odpok{to{opacity:1}}
#odp{position:absolute;right:22px;bottom:118px;width:min(370px,calc(100% - 44px));max-height:calc(100% - 200px);overflow:auto;background:#1b1926f7;border:1px solid var(--line);border-radius:14px;padding:18px;display:grid;gap:12px;box-shadow:0 16px 40px #000a;user-select:none}#odp .fld{grid-template-columns:1fr auto;align-items:center}#odp input[type=range]{grid-column:1/-1;width:100%;padding:0;height:22px;accent-color:var(--acc2);background:none;border:0}#odp #oda{grid-column:1/-1;width:100%;min-width:0}#odp input[type=color]{width:60px;padding:3px}#odp output{font-variant-numeric:tabular-nums}
#odzk{position:absolute;top:76px;right:22px;width:min(300px,calc(100% - 44px));background:#1b1926f2;border:1px solid var(--line);border-radius:14px;padding:12px;display:grid;gap:10px;box-shadow:0 12px 40px #000a;font-size:14px}#odzk[hidden]{display:none}body.tv #odzk .gal{display:none}#odzk canvas{display:block;width:100%;max-height:200px;object-fit:contain;border-radius:8px;background:#000}#odzk .dim{overflow-wrap:anywhere}#odb.tv #odzr{display:none}
#odi{position:absolute;top:0;right:0;bottom:0;width:min(540px,100%);background:#12101bf7;border-left:1px solid var(--line);display:flex;flex-direction:column;gap:12px;padding:18px 0 0 18px;box-shadow:-16px 0 40px #000a}#odi .row{padding-right:18px;flex-wrap:nowrap}#odi h2{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#odi .l{flex:1;overflow:auto;display:grid;gap:6px;align-content:start;padding:3px 14px 18px 3px;scrollbar-width:thin}
.oi{height:auto;display:grid;grid-template-columns:168px minmax(0,1fr);gap:14px;align-items:start;text-align:left;white-space:normal;font-weight:400;font-size:14px;padding:9px;background:none}.oi:hover{background:var(--up)}.oi[aria-current]{background:var(--up);border-color:var(--acc2)}.oi:disabled{opacity:1}.oi:disabled:hover{background:none}.oi:disabled .th{opacity:.4}.oi:disabled b{color:var(--dim)}.oi b{font-size:15px;font-weight:600;line-height:1.3;overflow-wrap:anywhere}.oi .tx{display:grid;gap:3px}.oi .ds{line-height:1.4;color:var(--dim);display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden}.oi progress{position:absolute;left:0;right:0;bottom:0;height:4px;border-radius:0}
#odtv{position:absolute;right:22px;bottom:118px;width:min(370px,calc(100% - 44px));max-height:calc(100% - 200px);overflow:auto;background:#1b1926f7;border:1px solid var(--line);border-radius:14px;padding:18px;display:grid;gap:12px;box-shadow:0 16px 40px #000a}#odtl,#odth{display:grid;gap:6px}#odth{gap:10px}#odth:empty{display:none}#odtl button{height:auto;min-height:48px;padding:8px 14px;text-align:left;white-space:normal;background:var(--up)}#odtl button:hover{background:#343047}#odtl small{display:block;font-size:13px;font-weight:400;color:var(--dim)}#odt4[aria-pressed=true]{color:var(--acc2)}#odb.tv #odqb{display:none}
#tvp{position:fixed;z-index:9;right:18px;bottom:70px;width:min(400px,calc(100vw - 36px));display:flex;gap:8px;align-items:center;padding:10px 10px 10px 16px;background:var(--up);border:1px solid var(--acc);border-radius:14px;box-shadow:0 12px 34px #000a;font-size:14px}#tvp button{background:#ffffff1f}#tvp #tvo{flex:1;height:auto;padding:0;background:none;text-align:left;white-space:normal;font-weight:400}#tvo b{display:block;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}body[data-v=ogladaj] #tvp{display:none}
#odul{display:grid;gap:14px;max-width:560px}#odul>div{display:grid;grid-template-columns:80px 1fr 1fr;gap:10px;align-items:end}#odul b{align-self:center;padding-top:20px}#odul select{width:100%;min-width:0}
#odup{container-type:size;position:relative;width:min(560px,100%);aspect-ratio:16/9;border-radius:12px;overflow:hidden;background:linear-gradient(160deg,#3d5a80,#98a9bd 55%,#e0c9a6);text-align:center;line-height:1.3}#odup span{position:absolute;left:50%;transform:translateX(-50%);padding:0 .3em;border-radius:.15em;white-space:nowrap}
#oduw{display:grid;gap:12px;width:min(560px,100%)}#oduw .fld{grid-template-columns:1fr auto;align-items:center}#oduw input[type=range]{grid-column:1/-1;width:100%;padding:0;height:22px;accent-color:var(--acc2);background:none;border:0}#oduw input[type=color]{width:60px;padding:3px}#oduw output{font-variant-numeric:tabular-nums}
#lo>div{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(284px,344px);gap:10px;overflow-x:auto;padding:3px 3px 6px;scrollbar-width:thin}#lo h2{font-size:15px;margin-bottom:6px}
.lo{position:relative;display:flex;background:var(--card);border-radius:12px}.lo .go{flex:1;height:auto;display:flex;gap:12px;align-items:center;text-align:left;background:none;padding:8px 48px 8px 8px;white-space:normal;font-weight:400;font-size:14px}.lo:hover{background:var(--up)}.lo .pst{width:44px;flex:none;border-radius:6px;padding:2px;font-size:0}.lo .go>span{flex:1;display:grid;gap:3px}.lo b{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.lo progress{height:4px}.lo .x{position:absolute;right:0;top:0;height:44px;width:44px;padding:0;background:none;color:var(--dim);font-size:26px;line-height:1}.lo .x:hover{background:#443d5e;color:inherit}.lo .x.tak,.lo .x.tak:hover{width:auto;padding:0 14px;background:#b3364a;color:#fff;font-size:15px;font-weight:600}
/* dymki i suwak tylko dla myszy: na iPadzie pierwsze dotknięcie pokazałoby dymek zamiast nacisnąć przycisk */
@media(hover:hover){#odb button:not(:disabled):not([aria-expanded=true]):hover::after{display:block}.odvo:hover #odv2{width:84px;opacity:1;margin-right:8px}}
@media(hover:none){#odb:not(.tv) #odv2{display:none}#odb.tv #odv2{width:84px;opacity:1;margin-right:8px}#odpas::before{content:"";position:absolute;inset:-12px 0 -6px}}
@media(max-width:760px){.oi{grid-template-columns:120px minmax(0,1fr)}#odb{padding-left:12px!important;padding-right:12px!important}#odb .row{gap:0}#odb button{width:38px;height:42px}#odb svg{width:25px;height:25px}#odz{display:none}#odmn,#odp,#odtv{bottom:158px!important;max-height:calc(100% - 230px)!important}#tvp{bottom:112px}}
/* na telefonie czas ma wlasna linie, zeby wszystkie przyciski zmiescily sie w jednym rzedzie */
@media(max-width:480px){#odd{order:-1;width:100%}#odb button,#odb #odqb{width:min(38px,9.2cqw);min-width:0;padding:0}#odqb b{padding:3px 1px;border-width:1.5px;font-size:10px}}
"""

# te same pola są w odtwarzaczu i w Ustawieniach
WYGLAD = r"""<label class="fld">Wielkość <output></output><input type="range" data-k="size" min="50" max="250" step="5"></label>
<label class="fld">Odległość od dołu <output></output><input type="range" data-k="pos" min="0" max="40" step="1"></label>
<label class="fld">Kolor <input type="color" data-k="color"></label>
<label class="fld">Tło <select data-k="bg"><option value="outline">obrys liter</option><option value="shadow">cień</option><option value="half">półprzezroczyste</option><option value="black">czarne</option><option value="none">brak</option></select></label>
<label class="fld">Czcionka <select data-k="font"><option value="sans">zwykła</option><option value="bold">pogrubiona</option><option value="serif">szeryfowa</option><option value="mono">maszynowa</option></select></label>
"""

HTML = r"""<div id="od" hidden><video id="odv" playsinline></video><div class="ods" id="ods1"></div><div class="ods" id="ods2"></div><div id="odm" role="status"></div><div id="odf" role="status" hidden></div>
<div class="odh" id="odt"><button type="button" id="odq">Wróć</button><b id="odn"></b></div>
<div class="odh" id="odb"><div id="odpas" role="slider" tabindex="0" aria-label="Miejsce w filmie" aria-valuemin="0"><i class="all"></i><i class="buf"></i><i class="pos"></i><span id="odg"></span><i class="dot"></i><span id="odx" hidden></span></div>
<div class="row"><button type="button" id="ody" aria-label="Odtwarzaj (spacja)"></button><button type="button" id="odo" aria-label="Następny odcinek (N)"></button>
<span class="odvo"><button type="button" id="odu" aria-label="Wycisz (M)"></button><input type="range" id="odv2" min="0" max="1" step="0.05" aria-label="Głośność"></span><span class="n" id="odd"></span><span class="n s" id="odz" title="O tej godzinie skończy się film, bez fragmentów, które zostaną pominięte"></span><span class="gap"></span>
<button type="button" id="odj" aria-label="Odcinki (E)" aria-expanded="false"></button><button type="button" id="odkb" aria-label="Napisy" aria-haspopup="true" aria-expanded="false"></button><button type="button" id="odqb" aria-label="Jakość" aria-haspopup="true" aria-expanded="false"></button><button type="button" id="odzr" aria-label="Zrzut ekranu (Z)"></button><button type="button" id="odt4" aria-label="Prześlij na telewizor (T)" aria-expanded="false" aria-pressed="false"></button><button type="button" id="ode" aria-label="Ustawienia" aria-expanded="false"></button><button type="button" id="odw" aria-label="Pełny ekran (F)"></button></div>
<select id="odk" aria-label="Napisy" hidden></select><select id="odqs" aria-label="Jakość" hidden></select></div>
<div id="odmn" role="menu" hidden></div>
<div id="odc" hidden></div><div id="odzk" role="status" hidden></div>
<div id="odtv" role="dialog" aria-label="Prześlij na telewizor" hidden><h2>Prześlij na telewizor</h2><p class="dim s" id="odts" role="status"></p><div id="odtl"></div><div id="odth"></div><button type="button" id="odtr">Szukaj ponownie</button>
<details><summary class="s">Nie widać telewizora?</summary><form id="odtf" class="stack" style="padding-top:12px"><p class="dim s">Telewizor musi być włączony i w tej samej sieci domowej co ten komputer. Możesz też wpisać jego adres IP z ustawień sieci w telewizorze.</p><div class="row"><input class="grow" id="odta" aria-label="Adres IP telewizora" placeholder="192.168.1.20" required><button class="main">Dodaj</button></div></form></details></div>
<div id="odi" role="dialog" aria-label="Odcinki" hidden><div class="row"><h2 class="gap" id="odin"></h2><select id="odis" aria-label="Sezon"></select><button type="button" id="odix">Zamknij</button></div><div class="l" id="odil"></div></div>
<div id="odre" role="dialog" aria-label="Streszczenie" hidden></div>
<div id="odp" hidden><h2>Dźwięk</h2>
<label class="fld">Ścieżka <select id="oda"></select></label>
<h2>Wygląd napisów</h2>
<!--WYGLAD--><button type="button" id="odr">Przywróć domyślny wygląd</button>
<h2>Odtwarzanie</h2>
<label class="fld">Strzałki przewijają o <output></output><input type="range" data-k="step" min="0" max="5" step="0.1"></label>
<label class="fld">Prędkość <select data-k="rate"><option>0.75</option><option>1</option><option>1.25</option><option>1.5</option><option>2</option></select></label>
<label class="ln s"><input type="checkbox" data-k="op"> Pomijaj openingi</label><label class="ln s"><input type="checkbox" data-k="ed"> Pomijaj endingi</label><label class="ln s"><input type="checkbox" data-k="next"> Włączaj następny odcinek</label>
<div class="stack dom"><h2>Zrzuty ekranu</h2><p class="s">Folder: <span class="dim" id="odzd" style="overflow-wrap:anywhere"></span></p><button type="button" id="odzb">Zmień folder</button></div>
<p class="dim s">Spacja: pauza. ← →: przewijanie. ↑ ↓: głośność. F: pełny ekran. T: telewizor. M: wycisz. N: następny odcinek. E: spis odcinków. S: pomiń opening lub ending. Z: zrzut ekranu. G i H: napisy wcześniej lub później o 0,1 s, z Shiftem o 1 s. Esc: wróć.</p></div></div>
<div id="tvp" hidden><button type="button" id="tvo" title="Otwórz pilota"></button><button type="button" class="sm" id="tvb"></button><button type="button" class="sm" id="tvx">Zakończ</button></div>
""".replace("<!--WYGLAD-->", WYGLAD)

USTAWIENIA = r"""<div class="stack" id="p_odtwarzanie"><h2>Język dźwięku</h2><p class="dim s">Film włączy się od razu w pierwszym języku, a gdy go nie ma w pliku, w drugim. Gdy nie ma żadnego, zostaje dźwięk ustawiony w pliku. Do wyboru są tylko języki z Twojej biblioteki.</p>
<div id="odul"></div><p class="dim s">Inny język wybrany w odtwarzaczu dotyczy tylko tego filmu lub serialu.</p>
<h2>Wygląd napisów</h2><div id="odup" aria-hidden="true"><span>Tak będą wyglądać napisy</span></div><div id="oduw"><!--WYGLAD--></div><div class="row"><button type="button" id="odur">Przywróć domyślny wygląd</button></div>
<p class="dim s">Wygląd zapisuje się sam na komputerze z Komado i jest taki sam w oknie, przeglądarce i na innych urządzeniach. Korzysta z niego też aplikacja na Samsunga, tylko wielkość ma własną. Aplikacja na dekoder ma własny wygląd napisów.</p><p class="s" id="odum" role="status"></p></div>
""".replace("<!--WYGLAD-->", WYGLAD)

JS = r"""
// ---------- odtwarzacz ----------
const{hms,watch,recent,recentShow,playerRoute,ODT}=(()=>{
const LOOK={size:100,pos:6,color:'#ffffff',bg:'outline',font:'sans'},KEY='odtwarzacz',AHEAD=40,
 // zapas poza przegladarka: z daleka do 5 minut filmu albo tyle, ile zniesie pamiec; na miejscu wystarczy chwila
 RESERVE=DALEKO?300:50,QMAX=(DALEKO?navigator.deviceMemory>=8||!navigator.deviceMemory&&!navigator.maxTouchPoints?400:120:32)*1e6,SID=Math.random().toString(36).slice(2);
let lookT=0;const S={step:5,rate:1,op:true,ed:true,next:true,vol:1,mute:false,audio:'',sub:'auto',q:0,...LOOK};try{Object.assign(S,JSON.parse(localStorage[KEY]||'{}'))}catch{}
const keep=()=>{localStorage[KEY]=JSON.stringify(S)},LK=Object.keys(LOOK),lookOf=o=>Object.fromEntries(LK.map(k=>[k,o[k]])),
 // wyglad napisow trzyma komputer z aplikacja, a localStorage to tylko kopia; lookT != 0 = zmiana czeka na zapis
 lookSave=()=>{clearTimeout(lookT);lookT=setTimeout(async()=>{const n=lookT;try{await api('odtwarzanie',{look:lookOf(S)})}catch(e){if(cur)flash(e.message);else $('odum').textContent=e.message}if(n===lookT)lookT=0},400)},
 lookTake=l=>{if(lookT)return;if(l){Object.assign(S,l);keep()}else if(LK.some(k=>S[k]!==LOOK[k]))lookSave()},sleep=t=>new Promise(r=>setTimeout(r,t)),box=$('od'),v=$('odv');
const hms=t=>{t=Math.max(0,Math.floor(t));const h=Math.floor(t/3600),m=Math.floor(t/60)%60,s=String(t%60).padStart(2,'0');return h?`${h}:${String(m).padStart(2,'0')}:${s}`:`${m}:${s}`};
// ksztalty z Material Icons (Apache 2.0)
const ico=d=>`<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="${d}"/></svg>`,PLAY=ico('M8 5v14l11-7z'),PAUSE=ico('M6 19h4V5H6zm8-14v14h4V5z'),
 LOW_='M3 9v6h4l5 5V4L7 9H3zm13.5 3A4.5 4.5 0 0 0 14 7.97v8.05A4.5 4.5 0 0 0 16.5 12z',LOW=ico(LOW_),VOL=ico(LOW_+'M14 3.23v2.06a7 7 0 0 1 0 13.42v2.06a9 9 0 0 0 0-17.54z'),
 MUTE=ico('M16.5 12A4.5 4.5 0 0 0 14 7.97v2.21l2.45 2.45c.03-.2.05-.41.05-.63zm2.5 0c0 .94-.2 1.82-.54 2.64l1.51 1.51A8.8 8.8 0 0 0 21 12a9 9 0 0 0-7-8.77v2.06A7 7 0 0 1 19 12zM4.27 3L3 4.27 7.73 9H3v6h4l5 5v-6.73l4.25 4.25c-.67.52-1.42.93-2.25 1.18v2.06a8.99 8.99 0 0 0 3.69-1.81L19.73 21 21 19.73l-9-9L4.27 3zM12 4L9.91 6.09 12 8.18V4z'),
 FULL=ico('M7 14H5v5h5v-2H7zM5 10h2V7h3V5H5zm12 7h-3v2h5v-5h-2zM14 5v2h3v3h2V5z'),SMALL=ico('M5 16h3v3h2v-5H5zm3-8H5v2h5V5H8zm6 11h2v-3h3v-2h-5zm2-11V5h-2v5h5V8z');
for(const[i,d]of Object.entries({odo:'M6 18l8.5-6L6 6zM16 6v12h2V6z',odj:'M3 6h14v2H3zm0 4.5h14v2H3zM3 15h8v2H3zm11-1.5v7l6-3.5z',
 odkb:'M19 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2zm-8 7H9.5v-.5h-2v3h2V13H11v1a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1v-4a1 1 0 0 1 1-1h3a1 1 0 0 1 1 1v1zm7 0h-1.5v-.5h-2v3h2V13H18v1a1 1 0 0 1-1 1h-3a1 1 0 0 1-1-1v-4a1 1 0 0 1 1-1h3a1 1 0 0 1 1 1v1z',
 odzr:'M12 8.8a3.2 3.2 0 1 0 0 6.4 3.2 3.2 0 0 0 0-6.4zM9 2L7.17 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-3.17L15 2zm3 15a5 5 0 1 1 0-10 5 5 0 0 1 0 10z',
 odt4:'M21 3H3a2 2 0 0 0-2 2v3h2V5h18v14h-7v2h7a2 2 0 0 0 2-2V5a2 2 0 0 0-2-2zM1 18v3h3a3 3 0 0 0-3-3zm0-4v2a5 5 0 0 1 5 5h2a7 7 0 0 0-7-7zm0-4v2a9 9 0 0 1 9 9h2A11 11 0 0 0 1 10z',
 ode:'M19.14 12.94c.04-.3.06-.61.06-.94 0-.32-.02-.64-.07-.94l2.03-1.58a.49.49 0 0 0 .12-.61l-1.92-3.32a.49.49 0 0 0-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94l-.36-2.54a.48.48 0 0 0-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96c-.22-.08-.47 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.05.3-.09.63-.09.94s.02.64.07.94l-2.03 1.58a.49.49 0 0 0-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61zM12 15.6A3.6 3.6 0 1 1 12 8.4a3.6 3.6 0 0 1 0 7.2z'}))$(i).innerHTML=ico(d);
let cur='',F=null,inside=false,gen=0,ctrl=null,ms=null,sb=null,mime='',mode='copy',aud=-1,q=0,target=null,want=true,flow=false,seekT=0,moved=false,
 segs={},free={},stay=false,cardK='',cardT=0,idleT=0,flashT=0,saved=0,delay=0;
let tv=null,tvAt=0,tvT=0,tvVol=0;      // tv = film gra na telewizorze, a ta strona jest pilotem
const now=()=>tv?Math.min(tv.pos+(tv.state==='gra'?(Date.now()-tvAt)/1000:0),tv.dur||1e9):target??v.currentTime,span=t=>{for(let i=0;i<v.buffered.length;i++)if(v.buffered.start(i)<=t+.05&&t<v.buffered.end(i))return[v.buffered.start(i),v.buffered.end(i)]};
const note=(t,...b)=>$('odm').replaceChildren(...(t===true?[el('div',{className:'spin'})]:t?[el('div',{className:'spin',hidden:b.length>0}),el('div',{textContent:t}),...b]:[]));
const flash=t=>{$('odf').textContent=t;$('odf').hidden=false;clearTimeout(flashT);flashT=setTimeout(()=>$('odf').hidden=true,900)};
const code=k=>el('div',{className:'s',textContent:'Kod błędu: '+k});
const fail=(t,k='K1',d=t)=>{gen++;light();ctrl?.abort();clearQ();lost=0;hold(false);report(k,d);flow=false;want=false;v.pause();ui();note(t,el('button',{type:'button',className:'main',textContent:'Spróbuj ponownie',onclick:()=>{const p=cur,t=now();cur='';open_(p,t||undefined)}}),el('button',{type:'button',className:'dom',textContent:'Otwórz w odtwarzaczu na komputerze',onclick:()=>api('biblioteka/pokaz',{path:cur,folder:false}).catch(e=>flash(e.message))}),code(k))};
// ---- pelny ekran ----
// Brave na iPadzie podstawia HTMLElement.requestFullscreen, ktore nie zwraca obietnicy i powieksza samo wideo, wiec bierzemy tylko prawdziwe z Element
const E_=Element.prototype,FS=E_.requestFullscreen||E_.webkitRequestFullscreen,fsEl=()=>document.fullscreenElement||document.webkitFullscreenElement||null;
const fsOn=async e=>{await FS.call(e)},fsOff=async()=>{await(document.exitFullscreen||document.webkitExitFullscreen).call(document)};
// bez prawdziwego zostaje systemowy odtwarzacz iPada; nie widzi on napisow strony, wiec dostaje je jako wlasna sciezke
let nat=false,track=null,own=-1;
// p = piosenka, jesli trwa opening albo ending
const high=q=>q.top||!!q.p&&[segs.op,segs.ed].some(g=>g&&(q.s+q.e)/2>=g[0]-.5&&(q.s+q.e)/2<=g[1]+.5);
const cue=q=>{if(!track)return;const c=new VTTCue(Math.max(0,q.s+delay),Math.max(0,q.e+delay),q.t.replace(/&/g,'&amp;').replace(/</g,'&lt;'));if(high(q))c.line=0;track.addCue(c)};
const cuesOff=()=>{if(track)for(const c of[...track.cues||[]])track.removeCue(c)};
v.addEventListener('webkitbeginfullscreen',()=>{nat=true;track=track||v.addTextTrack('subtitles','Napisy','pl');track.mode='showing';cuesOff();cues.forEach(cue)});
v.addEventListener('webkitendfullscreen',()=>{nat=false;if(track){cuesOff();track.mode='disabled'}ui();wake()});
v.onseeking=()=>{const t=v.currentTime;if(nat&&F&&target===null&&Math.abs(t-own)>.5&&!span(t))seek(t)};
// ---- strumien ----
const type=(m,f=F,a=aud)=>`video/mp4; codecs="${[m==='copy'?f.codec:'avc1.640029',a>=0&&'mp4a.40.2'].filter(Boolean).join(',')}"`;
const idle=()=>new Promise(r=>!sb||!sb.updating?r():sb.addEventListener('updateend',r,{once:true}));
// kody bledow: P polaczenie, K komputer z aplikacja, B przegladarka. Opisy sa tez w docs/instrukcja.md
const bad=(k,t,d='')=>Object.assign(Error(t),{kod:k,opis:d}),VERR=()=>v.error?`${v.error.code} ${v.error.message}`:'';
// zgloszenie idzie do dziennika aplikacji; gdy nie ma lacznosci, czeka na nia
let REP=[],repT=0;
const report=(kod,opis)=>{REP.push({kod,opis:String(opis).slice(0,300),plik:cur,pos:Math.round(now()),jakosc:mode==='copy'?'oryginał':(q||F?.height||'')+'p',czas:Date.now()});REP=REP.slice(-20);repSend()};
async function repSend(){clearTimeout(repT);const l=REP;if(!l.length)return;REP=[];try{const r=await fetch('/api/odtwarzacz/blad',{method:'POST',headers:{'X-Picker':'1'},body:JSON.stringify({teraz:Date.now(),bledy:l})});if(r.status>=502)throw 0}catch{REP=[...l,...REP].slice(-20);repT=setTimeout(repSend,15000)}}
// Film pobiera load(), a przegladarce podaje go feed(). Miedzy nimi jest kolejka Q calych kawalkow, wiec zerwane polaczenie
// nie rusza tego, co juz jest: load() laczy sie jeszcze raz i prosi o film od konca zapasu (qE)
let Q=[],qB=0,qE=0,lost=0,lostK='',kick=null,ran=false,held=false,noteK='';
const ahead=()=>Math.max(0,(span(v.currentTime)?.[1]??0)-v.currentTime),qEnd=()=>Q.length?qE:0,clearQ=()=>{Q=[];qB=0};
// dzieli strumien MP4 na naglowek (ftyp+moov) i kawalki (moof+mdat) z czasem obrazu w sekundach
function cutter(){let p=[],n=0,need=8,box=0,scale=0,t=null;
 const kids=(w,a,b)=>{const o={};while(a+8<=b){const l=w.getUint32(a);if(l<8)break;(o[w.getUint32(a+4)]??=[]).push([a+8,a+l]);a+=l}return o},K=x=>x.charCodeAt(0)*2**24+(x.charCodeAt(1)<<16)+(x.charCodeAt(2)<<8)+x.charCodeAt(3);
 return d=>{p.push(d);n+=d.length;const out=[];
  while(n>=need){if(p.length>1){const j=new Uint8Array(n);let o=0;for(const x of p){j.set(x,o);o+=x.length}p=[j]}
   const b=p[0],w=new DataView(b.buffer,b.byteOffset,n),len=w.getUint32(box),ty=w.getUint32(box+4);if(len<8)throw bad('K3','Komputer przysłał uszkodzony film.');
   if(n<box+len){need=box+len;break}
   const at=[box+8,box+len];   // obraz to zawsze pierwsza sciezka (-map w odtwarzacz.py)
   if(ty===K('moov')){const h=kids(w,...kids(w,...kids(w,...at)[K('trak')][0])[K('mdia')][0])[K('mdhd')][0][0];scale=w.getUint32(h+(w.getUint8(h)?20:12))}
   else if(ty===K('moof')){t=null;for(const f of kids(w,...at)[K('traf')]||[]){const c=kids(w,...f),i=c[K('tfhd')][0][0],x=c[K('tfdt')]?.[0][0];if(x!==undefined&&w.getUint32(i+4)===1)t=(w.getUint8(x)?w.getUint32(x+4)*2**32+w.getUint32(x+8):w.getUint32(x+4))/scale}}
   box+=len;if(ty===K('moov')||ty===K('mdat')){out.push({d:b.slice(0,box),t,head:ty===K('moov')});p=[b.subarray(box)];n-=box;box=0}
   need=box+8}
  return out}}
async function start(t){tvOff();const g=++gen;clearTimeout(seekT);ctrl?.abort();clearQ();qE=0;lost=0;hold(false);ran=false;target=t;flow=true;
 const n=N;if(n?.path===cur){dropNext();if(n.q.length&&n.a===aud&&n.mode===mode&&n.k===q&&n.t===t){Q=n.q;qB=n.size;qE=n.end;if(n.all)Q.push({end:true})}}if(!Q.length)note(true);
 try{const ty=type(mode);
  if(!ms||ms.readyState==='closed'||mime!==ty||v.error){ms=new MediaSource;const m=ms,u=URL.createObjectURL(m);await new Promise(r=>{m.addEventListener('sourceopen',r,{once:true});v.src=u});URL.revokeObjectURL(u);if(g!==gen)return;sb=m.addSourceBuffer(ty);mime=ty}
  else{await idle();if(g!==gen)return;if(ms.readyState==='open')sb.abort();sb.remove(0,Infinity);await idle();if(g!==gen)return}
  sb.timestampOffset=-F.offset;ms.duration=F.dur;own=v.currentTime=t;target=null;v.playbackRate=v.defaultPlaybackRate=+S.rate;if(want)play();
  if(!Q.at(-1)?.end)load(g,t);await feed(g)}
 catch(e){if(g!==gen)return;if(v.error||mode==='copy'&&!e.kod){report('B1',VERR()||e.name+': '+e.message);return recode()}fail(e.message,e.kod||'B2',e.opis??e.name+': '+e.message)}}
async function load(g,t){let n=0,dry=0,why='';
 for(;;){const c=ctrl=new AbortController,was=qE;let T=0,quiet=false,got=false;const wait=s=>{clearTimeout(T);T=setTimeout(()=>{quiet=true;c.abort()},s*1000)};
  try{wait(lost?Math.min(30,8+4*n):60);
   const r=await fetch('/api/odtwarzacz/film?'+new URLSearchParams({path:cur,t:Math.max(t,qE),a:aud,v:mode,q,s:SID}),{headers:{'X-Picker':'1'},signal:c.signal});if(g!==gen)return;
   // odpowiedz bez opisu bledu pochodzi od Tailscale, ktory nie dodzwonil sie do aplikacji
   if(!r.ok){const j=await r.json().catch(()=>null);if(g!==gen)return;if(!j?.error)throw bad('P3','',`HTTP ${r.status}`);throw bad('K1',j.error,`HTTP ${r.status}`)}
   const rd=r.body.getReader(),cut=cutter();
   for(;;){while(Math.max(0,qE-now())>RESERVE||qB>QMAX){clearTimeout(T);await sleep(300);if(g!==gen)return}
    wait(15);const{done,value}=await rd.read();if(g!==gen)return;if(done)break;
    if(!got){got=true;n=0;if(lost){report(lostK,`przerwa ${Math.round((Date.now()-lost)/1000)} s, wznowione (${why})`);lost=0;if(subI&&!subE)subs(now(),true)}}
    for(const x of cut(value)){Q.push(x);qB+=x.d.length;if(x.t!==null)qE=Math.max(qE,x.t-F.offset)}}
   clearTimeout(T);if(qE>=F.dur-15)return void Q.push({end:true});
   // strumien skonczyl sie za wczesnie: albo padl po drodze, albo plik jest uciety i kolejne proby nic nie dadza
   dry=qE>was+1?0:dry+1;if(dry>2){report('K2',`film kończy się na ${Math.round(qE)} s z ${Math.round(F.dur)} s`);return void Q.push({end:true})}
   throw bad('K2','','strumień skończył się za wcześnie')}
  catch(e){clearTimeout(T);if(g!==gen)return;c.abort();if(e.kod==='K1'||e.kod==='K3')return void Q.push({err:e});
   lostK=quiet?'P2':e.kod||'P1';why=quiet?'cisza na łączu':e.kod?e.opis:e.name+': '+e.message;if(!lost)lost=Date.now()}
  await Promise.race([sleep(Math.min(5000,400*2**n++)),new Promise(r=>kick=r)]);if(g!==gen)return}}
addEventListener('online',()=>kick?.());
async function feed(g){for(;;){const x=Q[0];if(!x||(x.err?ahead()>.5:ahead()>AHEAD)){await sleep(x?250:40);if(g!==gen)return;continue}
   if(x.err)throw x.err;if(x.end)break;
   if(x.head){await idle();if(g!==gen)return;if(ms.readyState==='open')sb.abort()}   // po wznowieniu resztki urwanego kawalka by przeszkadzaly
   if(!await put(x.d,g))return;Q.shift();qB-=x.d.length;
   const c=v.currentTime,b=v.buffered;if(!span(c))for(let i=0;i<b.length;i++)if(b.start(i)>c&&b.start(i)<c+3){v.currentTime=b.start(i)+.05;break}
   if(b.length&&b.start(0)<c-90){sb.remove(0,c-60);await idle();if(g!==gen)return}}
  if(!v.buffered.length)throw bad('K2','Nie udało się odtworzyć tego pliku.','brak obrazu w strumieniu');clearQ();if(ms.readyState==='open')ms.endOfStream();flow=false}
// Gdy zapas sie skonczyl, zbieramy kilka sekund, zanim film ruszy dalej: jedna przerwa zamiast ciaglego szarpania.
// Predkosc 0 zamiast pauzy, bo pauza znaczy tu, ze zatrzymal widz
function hold(on){if(held===on)return;held=on;v.playbackRate=on?0:+S.rate}
setInterval(()=>{if(!cur||!F||tv)return;if(held&&(!flow||ahead()>=8||Q[0]?.end||Q[0]?.err)){hold(false);note()}
 const s=lost&&flow&&ahead()<.5?(Date.now()-lost)/1000:0,k=!s?'':s<10?'a':'b';if(k===noteK)return;noteK=k;
 if(!k){if(flow&&(held||!span(v.currentTime)))note(true);else note();return}
 if(k==='a')note('Połączenie się zerwało. Łączę ponownie…');
 else note(DALEKO?'Nie mam połączenia z komputerem w domu. Film ruszy sam, gdy wróci.':'Aplikacja nie odpowiada. Uruchom ją, a film ruszy sam.',el('button',{type:'button',className:'main',textContent:'Połącz teraz',onclick:()=>kick?.()}),code(lostK))},300);
async function put(d,g){for(;;){await idle();if(g!==gen)return false;if(v.error)throw bad('B1','Przeglądarka nie umie odtworzyć tego pliku.',VERR());
 try{sb.appendBuffer(d);await idle();return g===gen}catch(e){if(e.name!=='QuotaExceededError')throw e;const c=v.currentTime;if(v.buffered.length&&v.buffered.start(0)<c-6){sb.remove(0,c-5);await idle()}await sleep(400)}}}
// jakosc: nizsza jest przeliczana na biezaco i ma gorna granice transferu. Oryginal zostaje, gdy i tak jest lzejszy
const DULL=new Set,plain=(f=F,a=aud)=>!!f.codec&&!DULL.has(f.codec)&&MediaSource.isTypeSupported(type('copy',f,a)),gb=k=>k?', ok. '+dec((k*3600/8e6).toFixed(1))+' GB/godz.':'';
function best(f,a){const ok=plain(f,a),can=Object.keys(f.rates).map(Number).filter(h=>h<=Math.max(f.height,360)&&(!ok||!f.rate||f.rates[h]<f.rate*.9)).sort((x,y)=>y-x),
 k=!S.q||ok&&f.rate&&f.rate<=f.rates[S.q]?0:can.find(h=>h<=S.q)||0;return{ok,can,k,mode:k||!ok?'h264':'copy'}}
const voice=f=>{const lng=l=>f.audio.find(a=>a.lang===l);return(S.pick&&S.pick.key===f.key&&lng(S.pick.lang)||f.audio.find(a=>a.i===f.pref)||S.audio&&lng(S.audio)||f.audio.find(a=>a.main)||f.audio[0])?.i??-1},
 whence=f=>f.watch.pos>5&&f.watch.pos<f.dur-10?f.watch.pos:0;
function quality(){const b=best(F,aud),{ok,can}=b;q=b.k;mode=b.mode;
 $('odqs').replaceChildren(el('option',{value:0,textContent:`oryginał ${F.height}p`+(ok?gb(F.rate):''),selected:!q}),...can.map(h=>el('option',{value:h,textContent:h+'p'+gb(F.rates[h]),selected:h===q})));state()}
// Przegladarka nie poradzila sobie z obrazem. Gdy ten film juz gral, zwykle pomaga otwarcie strumienia od nowa;
// jesli nie albo gdy blad wraca, ffmpeg zamienia obraz na H.264
let again_=0;
function recode(){if(!cur)return;if(mode==='h264')return fail('Nie udało się odtworzyć tego pliku.','B1',VERR());const t=now();if(moved&&Date.now()-again_>60000){again_=Date.now();return start(t)}mode='h264';flash('Przekodowuję obraz');start(t)}
v.onerror=()=>{if(cur&&v.error&&v.getAttribute('src')){report('B1',VERR());recode()}};
// Safari potrafi obiecac AV1, ktorego Mac nie umie odtworzyc: film jest wczytany, a obrazu nie ma i nie ma tez bledu
let dull=0;setInterval(()=>{const b=v.buffered,n=b.length;if(!cur||!F||tv||mode!=='copy'||v.readyState!==1||!n||b.end(n-1)-Math.max(v.currentTime,b.start(0))<8)return void(dull=0);if(++dull<4)return;
 dull=0;DULL.add(F.codec);report('B1','film wczytany, ale bez obrazu: '+F.codec);mode='h264';flash('Przekodowuję obraz');start(now())},1000);
const play=()=>{want=true;v.play().catch(e=>{if(e.name==='NotAllowedError'){light();want=false;note();ui();if(PAD())flash('Naciśnij raz dowolny klawisz albo kliknij, a film ruszy')}})};
function seek(t,by){if(!F)return;t=Math.min(Math.max(0,t),Math.max(0,F.dur-.5));if(tv){tv.pos=t;tvAt=Date.now();clearTimeout(seekT);seekT=setTimeout(()=>tvDo('seek',t),350);return ui()}if(!by)for(const k of['op','ed'])if(segs[k]&&t>=segs[k][0]&&t<segs[k][1])free[k]=true;
 stay=false;card();clearTimeout(seekT);const s=span(t),e=span(v.currentTime)?.[1];if(s||flow&&target===null&&e&&t>=e&&t<Math.max(e,qEnd())+8){ran=false;hold(false);target=null;own=v.currentTime=t}else{target=t;note(true);seekT=setTimeout(()=>{start(t)},180)}
 subsAt(t);ui();draw()}
// ---- napisy ----
const subsAt=t=>{if(subI&&!tv&&(t-delay<subA||!subE&&t-delay>subZ+30))subs(t)};
let subI='',cues=[],subA=0,subZ=0,subE=false,subC=null,shown='';
// more = po zerwaniu polaczenia: to, co juz jest, zostaje, a reszte bierzemy od ostatniej kwestii
async function subs(t,more){subC?.abort();if(!more){cues=[];cuesOff();shown='';draw()}if(!subI)return;const c=subC=new AbortController,had=new Set(cues.map(q=>q.s+q.t));if(!more)subA=subZ=Math.max(0,t-delay-20);subE=false;
 try{const r=await fetch('/api/odtwarzacz/napisy?'+new URLSearchParams({path:cur,s:subI,t:subI[0]==='x'?0:more?Math.max(subA,subZ-20):subA}),{headers:{'X-Picker':'1'},signal:c.signal});if(!r.ok){const j=await r.json().catch(()=>null);if(j)throw Error(j.error);throw TypeError()}if(subI[0]==='x')subA=0;
  const rd=r.body.pipeThrough(new TextDecoderStream).getReader();let rest='';for(;;){const{done,value}=await rd.read();if(c!==subC)return;if(done)break;const l=(rest+value).split('\n');rest=l.pop();
   for(const x of l){const q=JSON.parse(x),k=q.s+q.t;if(!had.has(k)){had.add(k);cues.push(q);if(nat)cue(q);subZ=Math.max(subZ,q.s)}}}subE=true}
 catch(e){if(c!==subC||e.name==='AbortError')return;if(e.name!=='TypeError')return flash(e.message);await sleep(3000);if(c===subC)subs(t,true)}}
// reczne przesuniecie, pamietane osobno dla kazdego pliku i kazdych jego napisow
const secs=x=>(x>0?'+':x<0?'−':'')+dec(Math.abs(x))+' s',shiftSet=x=>{delay=x;const o=$('odso');if(o){o.textContent=secs(x);$('odsz').disabled=!x}};
let shiftT=0;function shift(d){if(!F)return;if(!subI)return flash('Napisy są wyłączone');const f=F,s=subI,x=d&&Math.min(60,Math.max(-60,Math.round((delay+d)*10)/10));shiftSet(x);f.delays[s]=x;if(!$('odso'))flash('Napisy '+secs(x)+(x?x>0?' (później)':' (wcześniej)':''));shown='';subsAt(now());if(nat){cuesOff();cues.forEach(cue)}draw();
 clearTimeout(shiftT);shiftT=setTimeout(()=>{api('odtwarzacz/przesuniecie',{path:f.path,s,delay:x}).catch(e=>flash(e.message));if(tv&&F===f&&subI===s)tvDo('delay',x)},tv?1200:300)}
function draw(){const t=now()-delay,on=cur&&subI&&!tv?cues.filter(q=>t>=q.s&&t<q.e):[],demo=!on.length&&!$('odp').hidden,k=demo?'demo':JSON.stringify(on.map(q=>high(q)+q.t));if(k===shown)return;shown=k;
 const row=l=>[...new Set(l.map(q=>q.t))].slice(-4).map(x=>el('span',{textContent:x}));$('ods1').replaceChildren(...row(on.filter(q=>!high(q))),...(demo?[el('span',{textContent:'Tak będą wyglądać napisy'})]:[]));$('ods2').replaceChildren(...row(on.filter(high)));look()}
const edge=(n,b)=>[[n,0],[-n,0],[0,n],[0,-n],[n,n],[-n,-n],[n,-n],[-n,n]].map(([x,y])=>`${x}em ${y}em ${b}em #000`).join();
function dress(e){const d=e.style;d.fontSize=5*S.size/100+'cqh';d.color=S.color;d.fontFamily={serif:'Georgia,serif',mono:'Consolas,monospace'}[S.font]||'inherit';d.fontWeight=S.font==='bold'?800:500;d.textShadow=S.bg==='outline'?edge(.05,.03):S.bg==='shadow'?'.06em .08em .15em #000,0 0 .3em #000c':'none'}
const back=()=>S.bg==='half'?'#0009':S.bg==='black'?'#000':'none';
function look(){for(const i of['ods1','ods2']){dress($(i));for(const s of $(i).children)s.style.background=back()}
 $('ods1').style.bottom=box.classList.contains('idle')?S.pos+'cqh':`max(${S.pos}cqh,${$('odb').offsetHeight-25}px)`;$('ods2').style.top=box.classList.contains('idle')?'5cqh':'80px'}
// ---- wczesniejsze wczytanie nastepnego odcinka ----
// Przed napisami koncowymi pobieramy opis nastepnego odcinka i jego poczatek, wiec rusza bez czekania.
// Reszte dobiera load() od konca zapasu, tak samo jak po zerwanym polaczeniu
const EARLY=45,FIRST=30;let N=null;
const dropNext=()=>{const n=N;N=null;n?.c.abort()};
async function fetchNext(p){dropNext();const n=N={path:p,c:new AbortController,r:null,q:[],size:0,end:0,all:false};
 try{const r=await api('odtwarzacz/otworz',{path:p});if(n!==N||r.prepare)return;n.r=r;n.a=voice(r);const b=best(r,n.a);n.mode=b.mode;n.k=b.k;n.t=n.end=whence(r);if(r.id&&!CAT[r.id])api('episodes?id='+encodeURIComponent(r.id)).then(l=>{if(l.length){CAT[r.id]=l;thumb()}},()=>{});
  const x=await fetch('/api/odtwarzacz/film?'+new URLSearchParams({path:p,t:n.t,a:n.a,v:n.mode,q:n.k,s:SID+'n'}),{headers:{'X-Picker':'1'},signal:n.c.signal});if(!x.ok)return;
  const rd=x.body.getReader(),cut=cutter();while(n===N&&n.end-n.t<FIRST&&n.size<QMAX){const{done,value}=await rd.read();if(n!==N)return;if(done){n.all=n.end>=r.dur-15;break}
   for(const c of cut(value)){n.q.push(c);n.size+=c.d.length;if(c.t!==null)n.end=Math.max(n.end,c.t-r.offset)}}}
 catch{}finally{n.c.abort()}}   // bez zapasu odcinek otworzy sie zwyczajnie
// koniec ogladania: ending, po ktorym nic juz nie ma, a gdy go nie znamy, ostatnie sekundy
const credits=()=>segs.ed&&!tail()?segs.ed[0]:F.dur-Math.min(15,F.dur/10);
// ---- openingi, endingi i nastepny odcinek ----
async function findSegs(p){let bad=0;while(cur===p){try{const r=await api('odtwarzacz/segmenty?path='+encodeURIComponent(p));if(cur!==p)return;segs={op:r.op,ed:r.ed};marks();clock();if(!r.busy)return}catch{if(++bad>20)return}await sleep(3000)}}
const marks=()=>$('odg').replaceChildren(...['op','ed'].filter(k=>segs[k]).map(k=>{const[a,b]=segs[k],i=el('i',{className:'seg',title:k==='op'?'Opening':'Ending'});i.style.left=a/F.dur*100+'%';i.style.width=(b-a)/F.dur*100+'%';return i}));
function card(k='',...c){if(k===cardK)return;cardK=k;clearInterval(cardT);$('odc').hidden=!k;$('odc').replaceChildren(...c)}
let recapPlay=false;
function recap(path){const b=$('odre');if(!path){if(b.hidden)return;b.hidden=true;b.replaceChildren();if(recapPlay&&cur&&!tv)play();recapPlay=false;return wake()}
 menu();openList(false);panel(false);tvPanel(false);if(!tv&&want){recapPlay=true;want=false;v.pause();ui()}b.hidden=false;NOTKA.fill(b,path,btn('Oglądaj dalej',()=>recap(),'main'));wake()}
const btn=(t,f,c='')=>el('button',{type:'button',className:c,textContent:t,onclick:f});
const past=k=>{const t=segs[k][1]-(k==='op'?.5:0);free[k]=true;seek(t,true)},tail=()=>F.dur-segs.ed[1]>8;
function step(t){if(!F||target!==null)return;
 for(const[k,n]of[['op','opening'],['ed','ending']]){const s=segs[k];if(!s||t<s[0]||t>=s[1]-2||k==='ed'&&!tail())continue;
  if(S[k]&&!free[k]){past(k);card('undo'+k,el('div',{className:'row'},el('span',{textContent:'Pominięto '+n}),btn('Cofnij',()=>{seek(s[0]);free[k]=true})));cardT=setInterval(()=>card(),7000)}
  else card('skip'+k,btn('Pomiń '+n,()=>past(k),'main'));return}
 // z daleka najpierw caly biezacy odcinek, zeby nie zabierac mu lacza
 const c=credits();if(F.next&&t>=c-EARLY&&N?.path!==F.next.path&&(!DALEKO||t>=c||!flow||Q.at(-1)?.end))fetchNext(F.next.path);
 if(F.next&&!stay&&t>=c)return end(segs.ed&&!tail()&&S.ed?8:0);
 if(!cardK.startsWith('undo')&&!v.ended)card()}
function end(sec){const n=F.next;if(!n)return card('last',el('b',{textContent:F.kind==='series'?'To ostatni pobrany odcinek.':'Koniec filmu.'}),el('div',{className:'row'},btn('Wróć do biblioteki',()=>quit(),'main'),btn('Obejrzyj od początku',()=>{seek(0);play()})));
 if(cardK==='next')return;
 // sec = tyle trwa odliczanie; 0 = do konca filmu, bo wczesniej moglaby jeszcze byc scena
 const auto=S.next&&!stay,rest=()=>sec||v.ended?left:(F.dur-now())/S.rate,fill=el('i'),t=el('span'),b=el('button',{type:'button',className:'main',onclick:go},fill,t);let left=sec;const all=Math.max(.5,rest()),
  lab=()=>{const r=Math.max(0,rest());t.textContent=auto?`Odtwórz teraz (${Math.ceil(r)})`:'Odtwórz';if(auto)fill.style.transform=`scaleX(${Math.min(1,1-r/all)})`};lab();
 card('next',el('div',{className:'odnk'},el('div',{className:'th'}),el('div',{className:'tx'},el('span',{className:'dim s',textContent:'Następny odcinek'}),el('b'),el('span',{className:'dim s',textContent:`sezon ${n.season}, odcinek ${n.episode}`})),
  el('div',{className:'row'},b,...(auto?[btn('Zostań tutaj',()=>{stay=true;card();if(v.ended)end(0)})]:[]))));thumb();
 if(auto)cardT=setInterval(()=>{if(v.paused&&!v.ended)return;left-=.25;lab();if(rest()<=0&&(sec||v.ended))go()},250)}
// zdjecie i tytul odcinka z katalogu dochodza, gdy sie wczytaja; do tego czasu kadr serialu
function thumb(){const b=$('odc').querySelector('.odnk'),n=F?.next;if(!b||!n)return;const e=(CAT[n.id]||[]).find(e=>e.season===n.season&&e.episode===n.episode),u=[e?.thumb,n.background].filter(u=>/^https?:/.test(u||''));
 b.querySelector('b').textContent=n.kind==='series'?n.title||e?.name||n.name:n.name;const h=b.querySelector('.th'),next=()=>{const x=u.shift();h.hidden=!x;if(!x)return h.replaceChildren();const i=el('img',{alt:'',src:x});i.onerror=next;h.replaceChildren(i)};next()}
const label=x=>x.kind==='series'?`${x.name}, sezon ${x.season}, odcinek ${x.episode}${x.title?': '+x.title:''}`:x.name;
// obraz i dzwiek gasna lagodnie, a jasno robi sie, gdy nastepny odcinek juz gra (v.onplaying)
let loud=1,going=false;
const light=()=>{loud=1;going=false;box.classList.remove('cien')};
async function go(){const f=F;if(!f?.next||going)return;if(tv)return tvDo('next');going=true;card();if(!v.ended&&!v.paused){box.classList.add('cien');for(let i=7;i--;){loud=i/7;v.volume=S.vol*loud;await sleep(55)}}else box.classList.add('cien');
 if(F!==f||tv)return light();going=false;location.replace('#ogladaj/'+encodeURIComponent(f.next.path))}
// ---- zapisywanie miejsca ----
async function save(leave){if(!F||!moved||tv)return;saved=Date.now();const t=now(),b={path:cur,pos:t,dur:F.dur,end:v.ended||!!(segs.ed&&t>=segs.ed[0])};
 try{await fetch('/api/odtwarzacz/pozycja',{method:'POST',headers:{'X-Picker':'1'},body:JSON.stringify(b),keepalive:!!leave})}catch{}}
addEventListener('pagehide',()=>{if(cur)save(true)});
// ---- otwieranie i zamykanie ----
function stop(){const s=save(true);clearQ();lost=0;hold(false);noteK='';shotCard();tvOff();gen++;ctrl?.abort();subC?.abort();clearTimeout(seekT);card();recapPlay=false;recap();cur='';F=null;ms=sb=null;v.pause();v.removeAttribute('src');v.load();return s}
async function open_(p,at){if(N&&N.path!==p)dropNext();loud=1;going=false;cur=p;F=null;segs={};free={};stay=false;moved=false;want=true;delay=0;target=null;subI='';cues=[];shown='';$('odp').hidden=$('odtv').hidden=true;menu();$('ode').setAttribute('aria-expanded',false);box.hidden=false;card();marks();$('odn').textContent='';$('odo').hidden=$('odj').hidden=true;$('oda').replaceChildren();$('odqs').replaceChildren();$('odi').hidden=true;$('odj').setAttribute('aria-expanded',false);have=[];showList.k='';ui();wake();note(!N?.q.length);
 try{let r,again=at!==undefined;for(let n=0;;){try{r=N?.r||await api('odtwarzacz/otworz',{path:p,again})}catch(e){if(cur!==p)return;if(!e.net||++n>8)throw e;note('Łączę ponownie…');await sleep(2000);if(cur!==p)return;continue}if(cur!==p)return;if(!r.prepare)break;again=false;note('Przygotowuję odtwarzacz. To jednorazowa instalacja i potrwa kilka minut…');await sleep(2500);if(cur!==p)return}
  F=r;$('odn').textContent=label(F);$('odo').hidden=!F.next;$('odj').hidden=F.kind!=='series';
  lookTake(F.look);aud=voice(F);const al=F.audio.find(a=>a.i===aud)?.lang,L=F.subs.filter(s=>s.ok),of=(l,f)=>L.find(s=>s.lang===l&&s.forced===f);
  subI=(S.sub==='off'?null:S.sub!=='auto'?of(S.sub,false)||of(S.sub,true)||of(F.sub_lang,false):al===F.sub_lang?of(al,true):of(F.sub_lang,false)||L.find(s=>s.main&&!s.forced)||L.find(s=>!s.lang&&!s.forced))?.i||'';shiftSet(F.delays[subI]||0);
  const nm=x=>[x.name||(x.title?'':'nieznany język'),x.title,x.info].filter(Boolean).join(', ');
  $('oda').replaceChildren(...(F.audio.length?F.audio.map(a=>el('option',{value:a.i,textContent:nm(a),selected:a.i===aud})):[el('option',{textContent:'brak'})]));
  $('odk').replaceChildren(el('option',{value:'',textContent:'wyłączone'}),...F.subs.map(s=>el('option',{value:s.i,textContent:nm(s)+(s.forced?', wymuszone':'')+(s.ok?'':' (obrazkowe, nieobsługiwane)'),disabled:!s.ok,selected:s.i===subI})));
  quality();const t=at??whence(F);
  panel();const on=await api('tv/stan').catch(()=>({}));if(cur!==p)return;if(on.active){findSegs(p);tvOn(on);if(on.path!==p)await cast(on.id,t);return}
  if(at===undefined&&t)flash('Od '+hms(t));start(t);subs(t);findSegs(p)}
 catch(e){if(cur===p)fail(e.message,e.net?'P1':'K1')}}
// ---- spis odcinkow: tytuly i zdjecia z katalogu, a pliki z dysku ----
let have=[],CAT={},iSea=null;
async function openList(on){$('odi').hidden=!on;$('odj').setAttribute('aria-expanded',on);wake();if(!on||!F)return;menu();panel(false);tvPanel(false);const f=F;iSea=f.season;await save();showList();
 try{have=await api('odtwarzacz/odcinki?path='+encodeURIComponent(f.path));if(f===F)showList();
  if(f.id&&!CAT[f.id]){const l=await api('episodes?id='+encodeURIComponent(f.id));if(l.length)CAT[f.id]=l;if(f===F)showList()}}catch(e){if(f===F&&!have.length)flash(e.message)}}
async function polishList(l){const f=F,s=iSea;if(await polishEps(l,f.id,s)&&f===F&&s===iSea)showList()}
function showList(){if($('odi').hidden||!F)return;const cat=CAT[F.id]||[],file=e=>have.find(h=>h.season===e.season&&h.episode===e.episode),all=[...cat,...have.filter(h=>!cat.some(e=>e.season===h.season&&e.episode===h.episode)).map(h=>({season:h.season,episode:h.episode,name:'Odcinek '+h.episode}))];
 const S_=[...new Set(all.map(e=>e.season))].sort((a,b)=>(a===0)-(b===0)||a-b),l=all.filter(e=>e.season===iSea).sort((a,b)=>a.episode-b.episode),today=new Date().toISOString().slice(0,10),hs=seen(F);
 $('odin').textContent=F.name;$('odis').hidden=S_.length<2;$('odis').replaceChildren(...S_.map(s=>el('option',{value:s,textContent:s?'Sezon '+s:'Specjalne',selected:s===iSea})));
 $('odil').replaceChildren(...l.flatMap(e=>{const h=file(e),me=h?.path===cur,th=el('div',{className:'th',textContent:e.episode});if(/^https?:/.test(e.thumb)){const i=el('img',{src:e.thumb,alt:'',loading:'lazy'});i.onerror=()=>i.remove();th.append(i)}
  if(h?.pos>5&&h.dur)th.append(el('progress',{max:h.dur,value:h.pos}));const done=h?.done||epSeen(hs,e.season,e.episode),b=el('button',{type:'button',className:'oi',disabled:!h,onclick:()=>{if(me)openList(false);else location.replace('#ogladaj/'+encodeURIComponent(h.path))}},th,
  el('div',{className:'tx'},el('b',{textContent:e.episode+'. '+e.name}),el('span',{className:'dim s',textContent:[me&&'teraz oglądasz',e.runtime&&e.runtime+' min',!h&&(e.released>today||cat.length&&!e.released?'jeszcze nie wyszedł':'niepobrany')].filter(Boolean).join(', ')}),...(done?[el('span',{className:'own',textContent:'✓ obejrzany'})]:[]),...(e.overview?[el('span',{className:'ds',title:e.overview,textContent:e.overview})]:[])));
  if(me)b.setAttribute('aria-current','true');return h&&NOTKA.has(e)?[b,el('button',{type:'button',className:'sm odsp',textContent:'Podsumowanie',ariaLabel:'Podsumowanie tego, co było przed odcinkiem '+e.episode,onclick:()=>recap(h.path)})]:[b]}));
 const k=F.path+iSea+all.length;if(k!==showList.k){showList.k=k;const c=$('odil').querySelector('[aria-current]');$('odil').scrollTop=c?c.offsetTop-$('odil').offsetTop-90:0}polishList(cat.filter(e=>e.season===iSea))}
$('odj').onclick=()=>openList($('odi').hidden);$('odix').onclick=()=>openList(false);$('odis').onchange=e=>{iSea=+e.target.value;e.target.blur();showList()};
const quit=()=>{const k=F?.key,h=ODT.home?.();if(h){inside=false;location.hash=h}else if(inside){inside=false;history.back()}else location.hash='#biblioteka'+(k?'/'+encodeURIComponent(k):'')};
function playerRoute(p){if(p===cur)return;if(cur){const s=ODT.left=stop();if(!p)s.then(()=>{if(!inLib())return;if(libKey())libItem(libKey(),libItem.sea).catch(()=>{});else recent().catch(()=>{})})}
 if(p)open_(p);else{dropNext();light();box.hidden=true;inside=false;if(fsEl()===box)fsOff().catch(()=>{})}}
const watch=p=>{inside=true;location.hash='#ogladaj/'+encodeURIComponent(p)};
// ---- pasek i przyciski ----
// ile jeszcze potrwa ogladanie: bez fragmentow, ktore zostana pominiete, i z uwzglednieniem predkosci
const left=t=>{let s=F.dur-t;for(const k of['op','ed']){const g=segs[k];if(g&&S[k]&&!free[k]&&t<g[1]-2&&(k==='op'||tail()))s-=g[1]-Math.max(t,g[0])}return Math.max(0,s)/(tv?1:S.rate)};
const clock=()=>{$('odz').textContent=F?'koniec o '+new Date(Date.now()+left(now())*1000).toLocaleTimeString('pl',{hour:'2-digit',minute:'2-digit'}):''};setInterval(()=>{if(cur)clock()},5000);
const icon=(id,h)=>{const b=$(id);if(b.ico!==h){b.ico=h;b.innerHTML=h}};
function ui(){clock();const on=tv?tv.state!=='pauza':want&&!v.ended;const t=F?now():0,d=F?.dur||0,p=d?t/d*100:0,s=F&&!tv&&span(t);icon('ody',on?PAUSE:PLAY);$('ody').setAttribute('aria-label',on?'Pauza (spacja)':'Odtwarzaj (spacja)');$('odd').textContent=d?hms(t)+' / '+hms(d):'';const L=$('odpas');L.querySelector('.pos').style.width=p+'%';L.querySelector('.dot').style.left=p+'%';
 const b=L.querySelector('.buf');b.style.left=p+'%';b.style.width=s?(Math.max(s[1],qEnd())-t)/d*100+'%':0;L.setAttribute('aria-valuemax',Math.round(d));L.setAttribute('aria-valuenow',Math.round(t));L.setAttribute('aria-valuetext',hms(t));
 v.volume=S.vol*loud;v.muted=S.mute;const l=tv?(tv.vol??0)/100:S.mute?0:S.vol;icon('odu',l>.5?VOL:l?LOW:MUTE);$('odu').setAttribute('aria-label',l?'Wycisz (M)':'Włącz dźwięk (M)');if(document.activeElement!==$('odv2'))$('odv2').value=l;$('odu').disabled=$('odv2').disabled=!!tv&&tv.vol==null}
const open1=()=>['odre','odi','odtv','odp','odmn'].map($).find(e=>!e.hidden),PAD=()=>document.body.classList.contains('pad');
let touch=false,hid=false;
function wake(){box.classList.remove('idle');look();clearTimeout(idleT);idleT=setTimeout(()=>{if(want&&!v.paused&&!open1()&&(PAD()||!box.querySelector('select:focus,button:focus-visible'))){if(PAD()&&box.contains(document.activeElement))document.activeElement.blur();box.classList.add('idle');look()}},touch?4500:2800)}
const toggle=()=>{if(!F)return;if(tv){if(!['gra','pauza'].includes(tv.state))return;const go=tv.state==='pauza';tv.pos=now();tvAt=Date.now();tv.state=go?'gra':'pauza';tvDo(go?'play':'pause');return tvUi()}if(v.ended){seek(0);play()}else if(want){want=false;v.pause();save()}else play();ui();wake()};
const vol=d=>{if(tv)return tvSet((tv.vol??0)+Math.sign(d)*2);S.vol=Math.min(1,Math.max(0,Math.round((S.vol+d)*20)/20));S.mute=false;keep();ui();flash('Głośność '+Math.round(S.vol*100)+'%')},mute=()=>{if(tv){if(tv.vol)tvVol=tv.vol;return tvSet(tv.vol?0:tvVol||10)}S.mute=!S.mute;keep();ui()};
const full=()=>{if(fsEl())return fsOff().catch(()=>{});if(FS)return fsOn(box).catch(()=>flash('Przeglądarka nie pozwoliła na pełny ekran'));
 if(tv||!v.webkitEnterFullscreen)return flash('Ta przeglądarka nie ma pełnego ekranu');try{v.webkitEnterFullscreen()}catch{flash('Pełny ekran zadziała, gdy film się wczyta')}};
const by=n=>{if(!F)return;const a=Math.abs(n);flash((n>0?'+':'−')+(a<60?dec(a)+' s':dec(+(a/60).toFixed(1))+' min'));seek(now()+n)},arrow=(d,x=1)=>{const n=+S.step;if(!n)return flash('Przewijanie strzałkami jest ustawione na 0 s');by(d*n*x)};
v.ontimeupdate=()=>{if(!F)return;ui();step(v.currentTime);if(Date.now()-saved>5000&&!v.paused)save()};setInterval(()=>{if(cur&&F)draw()},80);
v.onplaying=()=>{if(held||going)return;box.classList.remove('cien');ran=moved=true;note();ui();wake()};v.onwaiting=()=>{if(!cur)return;if(DALEKO&&ran&&flow&&target===null)hold(true);if(!noteK)note(true)};v.onseeked=()=>{if(target===null&&v.readyState>2)note();draw()};v.oncanplay=()=>{if(target===null&&!held)note()};
v.onplay=()=>{want=true;ui()};v.onpause=()=>{const g=gen;setTimeout(()=>{if(g===gen&&cur&&v.paused&&!v.ended&&target===null){want=false;ui();wake()}},50)};
v.onended=()=>{save();ui();wake();cardK==='next'||end(5)};
v.onclick=()=>{if(!$('odre').hidden)recap();else if(!$('odmn').hidden)menu();else if(!$('odi').hidden)openList(false);else if(!$('odtv').hidden)tvPanel(false);else if(!$('odp').hidden)panel(false);else if(touch&&want&&!v.paused){clearTimeout(idleT);box.classList.add('idle');look()}else toggle()};v.ondblclick=()=>{if(!touch)full()};$('ody').onclick=toggle;$('odo').onclick=go;$('odu').onclick=mute;$('odw').onclick=full;$('odq').onclick=quit;
for(const n of['fullscreenchange','webkitfullscreenchange'])document.addEventListener(n,()=>{const f=!!fsEl();$('odw').innerHTML=f?SMALL:FULL;$('odw').setAttribute('aria-label',(f?'Zamknij pełny ekran':'Pełny ekran')+' (F)')});$('odw').innerHTML=FULL;box.onpointermove=wake;
// dotyk: pierwsze dotkniecie tylko pokazuje schowane przyciski, a kolejne w obraz je chowa. Mysz dziala jak dotad
box.addEventListener('pointerdown',e=>{touch=e.pointerType!=='mouse';hid=touch&&box.classList.contains('idle')&&!!e.target.closest('#odv,#odb,#odt');if(hid)e.stopPropagation();wake()},true);
box.addEventListener('click',e=>{if(hid&&e.detail){e.stopPropagation();e.preventDefault()}hid=false},true);
box.addEventListener('focusin',wake);box.addEventListener('click',e=>{const b=e.target.closest('button');if(b&&e.detail)b.blur()});
$('odv2').oninput=e=>{if(tv)return tvSet(e.target.value*100);S.vol=+e.target.value;S.mute=false;keep();ui()};$('odv2').onchange=e=>e.target.blur();
// menu napisow i jakosci: wybor trzymaja ukryte listy, a menu tylko je pokazuje. Dzwiek to zwykla lista w ustawieniach
const MENU={odkb:'odk',odqb:'odqs'};let opener=null;
function state(){$('odkb').classList.toggle('on',!!subI);$('odkb').disabled=!F.subs.length;icon('odqb',`<b>${q?q+'p':F.height>=2160?'4K':F.height+'p'}</b>`)}
const shiftBox=()=>{const b=(t,d,l)=>{const e=btn(t,()=>shift(d));e.setAttribute('aria-label',l);return e},z=btn('Wyzeruj',()=>shift(0));z.id='odsz';
 return el('div',{className:'odso'},el('div',{className:'row'},el('span',{className:'gap',textContent:'Przesuń w czasie'}),el('output',{id:'odso'})),el('div',{className:'bs'},b('−1 s',-1,'Napisy wcześniej o sekundę'),b('−0,1 s',-.1,'Napisy wcześniej o 0,1 sekundy'),b('+0,1 s',.1,'Napisy później o 0,1 sekundy'),b('+1 s',1,'Napisy później o sekundę')),z,el('span',{className:'dim s',textContent:'Minus pokazuje napisy wcześniej, plus później.'+(tv?' Telewizor na chwilę przerwie film.':matchMedia('(hover:hover)').matches?' Klawisze: G i H.':'')}))};
function menu(b,key){const m=$('odmn'),old=opener,back=!m.hidden&&m.contains(document.activeElement)&&(PAD()||document.activeElement.matches(':focus-visible'));opener=null;m.hidden=true;m.replaceChildren();old?.setAttribute('aria-expanded',false);if(back)old?.focus();if(!b||b===old||!F)return wake();
 openList(false);panel(false);tvPanel(false);const s=$(MENU[b.id]);opener=b;b.setAttribute('aria-expanded',true);m.setAttribute('aria-label',s.getAttribute('aria-label'));
 m.replaceChildren(el('h2',{textContent:s.getAttribute('aria-label')}),...[...s.options].map(o=>{const i=el('button',{type:'button',textContent:o.textContent,disabled:o.disabled,onclick:()=>{menu();if(s.value!==o.value){s.value=o.value;s.dispatchEvent(new Event('change'))}}});i.setAttribute('role','menuitemradio');i.setAttribute('aria-checked',o.selected);return i}),...(b.id==='odkb'&&subI?[shiftBox()]:[]));shiftSet(delay);
 m.hidden=false;if(key)m.querySelector('[aria-checked=true]')?.focus();wake()}
for(const i in MENU)$(i).onclick=e=>menu(e.currentTarget,!e.detail);
$('odmn').onkeydown=e=>{const d={ArrowDown:1,ArrowUp:-1}[e.key];if(!d)return;e.preventDefault();const l=[...$('odmn').querySelectorAll('button:enabled')];l[(l.indexOf(document.activeElement)+d+l.length)%l.length].focus()};
$('odqs').onchange=e=>{S.q=+e.target.value;keep();e.target.blur();quality();start(now())};
$('oda').onchange=e=>{aud=+e.target.value;S.audio=F.audio.find(a=>a.i===aud)?.lang||'';S.pick={key:F.key,lang:S.audio};keep();e.target.blur();tv?tvDo('audio',aud):start(now())};
$('odk').onchange=e=>{subI=e.target.value;shiftSet(F.delays[subI]||0);state();S.sub=subI?F.subs.find(s=>s.i===subI).lang||'auto':'off';keep();e.target.blur();tv?tvDo('subs',subI):subs(now())};
{const L=$('odpas'),at=e=>{const r=L.getBoundingClientRect();return Math.min(1,Math.max(0,(e.clientX-r.left)/r.width))},tip=e=>{if(!F)return;const x=at(e);$('odx').hidden=false;$('odx').style.left=x*100+'%';$('odx').textContent=hms(x*F.dur)};let drag=false;
 L.onpointermove=e=>{tip(e);if(drag){L.querySelector('.pos').style.width=L.querySelector('.dot').style.left=at(e)*100+'%'}};L.onpointerleave=()=>$('odx').hidden=true;L.onpointerdown=e=>{if(!F||e.button)return;drag=true;L.setPointerCapture(e.pointerId)};L.onpointerup=e=>{if(drag){drag=false;seek(at(e)*F.dur);L.blur()}};L.onpointercancel=()=>{drag=false;ui()}}
const KS=document.querySelectorAll('#odp [data-k],#oduw [data-k]');
function panel(on){if(on!==undefined){$('odp').hidden=!on;$('ode').setAttribute('aria-expanded',on);shown='';draw();wake()}
 for(const i of KS){const k=i.dataset.k,x=S[k],o=i.parentNode.querySelector('output');if(i.type==='checkbox')i.checked=x;else i.value=x;if(o)o.textContent=k==='size'||k==='pos'?x+'%':dec(x)+' s'}
 const p=$('odup').firstElementChild;dress(p);p.style.bottom=S.pos+'cqh';p.style.background=back()}
for(const i of KS)i.oninput=()=>{const k=i.dataset.k,x=i.type==='checkbox'?i.checked:i.type==='range'||k==='rate'?+i.value:i.value;S[k]=x;keep();if(k in LOOK)lookSave();clock();if(tv&&['op','ed','next'].includes(k))tvDo('options',{[k]:x});if(k==='rate'){v.defaultPlaybackRate=x;if(!held)v.playbackRate=x}panel();shown='';draw();look()};
// ---- zrzuty ekranu: sama klatka filmu, bez paska i napisow, zawsze na komputerze z aplikacja ----
let shotT=0,shotOn=false,shown_=-1;
// dokladny czas klatki, ktora jest na ekranie; currentTime wskazuje tylko gdzies w jej trakcie
{const f=(_,m)=>{shown_=m.mediaTime;v.requestVideoFrameCallback(f)};v.requestVideoFrameCallback?.(f)}
function shotCard(...c){clearTimeout(shotT);const k=$('odzk');if(!c.length&&k.contains(document.activeElement))document.activeElement.blur();k.hidden=!c.length;k.replaceChildren(...c);if(c.length)shotT=setTimeout(shotHide,8000)}
const shotHide=()=>{const k=$('odzk');if(k.matches(':hover')||k.contains(document.activeElement))shotT=setTimeout(shotHide,2000);else shotCard()};
async function shot(){if(!F||shotOn)return;if(tv)return flash('Zrzut zrobisz, gdy film gra tutaj');if(target!==null||v.readyState<2||!v.videoWidth)return flash('Poczekaj, aż film się wczyta');
 shotOn=true;const p=cur,t=Math.abs(shown_-v.currentTime)<.5?shown_:v.currentTime;
 try{const c=el('canvas',{width:v.videoWidth,height:v.videoHeight});c.getContext('2d').drawImage(v,0,0,c.width,c.height);flash('Robię zrzut…');
  const png=()=>c.toDataURL('image/png').split(',')[1],send=b=>api('zrzut',{path:p,t,...(b?{png:b}:{})});let r;
  // przy nizszej jakosci i przez dostep zdalny aplikacja bierze te sama klatke prosto z pliku, w pelnej rozdzielczosci
  if(mode==='h264'||DALEKO)try{r=await send()}catch{r=await send(png())}else r=await send(png());
  if(cur!==p)return;shotCard(c,el('b',{textContent:'Zapisano zrzut'}),el('span',{className:'dim s',title:r.folder,textContent:r.file.replace('/',' / ')}),
   el('div',{className:'row'},...(ZRZ.CAN?[btn('Kopiuj',()=>ZRZ.copy(r.file).then(()=>flash('Skopiowano'),()=>flash('Przeglądarka nie pozwoliła skopiować')))]:[]),btn('Wszystkie zrzuty',()=>location.hash='#zrzuty','gal')));$('odf').hidden=true}
 catch(e){if(cur===p)flash(e.message)}finally{shotOn=false}}
$('odzr').onclick=shot;
// ---- telewizor: Samsung i Android TV ----
const tvDo=(d,value)=>api('tv/rozkaz',{do:d,value}).catch(e=>flash(e.message)),tvSet=x=>{tv.vol=Math.round(Math.min(100,Math.max(0,x)));ui();flash('Głośność telewizora '+tv.vol+'%');clearTimeout(tvSet.t);tvSet.t=setTimeout(()=>{if(tv)tvDo('volume',tv.vol)},150)};
const tvBox=(t,sub,...b)=>$('odm').replaceChildren(el('b',{textContent:t}),el('span',{className:'dim',textContent:sub}),el('div',{className:'row'},...b));
function tvOff(){tv=null;clearTimeout(tvT);$('odb').classList.remove('tv');$('odt4').setAttribute('aria-pressed',false)}
function tvOn(x){dropNext();light();gen++;ctrl?.abort();subC?.abort();clearTimeout(seekT);card();target=null;v.pause();v.removeAttribute('src');v.load();ms=sb=null;tv=x;tvAt=Date.now();$('odb').classList.add('tv');$('odt4').setAttribute('aria-pressed',true);tvUi();clearTimeout(tvT);tvT=setTimeout(tvPoll,700)}
function tvUi(){const s=tv.state;tvBox(({gra:'Gra na: ',pauza:'Pauza na: ',napisy:'Przygotowuję napisy dla: '}[s]||'Łączę się z: ')+tv.device,s==='napisy'?'Przy dużym pliku może to potrwać do minuty.':tv.note||(tv.recoded?'Urządzenie nie zna formatu tego filmu, więc obraz jest przeliczany do 1080p.':s==='gra'||s==='pauza'?'Oryginalna jakość obrazu':''),btn('Zakończ i oglądaj tutaj',tvHere));ui();draw()}
async function tvHere(){const t=now();clearTimeout(tvT);await tvDo('stop');want=true;start(t);subs(t)}
async function tvPoll(){let r;try{r=await api('tv/stan')}catch{r=null}if(!tv)return;const c=cur;
 if(r&&!r.active){const t=r.pos||now(),done=F&&t>=F.dur-20;tvOff();want=false;ui();tvBox(r.error||r.note||'Przesyłanie zakończone.','',...(r.error?[btn('Spróbuj ponownie',()=>cast(r.id,t),'main')]:[]),...(done?[]:[btn('Oglądaj tutaj od '+hms(t),()=>{want=true;start(t);subs(t)},r.error?'':'main')]),btn('Wróć do biblioteki',()=>quit()));return}
 if(r){if(r.path!==c){location.replace('#ogladaj/'+encodeURIComponent(r.path));return}const keepPos=Date.now()-tvAt<1500&&Math.abs(r.pos-now())>5,p=now();tv={...r,pos:keepPos?p:r.pos};tvAt=Date.now()-(keepPos?1:0);if($('oda').value!==String(r.audio)&&r.audio>=0){aud=r.audio;$('oda').value=aud}tvUi()}
 tvT=setTimeout(tvPoll,1000)}
async function cast(id,t){const f=F;if(!f)return;await save();if(f!==F)return;tvPanel(false);const name=TVS.find(x=>x.id===id)?.name||tv?.device||'';tvOn({active:true,state:'laczenie',device:name,id,path:cur,pos:t,dur:f.dur,vol:null});
 try{const r=await api('tv/start',{id,path:cur,t,a:aud,s:subI,delay,op:S.op,ed:S.ed,next:S.next,look:{size:S.size,color:S.color,bg:S.bg,font:S.font}});if(f===F&&tv)tv={...r,device:r.device||name}}catch(e){if(f===F){tvOff();fail(e.message)}}}
let TVS=[];
const tvList=()=>$('odtl').replaceChildren(...TVS.map(d=>el('button',{type:'button',onclick:()=>cast(d.id,now())},d.name,el('small',{textContent:d.how+', '+d.id}))));
async function tvFind(ip){if(!F)return;const b=$('odtr');b.disabled=true;$('odts').textContent=ip?'Sprawdzam ten adres…':'Szukam urządzeń w sieci domowej…';
 try{TVS=await api('tv/szukaj',{path:cur,s:subI,ip});$('odts').textContent=TVS.length?'Wybierz, gdzie ma grać film.':'Nie znalazłem telewizora ani dekodera. Sprawdź, czy telewizor jest włączony i w tej samej sieci co komputer, albo wpisz jego adres IP poniżej.'}catch(e){$('odts').textContent=e.message}b.disabled=false;tvList();try{tvHelp(await api('tv/pomoc'))}catch{}}
// co przeszkadza: zapora na tym komputerze albo telewizor, ktory jest w sieci, ale nie przyjmuje filmow
function tvHelp(r){const x=[];for(const d of r.nieme)x.push(el('p',{className:'dim s',textContent:'Widzę „'+d.name+'” ('+d.id+'), ale nie przyjmuje filmów. W ustawieniach telewizora poszukaj menedżera połączeń urządzeń (Device Connection Manager) i zezwól temu komputerowi.'}));
 if(r.zapora&&!DALEKO){const b=btn('Odblokuj w zaporze',async()=>{b.disabled=true;try{tvHelp(await api('tv/zapora',{}));flash('Zapora odblokowana');tvFind()}catch(e){flash(e.message);b.disabled=false}},'main');x.push(el('p',{className:'dim s',textContent:'Zapora Windows może nie wpuścić telewizora po film. Windows poprosi o zgodę, a dostęp dostaną tylko urządzenia z sieci domowej.'}),b)}
 $('odth').replaceChildren(...x)}
function tvPanel(on){$('odtv').hidden=!on;$('odt4').setAttribute('aria-expanded',on);wake();if(on){menu();openList(false);panel(false);tvList();tvFind()}}
$('odt4').onclick=()=>tvPanel($('odtv').hidden);$('odtr').onclick=()=>tvFind();$('odtf').onsubmit=e=>{e.preventDefault();tvFind($('odta').value)};
// pasek w reszcie aplikacji, gdy film gra na telewizorze
let pillT=0;async function pill(){clearTimeout(pillT);let r=null;try{r=await api('tv/stan')}catch{}const on=!!r?.active;$('tvp').hidden=!on;if(on){const n=r.path.split(/[\\/]/).pop(),p=r.state==='pauza';$('tvo').replaceChildren(el('b',{textContent:r.title||n}),el('span',{className:'dim s',textContent:(p?'Pauza na: ':'Gra na: ')+r.device}));$('tvo').onclick=()=>watch(r.path);$('tvb').textContent=p?'Wznów':'Pauza';$('tvb').onclick=async()=>{await tvDo(p?'play':'pause');setTimeout(pill,700)};$('tvx').onclick=async()=>{await tvDo('stop');setTimeout(pill,700)}}
 pillT=setTimeout(pill,on?3000:20000)}
pill();addEventListener('hashchange',()=>setTimeout(pill,300));
$('ode').onclick=()=>{menu();tvPanel(false);openList(false);panel($('odp').hidden)};$('odr').onclick=$('odur').onclick=()=>{Object.assign(S,LOOK);keep();lookSave();panel();shown='';draw()};
const esc=()=>{if(!$('odre').hidden)recap();else if(!$('odmn').hidden)menu();else if(!$('odi').hidden)openList(false);else if(!$('odtv').hidden)tvPanel(false);else if(!$('odp').hidden)panel(false);else quit()},list_=()=>{if(F?.kind==='series')openList($('odi').hidden)},skip=()=>{for(const x of['op','ed'])if(segs[x]&&now()>=segs[x][0]&&now()<segs[x][1])return past(x)};
document.addEventListener('keydown',e=>{if(!cur||$('pk').open||e.ctrlKey||e.metaKey||e.altKey)return;const k=e.key.length===1?e.key.toLowerCase():e.key,t=e.target;
 if(k==='Escape'){e.preventDefault();if(!fsEl()||open1())esc();return}
 if(t.closest?.('#odp,#odtv,#odmn,#odre')||t.tagName==='SELECT'||(k===' '||k==='Enter')&&t.tagName==='BUTTON'&&t.matches(':focus-visible'))return;
 const f={' ':toggle,k:toggle,ArrowLeft:()=>arrow(-1),ArrowRight:()=>arrow(1),ArrowUp:()=>vol(.05),ArrowDown:()=>vol(-.05),f:full,t:()=>tvPanel($('odtv').hidden),m:mute,n:go,e:list_,s:skip,z:shot,g:()=>shift(e.shiftKey?-1:-.1),h:()=>shift(e.shiftKey?1:.1)}[k];
 if(!f)return;e.preventDefault();if(e.repeat&&!k.startsWith('Arrow')&&k!=='g'&&k!=='h')return;f();wake()},true);
// ---- ostatnio ogladane ----
async function recent(l){recent.l=l||await api('odtwarzacz/ostatnie');recentShow()}
// kadr i „Ogladaj dalej” trzymaja sie rodzaju wybranego nad biblioteka
function recentShow(){const k=recent.k=tag.k;let l=(recent.l||[]).filter(x=>!k||kindOf(shelf.find(m=>m.key===x.key)||x)===k);KADR.shelf(l[0]);l=l.slice(1);$('lo').hidden=!l.length;if(!l.length)return $('lo').replaceChildren();
 // szeroki kadr, a gdy go nie ma, plakat
 const wide=x=>{const d=el('div',{className:'th'}),put=(u,next)=>{if(!/^https?:/.test(u||''))return next?.();const i=el('img',{src:u,alt:'',loading:'lazy'});i.onerror=()=>{i.remove();next?.()};d.prepend(i)};put(x.background,()=>put(x.poster));if(x.pos>5)d.append(el('progress',{max:x.dur||1,value:x.pos,ariaLabel:'Obejrzano'}));return d};
 $('lo').replaceChildren(el('h2',{textContent:'Oglądaj dalej'}),el('div',{},...l.map(x=>{const del=el('button',{type:'button',className:'x',textContent:'×',title:'Usuń z tej listy',onclick:guard(async()=>{if(!del.classList.contains('tak'))return ask(true);clearTimeout(t);recent(await api('odtwarzacz/zapomnij',{key:x.key}))}),onblur:()=>ask(false)});let t;
  // pierwsze klikniecie pyta, drugie usuwa; pytanie znika po 4 s albo po zjechaniu z karty
  const ask=on=>{clearTimeout(t);del.classList.toggle('tak',on);del.textContent=on?'Usunąć?':'×';del.setAttribute('aria-label',(on?'Potwierdź usunięcie z listy: ':'Usuń z listy: ')+x.name);if(on)t=setTimeout(ask,4000,false)};ask(false);
  return el('div',{className:'lo',m:x,onmouseleave:()=>ask(false)},el('button',{type:'button',className:'go',title:label(x),onclick:()=>watch(x.path)},wide(x),el('b',{textContent:x.name}),el('span',{className:'dim s',textContent:[x.kind==='series'&&`sezon ${x.season}, odcinek ${x.episode}`,x.pos>5?`zostało ${Math.max(1,Math.round((x.dur-x.pos)/60))} min`:x.kind==='series'&&'następny do obejrzenia'].filter(Boolean).join(', ')})),del)})))}
// to, czego uzywa tryb telewizorowy (tryb_tv.py)
// ---- Ustawienia: jezyk dzwieku osobno dla filmow, seriali i anime ----
async function prefs(){try{prefsShow(await api('odtwarzanie'))}catch(e){$('odum').textContent=e.message}}
function prefsShow(r){lookTake(r.look);panel();$('odum').textContent='';const all=Object.values(r.langs).flat();
 $('odul').replaceChildren(...[['film','Filmy'],['serial','Seriale'],['anime','Anime']].map(([k,t])=>{const L=r.langs[k],mine=r.audio[k]||[];
  if(!L.length&&!mine.length)return el('div',{},el('b',{textContent:t}),el('span',{className:'dim s',style:'grid-column:2/-1;align-self:center;padding-top:20px',textContent:r.busy?'Sprawdzam pliki w bibliotece…':'Nie ma jeszcze plików z podanym językiem dźwięku.'}));
  const pick=n=>{const o=[...L.filter(l=>!n||l.code!==mine[0]).map(l=>[l.code,l.name]),...(mine[n]&&!L.some(l=>l.code===mine[n])?[[mine[n],(all.find(l=>l.code===mine[n])?.name||r.names[mine[n]]||mine[n])+' (brak w bibliotece)']]:[])];
   const s=el('select',{disabled:!!n&&!mine[0],onchange:()=>{const x=[...mine];x[n]=s.value;if(!n&&!s.value)x.length=0;
    api('odtwarzanie',{audio:{[k]:[...new Set(x.filter(Boolean))]}}).then(prefsShow,e=>{prefs().then(()=>$('odum').textContent=e.message)})}},el('option',{value:'',textContent:n?'brak':'jak w pliku'}),...o.map(([v,x])=>el('option',{value:v,textContent:x})));
   s.value=mine[n]||'';s.setAttribute('aria-label',`${t}: ${n?'drugi':'pierwszy'} język`);return el('label',{className:'fld s'},n?'2. miejsce':'1. miejsce',s)};
  return el('div',{},el('b',{textContent:t}),pick(0),pick(1))}))}
const ODT={prefs,FS,fsEl,fsOn,fsOff,toggle,vol,by,arrow,esc,skip,wake,full,list:list_,panel:open1};
return{hms,watch,recent,recentShow,playerRoute,ODT}})();
"""
