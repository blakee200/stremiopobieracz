// Odtwarzacz pobranych plików. Pamięta miejsce, a na końcu odcinka włącza następny pobrany z tego samego sezonu.
import AVKit
import AppKit

final class Odtwarzacz: NSObject, NSWindowDelegate {
    static let wspolny = Odtwarzacz()

    private(set) var id: String?
    private(set) var player: AVPlayer?
    private(set) var gracz: GraczVlc?          // oryginalne pliki; pliki MP4 przygotowane przez komputer gra AVPlayer
    private(set) var okno: NSWindow?
    private let widok = AVPlayerView()
    private var obserwator: Any?
    private var koniec: NSObjectProtocol?

    func graj(_ p: Pozycja) {
        guard p.stan == .gotowe, FileManager.default.fileExists(atPath: p.adresPliku.path) else { return Pobrane.wspolne.sprzataj() }
        zapisz()
        zdejmij()
        let vlc = p.oryginal == true ? Silnik.wspolny.wczytaj() : nil
        if p.oryginal == true, vlc == nil {
            Task { @MainActor in
                await Silnik.wspolny.przygotuj(odRazu: true)
                if Silnik.wspolny.wczytaj() != nil { self.graj(p) }
                else { await Aktualizacja.powiedz(Silnik.wspolny.blad.isEmpty ? "Odtwarzacz jeszcze się pobiera. Spróbuj za chwilę." : Silnik.wspolny.blad) }
            }
            return
        }
        let o = okno ?? noweOkno()
        id = p.id
        o.title = p.nazwa
        if let vlc {
            let g = GraczVlc(vlc, p)
            g.postep = { [weak self] in self?.zapisz() }
            g.koniec = { [weak self] in self?.skonczyl() }
            g.blad = { [weak self] in
                self?.okno?.close()
                Task { await Aktualizacja.powiedz("Nie udało się odtworzyć „\(p.nazwa)”. Usuń ten plik i pobierz go jeszcze raz.") }
            }
            gracz = g
            o.contentView = g.widok
            o.makeKeyAndOrderFront(nil)
            o.makeFirstResponder(g.widok)
            g.graj()
            return
        }
        o.contentView = widok
        let film = AVURLAsset(url: p.adresPliku), wpis = AVPlayerItem(asset: film), gracz = AVPlayer()
        gracz.appliesMediaSelectionCriteriaAutomatically = false        // inaczej ustawienia systemu wyłączają nasze napisy
        gracz.replaceCurrentItem(with: wpis)
        player = gracz
        widok.player = gracz
        obserwator = gracz.addPeriodicTimeObserver(forInterval: CMTime(seconds: 5, preferredTimescale: 1), queue: .main) { [weak self] _ in
            if self?.player?.rate != 0 { self?.zapisz() }
        }
        koniec = NotificationCenter.default.addObserver(forName: .AVPlayerItemDidPlayToEndTime, object: wpis, queue: .main) { [weak self] _ in self?.skonczyl() }
        o.makeKeyAndOrderFront(nil)
        Task { @MainActor in
            // napisy w pliku są tylko jedne, wybrane przy pobieraniu, więc mają być od razu widoczne
            let napisy = try? await film.loadMediaSelectionGroup(for: .legible)
            for _ in 0..<100 where wpis.status == .unknown { try? await Task.sleep(nanoseconds: 50_000_000) }       // wcześniejszy wybór bywa gubiony
            if let g = napisy, let n = g.options.first { wpis.select(n, in: g) }
            if p.pos > 5 { _ = await gracz.seek(to: CMTime(seconds: p.pos, preferredTimescale: 600)) }
            if self.id == p.id { gracz.play() }
        }
    }

    private func noweOkno() -> NSWindow {
        let o = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1120, height: 630), styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView], backing: .buffered, defer: false)
        o.titlebarAppearsTransparent = true
        o.backgroundColor = .black
        o.appearance = NSAppearance(named: .darkAqua)
        o.isReleasedWhenClosed = false
        o.collectionBehavior = [.fullScreenPrimary]
        o.minSize = NSSize(width: 480, height: 270)
        o.delegate = self
        widok.controlsStyle = .floating
        widok.showsFullScreenToggleButton = true
        widok.allowsPictureInPicturePlayback = true
        o.contentView = widok
        o.center()
        o.setFrameAutosaveName("odtwarzacz")
        okno = o
        return o
    }

    private func zapisz(koniec: Bool = false) {
        if let id, let g = gracz {
            if g.dlugosc > 0, koniec || g.czas > 5 { Pobrane.wspolne.zapiszMiejsce(id, koniec ? g.dlugosc : g.czas, g.dlugosc, koniec: koniec) }
            return
        }
        guard let id, let g = player, let w = g.currentItem, w.duration.isNumeric else { return }
        let t = g.currentTime().seconds
        if koniec || t > 5 { Pobrane.wspolne.zapiszMiejsce(id, t, w.duration.seconds, koniec: koniec) }
    }

    private func skonczyl() {
        zapisz(koniec: true)
        let nast = id.flatMap { Pobrane.wspolne.nastepny(po: $0) }
        zdejmij()       // żeby zamknięcie okna nie zapisało miejsca drugi raz
        if let nast { graj(nast) } else { okno?.close() }
        Pobrane.wspolne.teraz()
    }

    private func zdejmij() {
        if let o = obserwator { player?.removeTimeObserver(o) }
        if let k = koniec { NotificationCenter.default.removeObserver(k) }
        obserwator = nil
        koniec = nil
        player?.pause()
        player = nil
        widok.player = nil
        gracz?.zakoncz()
        gracz = nil
        id = nil
    }

    func windowWillClose(_ n: Notification) {
        zamknij()
        Pobrane.wspolne.teraz()
    }

    func zamknij() {
        zapisz()
        zdejmij()
    }
}
