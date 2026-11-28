#!/usr/bin/env python3
"""sso_ks_map.py -- map keyswitches and playable keys of one SSO Discover state
(states/sso/<name>.state, MIDI Omni) headless, so that articulations can be chosen
by MIDI notes later without the GUI.

Two test notes T1 and T2 = T1 + 7 are used: an articulation that only exists in the
full SSO ("DEMO NOTE" in the Discover UI) plays at most one preview note, so a key
counts as a keyswitch of a real Discover articulation only if both test notes sound.

Pass A  every key 0..127 in turn: key (0.25 s), T1 (1.2 s), T2 (0.5 s).  The first key
        that is silent itself and leaves T1/T2 not both sounding selects a DEMO
        articulation -> RESET key.
Pass B  every key: RESET, key, T1, T2.  A key that is silent itself and after which
        both test notes sound is a keyswitch of a real articulation (a non-keyswitch
        key leaves the DEMO articulation in place).  T1's signature: level, sustain,
        attack, centroid, amplitude modulation and its rate, pitch alternation
        -> long / short / tremolo / trill.  If there is no DEMO articulation, Pass A's
        changes are used instead.
Pass C  the first keyswitch, then each other key alone -> playable keys.

Usage: ./krun.sh sso_ks_map.py <name> <T1>   -> out/ksmap/<name>.json
"""
import kexit  # noqa: E402
kexit.install()
import json
import sys

import numpy as np
import sso_measure as M

name, T1 = sys.argv[1], int(sys.argv[2])
T2 = T1 + 7
M.STATE = M.HERE / "states" / "sso" / f"{name}.state"
OUT = M.HERE / "out" / "ksmap"
OUT.mkdir(parents=True, exist_ok=True)
SR = M.SR
SIL = -50.0          # dBFS: below this a note counts as silent


def peak(x, t0, dur):
    m = x[int(t0 * SR):int((t0 + dur) * SR)]
    return float(20 * np.log10(np.abs(m).max() + 1e-12)) if len(m) else -240.0


def sig(x, t0):
    """signature of T1 held from t0 for 1.2 s"""
    m = x[int(t0 * SR):int((t0 + 1.3) * SR)].mean(axis=1)
    pk = 20 * np.log10(np.abs(m[:int(0.35 * SR)]).max() + 1e-12)
    if pk < SIL:
        return dict(peak=round(float(pk), 1), cls="silent")
    e = np.sqrt(np.convolve(m ** 2, np.ones(441) / 441, "same")) + 1e-12
    a = e[:int(0.35 * SR)]
    t10 = 1000 * np.argmax(a > a.max() * 10 ** (-10 / 20)) / SR
    sus = 20 * np.log10(e[int(0.85 * SR):int(1.1 * SR)].mean() / a.max())
    w = m[:int(0.3 * SR)]
    sp = np.abs(np.fft.rfft(w * np.hanning(len(w))))
    f = np.fft.rfftfreq(len(w), 1 / SR)
    cen = float((f * sp).sum() / (sp.sum() + 1e-12))
    # amplitude modulation 0.3-1.0 s: depth, and share of it at 8-30 Hz (bowed
    # tremolo / flutter) rather than 2-8 Hz (vibrato)
    e5 = np.sqrt(np.convolve(m ** 2, np.ones(220) / 220, "same")) + 1e-12
    slow = np.convolve(e5, np.ones(6615) / 6615, "same")
    seg = slice(int(0.3 * SR), int(1.0 * SR))
    r = e5[seg] / slow[seg] - 1
    am = float(r.std())
    R = np.abs(np.fft.rfft(r * np.hanning(len(r)), 1 << 17)) ** 2
    fr = np.fft.rfftfreq(1 << 17, 1 / SR)
    hi = R[(fr >= 8) & (fr <= 30)].sum()
    lo = R[(fr >= 2) & (fr < 8)].sum()
    fast = float(hi / (hi + lo + 1e-30))
    # pitch alternation (trill): dominant frequency of 50 ms frames
    pks = []
    for s in np.arange(0.3, 0.95, 0.05):
        fm = m[int(s * SR):int((s + 0.05) * SR)]
        spf = np.abs(np.fft.rfft(fm * np.hanning(len(fm)), 16384))
        ff = np.fft.rfftfreq(16384, 1 / SR)
        band = (ff > 40) & (ff < 2500)
        pks.append(ff[band][np.argmax(spf[band])])
    dev = np.abs(np.log2(np.array(pks) / np.median(pks))) * 12
    trill = float(((dev > 0.7) & (dev < 2.5)).mean())
    if sus < -20:
        cls = "short"
    elif trill >= 0.3:
        cls = "trill"
    elif am > 0.12 and fast > 0.6:
        cls = "tremolo"
    else:
        cls = "long"
    return dict(peak=round(float(pk), 1), sus=round(float(sus), 1), t10=round(float(t10)),
                cen=round(cen), am=round(am, 3), fast=round(fast, 2), trill=round(trill, 2), cls=cls)


ev = M.cc(1, 0.02, 1, 100) + M.cc(1, 0.02, 11, 127)
# ---- pass A
t, A = 0.3, []
for k in range(128):
    ev += M.note(1, t, k, 100, 0.25)
    ev += M.note(1, t + 0.4, T1, 100, 1.2)
    ev += M.note(1, t + 1.8, T2, 100, 0.5)
    A.append((k, t))
    t += 2.6
xa = M.render(ev, t + 0.5, f"ksA_{name}")
pa = []
for k, t0 in A:
    pa.append(dict(key=k, own=peak(xa, t0, 0.38), t1=peak(xa, t0 + 0.4, 0.5),
                   t2=peak(xa, t0 + 1.8, 0.5), after=sig(xa, t0 + 0.4)))
reset = next((r["key"] for r in pa if r["own"] < SIL and not (r["t1"] > SIL and r["t2"] > SIL)), None)
print(f"{name}: reset key {reset}", flush=True)

# ---- pass B
ks = []
if reset is not None:
    ev, t, B = [], 0.3, []
    for k in range(128):
        if k == reset:
            continue
        ev += M.note(1, t, reset, 100, 0.15)
        ev += M.note(1, t + 0.25, k, 100, 0.15)
        ev += M.note(1, t + 0.5, T1, 100, 1.2)
        ev += M.note(1, t + 1.9, T2, 100, 0.5)
        B.append((k, t))
        t += 2.7
    xb = M.render(ev, t + 0.5, f"ksB_{name}")
    for k, t0 in B:
        if peak(xb, t0 + 0.25, 0.24) > SIL:          # sounded itself: a note, not a keyswitch
            continue
        if peak(xb, t0 + 0.5, 0.5) > SIL and peak(xb, t0 + 1.9, 0.5) > SIL:
            ks.append(dict(key=k, **sig(xb, t0 + 0.5)))
else:   # no DEMO articulation: keys after which T1's signature changes
    prev = None
    for r in pa:
        s = r["after"]
        key = None if s["cls"] == "silent" else (s["cls"], round(s["cen"] / 400), round(s["sus"] / 6))
        if r["own"] < SIL and key is not None and key != prev and r["t2"] > SIL:
            ks.append(dict(key=r["key"], **s))
        prev = key

# ---- pass C: playable keys under the first keyswitch (or the default articulation)
ev, t, C = [], 0.3, []
for k in range(128):
    if any(k == s["key"] for s in ks):
        continue
    if ks:
        ev += M.note(1, t, ks[0]["key"], 100, 0.1)
    ev += M.note(1, t + 0.2, k, 100, 0.4)
    C.append((k, t + 0.2))
    t += 1.1
xc = M.render(ev, t + 1.0, f"ksC_{name}")
play = [(k, round(peak(xc, t0, 0.8), 1)) for k, t0 in C]
sounding = [k for k, p in play if p > SIL]
res = dict(name=name, test_notes=[T1, T2], reset_key=reset, keyswitches=ks,
           playable=sounding, playable_range=[min(sounding), max(sounding)] if sounding else None,
           playable_peaks={k: p for k, p in play if p > SIL},
           passA=[dict(key=r["key"], own=round(r["own"], 1), t1=round(r["t1"], 1), t2=round(r["t2"], 1))
                  for r in pa])
(OUT / f"{name}.json").write_text(json.dumps(res, indent=1, default=float))
print(f"{name}: keyswitches " + ", ".join(
    f"{s['key']}={s['cls']}(cen {s.get('cen')}, sus {s.get('sus')}, fast {s.get('fast')})" for s in ks), flush=True)
print(f"{name}: playable {res['playable_range']} ({len(sounding)} keys)", flush=True)
