#!/usr/bin/env python3
"""Prove di Gear: python3 scripts/prova.py"""
import json, os, shutil, subprocess, sys, tempfile
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
TMP = os.environ["GEAR_FOTO"] = tempfile.mkdtemp()
os.environ["GEAR_LETTO"] = TMP + "/letto"
import coda, foto, limiti, plugin, ridotte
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
    # una foto non fa scattare l'avviso «risultato lungo», un testo lungo sì
    for r, atteso in (({"type": "image", "file": {"base64": "x" * 90000}}, False), ("x" * 90000, True)):
        o = subprocess.run([sys.executable, QUI + "/limiti.py"], input=json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Read", "tool_response": r}), text=True, capture_output=True).stdout
        assert bool(o) == atteso
    assert foto.valore('(seguito) non toccare mai') == 3 and foto.valore('non toccare mai') == 5
    for t, v in (("Rule: never change it", 5), ("don't touch the site", 5), ("I don't know", 3), ("ne change jamais", 5), ("Decision: 5 seconds", 4), ("how does it work?", 3), ("come funziona?", 3)):
        assert foto.valore(t) == v, t
    # lettura ridotta: a pezzi, con una riga a metà o un'aggiunta interrotta, dà lo stesso della lettura intera
    prima = [u("<x>s</x>fai"), u("<x>solo sistema</x>"), a(5, [{"type": "tool_use", "name": "TodoWrite", "input": {"todos": [{"status": "pending"}]}}])]
    p = scrivi("r.jsonl", prima)
    intera = ridotte.ridotte(p)
    assert [x.get("u") for x in intera] == ["fai", None, None] and intera[2]["v"][0] == 5 and intera[2]["s"] == 1, intera
    ridotte.SOGLIA = 0
    norm = lambda x: json.loads(json.dumps(x))
    assert norm(ridotte.ridotte(p)) == norm(intera)
    meta = json.dumps(a(8))
    open(p, "a").write(meta[:20])
    assert norm(ridotte.ridotte(p)) == norm(intera), "riga a metà"
    open(p, "a").write(meta[20:] + "\n")
    open(TMP + "/letto/r.v2.jsonl", "a").write('{"t":"interr')
    for _ in (1, 2):
        assert [x.get("v", [0])[0] for x in ridotte.ridotte(p)] == [0, 0, 5, 8], "niente buchi né doppioni"
    scrivi("r.jsonl", prima[:1])
    assert len(ridotte.ridotte(p)) == 1, "trascrizione sostituita"
    # pannello: i dollari si vedono solo con i prezzi scritti dall'utente
    os.makedirs(d + "/.claude/projects/p")
    shutil.copy(scrivi("pan.jsonl", [u("fai"), dict(a(5), message=dict(a(5)["message"], model="claude-opus-5-6"))]), d + "/.claude/projects/p/x.jsonl")
    for prezzi, atteso in ((d + "/manca.json", False), (scrivi("prezzi.json", [{}]), True)):
        q = d + "/p.html"
        subprocess.run([sys.executable, QUI + "/pannello.py", "--cartella", d, "--sessione", "x", "--html", q], env=dict(os.environ, HOME=d, GEAR_PREZZI=prezzi), check=True, capture_output=True)
        t = open(q, encoding="utf-8").read()
        assert ("$" in t) == ("Opus (" in t) == atteso and "token usati" in t, prezzi
    # foto: solo dopo l'ultima compattazione, un argomento per messaggio, segreti coperti, numeri che continuano
    u2 = lambda t: dict(u(t), origin={"kind": "human"})
    tr = scrivi("12345678-abc.jsonl", [u2("vecchia"), CONFINE, u2("non toccare mai il sito"), u("Another Claude session sent a message"),
        a(1, [{"type": "text", "text": "ok\n" * 90}, {"type": "tool_use", "name": "Edit", "input": {"file_path": "f.py"}}]),
        {"type": "attachment", "timestamp": ORA, "attachment": {"type": "queued_command", "origin": {"kind": "human"}, "prompt": "la password è Abc123!x"}}])
    for giro in (1, 2, 3):
        if giro == 2:  # il riassunto si prepara prima: «in mezzo» arriva dopo la foto e prima della compattazione
            with open(tr, "a", encoding="utf-8") as f:
                f.writelines(json.dumps(x) + "\n" for x in (u2("in mezzo"), CONFINE, u2("dopo")))
        subprocess.run([sys.executable, QUI + "/foto.py"], input=json.dumps({"hook_event_name": "PreCompact", "transcript_path": tr, "cwd": d}), text=True, check=True, capture_output=True)
    c = TMP + "/12345678"
    cat = foto.leggi_catalogo(c)
    tutto = "".join(open(f"{c}/{x[0]}.txt", encoding="utf-8").read() for x in cat) + open(c + "/catalogo.txt", encoding="utf-8").read()
    assert [x[0] for x in cat] == [f"{i + 1:03d}" for i in range(len(cat))] and len(cat) == 3, cat
    assert tutto.count("UTENTE: in mezzo") == tutto.count("UTENTE: dopo") == tutto.count("UTENTE: non toccare") == 1, "niente buchi e niente doppioni"
    assert cat[0][1] == "5" and "vecchia" not in tutto and "Another" not in tutto and "Edit: f.py" in tutto
    assert "Abc123" not in tutto and "•••" in tutto
    r = subprocess.run([sys.executable, QUI + "/foto.py", "valore", c, "1", "2"], capture_output=True, text=True)
    assert r.returncode and foto.leggi_catalogo(c)[0][1] == "5", "un 5 non si abbassa"
    assert cat[0][0] + "|5" in foto.promemoria(c)
r = subprocess.run(["sh", QUI + "/regola.sh"], text=True, check=True, capture_output=True).stdout
assert len(r.encode()) < 5600 and QUI in r, len(r.encode())
v = json.load(open(QUI + "/../.claude-plugin/plugin.json"))["version"]
# plugin: accendere e spegnere cambia solo quella voce
with tempfile.TemporaryDirectory() as d:
    plugin.IMP = d + "/settings.json"
    json.dump({"model": "x", "enabledPlugins": {"a@b": True}}, open(plugin.IMP, "w"))
    plugin.cambia(["zoominfo"], False)
    assert plugin.leggi() == {"model": "x", "enabledPlugins": {"a@b": True, "zoominfo@inline": False}}
    plugin.cambia(["zoominfo"], True)
    assert plugin.leggi() == {"model": "x", "enabledPlugins": {"a@b": True}}
assert f"const VERSIONE = '{v}'" in open(QUI + "/../hooks/band/register.tsx", encoding="utf-8").read(), "versione della barra diversa dal plugin"
shutil.rmtree(TMP)
print("prove passate, versione", v)
