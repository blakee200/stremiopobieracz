import os,sys,time,tempfile,threading,functools
from pathlib import Path
from http.server import *
T=Path(tempfile.mkdtemp());os.environ.update(PICKER_CONFIG=str(T/"config.json"),PICKER_CINEMETA="http://127.0.0.1:9911")
sys.path.insert(0,sys.argv[1]);(T/"w").mkdir();(T/"F").mkdir();(T/"w/a.mkv").write_bytes(os.urandom(300000))
class Q(SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
h=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Q,directory=str(T/"w")));threading.Thread(target=h.serve_forever,daemon=True).start()
import stremio_picker as s, biblioteka as b
c=s.load_config();c.update(movie_dir=str(T/"F"),series_dir=str(T/"S"));s.save_config(c)
s.STREAMS["x"]={"url":f"http://127.0.0.1:{h.server_port}/a.mkv","name":"720p"}
s.new_download({"stream":"x","folder":str(T/"F"),"sub":"nie","info":{"id":"tt1375666","kind":"movie","title":"Inception","year":"2010"}})
for _ in range(100):
    time.sleep(.1)
    if b.ma({"kind":"movie","id":"tt1375666"}) and not b.STAN["trwa"]:break
r=b.spis();print(r);i=r["items"][0];assert i["poster"] and i["name"]=="Inception"
print(s.library_item(i["key"])["files"]);print(s.library_folders())
assert b.pod(str(T/"F"/"x"),str(T/"F"));print("E2E OK")
if os.name=="nt":
    assert not b.pod("D:\\x","C:\\") and b.pod("E:\\Jellyfin\\a","e:\\") and b.pod("E:\\Jellyfin\\Filmy\\a","E:/Jellyfin/Filmy")
    p=r["items"][0]; f=s.library_item(p["key"])["files"][0]["path"]; assert b.pokaz(f,True); print("WIN OK")
import subprocess
calls=[];old=b.subprocess.Popen
if os.name=="nt":os.startfile=lambda x:calls.append(x)
class P:
    def __init__(s,a,**k):calls.append(a)
b.subprocess.Popen=P
J=next(iter(s.JOBS));f=s.JOBS[J]["path"];s.show_file({"job":J});s.show_file({"job":J,"folder":True});s.show_file({"path":f});print(calls);assert len(calls)==3
for z in ({"job":"zly"},{"path":str(T/"w/a.mkv")},{"path":str(T/"config.json")}):
    try:s.show_file(z);raise SystemExit("PRZESZLO")
    except s.AppError:pass
os.remove(f)
try:s.show_file({"job":J});raise SystemExit("PRZESZLO")
except s.AppError as e:print(e)
b.subprocess.Popen=old;print("SHOW OK")
