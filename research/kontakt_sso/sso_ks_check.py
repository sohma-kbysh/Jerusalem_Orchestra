#!/usr/bin/env python3
"""sso_ks_check.py -- play given keyswitches on one SSO state and print what the two
test notes sound like after each (peak, sustain, attack, centroid, tremolo share).
Usage: ./krun.sh sso_ks_check.py <name> <T1> <key> [<key> ...]"""
import kexit  # noqa: E402
kexit.install()
import sys
import numpy as np
import sso_measure as M

name, T1, keys = sys.argv[1], int(sys.argv[2]), [int(k) for k in sys.argv[3:]]
M.STATE = M.HERE / "states" / "sso" / f"{name}.state"
SR = M.SR
ev, t, marks = M.cc(1, 0.02, 1, 100) + M.cc(1, 0.02, 11, 127), 0.3, []
for k in keys + keys:                       # twice: the result must not depend on the order
    ev += M.note(1, t, k, 100, 0.1)
    ev += M.note(1, t + 0.3, T1, 100, 1.2)
    ev += M.note(1, t + 1.8, T1 + 7, 100, 0.6)
    marks.append((k, t + 0.3))
    t += 2.8
x = M.render(ev, t + 0.5, f"kc_{name}")
for k, t0 in marks:
    m = x[int(t0 * SR):int((t0 + 1.2) * SR)].mean(axis=1)
    e = np.sqrt(np.convolve(m ** 2, np.ones(441) / 441, "same")) + 1e-12
    pk = 20 * np.log10(np.abs(m[:int(0.35 * SR)]).max() + 1e-12)
    sus = 20 * np.log10(e[int(0.85 * SR):int(1.1 * SR)].mean() / e[:int(0.35 * SR)].max())
    w = m[:int(0.3 * SR)]
    sp = np.abs(np.fft.rfft(w * np.hanning(len(w)))); f = np.fft.rfftfreq(len(w), 1 / SR)
    t2 = 20 * np.log10(np.abs(x[int((t0 + 1.5) * SR):int((t0 + 2.0) * SR)]).max() + 1e-12)
    print(f"{name}: key {k:3d}: T1 peak {pk:6.1f}  sustain {sus:6.1f} dB  centroid {(f*sp).sum()/sp.sum():5.0f} Hz"
          f"  T2 peak {t2:6.1f}", flush=True)
