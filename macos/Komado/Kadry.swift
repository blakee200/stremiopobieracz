// Miniatury z samych plików, żeby były też bez internetu.
import AVFoundation
import AppKit

enum Kadry {
    static let folder = Stale.dane.appendingPathComponent("kadry", isDirectory: true)
    static func plik(_ id: String) -> URL { folder.appendingPathComponent(id + ".jpg") }

    static func usun(_ id: String) { try? FileManager.default.removeItem(at: plik(id)) }

    @MainActor static func kadr(_ p: Pozycja) async -> NSImage? {
        if let i = NSImage(contentsOf: plik(p.id)) { return i }
        if p.oryginal == true { return nil }        // kadr zapisze GraczVlc przy pierwszym oglądaniu
        let film = AVURLAsset(url: p.adresPliku), g = AVAssetImageGenerator(asset: film)
        g.appliesPreferredTrackTransform = true
        g.maximumSize = CGSize(width: 480, height: 270)
        guard let dl = try? await film.load(.duration), let (obraz, _) = try? await g.image(at: CMTime(seconds: dl.seconds * 0.2, preferredTimescale: 600)) else { return nil }
        if let d = NSBitmapImageRep(cgImage: obraz).representation(using: .jpeg, properties: [.compressionFactor: 0.8]) {
            try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            try? d.write(to: plik(p.id))
        }
        return NSImage(cgImage: obraz, size: .zero)
    }
}
