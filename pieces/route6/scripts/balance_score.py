"""balance_score.py -- level of each stem of the score arrangement while it
plays (gains applied), per section and pass, to check the balance of
melody and accompaniment.   python balance_score.py [score|full]"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import arrange_score as A  # noqa: E402

SR = 44100
TAG = sys.argv[1] if len(sys.argv) > 1 else "score"
d = json.loads((ROOT / "cache" / f"arr_{TAG}.json").read_text())
STEMS = ROOT / "cache" / f"stems_{TAG}"
SECTIONS = {"A": (1, 4), "B": (5, 10), "C1": (11, 12), "C2": (13, 14), "C3": (15, 18), "T": (19, 19)}
secs = [(f"{k}{P + 1}", A.seconds(A.BAR1 + P * A.LOOP + 4 * (a - 1)), A.seconds(A.BAR1 + P * A.LOOP + 4 * b))
        for P in (0, 1) for k, (a, b) in SECTIONS.items()]
gains = d["gain_db"]
stem = {}
for n in d["jobs"]:
    y, sr = sf.read(STEMS / f"{n}.wav", dtype="float32")
    stem[n] = y.mean(1) * 10 ** (gains.get(n, 0) / 20)
tab = {}
for name, t0, t1 in secs:
    for n, job in d["jobs"].items():
        m = np.zeros(len(stem[n]), bool)
        for x in job["notes"]:
            if x["on"] < t1 and x["off"] > t0:
                m[int(max(x["on"], t0) * SR):int(min(x["off"] + 0.15, t1) * SR)] = True
        if m.sum() >= 0.3 * SR:
            tab[(n, name)] = 20 * np.log10(np.sqrt(np.mean(stem[n][m] ** 2)) + 1e-12)
print(f"{'stem':19s}" + "".join(f"{s[0]:>5s}" for s in secs))
for n in d["jobs"]:
    print(f"{n:19s}" + "".join(f"{tab[(n, s[0])]:5.0f}" if (n, s[0]) in tab else "     " for s in secs))
