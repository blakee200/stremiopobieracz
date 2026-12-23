import sys,time,subprocess,tempfile,shutil
from pathlib import Path
from static_ffmpeg import run
import napisy as n, stremio_picker
FF,FP=run.get_or_fetch_platform_executables_else_raise(); W=Path(tempfile.mkdtemp())
n.mow=print; chk=[]; n.sprawdzone=lambda:chk.append(1); n.postep=lambda a,b:None
film=W/"f.mkv"; subprocess.run([FF,"-v","error","-f","lavfi","-i","testsrc2=s=320x180:r=24:d=300","-f","lavfi","-i","sine=440:d=300","-c:v","libx264","-preset","ultrafast",str(film)],check=True)
srt=W/"n.srt"; srt.write_text("1\n00:00:01,000 --> 00:00:03,000\nhej\n")
n.synchronizuj=lambda w,s,o,e,wbudowane=False:(shutil.copyfile(s,o),True)[1]
def go(name,py,want):
    chk.clear(); b=W/(name+".py"); b.write_text(f"import subprocess,sys,time,os\nFF={FF!r}\nW={str(W)!r}\n"+py); c=W/(name+".bat"); c.write_text(f'@"{sys.executable}" "{b}" %*\n')
    n._FFMPEG=(str(c),FP); t=Path(tempfile.mkdtemp()); s=time.time()
    try: r="ok" if n.dopasuj(film,srt,t)[0] else "?"
    except Exception as e: r=type(e).__name__
    print(name,r,round(time.time()-s,1),"kontroli",len(chk),flush=True); assert r==want
go("normalny","sys.exit(subprocess.call([FF]+sys.argv[1:]))","ok")
go("wolny","sys.exit(subprocess.call([FF,'-readrate','30']+sys.argv[1:]))","ok"); assert chk
go("raz","f=W+'/raz'\nif not os.path.exists(f):\n open(f,'w').close(); subprocess.call([sys.executable,'-c','import time;time.sleep(99)'])\nsys.exit(subprocess.call([FF]+sys.argv[1:]))","ok")
go("zawsze","subprocess.call([sys.executable,'-c','import time;time.sleep(99)'])","Zawieszone")
