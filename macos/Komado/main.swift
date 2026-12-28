import AppKit
import UserNotifications

final class Program: NSObject, NSApplicationDelegate, UNUserNotificationCenterDelegate {
    var okno: Okno!

    func applicationDidFinishLaunching(_ n: Notification) {
        NSApp.mainMenu = menu()
        UNUserNotificationCenter.current().delegate = self
        Pobrane.wspolne.uruchom()
        okno = Okno()
        okno.otworz()
        NSApp.activate(ignoringOtherApps: true)
        #if TESTY
        Testy.uruchom(self)
        #else
        Task { await Aktualizacja.sprawdz(recznie: false) }
        Timer.scheduledTimer(withTimeInterval: 6 * 3600, repeats: true) { _ in Task { await Aktualizacja.sprawdz(recznie: false) } }
        #endif
    }

    // zamknięte okno nie przerywa pobierania; program zostaje w Docku
    func applicationShouldTerminateAfterLastWindowClosed(_ s: NSApplication) -> Bool { false }

    func applicationShouldHandleReopen(_ s: NSApplication, hasVisibleWindows w: Bool) -> Bool {
        if !w { okno.otworz() }
        return true
    }

    func applicationShouldTerminate(_ s: NSApplication) -> NSApplication.TerminateReply {
        Odtwarzacz.wspolny.zamknij()
        guard okno?.gotowa == true else { return .terminateNow }
        okno.oproznij()
        // system czeka na odpowiedź w osobnej pętli, w której zwykłe zegary stoją
        let t = Timer(timeInterval: 0.7, repeats: false) { _ in NSApp.reply(toApplicationShouldTerminate: true) }
        RunLoop.main.add(t, forMode: .common)
        RunLoop.main.add(t, forMode: .modalPanel)
        return .terminateLater
    }

    func userNotificationCenter(_ c: UNUserNotificationCenter, didReceive r: UNNotificationResponse, withCompletionHandler h: @escaping () -> Void) {
        okno.otworz()
        okno.przejdz(.pobrane)
        h()
    }

    // ---------- menu ----------
    private func menu() -> NSMenu {
        let m = NSMenu()
        func dzial(_ nazwa: String, _ wpisy: [NSMenuItem]) {
            let i = NSMenuItem(), d = NSMenu(title: nazwa)
            wpisy.forEach(d.addItem)
            i.submenu = d
            m.addItem(i)
        }
        func w(_ t: String, _ s: Selector?, _ k: String = "", _ cel: AnyObject? = nil, _ mod: NSEvent.ModifierFlags = .command) -> NSMenuItem {
            let i = NSMenuItem(title: t, action: s, keyEquivalent: k)
            i.target = cel
            i.keyEquivalentModifierMask = mod
            return i
        }
        dzial("Komado", [w("Komado – informacje", #selector(NSApplication.orderFrontStandardAboutPanel(_:))), w("Sprawdź nową wersję…", #selector(nowaWersja), "", self), .separator(),
                         w("Inny komputer…", #selector(innyKomputer), "", self), .separator(),
                         w("Ukryj Komado", #selector(NSApplication.hide(_:)), "h"), w("Ukryj pozostałe", #selector(NSApplication.hideOtherApplications(_:)), "h", nil, [.command, .option]), .separator(),
                         w("Zakończ Komado", #selector(NSApplication.terminate(_:)), "q")])
        dzial("Edycja", [w("Cofnij", Selector(("undo:")), "z"), w("Ponów", Selector(("redo:")), "z", nil, [.command, .shift]), .separator(),
                         w("Wytnij", #selector(NSText.cut(_:)), "x"), w("Kopiuj", #selector(NSText.copy(_:)), "c"), w("Wklej", #selector(NSText.paste(_:)), "v"), w("Zaznacz wszystko", #selector(NSText.selectAll(_:)), "a")])
        dzial("Widok", [w("Komado", #selector(doKomado), "1", self), w("Na tym Macu", #selector(doPobranych), "2", self), .separator(), w("Odśwież", #selector(odswiez), "r", self),
                        w("Większy tekst", #selector(wiekszy), "+", self), w("Mniejszy tekst", #selector(mniejszy), "-", self), w("Zwykły rozmiar", #selector(zwykly), "0", self), .separator(),
                        w("Pełny ekran", #selector(NSWindow.toggleFullScreen(_:)), "f", nil, [.command, .control])])
        dzial("Okno", [w("Zamknij", #selector(NSWindow.performClose(_:)), "w"), w("Zminimalizuj", #selector(NSWindow.performMiniaturize(_:)), "m")])
        return m
    }

    @objc func nowaWersja() { Task { await Aktualizacja.sprawdz(recznie: true) } }
    @objc func innyKomputer() { okno.otworz(); okno.zmienKomputer() }
    @objc func doKomado() { okno.otworz(); okno.przejdz(.komado) }
    @objc func doPobranych() { okno.otworz(); okno.przejdz(.pobrane) }
    @objc func odswiez() { okno.odswiez() }
    @objc func wiekszy() { okno.strona.pageZoom = min(2, okno.strona.pageZoom + 0.1) }
    @objc func mniejszy() { okno.strona.pageZoom = max(0.6, okno.strona.pageZoom - 0.1) }
    @objc func zwykly() { okno.strona.pageZoom = 1 }
}

let program = Program()
NSApplication.shared.setActivationPolicy(.regular)
NSApplication.shared.delegate = program
NSApplication.shared.run()
