#!/usr/bin/env python3
"""ONMAKE Gear DOCUMENTO (Max 23/11): PDF, DOCX, XLSX, PPTX -> .md leggero con Microsoft MarkItDown (MIT), in locale, senza AI.
Uso: documento.py file.pdf [altri...] -> scrive file.pdf.md.
shortcut: serve MarkItDown (in ~/.local/share/markitdown o nel PATH); per le immagini usare immagine.py (MarkItDown lì userebbe un'AI)."""
import os, shutil, subprocess, sys
BIN = os.path.expanduser("~/.local/share/markitdown/bin/markitdown")
if not os.path.exists(BIN):
    BIN = shutil.which("markitdown") or sys.exit("Serve MarkItDown / MarkItDown is required: pipx install 'markitdown[all]'")
for p in sys.argv[1:] or sys.exit(__doc__):
    if p.lower().endswith((".png", ".jpg", ".jpeg", ".heic", ".gif", ".webp", ".tiff")):
        print(f"{p}: immagine, usa immagine.py"); continue
    out = subprocess.run([BIN, p], capture_output=True, text=True, timeout=300)
    if out.returncode:
        print(f"{p}: errore {out.stderr.strip()[-200:]}"); continue
    open(p + ".md", "w", encoding="utf-8").write(out.stdout)
    print(f"{p}.md: ~{len(out.stdout) // 4} token")
