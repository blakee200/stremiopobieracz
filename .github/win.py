import sys,csv,time,shutil,statistics,subprocess,threading,os
from pathlib import Path
sys.path.insert(0,'.')
n=__import__('napisy');n.SILNIK=Path.home()/'Żółw łąka'/'venv';n.MOWA=n.SILNIK.parent/'mowa'
def fmt(t):
    t=max(0,round(t*1000));return f'{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02},{t%1000:03}'
c=[]
for v,a,b,l in csv.reader(open('speech.csv')):
    if v=='plkJ45_-pMk' and l!='NO_SPEECH':
        a,b=float(a)-900,float(b)-900;k=max(1,round((b-a)/3.5));c+=[(a+i*(b-a)/k,a+(i+1)*(b-a)/k-.05) for i in range(k)]
obce=[]
for v,a,b,l in csv.reader(open('speech.csv')):
    if v=='phrYEKv0rmw' and l!='NO_SPEECH':obce.append((float(a)-900,float(b)-900))
def save(p,x):p.write_text(''.join(f'{i+1}\n{fmt(a)} --> {fmt(b)}\nZażółć {i}\n\n' for i,(a,b) in enumerate(x)),encoding='utf-8')
t=time.time();n.przygotuj_silnik();print('silnik',n.python_silnika(),n.assy().exists(),round(time.time()-t));print(n.lapse()[0],'silero:',n.lapse()[2]);print(n.ffmpeg())
D=Path('Łódź (2020)');D.mkdir();v=D/'Gęś & „jaź” (2020).mkv'
subprocess.run([n.ffmpeg()[0],'-v','error','-y','-ss','900','-i','film.mp4','-t','900','-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','ac3',str(v)],check=True)
class B:
    nazwa='Test'
    def szukaj(s,p,i,j):return s.l
    def pobierz(s,f,dst):shutil.copyfile(f,dst)
i=dict(typ='movie',tytul='x',rok=2020,sezon=None,odcinek=None,imdb='')
for nazwa,x in (('przesuniete',[(a+7.3,b+7.3) for a,b in c]),('fps',[(a*25/23.976+2,b*25/23.976+2) for a,b in c]),('obce',obce)):
    s=Path(nazwa+'.srt');save(s,x);b=B();b.l=[(0,s,False,nazwa)];z=time.time();k={'jezyk':'pl'}
    w=n.obsluz(v,k,[b],nadpisz=True,opis_pliku=i);o=n.czasy(n.cel(v,'pl'))
    print('WYNIK',nazwa,w,k.get('ocena'),f'{time.time()-z:.1f}s','blad',round(statistics.median(abs(p-q[0]) for p,q in zip(o,c)),2),flush=True)
n.z_wyprzedzeniem(v,'pl',lambda:False);print('WYNIK tlo',n.plik_dzwieku(v).exists());n.przerwano=lambda:True
try:n.dopasuj(v,Path('fps.srt'),Path('.'));print('WYNIK anulowanie: nie zadziałało')
except n.Przerwane:print('WYNIK anulowanie ok')
print('WYNIK ffsubsync',end=' ');n.przerwano=lambda:False;print(n.ffsubsync(n.dzwiek(v),Path('fps.srt'),Path('ff.srt')))
