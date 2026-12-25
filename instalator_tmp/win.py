import json,os,subprocess,sys,time,urllib.request,urllib.parse,shutil,threading
from pathlib import Path
T=Path(os.environ['RUNNER_TEMP'])/'próba ł';(T/'Filmy').mkdir(parents=True);M=T/'Mangi'
subprocess.run([sys.executable,'instalator_tmp/gen.py',str(M)],check=True)
sys.path.insert(0,'.')
import manga
manga.otworz(T/'manga.json')
bad=0
def ok(c,t):
    global bad;print('ok  ' if c else 'ZLE ',t,flush=True);bad+=not c
def jpeg(*a):return b''
S=manga.serie(str(M));ok(sorted(S)==['Akira','Berserk','Solo Leveling','Vinland Saga','Yotsuba'],S.keys())
for n,l in S.items():
    p=manga.sciezka(str(M),l[0]['file']);t=manga.tom(p);b,ty=manga.strona(p,1,jpeg);ok(len(t['pages'])>4 and len(b)>1000,f'{n} {l[0]["file"]} {len(t["pages"])} {ty} {len(b)}')
os.unlink(M/'Akira 01.pdf');ok(True,'PDF nie jest zablokowany')
d=M/'Vinland Saga'/'Rozdział 1'
subprocess.run(['7z','a',str(M/'Siodemka 01.cb7'),str(d)],check=True,stdout=subprocess.DEVNULL)
(T/'q').mkdir()
c=subprocess.run([os.path.join(os.environ['SystemRoot'],'System32','tar.exe'),'-xvf','-'],cwd=T/'q',stdin=open(M/'Siodemka 01.cb7','rb'),capture_output=True);print('Z POLSKIM FOLDEREM',c.returncode,c.stderr[:400],os.listdir(T/'q'))
os.unlink(M/'Siodemka 01.cb7');subprocess.run(['7z','a',str(M/'Siodemka 01.cb7'),'.'],cwd=d,check=True,stdout=subprocess.DEVNULL)
t=manga.tom(M/'Siodemka 01.cb7');ok(len(t['pages'])==11,'cb7 '+str(t['pages'][:2]))
subprocess.run([sys.executable,'-m','pip','download','rarfile','--no-binary',':all:','--no-deps','-d',str(T/'r')],stdout=subprocess.DEVNULL)
subprocess.run(['tar','-xf',str(next((T/'r').glob('*.tar.gz'))),'-C',str(T/'r')])
tar=os.path.join(os.environ['SystemRoot'],'System32','tar.exe');print(subprocess.run([tar,'--version'],capture_output=True,text=True).stdout)
for r in sorted((T/'r').rglob('*.rar')):
    if r.name in('rar3-comment-plain.rar','rar5-quick-open.rar','rar5-solid.rar','rar3-solid.rar','rar5-comment.rar','rar3-old.rar','rar5-blake.rar'):
        o=T/'o'/r.stem;o.mkdir(parents=True);c=subprocess.run([tar,'-xf',str(r),'-C',str(o)],capture_output=True,text=True,errors='replace');print(r.name,c.returncode,len([x for x in o.rglob('*') if x.is_file()]),c.stderr[:120])
# prawdziwy serwer: dodanie z polskimi znakami, strona PDF i usuniecie
env={**os.environ,'PICKER_CONFIG':str(T/'c'/'config.json'),'PICKER_PORT':'8797','PICKER_NO_BROWSER':'1','PICKER_KONSOLA':'1'};(T/'c').mkdir()
(T/'c'/'config.json').write_text(json.dumps({'movie_dir':str(T/'Filmy'),'series_dir':str(T/'Seriale'),'anime_dir':str(T/'Anime')}))
P=subprocess.Popen([sys.executable,'stremio_picker.py'],env=env,stdout=open(T/'log','w'),stderr=subprocess.STDOUT)
def req(p,data=None):
    r=urllib.request.Request('http://127.0.0.1:8797/api/manga'+p,data,{'X-Picker':'1'})
    with urllib.request.urlopen(r,timeout=60) as o:return o.read()
for _ in range(40):
    time.sleep(1)
    try:
        if b'id="boot"' not in urllib.request.urlopen('http://127.0.0.1:8797/').read():break
    except OSError:pass
r=json.loads(req('/plik?'+urllib.parse.urlencode({'name':'Żółć – Rozdział 3.cbz'}),(M/'Solo Leveling'/'Solo Leveling - Chapter 001.cbz').read_bytes()));ok(r['series']=='Żółć –' or r['series'].startswith('Żółć'),r)
L=json.loads(req(''));ok(L['dir']==str(M),L['dir']);ok(any(x['file']==r['file'] for x in L['items']),'jest na liscie')
ok(len(req('/strona?'+urllib.parse.urlencode({'file':r['file'],'n':2})))>1000,'strona');req('/strona?'+urllib.parse.urlencode({'file':r['file'],'n':2,'mini':1}))
x=json.loads(req('',json.dumps({'do':'delete','files':[r['file'],'Vinland Saga/Rozdział 1']}).encode()));ok(x['errors']==[] and not (M/r['series']).exists() and not d.exists(),x)
P.kill();print(open(T/'log',encoding='utf-8',errors='replace').read()[-800:]);print('bledy',bad);sys.exit(bad>0)
