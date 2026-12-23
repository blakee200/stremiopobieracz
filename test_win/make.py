import os,json,subprocess,numpy as np
FF=os.environ['FF'];sr=16000
d=r'C:\lab\Seriale\Zażółć (2020)\Season 01';os.makedirs(d,exist_ok=True)
json.dump({"movie_dir":r"C:\lab\Seriale","series_dir":r"C:\lab\Seriale","addons":[]},open(r'C:\lab\config.json','w'))
def mus(seed,sec):
    r=np.random.default_rng(seed);out=[]
    while sum(map(len,out))<sec*sr:
        t=np.arange(int(sr*r.choice([.2,.4])))/sr;f=r.choice([220,262,294,330,392,440,523,587,659])
        out.append(sum(np.sin(2*np.pi*f*m*k*t)/k for k in range(1,5) for m in r.choice([.5,1,1.5,2],2))*np.exp(-3*t)*.12)
    return np.concatenate(out)[:int(sec*sr)]
open(r'C:\lab\s.srt','w',encoding='utf-8').write('\n'.join(f"{i+1}\n00:{t//60:02}:{t%60:02},000 --> 00:{t//60:02}:{t%60+3:02},000\nŻółw {t}\n" for i,t in enumerate(range(0,320,5))))
for n,(pre,post,vc) in {1:(20,3,['libx264','-preset','ultrafast']),2:(45,3,['libx265','-preset','ultrafast','-pix_fmt','yuv420p10le'])}.items():
    a=np.concatenate([mus(n*7,pre),mus(100,60),mus(n*7+1,180),mus(200,60),mus(n*7+2,post)])
    open(r'C:\lab\a.raw','wb').write((a*20000).astype('<i2').tobytes())
    subprocess.run([FF,'-v','error','-y','-f','lavfi','-i','testsrc2=s=640x360:r=12','-f','s16le','-ar',str(sr),'-ac','1','-i',r'C:\lab\a.raw','-i',r'C:\lab\s.srt','-map','0','-map','1','-map','2','-c:v',*vc,*(['-pix_fmt','yuv420p'] if n==1 else []),'-c:a','ac3','-c:s','srt','-metadata:s:s:0','language=pol','-t',str(len(a)/sr),d+rf'\Zażółć S01E0{n}.mkv'],check=True)
