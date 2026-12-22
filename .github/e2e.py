# test kolejki: zabicie aplikacji w trakcie, wznowienie, zmiana zrodla. Uzycie: e2e.py <folder aplikacji>
import hashlib,json,os,re,subprocess,sys,tempfile,threading,time,urllib.request,urllib.error
from http.server import *
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
APP=Path(sys.argv[1]).resolve(); FP,AP=9333,8933; B=f'http://127.0.0.1:{FP}'
D=Path(tempfile.mkdtemp()); OUT=D/'out'; OUT.mkdir(); SECRET='TAJNYKLUCZRD123'
CH=bytes(range(256))*4096; N=60; reqs=[]; slow=True
WANT=hashlib.sha256(CH*N).hexdigest()
class H(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def j(s,o):
        d=json.dumps(o).encode();s.send_response(200);s.send_header('Content-Length',str(len(d)));s.end_headers();s.wfile.write(d)
    def do_GET(s):
        p=s.path
        m=re.search(r'/stream/series/tt1(?::|%3A)1(?::|%3A)(\d+)',p)
        if m:
            e=int(m[1]);k=['','ok','err','stall','rd','dead','ok','ok'][e]
            mk=lambda kind,i:{'name':'[RD+] X\n1080p','title':f'Show.S01E0{e} 1080p src{i}','url':f'{B}/f/{SECRET}/{kind}/{e}{i}.mkv'}
            return s.j({'streams':[mk(k,1),mk('dead' if e==5 else 'ok',2),mk('dead' if e==5 else 'ok',3)]})
        m=re.search(r'/f/\w+/(\w+)/(\d+)\.mkv',p)
        if not m: return s.j({})
        kind=m[1];rng=s.headers.get('Range');reqs.append((kind,m[2],rng))
        if kind in('err','dead'):s.send_response(500);s.end_headers();return
        if kind=='rd':s.send_response(302);s.send_header('Location',B+'/videos/downloading_v2.mp4');s.end_headers();return
        a=int(rng[6:-1]) if rng else 0;tot=N<<20
        s.send_response(206 if rng else 200);s.send_header('Content-Type','video/x-matroska');s.send_header('Content-Length',str(tot-a));s.end_headers()
        try:
            while a<tot:
                o=a%len(CH);c=CH[o:o+(1<<20)-o%(1<<20)];s.wfile.write(c);a+=len(c)
                if kind=='stall':
                    for _ in range(100):time.sleep(.3);s.wfile.write(b'x')
                time.sleep(.1 if slow else .002)
        except OSError:pass
srv=ThreadingHTTPServer(('127.0.0.1',FP),H);srv.daemon_threads=True;threading.Thread(target=srv.serve_forever,daemon=True).start()
(D/'c.json').write_text(json.dumps({'addons':[{'name':'X','url':B+'/a/manifest.json'}]}))
env=dict(os.environ,PICKER_CONFIG=str(D/'c.json'),PICKER_PORT=str(AP),PICKER_CINEMETA=B,PICKER_GITHUB=B,PICKER_NO_BROWSER='1',PICKER_KONSOLA='1',PICKER_RD_WAIT='1',PICKER_RD_SWITCH='2',PICKER_STALL='2',PICKER_FAST='1',PYTHONUTF8='1',PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1')
log=open(D/'log','ab')
def api(p,b=None):
    r=urllib.request.Request(f'http://127.0.0.1:{AP}/api/{p}',headers={'X-Picker':'1'},data=None if b is None else json.dumps(b).encode())
    return json.load(urllib.request.urlopen(r,timeout=20))
def run():
    p=subprocess.Popen([sys.executable,str(APP/'stremio_picker.py')],env=env,stdout=log,stderr=log)
    for _ in range(60):
        try:api('jobs');return p
        except OSError:time.sleep(.25)
    raise SystemExit('nie wstala: '+(D/'log').read_text('utf-8'))
ok=True
def check(n,c,x=''):
    global ok;ok&=bool(c);print('OK ' if c else 'ZLE',n,x if not c else '')
def wait(f,t=40):
    end=time.time()+t
    while time.time()<end:
        if f():return True
        time.sleep(.2)
    return False
p=run();items=[]
try:
    for e in range(1,8):
        s=api(f'streams?kind=series&id=tt1:1:{e}')['streams']
        items.append({'stream':s[0]['id'],'alts':[x['id'] for x in s[1:]],'info':{'kind':'series','title':'Żółw','season':1,'episode':e,'id':'tt1'}})
    print(api('download',{'items':items,'folder':str(OUT),'sub':'nie','parallel':3}))
    J=lambda:{int(x['label'][-1]):x for x in api('jobs')}
    check('odcinek 1 ma ponad 40 MB',wait(lambda:J()[1]['done']>42<<20),J())
    p.kill();p.wait();time.sleep(.5)
    q=D/'kolejka.json';check('kolejka zapisana',q.exists())
    if os.name=='nt' or sys.platform=='darwin':check('klucz zaszyfrowany',SECRET.encode() not in __import__('base64').b64decode(q.read_bytes()))
    n=len(reqs);slow=False;p=run()
    check('wszystkie wrocily',len(J())==7,J())
    wait(lambda:all(x['status'] in('gotowe','błąd') for x in J().values()))
    j=J();check('1-4,6,7 gotowe',all(j[e]['status']=='gotowe' for e in(1,2,3,4,6,7)),j)
    for e in(1,2,3,4,6,7):
        f=Path(j[e]['path']);check(f'E{e} plik identyczny',f.exists() and hashlib.sha256(f.read_bytes()).hexdigest()==WANT)
    r=[x for x in reqs[n:] if x[1]=='11'];check('E1 wznowiony od srodka',r and r[0][2],r)
    for e in(2,3,4):check(f'E{e} zmienil zrodlo',j[e]['src'],j[e]);print('   ',j[e]['src'])
    check('E5 blad po wszystkich zrodlach',j[5]['status']=='błąd' and '3 z 3' in j[5]['src'],j[5])
    check('brak smieci .part',len(list(OUT.rglob('*.part')))==0,list(OUT.rglob('*.part')))
    p.kill();p.wait();p=run();j=J();check('po restarcie zostal tylko blad',list(j)==[5] and j[5]['status']=='błąd',j)
    m=len(reqs);api('retry',{'id':j[5]['id']});check('Ponow probuje od pierwszego',wait(lambda:len(reqs)>m) and reqs[m][1]=='51',reqs[m:])
    wait(lambda:J()[5]['status']=='błąd');api('forget',{'id':j[5]['id']});check('Usun z listy',not J() and not q.exists())
finally:
    p.kill();p.wait();log.close()
    if not ok:print((D/'log').read_text('utf-8',errors='replace')[-3000:])
sys.exit(not ok)
