// Odtwarzacz pobranych plików. Pamięta miejsce, a na końcu odcinka włącza następny pobrany z tego samego sezonu.
import AVKit
import AppKit

final class Odtwarzacz: NSObject, NSWindowDelegate {
    static let wspolny = Odtwarzacz()

    private(set) var id: String?
    private(set) var player: AVPlayer?
    private var okno: NSWindow?
    private let widok = AVPlayerView()
    private var obserwator: Any?
    private var koniec: NSObjectProtocol?

    func graj(_ p: Pozycja) {
        guard p.stan == .gotowe, FileManager.default.fileExists(atPath: p.adresPliku.path) else { return Pobrane.wspolne.sprzataj() }
        zapisz()
        zdejmij()
        let o = okno ?? noweOkno()
        id = p.id
        o.title = p.nazwa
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
