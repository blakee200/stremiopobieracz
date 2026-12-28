// Ekrany rysowane na Macu: łączenie z komputerem, brak połączenia i „Na tym Macu”.
import AppKit
import SwiftUI

struct Glowny: ButtonStyle {
    var slaby = false
    @Environment(\.isEnabled) private var wlaczony
    func makeBody(configuration c: Configuration) -> some View {
        c.label.font(.system(size: 14, weight: slaby ? .regular : .semibold)).foregroundStyle(.white)
            .padding(.horizontal, 16).frame(minHeight: 38)
            .background(slaby ? Color.white.opacity(0.1) : .akcent, in: RoundedRectangle(cornerRadius: 10))
            .opacity(!wlaczony ? 0.45 : c.isPressed ? 0.75 : 1)
            .contentShape(Rectangle())
    }
}

// ---------- łączenie ----------
final class Laczenie: ObservableObject {
    @Published var szukam = false
    @Published var znalezione: [URL] = []
    @Published var adres = Adres.zapisany?.absoluteString ?? ""
    @Published var opis = ""
    @Published var blad = ""
    @Published var brakTailscale = false
    var polaczono: (URL) -> Void = { _ in }

    @MainActor func szukaj() async {
        guard !szukam else { return }
        szukam = true
        blad = ""
        opis = "Szukam komputera z Komado…"
        defer { szukam = false }
        brakTailscale = Tailscale.program == nil
        if brakTailscale { opis = "Na tym Macu nie widzę Tailscale. Zainstaluj go i zaloguj się na to samo konto co na komputerze."; return }
        guard let nazwy = await Tailscale.urzadzenia() else { opis = "Tailscale nie jest połączony. Otwórz go, zaloguj się i szukaj jeszcze raz."; return }
        znalezione = await Tailscale.znajdz(nazwy)
        opis = znalezione.isEmpty ? "Nie znalazłem Komado. Na komputerze wejdź w Ustawienia, „Dostęp zdalny”, i kliknij „Włącz”. Możesz też przepisać stamtąd adres." : ""
    }

    @MainActor func polacz(_ u: URL?) async {
        guard let u else { blad = "To nie wygląda na adres. Skopiuj go z „Dostęp zdalny” na komputerze."; return }
        blad = ""
        do {
            try await Siec.sprawdz(u)
            polaczono(u)
        } catch { blad = error.localizedDescription }
    }
}

struct WidokLaczenia: View {
    @ObservedObject var l: Laczenie

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Text("Połącz z komputerem").font(.system(size: 28, weight: .semibold))
            Text("Komado działa na Twoim komputerze w domu, a tutaj masz do niego okno. Filmy pobrane na tego Maca obejrzysz też bez internetu.")
                .foregroundStyle(Color.slaby).fixedSize(horizontal: false, vertical: true)
            ForEach(l.znalezione, id: \.self) { u in
                HStack {
                    Image(systemName: "desktopcomputer").foregroundStyle(Color.jasnyAkcent)
                    Text(u.host?.split(separator: ".").first.map(String.init) ?? u.absoluteString).font(.system(size: 16, weight: .medium))
                    Spacer()
                    Button("Połącz") { Task { await l.polacz(u) } }.buttonStyle(Glowny())
                }
                .padding(14).background(Color.karta, in: RoundedRectangle(cornerRadius: 14))
            }
            if !l.opis.isEmpty {
                HStack(alignment: .top, spacing: 10) {
                    if l.szukam { ProgressView().controlSize(.small) }
                    Text(l.opis).fixedSize(horizontal: false, vertical: true)
                }
            }
            HStack {
                Button("Szukaj jeszcze raz") { Task { await l.szukaj() } }.buttonStyle(Glowny(slaby: true)).disabled(l.szukam)
                if l.brakTailscale {
                    Button("Pobierz Tailscale") { NSWorkspace.shared.open(URL(string: "https://tailscale.com/download/mac")!) }.buttonStyle(Glowny(slaby: true))
                }
            }
            VStack(alignment: .leading, spacing: 8) {
                Text("Adres z „Dostęp zdalny” na komputerze").font(.system(size: 13)).foregroundStyle(Color.slaby)
                HStack {
                    TextField("https://komputer.nazwa.ts.net", text: $l.adres).textFieldStyle(.roundedBorder).controlSize(.large)
                        .onSubmit { Task { await l.polacz(Adres.popraw(l.adres)) } }
                    Button("Połącz") { Task { await l.polacz(Adres.popraw(l.adres)) } }.buttonStyle(Glowny()).disabled(l.adres.isEmpty)
                }
            }
            if !l.blad.isEmpty { Text(l.blad).foregroundStyle(Color.zly).fixedSize(horizontal: false, vertical: true) }
        }
        .font(.system(size: 15)).frame(maxWidth: 520).padding(32)
        .frame(maxWidth: .infinity, maxHeight: .infinity).background(Color.tlo)
        .task { await l.szukaj() }
    }
}

// ---------- brak połączenia ----------
final class StanStrony: ObservableObject {
    @Published var laduje = true
    @Published var blad = ""
    var ponow: () -> Void = {}, pobrane: () -> Void = {}, zmien: () -> Void = {}
}

struct WidokBraku: View {
    @ObservedObject var s: StanStrony
    @ObservedObject var p = Pobrane.wspolne

    var body: some View {
        VStack(spacing: 16) {
            if s.laduje && s.blad.isEmpty {
                ProgressView()
                Text("Łączę z komputerem…").foregroundStyle(Color.slaby)
            } else {
                Text("Nie widzę Twojego komputera").font(.system(size: 24, weight: .semibold))
                Text(s.blad).foregroundStyle(Color.slaby).multilineTextAlignment(.center).fixedSize(horizontal: false, vertical: true)
                Text("Połączę się sam, gdy komputer odpowie.").foregroundStyle(Color.slaby)
                HStack {
                    if p.lista.contains(where: { $0.stan == .gotowe }) { Button("Oglądaj pobrane") { s.pobrane() }.buttonStyle(Glowny()) }
                    Button("Połącz teraz") { s.ponow() }.buttonStyle(Glowny(slaby: true))
                    Button("Inny komputer") { s.zmien() }.buttonStyle(Glowny(slaby: true))
                }
            }
        }
        .font(.system(size: 15)).frame(maxWidth: 520).frame(maxWidth: .infinity, maxHeight: .infinity).background(Color.tlo)
    }
}

// ---------- na tym Macu ----------
struct WidokPobranych: View {
    @ObservedObject var p = Pobrane.wspolne
    @ObservedObject var silnik = Silnik.wspolny
    @State private var doUsuniecia: [Pozycja] = []

    private var grupy: [(String, [Pozycja])] {
        var kolejnosc: [String] = [], g: [String: [Pozycja]] = [:]
        for x in p.lista.reversed() {
            let k = x.grupa.isEmpty ? x.id : x.grupa
            if g[k] == nil { kolejnosc.append(k) }
            g[k, default: []].append(x)
        }
        return kolejnosc.map { k in (g[k]![0].grupa, g[k]!.sorted { $0.nazwa.localizedStandardCompare($1.nazwa) == .orderedAscending }) }
    }

    var body: some View {
        let gotowe = p.lista.filter { $0.stan == .gotowe }, obejrzane = gotowe.filter(\.obejrzane)
        ScrollView {
            LazyVStack(alignment: .leading, spacing: 10) {
                HStack(spacing: 10) {
                    VStack(alignment: .leading, spacing: 4) {
                        Text("Na tym Macu").font(.system(size: 26, weight: .semibold))
                        if !gotowe.isEmpty {
                            Text("\(odmiana(gotowe.count, "plik", "pliki", "plików")), \(rozmiar(gotowe.reduce(0) { $0 + $1.rozmiar }))").foregroundStyle(Color.slaby)
                        }
                    }
                    Spacer()
                    if !obejrzane.isEmpty { Button("Usuń obejrzane (\(obejrzane.count))") { doUsuniecia = obejrzane }.buttonStyle(Glowny(slaby: true)) }
                    Button("Pokaż folder") { NSWorkspace.shared.open(Stale.filmy) }.buttonStyle(Glowny(slaby: true))
                }
                .padding(.bottom, 12)
                if !silnik.jest, p.lista.contains(where: { $0.oryginal == true }) {
                    HStack(spacing: 10) {
                        if silnik.trwa { ProgressView().controlSize(.small) }
                        Text(silnik.trwa || silnik.blad.isEmpty ? "Pobieram odtwarzacz (ok. 55 MB). To jednorazowe." : silnik.blad).fixedSize(horizontal: false, vertical: true)
                        Spacer()
                        if !silnik.trwa { Button("Pobierz teraz") { Task { await silnik.przygotuj(odRazu: true) } }.buttonStyle(Glowny(slaby: true)) }
                    }
                    .padding(14).background(Color.karta, in: RoundedRectangle(cornerRadius: 14))
                }
                if p.lista.isEmpty {
                    Text("Nic tu jeszcze nie ma").font(.system(size: 18, weight: .medium)).padding(.top, 40)
                    Text("W zakładce „Komado” otwórz film albo odcinek z Biblioteki i kliknij „Na tego Maca”. Pobierze się tutaj sam.")
                        .foregroundStyle(Color.slaby).frame(maxWidth: 520, alignment: .leading)
                }
                ForEach(grupy, id: \.1.first!.id) { nazwa, l in
                    if !nazwa.isEmpty {
                        HStack {
                            Text(nazwa).font(.system(size: 18, weight: .semibold))
                            Spacer()
                            Button("Usuń sezon") { doUsuniecia = l }.buttonStyle(.plain).foregroundStyle(Color.slaby)
                        }
                        .padding(.top, 14)
                    }
                    ForEach(l) { Wiersz(x: $0, szybkosc: p.szybkosc, usun: { doUsuniecia = [$0] }) }
                }
            }
            .padding(28).frame(maxWidth: 980).frame(maxWidth: .infinity)
        }
        .font(.system(size: 14)).background(Color.tlo)
        .onAppear { p.sprzataj() }
        .confirmationDialog(doUsuniecia.count == 1 ? "Usunąć „\(doUsuniecia[0].nazwa)” z tego Maca?" : "Usunąć \(odmiana(doUsuniecia.count, "plik", "pliki", "plików")) z tego Maca?",
                            isPresented: Binding(get: { !doUsuniecia.isEmpty }, set: { if !$0 { doUsuniecia = [] } })) {
            Button("Usuń", role: .destructive) { p.usun(doUsuniecia.map(\.id)) }
            Button("Anuluj", role: .cancel) {}
        } message: { Text("Oryginał na komputerze zostaje.") }
    }
}

struct Wiersz: View {
    let x: Pozycja, szybkosc: Double
    let usun: (Pozycja) -> Void
    @State private var kadr: NSImage?

    private var opis: String {
        switch x.stan {
        case .gotowe:
            let min = Int((x.dur - x.pos) / 60)
            return [rozmiar(x.rozmiar), x.pos > 5 ? "zostało \(max(1, min)) min" : x.obejrzane ? "obejrzane" : ""].filter { !$0.isEmpty }.joined(separator: " · ")
        case .pobiera:
            let s = szybkosc > 1000 ? Double(x.rozmiar - x.bajty) / szybkosc : 0
            let zostalo = s <= 0 ? "" : s < 90 ? "ok. minuty" : s < 5400 ? "ok. \(Int((s / 60).rounded())) min" : "ok. \(Int((s / 3600).rounded())) godz."
            return ["\(rozmiar(x.bajty)) z \(rozmiar(x.rozmiar))", szybkosc > 1000 ? rozmiar(Int64(szybkosc)) + "/s" : "", zostalo].filter { !$0.isEmpty }.joined(separator: " · ")
        case .pauza: return "Wstrzymane na \(x.procent)%"
        default: return x.opis.isEmpty ? "W kolejce" : x.opis
        }
    }

    var body: some View {
        HStack(spacing: 14) {
            ZStack {
                Color.white.opacity(0.06)
                if let kadr { Image(nsImage: kadr).resizable().aspectRatio(contentMode: .fill) }
                else { Image(systemName: x.stan == .gotowe ? "film" : "arrow.down.circle").font(.system(size: 20)).foregroundStyle(Color.slaby) }
                if x.stan == .gotowe, x.pos > 5, x.dur > 0 {
                    GeometryReader { g in Color.akcent.frame(width: g.size.width * x.pos / x.dur, height: 4).frame(maxHeight: .infinity, alignment: .bottom) }
                }
            }
            .frame(width: 128, height: 72).clipShape(RoundedRectangle(cornerRadius: 8)).accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 6) {
                Text(x.nazwa).font(.system(size: 15, weight: .medium)).lineLimit(2)
                if x.stan == .pobiera || (x.bajty > 0 && x.stan != .gotowe) { ProgressView(value: Double(min(x.bajty, x.rozmiar)), total: Double(max(x.rozmiar, 1))).tint(.jasnyAkcent) }
                Text(opis).font(.system(size: 13)).monospacedDigit().foregroundStyle(x.stan == .blad ? Color.zly : .slaby).fixedSize(horizontal: false, vertical: true)
            }
            Spacer(minLength: 8)
            switch x.stan {
            case .gotowe: Button(x.pos > 5 ? "Wznów" : "Oglądaj") { Odtwarzacz.wspolny.graj(x) }.buttonStyle(Glowny())
            case .pauza: Button("Wznów pobieranie") { Pobrane.wspolne.wznow(x.id) }.buttonStyle(Glowny(slaby: true))
            case .blad: Button("Spróbuj jeszcze raz") { Pobrane.wspolne.wznow(x.id) }.buttonStyle(Glowny(slaby: true))
            default: Button("Wstrzymaj") { Pobrane.wspolne.wstrzymaj(x.id) }.buttonStyle(Glowny(slaby: true))
            }
            Menu {
                if x.stan == .gotowe {
                    Button("Pokaż w Finderze") { NSWorkspace.shared.activateFileViewerSelecting([x.adresPliku]) }
                    Button("Otwórz w innym programie") { NSWorkspace.shared.open(x.adresPliku) }
                }
                Button(x.stan == .gotowe ? "Usuń z tego Maca…" : "Anuluj pobieranie…") { usun(x) }
            } label: { Image(systemName: "ellipsis") }
            .menuStyle(.borderlessButton).menuIndicator(.hidden).frame(width: 28).accessibilityLabel("Więcej: \(x.nazwa)")
        }
        .padding(12).background(Color.karta, in: RoundedRectangle(cornerRadius: 14))
        .task(id: x.stan) { if x.stan == .gotowe, kadr == nil { kadr = await Kadry.kadr(x) } }
    }
}
