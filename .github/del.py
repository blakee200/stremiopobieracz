import os,sys,tempfile
from pathlib import Path
T=Path(tempfile.mkdtemp()).resolve();os.environ["PICKER_CONFIG"]=str(T/"c/config.json");sys.path.insert(0,sys.argv[1])
import stremio_picker as s,biblioteka as b
b.CINEMETA="http://127.0.0.1:9911"
def f(p):
    p=T/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b"x"*9);return str(p)
F,S=T/"F",T/"S";c=s.load_config();c.update(movie_dir=str(F),series_dir=str(S));s.save_config(c)
i=f("F/Inception (2010)/Inception (2010).mkv");i2=f("F/Inception (2010)/Inception (2010) - wersja 2.mkv");sub=f("F/Inception (2010)/Inception (2010).pl.srt");sub2=f("F/Inception (2010)/Inception (2010) - wersja 2.pl.srt")
k=f("F/luzem 2020.mkv");o=f("F/Obok (2019)/Obok (2019).mkv");oz=f("F/Obok (2019)/notatki.txt")
e=[f(f"S/Dark/Season 0{a}/Dark S0{a}E0{n}.mkv") for a in(1,2) for n in(1,2)];obcy=f("X/obcy.mkv")
b.przeglad(s.library_dirs());D=lambda *p:s.library_delete({"paths":list(p)})
r=D(i);assert r=={"gone":[i],"errors":[]},r;assert not os.path.exists(i) and not os.path.exists(sub) and os.path.exists(i2) and os.path.exists(sub2)
D(i2);assert not (F/"Inception (2010)").exists() and F.is_dir()
D(k);assert not os.path.exists(k) and F.is_dir()
D(o);assert os.path.exists(oz)
r=D(obcy,str(T/"c/config.json"));assert not r["gone"] and len(r["errors"])==2 and os.path.exists(obcy) and s.CONFIG.exists()
D(e[0],e[1]);assert not (S/"Dark/Season 01").exists() and os.path.exists(e[2]) and not b.ma({"kind":"series","id":"tt5753856","season":1,"episode":1})
s.JOBS["j"]={"id":"j","path":e[2],"status":"napisy","part":""}
try:D(e[2]);sys.exit("ZLE")
except s.AppError:pass
s.JOBS["j"].update(status="gotowe",cancel=False)
if os.name=="nt":
    h=open(e[2],"rb");r=D(e[2]);assert r["errors"] and os.path.exists(e[2]) and b.zna(e[2]),r;h.close()
D(e[2],e[3]);assert not S.joinpath("Dark").exists() and S.is_dir() and not s.JOBS
b.przeglad(s.library_dirs());assert b.spis()["items"]==[]
if os.name=="nt":
    import glob;n=glob.glob(T.drive+"\\$Recycle.Bin\\*\\$I*.mkv");print("w Koszu:",len(n));assert len(n)==7
print("DEL OK")
