import AVFoundation
import AppKit
import VideoToolbox
let rej = CommandLine.arguments[1] == "1"
if rej, #available(macOS 11, *) { VTRegisterSupplementalVideoDecoderIfAvailable(kCMVideoCodecType_AV1) }
print("sprzet AV1:", VTIsHardwareDecodeSupported(kCMVideoCodecType_AV1), "rejestracja:", rej)
for f in CommandLine.arguments.dropFirst(2) {
    let a = AVURLAsset(url: URL(fileURLWithPath: f)), i = AVPlayerItem(asset: a), p = AVPlayer(playerItem: i)
    let o = AVPlayerItemVideoOutput(pixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
    i.add(o); p.play()
    var klatki = 0, k = Date().addingTimeInterval(8)
    while Date() < k { RunLoop.main.run(until: Date().addingTimeInterval(0.02)); let t = p.currentTime(); if o.hasNewPixelBuffer(forItemTime: t), o.copyPixelBuffer(forItemTime: t, itemTimeForDisplay: nil) != nil { klatki += 1 } }
    print(f, "playable", a.isPlayable, "stan", i.status.rawValue, "czas", p.currentTime().seconds, "klatki", klatki, "blad", i.error.map { "\($0)" } ?? "-", "sciezki", a.tracks.map { "\($0.mediaType.rawValue) \($0.isPlayable) \($0.isDecodable)" })
}
