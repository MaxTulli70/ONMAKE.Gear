"""ONMAKE Gear RIDOTTE: le righe di una trascrizione ridotte ai soli dati che servono a barra e pannello.
Una chat lunga supera i 500 MB e la barra la rileggeva tutta a ogni aggiornamento (4 secondi): qui il già letto
resta in ~/.config/onmake-gear/letto e si leggono solo le righe nuove."""
import json, os, re, time

BASE = os.path.expanduser(os.environ.get("GEAR_LETTO", "~/.config/onmake-gear/letto"))
SOGLIA = 5_000_000  # sotto questa misura leggere tutto costa meno che tenere una copia
PASSI = ("TodoWrite", "TaskCreate", "TaskUpdate")
FINITI = re.compile(r"<task-id>(\w+)</task-id>.*?<status>(?:completed|failed|killed|stopped)</status>", re.S)


def riduci(riga):
    """t ora, u testo dell'utente, s strumenti usati, p elenco dei passi, v token, m modello, i id, n agenti finiti."""
    try:
        d = json.loads(riga)
    except ValueError:
        return None
    if not isinstance(d, dict):
        return None
    x = {"t": d["timestamp"]} if d.get("timestamp") else {}
    if b"<task-id>" in riga:
        n = FINITI.findall(riga.decode("utf-8", "replace").replace("\\n", "\n"))
        if n:
            x["n"] = n
    m = d.get("message")
    if not isinstance(m, dict):
        return x or None
    c = m.get("content")
    if d.get("type") == "user" and not d.get("isMeta") and not d.get("isSidechain"):
        if isinstance(c, str):  # l'app mette blocchi di sistema prima del testo: via prima di decidere
            c = re.sub(r"^\s*(<([a-z-]+)[^>]*>.*?</\2>\s*)+", "", c, flags=re.S)
        tipi = [b.get("type") for b in c if isinstance(b, dict)] if isinstance(c, list) else []
        if (isinstance(c, str) and c.strip() and not c.startswith("<")) or ("text" in tipi and "tool_result" not in tipi):
            testo = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
            testo = re.sub(r"<([a-z-]+)[^>]*>.*?</\1>", " ", testo, flags=re.S)
            x["u"] = next((r.strip()[:200] for r in testo.splitlines() if r.strip() and not r.strip().startswith("<")), "")
    elif d.get("type") == "assistant":
        usi = [b for b in c if isinstance(b, dict) and b.get("type") == "tool_use"] if isinstance(c, list) else []
        if usi:
            x["s"] = len(usi)
        p = [(b["name"], b["input"]) for b in usi if b.get("name") in PASSI and isinstance(b.get("input"), dict)
             and (b["name"] != "TodoWrite" or isinstance(b["input"].get("todos"), list))]
        if p:
            x["p"] = p
        u = m.get("usage")
        if u:
            x["v"] = [u.get(k) or 0 for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")]
            x["i"] = m.get("id") or d.get("uuid")
            if m.get("model") and m["model"] != "<synthetic>":
                x["m"] = m["model"]
    return x or None


def _tutte(b):
    return [x for r in b.split(b"\n") if r and (x := riduci(r))]


def ridotte(path):
    try:
        import fcntl
        grande = os.path.getsize(path)
        if grande < SOGLIA:
            raise ImportError
    except ImportError:  # file piccolo, o Windows: si legge tutto
        with open(path, "rb") as f:
            return _tutte(f.read())
    os.makedirs(BASE, mode=0o700, exist_ok=True)
    copia = os.path.join(BASE, os.path.basename(path)[:-6] + ".v2.jsonl")
    with open(os.open(copia, os.O_RDWR | os.O_CREAT, 0o600), "r+b") as f:
        fcntl.flock(f, fcntl.LOCK_EX)  # barra e pannello leggono la stessa chat
        b = f.read()
        if not b:
            _pulisci()
        # ogni aggiunta finisce con una riga {"fino": byte letti}: quello che viene dopo l'ultima è un'aggiunta interrotta
        k = b.rfind(b'{"fino"')
        fine = b.find(b"\n", k) + 1 if k >= 0 else 0
        da = json.loads(b[k:fine])["fino"] if fine else 0
        if da > grande:  # trascrizione sostituita
            da = fine = 0
        # una lettura sola di tutto l'elenco: riga per riga costa il triplo
        righe = json.loads(b"[" + b",".join(r for r in b[:fine].split(b"\n") if r and not r.startswith(b'{"fino"')) + b"]")
        f.seek(fine)
        f.truncate()
        with open(path, "rb") as g:
            g.seek(da)
            while True:
                n = g.read(64 << 20)
                taglio = n.rfind(b"\n") + 1
                if not taglio:
                    if len(n) < 64 << 20:
                        break  # ultima riga ancora in scrittura
                    n += g.readline()
                    taglio = len(n)
                nuove = _tutte(n[:taglio])
                da += taglio
                g.seek(da)
                f.write(b"".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")).encode("utf-8", "replace") + b"\n" for x in nuove) + b'{"fino":%d}\n' % da)
                righe += nuove
    return righe


def _pulisci():
    """Via le copie non usate da un mese: si rifanno da sole."""
    for n in os.listdir(BASE):
        p = os.path.join(BASE, n)
        if n.endswith(".jsonl") and time.time() - os.path.getmtime(p) > 30 * 86400:
            os.remove(p)
