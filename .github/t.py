import http.server, io, json, os, subprocess, sys, threading, time, urllib.request, zipfile, ctypes, shutil, traceback
from pathlib import Path
R=Path.cwd(); T=Path(os.environ.get("RUNNER_TEMP","/tmp"))/"ż test"; shutil.rmtree(T,ignore_errors=True); T.mkdir()
A,B,C,D="a"*40,"b"*40,"c"*40,"d"*40; NOW=[B]; NT=os.name=="nt"
def files(ref,nr,bad=False):
    names=subprocess.check_output(["git","ls-tree","--name-only",ref],text=True).split()
    f={n:subprocess.check_output(["git","show",f"{ref}:{n}"]) for n in names if "." in n and n!=".github"}
    f["wersja.txt"]=nr.encode()
    if bad: f["stremio_picker.py"]=b"import sys\nsys.exit(3)\n"
    return f
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def do_GET(s):
        if "commits" in s.path: d=json.dumps({"sha":NOW[0],"commit":{"message":"nowa"}}).encode()
        else:
            b=io.BytesIO()
            with zipfile.ZipFile(b,"w") as z:
                for n,x in files("HEAD",NOW[0],NOW[0]==D).items(): z.writestr("r/"+n,x)
            d=b.getvalue()
        s.send_response(200); s.send_header("Content-Length",str(len(d))); s.end_headers(); s.wfile.write(d)
G=http.server.ThreadingHTTPServer(("127.0.0.1",8899),H); threading.Thread(target=G.serve_forever,daemon=True).start()
app=T/"apka"; app.mkdir()
for n,x in files(sys.argv[1] if len(sys.argv)>1 else "origin/main",A).items(): (app/n).write_bytes(x)
loc=T/"dane"; 
os.environ.update(PICKER_GITHUB="http://127.0.0.1:8899",LOCALAPPDATA=str(loc),PICKER_CHECK="5",PICKER_IDLE="8",PICKER_NO_BROWSER="1")
def get(p,post=False):
    r=urllib.request.Request("http://127.0.0.1:8765/api/"+p,data=b"{}" if post else None,headers={"X-Picker":"1"})
    return json.load(urllib.request.urlopen(r,timeout=5))
def page():
    return urllib.request.urlopen("http://127.0.0.1:8765/",timeout=5).read().decode()
def wait(f,t=60):
    e=None
    for _ in range(t*2):
        try:
            if f(): return True
        except Exception as x: e=x
        time.sleep(.5)
    log=loc/"stremiopobieracz/dziennik.txt"
    print(procs() if "procs" in globals() else ""); raise SystemExit(f"TIMEOUT {e!r}\n"+(log.read_text("utf-8") if log.exists() else "brak logu"))
def up(v): return lambda: get("update")["version"]==v[:7] and 'id="boot"' not in page()
def down():
    try: page(); return False
    except OSError: return True
def consoles():
    u=ctypes.windll.user32; out=[]
    @ctypes.WINFUNCTYPE(ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p)
    def f(h,_):
        if u.IsWindowVisible(ctypes.c_void_p(h)):
            c=ctypes.create_unicode_buffer(200); u.GetClassNameW(ctypes.c_void_p(h),c,200)
            if "Console" in c.value or "CASCADIA" in c.value: out.append((h,c.value))
        return 1
    u.EnumWindows(f,None); return set(out)
base=consoles()
print("1. stara wersja przez start.bat -> aktualizacja -> tło")
p=subprocess.Popen(["cmd","/c",str(app/"start.bat")],stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NEW_CONSOLE)
wait(up(B)); print("   kod start.bat:",p.wait(30)); print("   info:",get("state")["info"],get("state")["background"])
desk=subprocess.check_output(["powershell","-NoProfile","-c","[Environment]::GetFolderPath('Desktop')"],text=True).strip()
lnk=Path(desk)/"Stremio Picker.lnk"; assert lnk.exists()
print("   okna konsoli:",consoles()-base); assert not consoles()-base
import winreg
def run():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
        try: return winreg.QueryValueEx(k,"StremioPicker")[0]
        except FileNotFoundError: return None
def procs():
    return subprocess.check_output(["powershell","-NoProfile","-c","@(Get-CimInstance Win32_Process | ? {$_.CommandLine -like '*stremio_picker*' -and $_.Name -like 'python*'}).Count"],text=True).strip()
def conf(**k):
    r=urllib.request.Request("http://127.0.0.1:8765/api/update/config",data=json.dumps(k).encode(),headers={"X-Picker":"1"}); return json.load(urllib.request.urlopen(r,timeout=20))
print("   autostart:",run()); assert run()
print("   info drugi raz:",repr(get("state")["info"])); assert not get("state")["info"]
print("2. aktualizacja w tle bez udziału użytkownika"); NOW[0]=C; wait(up(C),90); assert not consoles()-base
time.sleep(28); print("   procesy:",procs()); assert procs()=="1"
print("3. zepsuta wersja w tle -> powrót"); NOW[0]=D; time.sleep(20); wait(lambda: up(C)() and get("update")["rejected"],60); print("   ",get("update"))
print("4. wyłączenie, start z rejestru"); get("quit",True); wait(down,15); cmd=run(); subprocess.Popen(cmd); wait(up(C)); assert not consoles()-base
print("   kliknięcie ikony przy działającej"); os.startfile(lnk); time.sleep(4); assert up(C)()
print("5. autostart wyłączony, usunięta ikona nie wraca, start.bat działa"); print(conf(auto=True,autostart=False)); assert run() is None
lnk.unlink(); get("quit",True); wait(down,15)
p=subprocess.Popen(["cmd","/c",str(app/"start.bat")],stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NEW_CONSOLE)
wait(up(C)); print("   kod",p.wait(30)); assert not lnk.exists() and run() is None; assert not consoles()-base
print("6. narzędzia pomocnicze: python + venv w tle")
kod="import skrot,subprocess,sys;from pathlib import Path;skrot.wejdz_w_tlo(Path(sys.argv[1]));import napisy;r=napisy.uruchom(napisy.znajdz_pythona()+['-c','print(7)']);print('NARZEDZIE',r.returncode,r.stdout)"
subprocess.run([str(Path(sys.executable).with_name("pythonw.exe")),"-c",kod,str(T/"l")],cwd=app,check=True)
t=(T/"l/dziennik.txt").read_text("utf-8"); print(t); assert "NARZEDZIE 0 7" in t
get("quit",True); wait(down,15)
print((loc/"stremiopobieracz/dziennik.txt").read_text("utf-8")); print("WSZYSTKO OK")
