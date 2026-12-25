"""Skalowanie obrazu w odtwarzaczu do rozdzielczości ekranu: osobny model dla anime i osobny dla zdjęć aktorskich.

Modele to niezmienione pliki GLSL w formacie mpv, uruchamiane na karcie graficznej przez WebGL2:
  skalowanie-anime-*.txt  Anime4K v4 (bloc97, licencja MIT)
  skalowanie-film.txt     FSRCNNX 8-0-4-1 (igv, licencja LGPL 3.0); potem lekkie wyostrzenie RCAS z AMD FSR 1 (licencja MIT)
Źródło: paczka npm @mpv-easy/anime4k, w której są kopie z github.com/bloc97/Anime4K i github.com/igv/FSRCNN-TensorFlow.
"""
from pathlib import Path

MODELE = ("anime-1", "anime-2", "film")        # anime-2 = dokładniejszy, anime-1 = lżejszy, dla słabszych kart


def model(nazwa):
    return Path(__file__).with_name(f"skalowanie-{nazwa}.txt").read_bytes() if nazwa in MODELE else None


JS = r"""
// ---------- skalowanie obrazu (skalowanie.py) ----------
const UPSCALER=(()=>{
const SHARP=.6,VS='#version 300 es\nout vec2 pos;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);pos=p;gl_Position=vec4(p*2.-1.,0,1);}',
 HEAD='#version 300 es\nprecision highp float;precision highp int;precision highp sampler2D;in vec2 pos;out vec4 wynik;\n',
 // Catmull-Rom w 9 probkach: ostre powiekszenie koloru i dopasowanie do ekranu
 CUB='vec4 cub(sampler2D t,vec2 p){vec2 s=vec2(textureSize(t,0)),x=p*s,c=floor(x-.5)+.5,f=x-c,a=f*(-.5+f*(1.-.5*f)),b=1.+f*f*(-2.5+1.5*f),d=f*(.5+f*(2.-1.5*f)),e=f*f*(-.5+.5*f),g=b+d,m=(c+d/g)/s,l=(c-1.)/s,h=(c+2.)/s;'+
  'return texture(t,vec2(l.x,l.y))*a.x*a.y+texture(t,vec2(m.x,l.y))*g.x*a.y+texture(t,vec2(h.x,l.y))*e.x*a.y+texture(t,vec2(l.x,m.y))*a.x*g.y+texture(t,m)*g.x*g.y+texture(t,vec2(h.x,m.y))*e.x*g.y+texture(t,vec2(l.x,h.y))*a.x*e.y+texture(t,vec2(m.x,h.y))*g.x*e.y+texture(t,h)*e.x*e.y;}\n',
 Y='const vec3 Y=vec3(.2126,.7152,.0722);\n',
 LUMA=HEAD+Y+'uniform sampler2D A;void main(){wynik=vec4(dot(texture(A,pos).rgb,Y),0,0,1);}',
 // ostrzy tylko tyle, ile wytrzyma lokalny kontrast, wiec nie robi bialych obwodek
 RCAS='uniform float ostrosc;float rcas(vec2 p,float e){vec2 s=1./vec2(textureSize(B,0));float b=texture(B,p-vec2(0,s.y)).r,d=texture(B,p-vec2(s.x,0)).r,f=texture(B,p+vec2(s.x,0)).r,h=texture(B,p+vec2(0,s.y)).r,'+
  'mn=min(min(b,d),min(f,h)),mx=max(max(b,d),max(f,h)),l=max(-min(mn,e)/max(4.*mx,1e-4),(1.-max(mx,e))/min(4.*mn-4.,-1e-4));l=max(-.1875,min(l,0.))*ostrosc;return(l*(b+d+f+h)+e)/(4.*l+1.);}\n',
 // A = obraz z filmu (wiersze od gory), B = wynik modelu. Przy B>ekranu srednia z 4 punktow, zeby krawedzie nie migotaly
 OUT=HEAD+CUB+Y+'uniform sampler2D A,B;uniform vec2 px;uniform bool luma;uniform float zoom;'+RCAS+'void main(){vec2 p=vec2(pos.x,1.-pos.y);vec4 b;if(zoom>1.01)b=cub(B,p);else if(zoom>.99)b=texture(B,p);else{vec2 o=px*.25;b=(texture(B,p+o)+texture(B,p-o)+texture(B,p+vec2(o.x,-o.y))+texture(B,p+vec2(-o.x,o.y)))*.25;}'+
  'if(luma){b.r=rcas(p,b.r);vec3 a=cub(A,p).rgb;b.rgb=a+(b.r-dot(a,Y));}wynik=vec4(clamp(b.rgb,0.,1.),1);}';
// plik mpv -> kolejne przebiegi: naglowek //!KLUCZ wartosc, potem funkcja hook()
function parse(txt){const P=[];let p=null,head=false;for(const l of txt.split(/\r?\n/)){const m=/^\/\/!(\w+)\s+(.*)$/.exec(l);
  if(m){if(!head){p={bind:[],code:[],w:1};P.push(p);head=true}const[,k,x]=m;if(k==='BIND')p.bind.push(x.trim()==='HOOKED'?'MAIN':x.trim());else if(k==='WIDTH')p.w=/\s2 \*/.test(x)?2:1;else if(k==='SAVE'||k==='HOOK')p[k]=x.trim()}
  else{head=false;if(p)p.code.push(l)}}return P}
function make(cv){const gl=cv.getContext('webgl2',{alpha:false,antialias:false,depth:false,desynchronized:false,powerPreference:'high-performance',failIfMajorPerformanceCaveat:true});
 if(!gl||!gl.getExtension('EXT_color_buffer_float')&&!gl.getExtension('EXT_color_buffer_half_float'))return null;
 // przegladarka bez karty graficznej udaje ja procesorem, a wtedy film by sie zacinal
 const kar=gl.getExtension('WEBGL_debug_renderer_info');if(kar&&/swiftshader|llvmpipe|basic render/i.test(gl.getParameter(kar.UNMASKED_RENDERER_WEBGL)))return null;
 const vs=sh(gl.VERTEX_SHADER,VS),fb=gl.createFramebuffer(),progs=new Map;let chain=null,src=null,T={},size='';
 gl.bindVertexArray(gl.createVertexArray());gl.disable(gl.DITHER);
 function sh(t,s){const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);return o}
 function prog(fs){let p=progs.get(fs);if(!p){const f=sh(gl.FRAGMENT_SHADER,fs);p=gl.createProgram();gl.attachShader(p,vs);gl.attachShader(p,f);gl.linkProgram(p);p.fs=f;p.u={};progs.set(fs,p)}return p}
 const check=p=>{if(!p.ok){if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error('GLSL: '+(gl.getShaderInfoLog(p.fs)||gl.getProgramInfoLog(p)));p.ok=true}},at=(p,n)=>n in p.u?p.u[n]:p.u[n]=gl.getUniformLocation(p,n);
 const filt=l=>{for(const[k,x]of[[gl.TEXTURE_MIN_FILTER,l],[gl.TEXTURE_MAG_FILTER,l],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,x)};
 function tex(id,w,h,lin,fmt=gl.RGBA16F){let t=T[id];if(!t){t=T[id]={t:gl.createTexture(),w,h};gl.bindTexture(gl.TEXTURE_2D,t.t);gl.texStorage2D(gl.TEXTURE_2D,1,fmt,w,h);filt(lin?gl.LINEAR:gl.NEAREST)}return t}
 const drop=()=>{for(const k in T)gl.deleteTexture(T[k].t);T={}};
 function pass(p,to,binds){check(p);gl.useProgram(p);let n=0;for(const[k,t]of binds){gl.activeTexture(gl.TEXTURE0+n);gl.bindTexture(gl.TEXTURE_2D,t.t);gl.uniform1i(at(p,k),n++);gl.uniform2f(at(p,k+'_size'),t.w,t.h)}
  gl.bindFramebuffer(gl.FRAMEBUFFER,to?fb:null);if(to)gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,to.t,0);gl.viewport(0,0,to?to.w:cv.width,to?to.h:cv.height);gl.drawArrays(gl.TRIANGLES,0,3)}
 const source=p=>HEAD+[...new Set(p.bind)].map(b=>`uniform sampler2D ${b};uniform vec2 ${b}_size;\n#define ${b}_pt (1./${b}_size)\n#define ${b}_pos pos\n#define ${b}_mul 1.\n#define ${b}_tex(q) texture(${b},q)\n#define ${b}_texOff(o) texture(${b},pos+vec2(o)/${b}_size)\n`).join('')+'#define HOOKED_tex MAIN_tex\n#define HOOKED_pos pos\n'+p.code.join('\n')+'\nvoid main(){wynik=hook();}';
 return{gl,
  load(txt){chain=parse(txt);chain.luma=chain[0].HOOK==='LUMA';for(const p of chain)p.p=prog(source(p));prog(OUT);if(chain.luma)prog(LUMA);drop();size=''},
  // karta moze skompilowac shadery w tle; do tego czasu gra zwykly obraz
  ready(){const e=gl.getExtension('KHR_parallel_shader_compile');return!e||[...progs.values()].every(p=>p.ok||gl.getProgramParameter(p,e.COMPLETION_STATUS_KHR))},
  draw(img,w,h,W,H){if(size!==w+'x'+h){drop();size=w+'x'+h}if(cv.width!==W)cv.width=W;if(cv.height!==H)cv.height=H;
   const s=tex('src',w,h,true,gl.RGBA8);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,s.t);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,img);
   const L=chain.luma?'LUMA':'MAIN',N={[L]:s};if(chain.luma){N.LUMA=tex('luma',w,h,true);pass(prog(LUMA),N.LUMA,[['A',s]])}
   chain.forEach((p,i)=>{const main=N[L],b=p.bind.map(k=>[k,N[k]]),base=p.w===2?b.at(-1)[1]:main,to=p.SAVE||L,o=tex(i,base.w*p.w,base.h*p.w,to===L||to==='STATSMAX');pass(p.p,o,b);N[to]=o});
   const o=N[L],p=prog(OUT);check(p);gl.useProgram(p);gl.uniform2f(at(p,'px'),1/W,1/H);gl.uniform1i(at(p,'luma'),chain.luma?1:0);gl.uniform1f(at(p,'zoom'),W/o.w);gl.uniform1f(at(p,'ostrosc'),SHARP);pass(p,null,[['A',s],['B',o]])},
  free(){drop();chain=null;size='';cv.width=cv.height=1}}}
return{make}})();
"""
