"""reverb_clarity.py -- does the hall fill in the gaps between 16ths?

For the 16th figures of a few lines (each line's own stems, gains applied),
how loud the previous note's pitch still is 40 ms after the next note starts,
re that previous note's peak: on the dry stems and with the hall added as in
render_bbc.mix (the section's hall response at HALL_WET_DB).  A previous
note still within ~8 dB of its peak is heard to run into the next one.

    python reverb_clarity.py [score|full] [wet_db ...]
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT.parents[1] / "dtm"))
import hall  # noqa: E402
from onset_measure import pitch_curve  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "full"
WETS = [float(a) for a in sys.argv[2:]] or [-16.0]
d = json.loads((ROOT / "cache" / f"arr_{TAG}.json").read_text())
G = d["gain_db"]
LINES = {"Trumpets 1": "Trumpets", "Horns 1": "Horns", "Violins I": "Violins_I", "Violins II": "Violins_II"}

for base, section in LINES.items():
    stems = [s for s in (base, base + " stacc") if s in d["jobs"]]
    dry = None
    for s in stems:
        x, sr = sf.read(ROOT / "cache" / f"stems_{TAG}" / f"{s}.wav", dtype="float32")
        x = x * 10 ** (G.get(s, 0.0) / 20)
        dry = x if dry is None else dry + x
    h = hall.apply(dry, section)
    notes = sorted(d["jobs"][base + " stacc"]["notes"], key=lambda n: n["on"])
    pairs = [(a, b) for a, b in zip(notes, notes[1:]) if 0.1 < b["on"] - a["on"] < 0.14 and a["p"] != b["p"]]
    res = {w: [] for w in ["dry"] + WETS}
    for a, b in pairs:
        for w in res:
            y = dry if w == "dry" else dry + 10 ** (w / 20) * h
            m = y.mean(1)
            ts, e = pitch_curve(m, sr, a["p"], a["on"], b["on"] + 0.06)
            pk = e[(ts <= a["on"] + 0.09)].max()
            left = e[np.argmin(np.abs(ts - (b["on"] + 0.04)))]
            res[w].append(left - pk)
    print(f"{base:12s} {len(pairs):3d} pairs  previous note 40 ms into the next, re its peak: " +
          "  ".join(f"{('dry' if w == 'dry' else f'wet {w:+.0f}')}: {np.median(v):+5.1f} dB" for w, v in res.items()))
