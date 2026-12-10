// screen-ocr.swift — OCR a folder of frames with Apple Vision (macOS only), for finding what's legible
// on a filmed screen (sensitive-data scans: names, $ figures, phone numbers, keys).
//
//   swift workflows/screen-ocr.swift <frames_dir> > ocr.jsonl
//
// One JSON line per frame: {"file": "...", "lines": [{"text", "conf", "box": [x, y, w, h]}]}
// box is normalized 0–1 with origin TOP-left. Frames are processed in filename order.
// Vision's "accurate" recognizer reads soft/filmed text far better than tesseract; anything it
// reads at conf >= 0.5 should be treated as legible to a viewer pausing the video.
import Foundation
import Vision
import AppKit

let dir = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "."
let fm = FileManager.default
let files = (try? fm.contentsOfDirectory(atPath: dir))?.filter {
    $0.lowercased().hasSuffix(".jpg") || $0.lowercased().hasSuffix(".png")
}.sorted() ?? []

for f in files {
    let url = URL(fileURLWithPath: dir).appendingPathComponent(f)
    guard let img = NSImage(contentsOf: url),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = false
    req.minimumTextHeight = 0.0
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    try? handler.perform([req])
    var lines: [[String: Any]] = []
    for obs in req.results ?? [] {
        guard let top = obs.topCandidates(1).first else { continue }
        let b = obs.boundingBox
        lines.append(["text": top.string, "conf": Double(top.confidence),
                      "box": [b.minX, 1 - b.maxY, b.width, b.height].map { Double(round($0 * 10000) / 10000) }])
    }
    let rec: [String: Any] = ["file": f, "lines": lines]
    if let d = try? JSONSerialization.data(withJSONObject: rec), let s = String(data: d, encoding: .utf8) {
        print(s)
        fflush(stdout)
    }
}
