"""run_levels.py -- are the notes of each run of 16ths equally loud?

Every run of consecutive 16ths in a short-patch stem (gains applied): each
note's level over the first 80 ms after its time (100 Hz high-pass), and the
spread (max - min) inside the run.  A note far below its neighbours is heard
as a note that "is not played".   python run_levels.py [score|full] [n_worst]"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[2]
TAG = sys.argv[1] if len(sys.argv) > 1 else "full"
NW = int(sys.argv[2]) if len(sys.argv) > 2 else 6
d = json.loads((ROOT / "cache" / f"arr_{TAG}.json").read_text())
G = d["gain_db"]
spreads, worst = [], []
for stem, j in d["jobs"].items():
    if not stem.endswith("stacc") or stem.startswith(("Tuba", "Basses")):   # 100 Hz high-pass: no bass
        continue
    x, sr = sf.read(ROOT / "cache" / f"stems_{TAG}" / f"{stem}.wav", dtype="float32")
    hp = sosfilt(butter(2, 100, "highpass", fs=sr, output="sos"), x.mean(1) * 10 ** (G.get(stem, 0.0) / 20))
    ns = sorted(j["notes"], key=lambda n: n["on"])
    lv = [10 * np.log10(np.mean(hp[int(n["on"] * sr):int((n["on"] + 0.08) * sr)] ** 2) + 1e-12) for n in ns]
    i = 0
    while i < len(ns) - 1:
        k = i
        while k + 1 < len(ns) and 0.1 < ns[k + 1]["on"] - ns[k]["on"] < 0.14:
            k += 1
        if k > i:
            v = np.array(lv[i:k + 1])
            spreads.append(np.ptp(v))
            worst.append((round(float(np.ptp(v)), 1), stem, round(ns[i]["on"], 2),
                          " ".join(f"{ns[m]['p']}:{lv[m]:.0f}" for m in range(i, k + 1))))
        i = k + 1
s = np.array(spreads)
print(f"{TAG}: {len(s)} runs of 16ths, level spread inside a run: median {np.median(s):.1f} dB, "
      f"90% {np.percentile(s, 90):.1f} dB, max {s.max():.1f} dB")
for w in sorted(worst, reverse=True)[:NW]:
    print("  ", *w)
