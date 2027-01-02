#!/usr/bin/env python3
"""Komado (dawniej Kinomat i Stremio Picker): szukaj -> lista streamow -> klik -> pobierz do folderu.

Tylko biblioteka standardowa Pythona (3.9+). Slucha tylko na 127.0.0.1; z innych urzadzen przez Tailscale (zdalny.py).
"""
import base64
import contextlib
import ctypes
import functools
import gzip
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
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

STARTED = time.monotonic()      # przed wczytaniem reszty, zeby zmierzyc caly start

import aktualizacja
import anime
import biblioteka
import czcionka
import czyszczenie
import dekoder
import dekoder_strona
import dzwiek
import grupy
import ikony_strona
import historia
import jellyfin
import kontrola
import kontrola_strona
import kanon
import manga
import manga_czytnik
import manga_strona
import napisy
import notatki
import notatki_strona
import kadr_strona
import serial_strona
import obejrzane
import kalendarz
import kalendarz_strona
import obserwowane
import odtwarzacz
import odtwarzacz_strona
import offline
import offline_strona
import okno
import partie
import plakaty
import podglad_strona
import podsumowanie
import pomylone
import pomylone_strona
import podsumowanie_strona
import postep
import powiadomienia
import premiery
import premiery_strona
import przegladanie
import przesylanie
import rekomendacje
import rekomendacje_strona
import sagi
import sagi_strona
import skrot
import tlumacz
import tmdb
import tryb_tv
import wydajnosc
import wydajnosc_strona
import wyszukiwarka
import zdalny
import zgodnosc
import zrzuty
import zrzuty_strona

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
DATA_DIR = Path(os.environ.get("PICKER_DANE") or DATA_DIR)
COPIED = okno.JEST and okno.skopiuj_dane(DATA_DIR)      # zanim moduly otworza swoje pliki
if okno.JEST and not okno.TEST:
    try:
        okno.przejmij_testowa(DATA_DIR)
    except Exception as e:      # wersja testowa nie moze zatrzymac zwyklej
        print("Dane z wersji testowej:", e)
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
BATCHES = []   # dlugie sezony pobierane partiami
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
SECRETS = {"addons": "", "napisy": "-napisy", "github": "-github", "watchlista": "-watchlista", "jellyfin": "-jellyfin",
           "tmdb": "-tmdb", "anime": "-anime",
           "postep": "-postep"}
CHAIN = {**SECRETS, "kolejka": "-kolejka"}   # nazwa w ustawieniach -> koncowka nazwy w Peku kluczy
LOST = {"addons": "Nie udało się odszyfrować zapisanych dodatków. Dodaj je ponownie.",
        "napisy": "Nie udało się odszyfrować kluczy do baz napisów. Wpisz je ponownie.",
        "github": "Nie udało się odszyfrować tokenu GitHub. Wpisz go ponownie.",
        "watchlista": "Nie udało się odszyfrować linku do watchlisty. Wklej go ponownie.",
        "jellyfin": "Nie udało się odszyfrować klucza do Jellyfina. Połącz go ponownie.",
        "tmdb": "Nie udało się odszyfrować klucza TMDB. Wklej go ponownie.",
        "anime": "Nie udało się odszyfrować danych list anime. Połącz je ponownie.",
        "postep": "Nie udało się odszyfrować logowania do zapisu obejrzanych anime. Zaloguj się ponownie."}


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


def split_dirs(movies, series):
    """Ustawienia sprzed podzialu -> (filmy, seriale, anime). Wspolny folder dostaje trzy podfoldery."""
    f, s = Path(movies), Path(series)
    if f == s:
        return str(f / "Filmy"), str(f / "Seriale"), str(f / "Anime")
    if s in f.parents:
        return movies, str(s / "Seriale"), str(s / "Anime")
    if f in s.parents:
        return str(f / "Filmy"), series, str(f / "Anime")
    return movies, series, str(s.parent / "Anime")


READ = {"mark": None, "text": ""}      # ostatnio odczytane ustawienia; strona i praca w tle pytaja o nie co chwile, a odszyfrowanie trwa


def saved_config():
    """Ustawienia z pliku. Bez zmian w pliku nie odszyfrowujemy ich drugi raz."""
    st = CONFIG.stat()
    mark = st.st_mtime_ns, st.st_size, st.st_ino
    if READ["mark"] != mark:
        cfg = read_config(CONFIG)
        if "warn" in cfg:       # odczyt klucza moze sie udac nastepnym razem
            return cfg
        READ.update(mark=mark, text=json.dumps(cfg))
    return json.loads(READ["text"])     # za kazdym razem osobna kopia, bo wywolujacy ja zmienia


def load_config():
    with LOCK:
        try:
            migrate_config()
            cfg = saved_config()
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
    cfg.setdefault("tmdb", {})          # klucz do polskich opisow
    cfg.setdefault("anime", {})         # nazwa na AniList
    cfg.setdefault("postep", {})        # logowania do AniList i Stremio
    cfg["anime"] = {k: v for k, v in cfg["anime"].items() if k == "anilist"}        # starsza wersja obslugiwala tez MyAnimeList
    cfg["postep"] = {k: v for k, v in cfg["postep"].items() if not k.startswith("mal_")}
    cfg.setdefault("watchlista", {})    # link do dodatku z watchlista Letterboxd
    cfg.setdefault("auto_install", False)   # domyslnie tylko pokazujemy nowa wersje, a instaluje ja uzytkownik
    cfg.setdefault("zdalny", {})        # adres i konto Tailscale, gdy dostep zdalny jest wlaczony
    cfg.setdefault("dekoder", {})       # aplikacja na Samsunga: czy wlaczona i ktore telewizory sa polaczone (same skroty kluczy)
    cfg.setdefault("jezyki_audio", {})  # {"film" | "serial" | "anime": [pierwszy jezyk dzwieku, drugi]}
    cfg.setdefault("styl_napisow", None)    # wyglad napisow w odtwarzaczu; None = jeszcze nikt go nie zmienil
    cfg.setdefault("autostart", True)   # tylko Windows
    cfg.setdefault("notify", True)      # powiadomienia, tylko Windows
    cfg.setdefault("sub_lang", "pl")
    cfg.setdefault("sub_mode", "mkv")
    cfg.setdefault("tlumacz", False)    # anime bez polskich napisow: tlumaczenie z angielskiego
    cfg.setdefault("tv_dir", "")
    cfg.setdefault("tv_auto", False)
    cfg.setdefault("shot_dir", "")      # zrzuty z odtwarzacza; puste = „Zrzuty ekranu” obok folderow z filmami
    cfg.setdefault("shot_jf", "")       # folder na zrzuty dodany juz do Jellyfina
    cfg.setdefault("manga_dir", "")     # puste = „Mangi” obok folderow z filmami
    cfg.setdefault("parallel", 2)       # ile plikow pobierac naraz
    cfg.setdefault("sub_src", list(napisy.DOMYSLNE))
    cfg.setdefault("movie_dir", str(jelly / "Filmy" if use_jelly else home))
    cfg.setdefault("series_dir", str(jelly / "Seriale" if use_jelly else home))
    if not cfg.get("anime_dir"):        # starsza wersja miala dwa foldery, czesto ten sam; dotychczasowe zostaja w bibliotece
        cfg["old_dirs"] = [cfg["movie_dir"], cfg["series_dir"]]
        cfg["movie_dir"], cfg["series_dir"], cfg["anime_dir"] = split_dirs(cfg["movie_dir"], cfg["series_dir"])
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
    READ["mark"] = None


# ---------- biblioteka ----------
biblioteka.otworz(CONFIG.with_name("biblioteka.json"))
anime.otworz(CONFIG.with_name("anime.json"))
biblioteka.klucz_tmdb = lambda: load_config()["tmdb"].get("klucz", "")


def library_dirs():
    cfg = load_config()
    return biblioteka.foldery([*cfg.get("old_dirs", []), *(cfg[k] for k in DIRS.values())])


# ---------- trzy foldery: Filmy, Seriale, Anime ----------
DIRS = {"movie": "movie_dir", "series": "series_dir", "anime": "anime_dir"}
GENRES = {}


def norm_dir(folder):
    return os.path.normcase(os.path.normpath(folder))


def category(kind, sid):
    """movie, series albo anime. Tak samo dzieli tytuly zakladka „Biblioteka”."""
    sid = anime.glowny(str(sid or "")) if kind == "series" else str(sid or "")
    kind = "series" if kind == "series" else "movie"
    try:
        anime.mapa()
    except anime.BladAnime:
        pass
    genres = (biblioteka.DANE["opisy"].get(sid) or {}).get("genres") or GENRES.get(sid) or []
    # numer z listy anime moze miec tez wersja aktorska, wiec sprawdzamy gatunek
    if not genres and biblioteka.IMDB.fullmatch(sid) and anime.to_anime(sid, []):
        try:
            genres = GENRES[sid] = (biblioteka.z_cinemeta(kind, sid) or {}).get("genres") or []
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    return "anime" if anime.to_anime(sid, genres) else kind


def home_dir(info, cfg=None):
    """Folder dla tego tytulu. Serial, ktory jest juz w innym folderze biblioteki, zostaje tam w calosci."""
    cfg, sid = cfg or load_config(), str(info.get("id") or "")
    folder = cfg[DIRS[category(info.get("kind"), sid)]]
    if info.get("kind") == "series" and sid:
        sid = anime.glowny(sid)
        roots = {norm_dir(f): f for f in library_dirs()}
        if not biblioteka.folder_serialu(folder, sid):
            folder = next((roots[norm_dir(f)] for f, _ in biblioteka.foldery_serialu(sid) if norm_dir(f) in roots), folder)
    return folder


def ready_dir(folder):
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        raise AppError(f"Nie mogę utworzyć folderu {folder}. Sprawdź, czy dysk jest podłączony, albo wybierz inny folder.")
    return check_folder(folder)


def chosen_dir(body, info):
    """Pusty folder = aplikacja wybiera sama. Podany recznie zostaje na przyszlosc dla tego rodzaju."""
    if not str(body.get("folder") or "").strip():
        return ready_dir(home_dir(info))
    folder = check_folder(body["folder"])
    with LOCK:
        cfg = load_config()
        if norm_dir(folder) != norm_dir(home_dir(info, cfg)):
            cfg[DIRS[category(info.get("kind"), info.get("id"))]] = folder
        save_config(cfg)
    return folder


def to_library(job):
    """Gotowy plik trafia do biblioteki. Blad nie moze zepsuc pobierania."""
    try:
        if job["info"].get("kind") == "series":
            obserwowane.zalatw(job["info"].get("id"), [(int(job["info"]["season"]), int(job["info"]["episode"]))])
        biblioteka.dodaj(job["path"], job["info"], {"quality": describe(job["stream"], "")["quality"]})
        biblioteka.odswiez(library_dirs, wymus=True)
    except Exception as e:
        print("Biblioteka:", explain(e))


def moved(old, new):
    """Plik z biblioteki ma nowa sciezke: wszystko, co o nim wiadomo, idzie za nim. Wolac pod biblioteka.SKAN."""
    old, new = str(old), str(new)
    if old == new:
        return
    with biblioteka.LOCK:
        data = biblioteka.DANE
        for part in (data["pliki"], data["pobrane"]):
            if old in part:
                part[new] = part.pop(old)
        data["zostaw"] = [new if x == old else x for x in data["zostaw"]]
        try:
            biblioteka.opis_pliku(Path(new))
        except OSError:
            pass
        biblioteka.zapisz()
    odtwarzacz.przenies(old, new)
    kontrola.przenies_powod(old, new)
    offline.przenies(old, new)
    with LOCK:
        for j in JOBS.values():
            if j["path"] == old:
                j["path"] = new
    save_queue()


def library_item(key):
    item = biblioteka.pozycja(key)
    if not item:
        raise AppError("Tej pozycji nie ma już w bibliotece.")
    lang = load_config()["sub_lang"]
    for f in item["files"]:
        f["watch"] = odtwarzacz.pozycja(f["path"])
        f["check"] = kontrola.stan_pliku(f["path"])
        f["no_subs"] = {} if biblioteka.JEZYKI.get(lang, lang) in (f["subs"] or []) else kontrola.powod(f["path"])
    return item


# ---------- odtwarzacz (odtwarzacz.py) ----------
odtwarzacz.otworz(CONFIG.with_name("odtwarzacz.json"))
PLAYER = {"busy": False, "error": ""}


def player_file(path):
    """Tylko pliki z biblioteki, zeby strona nie mogla czytac czegokolwiek z dysku."""
    path = str(path)
    if not biblioteka.zna(path) or Path(path).suffix.lower() not in napisy.WIDEO or not os.path.isfile(path):
        raise AppError("Nie widzę tego pliku. Mógł zostać usunięty albo przeniesiony, albo dysk jest odłączony.")
    return path


def install_player():
    """ffmpeg jest instalowany razem z narzedziami do napisow. Dzieje sie to raz, w tle."""
    def work():
        try:
            with SUBS_LOCK:
                napisy.przygotuj_silnik()
                napisy.ffmpeg()
        except Exception as e:
            PLAYER["error"] = f"Nie udało się przygotować odtwarzacza: {explain(e)}"
        finally:
            PLAYER["busy"] = False
    with LOCK:
        if PLAYER["busy"]:
            return
        PLAYER.update(busy=True, error="")
    threading.Thread(target=work, daemon=True).start()


def player_open(body):
    path = (JOBS.get(body["job"]) or {}).get("path") if body.get("job") else body.get("path")
    path = player_file(path or "")
    if not odtwarzacz.programy():
        if PLAYER["error"] and not body.get("again"):
            raise AppError(PLAYER["error"])
        install_player()
        return {"prepare": True}
    after = odtwarzacz.nastepny(path)
    return {**odtwarzacz.nazwa(path), **odtwarzacz.opis(odtwarzacz.sonda(path), path), "watch": odtwarzacz.pozycja(path), "delays": odtwarzacz.przesuniecia(path),
            "next": odtwarzacz.nazwa(after) if after else None, "sub_lang": load_config()["sub_lang"], "look": load_config()["styl_napisow"]}


KINDS, LOOK_KEYS = ("film", "serial", "anime"), {"size": (50, 250), "pos": (0, 40), "color": None, "bg": ("outline", "shadow", "half", "black", "none"), "font": ("sans", "bold", "serif", "mono")}
odtwarzacz.jezyki_audio = lambda kind: load_config()["jezyki_audio"].get(kind) or []


def playback_settings():
    cfg = load_config()
    return {"langs": biblioteka.jezyki_dzwieku(), "names": biblioteka.JEZYKI, "audio": cfg["jezyki_audio"], "look": cfg["styl_napisow"], "busy": biblioteka.STAN["trwa"]}


def playback_save(body):
    """Jezyki dzwieku (audio: {rodzaj: [pierwszy, drugi]}) i wyglad napisow (look), kazde osobno."""
    audio, look = body.get("audio"), body.get("look")
    if audio is not None and not (isinstance(audio, dict) and all(k in KINDS and isinstance(v, list) and len(v) <= 2 and all(isinstance(x, str) and re.fullmatch(r"[\w-]{2,12}", x) for x in v) for k, v in audio.items())):
        raise AppError("Nie znam takiego języka dźwięku.")
    if look is not None:
        good = isinstance(look, dict) and set(look) == set(LOOK_KEYS) and re.fullmatch(r"#[0-9a-fA-F]{6}", str(look["color"])) and all(look[k] in LOOK_KEYS[k] for k in ("bg", "font")) \
            and all(type(look[k]) in (int, float) and LOOK_KEYS[k][0] <= look[k] <= LOOK_KEYS[k][1] for k in ("size", "pos"))
        if not good:
            raise AppError("Nie udało się zapisać wyglądu napisów.")
    with LOCK:
        cfg = load_config()
        cfg["jezyki_audio"].update(audio or {})
        if look:
            cfg["styl_napisow"] = look
        save_config(cfg)
    return playback_settings()


# ---------- notatki o poprzednich odcinkach (notatki.py) ----------
notatki.otworz(CONFIG.with_name("notatki"))
notatki.klucz = lambda: load_config()["napisy"].get("gemini", "")
odtwarzacz.PO_OBEJRZENIU.append(lambda name, dur: notatki.RUCH.set())


def recap_overviews(sid, season):
    """Opisy odcinkow sezonu: numer -> tekst, po polsku, gdy TMDB ma ten sam odcinek."""
    out, dates = {}, {}
    for e in episodes(sid):
        if e["season"] == season:
            out[e["episode"]], dates[e["episode"]] = e["overview"], e["released"]
    for n, day, text in polish_overviews(sid, season):
        try:
            if abs((date.fromisoformat(dates[n]) - date.fromisoformat(day)).days) <= 2:
                out[n] = text
        except (KeyError, ValueError):
            pass
    return out


notatki.opisy = recap_overviews


def watch_recaps():
    """Teksty obejrzanych odcinkow zapisujemy, zanim ktos skasuje pliki."""
    while not UPDATE["restart"]:
        if notatki.RUCH.wait(300):
            notatki.RUCH.clear()
            time.sleep(20)      # nastepny odcinek ma pierwszenstwo do dysku
        try:
            notatki.zachowaj_obejrzane()
        except Exception as e:
            print("Notatki:", explain(e))


# ---------- na iPada i Maca (offline.py) ----------
def offline_dir():
    """Obok folderow z filmami, bo tam jest miejsce na duze pliki. Kropka na poczatku chowa folder na Macu."""
    base = os.path.dirname(os.path.normpath(load_config()["series_dir"]))
    return os.path.join(base if os.path.isdir(base) else str(CONFIG.parent), ".kinomat-offline-test" if okno.TEST else ".kinomat-offline")


def offline_tools():
    with SUBS_LOCK:
        napisy.przygotuj_silnik()
        napisy.ffmpeg()


offline.otworz(CONFIG.with_name("offline.json"), offline_dir, offline_tools)


def offline_options(path):
    path = player_file(path)
    if not odtwarzacz.programy():
        if PLAYER["error"] and not PLAYER["busy"]:
            error, PLAYER["error"] = PLAYER["error"], ""        # nastepne otwarcie okna sprobuje jeszcze raz
            raise AppError(error)
        install_player()
        return {"prepare": True}
    return offline.opcje(path, load_config()["sub_lang"])


def offline_add(body):
    paths = [player_file(p) for p in body.get("paths") or []]
    q = int(body.get("q") or 0)
    if not paths or q and q not in odtwarzacz.JAKOSCI:
        raise AppError("Nie wiem, co przygotować.")
    if body.get("seg") and odtwarzacz.programy():
        odtwarzacz.segmenty_z_gory(paths)
    if body.get("orig"):        # program na Maca odtwarza kazdy format, wiec nie ma o co pytac ani czego przeliczac
        added, ids = offline.dodaj(paths, load_config()["sub_lang"], burn=False, q=0, orig=True)
        return {"added": added, "ids": ids}
    added, ids = offline.dodaj(paths, load_config()["sub_lang"], str(body.get("sub", "auto")), int(body.get("audio", -1)), bool(body.get("burn")), q)
    return {"added": added, "ids": ids}


# ---------- aplikacja na telewizor Samsung (dekoder.py) ----------
def save_decoder(data):
    with LOCK:
        cfg = load_config()
        cfg["dekoder"] = data
        save_config(cfg)


def decoder_asks(name, code):
    if powiadomienia.DOSTEPNE and load_config()["notify"]:
        send_note("Telewizor chce się połączyć z Komado", f"{name}, kod {code}. Kliknij, żeby zezwolić.", "ustawienia/dekoder")


def decoder_settings():
    return {"lang": load_config()["sub_lang"]}


def tv_playback(change=None):
    try:
        return playback_settings() if change is None else playback_save(change)
    except AppError as e:
        raise dekoder.BladDekodera(str(e))


dekoder.odtwarzanie = tv_playback
dekoder.zapisz, dekoder.powiadom, dekoder.ustawienia = save_decoder, decoder_asks, decoder_settings
dekoder.odswiez = lambda: biblioteka.odswiez(library_dirs)
dekoder.odcinki_z_sieci = lambda sid: episodes(sid)
dekoder.zainstaluj = lambda: install_player()
dekoder.uzywane = lambda: LIFE.update(used=time.monotonic())


# ---------- zrzuty z odtwarzacza (zrzuty.py) ----------
SHOTS = threading.Lock()     # Jellyfin: jedna zmiana biblioteki naraz


def shot_dir():
    cfg = load_config()
    return cfg["shot_dir"] or default_shots(cfg)


def default_shots(cfg):
    return zrzuty.domyslny([cfg[k] for k in DIRS.values()])


def shot_save(body):
    path, at = player_file(body.get("path")), max(0.0, float(body.get("t") or 0))
    # bez obrazu ze strony bierzemy te sama klatke z pliku, zeby przez slabe lacze nie wysylac jej z powrotem
    t, png = int(at), body.get("png") or base64.b64encode(odtwarzacz.klatka(path, at)).decode()
    x = odtwarzacz.nazwa(path)
    what = f" S{x['season'] or 0:02d}E{x['episode'] or 0:02d}" if x["kind"] == "series" else f" ({x['year']})" if x["year"] else ""
    folder = shot_dir()
    name = clean(x["name"])
    file = zrzuty.zapisz(folder, name + (what if x["kind"] == "movie" else ""), name + what + f" {t // 3600:02d}.{t // 60 % 60:02d}.{t % 60:02d}", png)
    threading.Thread(target=shot_jellyfin, args=(folder, file, "Created"), daemon=True).start()
    return {"file": file, "folder": folder}


def shot_jellyfin(folder, file, what):
    """Folder ze zrzutami jako biblioteka zdjec w Jellyfin. Usunietej tam przez uzytkownika nie dodajemy drugi raz."""
    cfg = load_config()
    if not cfg["jellyfin"].get("url"):
        return
    try:
        with SHOTS:
            if jellyfin.zrzuty(cfg["jellyfin"], folder, os.path.join(folder, file), what, load_config()["shot_jf"] != folder):
                with LOCK:
                    cfg = load_config()
                    if cfg["shot_jf"] != folder:
                        cfg["shot_jf"] = folder
                        save_config(cfg)
    except Exception as e:      # zrzut jest juz zapisany, a Jellyfin sprobujemy przy nastepnym
        print("Zrzuty w Jellyfin:", explain(e))


def shot_image(a):
    path = zrzuty.sciezka(shot_dir(), a.get("file"))
    if a.get("mini") and odtwarzacz.programy():
        small = zrzuty.miniatura(CONFIG.with_name("miniatury"), path, lambda src: odtwarzacz.wynik(
            [odtwarzacz.programy()[0], "-v", "error", "-nostdin", "-i", src, "-vf", "scale='min(640,iw)':-2", "-q:v", "4", "-f", "image2pipe", "-c:v", "mjpeg", "pipe:1"], 30))
        if small:
            return small, "image/jpeg"
    return Path(path).read_bytes(), "image/png"


def shot_delete(body):
    folder, file = shot_dir(), str(body.get("file"))
    zrzuty.usun(folder, file)
    threading.Thread(target=shot_jellyfin, args=(folder, file, "Deleted"), daemon=True).start()
    return {}


def shot_config(body):
    folder = str(body.get("dir") or "").strip()
    if folder:
        folder = os.path.normpath(folder)
        zrzuty.przygotuj(folder)
    with LOCK:
        cfg = load_config()
        cfg["shot_dir"] = "" if folder == default_shots(cfg) else folder
        save_config(cfg)
    return {"dir": shot_dir()}


# ---------- mangi i webtoony (manga.py) ----------
manga.otworz(CONFIG.with_name("manga.json"))


def manga_dir():
    cfg = load_config()
    return cfg["manga_dir"] or zrzuty.domyslny([cfg[k] for k in DIRS.values()], "Mangi")


def manga_config(body):
    folder = str(body.get("dir") or "").strip().strip('"')
    if folder:
        folder = os.path.normpath(folder)
        zrzuty.przygotuj(folder)
        new = Path(folder).resolve()
        for f in library_dirs():        # okladki filmow wygladalyby tam jak rozdzialy
            old = Path(f).resolve()
            if new == old or new in old.parents or old in new.parents:
                raise AppError("Wybierz osobny folder na mangi, a nie ten z filmami albo serialami.")
    with LOCK:
        cfg = load_config()
        cfg["manga_dir"] = folder
        save_config(cfg)
    manga.RUCH.set()
    return {"dir": manga_dir()}


def manga_jpeg(raw, w, h, channels):
    """Strona PDF-a jako JPEG; bez ffmpeg zostaje wiekszy PNG."""
    if not odtwarzacz.programy():
        return b""
    try:
        return subprocess.run([str(odtwarzacz.programy()[0]), "-v", "error", "-f", "rawvideo", "-pix_fmt", {1: "gray", 3: "rgb24", 4: "rgba"}[channels], "-s", f"{w}x{h}", "-i", "pipe:0",
                               "-pix_fmt", "yuvj444p", "-q:v", "3", "-f", "image2pipe", "-c:v", "mjpeg", "pipe:1"], input=raw, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (OSError, subprocess.TimeoutExpired):
        return b""


def manga_page(a):
    path, n = manga.sciezka(manga_dir(), a.get("file")), int(a.get("n") or 0)
    if not a.get("mini"):
        return manga.strona(path, n, manga_jpeg)

    def small(_):
        data, _ = manga.strona(path, n, manga_jpeg, 400)
        if not odtwarzacz.programy():
            return b""
        try:
            return subprocess.run([str(odtwarzacz.programy()[0]), "-v", "error", "-i", "pipe:0", "-vf", "scale='min(400,iw)':-2,crop=iw:'min(ih,iw*1.6)':0:0", "-frames:v", "1", "-pix_fmt", "yuvj420p", "-q:v", "4",
                                   "-f", "image2pipe", "-c:v", "mjpeg", "pipe:1"], input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        except (OSError, subprocess.TimeoutExpired):
            return b""

    data = zrzuty.miniatura(CONFIG.with_name("miniatury"), path, small, f"|{n}")
    return (data, "image/jpeg") if data else manga.strona(path, n, manga_jpeg, 400)


def manga_account():
    """-> (token, nazwa konta, czy synchronizowac). Bez logowania zostaje sama nazwa z watchlisty, do publicznych list."""
    cfg = load_config()
    acc = cfg["postep"]
    return acc.get("anilist_token", ""), (acc.get("anilist_nazwa") if acc.get("anilist_token") else "") or cfg["anime"].get("anilist", ""), bool(acc.get("mangi"))


def manga_list():
    names, (token, name, sync) = manga.lista(manga_dir()), manga_account()
    if manga.brakuje([x["name"] for x in names]) and not manga.SZUKA["trwa"] and not manga.SZUKA["blad"]:
        manga.RUCH.set()
    return {"dir": manga_dir(), "items": names, "busy": manga.SZUKA["trwa"], "anilist": name, "login": bool(token), "sync": sync and bool(token)}


def manga_lists(refresh):
    """Listy mang z AniList, z zaznaczeniem tego, co jest na dysku."""
    token, name, _ = manga_account()
    have = manga.na_dysku()
    return {"items": [{"id": nr, **x, "name": have.get(nr, {}).get("name", "")} for nr, x in manga.listy(token, name, refresh).items()], "anilist": name}


def manga_action(body):
    do, folder = body.get("do"), manga_dir()
    files = [str(x) for x in body.get("files") or []]
    if do == "progress":
        manga.sciezka(folder, body.get("file"))
        x = manga.zapisz_postep(str(body["file"]), int(body["page"]), float(body.get("frac") or 0), max(1, int(body["pages"])), bool(body.get("done")))
        return {"at": x["at"]}
    if do == "mark":
        for f in files:
            manga.sciezka(folder, f)
        manga.oznacz(files, bool(body.get("done")))
        return {}
    if do == "bookmark":
        manga.sciezka(folder, body.get("file"))
        return {"marks": manga.zakladka(str(body["file"]), int(body["page"]))}
    if do == "set":
        return {"set": manga.ustaw(str(body["series"]), dict(body.get("set") or {}))}
    if do == "anilist":
        manga.powiaz(str(body["series"]), int(body.get("id") or 0))
        return {}
    if do == "sync":
        if body.get("on") and not manga_account()[0]:
            raise AppError("Najpierw połącz konto AniList w Ustawieniach, w „Obejrzane”.")
        sync_account({"mangi": bool(body.get("on"))})
        manga.RUCH.set()
        return {}
    if do == "delete":
        return {"errors": manga.usun(folder, files)}
    raise AppError("Nieznana operacja")


def library_fix(body):
    vid = str(body.get("id") or "")
    if vid and not biblioteka.NUMER.fullmatch(vid):
        raise AppError("Nieprawidłowy identyfikator.")
    key = biblioteka.popraw(str(body.get("key")), vid)
    if not key:
        raise AppError("Tej pozycji nie ma już w bibliotece.")
    return {"key": key}


def save_tmdb(body):
    """Pusty klucz = odlacz. Po zapisaniu polskie opisy pobieraja sie w tle."""
    key = str(body.get("key") or "").strip()
    if key:
        try:
            tmdb.sprawdz(key)
        except tmdb.BladTMDB as e:
            raise AppError(str(e))
    with LOCK:
        cfg = load_config()
        cfg["tmdb"] = {"klucz": key} if key else {}
        save_config(cfg)
    biblioteka.odswiez(library_dirs, wymus=True)
    return {}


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


def library_delete(body):
    """Usuwa wskazane pliki z dysku. Klopot z jednym nie zatrzymuje reszty."""
    paths = [str(x) for x in body.get("paths") or []]
    with LOCK:
        if any(j["path"] in paths and j["status"] in ACTIVE for j in JOBS.values()):
            raise AppError("Ten plik jest jeszcze w pobieraniu. Poczekaj, aż się skończy, albo je anuluj.")
    gone, errors = [], []
    for path in paths:
        try:
            if biblioteka.usun(path):
                gone.append(path)
            else:
                errors.append(f"{Path(path).name}: nie widzę tego pliku")
        except OSError as e:
            errors.append(f"{Path(path).name}: {explain(e)}. Zamknij odtwarzacz i spróbuj ponownie")
    for j in list(JOBS.values()):
        if j["path"] in gone and j["status"] not in ACTIVE:
            forget(j)
    data = load_config()["jellyfin"]

    def tell():
        try:
            for path in gone:
                if "przegląda" in jellyfin.odswiez(data, path, "Deleted"):
                    break       # serwer sprawdza juz calosc
        except Exception as e:
            print("Jellyfin:", explain(e))
    if gone and data.get("url"):
        threading.Thread(target=tell, daemon=True).start()
    return {"gone": gone, "errors": errors}


def cleanup(body=None):
    """Co jest juz obejrzane w Jellyfin i mozna to usunac. Niczego nie usuwa, robi to dopiero library_delete po potwierdzeniu."""
    body = body or {}
    if "keep" in body:      # lista sciezek albo null = proponuj znowu wszystko
        biblioteka.zostaw(None if body["keep"] is None else [str(x) for x in body["keep"]])
    if body.get("user"):
        with LOCK:
            cfg = load_config()
            if cfg["jellyfin"].get("url"):
                cfg["jellyfin"]["konto"] = str(body["user"])
                save_config(cfg)
        historia.zapomnij()
        obejrzane.ponow()
    data = load_config()["jellyfin"]
    out = {"linked": bool(data.get("url")), "users": [], "user": "", "items": [], "kept": 0, "error": ""}
    if not out["linked"]:
        return out
    try:
        out["users"] = jellyfin.konta(data)
        ids = [u["id"] for u in out["users"]]
        out["user"] = data.get("konto") if data.get("konto") in ids else ids[0] if len(ids) == 1 else ""      # przy kilku kontach nie zgadujemy
        if out["user"]:
            out.update(biblioteka.do_usuniecia(jellyfin.obejrzane(data, out["user"], biblioteka.do_sprawdzenia())))
    except jellyfin.BladJellyfin as e:
        out["error"] = str(e)
    return out


def library_folders(body=None):
    if body:
        folder = check_folder(body.get("folder")) if body.get("add") else str(body.get("folder"))
        with LOCK:
            cfg = load_config()
            if not body.get("add") and folder in cfg.get("old_dirs", []):
                cfg["old_dirs"].remove(folder)
                save_config(cfg)
        biblioteka.zmien_folder(folder, bool(body.get("add")))
        biblioteka.odswiez(library_dirs, wymus=True)
    cfg = load_config()
    now = [cfg[k] for k in DIRS.values()]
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
            batches = json.loads(json.dumps(BATCHES))
        try:
            if not jobs and not batches:
                QUEUE_FILE.unlink(missing_ok=True)
                return
            QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)
            tmp = QUEUE_FILE.with_suffix(".tmp")
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
                f.write(base64.b64encode(seal(json.dumps({"jobs": jobs, "batches": batches}).encode(), True)).decode())
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, QUEUE_FILE)
        except (OSError, ValueError, AttributeError) as e:
            print("Nie udało się zapisać kolejki:", explain(e))


def restore_queue():
    """Po uruchomieniu wznawia to, co przerwalo zamkniecie aplikacji albo komputera."""
    try:
        saved = json.loads(seal(base64.b64decode(QUEUE_FILE.read_text()), False))
        jobs, batches = (saved, []) if isinstance(saved, list) else (saved["jobs"], saved["batches"])      # lista = starsza wersja
    except FileNotFoundError:
        jobs, batches = [], []
    except (OSError, ValueError, AttributeError) as e:
        print("Nie udało się odczytać kolejki:", explain(e))
        try:        # zostawiamy kopie, zeby nowa kolejka jej nie nadpisala
            os.replace(QUEUE_FILE, QUEUE_FILE.with_suffix(".uszkodzona"))
        except OSError:
            pass
        jobs, batches = [], []
    cfg = load_config()
    with LOCK:
        BATCHES.extend({**b, "next": 0} for b in batches)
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
def get_json(url, timeout=25, name=""):
    """name: czyja to odpowiedz, do pomiarow w „Wydajnosci”."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with wydajnosc.siec(name or ("Cinemeta" if url.startswith(CINEMETA) else "Inne")), urllib.request.urlopen(req, timeout=timeout) as r:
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


def search_anime(text):
    """Tytul po angielsku, japonsku albo w romaji. Kazdy wynik sam mowi, czy to film, czy serial."""
    try:
        return wyszukiwarka.szukaj_anime(text, biblioteka.z_cinemeta)
    except anime.BladAnime as e:
        raise AppError(str(e))


def search_all(text):
    try:
        return wyszukiwarka.szukaj_wszedzie(text, biblioteka.z_cinemeta)
    except anime.BladAnime as e:
        raise AppError(str(e))


def anime_episodes(sid):
    try:
        d = anime.opis(sid)
    except anime.BladAnime as e:
        raise AppError(str(e))
    more = anime.szczegoly(sid) if d else {}
    if d and d["name"]:
        NAMES[sid] = d["name"], d["year"]
    return [{"id": f"{sid}:{ep}", "season": s, "episode": ep, "runtime": minutes(d["runtime"]), "released": day, "at": day,
             "name": name, "overview": "", "thumb": "", **more.get(ep, {})}
            for s, ep, name, day in (d or {}).get("episodes", [])]


def more_seasons(sid):
    """Sezony anime, ktorych nie ma jeszcze Cinemeta. Zrodla nadal szukamy po ich wlasnym numerze."""
    out = []
    for vid, season, offset in anime.dodatkowe(sid):
        try:
            out += [{**e, "season": season, "episode": e["episode"] + offset} for e in anime_episodes(vid)]
        except AppError as e:
            print("Dodatkowy sezon:", e)
    return out


def anime_season(part, year):
    """Premiery anime z jednego sezonu dla ekranu „Seriale”"""
    try:
        anime.mapa()
    except anime.BladAnime:
        pass        # bez listy numerow widac premiery, tylko bez oznaczenia obserwowanych
    try:
        return [{**{k: m[k] for k in ("anilist", "kind", "name", "native", "poster", "genres", "rating", "popularity", "format", "episodes",
                                      "duration", "at", "date", "sequel", "next")}, "ids": anime.numery(m["anilist"])} for m in anime.sezon(part, year)]
    except (anime.BladAnime, ValueError) as e:
        raise AppError(str(e))


def anime_title(nr):
    try:
        m = anime.po_anilist(nr, biblioteka.z_cinemeta)
    except anime.BladAnime as e:
        raise AppError(str(e))
    if not m:
        raise AppError("Dodatki ze źródłami nie znają jeszcze tego anime. Spróbuj ponownie bliżej premiery.")
    return m


NAMES = {}      # numer serialu -> (nazwa, rok) z katalogu
anime.katalog_nazwa = lambda vid: (biblioteka.nazwa(vid) or NAMES.get(vid) or ("",))[0]


def episodes(sid):
    return sorted(own_episodes(sid) + more_seasons(sid), key=lambda v: (v["season"] == 0, v["season"], v["episode"]))


def dated_episodes(sid):
    """Z dokladnymi godzinami premier. To dodatkowe zapytania, wiec tylko dla obserwowanych."""
    return kalendarz.uscisl(sid, episodes(sid))


def own_episodes(sid):
    if anime.KITSU.fullmatch(sid):
        return anime_episodes(sid)
    meta = get_json(f"{CINEMETA}/meta/series/{q(sid)}.json").get("meta") or {}
    if meta.get("name"):
        NAMES[sid] = str(meta["name"]), str(meta.get("releaseInfo") or meta.get("year") or "")
    m = re.search(r"\d+", str(meta.get("runtime") or ""))
    runtime = int(m.group(0)) if m else 0
    out = []
    for v in meta.get("videos") or []:
        ep = v.get("episode", v.get("number"))
        if v.get("season") is None or ep is None:
            continue
        out.append({"id": v["id"], "season": v["season"], "episode": ep, "runtime": runtime,
                    "released": str(v.get("released") or v.get("firstAired") or "")[:10],
                    "at": v.get("released") or v.get("firstAired") or "",
                    "name": v.get("name") or v.get("title") or f"Odcinek {ep}",
                    "overview": str(v.get("overview") or v.get("description") or "").strip(), "thumb": str(v.get("thumbnail") or "")})
    return out


def polish_overviews(sid, season):
    """Polskie opisy odcinkow z TMDB. To dodatek, wiec przy kazdym klopocie zostaja angielskie."""
    key = load_config()["tmdb"].get("klucz", "")
    if not key or not biblioteka.IMDB.fullmatch(sid):
        return []
    try:
        return tmdb.odcinki(key, sid, season)
    except tmdb.BladTMDB:
        return []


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
        raise AppError("To link do watchlisty. Wklej go w Ustawieniach, w „Watchlista”.")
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
        metas = get_json(f"{base}/catalog/movie/{q(link['catalog'])}{skip}.json", 60, "Letterboxd (Stremboxd)").get("metas") or []
        new = {}
        for m in metas:
            if re.fullmatch(r"tt\d+", str(m.get("id"))) and m["id"] not in films:
                new[m["id"]] = {"id": m["id"], "kind": "series" if m.get("type") == "series" else "movie",
                                "name": str(m.get("name") or "?"), "year": str(m.get("year") or m.get("releaseInfo") or ""),
                                "poster": str(m.get("poster") or ""), "runtime": minutes(m.get("runtime")), "lb": rekomendacje.srednia(m.get("poster")),
                                "genres": [str(g) for g in m.get("genres") or []], "director": [str(d) for d in m.get("director") or []]}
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


ANIME_LOCK = threading.Lock()
ANIME = {"films": [], "now": [], "time": 0.0, "error": ""}


def anime_list(cfg, refresh):
    """Lista z AniList. Gdy baza milczy, zostaje poprzednia."""
    if not cfg["anime"]:
        return [], [], ""
    name, acc = cfg["anime"]["anilist"], cfg["postep"]
    token = acc.get("anilist_token", "") if name.lower() == acc.get("anilist_nazwa", "").lower() else ""      # wlasny profil moze byc prywatny
    with ANIME_LOCK:
        if refresh or time.time() - ANIME["time"] > WATCH_FRESH:
            try:
                films, now = anime.lista(name, biblioteka.z_cinemeta, token)
                ANIME.update(films=films, now=now, error="")
            except Exception as e:
                ANIME["error"] = explain(e)
            ANIME["time"] = time.time()
        return ANIME["films"], ANIME["now"], ANIME["error"]


def save_anime(body):
    """Pusta nazwa = odlacz. Zapisujemy dopiero, gdy lista dala sie wczytac."""
    name, acc = str(body.get("anilist") or "").strip(), load_config()["postep"]
    token = acc.get("anilist_token", "") if name.lower() == acc.get("anilist_nazwa", "").lower() else ""
    try:
        films, now = anime.lista(name, biblioteka.z_cinemeta, token) if name else ([], [])
    except anime.BladAnime as e:
        raise AppError(str(e))
    with LOCK:
        cfg = load_config()
        cfg["anime"] = {"anilist": name} if name else {}
        save_config(cfg)
    with ANIME_LOCK:
        ANIME.update(films=films, now=now, time=time.time(), error="")
    return {"count": len(films)}


def watching_now(x, busy):
    """Pozycja z „Oglądane” -> to samo z nastepnym odcinkiem: gdzie jest w katalogu, czy juz wyszedl i czy jest pobrany."""
    n = x["progress"] + 1
    out = {**{k: x[k] for k in ("id", "kind", "name", "year", "poster", "progress", "total", "aired", "season", "next_at", "show")}, "next": None, "state": ""}
    if x["kind"] != "series" or x["total"] and n > x["total"]:
        return out
    eps, today = postep.z_katalogu(x["id"], episodes), time.strftime("%Y-%m-%d")
    ep = next((e for e in eps if (e["season"], e["episode"]) == (x["season"], x["offset"] + n)), None)
    if not ep:      # dluga seria: AniList liczy odcinki od poczatku, a katalog dzieli je na sezony
        done = [e for e in eps if e["season"] and e["released"] and e["released"] <= today]
        ep = done[n - 1] if x["aired"] and len(done) == x["aired"] and n <= len(done) else None
    if not ep or (n > x["aired"] if x["aired"] else not ep["released"] or ep["released"] > today):
        return out
    show = {"id": x["id"], "name": x["show"], "year": x["year"]}
    key = (ep["season"], ep["episode"])
    out["state"] = ("disk" if biblioteka.ma({"kind": "series", "id": x["id"], "season": key[0], "episode": key[1]}) else
                    "jellyfin" if key in owned_episodes(show, [ep]) else "busy" if (x["id"], *key) in busy else "")
    out["next"] = {"id": ep["id"], "sid": x["id"], "name": x["show"], "year": x["year"], "poster": x["poster"], "season": key[0], "episode": key[1],
                   "title": ep["name"], "runtime": ep["runtime"]}
    return out


def watchlist(refresh=False):
    if refresh:
        jellyfin.zapomnij()
    cfg = load_config()
    link, folder = cfg["watchlista"], cfg["movie_dir"]
    linked = bool(link.get("url"))
    films, error = [], ""
    with WATCH_LOCK:
        if linked and (refresh or time.time() - WATCH["time"] > WATCH_FRESH):
            try:
                WATCH.update(films=fetch_watchlist(link), time=time.time(), error="")
            except Exception as e:      # zostaje poprzednia lista
                WATCH["error"] = explain(e)
        if linked:
            films, error = WATCH["films"], WATCH["error"]
    more, now, anime_error = anime_list(cfg, refresh)
    merged = {}     # tytul z obu list to jedna pozycja, widoczna w obu zakladkach
    for name, source in (("anilist", more), ("letterboxd", films)):
        for f in source:
            merged[f["id"]] = {**f, **merged.get(f["id"], {}), "lists": [*merged.get(f["id"], {}).get("lists", []), name]}
    films = list(merged.values())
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
    busy = active_episodes()
    with ThreadPoolExecutor(8) as ex:
        now = list(ex.map(lambda x: watching_now(x, busy), now))
    return {"films": out, "now": now, "lists": {"anilist": {"linked": bool(cfg["anime"]), "error": anime_error},
                                    "letterboxd": {"linked": linked, "error": error}}}


# ---------- obejrzane anime (postep.py) ----------
postep.otworz(CONFIG.with_name("postep.json"))
SYNC_EVERY = int(os.environ.get("PICKER_POSTEP_CO", "900"))
SYNC_LOCK = threading.Lock()
SYNC = {"busy": False, "last": 0.0, "error": "", "wrote": []}      # wrote = ostatnio zapisane, najnowsze pierwsze


def sync_account(changes, remove=()):
    with LOCK:
        cfg = load_config()
        cfg["postep"] = {k: v for k, v in {**cfg["postep"], **changes}.items() if k not in remove}
        save_config(cfg)
        return cfg["postep"]


def jellyfin_user(data):
    """Konto wybrane w bibliotece albo jedyne na serwerze. Przy kilku nie zgadujemy."""
    ids = [u["id"] for u in jellyfin.konta(data)]
    if data.get("konto") in ids:
        return data["konto"]
    if len(ids) != 1:
        raise jellyfin.BladJellyfin("W Jellyfin jest kilka kont. Wybierz swoje na ekranie Biblioteka.")
    return ids[0]


def sync_plan():
    """-> (co zapisac na AniList, bledy). Klopot z jednym zrodlem nie zatrzymuje drugiego."""
    cfg = load_config()
    acc, seen, errors, todo = cfg["postep"], [], [], []
    if cfg["jellyfin"].get("url"):
        try:
            seen += jellyfin.widziane(cfg["jellyfin"], jellyfin_user(cfg["jellyfin"]))
        except jellyfin.BladJellyfin as e:
            errors.append(str(e))
    if acc.get("stremio_klucz"):
        try:
            seen += postep.ze_stremio(acc["stremio_klucz"], episodes)
        except anime.BladAnime as e:
            errors.append(str(e))
    marks = postep.na_postep(seen, episodes) if seen else {}
    if acc.get("anilist_token"):
        try:
            todo = postep.plan(acc["anilist_nazwa"], marks, postep.stan_anilist(acc["anilist_token"]))
        except anime.BladAnime as e:
            errors.append(str(e))
    return todo, errors


def sync_ready(cfg):
    acc = cfg["postep"]
    return bool(acc.get("anilist_token") and (cfg["jellyfin"].get("url") or acc.get("stremio_klucz")))


def sync_run():
    """Zapisuje nowe odcinki. Dziala tylko po wlaczeniu przez uzytkownika."""
    if not SYNC_LOCK.acquire(blocking=False):
        return
    SYNC["busy"] = True
    try:
        todo, errors = sync_plan()
        for x in todo:
            acc = load_config()["postep"]
            if not acc.get("wlaczone") or not acc.get("anilist_token"):
                break
            try:
                postep.zapisz_anilist(acc["anilist_token"], postep.WPISY[x["id"]][1], x["to"], x["status"])
                postep.zapamietaj(x["key"], x["to"])
            except anime.BladAnime as e:
                errors.append(str(e))
                break
            SYNC["wrote"] = [x, *SYNC["wrote"]][:30]
            ANIME["time"] = 0.0         # „Ogladane” ma pokazac nowy postep
            time.sleep(postep.PRZERWA)
        SYNC["error"] = " ".join(dict.fromkeys(errors))
    except Exception as e:
        SYNC["error"] = explain(e)
    finally:
        SYNC.update(busy=False, last=time.time())
        SYNC_LOCK.release()


def watch_progress():
    while not UPDATE["restart"]:
        try:
            cfg = load_config()
            if cfg["postep"].get("wlaczone") and sync_ready(cfg) and not 0 <= time.time() - SYNC["last"] < SYNC_EVERY:
                sync_run()
        except Exception as e:
            print("Obejrzane anime:", explain(e))
        time.sleep(min(30, SYNC_EVERY))


# ---------- obejrzane w odtwarzaczu (obejrzane.py) ----------
obejrzane.otworz(CONFIG.with_name("obejrzane.json"))


def watched_targets(cfg):
    """-> {serwis: funkcja, ktora zapisuje tam jedna pozycje}. Tylko polaczone konta."""
    acc, data, out = cfg["postep"], cfg["jellyfin"], {}
    if not acc.get("z_kinomatu", True):
        return out
    if acc.get("anilist_token"):
        out["AniList"] = lambda x: watched_anilist(acc, x)
    if data.get("url"):
        out["Jellyfin"] = lambda x: jellyfin.zaznacz(data, jellyfin_user(data), {**x, "title": x["name"], "miejsca": [(x["season"], x["episode"]), x["file"]]})
    if acc.get("stremio_klucz"):
        out["Stremio"] = lambda x: postep.zapisz_stremio(acc["stremio_klucz"], x, own_episodes)
    return out


def watched_anilist(acc, x):
    if not x["id"] or not (x["id"].startswith("kitsu:") or any(v[0] == x["id"] for v in anime.mapa().values())):
        return False
    if x["kind"] == "series" and not postep.z_katalogu(x["id"], episodes):
        raise AppError("Katalog odcinków nie odpowiada. Spróbuję później.")
    with SYNC_LOCK:
        marks = postep.na_postep([(x["kind"], x["id"], s, e) for s, e in x.get("razem") or [(x["season"], x["episode"])]], episodes)
        todo = postep.plan(acc["anilist_nazwa"], marks, postep.stan_anilist(acc["anilist_token"]), swieze=True) if marks else []
        for t in todo:
            postep.zapisz_anilist(acc["anilist_token"], postep.WPISY[t["id"]][1], t["to"], t["status"])
            postep.zapamietaj(t["key"], max(t["to"], postep.ZAPISANE.get(t["key"], 0)))
            ANIME["time"] = 0.0
            time.sleep(postep.PRZERWA)
    return bool(todo)


def watched_here(path):
    """Odtwarzacz (takze ten na telewizorze) doszedl do konca. Sam zapis dzieje sie w tle."""
    try:
        name, targets = odtwarzacz.nazwa(path), watched_targets(load_config())
        with biblioteka.LOCK:
            w = dict(biblioteka.DANE["pliki"].get(path) or {})
        if name and w:
            obejrzane.dodaj({**{k: name[k] for k in ("path", "kind", "id", "name", "season", "episode")}, "year": w["year"],
                             "file": (w["season"], w["episode"])}, list(targets))
    except Exception as e:      # ogladania nie moze to zatrzymac
        print("Obejrzane:", explain(e))


odtwarzacz.po_obejrzeniu = watched_here


def mark_watched(paths, on, when=None):
    """Reczne „obejrzane” z Biblioteki albo z telewizora. Idzie na te same konta co obejrzane w odtwarzaczu, a cofniecie
    na wszystkie oprocz AniList, bo tam postepu nigdy nie zmniejszamy."""
    names, targets, titles, at = odtwarzacz.oznacz(paths, on, when), watched_targets(load_config()), {}, when or time.time()
    for n in names:
        with biblioteka.LOCK:
            w = dict(biblioteka.DANE["pliki"].get(n["path"]) or {})
        eps = titles.setdefault(n["key"], {})
        if w and (n["season"], n["episode"]) not in eps:        # drugi plik z tym samym odcinkiem nic juz nie wnosi
            eps[n["season"], n["episode"]] = {**{k: n[k] for k in ("path", "kind", "id", "name", "season", "episode")}, "year": w["year"],
                                              "file": (w["season"], w["episode"]), "at": at, **({} if on else {"cofnij": True})}
        if not on:
            podsumowanie.cofnij(n)
    others = [t for t in targets if t != "AniList"]
    for eps in titles.values():
        for x in eps.values():
            obejrzane.dodaj(x, others)
        last = list(eps.values())[-1] if eps else None
        if last and not on:
            obejrzane.zapomnij_razem(last["id"], set(eps))
            historia.cofnij(last["kind"], last["id"], eps)
        elif last and "AniList" in targets:     # jedno zapytanie na caly sezon, bo AniList przyjmuje ich malo
            obejrzane.dodaj({**last, "path": "anilist|" + last["path"], "razem": list(eps)}, ["AniList"])


dekoder.oznacz = mark_watched


def watch_watched():
    while not UPDATE["restart"]:
        obejrzane.RUCH.wait(30)
        obejrzane.RUCH.clear()
        try:
            if obejrzane.DANE["kolejka"] and obejrzane.przetworz(watched_targets(load_config()), explain):
                historia.STAN["czas"] = 0.0     # „Historia” ma to pokazac przy nastepnym wejsciu
        except Exception as e:
            print("Obejrzane:", explain(e))


def sync_state():
    cfg = load_config()
    acc = cfg["postep"]
    return {"anilist": acc.get("anilist_nazwa", ""), "stremio": acc.get("stremio_nazwa", ""),
            "jellyfin": bool(cfg["jellyfin"].get("url")),
            "on": bool(acc.get("wlaczone")), "ready": sync_ready(cfg),
            "here": {"on": bool(acc.get("z_kinomatu", True)), "where": list(watched_targets(cfg)), **obejrzane.stan()},
            "busy": SYNC["busy"], "last": SYNC["last"], "error": SYNC["error"],
            "wrote": [{k: x[k] for k in ("title", "from", "to")} for x in SYNC["wrote"]]}


def sync_action(body):
    do = str(body.get("do") or "")
    try:
        if do == "anilist":
            token = re.sub(r"\s+", "", str(body.get("token") or ""))
            if not re.fullmatch(r"[\w-]+\.[\w-]+\.[\w-]+", token, re.ASCII):
                raise AppError("To nie wygląda na kod z AniList. Skopiuj cały długi tekst ze strony po zalogowaniu.")
            name = postep.konto_anilist(token)["name"]
            sync_account({"anilist_token": token, "anilist_nazwa": name})
            with LOCK:
                cfg = load_config()
                if not cfg["anime"]:        # to samo konto pokazujemy od razu na watchliscie
                    cfg["anime"] = {"anilist": name}
                    save_config(cfg)
            ANIME["time"] = 0.0
        elif do == "stremio":
            email, password = str(body.get("email") or "").strip(), str(body.get("password") or "")
            if not email or not password:
                raise AppError("Wpisz e-mail i hasło do Stremio.")
            sync_account({"stremio_klucz": postep.zaloguj_stremio(email, password), "stremio_nazwa": email})
            historia.zapomnij()
        elif do == "out" and body.get("service") in ("anilist", "stremio"):
            s = body["service"]
            sync_account({}, [k for k in load_config()["postep"] if k.startswith(s + "_")])
            historia.zapomnij()
        elif do == "preview":
            todo, errors = sync_plan()
            return {"items": [{k: x[k] for k in ("title", "from", "to")} for x in todo], "error": " ".join(errors)}
        elif do in ("on", "off"):
            if do == "on" and not sync_ready(load_config()):
                raise AppError("Najpierw zaloguj się do AniList i podłącz Jellyfin albo Stremio.")
            sync_account({"wlaczone": do == "on"})
            if do == "on":
                threading.Thread(target=sync_run, daemon=True).start()
        elif do == "here":
            sync_account({"z_kinomatu": bool(body.get("on"))})
            if not body.get("on"):
                obejrzane.wyczysc()
        else:
            raise AppError("Nieznana operacja")
        obejrzane.ponow()
    except (anime.BladAnime, jellyfin.BladJellyfin) as e:
        raise AppError(str(e))
    return sync_state()


# ---------- historia ogladania (historia.py) ----------
def watch_history(refresh=False):
    cfg = load_config()
    data, key, sources = cfg["jellyfin"], cfg["postep"].get("stremio_klucz"), {}
    if data.get("url"):
        def from_jellyfin():
            user = jellyfin_user(data)
            podsumowanie.z_jellyfina(data, user)
            return historia.z_jellyfin(data, user)
        sources["Jellyfin"] = from_jellyfin
    if key:
        def from_stremio():
            items = historia.ze_stremio(key, episodes, podsumowanie.ze_stremio(cfg["postep"].get("stremio_nazwa", "").lower()))
            podsumowanie.zapisz()
            return items
        sources["Stremio"] = from_stremio
    historia.odswiez(sources, refresh)
    return {**historia.spis(), "linked": list(sources)}


# ---------- podsumowanie roku (podsumowanie.py) ----------
podsumowanie.otworz(CONFIG.with_name("podsumowanie.json"))
odtwarzacz.PO_OBEJRZENIU.append(podsumowanie.z_kinomatu)


def year_backfill():
    """Obejrzane w odtwarzaczu, zanim powstal dziennik."""
    for path, p in list(odtwarzacz.DANE["pozycje"].items()):
        if p.get("done"):
            podsumowanie.z_kinomatu(odtwarzacz.nazwa(path), p.get("dur") or 0, p.get("at") or 0, zapis=False)
    podsumowanie.zapisz()


def year_summary(year, bulk):
    cfg = load_config()
    linked = watch_history()["linked"]
    acc, name = cfg["postep"], cfg["anime"].get("anilist") or cfg["postep"].get("anilist_nazwa", "")
    podsumowanie.odswiez_anilist(name, acc.get("anilist_token", "") if name.lower() == acc.get("anilist_nazwa", "").lower() else "")
    accounts = {"Kinomat"}
    if "Stremio" in linked:
        accounts.add("Stremio:" + acc.get("stremio_nazwa", "").lower())
    if "Jellyfin" in linked:        # wylaczony serwer nie zabiera tego, co juz zapisano
        saved = {a for w in list(podsumowanie.DZIENNIK["obejrzane"].values()) for a in list(w["kto"]) if a.startswith("Jellyfin:")}
        user = cfg["jellyfin"].get("konto")
        if not user:
            try:
                user = jellyfin_user(cfg["jellyfin"])
            except jellyfin.BladJellyfin:
                user = next(iter(saved))[9:] if len(saved) == 1 else ""
        accounts.add("Jellyfin:" + user)
    if name:
        accounts.add("AniList:" + name)
    return {**podsumowanie.policz(accounts, year, bulk), "linked": linked + (["AniList"] if name else [])}


# ---------- rekomendacje (rekomendacje.py) ----------
rekomendacje.otworz(CONFIG.with_name("rekomendacje.json"))


def is_anime(x):
    return "Anime" in x["genres"] or x["id"].startswith("kitsu:") or x["id"] in kanon.BAZA["anime"]


def title_pool(section, source):
    """-> (tytuly do zaproponowania, obejrzane tytuly z biblioteki). section: film, serial albo anime.

    Ten sam tytul z biblioteki, watchlisty i bazy to jedna pozycja. Rozpoczety serial tez liczy sie jako obejrzany."""
    ours = lambda x: is_anime(x) if section == "anime" else x["kind"] == "movie" if section == "film" else x["kind"] == "series" and not is_anime(x)
    wall = [f for f in watchlist()["films"] if ours({"genres": [], **f}) or section == "anime" and "anilist" in f["lists"]]
    if section == "serial":
        wall = [f for f in wall if "anilist" not in f["lists"]]
    wanted = {f["id"] for f in wall}
    seen = {x["id"] for x in watch_history()["items"] if x["id"]} | set(rekomendacje.DANE["gust"]["obejrzane"]) | {f["id"] for f in wall if f.get("watching")}
    out, watched = {}, []
    for f in biblioteka.do_rekomendacji():
        if not ours(f):
            continue
        spots = [(p, odtwarzacz.pozycja(p)) for p, *_ in f.pop("files") if os.path.exists(p)]
        f["region"] = rekomendacje.region(f.pop("country"))
        if f["id"] in seen or any(w["done"] for _, w in spots):
            watched.append(rekomendacje.uzupelnij(f))
            seen.add(f["id"])
        elif spots:
            out[f["id"] or f["key"]] = {**f, "local": True, "path": spots[0][0], "pos": spots[0][1]["pos"]}
    local, only = set(out), {"czan": rekomendacje.z_4chana, "ebert": rekomendacje.z_eberta}
    if source != "biblioteka":
        if source != "wszystko":
            out = {}
        for f in wall if source not in ("odkrycia", *only) else ():
            if f["state"] != "have" and f["id"] not in seen | local:
                out[f["id"]] = {"rating": "", **{k: f[k] for k in ("id", "kind", "name", "year", "poster", "state")}, "key": f["id"], "minutes": f["runtime"],
                                **{k: f[k] for k in ("genres", "director", "lb", "rating", "seasons", "episodes") if k in f}}
        if source != "watchlista":
            busy = {j["info"].get("id") for j in list(JOBS.values()) if j["status"] in ACTIVE}
            for f in rekomendacje.odkrycia(section, is_anime):
                if f["id"] not in seen | local and (source not in only or only[source](f["id"])):
                    out.setdefault(f["id"], {**f, "state": "busy" if f["id"] in busy else ""})
    films = [{"local": False, "state": "", "path": "", "pos": 0, "lb": 0, **rekomendacje.uzupelnij(f), "wanted": f["id"] in wanted} for f in out.values()]
    for f in films:
        f["by"] = "AniList" if f["id"] in kanon.BAZA["anime"] and not f["local"] or "Anime" in f["genres"] else "IMDb"
    return films, watched


def ask_letterboxd(ids):
    url = load_config()["watchlista"].get("url") or ""
    rekomendacje.odswiez(url[:-len("/manifest.json")], ids, lambda u: get_json(u, 12, "Letterboxd (Stremboxd)"))


def match_titles(films=()):
    rekomendacje.rozpoznaj(biblioteka.szukaj_numeru, biblioteka.z_cinemeta,
                           {f["id"]: f["kind"] for f in films if not f["region"] and biblioteka.IMDB.fullmatch(f["id"])})


SECTIONS = ("film", "serial", "anime", "manga")
CATALOG_WAIT = float(os.environ.get("PICKER_KATALOG", "20"))


# ---------- mangi w rekomendacjach: baza mangi_baza.py, serie z dysku i lista z AniList ----------
MANGA_ABOUT = {}        # numer AniList -> opis


def manga_pool(source):
    """-> (tytuly do zaproponowania, wpisy z AniList, blad). Zaczete, przeczytane i porzucone odpadaja."""
    token, name, _ = manga_account()
    mine, disk, error = {}, manga.na_dysku(), ""
    if name:
        try:
            mine = manga.listy(token, name)
        except anime.BladAnime as e:
            error = str(e)
    out, base = [], kanon.BAZA["manga"]
    extra = {f"anilist:{n}": {"name": m["title"], "poster": m["cover"], "chapters": m["chapters"] or 0} for n, m in mine.items()}
    extra.update({f"anilist:{n}": {"name": d["name"]} for n, d in disk.items() if f"anilist:{n}" not in extra})
    blank = {"kind": "manga", "year": "", "director": [], "genres": [], "rating": "", "region": "", "oneshot": False, "volumes": 0, "chapters": 0,
             "status": "?", "tags": [], "poster": "", "lists": {}}
    for vid, m in {**{k: {**blank, "id": k, **v} for k, v in extra.items()}, **base}.items():
        entry, files = mine.get(int(vid[8:])), disk.get(int(vid[8:]))
        if entry and entry["status"] != "PLANNING" or files and files["done"] >= files["count"]:
            continue
        local, wanted = bool(files), bool(entry)
        if source == "wszystko" or (local if source == "biblioteka" else wanted and not local if source == "watchlista" else not local and vid in base):
            out.append({**m, "key": vid, "local": local, "wanted": wanted, "folder": files["name"] if files else "", "by": "AniList"})
    return out, mine, error


def recommend_manga(source):
    films, mine, error = manga_pool(source)
    ranked = rekomendacje.ocen(films, [], premiery.profil("manga", []))
    return {"items": [{k: v for k, v in f.items() if k not in ("director", "lists")} for f in ranked], "linked": bool(manga_account()[1]), "error": error, "watched": len(mine)}


def persuade_manga(key):
    films, mine, _ = manga_pool("wszystko")
    m = next((f for f in films if f["key"] == key), None)
    if not m:
        raise AppError("Tego tytułu nie ma już na liście.")
    nr = int(key[8:])
    if nr not in MANGA_ABOUT:
        try:
            MANGA_ABOUT[nr] = anime.pytaj("query($n: Int) { Media(id: $n, type: MANGA) { description(asHtml: false) bannerImage coverImage { extraLarge } } }",
                                          n=nr).get("Media") or {}
        except anime.BladAnime:     # zostaje to, co jest w bazie
            pass
    more, known = MANGA_ABOUT.get(nr, {}), {}
    for n, x in sorted(mine.items(), key=lambda x: x[1]["score"]):
        if x["score"] >= 70:
            for author in kanon.BAZA["manga"].get(f"anilist:{n}", {}).get("director", ()):
                known[rekomendacje.osoba(author)] = (x["title"], x["score"] / 10)
    return {**m, **rekomendacje.powody_mangi(m, premiery.profil("manga", []), known), "cast": [], "description": anime.czysty_opis(more),
            "background": more.get("bannerImage") or "", "poster": (more.get("coverImage") or {}).get("extraLarge") or m["poster"],
            "url": f"https://anilist.co/manga/{nr}", "can_plan": bool(manga_account()[0])}


def plan_manga(key):
    """Dopisuje do planowanych na AniList. Wpisu, ktory juz tam jest, nie zmienia."""
    token, name, _ = manga_account()
    if not token:
        raise AppError("Zaloguj się do AniList w Ustawieniach, w „Obejrzane”.")
    if key not in kanon.BAZA["manga"]:
        raise AppError("Tego tytułu nie ma w bazie.")
    if int(key[8:]) not in manga.listy(token, name):
        manga.zapisz_wpis(token, int(key[8:]), status="PLANNING")
    return {}


def recommend(section, source, ids=()):
    """Lista od najlepszego. ids = o tych filmach dowiedz sie wiecej (wynik quizu), inaczej o pierwszych z listy."""
    if section not in SECTIONS:
        raise AppError("Nieznany dział rekomendacji.")
    if section == "manga":
        return recommend_manga(source)
    ask_letterboxd([])      # najpierw gust i dziennik, bo od nich zalezy, kto jest pierwszy
    films, watched = title_pool(section, source)
    match_titles(films)
    ranked = rekomendacje.ocen(films, watched)
    # Jellyfina pytamy tylko o to, co moze zaraz trafic na ekran
    near = [f for f in ranked if (f["id"] in ids if ids else True) and not f["local"]][:60]
    have = set(in_library([{"key": f["key"], "kind": f["kind"], "id": f["id"], "title": f["name"], "year": f["year"]} for f in near])["have"])
    ranked = [f for f in ranked if f["key"] not in have]
    if section == "film":
        ask_letterboxd(ids or [f["id"] for f in ranked if not f["skipped"]][:rekomendacje.NARAZ])
        ranked = rekomendacje.ocen([f for f in films if f["key"] not in have], watched)
    return {"items": [{k: v for k, v in f.items() if k not in ("director", "path", "added")} for f in ranked],
            "linked": bool(load_config()["watchlista"].get("url") or load_config()["anime"]), "error": rekomendacje.STAN["blad"], "watched": len(watched)}


def persuade(section, key):
    if section == "manga":
        return persuade_manga(key)
    films, watched = title_pool(section, "wszystko")
    film = next((f for f in films if key in (f["key"], f["id"])), None)
    if not film:
        raise AppError("Tego tytułu nie ma już na liście.")
    if film["kind"] == "movie":
        ask_letterboxd([film["id"]])
    more = biblioteka.pozycja(film["key"]) if film["local"] else None
    if not more and film["id"]:
        try:
            more = biblioteka.pobierz_opis(film["kind"], film["id"])
            tmdb_key = load_config()["tmdb"].get("klucz")
            if more and tmdb_key and biblioteka.IMDB.fullmatch(film["id"]):
                more["description"] = tmdb.opis(tmdb_key, film["kind"], film["id"]) or more["description"]
        except (OSError, ValueError, tmdb.BladTMDB):     # zostaje to, co juz wiadomo
            pass
    more = more or {}
    for k in ("genres", "director", "poster", "rating"):
        film[k] = film[k] or more.get(k) or film[k]
    if film["kind"] == "series":        # swiezsze niz w bazie, bo serial mogl dostac nowy sezon
        seasons, episodes = more.get("count") or biblioteka.policz(more.get("episodes"))
        film.update({k: v for k, v in (("seasons", seasons), ("episodes", episodes)) if v})
    return {**film, **rekomendacje.powody(film, watched), **{k: more.get(k, "") for k in ("description", "background")}, "cast": more.get("cast", [])[:3]}


def title_lists(body=None):
    """Listy, z ktorych biora sie propozycje. body = dodaj wklejona albo usun."""
    if body and body.get("remove"):
        rekomendacje.usun_liste(str(body["remove"]))
    elif body:
        error = rekomendacje.dodaj_liste(str(body.get("name") or ""), str(body.get("text") or ""))
        if error:
            raise AppError(error)
    match_titles()
    return {**rekomendacje.listy(), "linked": bool(load_config()["watchlista"].get("url"))}


# ---------- premiery pod gust (premiery.py) ----------
premiery.otworz(CONFIG.with_name("premiery.json"))
przegladanie.otworz(CONFIG.with_name("katalog"))
plakaty.otworz(CONFIG.with_name("plakaty"))


def collect_premieres():
    """Kolejne sezony sprawdzamy przy serialach z biblioteki, z historii i obserwowanych; anime ma sezony z AniList."""
    cfg = load_config()
    shows = {f["id"]: f for f in biblioteka.do_rekomendacji() if f["kind"] == "series" and not is_anime(f)}
    for x in watch_history()["items"]:
        if x.get("kind") == "series" and x["id"]:
            shows.setdefault(x["id"], x)
    for vid in list(obserwowane.SERIALE):
        shows.setdefault(vid, {})
    shows = [{"id": vid} for vid in shows if biblioteka.IMDB.fullmatch(vid) and not anime.to_anime(vid, ())]
    ask_letterboxd([])
    acc, name = cfg["postep"], cfg["anime"].get("anilist") or cfg["postep"].get("anilist_nazwa", "")
    premiery.zbierz(cfg["tmdb"].get("klucz", ""), shows[:80], name,
                    acc.get("anilist_token", "") if name.lower() == acc.get("anilist_nazwa", "").lower() else "")


def watch_catalog():
    """„Szukaj” ma sie otwierac od razu, wiec jego listy i plakaty czekaja na dysku."""
    time.sleep(CATALOG_WAIT)        # po starcie najpierw to, na co ktos czeka
    while not UPDATE["restart"]:
        try:
            przegladanie.na_zapas(lambda: bool(UPDATE["restart"]))
        except Exception as e:
            print("Katalog:", explain(e))
        time.sleep(3600)


def watch_premieres():
    premiery.RUCH.wait(90)      # po starcie najpierw to, na co ktos czeka
    while not UPDATE["restart"]:
        asked = premiery.RUCH.is_set()
        premiery.RUCH.clear()
        if asked or not premiery.czeka():
            try:
                collect_premieres()
            except Exception as e:
                print("Premiery:", explain(e))
        premiery.RUCH.wait(min(3600, max(60, premiery.czeka())))


def premieres(section):
    if section not in premiery.DZIALY:
        raise AppError("Nieznany dział premier.")
    if section not in premiery.DANE["zebrane"] and not premiery.STAN["proba"]:
        premiery.RUCH.set()
    waiting = premiery.STAN["trwa"] or premiery.RUCH.is_set()
    pool = "anime" if section == "manga" else section
    mine, watched = title_pool(pool, "biblioteka")
    wall = [f["id"] for f in watchlist()["films"]] if section in ("film", "serial") else []
    numbers = []
    if pool == "anime":
        ids = {f["id"] for f in [*mine, *watched]}
        numbers = [nr for nr, v in list(anime.MAPA.items()) if v[0] and v[0] in ids or v[1] and f"kitsu:{v[1]}" in ids]
    items, taste = premiery.dopasuj(section, watched, mine, wall, numbers)
    return {"items": items, "taste": taste, "busy": waiting, "error": premiery.DANE["bledy"].get(section, ""), "time": premiery.DANE["czas"].get(section, 0),
            "hidden": len(premiery.DANE["ukryte"]), "tmdb": bool(load_config()["tmdb"].get("klucz"))}


def premieres_change(body):
    if body.get("refresh"):
        premiery.RUCH.set()
    elif "hide" in body:
        premiery.ukryj(str(body["hide"]) if body["hide"] else None)
    return {}


def premiere_anime(number):
    """Numer AniList -> tytul, ktory otwiera sie jak kazdy inny."""
    m = anime.wpis(number)
    found = anime.polacz(m, biblioteka.z_cinemeta) if m else None
    if not found:
        raise AppError("Tego anime nie ma jeszcze w katalogu, więc nie da się go otworzyć. Zwykle dochodzi bliżej premiery.")
    o = found["opis"]
    return {"id": found["id"], "kind": found["kind"], "name": o["name"], "year": o["year"], "poster": o["poster"], "season": found["season"]}


# ---------- kolekcje i sagi (sagi.py) ----------
sagi.otworz(CONFIG.with_name("sagi.json"))


def saga_state(films):
    """Dopisuje, co z tych filmow jest juz na dysku, w Jellyfinie albo w kolejce."""
    cfg = load_config()
    films = list({f["id"]: f for f in films if f["id"]}.values())
    owned = set(in_library([{"key": f["id"], "kind": "movie", "id": f["id"], "title": f["name"], "year": f["year"]} for f in films if sagi.wyszedl(f)], cfg)["have"])
    busy = {j["info"].get("id") for j in list(JOBS.values()) if j["status"] in ACTIVE}

    def state(f):
        if f["id"] in busy:
            return "busy"
        if on_disk(cfg["movie_dir"], {"kind": "movie", "id": f["id"], "title": f["name"], "year": f["year"]}):
            return "disk"
        return "jellyfin" if f["id"] in owned else ""
    return {f["id"]: state(f) for f in films}


def saga_owned(s, states):
    return sum(states.get(f["id"]) in ("disk", "jellyfin") for f in s["films"] if sagi.wyszedl(f))


def saga_list():
    mine = [f["id"] for f in biblioteka.do_rekomendacji() if f["kind"] == "movie" and f["id"]]
    key = load_config()["tmdb"].get("klucz", "")
    sagi.sprawdz_wiele(key, mine)
    found = sagi.wszystkie(mine)
    states = saga_state([f for s in found for f in s["films"]])
    return {"items": [{"id": s["id"], "name": s["name"], "out": sum(map(sagi.wyszedl, s["films"])), "have": saga_owned(s, states),
                       "posters": [f["poster"] for f in s["films"] if f["poster"]][:3], "titles": " ".join(f["name"] for f in s["films"])} for s in found],
            "busy": sagi.STAN["trwa"], "error": sagi.STAN["blad"] if key else "", "tmdb": bool(key)}


def saga_show(sid, quick=False):
    """quick = samo odswiezenie tego, co juz pobrane, bez pytania sieci"""
    if not sagi.saga(sid):
        raise AppError("Nie znam takiej kolekcji.")
    error = "" if quick else sagi.odswiez(load_config()["tmdb"].get("klucz", ""), sid)
    s = sagi.saga(sid)
    states = saga_state(s["films"])
    return {**s, "error": error, "films": [{**f, "kind": "movie", "released": sagi.wyszedl(f), "state": states.get(f["id"], "")} for f in s["films"]]}


def saga_of(ids):
    """Do jakich sag naleza te filmy. O pojedynczy film spoza listy pytamy tez TMDB."""
    if len(ids) == 1 and sagi.do_sprawdzenia(ids):
        try:
            if sagi.sprawdz(load_config()["tmdb"].get("klucz", ""), ids[0]):
                sagi.zapisz()
        except (tmdb.BladTMDB, KeyError, TypeError, ValueError, AttributeError):
            pass        # to tylko dodatek do ekranu filmu
    pairs = [(i, sagi.saga(k)) for i in ids for k in sagi.dla_filmu(i)]
    states = saga_state([f for _, s in pairs for f in s["films"]]) if pairs else {}
    return [{"id": s["id"], "name": s["name"], "film": i, "nr": next(n for n, f in enumerate(s["films"], 1) if f["id"] == i),
             "total": sum(map(sagi.wyszedl, s["films"])) if sagi.wyszedl(next(f for f in s["films"] if f["id"] == i)) else len(s["films"]), "have": saga_owned(s, states)} for i, s in pairs]


# ---------- obserwowane seriale (obserwowane.py) ----------
obserwowane.otworz(CONFIG.with_name("obserwowane.json"))


def owned_episodes(show, eps):
    """Ktore z tych odcinkow sa juz na dysku albo w Jellyfin -> {(sezon, odcinek)}"""
    cfg = load_config()
    items = [{"id": show["id"], "kind": "series", "title": show["name"], "year": show["year"],
              "season": e["season"], "episode": e["episode"]} for e in eps]
    folder = home_dir({"kind": "series", "id": show["id"]}, cfg)
    series_dir(folder, items, cfg)
    have = {(e["season"], e["episode"]) for e, x in zip(eps, items) if on_disk(folder, x)}
    if cfg["jellyfin"].get("url") and items:
        try:
            owned = jellyfin.odcinki(cfg["jellyfin"], items[0])
            have |= {(e["season"], e["episode"]) for e, x in zip(eps, items) if (x["season"], x["episode"]) in owned}
        except jellyfin.BladJellyfin:
            pass
    return have


def active_episodes():
    return {(j["info"].get("id"), int(j["info"]["season"]), int(j["info"]["episode"])) for j in list(JOBS.values())
            if j["status"] in ACTIVE and j["info"].get("kind") == "series"} | {
            (b["info"]["id"], b["season"], x["episode"]) for b in list(BATCHES) for x in b["todo"]}


def followed(refresh=False):
    obserwowane.odswiez(dated_episodes, refresh)
    active = active_episodes()
    out = obserwowane.spis(owned_episodes, active)
    for x in out["items"]:
        if not x["state"] and anime.w_serialu(x["sid"], x["season"], x["episode"]) in active:       # sezon anime z wlasnym numerem
            x["state"] = "busy"
        x["why"] = AUTO_WHY.get((x["sid"], x["season"], x["episode"]), "") if x["auto"] else ""
    return out


NEW_EVERY = int(os.environ.get("PICKER_NOWE", "300"))
NEW_TRY = {}        # (serial, sezon, odcinek) -> kiedy znowu szukac zrodel


# ---------- autopobieranie: tylko seriale, przy ktorych je wlaczono ----------
AUTO_TRY = {}       # (serial, sezon, odcinek) -> kiedy znowu sprobowac
AUTO_WHY = {}       # (serial, sezon, odcinek) -> dlaczego jeszcze sie nie pobiera
AUTO_TOLD = set()   # odcinki, o ktorych bylo powiadomienie o braku miejsca
AUTO_SIZE = 5       # najwyzej tyle odcinkow serialu naraz w kolejce, gdy caly sezon wychodzi jednego dnia
AUTO_BETTER = 3 * 3600      # tak dlugo po premierze czekamy na 1080p (anime: lekkie), gdy na razie sa tylko gorsze wydania
NEW_NOW = threading.Event()


def auto_downloads():
    for show, eps, prefs in obserwowane.automatyczne():
        try:
            auto_show(show, eps, prefs)
        except Exception as e:      # klopot z jednym serialem nie zatrzymuje innych
            print("Autopobieranie:", show["name"], explain(e))
            for x in eps:
                AUTO_WHY[(show["id"], x["season"], x["episode"])] = explain(e)


def auto_show(show, eps, prefs):
    vid, now = show["id"], time.time()
    eps = [e for e in eps if AUTO_TRY.get((vid, e["season"], e["episode"]), 0) <= now]
    if not eps:
        return
    have = owned_episodes(show, eps)
    obserwowane.zalatw(vid, have)
    eps = [e for e in eps if (e["season"], e["episode"]) not in have]
    if not eps:
        return
    cfg = load_config()
    infos = [{"kind": "series", "id": vid, "title": show["name"], "year": show["year"], "season": e["season"], "episode": e["episode"]} for e in eps]
    folder = ready_dir(home_dir(infos[0], cfg))
    series_dir(folder, infos, cfg)      # sezon anime z wlasnym numerem dostaje tu numer calego serialu
    for e, info in zip(eps, infos):
        with LOCK:
            waiting = sum(j["status"] in ACTIVE and not j["path"] and j["info"].get("id") == info["id"] for j in JOBS.values())
        if waiting >= AUTO_SIZE:
            return
        key = (vid, e["season"], e["episode"])
        why, wait = auto_episode(show, e, info, folder, prefs, cfg)
        if why:
            AUTO_WHY[key], AUTO_TRY[key] = why, time.time() + wait
        else:
            AUTO_WHY.pop(key, None)
            AUTO_TRY.pop(key, None)


def auto_queued(info):
    """Odcinek dodany recznie: trwa, czeka w partii albo skonczyl sie bledem, ktory widac na ekranie „Pobieranie”."""
    key = (info["id"], int(info["season"]), int(info["episode"]))
    return key in active_episodes() or any(j["info"].get("kind") == "series" and j["status"] != "anulowane"
                                           and (j["info"].get("id"), int(j["info"]["season"]), int(j["info"]["episode"])) == key for j in JOBS.values())


def auto_episode(show, e, info, folder, prefs, cfg):
    """-> (powod, za ile sekund probowac znowu); pusty powod = odcinek jest w kolejce"""
    age, nr = time.time() - e["at"], (e["season"], e["episode"])
    wait = 1800 if age < 86400 else 6 * 3600
    if auto_queued(info):
        obserwowane.zlecone(show["id"], [nr])
        return "", 0
    r = find_streams("series", e["id"])
    found, hours = r["streams"], max(.05, (e["runtime"] or 45) / 60)
    try:
        if not found:
            return (f"dodatki nie odpowiedziały ({'; '.join(r['errors'])})", 900) if r["errors"] else (ONLY_DUB if r["dub"] else "jeszcze nie ma źródeł", wait)
        good = [s for s in found if partie.pasuje(s, prefs)]
        if not good:
            return partie.powod(found), wait
        wanted = min(partie.JAKOSC["1080p"], partie.JAKOSC.get(prefs["max"], 1))
        if age < AUTO_BETTER and max(partie.JAKOSC.get(s["quality"], 0) for s in good) < wanted:
            return "czekam na lepszą jakość", wait
        # repacki wychodza kilka godzin po fansubach, wiec bez czekania zawsze pobieralby sie ciezki plik
        if (age < AUTO_BETTER and prefs["styl"] == "stremio" and good[0]["anime"] and wanted == partie.JAKOSC["1080p"]
                and not any(s["quality"] == "1080p" and (s["repack"] or partie.lekki(s)) for s in good)):
            return "czekam na lekkie wydanie 1080p", wait
        s = partie.wybierz([(hours, found)], prefs)[0]
        space = disk_space(folder)
        if space["free"] - space["queue"] < s["bytes"]:
            text = f"za mało miejsca: potrzeba ok. {human_size(s['bytes'])}, a wolne jest {human_size(max(0, space['free'] - space['queue']))}"
            if (show["id"], *nr) not in AUTO_TOLD and powiadomienia.DOSTEPNE and cfg["notify"]:
                AUTO_TOLD.add((show["id"], *nr))
                try:
                    send_note(f"Nie pobieram: {show['name']} S{nr[0]}E{nr[1]}", text[:1].upper() + text[1:] + ". Spróbuję ponownie, gdy zwolnisz miejsce.", "seriale")
                except (OSError, subprocess.SubprocessError) as x:
                    print("Powiadomienie się nie udało:", explain(x))
            return text, 1800
        # napisy sa czescia autopobierania, wiec „Bez napisow” przy innym pobieraniu ich tu nie wylacza
        sub = (cfg["sub_mode"] if cfg["sub_mode"] in ("mkv", "srt") else "mkv") if subs_ready(cfg) else "nie"
        with LOCK:
            if auto_queued(info):       # klikniety w czasie szukania
                obserwowane.zlecone(show["id"], [nr])
                return "", 0
            if not obserwowane.czeka_na_auto(show["id"], e):        # wylaczone albo pominiety w czasie szukania
                return "", 0
            new_job(s["id"], info, folder, sub, cfg, partie.zapasowe(s, found, hours, prefs))
            obserwowane.zlecone(show["id"], [nr])
        save_queue()
        return "", 0
    finally:
        with LOCK:
            for s in found:
                STREAMS.pop(s["id"], None)


def announce():
    """Powiadamia o nowym odcinku dopiero, gdy jest co pobrac. Zaraz po premierze zrodel zwykle jeszcze nie ma."""
    obserwowane.odswiez(dated_episodes)
    ready, now, on = [], time.time(), load_config()["notify"] and powiadomienia.DOSTEPNE
    for show, eps in obserwowane.do_ogloszenia():
        if not on:      # po wlaczeniu powiadomien nie ma byc zalewu starych
            obserwowane.ogloszone(show["id"], [(e["season"], e["episode"]) for e in eps])
            continue
        # odcinek, ktory ma sie pobrac sam, dostaje to powiadomienie dopiero, gdy przez dobe sie to nie udalo
        eps = [e for e in eps if NEW_TRY.get((show["id"], e["season"], e["episode"]), 0) <= now
               and not (now - e["at"] < 86400 and obserwowane.czeka_na_auto(show["id"], e))]
        if not eps:
            continue
        active, done = active_episodes(), []
        try:
            have = owned_episodes(show, eps)
            for e in eps:
                nr = (e["season"], e["episode"])
                if nr in have or now - e["at"] > 14 * 86400:
                    done.append(nr)
                elif (show["id"], *nr) not in active:
                    if any(s["ok"] and not s["pack"] and not s["other"] and not s["sezon"] for s in find_streams("series", e["id"])["streams"]):
                        done.append(nr)
                        ready.append({**e, "name": show["name"]})
                    else:           # pierwszego dnia co pol godziny, potem rzadziej
                        NEW_TRY[(show["id"], *nr)] = now + (1800 if now - e["at"] < 86400 else 6 * 3600)
        except (AppError, OSError) as e:        # klopot z jednym serialem nie zabiera powiadomienia innym
            print("Nowe odcinki:", explain(e))
        if done:
            obserwowane.ogloszone(show["id"], done)
    if ready:
        send_note(*powiadomienia.nowe_odcinki(ready), "seriale")


def watch_episodes():
    NEW_NOW.wait(min(60, NEW_EVERY))        # po wlaczeniu komputera chwila na polaczenie z internetem
    while not UPDATE["restart"]:
        try:
            obserwowane.odswiez(dated_episodes)
            if not okno.TEST:       # to samo robi obok zwykly Kinomat, w tych samych folderach
                auto_downloads()
                announce()
        except Exception as e:
            print("Nowe odcinki:", explain(e))
        NEW_NOW.wait(NEW_EVERY)
        NEW_NOW.clear()


def follow(body):
    """on = obserwuj, auto = pobieraj nowe samo, skip = pomin te odcinki, prefs = dobor zrodel do autopobierania, inaczej przestan obserwowac"""
    prefs = partie.ustawienia(body.get("prefs") or {})
    if "id" not in body:
        obserwowane.ustaw_dobor(prefs)
        AUTO_TRY.clear()
        return {}
    vid = str(body.get("id") or "")
    if not biblioteka.NUMER.fullmatch(vid):
        raise AppError("Nieprawidłowy identyfikator.")
    if body.get("skip"):
        obserwowane.zalatw(vid, [(int(s), int(e)) for s, e in body["skip"]])
    elif not body.get("on"):
        obserwowane.usun(vid)
    elif vid not in obserwowane.SERIALE:
        eps = dated_episodes(vid)
        if not eps and not anime.KITSU.fullmatch(vid):      # zapowiedziane anime dostaje liste dopiero z data emisji
            raise AppError("Brak listy odcinków dla tego serialu.")
        obserwowane.dodaj({"id": vid, **{k: str(body.get(k) or "") for k in ("name", "year", "poster")}}, eps, owned_episodes)
    if body.get("on") and "auto" in body:
        obserwowane.ustaw_auto(vid, bool(body["auto"]), prefs)
        NEW_NOW.set()
    return followed()


# ---------- Jellyfin (jellyfin.py) ----------
def in_library(items, cfg=None):
    """Ktore filmy i seriale sa juz w bibliotece Jellyfin. Gdy serwer milczy, tylko mowimy o tym."""
    data, have = (cfg or load_config())["jellyfin"], []
    if not data.get("url"):
        return {"have": [], "error": ""}
    try:
        for x in items:
            if jellyfin.posiadane(data, x.get("kind"), x):
                have.append(x.get("key"))
        return {"have": have, "error": ""}
    except jellyfin.BladJellyfin as e:
        return {"have": have, "error": str(e)}


ASKED = {}      # „kitsu:…” -> kiedy ostatnio szukano mu miejsca w glownym tytule


def whole_show(x):
    """Jeden tytul na caly serial. Listy (AniList, historia, Jellyfin) podaja czasem tytul samego sezonu albo inny jezyk,
    a z tytulu powstaje nazwa folderu. Sezon anime z wlasnym numerem dostaje miejsce w glownym tytule."""
    sid = str(x.get("id") or "")
    if anime.KITSU.fullmatch(sid) and time.time() - ASKED.get(sid, 0) > 600:    # bez tego 2. sezon bylby osobnym serialem z S01
        ASKED[sid] = time.time()
        try:
            anime.sprawdz_serie(sid)
        except (anime.BladAnime, OSError, ValueError, TypeError, KeyError) as e:
            print("Sezon anime:", explain(e))
    if x.get("season") is not None and x.get("episode") is not None:
        x["id"], x["season"], x["episode"] = anime.w_serialu(sid, int(x["season"]), int(x["episode"]))
    name, year = biblioteka.nazwa(x.get("id")) or NAMES.get(x.get("id")) or ("", "")
    if x.get("id") != sid and not name:
        try:
            episodes(x["id"])
        except (AppError, OSError, ValueError):
            pass
        name, year = NAMES.get(x["id"], ("", ""))
    if name:
        x.update(title=name, year=year or x.get("year") or "")
    return x


def series_dir(folder, items, cfg):
    """Nowe odcinki trafiaja do folderu, w ktorym biblioteka trzyma juz ten serial."""
    for x in items:
        if x.get("kind") == "series":
            whole_show(x)
    shows = {}
    for x in items:
        x.pop("dir", None)
        if x.get("kind") == "series":
            shows.setdefault((x.get("id"), x.get("title")), []).append(x)
    for eps in shows.values():
        name = biblioteka.folder_serialu(folder, eps[0].get("id")) if eps[0].get("id") else ""
        if name and clean(name) == name:
            for x in eps:
                x["dir"] = name
            continue
        if not cfg["jellyfin"].get("url"):
            continue
        try:
            name = jellyfin.folder_serialu(cfg["jellyfin"], folder, eps[0])
        except jellyfin.BladJellyfin:
            return
        if name and clean(name) == name:
            for x in eps:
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
            if old.get("konto"):
                data["konto"] = old["konto"]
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
        ani = [x for x in {**dict.fromkeys(where["movie"] + where["series"])} if os.path.isdir(x) and "anime" in os.path.basename(os.path.normpath(x)).lower()] if data else []
        if ani:
            cfg["anime_dir"] = os.path.normpath(ani[0])
            notes.append(f"Anime zapiszę w {cfg['anime_dir']}.")
        save_config(cfg)
    jellyfin.zapomnij()
    historia.zapomnij()
    obejrzane.ponow()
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
    rekomendacje.zapomnij()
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


ANIME_KIND = {}     # numer tytulu -> czy to anime


def anime_source(kind, vid):
    """Czy zrodla sa do anime. Gdy nie da sie tego sprawdzic, zostaja wszystkie."""
    title = ":".join(vid.split(":")[:2]) if vid.startswith("kitsu:") else vid.split(":")[0]
    if title not in ANIME_KIND:
        try:
            if not anime.na_liscie(title):
                return False        # lista rosnie, wiec tej odpowiedzi nie pamietamy
        except anime.BladAnime as e:
            print("Grupy fansubowe:", e)
            return False
        try:    # wersja aktorska bywa na liscie pod numerem anime
            meta = None if anime.KITSU.fullmatch(title) else biblioteka.z_cinemeta(kind, title)
        except Exception as e:
            print("Grupy fansubowe:", explain(e))
            return True
        ANIME_KIND[title] = anime.to_anime(title, (meta or {}).get("genres") or [])
    return ANIME_KIND[title]


WANTED, COUNTS = {}, {}     # czego szukamy i ile odcinkow maja sezony: numer -> (czas, wynik)


def wanted_episode(vid):
    """Sezon i odcinek, ktory maja miec zrodla anime (zgodnosc.cel). None = nie wiadomo, wiec bez sprawdzania."""
    if time.time() - WANTED.get(vid, (0,))[0] < 3600:
        return WANTED[vid][1]
    m = re.fullmatch(r"(kitsu:\d+):(\d+)|(tt\d+):(\d+):(\d+)", vid)
    if not m:
        return None
    sid, season, number = (m[1], 1, int(m[2])) if m[1] else (m[3], int(m[4]), int(m[5]))
    sure = True
    try:
        x = anime.do_zrodel(sid, season, number)
    except (anime.BladAnime, OSError, ValueError, TypeError, KeyError) as e:
        print("Sezon źródeł:", explain(e))
        x, sure = {"id": sid, "sezon": season, "odcinek": number}, False
    root, counts = x.pop("id"), {}
    if not anime.KITSU.fullmatch(root):
        try:
            if time.time() - COUNTS.get(root, (0,))[0] > 3600:
                for e in episodes(root):
                    a, b = counts.get(e["season"], (e["episode"], e["episode"]))
                    counts[e["season"]] = min(a, e["episode"]), max(b, e["episode"])
                COUNTS[root] = time.time(), counts
            counts = COUNTS[root][1]
        except (AppError, anime.BladAnime, OSError, ValueError, TypeError, KeyError) as e:
            print("Sezon źródeł:", explain(e))
            counts, sure = {}, False
    out = zgodnosc.cel(x.pop("sezon"), x.pop("odcinek"), counts, **x)
    if sure:
        WANTED[vid] = time.time(), out
    return out


def original_audio(kind, vid, is_anime=None):
    """Jezyk, w ktorym powstal tytul -> (kody, czy pewne), patrz dzwiek.oryginalny"""
    root = ":".join(vid.split(":")[:2]) if vid.startswith("kitsu:") else vid.split(":")[0]
    if is_anime is None:
        is_anime = anime_source(kind, root)
    return dzwiek.oryginalny(kind, root, is_anime, lambda: (biblioteka.z_cinemeta(kind, root) or {}).get("country", ""),
                             load_config()["tmdb"].get("klucz", ""))


def original_in_library(path):
    """To samo dla pliku z biblioteki, zeby odtwarzacz wlaczal oryginal, a nie pierwsza sciezke z brzegu."""
    with biblioteka.LOCK:
        w = biblioteka.DANE["pliki"].get(path)
        vid = w and biblioteka.numer(w)
    return original_audio(w["kind"], vid, biblioteka.rodzaj(path) == "anime")[0] if vid else []


odtwarzacz.oryginalne = original_in_library


def find_streams(kind, vid):
    addons = load_config()["addons"]
    if not addons:
        raise AppError("Najpierw dodaj przynajmniej jeden dodatek w ustawieniach.")

    def one(a):
        base = a["url"][:-len("/manifest.json")]
        # dwukropki w id odcinka (tt123:1:2) zostaja, tak jak robi to Stremio
        vid_q = urllib.parse.quote(vid, safe=":")
        try:
            return a["name"], get_json(f"{base}/stream/{kind}/{vid_q}.json", 40, "Dodatek " + a["name"]).get("streams") or [], None
        except Exception as e:
            return a["name"], [], explain(e)

    out, errors = [], []
    with ThreadPoolExecutor(8) as ex:
        asked = ex.submit(lambda: (yes := anime_source(kind, vid), wanted_episode(vid) if yes and kind == "series" else None))
        original = ex.submit(original_audio, kind, vid)
        found = list(ex.map(one, addons))
        only_groups, wanted = asked.result()
        (langs, _), dubbed = original.result(), 0
        for name, streams, err in found:
            if err:
                errors.append(f"{name}: {err}")
            for s, tag in zip(streams, torrent_tags(streams)):
                sid = uuid.uuid4().hex
                team = grupy.z_opisu(s) if only_groups else grupy.INNA
                x = {"id": sid, "pos": len(out), "torrent": tag, **describe(s, name), "team": team, "anime": only_groups,
                     "repack": only_groups and grupy.repack(s), "fav": only_groups and grupy.ulubiona(s)}
                if dzwiek.zastepczy(x, langs, only_groups):     # sam dubbing albo lektor: nie ma go ani na liscie, ani w automacie
                    dubbed += 1
                    continue
                with LOCK:
                    STREAMS[sid] = s
                x["sezon"] = zgodnosc.ocen(wanted, x["filename"], str(s.get("title") or s.get("description") or "")) if wanted else ""
                if x["sezon"]:
                    x["note"] = zgodnosc.OPIS[x["sezon"]]
                elif wanted:
                    s["szukane"] = wanted       # przy pobieraniu sprawdzamy jeszcze nazwe z serwera
                # other = anime spoza grup fansubowych: ukryte i nigdy nie wybierane samo, z wyjatkiem znanych repackow
                out.append({**x, "other": only_groups and team == grupy.INNA and not x["repack"]})
    if only_groups:     # strona i partie.py wybieraja wedlug pos, wiec ta kolejnosc obowiazuje wszedzie
        out = partie.lekkie_najpierw(out, kind == "movie")
        for n, s in enumerate(out):
            s["pos"] = n
    return {"streams": out, "errors": errors, "dub": dubbed}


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


# ---------- miejsce na dysku ----------
def disk_id(folder):
    """Ten sam numer = ten sam dysk. Folder moze jeszcze nie istniec, wtedy liczy sie najblizszy istniejacy."""
    path = Path(folder)
    while not path.exists() and path != path.parent:
        path = path.parent
    return path.stat().st_dev


def disk_space(folder):
    """Wolne miejsce i to, co jeszcze zajmie kolejka na tym samym dysku."""
    cfg = load_config()
    if folder in [cfg[k] for k in DIRS.values()] and not os.path.isdir(folder):      # powstanie przy pierwszym pobraniu
        while not os.path.isdir(folder) and folder != os.path.dirname(folder):
            folder = os.path.dirname(folder)
    folder = check_folder(folder)
    usage, disk, queue, big = shutil.disk_usage(folder), disk_id(folder), 0, 0
    for j in list(JOBS.values()):
        if j["status"] not in ACTIVE or j["cancel"]:
            continue
        try:
            if disk_id(j["folder"]) != disk:
                continue
        except OSError:
            continue
        size = j["total"] or expected_size(j["stream"])
        if not j["path"]:
            queue += max(0, size - j["done"])
        if j["sub"] == "mkv":
            big = max(big, size)    # przy wbudowaniu napisow plik jest przez chwile na dysku dwa razy
    return {"disk": str(disk), "free": usage.free, "total": usage.total, "queue": int(queue), "big": int(big)}


def check_space(job, part, total, have):
    """Lepiej zatrzymac sie przed pobraniem niz zapelnic dysk w polowie pliku."""
    try:
        free, disk = shutil.disk_usage(part.parent).free, disk_id(part.parent)
        if not have and part.exists():
            free += part.stat().st_size     # zaczynamy od zera, wiec stara czesc zniknie
        with LOCK:
            others = [j for j in BUSY if j is not job and j["status"] == "pobieranie"]
        free -= sum(max(0, j["total"] - j["done"]) for j in others if disk_id(j["folder"]) == disk)
    except OSError:
        return
    if total - have > free:
        raise Fatal(f"Za mało miejsca na dysku: potrzeba jeszcze {human_size(total - have)}, "
                    f"a wolne jest {human_size(max(0, free))}. Zwolnij miejsce i kliknij Ponów.")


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


class WrongEpisode(AppError):
    """Serwer podal plik z innego sezonu albo odcinka."""


def check_episode(s, resp):
    """Serwer moze oddac z paczki inny plik niz obiecany w opisie. Sprawdzamy to przed zapisaniem pierwszego bajtu."""
    if not s.get("szukane"):
        return
    names = [resp.headers.get_filename(), urllib.parse.unquote(urllib.parse.urlparse(resp.geturl()).path).rsplit("/", 1)[-1]]
    name = next((n for n in names if os.path.splitext(n or "")[1].lower() in VIDEO_EXT and zgodnosc.odczyty(n)), "")
    if name and zgodnosc.ocen(s["szukane"], name, str(s.get("title") or s.get("description") or "")) == zgodnosc.ZLY:
        raise WrongEpisode(f"Serwer podał plik z innego sezonu lub odcinka: {name}. Wybierz inne źródło.")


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
        check_episode(job["stream"], resp)
        ctype = resp.headers.get_content_type()
        if ctype.startswith("text/") or "json" in ctype or "mpegurl" in ctype:
            raise AppError("Serwer nie zwrócił pliku wideo (link mógł wygasnąć). Wyszukaj streamy ponownie.")
        if have and resp.status != 206:
            have = 0  # serwer nie wspiera wznawiania
        length = resp.headers.get("Content-Length")
        total = have + int(length) if length else 0
        check_size(job["stream"], total)
        check_space(job, part, total, have)
        job["total"] = total
        job["ext"] = guess_ext(job["stream"], resp)
        job["done"] = have
        job["status"] = "pobieranie"
        t0, d0 = time.monotonic(), have
        t1, d1 = t0, have
        with moved_bytes(job, t0, have), open(part, "ab" if have else "wb") as f:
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
                if now - t1 >= STALL * (patience(job) if job["alts"] else 1):
                    if job["alts"] and job["done"] - d1 < STALL_SPEED * (now - t1):
                        raise Stalled
                    if job["done"] - d1 < STALL_SPEED * (now - t1) and (resp.status == 206 or resp.headers.get("Accept-Ranges") == "bytes"):
                        raise ConnectionError("pobieranie stanęło")     # nowe połączenie zacznie od tego samego miejsca
                    checked(job)
                    t1, d1 = now, job["done"]
    if not job["cancel"] and job["total"] and job["done"] < job["total"]:
        raise ConnectionError("połączenie przerwane")
    if not job["cancel"]:
        try:
            check_size(job["stream"], job["done"])
        except NotReady:
            part.unlink()
            raise


@contextlib.contextmanager
def moved_bytes(job, began, was):
    """Sumuje sam czas przesylania, bez czekania w kolejce i na Real-Debrid."""
    try:
        yield
    finally:
        b, s = job.get("moved", (0, 0))
        job["moved"] = b + job["done"] - was, s + time.monotonic() - began


def checked(job):
    """Praca nad plikiem trwa ponad 3 minuty i wlasnie sprawdzilismy, ze sie posuwa."""
    job["check"] = f"sprawdzone o {time.strftime('%H:%M')}: działa"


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


ONLY_DUB = "są tylko źródła z dubbingiem albo lektorem"


def only_dub(job, path):
    """Czy w pobranym pliku na pewno nie ma oryginalnego dzwieku. Gdy nie da sie sprawdzic, plik zostaje."""
    try:
        if not odtwarzacz.programy():
            return False
        langs, sure = original_audio(job["info"].get("kind"), str(job["info"].get("id") or ""))
        return sure and dzwiek.bez_oryginalu(dzwiek.sciezki(path), langs)
    except Exception as e:
        print("Oryginalny dźwięk:", explain(e))
        return False


def keep_original(job):
    """Po pobraniu: z pliku znika lektor i dubbing, gdy jest w nim oryginal. Blad nie psuje pobranego filmu."""
    job["aud"] = ""
    try:
        langs, sure = original_audio(job["info"].get("kind"), str(job["info"].get("id") or ""))
        if not sure:
            return
        job.update(status="dźwięk", step="")
        if not subs_turn(job):
            job.update(cancel=False, step="")
            return
        try:
            SUBS_JOB["job"] = job
            if not odtwarzacz.programy():
                if job["sub"] == "nie":
                    return      # dla samego dzwieku nie instalujemy narzedzi do napisow
                napisy.przygotuj_silnik()
            path = Path(job["path"])
            job.update(p_done=0, p_total=0, speed=0, since=time.time(), check="")
            if dzwiek.zostaw_oryginal(path, langs):
                job["aud"] = "został tylko oryginalny dźwięk"
            elif dzwiek.bez_oryginalu(dzwiek.sciezki(path), langs):
                job["aud"] = "uwaga: w tym pliku nie ma oryginalnego dźwięku"
        finally:
            SUBS_JOB["job"] = None
            SUBS_LOCK.release()
            job.update(step="", speed=0, cancel=False)      # „Pomiń” dotyczy tylko dzwieku, napisy ida dalej
    except napisy.Przerwane:
        pass
    except Exception as e:
        job["aud"] = f"dźwięk bez zmian: {explain(e)}"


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
            fetch(job, job["url"], job["headers"], part)
            if not job["cancel"] and job["alts"] and only_dub(job, part) and switch(job, "poprzednie nie miało oryginalnego dźwięku"):
                fails, waits = 0, 0
                continue
            return
        except Fatal:
            raise
        except Stalled:
            switch(job, "poprzednie stało w miejscu")
            fails, waits = 0, 0
        except AppError as e:
            if not switch(job, "poprzednie było innym odcinkiem" if isinstance(e, WrongEpisode) else "poprzednie nie działało"):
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
            job.update(status="ponawiam", check="")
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
            wydajnosc.pobranie(*job.pop("moved", (0, 0)), len(BUSY))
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
        if not job.pop("tv_only", False):
            keep_original(job)
            save_queue()
            if job["sub"] != "nie":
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
        notify(job)


# ---------- powiadomienia ----------
NEWS = {}       # film albo sezon -> zakonczone pobrania, o ktorych jeszcze nie bylo powiadomienia


def news_key(job):
    info = job["info"]
    if info.get("kind") == "series":
        return "series", info.get("id") or info.get("title"), int(info["season"])
    return "movie", job["id"]


def notify(job):
    """Jedno powiadomienie na film albo na wszystkie dodane odcinki sezonu, gdy skonczy sie ostatni z nich."""
    try:
        key = news_key(job)
        with LOCK:
            job["news"] = False
            if job["status"] != "anulowane":
                NEWS.setdefault(key, []).append({"info": job["info"], "label": job["label"], "subs": job["subs"], "why": job.get("why", ""), "tv": job["tv"],
                                                 "error": job["error"] if job["status"] == "błąd" else ""})
        send_news(key)
    except Exception as e:      # powiadomienie to dodatek, pobrany plik jest juz na miejscu
        print("Powiadomienie się nie udało:", explain(e))


def send_news(key):
    """Czeka na reszte sezonu, takze na partie, ktorych jeszcze nie ma w kolejce."""
    with LOCK:
        if any(j.get("news") and news_key(j) == key for j in JOBS.values()) or any(b["todo"] and batch_key(b) == key for b in BATCHES):
            return
        done = NEWS.pop(key, None)
    if done and powiadomienia.DOSTEPNE and load_config()["notify"]:
        send_note(*powiadomienia.podsumuj(done))


def send_note(title, text, screen="pobieranie"):
    powiadomienia.pokaz(DATA_DIR, title, text, okno.adres(f"http://127.0.0.1:{PORT}/", screen))


def save_notify(body):
    """Przelacznik dziala od razu, a wlaczenie pokazuje przykladowe powiadomienie."""
    on = bool(body.get("on"))
    with LOCK:
        cfg = load_config()
        cfg["notify"] = on
        save_config(cfg)
    if on and powiadomienia.DOSTEPNE:
        try:
            send_note("Powiadomienia działają", "Dam znać, gdy film albo sezon będzie gotowy i gdy wyjdzie nowy odcinek.")
        except (OSError, subprocess.SubprocessError) as e:
            raise AppError(str(e) if isinstance(e, powiadomienia.Wylaczone) else f"Powiadomienie się nie udało: {explain(e)}")


# ---------- napisy (napisy.py = projekt NapiSync) ----------
SUBS_LOCK = threading.Lock()    # synchronizacja mocno obciaza procesor, wiec po jednym pliku naraz
SUBS_JOB = {"job": None}
SUBS_TURNS = []                 # kto czeka na SUBS_LOCK, w kolejnosci zgloszen


def subs_turn(job):
    """Czeka na swoja kolej i pokazuje, ktory jest w kolejce. False = anulowano."""
    with LOCK:
        SUBS_TURNS.append(job)
    ahead = False
    try:
        while not job["cancel"]:
            with LOCK:
                n = next(i for i, x in enumerate(SUBS_TURNS) if x is job)
            job["step"] = f"czekam na swoją kolej, przede mną: {n + 1}"
            if n == 0 and not ahead and job["status"] == "napisy" and SUBS_LOCK.locked():
                ahead = True
                threading.Thread(target=read_ahead, args=(job,), daemon=True).start()
            if n:
                time.sleep(0.5)
            elif SUBS_LOCK.acquire(timeout=0.5):
                job["step"] = ""
                return True
        return False
    finally:
        with LOCK:
            SUBS_TURNS[:] = [x for x in SUBS_TURNS if x is not job]


def read_ahead(job):
    """Nastepny w kolejce: jego dzwiek czytamy, gdy poprzedni film jest dopasowywany."""
    if napisy.silnik_gotowy() and os.path.isfile(job["path"]):
        napisy.z_wyprzedzeniem(Path(job["path"]), lambda: job["cancel"])


def stage(job, name):
    """Kolejny etap: strona pokazuje, ktory z kolei i ile z niego zrobione."""
    if name in job["plan"]:
        job["at"] = job["plan"].index(name)
    job.update(p_done=0, p_total=0, speed=0, since=time.time(), check="")


def stage_progress(done, total):
    job = SUBS_JOB["job"]
    if job:
        if not done:        # nowy krok, wiec predkosc liczymy od poczatku
            job["since"] = time.time()
        spent = time.time() - job["since"]
        job.update(p_done=done, p_total=total, speed=done / spent if spent > 2 else 0)


def subs_say(*text, **_):
    job, line = SUBS_JOB["job"], " ".join(map(str, text)).strip()
    if line:
        print("[napisy]", line)
        if job:
            job.update(step=line.splitlines()[0].lstrip("> "), check="")


napisy.mow = subs_say
napisy.postep = stage_progress
napisy.sprawdzone = lambda: SUBS_JOB["job"] and checked(SUBS_JOB["job"])
napisy.opening = odtwarzacz.opening_do_napisow
napisy.mierz, napisy.wybrana = wydajnosc.mierz, wydajnosc.wybrana
napisy.przerwano = lambda: bool(SUBS_JOB["job"] and SUBS_JOB["job"]["cancel"])


def embed(job, path, srt, lang, keep=(), title=""):
    """Zamienia pobrany plik na MKV, w ktorym sa tylko te napisy. keep: dobre napisy sa juz w filmie, zostaja tylko te sciezki."""
    out, n = path.with_suffix(".mkv"), 2
    while out != path and out.exists():
        out = path.with_name(f"{path.stem} - wersja {n}.mkv")
        n += 1
    stage(job, "Wbudowanie")
    napisy.wbuduj(path, None if keep else srt, out, lang, keep, podpisz=bool(keep), tytul=title)
    job["path"] = str(out)
    save_queue()
    if out != path:
        path.unlink()
    srt.unlink()


def add_subs(job, force=False):
    """Po pobraniu: napisy -> synchronizacja -> jeden plik albo .srt obok. Blad nie psuje pobranego filmu."""
    job.update(status="napisy", step="", note="", subs="", why="")
    stage(job, "Napisy")
    asked, again = time.monotonic(), None
    if not subs_turn(job):
        job.update(note="bez nowych napisów (anulowano)", subs="brak")
        return
    try:
        SUBS_JOB["job"] = job
        with wydajnosc.plik("naprawa" if force else "pobranie", job["label"], time.monotonic() - asked) as measured:
            again = match_subs(job, force, measured)
    except napisy.Przerwane:
        job.update(note="bez nowych napisów (anulowano)", subs="brak")
    except (napisy.Limit, napisy.Niedostepne) as e:
        job.update(note="bez napisów", subs="brak", why=str(e))
        again = e.ponow
    except Exception as e:
        job.update(note=f"napisy się nie udały: {explain(e)}", subs="brak")
        if isinstance(e, napisy.BladApi) and napisy.przejsciowy(e):
            job.update(note="bez napisów", why=explain(e))
            again = {"limit": [], "kiedy": 0}
    finally:
        SUBS_JOB["job"] = None
        SUBS_LOCK.release()
        job.update(step="", speed=0)
        if job["why"] or not job["subs"]:       # po anulowaniu nic nowego nie wiemy
            kontrola.zapamietaj_powod(job["path"], job["why"], again, job["sub"] == "srt", job["subs"] == "niepewne")


def match_subs(job, force, measured):
    """Wlasciwa praca nad napisami jednego pliku; measured zbiera pomiar czasu. -> czy i kiedy warto ponowic"""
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
    opts = {"jezyk": lang, "pominiete": napisy.bez_klucza(cfg["napisy"], cfg["sub_src"], lang), "gemini": gemini_key(cfg)}
    result = measured["wynik"] = napisy.obsluz(path, opts, sources, nadpisz=True, opis_pliku=what)
    origin = opts.get("tlumaczenie")
    translated = origin and ("napisy przetłumaczone z angielskiego" if origin == "angielskiego" else f"polskie napisy z {origin} ustawione według angielskich")
    ours = opts.get("z_filmu")       # napisy byly juz w pobranym filmie
    if result == "brak":
        job.update(note="bez napisów", subs="brak", why=opts["powod"])
    elif result == "niepewne":
        how = "raczej nie pasują do tego filmu" if opts.get("ocena") == "nothing" else "mogą nie pasować"
        job.update(note=f"napisy {how}, sprawdź plik {srt.name}", subs="niepewne", why=opts["powod"])
    elif ours == "dobre":
        if job["sub"] != "mkv" or napisy.bez_przerobki(path, opts["zostaw"], lang):
            srt.unlink()
        else:       # obce napisy znikaja, a sprawdzone zostaja takie, jakie byly
            embed(job, path, srt, lang, opts["zostaw"])
        job["note"] = "napisy były już w filmie i pasują"
    elif job["sub"] == "mkv":
        embed(job, path, srt, lang, title=napisy.tytul_napisow(opts))
        job["note"] = translated or ("napisy z filmu poprawione, bo były przesunięte" if ours else "napisy wbudowane")
    else:
        job["note"] = (f"{translated}, obok: " if translated else "napisy obok: ") + srt.name
    return opts.get("ponow")


# ---------- sprawdzanie napisow w bibliotece (kontrola.py) ----------
@contextlib.contextmanager
def subs_shift(work):
    """Kontrola napisow pracuje na zmiane z napisami nowych pobran. Oddaje False, gdy anulowano."""
    if not subs_turn(work):
        yield False
        return
    try:
        SUBS_JOB["job"] = work
        yield True
    finally:
        SUBS_JOB["job"] = None
        SUBS_LOCK.release()


def subs_fixed(old, new):
    moved(old, new)
    data = load_config()["jellyfin"]
    if data.get("url"):
        try:
            if old != new:
                jellyfin.odswiez(data, old, "Deleted")
            jellyfin.odswiez(data, new, "Created" if old != new else "Modified")
        except Exception as e:      # film jest juz naprawiony, Jellyfin zauwazy go przy nastepnym przegladzie
            print("Jellyfin:", explain(e))


def subs_added(path):
    """Napisy dodane po czasie: znika powod przy zakonczonym pobraniu."""
    with LOCK:
        for j in JOBS.values():
            if j["path"] == path and j["status"] == "gotowe" and j["subs"]:
                j.update(subs="", why="", note="napisy dodane później")


def job_why(job):
    """Powod braku napisow bywa nowszy niz samo pobranie, bo aplikacja probuje jeszcze raz."""
    now = kontrola.powod(job["path"]) if job["status"] == "gotowe" and job.get("why") else {}
    return {"why": now.get("tekst") or job.get("why"), "again": now.get("czeka")}


def watch_subs():
    """Po odnowieniu limitow baz szuka napisow filmom i odcinkom, ktore ich nie dostaly."""
    while not UPDATE["restart"]:
        time.sleep(SUBS_EVERY)
        try:
            if not przesylanie.trwa():
                kontrola.ponow_czekajace()
        except Exception as e:
            print("Ponawianie napisów:", explain(e))


def subs_sources():
    cfg = load_config()
    return napisy.zrodla(cfg["napisy"], cfg["sub_src"], cfg["sub_lang"])


def gemini_key(cfg):
    return cfg["napisy"].get("gemini", "") if cfg["tlumacz"] else ""


def subs_no_key():
    cfg = load_config()
    return napisy.bez_klucza(cfg["napisy"], cfg["sub_src"], cfg["sub_lang"])


wydajnosc.otworz(CONFIG.with_name("wydajnosc.json"))
kontrola.otworz(CONFIG.with_name("napisy_przeglad.json"))
dzwiek.otworz(CONFIG.with_name("oryginalny_dzwiek.json"))
pomylone.otworz(CONFIG.with_name("pomylone.json"))
pomylone.zainstaluj = install_player
kontrola.jezyk = lambda: load_config()["sub_lang"]
kontrola.zrodla = subs_sources
kontrola.bez_klucza = subs_no_key
kontrola.tlumacz = lambda: gemini_key(load_config())
kontrola.kolej = subs_shift
kontrola.zmieniono = subs_fixed
kontrola.dodano = subs_added
kontrola.zajety = lambda path: any(j["path"] == path and j["status"] in ACTIVE for j in list(JOBS.values()))
kontrola.po_pracy = lambda: biblioteka.odswiez(library_dirs, wymus=True)


czyszczenie.otworz(CONFIG.with_name("znaki.json"))
czyszczenie.zajete = lambda: przesylanie.trwa() or bool(UPDATE["restart"])


def watch_marks():
    """Znaki wodne w napisach: cala biblioteka po kolei, a potem kazdy nowy plik."""
    while not UPDATE["restart"]:
        try:
            czyszczenie.przejrzyj()
        except Exception as e:
            print("Znaki wodne:", explain(e))
        time.sleep(MARKS_EVERY)


def to_tv(job):
    """Kopia gotowego filmu na dysk USB do telewizora. Blad nie psuje pobranego filmu."""
    job.update(status="telewizor", step="", tv="")
    stage(job, "Telewizor")
    if not subs_turn(job):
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
        raise AppError("Najpierw wybierz dysk w Ustawieniach, w „Telewizor”.")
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


CHECK = int(os.environ.get("PICKER_CHECK", "300"))
IDLE = int(os.environ.get("PICKER_IDLE", "1800"))
MARKS_EVERY = float(os.environ.get("PICKER_MARKS", "60"))
SUBS_EVERY = float(os.environ.get("PICKER_SUBS", "60"))


def busy():
    return any(j["status"] in ACTIVE for j in list(JOBS.values())) or any(b["state"] == "run" for b in list(BATCHES)) or kontrola.naprawia() or czyszczenie.zapisuje() or offline.trwa()


def quit_app():
    if kontrola.naprawia():
        raise AppError("Trwa naprawa napisów. Poczekaj, aż się skończy, albo ją zatrzymaj.")
    if czyszczenie.zapisuje():
        raise AppError("Właśnie zapisuję film bez znaków wodnych w napisach. Spróbuj za minutę.")
    if offline.trwa():
        raise AppError("Trwa przygotowywanie albo pobieranie pliku na iPada lub Maca. Poczekaj, aż się skończy, albo go usuń w „Pobieranie”.")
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
    return not busy() and not kontrola.STAN["trwa"] and not przesylanie.trwa() and not dekoder.trwa() and time.monotonic() - LIFE["used"] > IDLE


def announce_update():
    """Powiadomienie Windows, jedno na wersje, takze po ponownym uruchomieniu aplikacji."""
    with LOCK:
        cfg, nr = load_config(), UPDATE["latest"]
        if not powiadomienia.DOSTEPNE or not cfg["notify"] or cfg.get("update_seen") == nr:
            return
        cfg["update_seen"] = nr
        save_config(cfg)
    try:
        send_note("Jest nowa wersja Komado", f"{UPDATE['note']}. Kliknij, żeby ją zainstalować.", "ustawienia/aplikacja")
    except Exception as e:      # okienko na stronie i tak sie pokaze
        print("Powiadomienie się nie udało:", explain(e))


def watch_updates():
    """Co 5 minut sprawdza GitHuba i daje znac o nowej wersji. Sam ja instaluje tylko wtedy, gdy ktos wlaczyl to w ustawieniach."""
    last = time.time()      # zegar scienny, zeby po uspieniu komputera sprawdzic od razu
    while not UPDATE["restart"]:
        time.sleep(min(60, CHECK))
        try:
            if time.time() - last >= CHECK:
                last = time.time()
                check_update()
            state = update_state()
            if state["available"] and not state["auto"]:
                announce_update()
            if skrot.W_TLE and state["auto"] and state["available"] and not UPDATE["error"] and nobody_uses():
                print("Instaluję w tle nową wersję:", UPDATE["note"])
                install_update()
        except Exception as e:
            UPDATE["error"] = explain(e)
            print("Aktualizacja w tle się nie udała:", UPDATE["error"])


def update_state():
    current, cfg = aktualizacja.wersja(), load_config()
    new = bool(current and UPDATE["latest"] and UPDATE["latest"] != current)
    return {"version": (current or "")[:7], "latest": UPDATE["latest"][:7], "available": new and not aktualizacja.odrzucona(UPDATE["latest"]),
            "rejected": new and aktualizacja.odrzucona(UPDATE["latest"]), "note": UPDATE["note"], "error": UPDATE["error"],
            "need_token": UPDATE["need_token"], "has_token": bool(cfg["github"].get("token")), "auto": cfg["auto_install"], "autostart": cfg["autostart"]}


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
        cfg["auto_install"] = bool(body.get("auto"))
        cfg["autostart"] = bool(body.get("autostart"))
        if skrot.W_TLE:
            skrot.autostart(cfg["autostart"])
        save_config(cfg)
    check_update()
    return update_state()


def save_remote(data):
    with LOCK:
        cfg = load_config()
        cfg["zdalny"] = data
        save_config(cfg)


def install_update():
    with LOCK:
        if busy():
            raise AppError("Poczekaj, aż skończą się pobierania, naprawa napisów i przygotowywanie plików na iPada lub Maca, i wtedy zaktualizuj.")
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


SUB_FIELDS = ("api_key", "login", "haslo", "n24_login", "n24_haslo", "subdl", "subsource", "jimaku", "gemini")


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
    translate = bool(body.get("tlumacz"))
    if translate and not new["gemini"]:
        raise AppError("Tłumaczenie anime: wklej klucz Gemini albo odznacz tę opcję.")
    if translate and new["gemini"] != old.get("gemini", ""):
        try:
            tlumacz.sprawdz_klucz(new["gemini"])
        except tlumacz.Blad as e:
            raise AppError(str(e))
    with LOCK:
        cfg = load_config()
        fresh = translate and not cfg["tlumacz"]
        cfg.update(napisy=new, sub_lang=lang, sub_src=src, tlumacz=translate)
        save_config(cfg)
    if fresh:
        kontrola.ponow_anime()
    skipped = [napisy.BAZY[x].nazwa for x in src if napisy.BAZY[x].jezyki and lang not in napisy.BAZY[x].jezyki]
    return {"note": f"Dla języka „{lang}” nie użyję: {', '.join(skipped)}." if skipped else ""}


def try_translation(body):
    key = load_config()["napisy"].get("gemini")
    if not key:
        raise AppError("Najpierw wklej klucz Gemini i zapisz.")
    try:
        return {"lines": tlumacz.proba(key, str(body.get("text") or "")[:20000], str(body.get("ref") or "")[:60000])}
    except tlumacz.Limit:
        raise AppError("Dzienny limit Gemini jest wyczerpany.")
    except tlumacz.Blad as e:
        raise AppError(f"Próba się nie udała: {e}.")


ACTIVE = ("napisy", "dźwięk", "telewizor", "czekam, aż Real-Debrid przygotuje plik", "w kolejce", "łączenie", "pobieranie", "ponawiam", "uruchamiam Stremio", "brak internetu, czekam")


def prepare(job, cfg):
    job.update(status="w kolejce", error="", cancel=False, speed=0, step="", check="", note="", subs="", tv="", jf="", aud="", at=0, since=time.time(), p_done=0, p_total=0)
    PARALLEL["limit"] = cfg["parallel"]
    job["plan"] = (["Pobieranie"] + ["Napisy"] * (job["sub"] != "nie") + ["Wbudowanie"] * (job["sub"] == "mkv")
                   + ["Telewizor"] * bool(cfg["tv_auto"] and cfg["tv_dir"]))


def start(job, cfg=None, tv_only=False):
    prepare(job, cfg or load_config())
    job["news"] = True          # jeszcze bez powiadomienia o wyniku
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


def drop(job):
    """Skresla z listy. Pobrany plik zostaje, a niedokonczony znika z dysku."""
    JOBS.pop(job["id"], None)
    if not job["path"]:
        for b in BATCHES:       # inaczej partia uznalaby brakujacy odcinek za pobrany
            if job["id"] in b["ids"]:
                b["ids"].remove(job["id"])
        try:
            Path(job["part"]).unlink(missing_ok=True)
        except OSError:
            pass


def forget(job):
    with LOCK:
        if job["status"] in ACTIVE:
            raise AppError("To pobieranie jeszcze trwa. Najpierw je anuluj.")
        drop(job)
    save_queue()


def forget_all(ids):
    """Czysci zakonczone z tych, ktore widac na stronie. Ponowione w miedzyczasie zostaja."""
    with LOCK:
        jobs = [JOBS[i] for i in ids if i in JOBS and JOBS[i]["status"] not in ACTIVE]
        for j in jobs:
            drop(j)
    save_queue()
    return {"count": len(jobs)}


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
    sub = body.get("sub") if body.get("sub") in ("mkv", "srt", "nie") else "nie"
    if sub != "nie" and not subs_ready(load_config()):
        raise AppError("Najpierw uzupełnij sekcję „Napisy” na górze strony albo wybierz „Bez napisów”.")
    added, errors = [], []
    titles = {}
    for x in items:
        titles.setdefault((x["info"].get("kind"), x["info"].get("id"), x["info"].get("title")), []).append(x["info"])
    folders = {k: chosen_dir(body, infos[0]) for k, infos in titles.items()}
    where = [folders[x["info"].get("kind"), x["info"].get("id"), x["info"].get("title")] for x in items]
    for k, infos in titles.items():
        series_dir(folders[k], infos, load_config())
    with LOCK:
        cfg = load_config()
        cfg["sub_mode"] = sub
        if body.get("parallel"):
            cfg["parallel"] = min(5, max(1, int(body["parallel"])))
        save_config(cfg)
        for x, folder in zip(items, where):
            try:
                new_job(x.get("stream"), x["info"], folder, sub, cfg, x.get("alts") or ())
                added.append(x.get("stream"))
            except AppError as e:
                if "items" not in body:
                    raise
                errors.append((f"odcinek {x['info'].get('episode')}" if x["info"].get("kind") == "series" else x["info"].get("title", "?")) + f": {e}")
    save_queue()
    return {"added": added, "errors": errors}


# ---------- dlugi sezon partiami (partie.py) ----------
# Zrodla dla kilku odcinkow -> pobranie -> zrodla dla nastepnych. Dziala tez po zamknieciu karty i po restarcie.
BATCH_GAP = float(os.environ.get("PICKER_PARTIE_PRZERWA", "1"))     # sekundy miedzy pytaniami o zrodla
BATCH_WAIT = float(os.environ.get("PICKER_PARTIE_CZEKAJ", "60"))    # po ilu sekundach pytac znowu, gdy dodatki milcza


def batch_key(b):
    return "series", b["info"]["id"], b["season"]


def new_batches(body):
    info = body["info"]
    sub = body.get("sub") if body.get("sub") in ("mkv", "srt", "nie") else "nie"
    if sub != "nie" and not subs_ready(load_config()):
        raise AppError("Najpierw uzupełnij sekcję „Napisy” w Ustawieniach albo wybierz „Bez napisów”.")
    if not load_config()["addons"]:
        raise AppError("Najpierw dodaj przynajmniej jeden dodatek w ustawieniach.")
    model, folder = body.get("model"), chosen_dir(body, {**info, "kind": "series"})
    spots = [whole_show({"kind": "series", "id": str(info["id"]), "title": str(info["title"]), "year": info.get("year") or "",
                         "season": int(body["season"]), "episode": int(x["episode"])}) for x in body["items"]]
    if spots:
        info, body = spots[0], {**body, "season": spots[0]["season"], "items": [{**x, "episode": p["episode"]} for x, p in zip(body["items"], spots)]}
    b = {"id": uuid.uuid4().hex, "info": {"kind": "series", "id": str(info["id"]), "title": str(info["title"]), "year": info.get("year") or ""},
         "season": int(body["season"]), "folder": folder, "sub": sub, "size": min(20, max(1, int(body["size"]))),
         "prefs": partie.ustawienia(body.get("prefs") or {}), "group": "", "ids": [], "now": "", "ok": 0, "skipped": [],
         "model": {k: model[k] for k in ("torrent", "addon", "quality", "bytes", "text", "filename")} | {"sezon": str(model.get("sezon") or "")} if model else None,
         "state": "run", "step": "", "error": "", "tries": 0, "next": 0, "warn": [], "empty": 0}
    with LOCK:
        busy_now = active_episodes()
        b["todo"] = [{"video": str(x["video"]), "episode": int(x["episode"]), "hours": max(.05, float(x.get("hours") or .75)),
                      "stream": x.get("stream"), "alts": list(x.get("alts") or [])[:5]} for x in body["items"]
                     if (b["info"]["id"], b["season"], int(x["episode"])) not in busy_now]
        if not b["todo"]:
            raise AppError("Te odcinki już się pobierają albo czekają w kolejce.")
        b["total"] = len(b["todo"])
        cfg = load_config()
        cfg["sub_mode"] = sub
        if body.get("parallel"):
            cfg["parallel"] = PARALLEL["limit"] = min(5, max(1, int(body["parallel"])))
        save_config(cfg)
        BATCHES.append(b)
    save_queue()
    return {"count": b["total"]}


def batch_action(body):
    with LOCK:
        b = next((b for b in BATCHES if b["id"] == body.get("id")), None)
        if not b:
            raise AppError("Tego pobierania nie ma już na liście.")
        do = body.get("do")
        if do == "stop" and b["state"] == "run":
            b.update(state="pause", error="", step="")
        elif do == "go" and b["state"] == "pause":
            b.update(state="run", error="", tries=0, next=0, empty=0)
        elif do == "again" and b["skipped"]:
            b["todo"] = sorted(b["todo"] + [x["item"] for x in b["skipped"]], key=lambda x: x["episode"])
            b.update(state="run", error="", tries=0, next=0, empty=0, skipped=[])
        elif do == "remove":
            BATCHES.remove(b)
            if not any(j.get("news") and news_key(j) == batch_key(b) for j in JOBS.values()):
                NEWS.pop(batch_key(b), None)
    save_queue()
    return {}


def by_reason(pairs):
    """[(odcinek, powod)] -> [{"episodes": "1–3, 7", "why": powod}]"""
    return [{"episodes": partie.numery(n for n, w in pairs if w == why), "why": why} for why in dict.fromkeys(w for _, w in pairs)]


def batch_list():
    with LOCK:
        failed = [(news_key(j), int(j["info"]["episode"]), j["error"].rstrip(".")) for j in JOBS.values()
                  if j["status"] == "błąd" and j["info"].get("kind") == "series"]
        return [{"id": b["id"], "tid": b["info"]["id"], "title": b["info"]["title"], "season": b["season"], "size": b["size"], "total": b["total"],
                 "state": b["state"], "step": b["step"], "error": b["error"], "left": [x["episode"] for x in b["todo"]],
                 "ok": b["ok"] + sum(i not in JOBS or bool(JOBS[i]["path"]) for i in b["ids"]),
                 "failed": by_reason([(n, why) for key, n, why in failed if key == batch_key(b)]),
                 "skipped": by_reason([(x["item"]["episode"], x["why"]) for x in b["skipped"]])} for b in BATCHES]


def batch_pause(b, why):
    """Lepiej zatrzymac sie i powiedziec dlaczego, niz przeleciec bledami przez reszte sezonu."""
    with LOCK:
        if b["state"] != "run" or b not in BATCHES:
            return
        b.update(state="pause", error=why, step="")
    save_queue()
    print(f"{b['info']['title']}, partie wstrzymane: {why}")
    batch_note(b, "Wstrzymane", why)


def batch_note(b, title, text):
    if powiadomienia.DOSTEPNE and load_config()["notify"]:
        try:
            send_note(f"{title}: {b['info']['title']}, sezon {b['season']}", text)
        except (OSError, subprocess.SubprocessError, powiadomienia.Wylaczone) as e:
            print("Powiadomienie się nie udało:", explain(e))


def batch_alive(b):
    return b in BATCHES and b["state"] == "run" and not UPDATE["restart"]


def batch_sources(b, item):
    """-> (zrodla, blad). Po bledzie pyta jeszcze dwa razy; brak zrodel bez bledu to odpowiedz, a nie awaria."""
    for wait in (3, 10, 0):
        r = find_streams("series", item["video"])
        item["dub"] = bool(r["dub"])
        if r["streams"] or not r["errors"] or not wait or not batch_alive(b):
            return r["streams"], "; ".join(r["errors"])
        time.sleep(wait * min(1, BATCH_GAP))


def batch_step(b):
    """Jeden krok: czekaj na biezaca partie albo znajdz zrodla i dodaj nastepna."""
    with LOCK:
        jobs = [JOBS[i] for i in b["ids"] if i in JOBS]
        if any(j["status"] in ACTIVE and not j["path"] for j in jobs):
            b["step"] = f"pobieram odcinki {b['now']}"
            return
        if b["ids"]:
            bad = [j for j in jobs if not j["path"]]
            b["ok"] += len(b["ids"]) - len(bad)
            failed, b["ids"] = len(bad) == len(b["ids"]), []
        else:
            bad, failed = [], False
        items = b["todo"][:b["size"]]
        errors = [j for j in bad if j["status"] == "błąd"]
        warn, b["warn"] = b["warn"], []
    if failed and items:
        return batch_pause(b, f"Nie udał się żaden odcinek z ostatniej partii ({b['now']}). {errors[0]['error'].rstrip('.')}." if errors
                           else f"Anulowano całą partię ({b['now']}).")
    if b["empty"] >= 2 and items:
        return batch_pause(b, f"Dwie partie z rzędu bez źródeł. {warn[0] if warn else ''}".strip())
    if items and (errors or warn):      # po ostatniej partii o bledach mowi podsumowanie sezonu
        failed_txt = [f"Nie udały się: {partie.numery(j['info']['episode'] for j in errors)} ({errors[0]['error'].rstrip('.')})."] if errors else []
        batch_note(b, "Kłopot z odcinkami", " ".join([*failed_txt, *warn, "Pobieram dalej."]))
    if not items:
        with LOCK:
            b.update(state="done", step="")
            if not b["skipped"] and b in BATCHES:
                BATCHES.remove(b)
        save_queue()
        if warn and not errors:
            batch_note(b, "Kłopot z odcinkami", " ".join(warn))
        return send_news(batch_key(b))
    now, found, seen = partie.numery(x["episode"] for x in items), [], set()
    b["step"] = f"szukam źródeł dla odcinków {now}"
    try:
        for i, x in enumerate(items):
            if x["stream"] in STREAMS:      # wybrane juz na stronie
                found.append(([], ""))
                continue
            if i:
                time.sleep(BATCH_GAP)
            if not batch_alive(b):
                return
            found.append(batch_sources(b, x))
            seen.update(s["id"] for s in found[-1][0])
        search = [(x, *f) for x, f in zip(items, found) if x["stream"] not in STREAMS]
        if search and all(err and not l for _, l, err in search) and len(search) == len(items):
            if not online():
                b.update(step="brak internetu, czekam", next=time.time() + min(15, BATCH_WAIT))
                return
            b["tries"] += 1
            if b["tries"] > 6:
                return batch_pause(b, f"Dodatki nie odpowiadają: {search[0][2]}.")
            wait = min(BATCH_WAIT * 2 ** (b["tries"] - 1), 900)
            b.update(step=f"dodatki nie odpowiadają, spróbuję znowu o {time.strftime('%H:%M', time.localtime(time.time() + wait))}", next=time.time() + wait)
            return
        picks = partie.wybierz([(x["hours"], l) for x, l, _ in search], b["prefs"], b["model"], b["group"])
        chosen, skipped, need = [], [], 0
        for x in items:
            if x["stream"] in STREAMS:
                chosen.append((x, x["stream"], x["alts"]))
                need += expected_size(STREAMS[x["stream"]])
        for (x, l, err), s in zip(search, picks):
            if s:
                chosen.append((x, s["id"], partie.zapasowe(s, l, x["hours"], b["prefs"])))
                need += s["bytes"]
            else:
                skipped.append({"item": {**x, "stream": None, "alts": []},
                                "why": partie.powod(l) if l else f"dodatki nie odpowiedziały ({err})" if err else ONLY_DUB if x.get("dub") else "brak źródeł"})
        chosen.sort(key=lambda c: c[0]["episode"])
        space = disk_space(b["folder"])
        if chosen and space["free"] - space["queue"] < need:
            return batch_pause(b, f"Za mało miejsca na odcinki {now}: potrzeba ok. {human_size(need)}, "
                                  f"a wolne jest {human_size(max(0, space['free'] - space['queue']))}. Zwolnij miejsce i kliknij Wznów.")
        cfg, infos = load_config(), [{**b["info"], "season": b["season"], "episode": x["episode"]} for x, _, _ in chosen]
        series_dir(b["folder"], infos, cfg)
        with LOCK:
            if not batch_alive(b):
                return
            ids = []
            for (x, sid, alts), info in zip(chosen, infos):
                try:
                    ids.append(new_job(sid, info, b["folder"], b["sub"], cfg, alts))
                except (AppError, ValueError) as e:
                    skipped.append({"item": {**x, "stream": None, "alts": []}, "why": str(e).rstrip(".")})
            groups = [s["group"] for s in picks if s and s["group"]]
            b.update(ids=ids, now=partie.numery(c[0]["episode"] for c in chosen), tries=0, todo=b["todo"][len(items):],
                     skipped=b["skipped"] + skipped, group=max(groups, key=groups.count) if groups else b["group"],
                     step=f"pobieram odcinki {now}", empty=0 if ids else b["empty"] + 1,
                     warn=[f"Pominięte: {x['episodes']} ({x['why']})." for x in by_reason([(x["item"]["episode"], x["why"]) for x in skipped])])
        save_queue()
    finally:
        with LOCK:
            for sid in seen:
                STREAMS.pop(sid, None)      # pobieranie ma juz swoje zrodla, a przy 150 odcinkach byloby tego duzo


def watch_batches():
    """Po kolei, zeby dwa sezony naraz nie podwajaly zapytan."""
    while not UPDATE["restart"]:
        time.sleep(min(1, BATCH_GAP))
        b = next((b for b in list(BATCHES) if b["state"] == "run"), None)
        if b and b["next"] <= time.time():
            try:
                batch_step(b)
            except Exception as e:
                batch_pause(b, f"{explain(e).rstrip('.')}.")


def season_state(body):
    """Odcinki, ktore juz sa w folderze albo w Jellyfin."""
    have, items, cfg = [], body.get("items") or [], load_config()
    if not items:
        return {"have": [], "library": [], "error": ""}
    folder = home_dir(items[0], cfg)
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
    return {"have": have, "library": library, "error": error}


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
PASSIVE = {("GET", "/api/jobs"), ("GET", "/api/partie"), ("GET", "/api/miejsce"), ("GET", "/api/update"), ("GET", "/api/state"), ("GET", "/api/watchlist"), ("GET", "/api/biblioteka"),
           ("GET", "/api/obserwowane"), ("GET", "/api/postep"), ("GET", "/api/odtwarzacz/ostatnie"), ("GET", "/api/zdalny"), ("GET", "/api/tv/stan"), ("GET", "/api/kontrola"), ("GET", "/api/kontrola/pliki"), ("GET", "/api/offline"), ("GET", "/api/dekoder"),
           ("GET", "/api/manga"), ("GET", "/api/wydajnosc"), ("POST", "/api/wydajnosc/strona")}     # o to strona pyta sama

# okna i programy otwieraja sie na komputerze z aplikacja, a wylaczenie z daleka odcieloby dostep
ONLY_HERE = {"/api/open", "/api/tv/zapora", "/api/folder", "/api/biblioteka/pokaz", "/api/quit", "/api/zdalny", "/api/dekoder", "/api/zrzut/pokaz", "/api/manga/pokaz"}

# nie mierzymy samych pomiarow ani okna wyboru folderu, ktore czeka na czlowieka
UNTIMED = {"/api/wydajnosc", "/api/wydajnosc/strona", "/api/wydajnosc/raport", "/api/folder", "/api/quit"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json", cache="no-store"):
        data = body if isinstance(body, bytes) else body.encode("utf-8") if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
        # na tym samym komputerze pakowanie tylko by przeszkadzalo, a przez internet skraca pobieranie kilka razy
        small = len(data) > 1400 and isinstance(body, (str, dict, list)) and zdalny.z_sieci(self.headers) and "gzip" in self.headers.get("Accept-Encoding", "")
        if small:
            data = page_gzip(body) if body is PAGE_REMOTE else gzip.compress(data, 5)
        self.send_response(code)
        if small:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def handle_req(self, body):
        # Obce strony otwarte w przegladarce nie moga sterowac aplikacja.
        remote = zdalny.z_sieci(self.headers)
        if remote and not zdalny.wpuscic(self.headers):
            return self.send(403, {"error": "Dostęp zdalny jest wyłączony albo to urządzenie jest zalogowane na inne konto Tailscale."})
        if not remote and self.headers.get("Host") not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
            return self.send(403, {"error": "Niedozwolony host"})
        u = urllib.parse.urlparse(self.path)
        a = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        if self.command == "GET" and u.path == "/":
            return self.send(200, BOOT if LIFE["boot"] else PAGE_REMOTE if remote else PAGE, "text/html")
        if self.command == "GET" and u.path == "/favicon.ico":
            return self.send(200, skrot.IKONA, "image/x-icon")
        if self.command == "GET" and u.path in czcionka.PLIKI:
            return self.send(200, czcionka.PLIKI[u.path], "font/woff2", "private, max-age=604800")
        if self.command == "GET" and u.path.startswith("/offline/"):    # zwykly link do pobrania; zamiast naglowka jest losowy adres
            return self.send_offline(u.path.split("/")[2])
        if self.command == "GET" and u.path == "/plakat":       # obrazek nie ma naglowka aplikacji; adresy tylko ze znanych stron z plakatami
            return self.send_poster(a.get("u") or "")
        if self.headers.get("X-Picker") != "1":
            return self.send(403, {"error": "Brak nagłówka aplikacji"})
        if remote and self.command == "POST" and u.path in ONLY_HERE:
            return self.send(403, {"error": "To działa tylko na komputerze, na którym jest aplikacja."})
        if (self.command, u.path) not in PASSIVE:
            LIFE["used"] = time.monotonic()
        began, failed = time.monotonic(), None
        try:
            if self.command == "GET" and u.path == "/api/odtwarzacz/film":
                return self.send_film(a)
            if self.command == "GET" and u.path == "/api/odtwarzacz/napisy":
                return self.send_subs(a)
            if self.command == "GET" and u.path == "/api/zrzuty/plik":
                self.send(200, *shot_image(a))
                failed = False
                return
            if self.command == "GET" and u.path == "/api/manga/strona":
                self.send(200, *manga_page(a))
                failed = False
                return
            if self.command == "POST" and u.path == "/api/manga/plik":
                self.send(200, self.receive_manga(a))
                return
            if u.path == "/api/wydajnosc/strona":
                wydajnosc.strona(body, remote)
                return self.send(200, {})
            self.send(200, self.route(self.command, u.path, a, body))
            failed = False
        except (AppError, odtwarzacz.BladOdtwarzacza, zdalny.BladZdalny, kontrola.Blad, dekoder.BladDekodera, zrzuty.BladZrzutu, offline.BladOffline, notatki.Blad, manga.BladMangi, anime.BladAnime) as e:
            self.send(400, {"error": str(e)})
        except (OSError, ValueError) as e:
            failed = True
            self.send(502, {"error": explain(e)})
        except Exception as e:
            failed = True
            self.send(500, {"error": f"Nieoczekiwany błąd: {explain(e)}"})
        finally:        # odmowy z komunikatem dla uzytkownika (400) nie mowia nic o szybkosci
            if failed is not None and u.path not in UNTIMED:
                wydajnosc.api(("" if self.command == "GET" else "zapis: ") + u.path[5:], time.monotonic() - began, failed)

    def send_poster(self, url):
        if not plakaty.dozwolony(url):
            return self.send(404, "", "text/plain")
        found = plakaty.daj(url)
        self.send_response(200 if found else 302)
        if found:
            self.send_header("Content-Type", found[1])
            self.send_header("X-Content-Type-Options", "nosniff")
        else:       # jeszcze go nie ma: przegladarka idzie prosto do zrodla
            self.send_header("Location", urllib.parse.quote(url, safe=":/?&=%+,;@~!$'()*"))
        self.send_header("Content-Length", str(len(found[0]) if found else 0))
        self.send_header("Cache-Control", "private, max-age=604800" if found else "no-store")
        self.end_headers()
        if found:
            self.wfile.write(found[0])

    def start_stream(self, ctype):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

    def receive_manga(self, a):
        """Plik przychodzi jako sama tresc zadania i idzie od razu na dysk, bo tom potrafi miec kilkaset MB."""
        size = int(self.headers.get("Content-Length") or 0)
        left = [size]
        self.connection.settimeout(120)

        def read(n):
            data = self.rfile.read(n)
            left[0] -= len(data)
            return data
        try:
            path, had = manga.przyjmij(manga.pozycja(manga_dir(), a, clean), read, size)
        finally:        # bez odebrania reszty przegladarka zamiast komunikatu pokazalaby zerwane polaczenie
            try:
                while left[0] > 0 and read(min(1 << 20, left[0])):
                    pass
            except OSError:
                pass
        manga.RUCH.set()
        rel = path.relative_to(manga_dir()).as_posix()
        return {"file": rel, "series": rel.split("/")[0], "had": had}

    def send_film(self, a):
        """Strumien bez konca znanego z gory. Gdy strona przestaje czytac, ffmpeg czeka, a gdy sie rozlaczy, znika."""
        path, began = player_file(a.get("path")), time.monotonic()
        proc, log = odtwarzacz.film(path, max(0.0, float(a.get("t") or 0)), int(a.get("a") or -1), a.get("v") == "h264", int(a.get("q") or 0))
        odtwarzacz.jeden_strumien(str(a.get("s") or "")[:40], proc, self.connection)
        try:
            data = proc.stdout.read(1 << 12)
            if not data:
                raise odtwarzacz.BladOdtwarzacza("Nie udało się odczytać filmu od tego miejsca.")
            wydajnosc.api("odtwarzacz/film", time.monotonic() - began)
            self.start_stream("video/mp4")
            while data:
                self.wfile.write(data)
                data = proc.stdout.read1(1 << 18)
        except (ConnectionError, TimeoutError):     # przewinieto albo zamknieto odtwarzacz
            pass
        finally:
            if odtwarzacz.koniec_strumienia(proc):      # zastapiony nowszym, wiec blad ffmpeg nic nie znaczy
                proc.kill()
            elif proc.poll() is None:
                proc.kill()
            elif proc.returncode:
                log.seek(0)
                print("Odtwarzacz:", Path(path).name, log.read()[-300:].decode("utf-8", "replace").strip())
            proc.stdout.close()
            proc.wait()
            log.close()

    def send_offline(self, nr):
        """Gotowy plik jako zalacznik. Z czescia pliku (Range), zeby przerwane pobieranie dalo sie wznowic."""
        x = offline.plik(nr)
        if not x and offline.zmienia_sie(nr):
            return self.send(503, "Plik jeszcze się przygotowuje. Spróbuj za chwilę.", "text/plain")
        if not x:
            return self.send(404, "Tego pliku już nie ma. Przygotuj go w Komado jeszcze raz.", "text/plain")
        size, tag, name = os.path.getsize(x["file"]), f'"{x.get("tag") or x["id"]}"', clean(x["name"]) + offline.koncowka(x)
        part = offline.zakres(self.headers.get("Range"), size) if self.headers.get("If-Range", tag) == tag else None
        if part is False:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        a, b = part or (0, size - 1)
        self.send_response(206 if part else 200)
        self.send_header("Content-Type", "video/mp4" if name.endswith(".mp4") else "video/x-matroska")
        self.send_header("Content-Length", str(b - a + 1))
        if part:
            self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("ETag", tag)
        self.send_header("Cache-Control", "private, no-cache")
        ascii_name = re.sub(r"[^ -~]|[%\"\\\\]", "_", name)
        self.send_header("Content-Disposition", f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{urllib.parse.quote(name)}")
        self.end_headers()
        self.connection.settimeout(600)     # uspiony iPad nie trzyma polaczenia bez konca
        try:
            offline.wyslij(x, a, b, self.wfile.write)
        except (ConnectionError, TimeoutError):     # przerwane pobieranie
            pass
        self.close_connection = True

    def send_subs(self, a):
        """Kwestie po jednej w wierszu, od razu gdy ffmpeg na nie trafi."""
        film = player_file(a.get("path"))
        proc, start = odtwarzacz.napisy_od(film, str(a.get("s")), max(0.0, float(a.get("t") or 0)))
        try:
            self.start_stream("application/x-ndjson; charset=utf-8")
            for cue in odtwarzacz.kwestie(proc.stdout, start, film):
                self.wfile.write(json.dumps(cue, ensure_ascii=False).encode() + b"\n")
        except (ConnectionError, TimeoutError):
            pass
        finally:
            proc.kill()
            proc.stdout.close()
            proc.wait()

    def route(self, method, path, a, body):
        kind = "series" if (a.get("kind") or body.get("kind")) == "series" else "movie"
        key = (method, path)
        if key == ("GET", "/api/state"):
            cfg, info = load_config(), LIFE["info"]
            LIFE["info"] = ""       # pokazujemy raz
            # adresy dodatkow moga zawierac prywatne klucze, wiec UI dostaje same nazwy
            return {"addons": [x["name"] for x in cfg["addons"]], "movie_dir": cfg["movie_dir"],
                    "series_dir": cfg["series_dir"], "anime_dir": cfg["anime_dir"], "warn": cfg.get("warn", ""), "sub_lang": cfg["sub_lang"],
                    "sub_mode": cfg["sub_mode"], "sub_src": cfg["sub_src"], "tv_dir": cfg["tv_dir"], "tv_auto": cfg["tv_auto"], "shot_dir": cfg["shot_dir"] or default_shots(cfg),
                    "parallel": cfg["parallel"], "info": info, "notify": cfg["notify"] if powiadomienia.DOSTEPNE else None, "background": skrot.W_TLE,
                    "sub_have": [k for k in SUB_FIELDS if cfg["napisy"].get(k)], "sub_ready": subs_ready(cfg), "tlumacz": cfg["tlumacz"],
                    "jellyfin": cfg["jellyfin"].get("url", ""), "tmdb": bool(cfg["tmdb"].get("klucz")),
                    "anilist": cfg["anime"].get("anilist", "")}
        if key == ("POST", "/api/quit"):
            quit_app()
            return {}
        if key == ("GET", "/api/zdalny"):
            return zdalny.stan(PORT)
        if key == ("POST", "/api/zdalny"):
            (zdalny.wlacz if body.get("on") else zdalny.wylacz)(PORT, save_remote)
            return zdalny.stan(PORT)
        if key == ("GET", "/api/dekoder"):
            return dekoder.stan()
        if key == ("POST", "/api/dekoder"):
            return dekoder.rozkaz(body)
        if key == ("GET", "/api/search"):
            return search_all(a["q"]) if a.get("kind") == "all" else search_anime(a["q"]) if a.get("kind") == "anime" else wyszukiwarka.szukaj(kind, a["q"])
        if key == ("GET", "/api/przegladaj"):
            try:
                return przegladanie.lista(a.get("kind", "movie"), a.get("g", ""), a.get("y", ""), int(a.get("o") or 0), a.get("k") or "popularne", int(a.get("od") or 0))
            except anime.BladAnime as e:
                raise AppError(str(e))
        if key == ("GET", "/api/anime/sezon"):
            return anime_season(a["pora"], int(a["rok"]))
        if key == ("GET", "/api/anime/tytul"):
            return anime_title(int(a["nr"]))
        if key == ("GET", "/api/episodes"):
            return episodes(a["id"])
        if key == ("GET", "/api/opisy"):
            return polish_overviews(a["id"], int(a["season"]))
        if key == ("GET", "/api/streams"):
            return find_streams(kind, a["id"])
        if key == ("GET", "/api/watchlist"):
            return watchlist(a.get("refresh") == "1")
        if key == ("GET", "/api/postep"):
            return sync_state()
        if key == ("POST", "/api/postep"):
            return sync_action(body)
        if key == ("POST", "/api/anime"):
            return save_anime(body)
        if key == ("POST", "/api/watchlist"):
            save_watchlist(str(body.get("url") or ""))
            return {}
        if key == ("GET", "/api/obserwowane"):
            return followed(a.get("refresh") == "1")
        if key == ("POST", "/api/obserwowane"):
            return follow(body)
        if key == ("GET", "/api/biblioteka"):
            biblioteka.odswiez(library_dirs)
            shelf, seen = biblioteka.spis(), odtwarzacz.obejrzane()
            for x in shelf["items"]:
                x["seen"] = seen.get(x["key"], [])
            return {**shelf, "no_subs": len(kontrola.czekajace())}
        if key == ("POST", "/api/biblioteka/oznacz"):
            mark_watched([str(p) for p in body["paths"]], bool(body.get("on")))
            return {}
        if key == ("POST", "/api/biblioteka/odswiez"):
            biblioteka.odswiez(library_dirs, wymus=True)
            return {}
        if key == ("GET", "/api/biblioteka/pozycja"):
            return library_item(a["key"])
        if key == ("POST", "/api/biblioteka/popraw"):
            return library_fix(body)
        if key == ("GET", "/api/historia"):
            return watch_history(a.get("refresh") == "1")
        if key == ("GET", "/api/podsumowanie"):
            return year_summary(int(a.get("rok") or 0), a.get("hurt") == "1")
        if key == ("GET", "/api/sagi"):
            return saga_list()
        if key == ("GET", "/api/saga"):
            return saga_show(a["id"], a.get("stan") == "1")
        if key == ("GET", "/api/sagi/film"):
            return saga_of([i for i in a["ids"].split(",") if i][:20])
        if key == ("GET", "/api/premiery"):
            return premieres(a.get("section", "film"))
        if key == ("POST", "/api/premiery"):
            return premieres_change(body)
        if key == ("GET", "/api/premiery/anime"):
            return premiere_anime(int(a["nr"]))
        if key == ("GET", "/api/rekomendacje"):
            return recommend(a.get("section", "film"), a.get("source"), [i for i in a.get("ids", "").split(",") if i])
        if key == ("GET", "/api/rekomendacje/film"):
            return persuade(a.get("section", "film"), a["key"])
        if key == ("GET", "/api/rekomendacje/listy"):
            return title_lists()
        if key == ("POST", "/api/rekomendacje/listy"):
            return title_lists(body)
        if key == ("POST", "/api/rekomendacje/planowane"):
            return plan_manga(str(body.get("key") or ""))
        if key == ("POST", "/api/rekomendacje/pomin"):
            rekomendacje.pomin(str(body["key"]) if body.get("key") else None)
            return {}
        if key == ("GET", "/api/biblioteka/foldery"):
            return library_folders()
        if key == ("POST", "/api/biblioteka/foldery"):
            return library_folders(body)
        if key == ("GET", "/api/biblioteka/obejrzane"):
            return cleanup()
        if key == ("POST", "/api/biblioteka/obejrzane"):
            return cleanup(body)
        if key == ("GET", "/api/kontrola"):
            return {**kontrola.spis(int(a.get("v") or 0)), "marks": czyszczenie.stan()}
        if key == ("GET", "/api/pomylone"):
            return pomylone.spis()
        if key == ("POST", "/api/pomylone"):
            pomylone.rozkaz(body.get("do"), [str(x) for x in body.get("ids") or []])
            return {}
        if key == ("GET", "/api/znaki"):
            return czyszczenie.lista()
        if key == ("POST", "/api/znaki"):
            czyszczenie.rozkaz(body.get("do"))
            return {}
        if key == ("GET", "/api/kontrola/pliki"):
            return kontrola.stany(biblioteka.sciezki(a["key"]))
        if key == ("GET", "/api/wydajnosc"):
            return wydajnosc.zestawienie(int(a.get("dni") or 7))
        if key == ("GET", "/api/wydajnosc/raport"):
            return {"text": wydajnosc.raport(int(a.get("dni") or 7))}
        if key == ("POST", "/api/wydajnosc"):
            wydajnosc.wyczysc()
            return {}
        if key == ("POST", "/api/kontrola"):
            kontrola.rozkaz(body.get("do"), [str(x) for x in body.get("paths") or []])
            return {}
        if key == ("POST", "/api/biblioteka/usun"):
            return library_delete(body)
        if key == ("POST", "/api/biblioteka/pokaz"):
            return show_file(body)
        if key == ("GET", "/api/manga"):
            return manga_list()
        if key == ("GET", "/api/manga/seria"):
            return manga.seria(manga_dir(), a.get("name"))
        if key == ("GET", "/api/manga/tom"):
            return manga.otwarty(manga_dir(), a.get("file"))
        if key == ("GET", "/api/manga/postep"):
            x = manga.DANE["postep"].get(a.get("file")) or {}
            return {"page": x.get("p", 0), "frac": x.get("f", 0), "at": x.get("at", 0)}
        if key == ("GET", "/api/manga/anilist"):
            return manga_lists(a.get("refresh") == "1")
        if key == ("GET", "/api/manga/szukaj"):
            return {"items": [manga.skrot(m) for m in manga.szukaj(str(a.get("q") or ""))]}
        if key == ("POST", "/api/manga/nazwy"):
            return {"names": [manga.nazwa_serii(os.path.splitext(str(x))[0]) for x in body.get("names") or []]}
        if key == ("POST", "/api/manga"):
            return manga_action(body)
        if key == ("POST", "/api/manga/folder"):
            return manga_config(body)
        if key == ("POST", "/api/manga/pokaz"):
            biblioteka.odslon(str(manga.sciezka(manga_dir(), body.get("file"))), True)
            return {}
        if key == ("POST", "/api/zrzut"):
            return shot_save(body)
        if key == ("GET", "/api/zrzuty"):
            return {"items": zrzuty.lista(shot_dir())}
        if key == ("POST", "/api/zrzut/usun"):
            return shot_delete(body)
        if key == ("POST", "/api/zrzut/pokaz"):
            biblioteka.odslon(zrzuty.sciezka(shot_dir(), body.get("file")), True)
            return {}
        if key == ("POST", "/api/zrzuty"):
            return shot_config(body)
        if key == ("POST", "/api/odtwarzacz/otworz"):
            return player_open(body)
        if key == ("GET", "/api/odtwarzanie"):
            return playback_settings()
        if key == ("POST", "/api/odtwarzanie"):
            return playback_save(body)
        if key == ("GET", "/api/offline"):
            return offline.lista(bool(a.get("miejsca")))
        if key == ("GET", "/api/offline/opcje"):
            return offline_options(a.get("path"))
        if key == ("POST", "/api/offline"):
            return offline_add(body)
        if key == ("POST", "/api/offline/usun"):
            offline.usun(body.get("id"))
            return {}
        if key == ("POST", "/api/odtwarzacz/blad"):
            odtwarzacz.zglos_bledy(body)
            return {}
        if key == ("GET", "/api/odtwarzacz/odcinki"):       # tylko pobrane; tytuly i zdjecia strona bierze z /api/episodes
            return [{"season": s, "episode": e, "path": f, **odtwarzacz.pozycja(f)} for s, e, f in odtwarzacz.odcinki(player_file(a.get("path")))]
        if key == ("GET", "/api/notatka"):
            return notatki.info(player_file(a.get("path"))) or {}
        if key == ("POST", "/api/notatka"):
            return notatki.notatka(player_file(body.get("path")), str(body.get("co")), bool(body.get("ok")))
        if key == ("GET", "/api/odtwarzacz/segmenty"):
            return odtwarzacz.segmenty(player_file(a.get("path")))
        if key == ("POST", "/api/odtwarzacz/pozycja"):
            path = player_file(body.get("path"))
            if "ago" not in body or not odtwarzacz.nowsza(path, body["ago"]):      # aplikacja na Maca przysyla miejsca z ogladania bez internetu
                if body.get("done") and not body.get("end") and not odtwarzacz.pozycja(path)["done"]:      # obejrzane bez internetu, a potem zaczete od nowa
                    odtwarzacz.zapisz_pozycje(path, float(body["dur"]), float(body["dur"]), True)
                odtwarzacz.zapisz_pozycje(path, float(body["pos"]), float(body["dur"]), bool(body.get("end")))
            return {}
        if key == ("POST", "/api/odtwarzacz/przesuniecie"):
            odtwarzacz.zapisz_przesuniecie(player_file(body.get("path")), str(body.get("s") or ""), float(body["delay"]))
            return {}
        if key == ("GET", "/api/odtwarzacz/ostatnie"):
            return odtwarzacz.ostatnie()
        if key == ("POST", "/api/odtwarzacz/zapomnij"):
            odtwarzacz.zapomnij(str(body.get("key")))
            return odtwarzacz.ostatnie()
        if key == ("GET", "/api/tv/stan"):
            return przesylanie.stan()
        if key == ("POST", "/api/tv/szukaj"):
            if body.get("s"):       # napisy z duzego pliku czyta sie dlugo, wiec zaczynamy, zanim ktos wybierze telewizor
                przesylanie.przygotuj_napisy(player_file(body.get("path")), str(body["s"]))
            return przesylanie.dodaj_adres(str(body["ip"])) if body.get("ip") else przesylanie.szukaj()
        if key == ("GET", "/api/tv/pomoc"):
            return przesylanie.pomoc()
        if key == ("POST", "/api/tv/zapora"):
            return przesylanie.odblokuj()
        if key == ("POST", "/api/tv/start"):
            return przesylanie.zacznij({**body, "path": player_file(body.get("path"))})
        if key == ("POST", "/api/tv/rozkaz"):
            return przesylanie.rozkaz(body)
        if key == ("POST", "/api/library"):
            return in_library(body.get("items") or [])
        if key == ("POST", "/api/tmdb"):
            return save_tmdb(body)
        if key == ("POST", "/api/jellyfin"):
            return save_jellyfin(body)
        if key == ("GET", "/api/jobs"):
            keys = ("id", "label", "status", "error", "done", "total", "speed", "path", "step", "check", "note", "why", "src", "subs", "tv", "jf", "aud", "plan", "at",
                    "p_done", "p_total")
            return [{k: j.get(k) for k in keys} | job_why(j) | {"tid": (j.get("info") or {}).get("id", "")} for j in reversed(list(JOBS.values()))]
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
        if key == ("GET", "/api/partie"):
            return batch_list()
        if key == ("POST", "/api/partie"):
            return batch_action(body) if body.get("id") else new_batches(body)
        if key == ("GET", "/api/gdzie"):
            return {"folder": home_dir({"kind": kind, "id": a.get("id")})}
        if key == ("GET", "/api/miejsce"):
            return disk_space(a.get("folder"))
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
        if key == ("POST", "/api/forget/all"):
            return forget_all(body["ids"])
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
        if key == ("POST", "/api/notify"):
            save_notify(body)
            return {}
        if key == ("POST", "/api/tv"):
            save_tv(body)
            return {}
        if key == ("POST", "/api/tv/copy"):
            tv_again(JOBS[body["id"]])
            return {}
        if key == ("POST", "/api/subs/try"):
            return try_translation(body)
        if key == ("POST", "/api/subs/again"):
            subs_again(JOBS[body["id"]], bool(body.get("force")))
            return {}
        if key == ("POST", "/api/open"):
            if not re.fullmatch(r"[\w:.-]+", body["id"]) or not re.fullmatch(r"[\w:.-]*", body.get("video", "")):
                raise AppError("Nieprawidłowy identyfikator.")
            own = re.match(r"kitsu:\d+(?=:)", body.get("video") or "")      # sezon spoza Cinemeta ma w Stremio osobna strone
            open_stremio(f"stremio:///detail/{kind}/{own[0] if own else body['id']}/{body.get('video') or ''}")
            return {}
        raise AppError("Nieznana operacja")

    def do_GET(self):
        self.handle_req({})

    def do_POST(self):
        if self.path.split("?")[0] == "/api/manga/plik":       # tresc czyta receive_manga, po sprawdzeniu dostepu
            return self.handle_req({})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            return self.send(400, {"error": "Błędne dane"})
        self.handle_req(body)


# Karta otwiera sie od razu, a aktualizacja potrafi chwile potrwac. Kazda gotowa strona nie ma id="boot".
BOOT = r"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><title>Komado</title>
<style>:root{color-scheme:dark}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0f0e15;color:#f4f2fa;font:18px/1.5 "Segoe UI",system-ui,sans-serif}</style>
</head><body><p id="boot" role="status">Uruchamiam i sprawdzam aktualizacje…</p><script>
let n=0;const t=setInterval(async()=>{try{const r=await fetch('/');if(r.ok&&!(await r.text()).includes('id="boot"')){clearInterval(t);location.reload()}n=0}
catch{if(++n>40)document.getElementById('boot').textContent='Aplikacja się nie uruchomiła. Kliknij jej ikonę jeszcze raz.'}},700);
</script></body></html>"""


PAGE = r"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Komado</title>
<style>
@font-face{font-family:Jakarta;src:url(/czcionka-ext.woff2) format("woff2");font-weight:200 800;font-display:swap;unicode-range:U+0100-02BA,U+1E00-1E9F,U+20A0-20AB}
@font-face{font-family:Jakarta;src:url(/czcionka.woff2) format("woff2");font-weight:200 800;font-display:swap;unicode-range:U+0000-00FF,U+2000-206F,U+20AC,U+2122,U+2191-2193,U+2212}
:root{color-scheme:dark;--side:#0b0a11;--bg:#0f0e15;--card:#1b1926;--up:#272435;--line:#393549;--fg:#f4f2fa;--dim:#aaa5bd;--acc:#7650ee;--acc2:#b09cff;--bad:#ff9a9a;--ok:#f7cf4a}
*{box-sizing:border-box;min-width:0}[hidden]{display:none!important}
body{margin:0;height:100vh;height:100dvh;display:grid;grid-template:minmax(0,1fr) auto/216px minmax(0,1fr);overflow:hidden;background:var(--tlo,var(--bg));transition:background-color .5s;color:var(--fg);font:15px/1.45 Jakarta,"Segoe UI",system-ui,sans-serif;scrollbar-color:var(--line) transparent}
h1{font-size:25px;font-weight:600;line-height:1.2;margin:0}h2{font-size:18px;font-weight:600;margin:0}p{margin:0}a{color:var(--acc2)}
button,input,select,summary{font:inherit;color:inherit;background:var(--up);border:1px solid transparent;border-radius:10px;height:40px;padding:0 14px}
button,summary{cursor:pointer;white-space:nowrap;font-weight:500}button:hover,summary:hover{background:#343047}button:disabled{opacity:.45;cursor:default}
input,select{border-color:var(--line)}input::placeholder{color:#8f8aa3}select option{background:var(--up)}
:focus-visible{outline:2px solid var(--acc2);outline-offset:2px}
input[type=checkbox]{width:18px;height:18px;padding:0;margin:0;flex:none;accent-color:var(--acc)}
.main{background:var(--acc);color:#fff;font-weight:600}.main:hover{background:#8763f7}.bare{background:none}.sm,td button{height:34px;padding:0 12px;font-size:14px}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.grow{flex:1 1 200px}.gap{flex:1}.stack{display:flex;flex-direction:column;gap:12px}
.dim{color:var(--dim)}.s{font-size:14px}.err{color:var(--bad)}.own{color:var(--ok);font-size:14px}.ln{display:flex;align-items:center;gap:10px;min-height:32px;cursor:pointer}.fld{display:grid;gap:5px;font-size:14px;color:var(--dim)}.fld>*{color:var(--fg)}
nav{display:flex;flex-direction:column;gap:3px;padding:20px 10px 12px;overflow:auto}
nav>button{display:flex;align-items:center;gap:12px;height:44px;flex:none;background:none;color:var(--dim)}nav>button:hover{background:none;color:var(--fg)}nav>button[aria-current]{color:var(--fg);font-weight:700}nav svg{flex:none}nav i{margin-left:auto;font-style:normal;font-size:13px;color:var(--fg)}@media(min-width:761px){nav>.grp{margin-top:22px}}
.logo{display:flex;align-items:center;gap:11px;font-size:16px;font-weight:700;padding:0 11px 18px}.logo img{width:26px;height:26px}
#ub{display:grid;gap:9px;background:var(--card);border-radius:12px;padding:12px;margin-bottom:8px;font-size:14px}#ub b{font-weight:600;overflow-wrap:anywhere}
#sp{display:grid;gap:10px;padding:0 13px 12px;font-size:13px;color:var(--dim)}#sp>div{display:grid;gap:5px}#sp b{font-weight:600;color:var(--fg)}#sp progress{height:4px}.room{flex:1 0 100%;font-size:14px;color:var(--dim)}.room.err{color:var(--bad)}
main{overflow:hidden}.view{height:100%;display:flex;flex-direction:column;gap:14px;padding:22px 26px 0;overflow:hidden}.view h1{margin-right:8px}.fill{flex:1;overflow:auto;padding-bottom:18px;scrollbar-width:thin}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:20px 16px;align-content:start;padding:4px 4px 18px}
.tile{all:unset;box-sizing:border-box;cursor:pointer;display:flex;flex-direction:column;gap:2px;font-size:14px;line-height:1.35;white-space:normal}.tile:hover{background:none}.tile:hover .pst{outline:2px solid var(--fg)}.tile:focus-visible{outline:2px solid var(--acc2);outline-offset:4px;border-radius:10px}.tile b{font-weight:600;margin-top:8px;overflow-wrap:anywhere}
.pst{position:relative;display:grid;place-items:center;aspect-ratio:2/3;border-radius:10px;overflow:hidden;background:var(--up);color:var(--dim);font-size:14px;line-height:1.35;text-align:center;padding:10px;overflow-wrap:anywhere}.pst img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.bdg{position:absolute;top:8px;left:8px;width:22px;height:22px;border-radius:50%;background:var(--ok);color:#191406;display:grid;place-items:center;font-size:13px;font-weight:700;line-height:1}
table{width:100%;border-collapse:separate;border-spacing:0;font-size:14px}th{font-weight:400;color:var(--dim);text-align:left;position:sticky;top:0;background:#110f19;z-index:1;height:32px}th,td{padding:4px 12px 4px 0;border-bottom:1px solid #ffffff12}td{height:44px}td:last-child{text-align:right;padding-right:4px;white-space:nowrap}.n{white-space:nowrap;font-variant-numeric:tabular-nums}
td label{display:flex;align-items:center;gap:11px;cursor:pointer}td label img{width:24px;height:36px;object-fit:cover;border-radius:4px;flex:none;background:var(--up)}
#alb{background:var(--card);border-radius:12px;padding:6px 14px;min-height:48px}#alb b{font-weight:600}
#et{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,460px),1fr));gap:10px;align-content:start;padding:3px 3px 18px}
.ep{display:grid;grid-template:1fr auto/176px minmax(0,1fr);gap:4px 14px;padding:10px;background:var(--card);border:1px solid transparent;border-radius:12px}.ep:hover{border-color:var(--line)}.ep.on{background:var(--up);border-color:var(--acc2)}
.ep label{display:contents;cursor:pointer}.ep .tx{display:grid;gap:2px;align-content:start;font-size:14px}.ep b{font-size:15px;font-weight:600;line-height:1.3;overflow-wrap:anywhere}.ep .ds{line-height:1.4;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;overflow-wrap:anywhere}
.th{position:relative;aspect-ratio:16/9;border-radius:8px;overflow:hidden;background:var(--line);display:grid;place-items:center;font-size:26px;font-weight:700;color:var(--dim)}.th img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.ep.off .th{opacity:.5}
.ep .pc{position:relative;grid-row:1/3;align-self:start}.ep .pc input{position:absolute;z-index:1;top:7px;left:7px;width:20px;height:20px;box-shadow:0 0 0 3px #0f0e15b3;border-radius:4px}.ep .bdg{left:auto;right:7px;top:7px}
.ep .ft{display:flex;align-items:center;gap:10px;font-size:14px}.ep.on button{background:var(--line)}.ep .ft>span{flex:1;overflow-wrap:anywhere}.ep .ft small{display:block;font-size:13px;color:var(--dim)}
.chip{height:auto;min-height:40px;padding:6px 14px;text-align:left;line-height:1.3;background:none;border-color:var(--line)}.chip[aria-pressed=true]{background:var(--up);border-color:var(--acc2)}.chip small{display:block;font-size:13px;font-weight:400;color:var(--dim)}.tabs{display:flex;gap:4px}.tabs button{background:none;border:0;border-bottom:3px solid transparent;border-radius:0;color:var(--dim)}.tabs button:hover{color:var(--fg)}.tabs button[aria-selected=true]{color:var(--fg);border-color:var(--acc2);font-weight:600}
.chips{display:flex;gap:8px;flex-wrap:wrap}
.act{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:0 -26px;padding:12px 26px;background:var(--card)}
details{position:relative}summary{display:flex;align-items:center;list-style:none}summary::-webkit-details-marker{display:none}.pop{position:absolute;right:0;top:46px;z-index:6;width:300px;padding:16px;background:var(--up);border:1px solid var(--line);border-radius:14px;box-shadow:0 16px 40px #000a}.pop input:not([type=checkbox]),.pop select{background:var(--bg)}
dialog{border:0;padding:0;color:inherit;background:var(--bg)}dialog::backdrop{background:#07060bbf}
#dr{margin:0 0 0 auto;width:min(680px,100%);max-width:none;height:100vh;height:100dvh;max-height:none;overflow:hidden}#dr>div{height:100%;display:flex;flex-direction:column;gap:12px;padding:20px 22px 0}#dr .act{margin:0 -22px;padding:12px 22px}#dr .act input{flex:1 1 130px}#dgb{margin-left:auto}
#dimg{width:56px;flex:none;border-radius:6px;padding:4px;font-size:0}#own{background:var(--card);border-radius:12px;padding:8px 8px 8px 14px}
.str{height:auto;width:100%;display:grid;grid-template-columns:62px 80px 92px 1fr 1fr;gap:3px 10px;padding:10px 14px;margin-bottom:6px;text-align:left;background:var(--card);font-size:14px;font-weight:400;white-space:normal}.str[aria-pressed=true]{background:var(--up);border-color:var(--acc2)}.str .f{grid-column:1/-1;font-size:13px;color:var(--dim);overflow-wrap:anywhere}.str .t{display:none;white-space:pre-line}.str[aria-pressed=true] .t{display:block}
progress{display:block;width:100%;height:6px;border:0;border-radius:3px;background:var(--line);appearance:none;overflow:hidden}progress::-webkit-progress-bar{background:var(--line)}progress::-webkit-progress-value{background:var(--acc2);border-radius:3px}progress::-moz-progress-bar{background:var(--acc2)}
#bar{grid-column:1/-1;display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,2fr) auto minmax(0,auto);gap:20px;align-items:center;height:52px;border-radius:0;background:var(--card);text-align:left;font-size:14px;padding:0 22px}#bar b,#bar .dim{overflow:hidden;text-overflow:ellipsis}#bar .dim{max-width:420px}body[data-v=pobieranie] #bar{display:none}
.cols{display:grid;grid-template-columns:1.1fr 1fr;gap:36px;align-items:start}.job{display:grid;gap:7px;padding:12px 0;border-bottom:1px solid #ffffff12}.job b{overflow-wrap:anywhere;font-weight:600}.job .top{display:flex;gap:10px;align-items:center}.stages{display:flex;gap:4px 16px;flex-wrap:wrap;font-size:13px;color:var(--dim)}.stages .done{color:var(--ok)}.stages .now{color:var(--acc2);font-weight:600}
.two{flex:1;display:grid;grid-template-columns:230px minmax(0,1fr);gap:30px;overflow:hidden}.sec{display:block;width:100%;height:auto;padding:9px 13px;text-align:left;background:none;white-space:normal}.sec[aria-current]{background:var(--up)}.sec small{display:block;font-size:13px;font-weight:400;color:var(--dim);overflow-wrap:anywhere}.pan{max-width:740px;overflow:auto;padding:3px 6px 20px 3px;scrollbar-width:thin}
#tproba{padding:2px 0 8px 28px}#tpw{display:grid;grid-template-columns:1fr 1fr;gap:6px 18px;margin-top:10px}#tpw:empty{display:none}.src label{display:flex;align-items:flex-start;gap:9px;padding:4px 0}#srcs{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:6px 26px}.src .row{padding:4px 0 8px 28px}.src .row input{flex:1 1 100px}
#li dl{display:grid;grid-template-columns:auto 1fr;gap:5px 18px;margin:0;font-size:14px}#li dt{color:var(--dim)}#li dd{margin:0;overflow-wrap:anywhere}
#fix{border-radius:16px;background:var(--card);width:min(520px,calc(100% - 32px));padding:22px}
#msg{position:fixed;z-index:20;top:16px;left:50%;transform:translateX(-50%);max-width:min(720px,92vw);padding:11px 18px;border-radius:12px;background:#f4f2fa;color:#17141f;box-shadow:0 12px 34px #000b;font-size:14px;cursor:pointer}#msg.err{background:#ffd9d9;color:#4a0d12}#msg:empty{display:none}body.zdalnie .dom{display:none!important}
#up{position:fixed;z-index:15;top:16px;right:16px;width:min(340px,calc(100vw - 32px));padding:18px;background:var(--up);border:1px solid var(--acc);border-radius:14px;box-shadow:0 16px 40px #000a}#up p{margin:8px 0 0;overflow-wrap:anywhere}#up .row{margin-top:14px}
@media(max-width:1050px){.cols{grid-template-columns:1fr}.hide{display:none}}
@media(max-width:760px){.ep{grid-template-columns:120px minmax(0,1fr);column-gap:11px}body{grid-template:minmax(0,1fr) auto auto/minmax(0,1fr)}nav{grid-row:3;flex-direction:row;padding:4px;overflow:hidden}nav>button{flex:1;flex-direction:column;gap:2px;height:54px;font-size:10px;letter-spacing:-.02em;padding:4px 0;justify-content:center;position:relative}nav i{position:absolute;top:2px;right:16%}.logo,nav .gap,#sp{display:none}#ub{position:fixed;left:14px;right:14px;bottom:70px;z-index:5;box-shadow:0 10px 30px #000a}
main{grid-row:1}.view{padding:14px 14px 0;overflow:auto}.view .fill{flex:none;overflow:visible}#sn{flex:none!important;overflow:visible!important}#sn .chips{flex-wrap:nowrap;overflow:auto;max-width:100%;scrollbar-width:none}#sn .chip{flex:none}#wt td:nth-child(3){display:none}#bar>span:not(.n){display:none}.act{margin:0 -14px;padding:10px 14px;position:sticky;bottom:0;z-index:3}#dr .act input,.act .grow{flex:1 1 120px}.act select{flex:1 1 130px}.act>.lb,.m2{display:none}#bar{grid-row:2;height:42px;grid-template-columns:1fr auto;padding:0 14px}#bar progress,#bar .dim{display:none}
.two{grid-template-columns:minmax(0,1fr);gap:14px;overflow:visible;flex:none}.secs{display:flex;overflow:auto}.sec{width:auto;flex:none}.sec small{display:none}.str{grid-template-columns:repeat(3,1fr)}.str>span:nth-child(5){grid-column:2/-1}.grid{grid-template-columns:repeat(auto-fill,minmax(100px,1fr))}#clt img{display:none}td:last-child{white-space:normal;padding-right:0}td:last-child button{margin:2px 0}input,select{font-size:16px}.pop{position:fixed;top:auto;left:14px;right:14px;width:auto!important;margin-top:6px}}
/*PRZEGLADANIE*//*ODTWARZACZ*//*IKONY*//*NOTATKI*//*KADR*//*SERIAL*//*REKOMENDACJE*//*KALENDARZ*//*KONTROLA*//*WYDAJNOSC*//*PODGLAD*//*PODSUMOWANIE*//*TRYB_TV*/</style></head><body>
<nav aria-label="Widok"><div class="logo"><img src="/favicon.ico" alt="">Komado</div>
<button type="button" data-v="biblioteka"><svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M3 3v14M7.5 3v14M12 3.5l4.5 13"/></svg>Biblioteka</button>
<button type="button" data-v="seriale"><svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="2.5" y="6" width="15" height="11" rx="2"/><path d="M6.5 2.5L10 6l3.5-3.5"/></svg>Seriale<i id="on"></i></button>
<button type="button" data-v="watchlista"><svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M5 2.5h10v15l-5-4-5 4z"/></svg>Watchlista<i id="wn"></i></button>
<!--MANGA_MENU-->
<button class="grp" type="button" data-v=""><svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="8.5" cy="8.5" r="5.5"/><path d="M13 13l5 5"/></svg>Szukaj</button>
<!--REK_MENU-->
<button class="grp" type="button" data-v="pobieranie"><svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M10 2.5v10M5.5 8.5l4.5 4.5 4.5-4.5M3 17h14"/></svg>Pobieranie<i id="jn"></i></button>
<div class="gap"></div><div id="sp"></div><div id="ub" hidden><span>Jest nowa wersja: <b id="un"></b></span><button class="main sm" type="button" id="ug">Zaktualizuj</button></div>
<!--TV_MENU--><button type="button" data-v="ustawienia"><svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M2 6h9M15 6h3M2 14h3M9 14h9"/><circle cx="13" cy="6" r="2"/><circle cx="7" cy="14" r="2"/></svg>Ustawienia</button></nav>
<main>
<section class="view" id="vs" aria-label="Szukaj"><!--PRZEGLADANIE--></section>

<section class="view" id="title" hidden><div class="row"><button id="back" data-ic="back" type="button">Wróć</button><h1 id="tn"></h1><span class="gap"></span><button type="button" id="tfo"></button><button type="button" data-ic="more" data-mnu="tmn" popovertarget="tmn">Więcej</button><div class="mnu" popover id="tmn"><button type="button" id="tau"></button><button type="button" class="dom" id="os">Otwórz w Stremio</button></div></div>
<p class="dim" id="es" role="status"></p>
<div class="stack" id="sn" hidden style="flex:1;overflow:hidden"><div class="row" id="stb"><span class="chips" id="season"></span><span class="gap"></span>
<details id="pf"><summary id="ps"></summary><div class="pop stack"><h2>Jak dobierać źródła</h2><label class="fld">Wybieraj <select id="ws"><option value="stremio">jak w Stremio (anime: lekkie 1080p)</option><option value="mid">złoty środek</option><option value="pic">najlepszy obraz</option><option value="small">małe pliki</option></select></label>
<label class="fld">Jakość do <select id="wq"><option value="">bez limitu</option><option>2160p</option><option>1080p</option><option>720p</option></select></label>
<label class="fld">Najmniej seedów <input id="wm" type="number" min="0" max="999" value="5"></label>
<label class="fld" id="wpl">Pobieraj odcinki naraz <select id="wp"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option></select></label>
<label class="ln"><input type="checkbox" id="wl"> Tylko polskie</label></div></details><button class="main" type="button" id="find">Znajdź źródła</button></div>
<div class="chips" id="qs"></div><p class="s" id="ms" role="status" hidden></p>
<div class="row" id="alb"><label class="ln"><input type="checkbox" id="all"><b id="alt"></b></label><span class="dim s" id="aln"></span><button class="bare sm" type="button" id="none">Odznacz</button><label class="ln s" id="wbl" title="Źródła dla kilku odcinków, pobranie, potem źródła dla następnych. Działa dalej także po zamknięciu karty.">Pobieraj partiami po <select id="wb"><option>5</option><option>6</option><option>7</option><option>8</option><option>9</option><option>10</option><option value="0">wszystkie naraz</option></select></label><span class="gap"></span><span class="dim s" id="fs" role="status"></span></div>
<div class="fill" id="et"></div>
<div class="act" id="go"></div></div></section>

<section class="view" id="lbx" hidden aria-label="Watchlista"><div class="row" id="wtb"><h1>Watchlista</h1><span class="tabs" id="wsrcs" role="tablist" aria-label="Skąd jest watchlista"></span><span class="gap"></span><button type="button" id="wr" data-ic="again">Odśwież</button></div>
<div class="row"><span class="chips" id="wtabs"></span><p id="wm2" class="dim s" role="status">Wczytuję listę…</p></div><p id="wno" hidden><button class="main" type="button" id="wgoto">Połącz watchlistę</button></p>
<div class="fill" id="ww"><table><thead><tr><th style="width:32%">Tytuł</th><th>Jakość</th><th class="m2">Rozmiar</th><th class="m2">Seedy</th><th class="hide">Dźwięk</th><th class="m2">Źródło</th><th></th></tr></thead><tbody id="wt"></tbody></table><p style="padding-top:12px"><button type="button" id="more" hidden></button></p></div>
<div class="fill" id="wnow" hidden></div><div class="act" id="wgo" hidden></div></section>

<section class="view" id="obx" data-t="" hidden aria-label="Seriale"><div class="row" id="otb"><h1>Seriale</h1><!--KALENDARZ_ZAKLADKI--><span class="gap"></span><button type="button" id="or" data-ic="again">Sprawdź teraz</button></div>
<!--KALENDARZ_TIMER--><p id="om" class="dim s" role="status"></p>
<div class="fill" id="obf"><table id="ow"><thead><tr><th style="width:36%">Nowy odcinek</th><th>Jakość</th><th class="m2">Rozmiar</th><th class="m2">Seedy</th><th class="hide">Dźwięk</th><th class="m2">Źródło</th><th></th></tr></thead><tbody id="ot"></tbody></table><p style="padding-top:12px"><button type="button" id="omore" hidden></button></p>
<div id="osh" class="stack" style="padding-top:16px"></div></div>
<div class="act" id="ogo" hidden></div><!--KALENDARZ--></section>

<section class="view" id="lib" hidden aria-label="Biblioteka"><!--KADR--><div id="ll" style="display:contents"><div class="row"><h1>Biblioteka</h1><div id="lk" role="group" aria-label="Rodzaj"><button type="button" value="" aria-pressed="false">Wszystko<i></i></button><button type="button" value="series" aria-pressed="false">Seriale<i></i></button><button type="button" value="movie" aria-pressed="false">Filmy<i></i></button><button type="button" value="anime" aria-pressed="false">Anime<i></i></button></div><button type="button" id="lmo" data-mnu="lmv" popovertarget="lmv">Więcej<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 9 7 7 7-7"/></svg></button><div class="mnu" popover id="lmv"><button type="button" data-h="kolekcje">Kolekcje</button><button type="button" data-h="historia">Historia</button><button type="button" data-h="podsumowanie">Podsumowanie</button><button type="button" data-h="zrzuty">Zrzuty</button></div><span class="gap"></span><input id="lq" type="search" aria-label="Szukaj w bibliotece" placeholder="Szukaj w bibliotece"><button type="button" id="ltb" data-ic="filter" aria-controls="ltg">Filtry</button><button type="button" data-ic="more" data-mnu="lmn" popovertarget="lmn">Widok, foldery, napisy</button><div class="mnu" popover id="lmn"><label class="fld">Podział<select id="lgr"><option value="gatunki">Rzędy: gatunki</option><option value="dekady">Rzędy: dekady</option><option value="">Wszystkie razem</option></select></label><label class="fld">Kolejność<select id="ls"><option value="added">Ostatnio dodane</option><option value="name">Od A do Z</option><option value="year">Najnowsze</option><option value="rating">Najlepiej oceniane</option><option value="size">Największe</option></select></label>
<details id="lf"><summary>Foldery</summary><div class="pop stack"><div class="stack s" id="lfl"></div><button id="lfa" class="dom" type="button">Dodaj folder</button><p class="dim s">Foldery, do których pobiera aplikacja, dodają się same. Usunięcie folderu z tej listy nie kasuje plików.</p></div></details><button id="knb" type="button" title="Sprawdź i napraw napisy w całej bibliotece">Napisy</button><button id="pmb" type="button" title="Znajdź odcinki anime zapisane w złym sezonie">Pomylone sezony</button><button id="lr" type="button">Odśwież</button></div></div>
<div id="lb"><aside id="ltg" aria-label="Filtry"></aside><div class="fill" id="lc"><p class="dim s" id="lm" role="status"></p><div id="lh" class="hero_" hidden></div><div id="lo" hidden></div><div class="row" id="cln" hidden></div><div class="grid" id="lg"></div></div></div></div><div id="li" hidden style="display:contents"></div></section>

<section class="view" id="hi" hidden aria-label="Historia oglądania"><div class="row"><h1>Biblioteka</h1><span class="tabs" role="tablist" aria-label="Biblioteka"><button type="button" role="tab" aria-selected="false" data-h="biblioteka">Pobrane</button><button type="button" role="tab" aria-selected="false" data-h="kolekcje">Kolekcje</button><button type="button" role="tab" aria-selected="true" data-h="historia">Historia</button><button type="button" role="tab" aria-selected="false" data-h="podsumowanie">Podsumowanie</button><button type="button" role="tab" aria-selected="false" data-h="zrzuty">Zrzuty</button></span><input class="grow" id="hq" type="search" aria-label="Szukaj w historii" placeholder="Szukaj w historii"><select id="hk" aria-label="Rodzaj"><option value="">Filmy i seriale</option><option value="movie">Filmy</option><option value="series">Seriale</option></select><button type="button" id="hr" data-ic="again">Odśwież</button></div>
<p class="dim s" id="hm" role="status"></p><div class="fill"><div id="ht"></div><p style="padding-top:12px"><button type="button" id="hmore" hidden></button></p></div></section>
<!--PODSUMOWANIE-->

<!--REKOMENDACJE-->
<!--KONTROLA-->
<section class="view" id="cl" hidden aria-label="Obejrzane"><div class="row"><button type="button" id="clx" data-ic="back">Wróć</button><h1>Obejrzane</h1><span class="gap"></span><label class="ln s" id="clul" hidden>Konto w Jellyfin <select id="clu"></select></label></div>
<p class="dim s" id="clm" role="status"></p><div class="fill" id="clt"></div><div class="act" id="clgo" hidden></div></section>

<section class="view" id="dl" hidden aria-label="Pobieranie"><div class="row"><h1>Pobieranie</h1><span class="dim s" id="bg" hidden>Możesz zamknąć tę kartę. Pobieranie dokończy się w tle.</span><span class="gap"></span><button type="button" id="stopall" hidden></button></div>
<div class="fill"><div id="ofl" hidden></div><div id="parts" hidden style="margin-bottom:22px"></div><div class="cols"><div><h2>Trwa</h2><div id="jobs"></div></div><div><div class="row"><h2>Zakończone</h2><span class="gap"></span><button type="button" class="sm" id="endall" title="Czyści tylko listę. Pobrane pliki zostają na dysku." hidden>Usuń wszystko</button></div><div id="jobsf"></div></div></div></div></section>

<section class="view" id="st" hidden aria-label="Ustawienia"><h1>Ustawienia</h1><div class="two"><div class="secs" id="secs">
<button class="sec" type="button" data-s="dodatki">Dodatki<small id="ac"></small></button><button class="sec" type="button" data-s="napisy">Napisy<small id="nst"></small></button><button class="sec" type="button" data-s="odtwarzanie">Odtwarzanie<small>język dźwięku, wygląd napisów</small></button><button class="sec" type="button" data-s="telewizor">Telewizor<small id="tst"></small></button><button class="sec" type="button" data-s="zrzuty">Zrzuty ekranu<small id="zrst"></small></button><button class="sec" type="button" data-s="watchlista">Watchlista<small id="wst"></small></button><button class="sec" type="button" data-s="jellyfin">Jellyfin<small id="jst"></small></button><button class="sec" type="button" data-s="obejrzane">Obejrzane<small id="syst"></small></button><button class="sec" type="button" data-s="opisy">Polskie opisy<small id="ost"></small></button><button class="sec" type="button" data-s="zdalny">Dostęp zdalny<small id="zst"></small></button><button class="sec" type="button" data-s="dekoder">Komado na Samsunga<small id="dkst"></small></button><button class="sec" type="button" data-s="wydajnosc">Wydajność<small>napisy, strona, pobieranie</small></button><button class="sec" type="button" data-s="aplikacja">Aplikacja i aktualizacje<small id="ust"></small></button></div>
<div class="pan"><div class="stack" id="p_dodatki"><h2>Dodatki</h2><div class="stack" id="addons"></div>
<form class="row" id="af"><input class="grow" id="au" type="password" autocomplete="off" aria-label="Adres dodatku" placeholder="https://…/manifest.json"><button class="main">Dodaj</button></form>
<p class="dim s">W Stremio: Dodatki → przy dodatku „Udostępnij” → skopiuj link i wklej tutaj. Link może zawierać Twój prywatny klucz, więc jest ukryty i zapisywany w postaci zaszyfrowanej. Nie wysyłaj go nikomu.</p></div>
<form class="stack" id="nf"><div class="row"><h2 class="grow">Napisy</h2><label class="ln">Język <input id="nl" size="4" maxlength="5" aria-label="Kod języka"></label><button class="main">Zapisz</button></div><p class="dim s">Zaznaczone źródła są sprawdzane po kolei, aż napisy będą pasować do dźwięku. Pełne napisy, które są już w pliku, mają zawsze pierwszeństwo.</p>
<div id="srcs"></div><div id="tlum"></div><div id="tproba" hidden><button type="button" id="tpb">Wypróbuj na przykładowym dialogu</button><div id="tpw" class="s"></div></div><p class="dim s">Tłumaczy Gemini od Google: wiernie, bez zmieniania imion, „-san” i żartów na polskie. Klucz jest darmowy, z dziennym limitem. Gdy polskie napisy są, ale pod inną wersję odcinka, bierze ich tekst i ustawia go według angielskich. Ten sam klucz pisze streszczenia („Podsumowanie” przy odcinku), na osobnym limicie. Do Google trafia tytuł i tekst napisów, a w darmowej wersji Google może ich używać do ulepszania swoich usług.</p><p class="dim s">Klucze i hasła są zapisywane w postaci zaszyfrowanej. Puste pole oznacza „bez zmian”. Przy pierwszym filmie aplikacja doinstaluje AutoSubSync, co potrwa kilka minut.</p></form>
<!--ODTWARZACZ_UST-->
<form class="stack" id="tf"><h2>Telewizor</h2><p class="dim s">Kopiuje gotowe filmy na pendrive albo dysk USB, z którego odtworzysz je bez komputera. Dźwięk DTS, TrueHD i FLAC, którego telewizory Samsung nie odtwarzają, zamienia na Dolby Digital Plus. Dysk sformatuj jako exFAT.</p>
<div class="row"><input class="grow" id="td" aria-label="Dysk do telewizora" placeholder="Dysk USB, np. F:\ albo /Volumes/FILMY"><button type="button" class="dom" id="tb">Wybierz dysk</button></div>
<label class="ln"><input type="checkbox" id="ta"> Kopiuj automatycznie po każdym pobraniu</label><div><button class="main">Zapisz</button></div><p class="dim s">Zanim odłączysz dysk, wysuń go bezpiecznie w systemie.</p></form>
<form class="stack" id="zrf"><h2>Zrzuty ekranu</h2><p class="dim s">Ikona aparatu albo klawisz Z w odtwarzaczu zapisuje samą klatkę filmu w pełnej rozdzielczości: bez paska, przycisków i napisów, jako plik PNG.</p>
<label class="fld" for="zrd">Folder na zrzuty</label><div class="row"><input class="grow" id="zrd" required><button type="button" class="dom" id="zrb">Wybierz folder</button></div><div class="row"><button class="main">Zapisz</button><button type="button" id="zrx">Przywróć domyślny</button></div>
<p class="dim s">Każda seria i każdy film ma w nim swój podfolder. Zrzuty z iPada i innych komputerów też trafiają tutaj. Obejrzysz je i pobierzesz z dowolnego urządzenia w <a href="#zrzuty">Bibliotece, w „Zrzuty”</a>. Jeśli masz podłączony Jellyfin na tym komputerze, pokażą się też w nim, w bibliotece „Zrzuty ekranu”.</p></form>
<div class="stack" id="p_watchlista"><h2>Watchlista z Letterboxd</h2><form class="row" id="wf"><input class="grow" id="wu" type="password" autocomplete="off" aria-label="Link do watchlisty" placeholder="Link ze Stremboxd: https://…/manifest.json" required><button class="main">Połącz</button><button type="button" id="wx" hidden>Odłącz</button></form>
<p class="dim s">Pokazuje filmy z Twojej watchlisty Letterboxd. Na <a href="https://stremboxd.com/configure" target="_blank" rel="noreferrer">stremboxd.com</a> podaj swoją nazwę użytkownika i włącz „Watchlist”. Jeśli masz już ten dodatek w Stremio: Dodatki → przy Stremboxd „Udostępnij” → skopiuj link. Link jest zapisywany w postaci zaszyfrowanej.</p>
<form class="stack" id="alf" style="margin-top:16px"><h2>Watchlista z AniList</h2><p class="dim s">Pokazuje anime, które oglądasz albo planujesz obejrzeć. Aplikacja tylko odczytuje listę, a profil musi być publiczny. Pusta nazwa odłącza listę.</p>
<label class="fld">Nazwa użytkownika AniList<input id="aal" autocomplete="off"></label><div class="row"><button class="main">Zapisz</button></div></form></div>
<form class="stack" id="jf"><h2>Jellyfin</h2><p class="dim s">Pokazuje, co masz już w bibliotece, zapisuje pliki od razu w jej folderach i odświeża ją po każdym pobraniu.</p>
<label class="fld">Adres serwera<input id="ju" placeholder="http://127.0.0.1:8096" required></label><label class="fld">Klucz API<input id="jk" type="password" autocomplete="off"></label><div class="row"><button class="main">Połącz</button><button type="button" id="jx" hidden>Odłącz</button></div>
<p class="dim s">Klucz utworzysz w Jellyfin: Kokpit → <a id="jl" target="_blank" rel="noreferrer">Klucze API</a> → plus. Jest zapisywany w postaci zaszyfrowanej. Adres bez zmian działa, gdy Jellyfin jest na tym komputerze.</p></form>
<div class="stack" id="sy"><h2>Obejrzane</h2><p class="dim s">Połącz konta, a to, co obejrzysz w Komado, samo oznaczy się tam jako obejrzane. Historia z Jellyfina i Stremio pokazuje się też w Bibliotece.</p>
<h2>1. Jellyfin i Stremio</h2><p class="s" id="syj"></p><form class="row" id="sysf"><input class="grow" id="syse" type="email" autocomplete="off" aria-label="E-mail do Stremio" placeholder="E-mail do Stremio"><input class="grow" id="sysp" type="password" autocomplete="off" aria-label="Hasło do Stremio" placeholder="Hasło do Stremio"><button class="main">Połącz Stremio</button></form><div class="row" id="sysu" hidden></div><p class="dim s">Hasło służy tylko do zalogowania i nie jest zapisywane. Logowania są przechowywane w postaci zaszyfrowanej.</p>
<h2>2. Konto AniList, tylko dla anime</h2><form class="stack" id="syaf"><label class="fld">Client ID z AniList<input id="syac" inputmode="numeric" autocomplete="off"></label><p class="dim s">Na <a href="https://anilist.co/settings/developer" target="_blank" rel="noreferrer">anilist.co/settings/developer</a> kliknij „Create New Client”, wpisz dowolną nazwę, a w „Redirect URL”: <b>https://anilist.co/api/v2/oauth/pin</b>. Skopiuj tu „ID”, kliknij „Otwórz logowanie” i wklej kod, który pokaże AniList.</p>
<div class="row"><button type="button" id="syao">Otwórz logowanie</button><input class="grow" id="syat" type="password" autocomplete="off" aria-label="Kod z AniList" placeholder="Kod z AniList"><button class="main">Połącz AniList</button></div></form><div class="row" id="syau" hidden></div>
<h2>3. Obejrzane w Komado</h2><label class="ln"><input type="checkbox" id="syh"> Zapisuj na połączonych kontach to, co oglądam w Komado</label><p class="s" id="syhm" role="status"></p><div class="s" id="syhl"></div>
<h2>4. Obejrzane w Jellyfinie i Stremio na AniList</h2><p class="dim s">Dotyczy tylko anime. Aplikacja sprawdza to co kwadrans i nigdy nie cofa postępu.</p><p class="s" id="sym" role="status"></p><div class="row"><button type="button" id="syp">Pokaż, co zostanie zapisane</button><button class="main" type="button" id="syon" hidden>Włącz zapisywanie</button><button type="button" id="syoff" hidden>Wyłącz zapisywanie</button></div><div class="s" id="syl"></div></div>
<form class="stack" id="of"><h2>Polskie opisy</h2><p class="dim s">Pokazuje w bibliotece opisy filmów i seriali po polsku. Gdy polskiego opisu nie ma, zostaje angielski.</p>
<label class="fld">Klucz TMDB<input id="ok" type="password" autocomplete="off" required></label><div class="row"><button class="main">Zapisz</button><button type="button" id="ox" hidden>Usuń klucz</button></div>
<p class="dim s">Klucz jest darmowy. Załóż konto na <a href="https://www.themoviedb.org/signup" target="_blank" rel="noreferrer">themoviedb.org</a>, otwórz <a href="https://www.themoviedb.org/settings/api" target="_blank" rel="noreferrer">Ustawienia → API</a>, poproś o klucz do użytku osobistego i wklej go tutaj. Jest zapisywany w postaci zaszyfrowanej.</p>
<p class="dim s">This product uses the TMDB API but is not endorsed or certified by TMDB.</p></form>
<div class="stack" id="zd"><h2>Dostęp zdalny</h2><p class="dim s">Otwórz tę aplikację na laptopie poza domem: szukaj, pobieraj i oglądaj, a pliki zostają na tym komputerze. Łączy je Tailscale, czyli prywatna, szyfrowana sieć tylko między Twoimi urządzeniami. Aplikacja nie jest widoczna w internecie i wpuszcza tylko urządzenia zalogowane na Twoje konto.</p>
<p id="zm" role="status">Sprawdzam…</p><div class="row" id="za" hidden><input class="grow" id="zu" readonly aria-label="Adres do otwarcia na laptopie"><button class="main" type="button" id="zc">Kopiuj adres</button></div>
<div class="row dom" id="zb"></div><div class="dim s stack" id="zh" hidden><p><b>Na laptopie:</b> zainstaluj <a href="https://tailscale.com/download" target="_blank" rel="noreferrer">Tailscale</a>, zaloguj się na to samo konto i otwórz ten adres. Pierwsze otwarcie może potrwać kilkanaście sekund.</p><p><b>Ten komputer</b> musi być włączony i nie może się usypiać: w Windows wejdź w Ustawienia → System → Zasilanie i ustaw uśpienie na „Nigdy”. Ekran może się wyłączać. Po ponownym uruchomieniu trzeba się na nim zalogować.</p></div></div>
<!--DEKODER-->
<!--WYDAJNOSC-->
<form class="stack" id="uf"><h2>Aplikacja i aktualizacje</h2><div class="row"><p class="grow" id="ui"></p><button type="button" id="uc">Sprawdź teraz</button></div>
<label class="ln"><input type="checkbox" id="ua"> Instaluj nowe wersje bez pytania</label><label class="ln" id="asl" hidden><input type="checkbox" id="as"> Uruchamiaj razem z Windowsem</label>
<label class="ln" id="nol" hidden><input type="checkbox" id="no"> Powiadomienia Windows, gdy film lub sezon jest gotowy, pobieranie się nie uda albo wyjdzie nowy odcinek lub nowa wersja aplikacji</label>
<label class="fld">Token GitHub<input id="ut" type="password" autocomplete="off"></label><p class="dim s">Token jest potrzebny tylko wtedy, gdy repo jest prywatne. <a href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noreferrer">Utwórz token</a>, wybierz „Only select repositories” → stremiopobieracz oraz uprawnienie Contents: Read-only. Jest zapisywany w postaci zaszyfrowanej.</p>
<div class="row"><button class="main">Zapisz</button><button type="button" class="dom" id="quit" hidden>Wyłącz aplikację</button></div></form></div></div></section>
</main>
<button id="bar" type="button" hidden title="Pokaż szczegóły"></button>
<dialog id="dr" aria-labelledby="dn"><div><div class="row" style="flex-wrap:nowrap;align-items:flex-start"><div class="pst" id="dimg"></div><div class="gap" style="padding-left:6px"><h1 id="dn" style="font-size:21px"></h1><p class="dim s" id="dm"></p></div><button type="button" id="dx" data-ic="close">Zamknij</button></div>
<div class="row" id="own" hidden></div>
<div class="row"><input id="f" style="flex:1 1 130px" aria-label="Filtr" placeholder="Filtruj, np. 1080p"><select id="so" aria-label="Sortowanie"><option value="">Jak w Stremio</option><option value="rate">Złoty środek</option><option value="q">Najlepsza jakość</option><option value="seeds">Najwięcej seedów</option><option value="size">Najmniejsze</option></select><label class="ln s"><input type="checkbox" id="pl"> Tylko polskie</label><label class="ln s" id="otl" hidden><input type="checkbox" id="ot_"> <span id="otn"></span></label></div>
<div class="row" id="dsg" hidden></div><div class="fill"><p class="err s" id="de"></p><div id="streams"></div><div class="row"><span class="dim s gap" id="cnt" role="status" style="flex:1 1 200px"></span><button class="bare sm" type="button" id="csv">Eksportuj listę (CSV)</button><button class="bare sm dom" type="button" id="ds">Otwórz w Stremio</button></div></div>
<div class="act" id="dgo" hidden></div></div></dialog>
<dialog id="fix"></dialog>
<div id="up" role="dialog" aria-labelledby="uph" aria-describedby="upn" hidden><h2 id="uph">Jest nowa wersja</h2><p id="upn"></p><p class="dim s" id="upj" hidden>Trwa pobieranie. Zainstalujesz ją, gdy się skończy.</p><div class="row"><button class="main" type="button" id="upi">Zainstaluj</button><button type="button" id="upl">Później</button></div></div>
<!--ODTWARZACZ-->
<!--TRYB_TV-->
<div id="msg" role="status"></div>
<script>
//POMIAR
const $=i=>document.getElementById(i);let off=0,st={},cur=null,eps=[],list=[],req=0,openId=null;
const el=(t,p={},...c)=>{const e=Object.assign(document.createElement(t),p);e.append(...c);return e};
const DALEKO=document.body.classList.contains('zdalnie'),NIEMA='Nie mam połączenia z komputerem w domu. Sprawdź, czy jest włączony i czy Tailscale działa na obu urządzeniach.';
async function api(p,b){const done=POM.pytam(p);try{return await api_(p,b)}finally{done()}}
async function api_(p,b){let r;try{r=await fetch('/api/'+p,{method:b?'POST':'GET',headers:{'X-Picker':'1'},body:b?JSON.stringify(b):undefined})}
 catch{throw Object.assign(Error(DALEKO?NIEMA:'Aplikacja nie działa. Uruchom ją ponownie.'),{net:true})}
 const j=await r.json().catch(()=>{throw Object.assign(Error(DALEKO?NIEMA:'Aplikacja odpowiedziała niezrozumiale.'),{net:true})});if(!r.ok)throw Error(j.error);return j}
let msgT=0;
const msg=(t='',e)=>{const m=$('msg');clearTimeout(msgT);(document.querySelector('dialog[open]')||document.body).append(m);m.textContent=t;m.className=e?'err':'';if(t&&!t.endsWith('…'))msgT=setTimeout(()=>m.textContent='',e?15000:5000)};
$('msg').onclick=()=>msg();
const guard=f=>async(...a)=>{try{await f(...a)}catch(e){msg(e.message,1)}};
async function state(){st=await api('state');if(st.warn)msg(st.warn,1);else if(st.info)msg(st.info);for(const i of['bg','asl','quit'])$(i).hidden=!st.background;$('nol').hidden=st.notify===null;$('no').checked=!!st.notify;$('ac').textContent=st.addons.join(', ')||'brak';$('wp').value=st.parallel;prefs();
 $('nst').textContent=st.sub_ready?'język: '+st.sub_lang+', źródła: '+st.sub_src.length:'nieustawione';$('nl').value=st.sub_lang;sources();$('tst').textContent=st.tv_dir?st.tv_dir+(st.tv_auto?', automatycznie':''):'nieustawiony';$('td').value=st.tv_dir;$('ta').checked=st.tv_auto;$('zrst').textContent=$('zrd').value=$('odzd').textContent=st.shot_dir;$('jst').textContent=st.jellyfin?'połączony':'niepołączony';$('ju').value=st.jellyfin||'http://127.0.0.1:8096';$('jk').placeholder='Klucz API'+(st.jellyfin?': zapisany':'');$('jx').hidden=!st.jellyfin;jlink();
 $('aal').value=st.anilist;$('ost').textContent=st.tmdb?'włączone':'nieustawione';$('ok').placeholder='Klucz API albo token odczytu'+(st.tmdb?': zapisany':'');$('ox').hidden=!st.tmdb;
 $('addons').replaceChildren(...st.addons.map((n,i)=>el('div',{className:'row'},el('span',{className:'grow',textContent:n}),
 el('button',{textContent:'Usuń',onclick:guard(async()=>{await api('addon/remove',{index:i});await state()})}))))}
const SRC=[['animesub','AnimeSub.info','anime, polskie'],['napiprojekt','NapiProjekt','filmy i seriale, polskie'],
 ['napisy24','Napisy24','filmy i seriale, polskie',[['n24_login','Login'],['n24_haslo','Hasło']],'https://napisy24.pl'],
 ['opensubtitles','OpenSubtitles','wszystkie języki',[['api_key','Klucz API'],['login','Login (opcjonalnie)'],['haslo','Hasło']],'https://www.opensubtitles.com/consumers'],
 ['subdl','SubDL','wszystkie języki',[['subdl','Klucz API']],'https://subdl.com'],['subsource','SubSource','wiele języków, także polski',[['subsource','Klucz API']],'https://subsource.net'],
 ['subvault','SubVault','seriale, głównie angielskie'],['jimaku','Jimaku','anime, tylko japońskie',[['jimaku','Klucz API']],'https://jimaku.cc']];
const TLUM=[['tlumacz','Tłumacz anime z angielskiego','gdy polskich napisów nigdzie nie ma albo nie pasują',[['gemini','Klucz Gemini']],'https://aistudio.google.com/apikey','Weź klucz']];
function sources(){srcRows($('srcs'),SRC,id=>st.sub_src.includes(id));srcRows($('tlum'),TLUM,()=>st.tlumacz);$('tproba').hidden=!st.sub_have.includes('gemini')}
$('tpb').onclick=guard(async()=>{const b=$('tpb');b.disabled=true;msg('Tłumaczę przykładowy dialog, to może potrwać do kilku minut…');try{const r=await api('subs/try',{});$('tpw').replaceChildren(...r.lines.flatMap(([a,p])=>[el('span',{className:'dim',textContent:a}),el('span',{textContent:p||'(brak)'})]));msg('Gotowe.')}finally{b.disabled=false}});
function srcRows(box,rows,on){box.replaceChildren(...rows.map(([id,n,d,f,u,ut])=>{const c=el('input',{type:'checkbox',value:id,checked:on(id)}),
 k=el('div',{className:'row',hidden:!c.checked},...(f||[]).map(([k,t])=>{const i=el('input',{className:'grow',name:k,type:'password',autocomplete:'new-password',placeholder:t+(st.sub_have.includes(k)?': zapisane':'')});i.setAttribute('aria-label',n+': '+t);return i}),
 ...(u?[el('a',{href:u,target:'_blank',rel:'noreferrer',textContent:ut||'Załóż konto'})]:[]));c.onchange=()=>k.hidden=!c.checked;
 return el('div',{className:'src'},el('label',{className:'n'},c,el('span',{},el('b',{textContent:n}),el('span',{className:'dim',textContent:' '+d+(f?'':', bez konta')}))),...(f?[k]:[]))}))}
$('af').onsubmit=guard(async e=>{e.preventDefault();msg('Dodaję…');await api('addon',{url:$('au').value});$('au').value='';msg('Dodatek dodany.');await state();wreset();guard(wload)();found={};own={};model=null;table();if($('dr').open)load();osrc={};oset(ob)});
$('nf').onsubmit=guard(async e=>{e.preventDefault();msg('Sprawdzam i zapisuję…');const b={lang:$('nl').value,src:[...$('srcs').querySelectorAll('input[type=checkbox]:checked')].map(c=>c.value),tlumacz:!!$('tlum').querySelector('input:checked')};
 $('nf').querySelectorAll('.src input[name]').forEach(i=>b[i.name]=i.value);const r=await api('subs',b);await state();if(wany()){target($('wgo'),'movie_dir',wgo,()=>{},true);wtable()}if($('ogo').go){target($('ogo'),'series_dir',ogo,()=>{},true);otable()}msg('Napisy ustawione. '+r.note);if(!$('sn').hidden){target($('go'),'one_dir',goSeason,have);table()}});
function upd(u){$('ust').textContent=!u.version?'wersja robocza':u.need_token?'potrzebny token':u.available?'jest nowa wersja':u.error?'nie sprawdzono':'aktualna';
 $('ui').textContent=!u.version?'Ta kopia nie pochodzi z ZIP-a z GitHuba, więc nie aktualizuje się sama.':'Wersja '+u.version+'. '+(u.error||(u.rejected?'Najnowsza wersja nie uruchomiła się poprawnie, więc została poprzednia.':u.available?'Dostępna nowa: '+u.note:'To najnowsza wersja.'));
 $('ut').placeholder='Token GitHub'+(u.has_token?': zapisany':'');$('ua').checked=u.auto;$('as').checked=u.autostart;notice(u)}
// okienko o nowej wersji; „Później” chowa je do następnej wersji, a przycisk w menu zostaje
function notice(u){$('ub').hidden=!u.available;$('un').textContent=$('upn').textContent=u.note;up.nr=u.latest;$('up').hidden=!u.available||localStorage.upLater===u.latest;busyUp()}
const up={nr:''},busyUp=()=>{const b=J.some(j=>!fin.includes(j.status))||P.some(p=>p.state==='run');$('upj').hidden=!b;if(!up.on)$('upi').disabled=b};
$('upl').onclick=()=>{localStorage.upLater=up.nr;$('up').hidden=true};
const peek=()=>{if(!document.hidden&&!up.on)api('update').then(notice).catch(()=>{})};
setInterval(peek,3e4);document.addEventListener('visibilitychange',peek);
const update=async()=>upd(await api('update'));
$('uc').onclick=guard(async()=>{$('ust').textContent='sprawdzam…';upd(await api('update/check',{}))});
$('uf').onsubmit=guard(async e=>{e.preventDefault();upd(await api('update/config',{token:$('ut').value,auto:$('ua').checked,autostart:$('as').checked}));$('ut').value='';msg('Ustawienia aktualizacji zapisane.')});
$('no').onchange=guard(async()=>{const on=$('no').checked;await api('notify',{on});msg(on?'Powiadomienia włączone. Przykładowe powinno się właśnie pokazać.':'Powiadomienia wyłączone.')});
$('quit').onclick=guard(async()=>{await api('quit',{});msg('Aplikacja jest wyłączona. Włączysz ją ikoną na pulpicie.');off=-1e9});
$('ug').onclick=$('upi').onclick=guard(async()=>{const lock=v=>{up.on=v;$('ug').disabled=$('upi').disabled=v};lock(true);try{const old=(await api('update')).version;let down=false;msg('Instaluję nową wersję…');await api('update/install',{});
 for(let i=0;i<60;i++){await new Promise(r=>setTimeout(r,1000));try{const v=(await(await fetch('/api/update',{headers:{'X-Picker':'1'}})).json()).version;if(v&&(v!==old||down||i>20)){location.reload();return}}catch{down=true}}msg('Uruchom aplikację ponownie.',1)}catch(e){lock(false);throw e}});
setInterval(()=>update().catch(()=>{}),6e5);setTimeout(()=>update().catch(()=>{}),4e3);guard(update)();
$('tb').onclick=guard(async()=>{const r=await api('folder',{initial:$('td').value});if(r.folder)$('td').value=r.folder});
$('tf').onsubmit=guard(async e=>{e.preventDefault();await api('tv',{dir:$('td').value,auto:$('ta').checked});await state();last='';jobs();msg('Ustawienia telewizora zapisane.')});
const shotDir=async(dir,t)=>{await api('zrzuty',{dir});await state();msg(t||'Zrzuty będą się zapisywać w '+st.shot_dir)},shotPick=async()=>{const r=await api('folder',{initial:st.shot_dir});if(r.folder)await shotDir(r.folder)};
$('zrb').onclick=$('odzb').onclick=guard(shotPick);$('zrx').onclick=guard(()=>shotDir(''));$('zrf').onsubmit=guard(async e=>{e.preventDefault();await shotDir($('zrd').value)});
const jlink=()=>{const u=$('ju').value.trim().replace(/\/(web(\/.*)?)?$/,'');$('jl').href=(/^https?:\/\//.test(u)?u:'http://'+u)+'/web/#/dashboard/keys'};$('ju').oninput=jlink;
async function jset(b,t){const r=await api('jellyfin',b);$('jk').value='';await state();target($('go'),'one_dir',goSeason,have);if($('wgo').go)target($('wgo'),'movie_dir',wgo,()=>{},true);if(!$('sn').hidden)await have();if($('ogo').go)target($('ogo'),'series_dir',ogo,()=>{},true);await oload();await wload();msg((t+' '+r.note).trim())}
$('jf').onsubmit=guard(async e=>{e.preventDefault();msg('Łączę z Jellyfinem…');await jset({url:$('ju').value,key:$('jk').value},'Jellyfin połączony.')});
$('jx').onclick=guard(()=>jset({url:''},'Jellyfin odłączony.'));
async function tmdbSet(key,t){await api('tmdb',{key});$('ok').value='';await state();msg(t)}
// ---------- obejrzane anime ----------
let sy={},syT=0;const SYN={anilist:'AniList',stremio:'Stremio'};
const syRow=x=>el('div',{textContent:`${x.title}: ${x.from?'z odcinka '+x.from+' na '+x.to:'do odcinka '+x.to}`});
function syShow(r){sy=r;$('syst').textContent=r.on?r.error?'coś nie działa':'zapis na AniList włączony':[r.jellyfin&&'Jellyfin',r.stremio&&'Stremio'].filter(Boolean).join(' i ')||'nieustawione';
 for(const[s,f,u]of[['anilist','syaf','syau'],['stremio','sysf','sysu']]){$(f).hidden=!!r[s];$(u).hidden=!r[s];$(u).replaceChildren(el('span',{className:'grow',textContent:`✓ ${SYN[s]}: ${r[s]}`}),el('button',{type:'button',textContent:'Wyloguj',onclick:guard(async()=>syShow(await api('postep',{do:'out',service:s})))}))}
 $('syj').textContent=r.jellyfin?'✓ Jellyfin jest podłączony.':'Jellyfin podłączysz w Ustawieniach, w „Jellyfin”.';$('syp').disabled=!r.ready||r.busy;$('syp').hidden=r.on;$('syon').hidden=r.on||!syShow.seen;$('syoff').hidden=!r.on;
 $('sym').className=r.error?'err s':'s';$('sym').textContent=r.error||(r.on?r.busy?'Sprawdzam i zapisuję…':r.last?'Ostatnio sprawdzono o '+new Date(r.last*1000).toLocaleTimeString('pl',{hour:'2-digit',minute:'2-digit'})+'.':'Włączone.':r.ready?'Najpierw zobacz, co zostanie zapisane, a potem włącz.':'Połącz AniList oraz Jellyfin albo Stremio.');
 const h=r.here,and=l=>l.length>1?l.slice(0,-1).join(', ')+' i '+l.at(-1):l[0];$('syh').checked=h.on;$('syhm').className=h.error?'err s':'dim s';
 $('syhm').textContent=!h.on?'Wyłączone. Obejrzane odcinki są oznaczone tylko w Bibliotece.':!h.where.length?'Połącz co najmniej jedno konto.':h.error?`${h.error} W kolejce: ${h.waiting}. Aplikacja sama ponowi próbę.`:`Zapisuję tutaj: ${and(h.where)}.`+(h.waiting?` W kolejce: ${h.waiting}.`:'');
 $('syhl').replaceChildren(...(h.saved.length?[el('b',{textContent:'Ostatnio zapisane'}),...h.saved.map(x=>el('div',{textContent:`${x.name}${x.kind==='series'?`, sezon ${x.season}, odcinek ${x.episode}`:''}: ${and(x.gdzie)}`}))]:[]));
 if(r.on)$('syl').replaceChildren(...(r.wrote.length?[el('b',{textContent:'Ostatnio zapisane'}),...r.wrote.map(syRow)]:[]));
 clearTimeout(syT);if(location.hash==='#ustawienia/obejrzane')syT=setTimeout(()=>syLoad().catch(()=>{}),r.busy?2000:10000)}
async function syLoad(){syShow(await api('postep'))}
$('syao').onclick=()=>{const c=$('syac').value.trim();if(!/^\d+$/.test(c))return msg('Wpisz Client ID z AniList, czyli samą liczbę.',1);open('https://anilist.co/api/v2/oauth/authorize?client_id='+c+'&response_type=token','_blank','noopener')};
$('syaf').onsubmit=guard(async e=>{e.preventDefault();syShow(await api('postep',{do:'anilist',token:$('syat').value}));$('syat').value='';await state();wload().catch(()=>{});msg('AniList połączony.')});
$('sysf').onsubmit=guard(async e=>{e.preventDefault();msg('Loguję do Stremio…');syShow(await api('postep',{do:'stremio',email:$('syse').value,password:$('sysp').value}));$('sysp').value='';histLoad().catch(()=>{});msg('Stremio połączone.')});
$('syp').onclick=guard(async()=>{$('syp').disabled=true;$('syl').textContent='Sprawdzam, co masz obejrzane…';let r;try{r=await api('postep',{do:'preview'})}catch(e){$('syl').textContent='';throw e}finally{$('syp').disabled=false}
 $('syl').replaceChildren(...(r.error?[el('p',{className:'err',textContent:r.error})]:[]),el('b',{textContent:r.items.length?'Po włączeniu zapiszę:':'Wszystko jest już zapisane. Po włączeniu dopiszę kolejne odcinki.'}),...r.items.map(syRow));syShow.seen=true;$('syon').hidden=false});
$('syh').onchange=guard(async()=>{const on=$('syh').checked;syShow(await api('postep',{do:'here',on}));msg(on?'Zapisywanie obejrzanych włączone.':'Zapisywanie obejrzanych wyłączone.')});
$('syon').onclick=guard(async()=>{syShow(await api('postep',{do:'on'}));msg('Zapisywanie włączone.')});
$('syoff').onclick=guard(async()=>{syShow.seen=false;$('syl').replaceChildren();syShow(await api('postep',{do:'off'}));msg('Zapisywanie wyłączone.')});guard(syLoad)();
// ---------- dostep zdalny ----------
let zT=0;const zBtn=(t,f,c='main')=>el('button',{type:'button',className:c,textContent:t,onclick:guard(f)}),zSet=async on=>zShow(await api('zdalny',{on}));
function zShow(r){clearTimeout(zT);const on=r.state==='wlaczony',m=$('zm');$('zst').textContent=on?'włączony':'wyłączony';$('za').hidden=$('zh').hidden=!on;$('zu').value=r.url;m.className=r.error?'err':'';
 const get=()=>open('https://tailscale.com/download','_blank','noopener'),ok=()=>open(r.link,'_blank','noopener');
 const[t,...b]=r.busy?r.link?['Tailscale prosi o jednorazową zgodę na bezpieczny adres (HTTPS). Potwierdź ją na jego stronie, a reszta zrobi się sama.',zBtn('Otwórz stronę Tailscale',ok)]:['Włączam…']
  :r.state==='brak'?['Na tym komputerze nie ma jeszcze programu Tailscale. Zainstaluj go i zaloguj się, a potem wróć tutaj.',zBtn('Pobierz Tailscale',get)]
  :r.state==='rozlaczony'?['Tailscale jest zainstalowany, ale nie jest połączony. Otwórz go z ikony przy zegarze i zaloguj się.']
  :on?['Włączony. Adres do otwarcia na laptopie:',zBtn('Wyłącz',async()=>{await zSet(false);msg('Dostęp zdalny wyłączony.')},'')]
  :[r.error||'Tailscale działa na koncie '+r.login+'.',...(r.link?[zBtn('Otwórz stronę Tailscale',ok,'')]:[]),zBtn('Włącz',()=>zSet(true))];
 if(m.textContent!==t)m.textContent=t;const k=r.state+r.busy+r.link+r.error;if(zShow.k!==k){zShow.k=k;$('zb').replaceChildren(...b)}
 if(!on&&location.hash==='#ustawienia/zdalny')zT=setTimeout(zLoad,r.busy?1500:4000)}
async function zLoad(){try{zShow(await api('zdalny'))}catch(e){$('zm').className='err';$('zm').textContent=e.message;clearTimeout(zT);if(location.hash==='#ustawienia/zdalny')zT=setTimeout(zLoad,8000)}}
$('zc').onclick=guard(async()=>{$('zu').select();await navigator.clipboard.writeText($('zu').value);msg('Adres skopiowany.')});zLoad();
//DEKODER
$('of').onsubmit=guard(async e=>{e.preventDefault();msg('Sprawdzam klucz…');await tmdbSet($('ok').value,'Klucz zapisany. Polskie opisy pobierają się w tle.')});
$('ox').onclick=guard(()=>tmdbSet('','Klucz usunięty. Opisy będą po angielsku.'));
// dopisuje „w Jellyfin” przy tym, co jest w bibliotece
async function owned(k,l){if(!st.jellyfin||!l.length)return new Set;try{return new Set((await api('library',{items:l.map(m=>({key:m.id,kind:k,id:m.id,title:m.name,year:m.year}))})).have)}catch{return new Set}}
const mark=t=>el('span',{className:'own',textContent:t||'✓ w Jellyfin'});
// plakaty trzyma na dysku aplikacja (plakaty.py); z daleka szybciej jest prosto ze zrodla
const PLK=/^https:\/\/(images|live|episodes)\.metahub\.space\/|^https:\/\/(image\.tmdb\.org|s4\.anilist\.co|media\.kitsu\.(app|io))\//,local_=u=>PLK.test(u)&&!document.body.classList.contains('zdalnie')?'/plakat?u='+encodeURIComponent(u):u;
const pic=m=>{const d=el('div',{className:'pst',textContent:m.name});if(/^https?:/.test(m.poster)){const i=el('img',{src:local_(m.poster),alt:'',loading:'lazy'});i.onerror=()=>i.remove();d.append(i)}return d};
const yr=m=>m.name+(m.year?` (${m.year})`:'');
// filtr list: slowa w dowolnej kolejnosci, bez znakow i kresek nad literami; literowki dopiero, gdy nic nie pasuje dokladnie
const plain=t=>String(t||'').normalize('NFD').replace(/[\u0300-\u036f'’`]/g,'').replace(/[łŁ]/g,'l').toLowerCase().replace(/[^\p{L}\p{N}★.]+/gu,' ').trim();
const typo=(a,b)=>{const m=a.length<4?0:a.length<8?1:2;if(!m||a[0]!==b[0]||b.length<a.length-m)return false;let p=[...Array(b.length+1).keys()],o;
 for(let i=1;i<=a.length;i++){const c=[i];for(let j=1;j<=b.length;j++){c[j]=Math.min(p[j]+1,c[j-1]+1,p[j-1]+(a[i-1]!==b[j-1]));if(o&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])c[j]=Math.min(c[j],o[j-2]+1)}o=p;p=c}
 return Math.min(...p)<=m};
const sift=(l,q,text)=>{const w=plain(q).split(' ').filter(Boolean);if(!w.length)return l;const d=l.map(x=>{const t=plain(text(x));return[x,t,t.replace(/ /g,'')]}),j=w.join(''),
 f=d.filter(([,t,s])=>w.every(x=>t.includes(x))||j.length>3&&s.includes(j));return(f.length?f:d.filter(([,t])=>w.every(x=>t.includes(x)||t.split(' ').some(y=>typo(x,y))))).map(x=>x[0])};
// kafelki z plakatami: wyniki szukania i przegladanie; rodzaj piszemy tylko przy tytulach innych niz base
async function tiles(box,r,base,add){const t=r.map(m=>el('button',{className:'tile',type:'button',title:m.native&&m.native!==m.name?m.name+'\n'+m.native:m.name,onclick:guard(()=>pick(m.kind,m))},pic(m),el('b',{textContent:m.name}),el('span',{className:'dim',textContent:[m.year.replace(/[–-]$/,''),m.kind!==base&&(m.kind==='movie'?'film':'serial'),m.rating&&'★\u00a0'+dec(m.rating)].filter(Boolean).join(' · ')})));if(!add)box.replaceChildren();box.append(...t);
 const have=(i,x)=>{t[i].firstChild.append(el('span',{className:'bdg',textContent:'✓'}));t[i].append(mark(x))};
 const o=new Set((await Promise.all(['movie','series'].map(k=>owned(k,r.filter(m=>m.kind===k))))).flatMap(s=>[...s]));r.forEach((m,i)=>{if(o.has(m.id))have(i);else if(m.kind==='movie'&&J.some(j=>j.tid===m.id&&!fin.includes(j.status)))t[i].append(el('span',{className:'dim',textContent:'pobiera się'}));else if(onShelf(m.kind,m.id))have(i,'✓ pobrane')})}
//PRZEGLADANIE
// serial ma wlasny ekran, a film otwiera panel ze zrodlami nad tym, co widac
let serial=false,from='',back=null,epId='',sNo=null;
async function pick(k,m){if(k!=='series'){back=cur?.kind==='series'&&!cur.ep?cur:back;cur={kind:k,...m};return openDr()}
 const n=++req;cur={kind:k,...m};back=null;eps=[];reset();if(location.hash.length>1){from=location.hash;location.hash=''}else if(!serial)from='';serial=true;view();$('tn').textContent=yr(m);followBtn();
 owned(k,[m]).then(o=>{if(o.has(m.id)&&cur.id===m.id&&!$('tn').querySelector('.own'))$('tn').append(' ',mark())});
 $('es').textContent='Wczytuję odcinki…';let r;try{r=await api('episodes?id='+encodeURIComponent(m.id))}catch(e){if(n===req)$('es').textContent='';throw e}if(n!==req)return;eps=r;soon();
 $('es').textContent=eps.length?'':'Brak listy odcinków dla tego serialu.';if(!eps.length)return;await where('series',m.id);if(n!==req)return;sNo=eps.some(e=>e.season===m.season)?m.season:eps[0].season;fillEps()}
function fillEps(){$('season').replaceChildren(...[...new Set(eps.map(e=>e.season))].map(s=>{const b=el('button',{className:'chip',type:'button',textContent:s?'Sezon '+s:'Specjalne',onclick:()=>{if(s===sNo)return;sNo=s;fillEps()}});b.setAttribute('aria-pressed',s===sNo);return b}));
 reset();$('sn').hidden=false;target($('go'),'one_dir',goSeason,have);table();have();polish()}
$('back').onclick=()=>{req++;serial=false;if(from)location.hash=from;else view()};
const vid=()=>cur.ep?cur.ep.id:cur.kind==='series'?epId:cur.id,curEp=()=>cur.ep||eps.find(e=>e.id===epId);
const stremio=guard(()=>api('open',{kind:cur.kind,id:cur.id,video:vid()}));$('os').onclick=$('ds').onclick=stremio;
// ---------- panel ze zrodlami ----------
const onShelf=(k,id)=>shelf.find(m=>m.kind===k&&m.id===id);
async function openFile(k,id,e,folder){const s=onShelf(k,id);if(!s)throw Error('Nie widzę tego pliku na tym komputerze.');const m=await api('biblioteka/pozycja?key='+encodeURIComponent(s.key)),f=m.files.find(f=>!e||f.season===e.season&&f.episode===e.episode);
 if(!f)throw Error('Nie widzę tego pliku na tym komputerze.');await api('biblioteka/pokaz',{path:f.path,folder})}
const fileBtns=(k,id,e)=>onShelf(k,id)?[['Otwórz plik',false],['Pokaż w folderze',true]].map(([t,d])=>el('button',{type:'button',className:'sm dom',textContent:t,onclick:guard(()=>openFile(k,id,e,d))})):[];
function openDr(){const ser=cur.kind==='series',e=ser?curEp():null,c=cur,id=vid(),f=wall.films.find(f=>f.id===cur.id);
 $('dn').textContent=ser?e.episode+'. '+e.name:cur.name;$('dm').textContent=ser?`${cur.name}, ${e.season?'sezon '+e.season:'odcinki specjalne'}`:[cur.year,cur.runtime&&cur.runtime+' min'].filter(Boolean).join(', ');$('dimg').replaceChildren(...pic(cur).childNodes);
 const own=t=>{if(cur!==c||vid()!==id)return;$('own').hidden=!t;$('own').replaceChildren(el('span',{className:'own grow',textContent:t}),...fileBtns(c.kind,c.id,e))};
 own(ser?!c.ep&&here.has(epId)?'✓ '+had(e):'':f?.state==='have'?f.where==='jellyfin'?'✓ w Jellyfin':'✓ pobrane':onShelf('movie',cur.id)?'✓ pobrane':'');if(!ser&&$('own').hidden)owned('movie',[cur]).then(o=>{if(o.has(c.id))own('✓ w Jellyfin')});
 SAG.note($('dsg'),ser?'':c.id,()=>cur===c);$('f').value='';$('ot_').checked=localStorage.zrodlaInne==='1';$('otl').hidden=true;list=[];openId=null;$('de').textContent='';$('streams').replaceChildren();st.one_dir=st[ser?'series_dir':'movie_dir'];target($('dgo'),'one_dir',goOne);where(cur.kind,cur.id).then(f=>{if(cur===c)$('dgo').set(f)}).catch(()=>{});
 const then=g=>()=>{const s=list.find(s=>s.id===openId),v=vid();$('dr').close();g(v,s)};
 if(ser&&!c.ep)$('dgo').append(el('button',{type:'button',textContent:'Tylko ten odcinek',onclick:then((v,s)=>{own_(v,s)})}),el('button',{type:'button',textContent:'Dopasuj resztę sezonu',onclick:then((v,s)=>follow(v,s))}));
 $('dgo').append(el('button',{type:'button',id:'dgb',className:'main',onclick:()=>$('dgo').go()}));if(!$('dr').open)$('dr').showModal();$('dx').focus();return load()}
const own_=(v,s)=>{own[v]=s.id;sel.add(v);table()};
async function goOne(f,m,seen){const s=list.find(s=>s.id===openId),e=curEp()||{},ep=cur.ep;if(!s)return;const alts=spare(s,filtered(),hours(),$('ws').value),what=about(e);if(!await fit(seen,m,[s]))return;
 await api('download',{stream:s.id,alts,folder:f,sub:m,info:what});$('dr').close();msg('Dodano do pobierania.');jobs();if(ep)await oload();if(wany())await wload()}
$('dx').onclick=()=>$('dr').close();$('dr').onclick=e=>{if(e.target===$('dr'))$('dr').close()};
$('dr').onclose=()=>{req++;openId=null;epId='';if(back){cur=back;back=null}document.body.append($('msg'))};
const zr=r=>Object.assign(r.streams,{dub:r.dub}),none=(l,t)=>l?.dub?'tylko dubbing albo lektor':t;
async function load(){const n=++req,id=vid(),had_=cur.ep?osrc[id]?.l:cur.kind==='series'?found[id]:wsrc[id];let r=had_?.length&&{streams:had_,errors:[]};$('de').textContent='';$('dgo').hidden=true;
 if(!r){$('streams').replaceChildren();$('cnt').textContent='Szukam źródeł…';try{r=await api(`streams?kind=${cur.kind}&id=`+encodeURIComponent(id))}catch(e){if(n===req){$('cnt').textContent='';$('de').textContent=e.message}return}
  if(n!==req)return;if(cur.ep){osrc[id]={l:zr(r),t:Date.now()};otable()}else if(cur.kind==='series'){found[id]=zr(r);table()}}
 list=r.dub===undefined?r.streams:zr(r);openId=null;$('de').textContent=r.errors.length?'Nie odpowiedziały: '+r.errors.join('; '):'';draw()}
// bez wybranego sortowania zostaje kolejnosc z serwera: taka jak w Stremio, a przy anime najpierw lekkie 1080p
const shown=()=>{const o={rate:s=>rate(s,hours(),'mid'),q:s=>(QP[s.quality]||0)*1e6+sd(s),seeds:sd,size:s=>-(s.bytes||1e15)}[$('so').value],l=filtered();
 return o?l.map(s=>[o(s),s]).sort((a,b)=>(b[1].ok-a[1].ok)||b[0]-a[0]).map(x=>x[1]):l};
const filtered=()=>{const w=$('f').value.toLowerCase().split(/\s+/).filter(Boolean);return list.filter(s=>(!s.other||$('ot_').checked)&&(!$('pl').checked||s.polish)&&w.every(x=>(s.quality+' '+s.addon+' '+s.audio+' '+s.subs+' '+s.text).toLowerCase().includes(x)))};
// folder + napisy + okno wyboru folderu; box.go() uruchamia pobieranie z tymi ustawieniami
// Bez zmiany folderu strona wysyla pusty, a serwer sam wybiera Filmy, Seriale albo Anime. auto = rozne tytuly naraz.
const where=async(kind,id)=>st.one_dir=(await api(`gdzie?kind=${kind}&id=`+encodeURIComponent(id))).folder;
function target(box,k,go,changed=()=>{},auto=false){let mine=false;const i=el('input',{className:'grow',value:st[k]});i.setAttribute('aria-label','Folder');i.oninput=()=>{mine=true;st[k]=i.value};box.set=f=>{if(!mine){st[k]=i.value=f;diskLoad(f)}};i.onchange=()=>{diskLoad(i.value);changed()};
 const m=el('select',{onchange:()=>{st.sub_mode=m.value;box.say();table()}},...[['mkv','Jeden plik z napisami'],['srt','Napisy w osobnym pliku'],['nie','Bez napisów']].map(([v,t])=>el('option',{value:v,textContent:t})));m.value=st.sub_ready?st.sub_mode:'nie';m.setAttribute('aria-label','Napisy');
 box.go=guard(()=>go(mine?i.value:'',m.value,i.value));
 const line=el('span',{className:'room'});line.setAttribute('role','status');box.say=(l=box.items||[])=>{box.items=l;const[t,e]=roomTxt(room(i.value,m.value,l),l);if(line.textContent!==t)line.textContent=t;line.className='room'+(e?' err':'')};diskLoad(i.value);
 box.replaceChildren(line,...(auto?[el('span',{className:'dim s grow',textContent:'Każdy tytuł trafi do swojego folderu: Filmy, Seriale albo Anime.'})]:[...(box.id==='dgo'?[]:[el('span',{className:'dim s lb',textContent:'Zapisz w'})]),i,el('button',{type:'button',className:'dom',textContent:'Wybierz folder',onclick:guard(async()=>{const r=await api('folder',{initial:i.value});if(r.folder){mine=true;st[k]=i.value=r.folder;diskLoad(i.value);changed()}})})]),m)}
// ---------- miejsce na dysku ----------
let disk={};
async function diskLoad(f){const first=!disk[f];try{disk[f]=await api('miejsce?folder='+encodeURIComponent(f))}catch{delete disk[f]}
 const l=[['Filmy','movie_dir'],['Seriale','series_dir'],['Anime','anime_dir']].map(([t,k])=>[t,disk[st[k]],st[k]]).filter(x=>x[1]).filter((x,i,a)=>a.findIndex(y=>y[1].disk===x[1].disk)===i),one=l.length===1;
 $('sp').replaceChildren(...l.map(([t,d,f])=>{const left=d.free-d.queue,p=el('progress',{max:d.total||1,value:d.total-d.free});p.setAttribute('aria-label','Zajęte miejsce na dysku');
  return el('div',{title:f},el('span',{},(one||l.length<2?'Wolne: ':t+', wolne: '),el('b',{textContent:big(d.free)})),p,...(d.queue?[el('span',{className:left<0?'err':'',textContent:left<0?'Kolejce zabraknie '+big(-left):'Po kolejce: '+big(left)})]:[]))}));
 for(const b of['go','wgo','ogo','dgo','sgg'])$(b).say?.();if(first)table()}
const disks=()=>Promise.all([...new Set([st.movie_dir,st.series_dir,st.anime_dir])].filter(Boolean).map(diskLoad));
const big=n=>dec(n>=1000*2**30?(n/2**40).toFixed(1)+' TB':n>=10*2**30?Math.round(n/2**30)+' GB':n>=2**30?(n/2**30).toFixed(1)+' GB':Math.ceil(n/2**20)+' MB');
// ile zostanie po kolejce i tych plikach; subs = to samo, gdy przy wbudowaniu napisow najwiekszy plik jest na dysku dwa razy
function room(f,sub,l){const d=disk[f];if(!d)return null;const left=d.free-d.queue-sum(l);return{d,left,subs:left-Math.max(d.big,...(sub==='mkv'?l.map(s=>s.bytes):[0]))}}
function roomTxt(r,l){if(!r)return['',false];const q=r.d.queue?`, z czego kolejka zajmie jeszcze ok. ${big(r.d.queue)}`:'',free=`Wolne ${big(r.d.free)}${q}`;
 if(r.left<0)return[`Nie zmieści się, brakuje ok. ${big(-r.left)}. ${free}.`,true];if(!l.length)return[free+'.',false];
 if(r.subs<0)return[`Pliki się zmieszczą, ale do wbudowania napisów brakuje ok. ${big(-r.subs)}. ${free}.`,true];
 return[`${free}. Po pobraniu zostanie ${l.some(s=>!s.bytes)?'mniej niż':'ok.'} ${big(r.left)}.`,false]}
// -> ile plikow z poczatku listy pobrac; pyta tylko wtedy, gdy sie nie mieszcza
async function fit(f,sub,l){await diskLoad(f);const r=room(f,sub,l);if(!r||r.left>=0)return l.length;let n=0;while(n<l.length&&room(f,sub,l.slice(0,n+1)).subs>=0)n++;
 return new Promise(ok=>{const D=$('fix'),b=(t,v,c='')=>el('button',{type:'button',className:c,textContent:t,onclick:()=>{ok(v);D.close()}}),no=b('Anuluj',0);D.addEventListener('close',()=>ok(0),{once:true});
  D.replaceChildren(el('div',{className:'stack'},el('h2',{textContent:'Za mało miejsca na dysku'}),el('p',{textContent:`Do pobrania: ${l.some(s=>!s.bytes)?'ponad':'ok.'} ${big(sum(l))}. ${roomTxt(r,l)[0]}`}),el('p',{className:'dim s',textContent:'Miejsce zwolnisz w Bibliotece. Usunięte pliki trafiają do Kosza, więc trzeba go jeszcze opróżnić.'}),
   el('div',{className:'row'},el('span',{className:'gap'}),no,b('Pobierz mimo to',l.length),...(n?[b(`Pobierz tylko ${n} z ${l.length}`,n,'main')]:[]))));D.showModal();no.focus()})}
const about=e=>({id:cur.id,kind:cur.kind,title:cur.name,year:cur.year,season:e.season,episode:e.episode});
// ---------- ocena zrodel: obraz, seedy i rozmiar, kazde od 0 do 1 ----------
const QP={'2160p':1,'1440p':.88,'1080p':.8,'720p':.55,'576p':.35,'480p':.3},QS=[...Object.keys(QP),''];
const NEED={'2160p':10,'1440p':4,'1080p':2,'720p':1,'576p':.6,'480p':.5}; // ile GB na godzine wystarcza na dobry obraz w H.264
const WAGI={mid:[.4,.3,.3],pic:[.75,.2,.05],small:[.2,.25,.55]};
const sd=s=>s.ready?1e5:s.seeds_n??-1;
const hours=e=>((e||curEp()||cur).runtime||(cur.kind==='series'?45:115))/60;
// „jak w Stremio”: liczy sie tylko miejsce na liscie z serwera (find_streams); dodatkowe punkty za wydanie (najwyzej 1) nie zmieniaja kolejnosci
function rate(s,h,style){if(style==='stremio')return 1e4-s.pos;const gb=s.bytes/2**30/h,t=s.text+' '+s.filename;
 const need=(NEED[s.quality]||1)*(/x265|h\.?265|hevc|\bav1\b/i.test(t)?.6:1);
 let pic=(QP[s.quality]||.4)*(gb?Math.min(1,Math.max(.4,Math.sqrt(gb/need))):.8);if(/\b(hd)?cam(rip)?\b|telesync|\bhdts\b/i.test(t))pic*=.2;
 const seeds=s.ready?1:s.seeds_n===null?.3:Math.min(1,Math.log1p(s.seeds_n)/Math.log1p(100)),size=gb?1/(1+gb/4):.5,w=WAGI[style];
 return w[0]*pic+w[1]*seeds+w[2]*size+(s.team===2?.1:0)}
// zapasowe zrodla na wypadek awarii: nie wieksza jakosc, a polski dzwiek i napisy zostaja, jesli byly
const unfit=l=>l.every(s=>s.other)?'nie ma wydań grup fansubowych ani repacków':l.every(s=>s.other||s.sezon)?'żadne źródło nie potwierdza, że to ten sezon i odcinek':'nic nie spełnia warunków';
function spare(s,l,h,style){const rel=release(s);return l.filter(x=>x.id!==s.id&&x.ok&&!x.pack&&!x.other&&!x.sezon&&!(x.torrent&&x.torrent===s.torrent&&x.addon===s.addon)&&(!s.polish||x.polish)&&(QP[x.quality]||0)<=(QP[s.quality]||1)&&(x.ready||x.seeds_n!==0))
 .map(x=>[rate(x,h,style)+(rel&&release(x)===rel?1:0),x]).sort((a,b)=>b[0]-a[0]).slice(0,5).map(x=>x[1].id)}
// ---------- caly sezon ----------
let sel=new Set,found={},own={},here=new Set,lib=new Set,wantQ=null,model=null,run=0,busy=new Set;
function reset(){run++;sel=new Set;found={};own={};here=new Set;lib=new Set;wantQ=null;model=null;busy=new Set;$('sn').hidden=true;$('fs').textContent='';$('find').disabled=false}
const had=e=>lib.has(e.id)?'już w Jellyfin':'już na dysku';
const season=()=>eps.filter(e=>e.season===sNo);
const today=()=>new Date().toISOString().slice(0,10),future=e=>e.released?e.released>today():e.soon;
// odcinek bez daty i opisu, po ktorym nic jeszcze nie wyszlo, to zapowiedz (jesli katalog w ogole zna daty tego serialu)
function soon(){thumbs.clear();const nr=e=>e.season*1e5+e.episode,last=Math.max(-1,...eps.filter(e=>e.season&&e.released&&!future(e)).map(nr)),dated=eps.some(e=>e.season&&e.released);
 for(const e of eps)e.soon=!e.released&&!e.overview&&e.season>0&&dated&&nr(e)>last}
// obrazki przezywaja przerysowanie listy, zeby nie migaly; bez kadru z odcinka zostaje plakat serialu, a bez plakatu numer
const thumbs=new Map;
function still(e){let d=thumbs.get(e.id);if(!d){d=el('div',{className:'th',textContent:e.episode});const l=[e.thumb,cur.poster].filter(u=>/^https?:/.test(u));
 if(l.length){const i=el('img',{alt:'',loading:'lazy',onerror:()=>{const u=l.shift();if(u)i.src=u;else i.remove()}});i.src=l.shift();d.append(i)}thumbs.set(e.id,d)}return d}
// polskie opisy z TMDB; numeracja bywa tam inna niz w Stremio, wiec musi sie zgadzac tez data
async function polishEps(l,id,s){if(!st.tmdb||!id||l.some(e=>e.pl))return false;l.forEach(e=>e.pl=true);let r;try{r=await api(`opisy?season=${s}&id=`+encodeURIComponent(id))}catch{return false}
 for(const[n,d,t]of r){const e=l.find(e=>e.episode===n);if(e?.released&&Math.abs(Date.parse(e.released)-Date.parse(d))<=2*864e5)e.overview=t}return r.length>0}
async function polish(){const c=cur,s=sNo;if(await polishEps(season(),c.id,s)&&cur===c&&sNo===s)table()}
const day_=d=>d?new Date(d+'T12:00').toLocaleDateString('pl',{day:'numeric',month:'short',year:'numeric'}):'';
const free_=()=>season().filter(e=>!future(e)&&!here.has(e.id));
const fits=(e,l=found[e.id]||[])=>l.filter(s=>s.ok&&!s.pack&&!s.other&&!s.sezon&&(!$('wl').checked||s.polish)&&(!$('wq').value||(QP[s.quality]||0)<=QP[$('wq').value])&&(s.ready||s.seeds_n===null||s.seeds_n>=+$('wm').value));
// ---------- to samo wydanie w innych odcinkach ----------
const EP=/\bs\d+[ ._]?e\d+(?:v\d)?\b|\b\d{1,2}x\d{2,3}\b|\bs\d+ - \d{1,4}(?:v\d)?\b|\s-\s\d{1,4}(?:v\d)?(?=[\s.[(]|$)|\be(?:p|pisode)?[ ._]?\d{1,4}(?:v\d)?\b/i;
const TECH=/\b(?:\d{3,4}p|4k|web(?:-?dl|-?rip)?|blu-?ray|b[dr]-?rip|bd|hdtv|dvd(?:rip)?|amzn|nf|cr|dsnp|hmax|x26[45]|h[ .]?26[45]|hevc|multi|dual)\b/i;
const fileName=s=>(s.filename||s.text.split('\n').find(l=>EP.test(l))||'').replace(/\.(mkv|mp4|avi|mov|webm|ts|m4v|wmv|mpe?g)$/i,'').replace(/[[(][0-9a-f]{8}[\])]/ig,'').replace(/_/g,' ').trim();
// nazwa bez numeru i tytulu odcinka, np. "oshi no ko|1080p web h 264 varyg"
function release(s){const n=fileName(s),m=EP.exec(n);if(!m)return'';const a=n.slice(m.index+m[0].length),i=a.search(TECH),c=x=>x.toLowerCase().replace(/\b(repack\d?|proper)\b/g,'').replace(/[^\p{L}\d]+/gu,' ').trim();
 const k=c(n.slice(0,m.index)),e=i<0?'':c(a.slice(i));return k&&(e||/^\[/.test(n))?k+'|'+e:''}
const team=s=>{const n=fileName(s),m=/^\[([^\]]+)\]/.exec(n)||/-([a-z\d]{2,})(?:\s*[[(].*)?$/i.exec(n);return m&&!/^\d+$/.test(m[1])?m[1].toLowerCase():''};
function same(e){if(!model)return null;const m=model,l=(found[e.id]||[]).filter(s=>s.ok&&!s.pack&&(!s.sezon||s.sezon==='niepewny'&&m.sezon==='niepewny')),near=l=>l.sort((a,b)=>(b.addon===m.addon)-(a.addon===m.addon)||Math.abs(a.bytes-m.bytes)-Math.abs(b.bytes-m.bytes))[0];
 const rel=release(m),tm=team(m);
 return near(l.filter(s=>m.torrent&&s.torrent===m.torrent&&s.quality===m.quality))||near(l.filter(s=>rel&&release(s)===rel))||near(l.filter(s=>tm&&team(s)===tm&&s.quality===m.quality))||null}
function follow(id,s){model=s;own={[id]:s.id};wantQ=null;sel.add(id);
 if(sel.size===1)free_().forEach(e=>sel.add(e.id));return find()}
function plan(){const es=season().filter(e=>sel.has(e.id)),fit=new Map(es.map(e=>[e.id,fits(e)])),cover={};
 for(const l of fit.values())for(const g of new Set(l.map(s=>s.group)))if(g)cover[g]=(cover[g]||0)+1;
 // to samo wydanie w wielu odcinkach dostaje do 0,08 punktu, zeby sezon byl jednolity
 const n=es.filter(e=>found[e.id]).length||1,best=(e,q)=>{let b=null,top=-1;for(const s of fit.get(e.id)){if(q!=null&&s.quality!==q)continue;const r=rate(s,hours(e),$('ws').value)+(cover[s.group]>1?.08*cover[s.group]/n:0);if(r>top){top=r;b=s}}return b};
 const pick=new Map(es.map(e=>[e.id,(own[e.id]&&found[e.id]?.find(s=>s.id===own[e.id]))||same(e)||(wantQ!=null&&best(e,wantQ))||best(e)]));return{es,best,pick}}
// ---------- partie: tu tylko pierwsza na podglad, reszte dobiera serwer (partie.py) ----------
let P=[];
const part=()=>{const n=+$('wb').value;return n&&sel.size>n?n:0},head=es=>es.slice(0,part()||es.length);
const inPart=e=>P.some(p=>p.tid===cur.id&&p.season===e.season&&p.left.includes(e.episode));
// odcinki z nastepnych partii licza sie do miejsca na dysku tak, jakby byly sredniej wielkosci
function guess(es,pick){const l=es.map(e=>pick.get(e.id)).filter(s=>s?.bytes),avg=l.length?sum(l)/l.length:0;return es.map(e=>pick.get(e.id)||{bytes:avg})}
async function goParts(folder,sub,seen,es,pick){const n=run,size=part(),first=new Set(head(es).map(e=>e.id));await have();const l=es.slice(0,await fit(seen,sub,guess(es,pick)));if(!l.length||n!==run)return;
 const r=await api('partie',{folder,sub,size,parallel:+$('wp').value,season:sNo,info:{id:cur.id,title:cur.name,year:cur.year},model,prefs:{style:$('ws').value,max:$('wq').value,seeds:+$('wm').value,polish:$('wl').checked,q:wantQ},
  items:l.map(e=>{const s=pick.get(e.id);return{video:e.id,episode:e.episode,hours:hours(e),...(s&&(first.has(e.id)||own[e.id])?{stream:s.id,alts:spare(s,fits(e),hours(e),$('ws').value)}:{})}})});
 st.parallel=+$('wp').value;l.forEach(e=>sel.delete(e.id));await jobs();table();msg(`Pobieram ${many(r.count,'odcinek','odcinki','odcinków')} partiami po ${size}. Postęp i błędy są na ekranie „Pobieranie”.`)}
const sum=l=>l.reduce((a,s)=>a+s.bytes,0),about_=l=>l.length?(l.some(s=>!s.bytes)?'ponad ':'ok. ')+sz(sum(l)):'—';
const seedTxt=s=>s.ready?'gotowy':s.seeds_n??'?';
const low=l=>{const n=l.filter(s=>!s.ready&&s.seeds_n!==null).map(s=>s.seeds_n);return n.length?String(Math.min(...n)):l.every(s=>s.ready)?'gotowe':'?'};
function table(){if($('sn').hidden)return;const{es,best,pick}=plan(),got=es.filter(e=>found[e.id]),focus=document.activeElement?.id,picks=es.map(e=>pick.get(e.id)).filter(Boolean);
 $('et').replaceChildren(...season().map(e=>{const s=pick.get(e.id),c=el('input',{type:'checkbox',id:'c_'+e.id,checked:sel.has(e.id),onchange:()=>{c.checked?sel.add(e.id):sel.delete(e.id);table()}}),
 why=busy.has(e.id)?'szukam…':s?(own[e.id]===s.id?'Twój wybór · ':model?(same(e)===s?'to samo wydanie · ':'inne wydanie · '):'')+s.addon+(s.ready||!s.note?'':' · '+s.note):sel.has(e.id)&&found[e.id]?(found[e.id].length?unfit(found[e.id]):none(found[e.id],'brak źródeł')):future(e)?'jeszcze nie wyszedł':here.has(e.id)?had(e):inPart(e)?'czeka na swoją partię':sel.has(e.id)&&part()?'źródło dobiorę później':'';
 c.setAttribute('aria-label',e.episode+'. '+e.name);const mine=here.has(e.id),off=future(e);
 return el('div',{className:'ep'+(sel.has(e.id)?' on':'')+(off?' off':'')},el('label',{},el('div',{className:'pc'},still(e),c,...(mine?[el('span',{className:'bdg',textContent:'✓'})]:[])),
  el('div',{className:'tx'},el('b',{textContent:e.episode+'. '+e.name}),el('span',{className:'dim',textContent:[day_(e.released),e.runtime&&e.runtime+' min'].filter(Boolean).join(', ')}),...(e.overview?[el('span',{className:'ds',title:e.overview,textContent:e.overview})]:[]))),
  el('div',{className:'ft'},s?el('span',{},[s.quality||'jakość nieznana',s.bytes?sz(s.bytes):'rozmiar nieznany',s.ready?'gotowy od ręki':'seedy: '+seedTxt(s),s.audio].filter(Boolean).join(', '),el('small',{textContent:why+(mine?' · '+had(e):'')})):el('span',{className:mine&&!sel.has(e.id)?'own':'dim',textContent:(mine&&!sel.has(e.id)?'✓ ':'')+why}),
   el('button',{type:'button',className:'sm',textContent:s?'Zmień':'Źródła',onclick:guard(()=>{epId=e.id;return openDr()})})))}));
 const all=season(),av=free_(),on=av.filter(e=>sel.has(e.id)).length,A=$('all'),own_n=all.filter(e=>here.has(e.id)).length,off_n=all.filter(e=>future(e)&&!here.has(e.id)).length;
 A.checked=av.length>0&&on===av.length;A.indeterminate=!A.checked&&sel.size>0;$('alt').textContent=sNo?'Zaznacz cały sezon':'Zaznacz wszystkie specjalne';$('none').hidden=!sel.size;
 $('aln').textContent=[sel.size?`zaznaczone: ${sel.size}`:`do pobrania: ${av.length}`,own_n&&`masz już: ${own_n}`,off_n&&`jeszcze nie wyszły: ${off_n}`].filter(Boolean).join(', ');
 const rows=QS.map(q=>[q,got.map(e=>best(e,q)).filter(Boolean)]).filter(([,l])=>l.length),chip=(q,n,l)=>{const s=low(l),r=room(st.one_dir,st.sub_ready?st.sub_mode:'nie',l),b=el('button',{className:'chip',type:'button',onclick:()=>{wantQ=q;model=null;own={};table()}},n,el('small',{textContent:`${l.length} z ${got.length}, ${about_(l)}`+(s==='gotowe'?', gotowe od ręki':s==='?'?'':', najmniej seedów: '+s)+(r?.left<0?', nie zmieści się':'')}));b.setAttribute('aria-pressed',!model&&wantQ===q);return b};
 $('qs').replaceChildren(...(rows.length?[chip(null,'Automatycznie',got.map(e=>best(e)).filter(Boolean)),...rows.map(([q,l])=>chip(q,q||'nieznana',l))]:[]));
 $('ms').hidden=!model;if(model){const ok=got.filter(e=>pick.get(e.id)===model||same(e)&&pick.get(e.id)===same(e)),bad=got.filter(e=>!ok.includes(e)),oth=bad.filter(e=>pick.get(e.id)),no=bad.filter(e=>!pick.get(e.id)),nr=l=>l.map(e=>e.episode).join(', ');
 $('ms').textContent=busy.size?'Sprawdzam, czy to samo wydanie jest w pozostałych odcinkach…':`Wybrane wydanie pasuje do ${ok.length} z ${got.length} ${part()?'sprawdzonych odcinków. W następnych partiach też go poszukam':'odcinków'}.`+(oth.length?` Inne źródło dobrane dla: ${nr(oth)}.`:'')+(no.length?` Bez źródła: ${nr(no)}.`:'')}
 let b=$('dlb');if(!b){b=el('button',{id:'dlb',className:'main',onclick:()=>$('go').go()})}if(b.parentNode!==$('go'))$('go').append(b);
 const pt=part(),est=guess(es,pick),show=pt?picks.length?est:[]:picks;$('wbl').hidden=sel.size<=5;$('go').hidden=!picks.length&&!pt;$('go').say?.(show);b.disabled=busy.size>0&&pt>0;b.textContent=pt?`Pobierz partiami po ${pt} (${es.length}${picks.length?', '+about_(est):''})`:`Pobierz zaznaczone (${picks.length}, ${about_(picks)})`;$('find').disabled=busy.size>0||!es.length;$('find').textContent=pt?`Sprawdź źródła pierwszych ${pt}`:es.length?`Znajdź źródła (${es.length})`:'Znajdź źródła';$('all').disabled=$('none').disabled=busy.size>0;if(focus?.startsWith('c_'))$(focus)?.focus()}
async function have(){const n=run;try{const r=await api('season',{items:season().map(e=>({...about(e),video:e.id}))});if(n!==run)return;lib=new Set(r.library);here=new Set([...r.have,...r.library]);if(r.error)msg(r.error+' Pokazuję tylko odcinki, które są na dysku.',1)}catch{here=new Set;lib=new Set}table()}
$('all').onchange=()=>{const l=free_();sel=new Set($('all').checked?l.map(e=>e.id):[]);table();if(!l.length)msg('Masz już wszystkie dostępne odcinki tego sezonu.')};
$('none').onclick=()=>{sel=new Set;table();$('all').focus()};
const find=guard(async()=>{const n=run,todo=head(season().filter(e=>sel.has(e.id))).filter(e=>!found[e.id]?.length&&!busy.has(e.id)),all=todo.length,errs=new Set;let done=0;msg();todo.forEach(e=>busy.add(e.id));table();
 const work=async()=>{for(let e;n===run&&(e=todo.shift());){$('fs').textContent=`Sprawdzone odcinki: ${done} z ${all}`;try{const r=await api('streams?kind=series&id='+encodeURIComponent(e.id));if(n!==run)return;found[e.id]=zr(r);r.errors.forEach(x=>errs.add(x))}catch(x){if(n!==run)return;errs.add(x.message)}
 done++;busy.delete(e.id);$('fs').textContent=`Sprawdzone odcinki: ${done} z ${all}`;table()}};
 await Promise.all([work(),work()]);if(n!==run)return;$('fs').textContent='';if(errs.size)msg('Nie wszystko odpowiedziało: '+[...errs].join('; '),1)});
$('find').onclick=find;
async function goSeason(folder,sub,seen){const{es,pick}=plan();if(part())return goParts(folder,sub,seen,es,pick);let l=es.filter(e=>pick.get(e.id));const n=run;await have();l=l.slice(0,await fit(seen,sub,l.map(e=>pick.get(e.id))));if(!l.length||n!==run)return;
 const r=await api('download',{folder,sub,parallel:+$('wp').value,items:l.map(e=>({stream:pick.get(e.id).id,alts:spare(pick.get(e.id),fits(e),hours(e),$('ws').value),info:about(e)}))});
 st.parallel=+$('wp').value;l.forEach(e=>{if(r.added.includes(pick.get(e.id).id))sel.delete(e.id)});table();jobs();msg(`Dodano do kolejki: ${r.added.length}.`+(r.errors.length?' Pominięte: '+r.errors.join('; '):''),r.errors.length)}
{const v=localStorage.getItem('sezon_wb');if(v!==null)$('wb').value=v;$('wb').onchange=()=>{localStorage.setItem('sezon_wb',$('wb').value);table()}}
// jedne ustawienia doboru dla sezonu i watchlisty; dawne osobne wybory z watchlisty tylko uzupelniaja puste
function prefs(){$('ps').textContent=[$('ws').selectedOptions[0].textContent.replace(/^./,x=>x.toUpperCase()),$('wq').value&&'do '+$('wq').value,`od ${+$('wm').value} seedów`,$('wl').checked&&'tylko polskie'].filter(Boolean).join(', ')}
for(const[i,o]of[['ws'],['wq','fs_q'],['wm','fs_m'],['wl','fs_l']]){const k=i==='ws'?'dobor':'sezon_'+i,c=i==='wl'?'checked':'value',v=localStorage.getItem(k)??(o?localStorage.getItem('film_'+o):null);if(v!==null)$(i)[c]=i==='wl'?v==='true':v;$(i).onchange=()=>{localStorage.setItem(k,$(i)[c]);wantQ=null;prefs();table();wtable();otable();if(ob.shows.some(s=>s.auto))api('obserwowane',{prefs:aprefs()}).catch(ERR)}}
prefs();document.addEventListener('pointerdown',e=>{for(const d of document.querySelectorAll('details[open]'))if(!d.contains(e.target)&&!d.closest('.mnu')?.contains(e.target))d.open=false});document.addEventListener('keydown',e=>{if(e.key==='Escape')for(const d of document.querySelectorAll('details[open]')){d.open=false;d.firstElementChild.focus()}});
// ---------- watchlista z Letterboxd ----------
const CAM=/\b(hd|hq)?cam(rip)?\b|telesync|telecine|\bhd-?t[sc]\b|\bts-?rip\b/i,CAM2=/\bTS\b/,BOX=/\b(collection|kolekcja|trilog\w*|antholog\w*|duolog\w*|quadrilog\w*|saga|pack)\b/i;
let wl={films:[]},wmax=10,wsrc={},wsel=new Set,wrun=0,wbusy=new Set,wtab='all';
const WSRC={anilist:'AniList',letterboxd:'Letterboxd'},WTABS={now:'Oglądane',...WSRC},wkeep={};let wall={films:[],lists:{}},wtabsrc=localStorage.getItem('watchlista');
const wany=()=>Object.values(wall.lists).some(x=>x.linked);
// wybrana zakładka: wl to tylko jej pozycje, a zaznaczenie każda zakładka pamięta osobno
function wuse(k){if(!WTABS[k])k=wall.lists.anilist.linked||!wall.lists.letterboxd.linked?'anilist':'letterboxd';if(k!==wtabsrc){wkeep[wtabsrc]=wsel;wsel=wkeep[k]||new Set;wmax=10;wtabsrc=k}wl={...wall.lists[k==='now'?'anilist':k],films:wall.films.filter(f=>f.lists.includes(k))}}
function wswitch(k){localStorage.setItem('watchlista',k);wuse(k);wshow()}
const wfit=s=>{const t=s.text+' '+s.filename;return s.ok&&!s.other&&!CAM.test(t)&&!CAM2.test(t)&&!(s.pack&&BOX.test(t))&&(!$('wl').checked||s.polish)&&(!$('wq').value||(QP[s.quality]||0)<=QP[$('wq').value])&&(s.ready||s.seeds_n===null||s.seeds_n>=+$('wm').value)};
function wpick(f){let b=null,top=-1;for(const s of wsrc[f.id]||[])if(wfit(s)){const r=rate(s,(f.runtime||115)/60,$('ws').value);if(r>top){top=r;b=s}}return b}
const wopen=()=>wl.films.filter(f=>f.state!=='have'),wview=()=>wtab==='all'?wl.films:wtab==='open'?wopen():wl.films.filter(f=>f.state==='have');
async function wload(refresh){wall=await api('watchlist'+(refresh?'?refresh=1':''));wuse(wtabsrc);wshow()}
function wshow(){const r=wl,l=wopen(),n=l.length,L=wall.lists,on=Object.keys(WSRC).filter(k=>L[k].linked),now=wtabsrc==='now',name=now?'AniList':WSRC[wtabsrc],todo=wall.films.filter(f=>f.state!=='have').length;$('wno').hidden=r.linked;$('wgoto').textContent='Połącz '+name;
 $('wsrcs').replaceChildren(...Object.entries(WTABS).map(([k,t])=>{const b=el('button',{type:'button',textContent:t,onclick:()=>{wswitch(k);$('wsrcs').querySelector('[aria-selected=true]').focus()}});b.setAttribute('role','tab');b.setAttribute('aria-selected',k===wtabsrc);return b}));
 for(const i of['ww','wr','wtabs'])$(i).hidden=!r.linked;$('wtabs').hidden=!r.linked||now;$('pf').hidden=now&&document.body.dataset.v==='watchlista';$('wnow').hidden=!r.linked||!now;$('wn').textContent=todo||'';$('wx').hidden=!L.letterboxd.linked;$('wu').placeholder=L.letterboxd.linked?'Link zapisany. Wklej nowy, aby go zmienić.':'Link ze Stremboxd: https://…/manifest.json';
 $('wst').textContent=on.length?on.some(k=>L[k].error)?'nie odświeżono':on.map(k=>WSRC[k]).join(' i '):'nieustawiona';$('wm2').className=r.error?'err s':'dim s';
 $('wm2').textContent=!r.linked?now?'Podaj nazwę użytkownika AniList, a zobaczysz tu anime, które teraz oglądasz, i następny odcinek.':wtabsrc==='anilist'?'Podaj nazwę użytkownika AniList, a pojawi się tu anime, które oglądasz albo planujesz.':'Połącz watchlistę z Letterboxd, a do każdego filmu dobiorę źródło. Nic nie pobierze się samo.':r.error?'Nie udało się odświeżyć watchlisty: '+r.error:now?wall.now.length?'Postęp z Twojego konta AniList.':'Na AniList nie masz teraz nic w „Watching”.':!r.films.length?'Watchlista jest pusta albo prywatna.':(n?'':'Masz już wszystko z watchlisty. ')+'Nic nie pobiera się samo.';
 wsel=new Set([...wsel].filter(i=>l.some(f=>f.id===i&&!f.state)));if(r.linked&&!$('wgo').go)target($('wgo'),'movie_dir',wgo,()=>{},true);wtable();wfind();if(now)wnow()}
// aktualnie ogladane z AniList: postep i co dalej
function wnow(){$('wnow').replaceChildren(...(wall.now.length?[el('table',{},el('thead',{},el('tr',{},el('th',{style:'width:36%',textContent:'Tytuł'}),el('th',{textContent:'Obejrzane'}),el('th',{className:'m2',textContent:'Następny'}),el('th'))),el('tbody',{},...wall.now.map(x=>{const n=x.next,all=x.total||x.aired,left=(x.aired||0)-x.progress,p=el('progress',{max:all||1,value:Math.min(x.progress,all||0),style:'max-width:180px;margin-top:4px'});p.setAttribute('aria-label','Postęp: '+x.name);
 const when=x.next_at&&new Date(x.next_at*1000).toLocaleString('pl',{day:'numeric',month:'long',hour:'2-digit',minute:'2-digit'}),
 what=x.kind==='movie'?'film':x.total&&x.progress>=x.total?'wszystko obejrzane':left<=0&&when?`odcinek ${x.progress+1} wychodzi ${when}`:`odcinek ${x.progress+1}`+(left>1?`, do nadrobienia ${left}`:''),
 got=x.state==='disk'?'pobrany':x.state==='jellyfin'?'w Jellyfin':x.state==='busy'?'pobiera się':'';
 return el('tr',{},el('td',{},el('label',{style:'cursor:default'},...thumb(x.poster),el('span',{textContent:x.name}))),el('td',{className:'n'},x.progress+(all?' z '+all:''),...(all?[p]:[])),el('td',{className:'m2'},what,...(got?[el('span',{className:x.state==='busy'?'dim s':'own',style:'display:block',textContent:got})]:[])),
 el('td',{},...(n&&x.state==='disk'?[el('button',{type:'button',className:'main',textContent:'Otwórz odcinek '+(x.progress+1),onclick:guard(()=>openFile('series',n.sid,n))}),' ']:n&&!x.state?[el('button',{type:'button',className:'main',textContent:'Pobierz odcinek '+(x.progress+1),onclick:guard(()=>pickEp(n))}),' ']:[]),
  ...(x.id?[el('button',{type:'button',textContent:x.kind==='movie'?'Źródła':'Odcinki',onclick:guard(()=>pick(x.kind,{id:x.id,name:x.show||x.name,year:x.year,poster:x.poster,season:n?.season??x.season}))})]:[])))})))]:[]))}
const thumb=u=>/^https?:/.test(u)?[el('img',{src:local_(u),alt:'',loading:'lazy',onerror:e=>e.target.remove()})]:[];
function wtable(){const l=wopen(),all=wview(),v=all.slice(0,wmax),picks=[...wsel].map(i=>wpick(l.find(f=>f.id===i))).filter(Boolean),focus=document.activeElement?.id;$('ww').hidden=!wl.linked||wtabsrc==='now';
 $('wtabs').replaceChildren(...[['all','Wszystkie',wl.films.length],['open','Do pobrania',l.length],['have','Masz już',wl.films.length-l.length]].map(([k,t,n])=>{const b=el('button',{type:'button',id:'t_'+k,className:'chip',textContent:t+' '+n,onclick:()=>{wtab=k;wmax=10;wtable();wfind()}});b.setAttribute('aria-pressed',wtab===k);return b}));
 $('wt').replaceChildren(...v.map(f=>{const s=f.kind==='movie'&&!f.state?wpick(f):null,got=wsrc[f.id],c=el('input',{type:'checkbox',id:'w_'+f.id,checked:wsel.has(f.id),disabled:!s,onchange:()=>{c.checked?wsel.add(f.id):wsel.delete(f.id);wtable()}}),
 why=f.state==='have'?'':f.state==='busy'?'w kolejce pobierania':f.kind==='series'?(f.watching?'oglądasz':'serial')+', wybierz odcinki':s?s.addon+(s.ready||!s.note?'':' · '+s.note):wbusy.has(f.id)?'szukam…':!got?st.addons.length?'':'dodaj najpierw dodatek ze źródłami':!got.length?none(got,'brak źródeł'):got.some(s=>CAM.test(s.text+' '+s.filename)||CAM2.test(s.text+' '+s.filename))&&!got.some(wfit)?'tylko nagrania z kina albo nic nie spełnia warunków':unfit(got);
 return el('tr',{className:wsel.has(f.id)?'on':''},el('td',{},el('label',{},c,...(/^https?:/.test(f.poster)?[el('img',{src:f.poster,alt:'',loading:'lazy',onerror:e=>e.target.remove()})]:[]),el('span',{textContent:yr(f)}))),
 ...[s?s.quality||'nieznana':'',s?(s.bytes?sz(s.bytes):'?'):'',s?seedTxt(s):''].map((x,i)=>el('td',{className:'n'+(i>1?' m2':''),textContent:x})),el('td',{className:'hide',textContent:s?s.audio||'nie podano':''}),f.state==='have'?el('td',{className:'m2'},mark(f.where==='jellyfin'?'':'✓ pobrane')):el('td',{className:'m2'+(s?'':' dim'),textContent:why}),
 el('td',{},...(f.state==='have'?fileBtns(f.kind,f.id).slice(0,1):[]),' ',...(s?[el('button',{className:'main',textContent:'Pobierz',onclick:guard(()=>wget([f]))}),' ']:[]),el('button',{textContent:f.kind==='series'?'Odcinki':s?'Zmień':'Źródła',onclick:guard(()=>pick(f.kind,f))})))}));
 $('more').hidden=all.length<=wmax;$('more').textContent=`Pokaż więcej (${all.length-wmax})`;
 let b=$('wdl');if(!b)b=el('button',{id:'wdl',className:'main',onclick:()=>$('wgo').go()});if(b.parentNode!==$('wgo'))$('wgo').append(b);
 $('wgo').hidden=!picks.length;$('wgo').say?.(picks);b.textContent=`Pobierz zaznaczone (${picks.length}, ${about_(picks)})`;if(/^[wt]_/.test(focus))$(focus)?.focus()}
async function wfind(){if(!st.addons?.length)return;const n=wrun,todo=wview().slice(0,wmax).filter(f=>f.kind==='movie'&&!f.state&&!wsrc[f.id]&&!wbusy.has(f.id));if(!todo.length)return;todo.forEach(f=>wbusy.add(f.id));wtable();
 const errs=new Set,work=async()=>{for(let f;n===wrun&&(f=todo.shift());){try{const r=await api('streams?kind=movie&id='+encodeURIComponent(f.id));if(n!==wrun)return;if(r.streams.length||!r.errors.length)wsrc[f.id]=zr(r);r.errors.forEach(x=>errs.add(x))}catch(x){if(n!==wrun)return;errs.add(x.message)}wbusy.delete(f.id);wtable()}};
 await Promise.all([work(),work()]);if(n===wrun&&errs.size){$('wm2').className='err s';$('wm2').textContent='Nie wszystko odpowiedziało: '+[...errs].join('; ')+' Kliknij „Odśwież”, aby spróbować ponownie.'}}
let wset=null;
const wget=fs=>{wset=fs;return $('wgo').go()};
async function wgo(folder,sub,seen){const fs=wset||[...wsel].map(i=>wopen().find(f=>f.id===i));wset=null;let l=fs.map(f=>[f,wpick(f)]).filter(x=>x[1]);if(!l.length)return;l=l.slice(0,await fit(seen,sub,l.map(x=>x[1])));if(!l.length)return;
 const r=await api('download',{folder,sub,items:l.map(([f,s])=>({stream:s.id,alts:spare(s,wsrc[f.id].filter(wfit),(f.runtime||115)/60,$('ws').value),info:{id:f.id,kind:'movie',title:f.name,year:f.year}}))});
 l.forEach(([f,s])=>{if(r.added.includes(s.id))wsel.delete(f.id)});jobs();msg(`Dodano do kolejki: ${r.added.length}.`+(r.errors.length?' Pominięte: '+r.errors.join('; '):''),r.errors.length);await wload()}
const wreset=()=>{wrun++;wsrc={};wbusy=new Set};
$('wf').onsubmit=guard(async e=>{e.preventDefault();msg('Wczytuję watchlistę…');await api('watchlist',{url:$('wu').value});$('wu').value='';wreset();wsel=new Set;wmax=10;await wload();wswitch('letterboxd');location.hash='#watchlista';msg('Watchlista z Letterboxd połączona.')});
$('alf').onsubmit=guard(async e=>{e.preventDefault();msg('Wczytuję listę z AniList…');const r=await api('anime',{anilist:$('aal').value});await state();wreset();wsel=new Set;wmax=10;wtab='all';await wload();const on=st.anilist;if(on){wswitch('anilist');location.hash='#watchlista'};msg(on?'Lista z AniList połączona, pozycji: '+r.count+'.':'Lista z AniList odłączona.')});
$('wgoto').onclick=()=>{location.hash='#ustawienia/watchlista';setTimeout(()=>$(wtabsrc==='letterboxd'?'wu':'aal').focus(),100)};
$('wx').onclick=guard(async()=>{await api('watchlist',{url:''});wreset();wsel=new Set;await wload();msg('Watchlista z Letterboxd odłączona.')});
$('wr').onclick=guard(async()=>{$('wm2').className='dim s';$('wm2').textContent='Odświeżam…';wreset();await wload(true)});
$('more').onclick=()=>{wmax+=10;wtable();wfind()};
//KALENDARZ
// ---------- obserwowane seriale ----------
// osrc: zrodla odcinka i kiedy ich szukano, bo swiezy odcinek z kazda godzina ma ich wiecej
let ob={shows:[],items:[],dates:[]},osrc={},osel=new Set,obusy=new Set,orun=0,omax=20,oT=0;
const inOb=()=>location.hash==='#seriale',follows=id=>ob.shows.some(s=>s.id===id),day=t=>new Date(t*1000).toLocaleDateString('pl',{weekday:'short',day:'numeric',month:'long'});
const oinfo=o=>({id:o.sid,kind:'series',title:o.name,year:o.year,season:o.season,episode:o.episode});
const opick=o=>{let b=null,top=-1;for(const s of fits(o,osrc[o.id]?.l||[])){const r=rate(s,hours(o),$('ws').value);if(r>top){top=r;b=s}}return b};
const obLabel=(m,b)=>{const on=follows(m.id);b.textContent=on?'✓ Obserwujesz':'Obserwuj';b.title=on?'Kliknij, aby przestać obserwować':'Pokażę nowe odcinki, gdy tylko wyjdą';b.setAttribute('aria-pressed',on)};
function obBtn(m,b=el('button',{type:'button'})){obLabel(m,b);b.onclick=guard(async()=>{b.disabled=true;try{await ofollow(m,!follows(m.id))}finally{b.disabled=false}obLabel(m,b)});return b}
// autopobieranie dziala na serwerze, wiec dostaje wybory z „Doboru”, ktore zna tylko strona
const autoOn=id=>!!ob.shows.find(s=>s.id===id)?.auto,aprefs=()=>({style:$('ws').value,max:$('wq').value,seeds:+$('wm').value,polish:$('wl').checked});
async function oauto(m,on){oset(await api('obserwowane',{id:m.id,on:true,auto:on,prefs:aprefs(),name:m.name,year:m.year,poster:m.poster}));const l=ob.items.filter(o=>o.sid===m.id&&!o.state),old=l.filter(o=>!o.auto).length;
 if(l.some(o=>o.auto))setTimeout(()=>oload().catch(()=>{}),1e4);
 msg(on?`Nowe odcinki „${m.name}” pobiorą się same${st.sub_ready?', razem z napisami':''}.`+(old?` Starsze (${old}) dalej czekają na kliknięcie.`:''):`„${m.name}” nie pobiera się już samo. Nowe odcinki poczekają na kliknięcie.`)}
const auLabel=(m,b)=>{const on=autoOn(m.id);b.textContent=on?'✓ Nowe pobierają się same':'Pobieraj nowe same';b.title=on?'Kliknij, aby nowe odcinki czekały na kliknięcie':'Nowy odcinek pobierze się bez klikania, razem z napisami';b.setAttribute('aria-pressed',on)};
function auBtn(m,b=el('button',{type:'button'})){auLabel(m,b);b.onclick=guard(async()=>{b.disabled=true;try{await oauto(m,!autoOn(m.id))}finally{b.disabled=false}auLabel(m,b);b.obok?.()});return b}
// oba przyciski razem, bo jeden zmienia stan drugiego
function obPair(m,a,f){a=auBtn(m,a);f=obBtn(m,f);const go=f.onclick;f.onclick=async()=>{await go();auLabel(m,a)};a.obok=()=>obLabel(m,f);return[a,f]}
const followBtn=()=>{if(cur?.kind==='series'&&!cur.ep)obPair(cur,$('tau'),$('tfo'))};
async function ofollow(m,on){oset(await api('obserwowane',{id:m.id,on,name:m.name,year:m.year,poster:m.poster}));const s=ob.shows.find(s=>s.id===m.id);
 msg(!on?`Nie obserwujesz już „${m.name}”.`:`Obserwujesz „${m.name}”. `+(s?.new?`Do pobrania: ${many(s.new,'odcinek','odcinki','odcinków')}.`:s?.next?`Następny odcinek: ${KAL.when(s.next)}.`:'Pokażę nowy odcinek, gdy wyjdzie.'))}
const oload=async refresh=>oset(await api('obserwowane'+(refresh?'?refresh=1':'')));
function oset(r){ob=r;clearTimeout(oT);if(r.busy)oT=setTimeout(()=>oload().catch(()=>{}),1500);const n=r.items.filter(o=>!o.state&&!o.auto).length;$('on').textContent=n||'';osel=new Set([...osel].filter(i=>r.items.some(o=>o.id===i&&!o.state)));
 $('or').disabled=r.busy;$('or').hidden=!r.shows.length;$('om').className=r.error?'err s':'dim s';$('om').textContent=r.busy?'Sprawdzam, czy wyszły nowe odcinki…':r.error||(!r.shows.length?'Znajdź serial i kliknij „Obserwuj”, a pokażę tu każdy nowy odcinek. Sam pobierze się tylko tam, gdzie to włączysz.':r.items.length?r.shows.some(s=>s.auto)?'Same pobierają się tylko seriale z włączonym autopobieraniem. Reszta czeka na kliknięcie.':'Odcinki czekają na kliknięcie. Autopobieranie włączysz przy serialu niżej.':'Nie ma nowych odcinków.');
 if(!$('ogo').go&&st.addons)target($('ogo'),'series_dir',ogo,()=>{},true);otable();oshows();KAL.data();followBtn();ofind()}
function otable(){const v=ob.items.slice(0,omax),picks=ob.items.filter(o=>osel.has(o.id)).map(opick).filter(Boolean),focus=document.activeElement?.id;$('ow').hidden=!v.length;
 $('ot').replaceChildren(...v.map(o=>{const s=o.state?null:opick(o),got=osrc[o.id]?.l,au=o.auto&&!o.state,c=el('input',{type:'checkbox',id:'o_'+o.id,checked:osel.has(o.id),disabled:!s,onchange:()=>{c.checked?osel.add(o.id):osel.delete(o.id);otable()}}),
 why=o.state?'w kolejce pobierania':s?s.addon+(s.ready||!s.note?'':' · '+s.note):obusy.has(o.id)?'szukam…':!got?!st.addons||st.addons.length?'':'dodaj najpierw dodatek ze źródłami':got.length?unfit(got):none(got,'jeszcze nie ma źródeł');
 return el('tr',{className:osel.has(o.id)?'on':''},el('td',{},el('label',{},c,...(/^https?:/.test(o.poster)?[el('img',{src:o.poster,alt:'',loading:'lazy',onerror:e=>e.target.remove()})]:[]),el('span',{},el('b',{textContent:o.name}),` S${o.season}E${o.episode}`,el('span',{className:'dim s',style:'display:block',textContent:o.title+', '+day(o.at)}),...(au?[el('span',{className:'s own',style:'display:block',textContent:'Pobierze się samo'+(o.why?': '+o.why:'')})]:[])))),
 ...[s?s.quality||'nieznana':'',s?(s.bytes?sz(s.bytes):'?'):'',s?seedTxt(s):''].map((x,i)=>el('td',{className:'n'+(i?' m2':''),textContent:x})),el('td',{className:'hide',textContent:s?s.audio||'nie podano':''}),el('td',{className:'m2'+(s?'':' dim'),textContent:why}),
 el('td',{},...(s?[el('button',{className:'main',textContent:'Pobierz',onclick:guard(()=>oget([o]))}),' ']:[]),...(o.state?[]:[el('button',{textContent:s?'Zmień':'Źródła',onclick:guard(()=>pickEp(o))}),' ',el('button',{className:'bare',textContent:'Pomiń',title:'Nie pokazuj więcej tego odcinka',onclick:guard(async()=>oset(await api('obserwowane',{id:o.sid,skip:[[o.season,o.episode]]})))})])))}));
 $('omore').hidden=ob.items.length<=omax;$('omore').textContent=`Pokaż więcej (${ob.items.length-omax})`;
 let b=$('odl');if(!b)b=el('button',{id:'odl',className:'main',onclick:()=>{ogot=null;$('ogo').go()}});if(b.parentNode!==$('ogo'))$('ogo').append(b);
 $('ogo').hidden=!picks.length;$('ogo').say?.(picks);b.textContent=`Pobierz zaznaczone (${picks.length}, ${about_(picks)})`;if(focus?.startsWith('o_'))$(focus)?.focus()}
function oshows(){const lib=shelf.filter(m=>m.kind==='series'&&m.id&&!follows(m.id)).slice(0,8);
 $('osh').replaceChildren(...(ob.shows.length?[el('h2',{textContent:'Obserwujesz'}),el('table',{},el('tbody',{},...ob.shows.map(s=>el('tr',{},el('td',{style:'width:36%'},el('label',{style:'cursor:default'},...(/^https?:/.test(s.poster)?[el('img',{src:s.poster,alt:'',loading:'lazy',onerror:e=>e.target.remove()})]:[]),el('span',{textContent:yr(s)}))),
  el('td',{},el('div',{className:'row',style:'gap:6px 24px'},el('span',{className:'dim',style:'flex:0 1 270px',textContent:s.next?`S${s.next.season}E${s.next.episode} wychodzi ${KAL.when(s.next)}`:'Data następnego odcinka nie jest znana'}),el('label',{},el('input',{type:'checkbox',checked:s.auto,ariaLabel:`Pobieraj automatycznie nowe odcinki: ${s.name}`,onchange:guard(async e=>{const b=e.target;try{await oauto(s,b.checked)}catch(x){b.checked=s.auto;throw x}})}),'Pobieraj automatycznie'))),
  el('td',{},el('button',{type:'button',textContent:'Odcinki',onclick:guard(()=>pick('series',s))}),' ',el('button',{type:'button',className:'bare',textContent:'Nie obserwuj',onclick:guard(()=>ofollow(s,false))}))))))]:
  lib.length?[el('h2',{textContent:'Masz w bibliotece'}),...lib.map(m=>el('div',{className:'row'},el('span',{style:'flex:0 1 320px',textContent:yr(m)}),obBtn(m)))]:[]))}
async function ofind(){if(!inOb()||!st.addons?.length)return;const n=orun,old=Date.now()-36e5,todo=ob.items.slice(0,omax).filter(o=>!o.state&&!obusy.has(o.id)&&!(osrc[o.id]?.t>old));if(!todo.length)return;todo.forEach(o=>obusy.add(o.id));otable();
 const errs=new Set,work=async()=>{for(let o;n===orun&&(o=todo.shift());){try{const r=await api('streams?kind=series&id='+encodeURIComponent(o.id));if(n!==orun)return;if(r.streams.length||!r.errors.length)osrc[o.id]={l:zr(r),t:Date.now()};r.errors.forEach(x=>errs.add(x))}catch(x){if(n!==orun)return;errs.add(x.message)}obusy.delete(o.id);otable()}};
 await Promise.all([work(),work()]);if(n===orun&&errs.size){$('om').className='err s';$('om').textContent='Nie wszystko odpowiedziało: '+[...errs].join('; ')+' Kliknij „Sprawdź teraz”, aby spróbować ponownie.'}}
function pickEp(o){back=cur?.kind==='series'&&!cur.ep?cur:back;cur={kind:'series',id:o.sid,name:o.name,year:o.year,poster:o.poster,ep:{id:o.id,season:o.season,episode:o.episode,name:o.title,runtime:o.runtime}};return openDr()}
let ogot=null;
const oget=l=>{ogot=l;return $('ogo').go()};
async function ogo(folder,sub,seen){const os=ogot||ob.items.filter(o=>osel.has(o.id));ogot=null;let l=os.map(o=>[o,opick(o)]).filter(x=>x[1]).map(([o,s])=>[o,s,spare(s,fits(o,osrc[o.id].l),hours(o),$('ws').value)]);if(!l.length)return;l=l.slice(0,await fit(seen,sub,l.map(x=>x[1])));if(!l.length)return;
 const r=await api('download',{folder,sub,items:l.map(([o,s,alts])=>({stream:s.id,alts,info:oinfo(o)}))});
 l.forEach(([o,s])=>{if(r.added.includes(s.id))osel.delete(o.id)});jobs();msg(`Dodano do kolejki: ${r.added.length}.`+(r.errors.length?' Pominięte: '+r.errors.join('; '):''),r.errors.length);await oload()}
$('or').onclick=guard(async()=>{orun++;osrc={};obusy=new Set;await oload(true)});
$('omore').onclick=()=>{omax+=20;otable();ofind()};
function draw(){const v=shown();$('so').options[0].textContent=list.some(s=>s.anime)?'Lekkie 1080p i repacki':'Jak w Stremio';if(!v.some(s=>s.id===openId&&s.ok))openId=(v.find(s=>s.ok&&!s.sezon)||v.find(s=>s.ok))?.id??null;const hid=list.filter(s=>s.other).length;$('otl').hidden=!hid;$('otn').textContent=`Pokaż też pliki bez znanej grupy (${hid})`;$('cnt').textContent=!list.length?list.dub?'Są tylko źródła z dubbingiem albo lektorem, bez oryginalnego dźwięku.':'Dodatki nie znalazły źródeł.':hid===list.length&&!$('ot_').checked?'Nie ma wydań grup fansubowych ani repacków.':`Źródła: ${v.length} z ${list.length}`+(list.dub?`, ukryte bez oryginalnego dźwięku: ${list.dub}`:'');$('csv').hidden=!list.length;
 const rows=v.map(s=>{const name=s.filename||s.text.split('\n').find(l=>/\.\w{3}$/.test(l))||s.text.split('\n')[1]||s.text,b=el('button',{type:'button',className:'str',disabled:!s.ok,onclick:()=>{openId=s.id;show()}},el('b',{textContent:s.quality||'—'}),el('span',{className:'n',textContent:s.size||'—'}),el('span',{className:s.ready&&s.ok?'own':'',textContent:s.ready&&s.ok?'gotowy':s.seeds?s.seeds+' seedów':''}),
 el('span',{textContent:'Dźwięk: '+(s.audio||'nie podano')}),el('span',{textContent:'Napisy: '+(s.subs||'nie podano')}),el('span',{className:'f'},name+', ',s.sezon?el('b',{className:'err',textContent:s.note}):s.note||s.addon),el('span',{className:'f t',textContent:s.text}));b.dataset.id=s.id;return b});
 const show=()=>{const s=list.find(s=>s.id===openId);for(const b of rows)b.setAttribute('aria-pressed',b.dataset.id===String(openId));$('dgo').hidden=!s;$('dgo').say?.(s?[s]:[]);if(s)$('dgb').textContent='Pobierz'+(s.bytes?` (${sz(s.bytes)})`:'')};
 $('streams').replaceChildren(...rows);show()}
$('f').oninput=$('pl').onchange=$('so').onchange=draw;$('ot_').onchange=()=>{localStorage.zrodlaInne=$('ot_').checked?'1':'';draw()};
$('csv').onclick=()=>{const c=x=>{x=String(x??'').replace(/\n/g,' | ');if(/^[=+\-@]/.test(x))x="'"+x;return'"'+x.replace(/"/g,'""')+'"'};
 const t='\ufeff'+[['Jakość','Rozmiar','Dźwięk','Napisy','Seedy','Dodatek','Typ','Opis','Plik'],...shown().map(s=>[s.quality,s.size,s.audio||'nie podano',s.subs||'nie podano',s.seeds,s.addon,s.kind,s.text,s.filename])].map(r=>r.map(c).join(';')).join('\r\n');
 const e=curEp(),a=el('a',{href:URL.createObjectURL(new Blob([t],{type:'text/csv'})),download:(cur.name+(cur.kind==='series'&&e?` S${e.season}E${e.episode}`:'')).replace(/[^\p{L}\d ._-]/gu,'')+' - streamy.csv'});a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5e3)};
const sz=n=>n>=2**30?(n/2**30).toFixed(2)+' GB':(n/2**20).toFixed(1)+' MB';
const fin=['gotowe','błąd','anulowane'];let J=[],held=false,last='',was={},ended=null,endT=0;
const again=t=>{const d=new Date(t*1000),n=new Date,h=d.toLocaleTimeString('pl',{hour:'2-digit',minute:'2-digit'}),j=new Date(n);j.setDate(n.getDate()+1);
 return d<=n?'za chwilę':(d.toDateString()===n.toDateString()?'dziś':d.toDateString()===j.toDateString()?'jutro':d.toLocaleDateString('pl',{day:'numeric',month:'long'}))+' ok. '+h};
const noSubs=(l,h)=>whyBox(l[0].no_subs.tekst+` Szukane ${l[0].no_subs.kiedy.split('-').reverse().join('.')}.`+(l[0].no_subs.czeka?` Spróbuję sam ${again(l[0].no_subs.czeka)}.`:''),h);
// odcinki z tym samym powodem razem
const noSubsAll=l=>{const g=new Map;for(const f of l)if(f.no_subs?.tekst){const k=f.no_subs.tekst+f.no_subs.kiedy;g.set(k,[...g.get(k)||[],f])}return[...g.values()].map(x=>noSubs(x,`Bez napisów, ${x.length>1?'odcinki':'odcinek'} ${spans(x.map(f=>f.episode))}`))};
const whyBox=(t,h)=>el('p',{className:'s',style:'margin:0;overflow-wrap:anywhere'},el('b',{textContent:h+': '}),t);
const amt=j=>j.status==='napisy'||j.status==='dźwięk'||j.status==='telewizor'?[j.p_done,j.p_total]:[j.done,j.total];
const pct=j=>{const[d,t]=amt(j);return t?Math.min(99.9,Math.floor(1000*d/t)/10):null};
const pc=j=>pct(j).toFixed(1).replace('.',',')+'%';
const eta=j=>{const[d,t]=amt(j);if(!j.speed||!t||d>=t)return'';const s=Math.ceil((t-d)/j.speed),m=Math.floor(s/60);
 return'zostało ok. '+(m>=60?`${Math.floor(m/60)} godz. ${m%60} min`:m?`${m} min ${s%60} s`:`${s} s`)};
const info=j=>{const src=j.src?' · '+j.src:'';if(j.error)return'Błąd: '+j.error+src;if(j.status==='gotowe')return'Gotowe: '+j.path+src+(j.aud?' · '+j.aud:'')+(j.note?' · '+j.note:'')+(j.tv?' · '+j.tv:'')+(j.jf?' · '+j.jf:'');
 const[d,t]=amt(j);return[j.step||j.status,d&&sz(d)+(t?' z '+sz(t):''),j.speed&&sz(j.speed)+'/s',eta(j),j.check,j.src].filter(Boolean).join(' · ')};
const prog=j=>{const p=el('progress'),[d,t]=amt(j);p.setAttribute('aria-label','Postęp: '+j.label);if(t){p.max=t;p.value=d}return p};
const stages=j=>j.plan.length>1?[el('div',{className:'stages'},...j.plan.map((n,i)=>el('span',{className:i<j.at?'done':i===j.at?'now':'',textContent:(i<j.at?'✓ ':`${i+1}. `)+n})))]:[];
function bar(r){if(r.some(j=>was[j.id]&&was[j.id]!==j.status&&fin.includes(j.status)))setTimeout(()=>{if(wany())wload().catch(()=>{});shelfLoad();oload().catch(()=>{})},0);for(const j of r){if(fin.includes(j.status)&&was[j.id]&&!fin.includes(was[j.id])&&j.status!=='anulowane'){ended=j.id;clearTimeout(endT);endT=setTimeout(()=>{ended=null;last=''},20000)}was[j.id]=j.status}
 const act=r.filter(j=>!fin.includes(j.status)),j=act.find(j=>j.speed)||act.find(j=>j.status!=='w kolejce')||act[0]||r.find(j=>j.id===ended),b=$('bar');
 b.hidden=!j;if(!j){document.title='Komado';return}
 const run=act.length>0,n=pct(j),t=run?(n!==null?pc(j):j.status==='napisy'?'Napisy':'…'):j.error?'Błąd':'Gotowe';document.title=t+' · '+j.label;
 b.replaceChildren(el('b',{textContent:j.label+(act.length>1?` (i jeszcze ${act.length-1})`:'')}),run?prog(j):el('span'),el('span',{className:'n '+(run?'':j.error?'err':'own'),textContent:t}),
 el('span',{className:j.error?'dim err':'dim',textContent:!run?info(j):j.speed?[sz(j.speed)+'/s',eta(j)].filter(Boolean).join(', '):j.step||j.status}))}
$('bar').onclick=()=>location.hash='#pobieranie';
// lista odswieza sie co sekunde, wiec nie podmieniamy przycisku, ktory ktos wlasnie naciska
$('dl').onpointerdown=()=>held=true;for(const x of['pointerup','pointercancel'])addEventListener(x,()=>setTimeout(()=>held=false));
const pbad=p=>[...p.failed.map(x=>`Nieudane: ${x.episodes} (${x.why}).`),...p.skipped.map(x=>`Pominięte: ${x.episodes} (${x.why}).`)];
let pwas=null;
function parts(){const now=new Map(P.map(p=>[p.id,[p.error,...pbad(p)]]));
 if(pwas)for(const p of P){const old=pwas.get(p.id)||[],fresh=now.get(p.id).filter(t=>t&&!old.includes(t));if(fresh.length)msg(`${p.title}, sezon ${p.season}: ${fresh.join(' ')}`,1)}
 pwas=now;const act=(p,t,d,c='')=>el('button',{type:'button',id:'j_'+p.id+d,className:'sm '+c,textContent:t,onclick:guard(async()=>{await api('partie',{id:p.id,do:d});await jobs()})});
 $('parts').hidden=!P.length;$('parts').replaceChildren(...P.map(p=>{const bar=el('progress',{max:p.total,value:p.ok}),run=p.state==='run';bar.setAttribute('aria-label',`Postęp sezonu: ${p.title}`);
  return el('div',{className:'job'},el('div',{className:'top'},el('b',{className:'gap',textContent:`${p.title}, ${p.season?'sezon '+p.season:'odcinki specjalne'}, partie po ${p.size}`}),el('span',{className:'n',textContent:`pobrane ${p.ok} z ${p.total}`}),
   ...(run?[act(p,'Wstrzymaj','stop')]:p.state==='pause'?[act(p,'Wznów','go','main')]:[]),...(p.skipped.length&&!run?[act(p,'Szukaj pominiętych ponownie','again')]:[]),...(run?[]:[act(p,'Usuń z listy','remove')])),bar,
   el('span',{className:p.error?'s err':'dim s',textContent:p.error||(p.state==='done'?'Zakończone.':(run?p.step.replace(/^./,x=>x.toUpperCase())||'Zaczynam':'Wstrzymane')+(p.left.length?`. W następnych partiach: ${many(p.left.length,'odcinek','odcinki','odcinków')}.`:'.'))}),
   ...pbad(p).map(t=>el('span',{className:'s err',textContent:t})))}))}
// czysci tylko liste; pyta, gdy przepadlaby mozliwosc ponowienia nieudanych
function endAll(l){const bad=l.filter(j=>j.status==='błąd').length,go=guard(async()=>{await api('forget/all',{ids:l.map(j=>j.id)});await jobs();msg('Lista zakończonych wyczyszczona. Pobrane pliki zostały na dysku.')});
 if(!bad)return go();
 const D=$('fix'),no=el('button',{type:'button',textContent:'Anuluj',onclick:()=>D.close()});
 D.replaceChildren(el('div',{className:'stack'},el('h2',{textContent:'Wyczyścić listę zakończonych?'}),el('p',{textContent:`Na liście ${bad===1?'jest':bad%10>1&&bad%10<5&&(bad%100<12||bad%100>14)?'są':'jest'} ${many(bad,'nieudane pobieranie','nieudane pobierania','nieudanych pobierań')}. Po wyczyszczeniu nie będzie można użyć „Ponów”.`}),el('p',{className:'dim s',textContent:'Pobrane pliki zostaną na dysku.'}),
  el('div',{className:'row'},el('span',{className:'gap'}),no,el('button',{type:'button',className:'main',textContent:'Usuń wszystko',onclick:()=>{D.close();go()}}))));D.showModal();no.focus()}
// przerwa w lacznosci nie moze przeladowac strony w trakcie filmu; odswiezy sie po wyjsciu z odtwarzacza
const seeing=()=>!$('od').hidden;
async function jobs(){let r;try{[r,P]=await Promise.all([api('jobs'),api('partie')]);if(off>=OFF){if(!seeing())return location.reload()}else off=0}catch{if(++off>=OFF&&!seeing()&&!jobs.off){jobs.off=1;msg(DALEKO?NIEMA:'Aplikacja jest wyłączona. Uruchom ją ponownie.',1)}return}const h=JSON.stringify([r,P]);if(h===last||held||UI.opened())return;last=h;const k=r.map(j=>j.id+j.status).join();if(k!==jobs.k){jobs.k=k;disks()}J=r;bar(r);busyUp();parts();
 const act=r.filter(j=>!fin.includes(j.status)).reverse().sort((a,b)=>(a.status==='w kolejce')-(b.status==='w kolejce')),end=r.filter(j=>fin.includes(j.status)),stop=act.filter(j=>j.status!=='napisy'&&j.status!=='dźwięk'&&j.status!=='telewizor');
 const on=P.filter(p=>p.state==='run');$('jn').textContent=act.length+P.reduce((a,p)=>a+(p.state==='run'?p.left.length:0),0)||'';$('stopall').hidden=stop.length<2&&!(stop.length&&on.length);$('stopall').textContent=`Anuluj wszystkie pobierania (${stop.length})`;$('stopall').onclick=guard(async()=>{await Promise.all(on.map(p=>api('partie',{id:p.id,do:'stop'})));await Promise.all(stop.map(j=>api('cancel',{id:j.id})))});
 $('endall').hidden=!end.length;$('endall').onclick=()=>endAll(end);
 const focus=document.activeElement?.id,b=(j,t,f,c)=>el('button',{type:'button',id:'j_'+j.id+t,className:'sm '+(c||''),textContent:t,onclick:guard(f)});
 $('jobs').replaceChildren(...act.map(j=>{const wait=j.status==='w kolejce';return el('div',{className:'job'},el('div',{className:'top'},el('b',{className:'gap',textContent:j.label}),el('span',{className:'n'+(wait?' dim s':''),textContent:wait?'w kolejce'+(j.total?', '+sz(j.total):''):pct(j)!==null?pc(j):''}),
  b(j,j.status==='napisy'?'Pomiń napisy':j.status==='dźwięk'?'Pomiń':j.status==='telewizor'?'Nie kopiuj':'Anuluj',()=>api('cancel',{id:j.id}))),...(wait?[]:[prog(j),...stages(j),el('span',{className:'dim s',textContent:info(j)})]))}),...(act.length?[]:[el('p',{className:'dim',style:'padding-top:12px',textContent:'Nic się teraz nie pobiera.'})]));
 $('jobsf').replaceChildren(...end.map(j=>{const ok=j.status==='gotowe';return el('div',{className:'job'},el('div',{className:'top'},el('b',{className:'gap',textContent:j.label}),el('span',{className:'s '+(ok?'own':j.error?'err':'dim'),textContent:ok?'Gotowe':j.error?'Błąd':'Anulowane'})),el('span',{className:'s dim',style:'overflow-wrap:anywhere',textContent:info(j).replace(/^(Gotowe|Błąd): /,'')}),...(ok&&j.why?[whyBox(j.why+(j.again?` Spróbuję sam ${again(j.again)}.`:''),j.subs==='niepewne'?'Czemu niepewne':'Czemu bez napisów')]:[]),
  el('div',{className:'row'},...(ok&&j.path?[UI.both(b(j,'Oglądaj',()=>watch(j.path),'main'),'play','Oglądaj'),UI.ico(b(j,'Na iPada lub Maca',()=>OFL.open([{path:j.path}])),'down','Pobierz na iPada lub Maca'),...(j.subs==='niepewne'?[b(j,'Wbuduj mimo to',()=>api('subs/again',{id:j.id,force:true}))]:[]),...UI.menu('Więcej: '+j.label,[b(j,'Otwórz plik',()=>api('biblioteka/pokaz',{job:j.id,folder:false}),'dom'),b(j,'Pokaż w folderze',()=>api('biblioteka/pokaz',{job:j.id,folder:true}),'dom'),...(j.subs?[b(j,'Szukaj napisów ponownie',()=>api('subs/again',{id:j.id}))]:[]),...(st.tv_dir?[b(j,'Kopiuj na TV',()=>api('tv/copy',{id:j.id}))]:[])],'sm')]:[]),
  ...(j.status==='błąd'?[b(j,'Ponów',()=>api('retry',{id:j.id}),'main')]:[]),...(ok?[]:[b(j,'Usuń z listy',async()=>{await api('forget',{id:j.id});jobs()})])))}),...(end.length?[]:[el('p',{className:'dim',style:'padding-top:12px',textContent:'Tu pojawią się gotowe pliki.'})]));
 if(focus?.startsWith('j_'))$(focus)?.focus()}
// ---------- biblioteka ----------
let shelf=[],libT=0;
const inLib=()=>location.hash.startsWith('#biblioteka'),libKey=()=>decodeURIComponent(location.hash.slice(12));
const many=(n,a,b,c)=>n+' '+(n===1?a:n%10>1&&n%10<5&&(n%100<12||n%100>14)?b:c),dec=x=>String(x).replace('.',',');
const shelfLoad=()=>api('biblioteka').then(r=>{const h=JSON.stringify(r.items);if(h!==libLoad.h){libLoad.h=h;shelf=r.items}if(inLib()&&!libKey())libDraw();wtable();oshows()}).catch(()=>{});
// tagi (rodzaj, gatunki, dekada) mozna laczyc; bez wybranego gatunku biblioteka dzieli sie na podpisane rzedy
const tag={k:'',g:new Set,d:0},decade=m=>Math.floor((parseInt(m.year)||0)/10)*10,KN={movie:'filmy',series:'seriale',anime:'anime',none:'bez dopasowania'},kindOf=m=>m.anime?'anime':m.id?m.kind:'none';
const tagFit=(m,k,g,d)=>(!k||kindOf(m)===k)&&[...g].every(x=>m.genres.includes(x))&&(!d||decade(m)===d),tagClear=(k='')=>{tag.k=k;tag.g=new Set;tag.d=0},
 // rodzaj wybiera sie duzymi przyciskami nad biblioteka; w panelu filtrow zostaje tylko „bez dopasowania”
 tagMore=()=>tag.g.size+(tag.d?1:0)+(tag.k==='none'?1:0);
for(const b of $('lk').children)b.onclick=()=>{tagClear(b.value);libShow(true)};
function libTags(l){const n=(k,g,d)=>l.filter(m=>tagFit(m,k,g,d)).length,chip=(t,c,on,f)=>c||on?[el('button',{type:'button',className:'chip tag',value:t,ariaPressed:on,onclick:()=>{f();libShow(true)}},t,el('i',{textContent:c}))]:[],grp=(t,c)=>c.length?[el('div',{role:'group',ariaLabel:t},el('h2',{textContent:t}),...c)]:[],box=$('ltg'),y=box.scrollTop,foc=box.contains(document.activeElement)&&document.activeElement.value;
 const gs=[...new Set(shelf.flatMap(m=>m.genres))].sort((a,b)=>gatPl(a).localeCompare(gatPl(b),'pl')),ds=[...new Set(shelf.map(decade))].filter(Boolean).sort((a,b)=>b-a),k_=tagMore();
 for(const b of $('lk').children){const c=l.filter(m=>!b.value||kindOf(m)===b.value).length,on=tag.k===b.value;b.ariaPressed=on;b.disabled=!c&&!on;b.lastChild.textContent=c||''}
 $('ltb').dataset.n=k_||'';$('ltb').ariaLabel=$('ltb').title='Filtry'+(k_?` (${k_})`:'');
 box.replaceChildren(...(k_?[el('button',{type:'button',className:'sm',textContent:'Wyczyść filtry',onclick:()=>{tagClear(tag.k==='none'?'':tag.k);libShow(true)}})]:[]),...grp('Gatunek',gs.flatMap(g=>chip(gatPl(g),n(tag.k,new Set([...tag.g,g]),tag.d),tag.g.has(g),()=>tag.g.delete(g)||tag.g.add(g)))),
  ...grp('Lata',ds.flatMap(d=>chip(d<1930||d>=2000?`${d}-${d+9}`:`Lata ${d%100}.`,n(tag.k,tag.g,d),tag.d===d,()=>tag.d=tag.d===d?0:d))),
  ...grp('Inne',chip('Bez dopasowania',n('none',tag.g,tag.d),tag.k==='none',()=>tag.k=tag.k==='none'?'':'none')));
 box.scrollTop=y;if(foc)[...box.querySelectorAll('.tag')].find(b=>b.value===foc)?.focus({preventScroll:true})}
// na waskim ekranie panel jest zwiniety, dopoki ktos go nie otworzy
const NARROW=matchMedia('(max-width:760px)');function libPanel(open){$('ltg').hidden=!open;$('ltb').ariaExpanded=open}
const libSide=()=>libPanel(!NARROW.matches&&localStorage.getItem('bib_filtry')==='1');libSide();NARROW.onchange=libSide;$('ltb').onclick=()=>{const o=$('ltg').hidden;libPanel(o);if(!NARROW.matches)localStorage.setItem('bib_filtry',o?'1':'0');rowArrows([...$('lg').children])};
const libTile=m=>el('button',{className:'tile',m,type:'button',onclick:()=>location.hash='#biblioteka/'+encodeURIComponent(m.key)},pic(m),el('b',{textContent:m.name}),
 el('span',{className:'dim',textContent:[m.year,m.kind==='series'?many(m.have,'odcinek','odcinki','odcinków'):m.anime&&'film',m.rating&&'★\u00a0'+dec(m.rating)].filter(Boolean).join(', ')}),...(seenTxt(m)?[el('span',{className:'own',textContent:seenTxt(m)})]:[]));
// w anime „Animacja” i „Anime” pasuja do wszystkiego, wiec nie robia za rzad, chyba ze nie ma nic innego
const kindGen=(m,k)=>{const a=[...new Set(m.genres)],b=a.filter(g=>g!=='Anime'&&g!=='Animation');return k==='anime'&&b.length?b:a};
function libRows(l,by){const out=new Map,add=(id,name,f,m)=>{const x=out.get(id);x?x.l.push(m):out.set(id,{id,name,f,l:[m]})};
 for(const m of l){const k=kindOf(m);if(k==='none')add('none','Bez dopasowania',()=>tag.k=k,m);else if(k==='anime'&&!tag.k)add('anime','Anime',()=>tag.k=k,m);
  else if(by==='dekady'){const d=decade(m);add(d+k,KN[k].replace(/^./,x=>x.toUpperCase())+(d?d<1930||d>=2000?` z lat ${d}-${d+9}`:` z lat ${d%100}.`:' bez roku'),d&&(()=>{tag.k=k;tag.d=d}),m)}
  else if(!m.genres.length)add('-'+k,'Bez gatunku – '+KN[k],null,m);
  else for(const g of kindGen(m,k))add(g+k,gatPl(g)+' – '+KN[k],()=>{tag.k=k;tag.g=new Set([g])},m)}
 const last=x=>x.id==='anime'?-1:x.id==='none'?2:x.f?0:1;
 return[...out.values()].sort((a,b)=>last(a)-last(b)||(kindOf(a.l[0])==='series')-(kindOf(b.l[0])==='series')||(by==='dekady'?parseInt(b.id)-parseInt(a.id):b.l.length-a.l.length)||a.name.localeCompare(b.name,'pl'))}
function libShow(top){const w=$('lq').value.toLowerCase().split(/\s+/).filter(Boolean),s=$('ls').value,by=$('lgr').value,num=x=>parseFloat(x)||0,G=$('lg');
 const f=sift(shelf,$('lq').value,m=>m.name+' '+m.year+' '+m.genres.join(' ')+' '+m.genres.map(gatPl).join(' ')+(m.anime?' anime':''));libTags(f);$('lc').classList.toggle('szuka',!!(w.length||tagMore()));KADR.hide();if(recent.l&&recent.k!==tag.k)recentShow();
 const l=f.filter(m=>tagFit(m,tag.k,tag.g,tag.d)).sort((a,b)=>s==='name'?a.name.localeCompare(b.name,'pl'):s==='added'||s==='size'?b[s]-a[s]:num(b[s])-num(a[s])||a.name.localeCompare(b.name,'pl'));
 const rows=l.length&&by&&!w.length&&tag.k!=='none'&&!(by==='dekady'?tag.d:tag.g.size),y=top===true?0:$('lc').scrollTop,was=new Map([...G.children].map(x=>[x.dataset.id,x.box?.scrollLeft]));G.className=rows?'rows':'grid';
 // spis odswieza sie sam, wiec przewiniecie rzedow musi to przetrwac
 G.replaceChildren(...(rows?libRows(l,by).map(x=>{const r=rowBox(x.name,x.f&&(()=>{x.f();libShow(true)}),x.l.length);r.dataset.id=x.id;r.box.replaceChildren(...x.l.slice(0,30).map(libTile));return r}):l.map(libTile)),...(shelf.length&&!l.length?[el('p',{className:'dim',style:'grid-column:1/-1',textContent:'Nic nie pasuje do tych filtrów i wyszukiwania.'})]:[]));
 if(rows){for(const r of G.children)if(was.get(r.dataset.id))r.box.scrollLeft=was.get(r.dataset.id);rowArrows([...G.children])}$('lc').scrollTop=y;libShow.as=libState()}
// z czego powstala lista; bez zmian nie budujemy jej drugi raz. Szerokosc 0 = byla ukryta, wiec strzalki rzedow sa nieznane
const libState=()=>{const w=$('lg').clientWidth;return w?JSON.stringify([w,libLoad.h,histLoad.h,$('lq').value,$('ls').value,$('lgr').value,tag.k,[...tag.g],tag.d]):''};
function libDraw(){const now=libState();if(!now||now!==libShow.as)libShow();else KADR.hide()}
async function libLoad(){clearTimeout(libT);const r=await api('biblioteka'),h=JSON.stringify(r.items);$('knb').textContent='Napisy'+(r.no_subs?` (czeka: ${r.no_subs})`:'');if(h!==libLoad.h||!r.items.length){libLoad.h=h;shelf=r.items}
 libDraw();const a=shelf.filter(m=>m.anime).length,f=shelf.filter(m=>!m.anime&&m.kind==='movie').length,s=shelf.length-f-a;$('lm').className=r.error?'err s':shelf.length&&!(r.busy&&libLoad.r)?'dim s':'dim s pusto';if(!r.busy)libLoad.r=false;
 $('lm').textContent=[shelf.length?many(f,'film','filmy','filmów')+', '+many(s,'serial','seriale','seriali')+(a?`, ${a} anime`:'')+', razem '+sz(shelf.reduce((a,m)=>a+m.size,0))+'.':r.busy?'':'Nie ma tu jeszcze żadnych filmów. Pobierz coś albo dodaj w „Foldery” folder, w którym je trzymasz.',r.busy?'Trwa odświeżanie: '+(r.step||'zaczynam')+'…':r.error].filter(Boolean).join(' ');
 $('lr').disabled=r.busy;if(r.busy&&inLib())libT=setTimeout(()=>libLoad().catch(()=>{}),1500)}
async function libFolders(b){const r=await api('biblioteka/foldery',b);$('lfl').replaceChildren(...r.map(f=>el('div',{className:'row'},el('span',{className:'grow',style:'overflow-wrap:anywhere',textContent:f.path+(f.there?'':' (nie widzę go, może dysk jest odłączony)')}),
 f.current?el('span',{className:'dim',textContent:'tu teraz pobierasz'}):el('button',{type:'button',textContent:'Usuń z listy',onclick:guard(async()=>{await libFolders({folder:f.path});await libLoad()})}))))}
const langs=(x,none)=>x?x.length?x.join(', '):none:'';
async function libGet(m,season,miss){await pick(m.kind,{id:m.id,name:m.name,year:m.year,poster:m.poster});if(!eps.length)return;sNo=season;fillEps();const want=new Set(miss.map(e=>e.episode));
 sel=new Set(eps.filter(e=>e.season===season&&want.has(e.episode)).map(e=>e.id));table();if(sel.size)find()}
// pyta, a potem usuwa z dysku; name = co dokladnie znika
function libDel(m,files,name,sea,after,names=[]){const D=$('fix'),l=files.filter(f=>f.there),off_=files.length-l.length,no=el('button',{type:'button',textContent:'Anuluj',onclick:()=>D.close()}),yes=el('button',{type:'button',className:'main',textContent:'Usuń z dysku'});
 yes.onclick=guard(async()=>{yes.disabled=no.disabled=true;msg('Usuwam…');let r;try{r=await api('biblioteka/usun',{paths:l.map(f=>f.path)})}finally{yes.disabled=no.disabled=false}D.close();
  jobs();if(wany())wload().catch(()=>{});libLoad().catch(()=>{});if(after)await after();else if(r.gone.length===m.files.length)location.hash='#biblioteka';else await libItem(m.key,sea);
  msg(r.errors.length?'Nie usunięto: '+r.errors.join('; ')+'.':'Usunięto: '+name+'.',r.errors.length)});
 D.replaceChildren(el('div',{className:'stack'},el('h2',{style:'overflow-wrap:anywhere',textContent:'Usunąć '+name+'?'}),el('p',{textContent:`Z dysku ${l.length===1?'zniknie 1 plik':'znikną pliki: '+l.length} (${sz(l.reduce((a,f)=>a+f.size,0))}), razem z osobnymi napisami.`+(off_?` Pliki na odłączonym dysku (${off_}) zostaną.`:'')}),...(names.length?[el('ul',{className:'s',style:'margin:0;padding-left:20px;max-height:40vh;overflow:auto;overflow-wrap:anywhere'},...names.map(n=>el('li',{textContent:n})))]:[]),
  el('p',{className:'dim s',textContent:'Pliki trafią do Kosza, więc miejsce zwolni się po jego opróżnieniu. Z pendrive’a i dysku sieciowego znikną od razu, bez możliwości przywrócenia.'}),el('div',{className:'row'},el('span',{className:'gap'}),no,yes)));D.showModal();no.focus()}
// ---------- historia ogladania z Jellyfina i Stremio ----------
let hist={items:[],linked:[]},hmax=40,histT=0;
const seen=m=>m.id?hist.items.find(x=>x.kind===m.kind&&x.id===m.id):null,epSeen=(h,s,e)=>!!h?.episodes.some(([z,l])=>z===s&&l.includes(e)),
 hday=x=>x?new Date(x+'Z').toLocaleDateString('pl',{day:'numeric',month:'long',year:'numeric'}):'',
 seenTxt=m=>{const h=seen(m),own=m.seen||[];if(!h&&!own.length)return'';if(m.kind==='movie')return'✓ obejrzane';const n=m.eps.filter(([s,e])=>epSeen(h,s,e)||own.some(x=>x[0]===s&&x[1]===e)).length;return n?n===m.eps.length?'✓ obejrzane':`✓ obejrzane ${n} z ${m.eps.length}`:''};
// co wlaczyc: ostatnio ogladany odcinek (path), potem pierwszy nieobejrzany
const nextUp=(m,path)=>{const h=seen(m),ok=m.files.filter(f=>f.there);return ok.find(f=>f.path===path)||ok.find(f=>!f.watch.done&&!epSeen(h,f.season,f.episode))||ok[0]};
async function histLoad(refresh){clearTimeout(histT);const r=await api('historia'+(refresh?'?refresh=1':'')),h=JSON.stringify(r.items);hist=r;if(h!==(histLoad.h||'[]')){histLoad.h=h;if(inLib()){if(libKey())libItem(libKey(),libItem.sea).catch(()=>{});else libShow()}}
 histShow();if(r.busy)histT=setTimeout(()=>histLoad().catch(()=>{}),1500)}
function histShow(){const k=$('hk').value,all=hist.items,l=sift(all.filter(x=>!k||x.kind===k),$('hq').value,x=>x.name),m=$('hm'),f=all.filter(x=>x.kind==='movie').length;
 m.className=hist.error?'err s':'dim s';m.replaceChildren([hist.error,!hist.linked.length?'Połącz Jellyfin albo Stremio, a zobaczysz tu wszystko, co obejrzano.':all.length?`${many(f,'film','filmy','filmów')} i ${many(all.length-f,'serial','seriale','seriali')} z ${hist.linked.join(' i ').replace('Jellyfin','Jellyfina')}.`:hist.busy||hist.error?'':'Nie ma tu jeszcze nic obejrzanego.',all.length&&!l.length?'Nic nie pasuje do filtra.':'',hist.busy?'Trwa odświeżanie…':''].filter(Boolean).join(' '));
 for(const[n,h]of[['Jellyfin','jellyfin'],['Stremio','obejrzane']])if(!hist.linked.includes(n))m.append(' ',el('a',{href:'#ustawienia/'+h,textContent:'Połącz '+n}));
 $('hr').disabled=!!hist.busy;$('hr').hidden=!hist.linked.length;
 $('ht').replaceChildren(...(l.length?[el('table',{},el('thead',{},el('tr',{},...[['Tytuł','','width:36%'],['Obejrzane'],['Ostatnio','m2'],['Gdzie','m2'],['']].map(([t,c='',y=''])=>el('th',{textContent:t,className:c,style:y})))),el('tbody',{},...l.slice(0,hmax).map(x=>{const s=x.id&&onShelf(x.kind,x.id);
  return el('tr',{},el('td',{},el('label',{style:'cursor:default'},...thumb(x.poster),el('span',{textContent:yr(x)}))),el('td',{textContent:x.kind==='movie'?'cały film':x.episodes.map(([s,e])=>(s?'sezon '+s:'specjalne')+': '+spans(e)).join('; ')}),el('td',{className:'n m2',textContent:hday(x.last)}),el('td',{className:'m2',textContent:x.sources.join(' i ')}),
  el('td',{},...(s?[el('button',{type:'button',textContent:'W bibliotece',onclick:()=>location.hash='#biblioteka/'+encodeURIComponent(s.key)})]:x.id?[el('button',{type:'button',textContent:x.kind==='movie'?'Źródła':'Odcinki',onclick:guard(()=>pick(x.kind,{id:x.id,name:x.name,year:x.year,poster:x.poster,season:x.episodes.at(-1)?.[0]||x.episodes[0]?.[0]}))})]:[])))})))]:[]));
 $('hmore').hidden=l.length<=hmax;$('hmore').textContent=`Pokaż więcej (${l.length-hmax})`}
$('hq').oninput=$('hk').onchange=()=>{hmax=40;histShow()};$('hmore').onclick=()=>{hmax+=40;histShow()};$('hr').onclick=guard(()=>histLoad(true));
for(const b of document.querySelectorAll('.tabs [data-h],#lmv [data-h]'))b.onclick=()=>location.hash='#'+b.dataset.h;
// ---------- obejrzane w Jellyfin: podpowiedzi, co usunac ----------
let cln={items:[]},clSel=new Set,clReq=0;
const clId=x=>x.key+'|'+x.season,clName=x=>`„${x.name}”`+(x.kind==='series'?x.season?`, sezon ${x.season}`:', odcinki specjalne':x.year?` (${x.year})`:''),
 spans=l=>l.reduce((a,n)=>{const z=a[a.length-1];if(z&&z[1]===n-1)z[1]=n;else a.push([n,n]);return a},[]).map(([a,b])=>a===b?a:a+'-'+b).join(', ');
async function clLoad(b){const n=++clReq;if(!b&&!cln.items.length)$('clm').textContent='Sprawdzam w Jellyfin…';const r=await api('biblioteka/obejrzane',b);if(n===clReq){cln=r;clShow()}}
function clShow(){const l=cln.items,sum=x=>sz(x.reduce((a,i)=>a+i.size,0));clSel=new Set(l.map(clId).filter(i=>clSel.has(i)));
 const ask=cln.users.length>1&&!cln.user&&!cln.error;$('cln').hidden=!l.length&&!ask;$('cln').replaceChildren(el('span',{textContent:ask?'Mogę podpowiadać, które obejrzane pliki usunąć.':`Obejrzane, możesz usunąć: ${sum(l)}`}),el('button',{type:'button',className:'sm',textContent:ask?'Wybierz konto w Jellyfin':'Przejrzyj',onclick:()=>location.hash='#obejrzane'}));
 $('clul').hidden=cln.users.length<2;$('clu').replaceChildren(...(ask?[el('option',{value:'',textContent:'wybierz'})]:[]),...cln.users.map(u=>el('option',{value:u.id,textContent:u.name,selected:u.id===cln.user})));
 const m=$('clm');m.className=cln.error?'err s':'dim s';m.replaceChildren(!cln.linked?'Połącz aplikację z Jellyfin w Ustawieniach, a pokażę tu to, co już obejrzano.':cln.error||(ask?'Wybierz u góry konto, na którym oglądasz. Pokażę to, co jest na nim obejrzane.':l.length?'Nic nie znika samo. Zaznacz, co usunąć. Ulubionych z Jellyfin tu nie ma.':'Nie ma tu nic do usunięcia. Pojawią się tu filmy i odcinki oznaczone w Jellyfin jako obejrzane, oprócz ulubionych.'));
 if(!cln.linked)m.append(' ',el('a',{href:'#ustawienia/jellyfin',textContent:'Otwórz ustawienia'}));
 if(cln.kept)m.append(` Zostawione pliki: ${cln.kept}. `,el('button',{type:'button',className:'bare sm',textContent:'Pokaż je znowu',onclick:guard(()=>clLoad({keep:null}))}));
 const go=()=>{const s=l.filter(x=>clSel.has(clId(x))),f=s.flatMap(x=>x.files);$('clgo').hidden=!l.length;
  $('clgo').replaceChildren(el('span',{className:'grow',textContent:s.length?`Zaznaczono ${many(f.length,'plik','pliki','plików')}, ${sum(s)}`:'Nic nie zaznaczono'}),
   el('button',{type:'button',className:'main',textContent:'Usuń zaznaczone',disabled:!s.length,onclick:()=>libDel({files:f},f,s.length===1?clName(s[0]):many(f.length,'obejrzany plik','obejrzane pliki','obejrzanych plików'),0,()=>clLoad(),s.length>1?s.map(clWhat):[])}));
  const a=$('clall');if(a){a.checked=s.length===l.length;a.indeterminate=!!s.length&&s.length<l.length}};
 const box=(p,f)=>el('input',{type:'checkbox',...p,onchange:e=>{f(e.target.checked);go()}});
 $('clt').replaceChildren(...(l.length?[el('table',{},el('thead',{},el('tr',{},el('th',{},el('label',{className:'ln'},box({id:'clall'},on=>{clSel=new Set(on?l.map(clId):[]);for(const c of $('clt').querySelectorAll('tbody input'))c.checked=on}),'Tytuł')),...['Obejrzane','Ostatnio','Rozmiar',''].map((x,i)=>el('th',{textContent:x,className:i===1?'m2':''})))),
  el('tbody',{},...l.map(x=>el('tr',{},el('td',{},el('label',{},box({checked:clSel.has(clId(x))},on=>clSel[on?'add':'delete'](clId(x))),x.poster?el('img',{src:x.poster,alt:'',loading:'lazy'}):'',el('span',{textContent:clName(x)}))),
   el('td',{textContent:x.kind==='movie'?'cały film':x.episodes.length===x.total?`wszystkie pobrane (${x.total})`:`${x.episodes.length} z ${x.total} pobranych: ${spans(x.episodes)}`}),el('td',{className:'n m2',textContent:x.last?x.last.split('-').reverse().join('.'):''}),el('td',{className:'n',textContent:sz(x.size)}),
   el('td',{},el('button',{type:'button',textContent:'Zostaw',title:'Nie proponuj więcej',onclick:guard(()=>clLoad({keep:x.files.map(f=>f.path)}))}))))))]:[]));go()}
const clWhat=x=>clName(x)+(x.kind==='series'?`, odcinki ${spans(x.episodes)}`:'');
$('clx').onclick=()=>location.hash='#biblioteka';$('clu').onchange=guard(async()=>{clSel=new Set;await clLoad({user:$('clu').value});await histLoad()});
async function libItem(key,sea){const[m,rec]=await Promise.all([api('biblioteka/pozycja?key='+encodeURIComponent(key)),api('odtwarzacz/ostatnie').catch(()=>[])]);if(libKey()!==key)return;const ser=m.kind==='series',box=$('li'),hs=seen(m);
 const isSeen=f=>f.watch.done||(ser?epSeen(hs,f.season,f.episode):!!hs),
  // obejrzane oznacza sie razem z drugim plikiem tego samego odcinka albo filmu
  mark=(l,what,ta)=>{if(!l.length)return[];const on=!l.every(isSeen),t=(on?'':'nie')+(/^odcinki/.test(what)?'obejrzane':'obejrzany'),all=m.files.filter(f=>l.some(x=>!ser||x.season===f.season&&x.episode===f.episode));
   return[el('button',{type:'button',textContent:`Oznacz ${what} jako ${t}`,onclick:guard(async()=>{await api('biblioteka/oznacz',{paths:all.map(f=>f.path),on});const h=histLoad.h;await histLoad().catch(()=>{});if(h===histLoad.h)await libItem(key,libItem.sea);msg(`${ta} ${t}.`)})})]},
  go=(f,folder)=>guard(()=>api('biblioteka/pokaz',{path:f.path,folder})),
  // przy odcinku na wierzchu sa tylko odtwarzanie, podsumowanie i pobieranie, reszta razem z danymi pliku w menu
  more=(f,what=`„${m.name}”, sezon ${f.season}, odcinek ${f.episode}`)=>[SER.inf(f),...(ser?mark([f],'odcinek','Odcinek '+(f.episode??'')+' oznaczony jako'):[]),KON.ui(f)[0],el('button',{type:'button',className:'dom',title:'W odtwarzaczu na komputerze',textContent:'Otwórz plik',disabled:!f.there,onclick:go(f,false)}),el('button',{type:'button',className:'dom',textContent:'Pokaż w folderze',disabled:!f.there,onclick:go(f,true)}),el('button',{type:'button',textContent:'Usuń',disabled:!f.there,onclick:()=>libDel(m,[f],what,f.season)})];
 const D=$('fix'),q=el('input',{className:'grow',value:m.guess,required:true}),res=el('div',{className:'row'}),base=el('select',{},el('option',{value:m.kind,textContent:ser?'Serial':'Film'}),el('option',{value:'anime',textContent:'Anime'}));base.setAttribute('aria-label','Gdzie szukać');q.setAttribute('aria-label','Tytuł do dopasowania');
 const set=id=>guard(async()=>{const r=await api('biblioteka/popraw',{key,id});D.close();history.replaceState(null,'','#biblioteka/'+encodeURIComponent(r.key));await libItem(r.key);msg(id?'Tytuł poprawiony.':'Dopasowanie usunięte.')});
 const fix=()=>{res.replaceChildren();D.replaceChildren(el('div',{className:'stack'},el('h2',{textContent:'Wskaż właściwy tytuł'}),el('form',{className:'row',onsubmit:guard(async e=>{e.preventDefault();res.replaceChildren('Szukam…');const r=(await api(`search?kind=${base.value}&q=`+encodeURIComponent(q.value.trim())).catch(e=>{res.replaceChildren();throw e})).filter(x=>(x.kind||m.kind)===m.kind);
  res.replaceChildren(...(r.length?r.slice(0,12).map(x=>el('button',{type:'button',style:'height:auto;min-height:40px;white-space:normal',textContent:yr(x),onclick:set(x.id)})):['Brak wyników. Spróbuj tytułu angielskiego.']))})},base,q,el('button',{className:'main',textContent:'Szukaj'})),res,
  el('div',{className:'row'},...(m.id?[el('button',{type:'button',textContent:'Usuń dopasowanie',onclick:set('')})]:[]),el('span',{className:'gap'}),el('button',{type:'button',textContent:'Anuluj',onclick:()=>D.close()}))));D.showModal();q.focus()};
 const wrong=el('button',{type:'button',textContent:m.id?'To nie ten tytuł?':'Wskaż właściwy tytuł',className:m.id?'':'szk',onclick:fix}),del=el('button',{type:'button',textContent:ser?'Usuń serial':'Usuń film',disabled:!m.files.some(f=>f.there),onclick:()=>libDel(m,m.files,`„${m.name}”`)}),[auto,obs]=ser&&m.id?obPair(m):[];
 const dl=l=>el('dl',{},...l.filter(x=>x[1]).flatMap(([n,v])=>[el('dt',{textContent:n}),el('dd',{textContent:v})])),size=sz(m.files.reduce((a,f)=>a+f.size,0)),one=!ser&&m.files.length<2,hero=el('div',{className:'hero_'}),czyn=el('div',{className:'czyn'}),under=[],heroMenu=ser?UI.menu('Więcej: cały serial',[...mark(m.files,'cały serial','Serial oznaczony jako'),...(m.id?[auto,wrong]:[]),del]):UI.menu('Więcej: cały film',[...mark(m.files,'film','Film oznaczony jako'),...(one?more(m.files[0],`„${m.name}”`).slice(0,-1):[]),...(m.id?[wrong]:[]),del]);
 if(ser){const all=[...new Set(m.files.map(f=>f.season))],body=el('div',{className:'stack',style:'gap:16px'}),dn=el('span',{style:'display:contents'}),name=s=>s?'Sezon '+s:'Specjalne',next=nextUp(m,rec.find(x=>x.key===key)?.path);
  czyn.append(...SER.hero(next,all.filter(Boolean).length>1),dn,...heroMenu,...(next?KADR.left(next.watch.pos,next.watch.dur):[]));
  const show=s=>{sea=libItem.sea=s;const miss=m.missing.filter(e=>e.season===s),l=m.files.filter(f=>f.season===s);dn.replaceChildren(SER.down(l,s?`Pobierz cały sezon ${s} na iPada lub Maca`:'Pobierz odcinki specjalne na iPada lub Maca',[]));
   const list=SER.list(m,s,hs,more),[wyb,bar]=SER.pick(l,x=>[...mark(x,'odcinki','Odcinki oznaczone jako'),SER.down(x,'Pobierz zaznaczone na iPada lub Maca',[],naMaca('Na iPada lub Maca'))]);
   body.replaceChildren(el('div',{className:'row sez'},...all.map(x=>{const b=el('button',{type:'button',className:'chip',textContent:name(x),onclick:()=>show(x)});b.setAttribute('aria-pressed',x===s);return b}),
    ...(m.other||[]).map(x=>{const b=UI.both(el('button',{type:'button',className:'chip brak',title:'Niepobrany, wybierz odcinki',onclick:guard(()=>libGet(m,x,[]))}),'down',name(x));b.ariaLabel=name(x)+', niepobrany, wybierz odcinki';return b}),el('span',{className:'gap'}),...(l.length>1?[wyb]:[]),
    ...(miss.length?[el('button',{type:'button',className:'bare',title:'Nie masz odcinków: '+spans(miss.map(e=>e.episode)),textContent:'Pobierz brakujące ('+miss.length+')',onclick:guard(()=>libGet(m,s,miss))})]:[]),
    ...(all.length>1?UI.menu('Więcej: '+name(s).toLowerCase(),[...mark(l,s?'sezon':'odcinki specjalne',s?`Sezon ${s} oznaczony jako`:'Odcinki specjalne oznaczone jako'),el('button',{type:'button',textContent:s?'Usuń sezon':'Usuń specjalne',disabled:!l.some(f=>f.there),onclick:()=>libDel(m,l,`„${m.name}”, ${s?'sezon '+s:'odcinki specjalne'}`)})]):[])),
    list,bar,...noSubsAll(l));KADR.move()};show(all.includes(sea)?sea:all[0]);under.push(body)}
 else{const row=(f,...x)=>[UI.both(el('button',{className:(one?'main ':'')+'hero',type:'button',disabled:!f.there,onclick:()=>watch(f.path)}),'play',f.watch.pos>5?'Wznów':'Oglądaj'),SER.down([f],'Pobierz na iPada lub Maca',[]),...x,...KADR.left(f.watch.pos,f.watch.dur)],gone=f=>f.there?[]:[el('p',{className:'err s',textContent:'Dysk jest odłączony.'})],why=f=>f.no_subs?.tekst?[noSubs([f],'Czemu bez napisów')]:[];under.push(SAG.line(m.id));
  if(one){const f=m.files[0];czyn.append(...row(f,...heroMenu));under.push(f.ui[1],...gone(f),...why(f))}
  else{czyn.append(...heroMenu);under.push(...m.files.map(f=>el('div',{className:'stack plik'},el('div',{className:'czyn'},...row(f,...UI.menu('Więcej: '+f.name,more(f,`„${f.name}”`)))),el('div',{className:'s dim',textContent:SER.facts(f)+'\n'+f.name}),f.ui[1],...gone(f),...why(f))))}}
 hero.append(KADR.title('h1',m),el('div',{className:'mt',textContent:[m.year,m.genres.slice(0,3).map(g=>gatPl(g).toLowerCase()).join(', '),!ser&&m.files[0].minutes?m.files[0].minutes+' min':m.runtime,m.rating&&'★\u00a0'+dec(m.rating)].filter(Boolean).join('  ·  ')}),
  ...(hs?[el('p',{className:'own',textContent:'✓ '+(ser?'Ostatnio oglądane':'Obejrzane')+(hs.last?' '+hday(hs.last):'')+', '+hs.sources.join(' i ')})]:!ser&&m.files.some(f=>f.watch.done)?[el('p',{className:'own',textContent:'✓ Obejrzane'})]:[]),el('p',{className:'dsc',textContent:m.description||(m.id?'Brak opisu.':'Nie wiem na pewno, co to za tytuł. Wskaż go, a pobiorę plakat i opis.')}),...(m.id?[]:[wrong]),czyn);
 box.replaceChildren(el('div',{className:'row'},UI.ico(el('button',{type:'button',onclick:()=>location.hash='#biblioteka'}),'back','Wróć'),el('span',{className:'gap'}),...(obs?[obs]:[])),
  el('div',{className:'fill film'+(ser?' ser':'')},hero,...under,dl([['Reżyseria',m.director.join(', ')],['Obsada',m.cast.slice(0,5).join(', ')],['Na dysku',(ser?many(m.files.length,'odcinek','odcinki','odcinków')+', ':one?'':m.files.length+' pliki, ')+size]])));
 if(obs)obs.classList.add('szk');KADR.set(m);
 KON.watch(key,m.files,()=>libItem(key,libItem.sea))}
//IKONY
//NOTATKI
//KADR
//SERIAL
//ODTWARZACZ
//REKOMENDACJE
//KONTROLA
//WYDAJNOSC
//PODGLAD
//PODSUMOWANIE
//SAGI
//MANGA
$('fix').onclose=()=>document.body.append($('msg'));
const PANS={dodatki:'p_dodatki',napisy:'nf',odtwarzanie:'p_odtwarzanie',telewizor:'tf',zrzuty:'zrf',watchlista:'p_watchlista',jellyfin:'jf',obejrzane:'sy',opisy:'of',zdalny:'zd',dekoder:'dk',wydajnosc:'wy',aplikacja:'uf'};
// kazde wejscie na ekran z lista odswieza ja u zrodla, ale nie czesciej niz co pol minuty, bo AniList ogranicza liczbe zapytan
const came={},ERR=e=>msg(e.message,1);
function enter(v,key){if(v==='biblioteka'&&!key)recent().catch(()=>{});if(key||!['watchlista','seriale','biblioteka','historia'].includes(v)){if(key)histLoad().catch(()=>{});return}
 const now=Date.now(),old=now-(came[v]||0)>3e4;if(old)came[v]=now;
 if(v==='watchlista'){if(old&&wany()){const b=$('wr');b.disabled=true;wload(true).catch(ERR).finally(()=>{b.disabled=false})}}
 else if(v==='seriale')oload(old).catch(ERR);
 else{histLoad(old).catch(v==='historia'?ERR:()=>{});if(old&&v==='biblioteka')api('biblioteka/odswiez',{}).then(libLoad).catch(ERR)}}
document.addEventListener('visibilitychange',()=>{const[v,k]=location.hash.slice(1).split('/');if(!document.hidden)enter(v,k)});
function view(){let[v,s]=location.hash.slice(1).split('/');if(!['przegladaj','watchlista','seriale','biblioteka','kolekcje','historia','podsumowanie','zrzuty','mangi','czytaj','rekomendacje','obejrzane','napisy','pomylone','pobieranie','ustawienia','ogladaj','tv'].includes(v))v='';const key=v==='biblioteka'?libKey():'';POM.ekran(v==='przegladaj'||!v&&!serial?'szukaj':!v?'tytul':key?'pozycja':v);document.body.dataset.v=v==='przegladaj'?'':v;playerRoute(v==='ogladaj'?decodeURIComponent(location.hash.slice(9)):'');
 for(const[i,x]of[['vs',v==='przegladaj'||!v&&!serial],['title',!v&&serial],['lbx',v==='watchlista'],['obx',v==='seriale'],['lib',v==='biblioteka'],['cl',v==='obejrzane'],['kn',v==='napisy'],['pm',v==='pomylone'],['hi',v==='historia'],['pod',v==='podsumowanie'],['sag',v==='kolekcje'],['zr',v==='zrzuty'],['mg',v==='mangi'],['rek',v==='rekomendacje'],['dl',v==='pobieranie'],['st',v==='ustawienia']])$(i).hidden=!x;
 for(const b of document.querySelectorAll('nav>button'))b.dataset.v===(['kolekcje','obejrzane','napisy','pomylone','historia','podsumowanie','zrzuty','ogladaj'].includes(v)?'biblioteka':v==='czytaj'?'mangi':v==='przegladaj'?'':v)?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current');
 if($('dr').open)$('dr').close();if($('fix').open)$('fix').close();$('pf').open=false;$('pf').hidden=v==='watchlista'&&wtabsrc==='now';if(v==='watchlista')$('wtb').insertBefore($('pf'),$('wr'));else if(v==='seriale')$('otb').insertBefore($('pf'),$('or'));else if(v==='kolekcje')$('sgh').insertBefore($('pf'),$('sgf'));else $('stb').insertBefore($('pf'),$('find'));$('wpl').hidden=v==='watchlista'||v==='seriale'||v==='kolekcje';
 if(v==='ustawienia'){if(!PANS[s])s='dodatki';if(s==='obejrzane')syLoad().catch(()=>{});if(s==='odtwarzanie')ODT.prefs();if(s==='zdalny')zLoad();if(s==='dekoder')DEK.enter();if(s==='wydajnosc')WYD.enter();else WYD.leave();for(const k in PANS)$(PANS[k]).hidden=k!==s;for(const b of $('secs').children)b.dataset.s===s?b.setAttribute('aria-current','true'):b.removeAttribute('aria-current')}
 if(!$('vs').hidden)pgShow(v==='przegladaj');clearTimeout(libT);enter(v,key);if(v==='seriale')KAL.enter(s||'');if(v!=='ustawienia')WYD.leave();if(v==='rekomendacje')REK.enter(s);if(v==='podsumowanie')ROK.enter(s);else ROK.leave();if(v==='kolekcje')SAG.enter();else SAG.leave();if(v==='zrzuty')ZRZ.enter();else ZRZ.leave();if(v==='mangi')MAN.enter();else MAN.leave();CZY.route(v==='czytaj');if(v==='pobieranie')OFL.enter();else OFL.leave();if(v==='napisy')KON.enter();else KON.leave();if(v==='pomylone')PML.enter();else PML.leave();if(v==='obejrzane'||v==='biblioteka'&&!key)clLoad().catch(e=>{if(v==='obejrzane')msg(e.message,1)});if(v!=='biblioteka')return KADR.clear();$('ll').hidden=!!key;$('li').hidden=!key;if(key){$('li').replaceChildren();libItem(key).catch(e=>msg(e.message,1))}else{libLoad().catch(e=>msg(e.message,1));if($('lf').open)guard(libFolders)()}}
for(const b of document.querySelectorAll('nav>button'))b.onclick=()=>{const h=b.dataset.v,now=document.body.dataset.v===h;if(now&&!h){serial=false;qEnd()}if(now&&h==='biblioteka'){tagClear();$('lq').value=''}if(location.hash.slice(1)===h)view();else location.hash=h};
for(const b of $('secs').children)b.onclick=()=>location.hash='#ustawienia/'+b.dataset.s;
window.onhashchange=view;
$('lq').oninput=()=>libShow(true);for(const i of['lgr','ls']){const v=localStorage.getItem('bib_'+i);if(v!==null)$(i).value=v;if($(i).selectedIndex<0)$(i).selectedIndex=0;$(i).onchange=()=>{localStorage.setItem('bib_'+i,$(i).value);libShow(true)}}
$('lr').onclick=guard(async()=>{await api('biblioteka/odswiez',{});libLoad.r=true;await libLoad()});$('lf').ontoggle=()=>{if($('lf').open)guard(libFolders)()};
$('lfa').onclick=guard(async()=>{const r=await api('folder',{initial:st.movie_dir});if(r.folder){await libFolders({folder:r.folder,add:true});await libLoad()}});
view();
const OFF=8;
// w spoczynku nie pytamy o miejsce, zeby nie budzic uspionego dysku
setInterval(()=>{if(!document.hidden&&J.some(j=>!fin.includes(j.status)))disks()},15e3);
setInterval(jobs,1000);jobs();shelfLoad();histLoad().catch(()=>{});guard(async()=>{await state();disks();if(!st.addons.length&&location.hash.length<2)location.hash='#ustawienia/dodatki';oload().catch(()=>{});await wload()})();setInterval(()=>{if(document.hidden)return;if(wany())wload().catch(()=>{});oload().catch(()=>{});histLoad().catch(()=>{})},9e5);
//TRYB_TV
</script></body></html>"""
for place, part in (("/*PRZEGLADANIE*/", przegladanie.CSS), ("<!--PRZEGLADANIE-->", przegladanie.HTML),
                    ("//PRZEGLADANIE", przegladanie.JS), ("/*ODTWARZACZ*/", odtwarzacz_strona.CSS), ("//NOTATKI", notatki_strona.JS), ("//IKONY", ikony_strona.JS), ("/*IKONY*/", ikony_strona.CSS), ("<!--KADR-->", kadr_strona.HTML), ("/*KADR*/", kadr_strona.CSS), ("//KADR", kadr_strona.JS), ("//SERIAL", serial_strona.JS), ("/*SERIAL*/", serial_strona.CSS), ("/*NOTATKI*/", notatki_strona.CSS), ("//ODTWARZACZ", odtwarzacz_strona.JS),
                    ("/*KALENDARZ*/", kalendarz_strona.CSS), ("<!--KALENDARZ_ZAKLADKI-->", kalendarz_strona.TABS), ("<!--KALENDARZ_TIMER-->", kalendarz_strona.TIMER), ("<!--KALENDARZ-->", kalendarz_strona.HTML), ("//KALENDARZ", kalendarz_strona.JS),
                    ("/*KONTROLA*/", kontrola_strona.CSS), ("<!--KONTROLA-->", kontrola_strona.HTML + pomylone_strona.HTML), ("//KONTROLA", kontrola_strona.JS + pomylone_strona.JS),
                    ("<!--DEKODER-->", dekoder_strona.HTML), ("//DEKODER", dekoder_strona.JS), ("/*WYDAJNOSC*/", wydajnosc_strona.CSS), ("<!--WYDAJNOSC-->", wydajnosc_strona.HTML), ("//WYDAJNOSC", wydajnosc_strona.JS), ("//POMIAR", wydajnosc_strona.POMIAR), ("/*REKOMENDACJE*/", rekomendacje_strona.CSS + premiery_strona.CSS), ("<!--REKOMENDACJE-->", rekomendacje_strona.HTML), ("//REKOMENDACJE", premiery_strona.JS + rekomendacje_strona.JS),
                    ("<!--REK_MENU-->", rekomendacje_strona.NAV), ("/*PODGLAD*/", podglad_strona.CSS), ("//PODGLAD", podglad_strona.JS), ("//SAGI", sagi_strona.JS), ("<!--MANGA_MENU-->", manga_strona.NAV), ("//MANGA", manga_strona.JS + manga_czytnik.JS), ("<!--ODTWARZACZ_UST-->", odtwarzacz_strona.USTAWIENIA), ("<!--ODTWARZACZ-->", odtwarzacz_strona.HTML + manga_czytnik.HTML), ("/*PODSUMOWANIE*/", podsumowanie_strona.CSS + sagi_strona.CSS + zrzuty_strona.CSS + offline_strona.CSS + manga_strona.CSS + manga_czytnik.CSS), ("<!--PODSUMOWANIE-->", podsumowanie_strona.HTML + sagi_strona.HTML + zrzuty_strona.HTML + manga_strona.HTML), ("//PODSUMOWANIE", podsumowanie_strona.JS + zrzuty_strona.JS + offline_strona.JS), ("/*TRYB_TV*/", tryb_tv.CSS), ("<!--TV_MENU-->", tryb_tv.NAV), ("<!--TRYB_TV-->", tryb_tv.HTML), ("//TRYB_TV", tryb_tv.JS)):
    PAGE = PAGE.replace(place, part)
PAGE_REMOTE = PAGE.replace("<body>", '<body class="zdalnie">', 1)      # chowa przyciski, ktore dzialaja tylko na miejscu


@functools.lru_cache(maxsize=1)
def page_gzip(page):
    return gzip.compress(page.encode("utf-8"), 9)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # na Windows SO_REUSEADDR pozwolilby odpalic dwie kopie na jednym porcie
    allow_reuse_address = os.name != "nt"


def open_page(url):
    if not okno.JEST and "PICKER_NO_BROWSER" not in os.environ and "PICKER_RELOAD" not in os.environ:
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
    if COPIED and okno.TEST:
        save_config(okno.ustaw_kopie(load_config()))
    try:
        zdalny.WLASCICIEL.update(load_config()["zdalny"])
    except Exception as e:      # bez tego dziala wszystko poza dostepem zdalnym
        print("Dostęp zdalny:", explain(e))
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
    try:
        auto = load_config()["auto_install"]
    except Exception:       # uszkodzone ustawienia pokaze strona
        auto = False
    if not updated and auto:        # tylko wtedy warto czekac z otwarciem na odpowiedz GitHuba
        try:
            if check_update(timeout=5):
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
            ikona = skrot.zrob_ikone(DATA_DIR)
            if ikona == "nazwa":
                LIFE["info"] = "Aplikacja nazywa się teraz Komado, a jej ikona na pulpicie ma nową nazwę. Ustawienia i pobrane pliki zostają bez zmian."
            elif ikona:
                LIFE["info"] = "Na pulpicie jest teraz ikona „Komado”. Aplikacja włącza się też sama razem z Windowsem i daje znać o nowych wersjach."
        except Exception as e:      # bez ikony zostaje start.bat
            print(e)
    try:
        restore_queue()
    except Exception as e:      # zla kolejka nie moze blokowac aplikacji
        print("Nie udało się wznowić kolejki:", explain(e))
    LIFE.update(boot=False, used=time.monotonic())
    wydajnosc.uruchomiono(time.monotonic() - STARTED)
    biblioteka.odswiez(library_dirs)
    if not okno.TEST:
        kontrola.wznow()
    offline.uruchom()
    try:
        year_backfill()
    except Exception as e:
        print("Podsumowanie roku:", explain(e))
    try:
        CONFIG.with_name("Komado.apk").unlink(missing_ok=True)      # zostal po dawnej aplikacji na dekoder
        dekoder.otworz(load_config()["dekoder"])
    except Exception as e:      # bez tego dziala wszystko poza aplikacja na telewizorze
        print("Telewizor:", explain(e))
    threading.Thread(target=watch_updates, daemon=True).start()
    threading.Thread(target=watch_watched, daemon=True).start()
    threading.Thread(target=watch_recaps, daemon=True).start()
    threading.Thread(target=watch_batches, daemon=True).start()
    threading.Thread(target=watch_episodes, daemon=True).start()
    for work in () if okno.TEST else (watch_progress, watch_subs, watch_marks):     # zapisuja we wspolnych plikach i na kontach
        threading.Thread(target=work, daemon=True).start()
    threading.Thread(target=watch_premieres, daemon=True).start()
    threading.Thread(target=manga.pilnuj, args=(lambda: UPDATE["restart"], manga_dir, manga_account), daemon=True).start()
    threading.Thread(target=watch_catalog, daemon=True).start()
    if skrot.W_TLE:
        print(f"Działa w tle: {url}")
    else:
        print(f"Komado działa: {url}\nNie zamykaj tego okna podczas pobierania.")
    try:
        while serving.is_alive():
            serving.join(1)
    except KeyboardInterrupt:
        return 0
    finally:
        offline.zatrzymaj()
        plakaty.zatrzymaj()
        przegladanie.zatrzymaj()
        wydajnosc.zapisz()
    srv.server_close()
    if UPDATE["restart"]:
        dekoder.wylacz(False)       # ta kopia zyje jeszcze chwile po starcie nowej, a port jest jeden
        os.environ["PICKER_RELOAD"] = "1"       # karta jest juz otwarta i sama sie odswiezy
        return aktualizacja.uruchom_nowa()
    okno.koniec()
    return 0


if __name__ == "__main__":
    sys.exit(main())
