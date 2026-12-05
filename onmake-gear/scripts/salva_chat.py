#!/usr/bin/env python3
"""ONMAKE Gear SALVA CHAT (Max 23/11, idea da billion-context MIT, senza proxy né AI).
Hook PreCompact: prima di /compact estrae dalla trascrizione, in locale, i messaggi di Max
e i file toccati (Edit/Write/comandi) e li accoda a GEAR-CHAT.md nella cartella di lavoro,
così i dettagli restano consultabili dopo la compattazione (leggere con indice.py)."""
import json, os, re, subprocess, sys
from datetime import datetime


def righe(p):
    for r in open(p, errors="replace"):
        try:
            yield json.loads(r)
        except ValueError:
            pass


def estrai(path):
    msg, file, ultimo = [], [], 0
    tutte = list(righe(path))
    for i, d in enumerate(tutte):  # solo dopo l'ultima compattazione
        if d.get("subtype") == "compact_boundary":
            ultimo = i
    for d in tutte[ultimo:]:
        m = d.get("message") or {}
        c = m.get("content")
        if d.get("type") == "user" and not d.get("isSidechain"):
            t = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c or [] if isinstance(x, dict) and x.get("type") == "text")
            t = re.sub(r"<[^>]+>.*?</[^>]+>", "", t, flags=re.S).strip()
            if t and not t.startswith("[") and len(t) < 2000:
                msg.append(t.replace("\n", " ")[:300])
        if d.get("type") == "assistant" and isinstance(c, list):
            for x in c:
                if isinstance(x, dict) and x.get("type") == "tool_use":
                    inp = x.get("input") or {}
                    f = inp.get("file_path") or (inp.get("description") if x.get("name") == "Bash" else None)
                    if f and f not in file:
                        file.append(f)
    return msg, file


def main():
    try:
        d = json.load(sys.stdin)
    except ValueError:
        sys.exit(0)
    tr, cwd = d.get("transcript_path"), d.get("cwd") or os.getcwd()
    if not tr or not os.path.exists(tr):
        sys.exit(0)
    msg, file = estrai(tr)
    if not msg:
        sys.exit(0)
    msg = list(dict.fromkeys(msg))  # i promemoria ripetuti (cron, loop) una volta sola
    dest = os.path.join(cwd, "GEAR-CHAT.md")
    vecchio = open(dest, encoding="utf-8", errors="replace").read() if os.path.exists(dest) else ""
    n = len(re.findall(r"^## (Parte|Chat compattata)", vecchio, flags=re.M)) + 1
    titolo = re.sub(r"[#|\[\]]", "", msg[-1])[:70].strip()
    out = [f"\n## Parte {n} · {datetime.now():%d/%m/%Y %H:%M} · {titolo}", "", "### Richieste di Max"]
    out += [f"- {m}" for m in msg] + ["", "### File e comandi toccati"] + [f"- {f}" for f in file[-60:]]
    open(dest, "a", encoding="utf-8").write("\n".join(out) + "\n")
    # Max 5/12: la chat divisa in parti, con l'indice, per rileggere solo la parte che serve.
    subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "indice.py"), dest], cwd=cwd, capture_output=True)
    print(json.dumps({"systemMessage": f"Gear: parte {n} salvata in GEAR-CHAT.md ({len(msg)} richieste, {len(file)} file), indice in GEAR-CHAT.indice.md."}, ensure_ascii=False))


if __name__ == "__main__":
    main()
