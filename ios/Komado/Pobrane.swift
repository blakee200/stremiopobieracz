// Lista plików na tym iPadzie i pobieranie. Pobiera system (sesja w tle), więc trwa też przy zablokowanym ekranie i zamkniętej aplikacji.
import SwiftUI
import UserNotifications

struct Pozycja: Codable, Identifiable, Equatable {
    /// czeka: na komputer albo na łącze, zlecone: pobiera system
    enum Stan: String, Codable { case czeka, zlecone, pauza, gotowe, blad }
    let id: String
    var path = "", nazwa = "", grupa = "", plakat = ""
    var rozmiar: Int64 = 0          // 0 = komputer jeszcze przygotowuje plik
    var bajty: Int64 = 0
    var stan = Stan.czeka
    var plik = ""                   // względem Stale.filmy, bo ścieżka aplikacji zmienia się po aktualizacji
    var opis = ""
    var tag = "", koncowka = ".mp4"
    var dzwiek: Int?, napisy: Int?
    var wlasny = false              // dołożony z aplikacji Pliki, a nie pobrany z komputera
    var opening: [Double]?, ending: [Double]?, segmenty = false        // segmenty: komputer skończył ich szukać
    // oglądanie
    var pos = 0.0, dur = 0.0, obejrzane = false, kiedy = 0.0, wyslane = true

    var adresPliku: URL { Stale.filmy.appendingPathComponent(plik) }
    var wToku: Bool { stan == .czeka || stan == .zlecone }
    var serial: String { grupa.range(of: ", (sezon \\d+|odcinki specjalne)$", options: .regularExpression).map { String(grupa[..<$0.lowerBound]) } ?? grupa }
}

final class Pobrane: NSObject, ObservableObject, URLSessionDownloadDelegate {
    static let wspolne = Pobrane()
    static let wideo: Set<String> = ["mkv", "mp4", "m4v", "avi", "mov", "webm", "ts", "m2ts", "wmv", "mpg", "mpeg", "flv", "ogm"]
    static let teksty: Set<String> = ["srt", "ass", "ssa", "vtt", "sub"]

    @Published private(set) var lista: [Pozycja] = []
    @Published private(set) var aktywny = ""             // ten plik właśnie płynie
    @Published private(set) var szybkosc = 0.0            // bajty na sekundę
    @Published private(set) var blad: String?            // ostatni kłopot z połączeniem
    var skonczylTlo: (() -> Void)?

    private let spis = Stale.dane.appendingPathComponent("pobrane.json")
    private let wznowienia = Stale.dane.appendingPathComponent("wznowienia", isDirectory: true)
    private var zadania: [String: URLSessionDownloadTask] = [:]
    private var odtworzone = false, pytam = false, ostatniePytanie = Date.distantPast, kolejSegmentu = 0
    private var proby: [String: Int] = [:], nieWczesniej: [String: Date] = [:]
    private var probka = (kiedy: Date(), bajty: Int64(0)), pokazane = Date.distantPast
    private var zegar: Timer?
    /// Gdyby systemowe pobieranie w tle odmówiło (np. przez podpis), plik płynie zwyczajnie, dopóki aplikacja jest otwarta.
    private lazy var zwykla: URLSession = {
        let c = URLSessionConfiguration.default
        c.httpMaximumConnectionsPerHost = 1
        c.timeoutIntervalForRequest = 60
        c.timeoutIntervalForResource = 7 * 86400
        return URLSession(configuration: c, delegate: self, delegateQueue: .main)
    }()
    private(set) var pobraneWTle = 0
    private var odmowy = 0          // ile razy z rzędu zawiodła sama usługa systemu, a nie łącze
    private lazy var sesja: URLSession = {
        let c = URLSessionConfiguration.background(withIdentifier: "pl.komado.ipad.pobieranie")
        c.isDiscretionary = false
        c.sessionSendsLaunchEvents = true
        c.httpMaximumConnectionsPerHost = 1     // odcinki po kolei, żeby pierwszy był gotowy jak najszybciej
        c.timeoutIntervalForResource = 7 * 86400
        return URLSession(configuration: c, delegate: self, delegateQueue: .main)
    }()

    func uruchom() {
        let fm = FileManager.default
        for f in [Stale.dane, wznowienia] { try? fm.createDirectory(at: f, withIntermediateDirectories: true) }
        // filmy da się pobrać drugi raz, więc nie zajmują miejsca w kopii iCloud
        var f = Stale.filmy, w = URLResourceValues()
        w.isExcludedFromBackup = true
        try? f.setResourceValues(w)
        if let d = try? Data(contentsOf: spis), let l = try? JSONDecoder().decode([Pozycja].self, from: d) { lista = l }
        sprzataj()
        sesja.getAllTasks { l in
            DispatchQueue.main.async {
                for t in l {
                    guard let id = t.taskDescription, let t = t as? URLSessionDownloadTask, self.indeks(id) != nil, self.zadania[id] == nil else { t.cancel(); continue }
                    self.zadania[id] = t
                }
                // system najpierw oddaje pliki dokończone, gdy aplikacja nie działała, a dopiero potem sprawdzamy, czego brakuje
                DispatchQueue.main.asyncAfter(deadline: .now() + 2) {
                    for i in self.lista.indices where self.lista[i].stan == .zlecone && self.zadania[self.lista[i].id] == nil { self.lista[i].stan = .czeka }
                    self.odtworzone = true
                    self.teraz()
                }
            }
        }
        zegar = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] _ in self?.tyk() }
    }

    // ---------- lista ----------
    /// Prosi komputer o przygotowanie plików i zapisuje je na liście. q = 0 to oryginał, który rusza od razu.
    @MainActor func zamow(_ sciezki: [String], jakosc q: Int, plakat: String) async throws {
        struct Odp: Decodable { let ids: [String] }
        var dane: [String: Any] = ["paths": sciezki, "q": q, "burn": false, "seg": true]
        if q == 0 { dane["orig"] = true }
        let d = try await Siec.zapytaj("offline", dane: dane)
        guard let ids = try? JSONDecoder().decode(Odp.self, from: d).ids, ids.count == sciezki.count else { throw Blad("Nie rozumiem odpowiedzi komputera. Zaktualizuj Komado na komputerze.") }
        for (id, s) in zip(ids, sciezki) {
            if let i = indeks(id) {
                if lista[i].stan == .blad || lista[i].stan == .pauza { wznow(id) }
            } else {
                lista.append(Pozycja(id: id, path: s, nazwa: Self.zNazwy(s), plakat: plakat))
            }
        }
        zapisz()
        #if !TESTY
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { _, _ in Aktualizacja.przypomnij() }
        #endif
        teraz()
    }

    private static func zNazwy(_ s: String) -> String {
        ((s.components(separatedBy: CharacterSet(charactersIn: "/\\")).last ?? s) as NSString).deletingPathExtension
    }

    func naLiscie(_ sciezka: String) -> Pozycja? { lista.last { $0.path == sciezka } }

    func wstrzymaj(_ id: String) {
        guard let i = indeks(id), lista[i].wToku else { return }
        lista[i].stan = .pauza
        lista[i].opis = ""
        zdejmij(id)
        zapisz()
    }

    func wznow(_ id: String) {
        guard let i = indeks(id), lista[i].stan == .pauza || lista[i].stan == .blad else { return }
        lista[i].stan = .czeka
        lista[i].opis = ""
        nieWczesniej[id] = nil
        zapisz()
        teraz()
    }

    private func zdejmij(_ id: String) {
        // to, co już doszło, zapisze didCompleteWithError
        zadania[id]?.cancel(byProducingResumeData: { _ in })
        zadania[id] = nil
        if aktywny == id { aktywny = ""; szybkosc = 0 }
    }

    func usun(_ idy: [String]) {
        for id in idy {
            guard let i = indeks(id) else { continue }
            let p = lista.remove(at: i)
            zdejmij(id)
            try? FileManager.default.removeItem(at: wznowienie(id))
            guard !p.plik.isEmpty else { continue }
            let fm = FileManager.default, stem = p.adresPliku.deletingPathExtension().lastPathComponent, folder = p.adresPliku.deletingLastPathComponent()
            try? fm.removeItem(at: p.adresPliku)
            for n in (try? fm.contentsOfDirectory(atPath: folder.path)) ?? [] where n.hasPrefix(stem + ".") && Self.teksty.contains((n as NSString).pathExtension.lowercased()) {
                try? fm.removeItem(at: folder.appendingPathComponent(n))
            }
            if folder.standardizedFileURL != Stale.filmy.standardizedFileURL, (try? fm.contentsOfDirectory(atPath: folder.path))?.isEmpty == true { try? fm.removeItem(at: folder) }
        }
        zapisz()
    }

    /// Lista ma się zgadzać z folderem Komado w aplikacji Pliki: usunięte tam znikają, a dołożone się pojawiają.
    func sprzataj() {
        let fm = FileManager.default, przed = lista
        lista.removeAll { $0.stan == .gotowe && !fm.fileExists(atPath: $0.adresPliku.path) }
        let znane = Set(lista.map(\.plik)), korzen = Stale.filmy.standardizedFileURL.pathComponents.count
        for case let u as URL in fm.enumerator(at: Stale.filmy, includingPropertiesForKeys: [.fileSizeKey], options: [.skipsHiddenFiles]) ?? FileManager.DirectoryEnumerator() {
            guard Self.wideo.contains(u.pathExtension.lowercased()) else { continue }
            let czesci = u.standardizedFileURL.pathComponents.dropFirst(korzen), wzgledna = czesci.joined(separator: "/")
            guard !znane.contains(wzgledna) else { continue }
            var p = Pozycja(id: "plik-" + UUID().uuidString, nazwa: u.deletingPathExtension().lastPathComponent, grupa: czesci.count > 1 ? czesci[czesci.endIndex - 2] : "")
            p.plik = wzgledna
            p.rozmiar = Int64((try? u.resourceValues(forKeys: [.fileSizeKey]))?.fileSize ?? 0)
            p.stan = .gotowe
            p.wlasny = true
            p.segmenty = true
            lista.append(p)
        }
        if lista != przed { zapisz() }
    }

    /// Plik z innej aplikacji -> kopia u nas. Na tym samym dysku nie zajmuje dodatkowego miejsca.
    @MainActor func dolacz(_ pliki: [URL]) async throws -> Pozycja? {
        guard let dobry = pliki.first(where: { Self.wideo.contains($0.pathExtension.lowercased()) }) ?? pliki.first(where: { Self.teksty.contains($0.pathExtension.lowercased()) }) else {
            throw Blad("To nie jest plik wideo.")
        }
        var nowy = ""
        for u in pliki where (Self.wideo.union(Self.teksty)).contains(u.pathExtension.lowercased()) {
            let cel: URL = try await Task.detached {
                // plik leżący już w folderze Komado gramy z miejsca
                let moj = Stale.filmy.resolvingSymlinksInPath().path + "/"
                if u.resolvingSymlinksInPath().path.hasPrefix(moj), !u.path.contains("/Inbox/") { return u.resolvingSymlinksInPath() }
                let dostep = u.startAccessingSecurityScopedResource()
                defer { if dostep { u.stopAccessingSecurityScopedResource() } }
                let cel = Self.wolna(Stale.filmy, u.deletingPathExtension().lastPathComponent, "." + u.pathExtension)
                var b1: NSError?, b2: Error?
                NSFileCoordinator().coordinate(readingItemAt: u, error: &b1) { z in      // z iCloud najpierw się pobierze
                    do { try FileManager.default.copyItem(at: z, to: cel) } catch { b2 = error }
                }
                if b1 != nil || b2 != nil { throw Blad("Nie udało się skopiować pliku. Sprawdź, czy na iPadzie jest wolne miejsce.") }
                if u.path.contains("/Inbox/") { try? FileManager.default.removeItem(at: u) }
                return cel
            }.value
            if u == dobry { nowy = cel.lastPathComponent }
        }
        sprzataj()
        return lista.first { $0.adresPliku.lastPathComponent == nowy }
    }

    private func indeks(_ id: String) -> Int? { lista.firstIndex { $0.id == id } }
    private func wznowienie(_ id: String) -> URL { wznowienia.appendingPathComponent(id) }

    private func zapisz() {
        do { try JSONEncoder().encode(lista).write(to: spis, options: .atomic) } catch { NSLog("Komado: nie zapisano listy: %@", "\(error)") }
    }

    // ---------- rozmowa z komputerem ----------
    func teraz() {
        ostatniePytanie = .distantPast
        nieWczesniej = [:]
        tyk()
    }

    private func tyk() {
        guard odtworzone else { return }
        let pilne = lista.contains { $0.stan == .czeka || !$0.segmenty }
        if !pytam, Date().timeIntervalSince(ostatniePytanie) > (blad != nil ? 10 : pilne ? 3 : 60) { Task { await zapytaj() } }
        let t = Date().timeIntervalSince(probka.kiedy)
        if t >= 2, let i = indeks(aktywny) {
            szybkosc = max(0, Double(lista[i].bajty - probka.bajty) / t)
            probka = (Date(), lista[i].bajty)
        }
        zlec()
    }

    @MainActor func zapytaj() async {
        guard !pytam, Adres.zapisany != nil, !lista.isEmpty else { return }
        pytam = true
        ostatniePytanie = Date()
        defer { pytam = false }
        do {
            przyjmij(try await Siec.odczytaj([PlikNaKomputerze].self, "offline", ["miejsca": "1"]))
            blad = nil
            await wyslijMiejsca()
            await dopytajSegment()
        } catch {
            blad = error.localizedDescription
            for i in lista.indices where lista[i].stan == .czeka { lista[i].opis = "Czekam na połączenie z komputerem" }
        }
        zlec()
    }

    private func przyjmij(_ l: [PlikNaKomputerze]) {
        let stare = lista
        for i in lista.indices where !lista[i].wlasny {
            guard let x = l.first(where: { $0.id == lista[i].id }) else {
                if lista[i].stan == .czeka { zle(i, "Tego pliku nie ma już na komputerze. Usuń go stąd i pobierz jeszcze raz.") }
                continue
            }
            lista[i].path = x.path
            if let s = x.seg, !s.busy { segment(i, s) }
            if lista[i].stan != .gotowe { lista[i].nazwa = x.name; lista[i].grupa = x.group }
            if let w = x.watch, Date().timeIntervalSince1970 - w.ago > lista[i].kiedy + 2 {      // nowsze miejsce z innego urządzenia
                lista[i].pos = w.pos; lista[i].dur = w.dur; lista[i].obejrzane = w.done
                lista[i].kiedy = Date().timeIntervalSince1970 - w.ago; lista[i].wyslane = true
            }
            guard lista[i].stan == .czeka else { continue }
            switch x.state {
            case "gotowe":
                if !lista[i].tag.isEmpty, lista[i].tag != x.tag ?? "" { try? FileManager.default.removeItem(at: wznowienie(x.id)); lista[i].bajty = 0 }
                lista[i].rozmiar = x.size
                lista[i].tag = x.tag ?? ""
                lista[i].koncowka = x.ext ?? ".mp4"
                lista[i].dzwiek = x.a
                lista[i].napisy = x.s
            case "blad": zle(i, x.error.isEmpty ? "Komputer nie przygotował tego pliku." : x.error)
            case "robi": lista[i].opis = "Komputer przygotowuje plik: \(Int(x.pct ?? 0))%"
            default: lista[i].opis = "Czeka, aż komputer go przygotuje"
            }
        }
        if lista != stare { zapisz() }
    }

    private func segment(_ i: Int, _ s: Segmenty) {
        lista[i].opening = s.op?.count == 2 ? s.op : nil
        lista[i].ending = s.ed?.count == 2 ? s.ed : nil
        lista[i].segmenty = true
    }

    /// Komputer szuka openingów po jednym odcinku, więc pytamy o kolejne. Muszą być tutaj, zanim zabraknie internetu.
    @MainActor private func dopytajSegment() async {
        let bez = lista.filter { !$0.segmenty && !$0.path.isEmpty }
        guard !bez.isEmpty else { return }
        kolejSegmentu += 1
        let p = bez[kolejSegmentu % bez.count]
        do {
            let s = try await Siec.odczytaj(Segmenty.self, "odtwarzacz/segmenty", ["path": p.path])
            if !s.busy, let i = indeks(p.id) { segment(i, s); zapisz() }
        } catch let e as Blad where e.kod == 400 {      // pliku nie ma już w bibliotece
            if let i = indeks(p.id) { lista[i].segmenty = true; zapisz() }
        } catch {}
    }

    @MainActor private func wyslijMiejsca() async {
        for p in lista where !p.wyslane && !p.path.isEmpty {
            let k = p.pos == 0 && p.obejrzane
            do {
                _ = try await Siec.zapytaj("odtwarzacz/pozycja", dane: ["path": p.path, "pos": k ? p.dur : p.pos, "dur": p.dur, "end": k, "done": p.obejrzane, "ago": max(0, Date().timeIntervalSince1970 - p.kiedy)])
            } catch let e as Blad where e.kod == 400 {
                // filmu nie ma już w bibliotece, więc nie ma czego zapisywać
            } catch { return }
            if let i = indeks(p.id), lista[i].kiedy == p.kiedy { lista[i].wyslane = true }
        }
        zapisz()
    }

    private func zle(_ i: Int, _ tekst: String) {
        lista[i].stan = .blad
        lista[i].opis = tekst
    }

    // ---------- pobieranie ----------
    /// Oddaje systemowi wszystkie gotowe pliki naraz, bo następnych nie moglibyśmy zacząć przy zablokowanym ekranie.
    private func zlec() {
        guard odtworzone, let adres = Adres.zapisany else { return }
        var zmiana = false
        for i in lista.indices {
            let p = lista[i]
            guard p.stan == .czeka, p.rozmiar > 0, zadania[p.id] == nil, Date() >= nieWczesniej[p.id] ?? .distantPast else { continue }
            zmiana = true
            let zajete = lista.filter { $0.stan == .zlecone }.reduce(0) { $0 + $1.rozmiar - $1.bajty }
            if let wolne = try? Stale.filmy.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey]).volumeAvailableCapacityForImportantUsage,
               wolne > 0, wolne - zajete < p.rozmiar + 500_000_000 {
                zle(i, "Za mało miejsca na iPadzie: ten plik ma \(rozmiar(p.rozmiar)), a zostało \(rozmiar(max(0, wolne - zajete))).")
                continue
            }
            let t: URLSessionDownloadTask, tlo = odmowy < 3, sesja = tlo ? self.sesja : zwykla
            if let d = try? Data(contentsOf: wznowienie(p.id)) {
                t = sesja.downloadTask(withResumeData: d)
                try? FileManager.default.removeItem(at: wznowienie(p.id))       // zużyte; przy następnym zerwaniu system da nowe
            } else {
                lista[i].bajty = 0
                var r = URLRequest(url: adres.appendingPathComponent("offline").appendingPathComponent(p.id).appendingPathComponent("film"))
                r.setValue("identity", forHTTPHeaderField: "Accept-Encoding")
                t = sesja.downloadTask(with: r)
            }
            t.taskDescription = p.id
            t.countOfBytesClientExpectsToReceive = p.rozmiar
            zadania[p.id] = t
            lista[i].stan = .zlecone
            lista[i].opis = ""
            t.resume()
        }
        if zmiana { zapisz() }
    }

    func urlSession(_ s: URLSession, downloadTask t: URLSessionDownloadTask, didWriteData: Int64, totalBytesWritten b: Int64, totalBytesExpectedToWrite: Int64) {
        guard let id = t.taskDescription, let i = indeks(id), zadania[id] === t else { return }
        if aktywny != id { aktywny = id; szybkosc = 0; probka = (Date(), b) }
        proby[id] = nil
        if s === sesja { odmowy = 0 }
        if Date().timeIntervalSince(pokazane) > 0.5 { pokazane = Date(); lista[i].bajty = b }
    }

    func urlSession(_ s: URLSession, downloadTask t: URLSessionDownloadTask, didFinishDownloadingTo u: URL) {
        guard let id = t.taskDescription, let i = indeks(id), lista[i].stan != .gotowe, let h = t.response as? HTTPURLResponse else { return }
        switch h.statusCode {
        case 200, 206:
            guard h.mimeType?.hasPrefix("video/") == true else { return ponow(i, "Komputer przysłał coś innego niż film. Spróbuję jeszcze raz.") }
            do { try przenies(i, u) } catch { return zle(i, "Plik się pobrał, ale nie mogę go zapisać: \(error.localizedDescription)") }
            lista[i].stan = .gotowe
            lista[i].opis = ""
            if s === sesja { pobraneWTle += 1 }
            powiadom(lista[i])
        case 404: zle(i, "Tego pliku nie ma już na komputerze. Usuń go stąd i pobierz jeszcze raz.")
        case 403: ponow(i, "Komputer nie wpuszcza tego iPada. Sprawdź „Dostęp zdalny” i konto Tailscale.")
        default: ponow(i, "Komputer jeszcze nie jest gotowy. Spróbuję za chwilę.")
        }
    }

    func urlSession(_ s: URLSession, task t: URLSessionTask, didCompleteWithError e: Error?) {
        guard let id = t.taskDescription else { return }
        if zadania[id] === t { zadania[id] = nil }
        if aktywny == id { aktywny = ""; szybkosc = 0 }
        defer { zapisz() }
        guard let e = e as NSError?, let i = indeks(id), lista[i].stan != .gotowe else { return }
        if s === sesja, [-1, -995, -996, -997].contains(e.code) { odmowy += 1 }
        // po wstrzymaniu i od razu wznowieniu działa już nowe zadanie
        if zadania[id] == nil, let d = e.userInfo[NSURLSessionDownloadTaskResumeData] as? Data { try? d.write(to: wznowienie(id)) }
        if lista[i].stan == .zlecone, zadania[id] == nil { ponow(i, "Połączenie się zerwało (kod \(e.code)). Dokończę, gdy wróci.") }
    }

    private func ponow(_ i: Int, _ tekst: String) {
        let id = lista[i].id, n = (proby[id] ?? 0) + 1
        proby[id] = n
        nieWczesniej[id] = Date().addingTimeInterval(min(30, pow(2, Double(min(n, 5)))))
        lista[i].stan = .czeka
        lista[i].opis = tekst
    }

    func urlSessionDidFinishEvents(forBackgroundURLSession s: URLSession) {
        // system obudził nas na chwilę: to ostatnia okazja, żeby dobrać czasy openingów
        Task { @MainActor in
            for _ in 0..<10 where lista.contains(where: { !$0.segmenty }) { await zapytaj() }
            skonczylTlo?()
            skonczylTlo = nil
        }
    }

    private func przenies(_ i: Int, _ skad: URL) throws {
        let p = lista[i], fm = FileManager.default
        let folder = p.grupa.isEmpty ? Stale.filmy : Stale.filmy.appendingPathComponent(Self.nazwaPliku(p.grupa), isDirectory: true)
        try fm.createDirectory(at: folder, withIntermediateDirectories: true)
        let k = p.koncowka.range(of: "^\\.[a-z0-9]{2,5}$", options: .regularExpression) != nil ? p.koncowka : ".mp4"
        let cel = Self.wolna(folder, Self.nazwaPliku(p.nazwa), k)
        try fm.moveItem(at: skad, to: cel)
        lista[i].plik = (p.grupa.isEmpty ? "" : folder.lastPathComponent + "/") + cel.lastPathComponent
        lista[i].rozmiar = Int64((try? cel.resourceValues(forKeys: [.fileSizeKey]))?.fileSize ?? Int(p.rozmiar))
        lista[i].bajty = lista[i].rozmiar
    }

    private static func wolna(_ folder: URL, _ nazwa: String, _ koncowka: String) -> URL {
        var cel = folder.appendingPathComponent(nazwa + koncowka), nr = 2
        while FileManager.default.fileExists(atPath: cel.path) { cel = folder.appendingPathComponent("\(nazwa) (\(nr))\(koncowka)"); nr += 1 }
        return cel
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
        let ile = lista.filter { $0.stan == .gotowe && $0.grupa == p.grupa }.count, t = UNMutableNotificationContent()
        t.title = "Pobrane na iPada"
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
        lista[i].wyslane = lista[i].wlasny
        zapisz()
    }

    /// Następny pobrany odcinek, także z kolejnego sezonu
    func nastepny(po id: String) -> Pozycja? {
        guard let p = lista.first(where: { $0.id == id }), !p.grupa.isEmpty else { return nil }
        let dodatki = ", odcinki specjalne"     // zwykłe odcinki i dodatki to osobne ciągi
        return lista.filter { $0.stan == .gotowe && $0.serial == p.serial && $0.grupa.hasSuffix(dodatki) == p.grupa.hasSuffix(dodatki) && $0.nazwa.localizedStandardCompare(p.nazwa) == .orderedDescending }
            .min { $0.nazwa.localizedStandardCompare($1.nazwa) == .orderedAscending }
    }
}
