#!/usr/bin/env python3
"""Prove di Gear: python3 scripts/prova.py"""
import json, os, subprocess, sys, tempfile
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import coda, limiti, salva_chat
from datetime import datetime, timezone

ORA = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
def u(t): return {"type": "user", "timestamp": ORA, "message": {"content": t}}
def a(n, c=()): return {"type": "assistant", "timestamp": ORA, "message": {"content": list(c), "usage": {"input_tokens": n}}}
CONFINE = {"type": "system", "subtype": "compact_boundary", "timestamp": ORA}

with tempfile.TemporaryDirectory() as d:
    def scrivi(nome, righe):
        p = os.path.join(d, nome)
        open(p, "w", encoding="utf-8").write("\n".join(json.dumps(r, ensure_ascii=False) for r in righe) + "\n")
        return p
    # lettura dal fondo = lettura normale al contrario, con pezzi più piccoli delle righe
    p = scrivi("x.jsonl", [u("città è più " * 9), CONFINE, a(7), u("")])
    for coda.PEZZO in (1, 7, 64, 1 << 20):
        assert list(coda.dal_fondo(p)) == open(p, "rb").read().split(b"\n")[::-1], coda.PEZZO
    assert list(coda.dal_fondo(d + "/manca")) == []
    # contesto
    assert limiti.contesto(p) == 7
    assert limiti.contesto(scrivi("y.jsonl", [a(9), CONFINE, u("x")])) == 0
    assert limiti.contesto(scrivi("z.jsonl", [a(9), u('parla di "compact_boundary"')])) == 9
    # agenti: uno finito, uno in corso
    assert limiti.agenti_in_corso(scrivi("g.jsonl", [u("agentId: aa1"), u("agentId: bb2"), u("<task-id>aa1</task-id> <status>completed</status>")])) == 1
    # l'avviso arriva prima della compattazione automatica
    assert limiti.soglia_avviso({"soglia_compatta": 400000}) == 240000
    # workflow: un agente senza modello, uno con
    assert limiti.workflow_su_chat({"script": "agent('a'); agent('b', {model: 'haiku'})"}) == 1
    assert limiti.workflow_su_chat({"script": "agent('b', {agentType: 'x'})"}) == 0
    # parti: solo dopo l'ultima compattazione, in ordine, un file per chat
    tr = scrivi("12345678-abc.jsonl", [u("vecchia"), CONFINE, u("prima"), u("Another Claude session sent a message"), a(1, [{"type": "tool_use", "name": "Edit", "input": {"file_path": "f.py"}}]), u("seconda")])
    assert salva_chat.estrai(tr) == (["prima", "seconda"], ["f.py"])
    for _ in range(2):
        subprocess.run([sys.executable, QUI + "/salva_chat.py"], input=json.dumps({"transcript_path": tr, "cwd": d}), text=True, check=True, capture_output=True)
    t = open(d + "/GEAR-CHAT/12345678.md", encoding="utf-8").read()
    assert "## Parte 2" in t and "vecchia" not in t and os.path.exists(d + "/GEAR-CHAT/12345678.indice.md")
r = subprocess.run(["sh", QUI + "/regola.sh"], text=True, check=True, capture_output=True).stdout
assert len(r.encode()) < 4500 and QUI in r, len(r.encode())
v = json.load(open(QUI + "/../.claude-plugin/plugin.json"))["version"]
assert f"const VERSIONE = '{v}'" in open(QUI + "/../hooks/band/register.tsx", encoding="utf-8").read(), "versione della barra diversa dal plugin"
print("prove passate, versione", v)
