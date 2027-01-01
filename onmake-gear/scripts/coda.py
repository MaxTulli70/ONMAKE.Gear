#!/usr/bin/env python3
"""ONMAKE Gear CODA: legge una trascrizione dal fondo. Una chat lunga supera i 500 MB: leggerla
tutta a ogni messaggio costava 10-15 secondi, più del tempo massimo dell'hook."""
import json, os

PEZZO = 1 << 20


def dal_fondo(path):
    """Le righe del file dall'ultima alla prima, come bytes."""
    try:
        f = open(path, "rb")
    except OSError:
        return
    with f:
        pos, resto = f.seek(0, os.SEEK_END), []  # resto: i pezzi della riga ancora incompleta
        while pos > 0:
            n = min(PEZZO, pos)
            pos -= n
            f.seek(pos)
            parti = f.read(n).split(b"\n")
            if len(parti) > 1:
                yield b"".join([parti[-1], *reversed(resto)])
                yield from reversed(parti[1:-1])
                resto = []
            resto.append(parti[0])
        yield b"".join(reversed(resto))


def leggi(riga):
    try:
        d = json.loads(riga)
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def confine(riga):
    """True se la riga è il segno di una compattazione (non un testo che ne parla)."""
    return b"compact_boundary" in riga and (leggi(riga) or {}).get("subtype") == "compact_boundary"
