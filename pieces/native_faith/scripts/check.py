#!/usr/bin/env python3
"""
check.py -- the measurements used while mixing.

  balance   loudness of each part per section (LUFS of the part as it goes into the
            mix, before the reverb), in dB re the section's dry mix
  master    the master's loudness per section and its octave-band spectrum

    python check.py [TAG]        (TAG: a renders/Native_Faith_<TAG>.wav for the master part)
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

from _paths import ROOT  # also puts dtm/ on sys.path

import mix

SR = mix.SR
# (name, first bar, last bar)
SECTIONS = [("intro", 2, 4), ("A arpeggios", 5, 12), ("B melody", 13, 24), ("A' second", 25, 36),
            ("B melody 2", 37, 48), ("C", 49, 59), ("C B-major", 60, 65), ("C end", 66, 68),
            ("D piano", 69, 84), ("B' melody", 85, 112), ("end", 113, 116)]


def lufs(meter, x):
    if np.abs(x).max() < 1e-6:
        return -np.inf
    v = meter.integrated_loudness(x)
    return v if np.isfinite(v) else -np.inf


def main():
    spec = json.loads((ROOT / "midi" / "jobs.json").read_text())
    bars = spec["bars"]
    meter = pyln.Meter(SR)
    ys = {}
    for name, jobs in mix.stems_of(spec).items():
        ys[name], _ = mix.process(name, jobs, meter)
    names = list(ys)
    dry = sum(ys.values())
    print("balance: dB re the section's dry mix (LUFS of the section)")
    print(f"{'section':14s} {'mix':>6s} " + " ".join(f"{n[:8]:>8s}" for n in names))
    for title, b0, b1 in SECTIONS:
        a, e = int(bars[b0 - 1] * SR), int(bars[b1] * SR)
        ref = lufs(meter, dry[a:e])
        row = [lufs(meter, ys[n][a:e]) - ref for n in names]
        print(f"{title:14s} {ref:6.1f} " + " ".join(f"{v:8.1f}" if np.isfinite(v) else f"{'-':>8s}" for v in row))
    if len(sys.argv) > 1:
        x, sr = sf.read(ROOT / "renders" / f"Native_Faith_{sys.argv[1]}.wav", always_2d=True)
        print(f"\nmaster {sys.argv[1]}: integrated {meter.integrated_loudness(x):.1f} LUFS")
        off = 0.0                      # the master starts at the song's time 0
        for title, b0, b1 in SECTIONS:
            a, e = int((bars[b0 - 1] - off) * SR), int((bars[b1] - off) * SR)
            print(f"  {title:14s} {lufs(meter, x[max(0, a):e]):6.1f} LUFS")
        f = np.fft.rfftfreq(len(x), 1 / SR)
        p = np.abs(np.fft.rfft(x.mean(1))) ** 2
        bands = [31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
        e = [p[(f >= b / 2 ** 0.5) & (f < b * 2 ** 0.5)].sum() for b in bands]
        ref = max(e)
        print("  octave bands dB re max: " + " ".join(f"{b:g}:{10 * np.log10(v / ref):.1f}" for b, v in zip(bands, e)))


if __name__ == "__main__":
    main()
