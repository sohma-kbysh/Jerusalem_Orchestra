#!/usr/bin/env python3
"""sso_ks_probe.py -- find SSO Discover keyswitches headless: for each candidate key k
below the playable range, press k, then hold a test note 1.2 s.  The sustain ratio
(level at 0.9-1.1 s vs the first 0.25 s) tells long (~0 dB) from short (< -20 dB);
the attack time and centroid help tell spiccato / pizzicato / tremolo apart.
Usage: ./krun.sh sso_ks_probe.py <channel> <test-note> <first-key> <last-key> <out-prefix>"""
import kexit  # noqa: E402
kexit.install()
import sys
import numpy as np
import mido
import soundfile as sf
import sso_measure as M

ch, tn, k0, k1, prefix = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
keys = list(range(k0, k1 + 1))
ev, t = M.cc(ch, 0.05, 1, 100) + M.cc(ch, 0.05, 11, 127), 0.3
marks = []
for k in [None] + keys:
    if k is not None:
        ev += M.note(ch, t, k, 100, 0.1)
    ev += M.note(ch, t + 0.3, tn, 100, 1.2)
    marks.append((k, t + 0.3))
    t += 2.6
x = M.render(ev, t + 0.5, f"ks{ch}")
sf.write(f"{prefix}_ks_ch{ch:02d}.wav", x, M.SR, subtype="FLOAT")
e = M.env_db(x)
prev = None
for k, t0 in marks:
    a = e[int(t0 * M.SR):int((t0 + 0.25) * M.SR)]
    b = e[int((t0 + 0.9) * M.SR):int((t0 + 1.1) * M.SR)]
    pk = 20 * np.log10(a.max() + 1e-12)
    sus = 20 * np.log10(b.mean() + 1e-12) - pk
    t10 = 1000 * np.argmax(a > a.max() * 10 ** (-10 / 20)) / M.SR
    _, cen = M.seg_stats(x, t0, t0 + 0.25)
    kk = "none" if k is None else f"{k:3d} ({mido.get_note_name(k) if hasattr(mido,'get_note_name') else k})"
    sig = (round(sus / 3), round(t10 / 20), round(cen / 300))
    flag = "" if sig == prev else "  <-- changed"
    prev = sig
    print(f"  ks {kk:>10s}: peak {pk:6.1f} dB  sustain {sus:6.1f} dB  -10dB {t10:5.0f} ms  centroid {cen:5.0f} Hz{flag}", flush=True)
