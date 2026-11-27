#!/usr/bin/env python3
"""sso_state_probe.py -- recall a single-instrument (Omni) state headless and play a
few pitches on MIDI channel 1 (CC1 100, CC11 127); prints the peak of each.
Usage: ./krun.sh sso_state_probe.py <state> [notes,comma,separated]"""
import kexit  # noqa: E402
kexit.install()
import sys
import numpy as np
import sso_measure as M

M.STATE = __import__("pathlib").Path(sys.argv[1])
notes = [int(n) for n in (sys.argv[2] if len(sys.argv) > 2 else "36,43,48,55,60,67,72,79").split(",")]
ev = M.cc(1, 0.05, 1, 100) + M.cc(1, 0.05, 11, 127)
for i, n in enumerate(notes):
    ev += M.note(1, 0.3 + 1.2 * i, n, 100, 0.8)
x = M.render(ev, 0.3 + 1.2 * len(notes) + 1.0, "probe")
for i, n in enumerate(notes):
    t0 = 0.3 + 1.2 * i
    seg = x[int(t0 * M.SR):int((t0 + 1.0) * M.SR)]
    print(f"  note {n:3d}: peak {20 * np.log10(np.abs(seg).max() + 1e-12):6.1f} dBFS", flush=True)
