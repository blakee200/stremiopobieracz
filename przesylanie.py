"""Przesyłanie filmu z dysku na telewizor: Samsung przez DLNA, a dekoder z Android TV (i Samsung w zapasie) przez Google Cast.

Telewizor sam pobiera film z komputera, więc obraz jest oryginalny. Osobny, mały serwer działa tylko w trakcie przesyłania
i podaje tylko ten jeden film z napisami, pod losowym adresem. Główny serwer aplikacji pozostaje niewidoczny w sieci.
"""
import ctypes
import http.client
import ipaddress
import json
import os
import queue
import re
import secrets
import select
import socket
import ssl
import struct
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.sax.saxutils import escape

import odtwarzacz

PORT = int(os.environ.get("PICKER_TV_PORT", "8766"))    # stały, żeby reguła w zaporze nie przestała działać
PORTY_ZAPORY = f"{PORT},8767"       # 8767: aplikacja na dekoder (dekoder.py); jedna reguła, więc jedna zgoda wystarcza na oba
CZEKAJ = int(os.environ.get("PICKER_TV_WAIT", "25"))    # tyle sekund ma telewizor, żeby zacząć grać
KONCOWKA = 20           # film zatrzymany tyle sekund przed końcem uznajemy za obejrzany
LOCK = threading.RLock()
NIEME = {}              # adres IP -> nazwa Samsunga, który jest w sieci, ale nie przyjmuje filmów
URZADZENIA = {}         # adres IP -> {"name", "dlna": {...} albo None, "cast": port albo 0}
STAN = {"sesja": None}
KWESTIE = OrderedDict()     # (ścieżka, data, napisy) -> kwestie
KWESTIE_LOCK = threading.Lock()
MIME = {".mkv": "video/x-matroska", ".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".avi": "video/x-msvideo",
        ".ts": "video/mpeg", ".webm": "video/webm"}
# https://developer.samsung.com/smarttv/develop/specifications/media-specifications/2026-tv-video-specifications.html (bez DTS, TrueHD, FLAC i VC-1)
SAMSUNG_OBRAZ = {"h264", "hevc", "av1", "vp9", "mpeg4", "mpeg2video"}
SAMSUNG_DZWIEK = {"aac", "ac3", "eac3", "mp3", "mp2", "opus", "vorbis", "pcm_s16le"}
ZAPORA = ("Telewizor nie może pobrać filmu z tego komputera. Najczęściej blokuje to zapora Windows: otwórz „Zezwalaj aplikacji na dostęp przez Zaporę” "
          "i zaznacz Pythona dla sieci prywatnych i publicznych albo kliknij ikonę telewizora i „Odblokuj w zaporze”. Sprawdź też, czy oba urządzenia są w tej samej sieci domowej.")


class BladTV(odtwarzacz.BladOdtwarzacza):
    """Komunikat dla użytkownika."""


class NieRuszyl(BladTV):
    """Telewizor przyjął polecenie, ale nic nie gra."""


# ---------- szukanie urządzeń ----------
def adresy():
    """Adresy tego komputera. Pytamy przez każdy, bo VPN potrafi zabrać dla siebie domyślną drogę."""
    out = set()
    try:
        out |= {x[4][0] for x in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    except OSError:
        pass
    try:
        out.add(moj_adres("192.0.2.1"))
    except OSError:
        pass
    return [a for a in out if not a.startswith("127.")]


def moj_adres(ip):
    """Adres, pod którym widzi nas dane urządzenie."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect((ip, 9))
        return s.getsockname()[0]


def zapytaj(cel, pakiet, sekundy):
    """Wysyła pytanie do wszystkich w sieci. -> [(adres, odpowiedź)]"""
    gniazda, out = [], []
    try:
        for a in adresy():
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            gniazda.append(s)
            try:
                s.bind((a, 0))
                s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(a))
                s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
            except OSError:
                continue
        koniec, wyslane = time.monotonic() + sekundy, 0
        while (zostalo := koniec - time.monotonic()) > 0 and gniazda:
            if wyslane < 2 and zostalo <= sekundy * (1 - .3 * wyslane):     # drugi raz, bo Wi-Fi gubi takie pakiety
                wyslane += 1
                for s in gniazda:
                    try:
                        s.sendto(pakiet, cel)
                    except OSError:
                        pass
            for s in select.select(gniazda, [], [], min(zostalo, .3))[0]:
                try:
                    d, skad = s.recvfrom(9000)
                    out.append((skad[0], d))
                except OSError:         # Windows zgłasza tu też odmowy z innych komputerów
                    pass
    finally:
        for s in gniazda:
            s.close()
    return out


def dns_nazwa(d, i):
    czesci, dalej = [], None
    for _ in range(100):
        n = d[i]
        if n == 0:
            return ".".join(czesci), dalej or i + 1
        if n >= 192:
            dalej = dalej or i + 2
            i = (n & 63) << 8 | d[i + 1]
            continue
        czesci.append(d[i + 1:i + 1 + n].decode("utf-8", "replace"))
        i += n + 1
    raise ValueError("pętla w nazwie")


def dns_cast(d):
    """Odpowiedź mDNS urządzenia z Google Cast -> [(nazwa, port)]"""
    ile_pytan, i = struct.unpack("!H", d[4:6])[0], 12
    rekordy, txt, port = sum(struct.unpack("!3H", d[6:12])), {}, {}
    for _ in range(ile_pytan):
        i = dns_nazwa(d, i)[1] + 4
    for _ in range(rekordy):
        n, i = dns_nazwa(d, i)
        typ, _, _, dl = struct.unpack("!HHIH", d[i:i + 10])
        i += 10
        if "_googlecast._tcp" in n:
            if typ == 33:
                port[n] = struct.unpack("!H", d[i + 4:i + 6])[0]
            elif typ == 16:
                j, pola = i, {}
                while j < i + dl:
                    k, _, w = d[j + 1:j + 1 + d[j]].decode("utf-8", "replace").partition("=")
                    pola[k] = w
                    j += d[j] + 1
                txt[n] = pola
        i += dl
    # bit 0 w „ca” to obraz; głośniki go nie mają
    return [(txt.get(n, {}).get("fn") or n.split(".")[0], p) for n, p in port.items() if int(txt.get(n, {}).get("ca") or 1) & 1]


def pytanie_dns():
    nazwa = b"".join(bytes([len(x)]) + x for x in (b"_googlecast", b"_tcp", b"local")) + b"\0"
    return struct.pack("!6H", 0, 0, 1, 0, 0, 0) + nazwa + struct.pack("!2H", 12, 0x8001)     # 0x8001 = odpowiedz tylko nam


def pytanie_ssdp(adres="239.255.255.250:1900"):
    return (f"M-SEARCH * HTTP/1.1\r\nHOST: {adres}\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\n"
            "ST: urn:schemas-upnp-org:device:MediaRenderer:1\r\n\r\n").encode()


def pobierz(url, dane=None, naglowki=None, limit=5):
    """Urządzenia są w sieci domowej, więc z pominięciem serwera proxy."""
    r = urllib.request.Request(url, dane, naglowki or {})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=limit) as o:
        return o.read(1 << 20)


def opis_dlna(url):
    """-> (nazwa, {usługa: adres}) albo None, gdy urządzenie nie odtwarza filmów"""
    x = ET.fromstring(pobierz(url))
    u, uslugi = "{urn:schemas-upnp-org:device-1-0}", {}
    for s in x.iter(u + "service"):
        for co in ("AVTransport", "RenderingControl", "ConnectionManager"):
            if f":service:{co}:" in (s.findtext(u + "serviceType") or ""):
                uslugi.setdefault(co, (s.findtext(u + "serviceType"), urllib.parse.urljoin(url, s.findtext(u + "controlURL") or "")))
    if "AVTransport" not in uslugi:
        return None
    try:
        umie = soap(uslugi, "ConnectionManager", "GetProtocolInfo").get("Sink", "")
    except (OSError, KeyError, BladTV):
        umie = "video/"
    if "video/" not in umie:        # głośnik
        return None
    return x.findtext(f".//{u}friendlyName") or "Telewizor", {"uslugi": uslugi, "umie": umie}


def dodaj(ip, nazwa, dlna=None, cast=0):
    with LOCK:
        w = URZADZENIA.setdefault(ip, {"name": nazwa, "dlna": None, "cast": 0})
        if dlna:
            w.update(name=nazwa, dlna=dlna)
        if cast:
            w["cast"] = cast
            if not w["dlna"]:
                w["name"] = nazwa


def otwarte(adres, port, sekundy=2):
    """Adresy z tej samej sieci (/24), które przyjmują połączenia na podanym porcie."""
    czekaja, out = {}, []
    try:
        for ip in ipaddress.ip_network(adres + "/24", False).hosts():
            if str(ip) == adres:
                continue
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            czekaja[s] = str(ip)
            s.setblocking(False)
            s.connect_ex((str(ip), port))
        koniec = time.monotonic() + sekundy
        while czekaja and (zostalo := koniec - time.monotonic()) > 0:
            _, gotowe, bledne = select.select([], list(czekaja), list(czekaja), zostalo)      # Windows zgłasza odmowę jako wyjątek
            for s in {*gotowe, *bledne}:
                ip = czekaja.pop(s)
                if not s.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR) and s not in bledne:
                    out.append(ip)
                s.close()
    except OSError:
        pass
    finally:
        for s in czekaja:
            s.close()
    return out


def opis_cast(ip):
    """-> nazwa urządzenia z Google Cast albo None, gdy to głośnik bez ekranu"""
    try:
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        c.check_hostname, c.verify_mode = False, ssl.CERT_NONE
        with urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=c)).open(
                f"https://{ip}:8443/setup/eureka_info?params=name,device_info", timeout=3) as o:
            x = json.loads(o.read(1 << 20))
        if ((x.get("device_info") or {}).get("capabilities") or {}).get("display_supported") is False:
            return None
        return x.get("name") or f"Urządzenie {ip}"
    except (OSError, ValueError, AttributeError, http.client.HTTPException):
        return f"Urządzenie {ip}"


def obejdz():
    """Łączy się po kolei z adresami w sieci domowej. Działa też wtedy, gdy zapora albo router gubią odpowiedzi na pytanie do wszystkich."""
    porty = (9197, 8009, 8001)      # DLNA w Samsungu, Google Cast, telewizor Samsung
    sieci = {a.rpartition(".")[0]: a for a in adresy() if ipaddress.IPv4Address(a).is_private and not a.startswith("169.254.")}
    pary = [(a, p) for a in sieci.values() for p in porty]
    if not pary:
        return

    def sprawdz(ip, port):
        try:
            if port == 9197:
                o = opis_dlna(f"http://{ip}:9197/dmr")
                if o:
                    dodaj(ip, *o)
            elif port == 8009:
                nazwa = opis_cast(ip)
                if nazwa:
                    dodaj(ip, nazwa, cast=8009)
            else:
                x = json.loads(pobierz(f"http://{ip}:8001/api/v2/"))
                if "samsung" in json.dumps(x).lower():
                    return ip, (x.get("device") or {}).get("name") or x.get("name") or "Samsung"
        except (OSError, ValueError, AttributeError, ET.ParseError, http.client.HTTPException):
            pass
        return None
    with ThreadPoolExecutor(len(pary)) as p:
        znalezione = [(ip, port) for (_, port), l in zip(pary, p.map(lambda x: otwarte(*x), pary)) for ip in l]
    with ThreadPoolExecutor(8) as p:
        samsungi = dict(x for x in p.map(lambda x: sprawdz(*x), znalezione) if x)
    with LOCK:
        NIEME.clear()
        NIEME.update(samsungi)


def szukaj():
    """Pyta sieć przez około 3 sekundy. Znalezione wcześniej zostają, bo uśpiony telewizor nie zawsze odpowiada."""
    def dlna():
        adr = {}
        for ip, d in zapytaj(("239.255.255.250", 1900), pytanie_ssdp(), 3):
            m = re.search(rb"(?im)^location:\s*(http://\S+)", d)
            if m and urllib.parse.urlsplit(m[1].decode("latin-1")).hostname == ip:
                adr[m[1].decode("latin-1")] = ip

        def jeden(para):
            try:
                o = opis_dlna(para[0])
                if o:
                    dodaj(para[1], *o)
            except (OSError, ValueError, ET.ParseError, http.client.HTTPException):
                pass
        with ThreadPoolExecutor(8) as p:
            list(p.map(jeden, adr.items()))

    def cast():
        for ip, d in zapytaj(("224.0.0.251", 5353), pytanie_dns(), 3):
            try:
                for nazwa, port in dns_cast(d):
                    dodaj(ip, nazwa, cast=port)
            except (IndexError, ValueError, struct.error):
                pass
    with ThreadPoolExecutor(3) as p:
        for f in [p.submit(dlna), p.submit(cast), p.submit(obejdz)]:
            f.result()
    return lista()


def lista():
    with LOCK:
        return sorted(({"id": ip, "name": w["name"], "how": " i ".join(n for n, k in (("DLNA", "dlna"), ("Google Cast", "cast")) if w[k])}
                       for ip, w in URZADZENIA.items()), key=lambda x: x["name"].lower())


def dodaj_adres(ip):
    """Gdy router nie przepuszcza szukania: pytamy wprost podany adres."""
    try:
        a = ipaddress.IPv4Address(ip.strip())
    except ValueError:
        raise BladTV("To nie jest adres IP. Znajdziesz go w telewizorze, w ustawieniach sieci, np. 192.168.1.20.") from None
    if not a.is_private or a.is_loopback:
        raise BladTV("To nie jest adres z sieci domowej.")
    ip, adr = str(a), [f"http://{a}:9197/dmr"]          # tu ma opis Samsung
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(3)
        try:
            s.sendto(pytanie_ssdp(f"{ip}:1900"), (ip, 1900))
            m = re.search(rb"(?im)^location:\s*(http://\S+)", s.recvfrom(9000)[0])
            if m and urllib.parse.urlsplit(m[1].decode("latin-1")).hostname == ip:
                adr.insert(0, m[1].decode("latin-1"))
        except OSError:
            pass
    for url in adr:
        try:
            o = opis_dlna(url)
        except (OSError, ValueError, ET.ParseError, http.client.HTTPException):
            continue
        if o:
            dodaj(ip, *o)
            break
    try:
        socket.create_connection((ip, 8009), 3).close()
        dodaj(ip, opis_cast(ip) or f"Urządzenie {ip}", cast=8009)
    except OSError:
        pass
    if ip not in URZADZENIA:
        raise BladTV("Pod tym adresem nie widzę telewizora ani dekodera. Sprawdź, czy jest włączony i w tej samej sieci.")
    return lista()


# ---------- zapora Windows ----------
REGULA = "Komado: przesyłanie na telewizor"


def program():
    return getattr(sys, "_base_executable", None) or sys.executable


def zapora_przepuszcza(reguly, exe, port=PORT):
    """Reguły z rejestru: „v2.32|Action=Allow|Active=TRUE|Dir=In|Protocol=6|Profile=Private|App=C:\\...|”. Blokada wygrywa ze zgodą."""
    def sciezka(x):
        return os.path.normcase(os.path.expandvars(x))
    zgoda = set()
    for r in reguly:
        pola = {}
        for x in r.split("|"):
            k, _, w = x.partition("=")
            pola.setdefault(k, []).append(w)
        if pola.get("Active") != ["TRUE"] or pola.get("Dir") != ["In"] or sciezka(pola.get("App", [""])[0]) != sciezka(exe):
            continue
        if pola.get("Protocol", ["6"]) != ["6"]:
            continue
        if pola.get("Action") == ["Block"]:
            return False
        if str(port) in pola.get("LPort", [str(port)]):
            zgoda |= set(pola.get("Profile", ("Private", "Public")))
    return {"Private", "Public"} <= zgoda


def zapora_blokuje(port=PORT):
    """Czy zapora Windows może zatrzymać telewizor, który chce pobrać film."""
    if os.name != "nt":
        return False
    import winreg
    baza = r"SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy"
    try:
        wlaczona = False
        for profil in ("StandardProfile", "PublicProfile"):
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, baza + "\\" + profil) as k:
                wlaczona = wlaczona or bool(winreg.QueryValueEx(k, "EnableFirewall")[0])
        if not wlaczona:
            return False
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, baza + r"\FirewallRules") as k:
            reguly = [str(winreg.EnumValue(k, i)[1]) for i in range(winreg.QueryInfoKey(k)[1])]
    except OSError:
        return False
    return not zapora_przepuszcza(reguly, program(), port)


def polecenie_zapory(exe):
    """Usuwa stare reguły tego programu (także blokadę po odmowie w okienku Windows) i wpuszcza tylko urządzenia z sieci domowej."""
    n = "netsh advfirewall firewall"
    nowa = f'{n} add rule name="{REGULA}" dir=in action=allow program="{exe}" profile=any remoteip=localsubnet'
    return f'/s /c "{n} delete rule name=all dir=in program="{exe}" & {nowa} protocol=TCP localport={PORTY_ZAPORY} & {nowa} protocol=UDP"'


def odblokuj(port=PORT):
    """Prosi Windows o zgodę administratora i dodaje regułę."""
    if zapora_blokuje(port):
        ctypes.windll.shell32.ShellExecuteW.restype = ctypes.c_void_p
        if (ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", polecenie_zapory(program()), None, 0) or 0) <= 32:
            raise BladTV("Windows nie dostał zgody, więc zapora się nie zmieniła.")
        koniec = time.monotonic() + 15
        while zapora_blokuje(port):
            if time.monotonic() > koniec:
                raise BladTV("Nie udało się zmienić zapory. Może nią zarządzać inny program, np. antywirus.")
            time.sleep(.5)
    return pomoc()


def pomoc():
    """Co może przeszkadzać w przesyłaniu."""
    with LOCK:
        nieme = [{"id": ip, "name": n} for ip, n in NIEME.items() if ip not in URZADZENIA]
    return {"zapora": zapora_blokuje(), "nieme": nieme}


# ---------- DLNA ----------
def soap(uslugi, usluga, akcja, limit=5, **pola):
    typ, url = uslugi[usluga]
    dane = "".join(f"<{k}>{escape(str(v))}</{k}>" for k, v in ({} if usluga == "ConnectionManager" else {"InstanceID": 0} | pola).items())
    tresc = ('<?xml version="1.0" encoding="utf-8"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">'
             f'<s:Body><u:{akcja} xmlns:u="{typ}">{dane}</u:{akcja}></s:Body></s:Envelope>')
    try:
        x = ET.fromstring(pobierz(url, tresc.encode(), {"Content-Type": 'text/xml; charset="utf-8"', "SOAPACTION": f'"{typ}#{akcja}"'}, limit))
    except urllib.error.HTTPError as e:
        kod = re.search(rb"<errorCode>(\d+)", e.read(4000))
        raise BladTV(f"Telewizor odrzucił polecenie (błąd {kod[1].decode() if kod else e.code}).") from None
    except (ET.ParseError, http.client.HTTPException) as e:
        raise OSError(str(e)) from None
    return {e.tag: e.text or "" for r in x.iter() if r.tag.endswith(akcja + "Response") for e in r}


def zegar(t):
    return f"{int(t // 3600)}:{int(t // 60) % 60:02d}:{int(t) % 60:02d}"


def sekundy(t):
    m = re.fullmatch(r"(\d+):(\d+):(\d+)(?:\.\d+)?", t or "")
    return int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) if m else 0


class Dlna:
    def __init__(self, ip, w):
        self.u, self.umie = w["dlna"]["uslugi"], w["dlna"]["umie"]

    def zagraj(self, f):
        """f = {"url", "mime", "dur", "size", "seek", "title", "subs", ...}"""
        mime = f["mime"]
        if mime == "video/x-matroska" and mime not in self.umie and "video/x-mkv" in self.umie:
            mime = "video/x-mkv"
        res = f'protocolInfo="http-get:*:{mime}:{cechy(f["seek"])}" duration="{zegar(f["dur"] - f["od"])}.000"' + (f' size="{f["size"]}"' if f["size"] else "")
        napisy = "".join(f'<sec:{k} sec:type="srt">{escape(f["subs"])}</sec:{k}>' for k in ("CaptionInfoEx", "CaptionInfo")) if f["subs"] else ""
        didl = ('<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/" '
                'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/" xmlns:sec="http://www.sec.co.kr/"><item id="0" parentID="-1" restricted="1">'
                f'<dc:title>{escape(f["title"])}</dc:title><upnp:class>object.item.videoItem.movie</upnp:class><res {res}>{escape(f["url"])}</res>{napisy}</item></DIDL-Lite>')
        try:
            soap(self.u, "AVTransport", "Stop")     # część telewizorów nie przyjmuje nowego filmu w trakcie poprzedniego
        except (OSError, BladTV):
            pass
        # za pierwszym razem telewizor pyta na ekranie, czy wpuścić ten komputer, i odpowiada dopiero po wyborze
        soap(self.u, "AVTransport", "SetAVTransportURI", 40, CurrentURI=f["url"], CurrentURIMetaData=didl)
        soap(self.u, "AVTransport", "Play", Speed=1)

    def stan(self):
        """-> (gra | pauza | czeka | stop, sekunda, powód zatrzymania)"""
        s = soap(self.u, "AVTransport", "GetTransportInfo").get("CurrentTransportState", "")
        co = {"PLAYING": "gra", "PAUSED_PLAYBACK": "pauza", "STOPPED": "stop", "NO_MEDIA_PRESENT": "stop"}.get(s, "czeka")
        return co, sekundy(soap(self.u, "AVTransport", "GetPositionInfo").get("RelTime")) if co in ("gra", "pauza") else 0, ""

    def graj(self):
        soap(self.u, "AVTransport", "Play", Speed=1)

    def pauza(self):
        soap(self.u, "AVTransport", "Pause")

    def przewin(self, t):
        soap(self.u, "AVTransport", "Seek", Unit="REL_TIME", Target=zegar(t))

    def glosnosc(self, v=None):
        if v is None:
            return int(soap(self.u, "RenderingControl", "GetVolume", Channel="Master").get("CurrentVolume") or 0)
        soap(self.u, "RenderingControl", "SetVolume", Channel="Master", DesiredVolume=v)
        return v

    def stop(self):
        soap(self.u, "AVTransport", "Stop")

    def zamknij(self):
        pass


def cechy(przewijanie):
    return f"DLNA.ORG_OP={'01' if przewijanie else '00'};DLNA.ORG_CI={0 if przewijanie else 1};DLNA.ORG_FLAGS=01700000000000000000000000000000"


# ---------- Google Cast ----------
def varint(n):
    out = b""
    while n > 127:
        out, n = out + bytes([n & 127 | 128]), n >> 7
    return out + bytes([n])


def cast_pakuj(skad, dokad, kanal, tresc):
    pola = b"\x08\x00" + b"".join(bytes([nr << 3 | 2]) + varint(len(x)) + x for nr, x in ((2, skad.encode()), (3, dokad.encode()), (4, kanal.encode())))
    tresc = json.dumps(tresc).encode()
    d = pola + b"\x28\x00\x32" + varint(len(tresc)) + tresc
    return struct.pack("!I", len(d)) + d


def cast_rozpakuj(d):
    """-> {numer pola: wartość}"""
    out, i = {}, 0

    def liczba():
        nonlocal i
        n = p = 0
        while True:
            b = d[i]
            i += 1
            n |= (b & 127) << p
            p += 7
            if b < 128:
                return n
    while i < len(d):
        k = liczba()
        if k & 7 == 0:
            out[k >> 3] = liczba()
        elif k & 7 == 2:
            n = liczba()
            out[k >> 3] = d[i:i + n]
            i += n
        else:
            raise ValueError("nieznane pole")
    return out


class Cast:
    APLIKACJA = "CC1AD845"      # standardowy odtwarzacz Google
    K = "urn:x-cast:com.google.cast."

    def __init__(self, ip, w):
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        c.check_hostname, c.verify_mode = False, ssl.CERT_NONE      # każde urządzenie ma własny certyfikat, tak działa ten protokół
        self.s = c.wrap_socket(socket.create_connection((ip, w["cast"]), 6))
        self.s.settimeout(20)       # urządzenie odzywa się co 5 sekund
        self.wys, self.nr, self.czeka, self.zyje, self.cel, self.media, self.vol = threading.Lock(), 0, {}, True, None, {}, 0
        threading.Thread(target=self.czytaj, daemon=True).start()
        try:
            self.wyslij("receiver-0", "tp.connection", {"type": "CONNECT", "origin": {}})
            self.odbiornik(self.zapytaj("receiver-0", "receiver", {"type": "LAUNCH", "appId": self.APLIKACJA}, 20))
            koniec = time.monotonic() + 15
            while not self.cel and time.monotonic() < koniec:       # najpierw przychodzi stan bez aplikacji
                time.sleep(.3)
                self.odbiornik(self.zapytaj("receiver-0", "receiver", {"type": "GET_STATUS"}))
            if not self.cel:
                raise BladTV("Urządzenie nie uruchomiło odtwarzacza Google Cast.")
            self.wyslij(self.cel, "tp.connection", {"type": "CONNECT", "origin": {}})
        except BaseException:
            self.zamknij()
            raise

    def wyslij(self, dokad, kanal, tresc):
        with self.wys:
            self.s.sendall(cast_pakuj("sender-0", dokad, self.K + kanal, tresc))

    def zapytaj(self, dokad, kanal, tresc, limit=8):
        with self.wys:
            self.nr += 1
            nr = self.nr
        q = self.czeka[nr] = queue.Queue()
        try:
            self.wyslij(dokad, kanal, {**tresc, "requestId": nr})
            koniec = time.monotonic() + limit
            while True:
                try:
                    return q.get(timeout=.5)
                except queue.Empty:
                    if not self.zyje or time.monotonic() > koniec:
                        raise OSError("Urządzenie nie odpowiada") from None
        finally:
            self.czeka.pop(nr, None)

    def czytaj(self):
        def dokladnie(n):
            b = b""
            while len(b) < n:
                x = self.s.recv(n - len(b))
                if not x:
                    raise OSError("rozłączono")
                b += x
            return b
        try:
            while self.zyje:
                try:
                    m = cast_rozpakuj(dokladnie(struct.unpack("!I", dokladnie(4))[0]))
                    t = json.loads(m.get(6, b"{}"))
                except (ValueError, IndexError):
                    continue
                skad, typ = m.get(2, b"").decode(), t.get("type")
                if typ == "PING":
                    self.wyslij(skad, "tp.heartbeat", {"type": "PONG"})
                elif typ == "CLOSE" and skad == self.cel:       # ktoś włączył na urządzeniu coś innego
                    break
                elif typ == "MEDIA_STATUS" and t.get("status"):
                    m = t["status"][0]      # kolejne komunikaty zawierają tylko zmiany
                    self.media = {**(self.media if m.get("mediaSessionId") == self.media.get("mediaSessionId") else {}), **m}
                elif typ == "RECEIVER_STATUS":
                    self.odbiornik(t)
                if t.get("requestId") in self.czeka:
                    self.czeka[t["requestId"]].put(t)
        except OSError:
            pass
        self.zyje = False

    def odbiornik(self, t):
        s = t.get("status") or {}
        self.vol = round((s.get("volume") or {}).get("level", self.vol / 100) * 100)
        a = next((a for a in s.get("applications") or [] if a.get("appId") == self.APLIKACJA), None)
        if a:
            self.cel, self.sesja = a.get("transportId"), a.get("sessionId")

    def zagraj(self, f):
        media = {"contentId": f["url"], "contentType": f["mime"], "streamType": "BUFFERED", "duration": f["dur"] - f["od"],
                 "metadata": {"metadataType": 0, "title": f["title"], "images": [{"url": f["poster"]}] if str(f["poster"]).startswith("https://") else []}}
        if f["subs"]:
            media.update(tracks=[{"trackId": 1, "type": "TEXT", "subtype": "SUBTITLES", "trackContentId": f["subs"], "trackContentType": "text/vtt",
                                  "language": f["lang"] or "pl", "name": "Napisy"}], textTrackStyle=styl(f["look"]))
        self.media = {}
        t = self.zapytaj(self.cel, "media", {"type": "LOAD", "media": media, "autoplay": True, "currentTime": 0, "activeTrackIds": [1] if f["subs"] else []}, CZEKAJ + 15)
        if t.get("type") != "MEDIA_STATUS":
            raise BladTV("Urządzenie nie umie odtworzyć tego pliku.")

    def stan(self):
        if self.zyje:
            self.zapytaj(self.cel, "media", {"type": "GET_STATUS"})
        if not self.zyje:
            return "stop", 0, "ZAMKNIETY"
        m = self.media
        return ({"PLAYING": "gra", "PAUSED": "pauza", "IDLE": "stop"}.get(m.get("playerState"), "czeka"), float(m.get("currentTime") or 0),
                m.get("idleReason", "") if m.get("playerState") == "IDLE" else "")

    def rozkaz(self, typ):
        self.zapytaj(self.cel, "media", {"type": typ, "mediaSessionId": self.media.get("mediaSessionId")})

    def graj(self):
        self.rozkaz("PLAY")

    def pauza(self):
        self.rozkaz("PAUSE")

    def glosnosc(self, v=None):
        if v is not None:
            self.vol = v
            self.zapytaj("receiver-0", "receiver", {"type": "SET_VOLUME", "volume": {"level": v / 100}})
        return self.vol

    def stop(self):
        self.zapytaj("receiver-0", "receiver", {"type": "STOP", "sessionId": self.sesja})

    def zamknij(self):
        self.zyje = False
        try:
            self.s.close()
        except OSError:
            pass


def styl(w):
    """Wygląd napisów z ustawień odtwarzacza w zapisie Google Cast."""
    kolor = str(w.get("color") or "")
    tlo = w.get("bg")
    return {"foregroundColor": (kolor if re.fullmatch(r"#[0-9a-fA-F]{6}", kolor) else "#FFFFFF") + "FF", "fontScale": min(max(float(w.get("size") or 100) / 100, .5), 2.5),
            "backgroundColor": {"half": "#00000099", "black": "#000000FF"}.get(tlo, "#00000000"), "edgeColor": "#000000FF",
            "edgeType": {"outline": "OUTLINE", "shadow": "DROP_SHADOW"}.get(tlo, "NONE"), "fontStyle": "BOLD" if w.get("font") == "bold" else "NORMAL",
            "fontGenericFamily": {"serif": "SERIF", "mono": "MONOSPACED_SANS_SERIF"}.get(w.get("font"), "SANS_SERIF")}


# ---------- film i napisy dla telewizora ----------
def sciezka_dzwieku(o, i):
    return next((s for s in o["streams"] if s["index"] == i and s.get("codec_type") == "audio"), None)


def sposoby(o, sciezka, w, dzwiek):
    """Od najlepszego. „plik” = oryginał z dysku, „kopia” = oryginalny obraz z nowym dźwiękiem, „h264” = obraz przeliczony."""
    v, out = odtwarzacz.obraz(o), []
    if not v:
        raise BladTV("W tym pliku nie ma obrazu.")
    nazwa, a = v.get("codec_name"), sciezka_dzwieku(o, dzwiek)
    hi10 = nazwa == "h264" and "10" in str(v.get("pix_fmt"))       # częste w anime, a telewizory tego nie znają
    if w["dlna"] and nazwa in SAMSUNG_OBRAZ and not hi10:
        wszystkie = [s for s in o["streams"] if s.get("codec_type") == "audio"]
        glowne = [s for s in wszystkie if (s.get("disposition") or {}).get("default")] or wszystkie[:1]
        # telewizor sam wybiera ścieżkę, więc oryginał idzie tylko wtedy, gdy na pewno wybierze tę samą
        if Path(sciezka).suffix.lower() in MIME and (not a or a.get("codec_name") in SAMSUNG_DZWIEK and a is wszystkie[0] and a in glowne):
            out.append(("dlna", "plik"))
        out.append(("dlna", "kopia"))
    if w["cast"] and odtwarzacz.kodek(v) and not hi10:
        out.append(("cast", "kopia"))
    out.append(("cast" if w["cast"] else "dlna", "h264"))
    return out


def klatka(sciezka, t):
    """Najbliższa klatka kluczowa przed podaną sekundą. Bez przeliczania obrazu tylko od niej można zacząć."""
    if t <= 0:
        return 0.0
    o = odtwarzacz.sonda(sciezka)
    start = odtwarzacz.poczatek(o)
    try:
        p = json.loads(odtwarzacz.wynik([odtwarzacz.programy()[1], "-v", "error", "-select_streams", str(odtwarzacz.obraz(o)["index"]), "-read_intervals",
                                         f"{t + start:.3f}%+#1", "-show_entries", "packet=pts_time", "-of", "json", sciezka], 60) or b"{}")["packets"][0]
        return min(max(0.0, float(p["pts_time"]) - start), t)
    except (LookupError, ValueError):
        return t


def strumien(sciezka, od, dzwiek, droga, tryb):
    """ffmpeg wysyłający film od podanej sekundy, z czasem liczonym od zera. -> (proces, plik z błędami)"""
    o, ff = odtwarzacz.sonda(sciezka), odtwarzacz.programy()[0]
    v, a = odtwarzacz.obraz(o), sciezka_dzwieku(o, dzwiek)
    cmd = [ff, "-v", "error", "-nostdin"]
    # ffmpeg szuka klatki o 3/23 s wcześniej, niż mu każemy, więc bez tego zapasu trafiłby na poprzednią kluczową
    zapas = .14 if od > 0 and tryb != "h264" else 0
    if od > 0:
        cmd += [*(["-noaccurate_seek"] if zapas else []), "-ss", f"{od + zapas:.3f}"]
    cmd += ["-i", sciezka, "-map", f"0:{v['index']}"]
    if a:
        kan = min(int(a.get("channels") or 2), 6)
        cmd += ["-map", f"0:{a['index']}", "-ac", kan, "-ar", "48000", "-af", f"aresample=async=1000:first_pts={round(-zapas * 48000)}",
                *(["-c:a", "ac3", "-b:a", "640k" if kan > 2 else "256k"] if droga == "dlna" else ["-c:a", "aac", "-b:a", "384k" if kan > 2 else "192k"])]
    if tryb == "h264":
        cmd += ["-vf", odtwarzacz.filtr_obrazu(ff, v), "-c:v", *odtwarzacz.koder(ff), "-g", "48"]
    else:
        cmd += ["-c:v", "copy", *(["-tag:v", "hvc1"] if v.get("codec_name") == "hevc" and droga == "cast" else [])]
    cmd += ["-sn", "-dn", "-map_metadata", "-1", "-map_chapters", "-1", "-max_muxing_queue_size", "4096"]
    cmd += (["-movflags", "+frag_keyframe+empty_moov+default_base_moof", "-frag_duration", "1000000", "-f", "mp4"] if droga == "cast"
            else ["-f", pojemnik(v, tryb)[1]])
    bledy = tempfile.TemporaryFile()
    return odtwarzacz.proces([*cmd, "pipe:1"], stderr=bledy), bledy


def pojemnik(v, tryb):
    """AV1 i VP9 nie mieszczą się w MPEG-TS. -> (rozszerzenie, nazwa w ffmpeg, typ)"""
    if tryb != "h264" and v.get("codec_name") in ("av1", "vp9"):
        return ".mkv", "matroska", "video/x-matroska"
    return ".ts", "mpegts", "video/mpeg"


def kwestie(sciezka, ktore):
    """Wszystkie kwestie z napisów. Wbudowane w duży plik wymagają przeczytania go w całości, więc wynik jest zapamiętywany."""
    k = (sciezka, os.stat(sciezka).st_mtime, ktore)
    with KWESTIE_LOCK:
        if k not in KWESTIE:
            proc, start = odtwarzacz.napisy_od(sciezka, ktore, 0)
            try:
                l = list(odtwarzacz.kwestie(proc.stdout, start, sciezka))
            finally:
                proc.kill()
                proc.stdout.close()
                proc.wait()
            KWESTIE[k] = sorted(l, key=lambda x: x["s"])
            while len(KWESTIE) > 6:
                KWESTIE.popitem(last=False)
        return KWESTIE[k]


def przygotuj_napisy(sciezka, ktore):
    """Zawczasu, w tle, żeby film ruszył od razu."""
    def praca():
        try:
            kwestie(sciezka, ktore)
        except (OSError, odtwarzacz.BladOdtwarzacza):       # powie o tym dopiero prawdziwe uruchomienie
            pass
    if ktore:
        threading.Thread(target=praca, daemon=True).start()


def plik_napisow(lista_, przesun, vtt, gora=False):
    """gora: odbiornik rozumie w SRT znacznik {\\an8}; telewizor przez DLNA pokazałby go jako tekst."""
    def t(x):
        ms = round(max(0, x) * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{'.' if vtt else ','}{ms % 1000:03d}"
    out, nr = ["WEBVTT\n"] if vtt else [], 0
    for q in lista_:
        a, b = q["s"] + przesun, q["e"] + przesun
        if b <= 0:
            continue
        nr += 1
        tekst = escape(q["t"]) if vtt else "{\\an8}" * (gora and q["top"]) + q["t"]
        out.append(("" if vtt else f"{nr}\n") + f"{t(a)} --> {t(b)}{' line:5%' if vtt and q['top'] else ''}\n{tekst}\n")
    return "\n".join(out).encode("utf-8" if vtt else "utf-8-sig")       # po znaczniku na początku Samsung rozpoznaje polskie litery


class Podawanie(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = None

    def log_message(self, *a):
        pass

    def naglowki(self, kod, typ, dl=None, **inne):
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Access-Control-Allow-Origin", "*")        # wymaga tego Google Cast
        self.send_header("transferMode.dlna.org", "Streaming")
        for k, w in inne.items():
            self.send_header(k.replace("_", "-"), w)
        if dl is None:
            self.send_header("Connection", "close")
            self.close_connection = True
        else:
            self.send_header("Content-Length", str(dl))
        self.end_headers()

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        s = self.server.sesja
        czesci = self.path.partition("?")[0].split("/")
        f = s.film if len(czesci) == 4 and secrets.compare_digest(czesci[1].encode(), s.token.encode()) and czesci[2] == str(s.nr) else None
        try:
            if not f:
                return self.naglowki(404, "text/plain", 0)
            if czesci[3].startswith("napisy"):
                self.naglowki(200, "text/vtt; charset=utf-8" if f["droga"] == "cast" else "text/srt; charset=utf-8", len(f["napisy"]))
                if self.command == "GET":
                    self.wfile.write(f["napisy"])
                return
            s.pobierano = True
            self.plik(f) if f["tryb"] == "plik" else self.na_biezaco(f)
        except (ConnectionError, TimeoutError):     # przewinięto albo zatrzymano
            self.close_connection = True

    def cechy(self, f):
        self.send_header("contentFeatures.dlna.org", cechy(f["seek"]))
        if f["subs"]:
            self.send_header("CaptionInfo.sec", f["subs"])

    def send_response(self, kod, *a):
        super().send_response(kod, *a)
        f = self.server.sesja.film
        if kod in (200, 206) and f and f["droga"] == "dlna" and "/film" in self.path:
            self.cechy(f)

    def plik(self, f):
        with open(f["path"], "rb") as p:
            dl = os.fstat(p.fileno()).st_size
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "").strip())
            a, b = 0, dl - 1
            if m and (m[1] or m[2]):
                a, b = (int(m[1]), min(int(m[2] or dl), dl - 1)) if m[1] else (max(0, dl - int(m[2])), dl - 1)
                if a > b:
                    return self.naglowki(416, f["mime"], 0, Content_Range=f"bytes */{dl}")
                self.naglowki(206, f["mime"], b - a + 1, Accept_Ranges="bytes", Content_Range=f"bytes {a}-{b}/{dl}")
            else:
                self.naglowki(200, f["mime"], dl, Accept_Ranges="bytes")
            if self.command == "HEAD":
                return
            p.seek(a)
            zostalo = b - a + 1
            while zostalo > 0 and (d := p.read(min(1 << 18, zostalo))):
                self.wfile.write(d)
                zostalo -= len(d)

    def na_biezaco(self, f):
        if self.command == "HEAD":
            return self.naglowki(200, f["mime"], Accept_Ranges="none")
        m = re.match(r"bytes=(\d+)-", self.headers.get("Range", ""))
        if m and int(m[1]):         # po zerwaniu połączenia sesja zacznie od nowa w dobrym miejscu
            return self.naglowki(416, f["mime"], 0)
        proc, log = strumien(f["path"], f["od"], f["aud"], f["droga"], f["tryb"])
        try:
            d = proc.stdout.read(1 << 12)
            if not d:
                return self.naglowki(500, "text/plain", 0)
            self.naglowki(200, f["mime"], Accept_Ranges="none")
            while d:
                self.wfile.write(d)
                d = proc.stdout.read1(1 << 18)
        finally:
            if proc.poll() is None:
                proc.kill()
            elif proc.returncode:
                log.seek(0)
                print("Przesyłanie:", Path(f["path"]).name, log.read()[-300:].decode("utf-8", "replace").strip())
            proc.stdout.close()
            proc.wait()
            log.close()


class Serwer(ThreadingHTTPServer):
    daemon_threads = True
    block_on_close = False
    allow_reuse_address = os.name != "nt"

    def handle_error(self, *a):
        pass


# ---------- przesyłanie ----------
class Zatrzymane(Exception):
    """Koniec przesyłania: z telewizora, ze strony albo po ostatnim odcinku."""


class Sesja:
    """Z urządzeniem rozmawia tylko jej wątek, a strona wrzuca polecenia do kolejki."""

    def __init__(self, ip, sciezka, od=0, aud=-1, sub="", opcje=None):
        if ip not in URZADZENIA:
            raise BladTV("Nie widzę już tego urządzenia. Wyszukaj je ponownie.")
        self.ip, self.w = ip, dict(URZADZENIA[ip])
        self.path, self.aud, self.sub, self.opcje = sciezka, aud, sub, opcje or {}
        self.token, self.nr, self.film, self.pobierano = secrets.token_urlsafe(18), 0, None, False
        self.urz = self.srv = None
        self.droga, self.zostaly = "", []
        self.co, self.pos, self.kiedy, self.vol, self.blad, self.uwaga = "laczenie", float(od), time.monotonic(), None, "", ""
        self.o, self.dur, self.seg, self.wolne, self.proby, self.poczatek = {}, 0, {}, set(), 0, float(od)
        self.kolejka, self.koniec, self.zapowiedz = queue.Queue(), False, None      # zapowiedz = film, na który zaraz przełączymy
        self.watek = threading.Thread(target=self.praca, daemon=True)

    def widok(self):
        pos = self.pos + (time.monotonic() - self.kiedy if self.co == "gra" else 0)
        f, z = self.film or {}, self.zapowiedz
        return {"active": not self.koniec, "state": "laczenie" if z else self.co, "device": self.w["name"], "id": self.ip, "path": z["path"] if z else self.path,
                "pos": z["t"] if z else round(min(pos, self.dur or pos), 1), "dur": 0 if z else self.dur, "title": "" if z else f.get("title", ""), "vol": self.vol, "error": self.blad, "note": self.uwaga, "audio": self.aud, "sub": self.sub, "recoded": f.get("tryb") == "h264"}

    # ---- wątek ----
    def praca(self):
        if os.name == "nt":     # komputer nie może w tym czasie zasnąć; ekran może
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
        try:
            self.srv = self.serwer()
            self.otworz()
            while True:
                self.krok()
        except Zatrzymane as e:
            self.uwaga = str(e)
        except odtwarzacz.BladOdtwarzacza as e:
            self.blad = str(e)
        except OSError as e:
            print("Przesyłanie:", type(e).__name__, e)
            self.blad = f"Nie mam połączenia z urządzeniem „{self.w['name']}”. Sprawdź, czy jest włączone."
        except Exception as e:
            print("Przesyłanie:", type(e).__name__, e)
            self.blad = f"Przesyłanie się nie udało ({type(e).__name__})."
        finally:
            self.zapisz()
            self.co, self.koniec = "koniec", True
            self.rozlacz(True)
            if self.srv:
                self.srv.shutdown()
                self.srv.server_close()

    def serwer(self):
        adres = moj_adres(self.ip)
        for port in (PORT, 0):
            try:
                s = Serwer((adres, port), Podawanie)
                break
            except OSError:
                if not port:
                    raise
        s.sesja = self
        threading.Thread(target=s.serve_forever, daemon=True).start()
        return s

    def rozlacz(self, stop=False):
        u, self.urz, self.droga = self.urz, None, ""
        if u:
            try:
                if stop:
                    u.stop()
            except (OSError, BladTV):
                pass
            u.zamknij()

    def otworz(self):
        """Nowy film albo inny dźwięk lub napisy."""
        self.o = odtwarzacz.sonda(self.path)
        self.dur = odtwarzacz.dlugosc(self.o)
        self.zostaly = sposoby(self.o, self.path, self.w, self.aud)
        self.zagraj(self.pos)

    def zagraj(self, t):
        """Próbuje kolejnych sposobów, aż któryś zadziała."""
        powod, pobierano = "", False
        self.pos = t = min(max(0.0, t), max(0.0, self.dur - 3))
        lista_ = self.napisy()
        while self.zostaly:
            droga, tryb = self.zostaly[0]
            self.pobierano = False
            self.co, self.kiedy = "laczenie", time.monotonic()
            try:
                if droga != self.droga:
                    self.rozlacz()
                    self.urz = (Dlna if droga == "dlna" else Cast)(self.ip, self.w)
                    self.droga = droga
                od = 0.0 if tryb == "plik" else t if tryb == "h264" else klatka(self.path, t)
                self.przygotuj(droga, tryb, od, lista_)
                self.urz.zagraj(self.film)
                self.czekaj(t if tryb == "plik" else od)
                self.poczatek = self.pos
                return
            except (OSError, BladTV) as e:
                print("Przesyłanie:", droga, tryb, type(e).__name__, e)
                powod, pobierano = e, pobierano or self.pobierano
                if isinstance(e, NieRuszyl) and not pobierano:
                    raise BladTV(ZAPORA) from None
                self.zostaly.pop(0)
                if isinstance(e, OSError):
                    self.rozlacz()
        if isinstance(powod, OSError):
            raise powod
        if not pobierano:
            raise BladTV(ZAPORA)
        raise BladTV(f"„{self.w['name']}” nie umie odtworzyć tego pliku.")

    def napisy(self):
        if not self.sub:
            return []
        self.co = "napisy"
        try:
            return kwestie(self.path, self.sub)
        except odtwarzacz.BladOdtwarzacza as e:
            self.uwaga, self.sub = str(e), ""
            return []

    def przygotuj(self, droga, tryb, od, lista_):
        v = odtwarzacz.obraz(self.o)
        ext, mime = (Path(self.path).suffix.lower(), None) if tryb == "plik" else (".mp4", "video/mp4") if droga == "cast" else pojemnik(v, tryb)[::2]
        n = odtwarzacz.nazwa(self.path) or {"name": Path(self.path).stem, "poster": "", "kind": "movie"}
        tytul = f"{n['name']}, sezon {n['season']}, odcinek {n['episode']}" if n["kind"] == "series" else n["name"]
        self.nr += 1
        napisy_ = plik_napisow(lista_, float(self.opcje.get("delay") or 0) - od, droga == "cast")
        baza = f"http://{self.srv.server_address[0]}:{self.srv.server_address[1]}/{self.token}/{self.nr}"
        self.film = {"path": self.path, "droga": droga, "tryb": tryb, "od": od, "aud": self.aud, "mime": mime or MIME[ext], "dur": self.dur, "seek": tryb == "plik",
                     "size": os.path.getsize(self.path) if tryb == "plik" else 0, "title": tytul, "poster": n["poster"], "url": f"{baza}/film{ext}",
                     "napisy": napisy_,
                     "subs": f"{baza}/napisy.{'vtt' if droga == 'cast' else 'srt'}" if b"-->" in napisy_ else "", "look": self.opcje.get("look") or {},
                     "lang": next((s["lang"] for s in odtwarzacz.opis(self.o, self.path)["subs"] if s["i"] == self.sub), "")}

    def czekaj(self, cel):
        """Czeka, aż film naprawdę ruszy, i przewija oryginał na właściwe miejsce."""
        koniec, bylo = time.monotonic() + CZEKAJ, False
        while time.monotonic() < koniec:
            self.rozkazy(tylko_stop=True)
            co, pos, _ = self.urz.stan()
            bylo = bylo or co != "stop"
            if co == "stop" and bylo:
                raise BladTV("odrzucony film")
            if co in ("gra", "pauza") and pos > 0:
                if self.film["seek"] and cel > 5:
                    self.przewin_plik(cel)
                else:
                    self.ustaw(co, self.film["od"] + pos)
                if self.vol is None:
                    self.glosnosc()
                return
            time.sleep(.5)
        raise NieRuszyl("film nie ruszył")

    def glosnosc(self, v=None):
        try:
            self.vol = self.urz.glosnosc(v)
        except (OSError, KeyError, BladTV):     # np. dźwięk idzie przez soundbar
            pass

    def przewin_plik(self, t):
        for i in range(5):      # zaraz po starcie telewizor potrafi odmówić
            try:
                self.urz.przewin(t)
                break
            except BladTV:
                if i == 4:
                    raise
                time.sleep(1)
        self.ustaw("gra", t)
        self.po_przewinieciu = time.monotonic() + 4

    po_przewinieciu = 0

    def ustaw(self, co, pos):
        self.co, self.pos, self.kiedy = co, pos, time.monotonic()

    def rozkazy(self, tylko_stop=False):
        odlozone = []
        while not self.kolejka.empty():
            r = self.kolejka.get()
            if r[0] == "stop":
                raise Zatrzymane("")
            odlozone.append(r)
        if tylko_stop:
            for r in odlozone:
                self.kolejka.put(r)
            return []
        return odlozone

    nieobecny = ostatni_zapis = nr_kroku = 0

    def krok(self):
        """Raz na sekundę albo od razu po poleceniu ze strony."""
        try:
            lista_ = [self.kolejka.get(timeout=1)]
        except queue.Empty:
            lista_ = []
        if lista_ and lista_[0][0] == "stop":
            raise Zatrzymane("")
        lista_ += self.rozkazy()
        for i, r in enumerate(lista_):
            if any(x[0] == r[0] for x in lista_[i + 1:]):       # z serii przesunięć liczy się ostatnie
                continue
            self.uwaga = ""
            try:
                self.wykonaj(*r)
            except BladTV:
                if r[0] not in ("play", "pause", "seek") or not self.film["seek"] and r[0] == "seek":
                    raise
                self.uwaga = "Telewizor nie przyjął polecenia. Spróbuj jeszcze raz."
        try:
            co, pos, powod = self.urz.stan()
            self.nieobecny = 0
        except (OSError, BladTV):
            self.nieobecny += 1
            if self.nieobecny >= 5:
                raise
            return
        if co == "stop":
            return self.po_zatrzymaniu(powod)
        pos += self.film["od"]
        if time.monotonic() < self.po_przewinieciu and abs(pos - self.pos) > 8:       # telewizor podaje jeszcze stare miejsce
            return
        if co in ("gra", "pauza"):
            self.ustaw(co, pos)
        else:
            self.co = "laczenie"
        self.nr_kroku += 1
        if self.nr_kroku % 5 == 0:
            self.glosnosc()
        if co == "gra":
            if pos > self.poczatek + 60:
                self.proby = 0
            if time.monotonic() - self.ostatni_zapis > 10:
                self.zapisz()
            self.pomijaj(pos)

    def po_zatrzymaniu(self, powod):
        pos = self.pos + (time.monotonic() - self.kiedy if self.co == "gra" else 0)
        if pos >= self.dur - KONCOWKA:
            return self.dalej()
        if powod in ("ERROR", "FINISHED") and self.proby < 3:       # zerwane połączenie: wracamy w to samo miejsce
            self.proby += 1
            return self.zagraj(self.pos)
        if powod == "ERROR":
            raise BladTV("Urządzenie przerwało odtwarzanie.")
        raise Zatrzymane("Film zatrzymano na telewizorze.")

    def pomijaj(self, pos):
        if self.seg.get("busy", True) and self.nr_kroku % 5 == 1:
            try:
                self.seg = odtwarzacz.segmenty(self.path)
            except (OSError, odtwarzacz.BladOdtwarzacza):
                self.seg = {"busy": False}
        for k in ("op", "ed"):
            s = self.seg.get(k)
            if not s or not s[0] <= pos < s[1] - 5 or not self.opcje.get(k) or k in self.wolne:
                continue
            self.wolne.add(k)
            if k == "ed" and self.dur - s[1] <= 8:
                if self.opcje.get("next") and odtwarzacz.nastepny(self.path):
                    return self.dalej()
            else:
                return self.przewin(s[1])
        if self.dur - pos < 300 and self.opcje.get("next") and "napisy" not in self.wolne:
            self.wolne.add("napisy")
            n = odtwarzacz.nastepny(self.path)
            if n:
                przygotuj_napisy(n, self.sciezki(n)[1])

    def przewin(self, t):
        t = min(max(0.0, t), max(0.0, self.dur - 3))
        if self.film["seek"]:
            self.przewin_plik(t)
        else:
            self.zagraj(t)

    def sciezki(self, nowa):
        """Ten sam język dźwięku i napisów w innym odcinku. -> (dźwięk, napisy)"""
        stare, nowe = odtwarzacz.opis(self.o, self.path), odtwarzacz.opis(odtwarzacz.sonda(nowa), nowa)
        a = next((x["lang"] for x in stare["audio"] if x["i"] == self.aud), None)
        s = next(((x["lang"], x["forced"]) for x in stare["subs"] if x["i"] == self.sub), None)
        audio = [x for x in nowe["audio"] if x["lang"] == a] or [x for x in nowe["audio"] if x["main"]] or nowe["audio"]
        napisy_ = [x for x in nowe["subs"] if x["ok"] and (x["lang"], x["forced"]) == s]
        return audio[0]["i"] if audio else -1, napisy_[0]["i"] if napisy_ else ""

    def dalej(self, na_prosbe=False):
        """Następny odcinek albo koniec."""
        n = odtwarzacz.nastepny(self.path) if na_prosbe or self.opcje.get("next") else None
        if not na_prosbe:
            self.zapisz(True)
        if not n:
            if na_prosbe:
                return
            raise Zatrzymane("Koniec filmu.")
        aud, sub = self.sciezki(n)
        self.opcje["delay"] = odtwarzacz.przesuniecia(n).get(sub, 0)
        self.przelacz(n, odtwarzacz.pozycja(n)["pos"], aud, sub)

    def przelacz(self, sciezka, od, aud, sub):
        self.path, self.aud, self.sub, self.zapowiedz = sciezka, aud, sub, None
        self.seg, self.wolne, self.proby, self.nr_kroku = {}, set(), 0, 0
        self.pos = od
        self.otworz()

    def wykonaj(self, co, x=None):
        if co == "play":
            self.urz.graj()
        elif co == "pause":
            self.urz.pauza()
            self.zapisz()
        elif co == "seek":
            t = float(x)
            self.wolne |= {k for k in ("op", "ed") if self.seg.get(k) and self.seg[k][0] <= t < self.seg[k][1]}
            self.przewin(t)
        elif co == "volume":
            self.glosnosc(min(100, max(0, int(x))))
        elif co == "audio":
            self.aud = int(x)
            self.otworz()
        elif co == "subs":
            self.sub = str(x or "")
            self.opcje["delay"] = odtwarzacz.przesuniecia(self.path).get(self.sub, 0)
            self.otworz()
        elif co == "delay":
            self.opcje["delay"] = x
            self.otworz()       # telewizor czyta napisy tylko na początku filmu
        elif co == "options":
            self.opcje.update({k: v for k, v in x.items() if k in ("op", "ed", "next")})
        elif co == "next":
            self.zapisz()
            self.dalej(True)
        elif co == "open":
            self.zapisz()
            self.przelacz(x["path"], x["t"], x["a"], x["s"])

    def zapisz(self, koniec=False):
        self.ostatni_zapis = time.monotonic()
        if self.film and self.pos > 0:
            ed = self.seg.get("ed")
            odtwarzacz.zapisz_pozycje(self.path, self.pos, self.dur, koniec or bool(ed and self.pos >= ed[0]))


def wartosci(b):
    return {"path": b["path"], "t": max(0.0, float(b.get("t") or 0)), "a": int(b.get("a", -1)), "s": str(b.get("s") or "")}


def zacznij(b):
    """b["path"] musi być już sprawdzona."""
    w, opcje = wartosci(b), {k: b.get(k) for k in ("op", "ed", "next", "delay", "look")}
    with LOCK:
        stara = STAN["sesja"]
        if stara and not stara.koniec and stara.ip == b.get("id"):
            stara.opcje, stara.zapowiedz = opcje, w
            stara.kolejka.put(("open", w))
            return stan()
        if stara and not stara.koniec:
            stara.kolejka.put(("stop",))
            stara.watek.join(10)
        STAN["sesja"] = Sesja(str(b.get("id")), w["path"], w["t"], w["a"], w["s"], opcje)
        STAN["sesja"].watek.start()
    return stan()


def stan():
    s = STAN["sesja"]
    return s.widok() if s else {"active": False}


def rozkaz(b):
    s, co = STAN["sesja"], b.get("do")
    if co not in ("play", "pause", "seek", "volume", "audio", "subs", "delay", "options", "next", "stop"):
        raise BladTV("Nieznane polecenie.")
    if s and not s.koniec:
        x = b.get("value")
        if co in ("seek", "volume", "audio", "delay"):
            x = float(x)
        elif co == "options" and not isinstance(x, dict):
            raise BladTV("Nieznane polecenie.")
        s.kolejka.put((co, x))
    return stan()


def trwa():
    s = STAN["sesja"]
    return bool(s and not s.koniec)
