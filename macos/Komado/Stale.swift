// Komado na Maca: okno z aplikacją z komputera w domu i pobieranie plików do oglądania bez internetu.
// Cała aplikacja działa na tamtym komputerze (stremio_picker.py), a tu przychodzi przez Tailscale jako strona.
import AppKit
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

    static let wydania = URL(string: srodowisko["KOMADO_WYDANIA"] ?? "https://raw.githubusercontent.com/blakee200/stremiopobieracz/main/macos/")!
    static let dane = folder("KOMADO_DANE", .applicationSupportDirectory)
    static let filmy = folder("KOMADO_FILMY", .moviesDirectory)

    private static func folder(_ zmienna: String, _ gdzie: FileManager.SearchPathDirectory) -> URL {
        if let s = srodowisko[zmienna] { return URL(fileURLWithPath: s, isDirectory: true) }
        return FileManager.default.urls(for: gdzie, in: .userDomainMask)[0].appendingPathComponent("Komado", isDirectory: true)
    }

    static let tlo = NSColor(srgbRed: 0x0f / 255, green: 0x0e / 255, blue: 0x15 / 255, alpha: 1)
}

extension Color {
    static let tlo = Color(nsColor: Stale.tlo)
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
