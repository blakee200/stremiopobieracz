// Odtwarzanie oryginalnych plików przez libVLC: obraz, a na nim własne sterowanie.
import AppKit
import SwiftUI

final class GraczVlc: ObservableObject {
    @Published private(set) var czas = 0.0
    @Published private(set) var dlugosc = 0.0
    @Published private(set) var gra = false
    @Published private(set) var napisy: [Vlc.Sciezka] = []
    @Published private(set) var dzwieki: [Vlc.Sciezka] = []
    @Published private(set) var wybraneNapisy: Int32 = -1
    @Published private(set) var wybranyDzwiek: Int32 = -1
    @Published var widac = true
    @Published var glosnosc = UserDefaults.standard.object(forKey: "glosnosc") as? Double ?? 100 {
        didSet { UserDefaults.standard.set(glosnosc, forKey: "glosnosc"); _ = vlc.naGlosnosc(gracz, Int32(glosnosc)) }
    }
    var postep: () -> Void = {}, koniec: () -> Void = {}, blad: () -> Void = {}
    private(set) lazy var widok = PlotnoVlc(self)

    private let vlc: Vlc, gracz: Vlc.W, pozycja: Pozycja
    private var klatki: Klatki?
    private let naKlatkach: Bool
    private var zegar: Timer?, ruszyl = false, zapisany = Date(), ruch = Date(), czuwanie: NSObjectProtocol?

    init(_ v: Vlc, _ p: Pozycja) {
        vlc = v
        pozycja = p
        let m = v.media(v.silnik, p.adresPliku.path)!
        var opcje = p.pos > 5 ? [":start-time=\(p.pos)"] : []
        if let a = p.dzwiek, a >= 0 { opcje.append(":audio-track=\(a)") }
        if let s = p.napisy, s >= 0 { opcje.append(":sub-track=\(s)") }
        naKlatkach = p.karta != true || !Klatki.jestOpenGL
        if naKlatkach { opcje += [":avcodec-hw=none", ":codec=dav1d,avcodec,all"] }     // napisów nie da się nałożyć na klatkę z pamięci karty
        opcje.forEach { v.opcja(m, $0) }
        gracz = v.gracz(m)!
        v.zwolnijMedia(m)
    }

    func graj() {
        if naKlatkach {
            widok.obraz.wantsLayer = true
            klatki = Klatki(widok.obraz.layer!)
            klatki?.podlacz(vlc, gracz)
        } else {
            vlc.widok(gracz, Unmanaged.passUnretained(widok.obraz).toOpaque())
        }
        _ = vlc.graj(gracz)
        czuwanie = ProcessInfo.processInfo.beginActivity(options: [.idleDisplaySleepDisabled, .userInitiated], reason: "Film")
        let t = Timer(timeInterval: 0.25, repeats: true) { [weak self] _ in self?.sprawdz() }
        RunLoop.main.add(t, forMode: .common)
        zegar = t
    }

    private func sprawdz() {
        switch vlc.stan(gracz) {
        case 6: zegar?.invalidate(); return koniec()
        case 7: zegar?.invalidate(); return blad()
        case 3: if !gra { gra = true }
        default: if gra { gra = false }
        }
        let t = Double(vlc.czas(gracz)) / 1000, d = Double(vlc.dlugosc(gracz)) / 1000
        if d > 0, d != dlugosc { dlugosc = d }
        if t >= 0, t != czas { czas = t }
        if gra, t > 0 {
            if !ruszyl {
                ruszyl = true
                if (pozycja.napisy ?? 0) < 0 { _ = vlc.naNapisy(gracz, -1) }
                _ = vlc.naGlosnosc(gracz, Int32(glosnosc))
            }
            let n = vlc.sciezki(vlc.listaNapisow(gracz)), a = vlc.sciezki(vlc.listaDzwieku(gracz))
            if n != napisy { napisy = n }
            if a != dzwieki { dzwieki = a }
            let wn = vlc.napisy(gracz), wa = vlc.dzwiek(gracz)
            if wn != wybraneNapisy { wybraneNapisy = wn }
            if wa != wybranyDzwiek { wybranyDzwiek = wa }
            if Date().timeIntervalSince(zapisany) > 5 {
                zapisany = Date()
                postep()
                kadr()
            }
        }
        if widac, gra, Date().timeIntervalSince(ruch) > 3 {
            widac = false
            if widok.window?.isKeyWindow == true { NSCursor.setHiddenUntilMouseMoves(true) }
        }
    }

    private func kadr() {
        let p = Kadry.plik(pozycja.id)
        guard czas > 30, !FileManager.default.fileExists(atPath: p.path) else { return }
        try? FileManager.default.createDirectory(at: Kadry.folder, withIntermediateDirectories: true)
        _ = vlc.zdjecie(gracz, 0, p.path, 480, 0)
    }

    func poruszono() {
        ruch = Date()
        if !widac { widac = true }
    }

    func przelacz() {
        poruszono()
        vlc.pauza(gracz, gra ? 1 : 0)
    }

    func przewin(na t: Double) {
        poruszono()
        let c = max(0, dlugosc > 0 ? min(t, dlugosc - 1) : t)
        czas = c
        vlc.naCzas(gracz, Int64(c * 1000))
    }

    func przewin(o t: Double) { przewin(na: czas + t) }

    func wybierzNapisy(_ i: Int32) { _ = vlc.naNapisy(gracz, i); wybraneNapisy = i }
    func wybierzDzwiek(_ i: Int32) { _ = vlc.naDzwiek(gracz, i); wybranyDzwiek = i }

    /// Zatrzymanie czeka na wątek obrazu, a ten na główny, dlatego robimy to z boku.
    func zakoncz() {
        zegar?.invalidate()
        zegar = nil
        if let c = czuwanie { ProcessInfo.processInfo.endActivity(c); czuwanie = nil }
        let (v, g, w, k) = (vlc, gracz, widok, klatki)
        DispatchQueue.global(qos: .userInitiated).async {
            v.stop(g)
            v.zwolnijGracza(g)
            DispatchQueue.main.async { _ = (w, k) }      // widok musi przeżyć zatrzymanie
        }
    }
}

final class PlotnoVlc: NSView {
    let obraz = NSView()
    private weak var gracz: GraczVlc?

    init(_ g: GraczVlc) {
        gracz = g
        super.init(frame: NSRect(x: 0, y: 0, width: 1120, height: 630))
        wantsLayer = true
        layer?.backgroundColor = .black
        let s = NSHostingView(rootView: Sterowanie(g: g))
        for v in [obraz, s] as [NSView] {
            v.frame = bounds
            v.autoresizingMask = [.width, .height]
            addSubview(v)
        }
        addTrackingArea(NSTrackingArea(rect: .zero, options: [.mouseMoved, .activeInKeyWindow, .inVisibleRect], owner: self))
    }

    required init?(coder: NSCoder) { nil }
    override var acceptsFirstResponder: Bool { true }
    override func mouseMoved(with e: NSEvent) { gracz?.poruszono() }

    override func keyDown(with e: NSEvent) {
        switch e.keyCode {
        case 49: gracz?.przelacz()
        case 123: gracz?.przewin(o: -10)
        case 124: gracz?.przewin(o: 10)
        case 125: gracz.map { $0.glosnosc = max(0, $0.glosnosc - 10); $0.poruszono() }
        case 126: gracz.map { $0.glosnosc = min(100, $0.glosnosc + 10); $0.poruszono() }
        case 3 where e.modifierFlags.intersection([.command, .control, .option]).isEmpty: window?.toggleFullScreen(nil)
        case 53 where window?.styleMask.contains(.fullScreen) == true: window?.toggleFullScreen(nil)
        default: super.keyDown(with: e)
        }
    }
}

private struct Sterowanie: View {
    @ObservedObject var g: GraczVlc
    @State private var ciagniety: Double?

    private func zegar(_ s: Double) -> String {
        let n = Int(max(0, s))
        return n >= 3600 ? String(format: "%d:%02d:%02d", n / 3600, n / 60 % 60, n % 60) : String(format: "%d:%02d", n / 60, n % 60)
    }

    private func przycisk(_ obrazek: String, _ nazwa: String, _ wielkosc: CGFloat = 17, _ co: @escaping () -> Void) -> some View {
        Button(action: co) { Image(systemName: obrazek).font(.system(size: wielkosc, weight: .semibold)).frame(width: 40, height: 40).contentShape(Rectangle()) }
            .buttonStyle(.plain).help(nazwa).accessibilityLabel(nazwa)
    }

    var body: some View {
        ZStack(alignment: .bottom) {
            Color.white.opacity(0.001)
                .onTapGesture(count: 2) { NSApp.keyWindow?.toggleFullScreen(nil) }
                .onTapGesture { g.przelacz() }
            if g.widac || !g.gra {
                VStack(spacing: 6) {
                    HStack(spacing: 12) {
                        Text(zegar(ciagniety ?? g.czas)).frame(width: 64, alignment: .trailing)
                        Slider(value: Binding(get: { ciagniety ?? min(g.czas, max(g.dlugosc, 1)) }, set: { ciagniety = $0; g.poruszono() }), in: 0...max(g.dlugosc, 1)) { trwa in
                            if !trwa, let t = ciagniety { g.przewin(na: t); ciagniety = nil }
                        }
                        .controlSize(.small).tint(.jasnyAkcent).accessibilityLabel("Miejsce w filmie")
                        Text("-" + zegar(g.dlugosc - (ciagniety ?? g.czas))).frame(width: 64, alignment: .leading)
                    }
                    .font(.system(size: 13)).monospacedDigit()
                    HStack(spacing: 6) {
                        Image(systemName: "speaker.wave.2.fill").accessibilityHidden(true)
                        Slider(value: $g.glosnosc, in: 0...100).controlSize(.mini).frame(width: 90).accessibilityLabel("Głośność")
                        Spacer()
                        przycisk("gobackward.10", "Cofnij o 10 sekund") { g.przewin(o: -10) }
                        przycisk(g.gra ? "pause.fill" : "play.fill", g.gra ? "Pauza" : "Odtwarzaj", 24) { g.przelacz() }
                        przycisk("goforward.10", "Do przodu o 10 sekund") { g.przewin(o: 10) }
                        Spacer()
                        Menu {
                            Section("Napisy") {
                                wpis("Bez napisów", g.wybraneNapisy < 0) { g.wybierzNapisy(-1) }
                                ForEach(g.napisy) { n in wpis(n.nazwa, n.id == g.wybraneNapisy) { g.wybierzNapisy(n.id) } }
                            }
                            if g.dzwieki.count > 1 {
                                Section("Dźwięk") { ForEach(g.dzwieki) { n in wpis(n.nazwa, n.id == g.wybranyDzwiek) { g.wybierzDzwiek(n.id) } } }
                            }
                        } label: { Image(systemName: "captions.bubble").font(.system(size: 17)) }
                        .menuStyle(.borderlessButton).menuIndicator(.hidden).frame(width: 40).help("Napisy i dźwięk").accessibilityLabel("Napisy i dźwięk")
                        przycisk("arrow.up.left.and.arrow.down.right", "Pełny ekran") { NSApp.keyWindow?.toggleFullScreen(nil) }
                    }
                }
                .foregroundStyle(.white)
                .padding(.horizontal, 18).padding(.vertical, 12).frame(maxWidth: 760)
                .background(Color.black.opacity(0.78), in: RoundedRectangle(cornerRadius: 16)).padding(20)
            }
        }
        .environment(\.colorScheme, .dark)
    }

    private func wpis(_ t: String, _ wybrany: Bool, _ co: @escaping () -> Void) -> some View {
        Button(action: co) { if wybrany { Label(t, systemImage: "checkmark") } else { Text(t) } }
    }
}
