#!/usr/bin/env python3
"""ONMAKE Gear FOTO (Max 1/1/2027): la chat fotografata come PageRoll, a foto numerate e catalogate.
Prima di ogni compattazione (hook PreCompact) il dialogo diventa ~/.config/onmake-gear/foto/<chat>/001.png, 002.png…
(testo fitto: la stessa pagina costa circa un terzo dei token) con 001.txt accanto per cercare,
e una riga in catalogo.txt:  numero|valore|data|token|argomento
L'AI legge solo il catalogo e apre solo la foto che le serve. Tutto in locale, senza AI.
Valori: 5 ordini e divieti, 4 decisioni, 3 lavoro, 2 dettagli, 1 registri.
Uso: foto.py cerca <chat> parola… | valore <chat> <numero> <1-5> | tutta <trascrizione.jsonl>
(<chat> = prime 8 cifre della sessione). La cartella è fissa e privata: nella cartella di lavoro
i messaggi dell'utente potevano finire in un repository pubblico."""
import itertools, json, os, re, sys, textwrap
from datetime import datetime

from coda import confine, dal_fondo, leggi

# Foto larga 1560 px a colonne, come un giornale: le righe corte di una chat non sprecano spazio.
LARGO, PX, COL, ALTE = 1560, 10, 3, 82  # 82 righe da 12 px: circa 1000 px, sotto la misura a cui le foto vengono rimpicciolite
CARATTERI = (LARGO // COL - 12) // 6  # caratteri per riga di una colonna
RIGHE = COL * (ALTE - 1)
BASE = os.path.expanduser(os.environ.get("GEAR_FOTO", "~/.config/onmake-gear/foto"))
FONT = ("/System/Library/Fonts/Menlo.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "C:/Windows/Fonts/consola.ttf")
SEGRETI = (
    (re.compile(r"\b(sk-|ghp_|github_pat_|xox[bap]-|AKIA|AIza|hawk\.)[\w.-]{8,}"), r"\1•••"),
    (re.compile(r"\b(password|passwd|pass|pwd|token|api[ _-]?key|secret|chiave)(\s*(?:è|:|=)\s*)(?=\S*[\d\W_])\S{5,}", re.I), r"\1\2•••"),
)
VALORI = ((5, r"\b(mai|sempre|stop|ferm[aoi]|vietat\w+|non (si|devi|voglio|fare|metter\w*|tocca\w*)|regola|ordine|ricorda"
              r"|never|always|forbidden|must not|do not|don['’]t (change|touch|use|delete|remove|push|publish|add)|rule|remember"
              r"|nie|niemals|immer|verboten|regel|jamais|toujours|interdit\w*|règle|nunca|siempre|prohibid\w+|regla|recuerda)\b"),
          (4, r"\b(pubblica\w*|decid\w+|decisione|rimane|voglio|deve|dobbiamo|usa\w*|metti|togli\w*"
              r"|publish\w*|decision|must|should|use|add|entscheid\w+|entscheidung|muss|publi(e|er|ez|ca|car)|décid\w+|décision|doit|decisión|debe)\b"))


def pulisci(t):
    t = re.sub(r"<(system-reminder|task-notification|side-sessions-event|local-command-\w+|command-\w+)\b.*?</\1>", "", t, flags=re.S)
    for rx, al in SEGRETI:
        t = rx.sub(al, t)
    return t.strip()


def testi(c):
    return c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c or [] if isinstance(x, dict) and x.get("type") == "text")


def voci(d):
    """Le righe di dialogo di un evento: (chi, testo). Niente risultati degli strumenti: solo cosa è stato fatto."""
    if d.get("isSidechain") or d.get("isMeta") or d.get("isCompactSummary"):
        return
    a = d.get("attachment") or {}
    if a.get("type") == "queued_command" and (a.get("origin") or {}).get("kind") == "human":
        yield "UTENTE", pulisci(testi(a.get("prompt")))
    c = (d.get("message") or {}).get("content")
    if d.get("type") == "user":
        umano = (d.get("origin") or {}).get("kind")
        if umano in (None, "human") and not testi(c).startswith(("[", "<", "Another Claude session sent")):
            yield "UTENTE", pulisci(testi(c))
    if d.get("type") == "assistant" and isinstance(c, list):
        for x in c:
            if x.get("type") == "text":
                yield "AI", pulisci(x.get("text", ""))
            elif x.get("type") == "tool_use":
                i = x.get("input") or {}
                f = i.get("file_path") or i.get("description") or i.get("url") or i.get("query")
                if f:
                    yield "·", pulisci(f"{x.get('name')}: {f}")[:CARATTERI]


def turni(eventi):
    """Un turno per ogni messaggio dell'utente: (argomento, data, righe)."""
    out = []
    for d in eventi:
        for chi, t in voci(d):
            if not t:
                continue
            if chi == "UTENTE" or not out:
                out.append([" ".join(t.split())[:110].replace("|", "/") if chi == "UTENTE" else "(seguito) " + " ".join(t.split())[:90].replace("|", "/"), (d.get("timestamp") or "")[:16], []])
            for k, l in enumerate(x for x in t.split("\n") if x.strip()):
                out[-1][2] += textwrap.wrap((chi + " " if chi == "·" else f"{chi}: " if k == 0 else "  ") + l.rstrip(), CARATTERI) or []
    return out


def valore(arg):
    if arg.startswith("(seguito)"):  # parole dell'AI: un ordine nasce solo dall'utente
        return 3
    return next((v for v, rx in VALORI if re.search(rx, arg, re.I)), 3)


def pagine(tt):
    """Un argomento per foto; quelli brevi stanno insieme, quelli lunghi si dividono."""
    pag = []
    for arg, data, righe in tt:
        for k in range(0, len(righe), RIGHE):
            pezzo = righe[k:k + RIGHE]
            a = arg if k == 0 else f"{arg[:50]} (segue {k // RIGHE + 1}) " + " ".join(next((x for x in pezzo if x.startswith("AI: ")), pezzo[0]).split())[:80].replace("|", "/")
            v = valore(arg) if k == 0 else 2
            if k == 0 and pag and len(pag[-1]["righe"]) + len(pezzo) <= RIGHE // 3 and pag[-1]["v"] == v:
                pag[-1]["righe"] += [""] + pezzo
                pag[-1]["arg"] += " § " + a
            else:
                pag.append(dict(arg=a, data=data, righe=pezzo, v=v))
    return pag


def scatta(titolo, righe, dest):
    """Disegna la foto; senza Pillow resta solo il testo. Torna i token stimati."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return 0
    f = next((p for p in FONT if os.path.exists(p)), None)
    if not f:
        return 0
    f, h = ImageFont.truetype(f, PX), 12
    per = max(1, -(-len(righe) // COL))
    alto = (per + 1) * h + 12
    im = Image.new("L", (LARGO, alto), 255)
    d = ImageDraw.Draw(im)
    d.text((6, 6), titolo, font=f, fill=0)
    for i, l in enumerate(righe):
        d.text((6 + i // per * (LARGO // COL), 6 + (i % per + 1) * h), l, font=f, fill=0)
    for c in range(1, COL):
        d.line((c * (LARGO // COL) - 2, 18, c * (LARGO // COL) - 2, alto), fill=170)
    im.save(dest)
    return LARGO * alto // 750


def leggi_catalogo(cart):
    try:
        r = open(os.path.join(cart, "catalogo.txt"), encoding="utf-8").read().split("\n")
    except OSError:
        return []
    return [x.split("|", 4) for x in r if re.match(r"\d+\|", x)]


def scrivi_catalogo(cart, righe):
    p = os.path.join(cart, "catalogo.txt")
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        f.write("#numero|valore|data|token|argomento   (foto: numero.png, stesso testo in numero.txt)\n" + "".join("|".join(map(str, x)) + "\n" for x in righe))
    os.replace(p + ".tmp", p)


def cartella(chat):
    return os.path.join(BASE, os.path.basename(chat)[:8])


def fotografa(eventi, cart):
    os.makedirs(cart, mode=0o700, exist_ok=True)
    cat = leggi_catalogo(cart)
    n = max([int(x[0]) for x in cat], default=0)
    nuove = pagine(turni(eventi))
    for p in nuove:
        n += 1
        nome = os.path.join(cart, f"{n:03d}")
        with open(nome + ".txt", "w", encoding="utf-8") as f:
            f.write("\n".join(p["righe"]) + "\n")
        cat.append([f"{n:03d}", p["v"], p["data"], scatta(f"FOTO {n:03d} · {p['data']}", p["righe"], nome + ".png"), p["arg"]])
    if nuove:
        scrivi_catalogo(cart, cat)
    return len(nuove), sum(int(x[3]) for x in cat[len(cat) - len(nuove):])


def ultimo_confine(tr):
    """Byte da cui comincia la parte dopo l'ultima compattazione (0 se non ce n'è una)."""
    pos = os.path.getsize(tr)
    for r in dal_fondo(tr):
        if confine(r):
            return pos
        pos -= len(r) + 1
    return 0


def segna(cart, byte):
    with open(os.path.join(cart, "fino"), "w") as f:
        f.write(str(byte))


def parte_nuova(tr, cart):
    """Eventi non ancora fotografati e il byte a cui si arriva. Si riparte dal segno e non dalla compattazione:
    Claude Code prepara il riassunto minuti prima, e quello che succede in mezzo resterebbe fuori."""
    try:
        da = int(open(os.path.join(cart, "fino")).read())
    except (OSError, ValueError):
        da = None
    if da is None or da > os.path.getsize(tr):
        da = ultimo_confine(tr)
    with open(tr, "rb") as f:
        f.seek(da)
        b = f.read()
    b = b[:b.rfind(b"\n") + 1]  # una riga ancora in scrittura si prende la prossima volta
    return [d for r in b.split(b"\n") if (d := leggi(r))], da + len(b)


def promemoria(cart):
    """Dopo una compattazione: dove sono le foto, gli ultimi ordini e gli ultimi argomenti. Poche righe."""
    cat = leggi_catalogo(cart)
    if not cat:
        return ""
    scelte = {x[0] for x in [y for y in cat if y[1] == "5"][-6:] + cat[-8:]}
    return (f"ONMAKE Gear FOTO: questa chat è fotografata in {cart} ({len(cat)} foto). Per un dettaglio di prima NON chiederlo all'utente e non indovinare: "
            f"cerca con python3 \"{os.path.abspath(__file__)}\" cerca {os.path.basename(cart)} parola, poi apri con Read solo numero.png che serve. Ultimi ordini e argomenti (numero|valore|data|token|argomento):\n"
            + "\n".join("|".join(x)[:170] for x in cat if x[0] in scelte))


def hook():
    try:
        d = json.load(sys.stdin)
    except ValueError:
        return
    tr = d.get("transcript_path") or ""
    cart = cartella(tr)
    if d.get("hook_event_name") == "SessionStart":
        print(promemoria(cart))
    elif os.path.exists(tr):
        ev, fino = parte_nuova(tr, cart)
        n, tk = fotografa(ev, cart)
        segna(cart, fino)
        if n:
            print(json.dumps({"systemMessage": f"Gear: {n} foto della chat salvate e catalogate (~{tk} token se lette tutte)."}, ensure_ascii=False))


def main(a):
    if not a:
        return hook()
    if a[0] == "tutta" and len(a) == 2:
        tr = os.path.abspath(a[1])
        cart = cartella(tr)
        if leggi_catalogo(cart):
            sys.exit(f"{cart} ha già un catalogo: non lo riscrivo")
        # l'ultima parte la fotografa l'hook alla prossima compattazione
        # shortcut: tiene in memoria solo gli eventi di dialogo, non i risultati degli strumenti
        ev = [d for r in itertools.dropwhile(lambda r: not confine(r), dal_fondo(tr)) if b'"tool_result"' not in r[:3000] and (d := leggi(r)) and (d.get("type") in ("user", "assistant") or (d.get("attachment") or {}).get("type") == "queued_command")]
        n, tk = fotografa(ev[::-1], cart)
        segna(cart, ultimo_confine(tr))
        print(f"{n} foto in {cart}, ~{tk} token in tutto")
    elif a[0] == "cerca" and len(a) > 2:
        par = [x.lower() for x in a[2:]]
        ok = []
        for x in leggi_catalogo(cartella(a[1])):
            t = (x[4] + "\n" + open(os.path.join(cartella(a[1]), x[0] + ".txt"), encoding="utf-8").read()).lower()
            if all(p in t for p in par):
                ok.append((int(x[1]), sum(t.count(p) for p in par), x))
        ok.sort(key=lambda z: (-z[0], -z[1]))
        print("\n".join("|".join(x)[:170] for _, _, x in ok[:12]) + f"\n(foto in {cartella(a[1])})" if ok else "niente", f"\n({len(ok)} trovate)" if len(ok) > 12 else "")
    elif a[0] == "valore" and len(a) == 4 and a[3] in "12345":
        cat = leggi_catalogo(cartella(a[1]))
        for x in cat:
            if int(x[0]) == int(a[2]):
                if x[1] == "5" and a[3] != "5":
                    sys.exit("è un 5 (ordine dell'utente): lo abbassa solo l'utente, a mano nel catalogo")
                x[1] = a[3]
        scrivi_catalogo(cartella(a[1]), cat)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
