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
import napisy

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


class AppError(Exception):
    """Blad z komunikatem dla uzytkownika."""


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
    name = KEYCHAIN + SECRETS[name]
    p = subprocess.run(["security", "find-generic-password", "-a", name, "-s", name, "-w"],
                       capture_output=True, text=True)
    if p.returncode:
        raise OSError("Pęk kluczy nie udostępnił danych")
    return base64.b64decode(p.stdout.strip())


def keychain_set(name, data):
    # przez stdin, zeby klucz nie byl widoczny na liscie procesow
    val, acc = base64.b64encode(data).decode(), KEYCHAIN + SECRETS[name]
    subprocess.run(["security", "-i"], capture_output=True, text=True,
                   input=f"add-generic-password -U -a {acc} -s {acc} -w {val}\n")
    if keychain_get(name) != data:
        raise OSError("Pęk kluczy nie zapisał danych")


KEYCHAIN = os.environ.get("PICKER_KEYCHAIN", "stremiopobieracz")
ENCRYPT = os.name == "nt"
SECRETS = {"addons": "", "napisy": "-napisy", "github": "-github"}   # nazwa w ustawieniach -> koncowka nazwy w Peku kluczy
LOST = {"addons": "Nie udało się odszyfrować zapisanych dodatków. Dodaj je ponownie.",
        "napisy": "Nie udało się odszyfrować kluczy do baz napisów. Wpisz je ponownie.",
        "github": "Nie udało się odszyfrować tokenu GitHub. Wpisz go ponownie."}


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
    cfg.setdefault("auto_update", True)
    cfg.setdefault("sub_lang", "pl")
    cfg.setdefault("sub_mode", "mkv")
    cfg.setdefault("tv_dir", "")
    cfg.setdefault("tv_auto", False)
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
    out = []
    for v in meta.get("videos") or []:
        ep = v.get("episode", v.get("number"))
        if v.get("season") is None or ep is None:
            continue
        out.append({"id": v["id"], "season": v["season"], "episode": ep,
                    "name": v.get("name") or v.get("title") or f"Odcinek {ep}"})
    # odcinki specjalne (sezon 0) na koncu
    return sorted(out, key=lambda v: (v["season"] == 0, v["season"], v["episode"]))


def add_addon(url):
    url = url.strip()
    if url.startswith("stremio://"):
        url = "https://" + url[len("stremio://"):]
    if not url.startswith(("http://", "https://")):
        raise AppError("Adres dodatku musi zaczynać się od https:// lub stremio://")
    url = url.split("?")[0].split("#")[0].rstrip("/")
    if not url.endswith("/manifest.json"):
        url += "/manifest.json"
    try:
        man = get_json(url)
    except Exception as e:
        raise AppError(f"Nie udało się wczytać dodatku: {explain(e)}")
    res = [r if isinstance(r, str) else r.get("name") for r in man.get("resources") or []]
    if "stream" not in res:
        raise AppError("Ten dodatek nie udostępnia streamów (np. to tylko katalog albo napisy).")
    with LOCK:
        cfg = load_config()
        if not any(a["url"] == url for a in cfg["addons"]):
            cfg["addons"].append({"name": man.get("name", "Dodatek"), "url": url})
            save_config(cfg)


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
    m = re.search(r"👤\s*(\d+)", text)
    audio, subs = languages(text, hints.get("filename") or "", s.get("subtitles"))
    return {"audio": ", ".join(audio), "subs": ", ".join(subs),
            "polish": any(x.startswith("Polski") for x in audio + subs),
            "addon": addon, "text": text or "(bez opisu)", "kind": kind, "ok": ok, "note": note,
            "quality": quality, "size": size, "seeds": m.group(1) if m else "",
            "filename": hints.get("filename") or ""}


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
            for s in streams:
                sid = uuid.uuid4().hex
                with LOCK:
                    STREAMS[sid] = s
                out.append({"id": sid, **describe(s, name)})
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
        raise AppError("Nie udało się uruchomić Stremio. Otwórz je ręcznie i kliknij Ponów.")
    for _ in range(45):
        if job["cancel"]:
            return
        time.sleep(1)
        if stremio_up():
            return
    raise AppError("Stremio nie odpowiada. Otwórz je ręcznie i kliknij Ponów.")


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


def target_path(folder, info, ext):
    title = clean(info.get("title"))
    if info.get("kind") == "series":
        se, ep = int(info["season"]), int(info["episode"])
        return Path(folder) / title / f"Season {se:02d}" / f"{title} S{se:02d}E{ep:02d}{ext}"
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
    raise AppError({
        "limits": "Przekroczono limit na koncie Real-Debrid. Spróbuj później.",
    }.get(m.group(1), "Real-Debrid odrzucił ten plik. Sprawdź konto albo wybierz inny stream."))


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
    if not job["cancel"] and job["total"] and job["done"] < job["total"]:
        raise ConnectionError("połączenie przerwane")
    if not job["cancel"]:
        try:
            check_size(job["stream"], job["done"])
        except NotReady:
            part.unlink()
            raise


def run_job(job):
    part = Path(job["part"])
    try:
        part.parent.mkdir(parents=True, exist_ok=True)
        if job["stream"].get("infoHash"):
            ensure_stremio(job)
        fails, waits = 0, 0
        while not job["cancel"]:
            before = part.stat().st_size if part.exists() else 0
            try:
                job["status"] = "łączenie"
                fetch(job, job["url"], job["headers"], part)
                break
            except AppError:
                raise
            except NotReady:
                waits += 1
                if waits > RD_TRIES:
                    raise AppError("Zamiast filmu przychodzi tylko krótki filmik zastępczy. "
                                   "Spróbuj później albo wybierz inny stream.")
                job.update(status="czekam, aż Real-Debrid przygotuje plik", done=0, total=0)
                for _ in range(RD_WAIT):
                    if job["cancel"]:
                        break
                    time.sleep(1)
            except (OSError, urllib.error.URLError) as e:
                if isinstance(e, OSError) and getattr(e, "errno", None) == 28:
                    raise AppError("Brak miejsca na dysku.")
                after = part.stat().st_size if part.exists() else 0
                fails = 1 if after > before else fails + 1
                if fails >= 5:
                    raise
                job["status"] = "ponawiam"
                time.sleep(min(2 ** fails, 15) if "PICKER_FAST" not in os.environ else 0.05)
        if job["cancel"]:
            part.unlink(missing_ok=True)
            job["status"] = "anulowane"
            return
        with LOCK:
            dest = target_path(job["folder"], job["info"], job.get("ext", ".mkv"))
            dest.parent.mkdir(parents=True, exist_ok=True)
            n, base = 2, dest
            while dest.exists():
                dest = base.with_name(f"{base.stem} - wersja {n}{base.suffix}")
                n += 1
            os.replace(part, dest)
        job["path"] = str(dest)
        if job["sub"] != "nie":
            add_subs(job)
        cfg = load_config()
        if cfg["tv_auto"] and cfg["tv_dir"] and job["subs"] != "niepewne" and not job["cancel"]:
            to_tv(job)
        job["status"] = "gotowe"
    except Exception as e:
        job["error"] = explain(e)
        job["status"] = "błąd"
    finally:
        job["speed"] = 0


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


def watch_updates():
    while True:
        time.sleep(6 * 3600)
        try:
            check_update()
        except Exception as e:
            print("Nie udało się sprawdzić aktualizacji:", explain(e))


def update_state():
    current, cfg = aktualizacja.wersja(), load_config()
    new = bool(current and UPDATE["latest"] and UPDATE["latest"] != current)
    return {"version": (current or "")[:7], "available": new and not aktualizacja.odrzucona(UPDATE["latest"]),
            "rejected": new and aktualizacja.odrzucona(UPDATE["latest"]), "note": UPDATE["note"], "error": UPDATE["error"],
            "need_token": UPDATE["need_token"], "has_token": bool(cfg["github"].get("token")), "auto": cfg["auto_update"]}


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
        save_config(cfg)
    check_update()
    return update_state()


def install_update():
    with LOCK:
        if any(j["status"] in ACTIVE for j in JOBS.values()):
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
        job["status"] = "gotowe"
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


ACTIVE = ("napisy", "telewizor", "czekam, aż Real-Debrid przygotuje plik", "w kolejce", "łączenie", "pobieranie", "ponawiam", "uruchamiam Stremio")


def start(job):
    job.update(status="w kolejce", error="", cancel=False, speed=0, step="", note="", subs="", tv="", at=0, since=time.time(), p_done=0, p_total=0)
    cfg = load_config()
    job["plan"] = (["Pobieranie"] + ["Napisy"] * (job["sub"] != "nie") + ["Wbudowanie"] * (job["sub"] == "mkv")
                   + ["Telewizor"] * bool(cfg["tv_auto"] and cfg["tv_dir"]))
    threading.Thread(target=run_job, args=(job,), daemon=True).start()


def new_download(body):
    s = STREAMS.get(body.get("stream"))
    if not s:
        raise AppError("Lista streamów jest nieaktualna. Wyszukaj ponownie.")
    folder = os.path.expanduser((body.get("folder") or "").strip().strip('"'))
    if not folder or not os.path.isabs(folder):
        raise AppError("Podaj pełną ścieżkę folderu, np. "
                       + (str(Path.home() / "Movies") if MAC else "E:\\Jellyfin\\Filmy"))
    if not os.path.isdir(folder):
        raise AppError(f"Folder nie istnieje: {folder}")
    info = body["info"]
    sub = body.get("sub") if body.get("sub") in ("mkv", "srt", "nie") else "nie"
    if sub != "nie" and not subs_ready(load_config()):
        raise AppError("Najpierw uzupełnij sekcję „Napisy” na górze strony albo wybierz „Bez napisów”.")
    url, headers, key = stream_source(s)
    tag = hashlib.sha1(key.encode()).hexdigest()[:10]
    part = str(target_path(folder, info, f".{tag}.part"))
    label = target_path(folder, info, "").name
    with LOCK:
        if any(j["part"] == part and j["status"] in ACTIVE for j in JOBS.values()):
            raise AppError("Ten stream już się pobiera.")
        cfg = load_config()
        cfg["series_dir" if info.get("kind") == "series" else "movie_dir"] = folder
        cfg["sub_mode"] = sub
        save_config(cfg)
        jid = uuid.uuid4().hex
        job = JOBS[jid] = {"id": jid, "stream": s, "url": url, "headers": headers, "part": part,
                           "folder": folder, "info": info, "label": label, "done": 0, "total": 0,
                           "path": "", "sub": sub}
        start(job)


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
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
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
            return self.send(200, PAGE, "text/html")
        if self.headers.get("X-Picker") != "1":
            return self.send(403, {"error": "Brak nagłówka aplikacji"})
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
            cfg = load_config()
            # adresy dodatkow moga zawierac prywatne klucze, wiec UI dostaje same nazwy
            return {"addons": [x["name"] for x in cfg["addons"]], "movie_dir": cfg["movie_dir"],
                    "series_dir": cfg["series_dir"], "warn": cfg.get("warn", ""), "sub_lang": cfg["sub_lang"],
                    "sub_mode": cfg["sub_mode"], "sub_src": cfg["sub_src"], "tv_dir": cfg["tv_dir"], "tv_auto": cfg["tv_auto"],
                    "sub_have": [k for k in SUB_FIELDS if cfg["napisy"].get(k)], "sub_ready": subs_ready(cfg)}
        if key == ("GET", "/api/search"):
            return search(kind, a["q"])
        if key == ("GET", "/api/episodes"):
            return episodes(a["id"])
        if key == ("GET", "/api/streams"):
            return find_streams(kind, a["id"])
        if key == ("GET", "/api/jobs"):
            keys = ("id", "label", "status", "error", "done", "total", "speed", "path", "step", "note", "subs", "tv", "plan", "at",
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
            new_download(body)
            return {}
        if key == ("POST", "/api/cancel"):
            JOBS[body["id"]]["cancel"] = True
            return {}
        if key == ("POST", "/api/retry"):
            with LOCK:
                j = JOBS[body["id"]]
                if j["status"] not in ACTIVE:
                    start(j)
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
.poster span{padding:8px 10px;font-size:14px;line-height:1.35}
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
@media(max-width:800px){.s>button{grid-template-columns:1fr 1fr}.s .t{grid-column:1/-1}}
</style></head><body><main>
<h1>Stremio Picker</h1>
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
<details id="us"><summary>Aktualizacje (<span id="ust"></span>)</summary>
<form id="uf"><p class="dim" id="ui"></p>
<div class="row"><input class="grow" id="ut" type="password" autocomplete="off" aria-label="Token GitHub"><a href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noreferrer">Utwórz token</a></div>
<div class="row"><label class="row grow"><input type="checkbox" id="ua"> Aktualizuj automatycznie przy uruchomieniu</label><button type="button" id="uc">Sprawdź teraz</button><button class="main">Zapisz</button></div></form>
<p class="dim">Token jest potrzebny, bo repo jest prywatne. Wybierz „Only select repositories” → stremiopobieracz oraz uprawnienie Contents: Read-only. Jest zapisywany w postaci zaszyfrowanej.</p></details>
<div class="row" id="ub" hidden><span class="grow">Jest nowa wersja: <b id="un"></b></span><button class="main" id="ug">Zaktualizuj i uruchom ponownie</button></div>
<form class="row" id="sf"><select id="kind" aria-label="Typ"><option value="movie">Film</option><option value="series">Serial</option></select>
<input class="grow" id="q" aria-label="Tytuł" placeholder="Tytuł" required autofocus><button class="main">Szukaj</button></form>
<div id="msg" role="status"></div>
<div id="results"></div>
<section id="title" hidden><h2 id="tn"></h2>
<div class="row"><select id="season" aria-label="Sezon"></select><select id="ep" class="grow" aria-label="Odcinek"></select>
<button id="back">Wróć do wyników</button><button id="os">Otwórz w Stremio</button></div>
<div id="sb" hidden><div class="row" style="margin:16px 0 10px"><input class="grow" id="f" aria-label="Filtr" placeholder="Filtruj, np. 1080p"><label class="row"><input type="checkbox" id="pl"> Tylko polskie</label><button id="csv">Eksportuj listę (CSV)</button></div>
<div class="dim" id="cnt" style="margin-bottom:8px"></div><div id="streams"></div></div></section>
<section id="dl" hidden><h2>Pobieranie</h2><div id="jobs"></div></section>
<button id="bar" type="button" hidden title="Pokaż szczegóły"></button>
</main><script>
const $=i=>document.getElementById(i);let st={},cur=null,eps=[],list=[],req=0,openId=null;
const el=(t,p={},...c)=>{const e=Object.assign(document.createElement(t),p);e.append(...c);return e};
async function api(p,b){let r;try{r=await fetch('/api/'+p,{method:b?'POST':'GET',headers:{'X-Picker':'1'},body:b?JSON.stringify(b):undefined})}
 catch{throw Error('Aplikacja nie działa. Uruchom ją ponownie.')}
 const j=await r.json();if(!r.ok)throw Error(j.error);return j}
const msg=(t='',e)=>{$('msg').textContent=t;$('msg').className=e?'err':'dim'};
const guard=f=>async(...a)=>{try{await f(...a)}catch(e){msg(e.message,1)}};
async function state(){st=await api('state');if(st.warn)msg(st.warn,1);$('ac').textContent=st.addons.length;
 $('nst').textContent=st.sub_ready?'język: '+st.sub_lang+', źródła: '+st.sub_src.length:'nieustawione';$('nl').value=st.sub_lang;sources();$('tst').textContent=st.tv_dir?st.tv_dir+(st.tv_auto?', automatycznie':''):'nieustawiony';$('td').value=st.tv_dir;$('ta').checked=st.tv_auto;if(!st.addons.length)$('set').open=true;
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
$('af').onsubmit=guard(async e=>{e.preventDefault();msg('Dodaję…');await api('addon',{url:$('au').value});$('au').value='';msg('Dodatek dodany.');await state();if(cur&&!$('sb').hidden)load()});
$('nf').onsubmit=guard(async e=>{e.preventDefault();msg('Sprawdzam i zapisuję…');const b={lang:$('nl').value,src:[...$('srcs').querySelectorAll('input[type=checkbox]:checked')].map(c=>c.value)};
 $('srcs').querySelectorAll('input[name]').forEach(i=>b[i.name]=i.value);const r=await api('subs',b);await state();$('ns').open=false;msg('Napisy ustawione. '+r.note);if(openId)draw()});
function upd(u){$('ust').textContent=!u.version?'wersja robocza':u.need_token?'potrzebny token':u.available?'jest nowa wersja':u.error?'nie sprawdzono':'aktualna';
 $('ui').textContent=!u.version?'Ta kopia nie pochodzi z ZIP-a z GitHuba, więc nie aktualizuje się sama.':'Wersja '+u.version+'. '+(u.error||(u.rejected?'Najnowsza wersja nie uruchomiła się poprawnie, więc została poprzednia.':u.available?'Dostępna nowa: '+u.note:'To najnowsza wersja.'));
 $('ut').placeholder='Token GitHub'+(u.has_token?': zapisany':'');$('ua').checked=u.auto;$('ub').hidden=!u.available;$('un').textContent=u.note}
const update=async()=>upd(await api('update'));
$('uc').onclick=guard(async()=>{$('ust').textContent='sprawdzam…';upd(await api('update/check',{}))});
$('uf').onsubmit=guard(async e=>{e.preventDefault();upd(await api('update/config',{token:$('ut').value,auto:$('ua').checked}));$('ut').value='';msg('Ustawienia aktualizacji zapisane.')});
$('ug').onclick=guard(async()=>{$('ug').disabled=true;const old=(await api('update')).version;let down=false;msg('Instaluję nową wersję…');try{await api('update/install',{})}catch(e){$('ug').disabled=false;throw e}
 for(let i=0;i<60;i++){await new Promise(r=>setTimeout(r,1000));try{const v=(await(await fetch('/api/update',{headers:{'X-Picker':'1'}})).json()).version;if(v&&(v!==old||down||i>20)){location.reload();return}}catch{down=true}}msg('Uruchom aplikację ponownie.',1)});
setInterval(()=>update().catch(()=>{}),6e5);setTimeout(()=>update().catch(()=>{}),4e3);guard(update)();
$('tb').onclick=guard(async()=>{const r=await api('folder',{initial:$('td').value});if(r.folder)$('td').value=r.folder});
$('tf').onsubmit=guard(async e=>{e.preventDefault();await api('tv',{dir:$('td').value,auto:$('ta').checked});await state();last='';jobs();$('ts').open=false;msg('Ustawienia telewizora zapisane.')});
$('sf').onsubmit=guard(async e=>{e.preventDefault();const n=++req,k=$('kind').value;$('title').hidden=true;$('results').hidden=false;$('results').replaceChildren();msg('Szukam…');
 const r=await api(`search?kind=${k}&q=`+encodeURIComponent($('q').value.trim()));if(n!==req)return;msg(r.length?'':'Brak wyników. Spróbuj tytułu angielskiego.');
 $('results').replaceChildren(...r.map(m=>el('button',{className:'poster',onclick:guard(()=>pick(k,m))},
 el('img',{src:/^https?:/.test(m.poster)?m.poster:'data:,',alt:'',loading:'lazy'}),el('span',{textContent:m.name+(m.year?` (${m.year})`:'')}))))});
async function pick(k,m){const n=++req;cur={kind:k,...m};$('results').hidden=true;$('title').hidden=false;$('sb').hidden=true;$('tn').textContent=m.name+(m.year?` (${m.year})`:'');
 $('season').hidden=$('ep').hidden=k!=='series';if(k!=='series')return load();
 msg('Wczytuję odcinki…');const r=await api('episodes?id='+encodeURIComponent(m.id));if(n!==req)return;eps=r;
 if(!eps.length){$('season').hidden=$('ep').hidden=true;return msg('Brak listy odcinków dla tego serialu.',1)}
 $('season').replaceChildren(...[...new Set(eps.map(e=>e.season))].map(s=>el('option',{value:s,textContent:s?'Sezon '+s:'Specjalne'})));fillEps();msg('Wybierz odcinek.')}
function fillEps(){$('ep').replaceChildren(el('option',{value:'',textContent:'Wybierz odcinek'}),...eps.filter(e=>e.season==$('season').value).map(e=>el('option',{value:e.id,textContent:e.episode+'. '+e.name})));$('sb').hidden=true}
$('season').onchange=()=>{req++;fillEps();msg('Wybierz odcinek.')};$('ep').onchange=guard(()=>{if($('ep').value)return load();req++;$('sb').hidden=true});
$('back').onclick=()=>{req++;$('title').hidden=true;$('results').hidden=false;msg()};
const vid=()=>cur.kind==='series'?$('ep').value:cur.id;
$('os').onclick=guard(()=>api('open',{kind:cur.kind,id:cur.id,video:vid()}));
const load=guard(async()=>{const n=++req;$('sb').hidden=true;msg('Pobieram listę streamów…');const r=await api(`streams?kind=${cur.kind}&id=`+encodeURIComponent(vid()));if(n!==req)return;
 list=r.streams;openId=null;msg(r.errors.length?'Nie odpowiedziały: '+r.errors.join('; '):list.length?'Kliknij stream, który chcesz pobrać.':'Dodatki nie znalazły streamów.',r.errors.length);
 $('sb').hidden=!list.length;draw()});
const shown=()=>{const w=$('f').value.toLowerCase().split(/\s+/).filter(Boolean);return list.filter(s=>(!$('pl').checked||s.polish)&&w.every(x=>(s.quality+' '+s.addon+' '+s.audio+' '+s.subs+' '+s.text).toLowerCase().includes(x)))};
const lab=(n,v)=>el('span',{className:'lab'+(v?'':' dim')},el('small',{textContent:n}),v||'nie podano');
function draw(){const v=shown();$('cnt').textContent=`Streamy: ${v.length} z ${list.length}`;$('streams').replaceChildren(...v.map(s=>{
 const d=el('div',{className:'s'+(s.id===openId?' open':'')},el('button',{disabled:!s.ok,onclick:()=>{openId=openId===s.id?null:s.id;draw()}},
 el('b',{textContent:s.quality||'—'}),el('span',{textContent:s.size||'—'}),lab('Dźwięk',s.audio),lab('Napisy',s.subs),el('span',{className:'t',textContent:s.text}),
 el('span',{className:'dim',textContent:s.note||[s.addon,s.seeds&&s.seeds+' seedów'].filter(Boolean).join(' · ')})));
 if(s.id===openId){const k=cur.kind==='series'?'series_dir':'movie_dir',i=el('input',{className:'grow',value:st[k]});i.setAttribute('aria-label','Folder');i.oninput=()=>st[k]=i.value;
 const m=el('select',{onchange:()=>st.sub_mode=m.value},...[['mkv','Jeden plik z napisami'],['srt','Napisy w osobnym pliku'],['nie','Bez napisów']].map(([v,t])=>el('option',{value:v,textContent:t})));m.value=st.sub_ready?st.sub_mode:'nie';m.setAttribute('aria-label','Napisy');
 d.append(el('div',{className:'p row'},i,m,el('button',{textContent:'Wybierz folder',onclick:guard(async()=>{const r=await api('folder',{initial:i.value});if(r.folder)st[k]=i.value=r.folder})}),
 el('button',{className:'main',textContent:'Pobierz wideo',onclick:guard(async()=>{const e=eps.find(e=>e.id===vid())||{};
 await api('download',{stream:s.id,folder:i.value,sub:m.value,info:{id:cur.id,kind:cur.kind,title:cur.name,year:cur.year,season:e.season,episode:e.episode}});openId=null;draw();msg('Dodano do pobierania.');jobs()})})))}
 return d}))}
$('f').oninput=$('pl').onchange=draw;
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
const info=j=>{if(j.error)return'Błąd: '+j.error;if(j.status==='gotowe')return'Gotowe: '+j.path+(j.note?' · '+j.note:'')+(j.tv?' · '+j.tv:'');
 const[d,t]=amt(j);return[j.step||j.status,d&&sz(d)+(t?' z '+sz(t):''),j.speed&&sz(j.speed)+'/s',eta(j)].filter(Boolean).join(' · ')};
const prog=j=>{const p=el('progress'),[d,t]=amt(j);p.setAttribute('aria-label','Postęp: '+j.label);if(t){p.max=t;p.value=d}return p};
const stages=j=>j.plan.length>1?[el('div',{className:'stages'},...j.plan.map((n,i)=>el('span',{className:i<j.at?'done':i===j.at?'now':'',textContent:(i<j.at?'✓ ':`${i+1}. `)+n})))]:[];
function bar(r){for(const j of r){if(fin.includes(j.status)&&was[j.id]&&!fin.includes(was[j.id])&&j.status!=='anulowane'){ended=j.id;clearTimeout(endT);endT=setTimeout(()=>{ended=null;last=''},20000)}was[j.id]=j.status}
 const act=r.filter(j=>!fin.includes(j.status)),j=act.find(j=>j.speed)||act.find(j=>j.status!=='w kolejce')||act[0]||r.find(j=>j.id===ended),b=$('bar');
 b.hidden=!j;document.body.classList.toggle('hasbar',!!j);if(!j){document.title='Stremio Picker';return}
 const run=act.length>0,n=pct(j),t=run?(n!==null?pc(j):j.status==='napisy'?'Napisy':'…'):j.error?'Błąd':'Gotowe';b.className=run?'':j.error?'bad':'ok';
 document.title=t+' · '+j.label;
 b.replaceChildren(el('div',{},el('div',{className:'top'},el('b',{textContent:j.label+(act.length>1?` (i jeszcze ${act.length-1})`:'')}),el('span',{className:'pc',textContent:t})),...(run?[...stages(j),prog(j)]:[]),el('div',{className:j.error?'err':'dim',textContent:info(j)})))}
$('bar').onclick=()=>$('dl').scrollIntoView({behavior:'smooth'});
async function jobs(){let r;try{r=await api('jobs')}catch{return}const h=JSON.stringify(r);if(h===last)return;last=h;$('dl').hidden=!r.length;bar(r);
 $('jobs').replaceChildren(...r.map(j=>{
 const run=!fin.includes(j.status),d=el('div',{className:'job'},el('div',{className:'row'},el('b',{className:'grow',textContent:j.label}),...(run&&pct(j)!==null?[el('b',{textContent:pc(j)})]:[])));if(run)d.append(...stages(j),prog(j));
 d.append(el('div',{className:'row'},el('span',{className:'grow '+(j.error?'err':'dim'),textContent:info(j)}),
 ...(j.status==='gotowe'&&st.tv_dir?[el('button',{textContent:'Kopiuj na TV',onclick:guard(()=>api('tv/copy',{id:j.id}))})]:[]),
 ...(j.status==='błąd'?[el('button',{textContent:'Ponów',onclick:guard(()=>api('retry',{id:j.id}))})]:fin.includes(j.status)?(j.status==='gotowe'&&j.subs?[...(j.subs==='niepewne'?[el('button',{textContent:'Wbuduj mimo to',onclick:guard(()=>api('subs/again',{id:j.id,force:true}))})]:[]),el('button',{textContent:'Szukaj napisów ponownie',onclick:guard(()=>api('subs/again',{id:j.id}))})]:[]):[el('button',{textContent:j.status==='napisy'?'Pomiń napisy':j.status==='telewizor'?'Nie kopiuj':'Anuluj',onclick:guard(()=>api('cancel',{id:j.id}))})])));return d}))}
setInterval(jobs,1000);jobs();guard(state)();
</script></body></html>"""


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # na Windows SO_REUSEADDR pozwolilby odpalic dwie kopie na jednym porcie
    allow_reuse_address = os.name != "nt"


def main():
    url, updated = f"http://127.0.0.1:{PORT}/", "PICKER_UPDATED" in os.environ
    for attempt in range(20 if updated else 1):     # po aktualizacji stara kopia moze jeszcze zwalniac port
        try:
            srv = Server(("127.0.0.1", PORT), Handler)
            break
        except OSError:
            time.sleep(0.5 if updated else 0)
    else:
        print("Aplikacja już działa, otwieram ją w przeglądarce.")
        webbrowser.open(url)
        return 0
    UPDATE["server"] = srv
    if not updated:
        try:
            if check_update(timeout=5) and load_config()["auto_update"]:
                print("Instaluję nową wersję:", UPDATE["note"])
                aktualizacja.zainstaluj(UPDATE["latest"], load_config()["github"].get("token"))
                srv.server_close()
                return aktualizacja.uruchom_nowa()
        except Exception as e:      # klopot z aktualizacja nie moze blokowac aplikacji
            UPDATE["error"] = explain(e)
            print("Aktualizacja się nie udała, uruchamiam obecną wersję:", UPDATE["error"])
    else:
        threading.Thread(target=check_update, daemon=True).start()
    threading.Thread(target=watch_updates, daemon=True).start()
    print(f"Stremio Picker działa: {url}\nNie zamykaj tego okna podczas pobierania.")
    if "PICKER_NO_BROWSER" not in os.environ and "PICKER_RELOAD" not in os.environ:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        return 0
    srv.server_close()
    if UPDATE["restart"]:
        os.environ["PICKER_RELOAD"] = "1"       # karta jest juz otwarta i sama sie odswiezy
        return aktualizacja.uruchom_nowa()
    return 0


if __name__ == "__main__":
    sys.exit(main())
