#!/usr/bin/env python3
"""ONMAKE Gear LIMITI (Max 23/11): risparmio sulla rilettura e limiti morbidi.
Hook: UserPromptSubmit (contesto troppo grande -> compattare) e PreToolUse Agent (avvisi su agenti).
Non blocca mai: avvisa Max (systemMessage) e il modello (additionalContext).
Impostazioni in ~/.config/onmake-gear/limiti.json (crea i valori mancanti):
  rilettura: completa | riassunto | note
  soglia_compatta: token di contesto oltre cui proporre /compact (riassunto e note)
  agenti_avviso: dal numero di agenti in corso in su, avvisa
  avvisa_opus: avvisa quando parte un agente Opus
Uso a mano: limiti.py mostra | limiti.py imposta chiave valore"""
import json, os, re, sys

CONF = os.path.expanduser("~/.config/onmake-gear/limiti.json")
BASE = {"profilo": "auto", "rilettura": "riassunto", "soglia_compatta": 150000, "agenti_avviso": 2, "avvisa_opus": True}
# Profili per tipo di lavoro (Max: settabili dall'utente o automatici dal tipo di lavoro).
PROFILI = {
    "leggero": {"soglia_compatta": 100000, "agenti_avviso": 1},   # correzioni, domande, letture
    "normale": {"soglia_compatta": 150000, "agenti_avviso": 2},
    "progetto": {"soglia_compatta": 250000, "agenti_avviso": 3},  # progetti, architettura, traduzioni grandi
}
PAROLE = {
    "progetto": r"progett|architettur|tradu[cz]|convers|riscriv|nuovo (modulo|editor|app)|migra",
    "leggero": r"correggi|sistema|controlla|verifica|leggi|cos.?è|perch[eé]|dove|quanto|\?\s*$",
}
AGENTI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agents")


def conf(prompt=""):
    c = dict(BASE)
    try:
        c.update(json.load(open(CONF)))
    except (OSError, ValueError):
        pass
    p = c["profilo"]
    if p == "auto":  # dal tipo di lavoro scritto nel messaggio; senza indizi resta «normale»
        p = next((k for k, rx in PAROLE.items() if re.search(rx, prompt or "", re.I)), "normale")
    if p in PROFILI and not c.get("su_misura"):
        c.update(PROFILI[p])
    c["profilo_attivo"] = p
    return c


def salva(c):
    os.makedirs(os.path.dirname(CONF), exist_ok=True)
    json.dump(c, open(CONF, "w"), indent=1)


def righe(path):
    try:
        f = open(path, errors="replace")
    except OSError:
        return
    for r in f:
        try:
            yield json.loads(r)
        except ValueError:
            continue


def contesto(path):
    """Token di contesto dell'ultima risposta: input + cache letta + cache scritta."""
    ultimo = 0
    for d in righe(path):
        if d.get("subtype") == "compact_boundary":  # dopo /compact il contesto riparte
            ultimo = 0
            continue
        m = d.get("message")
        if d.get("type") == "assistant" and isinstance(m, dict) and m.get("usage") and not d.get("isSidechain"):
            u = m["usage"]
            ultimo = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    return ultimo


def testo(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join(testo(x.get("content") if isinstance(x, dict) and "content" in x else x.get("text", "") if isinstance(x, dict) else x) for x in c)
    return ""


def agenti_in_corso(path, ore=3):
    """Agenti lanciati in background nelle ultime `ore` meno quelli con una notifica di fine.
    shortcut: chi muore senza notifica conta finché non passano `ore`; basta per un avviso morbido."""
    from datetime import datetime, timedelta, timezone
    lanciati, finiti = set(), set()
    limite = datetime.now(timezone.utc) - timedelta(hours=ore)
    for d in righe(path):
        m = d.get("message")
        if not isinstance(m, dict):
            continue
        t = testo(m.get("content"))
        try:
            recente = datetime.fromisoformat(d.get("timestamp", "").replace("Z", "+00:00")) > limite
        except ValueError:
            recente = False
        if recente:
            lanciati.update(re.findall(r"agentId: (\w+)", t))
        for tid, st in re.findall(r"<task-id>(\w+)</task-id>.*?<status>(\w+)</status>", t, re.S):
            if st in ("completed", "failed", "killed", "stopped"):
                finiti.add(tid)
    return len(lanciati - finiti)


def modello(inp):
    if inp.get("model"):
        return inp["model"]
    nome = (inp.get("subagent_type") or "").split(":")[-1]
    try:
        m = re.search(r"^model:\s*(\S+)", open(os.path.join(AGENTI, nome + ".md")).read(), re.M)
        return m.group(1) if m else "?"
    except OSError:
        return "eredita"


def esci(evento, avviso_max, al_modello):
    out = {}
    if avviso_max:
        out["systemMessage"] = "Gear: " + avviso_max
    if al_modello:
        out["hookSpecificOutput"] = {"hookEventName": evento, "additionalContext": "ONMAKE Gear: " + al_modello}
    if out:
        print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)


def hook():
    try:
        d = json.load(sys.stdin)
    except ValueError:
        sys.exit(0)
    ev, tr = d.get("hook_event_name"), d.get("transcript_path") or ""
    c = conf(d.get("prompt", ""))
    if ev == "UserPromptSubmit" and c["rilettura"] != "completa":
        n = contesto(tr)
        if n > int(c["soglia_compatta"]):
            k = f"{n // 1000}k"
            esci(ev, f"contesto a {k} token (soglia {int(c['soglia_compatta']) // 1000}k): ogni messaggio lo rilegge tutto. Scrivi /compact per ridurlo.",
                 f"il contesto è a {k} token, oltre la soglia scelta da Max. Rispondi alla richiesta e chiudi con UNA riga che proponga /compact; prima di compattare aggiorna STATO.md o il file di note del progetto.")
    if ev == "PreToolUse" and d.get("tool_name") == "Agent":
        inp = d.get("tool_input") or {}
        avvisi = []
        n = agenti_in_corso(tr)
        if n >= int(c["agenti_avviso"]):
            avvisi.append(f"ci sono già {n} agenti in corso")
        mod = modello(inp)
        if c.get("avvisa_opus") and "opus" in str(mod).lower():
            avvisi.append("questo agente è su Opus (il più caro)")
        if avvisi:
            esci(ev, "; ".join(avvisi) + ". Parte comunque.",
                 "; ".join(avvisi) + ". Non blocca: valuta se un agente in meno o un modello più basso (gear-editor, gear-medium) basta, e dillo a Max in una riga.")
    sys.exit(0)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "mostra":
        print(json.dumps(conf(" ".join(sys.argv[2:])), indent=1, ensure_ascii=False))
    elif len(sys.argv) > 3 and sys.argv[1] == "imposta":
        c, k, v = conf(), sys.argv[2], sys.argv[3]
        if k not in BASE:
            sys.exit("Chiave sconosciuta: " + ", ".join(BASE))
        c[k] = v if k in ("rilettura", "profilo") else (v.lower() in ("1", "si", "sì", "true") if k == "avvisa_opus" else int(v))
        if k in ("soglia_compatta", "agenti_avviso"):
            c["su_misura"] = True  # un numero scelto a mano vince sul profilo
        if k == "profilo":
            c.pop("su_misura", None)
        if c["profilo"] not in ("auto", *PROFILI):
            sys.exit("profilo: auto | " + " | ".join(PROFILI))
        if c["rilettura"] not in ("completa", "riassunto", "note"):
            sys.exit("rilettura: completa | riassunto | note")
        c = {x: c[x] for x in c if x != "profilo_attivo"}
        salva(c)
        print(json.dumps(c, indent=1, ensure_ascii=False))
    else:
        hook()
