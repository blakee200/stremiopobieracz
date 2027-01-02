// Odtwarzanie przez VLCKit, więc gra każdy plik z komputera: MKV, HEVC, AV1, DTS, napisy ASS i obrazkowe.
// Opening i ending pomija sam, a po odcinku włącza następny. Wszystko z danych zapisanych na iPadzie, bez internetu.
import AVFoundation
import MediaPlayer
import MobileVLCKit
import SwiftUI

final class Gracz: NSObject, ObservableObject, VLCMediaPlayerDelegate {
    static let wspolny = Gracz()

    struct Sciezka: Identifiable, Equatable { let id: Int32, nazwa: String }
    enum Karta: Equatable {
        case pomin(String)                      // przycisk „Pomiń opening”, gdy samo pomijanie jest wyłączone
        case pominieto(String)                  // z „Cofnij”
        case nastepny(Pozycja, Int?)            // z odliczaniem albo bez, gdy przejście będzie dopiero po końcu pliku
    }

    @Published private(set) var pozycja: Pozycja?
    @Published private(set) var czas = 0.0
    @Published private(set) var dlugosc = 0.0
    @Published private(set) var gra = false
    @Published private(set) var napisy: [Sciezka] = []
    @Published private(set) var dzwieki: [Sciezka] = []
    @Published private(set) var wybraneNapisy: Int32 = -1
    @Published private(set) var wybranyDzwiek: Int32 = -1
    @Published private(set) var karta: Karta?
    @Published private(set) var nastepny: Pozycja?
    @Published private(set) var plotno = UIView()
    @Published var widac = true
    @Published var blad: String?

    private var vlc: VLCMediaPlayer?
    private var zegar: Timer?, ruszyl = false, zapisany = Date(), ruch = Date()
    private var obejrzanyOpening = false, obejrzanyEnding = false, zostaje = false       // wybór człowieka: tego już nie pomijaj
    private var cofnijDo: (co: String, t: Double, do: Date)?
    private var odliczanieOd: Date?

    private var ustawienia: UserDefaults { .standard }
    func wlaczone(_ k: String) -> Bool { ustawienia.object(forKey: k) as? Bool ?? true }
    func przestaw(_ k: String) { ustawienia.set(!wlaczone(k), forKey: k); objectWillChange.send() }

    override init() {
        super.init()
        let c = MPRemoteCommandCenter.shared()
        func na(_ k: MPRemoteCommand, _ co: @escaping () -> Void) {
            k.addTarget { [weak self] _ in
                guard self?.pozycja != nil else { return .noActionableNowPlayingItem }
                co()
                return .success
            }
        }
        // słuchawki i przyciski na zablokowanym ekranie
        na(c.playCommand) { [weak self] in self?.pauza(false) }
        na(c.pauseCommand) { [weak self] in self?.pauza(true) }
        na(c.togglePlayPauseCommand) { [weak self] in self?.przelacz() }
        na(c.nextTrackCommand) { [weak self] in self?.dalej() }
        let n = NotificationCenter.default
        n.addObserver(forName: AVAudioSession.interruptionNotification, object: nil, queue: .main) { [weak self] i in
            if i.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt == AVAudioSession.InterruptionType.began.rawValue { self?.pauza(true) }
        }
        n.addObserver(forName: AVAudioSession.routeChangeNotification, object: nil, queue: .main) { [weak self] i in
            if i.userInfo?[AVAudioSessionRouteChangeReasonKey] as? UInt == AVAudioSession.RouteChangeReason.oldDeviceUnavailable.rawValue { self?.pauza(true) }
        }
        n.addObserver(forName: UIApplication.didEnterBackgroundNotification, object: nil, queue: .main) { [weak self] _ in self?.pauza(true); self?.zapisz() }
    }

    // ---------- start i koniec ----------
    func graj(_ stara: Pozycja, od: Double? = nil) {
        let p = Pobrane.wspolne.lista.first { $0.id == stara.id } ?? stara
        guard p.stan == .gotowe, FileManager.default.fileExists(atPath: p.adresPliku.path) else { return Pobrane.wspolne.sprzataj() }
        zapisz()
        zdejmij()
        try? AVAudioSession.sharedInstance().setCategory(.playback, mode: .moviePlayback)
        try? AVAudioSession.sharedInstance().setActive(true)
        UIApplication.shared.isIdleTimerDisabled = true
        let start = od ?? p.pos, v = VLCMediaPlayer(options: ["--no-video-title-show", "--sub-text-scale=\(skalaNapisow)"])
        let m = VLCMedia(url: p.adresPliku)
        if start > 5 { m.addOption(":start-time=\(start)") }
        if let a = p.dzwiek, a >= 0 { m.addOption(":audio-track=\(a)") }
        if let s = p.napisy ?? (p.wlasny ? nil : 0), s >= 0 { m.addOption(":sub-track=\(s)") }       // w MP4 z komputera napisy są jedne
        let w = UIView()
        w.backgroundColor = .black
        w.isUserInteractionEnabled = false
        plotno = w
        v.drawable = w
        v.delegate = self
        v.media = m
        vlc = v
        pozycja = p
        nastepny = Pobrane.wspolne.nastepny(po: p.id)
        czas = start
        dlugosc = p.dur
        ruch = Date()
        widac = true
        v.play()
        zegar = Timer.scheduledTimer(withTimeInterval: 0.25, repeats: true) { [weak self] _ in self?.sprawdz() }
    }

    func zamknij() {
        zapisz()
        zdejmij()
        pozycja = nil
        UIApplication.shared.isIdleTimerDisabled = false
        MPNowPlayingInfoCenter.default().nowPlayingInfo = nil
        try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
        Pobrane.wspolne.teraz()
    }

    private func zdejmij() {
        zegar?.invalidate()
        zegar = nil
        if let v = vlc {
            v.delegate = nil
            let w = plotno
            // zatrzymanie czeka na wątek obrazu, a ten na główny, dlatego robimy to z boku
            DispatchQueue.global(qos: .userInitiated).async { v.stop(); DispatchQueue.main.async { _ = (v, w) } }
        }
        vlc = nil
        ruszyl = false
        gra = false
        napisy = []
        dzwieki = []
        karta = nil
        (obejrzanyOpening, obejrzanyEnding, zostaje) = (false, false, false)
        cofnijDo = nil
        odliczanieOd = nil
    }

    private func zapisz(koniec: Bool = false) {
        guard let p = pozycja, ruszyl, dlugosc > 0, koniec || czas > 5 else { return }
        Pobrane.wspolne.zapiszMiejsce(p.id, koniec ? dlugosc : czas, dlugosc, koniec: koniec || czas >= napisyKoncowe && p.ending != nil && !scenaPoEndingu)
        zapisany = Date()
    }

    func mediaPlayerStateChanged(_ n: Notification) {
        guard let v = vlc, n.object as? VLCMediaPlayer === v else { return }
        if v.state == .ended { skonczyl() }
        if v.state == .error { niegra() }
    }

    private func niegra() {
        let n = pozycja?.nazwa ?? ""
        zdejmij()
        blad = "Nie udało się odtworzyć „\(n)”. Usuń ten plik i pobierz go jeszcze raz."
    }

    private func skonczyl() {
        guard pozycja != nil, vlc != nil else { return }
        zapisz(koniec: true)
        if let nastepny, wlaczone("nastepny"), !zostaje {
            zdejmij()       // żeby graj() nie zapisało miejsca drugi raz
            pozycja = nil
            graj(nastepny)
        } else {
            zdejmij()
            pozycja = nil
            zamknij()
        }
    }

    /// Następny odcinek teraz. Ten liczy się jako obejrzany dopiero od napisów końcowych.
    func dalej() {
        guard let nastepny else { return }
        graj(nastepny)
    }

    // ---------- co ćwierć sekundy ----------
    private func sprawdz() {
        guard let v = vlc else { return }
        if gra != v.isPlaying { gra = v.isPlaying; info() }
        let t = Double(v.time.intValue) / 1000, d = Double(v.media?.length.intValue ?? 0) / 1000
        if d > 0, d != dlugosc { dlugosc = d }
        guard gra, t > 0 else { return }
        czas = t
        if !ruszyl { ruszyl = true; info() }
        let n = sciezki(v.videoSubTitlesIndexes, v.videoSubTitlesNames), a = sciezki(v.audioTrackIndexes, v.audioTrackNames)
        if n != napisy {
            napisy = n
            if pozycja?.napisy ?? 0 < 0 { v.currentVideoSubTitleIndex = -1 }
            else if pozycja?.wlasny == true, let pl = n.first(where: { $0.nazwa.range(of: "pol(ski|ish)|\\bpl\\b", options: [.regularExpression, .caseInsensitive]) != nil }) { v.currentVideoSubTitleIndex = pl.id }
        }
        if a != dzwieki { dzwieki = a }
        if v.currentVideoSubTitleIndex != wybraneNapisy { wybraneNapisy = v.currentVideoSubTitleIndex }
        if v.currentAudioTrackIndex != wybranyDzwiek { wybranyDzwiek = v.currentAudioTrackIndex }
        if Date().timeIntervalSince(zapisany) > 5 { zapisz() }
        if widac, Date().timeIntervalSince(ruch) > 4 { widac = false }
        pilnuj(t)
    }

    private func sciezki(_ idy: [Any]?, _ nazwy: [Any]?) -> [Sciezka] {
        zip(idy ?? [], nazwy ?? []).compactMap { i, n in
            guard let i = (i as? NSNumber)?.int32Value, i >= 0 else { return nil }
            return Sciezka(id: i, nazwa: n as? String ?? "\(i)")
        }
    }

    // ---------- opening, ending, następny ----------
    private var scenaPoEndingu: Bool { pozycja?.ending.map { dlugosc - $0[1] > 8 } ?? false }
    private var napisyKoncowe: Double {
        if let e = pozycja?.ending, !scenaPoEndingu { return e[0] }
        return dlugosc - min(15, dlugosc / 10)
    }

    private func pilnuj(_ t: Double) {
        guard let p = pozycja, dlugosc > 0 else { return }
        for (co, klucz, s, juz) in [("opening", "opening", p.opening, obejrzanyOpening), ("ending", "ending", scenaPoEndingu ? p.ending : nil, obejrzanyEnding)] {
            guard let s, t >= s[0], t < s[1] - 2 else { continue }
            if wlaczone(klucz), !juz {
                pomin()
                cofnijDo = (co, s[0], Date().addingTimeInterval(7))
                ustaw(.pominieto(co))
            } else { ustaw(.pomin(co)) }
            return
        }
        if let c = cofnijDo, Date() < c.do { return ustaw(.pominieto(c.co)) }
        cofnijDo = nil
        guard let nastepny, wlaczone("nastepny"), !zostaje, t >= napisyKoncowe else {
            odliczanieOd = nil
            return ustaw(nil)
        }
        // bez znanego endingu czekamy do końca pliku, żeby nie uciąć sceny
        guard p.ending != nil, !scenaPoEndingu, wlaczone("ending"), !obejrzanyEnding else { return ustaw(.nastepny(nastepny, nil)) }
        if odliczanieOd == nil { odliczanieOd = Date() }
        let zostalo = 8 - Int(Date().timeIntervalSince(odliczanieOd!))
        if zostalo <= 0 { skonczyl() } else { ustaw(.nastepny(nastepny, zostalo)) }
    }

    private func ustaw(_ k: Karta?) { if karta != k { karta = k } }

    func pomin() {
        guard let p = pozycja else { return }
        if let s = p.opening, czas >= s[0] - 1, czas < s[1] { obejrzanyOpening = true; skocz(s[1] - 0.5) }
        else if let s = p.ending, czas >= s[0] - 1, czas < s[1] { obejrzanyEnding = true; skocz(s[1]) }
    }

    func cofnijPominiecie() {
        guard let c = cofnijDo else { return }
        cofnijDo = nil
        karta = nil
        skocz(c.t)
    }

    func zostan() { zostaje = true; odliczanieOd = nil; karta = nil }

    // ---------- sterowanie ----------
    func poruszono() {
        ruch = Date()
        if !widac { widac = true }
    }

    func przelaczWidok() { if widac && gra { widac = false } else { poruszono() } }

    func pauza(_ tak: Bool) {
        guard let v = vlc, v.isPlaying == tak else { return }
        if tak { v.pause() } else { odliczanieOd = nil; v.play() }
        poruszono()
    }

    func przelacz() { pauza(vlc?.isPlaying == true) }

    private func skocz(_ t: Double) {
        let c = max(0, dlugosc > 0 ? min(t, dlugosc - 1) : t)
        czas = c
        vlc?.time = VLCTime(int: Int32(c * 1000))
        info()
    }

    /// Przewinięcie ręką w środek openingu znaczy, że ktoś chce go obejrzeć.
    func przewin(na t: Double) {
        poruszono()
        if let s = pozycja?.opening, t >= s[0], t < s[1] { obejrzanyOpening = true }
        if let s = pozycja?.ending { if t >= s[0], t < s[1] { obejrzanyEnding = true } else if t < s[0] { zostaje = false } }
        odliczanieOd = nil
        skocz(t)
    }

    /// Krótki skok nie wyłącza pomijania.
    func przewin(o t: Double) {
        poruszono()
        skocz(czas + t)
    }

    func wybierzNapisy(_ i: Int32) { vlc?.currentVideoSubTitleIndex = i; wybraneNapisy = i }
    func wybierzDzwiek(_ i: Int32) { vlc?.currentAudioTrackIndex = i; wybranyDzwiek = i }

    static let skale = [(100, "Zwykłe"), (140, "Większe"), (180, "Największe")]
    var skalaNapisow: Int { ustawienia.object(forKey: "skalaNapisow") as? Int ?? 100 }
    /// Napisy ASS mają wielkość zapisaną w pliku i ten VLC jej nie zmienia, więc nie udajemy, że to działa.
    var stalaWielkosc: Bool {
        (vlc?.media?.tracksInformation as? [[String: Any]] ?? []).contains {
            ($0[VLCMediaTracksInformationId] as? NSNumber)?.int32Value == wybraneNapisy && ($0[VLCMediaTracksInformationCodec] as? NSNumber)?.uint32Value == 0x2061_7373       // „ssa ”
        }
    }
    /// VLC czyta wielkość tylko przy starcie, więc otwieramy film jeszcze raz w tym samym miejscu.
    func ustawSkale(_ s: Int) {
        guard s != skalaNapisow, let p = pozycja else { return }
        ustawienia.set(s, forKey: "skalaNapisow")
        let (n, a, t) = (wybraneNapisy, wybranyDzwiek, czas)
        graj(p, od: t)
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
            guard self.pozycja?.id == p.id else { return }
            // ponowny wybór tej samej ścieżki gasi kwestię, która jest na ekranie
            if self.vlc?.currentVideoSubTitleIndex != n { self.wybierzNapisy(n) }
            if self.vlc?.currentAudioTrackIndex != a { self.wybierzDzwiek(a) }
        }
    }

    private func info() {
        guard let p = pozycja else { return }
        MPNowPlayingInfoCenter.default().nowPlayingInfo = [MPMediaItemPropertyTitle: p.nazwa, MPMediaItemPropertyPlaybackDuration: dlugosc,
                                                           MPNowPlayingInfoPropertyElapsedPlaybackTime: czas, MPNowPlayingInfoPropertyPlaybackRate: gra ? 1.0 : 0.0]
        MPRemoteCommandCenter.shared().nextTrackCommand.isEnabled = nastepny != nil
    }
}
