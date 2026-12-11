"""voices.py -- split the piano reduction (n1133.mid, track 0) into
mel / mel2 / inner / bass.  Times in quarter-note beats from bar 1 beat 1."""
from __future__ import annotations
from pathlib import Path
import mido

SRC = Path(__file__).resolve().parents[1] / "midi" / "source_piano_n1133.mid"
NAMES = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B']
nm = lambda n: f"{NAMES[n % 12]}{n // 12 - 1}"
OFFSET_TICKS = 720  # bar 1 downbeat in the source file


def piano_notes():
    mf = mido.MidiFile(SRC)
    tr = mf.tracks[2]  # ch 0 piano
    t, on, out = 0, {}, []
    for msg in tr:
        t += msg.time
        if msg.type == "note_on" and msg.velocity > 0:
            on[msg.note] = (t, msg.velocity)
        elif msg.type in ("note_off", "note_on") and msg.note in on:
            s, v = on.pop(msg.note)
            out.append(dict(s=(s - OFFSET_TICKS) / 480, d=(t - s) / 480, p=msg.note, v=v))
    return sorted(out, key=lambda n: (n["s"], n["p"]))


def classify(notes):
    global groups
    groups = {}
    for n in notes:
        groups.setdefault(n["s"], []).append(n)
    for s, g in groups.items():
        g.sort(key=lambda n: n["p"])
        low = g[0]
        integer = abs(s - round(s)) < 1e-6
        others = [n for n in g if n is not low]
        if integer and low["p"] <= 55 and all(n["p"] >= low["p"] + 12 for n in others):
            low["role"] = "bass"
        elif len(g) > 1 and g[1]["p"] == low["p"] + 12 and low["p"] <= 50:
            low["role"] = "bass"
        if low.get("role") == "bass":
            for n in others:
                if n["p"] == low["p"] + 12 and n["p"] <= 55:
                    n["role"] = "bass"
    # melody: the top of what sounds at its onset (bass excluded)
    for n in notes:
        if n.get("role"):
            continue
        above = [m for m in notes if m is not n and not m.get("role") == "bass" and m["s"] < n["s"] + 1e-6
                 and m["s"] + m["d"] > n["s"] + 1e-6 and m["p"] > n["p"]]
        if not above and n["p"] >= 58 and not (36 < n["s"] < 40 and n["p"] < 72 and len(groups[n["s"]]) > 1):
            n["role"] = "mel"
    for n in notes:
        if n.get("role"):
            continue
        tops = [m for m in notes if m.get("role") == "mel" and abs(m["s"] - n["s"]) < 1e-6
                and (abs(m["d"] - n["d"]) < 1e-6 or min(m["d"], n["d"]) >= 1) and 0 < m["p"] - n["p"] <= 12]
        n["role"] = "mel2" if tops and n["p"] >= 56 else "inner"
    return notes


def load():
    return classify(piano_notes())


if __name__ == "__main__":
    ns = load()
    bar = None
    for role in ("mel", "mel2", "inner", "bass"):
        print(f"== {role}")
        lines = {}
        for n in ns:
            if n["role"] == role:
                b = int((n["s"] + 8) // 4) - 1
                lines.setdefault(b, []).append(f"{n['s'] - 4 * b:g}/{n['d']:g}{nm(n['p'])}")
        for b in sorted(lines):
            print(f"  {b + 1:2d}: " + " ".join(lines[b]))
