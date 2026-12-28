// Zapasowy obraz dla libVLC: tam, gdzie system nie daje OpenGL (np. w maszynie wirtualnej), sami pokazujemy gotowe klatki.
import AppKit
import CoreVideo
import OpenGL

final class Klatki {
    /// Zwykle obraz rysuje samo VLC przez OpenGL. Sprawdzamy raz, czy system na to pozwala.
    static let potrzebne: Bool = {
        #if TESTY
        if Stale.srodowisko["KOMADO_KLATKI"] != nil { return true }
        #endif
        var format: CGLPixelFormatObj?, ile: GLint = 0, kontekst: CGLContextObj?
        let a: [CGLPixelFormatAttribute] = [kCGLPFAAccelerated, kCGLPFADoubleBuffer, kCGLPFAAllowOfflineRenderers, CGLPixelFormatAttribute(0)]
        guard CGLChoosePixelFormat(a, &format, &ile) == kCGLNoError, let format else { return true }
        defer { CGLReleasePixelFormat(format) }
        guard CGLCreateContext(format, nil, &kontekst) == kCGLNoError, let kontekst else { return true }
        CGLReleaseContext(kontekst)
        return false
    }()

    private let warstwa: CALayer
    private var pula: CVPixelBufferPool?

    init(_ w: CALayer) {
        warstwa = w
        w.contentsGravity = .resizeAspect
    }

    private func nowaKlatka() -> CVPixelBuffer? {
        guard let pula else { return nil }
        var k: CVPixelBuffer?
        CVPixelBufferPoolCreatePixelBuffer(nil, pula, &k)
        return k
    }

    func podlacz(_ vlc: Vlc, _ gracz: Vlc.W) {
        let ja = Unmanaged.passUnretained(self).toOpaque()
        vlc.naFormat(gracz, { ja, chroma, szer, wys, skok, linie in
            guard let ja = ja?.pointee, let chroma, let szer, let wys, let skok, let linie else { return 0 }
            let k = Unmanaged<Klatki>.fromOpaque(ja).takeUnretainedValue()
            let opis = [kCVPixelBufferPixelFormatTypeKey: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey: Int(szer.pointee), kCVPixelBufferHeightKey: Int(wys.pointee),
                        kCVPixelBufferIOSurfacePropertiesKey: [:] as CFDictionary] as CFDictionary
            CVPixelBufferPoolCreate(nil, nil, opis, &k.pula)
            guard let p = k.nowaKlatka() else { return 0 }
            memcpy(chroma, "BGRA", 4)
            skok.pointee = UInt32(CVPixelBufferGetBytesPerRow(p))
            linie.pointee = wys.pointee
            return 1
        }, nil)
        vlc.naKlatki(gracz, { ja, plaszczyzny in
            guard let ja, let plaszczyzny, let k = Unmanaged<Klatki>.fromOpaque(ja).takeUnretainedValue().nowaKlatka() else { return nil }
            CVPixelBufferLockBaseAddress(k, [])
            plaszczyzny.pointee = CVPixelBufferGetBaseAddress(k)
            return Unmanaged.passRetained(k).toOpaque()
        }, { _, klatka, _ in
            guard let klatka else { return }
            CVPixelBufferUnlockBaseAddress(Unmanaged<CVPixelBuffer>.fromOpaque(klatka).takeUnretainedValue(), [])
        }, { ja, klatka in
            guard let ja, let klatka else { return }
            let w = Unmanaged<Klatki>.fromOpaque(ja).takeUnretainedValue().warstwa, k = Unmanaged<CVPixelBuffer>.fromOpaque(klatka).takeRetainedValue()
            DispatchQueue.main.async {
                CATransaction.begin()
                CATransaction.setDisableActions(true)
                w.contents = CVPixelBufferGetIOSurface(k)?.takeUnretainedValue()
                CATransaction.commit()
            }
        }, ja)
    }
}
