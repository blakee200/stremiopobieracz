// Komado na iPada: pobieranie filmów z komputera w domu i odtwarzanie ich z napisami, także bez internetu.
// Lista filmów i przygotowanie plików są po stronie komputera (stremio_picker.py, offline.py), a łączy nas Tailscale.
import SwiftUI

enum Stale {
    static let paczka = Bundle.main.infoDictionary ?? [:]
    static let numer = Int(paczka["CFBundleVersion"] as? String ?? "") ?? 0
    static let nazwaWersji = paczka["CFBundleShortVersionString"] as? String ?? "?"

    #if TESTY
    static let srodowisko = ProcessInfo.processInfo.environment
    #else
    static let srodowisko: [String: String] = [:]
    #endif

    static let wydania = URL(string: srodowisko["KOMADO_WYDANIA"] ?? "https://github.com/blakee200/stremiopobieracz/releases/download/ipad/")!
    /// Widać go w aplikacji Pliki jako „Komado”.
    static let filmy = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
    static let dane = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("Komado", isDirectory: true)
}

extension Color {
    static let tlo = Color(red: 0x0f / 255, green: 0x0e / 255, blue: 0x15 / 255)
    static let karta = Color(red: 0x1b / 255, green: 0x19 / 255, blue: 0x26 / 255)
    static let akcent = Color(red: 0x76 / 255, green: 0x50 / 255, blue: 0xee / 255)
    static let jasnyAkcent = Color(red: 0xb0 / 255, green: 0x9c / 255, blue: 1)
    static let slaby = Color(red: 0xaa / 255, green: 0xa5 / 255, blue: 0xbd / 255)
    static let zly = Color(red: 1, green: 0x9a / 255, blue: 0x9a / 255)
}

struct Blad: LocalizedError {
    let tekst: String
    var kod = 0
    init(_ tekst: String, kod: Int = 0) { self.tekst = tekst; self.kod = kod }
    var errorDescription: String? { tekst }
}

func rozmiar(_ n: Int64) -> String {
    let gb = Double(n) / 1_073_741_824
    let t = gb >= 1 ? String(format: "%.1f GB", gb) : String(format: "%.0f MB", Double(n) / 1_048_576)
    return t.replacingOccurrences(of: ".", with: ",")
}

func odmiana(_ n: Int, _ jeden: String, _ kilka: String, _ wiele: String) -> String {
    let slowo = n == 1 ? jeden : (2...4).contains(n % 10) && !(12...14).contains(n % 100) ? kilka : wiele
    return "\(n) \(slowo)"
}

// ---------- rozmowa z komputerem ----------
enum Adres {
    /// Zapamiętany adres komputera, np. https://komputer.tail1234.ts.net/
    static var zapisany: URL? {
        get {
            if let s = Stale.srodowisko["KOMADO_ADRES"] { return popraw(s) }
            return UserDefaults.standard.string(forKey: "adres").flatMap(popraw)
        }
        set { UserDefaults.standard.set(newValue?.absoluteString, forKey: "adres") }
    }

    /// To, co ktoś wkleił albo wpisał -> adres samej aplikacji. Bez szyfrowania tylko to samo urządzenie (testy).
    static func popraw(_ tekst: String) -> URL? {
        var t = tekst.trimmingCharacters(in: .whitespacesAndNewlines)
        if !t.contains("://") { t = "https://" + t }
        guard let u = URLComponents(string: t), let host = u.host?.lowercased(), !host.isEmpty else { return nil }
        let tutaj = host == "127.0.0.1"
        guard u.scheme == "https" || (u.scheme == "http" && tutaj), tutaj || host.contains(".") else { return nil }
        var czysty = URLComponents()
        czysty.scheme = u.scheme
        czysty.host = host
        czysty.port = u.port == 443 && u.scheme == "https" ? nil : u.port
        czysty.path = "/"
        return czysty.url
    }
}

enum Siec {
    static let sesja: URLSession = {
        let c = URLSessionConfiguration.ephemeral
        c.timeoutIntervalForRequest = 20
        return URLSession(configuration: c)
    }()

    static let brak = "Nie mam połączenia z komputerem w domu. Sprawdź, czy jest włączony i czy Tailscale działa na obu urządzeniach."

    static func zapytaj(_ sciezka: String, _ parametry: [String: String] = [:], dane: [String: Any]? = nil, adres: URL? = Adres.zapisany) async throws -> Data {
        guard let adres, var c = URLComponents(url: adres, resolvingAgainstBaseURL: false) else { throw Blad("Najpierw połącz iPada z komputerem.") }
        c.path = "/api/" + sciezka
        c.percentEncodedQuery = parametry.isEmpty ? nil : zapisz(parametry)
        var r = URLRequest(url: c.url!)
        r.setValue("1", forHTTPHeaderField: "X-Picker")
        if let dane {
            r.httpMethod = "POST"
            r.httpBody = try JSONSerialization.data(withJSONObject: dane)
        }
        let (tresc, odp): (Data, URLResponse)
        do { (tresc, odp) = try await sesja.data(for: r) } catch { throw Blad(brak, kod: -1) }
        let kod = (odp as? HTTPURLResponse)?.statusCode ?? 0
        guard kod == 200 else {
            let blad = (try? JSONSerialization.jsonObject(with: tresc) as? [String: Any])?["error"] as? String
            throw Blad(blad ?? (kod == 502 ? "Komputer odpowiada, ale Komado na nim nie działa. Uruchom je." : "Komputer odpowiedział błędem \(kod)."), kod: kod)
        }
        return tresc
    }

    /// Plus i średnik też muszą być zakodowane, bo bywają w nazwach plików, a serwer czyta plus jako spację.
    private static func zapisz(_ p: [String: String]) -> String {
        let bez = CharacterSet.alphanumerics.intersection(CharacterSet(charactersIn: "\0"..."\u{7f}")).union(CharacterSet(charactersIn: "-._~/"))
        return p.map { "\($0)=\($1.addingPercentEncoding(withAllowedCharacters: bez) ?? "")" }.joined(separator: "&")
    }

    static func odczytaj<T: Decodable>(_ t: T.Type, _ sciezka: String, _ parametry: [String: String] = [:]) async throws -> T {
        let d = try await zapytaj(sciezka, parametry)
        do { return try JSONDecoder().decode(t, from: d) } catch {
            NSLog("Komado: %@: %@", sciezka, "\(error)")
            throw Blad("Nie rozumiem odpowiedzi komputera. Zaktualizuj Komado na komputerze i na iPadzie.")
        }
    }

    static func sprawdz(_ adres: URL) async throws {
        let d = try await zapytaj("update", adres: adres)
        guard let j = try? JSONSerialization.jsonObject(with: d) as? [String: Any], j["version"] != nil else {
            throw Blad("Pod tym adresem jest inny program, nie Komado.")
        }
    }

    static func plakat(_ u: String) -> URL? {
        guard !u.isEmpty, let a = Adres.zapisany, var c = URLComponents(url: a, resolvingAgainstBaseURL: false) else { return nil }
        c.path = "/plakat"
        c.percentEncodedQuery = zapisz(["u": u])
        return c.url
    }
}

/// Wpis z listy przygotowanych plików (offline.py)
struct PlikNaKomputerze: Decodable {
    struct Miejsce: Decodable { let pos: Double, dur: Double, done: Bool, ago: Double }
    let id: String, path: String, name: String, group: String, state: String, size: Int64, error: String
    let pct: Double?, watch: Miejsce?
    let ext: String?, tag: String?, a: Int?, s: Int?      // a i s: która ścieżka dźwięku i napisów
    let seg: Segmenty?
}

/// Początek i koniec openingu oraz endingu w sekundach
struct Segmenty: Decodable { let busy: Bool, op: [Double]?, ed: [Double]? }

struct Tytul: Decodable, Identifiable, Hashable {
    let key: String, kind: String, name: String, year: String, poster: String, have: Int, anime: Bool, size: Int64, added: Double
    var id: String { key }

    enum K: String, CodingKey { case key, kind, name, year, poster, have, anime, size, added }
    init(from d: Decoder) throws {
        let c = try d.container(keyedBy: K.self)
        key = try c.decode(String.self, forKey: .key)
        kind = try c.decode(String.self, forKey: .kind)
        name = try c.decode(String.self, forKey: .name)
        year = (try? c.decode(String.self, forKey: .year)) ?? ""
        poster = (try? c.decode(String.self, forKey: .poster)) ?? ""
        have = (try? c.decode(Int.self, forKey: .have)) ?? 1
        anime = (try? c.decode(Bool.self, forKey: .anime)) ?? false
        size = (try? c.decode(Int64.self, forKey: .size)) ?? 0
        added = (try? c.decode(Double.self, forKey: .added)) ?? 0
    }
}

struct Biblioteka: Decodable { let items: [Tytul] }

struct Szczegoly: Decodable {
    struct Plik: Decodable, Identifiable {
        struct Miejsce: Decodable { let pos: Double, dur: Double, done: Bool }
        let path: String, name: String, size: Int64, quality: String?, season: Int?, episode: Int?, title: String?, subs: [String]?, there: Bool, watch: Miejsce
        var id: String { path }
    }
    let name: String, description: String?, poster: String?, kind: String, files: [Plik]
}
