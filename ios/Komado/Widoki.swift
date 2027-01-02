// Ekrany: „Na iPadzie” (pobrane), „Z komputera” (biblioteka) i łączenie z komputerem.
import SwiftUI
import UniformTypeIdentifiers

struct Glowny: ButtonStyle {
    var slaby = false
    @Environment(\.isEnabled) private var wlaczony
    func makeBody(configuration c: Configuration) -> some View {
        c.label.font(.system(size: 16, weight: slaby ? .regular : .semibold)).foregroundStyle(.white).lineLimit(1)
            .padding(.horizontal, 18).frame(minHeight: 46)
            .background(slaby ? Color.white.opacity(0.1) : .akcent, in: RoundedRectangle(cornerRadius: 12))
            .opacity(!wlaczony ? 0.45 : c.isPressed ? 0.75 : 1)
            .contentShape(Rectangle())
    }
}

final class Stan: ObservableObject {
    static let wspolny = Stan()
    enum Karta: Hashable { case pobrane, komputer }
    @Published var karta = Karta.pobrane
    @Published var adres = Adres.zapisany
    @Published var tytul: [Tytul] = []          // otwarta strona w „Z komputera”
    @Published var komunikat: String?

    func polacz(_ u: URL?) { Adres.zapisany = u; adres = Adres.zapisany; tytul = []; Pobrane.wspolne.teraz() }

    @MainActor func otworz(_ u: [URL]) async {
        do { if let p = try await Pobrane.wspolne.dolacz(u), u.count == 1 { Gracz.wspolny.graj(p) } } catch { komunikat = error.localizedDescription }
    }
}

struct Calosc: View {
    @ObservedObject var s = Stan.wspolny
    @ObservedObject var g = Gracz.wspolny

    var body: some View {
        ZStack {
            TabView(selection: $s.karta) {
                WidokPobranych().tabItem { Label("Na iPadzie", systemImage: "ipad") }.tag(Stan.Karta.pobrane)
                WidokKomputera().tabItem { Label("Z komputera", systemImage: "desktopcomputer") }.tag(Stan.Karta.komputer)
            }
            if g.pozycja != nil { WidokGracza().transition(.opacity) }
        }
        .tint(.jasnyAkcent).preferredColorScheme(.dark)
        .alert(s.komunikat ?? g.blad ?? "", isPresented: Binding(get: { s.komunikat != nil || g.blad != nil }, set: { if !$0 { s.komunikat = nil; if g.blad != nil { g.blad = nil; g.zamknij() } } })) { Button("OK") {} }
    }
}

// ---------- pobrane ----------
struct WidokPobranych: View {
    @ObservedObject var p = Pobrane.wspolne
    @ObservedObject var a = Aktualizacja.wspolna
    @ObservedObject var s = Stan.wspolny
    @State private var doUsuniecia: [Pozycja] = []
    @State private var wybieram = false

    private var grupy: [(String, [Pozycja])] {
        var kolejnosc: [String] = [], g: [String: [Pozycja]] = [:]
        for x in p.lista.reversed() {
            let k = x.grupa.isEmpty ? x.id : x.grupa
            if g[k] == nil { kolejnosc.append(k) }
            g[k, default: []].append(x)
        }
        return kolejnosc.map { k in (g[k]![0].grupa, g[k]!.sorted { $0.nazwa.localizedStandardCompare($1.nazwa) == .orderedAscending }) }
    }

    /// Ostatnio przerwany film albo odcinek po ostatnio skończonym
    private var ogladajDalej: Pozycja? {
        guard let o = p.lista.filter({ $0.stan == .gotowe && $0.kiedy > 0 }).max(by: { $0.kiedy < $1.kiedy }) else { return nil }
        return o.pos > 5 ? o : p.nastepny(po: o.id)
    }

    var body: some View {
        let gotowe = p.lista.filter { $0.stan == .gotowe }, obejrzane = gotowe.filter { $0.obejrzane && $0.pos < 5 }
        ScrollView {
            LazyVStack(alignment: .leading, spacing: 12) {
                HStack(spacing: 10) {
                    VStack(alignment: .leading, spacing: 4) {
                        Text("Na iPadzie").font(.largeTitle.weight(.semibold))
                        if !gotowe.isEmpty {
                            Text("\(odmiana(gotowe.count, "plik", "pliki", "plików")), \(rozmiar(gotowe.reduce(0) { $0 + $1.rozmiar }))").foregroundStyle(Color.slaby)
                        }
                    }
                    Spacer()
                    Menu {
                        Button { wybieram = true } label: { Label("Dodaj z aplikacji Pliki", systemImage: "folder") }
                        if !obejrzane.isEmpty { Button(role: .destructive) { doUsuniecia = obejrzane } label: { Label("Usuń obejrzane (\(obejrzane.count))", systemImage: "trash") } }
                    } label: { Image(systemName: "ellipsis").font(.system(size: 18, weight: .semibold)).frame(width: 46, height: 46).background(Color.white.opacity(0.1), in: Circle()) }
                    .accessibilityLabel("Więcej")
                }
                .padding(.bottom, 8)
                if let n = a.nowa { ogloszenie("Jest nowa wersja \(n.name)", "Otwórz link na komputerze i wgraj plik w Sideloadly na obecną aplikację. Pobrane filmy zostaną.") { ShareLink("Link do pliku", item: Aktualizacja.plik).buttonStyle(Glowny()) } }
                if let w = Aktualizacja.waznosc, w.timeIntervalSinceNow < 2 * 86400 {
                    ogloszenie("Odnów Komado w Sideloadly", "Aplikacja działa do \(w.formatted(.dateTime.weekday(.wide).hour().minute().locale(Locale(identifier: "pl")))). Potem nie otworzy się, dopóki jej nie odnowisz. Filmy zostaną.") { EmptyView() }
                }
                if let b = p.blad, p.lista.contains(where: { $0.stan == .czeka }) { Text(b).foregroundStyle(Color.zly).fixedSize(horizontal: false, vertical: true) }
                if let d = ogladajDalej {
                    Button { Gracz.wspolny.graj(d) } label: {
                        HStack(spacing: 14) {
                            Image(systemName: "play.fill").font(.system(size: 24))
                            VStack(alignment: .leading, spacing: 3) {
                                Text(d.pos > 5 ? "Oglądaj dalej" : "Następny odcinek").font(.system(size: 14)).opacity(0.85)
                                Text(d.nazwa).font(.system(size: 19, weight: .semibold)).lineLimit(2).multilineTextAlignment(.leading)
                            }
                            Spacer()
                            if d.pos > 5 { Text("zostało \(max(1, Int((d.dur - d.pos) / 60))) min").font(.system(size: 15)).opacity(0.85) }
                        }
                        .foregroundStyle(.white).padding(20).background(Color.akcent, in: RoundedRectangle(cornerRadius: 18))
                    }
                    .buttonStyle(.plain)
                }
                if p.lista.isEmpty {
                    Text("Nic tu jeszcze nie ma").font(.title3.weight(.medium)).padding(.top, 40)
                    Text("Wybierz film albo odcinki w zakładce „Z komputera”. Możesz też dodać plik wideo z iPada.").foregroundStyle(Color.slaby).fixedSize(horizontal: false, vertical: true)
                    HStack {
                        Button("Z komputera") { s.karta = .komputer }.buttonStyle(Glowny())
                        Button("Dodaj plik") { wybieram = true }.buttonStyle(Glowny(slaby: true))
                    }
                }
                ForEach(grupy, id: \.1.first!.id) { nazwa, l in
                    if !nazwa.isEmpty {
                        HStack {
                            Text(nazwa).font(.title3.weight(.semibold))
                            Spacer()
                            Button("Usuń wszystkie") { doUsuniecia = l }.foregroundStyle(Color.slaby).frame(minHeight: 44)
                        }
                        .padding(.top, 14)
                    }
                    ForEach(l) { Wiersz(x: $0, szybkosc: p.aktywny == $0.id ? p.szybkosc : 0, plynie: p.aktywny == $0.id, usun: { doUsuniecia = [$0] }) }
                }
            }
            .padding(24).frame(maxWidth: 980).frame(maxWidth: .infinity)
        }
        .background(Color.tlo)
        .onAppear { p.sprzataj() }
        .fileImporter(isPresented: $wybieram, allowedContentTypes: [.item], allowsMultipleSelection: true) { w in
            if case .success(let u) = w, !u.isEmpty { Task { await s.otworz(u) } }
        }
        .alert(doUsuniecia.count == 1 ? "Usunąć „\(doUsuniecia[0].nazwa)” z iPada?" : "Usunąć \(odmiana(doUsuniecia.count, "plik", "pliki", "plików")) z iPada?",
               isPresented: Binding(get: { !doUsuniecia.isEmpty }, set: { if !$0 { doUsuniecia = [] } })) {
            Button("Usuń", role: .destructive) { p.usun(doUsuniecia.map(\.id)) }
            Button("Anuluj", role: .cancel) {}
        } message: { Text(doUsuniecia.contains(where: \.wlasny) ? "Pliki dodane z iPada znikną z folderu Komado." : "Oryginał na komputerze zostaje.") }
    }

    private func ogloszenie(_ t: String, _ opis: String, @ViewBuilder _ przycisk: () -> some View) -> some View {
        HStack(spacing: 14) {
            VStack(alignment: .leading, spacing: 4) {
                Text(t).font(.system(size: 17, weight: .semibold))
                Text(opis).font(.system(size: 15)).foregroundStyle(Color.slaby).fixedSize(horizontal: false, vertical: true)
            }
            Spacer(minLength: 0)
            przycisk()
        }
        .padding(16).background(Color.karta, in: RoundedRectangle(cornerRadius: 16))
    }
}

struct Plakat: View {
    let adres: String, szer: CGFloat
    var body: some View {
        AsyncImage(url: Siec.plakat(adres)) { i in i.resizable().aspectRatio(contentMode: .fill) } placeholder: {
            ZStack { Color.white.opacity(0.06); Image(systemName: "film").foregroundStyle(Color.slaby) }
        }
        .frame(width: szer, height: szer * 1.5).clipShape(RoundedRectangle(cornerRadius: 10)).accessibilityHidden(true)
    }
}

struct Wiersz: View {
    let x: Pozycja, szybkosc: Double, plynie: Bool
    let usun: (Pozycja) -> Void

    private var opis: String {
        switch x.stan {
        case .gotowe:
            return [rozmiar(x.rozmiar), x.pos > 5 ? "zostało \(max(1, Int((x.dur - x.pos) / 60))) min" : x.obejrzane ? "obejrzane" : ""].filter { !$0.isEmpty }.joined(separator: " · ")
        case .zlecone where plynie || x.bajty > 0:
            let s = szybkosc > 1000 ? Double(x.rozmiar - x.bajty) / szybkosc : 0
            let zostalo = s <= 0 ? "" : s < 90 ? "ok. minuty" : s < 5400 ? "ok. \(Int((s / 60).rounded())) min" : "ok. \(Int((s / 3600).rounded())) godz."
            return ["\(rozmiar(x.bajty)) z \(rozmiar(x.rozmiar))", szybkosc > 1000 ? rozmiar(Int64(szybkosc)) + "/s" : "", zostalo].filter { !$0.isEmpty }.joined(separator: " · ")
        case .pauza: return "Wstrzymane"
        default: return x.opis.isEmpty ? "W kolejce" : x.opis
        }
    }

    var body: some View {
        HStack(spacing: 14) {
            Button { if x.stan == .gotowe { Gracz.wspolny.graj(x) } } label: {
                HStack(spacing: 14) {
                    Image(systemName: x.stan == .gotowe ? (x.obejrzane && x.pos < 5 ? "checkmark" : "play.fill") : x.stan == .blad ? "exclamationmark" : "arrow.down")
                        .font(.system(size: 18, weight: .semibold)).frame(width: 50, height: 50)
                        .background(x.stan == .gotowe && !(x.obejrzane && x.pos < 5) ? Color.akcent : .white.opacity(0.08), in: Circle()).foregroundStyle(.white)
                    VStack(alignment: .leading, spacing: 6) {
                        Text(x.nazwa).font(.system(size: 17, weight: .medium)).lineLimit(2).multilineTextAlignment(.leading)
                        if x.stan == .gotowe, x.pos > 5, x.dur > 0 { ProgressView(value: min(1, x.pos / x.dur)).tint(.jasnyAkcent) }
                        if x.stan != .gotowe, x.bajty > 0, x.rozmiar > 0 { ProgressView(value: min(1, Double(x.bajty) / Double(x.rozmiar))).tint(.jasnyAkcent) }
                        Text(opis).font(.system(size: 14)).monospacedDigit().foregroundStyle(x.stan == .blad ? Color.zly : .slaby).multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true)
                    }
                    Spacer(minLength: 8)
                }
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            switch x.stan {
            case .gotowe: EmptyView()
            case .pauza: Button("Wznów") { Pobrane.wspolne.wznow(x.id) }.buttonStyle(Glowny(slaby: true))
            case .blad: Button("Ponów") { Pobrane.wspolne.wznow(x.id) }.buttonStyle(Glowny(slaby: true))
            default: Button("Wstrzymaj") { Pobrane.wspolne.wstrzymaj(x.id) }.buttonStyle(Glowny(slaby: true))
            }
            Button { usun(x) } label: { Image(systemName: x.stan == .gotowe ? "trash" : "xmark").font(.system(size: 17)).frame(width: 46, height: 46).contentShape(Rectangle()) }
                .buttonStyle(.plain).foregroundStyle(Color.slaby).accessibilityLabel("Usuń: \(x.nazwa)")
        }
        .padding(12).background(Color.karta, in: RoundedRectangle(cornerRadius: 16))
    }
}

// ---------- z komputera ----------
struct WidokKomputera: View {
    @ObservedObject var s = Stan.wspolny

    var body: some View {
        if s.adres == nil { WidokLaczenia() } else {
            NavigationStack(path: $s.tytul) {
                WidokBiblioteki().navigationDestination(for: Tytul.self) { WidokTytulu(t: $0) }
            }
        }
    }
}

struct WidokLaczenia: View {
    @State private var adres = ""
    @State private var blad = ""
    @State private var lacze = false

    private func polacz(_ t: String) {
        adres = t.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let u = Adres.popraw(adres) else { blad = "To nie wygląda na adres. Skopiuj go z „Dostęp zdalny” na komputerze."; return }
        blad = ""
        lacze = true
        Task { @MainActor in
            do { try await Siec.sprawdz(u); Stan.wspolny.polacz(u) } catch { blad = error.localizedDescription }
            lacze = false
        }
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                Text("Połącz z komputerem").font(.largeTitle.weight(.semibold))
                Text("Stąd pobierzesz filmy i odcinki ze swojej biblioteki.").foregroundStyle(Color.slaby)
                VStack(alignment: .leading, spacing: 10) {
                    Text("1. Na komputerze włącz w Komado „Dostęp zdalny” (Ustawienia).")
                    Text("2. Na iPadzie zainstaluj Tailscale i zaloguj się na to samo konto.")
                    Text("3. Wpisz albo wklej adres, który pokazuje „Dostęp zdalny”. To ten sam, który otwierasz w przeglądarce na iPadzie.")
                }
                .fixedSize(horizontal: false, vertical: true)
                TextField("https://komputer.nazwa.ts.net", text: $adres).textContentType(.URL).keyboardType(.URL).textInputAutocapitalization(.never).autocorrectionDisabled()
                    .submitLabel(.go).onSubmit { polacz(adres) }
                    .padding(14).background(Color.karta, in: RoundedRectangle(cornerRadius: 12))
                HStack(spacing: 12) {
                    Button(lacze ? "Łączę…" : "Połącz") { polacz(adres) }.buttonStyle(Glowny()).disabled(adres.isEmpty || lacze)
                    PasteButton(payloadType: String.self) { l in if let t = l.first { DispatchQueue.main.async { polacz(t) } } }.buttonBorderShape(.capsule).tint(.akcent)
                    Link("Pobierz Tailscale", destination: URL(string: "https://apps.apple.com/app/tailscale/id1470499037")!).buttonStyle(Glowny(slaby: true))
                }
                if !blad.isEmpty { Text(blad).foregroundStyle(Color.zly).fixedSize(horizontal: false, vertical: true) }
            }
            .font(.system(size: 17)).frame(maxWidth: 620).padding(32).frame(maxWidth: .infinity)
        }
        .background(Color.tlo)
    }
}

struct WidokBiblioteki: View {
    enum Rodzaj: String, CaseIterable { case wszystko = "Wszystko", seriale = "Seriale", filmy = "Filmy", anime = "Anime" }
    @State private var tytuly: [Tytul] = []
    @State private var blad = ""
    @State private var laduje = true
    @State private var szukane = ""
    @State private var rodzaj = Rodzaj.wszystko

    private var widoczne: [Tytul] {
        tytuly.filter { t in
            (szukane.isEmpty || t.name.localizedStandardContains(szukane)) &&
            (rodzaj == .wszystko || (rodzaj == .anime ? t.anime : !t.anime && t.kind == (rodzaj == .filmy ? "movie" : "series")))
        }
    }

    @MainActor private func wczytaj() async {
        do {
            tytuly = try await Siec.odczytaj(Biblioteka.self, "biblioteka").items.sorted { $0.added > $1.added }
            blad = ""
        } catch is CancellationError {} catch { blad = error.localizedDescription }
        laduje = false
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                Picker("Rodzaj", selection: $rodzaj) { ForEach(Rodzaj.allCases, id: \.self) { Text($0.rawValue) } }.pickerStyle(.segmented).frame(maxWidth: 480)
                if !blad.isEmpty {
                    Text(blad).foregroundStyle(Color.zly).fixedSize(horizontal: false, vertical: true)
                    Button("Spróbuj jeszcze raz") { laduje = true; blad = ""; Task { await wczytaj() } }.buttonStyle(Glowny(slaby: true))
                }
                if laduje && tytuly.isEmpty { ProgressView().frame(maxWidth: .infinity).padding(60) }
                else if widoczne.isEmpty && blad.isEmpty { Text(tytuly.isEmpty ? "Biblioteka na komputerze jest pusta." : "Nic nie pasuje.").foregroundStyle(Color.slaby) }
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 140), spacing: 18, alignment: .top)], spacing: 22) {
                    ForEach(widoczne) { t in
                        NavigationLink(value: t) {
                            VStack(alignment: .leading, spacing: 7) {
                                Plakat(adres: t.poster, szer: 140)
                                Text(t.name).font(.system(size: 15, weight: .medium)).lineLimit(2).multilineTextAlignment(.leading)
                                Text(t.kind == "series" ? odmiana(t.have, "odcinek", "odcinki", "odcinków") : t.year).font(.system(size: 13)).foregroundStyle(Color.slaby)
                            }
                            .frame(width: 140, alignment: .leading).foregroundStyle(.white)
                        }
                        .buttonStyle(.plain)
                    }
                }
            }
            .padding(24)
        }
        .background(Color.tlo).navigationTitle("Z komputera")
        .searchable(text: $szukane, prompt: "Szukaj w bibliotece")
        .refreshable { await wczytaj() }
        .task { await wczytaj() }
        .toolbar { Menu { Button("Inny komputer", role: .destructive) { Stan.wspolny.polacz(nil) } } label: { Image(systemName: "ellipsis.circle") }.accessibilityLabel("Więcej") }
    }
}

struct WidokTytulu: View {
    let t: Tytul
    @ObservedObject var p = Pobrane.wspolne
    @State private var s: Szczegoly?
    @State private var blad = ""
    @State private var pracuje = false
    @AppStorage("jakosc") private var jakosc = 0

    private var sezony: [(Int, [Szczegoly.Plik])] {
        var g: [Int: [Szczegoly.Plik]] = [:]
        for f in s?.files ?? [] { g[f.season ?? 0, default: []].append(f) }
        let numery: [Int] = g.keys.sorted { a, b in a != 0 && (b == 0 || a < b) }       // odcinki specjalne na końcu
        return numery.map { ($0, g[$0] ?? []) }
    }

    /// Po jednym pliku na odcinek, bez tych, które już tu są albo płyną
    private func brak(_ l: [Szczegoly.Plik]) -> [Szczegoly.Plik] {
        var byly = Set(l.filter { p.naLiscie($0.path) != nil }.map { $0.episode ?? -1 })
        return l.filter { f in f.there && (f.episode == nil ? p.naLiscie(f.path) == nil : byly.insert(f.episode!).inserted) }
    }

    private func pobierz(_ l: [Szczegoly.Plik]) {
        pracuje = true
        Task { @MainActor in
            do { try await p.zamow(l.map(\.path), jakosc: jakosc, plakat: t.poster); blad = "" } catch { blad = error.localizedDescription }
            pracuje = false
        }
    }

    var body: some View {
        ScrollView {
            LazyVStack(alignment: .leading, spacing: 12) {
                HStack(alignment: .top, spacing: 22) {
                    Plakat(adres: t.poster, szer: 150)
                    VStack(alignment: .leading, spacing: 12) {
                        Text(t.name).font(.largeTitle.weight(.semibold))
                        if let o = s?.description, !o.isEmpty { Text(o).foregroundStyle(Color.slaby).lineLimit(5) }
                        HStack(spacing: 8) {
                            Text("Jakość")
                            Picker("Jakość", selection: $jakosc) {
                                Text("oryginalna, najszybciej").tag(0)
                                Text("1080p").tag(1080)
                                Text("720p, mniejszy plik").tag(720)
                                Text("480p, najmniejszy plik").tag(480)
                            }
                            .frame(minHeight: 44)
                        }
                        if jakosc > 0 { Text("Komputer musi najpierw przeliczyć film. Zostaw Komado otwarte, aż zacznie się pobierać.").font(.system(size: 14)).foregroundStyle(Color.slaby).fixedSize(horizontal: false, vertical: true) }
                    }
                }
                .padding(.bottom, 10)
                if !blad.isEmpty { Text(blad).foregroundStyle(Color.zly).fixedSize(horizontal: false, vertical: true) }
                if s == nil && blad.isEmpty { ProgressView().frame(maxWidth: .infinity).padding(40) }
                ForEach(sezony, id: \.0) { nr, l in
                    if t.kind == "series" {
                        let nowe = brak(l), nieobejrzane = nowe.filter { !$0.watch.done }
                        HStack(spacing: 10) {
                            Text(nr == 0 ? "Odcinki specjalne" : "Sezon \(nr)").font(.title3.weight(.semibold))
                            Spacer()
                            if !nieobejrzane.isEmpty, nieobejrzane.count < nowe.count { Button("Nieobejrzane (\(nieobejrzane.count))") { pobierz(nieobejrzane) }.buttonStyle(Glowny(slaby: true)).disabled(pracuje) }
                            if nowe.count > 1 { Button("Pobierz wszystkie (\(nowe.count))") { pobierz(nowe) }.buttonStyle(Glowny()).disabled(pracuje) }
                        }
                        .padding(.top, 14)
                    }
                    ForEach(l) { wiersz($0) }
                }
            }
            .padding(24).frame(maxWidth: 980).frame(maxWidth: .infinity)
        }
        .background(Color.tlo).navigationTitle(t.name).navigationBarTitleDisplayMode(.inline)
        .task { do { s = try await Siec.odczytaj(Szczegoly.self, "biblioteka/pozycja", ["key": t.key]) } catch is CancellationError {} catch { blad = error.localizedDescription } }
    }

    private func wiersz(_ f: Szczegoly.Plik) -> some View {
        let x = p.naLiscie(f.path)
        let nazwa = f.episode.map { "\($0). " + ((f.title ?? "").isEmpty ? "Odcinek \($0)" : f.title!) } ?? f.name
        return HStack(spacing: 14) {
            VStack(alignment: .leading, spacing: 5) {
                Text(nazwa).font(.system(size: 17, weight: .medium)).lineLimit(2)
                Text([f.quality ?? "", rozmiar(f.size), f.watch.done ? "obejrzane" : "", f.subs?.isEmpty == true ? "bez napisów" : "", f.there ? "" : "dysk odłączony"].filter { !$0.isEmpty }.joined(separator: " · "))
                    .font(.system(size: 14)).foregroundStyle(Color.slaby)
            }
            Spacer()
            switch x?.stan {
            case .gotowe: Button("Oglądaj") { Gracz.wspolny.graj(x!) }.buttonStyle(Glowny(slaby: true))
            case .czeka, .zlecone:
                Text(x!.bajty > 0 && x!.rozmiar > 0 ? "\(Int(Double(x!.bajty) / Double(x!.rozmiar) * 100))%" : "W kolejce").monospacedDigit().foregroundStyle(Color.jasnyAkcent)
            case .pauza, .blad: Button("Wznów") { p.wznow(x!.id) }.buttonStyle(Glowny(slaby: true))
            case nil: Button { pobierz([f]) } label: { Label("Pobierz", systemImage: "arrow.down") }.buttonStyle(Glowny(slaby: true)).disabled(pracuje || !f.there)
            }
        }
        .padding(14).background(Color.karta, in: RoundedRectangle(cornerRadius: 16))
    }
}
