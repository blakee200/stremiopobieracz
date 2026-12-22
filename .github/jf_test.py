import json, os, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
T = Path(tempfile.mkdtemp()); os.environ["PICKER_CONFIG"] = str(T / "cfg" / "config.json")
sys.path.insert(0, os.getcwd())
import jellyfin as j, stremio_picker as a
F, S = T / "Filmy", T / "Seriale"
dark = S / "Dark [imdbid-tt5]"; (dark / "Season 1").mkdir(parents=True); F.mkdir()
KEY, posts = "a" * 32, []
class H(BaseHTTPRequestHandler):
    def log_message(self, *x): pass
    def out(self, o, code=200):
        d = b"" if o is None else o if isinstance(o, bytes) else json.dumps(o).encode()
        self.send_response(code); self.send_header("Content-Type", "video/x-matroska"); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
    def do_GET(self):
        if self.path == "/v.mkv": return self.out(b"x" * 5000)
        if self.path == "/System/Info/Public": return self.out({"Version": "12.4.0"})
        if self.headers.get("Authorization") != f'MediaBrowser Token="{KEY}"': return self.out(None, 401)
        # Jellyfin na Windowsie: inna wielkosc liter i ukosniki
        if "VirtualFolders" in self.path: return self.out([{"CollectionType": "movies", "Locations": [str(F).upper() if os.name == "nt" else str(F)]}, {"CollectionType": "tvshows", "Locations": [str(S).replace("\\", "/")]}])
        if "ParentId=" in self.path: return self.out({"Items": [{"ParentIndexNumber": 1, "IndexNumber": 1}]})
        if "Series" in self.path: return self.out({"Items": [{"Id": "1", "Name": "Dark", "ProviderIds": {"Imdb": "tt5"}, "Path": str(dark)}]})
        self.out({"Items": []})
    def do_POST(self):
        posts.append((self.path, json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"null"))); self.out(None, 204)
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
U = f"http://127.0.0.1:{srv.server_port}"
print(a.save_jellyfin({"url": U + "/web/#/home", "key": KEY}))
raw = a.CONFIG.read_text("utf-8"); print("klucz jawnie w pliku:", KEY in raw)
if os.name == "nt": assert KEY not in raw
cfg = a.load_config(); assert cfg["jellyfin"] == {"url": U, "klucz": KEY}
assert os.path.samefile(cfg["series_dir"], S) and os.path.samefile(cfg["movie_dir"], F), cfg
e = {"id": "tt5", "kind": "series", "title": "Dark", "year": "2017-", "season": 1}
st = a.season_state({"folder": cfg["series_dir"], "items": [{**e, "episode": n, "video": str(n)} for n in (1, 2)]}); print(st); assert st["library"] == ["1"]
a.STREAMS["s"] = {"url": U + "/v.mkv", "title": "x"}
a.new_download({"folder": cfg["series_dir"], "sub": "nie", "stream": "s", "info": {**e, "episode": 2}})
for _ in range(100):
    job = next(iter(a.JOBS.values()))
    if job["status"] in ("gotowe", "błąd"): break
    time.sleep(.1)
print(job["status"], job["error"], job["path"], job["jf"], posts)
assert Path(job["path"]) == dark / "Season 1" / "Dark S01E02.mkv" and posts[0][0] == "/Library/Media/Updated" and posts[0][1]["Updates"][0]["Path"] == job["path"]
print("OK")
