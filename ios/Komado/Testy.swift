// Tylko w wersji do testów (ios/test_ipad.py): polecenia i odpowiedzi idą przez pliki w folderze KOMADO_TEST.
#if TESTY
import SwiftUI

enum Testy {
    private static var nr = 0

    static func uruchom() {
        guard let s = Stale.srodowisko["KOMADO_TEST"] else { return }
        let f = URL(fileURLWithPath: s, isDirectory: true), pytanie = f.appendingPathComponent("pytanie.json")
        Timer.scheduledTimer(withTimeInterval: 0.1, repeats: true) { _ in
            guard let d = try? Data(contentsOf: pytanie), let j = try? JSONSerialization.jsonObject(with: d) as? [String: Any], let n = j["nr"] as? Int, n != nr else { return }
            nr = n
            Task { @MainActor in
                var o: [String: Any] = ["nr": n]
                do { o["w"] = try await wykonaj(j) } catch { o["blad"] = error.localizedDescription }
                if let d = try? JSONSerialization.data(withJSONObject: o) { try? d.write(to: f.appendingPathComponent("odpowiedz.json"), options: .atomic) }
            }
        }
    }

    @MainActor private static func wykonaj(_ j: [String: Any]) async throws -> Any {
        let id = j["id"] as? String ?? "", p = Pobrane.wspolne, g = Gracz.wspolny, s = Stan.wspolny, t = j["t"] as? Double ?? 0
        switch j["co"] as? String {
        case "karta": s.karta = j["k"] as? String == "komputer" ? .komputer : .pobrane
        case "tytul":
            let l = try await Siec.odczytaj(Biblioteka.self, "biblioteka").items
            s.karta = .komputer
            s.tytul = l.filter { $0.kind == j["k"] as? String }
            return l.map { ["key": $0.key, "name": $0.name, "have": $0.have] as [String: Any] }
        case "pozycja":
            let x = try await Siec.odczytaj(Szczegoly.self, "biblioteka/pozycja", ["key": j["k"] as? String ?? ""])
            return x.files.map(\.path)
        case "zamow": try await p.zamow(j["pliki"] as? [String] ?? [], jakosc: j["q"] as? Int ?? 0, plakat: "")
        case "wstrzymaj": p.wstrzymaj(id)
        case "wznow": p.wznow(id)
        case "usun": p.usun([id])
        case "teraz": p.teraz()
        case "otworz": await s.otworz([URL(fileURLWithPath: j["plik"] as? String ?? "")])
        case "graj": if let x = p.lista.first(where: { $0.id == id }) { g.graj(x) }
        case "przewin": g.przewin(na: t)
        case "skocz": g.przewin(o: t - g.czas)
        case "cofnij": g.cofnijPominiecie()
        case "pauza": g.pauza(true)
        case "dalej": g.dalej()
        case "skala": g.ustawSkale(Int(t))
        case "pokaz": g.poruszono()
        case "zamknij": g.zamknij()
        case "ustaw": if g.wlaczone(j["k"] as? String ?? "") != (j["w"] as? Bool ?? true) { g.przestaw(j["k"] as? String ?? "") }
        case "adres": return Adres.popraw(j["a"] as? String ?? "")?.absoluteString ?? ""
        case "obroc":
            let o: UIInterfaceOrientationMask = j["poziomo"] as? Bool == true ? .landscapeRight : .portrait
            (UIApplication.shared.connectedScenes.first as? UIWindowScene)?.requestGeometryUpdate(.iOS(interfaceOrientations: o)) { NSLog("Komado: obrót: %@", "\($0)") }
        case "nowa": await Aktualizacja.wspolna.sprawdz()
        default: break
        }
        var karta = ""
        switch g.karta {
        case .pomin(let c): karta = "pomin " + c
        case .pominieto(let c): karta = "pominieto " + c
        case .nastepny(let n, let za): karta = "nastepny \(za ?? -1) " + n.nazwa
        case nil: break
        }
        return ["gra": g.pozycja?.id ?? "", "nazwa": g.pozycja?.nazwa ?? "", "czas": g.czas, "dlugosc": g.dlugosc, "odtwarza": g.gra, "karta": karta, "napisy": g.napisy.first { $0.id == g.wybraneNapisy }?.nazwa ?? "",
                "ileNapisow": g.napisy.count, "stalaWielkosc": g.stalaWielkosc, "blad": s.komunikat ?? g.blad ?? "", "siec": p.blad ?? "", "nowa": Aktualizacja.wspolna.nowa?.name ?? "", "filmy": Stale.filmy.path, "wTle": p.pobraneWTle,
                "lista": try JSONSerialization.jsonObject(with: JSONEncoder().encode(p.lista))] as [String: Any]
    }
}
#endif
