#!/usr/bin/env python3
"""ONMAKE Gear PLUGIN (Max 1/1/2027): i plugin dell'account restano caricati ma spenti, e li accende l'AI quando servono.
Un plugin acceso mette nomi e istruzioni nel contesto di ogni chat, riletti a ogni chiamata.
Uso: plugin.py cerca parola… | accendi nome… | spegni nome… | spegni-tutti | stato
cerca trova le skill anche nei plugin spenti e dice il file da leggere: la skill si usa subito, senza accendere.
accendi serve per i connettori e gli agenti del plugin, dalla prossima chat (o dopo il riavvio dell'app)."""
import glob, json, os, re, shutil, sys

IMP = os.path.expanduser("~/.claude/settings.json")
APP = os.path.expanduser("~/Library/Application Support/Claude/local-agent-mode-sessions/*/*/rpm/manifest.json")
SEMPRE = {"security-guidance", "stackhawk-hawkscan", "hawkscan"}  # protezioni: le spegne solo l'utente


def account():
    """nome -> cartella dei plugin che l'app passa alle chat."""
    out = {}
    for m in sorted(glob.glob(APP), key=os.path.getmtime):
        for p in json.load(open(m, encoding="utf-8")).get("plugins", []):
            c = os.path.join(os.path.dirname(m), p["id"])
            try:
                out[json.load(open(c + "/.claude-plugin/plugin.json", encoding="utf-8"))["name"]] = c
            except (OSError, ValueError, KeyError):
                continue
    return out


def leggi():
    return json.load(open(IMP, encoding="utf-8"))  # illeggibile: si ferma qui, non si riscrive


def cambia(nomi, acceso):
    s = leggi()
    e = s.setdefault("enabledPlugins", {})
    for n in nomi:
        if acceso:
            e.pop(n + "@inline", None)
        else:
            e[n + "@inline"] = False
    if not os.path.exists(IMP + ".prima-plugin-gear"):
        shutil.copy2(IMP, IMP + ".prima-plugin-gear")
    with open(IMP + ".gear", "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(IMP + ".gear", IMP)


def main(a):
    acc = account()
    if not acc:
        sys.exit("nessun plugin dell'account trovato su questo computer")
    spenti = {k[:-7] for k, v in (leggi().get("enabledPlugins") or {}).items() if k.endswith("@inline") and v is False}
    if a[:1] == ["stato"]:
        print(f"{len(acc)} plugin dell'account, spenti {len(spenti & set(acc))}. Accesi: {', '.join(sorted(set(acc) - spenti)) or 'nessuno'}")
    elif a[:1] == ["spegni-tutti"]:
        n = set(acc) - SEMPRE
        cambia(n, False)
        print(f"spenti {len(n)} plugin, dalla prossima chat. Restano accesi: {', '.join(sorted(set(acc) & SEMPRE)) or 'nessuno'}")
    elif a[:1] in (["accendi"], ["spegni"]) and len(a) > 1:
        ignoti = [n for n in a[1:] if n not in acc]
        if ignoti:
            sys.exit("sconosciuti: " + ", ".join(ignoti))
        if a[0] == "spegni" and set(a[1:]) & SEMPRE:
            sys.exit("protezione di sicurezza: la spegne solo l'utente")
        cambia(a[1:], a[0] == "accendi")
        print(f"{a[0]}: {', '.join(a[1:])}, dalla prossima chat")
    elif a[:1] == ["cerca"] and len(a) > 1:
        par, ok = [x.lower() for x in a[1:]], []
        for n, c in acc.items():
            for f in glob.glob(c + "/skills/**/SKILL.md", recursive=True) + glob.glob(c + "/commands/*.md"):
                t = open(f, encoding="utf-8", errors="replace").read(3000)
                m = re.search(r"^description:\s*[>|-]*\s*(.+)", t, re.M)
                desc = (m.group(1) if m else "").strip()[:110]
                nome = os.path.basename(os.path.dirname(f)) if f.endswith("SKILL.md") else os.path.basename(f)[:-3]
                testo = f"{n} {nome} {t}".lower()
                if all(p in testo for p in par):
                    ok.append((-sum(p in f"{n} {nome}".lower() for p in par), n, nome, desc, f))
        for _, n, nome, desc, f in sorted(ok)[:8]:
            print(f"{n}:{nome} [{'spento' if n in spenti else 'acceso'}] {desc}\n  {f}")
        print(f"({len(ok)} trovate)" + ("" if ok else " Le descrizioni sono in inglese: riprova con una o due parole inglesi."))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
