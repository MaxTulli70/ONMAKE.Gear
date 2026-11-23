#!/usr/bin/env python3
"""ONMAKE Gear INDICE (Max 23/11): indice leggero di un file .md di note.
Accanto a NOTE.md scrive NOTE.indice.md con ogni titolo e le sue righe (da-a), così il
modello legge solo l'indice e poi apre col Read (offset/limit) solo la parte che serve.
Uso: indice.py file.md [altri.md ...]"""
import os, re, sys


def indice(path):
    r = open(path, encoding="utf-8", errors="replace").read().split("\n")
    titoli = [(i + 1, len(m.group(1)), m.group(2).strip()) for i, l in enumerate(r) if (m := re.match(r"^(#{1,4})\s+(.*)", l))]
    nome = os.path.basename(path)
    out = [f"# Indice di {nome}", "",
           f"Leggi solo la sezione che serve: Read «{nome}» con offset = riga iniziale, limit = righe.", "",
           "| Sezione | Righe | Limit |", "|---|---|---|"]
    for k, (riga, liv, t) in enumerate(titoli):
        fine = next((s[0] - 1 for s in titoli[k + 1:] if s[1] <= liv), len(r))
        out.append(f"| {'  ' * (liv - 1)}{t.replace('|', '/')} | {riga}-{fine} | {fine - riga + 1} |")
    dest = re.sub(r"\.md$", "", path) + ".indice.md"
    open(dest, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return dest, len(titoli)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in sys.argv[1:]:
        d, n = indice(p)
        print(f"{d}: {n} sezioni")
