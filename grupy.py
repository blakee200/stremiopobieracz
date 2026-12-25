"""Anime: kto przygotował wydanie. Źródłami anime są pliki podpisane przez grupy fansubowe, np. „[SubsPlease] Tytuł - 05”, oraz repacki grup z listy REPACK.

Grupy na Nyaa podpisują pliki nazwą w nawiasie. Tak samo robią jednak grupy repackowe, które tylko zmniejszają
cudze wydania, dlatego są wymienione z nazwy: zajmują mniej miejsca, więc mają pierwszeństwo. Grupa spoza obu list przechodzi, ale dostaje mniej punktów niż znana.
"""
import re

INNA, GRUPA, ZNANA = 0, 1, 2
ULUBIONE = {"judas"}       # repacki, które mają pierwszeństwo przed wszystkimi (wybór Bartosza)

# Przepakowane albo ponownie skompresowane cudze wydania.
REPACK = """Judas; ASW; AkihitoSubsWeeklies; EMBER; Anime Time; DKB; Cleo; AnimeRG; Sokudo; Trix; Valenciano; Breeze; A-L; DHD;
DeadFish; Cerberus; bonkai77; Hakata Ramen; Nep_Blanc; neoHEVC; iPUNISHER; HorribleRips; Tenrai-Sensei; PuyaSubs!; YuiSubs;
SSA; NoobSubs; Raze; MiniSubs; Anime Chap; AnimeKaizoku; AnimeKayo; Anime Land; AnimePahe; Pahe;
Reaktor; Exiled-Destiny; Man.K; UnbiasedJudge; RARBG; PSA; QxR; UTR; YIFY; GalaxyRG; MeGusta"""
# Własne tłumaczenie albo oryginalne napisy z serwisu bez ponownej kompresji.
FANSUB = """SubsPlease; Erai-raws; HorribleSubs; MTBB; Commie; GJM; Good Job! Media; Chihiro; Chihiro-Fansubs; Coalgirls; UTW; Underwater;
FFF; Vivid; Asenshi; Doki; Mazui; gg; Nii-sama; Kametsu; Kaleido; Kaleido-subs; Kantai; Kawaiika-Raws; SallySubs; Some-Stuffs; Okay-Subs;
DameDesuYo; DDY; Orphan; WhyNot; Nekomoe kissaten; Baws; Tsundere; Tsundere-Raws; Serenae; Lazyleido; Pog42; Cyan; Cait-Sidhe; CoolComic404;
Eclipse; Shinsen-Subs; Ayako; AFK; Evetaku; Hatsuyuki; Hiryuu; Rori; Static-Subs; Thora; Zurako; Afro; Dekinai; Final8; Foxtrot; smol; sam;
LostYears; SCY; Arid; Aergia; Moxie; LYS1TH3A; Vodes; Setsugen; BlackRabbit; Yousei-raws; Polarwindz; Beatrice-Subs; Hark0N; Netaro; Inka-Subs;
Inka; Matsu; MaruSubs; Perevodildo; Soldado; FLE; Fushi; Legion; TTGA; NH; VCB-Studio; Lia; Demetori; SweetSub; Haruhana; Sakurato; LoliHouse;
Judgment; Wasurenai; Mori; Koi-Subs; Heiwa; AniMeme; Anonymous Russian Rippers; DB-Subs; Frostii; Nutbladder; Triad; AonE; Ureshii; Lunar"""
# Nawias na początku nazwy bywa też adresem strony, jakością albo dopiskiem dodatku.
NIE_GRUPA = re.compile(r"(?ix) www\. | https?: | \.(?:com|net|org|info|to|cc|ru|mx|io|tv|me|xyz|site|pl|es|fr|it|li|se)\b | torrent | tracker | \brartv\b | \bettv\b | \beztv\b"
                       r"| ^\W*(?: (?:\d{3,4}[pi]|[48]k|bd|bdrip|blu-?ray|web(?:-?(?:dl|rip))?|dvd(?:rip)?|hevc|x26[45]|h\.?26[45]|av1|10-?bits?|multi(?:-?subs?)?|dual(?:-?audio)?"
                       r"|batch|anime|raw|ova|ona|tv|movie|film|nyaa(?:si)?|rd|ad|pm|dl|tb|oc|pp|ed|\d+|(?:rd|ad|pm|dl|tb|oc)\W*download) [\W_]*)+ $")
NAWIAS = re.compile(r"[\[【]([^\[\]【】]{1,60})[\]】]")
POCZATEK = re.compile(r"^[^\w\[【(]*[\[【]([^\[\]【】]{1,60})[\]】]\s*\S")
KONIEC = re.compile(r"(?<=\S)-([^\s\[\](){}/-]{2,30})(?:\s*[\[(][^\])]*[\])])*(?:\.\w{2,4})?$")


def klucz(nazwa):
    return re.sub(r"[\W_]+", "", nazwa.casefold())


REPACK, FANSUB = ({klucz(x) for x in lista.split(";")} for lista in (REPACK, FANSUB))


def czlony(podpis):
    """„SubsPlease & Judas” to dwie grupy. Sam myślnik nie dzieli, bo jest częścią nazwy, np. Erai-raws."""
    return {klucz(x) for x in (podpis, *re.split(r"\s*[&+,|/]\s*|\s+[x×-]\s+", podpis))} - {""}


def surowe(podpis):
    """Grupy „raws” wydają obraz bez tłumaczenia. Wyjątki, np. Erai-raws, są na liście znanych."""
    return bool(re.search(r"(?i)\braws?\b|raws$", podpis))


def podpisy(nazwy):
    """Nazwy torrenta i pliku -> (podpisy z początku nazwy, wszystkie w nawiasach i na końcu)"""
    poczatki, wszystkie = [], []
    for n in nazwy:
        n = re.sub(r"(?i)\.(?:mkv|mp4|m4v|avi|webm|ts)$", "", n.replace("\\", "/").rsplit("/", 1)[-1].strip())
        m, k = POCZATEK.match(n), KONIEC.search(n)
        if m and not NIE_GRUPA.search(m[1]):
            poczatki.append(m[1].strip())
        wszystkie += NAWIAS.findall(n) + ([k[1]] if k else [])
    return poczatki, wszystkie


def ocen(nazwy):
    """Nazwy torrenta i pliku -> ZNANA, GRUPA albo INNA"""
    poczatki, wszystkie = podpisy(nazwy)
    for p in wszystkie:
        if czlony(p) & REPACK:
            return INNA
    for p in poczatki + wszystkie:
        if czlony(p) & FANSUB:
            return ZNANA
    for p in poczatki:
        if not surowe(p):
            return GRUPA
    return INNA


def nazwy(stream):
    """Nazwa dodatku (pole name) zaczyna się nawiasem, np. „[RD+] Torrentio”, więc jej tu nie ma."""
    opis = str(stream.get("title") or stream.get("description") or "")
    return [*opis.split("\n"), str((stream.get("behaviorHints") or {}).get("filename") or "")]


def z_opisu(stream):
    return ocen(nazwy(stream))


def repack(stream):
    """Czy to wydanie grupy repackowej z listy, a nie „raw” albo plik bez podpisu."""
    return any(czlony(p) & REPACK for p in podpisy(nazwy(stream))[1])


def ulubiona(stream):
    return any(czlony(p) & ULUBIONE for p in podpisy(nazwy(stream))[1])
