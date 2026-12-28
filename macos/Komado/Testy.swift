// Tylko w wersji do testów (macos/test_mac.py): polecenia i odpowiedzi idą przez pliki w folderze KOMADO_TEST.
#if TESTY
import AppKit
import AVKit
import WebKit

enum Testy {
    private static var nr = 0

    static func uruchom(_ p: Program) {
        guard let s = Stale.srodowisko["KOMADO_TEST"] else { return }
        let f = URL(fileURLWithPath: s, isDirectory: true), pytanie = f.appendingPathComponent("pytanie.json")
        Timer.scheduledTimer(withTimeInterval: 0.1, repeats: true) { _ in
            guard let d = try? Data(contentsOf: pytanie), let j = try? JSONSerialization.jsonObject(with: d) as? [String: Any], let n = j["nr"] as? Int, n != nr else { return }
            nr = n
            Task { @MainActor in
                var o: [String: Any] = ["nr": n]
                do { o["w"] = try await wykonaj(p, j) } catch { o["blad"] = "\(error)" }
                if let d = try? JSONSerialization.data(withJSONObject: o) { try? d.write(to: f.appendingPathComponent("odpowiedz.json"), options: .atomic) }
            }
        }
    }

    @MainActor private static func wykonaj(_ p: Program, _ j: [String: Any]) async throws -> Any {
        let id = j["id"] as? String ?? "", x = Pobrane.wspolne.lista.first { $0.id == id }
        switch j["co"] as? String {
        case "js": return try await p.okno.strona.callAsyncJavaScript(j["js"] as? String ?? "", contentWorld: .page) ?? NSNull()
        case "pobrane": p.okno.przejdz(.pobrane)
        case "komado": p.okno.przejdz(.komado)
        case "wstrzymaj": Pobrane.wspolne.wstrzymaj(id)
        case "wznow": Pobrane.wspolne.wznow(id)
        case "usun": Pobrane.wspolne.usun([id])
        case "teraz": Pobrane.wspolne.teraz()
        case "graj": if let x { Odtwarzacz.wspolny.graj(x) }
        case "przewin" where Odtwarzacz.wspolny.gracz != nil: Odtwarzacz.wspolny.gracz?.przewin(na: j["t"] as? Double ?? 0)
        case "silnik": await Silnik.wspolny.przygotuj(odRazu: true)
        case "przewin": await Odtwarzacz.wspolny.player?.seek(to: CMTime(seconds: j["t"] as? Double ?? 0, preferredTimescale: 600))
        case "stopfilm": Odtwarzacz.wspolny.okno?.performClose(nil)
        case "zamknij": p.okno.window?.performClose(nil)
        case "otworz": p.okno.otworz()
        case "aktualizuj": try await Aktualizacja.zainstaluj(try await Aktualizacja.najnowsza())
        case "wyjdz": RunLoop.main.perform { NSApp.terminate(nil) }
        case "znajdz":
            guard let n = await Tailscale.urzadzenia() else { return "rozlaczony" }
            return ["nazwy": n]
        case "adres": return Adres.popraw(j["t"] as? String ?? "")?.absoluteString ?? ""
        default: break
        }
        let g = Odtwarzacz.wspolny.player
        var napisy = ""
        if let w = g?.currentItem, let gr = try? await w.asset.loadMediaSelectionGroup(for: .legible) { napisy = w.currentMediaSelection.selectedMediaOption(in: gr)?.displayName ?? "" }
        var o: [String: Any] = ["wersja": Stale.numer, "napisy": napisy]
        o["zakladka"] = p.okno.zakladka.rawValue
        o["gotowa"] = p.okno.gotowa
        o["widoczne"] = p.okno.window?.isVisible == true
        o["tytul"] = p.okno.window?.title ?? ""
        if let v = p.okno.window?.contentView { o["ekran"] = String(describing: type(of: v)) }
        o["gra"] = Odtwarzacz.wspolny.id ?? ""
        o["czas"] = g?.currentTime().seconds ?? 0
        o["rate"] = Double(g?.rate ?? 0)
        o["silnik"] = Silnik.wspolny.jest
        if let v = Odtwarzacz.wspolny.gracz {
            o["czas"] = v.czas
            o["rate"] = v.gra ? 1.0 : 0.0
            o["napisy"] = v.napisy.first { $0.id == v.wybraneNapisy }?.nazwa ?? ""
        }
        o["okno"] = ((Odtwarzacz.wspolny.okno?.isVisible == true ? Odtwarzacz.wspolny.okno : nil) ?? p.okno.window)?.windowNumber ?? 0
        o["lista"] = try JSONSerialization.jsonObject(with: JSONEncoder().encode(Pobrane.wspolne.lista))
        return o
    }
}
#endif
