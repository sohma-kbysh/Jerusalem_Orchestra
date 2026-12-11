"""figure_timing.py -- how the rendered stems speak the short figures.

A "figure" is a run of short notes (<= a 16th, from a ' stacc' stem) and the
note it leads into (16-16-long, the "mi-re-do" pickups, the 16th arpeggios).
For every note of every figure, on the rendered stem of its own patch (gains
applied), the energy at the note's own pitch (harmonics 1-4, +-35 cents,
23 ms frames every 2 ms) gives

  onset  the first frame, after the dip that precedes the note, at -6 dB of
         the note's peak -- against the note's intended time
  level  the note's peak (dB)

Figures are then grouped by time across instruments (the doublings of the
full version), so that a figure shows

  even    the onsets inside one instrument's figure (16ths 119 ms apart)
  flam    the spread of one note's onset across the instruments playing it
  weak    a 16th much weaker than the others, or than its arrival note

    python figure_timing.py [score|full] [-v] [--from S --to S]
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
TAG = next((a for a in sys.argv[1:] if a in ("score", "full", "winds")), "full")
T_FROM = float(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0.0
T_TO = float(sys.argv[sys.argv.index("--to") + 1]) if "--to" in sys.argv else 1e9
d = json.loads((ROOT / "cache" / f"arr_{TAG}.json").read_text())
G = d["gain_db"]
SKIP = ("Percussion", "Harp", "Timpani", "Glockenspiel", "Celeste", "Basses pizz")
_audio = {}


def audio(stem):
    if stem not in _audio:
        x, sr = sf.read(ROOT / "cache" / f"stems_{TAG}" / f"{stem}.wav", dtype="float32")
        _audio[stem] = (x.mean(1) * 10 ** (G.get(stem, 0.0) / 20), sr)
    return _audio[stem]


sys.path.insert(0, str(ROOT / "scripts"))
from onset_measure import pitch_onset  # noqa: E402


def measure(stem, on, p, short):
    x, sr = audio(stem)
    return pitch_onset(x, sr, on, p, short)


figs = defaultdict(dict)   # rounded start -> base -> [(on, p, short, dt ms, pk)]
bases = sorted({k.removesuffix(" stacc") for k in d["jobs"] if k.endswith(" stacc")} - set(SKIP))
for base in bases:
    seq = []
    for stem in (base, base + " stacc"):
        if stem in d["jobs"]:
            for n in d["jobs"][stem]["notes"]:
                seq.append((n["on"], n["off"], n["p"], stem))
    seq.sort()
    tops = {}
    for t in seq:                      # top voice of chords
        k = round(t[0], 2)
        if k not in tops or t[2] > tops[k][2]:
            tops[k] = t
    seq = [tops[k] for k in sorted(tops)]
    i = 0
    while i < len(seq):
        j = i
        while (j + 1 < len(seq) and seq[j][3].endswith("stacc") and seq[j][1] - seq[j][0] <= 0.13
               and seq[j + 1][0] - seq[j][0] < 0.14):
            j += 1
        if j > i and T_FROM <= seq[i][0] <= T_TO:
            res = []
            for on, off, p, stem in seq[i:j + 1]:
                dt, pk = measure(stem, on, p, stem.endswith("stacc"))
                res.append((on, p, stem.endswith("stacc"), dt * 1000, pk))
            figs[round(seq[i][0] * 4) / 4][base] = res
        i = max(j, i) + 1

stats = defaultdict(list)
nflag = 0
for t0 in sorted(figs):
    group = figs[t0]
    lines, flags = [], []
    for base, res in sorted(group.items()):
        dts = np.array([r[3] for r in res])
        pks = np.array([r[4] for r in res])
        ons = np.array([r[0] for r in res])
        gaps = np.diff(ons * 1000 + dts)
        nominal = np.diff(ons * 1000)
        uneven = np.nanmax(np.abs(gaps - nominal)) if len(gaps) else 0
        stats["uneven"].append(uneven)
        f = []
        if uneven > 30:
            f.append(f"uneven {uneven:.0f} ms")
        if len(pks) > 2 and pks[:-1].max() - pks[:-1].min() > 6:
            f.append("16ths uneven in level")
        if pks[-1] - pks[:-1].mean() < -6:
            f.append(f"arrival {pks[-1] - pks[:-1].mean():+.0f} dB")
        if f:
            flags.append(f"{base}: " + ", ".join(f))
        lines.append(f"   {base:16s} " + " ".join(f"{r[1]}{'s' if r[2] else 'L'}{r[3]:+4.0f}/{r[4]:3.0f}" for r in res))
    for idx, name in ((0, "first"), (-1, "arrival")):
        heard = [r[idx][3] for r in group.values() if not np.isnan(r[idx][3])]
        if len(heard) > 1:
            spread = max(heard) - min(heard)
            stats["flam_" + name].append(spread)
            if spread > 35:
                flags.append(f"flam on the {name} note {spread:.0f} ms")
    if flags:
        nflag += 1
    if flags or "-v" in sys.argv:
        print(f"{t0:6.2f}s " + ("<- " + "; ".join(flags) if flags else ""))
        print("\n".join(lines))
print(f"\n{len(figs)} figure times, {nflag} flagged")
for k, v in stats.items():
    v = np.array(v)
    print(f"  {k:14s} median {np.nanmedian(v):5.1f} ms   90% {np.nanpercentile(v, 90):5.1f} ms   max {np.nanmax(v):5.1f} ms")
