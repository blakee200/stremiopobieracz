// Nowa wersja i data ważności podpisu. iPadOS nie pozwala aplikacji zainstalować samej siebie, więc pokazujemy, skąd ją wziąć.
import SwiftUI
import UserNotifications

final class Aktualizacja: ObservableObject {
    static let wspolna = Aktualizacja()
    struct Wersja: Decodable, Equatable { let code: Int, name: String }

    @Published private(set) var nowa: Wersja?
    private var sprawdzana = Date.distantPast

    static var plik: URL { Stale.wydania.appendingPathComponent("Komado.ipa") }

    /// Przy wejściu do aplikacji, najwyżej co godzinę
    @MainActor func sprawdz() async {
        guard Date().timeIntervalSince(sprawdzana) > 3600 else { return }
        var r = URLRequest(url: Stale.wydania.appendingPathComponent("wersja.json"))
        r.cachePolicy = .reloadIgnoringLocalCacheData
        guard let (d, o) = try? await Siec.sesja.data(for: r), (o as? HTTPURLResponse)?.statusCode == 200, let w = try? JSONDecoder().decode(Wersja.self, from: d) else { return }
        sprawdzana = Date()
        nowa = w.code > Stale.numer ? w : nil
    }

    /// Do kiedy działa podpis z Sideloadly (przy darmowym koncie Apple 7 dni)
    static let waznosc: Date? = {
        guard let u = Bundle.main.url(forResource: "embedded", withExtension: "mobileprovision"), let d = try? Data(contentsOf: u),
              let a = d.range(of: Data("<?xml".utf8)), let b = d.range(of: Data("</plist>".utf8), in: a.lowerBound..<d.endIndex),
              let p = try? PropertyListSerialization.propertyList(from: d[a.lowerBound..<b.upperBound], format: nil) as? [String: Any] else { return nil }
        return p["ExpirationDate"] as? Date
    }()

    /// Dzień przed końcem, żeby aplikacja nie przestała się otwierać dopiero na siłowni
    static func przypomnij() {
        let c = UNUserNotificationCenter.current()
        guard let w = waznosc else { return }
        let kiedy = w.addingTimeInterval(-86400)
        guard kiedy > Date() else { return }
        let t = UNMutableNotificationContent()
        t.title = "Komado przestanie się otwierać jutro"
        t.body = "Odnów je na komputerze w Sideloadly. Pobrane filmy zostaną."
        t.sound = .default
        c.add(UNNotificationRequest(identifier: "podpis", content: t, trigger: UNTimeIntervalNotificationTrigger(timeInterval: kiedy.timeIntervalSinceNow, repeats: false)))
    }
}
