"""a08_lines.py -- bass line and top line of the ORIGINAL (semitone CQT per 16th, SS+AW, passes 1+2), printed
per 8th next to the piano MIDI (n1133) and the video union (season 1, z4 bars 4-22; other seasons on request).

Bass: lowest semitone peak in D2..B3 (73-247 Hz; the low drum sits at ~62 Hz with partials near F#2/G2 and
A#2/B2, so a candidate at those pitches must not coincide with a drum onset) -- reported with its level.
Top: strongest semitone peak in C4..C7 that is also a local peak (melody instruments are loudest there).
Usage: a08_lines.py [season]   (season 1..4 chooses which union season is printed; default 1)
Writes analysis/cache/lines.json
"""
import json
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa

LO, NSEMI = 21, 96
O = np.load(CACHE / "orig_semi16.npy")  # 96 x 304 (19 bars x 16)
season = int(sys.argv[1]) if len(sys.argv) > 1 else 1
un = [n for n in union_notes(90) if n["p"] != 50]  # D3 = drum key
pn = piano_notes()
zb0 = 4 + 19 * (season - 1)  # z4 bar of orig bar 1


def peaks(col, lo, hi, thr):
    return [i for i in range(lo - LO, hi - LO + 1) if col[i] > thr and col[i] >= col[i - 1] and col[i] >= col[i + 1]]


def sounding(notes, beat, off=0.0):
    return sorted({n["p"] for n in notes if n["s"] - off <= beat + 1e-6 < n["s"] - off + n["d"]})


low_drum = O[np.array([59, 60]) - LO].max(0)  # B1/C2 energy per 16th
drum_on = np.zeros(O.shape[1], bool)
drum_on[1:] = (low_drum[1:] - low_drum[:-1]) > 6
rows = []
print(f"orig bar.beat | audio bass (dB) | piano bass | union-s{season} low | audio top (dB) | piano mel | union-s{season} top")
for e in range(19 * 8):
    f = e * 2
    col = O[:, f:f + 2].mean(1)
    bc = peaks(col, 38, 59, -30)
    bass = None
    for i in bc:
        p = LO + i
        if p in (42, 43, 46, 47) and drum_on[max(0, f - 1):f + 2].any():
            continue
        bass = (p, col[i]); break
    tc = peaks(col, 60, 96, -40)
    top = max(((col[i], LO + i) for i in tc), default=None)
    beat = e / 2
    pb = sounding([n for n in pn if n.get("role") == "bass"], beat)
    pm = sounding([n for n in pn if n.get("role") == "mel"], beat)
    us = sounding(un, beat + (zb0 - 1) * 4)
    ul = [p for p in us if p < 60][:2]
    ut = max(us) if us else None
    r = dict(bar=e // 8 + 1, beat=beat % 4 + 1, a_bass=nm(bass[0]) if bass else "-", a_bass_db=round(float(bass[1]), 1) if bass else None,
             p_bass=[nm(p) for p in pb], u_low=[nm(p) for p in ul], a_top=nm(top[1]) if top else "-", a_top_db=round(float(top[0]), 1) if top else None,
             p_mel=[nm(p) for p in pm], u_top=nm(ut) if ut else "-")
    rows.append(r)
    print(f"{r['bar']:2d}.{r['beat']:<4} | {r['a_bass']:4s} ({r['a_bass_db'] if r['a_bass_db'] is not None else '':>5}) | {','.join(r['p_bass']):10s} | {','.join(r['u_low']):10s} | "
          f"{r['a_top']:4s} ({r['a_top_db'] if r['a_top_db'] is not None else '':>5}) | {','.join(r['p_mel']):6s} | {r['u_top']}")
(CACHE / f"lines_s{season}.json").write_text(json.dumps(rows, indent=1))
