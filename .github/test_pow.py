import os,sys,tempfile,threading,time,json,urllib.request
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
tmp=Path(tempfile.mkdtemp())
os.environ.update(PICKER_CONFIG=str(tmp/'config.json'),PICKER_FAST='1',PICKER_PORT='8799',PICKER_NO_BROWSER='1')
sys.path.insert(0,sys.argv[1])
SIZE=101<<20
class H(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def do_GET(s):
        if 'zle' in s.path: return s.send_error(404)
        s.send_response(200);s.send_header('Content-Type','video/x-matroska');s.send_header('Content-Length',str(SIZE));s.end_headers()
        if 'wolno' in s.path: time.sleep(2)
        b=bytes(1<<20)
        try:
            for _ in range(101): s.wfile.write(b)
        except OSError: pass
f=ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=f.serve_forever,daemon=True).start()
B=f'http://127.0.0.1:{f.server_port}/'
import stremio_picker as p, powiadomienia as w
p.DATA_DIR=tmp/'dane'; p.online=lambda:True
got=[]; real=w.pokaz
def show(*a):
    got.append(a[1:3])
    if os.name=='nt': real(*a)
w.pokaz=show; w.DOSTEPNE=True
d=tmp/'filmy';d.mkdir()
def add(items):
    out=[]
    for n,(path,info) in enumerate(items):
        k=f'{path}{info}';p.STREAMS[k]={'url':B+path+f'?{abs(hash(k))}','title':'1080p'};out.append({'stream':k,'info':info})
    r=p.new_download({'folder':str(d),'sub':'nie','items':out,'parallel':2});assert not r['errors'],r
def ep(n,s=1):return {'id':'tt1','kind':'series','title':'Frieren & <Żółć> "x"','season':s,'episode':n}
def film(t):return {'id':t,'kind':'movie','title':t,'year':'2020'}
def wait(n,extra=1.5):
    e=time.time()+90
    while (len(got)<n or p.busy()) and time.time()<e: time.sleep(.1)
    time.sleep(extra)
    r=got[:];got.clear();print(r);assert len(r)==n,[(j['label'],j['status'],j['error']) for j in p.JOBS.values()];return r
add([('ok',ep(1)),('ok',ep(2)),('zle',ep(3)),('wolno',ep(4))]); r=wait(1); assert '3 z 4' in r[0][1] and 'udały się: 3' in r[0][1]
add([('ok',film('Dobry')),('zle',film('Zły'))]); r=wait(2); assert {x[0].split(':')[0] for x in r}=={'Gotowe','Nie udało się'}
add([('ok',ep(1,2))]); r=wait(1); assert 'S02E01' in r[0][0]
# ponowienie nieudanego i anulowanie
j=next(j for j in p.JOBS.values() if j['label'].startswith('Zły')); p.retry(j); r=wait(1); assert 'Nie udało' in r[0][0]
add([('wolno',film('Anulowany'))]); time.sleep(.5); list(p.JOBS.values())[-1]['cancel']=True; wait(0,4)
# anulowany ostatni odcinek nie blokuje podsumowania reszty
add([('ok',ep(1,3)),('wolno',ep(2,3))]); time.sleep(1); list(p.JOBS.values())[-1]['cancel']=True; r=wait(1); assert 'S03E01' in r[0][0]
# wyłączone
p.save_notify({'on':False}); got.clear(); add([('ok',film('Cicho'))]); wait(0,3)
# blad powiadomienia nie psuje pobrania
p.save_notify({'on':True}); got.clear()
def boom(*a): raise OSError('x')
w.pokaz=boom; add([('ok',film('Boom'))]); time.sleep(4); assert list(p.JOBS.values())[-1]['status']=='gotowe'
w.pokaz=show
for x in ('A\x00\x1f\u202e<b>&"\' 😀 '+'ż'*400,): 
    import xml.dom.minidom as m; m.parseString(w.xml(x,x,'http://a/?a=1&b=2"'))
    if os.name=='nt': real(p.DATA_DIR,x,x,'http://127.0.0.1:1/#pobieranie')
print('OK')
