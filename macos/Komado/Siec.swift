// Rozmowa z Komado na komputerze w domu i szukanie go w sieci Tailscale.
import Foundation

enum Adres {
    /// Zapamiętany adres komputera, np. https://komputer.tail1234.ts.net/
    static var zapisany: URL? {
        get {
            if let s = Stale.srodowisko["KOMADO_ADRES"] { return popraw(s) }
            return UserDefaults.standard.string(forKey: "adres").flatMap(popraw)
        }
        set { UserDefaults.standard.set(newValue?.absoluteString, forKey: "adres") }
    }

    /// To, co ktoś wkleił albo wpisał -> adres samej aplikacji. Bez szyfrowania tylko ten sam komputer.
    static func popraw(_ tekst: String) -> URL? {
        var t = tekst.trimmingCharacters(in: .whitespacesAndNewlines)
        if !t.contains("://") { t = "https://" + t }
        guard let u = URLComponents(string: t), let host = u.host?.lowercased(), !host.isEmpty else { return nil }
        let tutaj = ["127.0.0.1", "localhost"].contains(host)
        guard u.scheme == "https" || (u.scheme == "http" && tutaj), tutaj || host.contains(".") else { return nil }
        var czysty = URLComponents()
        czysty.scheme = u.scheme
        czysty.host = host
        czysty.port = u.port == 443 && u.scheme == "https" ? nil : u.port
        czysty.path = "/"
        return czysty.url
    }

    static func tenSam(_ a: URL?, _ b: URL?) -> Bool {
        guard let a, let b else { return false }
        return a.scheme == b.scheme && a.host?.lowercased() == b.host?.lowercased() && a.port == b.port
    }
}

/// Wpis z listy przygotowanych plików (offline.py)
struct PlikNaKomputerze: Decodable {
    struct Miejsce: Decodable { let pos: Double, dur: Double, done: Bool, ago: Double }
    let id: String, path: String, name: String, group: String, state: String, size: Int64, error: String
    let pct: Double?
    let watch: Miejsce?
    let ext: String?, tag: String?, orig: Bool?, a: Int?, s: Int?, gpu: Bool?     // orig: plik bez zmian, a i s: która ścieżka dźwięku i napisów, gpu: 4K albo HDR
}

enum Siec {
    static let sesja: URLSession = {
        let c = URLSessionConfiguration.ephemeral
        c.timeoutIntervalForRequest = 15
        return URLSession(configuration: c)
    }()

    static let brak = "Nie mam połączenia z komputerem w domu. Sprawdź, czy jest włączony i czy Tailscale działa na obu urządzeniach."

    static func zapytaj(_ adres: URL, _ sciezka: String, _ dane: [String: Any]? = nil) async throws -> Data {
        guard let u = URL(string: "api/" + sciezka, relativeTo: adres) else { throw Blad("Zły adres.") }
        var r = URLRequest(url: u)
        r.setValue("1", forHTTPHeaderField: "X-Picker")
        if let dane {
            r.httpMethod = "POST"
            r.httpBody = try JSONSerialization.data(withJSONObject: dane)
        }
        let (tresc, odp): (Data, URLResponse)
        do { (tresc, odp) = try await sesja.data(for: r) } catch { throw Blad(brak) }
        let kod = (odp as? HTTPURLResponse)?.statusCode ?? 0
        guard kod == 200 else {
            let blad = (try? JSONSerialization.jsonObject(with: tresc) as? [String: Any])?["error"] as? String
            throw Blad(blad ?? (kod == 502 ? "Komputer odpowiada, ale Komado na nim nie działa. Uruchom je." : "Komputer odpowiedział błędem \(kod)."), kod: kod)
        }
        return tresc
    }

    static func lista(_ adres: URL) async throws -> [PlikNaKomputerze] {
        try JSONDecoder().decode([PlikNaKomputerze].self, from: try await zapytaj(adres, "offline?miejsca=1"))
    }

    /// Czy pod adresem jest Komado, które nas wpuszcza
    static func sprawdz(_ adres: URL) async throws {
        let d = try await zapytaj(adres, "update")
        guard let j = try? JSONSerialization.jsonObject(with: d) as? [String: Any], j["version"] != nil else {
            throw Blad("Pod tym adresem jest inny program, nie Komado.")
        }
    }
}

enum Tailscale {
    static let miejsca = ["/Applications/Tailscale.app/Contents/MacOS/Tailscale", "/opt/homebrew/bin/tailscale", "/usr/local/bin/tailscale"]
    static var program: String? {
        ([Stale.srodowisko["KOMADO_TAILSCALE"]].compactMap { $0 } + miejsca).first { FileManager.default.isExecutableFile(atPath: $0) }
    }

    /// Nazwy pozostałych włączonych urządzeń. nil = Tailscale nie jest połączony.
    static func urzadzenia() async -> [String]? {
        guard let program else { return nil }
        return await Task.detached { () -> [String]? in
            let p = Process(), rura = Pipe()
            p.executableURL = URL(fileURLWithPath: program)
            p.arguments = ["status", "--json"]
            p.environment = ProcessInfo.processInfo.environment.merging(["TAILSCALE_BE_CLI": "1"]) { $1 }
            p.standardOutput = rura
            p.standardError = FileHandle.nullDevice
            p.standardInput = FileHandle.nullDevice
            guard (try? p.run()) != nil else { return nil }
            let straznik = DispatchWorkItem { p.terminate() }
            DispatchQueue.global().asyncAfter(deadline: .now() + 10, execute: straznik)
            let d = rura.fileHandleForReading.readDataToEndOfFile()
            p.waitUntilExit()
            straznik.cancel()
            guard let od = d.firstIndex(of: UInt8(ascii: "{")),       // przed JSON-em bywa ostrzeżenie
                  let j = try? JSONSerialization.jsonObject(with: d[od...]) as? [String: Any],
                  j["BackendState"] as? String == "Running" else { return nil }
            let inne = (j["Peer"] as? [String: [String: Any]] ?? [:]).values
            return inne.filter { $0["Online"] as? Bool == true }
                .compactMap { ($0["DNSName"] as? String)?.trimmingCharacters(in: CharacterSet(charactersIn: ".")) }
                .filter { !$0.isEmpty }.sorted()
        }.value
    }

    /// Komputery, na których odpowiada Komado. Porty jak w zdalny.py.
    static func znajdz(_ nazwy: [String]) async -> [URL] {
        await withTaskGroup(of: URL?.self) { g in
            for n in nazwy {
                g.addTask {
                    for port in ["", ":8443", ":10000"] {
                        if let u = Adres.popraw("https://" + n + port), (try? await Siec.sprawdz(u)) != nil { return u }
                    }
                    return nil
                }
            }
            var l: [URL] = []
            for await u in g { if let u { l.append(u) } }
            return l.sorted { $0.absoluteString < $1.absoluteString }
        }
    }
}
