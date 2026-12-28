// Główne okno: strona Komado z komputera i zakładka „Na tym Macu”.
import AppKit
import Combine
import SwiftUI
import WebKit

final class Okno: NSWindowController, NSWindowDelegate, NSToolbarDelegate, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler, WKDownloadDelegate {
    enum Zakladka: Int { case komado, pobrane }

    private(set) var strona: WKWebView!
    private(set) var zakladka = Zakladka.komado
    private(set) var gotowa = false            // strona Komado jest wczytana
    private let laczenie = Laczenie(), stan = StanStrony()
    private lazy var wybor = NSSegmentedControl(labels: ["Komado", "Na tym Macu"], trackingMode: .selectOne, target: self, action: #selector(wybrano))
    private lazy var ekranLaczenia = NSHostingView(rootView: WidokLaczenia(l: laczenie))
    private lazy var ekranBraku = NSHostingView(rootView: WidokBraku(s: stan))
    private lazy var ekranPobranych = NSHostingView(rootView: WidokPobranych())
    private var sluchacze: Set<AnyCancellable> = []
    private var ponowienie: Timer?

    init() {
        let o = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1360, height: 860), styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        super.init(window: o)
        o.title = "Komado"
        o.appearance = NSAppearance(named: .darkAqua)
        o.backgroundColor = Stale.tlo
        o.titlebarAppearsTransparent = true
        o.isReleasedWhenClosed = false
        o.minSize = NSSize(width: 480, height: 400)
        o.collectionBehavior = [.fullScreenPrimary]
        o.delegate = self
        let pasek = NSToolbar(identifier: "komado")
        pasek.delegate = self
        pasek.displayMode = .iconOnly
        pasek.centeredItemIdentifiers = [Self.srodek]
        o.toolbar = pasek
        o.toolbarStyle = .unifiedCompact
        o.center()
        o.setFrameAutosaveName("komado")
        wybor.selectedSegment = 0
        zbudujStrone()
        laczenie.polaczono = { [weak self] u in
            Adres.zapisany = u
            self?.wczytaj()
            Pobrane.wspolne.teraz()
        }
        stan.ponow = { [weak self] in self?.wczytaj() }
        stan.pobrane = { [weak self] in self?.przejdz(.pobrane) }
        stan.zmien = { [weak self] in self?.zmienKomputer() }
        Pobrane.wspolne.$lista.throttle(for: 1, scheduler: RunLoop.main, latest: true).sink { [weak self] l in self?.powiedzStronie(l); self?.znaczek(l) }.store(in: &sluchacze)
        wczytaj()
    }

    required init?(coder: NSCoder) { fatalError() }

    // ---------- pasek ----------
    private static let srodek = NSToolbarItem.Identifier("zakladki")
    func toolbarDefaultItemIdentifiers(_ t: NSToolbar) -> [NSToolbarItem.Identifier] { [.flexibleSpace, Self.srodek, .flexibleSpace] }
    func toolbarAllowedItemIdentifiers(_ t: NSToolbar) -> [NSToolbarItem.Identifier] { [Self.srodek, .flexibleSpace] }
    func toolbar(_ t: NSToolbar, itemForItemIdentifier id: NSToolbarItem.Identifier, willBeInsertedIntoToolbar b: Bool) -> NSToolbarItem? {
        guard id == Self.srodek else { return nil }
        let i = NSToolbarItem(itemIdentifier: id)
        i.label = "Zakładki"
        i.view = wybor
        return i
    }

    @objc private func wybrano() { przejdz(Zakladka(rawValue: wybor.selectedSegment) ?? .komado) }

    func przejdz(_ z: Zakladka) {
        zakladka = z
        wybor.selectedSegment = z.rawValue
        if z == .pobrane, gotowa { strona.pauseAllMediaPlayback() }
        pokaz()
    }

    private func pokaz() {
        guard let o = window else { return }
        let v: NSView = zakladka == .pobrane ? ekranPobranych : Adres.zapisany == nil ? ekranLaczenia : gotowa ? strona : ekranBraku
        if o.contentView !== v {
            // stały rozmiar okna: widoki SwiftUI próbowałyby je dopasować do siebie
            (v as? NSHostingView<WidokLaczenia>)?.sizingOptions = []
            (v as? NSHostingView<WidokBraku>)?.sizingOptions = []
            (v as? NSHostingView<WidokPobranych>)?.sizingOptions = []
            v.frame = NSRect(origin: .zero, size: o.contentLayoutRect.size)
            o.contentView = v
        }
        if v === strona { o.makeFirstResponder(strona) }       // skróty odtwarzacza działają od razu
        o.title = zakladka == .komado && gotowa ? tytul(strona.title) : "Komado"
    }

    private func tytul(_ t: String?) -> String { (t ?? "").isEmpty ? "Komado" : t! }

    // ---------- strona ----------
    private func zbudujStrone() {
        let k = WKWebViewConfiguration()
        k.mediaTypesRequiringUserActionForPlayback = []     // następny odcinek włącza się sam
        k.preferences.isElementFullscreenEnabled = true
        k.applicationNameForUserAgent = "Version/18.0 Safari/605.1.15 Komado/\(Stale.nazwaWersji)"
        k.userContentController.addUserScript(WKUserScript(source: "window.KOMADO_MAC={wersja:\(Stale.numer),oryginal:true}", injectionTime: .atDocumentStart, forMainFrameOnly: true))
        k.userContentController.add(self, name: "komado")
        strona = WKWebView(frame: .zero, configuration: k)
        strona.navigationDelegate = self
        strona.uiDelegate = self
        strona.underPageBackgroundColor = Stale.tlo
        strona.allowsMagnification = false
        strona.publisher(for: \.title).receive(on: RunLoop.main).sink { [weak self] _ in
            guard let self, self.zakladka == .komado, self.gotowa else { return }
            self.window?.title = self.tytul(self.strona.title)
        }.store(in: &sluchacze)
    }

    func wczytaj() {
        ponowienie?.invalidate()
        stan.laduje = true
        if let a = Adres.zapisany { strona.load(URLRequest(url: a, timeoutInterval: 20)) }
        pokaz()
    }

    @objc func odswiez() { if gotowa { strona.reload() } else { wczytaj() } }

    func zmienKomputer() {
        gotowa = false
        ponowienie?.invalidate()
        strona.load(URLRequest(url: URL(string: "about:blank")!))
        laczenie.adres = Adres.zapisany?.absoluteString ?? ""
        Adres.zapisany = nil
        przejdz(.komado)
    }

    private func brak(_ tekst: String) {
        gotowa = false
        stan.laduje = false
        stan.blad = tekst
        pokaz()
        ponowienie?.invalidate()
        ponowienie = Timer.scheduledTimer(withTimeInterval: 5, repeats: true) { [weak self] t in
            guard let a = Adres.zapisany else { return t.invalidate() }
            Task { @MainActor in
                guard t.isValid, (try? await Siec.sprawdz(a)) != nil, t.isValid else { return }
                self?.wczytaj()
            }
        }
    }

    private func pusta(_ u: URL?) -> Bool { u?.absoluteString == "about:blank" }

    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let u = a.request.url else { return decisionHandler(.cancel) }
        if Adres.tenSam(u, Adres.zapisany), u.path.hasPrefix("/offline/") {     // zwykły link do pobrania, gdy na komputerze jest starsza wersja
            decisionHandler(.cancel)
            Pobrane.wspolne.dodaj([u.pathComponents.count > 2 ? u.pathComponents[2] : ""])
            return przejdz(.pobrane)
        }
        if a.shouldPerformDownload { return decisionHandler(.download) }
        if a.targetFrame?.isMainFrame == false || pusta(u) || Adres.tenSam(u, Adres.zapisany) { return decisionHandler(.allow) }
        decisionHandler(.cancel)
        naZewnatrz(u)
    }

    func webView(_ w: WKWebView, decidePolicyFor o: WKNavigationResponse, decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        guard o.isForMainFrame, let h = o.response as? HTTPURLResponse, h.statusCode != 200 else { return decisionHandler(o.canShowMIMEType ? .allow : .download) }
        decisionHandler(.cancel)
        brak(h.statusCode == 403 ? "Komputer nie wpuszcza tego Maca. Sprawdź, czy „Dostęp zdalny” jest włączony, a Tailscale zalogowany na to samo konto."
             : h.statusCode == 502 ? "Komputer odpowiada, ale Komado na nim nie działa. Uruchom je." : "Komputer odpowiedział błędem \(h.statusCode).")
    }

    func webView(_ w: WKWebView, didCommit n: WKNavigation!) {
        guard !pusta(w.url) else { return }
        ponowienie?.invalidate()
        gotowa = true
        stan.blad = ""
        pokaz()
    }

    func webView(_ w: WKWebView, didFinish n: WKNavigation!) { powiedzStronie(Pobrane.wspolne.lista) }

    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) {
        let e = e as NSError
        // przerwane przez nas: link na zewnątrz, pobranie albo odpowiedź, którą opisał już brak()
        if e.code == NSURLErrorCancelled || e.domain == "WebKitErrorDomain" { return }
        brak(Siec.brak)
    }

    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { wczytaj() }

    private func naZewnatrz(_ u: URL) { if ["http", "https"].contains(u.scheme ?? "") { NSWorkspace.shared.open(u) } }

    // ---------- okienka strony ----------
    func webView(_ w: WKWebView, createWebViewWith c: WKWebViewConfiguration, for a: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let u = a.request.url { naZewnatrz(u) }
        return nil
    }

    func webView(_ w: WKWebView, runJavaScriptAlertPanelWithMessage t: String, initiatedByFrame f: WKFrameInfo, completionHandler: @escaping () -> Void) {
        Task { await Aktualizacja.powiedz(t); completionHandler() }
    }

    func webView(_ w: WKWebView, runJavaScriptConfirmPanelWithMessage t: String, initiatedByFrame f: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let a = NSAlert()
        a.messageText = t
        a.addButton(withTitle: "OK")
        a.addButton(withTitle: "Anuluj")
        Task { completionHandler(await Aktualizacja.zapytaj(a) == .alertFirstButtonReturn) }
    }

    func webView(_ w: WKWebView, runOpenPanelWith p: WKOpenPanelParameters, initiatedByFrame f: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void) {
        let o = NSOpenPanel()
        o.allowsMultipleSelection = p.allowsMultipleSelection
        o.canChooseDirectories = p.allowsDirectories
        completionHandler(o.runModal() == .OK ? o.urls : nil)
    }

    // ---------- zwykłe pliki ze strony, np. zrzuty ekranu ----------
    func webView(_ w: WKWebView, navigationAction a: WKNavigationAction, didBecome d: WKDownload) { d.delegate = self }
    func webView(_ w: WKWebView, navigationResponse r: WKNavigationResponse, didBecome d: WKDownload) { d.delegate = self }

    func download(_ d: WKDownload, decideDestinationUsing r: URLResponse, suggestedFilename n: String, completionHandler: @escaping (URL?) -> Void) {
        let p = NSSavePanel()
        p.nameFieldStringValue = n
        guard p.runModal() == .OK, let u = p.url else { return completionHandler(nil) }
        try? FileManager.default.removeItem(at: u)      // zgodę na zastąpienie dało okno zapisu
        completionHandler(u)
    }

    func download(_ d: WKDownload, didFailWithError e: Error, resumeData: Data?) {
        if (e as NSError).code != NSURLErrorCancelled { Task { await Aktualizacja.powiedz("Nie udało się zapisać pliku.") } }
    }

    // ---------- rozmowa ze stroną ----------
    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) {
        guard m.frameInfo.isMainFrame, Adres.tenSam(m.frameInfo.request.url, Adres.zapisany), let d = m.body as? [String: Any] else { return }
        switch d["co"] as? String {
        case "pobierz": Pobrane.wspolne.dodaj(d["ids"] as? [String] ?? [])
        case "pokaz": przejdz(.pobrane)
        default: break
        }
    }

    private func powiedzStronie(_ l: [Pozycja]) {
        guard gotowa else { return }
        let m = Dictionary(l.map { ($0.id, ["state": $0.stan.rawValue, "pct": $0.procent] as [String: Any]) }) { $1 }
        guard let j = try? JSONSerialization.data(withJSONObject: m), let t = String(data: j, encoding: .utf8) else { return }
        strona.evaluateJavaScript("window.komadoMac?.(\(t))")
    }

    private func znaczek(_ l: [Pozycja]) {
        let ile = l.filter(\.wToku).count
        NSApp.dockTile.badgeLabel = ile > 0 ? String(ile) : nil
        wybor.setLabel(ile > 0 ? "Na tym Macu (\(ile))" : "Na tym Macu", forSegment: 1)
    }

    // ---------- zamykanie ----------
    /// Pusta strona: odtwarzacz zapisuje wtedy, gdzie skończyło się oglądanie, i film nie gra w ukryciu.
    func oproznij() {
        guard gotowa else { return }
        gotowa = false
        strona.load(URLRequest(url: URL(string: "about:blank")!))
    }

    func windowWillClose(_ n: Notification) {
        ponowienie?.invalidate()
        oproznij()
    }

    func otworz() {
        if window?.isVisible != true, !gotowa { wczytaj() }
        showWindow(nil)
        window?.makeKeyAndOrderFront(nil)
    }
}
