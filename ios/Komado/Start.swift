import SwiftUI
import UserNotifications

final class Delegat: NSObject, UIApplicationDelegate, UNUserNotificationCenterDelegate {
    func application(_ a: UIApplication, didFinishLaunchingWithOptions o: [UIApplication.LaunchOptionsKey: Any]? = nil) -> Bool {
        UNUserNotificationCenter.current().delegate = self
        Pobrane.wspolne.uruchom()
        if Pobrane.wspolne.lista.isEmpty { Stan.wspolny.karta = .komputer }
        Aktualizacja.przypomnij()
        #if TESTY
        Testy.uruchom()
        #endif
        return true
    }

    func application(_ a: UIApplication, handleEventsForBackgroundURLSession id: String, completionHandler: @escaping () -> Void) { Pobrane.wspolne.skonczylTlo = completionHandler }

    func userNotificationCenter(_ c: UNUserNotificationCenter, didReceive r: UNNotificationResponse, withCompletionHandler h: @escaping () -> Void) {
        Stan.wspolny.karta = .pobrane
        h()
    }
}

@main
struct Komado: App {
    @UIApplicationDelegateAdaptor(Delegat.self) var delegat
    @Environment(\.scenePhase) private var faza

    var body: some Scene {
        WindowGroup {
            Calosc().onOpenURL { u in Task { await Stan.wspolny.otworz([u]) } }
        }
        .onChange(of: faza) { f in
            guard f == .active else { return }
            Pobrane.wspolne.sprzataj()
            Pobrane.wspolne.teraz()
            Task { await Aktualizacja.wspolna.sprawdz() }
        }
    }
}
