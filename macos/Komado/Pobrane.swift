// Lista plików na tym Macu i pobieranie: po jednym, z wznawianiem po zerwaniu, uśpieniu i ponownym uruchomieniu.
import AppKit
import Network
import UserNotifications

struct Pozycja: Codable, Identifiable, Equatable {
    enum Stan: String, Codable { case czeka, siec, pobiera, pauza, gotowe, blad }
    let id: String
    var path = "", nazwa = "", grupa = ""
    var rozmiar: Int64 = 0          // 0 = komputer jeszcze przygotowuje plik
    var bajty: Int64 = 0
    var stan = Stan.czeka
    var plik = ""                   // względem Stale.filmy
    var opis = ""
    var tag: String?                // zmienia się razem z plikiem na komputerze
    var koncowka: String?
    var oryginal: Bool?, dzwiek: Int?, napisy: Int?, karta: Bool?       // karta: obraz musi rysować karta graficzna
    // oglądanie
    var pos = 0.0, dur = 0.0, obejrzane = false, kiedy = 0.0, wyslane = true

    var procent: Int { rozmiar > 0 ? Int(Double(bajty) / Double(rozmiar) * 100) : 0 }
    var adresPliku: URL { Stale.filmy.appendingPathComponent(plik) }
    var wToku: Bool { [.czeka, .siec, .pobiera].contains(stan) }
}

/// Jedno trwające pobieranie. Po starcie używa go tylko kolejka sesji.
private final class Zadanie {
    let id: String, uchwyt: FileHandle
    var bajty: Int64, calosc: Int64, blad: Blad?, pokazane = Date.distantPast
    var praca: URLSessionDataTask?
    init(id: String, uchwyt: FileHandle, bajty: Int64, calosc: Int64) {
        self.id = id; self.uchwyt = uchwyt; self.bajty = bajty; self.calosc = calosc
    }
}

final class Pobrane: NSObject, ObservableObject, URLSessionDataDelegate {
    static let wspolne = Pobrane()

    @Published private(set) var lista: [Pozycja] = []
    @Published private(set) var szybkosc = 0.0            // bajty na sekundę
    @Published private(set) var polaczony = false

    private let spis = Stale.dane.appendingPathComponent("pobrane.json")
    private let czesci = Stale.filmy.appendingPathComponent(".pobieranie", isDirectory: true)
    private var zadanie: Zadanie?
    private var pytam = false, ostatniePytanie = Date.distantPast
    private var proby = 0, nastepnaProba = Date.distantPast
    private var probka = (kiedy: Date(), bajty: Int64(0))
    private var czuwanie: NSObjectProtocol?
    private var zegar: Timer?
    private let droga = NWPathMonitor()
    private lazy var sesja: URLSession = {
        let c = URLSessionConfiguration.ephemeral
        c.timeoutIntervalForRequest = 45        // tyle ciszy oznacza zerwane połączenie
        c.timeoutIntervalForResource = 7 * 86400
        let kolejka = OperationQueue()
        kolejka.maxConcurrentOperationCount = 1
        return URLSession(configuration: c, delegate: self, delegateQueue: kolejka)
    }()

    static func dobreId(_ s: String) -> Bool { s.range(of: "^[A-Za-z0-9_-]{10,64}$", options: .regularExpression) != nil }

    func uruchom() {
        for f in [Stale.dane, Stale.filmy, czesci] { try? FileManager.default.createDirectory(at: f, withIntermediateDirectories: true) }
        if let d = try? Data(contentsOf: spis), let l = try? JSONDecoder().decode([Pozycja].self, from: d) {
            lista = l.filter { Self.dobreId($0.id) }
        }
        for i in lista.indices {
            if lista[i].stan == .pobiera { lista[i].stan = .siec }
            if lista[i].stan != .gotowe { lista[i].bajty = naDysku(czesc(lista[i].id)) }
        }
        sprzataj()
        zegar = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] _ in self?.tyk() }
        NSWorkspace.shared.notificationCenter.addObserver(self, selector: #selector(teraz), name: NSWorkspace.didWakeNotification, object: nil)
        droga.pathUpdateHandler = { [weak self] p in if p.status == .satisfied { self?.teraz() } }
        droga.start(queue: .main)
    }

    // ---------- lista ----------
    func dodaj(_ idy: [String]) {
        for id in idy where Self.dobreId(id) {
            if let i = indeks(id) {
                if lista[i].stan == .blad || lista[i].stan == .pauza { lista[i].stan = .czeka; lista[i].opis = "" }
            } else {
                lista.append(Pozycja(id: id, nazwa: "Nowy plik"))
            }
        }
        zapisz()
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { _, _ in }
        teraz()
    }

    func wstrzymaj(_ id: String) {
        guard let i = indeks(id), lista[i].wToku else { return }
        lista[i].stan = .pauza
        lista[i].opis = ""
        przerwij(id)
        zapisz()
    }

    func wznow(_ id: String) {
        guard let i = indeks(id), lista[i].stan == .pauza || lista[i].stan == .blad else { return }
        lista[i].stan = .czeka
        lista[i].opis = ""
        zapisz()
        teraz()
    }

    func usun(_ idy: [String]) {
        for id in idy {
            guard let i = indeks(id) else { continue }
            let p = lista.remove(at: i)
            przerwij(id)
            try? FileManager.default.removeItem(at: czesc(id))
            if !p.plik.isEmpty {
                try? FileManager.default.removeItem(at: p.adresPliku)
                usunPusty(p.adresPliku.deletingLastPathComponent())
            }
            Kadry.usun(id)
        }
        zapisz()
        rusz()
    }

    /// Pliki usunięte w Finderze znikają z listy.
    func sprzataj() {
        let przed = lista.count
        lista.removeAll { $0.stan == .gotowe && !FileManager.default.fileExists(atPath: $0.adresPliku.path) }
        if lista.count != przed { zapisz() }
    }

    private func usunPusty(_ f: URL) {
        guard f.standardizedFileURL != Stale.filmy.standardizedFileURL else { return }
        let w = (try? FileManager.default.contentsOfDirectory(atPath: f.path)) ?? ["?"]
        if w.allSatisfy({ $0 == ".DS_Store" }) { try? FileManager.default.removeItem(at: f) }
    }

    private func indeks(_ id: String) -> Int? { lista.firstIndex { $0.id == id } }
    private func czesc(_ id: String) -> URL { czesci.appendingPathComponent(id + ".part") }
    private func naDysku(_ u: URL) -> Int64 { ((try? FileManager.default.attributesOfItem(atPath: u.path))?[.size] as? NSNumber)?.int64Value ?? 0 }

    private func zapisz() {
        do { try JSONEncoder().encode(lista).write(to: spis, options: .atomic) } catch { NSLog("Komado: nie zapisano listy: %@", "\(error)") }
    }

    // ---------- rozmowa z komputerem ----------
    @objc func teraz() {
        nastepnaProba = .distantPast
        ostatniePytanie = .distantPast
        tyk()
    }

    private func tyk() {
        let co = lista.contains { $0.stan == .czeka || $0.stan == .siec } ? 3.0 : 60
        if !pytam, Date().timeIntervalSince(ostatniePytanie) > co { zapytaj() }
        if zadanie != nil {
            let i = zadanie.flatMap { indeks($0.id) }, b = i.map { lista[$0].bajty } ?? 0, t = Date().timeIntervalSince(probka.kiedy)
            if t >= 2 {
                szybkosc = max(0, Double(b - probka.bajty) / t)
                probka = (Date(), b)
            }
        }
        rusz()
    }

    private func zapytaj() {
        // odtwarzacz pobieramy z wyprzedzeniem, żeby film dało się obejrzeć już bez internetu
        Task { await Silnik.wspolny.przygotuj() }
        guard let adres = Adres.zapisany else { return }
        pytam = true
        ostatniePytanie = Date()
        Task { @MainActor in
            defer { pytam = false }
            do {
                let l = try await Siec.lista(adres)
                polaczony = true
                przyjmij(l)
                await wyslijMiejsca(adres)
            } catch {
                polaczony = false
                for i in lista.indices where lista[i].stan == .czeka || lista[i].stan == .siec { lista[i].opis = "Czekam na połączenie z komputerem" }
            }
            rusz()
        }
    }

    private func przyjmij(_ l: [PlikNaKomputerze]) {
        let stare = lista
        for i in lista.indices {
            guard let x = l.first(where: { $0.id == lista[i].id }) else {
                if lista[i].stan == .czeka || lista[i].stan == .siec {
                    zle(i, "Tego pliku nie ma już na komputerze. Przygotuj go jeszcze raz.")
                    try? FileManager.default.removeItem(at: czesc(lista[i].id))
                }
                continue
            }
            lista[i].path = x.path
            if lista[i].stan != .gotowe { lista[i].nazwa = x.name; lista[i].grupa = x.group }
            if let w = x.watch, Date().timeIntervalSince1970 - w.ago > lista[i].kiedy + 2 {      // nowsze miejsce z innego urządzenia
                lista[i].pos = w.pos; lista[i].dur = w.dur; lista[i].obejrzane = w.done
                lista[i].kiedy = Date().timeIntervalSince1970 - w.ago; lista[i].wyslane = true
            }
            guard lista[i].stan == .czeka || lista[i].stan == .siec else { continue }
            switch x.state {
            case "gotowe":
                lista[i].rozmiar = x.size
                if lista[i].tag != nil, lista[i].tag != x.tag { odNowa(i) }
                lista[i].tag = x.tag
                lista[i].koncowka = x.ext
                lista[i].oryginal = x.orig
                lista[i].dzwiek = x.a
                lista[i].napisy = x.s
                lista[i].karta = x.gpu
                lista[i].opis = zadanie == nil ? "" : "W kolejce"
            case "blad": zle(i, x.error.isEmpty ? "Komputer nie przygotował tego pliku." : x.error)
            case "robi": lista[i].opis = "Komputer przygotowuje plik: \(Int(x.pct ?? 0))%"
            default: lista[i].opis = "Czeka, aż komputer go przygotuje"
            }
        }
        if lista != stare { zapisz() }
    }

    /// Plik na komputerze jest już inny, więc początek na tym Macu nie pasuje do reszty.
    private func odNowa(_ i: Int) {
        lista[i].bajty = 0
        try? FileManager.default.removeItem(at: czesc(lista[i].id))
    }

    private func zle(_ i: Int, _ tekst: String) {
        lista[i].stan = .blad
        lista[i].opis = tekst
    }

    // ---------- pobieranie ----------
    private func rusz() {
        guard zadanie == nil, Date() >= nastepnaProba, let adres = Adres.zapisany,
              let i = lista.firstIndex(where: { ($0.stan == .czeka || $0.stan == .siec) && $0.rozmiar > 0 }) else { return }
        let p = lista[i], gdzie = czesc(p.id)
        let u = adres.appendingPathComponent("offline").appendingPathComponent(p.id).appendingPathComponent("film.mp4")
        let fm = FileManager.default
        try? fm.createDirectory(at: czesci, withIntermediateDirectories: true)
        if !fm.fileExists(atPath: gdzie.path) { fm.createFile(atPath: gdzie.path, contents: nil) }
        var od = naDysku(gdzie)
        guard let h = try? FileHandle(forWritingTo: gdzie) else { zle(i, "Nie mogę zapisać pliku w folderze „Filmy”."); zapisz(); return }
        if od >= p.rozmiar { od = 0; try? h.truncate(atOffset: 0) }
        if let wolne = try? Stale.filmy.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey]).volumeAvailableCapacityForImportantUsage,
           wolne > 0, wolne < p.rozmiar - od + 500_000_000 {
            try? h.close()
            zle(i, "Za mało miejsca na tym Macu: potrzeba \(rozmiar(p.rozmiar - od)), a wolne jest \(rozmiar(wolne)).")
            zapisz()
            return
        }
        _ = try? h.seekToEnd()
        var r = URLRequest(url: u)
        r.setValue("identity", forHTTPHeaderField: "Accept-Encoding")
        if od > 0 {
            r.setValue("bytes=\(od)-", forHTTPHeaderField: "Range")
            r.setValue("\"\(p.tag.flatMap { $0.isEmpty ? nil : $0 } ?? p.id)\"", forHTTPHeaderField: "If-Range")
        }
        let z = Zadanie(id: p.id, uchwyt: h, bajty: od, calosc: p.rozmiar)
        let praca = sesja.dataTask(with: r)
        z.praca = praca
        zadanie = z
        lista[i].stan = .pobiera
        lista[i].bajty = od
        lista[i].opis = ""
        szybkosc = 0
        probka = (Date(), od)
        czuwanie = ProcessInfo.processInfo.beginActivity(options: [.idleSystemSleepDisabled, .suddenTerminationDisabled], reason: "Pobieranie filmu")
        zapisz()
        praca.resume()
    }

    private func przerwij(_ id: String) {
        if zadanie?.id == id { zadanie?.praca?.cancel() }
    }

    func urlSession(_ s: URLSession, dataTask: URLSessionDataTask, didReceive odp: URLResponse, completionHandler: @escaping (URLSession.ResponseDisposition) -> Void) {
        guard let z = moje(dataTask), let h = odp as? HTTPURLResponse else { return completionHandler(.cancel) }
        switch h.statusCode {
        case 206 where (h.value(forHTTPHeaderField: "Content-Range") ?? "").hasPrefix("bytes \(z.bajty)-"): break
        case 200 where h.mimeType?.hasPrefix("video/") == true:       // od początku
            do { try z.uchwyt.truncate(atOffset: 0); z.bajty = 0 } catch { z.blad = Blad("Nie mogę zapisać pliku.", kod: 1) }
        case 404: z.blad = Blad("Tego pliku nie ma już na komputerze. Przygotuj go jeszcze raz.", kod: 404)
        case 206, 416: z.blad = Blad("", kod: 416)
        case 403: z.blad = Blad("Komputer nie wpuszcza tego Maca. Sprawdź „Dostęp zdalny” i konto Tailscale.", kod: 0)
        default: z.blad = Blad("", kod: 0)
        }
        if z.blad == nil, h.expectedContentLength > 0 { z.calosc = z.bajty + h.expectedContentLength }
        completionHandler(z.blad == nil ? .allow : .cancel)
    }

    func urlSession(_ s: URLSession, dataTask: URLSessionDataTask, didReceive d: Data) {
        guard let z = moje(dataTask) else { return }
        do { try z.uchwyt.write(contentsOf: d) } catch {
            z.blad = Blad("Nie mogę zapisać pliku. Sprawdź wolne miejsce na tym Macu.", kod: 1)
            return dataTask.cancel()
        }
        z.bajty += Int64(d.count)
        if Date().timeIntervalSince(z.pokazane) > 0.5 {
            z.pokazane = Date()
            let (id, b) = (z.id, z.bajty)
            DispatchQueue.main.async { if let i = self.indeks(id), self.lista[i].stan == .pobiera { self.lista[i].bajty = b } }
        }
    }

    func urlSession(_ s: URLSession, task: URLSessionTask, didCompleteWithError e: Error?) {
        guard let z = moje(task) else { return }
        try? z.uchwyt.close()
        DispatchQueue.main.async { self.koniec(z, udane: e == nil && z.blad == nil && z.bajty == z.calosc) }
    }

    private func moje(_ t: URLSessionTask) -> Zadanie? {
        // zadanie ustawia główny wątek przed resume(), a zmienia dopiero po zakończeniu
        guard let z = zadanie, z.praca === t else { return nil }
        return z
    }

    private func koniec(_ z: Zadanie, udane: Bool) {
        zadanie = nil
        szybkosc = 0
        if let c = czuwanie { ProcessInfo.processInfo.endActivity(c); czuwanie = nil }
        defer { zapisz(); rusz() }
        guard let i = indeks(z.id) else {       // usunięte w trakcie
            try? FileManager.default.removeItem(at: czesc(z.id))
            return
        }
        if z.bajty > lista[i].bajty { proby = 0 }       // coś doszło, więc łącze żyje
        lista[i].bajty = z.bajty
        if udane {
            do {
                try przenies(i)
                lista[i].stan = .gotowe
                lista[i].opis = ""
                proby = 0
                powiadom(lista[i])
            } catch { zle(i, "Plik się pobrał, ale nie mogę go zapisać w folderze „Filmy”: \(error.localizedDescription)") }
            return
        }
        guard lista[i].stan == .pobiera else { return }     // wstrzymane przez człowieka
        switch z.blad?.kod {
        case 1:
            zle(i, z.blad!.tekst)
            return
        case 404:
            zle(i, z.blad!.tekst)
            lista[i].bajty = 0
            try? FileManager.default.removeItem(at: czesc(z.id))
            return
        case 416:
            lista[i].bajty = 0
            try? FileManager.default.removeItem(at: czesc(z.id))
        default: break
        }
        lista[i].stan = .siec
        lista[i].opis = z.blad.flatMap { $0.tekst.isEmpty ? nil : $0.tekst } ?? "Połączenie się zerwało. Dokończę, gdy wróci."
        proby += 1
        nastepnaProba = Date().addingTimeInterval(min(30, pow(2, Double(min(proby, 5)))))
    }

    private func przenies(_ i: Int) throws {
        let p = lista[i], fm = FileManager.default
        let folder = p.grupa.isEmpty ? Stale.filmy : Stale.filmy.appendingPathComponent(Self.nazwaPliku(p.grupa), isDirectory: true)
        try fm.createDirectory(at: folder, withIntermediateDirectories: true)
        let nazwa = Self.nazwaPliku(p.nazwa), k = Self.dobraKoncowka(p.koncowka)
        var cel = folder.appendingPathComponent(nazwa + k), nr = 2
        while fm.fileExists(atPath: cel.path) { cel = folder.appendingPathComponent("\(nazwa) (\(nr))\(k)"); nr += 1 }
        try fm.moveItem(at: czesc(p.id), to: cel)
        lista[i].plik = (p.grupa.isEmpty ? "" : folder.lastPathComponent + "/") + cel.lastPathComponent
    }

    static func dobraKoncowka(_ s: String?) -> String {
        guard let s, s.range(of: "^\\.[a-z0-9]{2,5}$", options: .regularExpression) != nil else { return ".mp4" }
        return s
    }

    static func nazwaPliku(_ s: String) -> String {
        var t = s.components(separatedBy: CharacterSet(charactersIn: "/\\:*?\"<>|").union(.controlCharacters)).joined(separator: " ")
        t = t.split(separator: " ").joined(separator: " ").trimmingCharacters(in: CharacterSet(charactersIn: ". "))
        while t.utf8.count > 200 { t.removeLast() }
        return t.isEmpty ? "Film" : t
    }

    private func powiadom(_ p: Pozycja) {
        // sezon daje jedno powiadomienie na końcu, a nie po każdym odcinku
        guard !lista.contains(where: { $0.wToku && !p.grupa.isEmpty && $0.grupa == p.grupa }) else { return }
        let ile = lista.filter { $0.stan == .gotowe && $0.grupa == p.grupa }.count
        let t = UNMutableNotificationContent()
        t.title = "Pobrane na tego Maca"
        t.body = p.grupa.isEmpty || ile < 2 ? p.nazwa : "\(p.grupa): \(odmiana(ile, "odcinek", "odcinki", "odcinków"))"
        UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: p.id, content: t, trigger: nil))
    }

    // ---------- oglądanie ----------
    func zapiszMiejsce(_ id: String, _ pos: Double, _ dur: Double, koniec: Bool) {
        guard let i = indeks(id), dur > 0, pos >= 0 else { return }
        let k = koniec || pos > dur * 0.93
        lista[i].pos = k ? 0 : pos
        lista[i].dur = dur
        lista[i].obejrzane = lista[i].obejrzane || k
        lista[i].kiedy = Date().timeIntervalSince1970
        lista[i].wyslane = false
        zapisz()
    }

    func nastepny(po id: String) -> Pozycja? {
        guard let p = lista.first(where: { $0.id == id }), !p.grupa.isEmpty else { return nil }
        return lista.filter { $0.stan == .gotowe && $0.grupa == p.grupa && $0.nazwa.localizedStandardCompare(p.nazwa) == .orderedDescending }
            .min { $0.nazwa.localizedStandardCompare($1.nazwa) == .orderedAscending }
    }

    @MainActor private func wyslijMiejsca(_ adres: URL) async {
        for p in lista where !p.wyslane && !p.path.isEmpty {
            let k = p.pos == 0 && p.obejrzane
            do {
                _ = try await Siec.zapytaj(adres, "odtwarzacz/pozycja", ["path": p.path, "pos": k ? p.dur : p.pos, "dur": p.dur, "end": k, "ago": max(0, Date().timeIntervalSince1970 - p.kiedy)])
            } catch let e as Blad where e.kod == 400 {
                // filmu nie ma już w bibliotece, więc nie ma czego zapisywać
            } catch { return }
            if let i = indeks(p.id), lista[i].kiedy == p.kiedy { lista[i].wyslane = true }
        }
        zapisz()
    }
}
