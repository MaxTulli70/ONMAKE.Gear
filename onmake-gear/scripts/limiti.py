#!/usr/bin/env python3
"""ONMAKE Gear LIMITI (Max 23/11): risparmio sulla rilettura e limiti morbidi.
Hook: UserPromptSubmit (contesto troppo grande -> compattare) e PreToolUse Agent (avvisi su agenti).
Non blocca mai: avvisa Max (systemMessage) e il modello (additionalContext).
Impostazioni in ~/.config/onmake-gear/limiti.json (crea i valori mancanti):
  rilettura: completa | riassunto | note
  soglia_compatta: token di contesto oltre cui proporre /compact (riassunto e note)
  agenti_avviso: dal numero di agenti in corso in su, avvisa
  avvisa_opus: avvisa quando parte un agente Opus
Uso a mano: limiti.py mostra | limiti.py imposta chiave valore | limiti.py compatta-auto
compatta-auto (Max 5/12): la chat si compatta da sola alla soglia (autoCompactWindow di Claude Code,
da 100000 a 1000000, anche per modello in modelSettings); ogni parte resta a foto numerate (foto.py).
L'avviso sul contesto arriva al 60% della soglia, poi ogni +gradino."""
import json, os, re, sys

from coda import confine, dal_fondo, leggi

CONF = os.path.expanduser("~/.config/onmake-gear/limiti.json")
BASE = {"profilo": "auto", "rilettura": "riassunto", "soglia_compatta": 120000, "gradino": 60000, "uscita_lunga": 20000, "agenti_avviso": 2, "avvisa_opus": True}
# Profili per tipo di lavoro (Max: settabili dall'utente o automatici dal tipo di lavoro).
PROFILI = {
    "leggero": {"soglia_compatta": 100000, "agenti_avviso": 1},   # correzioni, domande, letture
    "normale": {"soglia_compatta": 120000, "agenti_avviso": 2},
    "progetto": {"soglia_compatta": 180000, "agenti_avviso": 3},  # progetti, architettura, traduzioni grandi
}
PAROLE = {
    "progetto": r"progett|architettur|tradu[cz]|convers|riscriv|nuovo (modulo|editor|app)|migra",
    "leggero": r"correggi|sistema|controlla|verifica|leggi|cos.?è|perch[eé]|dove|quanto|\?\s*$",
}
AGENTI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agents")


IMPOSTAZIONI = os.path.expanduser("~/.claude/settings.json")


def compatta_auto(soglia):
    """Scrive la soglia come autoCompactWindow: in cima e per ogni modello già elencato."""
    w = max(100000, min(1000000, int(soglia)))
    try:
        s = json.load(open(IMPOSTAZIONI, encoding="utf-8"))
    except (OSError, ValueError):
        return None  # impostazioni illeggibili: non si tocca niente
    s["autoCompactWindow"] = w
    for m in (s.get("modelSettings") or {}).values():
        if isinstance(m, dict):
            m["autoCompactWindow"] = w
    tmp = IMPOSTAZIONI + ".gear"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, IMPOSTAZIONI)
    return w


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


def contesto(path):
    """Token di contesto dell'ultima risposta: input + cache letta + cache scritta. Dopo /compact riparte da 0."""
    for r in dal_fondo(path):
        if confine(r):
            return 0
        if b'"usage"' not in r:
            continue
        d = leggi(r) or {}
        m = d.get("message")
        if d.get("type") == "assistant" and isinstance(m, dict) and m.get("usage") and not d.get("isSidechain"):
            return sum(m["usage"].get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    return 0


def soglia_avviso(c):
    """La compattazione automatica scatta poco prima della soglia, quindi un avviso alla soglia non arrivava mai."""
    return int(c["soglia_compatta"]) * 6 // 10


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
    for r in dal_fondo(path):
        d = leggi(r)
        if not d:
            continue
        try:
            if datetime.fromisoformat(d.get("timestamp", "").replace("Z", "+00:00")) < limite:
                break  # più indietro è tutto più vecchio
        except (ValueError, AttributeError):
            pass
        m = d.get("message")
        if not isinstance(m, dict):
            continue
        t = testo(m.get("content"))
        lanciati.update(re.findall(r"agentId: (\w+)", t))
        for tid, st in re.findall(r"<task-id>(\w+)</task-id>.*?<status>(\w+)</status>", t, re.S):
            if st in ("completed", "failed", "killed", "stopped"):
                finiti.add(tid)
    return len(lanciati - finiti)


def nuovo_gradino(tr, k):
    """True se il gradino k non è ancora stato avvisato per questa chat (dopo /compact il contesto scende e riparte)."""
    f = os.path.join(os.path.dirname(CONF), "gradini.json")
    try:
        st = json.load(open(f))
    except (OSError, ValueError):
        st = {}
    chiave = os.path.basename(tr)
    if st.get(chiave, -1) >= k:
        return False
    st[chiave] = k
    os.makedirs(os.path.dirname(f), exist_ok=True)
    json.dump(dict(list(st.items())[-50:]), open(f, "w"))
    return True


def reset_gradino(tr):
    f = os.path.join(os.path.dirname(CONF), "gradini.json")
    try:
        st = json.load(open(f)); st.pop(os.path.basename(tr), None); json.dump(st, open(f, "w"))
    except (OSError, ValueError):
        pass


def modello(inp):
    if inp.get("model"):
        return inp["model"]
    nome = (inp.get("subagent_type") or "").split(":")[-1]
    try:
        m = re.search(r"^model:\s*(\S+)", open(os.path.join(AGENTI, nome + ".md")).read(), re.M)
        return m.group(1) if m else "?"
    except OSError:
        return "eredita"


def workflow_su_chat(inp):
    """Quante chiamate agent() dello script non dicono né model né agentType: girano sul modello della chat."""
    sc = inp.get("script") or ""
    if not sc and inp.get("scriptPath"):
        try:
            sc = open(inp["scriptPath"], encoding="utf-8", errors="replace").read()
        except OSError:
            return 0
    # shortcut: conta le parole, non analizza il JavaScript; basta per un avviso che non blocca
    return max(0, len(re.findall(r"\bagent\(", sc)) - len(re.findall(r"\b(?:model|agentType)\s*:", sc)))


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
        s0, g = soglia_avviso(c), int(c["gradino"])
        if n <= s0:
            reset_gradino(tr)
        if n > s0 and nuovo_gradino(tr, (n - s0) // g):  # a gradini: un avviso a soglia, poi ogni +gradino
            k = f"{n // 1000}k"
            esci(ev, f"contesto a {k} token: ogni messaggio lo rilegge tutto. Se il lavoro in corso è finito, scrivi /compact (da sola la chat si compatta a {int(c['soglia_compatta']) // 1000}k).",
                 f"il contesto è a {k} token. Rispondi alla richiesta; solo se il lavoro è finito, chiudi con UNA riga che proponga /compact, dopo aver aggiornato STATO.md o le note del progetto.")
    if ev == "PostToolUse":
        r = d.get("tool_response")
        k = len(r if isinstance(r, str) else json.dumps(r, ensure_ascii=False))
        if isinstance(r, dict) and r.get("type") == "image":
            sys.exit(0)  # la lunghezza è quella del file codificato, non i token: una foto ne costa al massimo qualche migliaio
        if k > int(c["uscita_lunga"]):
            esci(ev, f"l'ultimo risultato ({d.get('tool_name')}) è di circa {k // 4000}k token e resta nella chat.",
                 f"l'ultimo risultato è lungo (~{k // 4000}k token) e verrà riletto a ogni messaggio. D'ora in poi limita l'uscita (head, grep, offset/limit, -q) e leggi solo la parte che serve.")
        sys.exit(0)
    if ev == "PreToolUse" and d.get("tool_name") == "Workflow":
        n = workflow_su_chat(d.get("tool_input") or {})
        if n:
            esci(ev, f"workflow con {n} tipi di agente sul modello della chat. Parte comunque.",
                 f"in questo workflow {n} chiamate agent() non indicano il modello e usano quello della chat, di solito il più caro. Nel prossimo script metti agentType 'onmake-gear:gear-…' o model 'haiku'/'sonnet' per letture, controlli e modifiche note; lascia Opus solo a progetto e giudizi difficili.")
        sys.exit(0)
    if ev == "PreToolUse" and d.get("tool_name") == "Agent":
        inp = d.get("tool_input") or {}
        avvisi = []
        n = agenti_in_corso(tr)
        if n >= int(c["agenti_avviso"]):
            avvisi.append(f"ci sono già {n} agenti in corso")
        mod = modello(inp)
        if c.get("avvisa_opus") and "opus" in str(mod).lower():
            avvisi.append("questo agente è su Opus (il più caro)")
        elif mod == "eredita" and inp.get("subagent_type") in (None, "general-purpose", "claude"):
            avvisi.append("questo agente usa il modello della chat")
        if avvisi:
            esci(ev, "; ".join(avvisi) + ". Parte comunque.",
                 "; ".join(avvisi) + ". Non blocca: valuta se un agente in meno o un modello più basso (gear-editor, gear-medium) basta, e dillo a Max in una riga.")
    sys.exit(0)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "mostra":
        print(json.dumps(conf(" ".join(sys.argv[2:])), indent=1, ensure_ascii=False))
    elif len(sys.argv) > 1 and sys.argv[1] == "compatta-auto":
        w = compatta_auto(sys.argv[2] if len(sys.argv) > 2 else conf()["soglia_compatta"])
        print(f"la chat si compatta da sola a {w} token" if w else "impostazioni di Claude Code illeggibili: niente cambiato")
    elif len(sys.argv) > 3 and sys.argv[1] == "imposta":
        c, k, v = conf(), sys.argv[2], sys.argv[3]
        if k not in BASE:
            sys.exit("Chiave sconosciuta: " + ", ".join(BASE))
        c[k] = v if k in ("rilettura", "profilo") else (v.lower() in ("1", "si", "sì", "true") if k == "avvisa_opus" else int(v))
        if k in ("soglia_compatta", "agenti_avviso", "gradino", "uscita_lunga"):
            c["su_misura"] = True  # un numero scelto a mano vince sul profilo
        if k == "profilo":
            c.pop("su_misura", None)
        if c["profilo"] not in ("auto", *PROFILI):
            sys.exit("profilo: auto | " + " | ".join(PROFILI))
        if c["rilettura"] not in ("completa", "riassunto", "note"):
            sys.exit("rilettura: completa | riassunto | note")
        c = {x: c[x] for x in c if x != "profilo_attivo"}
        salva(c)
        if k in ("soglia_compatta", "profilo"):
            compatta_auto(conf()["soglia_compatta"])
        print(json.dumps(c, indent=1, ensure_ascii=False))
    else:
        hook()
