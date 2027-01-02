// Sterowanie odtwarzaczem. Przyciski są duże, żeby dało się w nie trafić w biegu.
import SwiftUI

private struct Plotno: UIViewRepresentable {
    let widok: UIView
    func makeUIView(context: Context) -> UIView { UIView() }
    func updateUIView(_ v: UIView, context: Context) {
        guard widok.superview !== v else { return }
        v.subviews.forEach { $0.removeFromSuperview() }
        widok.frame = v.bounds
        widok.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        v.addSubview(widok)
    }
}

struct WidokGracza: View {
    @ObservedObject var g = Gracz.wspolny
    @State private var ciagniety: Double?

    private func zegar(_ s: Double) -> String {
        let n = Int(max(0, s))
        return n >= 3600 ? String(format: "%d:%02d:%02d", n / 3600, n / 60 % 60, n % 60) : String(format: "%d:%02d", n / 60, n % 60)
    }

    private func przycisk(_ obrazek: String, _ nazwa: String, _ wielkosc: CGFloat = 26, _ pole: CGFloat = 64, _ co: @escaping () -> Void) -> some View {
        Button(action: co) { Image(systemName: obrazek).font(.system(size: wielkosc, weight: .semibold)).frame(width: pole, height: pole).background(Color.black.opacity(0.45), in: Circle()).contentShape(Circle()) }
            .buttonStyle(.plain).accessibilityLabel(nazwa)
    }

    var body: some View {
        let widac = g.widac || !g.gra
        ZStack {
            Color.black
            Plotno(widok: g.plotno).accessibilityHidden(true)
            // dotknięcie pokazuje przyciski, a podwójne z boku przewija
            HStack(spacing: 0) {
                ForEach([false, true], id: \.self) { doPrzodu in
                    Color.white.opacity(0.001)
                        .onTapGesture(count: 2) { g.przewin(o: doPrzodu ? 10 : -10) }
                        .onTapGesture { g.przelaczWidok() }
                }
            }
            .accessibilityHidden(true)
            if widac { sterowanie }
            karta
            klawisze
        }
        .foregroundStyle(.white).ignoresSafeArea()
        .statusBarHidden(!widac).persistentSystemOverlays(widac ? .automatic : .hidden)
    }

    private var sterowanie: some View {
        VStack {
            HStack(spacing: 14) {
                przycisk("xmark", "Zamknij film", 20, 54) { g.zamknij() }
                Text(g.pozycja?.nazwa ?? "").font(.system(size: 20, weight: .semibold)).lineLimit(1).shadow(radius: 4)
                Spacer()
                menu
            }
            Spacer()
            HStack(spacing: 44) {
                przycisk("gobackward.10", "Cofnij o 10 sekund", 32, 84) { g.przewin(o: -10) }
                przycisk(g.gra ? "pause.fill" : "play.fill", g.gra ? "Pauza" : "Odtwarzaj", 46, 112) { g.przelacz() }
                przycisk("goforward.10", "Do przodu o 10 sekund", 32, 84) { g.przewin(o: 10) }
            }
            Spacer()
            VStack(spacing: 10) {
                HStack(spacing: 14) {
                    Text(zegar(ciagniety ?? g.czas)).frame(width: 72, alignment: .trailing)
                    Slider(value: Binding(get: { ciagniety ?? min(g.czas, max(g.dlugosc, 1)) }, set: { ciagniety = $0; g.poruszono() }), in: 0...max(g.dlugosc, 1)) { trwa in
                        if !trwa, let t = ciagniety { g.przewin(na: t); ciagniety = nil }
                    }
                    .tint(.jasnyAkcent).accessibilityLabel("Miejsce w filmie")
                    Text("-" + zegar(g.dlugosc - (ciagniety ?? g.czas))).frame(width: 78, alignment: .leading)
                }
                .font(.system(size: 17, weight: .medium)).monospacedDigit()
                HStack {
                    Button { g.przewin(o: 85) } label: { Label("1:25 do przodu", systemImage: "forward.fill") }.buttonStyle(Glowny(slaby: true)).accessibilityLabel("Do przodu o długość openingu, 1 minuta 25 sekund")
                    Spacer()
                    if let n = g.nastepny { Button { g.dalej() } label: { Label("Następny odcinek", systemImage: "forward.end.fill") }.buttonStyle(Glowny(slaby: true)).accessibilityHint(n.nazwa) }
                }
            }
            .padding(18).background(Color.black.opacity(0.6), in: RoundedRectangle(cornerRadius: 22))
        }
        .padding(.horizontal, 28).padding(.vertical, 30)
    }

    private var menu: some View {
        Menu {
            Menu("Napisy") {
                wpis("Bez napisów", g.wybraneNapisy < 0) { g.wybierzNapisy(-1) }
                ForEach(g.napisy) { n in wpis(n.nazwa, n.id == g.wybraneNapisy) { g.wybierzNapisy(n.id) } }
            }
            if g.stalaWielkosc { Button("Wielkość tych napisów jest ustalona w pliku") {}.disabled(true) }
            else { Menu("Wielkość napisów") { ForEach(Gracz.skale, id: \.0) { s, t in wpis(t, s == g.skalaNapisow) { g.ustawSkale(s) } } } }
            if g.dzwieki.count > 1 { Menu("Dźwięk") { ForEach(g.dzwieki) { n in wpis(n.nazwa, n.id == g.wybranyDzwiek) { g.wybierzDzwiek(n.id) } } } }
            Section {
                wpis("Pomijaj openingi", g.wlaczone("opening")) { g.przestaw("opening") }
                wpis("Pomijaj endingi", g.wlaczone("ending")) { g.przestaw("ending") }
                wpis("Włączaj następny odcinek", g.wlaczone("nastepny")) { g.przestaw("nastepny") }
            }
        } label: { Image(systemName: "captions.bubble.fill").font(.system(size: 22)).frame(width: 54, height: 54).background(Color.black.opacity(0.45), in: Circle()) }
        .accessibilityLabel("Napisy, dźwięk i pomijanie")
    }

    private func wpis(_ t: String, _ wybrany: Bool, _ co: @escaping () -> Void) -> some View {
        Button(action: co) { if wybrany { Label(t, systemImage: "checkmark") } else { Text(t) } }
    }

    /// Przycisk nad paskiem po prawej: pomijanie i następny odcinek
    private var karta: some View {
        HStack(spacing: 12) {
            switch g.karta {
            case .pomin(let co): Button("Pomiń \(co)") { g.pomin() }.buttonStyle(Glowny())
            case .pominieto(let co):
                Text("Pominięto \(co)")
                Button("Cofnij") { g.cofnijPominiecie() }.buttonStyle(Glowny(slaby: true))
            case .nastepny(let n, let za):
                VStack(alignment: .leading, spacing: 3) {
                    Text(za.map { "Następny odcinek za \($0) s" } ?? "Następny odcinek").font(.system(size: 14)).foregroundStyle(Color.slaby)
                    Text(n.nazwa).font(.system(size: 17, weight: .semibold)).lineLimit(2)
                }
                .frame(maxWidth: 300, alignment: .leading)
                Button("Zostań") { g.zostan() }.buttonStyle(Glowny(slaby: true))
                Button("Oglądaj") { g.dalej() }.buttonStyle(Glowny())
            case nil: EmptyView()
            }
        }
        .font(.system(size: 17)).padding(g.karta == nil ? 0 : 14).background(Color.black.opacity(0.82), in: RoundedRectangle(cornerRadius: 18))
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomTrailing)
        .padding(.trailing, 28).padding(.bottom, g.widac || !g.gra ? 190 : 50)
    }

    /// Klawiatura podłączona do iPada, skróty jak w Komado na komputerze
    private var klawisze: some View {
        Group {
            Button("Pauza") { g.przelacz() }.keyboardShortcut(.space, modifiers: [])
            Button("Cofnij") { g.przewin(o: -10) }.keyboardShortcut(.leftArrow, modifiers: [])
            Button("Do przodu") { g.przewin(o: 10) }.keyboardShortcut(.rightArrow, modifiers: [])
            Button("Następny odcinek") { g.dalej() }.keyboardShortcut("n", modifiers: [])
            Button("Pomiń") { g.pomin() }.keyboardShortcut("s", modifiers: [])
            Button("Zamknij") { g.zamknij() }.keyboardShortcut(.escape, modifiers: [])
        }
        .opacity(0).allowsHitTesting(false).accessibilityHidden(true)
    }
}
