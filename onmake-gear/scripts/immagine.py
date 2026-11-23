#!/usr/bin/env python3
"""ONMAKE Gear IMMAGINE (Max 23/11): immagine -> .md leggero con OCR del Mac (Apple Vision), senza AI.
Uso: immagine.py file.png [altri...]  -> scrive file.png.md (testi in ordine di lettura, raggruppati per riga).
shortcut: solo testo e posizione, niente colori o forme; per la grafica si apre l'immagine vera."""
import os, subprocess, sys, tempfile
QUI = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.expanduser("~/.config/onmake-gear/ocr")


def ocr(path):
    src = os.path.join(QUI, "ocr.swift")
    if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(src):
        os.makedirs(os.path.dirname(BIN), exist_ok=True)
        subprocess.run(["swiftc", "-Onone", src, "-o", BIN], check=True, capture_output=True)
    tmp = tempfile.mktemp(suffix=".png")  # shortcut: riduce a 2000px, le immagini enormi bloccano Vision; sotto i 2000px il testo piccolo si legge ancora
    subprocess.run(["sips", "-Z", "2000", path, "--out", tmp], capture_output=True)
    try:
        out = subprocess.run([BIN, tmp if os.path.exists(tmp) else path], capture_output=True, text=True, check=True, timeout=180).stdout.splitlines()
    finally:
        if os.path.exists(tmp): os.remove(tmp)
    return out[0], [(float(y), float(x), t) for y, x, t in (l.split("|", 2) for l in out[1:])]


def md(path):
    dim, voci = ocr(path)
    voci.sort()
    righe, cur, y0 = [], [], -1
    for y, x, t in voci:
        if cur and y - y0 > 0.012:  # nuova riga visiva
            righe.append(cur); cur = []
        cur.append((x, t)); y0 = y
    if cur:
        righe.append(cur)
    out = [f"# {os.path.basename(path)} ({dim}, testo OCR del Mac)", ""]
    for r in righe:
        r.sort()
        zona = "sx" if r[0][0] < 0.33 else "centro" if r[0][0] < 0.66 else "dx"
        out.append(f"- [{zona}] " + "  ·  ".join(t for _, t in r))
    dest = path + ".md"
    open(dest, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return dest, len(voci)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in sys.argv[1:]:
        d, n = md(p)
        print(f"{d}: {n} testi, ~{os.path.getsize(d) // 4} token")
