// ONMAKE Gear: testo di un'immagine con Apple Vision, sul Mac, senza AI. Uscita: righe "y|x|testo".
import Vision; import AppKit
let u = URL(fileURLWithPath: CommandLine.arguments[1])
guard let im = NSImage(contentsOf: u), let cg = im.cgImage(forProposedRect: nil, context: nil, hints: nil) else { exit(1) }
let r = VNRecognizeTextRequest(); r.recognitionLevel = .accurate; r.recognitionLanguages = ["it-IT", "en-US"]
try? VNImageRequestHandler(cgImage: cg).perform([r])
print("\(cg.width)x\(cg.height)")
for o in r.results ?? [] { if let t = o.topCandidates(1).first?.string {
  let b = o.boundingBox; print(String(format: "%.3f|%.3f|%@", 1 - b.maxY, b.minX, t)) } }
