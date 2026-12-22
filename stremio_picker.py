#!/usr/bin/env python3
"""Stremio Picker: szukaj -> lista streamow -> klik -> pobierz do folderu.

Tylko biblioteka standardowa Pythona (3.9+). Dziala lokalnie na 127.0.0.1.
"""
import base64
import ctypes
import hashlib
import http.client
import json
import os
import re
import secrets
import ssl
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import aktualizacja
import biblioteka
import jellyfin
import napisy
import skrot

MAC = sys.platform == "darwin"
if MAC and not ssl.get_default_verify_paths().cafile and os.path.exists("/etc/ssl/cert.pem"):
    # Python z python.org nie ma na Macu certyfikatow, dopoki nie uruchomi sie ich instalatora
    os.environ["SSL_CERT_FILE"] = "/etc/ssl/cert.pem"

PORT = int(os.environ.get("PICKER_PORT", "8765"))
CINEMETA = os.environ.get("PICKER_CINEMETA", "https://v3-cinemeta.strem.io")
STREMIO = os.environ.get("PICKER_STREMIO", "http://127.0.0.1:11470")
# Ustawienia leza poza folderem aplikacji, zeby nie trafily do repo ani do zipa.
if MAC:
    DATA_DIR = Path.home() / "Library/Application Support/stremiopobieracz"
else:
    DATA_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".config") / "stremiopobieracz"
CONFIG = Path(os.environ.get("PICKER_CONFIG", DATA_DIR / "config.json"))
OLD_CONFIG = Path(__file__).resolve().parent / "config.json"
UA = "Mozilla/5.0 (StremioPicker/1.0)"
VIDEO_EXT = {".mkv", ".mp4", ".avi", ".mov", ".webm", ".ts", ".m4v", ".wmv", ".mpg", ".mpeg"}
MIME_EXT = {"video/mp4": ".mp4", "video/x-matroska": ".mkv", "video/webm": ".webm",
            "video/x-msvideo": ".avi", "video/quicktime": ".mov", "video/mp2t": ".ts"}

RD_WAIT = int(os.environ.get("PICKER_RD_WAIT", "30"))  # co ile sekund pytac Real-Debrid
RD_TRIES = 120  # 120 x 30 s = godzina
LOCK = threading.RLock()
STREAMS = {}   # id -> surowy stream z dodatku
JOBS = {}      # id -> pobieranie
QUEUE = []     # pobierania czekajace na swoja kolej
BUSY = []      # pobierania w toku
PARALLEL = {"limit": 2}


RD_SWITCH = int(os.environ.get("PICKER_RD_SWITCH", "600"))  # po tylu sekundach czekania bierzemy gotowe zrodlo
STALL = int(os.environ.get("PICKER_STALL", "180"))          # co ile sekund sprawdzac, czy pobieranie nie stoi
STALL_SPEED = 20 * 1024                                     # wolniej = stoi (bajty na sekunde)


class AppError(Exception):
    """Blad z komunikatem dla uzytkownika."""


class Fatal(AppError):
    """Problem po naszej stronie (dysk, Stremio, limit konta). Inne zrodlo nic by nie dalo."""


class Stalled(Exception):
    """Pobieranie praktycznie stoi, a sa inne zrodla."""


# ---------- konfiguracja ----------
class Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.c_void_p)]


def dpapi(data, encrypt):
    """Szyfrowanie Windows DPAPI: odczyta to tylko to samo konto Windows na tym komputerze."""
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    fn = crypt.CryptProtectData if encrypt else crypt.CryptUnprotectData
    ptr = ctypes.c_void_p
    fn.argtypes = [ctypes.POINTER(Blob), ptr, ptr, ptr, ptr, ctypes.c_uint32, ctypes.POINTER(Blob)]
    fn.restype = ctypes.c_int
    kernel.LocalFree.argtypes = [ptr]
    kernel.LocalFree.restype = ptr
    buf = ctypes.create_string_buffer(data, len(data))
    src, dst = Blob(len(data), ctypes.cast(buf, ptr)), Blob()
    if not fn(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(dst)):  # 1 = bez okien
        raise OSError(f"DPAPI, kod {ctypes.get_last_error()}")
    try:
        return ctypes.string_at(dst.data, dst.size)
    finally:
        kernel.LocalFree(dst.data)


def keychain_get(name):
    name = KEYCHAIN + CHAIN[name]
    p = subprocess.run(["security", "find-generic-password", "-a", name, "-s", name, "-w"],
                       capture_output=True, text=True)
    if p.returncode:
        raise OSError("Pęk kluczy nie udostępnił danych")
    return base64.b64decode(p.stdout.strip())


def keychain_set(name, data):
    # przez stdin, zeby klucz nie byl widoczny na liscie procesow
    val, acc = base64.b64encode(data).decode(), KEYCHAIN + CHAIN[name]
    subprocess.run(["security", "-i"], capture_output=True, text=True,
                   input=f"add-generic-password -U -a {acc} -s {acc} -w {val}\n")
    if keychain_get(name) != data:
        raise OSError("Pęk kluczy nie zapisał danych")


KEYCHAIN = os.environ.get("PICKER_KEYCHAIN", "stremiopobieracz")
ENCRYPT = os.name == "nt"
SECRETS = {"addons": "", "napisy": "-napisy", "github": "-github", "watchlista": "-watchlista", "jellyfin": "-jellyfin"}
CHAIN = {**SECRETS, "kolejka": "-kolejka"}   # nazwa w ustawieniach -> koncowka nazwy w Peku kluczy
LOST = {"addons": "Nie udało się odszyfrować zapisanych dodatków. Dodaj je ponownie.",
        "napisy": "Nie udało się odszyfrować kluczy do baz napisów. Wpisz je ponownie.",
        "github": "Nie udało się odszyfrować tokenu GitHub. Wpisz go ponownie.",
        "watchlista": "Nie udało się odszyfrować linku do watchlisty. Wklej go ponownie.",
        "jellyfin": "Nie udało się odszyfrować klucza do Jellyfina. Połącz go ponownie."}


def read_config(path):
    cfg = json.loads(path.read_text("utf-8"))
    for name in SECRETS:
        enc, chain = cfg.pop(name + "_enc", None), cfg.pop(name + "_keychain", False)
        if enc or chain:
            try:
                cfg[name] = json.loads(keychain_get(name) if chain else dpapi(base64.b64decode(enc), False))
            except (OSError, ValueError, AttributeError):
                cfg["warn"] = LOST[name]
    return cfg


def migrate_config():
    """Przenosi stary, niezaszyfrowany config.json z folderu aplikacji."""
    if not OLD_CONFIG.exists() or OLD_CONFIG == CONFIG:
        return
    if not CONFIG.exists():
        old = read_config(OLD_CONFIG)
        save_config(old)
        if read_config(CONFIG).get("addons", []) != old.get("addons", []):
            raise AppError("Nie udało się bezpiecznie przenieść ustawień. Stary config.json został na miejscu.")
    OLD_CONFIG.unlink()


def load_config():
    with LOCK:
        try:
            migrate_config()
            cfg = read_config(CONFIG)
        except FileNotFoundError:
            cfg = {}
        except ValueError:
            raise AppError(f"Plik ustawień jest uszkodzony. Usuń go i dodaj dodatek ponownie: {CONFIG}")
    home = Path.home() / ("Movies" if MAC else "Videos")
    jelly = Path("E:/Jellyfin")
    use_jelly = os.name == "nt" and jelly.is_dir()
    cfg.setdefault("addons", [])
    cfg.setdefault("napisy", {})        # klucze i loginy do baz napisow
    cfg.setdefault("github", {})        # token do aktualizacji z prywatnego repo
    cfg.setdefault("jellyfin", {})      # adres serwera i klucz API
    cfg.setdefault("watchlista", {})    # link do dodatku z watchlista Letterboxd
    cfg.setdefault("auto_update", True)
    cfg.setdefault("autostart", True)   # tylko Windows
    cfg.setdefault("sub_lang", "pl")
    cfg.setdefault("sub_mode", "mkv")
    cfg.setdefault("tv_dir", "")
    cfg.setdefault("tv_auto", False)
    cfg.setdefault("parallel", 2)       # ile plikow pobierac naraz
    cfg.setdefault("sub_src", list(napisy.DOMYSLNE))
    cfg.setdefault("movie_dir", str(jelly / "Filmy" if use_jelly else home))
    cfg.setdefault("series_dir", str(jelly / "Seriale" if use_jelly else home))
    return cfg


def save_config(cfg):
    cfg = {k: v for k, v in cfg.items() if k != "warn"}
    for name in SECRETS if MAC or ENCRYPT else ():
        raw = json.dumps(cfg.pop(name, None) or ([] if name == "addons" else {})).encode()
        if name != "addons" and raw == b"{}":
            continue
        try:
            if MAC:
                keychain_set(name, raw)
                cfg[name + "_keychain"] = True
            else:
                cfg[name + "_enc"] = base64.b64encode(dpapi(raw, True)).decode()
        except (OSError, ValueError) as e:
            raise AppError(f"Nie udało się bezpiecznie zapisać ustawień ({e}). Nic nie zapisano.")
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG)


# ---------- biblioteka ----------
biblioteka.otworz(CONFIG.with_name("biblioteka.json"))


def library_dirs():
    cfg = load_config()
    return biblioteka.foldery([cfg["movie_dir"], cfg["series_dir"]])


def to_library(job):
    """Gotowy plik trafia do biblioteki. Blad nie moze zepsuc pobierania."""
    try:
        biblioteka.dodaj(job["path"], job["info"], {"quality": describe(job["stream"], "")["quality"]})
        biblioteka.odswiez(library_dirs, wymus=True)
    except Exception as e:
        print("Biblioteka:", explain(e))


def library_item(key):
    item = biblioteka.pozycja(key)
    if not item:
        raise AppError("Tej pozycji nie ma już w bibliotece.")
    return item


def library_fix(body):
    vid = str(body.get("id") or "")
    if vid and not re.fullmatch(r"tt\d+", vid):
        raise AppError("Nieprawidłowy identyfikator.")
    key = biblioteka.popraw(str(body.get("key")), vid)
    if not key:
        raise AppError("Tej pozycji nie ma już w bibliotece.")
    return {"key": key}


def show_file(body):
    """Tylko pliki, ktore aplikacja sama pobrala albo ma w bibliotece."""
    if body.get("job"):
        path = (JOBS.get(body["job"]) or {}).get("path") or ""
    else:
        path = str(body.get("path"))
        if not biblioteka.zna(path):
            path = ""
    if not biblioteka.pokaz(path, bool(body.get("folder"))):
        raise AppError("Nie widzę tego pliku. Mógł zostać usunięty albo przeniesiony, albo dysk jest odłączony.")
    return {}


def library_folders(body=None):
    if body:
        folder = check_folder(body.get("folder")) if body.get("add") else str(body.get("folder"))
        biblioteka.zmien_folder(folder, bool(body.get("add")))
        biblioteka.odswiez(library_dirs, wymus=True)
    cfg = load_config()
    now = (cfg["movie_dir"], cfg["series_dir"])
    return [{"path": f, "current": f in now, "there": os.path.isdir(f)} for f in library_dirs()]


# ---------- zapisana kolejka ----------
QUEUE_FILE = CONFIG.with_name("kolejka.json")
QUEUE_LOCK = threading.Lock()
SAVED = ("id", "stream", "url", "headers", "part", "folder", "info", "label", "sub", "path", "ext",
         "sources", "alts", "src", "status", "error")
QUEUE_KEY = []
QUEUE_READ = []      # puste, dopoki stara kolejka nie jest wczytana: do tego czasu nie wolno jej nadpisac


def seal(data, encrypt):
    """Linki w kolejce moga zawierac klucz do Real-Debrid, wiec na dysku sa zaszyfrowane."""
    if ENCRYPT:
        return dpapi(data, encrypt)
    if not MAC:
        return data
    # Pek kluczy nie miesci calej kolejki, wiec trzyma tylko losowy klucz
    if not QUEUE_KEY:
        try:
            QUEUE_KEY.append(keychain_get("kolejka"))
        except (OSError, ValueError):
            if not encrypt:
                raise
            key = secrets.token_bytes(32)
            keychain_set("kolejka", key)
            QUEUE_KEY.append(key)
    nonce, data = (secrets.token_bytes(16), data) if encrypt else (data[:16], data[16:])
    stream = hashlib.shake_256(QUEUE_KEY[0] + nonce).digest(len(data))
    out = (int.from_bytes(data, "big") ^ int.from_bytes(stream, "big")).to_bytes(len(data), "big")
    return nonce + out if encrypt else out


def save_queue():
    """Zapisuje niedokonczone pobierania. Blad zapisu nie moze przerwac pobierania."""
    if not QUEUE_READ:
        return
    with QUEUE_LOCK:
        with LOCK:
            jobs = [{k: j[k] for k in SAVED if k in j} for j in JOBS.values()
                    if j["status"] == "błąd" or (j["status"] in ACTIVE and not j["cancel"])]
        try:
            if not jobs:
                QUEUE_FILE.unlink(missing_ok=True)
                return
            QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)
            tmp = QUEUE_FILE.with_suffix(".tmp")
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
                f.write(base64.b64encode(seal(json.dumps(jobs).encode(), True)).decode())
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, QUEUE_FILE)
        except (OSError, ValueError, AttributeError) as e:
            print("Nie udało się zapisać kolejki:", explain(e))


def restore_queue():
    """Po uruchomieniu wznawia to, co przerwalo zamkniecie aplikacji albo komputera."""
    try:
        jobs = json.loads(seal(base64.b64decode(QUEUE_FILE.read_text()), False))
    except FileNotFoundError:
        jobs = []
    except (OSError, ValueError, AttributeError) as e:
        print("Nie udało się odczytać kolejki:", explain(e))
        try:        # zostawiamy kopie, zeby nowa kolejka jej nie nadpisala
            os.replace(QUEUE_FILE, QUEUE_FILE.with_suffix(".uszkodzona"))
        except OSError:
            pass
        jobs = []
    cfg = load_config()
    with LOCK:
        for j in jobs:
            part, status, error = Path(j["part"]), j["status"], j.get("error", "")
            j.update(done=0, total=0)
            if j["path"] and not os.path.exists(j["path"]):
                if part.exists():
                    j["path"] = ""      # zamkniete tuz przed zmiana nazwy gotowego pliku
                else:
                    status, error = "błąd", "Pobranego pliku nie ma już w tym miejscu."
            try:
                if not j["path"] and part.exists():
                    # po zaniku pradu koncowka pliku bywa pusta, wiec pobieramy ja jeszcze raz
                    size = max(0, part.stat().st_size - (32 << 20))
                    os.truncate(part, size)
                    j["done"] = size
            except OSError:
                pass
            JOBS[j["id"]] = j
            if status == "błąd":
                prepare(j, cfg)
                j.update(status="błąd", error=error)
            else:
                start(j, cfg, tv_only=status == "telewizor")
        QUEUE_READ.append(True)
    save_queue()
    if jobs:
        print("Wznawiam pobierania:", sum(j["status"] != "błąd" for j in jobs))


# ---------- siec ----------
def get_json(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def q(s):
    return urllib.parse.quote(str(s), safe="")


def explain(e):
    if isinstance(e, urllib.error.HTTPError):
        return f"serwer odpowiedział HTTP {e.code}"
    if isinstance(e, urllib.error.URLError):
        return f"brak połączenia ({re.sub(r'https?://[^ ]+', '[adres ukryty]', str(e.reason))})"
    if isinstance(e, TimeoutError):
        return "przekroczono czas oczekiwania"
    if isinstance(e, http.client.InvalidURL):
        return "nieprawidłowy adres"
    # komunikat bledu moze trafic do kogos innego, wiec bez adresow (sa w nich klucze)
    return re.sub(r"https?://\S+", "[adres ukryty]", str(e)) or type(e).__name__


def search(kind, text):
    data = get_json(f"{CINEMETA}/catalog/{kind}/top/search={q(text)}.json")
    return [{"id": m["id"], "name": m.get("name", "?"), "year": m.get("releaseInfo") or m.get("year") or "",
             "poster": m.get("poster", "")} for m in (data.get("metas") or []) if m.get("id")]


def episodes(sid):
    meta = get_json(f"{CINEMETA}/meta/series/{q(sid)}.json").get("meta") or {}
    m = re.search(r"\d+", str(meta.get("runtime") or ""))
    runtime = int(m.group(0)) if m else 0
    out = []
    for v in meta.get("videos") or []:
        ep = v.get("episode", v.get("number"))
        if v.get("season") is None or ep is None:
            continue
        out.append({"id": v["id"], "season": v["season"], "episode": ep, "runtime": runtime,
                    "released": str(v.get("released") or v.get("firstAired") or "")[:10],
                    "name": v.get("name") or v.get("title") or f"Odcinek {ep}"})
    # odcinki specjalne (sezon 0) na koncu
    return sorted(out, key=lambda v: (v["season"] == 0, v["season"], v["episode"]))


def read_manifest(url):
    """Wklejony link -> (adres manifestu, manifest)"""
    url = url.strip()
    if url.startswith("stremio://"):
        url = "https://" + url[len("stremio://"):]
    if not url.startswith(("http://", "https://")):
        raise AppError("Adres dodatku musi zaczynać się od https:// lub stremio://")
    url = url.split("?")[0].split("#")[0].rstrip("/")
    if not url.endswith("/manifest.json"):
        url += "/manifest.json"
    try:
        return url, get_json(url)
    except Exception as e:
        raise AppError(f"Nie udało się wczytać dodatku: {explain(e)}")


def add_addon(url):
    url, man = read_manifest(url)
    res = [r if isinstance(r, str) else r.get("name") for r in man.get("resources") or []]
    # Stremboxd podaje tez "streamy", ale to tylko przyciski do oceniania filmow
    if watchlist_catalog(man) == "letterboxd-watchlist" or "stream" not in res and watchlist_catalog(man):
        raise AppError("To link do watchlisty. Wklej go w sekcji „Watchlista”.")
    if "stream" not in res:
        raise AppError("Ten dodatek nie udostępnia streamów (np. to tylko katalog albo napisy).")
    with LOCK:
        cfg = load_config()
        if not any(a["url"] == url for a in cfg["addons"]):
            cfg["addons"].append({"name": man.get("name", "Dodatek"), "url": url})
            save_config(cfg)


# ---------- watchlista z Letterboxd ----------
# Letterboxd nie daje API do prywatnych projektow, wiec liste podaje dodatek do Stremio (Stremboxd).
WATCH_LOCK = threading.Lock()
WATCH = {"films": [], "time": 0.0, "error": ""}
WATCH_FRESH = 600


def watchlist_catalog(man):
    ids = [str(c.get("id")) for c in man.get("catalogs") or [] if c.get("type") == "movie"]
    return next((x for x in ids if x == "letterboxd-watchlist"), None) or next((x for x in ids if "watchlist" in x.lower()), None)


def minutes(text):
    """„1h 46min”, „2h” albo „106 min” -> minuty"""
    m = re.fullmatch(r"(?:(\d+)\s*h)?\s*(?:(\d+)\s*(?:m\w*)?)?", str(text or "").strip())
    return int(m[1] or 0) * 60 + int(m[2] or 0) if m else 0


def fetch_watchlist(link):
    base, films, count = link["url"][:-len("/manifest.json")], {}, 0
    for _ in range(100):
        skip = f"/skip={count}" if count else ""
        metas = get_json(f"{base}/catalog/movie/{q(link['catalog'])}{skip}.json", 60).get("metas") or []
        new = {}
        for m in metas:
            if re.fullmatch(r"tt\d+", str(m.get("id"))) and m["id"] not in films:
                new[m["id"]] = {"id": m["id"], "kind": "series" if m.get("type") == "series" else "movie",
                                "name": str(m.get("name") or "?"), "year": str(m.get("year") or m.get("releaseInfo") or ""),
                                "poster": str(m.get("poster") or ""), "runtime": minutes(m.get("runtime"))}
        if metas and not new and not films:     # Stremboxd zamiast bledu zwraca jedna pozycje z prosba o nowy link
            raise AppError("Link do watchlisty wygasł. Utwórz nowy na stremboxd.com/configure i wklej go tutaj.")
        if not new:
            break
        films.update(new)
        count += len(metas)
    return list(films.values())


def on_disk(folder, info):
    if biblioteka.ma(info):     # takze w innym folderze albo pod inna nazwa
        return True
    path = target_path(folder, info, "")
    return path.parent.is_dir() and any(path.with_name(path.name + ext).exists() for ext in VIDEO_EXT)


def watchlist(refresh=False):
    cfg = load_config()
    link, folder = cfg["watchlista"], cfg["movie_dir"]
    if not link.get("url"):
        return {"linked": False, "films": [], "error": "", "free": None}
    with WATCH_LOCK:
        if refresh or time.time() - WATCH["time"] > WATCH_FRESH:
            try:
                WATCH.update(films=fetch_watchlist(link), time=time.time(), error="")
            except Exception as e:      # zostaje poprzednia lista
                WATCH["error"] = explain(e)
        films, error = WATCH["films"], WATCH["error"]
    owned = in_library([{"key": f["id"], "kind": "movie", "id": f["id"], "title": f["name"], "year": f["year"]}
                        for f in films if f["kind"] == "movie"], cfg)["have"]
    busy_ids = {j["info"].get("id") for j in list(JOBS.values()) if j["status"] in ACTIVE}
    out = []
    for f in films:
        where = ""
        if f["kind"] == "movie":
            disk = on_disk(folder, {"kind": "movie", "id": f["id"], "title": f["name"], "year": f["year"]})
            where = "jellyfin" if f["id"] in owned else "disk" if disk else ""
        out.append({**f, "state": "busy" if f["id"] in busy_ids else "have" if where else "", "where": where})
    return {"linked": True, "films": out, "error": error,
            "free": shutil.disk_usage(folder).free if os.path.isdir(folder) else None}


# ---------- Jellyfin (jellyfin.py) ----------
def in_library(items, cfg=None):
    """Ktore filmy i seriale sa juz w bibliotece Jellyfin. Gdy serwer milczy, tylko mowimy o tym."""
    data, have = (cfg or load_config())["jellyfin"], []
    if not data.get("url"):
        return {"have": [], "error": ""}
    try:
        for x in items:
            if jellyfin.pasujace(data, x.get("kind"), x):
                have.append(x.get("key"))
        return {"have": have, "error": ""}
    except jellyfin.BladJellyfin as e:
        return {"have": have, "error": str(e)}


def series_dir(folder, items, cfg):
    """Nowe odcinki trafiaja do folderu, w ktorym biblioteka trzyma juz ten serial."""
    for x in items:
        x.pop("dir", None)
    if cfg["jellyfin"].get("url") and items and items[0].get("kind") == "series":
        try:
            name = jellyfin.folder_serialu(cfg["jellyfin"], folder, items[0])
        except jellyfin.BladJellyfin:
            return
        if name and clean(name) == name:
            for x in items:
                x["dir"] = name


def tell_jellyfin(job):
    """Po pobraniu: nowy plik w Jellyfin. Blad nie psuje pobranego filmu."""
    data = load_config()["jellyfin"]
    if data.get("url"):
        try:
            job["jf"] = jellyfin.odswiez(data, job["path"])
        except Exception as e:
            job["jf"] = f"nie odświeżono Jellyfina: {explain(e)}"


def save_jellyfin(body):
    url, key, notes = str(body.get("url") or "").strip(), str(body.get("key") or "").strip(), []
    data, where = {}, {}
    if url:
        try:
            old = load_config()["jellyfin"]
            if not key and old.get("url") == jellyfin.popraw_adres(url):
                key = old["klucz"]
            if not key:
                raise AppError("Wklej klucz API Jellyfina.")
            data = jellyfin.polacz(url, key)
            where = jellyfin.foldery(data)
        except jellyfin.BladJellyfin as e:
            raise AppError(str(e))
    with LOCK:
        cfg = load_config()
        cfg["jellyfin"] = data
        for kind, setting, name in (("movie", "movie_dir", "Filmy"), ("series", "series_dir", "Seriale")) if data else ():
            here = [x for x in where[kind] if os.path.isdir(x)]
            if here and not any(jellyfin.wewnatrz(cfg[setting], x) for x in here):
                cfg[setting] = os.path.normpath(here[0])
            if here:
                notes.append(f"{name} zapiszę w {cfg[setting]}.")
        save_config(cfg)
    jellyfin.zapomnij()
    if data and not notes:
        notes = ["Nie widzę folderów biblioteki na tym komputerze. Przy pobieraniu wybierz folder, który przegląda Jellyfin, np. sieciowy."]
    return {"note": " ".join(notes)}


def save_watchlist(url):
    link, films = {}, []
    if url.strip():
        url, man = read_manifest(url)
        link = {"url": url, "catalog": watchlist_catalog(man)}
        if not link["catalog"]:
            raise AppError("W tym dodatku nie ma watchlisty. Na stremboxd.com/configure włącz „Watchlist” i skopiuj link jeszcze raz.")
        films = fetch_watchlist(link)
    with LOCK:
        cfg = load_config()
        cfg["watchlista"] = link
        save_config(cfg)
    with WATCH_LOCK:
        WATCH.update(films=films, time=time.time(), error="")


def human_size(n):
    n = float(n)
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {u}" if u in ("B", "KB") else f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


# Kody i flagi jezykow. Kody tylko WIELKIMI literami, zeby nie lapac slow z tytulow.
LANGS = {
    "Polski": ("PL POL POLISH", "🇵🇱"), "Angielski": ("EN ENG ENGLISH", "🇬🇧🇺🇸"),
    "Niemiecki": ("DE GER DEU GERMAN", "🇩🇪"), "Francuski": ("FR FRE FRA FRENCH VFF VFQ", "🇫🇷"),
    "Hiszpański": ("ES SPA ESP SPANISH LATINO", "🇪🇸🇲🇽"), "Włoski": ("ITA ITALIAN", "🇮🇹"),
    "Portugalski": ("POR PORTUGUESE", "🇵🇹🇧🇷"), "Rosyjski": ("RU RUS RUSSIAN", "🇷🇺"),
    "Ukraiński": ("UA UKR UKRAINIAN", "🇺🇦"), "Czeski": ("CZ CZE CZECH", "🇨🇿"),
    "Japoński": ("JA JP JPN JAPANESE", "🇯🇵"), "Koreański": ("KO KOR KOREAN", "🇰🇷"),
    "Chiński": ("CHI ZHO CHINESE", "🇨🇳🇹🇼"), "Hindi": ("HIN HINDI", "🇮🇳"),
}
CODE = {c: n for n, (codes, _) in LANGS.items() for c in codes.split()}
FLAG = {f[i:i + 2]: n for n, (_, f) in LANGS.items() for i in range(0, len(f), 2)}
_ONE = r"(?:\b(?:" + "|".join(sorted(CODE, key=len, reverse=True)) + r")\b|" + "|".join(FLAG) + ")"
ONE_RE = re.compile(_ONE)
_SEP = r"[\s,/+&|:()\[\]-]*"
# "Napisy: PL, ENG", "Subs PL", "PL SUB", "PLSUB", "MultiSub", "ESub"
SUBS_RE = re.compile(
    r"(?P<pl>\b(?i:polskie\s+napisy|napisy\s+polskie)\b)"
    r"|(?P<glued>\b(?:PL|POL|ENG|EN|E|e)-?(?i:subs?|napisy)\b)"
    r"|(?P<multi>\b(?i:multi(?:ple)?)[\s-]*(?i:subs?|subtitles?|napisy)\b)"
    r"|(?P<before>" + _ONE + r"[\s-]*\b(?i:subs?|subbed|subtitles?)\b)"
    r"|(?P<after>\b(?i:napisy|napisami|subs?|subbed|subtitles?)\b(?P<list>(?:" + _SEP + _ONE + r")*))")


def languages(text, filename="", subtitles=()):
    """Zgaduje (jezyki dzwieku, napisy) z opisu. Pusta lista = dodatek nic nie podal."""
    t = re.sub(r"[._]", " ", f"{text}\n{filename}")
    audio, subs = [], []

    def names(x):
        return [CODE.get(m) or FLAG[m] for m in ONE_RE.findall(x)]

    def take(m):
        x = m.group(0)
        if m["pl"]:
            subs.append("Polski")
        elif m["glued"]:
            subs.append("Polski" if x.startswith("P") else "Angielski")
        elif m["multi"]:
            subs.append("Multi")
        else:
            subs.extend(names(x) or ["Polski" if "napis" in x.lower() else "Są (język nieznany)"])
        return " | "

    t = re.sub(r"(?i)\b(?:bez\s+napis[óo]w|no\s+subs?)\b", " | ", t)
    t = SUBS_RE.sub(take, t)
    if re.search(r"(?i)\blektor", t):
        audio.append("Polski (lektor)")
    if re.search(r"(?i)\bpl[\s-]*dub|\bdubbing(?!\s*(?:ENG?|GER|UKR|RUS)\b)|\bdub[\s-]*pl\b", t):
        audio.append("Polski (dubbing)")
    found = names(t)
    if re.search(r"(?i)\bpolski\b", t):
        found.insert(0, "Polski")
    audio += [n for n in found if n != "Polski" or not audio]
    if re.search(r"\b(?:MULTI|Multi)\b|(?i:\bmulti[\s-]*audio\b)", t):
        audio.append("Multi")
    if re.search(r"(?i)\bdual[\s-]*audio\b", t):
        audio.append("Dwa języki")
    for x in subtitles or ():
        lang = str(x.get("lang") or "").strip()
        subs.append(CODE.get(lang.upper(), lang) or "Są (język nieznany)")
    return list(dict.fromkeys(audio)), list(dict.fromkeys(subs))


def describe(s, addon):
    text = "\n".join(str(x) for x in (s.get("name"), s.get("title") or s.get("description")) if x)
    hints = s.get("behaviorHints") or {}
    url = s.get("url") or ""
    if s.get("infoHash"):
        kind, ok, note = "torrent", True, ""
    elif url.startswith(("http://", "https://")):
        hls = ".m3u8" in url.lower()
        kind, ok = ("hls" if hls else "http"), not hls
        note = "Transmisja HLS - brak jednego pliku do pobrania" if hls else ""
    else:
        kind, ok, note = "link", False, "Zewnętrzny link - nie da się pobrać"
    if re.search(r"\[RD download\]", text, re.I):
        note = "Jeszcze niegotowy w Real-Debrid"
    m = re.search(r"\b(2160p|4k|1440p|1080p|720p|576p|480p)\b", text, re.I)
    quality = m.group(1).lower().replace("4k", "2160p") if m else ""
    size = hints.get("videoSize")
    if size:
        size = human_size(size)
    else:
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*(TB|GB|MB)\b", text, re.I)
        size = f"{m.group(1)} {m.group(2).upper()}" if m else ""
    m = re.search(r"(?:[👤👥🌱]|\bseed(?:er)?s?\b\s*:?)\s*(\d+)", text, re.I)
    # bez numeru pliku bierzemy najwiekszy plik z torrenta, wiec z paczki moglby to byc inny odcinek
    names = f"{text}\n{hints.get('filename') or ''}"
    single = re.search(r"(?i)\b(?:s\d+[ ._]?e\d+|\d+x\d+)\b(?!\s*-\s*(?:e|\d))", names)
    audio, subs = languages(text, hints.get("filename") or "", s.get("subtitles"))
    return {"audio": ", ".join(audio), "subs": ", ".join(subs),
            "polish": any(x.startswith("Polski") for x in audio + subs),
            "addon": addon, "text": text or "(bez opisu)", "kind": kind, "ok": ok, "note": note,
            "quality": quality, "size": size, "seeds": m.group(1) if m else "",
            "filename": hints.get("filename") or "", "bytes": int(expected_size(s)),
            "seeds_n": int(m.group(1)) if m else None,
            # gotowy = zwykly link albo plik juz w chmurze; wtedy seedy nie maja znaczenia
            "ready": kind == "http" and not re.search(r"\[\w+ download\]", text, re.I),
            "pack": kind == "torrent" and s.get("fileIdx") is None and not single,
            "group": str(hints.get("bingeGroup") or "")}


def torrent_tags(streams):
    """Skrot torrenta kazdego streamu: ten sam skrot w dwoch odcinkach = ta sama paczka."""
    found = [re.findall(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])", str(s.get("infoHash") or s.get("url") or "").lower())
             for s in streams]
    # ciag powtarzajacy sie w kazdym linku to klucz uzytkownika, a nie torrent
    common = set.intersection(*map(set, found)) if len(found) > 1 else set()
    tags = []
    for s, f in zip(streams, found):
        f = [x for x in f if s.get("infoHash") or x not in common]
        tags.append(hashlib.sha1(f[0].encode()).hexdigest()[:12] if f else "")
    return tags


def find_streams(kind, vid):
    addons = load_config()["addons"]
    if not addons:
        raise AppError("Najpierw dodaj przynajmniej jeden dodatek w ustawieniach.")

    def one(a):
        base = a["url"][:-len("/manifest.json")]
        # dwukropki w id odcinka (tt123:1:2) zostaja, tak jak robi to Stremio
        vid_q = urllib.parse.quote(vid, safe=":")
        try:
            return a["name"], get_json(f"{base}/stream/{kind}/{vid_q}.json", 40).get("streams") or [], None
        except Exception as e:
            return a["name"], [], explain(e)

    out, errors = [], []
    with ThreadPoolExecutor(8) as ex:
        for name, streams, err in ex.map(one, addons):
            if err:
                errors.append(f"{name}: {err}")
            for s, tag in zip(streams, torrent_tags(streams)):
                sid = uuid.uuid4().hex
                with LOCK:
                    STREAMS[sid] = s
                out.append({"id": sid, "torrent": tag, **describe(s, name)})
    return {"streams": out, "errors": errors}


# ---------- serwer Stremio (potrzebny do torrentow) ----------
def stremio_up():
    try:
        urllib.request.urlopen(f"{STREMIO}/settings", timeout=2).close()
        return True
    except urllib.error.HTTPError:
        return True
    except Exception:
        return False


def open_stremio(uri="stremio://"):
    if os.name == "nt":
        os.startfile(uri)
    elif MAC:
        if subprocess.run(["open", uri], capture_output=True).returncode:
            raise OSError("Nie znaleziono aplikacji Stremio.")
    else:
        webbrowser.open(uri)


def ensure_stremio(job):
    if stremio_up():
        return
    job["status"] = "uruchamiam Stremio"
    try:
        open_stremio()
    except OSError:
        raise Fatal("Nie udało się uruchomić Stremio. Otwórz je ręcznie i kliknij Ponów.")
    for _ in range(45):
        if job["cancel"]:
            return
        time.sleep(1)
        if stremio_up():
            return
    raise Fatal("Stremio nie odpowiada. Otwórz je ręcznie i kliknij Ponów.")


# ---------- pobieranie ----------
def clean(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", str(name))
    name = re.sub(r"\s+", " ", name).strip(" .")[:120].rstrip(" .")
    if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)", name):
        name += "_"
    return name or "video"


def stream_source(s):
    """Zwraca (url, naglowki, klucz do wznawiania)."""
    if s.get("infoHash"):
        ih = s["infoHash"].lower()
        if not re.fullmatch(r"[0-9a-f]{40}|[a-z2-7]{32}", ih):
            raise AppError("Nieprawidłowy identyfikator torrenta.")
        idx = s.get("fileIdx")
        idx = -1 if idx is None else int(idx)  # -1 = najwiekszy plik
        trackers = [x for x in s.get("sources") or [] if str(x).startswith("tracker:")]
        qs = "?" + urllib.parse.urlencode([("tr", t) for t in trackers]) if trackers else ""
        return f"{STREMIO}/{ih}/{idx}{qs}", {}, f"{ih}/{idx}"
    url = s.get("url") or ""
    if not url.startswith(("http://", "https://")):
        raise AppError("Tego streamu nie da się pobrać.")
    hints = s.get("behaviorHints") or {}
    headers = (hints.get("proxyHeaders") or {}).get("request") or {}
    return url, headers, url


def series_folder(folder, title, info):
    """„Tytuł (rok)”, bo po roku Jellyfin lepiej rozpoznaje serial. Istniejacy folder ma pierwszenstwo."""
    if info.get("dir"):
        return folder / clean(info["dir"])
    m = re.match(r"\d{4}", str(info.get("year") or ""))
    new, old = folder / (f"{title} ({m.group(0)})" if m else title), folder / title
    return old if old.is_dir() and not new.is_dir() else new


def season_dir(series, number):
    """Season 01, chyba ze serial ma juz ten sezon pod inna nazwa, np. Season 1."""
    path = series / f"Season {number:02d}"
    if not path.is_dir() and series.is_dir():
        for x in sorted(series.iterdir()):
            if re.fullmatch(rf"(?i)(?:season|sezon)[ ._]*0*{number}", x.name) and x.is_dir():
                return x
    return path


def target_path(folder, info, ext):
    title = clean(info.get("title"))
    if info.get("kind") == "series":
        se, ep = int(info["season"]), int(info["episode"])
        return season_dir(series_folder(Path(folder), title, info), se) / f"{title} S{se:02d}E{ep:02d}{ext}"
    m = re.match(r"\d{4}", str(info.get("year") or ""))
    if m:
        title = f"{title} ({m.group(0)})"
    return Path(folder) / title / f"{title}{ext}"


def guess_ext(s, resp):
    hints = s.get("behaviorHints") or {}
    names = [hints.get("filename"), resp.headers.get_filename(),
             urllib.parse.unquote(urllib.parse.urlparse(resp.geturl()).path),
             urllib.parse.unquote(urllib.parse.urlparse(s.get("url") or "").path)]
    for n in names:
        ext = os.path.splitext(n or "")[1].lower()
        if ext in VIDEO_EXT:
            return ext
    return MIME_EXT.get(resp.headers.get_content_type(), ".mkv")


class NotReady(Exception):
    """Debrid dopiero sciaga plik do chmury; warto sprobowac za chwile."""


def expected_size(s):
    size = (s.get("behaviorHints") or {}).get("videoSize")
    if size:
        return float(size)
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(TB|GB|MB)\b", f"{s.get('name')} {s.get('title') or s.get('description')}", re.I)
    if not m:
        return 0
    return float(m.group(1).replace(",", ".")) * 1024 ** {"MB": 2, "GB": 3, "TB": 4}[m.group(2).upper()]


def check_size(s, total):
    """Druga linia obrony: plik wielokrotnie mniejszy niz w opisie to filmik zastepczy."""
    if 0 < total < 100 * 2 ** 20 and expected_size(s) > 10 * total:
        raise NotReady


def check_placeholder(final_url):
    """Dodatki z debridem zamiast bledu przekierowuja na krotki filmik z komunikatem."""
    m = re.search(r"/videos/(downloading|failed|limits|blocked)\w*\.mp4$", urllib.parse.urlparse(final_url).path)
    if not m:
        return
    if m.group(1) == "downloading":
        raise NotReady
    if m.group(1) == "limits":
        raise Fatal("Przekroczono limit na koncie Real-Debrid. Spróbuj później.")
    raise AppError("Real-Debrid odrzucił ten plik. Sprawdź konto albo wybierz inny stream.")


def fetch(job, url, headers, part):
    """Jedna proba pobrania; wznawia istniejacy plik .part."""
    have = part.stat().st_size if part.exists() else 0
    req = urllib.request.Request(url, headers={"User-Agent": UA, **headers})
    if have:
        req.add_header("Range", f"bytes={have}-")
    try:
        resp = urllib.request.urlopen(req, timeout=120)
    except urllib.error.HTTPError as e:
        m = re.search(r"/(\d+)$", e.headers.get("Content-Range") or "")
        if e.code == 416 and m and int(m.group(1)) == have:
            job["total"] = job["done"] = have
            return
        if e.code == 416:
            part.unlink()
        raise
    with resp:
        check_placeholder(resp.geturl())
        ctype = resp.headers.get_content_type()
        if ctype.startswith("text/") or "json" in ctype or "mpegurl" in ctype:
            raise AppError("Serwer nie zwrócił pliku wideo (link mógł wygasnąć). Wyszukaj streamy ponownie.")
        if have and resp.status != 206:
            have = 0  # serwer nie wspiera wznawiania
        length = resp.headers.get("Content-Length")
        total = have + int(length) if length else 0
        check_size(job["stream"], total)
        job["total"] = total
        job["ext"] = guess_ext(job["stream"], resp)
        job["done"] = have
        job["status"] = "pobieranie"
        t0, d0 = time.monotonic(), have
        t1, d1 = t0, have
        with open(part, "ab" if have else "wb") as f:
            while not job["cancel"]:
                chunk = resp.read1(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                job["done"] += len(chunk)
                now = time.monotonic()
                if now - t0 >= 1:
                    speed = (job["done"] - d0) / (now - t0)
                    job["speed"] = 0.75 * job["speed"] + 0.25 * speed if job["speed"] else speed
                    t0, d0 = now, job["done"]
                if now - t1 >= STALL * patience(job):
                    if job["alts"] and job["done"] - d1 < STALL_SPEED * (now - t1):
                        raise Stalled
                    t1, d1 = now, job["done"]
    if not job["cancel"] and job["total"] and job["done"] < job["total"]:
        raise ConnectionError("połączenie przerwane")
    if not job["cancel"]:
        try:
            check_size(job["stream"], job["done"])
        except NotReady:
            part.unlink()
            raise


def wait_for_slot(job, first=False):
    """Czeka na wolne miejsce, w kolejnosci dodania. False = anulowano w kolejce."""
    with LOCK:
        if job not in QUEUE:
            QUEUE.insert(0 if first else len(QUEUE), job)
    while True:
        with LOCK:
            if job["cancel"]:
                QUEUE.remove(job)
                return False
            if QUEUE[0] is job and len(BUSY) < PARALLEL["limit"]:
                BUSY.append(QUEUE.pop(0))
                return True
        time.sleep(0.2)


def free_slot(job):
    with LOCK:
        if job in BUSY:
            BUSY.remove(job)


def patience(job):
    """Gdy jest juz ponad polowa pliku, dluzej trzymamy sie tego samego zrodla."""
    return 3 if job["total"] and job["done"] > job["total"] / 2 else 1


def online():
    """Czy dziala internet? Bez niego zmiana zrodla nie ma sensu."""
    for url in (f"{CINEMETA}/manifest.json", aktualizacja.API):
        try:
            urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=8).close()
            return True
        except urllib.error.HTTPError:
            return True
        except (OSError, http.client.HTTPException):
            pass
    return False


def pause(job, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end and not job["cancel"]:
        time.sleep(min(0.5, seconds))


def part_path(folder, info, key):
    return str(target_path(folder, info, f".{hashlib.sha1(key.encode()).hexdigest()[:10]}.part"))


def use_source(job, source):
    """Przestawia pobieranie na inne zrodlo; niedokonczony plik poprzedniego jest juz niepotrzebny."""
    url, headers, key = stream_source(source["stream"])
    part = part_path(job["folder"], job["info"], key)
    if part != job["part"]:
        try:
            Path(job["part"]).unlink(missing_ok=True)
        except OSError:
            pass
    job.pop("ext", None)
    job.update(stream=source["stream"], url=url, headers=headers, part=part, done=0, total=0, speed=0)


def switch(job, why, ready=False):
    """Nastepne najlepsze zrodlo. ready = tylko takie, ktore jest gotowe od razu."""
    for source in list(job["alts"]):
        if ready and not source["ready"]:
            continue
        with LOCK:
            job["alts"].remove(source)
            try:
                use_source(job, source)
            except (AppError, ValueError):
                continue
        n = len(job["sources"]) - len(job["alts"])
        job["src"] = f"zmienione źródło ({n} z {len(job['sources'])}): {source['name']}, bo {why}"
        print(f"{job['label']}: {job['src']}")
        save_queue()
        return True
    return False


def download(job):
    """Pobiera plik do .part. Gdy zrodlo zawodzi, bierze nastepne; blad dopiero po ostatnim."""
    if not wait_for_slot(job):
        return
    fails, waits = 0, 0
    while not job["cancel"]:
        part = Path(job["part"])
        before = 0
        try:
            part.parent.mkdir(parents=True, exist_ok=True)
            before = part.stat().st_size if part.exists() else 0
            if job["stream"].get("infoHash"):
                ensure_stremio(job)
                if job["cancel"]:
                    return
            job["status"] = "łączenie"
            return fetch(job, job["url"], job["headers"], part)
        except Fatal:
            raise
        except Stalled:
            switch(job, "poprzednie stało w miejscu")
            fails, waits = 0, 0
        except AppError as e:
            if not switch(job, "poprzednie nie działało"):
                raise e
            fails, waits = 0, 0
        except NotReady:
            waits += 1
            if waits * RD_WAIT > RD_SWITCH and switch(job, "poprzednie nie było gotowe w Real-Debrid", ready=True):
                fails, waits = 0, 0
                continue
            if waits > RD_TRIES:
                if switch(job, "poprzednie nie było gotowe w Real-Debrid"):
                    fails, waits = 0, 0
                    continue
                raise AppError("Zamiast filmu przychodzi tylko krótki filmik zastępczy. "
                               "Spróbuj później albo wybierz inny stream.")
            job.update(status="czekam, aż Real-Debrid przygotuje plik", done=0, total=0)
            free_slot(job)      # niech w tym czasie pobiera sie nastepny
            pause(job, RD_WAIT)
            wait_for_slot(job, first=True)
        except (OSError, http.client.HTTPException) as e:
            if getattr(e, "errno", None) == 28:
                raise Fatal("Brak miejsca na dysku.")
            answered = isinstance(e, urllib.error.HTTPError)
            local = isinstance(e, OSError) and not isinstance(e, urllib.error.URLError) and e.filename is not None
            if not answered and not local and not online():
                job.update(status="brak internetu, czekam", speed=0)
                pause(job, 15 if "PICKER_FAST" not in os.environ else 0.2)
                continue
            after = part.stat().st_size if part.exists() else 0
            fails = 1 if after > before else fails + 1
            if fails >= 2 * patience(job) and not local and switch(job, "poprzednie nie działało"):
                fails, waits = 0, 0
                continue
            if fails >= 5:
                raise
            job["status"] = "ponawiam"
            pause(job, min(2 ** fails, 15) if "PICKER_FAST" not in os.environ else 0.05)


def run_job(job):
    try:
        if not job["path"]:
            download(job)
            part = Path(job["part"])
            if job["cancel"]:
                part.unlink(missing_ok=True)
                job["status"] = "anulowane"
                return
            with LOCK:
                dest = target_path(job["folder"], job["info"], job.get("ext", ".mkv"))
                n, base = 2, dest
                taken = {j["path"] for j in JOBS.values() if j is not job}
                while dest.exists() or str(dest) in taken:
                    dest = base.with_name(f"{base.stem} - wersja {n}{base.suffix}")
                    n += 1
                job["path"] = str(dest)
            save_queue()        # przed zmiana nazwy, zeby po naglym zamknieciu nie pobierac od nowa
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.replace(part, dest)
            except OSError:
                job["path"] = ""
                raise
            free_slot(job)
        else:
            free_slot(job)
        if job["sub"] != "nie" and not job.pop("tv_only", False):
            add_subs(job)
            save_queue()
        cfg = load_config()
        if cfg["tv_auto"] and cfg["tv_dir"] and job["subs"] != "niepewne" and not job["cancel"]:
            job["status"] = "telewizor"
            save_queue()
            to_tv(job)
        tell_jellyfin(job)
        job["status"] = "gotowe"
        to_library(job)
    except Exception as e:
        job["error"] = explain(e)
        job["status"] = "błąd"
    finally:
        free_slot(job)
        job["speed"] = 0
        save_queue()


# ---------- napisy (napisy.py = projekt NapiSync) ----------
SUBS_LOCK = threading.Lock()    # synchronizacja mocno obciaza procesor, wiec po jednym pliku naraz
SUBS_JOB = {"job": None}


def stage(job, name):
    """Kolejny etap: strona pokazuje, ktory z kolei i ile z niego zrobione."""
    if name in job["plan"]:
        job["at"] = job["plan"].index(name)
    job.update(p_done=0, p_total=0, speed=0, since=time.time())


def stage_progress(done, total):
    job = SUBS_JOB["job"]
    if job:
        spent = time.time() - job["since"]
        job.update(p_done=done, p_total=total, speed=done / spent if spent > 2 else 0)


def subs_say(*text, **_):
    job, line = SUBS_JOB["job"], " ".join(map(str, text)).strip()
    if line:
        print("[napisy]", line)
        if job:
            job["step"] = line.splitlines()[0].lstrip("> ")


napisy.mow = subs_say
napisy.postep = stage_progress
napisy.przerwano = lambda: bool(SUBS_JOB["job"] and SUBS_JOB["job"]["cancel"])


def embed(job, path, srt, lang):
    """Zamienia pobrany plik na MKV, w ktorym sa tylko te napisy."""
    out, n = path.with_suffix(".mkv"), 2
    while out != path and out.exists():
        out = path.with_name(f"{path.stem} - wersja {n}.mkv")
        n += 1
    stage(job, "Wbudowanie")
    napisy.wbuduj(path, srt, out, lang)
    job["path"] = str(out)
    save_queue()
    if out != path:
        path.unlink()
    srt.unlink()


def add_subs(job, force=False):
    """Po pobraniu: napisy -> synchronizacja -> jeden plik albo .srt obok. Blad nie psuje pobranego filmu."""
    job.update(status="napisy", step="czekam na swoją kolej", note="", subs="")
    stage(job, "Napisy")
    while not SUBS_LOCK.acquire(timeout=0.5):
        if job["cancel"]:
            job.update(note="bez nowych napisów (anulowano)", subs="brak")
            return
    try:
        SUBS_JOB["job"] = job
        cfg, path, info = load_config(), Path(job["path"]), job["info"]
        lang = cfg["sub_lang"]
        srt = napisy.cel(path, lang)
        if force:
            embed(job, path, srt, lang)
            job["note"] = "napisy wbudowane, czasy niepewne"
            return
        sources = napisy.zrodla(cfg["napisy"], cfg["sub_src"], lang)
        if not sources:
            raise AppError("żadne źródło nie jest gotowe, uzupełnij sekcję „Napisy”")
        napisy.przygotuj_silnik()
        series, year = info.get("kind") == "series", re.match(r"\d{4}", str(info.get("year") or ""))
        hints, text = job["stream"].get("behaviorHints") or {}, job["stream"].get("title") or job["stream"].get("description")
        what = {"typ": "episode" if series else "movie", "tytul": str(info.get("title") or ""),
                "rok": int(year.group(0)) if year else None,
                "sezon": int(info["season"]) if series else None, "odcinek": int(info["episode"]) if series else None,
                "imdb": str(info.get("id") or ""), "wydanie": hints.get("filename") or (str(text or "").splitlines() or [""])[0]}
        result = napisy.obsluz(path, {"jezyk": lang}, sources, nadpisz=True, opis_pliku=what)
        if result == "brak":
            job.update(note="nie znaleziono napisów", subs="brak")
        elif result == "niepewne":
            job.update(note=f"napisy mogą nie pasować, sprawdź plik {srt.name}", subs="niepewne")
        elif job["sub"] == "mkv":
            embed(job, path, srt, lang)
            job["note"] = "napisy wbudowane"
        else:
            job["note"] = f"napisy obok: {srt.name}"
    except napisy.Przerwane:
        job.update(note="bez nowych napisów (anulowano)", subs="brak")
    except napisy.Limit:
        job.update(note="dzienny limit bazy napisów wyczerpany, spróbuj jutro", subs="brak")
    except Exception as e:
        job.update(note=f"napisy się nie udały: {explain(e)}", subs="brak")
    finally:
        SUBS_JOB["job"] = None
        SUBS_LOCK.release()
        job.update(step="", speed=0)


def to_tv(job):
    """Kopia gotowego filmu na dysk USB do telewizora. Blad nie psuje pobranego filmu."""
    job.update(status="telewizor", step="czekam na swoją kolej", tv="")
    stage(job, "Telewizor")
    while not SUBS_LOCK.acquire(timeout=0.5):
        if job["cancel"]:
            job["tv"] = "kopiowanie na TV anulowane"
            return
    try:
        SUBS_JOB["job"] = job
        path = Path(job["path"])
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            napisy.przygotuj_silnik()
        stage(job, "Telewizor")
        series = job["info"].get("kind") == "series"
        sub = Path("Seriale", path.parent.parent.name, path.parent.name) if series else Path("Filmy")
        notes = napisy.na_telewizor(path, load_config()["tv_dir"], sub, stage_progress)
        job["tv"] = "; ".join(["skopiowane na TV", *notes])
    except napisy.Przerwane:
        job["tv"] = "kopiowanie na TV anulowane"
    except Exception as e:
        job["tv"] = f"nie skopiowano na TV: {explain(e)}"
    finally:
        SUBS_JOB["job"] = None
        SUBS_LOCK.release()
        job.update(step="", speed=0)


def tv_again(job):
    if not load_config()["tv_dir"]:
        raise AppError("Najpierw wybierz dysk w sekcji „Telewizor”.")
    with LOCK:
        if job["status"] != "gotowe":
            raise AppError("Poczekaj, aż plik będzie gotowy.")
        if not os.path.exists(job["path"]):
            raise AppError("Pobranego pliku nie ma już w tym miejscu.")
        job.update(status="telewizor", cancel=False, plan=["Telewizor"], at=0)

    def work():
        to_tv(job)
        job["status"] = "gotowe"
    threading.Thread(target=work, daemon=True).start()


# ---------- aktualizacje ----------
UPDATE = {"latest": "", "note": "", "error": "", "need_token": False, "restart": False, "server": None}
LIFE = {"boot": True, "info": "", "used": 0.0}   # used = kiedy ostatnio ktos cos kliknal


CHECK = int(os.environ.get("PICKER_CHECK", "3600"))
IDLE = int(os.environ.get("PICKER_IDLE", "1800"))


def busy():
    return any(j["status"] in ACTIVE for j in list(JOBS.values()))


def quit_app():
    if busy():
        raise AppError("Trwa pobieranie. Poczekaj, aż się skończy, albo je anuluj.")
    threading.Timer(0.5, UPDATE["server"].shutdown).start()


def check_update(timeout=15):
    """-> True, gdy jest nowsza wersja, ktora mozna zainstalowac."""
    current = aktualizacja.wersja()
    if not current:
        return False
    try:
        UPDATE["latest"], UPDATE["note"] = aktualizacja.najnowsza(load_config()["github"].get("token"), timeout)
        UPDATE.update(error="", need_token=False)
    except aktualizacja.BladAktualizacji as e:
        UPDATE.update(error=str(e), need_token=isinstance(e, aktualizacja.PotrzebnyToken))
        return False
    return UPDATE["latest"] != current and not aktualizacja.odrzucona(UPDATE["latest"])


def nobody_uses():
    """Nic sie nie pobiera i od pol godziny nikt nic nie kliknal, wiec restart nikomu nie przeszkodzi."""
    return not busy() and time.monotonic() - LIFE["used"] > IDLE


def watch_updates():
    """Sprawdza co godzine (bez internetu co 5 minut). W tle sam instaluje nowa wersje, gdy nikt nie korzysta."""
    last = time.time()      # zegar scienny, zeby po uspieniu komputera sprawdzic od razu
    while not UPDATE["restart"]:
        time.sleep(min(60, CHECK))
        try:
            fresh = time.time() - last < (300 if UPDATE["error"] else CHECK)
            if not fresh:
                last = time.time()
                check_update()
            state = update_state()
            if skrot.W_TLE and state["auto"] and state["available"] and not UPDATE["error"] and nobody_uses():
                print("Instaluję w tle nową wersję:", UPDATE["note"])
                install_update()
        except Exception as e:
            UPDATE["error"] = explain(e)
            print("Aktualizacja w tle się nie udała:", UPDATE["error"])


def update_state():
    current, cfg = aktualizacja.wersja(), load_config()
    new = bool(current and UPDATE["latest"] and UPDATE["latest"] != current)
    return {"version": (current or "")[:7], "available": new and not aktualizacja.odrzucona(UPDATE["latest"]),
            "rejected": new and aktualizacja.odrzucona(UPDATE["latest"]), "note": UPDATE["note"], "error": UPDATE["error"],
            "need_token": UPDATE["need_token"], "has_token": bool(cfg["github"].get("token")), "auto": cfg["auto_update"], "autostart": cfg["autostart"]}


def save_update(body):
    token = str(body.get("token") or "").strip()
    if token:
        if not re.fullmatch(r"[A-Za-z0-9_]{20,255}", token):
            raise AppError("To nie wygląda na token GitHub.")
        try:
            aktualizacja.najnowsza(token)
        except aktualizacja.BladAktualizacji as e:
            raise AppError(str(e))
    with LOCK:
        cfg = load_config()
        if token:
            cfg["github"] = {"token": token}
        cfg["auto_update"] = bool(body.get("auto"))
        cfg["autostart"] = bool(body.get("autostart"))
        if skrot.W_TLE:
            skrot.autostart(cfg["autostart"])
        save_config(cfg)
    check_update()
    return update_state()


def install_update():
    with LOCK:
        if busy():
            raise AppError("Poczekaj, aż skończą się pobierania, i wtedy zaktualizuj.")
        if not check_update():
            raise AppError(UPDATE["error"] or "Masz już najnowszą wersję.")
        try:
            aktualizacja.zainstaluj(UPDATE["latest"], load_config()["github"].get("token"))
        except aktualizacja.BladAktualizacji as e:
            raise AppError(str(e))
        UPDATE["restart"] = True
    threading.Timer(0.5, UPDATE["server"].shutdown).start()


def save_tv(body):
    folder = str(body.get("dir") or "").strip()
    if folder and not os.path.isdir(folder):
        raise AppError("Nie widzę tego dysku. Podłącz go i wybierz jeszcze raz.")
    if body.get("auto") and not folder:
        raise AppError("Wybierz dysk, na który mam kopiować.")
    with LOCK:
        cfg = load_config()
        cfg.update(tv_dir=folder, tv_auto=bool(body.get("auto")))
        save_config(cfg)


def subs_again(job, force):
    with LOCK:
        if job["status"] != "gotowe" or not job["subs"] or (force and job["subs"] != "niepewne"):
            raise AppError("Napisy do tego pliku są już zrobione albo w trakcie.")
        if not os.path.exists(job["path"]):
            raise AppError("Pobranego pliku nie ma już w tym miejscu.")
        job.update(status="napisy", cancel=False, at=0,
                   plan=["Wbudowanie"] if force else ["Napisy"] + ["Wbudowanie"] * (job["sub"] == "mkv"))

    def work():
        add_subs(job, force)
        tell_jellyfin(job)
        job["status"] = "gotowe"
        to_library(job)
    threading.Thread(target=work, daemon=True).start()


def subs_ready(cfg):
    return bool(napisy.zrodla(cfg["napisy"], cfg["sub_src"], cfg["sub_lang"]))


SUB_FIELDS = ("api_key", "login", "haslo", "n24_login", "n24_haslo", "subdl", "subsource", "jimaku")


def save_subs(body):
    lang = str(body.get("lang") or "").strip().lower()
    if not re.fullmatch(r"[a-z]{2}(-[a-z]{2})?", lang):
        raise AppError("Podaj kod języka, np. pl albo en.")
    src = [x for x in napisy.BAZY if x in (body.get("src") or [])]
    if not src:
        raise AppError("Zaznacz przynajmniej jedno źródło.")
    with LOCK:
        old = load_config()["napisy"]
    new = {k: str(body.get(k) or "").strip() or old.get(k, "") for k in SUB_FIELDS}
    for user, pwd in (("login", "haslo"), ("n24_login", "n24_haslo")):
        if new[user] != old.get(user, "") and not body.get(pwd):
            raise AppError("Po zmianie loginu wpisz też hasło.")
    for x in src:
        if not all(new[k] for k in napisy.BAZY[x].klucze):
            raise AppError(f"{napisy.BAZY[x].nazwa}: uzupełnij klucz albo odznacz to źródło.")
    if "opensubtitles" in src and any(new[k] != old.get(k, "") for k in ("api_key", "login", "haslo")):
        try:
            api = napisy.OpenSubtitles(new)
            api._zapytaj("GET", "/subtitles", {"imdb_id": 133093, "languages": lang})
            api.zaloguj()
        except (napisy.BladApi, napisy.Limit) as e:
            raise AppError(f"OpenSubtitles nie przyjęło danych: {e}")
    with LOCK:
        cfg = load_config()
        cfg.update(napisy=new, sub_lang=lang, sub_src=src)
        save_config(cfg)
    skipped = [napisy.BAZY[x].nazwa for x in src if napisy.BAZY[x].jezyki and lang not in napisy.BAZY[x].jezyki]
    return {"note": f"Dla języka „{lang}” nie użyję: {', '.join(skipped)}." if skipped else ""}


ACTIVE = ("napisy", "telewizor", "czekam, aż Real-Debrid przygotuje plik", "w kolejce", "łączenie", "pobieranie", "ponawiam", "uruchamiam Stremio", "brak internetu, czekam")


def prepare(job, cfg):
    job.update(status="w kolejce", error="", cancel=False, speed=0, step="", note="", subs="", tv="", jf="", at=0, since=time.time(), p_done=0, p_total=0)
    PARALLEL["limit"] = cfg["parallel"]
    job["plan"] = (["Pobieranie"] + ["Napisy"] * (job["sub"] != "nie") + ["Wbudowanie"] * (job["sub"] == "mkv")
                   + ["Telewizor"] * bool(cfg["tv_auto"] and cfg["tv_dir"]))


def start(job, cfg=None, tv_only=False):
    prepare(job, cfg or load_config())
    if tv_only:
        job["tv_only"] = True
    if not job["path"]:
        QUEUE.append(job)       # od razu, zeby odcinki szly po kolei
    threading.Thread(target=run_job, args=(job,), daemon=True).start()


def retry(job):
    """Ponow po bledzie: od poczatku listy zrodel."""
    if job["path"] and not os.path.exists(job["path"]):
        job["path"] = ""
    if not job["path"] and job["src"]:
        use_source(job, job["sources"][0])
        job["src"] = ""
    job["alts"] = job["sources"][1:]
    start(job)


def forget(job):
    with LOCK:
        if job["status"] in ACTIVE:
            raise AppError("To pobieranie jeszcze trwa. Najpierw je anuluj.")
        JOBS.pop(job["id"], None)
        if not job["path"]:
            try:
                Path(job["part"]).unlink(missing_ok=True)
            except OSError:
                pass
    save_queue()


def check_folder(folder):
    folder = os.path.expanduser((folder or "").strip().strip('"'))
    if not folder or not os.path.isabs(folder):
        raise AppError("Podaj pełną ścieżkę folderu, np. "
                       + (str(Path.home() / "Movies") if MAC else "E:\\Jellyfin\\Filmy"))
    if not os.path.isdir(folder):
        raise AppError(f"Folder nie istnieje: {folder}")
    return folder


def as_source(s):
    d = describe(s, "")
    return {"stream": s, "ready": d["ready"], "name": ", ".join(x for x in (d["quality"], d["size"]) if x) or "bez opisu"}


def new_job(stream, info, folder, sub, cfg, alts=()):
    s = STREAMS.get(stream)
    if not s:
        raise AppError("Lista streamów jest nieaktualna. Wyszukaj ponownie.")
    url, headers, key = stream_source(s)
    part = part_path(folder, info, key)
    if any(j["part"] == part and j["status"] in ACTIVE for j in JOBS.values()):
        raise AppError("Ten stream już się pobiera.")
    jid = uuid.uuid4().hex
    job = {"id": jid, "stream": s, "url": url, "headers": headers, "part": part,
           "folder": folder, "info": info, "label": target_path(folder, info, "").name,
           "done": 0, "total": 0, "path": "", "sub": sub, "src": "",
           "sources": [as_source(x) for x in (s, *(STREAMS[a] for a in list(alts)[:5] if a in STREAMS and a != stream))]}
    job["alts"] = job["sources"][1:]
    start(job, cfg)
    JOBS[jid] = job
    return jid


def new_download(body):
    """Jeden film/odcinek albo wiele naraz (items). Blad jednego odcinka nie zatrzymuje reszty."""
    items = body.get("items") or [body]
    folder = check_folder(body.get("folder"))
    sub = body.get("sub") if body.get("sub") in ("mkv", "srt", "nie") else "nie"
    if sub != "nie" and not subs_ready(load_config()):
        raise AppError("Najpierw uzupełnij sekcję „Napisy” na górze strony albo wybierz „Bez napisów”.")
    added, errors = [], []
    series_dir(folder, [x["info"] for x in items], load_config())
    with LOCK:
        cfg = load_config()
        cfg["series_dir" if items[0]["info"].get("kind") == "series" else "movie_dir"] = folder
        cfg["sub_mode"] = sub
        if body.get("parallel"):
            cfg["parallel"] = min(5, max(1, int(body["parallel"])))
        save_config(cfg)
        for x in items:
            try:
                new_job(x.get("stream"), x["info"], folder, sub, cfg, x.get("alts") or ())
                added.append(x.get("stream"))
            except AppError as e:
                if "items" not in body:
                    raise
                errors.append((f"odcinek {x['info'].get('episode')}" if x["info"].get("kind") == "series" else x["info"].get("title", "?")) + f": {e}")
    save_queue()
    return {"added": added, "errors": errors}


def season_state(body):
    """Wolne miejsce w folderze i odcinki, ktore juz w nim sa."""
    folder, have, items, cfg = check_folder(body.get("folder")), [], body.get("items") or [], load_config()
    series_dir(folder, items, cfg)
    library, error = [], ""
    if cfg["jellyfin"].get("url") and items:
        try:
            owned = jellyfin.odcinki(cfg["jellyfin"], items[0])
            library = [x["video"] for x in items if (int(x["season"]), int(x["episode"])) in owned]
        except jellyfin.BladJellyfin as e:
            error = str(e)
    for x in items:
        if on_disk(folder, x):
            have.append(x["video"])
    return {"free": shutil.disk_usage(folder).free, "have": have, "library": library, "error": error}


def pick_folder(initial):
    """Systemowe okno wyboru folderu, w osobnym procesie (tkinter lubi glowny watek)."""
    if MAC:
        script = ("on run argv", "activate", "try",
                  'return POSIX path of (choose folder with prompt "Wybierz folder" default location (POSIX file (item 1 of argv)))',
                  "on error number -128", 'return ""', "end try", "end run")
        start_dir = initial if initial and os.path.isdir(initial) else str(Path.home())
        p = subprocess.run(["osascript", *(x for line in script for x in ("-e", line)), start_dir],
                           capture_output=True, text=True)
        if p.returncode:
            raise AppError("Okno wyboru folderu jest niedostępne. Wklej ścieżkę ręcznie.")
        out = p.stdout.strip()
        return os.path.normpath(out) if out else ""
    code = ("import sys,tkinter as t;from tkinter import filedialog as f;r=t.Tk();r.withdraw();"
            "r.attributes('-topmost',True);"
            "sys.stdout.buffer.write((f.askdirectory(initialdir=sys.argv[1],parent=r) or '').encode('utf-8'))")
    p = subprocess.run([sys.executable, "-c", code, initial or str(Path.home())], capture_output=True)
    if p.returncode:
        raise AppError("Okno wyboru folderu jest niedostępne. Wklej ścieżkę ręcznie.")
    out = p.stdout.decode("utf-8").strip()
    return os.path.normpath(out) if out else ""


# ---------- HTTP ----------
PASSIVE = {("GET", "/api/jobs"), ("GET", "/api/update"), ("GET", "/api/state"), ("GET", "/api/watchlist"), ("GET", "/api/biblioteka")}     # o to strona pyta sama


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode("utf-8") if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def handle_req(self, body):
        # Obce strony otwarte w przegladarce nie moga sterowac aplikacja.
        if self.headers.get("Host") not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
            return self.send(403, {"error": "Niedozwolony host"})
        u = urllib.parse.urlparse(self.path)
        a = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        if self.command == "GET" and u.path == "/":
            return self.send(200, BOOT if LIFE["boot"] else PAGE, "text/html")
        if self.command == "GET" and u.path == "/favicon.ico":
            return self.send(200, skrot.IKONA, "image/x-icon")
        if self.headers.get("X-Picker") != "1":
            return self.send(403, {"error": "Brak nagłówka aplikacji"})
        if (self.command, u.path) not in PASSIVE:
            LIFE["used"] = time.monotonic()
        try:
            self.send(200, self.route(self.command, u.path, a, body))
        except AppError as e:
            self.send(400, {"error": str(e)})
        except (OSError, ValueError) as e:
            self.send(502, {"error": explain(e)})
        except Exception as e:
            self.send(500, {"error": f"Nieoczekiwany błąd: {explain(e)}"})

    def route(self, method, path, a, body):
        kind = "series" if (a.get("kind") or body.get("kind")) == "series" else "movie"
        key = (method, path)
        if key == ("GET", "/api/state"):
            cfg, info = load_config(), LIFE["info"]
            LIFE["info"] = ""       # pokazujemy raz
            # adresy dodatkow moga zawierac prywatne klucze, wiec UI dostaje same nazwy
            return {"addons": [x["name"] for x in cfg["addons"]], "movie_dir": cfg["movie_dir"],
                    "series_dir": cfg["series_dir"], "warn": cfg.get("warn", ""), "sub_lang": cfg["sub_lang"],
                    "sub_mode": cfg["sub_mode"], "sub_src": cfg["sub_src"], "tv_dir": cfg["tv_dir"], "tv_auto": cfg["tv_auto"],
                    "parallel": cfg["parallel"], "info": info, "background": skrot.W_TLE,
                    "sub_have": [k for k in SUB_FIELDS if cfg["napisy"].get(k)], "sub_ready": subs_ready(cfg),
                    "jellyfin": cfg["jellyfin"].get("url", "")}
        if key == ("POST", "/api/quit"):
            quit_app()
            return {}
        if key == ("GET", "/api/search"):
            return search(kind, a["q"])
        if key == ("GET", "/api/episodes"):
            return episodes(a["id"])
        if key == ("GET", "/api/streams"):
            return find_streams(kind, a["id"])
        if key == ("GET", "/api/watchlist"):
            return watchlist(a.get("refresh") == "1")
        if key == ("POST", "/api/watchlist"):
            save_watchlist(str(body.get("url") or ""))
            return {}
        if key == ("GET", "/api/biblioteka"):
            biblioteka.odswiez(library_dirs)
            return biblioteka.spis()
        if key == ("POST", "/api/biblioteka/odswiez"):
            biblioteka.odswiez(library_dirs, wymus=True)
            return {}
        if key == ("GET", "/api/biblioteka/pozycja"):
            return library_item(a["key"])
        if key == ("POST", "/api/biblioteka/popraw"):
            return library_fix(body)
        if key == ("GET", "/api/biblioteka/foldery"):
            return library_folders()
        if key == ("POST", "/api/biblioteka/foldery"):
            return library_folders(body)
        if key == ("POST", "/api/biblioteka/pokaz"):
            return show_file(body)
        if key == ("POST", "/api/library"):
            return in_library(body.get("items") or [])
        if key == ("POST", "/api/jellyfin"):
            return save_jellyfin(body)
        if key == ("GET", "/api/jobs"):
            keys = ("id", "label", "status", "error", "done", "total", "speed", "path", "step", "note", "src", "subs", "tv", "jf", "plan", "at",
                    "p_done", "p_total")
            return [{k: j.get(k) for k in keys} for j in reversed(list(JOBS.values()))]
        if key == ("POST", "/api/addon"):
            add_addon(body["url"])
            return {}
        if key == ("POST", "/api/addon/remove"):
            with LOCK:
                cfg = load_config()
                del cfg["addons"][int(body["index"])]
                save_config(cfg)
            return {}
        if key == ("POST", "/api/folder"):
            return {"folder": pick_folder(body.get("initial"))}
        if key == ("POST", "/api/download"):
            return new_download(body)
        if key == ("POST", "/api/season"):
            return season_state(body)
        if key == ("POST", "/api/cancel"):
            JOBS[body["id"]]["cancel"] = True
            return {}
        if key == ("POST", "/api/retry"):
            with LOCK:
                j = JOBS[body["id"]]
                if j["status"] not in ACTIVE:
                    retry(j)
            save_queue()
            return {}
        if key == ("POST", "/api/forget"):
            forget(JOBS[body["id"]])
            return {}
        if key == ("POST", "/api/subs"):
            return save_subs(body)
        if key == ("GET", "/api/update"):
            return update_state()
        if key == ("POST", "/api/update/check"):
            check_update()
            return update_state()
        if key == ("POST", "/api/update/config"):
            return save_update(body)
        if key == ("POST", "/api/update/install"):
            install_update()
            return {}
        if key == ("POST", "/api/tv"):
            save_tv(body)
            return {}
        if key == ("POST", "/api/tv/copy"):
            tv_again(JOBS[body["id"]])
            return {}
        if key == ("POST", "/api/subs/again"):
            subs_again(JOBS[body["id"]], bool(body.get("force")))
            return {}
        if key == ("POST", "/api/open"):
            if not re.fullmatch(r"[\w:.-]+", body["id"]) or not re.fullmatch(r"[\w:.-]*", body.get("video", "")):
                raise AppError("Nieprawidłowy identyfikator.")
            open_stremio(f"stremio:///detail/{kind}/{body['id']}/{body.get('video') or ''}")
            return {}
        raise AppError("Nieznana operacja")

    def do_GET(self):
        self.handle_req({})

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            return self.send(400, {"error": "Błędne dane"})
        self.handle_req(body)


# Karta otwiera sie od razu, a aktualizacja potrafi chwile potrwac. Kazda gotowa strona nie ma id="boot".
BOOT = r"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><title>Stremio Picker</title>
<style>:root{color-scheme:dark}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#14161a;color:#eceef1;font:18px/1.5 "Segoe UI",system-ui,sans-serif}</style>
</head><body><p id="boot" role="status">Uruchamiam i sprawdzam aktualizacje…</p><script>
let n=0;const t=setInterval(async()=>{try{const r=await fetch('/');if(r.ok&&!(await r.text()).includes('id="boot"')){clearInterval(t);location.reload()}n=0}
catch{if(++n>40)document.getElementById('boot').textContent='Aplikacja się nie uruchomiła. Kliknij jej ikonę jeszcze raz.'}},700);
</script></body></html>"""


PAGE = r"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Stremio Picker</title>
<style>
:root{color-scheme:dark;--bg:#14161a;--card:#1e2127;--line:#323740;--fg:#eceef1;--dim:#a0a7b3;--acc:#f2b84b;--bad:#ff8d80;--ok:#7fd49a}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 "Segoe UI",system-ui,sans-serif}
main{max-width:1120px;margin:0 auto;padding:28px 16px 60px}
h1{font-size:22px;margin:0 0 18px}h2{font-size:18px;margin:28px 0 10px}
button,input,select{font:inherit;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:9px 14px;min-width:0}
button{cursor:pointer}button:hover{border-color:var(--acc)}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.main{background:var(--acc);border-color:var(--acc);color:#1b1503;font-weight:600}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.grow{flex:1 1 220px}
.dim{color:var(--dim);font-size:14px}.err{color:var(--bad)}
#msg{margin:12px 0;min-height:24px}
#results{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:14px}
.poster{padding:0;overflow:hidden;text-align:left;display:flex;flex-direction:column}
.poster img{width:100%;aspect-ratio:2/3;object-fit:cover;background:#2a2e36}
.poster span{padding:8px 10px;font-size:14px;line-height:1.35}.own{color:var(--ok);font-size:13px}.poster .own{padding-top:0}
.s{border:1px solid var(--line);border-radius:8px;background:var(--card);margin-bottom:8px}
.s.open{border-color:var(--acc)}
.s>button{all:unset;box-sizing:border-box;width:100%;display:grid;grid-template-columns:64px 76px 130px 130px 1fr minmax(0,130px);gap:12px;padding:12px 14px;cursor:pointer;align-items:start}
.s>button:focus-visible{outline:2px solid var(--acc);border-radius:8px}
.s>button[disabled]{cursor:default;opacity:.55}
.s .t{white-space:pre-line;overflow-wrap:anywhere;font-size:14px}
.s .p{padding:12px 14px;border-top:1px solid var(--line)}
.job{border-bottom:1px solid var(--line);padding:12px 0}.job b{overflow-wrap:anywhere}
#ub{border:1px solid var(--acc);border-radius:8px;padding:10px 14px;margin-bottom:16px}
#bar{position:fixed;left:0;right:0;bottom:0;z-index:5;border:0;border-top:1px solid var(--line);border-radius:0;padding:10px 0 12px;text-align:left;box-shadow:0 -6px 20px #0008}
#bar>div{max-width:1120px;margin:0 auto;padding:0 16px}#bar .top{display:flex;gap:12px;align-items:baseline}
#bar b{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#bar .pc{font-weight:600;font-variant-numeric:tabular-nums}
#bar.ok .pc{color:var(--ok)}#bar.bad .pc{color:var(--bad)}body.hasbar{padding-bottom:140px}
.stages{display:flex;gap:6px 18px;flex-wrap:wrap;font-size:13px;color:var(--dim);margin:4px 0}.stages .done{color:var(--ok)}.stages .now{color:var(--acc);font-weight:600}
progress{width:100%;height:8px;accent-color:var(--acc)}
details{border:1px solid var(--line);border-radius:8px;padding:10px 14px;margin-bottom:16px}summary{cursor:pointer}
details .row{margin-top:10px}.src{border-top:1px solid var(--line);padding:10px 0}.src label.n{display:flex;gap:10px;align-items:baseline;cursor:pointer}.src input[type=checkbox]{accent-color:var(--acc)}.src .dim{margin-left:4px}.src .row{margin-left:26px}a{color:var(--acc)}
.lab{font-size:14px}.lab small{display:block;color:var(--dim);font-size:12px}
.wrap{overflow-x:auto;margin:10px 0}table{width:100%;border-collapse:collapse;font-size:14px}
th{font-weight:400;color:var(--dim);text-align:left}th,td{padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:middle}
td.n{white-space:nowrap;font-variant-numeric:tabular-nums}tr.on td{background:#f2b84b14}td button{padding:4px 10px}td label{display:flex;gap:10px;cursor:pointer;min-width:170px}
input[type=checkbox]{accent-color:var(--acc)}.opt{font-size:14px;color:var(--dim)}.opt select,.opt input{color:var(--fg);padding:6px 8px;margin-left:4px}
nav{display:flex;gap:4px;margin:0 0 18px;border-bottom:1px solid var(--line)}nav button{background:none;border:0;border-bottom:2px solid transparent;border-radius:0;color:var(--dim);margin-bottom:-1px}nav button[aria-current]{color:var(--fg);border-color:var(--acc);font-weight:600}
body.lib #msg:empty{display:none}body.lib main>:not(h1,nav,#ub,#msg,#lib,#bar){display:none}
#lg{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:20px 14px;margin-top:18px}
.tile{all:unset;cursor:pointer;display:flex;flex-direction:column;min-width:0}.tile:focus-visible{outline:2px solid var(--acc);outline-offset:4px;border-radius:8px}.tile b{font-size:14px;line-height:1.35;margin-top:8px;overflow-wrap:anywhere}.tile:hover b{color:var(--acc)}.tile .dim{font-size:13px}
.pst{position:relative;display:grid;place-items:center;aspect-ratio:2/3;border-radius:8px;overflow:hidden;background:#2a2e36;color:var(--dim);font-size:15px;line-height:1.35;text-align:center;padding:12px;overflow-wrap:anywhere}.pst img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
#li .hero{position:relative;display:grid;grid-template-columns:210px 1fr;gap:26px;padding:26px;margin:14px 0 20px;border-radius:8px;overflow:hidden;background:var(--card)}#li .hero>*{position:relative}#li .hero>.bgi{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:.16}
#li h2{font-size:26px;line-height:1.25;margin:0 0 6px}#li .hero p{margin:12px 0;max-width:68ch}#li h3{font-size:16px;margin:22px 0 4px}#li dl{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;margin:0;font-size:14px}#li dt{color:var(--dim)}#li dd{margin:0}#li td:last-child{white-space:nowrap;text-align:right}
@media(max-width:600px){#li .hero{grid-template-columns:110px 1fr;gap:16px;padding:16px}#li h2{font-size:20px}#li .hero .long{grid-column:1/-1}}
@media(max-width:800px){.s>button{grid-template-columns:1fr 1fr}.s .t{grid-column:1/-1}}
</style></head><body><main>
<h1>Stremio Picker</h1>
<nav aria-label="Widok"><button id="nd" type="button">Pobieranie</button><button id="nb" type="button">Biblioteka</button></nav>
<details id="set"><summary>Dodatki (<span id="ac">0</span>)</summary>
<div id="addons"></div>
<form class="row" id="af"><input class="grow" id="au" type="password" autocomplete="off" aria-label="Adres dodatku" placeholder="https://…/manifest.json"><button>Dodaj</button></form>
<p class="dim">W Stremio: Dodatki → przy dodatku „Udostępnij” → skopiuj link i wklej tutaj. Link może zawierać Twój prywatny klucz, więc jest ukryty i zapisywany w postaci zaszyfrowanej. Nie wysyłaj go nikomu.</p></details>
<details id="ns"><summary>Napisy (<span id="nst"></span>)</summary>
<form id="nf"><p class="dim">Zaznaczone źródła są sprawdzane po kolei, aż napisy będą pasować do dźwięku. Pełne napisy, które są już w pliku, mają zawsze pierwszeństwo.</p>
<div id="srcs"></div>
<div class="row"><label>Język <input id="nl" size="4" maxlength="5" aria-label="Kod języka"></label><button class="main">Zapisz</button></div></form>
<p class="dim">Klucze i hasła są zapisywane w postaci zaszyfrowanej. Puste pole oznacza „bez zmian”. Przy pierwszym filmie aplikacja doinstaluje AutoSubSync, co potrwa kilka minut.</p></details>
<details id="ts"><summary>Telewizor (<span id="tst"></span>)</summary>
<form id="tf"><p class="dim">Kopiuje gotowe filmy na pendrive albo dysk USB, z którego odtworzysz je bez komputera. Dźwięk DTS, TrueHD i FLAC, którego telewizory Samsung nie odtwarzają, zamienia na Dolby Digital Plus. Dysk sformatuj jako exFAT.</p>
<div class="row"><input class="grow" id="td" aria-label="Dysk do telewizora" placeholder="Dysk USB, np. F:\ albo /Volumes/FILMY"><button type="button" id="tb">Wybierz dysk</button></div>
<div class="row"><label class="row grow"><input type="checkbox" id="ta"> Kopiuj automatycznie po każdym pobraniu</label><button class="main">Zapisz</button></div></form>
<p class="dim">Zanim odłączysz dysk, wysuń go bezpiecznie w systemie.</p></details>
<details id="wd"><summary>Watchlista (<span id="wst"></span>)</summary>
<form class="row" id="wf"><input class="grow" id="wu" type="password" autocomplete="off" aria-label="Link do watchlisty" placeholder="Link ze Stremboxd: https://…/manifest.json" required><button class="main">Połącz</button><button type="button" id="wx" hidden>Odłącz</button></form>
<p class="dim">Pokazuje filmy z Twojej watchlisty Letterboxd. Na <a href="https://stremboxd.com/configure" target="_blank" rel="noreferrer">stremboxd.com</a> podaj swoją nazwę użytkownika i włącz „Watchlist”. Jeśli masz już ten dodatek w Stremio: Dodatki → przy Stremboxd „Udostępnij” → skopiuj link. Link jest zapisywany w postaci zaszyfrowanej.</p></details>
<details id="js"><summary>Jellyfin (<span id="jst"></span>)</summary>
<form id="jf"><p class="dim">Pokazuje, co masz już w bibliotece, zapisuje pliki od razu w jej folderach i odświeża ją po każdym pobraniu.</p>
<div class="row"><input class="grow" id="ju" aria-label="Adres serwera Jellyfin" placeholder="http://127.0.0.1:8096" required><input class="grow" id="jk" type="password" autocomplete="off" aria-label="Klucz API Jellyfina"><button class="main">Połącz</button><button type="button" id="jx" hidden>Odłącz</button></div></form>
<p class="dim">Klucz utworzysz w Jellyfin: Kokpit → <a id="jl" target="_blank" rel="noreferrer">Klucze API</a> → plus. Jest zapisywany w postaci zaszyfrowanej. Adres bez zmian działa, gdy Jellyfin jest na tym komputerze.</p></details>
<details id="us"><summary>Aktualizacje (<span id="ust"></span>)</summary>
<form id="uf"><p class="dim" id="ui"></p>
<div class="row"><input class="grow" id="ut" type="password" autocomplete="off" aria-label="Token GitHub"><a href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noreferrer">Utwórz token</a></div>
<div class="row"><label class="row grow"><input type="checkbox" id="ua"> Aktualizuj automatycznie</label><label class="row grow" id="asl" hidden><input type="checkbox" id="as"> Uruchamiaj razem z Windowsem</label><button type="button" id="uc">Sprawdź teraz</button><button type="button" id="quit" hidden>Wyłącz aplikację</button><button class="main">Zapisz</button></div></form>
<p class="dim">Token jest potrzebny tylko wtedy, gdy repo jest prywatne. Wybierz „Only select repositories” → stremiopobieracz oraz uprawnienie Contents: Read-only. Jest zapisywany w postaci zaszyfrowanej.</p></details>
<div class="row" id="ub" hidden><span class="grow">Jest nowa wersja: <b id="un"></b></span><button class="main" id="ug">Zaktualizuj i uruchom ponownie</button></div>
<form class="row" id="sf"><select id="kind" aria-label="Typ"><option value="movie">Film</option><option value="series">Serial</option></select>
<input class="grow" id="q" aria-label="Tytuł" placeholder="Tytuł" required autofocus><button class="main">Szukaj</button></form>
<div id="msg" role="status"></div>
<div id="results"></div>
<section id="title" hidden><h2 id="tn"></h2>
<div class="row"><select id="season" aria-label="Sezon"></select><select id="ep" class="grow" aria-label="Odcinek"></select>
<button id="back">Wróć do wyników</button><button id="os">Otwórz w Stremio</button></div>
<div id="sn" hidden>
<div class="row opt" style="margin-top:14px"><label>Wybieraj <select id="ws"><option value="mid">złoty środek</option><option value="pic">najlepszy obraz</option><option value="small">małe pliki</option></select></label>
<label>Jakość do <select id="wq"><option value="">bez limitu</option><option>2160p</option><option>1080p</option><option>720p</option></select></label>
<label>Min. seedów <input id="wm" type="number" min="0" max="999" value="5" style="width:76px"></label>
<label>Naraz <select id="wp"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option></select></label>
<label><input type="checkbox" id="wl"> Tylko polskie</label></div>
<div class="row" style="margin-top:12px"><button id="all">Zaznacz cały sezon</button><button id="none">Odznacz</button><button class="main" id="find">Znajdź źródła</button><span class="dim" id="fs" role="status"></span></div>
<div id="qs"></div><p id="ms" role="status" hidden></p><div class="wrap"><table><thead><tr><th>Odcinek</th><th>Jakość</th><th>Rozmiar</th><th>Seedy</th><th>Dźwięk</th><th>Źródło</th><th></th></tr></thead><tbody id="et"></tbody></table></div>
<div class="row" id="go"></div></div>
<div id="sb" hidden><div class="row" style="margin:16px 0 10px"><input class="grow" id="f" aria-label="Filtr" placeholder="Filtruj, np. 1080p"><select id="so" aria-label="Sortowanie"><option value="rate">Sortuj: złoty środek</option><option value="q">Sortuj: jakość</option><option value="seeds">Sortuj: seedy</option><option value="size">Sortuj: najmniejsze</option><option value="">Sortuj: jak w dodatku</option></select><label class="row"><input type="checkbox" id="pl"> Tylko polskie</label><button id="csv">Eksportuj listę (CSV)</button></div>
<div class="dim" id="cnt" style="margin-bottom:8px"></div><div id="streams"></div></div></section>
<section id="lbx" hidden><h2>Watchlista</h2>
<div class="row opt"><label>Wybieraj <select id="fs_s"><option value="mid">złoty środek</option><option value="pic">najlepszy obraz</option><option value="small">małe pliki</option></select></label>
<label>Jakość do <select id="fs_q"><option value="">bez limitu</option><option>2160p</option><option>1080p</option><option>720p</option></select></label>
<label>Min. seedów <input id="fs_m" type="number" min="0" max="999" value="5" style="width:76px"></label>
<label><input type="checkbox" id="fs_l"> Tylko polskie</label><button id="wr">Odśwież</button></div>
<p id="wm2" class="dim" role="status"></p><div class="wrap" id="ww"><table><thead><tr><th>Film</th><th>Jakość</th><th>Rozmiar</th><th>Seedy</th><th>Dźwięk</th><th>Źródło</th><th></th></tr></thead><tbody id="wt"></tbody></table></div>
<p><button id="more" hidden></button></p><div class="row" id="wgo"></div></section>
<section id="lib" hidden><div id="ll">
<div class="row"><input class="grow" id="lq" type="search" aria-label="Szukaj w bibliotece" placeholder="Szukaj w bibliotece"><select id="lk" aria-label="Rodzaj"><option value="">Filmy i seriale</option><option value="movie">Filmy</option><option value="series">Seriale</option><option value="none">Bez dopasowania</option></select>
<select id="ls" aria-label="Kolejność"><option value="added">Ostatnio dodane</option><option value="name">Od A do Z</option><option value="year">Najnowsze</option><option value="rating">Najlepiej oceniane</option><option value="size">Największe</option></select><button id="lr" type="button">Odśwież</button></div>
<p class="dim" id="lm" role="status"></p><div id="lg"></div>
<details id="lf" style="margin-top:28px"><summary>Foldery biblioteki</summary><div id="lfl"></div><div class="row"><button id="lfa" type="button">Dodaj folder</button></div>
<p class="dim">Foldery, do których pobiera aplikacja, dodają się same. Usunięcie folderu z tej listy nie kasuje plików.</p></details></div>
<div id="li" hidden></div></section>
<section id="dl" hidden><h2>Pobieranie</h2><p class="dim" id="bg" hidden>Możesz zamknąć tę kartę. Pobieranie dokończy się w tle.</p><div id="jobs"></div></section>
<button id="bar" type="button" hidden title="Pokaż szczegóły"></button>
</main><script>
const $=i=>document.getElementById(i);let off=0,st={},cur=null,eps=[],list=[],req=0,openId=null;
const el=(t,p={},...c)=>{const e=Object.assign(document.createElement(t),p);e.append(...c);return e};
async function api(p,b){let r;try{r=await fetch('/api/'+p,{method:b?'POST':'GET',headers:{'X-Picker':'1'},body:b?JSON.stringify(b):undefined})}
 catch{throw Error('Aplikacja nie działa. Uruchom ją ponownie.')}
 const j=await r.json();if(!r.ok)throw Error(j.error);return j}
const msg=(t='',e)=>{$('msg').textContent=t;$('msg').className=e?'err':'dim'};
const guard=f=>async(...a)=>{try{await f(...a)}catch(e){msg(e.message,1)}};
async function state(){st=await api('state');if(st.warn)msg(st.warn,1);else if(st.info)msg(st.info);for(const i of['bg','asl','quit'])$(i).hidden=!st.background;$('ac').textContent=st.addons.length;$('wp').value=st.parallel;
 $('nst').textContent=st.sub_ready?'język: '+st.sub_lang+', źródła: '+st.sub_src.length:'nieustawione';$('nl').value=st.sub_lang;sources();$('tst').textContent=st.tv_dir?st.tv_dir+(st.tv_auto?', automatycznie':''):'nieustawiony';$('td').value=st.tv_dir;$('ta').checked=st.tv_auto;$('jst').textContent=st.jellyfin?'połączony':'niepołączony';$('ju').value=st.jellyfin||'http://127.0.0.1:8096';$('jk').placeholder='Klucz API'+(st.jellyfin?': zapisany':'');$('jx').hidden=!st.jellyfin;jlink();if(!st.addons.length)$('set').open=true;
 $('addons').replaceChildren(...st.addons.map((n,i)=>el('div',{className:'row'},el('span',{className:'grow',textContent:n}),
 el('button',{textContent:'Usuń',onclick:guard(async()=>{await api('addon/remove',{index:i});await state()})}))))}
const SRC=[['animesub','AnimeSub.info','anime, polskie'],['napiprojekt','NapiProjekt','filmy i seriale, polskie'],
 ['napisy24','Napisy24','filmy i seriale, polskie',[['n24_login','Login'],['n24_haslo','Hasło']],'https://napisy24.pl'],
 ['opensubtitles','OpenSubtitles','wszystkie języki',[['api_key','Klucz API'],['login','Login (opcjonalnie)'],['haslo','Hasło']],'https://www.opensubtitles.com/consumers'],
 ['subdl','SubDL','wszystkie języki',[['subdl','Klucz API']],'https://subdl.com'],['subsource','SubSource','wiele języków, także polski',[['subsource','Klucz API']],'https://subsource.net'],
 ['subvault','SubVault','seriale, głównie angielskie'],['jimaku','Jimaku','anime, tylko japońskie',[['jimaku','Klucz API']],'https://jimaku.cc']];
function sources(){$('srcs').replaceChildren(...SRC.map(([id,n,d,f,u])=>{const c=el('input',{type:'checkbox',value:id,checked:st.sub_src.includes(id)}),
 k=el('div',{className:'row',hidden:!c.checked},...(f||[]).map(([k,t])=>{const i=el('input',{className:'grow',name:k,type:'password',autocomplete:'new-password',placeholder:t+(st.sub_have.includes(k)?': zapisane':'')});i.setAttribute('aria-label',n+': '+t);return i}),
 ...(u?[el('a',{href:u,target:'_blank',rel:'noreferrer',textContent:'Załóż konto'})]:[]));c.onchange=()=>k.hidden=!c.checked;
 return el('div',{className:'src'},el('label',{className:'n'},c,el('span',{},el('b',{textContent:n}),el('span',{className:'dim',textContent:' '+d+(f?'':', bez konta')}))),...(f?[k]:[]))}))}
$('af').onsubmit=guard(async e=>{e.preventDefault();msg('Dodaję…');await api('addon',{url:$('au').value});$('au').value='';msg('Dodatek dodany.');await state();wreset();guard(wload)();found={};own={};model=null;table();if(cur&&!$('sb').hidden)load()});
$('nf').onsubmit=guard(async e=>{e.preventDefault();msg('Sprawdzam i zapisuję…');const b={lang:$('nl').value,src:[...$('srcs').querySelectorAll('input[type=checkbox]:checked')].map(c=>c.value)};
 $('srcs').querySelectorAll('input[name]').forEach(i=>b[i.name]=i.value);const r=await api('subs',b);await state();$('ns').open=false;if(wl.linked){target($('wgo'),'movie_dir',wgo);wtable()}msg('Napisy ustawione. '+r.note);if(!$('sn').hidden){target($('go'),'series_dir',goSeason,have);table()}if(openId)draw()});
function upd(u){$('ust').textContent=!u.version?'wersja robocza':u.need_token?'potrzebny token':u.available?'jest nowa wersja':u.error?'nie sprawdzono':'aktualna';
 $('ui').textContent=!u.version?'Ta kopia nie pochodzi z ZIP-a z GitHuba, więc nie aktualizuje się sama.':'Wersja '+u.version+'. '+(u.error||(u.rejected?'Najnowsza wersja nie uruchomiła się poprawnie, więc została poprzednia.':u.available?'Dostępna nowa: '+u.note:'To najnowsza wersja.'));
 $('ut').placeholder='Token GitHub'+(u.has_token?': zapisany':'');$('ua').checked=u.auto;$('as').checked=u.autostart;$('ub').hidden=!u.available;$('un').textContent=u.note}
const update=async()=>upd(await api('update'));
$('uc').onclick=guard(async()=>{$('ust').textContent='sprawdzam…';upd(await api('update/check',{}))});
$('uf').onsubmit=guard(async e=>{e.preventDefault();upd(await api('update/config',{token:$('ut').value,auto:$('ua').checked,autostart:$('as').checked}));$('ut').value='';msg('Ustawienia aktualizacji zapisane.')});
$('quit').onclick=guard(async()=>{await api('quit',{});msg('Aplikacja jest wyłączona. Włączysz ją ikoną na pulpicie.');off=-1e9});
$('ug').onclick=guard(async()=>{$('ug').disabled=true;const old=(await api('update')).version;let down=false;msg('Instaluję nową wersję…');try{await api('update/install',{})}catch(e){$('ug').disabled=false;throw e}
 for(let i=0;i<60;i++){await new Promise(r=>setTimeout(r,1000));try{const v=(await(await fetch('/api/update',{headers:{'X-Picker':'1'}})).json()).version;if(v&&(v!==old||down||i>20)){location.reload();return}}catch{down=true}}msg('Uruchom aplikację ponownie.',1)});
setInterval(()=>update().catch(()=>{}),6e5);setTimeout(()=>update().catch(()=>{}),4e3);guard(update)();
$('tb').onclick=guard(async()=>{const r=await api('folder',{initial:$('td').value});if(r.folder)$('td').value=r.folder});
$('tf').onsubmit=guard(async e=>{e.preventDefault();await api('tv',{dir:$('td').value,auto:$('ta').checked});await state();last='';jobs();$('ts').open=false;msg('Ustawienia telewizora zapisane.')});
const jlink=()=>{const u=$('ju').value.trim().replace(/\/(web(\/.*)?)?$/,'');$('jl').href=(/^https?:\/\//.test(u)?u:'http://'+u)+'/web/#/dashboard/keys'};$('ju').oninput=jlink;
async function jset(b,t){const r=await api('jellyfin',b);$('jk').value='';await state();target($('go'),'series_dir',goSeason,have);if($('wgo').go)target($('wgo'),'movie_dir',wgo,()=>{});if(openId)draw();if(!$('sn').hidden)await have();await wload();msg((t+' '+r.note).trim())}
$('jf').onsubmit=guard(async e=>{e.preventDefault();msg('Łączę z Jellyfinem…');await jset({url:$('ju').value,key:$('jk').value},'Jellyfin połączony.');$('js').open=false});
$('jx').onclick=guard(()=>jset({url:''},'Jellyfin odłączony.'));
// dopisuje „w Jellyfin” przy tym, co jest w bibliotece
async function owned(k,l){if(!st.jellyfin||!l.length)return new Set;try{return new Set((await api('library',{items:l.map(m=>({key:m.id,kind:k,id:m.id,title:m.name,year:m.year}))})).have)}catch{return new Set}}
const mark=()=>el('span',{className:'own',textContent:'✓ w Jellyfin'});
$('sf').onsubmit=guard(async e=>{e.preventDefault();const n=++req,k=$('kind').value;$('title').hidden=true;$('results').hidden=false;$('results').replaceChildren();msg('Szukam…');
 const r=await api(`search?kind=${k}&q=`+encodeURIComponent($('q').value.trim()));if(n!==req)return;msg(r.length?'':'Brak wyników. Spróbuj tytułu angielskiego.');
 $('results').replaceChildren(...r.map(m=>el('button',{className:'poster',onclick:guard(()=>pick(k,m))},
 el('img',{src:/^https?:/.test(m.poster)?m.poster:'data:,',alt:'',loading:'lazy'}),el('span',{textContent:m.name+(m.year?` (${m.year})`:'')}))));
 const o=await owned(k,r);if(n===req)r.forEach((m,i)=>{if(o.has(m.id))$('results').children[i].append(mark())})});
async function pick(k,m){const n=++req;cur={kind:k,...m};eps=[];reset();$('results').hidden=true;$('title').hidden=false;$('sb').hidden=true;$('tn').textContent=m.name+(m.year?` (${m.year})`:'');owned(k,[m]).then(o=>{if(o.has(m.id)&&cur.id===m.id&&!$('tn').querySelector('.own'))$('tn').append(' ',mark())});
 $('season').hidden=$('ep').hidden=k!=='series';if(k!=='series')return load();
 msg('Wczytuję odcinki…');const r=await api('episodes?id='+encodeURIComponent(m.id));if(n!==req)return;eps=r;
 if(!eps.length){$('season').hidden=$('ep').hidden=true;return msg('Brak listy odcinków dla tego serialu.',1)}
 $('season').replaceChildren(...[...new Set(eps.map(e=>e.season))].map(s=>el('option',{value:s,textContent:s?'Sezon '+s:'Specjalne'})));fillEps();msg(HINT)}
function fillEps(){$('ep').replaceChildren(el('option',{value:'',textContent:'Wybierz odcinek'}),...eps.filter(e=>e.season==$('season').value).map(e=>el('option',{value:e.id,textContent:e.episode+'. '+e.name})));$('sb').hidden=true;reset();$('sn').hidden=false;target($('go'),'series_dir',goSeason,have);table();have()}
$('season').onchange=()=>{req++;fillEps();msg(HINT)};$('ep').onchange=guard(()=>{if($('ep').value)return load();req++;$('sb').hidden=true});
$('back').onclick=()=>{req++;$('title').hidden=true;$('results').hidden=false;msg()};
const vid=()=>cur.kind==='series'?$('ep').value:cur.id;
$('os').onclick=guard(()=>api('open',{kind:cur.kind,id:cur.id,video:vid()}));
const load=guard(async()=>{const n=++req,id=vid();$('sb').hidden=true;let r=found[id]&&{streams:found[id],errors:[]};
 if(!r){msg('Pobieram listę streamów…');r=await api(`streams?kind=${cur.kind}&id=`+encodeURIComponent(id));if(n!==req)return;if(cur.kind==='series'){found[id]=r.streams;table()}}
 list=r.streams;openId=null;msg(r.errors.length?'Nie odpowiedziały: '+r.errors.join('; '):list.length?'Kliknij stream, który chcesz pobrać.':'Dodatki nie znalazły streamów.',r.errors.length);
 $('sb').hidden=!list.length;draw()});
const shown=()=>{const o={rate:s=>rate(s,hours(),'mid'),q:s=>(QP[s.quality]||0)*1e6+sd(s),seeds:sd,size:s=>-(s.bytes||1e15)}[$('so').value],l=filtered();
 return o?l.map(s=>[o(s),s]).sort((a,b)=>(b[1].ok-a[1].ok)||b[0]-a[0]).map(x=>x[1]):l};
const filtered=()=>{const w=$('f').value.toLowerCase().split(/\s+/).filter(Boolean);return list.filter(s=>(!$('pl').checked||s.polish)&&w.every(x=>(s.quality+' '+s.addon+' '+s.audio+' '+s.subs+' '+s.text).toLowerCase().includes(x)))};
// folder + napisy + okno wyboru folderu; box.go() uruchamia pobieranie z tymi ustawieniami
function target(box,k,go,changed=()=>{}){const i=el('input',{className:'grow',value:st[k]});i.setAttribute('aria-label','Folder');i.oninput=()=>st[k]=i.value;i.onchange=changed;
 const m=el('select',{onchange:()=>st.sub_mode=m.value},...[['mkv','Jeden plik z napisami'],['srt','Napisy w osobnym pliku'],['nie','Bez napisów']].map(([v,t])=>el('option',{value:v,textContent:t})));m.value=st.sub_ready?st.sub_mode:'nie';m.setAttribute('aria-label','Napisy');
 box.go=guard(()=>go(i.value,m.value));
 box.replaceChildren(i,m,el('button',{textContent:'Wybierz folder',onclick:guard(async()=>{const r=await api('folder',{initial:i.value});if(r.folder){st[k]=i.value=r.folder;changed()}})}))}
const about=e=>({id:cur.id,kind:cur.kind,title:cur.name,year:cur.year,season:e.season,episode:e.episode});
// ---------- ocena zrodel: obraz, seedy i rozmiar, kazde od 0 do 1 ----------
const QP={'2160p':1,'1440p':.88,'1080p':.8,'720p':.55,'576p':.35,'480p':.3},QS=[...Object.keys(QP),''];
const NEED={'2160p':10,'1440p':4,'1080p':2,'720p':1,'576p':.6,'480p':.5}; // ile GB na godzine wystarcza na dobry obraz w H.264
const WAGI={mid:[.4,.3,.3],pic:[.75,.2,.05],small:[.2,.25,.55]};
const sd=s=>s.ready?1e5:s.seeds_n??-1;
const hours=e=>((e||eps.find(e=>e.id===vid())||{}).runtime||(cur.kind==='series'?45:115))/60;
function rate(s,h,style){const gb=s.bytes/2**30/h,t=s.text+' '+s.filename;
 const need=(NEED[s.quality]||1)*(/x265|h\.?265|hevc|\bav1\b/i.test(t)?.6:1);
 let pic=(QP[s.quality]||.4)*(gb?Math.min(1,Math.max(.4,Math.sqrt(gb/need))):.8);if(/\b(hd)?cam(rip)?\b|telesync|\bhdts\b/i.test(t))pic*=.2;
 const seeds=s.ready?1:s.seeds_n===null?.3:Math.min(1,Math.log1p(s.seeds_n)/Math.log1p(100)),size=gb?1/(1+gb/4):.5,w=WAGI[style];
 return w[0]*pic+w[1]*seeds+w[2]*size}
// zapasowe zrodla na wypadek awarii: nie wieksza jakosc, a polski dzwiek i napisy zostaja, jesli byly
const plDub=s=>/Polski/.test(s.audio);
function spare(s,l,h,style){const rel=release(s);return l.filter(x=>x.id!==s.id&&x.ok&&!x.pack&&!(x.torrent&&x.torrent===s.torrent&&x.addon===s.addon)&&(!s.polish||x.polish)&&(!plDub(s)||plDub(x))&&(QP[x.quality]||0)<=(QP[s.quality]||1)&&(x.ready||x.seeds_n!==0))
 .map(x=>[rate(x,h,style)+(rel&&release(x)===rel?1:0),x]).sort((a,b)=>b[0]-a[0]).slice(0,5).map(x=>x[1].id)}
// ---------- caly sezon ----------
const HINT='Zaznacz odcinki do pobrania albo wybierz jeden z listy.';
let sel=new Set,found={},own={},here=new Set,lib=new Set,free=null,wantQ=null,model=null,run=0,busy=new Set;
function reset(){run++;sel=new Set;found={};own={};here=new Set;lib=new Set;free=null;wantQ=null;model=null;busy=new Set;$('sn').hidden=true;$('fs').textContent='';$('find').disabled=false}
const had=e=>lib.has(e.id)?'już w Jellyfin':'już na dysku';
const season=()=>eps.filter(e=>e.season==$('season').value);
const future=e=>e.released>new Date().toISOString().slice(0,10);
const fits=e=>(found[e.id]||[]).filter(s=>s.ok&&!s.pack&&(!$('wl').checked||s.polish)&&(!$('wq').value||(QP[s.quality]||0)<=QP[$('wq').value])&&(s.ready||s.seeds_n===null||s.seeds_n>=+$('wm').value));
// ---------- to samo wydanie w innych odcinkach ----------
const EP=/\bs\d+[ ._]?e\d+(?:v\d)?\b|\b\d{1,2}x\d{2,3}\b|\bs\d+ - \d{1,4}(?:v\d)?\b|\s-\s\d{1,4}(?:v\d)?(?=[\s.[(]|$)|\be(?:p|pisode)?[ ._]?\d{1,4}(?:v\d)?\b/i;
const TECH=/\b(?:\d{3,4}p|4k|web(?:-?dl|-?rip)?|blu-?ray|b[dr]-?rip|bd|hdtv|dvd(?:rip)?|amzn|nf|cr|dsnp|hmax|x26[45]|h[ .]?26[45]|hevc|multi|dual)\b/i;
const fileName=s=>(s.filename||s.text.split('\n').find(l=>EP.test(l))||'').replace(/\.(mkv|mp4|avi|mov|webm|ts|m4v|wmv|mpe?g)$/i,'').replace(/[[(][0-9a-f]{8}[\])]/ig,'').replace(/_/g,' ').trim();
// nazwa bez numeru i tytulu odcinka, np. "oshi no ko|1080p web h 264 varyg"
function release(s){const n=fileName(s),m=EP.exec(n);if(!m)return'';const a=n.slice(m.index+m[0].length),i=a.search(TECH),c=x=>x.toLowerCase().replace(/\b(repack\d?|proper)\b/g,'').replace(/[^\p{L}\d]+/gu,' ').trim();
 const k=c(n.slice(0,m.index)),e=i<0?'':c(a.slice(i));return k&&(e||/^\[/.test(n))?k+'|'+e:''}
const team=s=>{const n=fileName(s),m=/^\[([^\]]+)\]/.exec(n)||/-([a-z\d]{2,})(?:\s*[[(].*)?$/i.exec(n);return m&&!/^\d+$/.test(m[1])?m[1].toLowerCase():''};
function same(e){if(!model)return null;const m=model,l=(found[e.id]||[]).filter(s=>s.ok&&!s.pack),near=l=>l.sort((a,b)=>(b.addon===m.addon)-(a.addon===m.addon)||Math.abs(a.bytes-m.bytes)-Math.abs(b.bytes-m.bytes))[0];
 const rel=release(m),tm=team(m);
 return near(l.filter(s=>m.torrent&&s.torrent===m.torrent&&s.quality===m.quality))||near(l.filter(s=>rel&&release(s)===rel))||near(l.filter(s=>tm&&team(s)===tm&&s.quality===m.quality))||null}
function follow(id,s){model=s;own={[id]:s.id};wantQ=null;sel.add(id);
 if(sel.size===1)season().forEach(e=>{if(!future(e)&&!here.has(e.id))sel.add(e.id)});return find()}
function plan(){const es=season().filter(e=>sel.has(e.id)),fit=new Map(es.map(e=>[e.id,fits(e)])),cover={};
 for(const l of fit.values())for(const g of new Set(l.map(s=>s.group)))if(g)cover[g]=(cover[g]||0)+1;
 // to samo wydanie w wielu odcinkach dostaje do 0,08 punktu, zeby sezon byl jednolity
 const best=(e,q)=>{let b=null,top=-1;for(const s of fit.get(e.id)){if(q!=null&&s.quality!==q)continue;const r=rate(s,hours(e),$('ws').value)+(cover[s.group]>1?.08*cover[s.group]/es.length:0);if(r>top){top=r;b=s}}return b};
 const pick=new Map(es.map(e=>[e.id,(own[e.id]&&found[e.id]?.find(s=>s.id===own[e.id]))||same(e)||(wantQ!=null&&best(e,wantQ))||best(e)]));return{es,best,pick}}
const sum=l=>l.reduce((a,s)=>a+s.bytes,0),about_=l=>l.length?(l.some(s=>!s.bytes)?'ponad ':'ok. ')+sz(sum(l)):'—';
const seedTxt=s=>s.ready?'gotowy':s.seeds_n??'?';
const low=l=>{const n=l.filter(s=>!s.ready&&s.seeds_n!==null).map(s=>s.seeds_n);return n.length?String(Math.min(...n)):l.every(s=>s.ready)?'gotowe':'?'};
function table(){if($('sn').hidden)return;const{es,best,pick}=plan(),got=es.filter(e=>found[e.id]),focus=document.activeElement?.id,picks=es.map(e=>pick.get(e.id)).filter(Boolean);
 $('et').replaceChildren(...season().map(e=>{const s=pick.get(e.id),c=el('input',{type:'checkbox',id:'c_'+e.id,checked:sel.has(e.id),onchange:()=>{c.checked?sel.add(e.id):sel.delete(e.id);table()}}),
 why=busy.has(e.id)?'szukam…':s?(own[e.id]===s.id?'Twój wybór · ':model?(same(e)===s?'to samo wydanie · ':'inne wydanie · '):'')+s.addon+(s.ready||!s.note?'':' · '+s.note):sel.has(e.id)&&found[e.id]?(found[e.id].length?'nic nie spełnia warunków':'brak źródeł'):future(e)?'jeszcze nie wyszedł':here.has(e.id)?had(e):'';
 return el('tr',{className:sel.has(e.id)?'on':''},el('td',{},el('label',{},c,el('span',{textContent:e.episode+'. '+e.name+(s&&here.has(e.id)?' ('+had(e)+')':'')}))),
 ...[s?s.quality||'nieznana':'',s?(s.bytes?sz(s.bytes):'?'):'',s?seedTxt(s):''].map(x=>el('td',{className:'n',textContent:x})),el('td',{textContent:s?s.audio||'nie podano':''}),el('td',{className:s?'':'dim',textContent:why}),
 el('td',{},el('button',{textContent:s?'Zmień':'Źródła',onclick:async()=>{$('ep').value=e.id;await load();$('sb').scrollIntoView({behavior:'smooth'})}})))}));
 const rows=QS.map(q=>[q,got.map(e=>best(e,q)).filter(Boolean)]).filter(([,l])=>l.length),row=(q,n,l)=>el('tr',{className:!model&&wantQ===q?'on':''},el('td',{textContent:n}),
 ...[`${l.length} z ${got.length}`,about_(l),l.length?low(l):'—'].map(x=>el('td',{className:'n',textContent:x})),el('td',{},el('button',{textContent:!model&&wantQ===q?'Wybrane':'Wybierz',disabled:!model&&wantQ===q,onclick:()=>{wantQ=q;model=null;own={};table()}})));
 $('qs').replaceChildren(...(rows.length?[el('div',{className:'wrap'},el('table',{},el('thead',{},el('tr',{},...['Jakość w sezonie','Odcinki','Razem','Najmniej seedów',''].map(x=>el('th',{textContent:x})))),
 el('tbody',{},row(null,'Automatycznie: '+$('ws').selectedOptions[0].textContent,got.map(e=>best(e)).filter(Boolean)),...rows.map(([q,l])=>row(q,q||'nieznana',l)))))]:[]));
 $('ms').hidden=!model;if(model){const ok=got.filter(e=>pick.get(e.id)===model||same(e)&&pick.get(e.id)===same(e)),bad=got.filter(e=>!ok.includes(e)),oth=bad.filter(e=>pick.get(e.id)),no=bad.filter(e=>!pick.get(e.id)),nr=l=>l.map(e=>e.episode).join(', ');
 $('ms').textContent=busy.size?'Sprawdzam, czy to samo wydanie jest w pozostałych odcinkach…':`Wybrane wydanie pasuje do ${ok.length} z ${es.length} odcinków.`+(oth.length?` Inne źródło dobrane dla: ${nr(oth)}.`:'')+(no.length?` Bez źródła: ${nr(no)}.`:'')}
 let b=$('dlb');if(!b){b=el('button',{id:'dlb',className:'main',onclick:()=>$('go').go()})}if(b.parentNode!==$('go'))$('go').append(b);
 b.disabled=!picks.length;b.textContent=picks.length?`Pobierz zaznaczone (${picks.length}, ${about_(picks)})`:'Pobierz zaznaczone';$('find').disabled=busy.size>0||!es.length;$('all').disabled=$('none').disabled=busy.size>0;if(focus?.startsWith('c_'))$(focus)?.focus()}
async function have(){const n=run;try{const r=await api('season',{folder:st.series_dir,items:season().map(e=>({...about(e),video:e.id}))});if(n!==run)return;lib=new Set(r.library);here=new Set([...r.have,...r.library]);free=r.free;if(r.error)msg(r.error+' Pokazuję tylko odcinki, które są na dysku.',1)}catch{here=new Set;lib=new Set;free=null}table()}
$('all').onclick=()=>{const l=season().filter(e=>!future(e)&&!here.has(e.id));sel=new Set(l.map(e=>e.id));table();if(!l.length)msg('Masz już wszystkie dostępne odcinki tego sezonu.')};
$('none').onclick=()=>{sel=new Set;table()};
const find=guard(async()=>{const n=run,todo=season().filter(e=>sel.has(e.id)&&!found[e.id]?.length&&!busy.has(e.id)),all=todo.length,errs=new Set;let done=0;msg();todo.forEach(e=>busy.add(e.id));table();
 const work=async()=>{for(let e;n===run&&(e=todo.shift());){$('fs').textContent=`Sprawdzone odcinki: ${done} z ${all}`;try{const r=await api('streams?kind=series&id='+encodeURIComponent(e.id));if(n!==run)return;found[e.id]=r.streams;r.errors.forEach(x=>errs.add(x))}catch(x){if(n!==run)return;errs.add(x.message)}
 done++;busy.delete(e.id);$('fs').textContent=`Sprawdzone odcinki: ${done} z ${all}`;table()}};
 await Promise.all([work(),work()]);if(n!==run)return;$('fs').textContent='';if(errs.size)msg('Nie wszystko odpowiedziało: '+[...errs].join('; '),1)});
$('find').onclick=find;
async function goSeason(folder,sub){const{es,pick}=plan(),l=es.filter(e=>pick.get(e.id)),need=sum(l.map(e=>pick.get(e.id)));await have();
 if(free!==null&&need>free)throw Error(`Za mało miejsca na dysku: potrzeba ok. ${sz(need)}, wolne ${sz(free)}.`);
 const r=await api('download',{folder,sub,parallel:+$('wp').value,items:l.map(e=>({stream:pick.get(e.id).id,alts:spare(pick.get(e.id),fits(e),hours(e),$('ws').value),info:about(e)}))});
 st.parallel=+$('wp').value;l.forEach(e=>{if(r.added.includes(pick.get(e.id).id))sel.delete(e.id)});table();jobs();msg(`Dodano do kolejki: ${r.added.length}.`+(r.errors.length?' Pominięte: '+r.errors.join('; '):''),r.errors.length)}
for(const i of['ws','wq','wm','wl']){const k='sezon_'+i,c=i==='wl'?'checked':'value',v=localStorage.getItem(k);if(v!==null)$(i)[c]=i==='wl'?v==='true':v;$(i).onchange=()=>{localStorage.setItem(k,$(i)[c]);wantQ=null;table()}}
// ---------- watchlista z Letterboxd ----------
const CAM=/\b(hd|hq)?cam(rip)?\b|telesync|telecine|\bhd-?t[sc]\b|\bts-?rip\b/i,CAM2=/\bTS\b/,BOX=/\b(collection|kolekcja|trilog\w*|antholog\w*|duolog\w*|quadrilog\w*|saga|pack)\b/i;
let wl={films:[]},wmax=10,wsrc={},wsel=new Set,wrun=0,wbusy=new Set;
const wfit=s=>{const t=s.text+' '+s.filename;return s.ok&&!CAM.test(t)&&!CAM2.test(t)&&!(s.pack&&BOX.test(t))&&(!$('fs_l').checked||s.polish)&&(!$('fs_q').value||(QP[s.quality]||0)<=QP[$('fs_q').value])&&(s.ready||s.seeds_n===null||s.seeds_n>=+$('fs_m').value)};
function wpick(f){let b=null,top=-1;for(const s of wsrc[f.id]||[])if(wfit(s)){const r=rate(s,(f.runtime||115)/60,$('fs_s').value);if(r>top){top=r;b=s}}return b}
const wopen=()=>wl.films.filter(f=>f.state!=='have');
async function wload(refresh){const r=await api('watchlist'+(refresh?'?refresh=1':''));wl=r;const l=wopen(),n=l.length,h=r.films.length-n;$('lbx').hidden=!r.linked;$('wx').hidden=!r.linked;$('wu').placeholder=r.linked?'Link zapisany. Wklej nowy, aby go zmienić.':'Link ze Stremboxd: https://…/manifest.json';
 $('wst').textContent=r.linked?r.error?'nie odświeżono':'połączona, filmów: '+r.films.length:'nieustawiona';$('wm2').className=r.error?'err':'dim';
 $('wm2').textContent=r.error?'Nie udało się odświeżyć watchlisty: '+r.error:!r.films.length?'Watchlista jest pusta albo prywatna.':(n?'Do pobrania: '+n+'.':'Masz już wszystko z watchlisty.')+(n&&h?' Masz już: '+h+'.':'')+' Nic nie pobiera się samo.';
 wsel=new Set([...wsel].filter(i=>l.some(f=>f.id===i&&!f.state)));if(r.linked&&!$('wgo').go)target($('wgo'),'movie_dir',wgo,()=>{});wtable();wfind()}
function wtable(){const l=wopen(),v=wl.films.slice(0,wmax),picks=[...wsel].map(i=>wpick(l.find(f=>f.id===i))).filter(Boolean),focus=document.activeElement?.id;$('ww').hidden=!v.length;
 $('wt').replaceChildren(...v.map(f=>{const s=f.kind==='movie'&&!f.state?wpick(f):null,got=wsrc[f.id],c=el('input',{type:'checkbox',id:'w_'+f.id,checked:wsel.has(f.id),disabled:!s,onchange:()=>{c.checked?wsel.add(f.id):wsel.delete(f.id);wtable()}}),
 why=f.state==='have'?'':f.state==='busy'?'w kolejce pobierania':f.kind==='series'?'serial, wybierz odcinki':s?s.addon+(s.ready||!s.note?'':' · '+s.note):wbusy.has(f.id)?'szukam…':!got?st.addons.length?'':'dodaj najpierw dodatek ze źródłami':!got.length?'brak źródeł':got.some(s=>CAM.test(s.text+' '+s.filename)||CAM2.test(s.text+' '+s.filename))&&!got.some(wfit)?'tylko nagrania z kina albo nic nie spełnia warunków':'nic nie spełnia warunków';
 return el('tr',{className:wsel.has(f.id)?'on':''},el('td',{},el('label',{},c,el('span',{textContent:f.name+(f.year?` (${f.year})`:'')}))),
 ...[s?s.quality||'nieznana':'',s?(s.bytes?sz(s.bytes):'?'):'',s?seedTxt(s):''].map(x=>el('td',{className:'n',textContent:x})),el('td',{textContent:s?s.audio||'nie podano':''}),f.state==='have'?el('td',{},f.where==='jellyfin'?mark():el('span',{className:'own',textContent:'✓ pobrane'})):el('td',{className:s?'':'dim',textContent:why}),
 el('td',{className:'n'},...(s?[el('button',{className:'main',textContent:'Pobierz',onclick:guard(()=>wget([f]))}),' ']:[]),el('button',{textContent:f.kind==='series'?'Odcinki':s?'Zmień':'Źródła',onclick:guard(async()=>{const p=pick(f.kind,f);$('title').scrollIntoView({behavior:'smooth'});await p})})))}));
 $('more').hidden=wl.films.length<=wmax;$('more').textContent=`Pokaż więcej (${wl.films.length-wmax})`;
 let b=$('wdl');if(!b)b=el('button',{id:'wdl',className:'main',onclick:()=>$('wgo').go()});if(b.parentNode!==$('wgo'))$('wgo').append(b);
 $('wgo').hidden=!l.length;b.disabled=!picks.length;b.textContent=picks.length?`Pobierz zaznaczone (${picks.length}, ${about_(picks)})`:'Pobierz zaznaczone';if(focus?.startsWith('w_'))$(focus)?.focus()}
async function wfind(){if(!st.addons?.length)return;const n=wrun,todo=wl.films.slice(0,wmax).filter(f=>f.kind==='movie'&&!f.state&&!wsrc[f.id]&&!wbusy.has(f.id));if(!todo.length)return;todo.forEach(f=>wbusy.add(f.id));wtable();
 const errs=new Set,work=async()=>{for(let f;n===wrun&&(f=todo.shift());){try{const r=await api('streams?kind=movie&id='+encodeURIComponent(f.id));if(n!==wrun)return;if(r.streams.length||!r.errors.length)wsrc[f.id]=r.streams;r.errors.forEach(x=>errs.add(x))}catch(x){if(n!==wrun)return;errs.add(x.message)}wbusy.delete(f.id);wtable()}};
 await Promise.all([work(),work()]);if(n===wrun&&errs.size){$('wm2').className='err';$('wm2').textContent='Nie wszystko odpowiedziało: '+[...errs].join('; ')+' Kliknij „Odśwież”, aby spróbować ponownie.'}}
let wset=null;
const wget=fs=>{wset=fs;return $('wgo').go()};
async function wgo(folder,sub){const fs=wset||[...wsel].map(i=>wopen().find(f=>f.id===i));wset=null;const l=fs.map(f=>[f,wpick(f)]).filter(x=>x[1]),need=sum(l.map(x=>x[1]));if(!l.length)return;
 if(wl.free!==null&&need>wl.free&&folder===st.movie_dir)throw Error(`Za mało miejsca na dysku: potrzeba ok. ${sz(need)}, wolne ${sz(wl.free)}.`);
 const r=await api('download',{folder,sub,items:l.map(([f,s])=>({stream:s.id,alts:spare(s,wsrc[f.id].filter(wfit),(f.runtime||115)/60,$('fs_s').value),info:{id:f.id,kind:'movie',title:f.name,year:f.year}}))});
 l.forEach(([f,s])=>{if(r.added.includes(s.id))wsel.delete(f.id)});jobs();msg(`Dodano do kolejki: ${r.added.length}.`+(r.errors.length?' Pominięte: '+r.errors.join('; '):''),r.errors.length);await wload()}
const wreset=()=>{wrun++;wsrc={};wbusy=new Set};
$('wf').onsubmit=guard(async e=>{e.preventDefault();msg('Wczytuję watchlistę…');await api('watchlist',{url:$('wu').value});$('wu').value='';wreset();wsel=new Set;wmax=10;await wload();$('wd').open=false;msg('Watchlista połączona.');$('lbx').scrollIntoView({behavior:'smooth'})});
$('wx').onclick=guard(async()=>{await api('watchlist',{url:''});wreset();wsel=new Set;await wload();msg('Watchlista odłączona.')});
$('wr').onclick=guard(async()=>{$('wm2').className='dim';$('wm2').textContent='Odświeżam…';wreset();await wload(true)});
$('more').onclick=()=>{wmax+=10;wtable();wfind()};
for(const i of['fs_s','fs_q','fs_m','fs_l']){const k='film_'+i,c=i==='fs_l'?'checked':'value',v=localStorage.getItem(k);if(v!==null)$(i)[c]=i==='fs_l'?v==='true':v;$(i).onchange=()=>{localStorage.setItem(k,$(i)[c]);wtable()}}
const lab=(n,v)=>el('span',{className:'lab'+(v?'':' dim')},el('small',{textContent:n}),v||'nie podano');
function draw(){const v=shown();$('cnt').textContent=`Streamy: ${v.length} z ${list.length}`;$('streams').replaceChildren(...v.map(s=>{
 const d=el('div',{className:'s'+(s.id===openId?' open':'')},el('button',{disabled:!s.ok,onclick:()=>{openId=openId===s.id?null:s.id;draw()}},
 el('b',{textContent:s.quality||'—'}),el('span',{textContent:s.size||'—'}),lab('Dźwięk',s.audio),lab('Napisy',s.subs),el('span',{className:'t',textContent:s.text}),
 el('span',{className:'dim',textContent:s.note||[s.addon,s.seeds&&s.seeds+' seedów'].filter(Boolean).join(' · ')})));
 if(s.id===openId){const p=el('div',{className:'p row'});target(p,cur.kind==='series'?'series_dir':'movie_dir',async(f,m)=>{const e=eps.find(e=>e.id===vid())||{};
 await api('download',{stream:s.id,alts:spare(s,filtered(),hours(),'mid'),folder:f,sub:m,info:about(e)});openId=null;draw();msg('Dodano do pobierania.');jobs()});
 p.append(el('button',{className:'main',textContent:'Pobierz wideo',onclick:()=>p.go()}),
 ...(cur.kind==='series'?[...[['Dopasuj resztę sezonu',()=>follow(vid(),s)],['Tylko ten odcinek',()=>{own[vid()]=s.id;sel.add(vid());table()}]].map(([n,f])=>el('button',{textContent:n,onclick:()=>{openId=null;$('sb').hidden=true;msg();f();$('sn').scrollIntoView({behavior:'smooth'})}}))]:[]));d.append(p)}
 return d}))}
$('f').oninput=$('pl').onchange=$('so').onchange=draw;
$('csv').onclick=()=>{const c=x=>{x=String(x??'').replace(/\n/g,' | ');if(/^[=+\-@]/.test(x))x="'"+x;return'"'+x.replace(/"/g,'""')+'"'};
 const t='\ufeff'+[['Jakość','Rozmiar','Dźwięk','Napisy','Seedy','Dodatek','Typ','Opis','Plik'],...shown().map(s=>[s.quality,s.size,s.audio||'nie podano',s.subs||'nie podano',s.seeds,s.addon,s.kind,s.text,s.filename])].map(r=>r.map(c).join(';')).join('\r\n');
 const e=eps.find(e=>e.id===vid()),a=el('a',{href:URL.createObjectURL(new Blob([t],{type:'text/csv'})),download:(cur.name+(cur.kind==='series'&&e?` S${e.season}E${e.episode}`:'')).replace(/[^\p{L}\d ._-]/gu,'')+' - streamy.csv'});a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5e3)};
const sz=n=>n>=2**30?(n/2**30).toFixed(2)+' GB':(n/2**20).toFixed(1)+' MB';
const fin=['gotowe','błąd','anulowane'];let last='',was={},ended=null,endT=0;
const amt=j=>j.status==='napisy'||j.status==='telewizor'?[j.p_done,j.p_total]:[j.done,j.total];
const pct=j=>{const[d,t]=amt(j);return t?Math.min(99.9,Math.floor(1000*d/t)/10):null};
const pc=j=>pct(j).toFixed(1).replace('.',',')+'%';
const eta=j=>{const[d,t]=amt(j);if(!j.speed||!t||d>=t)return'';const s=Math.ceil((t-d)/j.speed),m=Math.floor(s/60);
 return'zostało ok. '+(m>=60?`${Math.floor(m/60)} godz. ${m%60} min`:m?`${m} min ${s%60} s`:`${s} s`)};
const info=j=>{const src=j.src?' · '+j.src:'';if(j.error)return'Błąd: '+j.error+src;if(j.status==='gotowe')return'Gotowe: '+j.path+src+(j.note?' · '+j.note:'')+(j.tv?' · '+j.tv:'')+(j.jf?' · '+j.jf:'');
 const[d,t]=amt(j);return[j.step||j.status,d&&sz(d)+(t?' z '+sz(t):''),j.speed&&sz(j.speed)+'/s',eta(j),j.src].filter(Boolean).join(' · ')};
const prog=j=>{const p=el('progress'),[d,t]=amt(j);p.setAttribute('aria-label','Postęp: '+j.label);if(t){p.max=t;p.value=d}return p};
const stages=j=>j.plan.length>1?[el('div',{className:'stages'},...j.plan.map((n,i)=>el('span',{className:i<j.at?'done':i===j.at?'now':'',textContent:(i<j.at?'✓ ':`${i+1}. `)+n})))]:[];
function bar(r){if(wl.linked&&r.some(j=>was[j.id]&&was[j.id]!==j.status&&fin.includes(j.status)))setTimeout(()=>wload().catch(()=>{}),0);for(const j of r){if(fin.includes(j.status)&&was[j.id]&&!fin.includes(was[j.id])&&j.status!=='anulowane'){ended=j.id;clearTimeout(endT);endT=setTimeout(()=>{ended=null;last=''},20000)}was[j.id]=j.status}
 const act=r.filter(j=>!fin.includes(j.status)),j=act.find(j=>j.speed)||act.find(j=>j.status!=='w kolejce')||act[0]||r.find(j=>j.id===ended),b=$('bar');
 b.hidden=!j;document.body.classList.toggle('hasbar',!!j);if(!j){document.title='Stremio Picker';return}
 const run=act.length>0,n=pct(j),t=run?(n!==null?pc(j):j.status==='napisy'?'Napisy':'…'):j.error?'Błąd':'Gotowe';b.className=run?'':j.error?'bad':'ok';
 document.title=t+' · '+j.label;
 b.replaceChildren(el('div',{},el('div',{className:'top'},el('b',{textContent:j.label+(act.length>1?` (i jeszcze ${act.length-1})`:'')}),el('span',{className:'pc',textContent:t})),...(run?[...stages(j),prog(j)]:[]),el('div',{className:j.error?'err':'dim',textContent:info(j)})))}
$('bar').onclick=()=>$('dl').scrollIntoView({behavior:'smooth'});
async function jobs(){let r;try{r=await api('jobs');if(off>=OFF)return location.reload();off=0}catch{if(++off===OFF)msg('Aplikacja jest wyłączona. Uruchom ją ponownie.',1);return}const h=JSON.stringify(r);if(h===last)return;last=h;$('dl').hidden=!r.length;bar(r);
 const stop=r.filter(j=>!fin.includes(j.status)&&j.status!=='napisy'&&j.status!=='telewizor');
 $('jobs').replaceChildren(...(stop.length>1?[el('button',{textContent:`Anuluj wszystkie pobierania (${stop.length})`,onclick:guard(()=>Promise.all(stop.map(j=>api('cancel',{id:j.id}))))})]:[]),...r.map(j=>{
 const run=!fin.includes(j.status),d=el('div',{className:'job'},el('div',{className:'row'},el('b',{className:'grow',textContent:j.label}),...(run&&pct(j)!==null?[el('b',{textContent:pc(j)})]:[])));if(run)d.append(...stages(j),prog(j));
 d.append(el('div',{className:'row'},el('span',{className:'grow '+(j.error?'err':'dim'),textContent:info(j)}),
 ...(j.status==='gotowe'&&j.path?[['Otwórz plik',false],['Pokaż w folderze',true]].map(([t,folder])=>el('button',{type:'button',textContent:t,onclick:guard(()=>api('biblioteka/pokaz',{job:j.id,folder}))})):[]),
 ...(j.status==='gotowe'&&st.tv_dir?[el('button',{textContent:'Kopiuj na TV',onclick:guard(()=>api('tv/copy',{id:j.id}))})]:[]),
 ...(j.status==='błąd'||j.status==='anulowane'?[el('button',{textContent:'Usuń z listy',onclick:guard(async()=>{await api('forget',{id:j.id});jobs()})})]:[]),
 ...(j.status==='błąd'?[el('button',{textContent:'Ponów',onclick:guard(()=>api('retry',{id:j.id}))})]:fin.includes(j.status)?(j.status==='gotowe'&&j.subs?[...(j.subs==='niepewne'?[el('button',{textContent:'Wbuduj mimo to',onclick:guard(()=>api('subs/again',{id:j.id,force:true}))})]:[]),el('button',{textContent:'Szukaj napisów ponownie',onclick:guard(()=>api('subs/again',{id:j.id}))})]:[]):[el('button',{textContent:j.status==='napisy'?'Pomiń napisy':j.status==='telewizor'?'Nie kopiuj':'Anuluj',onclick:guard(()=>api('cancel',{id:j.id}))})])));return d}))}
// ---------- biblioteka ----------
let shelf=[],libT=0;
const inLib=()=>location.hash.startsWith('#biblioteka'),libKey=()=>decodeURIComponent(location.hash.slice(12));
const many=(n,a,b,c)=>n+' '+(n===1?a:n%10>1&&n%10<5&&(n%100<12||n%100>14)?b:c),dec=x=>String(x).replace('.',',');
function poster(m){const d=el('div',{className:'pst',textContent:m.name});if(/^https?:/.test(m.poster)){const i=el('img',{src:m.poster,alt:'',loading:'lazy'});i.onerror=()=>i.remove();d.append(i)}return d}
function libShow(){const w=$('lq').value.toLowerCase().split(/\s+/).filter(Boolean),k=$('lk').value,s=$('ls').value,num=x=>parseFloat(x)||0;
 const l=shelf.filter(m=>(!k||(k==='none'?!m.id:m.kind===k))&&w.every(x=>(m.name+' '+m.year+' '+m.genres.join(' ')).toLowerCase().includes(x)))
 .sort((a,b)=>s==='name'?a.name.localeCompare(b.name,'pl'):s==='added'||s==='size'?b[s]-a[s]:num(b[s])-num(a[s])||a.name.localeCompare(b.name,'pl'));
 $('lg').replaceChildren(...l.map(m=>el('button',{className:'tile',type:'button',onclick:()=>location.hash='#biblioteka/'+encodeURIComponent(m.key)},poster(m),el('b',{textContent:m.name}),
 el('span',{className:'dim',textContent:[m.year,m.kind==='series'&&many(m.have,'odcinek','odcinki','odcinków'),m.rating&&'★\u00a0'+dec(m.rating)].filter(Boolean).join(' · ')}))));return l.length}
async function libLoad(){clearTimeout(libT);const r=await api('biblioteka'),h=JSON.stringify(r.items);if(h!==libLoad.h||!r.items.length){libLoad.h=h;shelf=r.items}
 const n=libShow(),f=shelf.filter(m=>m.kind==='movie').length,s=shelf.length-f;$('lm').className=r.error?'err':'dim';
 $('lm').textContent=[shelf.length?many(f,'film','filmy','filmów')+', '+many(s,'serial','seriale','seriali')+', razem '+sz(shelf.reduce((a,m)=>a+m.size,0))+'.':r.busy?'':'Nie ma tu jeszcze żadnych filmów. Pobierz coś albo dodaj niżej folder, w którym je trzymasz.',shelf.length&&!n?'Nic nie pasuje do filtra.':'',r.busy?'Trwa odświeżanie: '+(r.step||'zaczynam')+'…':r.error].filter(Boolean).join(' ');
 $('lr').disabled=r.busy;if(r.busy&&inLib())libT=setTimeout(()=>libLoad().catch(()=>{}),1500)}
async function libFolders(b){const r=await api('biblioteka/foldery',b);$('lfl').replaceChildren(...r.map(f=>el('div',{className:'row'},el('span',{className:'grow',textContent:f.path+(f.there?'':' (nie widzę go, może dysk jest odłączony)')}),
 f.current?el('span',{className:'dim',textContent:'tu teraz pobierasz'}):el('button',{type:'button',textContent:'Usuń z listy',onclick:guard(async()=>{await libFolders({folder:f.path});await libLoad()})}))))}
const langs=(x,none)=>x?x.length?x.join(', '):none:'';
async function libGet(m,season,miss){location.hash='';view();await pick(m.kind,{id:m.id,name:m.name,year:m.year});if(!eps.length)return;$('season').value=season;fillEps();const want=new Set(miss.map(e=>e.episode));
 sel=new Set(eps.filter(e=>e.season===season&&want.has(e.episode)).map(e=>e.id));table();$('title').scrollIntoView({behavior:'smooth'})}
async function libItem(key){const m=await api('biblioteka/pozycja?key='+encodeURIComponent(key));if(libKey()!==key)return;const ser=m.kind==='series',box=$('li');
 const go=(f,folder)=>guard(()=>api('biblioteka/pokaz',{path:f.path,folder})),btns=(f,main)=>[el('button',{className:main?'main':'',type:'button',textContent:'Otwórz plik',disabled:!f.there,onclick:go(f,false)}),' ',el('button',{type:'button',textContent:'Pokaż w folderze',disabled:!f.there,onclick:go(f,true)})];
 const facts=[['Gatunek',m.genres],['Reżyseria',m.director],['Obsada',m.cast.slice(0,5)]].filter(x=>x[1].length);
 const table_=l=>el('div',{className:'wrap'},el('table',{},el('thead',{},el('tr',{},...[ser?'Odcinek':'Plik','Jakość','Rozmiar','Dźwięk','Napisy',''].map(x=>el('th',{textContent:x})))),
 el('tbody',{},...l.map(f=>el('tr',{},el('td',{title:f.path,textContent:(ser?f.episode+'. '+(f.title||f.name):f.name)+(f.there?'':' (dysk odłączony)')}),el('td',{className:'n',textContent:f.quality||'nieznana'}),el('td',{className:'n',textContent:sz(f.size)}),
 el('td',{textContent:langs(f.audio,'brak')}),el('td',{textContent:langs(f.subs,'brak')}),el('td',{},...btns(f,!ser)))))));
 const parts=[];if(ser)for(const s of new Set(m.files.map(f=>f.season))){const miss=m.missing.filter(e=>e.season===s);parts.push(el('h3',{textContent:s?'Sezon '+s:'Specjalne'}),table_(m.files.filter(f=>f.season===s)),
 ...(miss.length?[el('div',{className:'row'},el('span',{className:'dim grow',textContent:'Brakuje: '+miss.map(e=>e.episode).join(', ')}),el('button',{type:'button',textContent:'Pobierz brakujące ('+miss.length+')',onclick:guard(()=>libGet(m,s,miss))}))]:[]))}else parts.push(table_(m.files));
 if(m.other?.length)parts.push(el('p',{className:'row'},el('span',{className:'dim grow',textContent:'Niepobrane sezony: '+m.other.join(', ')}),el('button',{type:'button',textContent:'Wybierz odcinki',onclick:guard(()=>libGet(m,m.other[0],[]))})));
 const fix=el('details',{open:!m.id,style:'margin-top:24px'},el('summary',{textContent:m.id?'To nie ten tytuł?':'Wskaż właściwy tytuł'})),q=el('input',{className:'grow',value:m.guess,required:true}),res=el('div',{className:'row'});q.setAttribute('aria-label','Tytuł do dopasowania');
 const set=id=>guard(async()=>{const r=await api('biblioteka/popraw',{key,id});history.replaceState(null,'','#biblioteka/'+encodeURIComponent(r.key));await libItem(r.key);msg(id?'Tytuł poprawiony.':'Dopasowanie usunięte.')});
 fix.append(el('form',{className:'row',onsubmit:guard(async e=>{e.preventDefault();res.replaceChildren('Szukam…');const r=await api(`search?kind=${m.kind}&q=`+encodeURIComponent(q.value.trim())).catch(e=>{res.replaceChildren();throw e});
 res.replaceChildren(...(r.length?r.slice(0,12).map(x=>el('button',{type:'button',textContent:x.name+(x.year?` (${x.year})`:''),onclick:set(x.id)})):['Brak wyników. Spróbuj tytułu angielskiego.']))})},q,el('button',{textContent:'Szukaj'}),...(m.id?[el('button',{type:'button',textContent:'Usuń dopasowanie',onclick:set('')})]:[])),res);
 const bg=/^https?:/.test(m.background)?[el('img',{className:'bgi',src:m.background,alt:''})]:[];if(bg[0])bg[0].onerror=()=>bg[0].remove();
 box.replaceChildren(el('button',{type:'button',textContent:'Wróć do biblioteki',onclick:()=>location.hash='#biblioteka'}),
 el('div',{className:'hero'},...bg,poster(m),el('div',{},el('h2',{textContent:m.name}),el('div',{className:'dim',textContent:[m.year,!ser&&m.files[0].minutes?m.files[0].minutes+' min':m.runtime,m.rating&&'★\u00a0'+dec(m.rating)+' IMDb',sz(m.files.reduce((a,f)=>a+f.size,0))].filter(Boolean).join(' · ')}),
 el('p',{textContent:m.description||(m.id?'Brak opisu.':'Nie wiem na pewno, co to za tytuł. Wskaż go na dole strony, a pobiorę plakat i opis.')}),el('dl',{},...facts.flatMap(([n,v])=>[el('dt',{textContent:n}),el('dd',{textContent:v.join(', ')})])))),...parts,fix)}
function view(){const on=inLib(),key=on?libKey():'';document.body.classList.toggle('lib',on);$('lib').hidden=!on;$('ll').hidden=!!key;$('li').hidden=!key;for(const[i,x]of[['nd',!on],['nb',on]])x?$(i).setAttribute('aria-current','page'):$(i).removeAttribute('aria-current');
 clearTimeout(libT);if(!on)return;msg();if(key){$('li').replaceChildren();scrollTo(0,0);libItem(key).catch(e=>msg(e.message,1))}else{libLoad().catch(e=>msg(e.message,1));if($('lf').open)guard(libFolders)()}}
window.onhashchange=view;$('nd').onclick=()=>location.hash='';$('nb').onclick=()=>{if(location.hash==='#biblioteka')view();else location.hash='#biblioteka'};
$('lq').oninput=libShow;for(const i of['lk','ls']){const v=localStorage.getItem('bib_'+i);if(v!==null&&i==='ls')$(i).value=v;$(i).onchange=()=>{localStorage.setItem('bib_'+i,$(i).value);libShow()}}
$('lr').onclick=guard(async()=>{await api('biblioteka/odswiez',{});await libLoad()});$('lf').ontoggle=()=>{if($('lf').open)guard(libFolders)()};
$('lfa').onclick=guard(async()=>{const r=await api('folder',{initial:st.movie_dir});if(r.folder){await libFolders({folder:r.folder,add:true});await libLoad()}});
view();
const OFF=8;
setInterval(jobs,1000);jobs();guard(async()=>{await state();await wload()})();setInterval(()=>{if(wl.linked&&!document.hidden)wload().catch(()=>{})},9e5);
</script></body></html>"""


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # na Windows SO_REUSEADDR pozwolilby odpalic dwie kopie na jednym porcie
    allow_reuse_address = os.name != "nt"


def open_page(url):
    if "PICKER_NO_BROWSER" not in os.environ and "PICKER_RELOAD" not in os.environ:
        webbrowser.open(url)
        os.environ["PICKER_RELOAD"] = "1"       # po aktualizacji ta sama karta odswiezy sie sama


def main():
    if "--start" in sys.argv:       # razem z Windowsem: bez otwierania przegladarki
        os.environ["PICKER_RELOAD"] = "1"
    url, updated = f"http://127.0.0.1:{PORT}/", "PICKER_UPDATED" in os.environ
    if skrot.W_TLE:
        skrot.wejdz_w_tlo(DATA_DIR)
    elif os.name == "nt" and "PICKER_KONSOLA" not in os.environ:
        code = skrot.przejdz_w_tlo(url)
        if not code or updated:     # po aktualizacji kod bledu przywraca poprzednia wersje
            return code
        print("Nie udało się uruchomić w tle, zostaję w tym oknie.")
    for attempt in range(20 if updated else 1):     # po aktualizacji stara kopia moze jeszcze zwalniac port
        try:
            srv = Server(("127.0.0.1", PORT), Handler)
            break
        except OSError:
            time.sleep(0.5 if updated else 0)
    else:
        print("Aplikacja już działa.")
        open_page(url)
        return 0
    UPDATE["server"] = srv
    serving = threading.Thread(target=srv.serve_forever, daemon=True)
    serving.start()
    open_page(url)
    if not updated:
        try:
            if check_update(timeout=5) and load_config()["auto_update"]:
                print("Instaluję nową wersję:", UPDATE["note"])
                aktualizacja.zainstaluj(UPDATE["latest"], load_config()["github"].get("token"))
                srv.shutdown()
                srv.server_close()
                return aktualizacja.uruchom_nowa()
        except Exception as e:      # klopot z aktualizacja nie moze blokowac aplikacji
            UPDATE["error"] = explain(e)
            print("Aktualizacja się nie udała, uruchamiam obecną wersję:", UPDATE["error"])
    else:
        threading.Thread(target=check_update, daemon=True).start()
    if skrot.W_TLE:
        try:
            skrot.autostart(load_config()["autostart"])
            if skrot.zrob_ikone(DATA_DIR):
                LIFE["info"] = "Na pulpicie jest teraz ikona „Stremio Picker”. Aplikacja włącza się też sama razem z Windowsem i sama się aktualizuje."
        except Exception as e:      # bez ikony zostaje start.bat
            print(e)
    try:
        restore_queue()
    except Exception as e:      # zla kolejka nie moze blokowac aplikacji
        print("Nie udało się wznowić kolejki:", explain(e))
    LIFE.update(boot=False, used=time.monotonic())
    biblioteka.odswiez(library_dirs)
    threading.Thread(target=watch_updates, daemon=True).start()
    if skrot.W_TLE:
        print(f"Działa w tle: {url}")
    else:
        print(f"Stremio Picker działa: {url}\nNie zamykaj tego okna podczas pobierania.")
    try:
        while serving.is_alive():
            serving.join(1)
    except KeyboardInterrupt:
        return 0
    srv.server_close()
    if UPDATE["restart"]:
        os.environ["PICKER_RELOAD"] = "1"       # karta jest juz otwarta i sama sie odswiezy
        return aktualizacja.uruchom_nowa()
    return 0


if __name__ == "__main__":
    sys.exit(main())
