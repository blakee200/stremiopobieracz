// Biblioteka VLC (libVLC), którą program odtwarza oryginalne pliki z komputera: MKV, AV1 bez sprzętowego dekodera, Opus, DTS,
// napisy ASS i obrazkowe. Pobiera się raz z videolan.org, bo waży więcej niż całe Komado. Jest na licencji LGPL/GPL.
import AppKit
import CryptoKit

final class Silnik: ObservableObject {
    static let wspolny = Silnik()

    #if arch(arm64)
    private static let nazwa = "vlc-3.0.23-arm64.dmg", suma = "fc6fac08d87f538517d44aca0c5e7a244b67c8c4cb589bf478363a7315fd5e0d"
    #else
    private static let nazwa = "vlc-3.0.23-intel64.dmg", suma = "ec01530ce69d849dd057fba8876e68ac39bf279dc28de4e9c04e4aec11fc98db"
    #endif
    private static let adresy = ["https://download.videolan.org/pub/videolan/vlc/3.0.23/macosx/", "https://get.videolan.org/vlc/3.0.23/macosx/"]
    private static let folder = Stale.dane.appendingPathComponent("vlc-3.0.23", isDirectory: true)

    @Published private(set) var trwa = false
    @Published private(set) var blad = ""
    private var proba = Date.distantPast

    var jest: Bool { FileManager.default.fileExists(atPath: Self.folder.appendingPathComponent("lib/libvlc.dylib").path) }

    /// Bez internetu nic się nie dzieje, a następna próba jest przy kolejnym wywołaniu.
    @MainActor func przygotuj(odRazu: Bool = false) async {
        guard !jest, !trwa, odRazu || Date().timeIntervalSince(proba) > 60 else { return }
        trwa = true
        proba = Date()
        defer { trwa = false }
        do {
            try await Self.pobierz()
            blad = ""
        } catch {
            NSLog("Komado: odtwarzacz: %@", "\(error)")
            blad = (error as? Blad)?.tekst ?? "Nie udało się pobrać odtwarzacza. Spróbuję jeszcze raz."
        }
    }

    private static func pobierz() async throws {
        let fm = FileManager.default
        var dmg: URL?
        for a in adresy where dmg == nil {
            guard let (u, o) = try? await URLSession.shared.download(from: URL(string: a + nazwa)!) else { continue }
            if (o as? HTTPURLResponse)?.statusCode == 200, let d = try? Data(contentsOf: u, options: .alwaysMapped),
               SHA256.hash(data: d).map({ String(format: "%02x", $0) }).joined() == suma { dmg = u } else { try? fm.removeItem(at: u) }
        }
        guard let dmg else { throw Blad("Nie udało się pobrać odtwarzacza. Spróbuję jeszcze raz, gdy będzie internet.") }
        try await Task.detached {
            try fm.createDirectory(at: Stale.dane, withIntermediateDirectories: true)
            let tmp = try fm.url(for: .itemReplacementDirectory, in: .userDomainMask, appropriateFor: Stale.dane, create: true)
            defer { try? fm.removeItem(at: tmp); try? fm.removeItem(at: dmg) }
            let obraz = tmp.appendingPathComponent("vlc.dmg"), dysk = tmp.appendingPathComponent("dysk"), nowy = tmp.appendingPathComponent("vlc", isDirectory: true)
            try fm.moveItem(at: dmg, to: obraz)
            try fm.createDirectory(at: nowy, withIntermediateDirectories: true)
            try uruchom("/usr/bin/hdiutil", ["attach", "-nobrowse", "-readonly", "-noautoopen", "-mountpoint", dysk.path, obraz.path])
            defer { try? uruchom("/usr/bin/hdiutil", ["detach", "-force", dysk.path]) }
            for f in ["lib", "plugins"] {
                try uruchom("/usr/bin/ditto", [dysk.appendingPathComponent("VLC.app/Contents/MacOS/" + f).path, nowy.appendingPathComponent(f).path])
            }
            try? fm.removeItem(at: folder)
            try fm.moveItem(at: nowy, to: folder)
        }.value
    }

    private static func uruchom(_ program: String, _ a: [String]) throws {
        let p = Process()
        p.executableURL = URL(fileURLWithPath: program)
        p.arguments = a
        p.standardOutput = FileHandle.nullDevice
        try p.run()
        p.waitUntilExit()
        if p.terminationStatus != 0 { throw Blad("Nie udało się przygotować odtwarzacza.") }
    }

    /// Biblioteka zostaje w pamięci do końca działania programu.
    private(set) lazy var vlc: Vlc? = jest ? Vlc(Self.folder) : nil
    func wczytaj() -> Vlc? {
        if vlc == nil, jest { vlc = Vlc(Self.folder) }
        return vlc
    }
}

/// Funkcje z libvlc.h, których używamy
final class Vlc {
    typealias W = OpaquePointer
    typealias FMedia = @convention(c) (W, UnsafePointer<CChar>) -> W?
    typealias FOpcja = @convention(c) (W, UnsafePointer<CChar>) -> Void
    typealias FZwolnijMedia = @convention(c) (W) -> Void
    typealias FGracz = @convention(c) (W) -> W?
    typealias FWidok = @convention(c) (W, UnsafeMutableRawPointer?) -> Void
    typealias FGraj = @convention(c) (W) -> Int32
    typealias FPauza = @convention(c) (W, Int32) -> Void
    typealias FCzas = @convention(c) (W) -> Int64
    typealias FNaCzas = @convention(c) (W, Int64) -> Void
    typealias FNaGlosnosc = @convention(c) (W, Int32) -> Int32
    typealias FListaNapisow = @convention(c) (W) -> UnsafeMutableRawPointer?
    typealias FZwolnijListe = @convention(c) (UnsafeMutableRawPointer) -> Void
    typealias FZdjecie = @convention(c) (W, UInt32, UnsafePointer<CChar>, UInt32, UInt32) -> Int32
    typealias Ja = UnsafeMutableRawPointer
    typealias FFormat = @convention(c) (UnsafeMutablePointer<Ja>?, UnsafeMutablePointer<CChar>?, UnsafeMutablePointer<UInt32>?, UnsafeMutablePointer<UInt32>?, UnsafeMutablePointer<UInt32>?, UnsafeMutablePointer<UInt32>?) -> UInt32
    typealias FKlatka = @convention(c) (Ja?, UnsafeMutablePointer<Ja?>?) -> Ja?
    typealias FPoKlatce = @convention(c) (Ja?, Ja?, UnsafePointer<Ja?>?) -> Void
    typealias FPokaz = @convention(c) (Ja?, Ja?) -> Void
    typealias FNaFormat = @convention(c) (W, FFormat?, (@convention(c) (Ja?) -> Void)?) -> Void
    typealias FNaKlatki = @convention(c) (W, FKlatka?, FPoKlatce?, FPokaz?, Ja?) -> Void
    let silnik: W
    let naFormat: FNaFormat, naKlatki: FNaKlatki
    let media: FMedia
    let opcja: FOpcja
    let zwolnijMedia: FZwolnijMedia
    let gracz: FGracz
    let zwolnijGracza: FZwolnijMedia
    let widok: FWidok
    let graj: FGraj
    let pauza: FPauza
    let stop: FZwolnijMedia
    let stan: FGraj
    let czas: FCzas
    let naCzas: FNaCzas
    let dlugosc: FCzas
    let naGlosnosc: FNaGlosnosc
    let napisy: FGraj
    let naNapisy: FNaGlosnosc
    let listaNapisow: FListaNapisow
    let dzwiek: FGraj
    let naDzwiek: FNaGlosnosc
    let listaDzwieku: FListaNapisow
    let zwolnijListe: FZwolnijListe
    let zdjecie: FZdjecie

    init?(_ folder: URL) {
        setenv("VLC_PLUGIN_PATH", folder.appendingPathComponent("plugins").path, 1)
        // libvlc szuka libvlccore po nazwie, więc musi już być w pamięci
        guard dlopen(folder.appendingPathComponent("lib/libvlccore.dylib").path, RTLD_NOW | RTLD_GLOBAL) != nil,
              let h = dlopen(folder.appendingPathComponent("lib/libvlc.dylib").path, RTLD_NOW | RTLD_GLOBAL) else {
            NSLog("Komado: libvlc: %@", dlerror().map { String(cString: $0) } ?? "?")
            return nil
        }
        var brak: [String] = []
        func f<T>(_ n: String, _ t: T.Type) -> T? {
            guard let s = dlsym(h, "libvlc_" + n) else { brak.append(n); return nil }
            return unsafeBitCast(s, to: t)
        }
        typealias Nowy = @convention(c) (Int32, UnsafePointer<UnsafePointer<CChar>?>?) -> W?
        guard let nowy = f("new", Nowy.self),
              let media = f("media_new_path", FMedia.self), let opcja = f("media_add_option", FOpcja.self), let zwolnijMedia = f("media_release", FZwolnijMedia.self),
              let gracz = f("media_player_new_from_media", FGracz.self), let zwolnijGracza = f("media_player_release", FZwolnijMedia.self),
              let widok = f("media_player_set_nsobject", FWidok.self), let graj = f("media_player_play", FGraj.self),
              let pauza = f("media_player_set_pause", FPauza.self), let stop = f("media_player_stop", FZwolnijMedia.self),
              let stan = f("media_player_get_state", FGraj.self), let czas = f("media_player_get_time", FCzas.self),
              let naCzas = f("media_player_set_time", FNaCzas.self), let dlugosc = f("media_player_get_length", FCzas.self),
              let naGlosnosc = f("audio_set_volume", FNaGlosnosc.self),
              let napisy = f("video_get_spu", FGraj.self), let naNapisy = f("video_set_spu", FNaGlosnosc.self), let listaNapisow = f("video_get_spu_description", FListaNapisow.self),
              let dzwiek = f("audio_get_track", FGraj.self), let naDzwiek = f("audio_set_track", FNaGlosnosc.self), let listaDzwieku = f("audio_get_track_description", FListaNapisow.self),
              let zwolnijListe = f("track_description_list_release", FZwolnijListe.self), let zdjecie = f("video_take_snapshot", FZdjecie.self),
              let naFormat = f("video_set_format_callbacks", FNaFormat.self), let naKlatki = f("video_set_callbacks", FNaKlatki.self) else {
            NSLog("Komado: w libvlc brakuje %@", brak.joined(separator: ", "))
            return nil
        }
        let argumenty = ["--no-video-title-show", "--no-osd", "--no-stats", "--no-snapshot-preview", "--no-sub-autodetect-file", "--no-metadata-network-access"].map { (s: String) -> UnsafeMutablePointer<CChar> in strdup(s) }
        defer { argumenty.forEach { free($0) } }
        guard let s = argumenty.map({ Optional(UnsafePointer<CChar>($0)) }).withUnsafeBufferPointer({ nowy(Int32($0.count), $0.baseAddress) }) else {
            NSLog("Komado: libvlc nie wystartowało")
            return nil
        }
        silnik = s
        self.naFormat = naFormat; self.naKlatki = naKlatki
        self.media = media; self.opcja = opcja; self.zwolnijMedia = zwolnijMedia; self.gracz = gracz; self.zwolnijGracza = zwolnijGracza
        self.widok = widok; self.graj = graj; self.pauza = pauza; self.stop = stop; self.stan = stan; self.czas = czas; self.naCzas = naCzas; self.dlugosc = dlugosc
        self.naGlosnosc = naGlosnosc; self.napisy = napisy; self.naNapisy = naNapisy; self.listaNapisow = listaNapisow
        self.dzwiek = dzwiek; self.naDzwiek = naDzwiek; self.listaDzwieku = listaDzwieku; self.zwolnijListe = zwolnijListe; self.zdjecie = zdjecie
    }

    struct Sciezka: Identifiable, Equatable { let id: Int32, nazwa: String }

    /// libvlc_track_description_t: { int i_id; char *psz_name; struct *p_next; }
    func sciezki(_ lista: UnsafeMutableRawPointer?) -> [Sciezka] {
        defer { if let lista { zwolnijListe(lista) } }
        var l: [Sciezka] = [], p = lista
        while let x = p {
            let id = x.load(as: Int32.self), n = x.load(fromByteOffset: 8, as: UnsafePointer<CChar>?.self)
            if id >= 0 { l.append(Sciezka(id: id, nazwa: n.map { String(cString: $0) } ?? "\(l.count + 1)")) }
            p = x.load(fromByteOffset: 16, as: UnsafeMutableRawPointer?.self)
        }
        return l
    }
}
