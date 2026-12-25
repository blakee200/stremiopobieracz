import json, os, statistics, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
KOD, N = Path(sys.argv[1]).resolve(), sys.argv[2]
D = Path(tempfile.mkdtemp()); C = D / "config.json"
os.environ.update(PICKER_CONFIG=str(C), PICKER_PORT="8871", PICKER_NO_BROWSER="1", PICKER_CINEMETA="http://127.0.0.1:9", PICKER_KONSOLA="1")
sys.path.insert(0, str(KOD))
t = time.perf_counter(); import stremio_picker as a; print(N, "importy %.0f ms" % ((time.perf_counter() - t) * 1000))
import kanon, napisy
for f in list(kanon.BAZA["film"].values())[-250:]:
    p = D / "Filmy" / f"Film {f['id']} ({f['year']}) [imdbid-{f['id']}] 1080p.mkv"; p.parent.mkdir(exist_ok=True); p.write_bytes(b"x")
for s in list(kanon.BAZA["serial"].values())[:60]:
    d = D / "Seriale" / f"Serial {s['id']} [imdbid-{s['id']}]" / "Season 1"; d.mkdir(parents=True)
    for e in range(1, 25): (d / f"Serial {s['id']} S01E{e:02} 1080p.mkv").write_bytes(b"x")
cfg = a.load_config(); cfg.update(movie_dir=str(D / "Filmy"), series_dir=str(D / "Seriale"), anime_dir=str(D / "Anime"), addons=[{"name": "T", "url": "http://127.0.0.1:9/manifest.json"}],
    napisy={"subdl": "x"}, github={"token": "ghp_" + "a" * 30}, watchlista={}, jellyfin={}, tmdb={"klucz": "k"}, anime={}, postep={"a": "b"})
a.save_config(cfg)
assert "addons_enc" in C.read_text("utf-8") and a.load_config()["github"]["token"].startswith("ghp_")
def ile(n, f, r=15):
    x = []
    for _ in range(r): t = time.perf_counter(); f(); x.append((time.perf_counter() - t) * 1000)
    print(N, n, "%.2f ms" % statistics.median(x))
ile("odczyt ustawien", a.load_config, 50)
a.biblioteka.przeglad(a.library_dirs()); a.biblioteka.klucz_tmdb = lambda: ""; a.biblioteka.STAN["czas"] = 9e12
R = lambda p, **k: a.Handler.route(None, "GET", p, k, {})
print(N, "plikow", len(a.biblioteka.DANE["pliki"]))
for p, k in (("/api/state", {}), ("/api/biblioteka", {}), ("/api/rekomendacje", {"section": "film"}), ("/api/sagi", {}), ("/api/premiery", {"section": "film"})): ile(p, lambda: R(p, **k), 7)
import ctypes; K = ctypes.windll.kernel32; K.GetCurrentProcess.restype = ctypes.c_void_p; K.SetPriorityClass(ctypes.c_void_p(K.GetCurrentProcess()), 0x20)
r = napisy.uruchom([sys.executable, "-c", "import ctypes;k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;print(hex(k.GetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()))),'zażółć')"])
print(N, "priorytet narzedzi", r.returncode, r.stdout.strip())
# start, z numerem wersji jak w prawdziwej instalacji
import shutil
cfg = a.load_config(); cfg["github"] = {}; a.save_config(cfg)
Z = D / "app"; Z.mkdir(); [shutil.copy(f, Z) for f in KOD.glob("*.py")]; (Z / "wersja.txt").write_text("5e7c74f631cbbd4419241e5ed274d5388644edb8")
for proba in range(3):
    t = time.perf_counter(); q = subprocess.Popen([sys.executable, str(Z / "stremio_picker.py")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    while time.perf_counter() - t < 40:
        try:
            if 'id="boot"' not in urllib.request.urlopen("http://127.0.0.1:8871/", timeout=9).read().decode(): break
        except OSError: pass
        time.sleep(.02)
    print(N, "start %.2f s" % (time.perf_counter() - t))
    if proba == 2:
        time.sleep(4); print(N, json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8871/api/update", headers={"X-Picker": "1"})))["latest"])
    q.kill(); q.wait()
