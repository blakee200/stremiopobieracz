// Nowe wersje tego programu. Sama aplikacja przychodzi z komputera, więc nowa wersja jest potrzebna rzadko.
import AppKit
import CryptoKit

enum Aktualizacja {
    struct Wersja: Decodable { let code: Int, name: String, sha256: String }
    private static var trwa = false

    static func najnowsza() async throws -> Wersja {
        var r = URLRequest(url: Stale.wydania.appendingPathComponent("wersja.json"))
        r.cachePolicy = .reloadIgnoringLocalCacheData
        guard let (d, o) = try? await Siec.sesja.data(for: r), (o as? HTTPURLResponse)?.statusCode == 200 else { throw Blad("Nie mogę sprawdzić nowej wersji. Spróbuj, gdy będzie internet.") }
        return try JSONDecoder().decode(Wersja.self, from: d)
    }

    @MainActor static func sprawdz(recznie: Bool) async {
        guard !trwa else { return }
        trwa = true
        defer { trwa = false }
        do {
            let w = try await najnowsza()
            guard w.code > Stale.numer else {
                if recznie { await powiedz("Masz najnowszą wersję (\(Stale.nazwaWersji)).") }
                return
            }
            if !recznie && NSApp.mainWindow?.isVisible != true { return }      // zapytamy, gdy ktoś będzie patrzył
            if !recznie && UserDefaults.standard.integer(forKey: "pominieta") == w.code { return }
            let a = NSAlert()
            a.messageText = "Jest nowa wersja Komado na Maca: \(w.name)"
            a.informativeText = "Program pobierze ją i uruchomi się ponownie. Pobierane pliki dokończą się same."
            a.addButton(withTitle: "Zainstaluj")
            a.addButton(withTitle: "Nie teraz")
            guard await zapytaj(a) == .alertFirstButtonReturn else {
                UserDefaults.standard.set(w.code, forKey: "pominieta")
                return
            }
            try await zainstaluj(w)
        } catch {
            if recznie || !(error is DecodingError) && (error as? Blad)?.kod == 2 { await powiedz(error.localizedDescription) }
        }
    }

    @MainActor static func powiedz(_ t: String) async {
        let a = NSAlert()
        a.messageText = t
        _ = await zapytaj(a)
    }

    /// Okienko przyczepione do okna nie zatrzymuje pobierania, a osobne tak.
    @MainActor static func zapytaj(_ a: NSAlert) async -> NSApplication.ModalResponse {
        if let o = NSApp.mainWindow, o.isVisible, o.attachedSheet == nil { return await a.beginSheetModal(for: o) }
        return a.runModal()
    }

    @MainActor static func zainstaluj(_ w: Wersja) async throws {
        let ja = Bundle.main.bundleURL, fm = FileManager.default
        guard !ja.path.contains("/AppTranslocation/"), fm.isWritableFile(atPath: ja.deletingLastPathComponent().path) else {
            throw Blad("Przenieś Komado do folderu Aplikacje, uruchom je stamtąd i spróbuj jeszcze raz.", kod: 2)
        }
        guard let (d, _) = try? await Siec.sesja.data(from: Stale.wydania.appendingPathComponent("Komado.zip")) else { throw Blad("Nie udało się pobrać nowej wersji.", kod: 2) }
        guard SHA256.hash(data: d).map({ String(format: "%02x", $0) }).joined() == w.sha256 else { throw Blad("Nowa wersja pobrała się niepoprawnie. Spróbuj za kilka minut.", kod: 2) }
        // na tym samym dysku co program, żeby podmiana była jednym krokiem
        let tmp = try fm.url(for: .itemReplacementDirectory, in: .userDomainMask, appropriateFor: ja, create: true)
        defer { try? fm.removeItem(at: tmp) }
        let zip = tmp.appendingPathComponent("Komado.zip"), nowa = tmp.appendingPathComponent("Komado.app")
        try d.write(to: zip)
        try uruchom("/usr/bin/ditto", ["-x", "-k", zip.path, tmp.path])
        guard let b = Bundle(url: nowa), b.bundleIdentifier == Bundle.main.bundleIdentifier, b.infoDictionary?["CFBundleVersion"] as? String == String(w.code) else {
            throw Blad("Nowa wersja jest niekompletna. Zostaję przy obecnej.", kod: 2)
        }
        try uruchom("/usr/bin/codesign", ["--verify", "--deep", "--strict", nowa.path])
        _ = try fm.replaceItemAt(ja, withItemAt: nowa)
        let p = Process()
        p.executableURL = URL(fileURLWithPath: "/bin/sh")
        p.arguments = ["-c", "while kill -0 \"$0\" 2>/dev/null; do sleep 0.2; done; exec open \"$1\"", String(ProcessInfo.processInfo.processIdentifier), ja.path]
        try p.run()
        RunLoop.main.perform { NSApp.terminate(nil) }       // poza kolejką zadań, bo zamykanie na nią czeka
    }

    private static func uruchom(_ program: String, _ a: [String]) throws {
        let p = Process()
        p.executableURL = URL(fileURLWithPath: program)
        p.arguments = a
        try p.run()
        p.waitUntilExit()
        if p.terminationStatus != 0 { throw Blad("Nowa wersja jest uszkodzona. Zostaję przy obecnej.", kod: 2) }
    }
}
