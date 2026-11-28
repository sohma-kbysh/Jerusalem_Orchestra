#!/usr/bin/env python3
"""sso_cc_probe.py -- which MIDI CCs control what in an SSO Discover patch (headless).

For each CC number n: the same long note twice, with CC n = 0 and with CC n = 127
(keyswitch <ks> selected, CC1 100, CC11 127), and the two notes are compared:
  t10    attack: time to -10 dB of the note's peak (Tightness shortens it)
  vib    vibrato depth: std of the pitch (cents) of 40 ms frames, 0.5-1.4 s
  rel    release tail: level 0.05-0.6 s after note-off relative to the sustain
  lvl    sustain level, cen spectral centroid
A CC is reported when a measure changes by more than the noise of a control pair
(no CC change).  Values that a CC was set to stay in force for later CCs, so the
comparison is always between the two notes of the same CC.

Usage: ./krun.sh sso_cc_probe.py <name> <note> [ks] -> out/ksmap/<name>_cc.json
"""
import kexit  # noqa: E402
kexit.install()
import json
import sys

import numpy as np
import sso_measure as M

name, N = sys.argv[1], int(sys.argv[2])
KS = int(sys.argv[3]) if len(sys.argv) > 3 else 0
M.STATE = M.HERE / "states" / "sso" / f"{name}.state"
SR = M.SR
CCS = [None] + [n for n in range(2, 32) if n not in (11,)] + list(range(64, 76)) + [None]
DUR, GAP = 1.6, 1.2


def feats(x, t0):
    m = x[int(t0 * SR):int((t0 + DUR + GAP) * SR)].mean(axis=1)
    e = np.sqrt(np.convolve(m ** 2, np.ones(220) / 220, "same")) + 1e-12
    a = e[:int(0.6 * SR)]
    t10 = 1000 * np.argmax(a > a.max() * 10 ** (-10 / 20)) / SR
    sus = e[int(1.0 * SR):int(1.5 * SR)].mean()
    tail = e[int((DUR + 0.05) * SR):int((DUR + 0.6) * SR)].mean()
    cents = []
    for s in np.arange(0.5, 1.4, 0.04):
        fm = m[int(s * SR):int((s + 0.04) * SR)]
        sp = np.abs(np.fft.rfft(fm * np.hanning(len(fm)), 1 << 16))
        ff = np.fft.rfftfreq(1 << 16, 1 / SR)
        f0 = 440 * 2 ** ((N - 69) / 12)
        band = (ff > f0 * 0.9) & (ff < f0 * 1.1)
        i = np.argmax(sp * band)
        cents.append(1200 * np.log2(ff[i] / f0))
    w = m[int(0.6 * SR):int(1.4 * SR)]
    S = np.abs(np.fft.rfft(w * np.hanning(len(w))))
    F = np.fft.rfftfreq(len(w), 1 / SR)
    return dict(t10=float(t10), vib=float(np.std(cents)), rel=float(20 * np.log10(tail / sus)),
                lvl=float(20 * np.log10(sus)), cen=float((F * S).sum() / S.sum()))


ev = M.cc(1, 0.02, 1, 100) + M.cc(1, 0.02, 11, 127) + M.note(1, 0.05, KS, 100, 0.1)
t, marks = 0.4, []
for n in CCS:
    for v in (0, 127):
        if n is not None:
            ev += M.cc(1, t - 0.1, n, v)
        ev += M.note(1, t, N, 100, DUR)
        marks.append((n, v, t))
        t += DUR + GAP
x = M.render(ev, t + 0.5, f"cc_{name}")
fs = {(n, v): feats(x, t0) for n, v, t0 in marks}
ctrl = [fs[(None, 0)], fs[(None, 127)]]
TH = dict(t10=30.0, vib=6.0, rel=4.0, lvl=2.0, cen=0.12)
res = {}
for n in CCS[1:-1]:
    a, b = fs[(n, 0)], fs[(n, 127)]
    d = {k: b[k] - a[k] for k in a}
    d["cen"] = (b["cen"] - a["cen"]) / a["cen"]
    hit = {k: round(v, 2) for k, v in d.items() if abs(v) > TH[k]}
    if hit:
        res[n] = dict(change_0_to_127=hit, at0={k: round(v, 1) for k, v in a.items()},
                      at127={k: round(v, 1) for k, v in b.items()})
        print(f"{name}: CC{n:<3d} " + ", ".join(f"{k} {v:+.2f}" for k, v in hit.items()), flush=True)
print(f"{name}: control pair (no CC change): " +
      ", ".join(f"{k} {ctrl[1][k] - ctrl[0][k]:+.2f}" for k in ctrl[0]), flush=True)
(M.HERE / "out" / "ksmap" / f"{name}_cc.json").write_text(json.dumps(res, indent=1, default=float))
