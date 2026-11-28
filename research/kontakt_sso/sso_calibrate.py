#!/usr/bin/env python3
"""sso_calibrate.py -- loudness and onset calibration of the SSO Discover presets
used by scripts/sso.py (writes libraries/SSO_states/calib.json).

For one instrument state (libraries/SSO_states/<inst>.state, MIDI Omni) and each of
its articulations (keyswitch "long" and, if any, "short"), headless:
  cc1   loudness vs CC1 (0..127, CC11 127, velocity 100), median over 3 pitches
  cc11  loudness vs CC11 (CC1 127), median over 3 pitches
  vel   loudness vs velocity (CC1 100, CC11 127)
  onset long: time from note-on to -10 dB (and -20 / -6) of the sustained level,
        median over the 3 pitches at CC1 64 (as bbc.measure_timing);
        short / percussion: time to -10 dB of the note's own peak.
Loudness = RMS of the sustained part (long: 0.9-2.0 s after note-on) or of the first
0.4 s (short, percussion), in dBFS.

Usage: ./krun.sh sso_calibrate.py <inst> [<inst> ...]   (updates calib.json)
"""
import kexit  # noqa: E402
kexit.install()
import json
import sys
from pathlib import Path

import numpy as np
import sso_measure as M

ROOT = M.HERE.parents[1]
STATES = ROOT / "libraries" / "SSO_states"
CALIB = STATES / "calib.json"
SR = M.SR

# inst -> (articulation keyswitches, 5 test pitches across the range, kind)
# (timpani: keys, = concert pitch + 12)
INST = {
    "violins": ({"long": 0, "short": 8}, [57, 64, 71, 78, 86], "long"),
    "violas": ({"long": 0, "short": 7}, [50, 57, 64, 71, 79], "long"),
    "celli": ({"long": 0, "short": 7}, [38, 46, 54, 62, 70], "long"),
    "basses": ({"long": 0, "short": 5}, [26, 32, 38, 44, 50], "long"),
    "flute": ({"long": 0, "short": 7}, [62, 68, 74, 80, 87], "long"),
    "piccolo": ({"long": 0, "short": 6}, [76, 81, 86, 91, 95], "long"),
    "oboe": ({"long": 0, "short": 5}, [60, 65, 70, 75, 80], "long"),
    "clarinet": ({"long": 0, "short": 3}, [52, 58, 64, 70, 77], "long"),
    "bassoon": ({"long": 0, "short": 6}, [36, 41, 46, 51, 56], "long"),
    "horns_a2": ({"long": 0, "short": 5}, [50, 54, 58, 63, 68], "long"),
    "horn_solo": ({"long": 0}, [50, 54, 58, 63, 69], "long"),
    "trumpets_a2": ({"long": 0, "short": 4}, [57, 62, 67, 72, 77], "long"),
    "tenor_trombones_a2": ({"long": 0, "short": 4}, [38, 43, 48, 53, 58], "long"),
    "bass_trombone": ({"long": 0, "short": 4}, [33, 38, 43, 47, 52], "long"),
    "tuba": ({"long": 0, "short": 4}, [33, 38, 43, 47, 52], "long"),
    "timpani": ({"hit": None}, [50, 54, 58, 62, 68], "perc"),
    "harp": ({"hit": None}, [50, 58, 66, 74, 82], "perc"),
}
CC1_GRID = [0, 8, 16, 24, 32, 40, 48, 56, 64, 72, 80, 88, 96, 104, 112, 120, 127]
CC11_GRID = [0, 16, 32, 48, 64, 80, 96, 112, 127]
VEL_GRID = list(range(16, 127, 8)) + [127]


def loud(x, t0, kind):
    a, b = (0.9, 2.0) if kind == "long" else (0.0, 0.4)
    m = x[int((t0 + a) * SR):int((t0 + b) * SR)].mean(axis=1)
    return float(20 * np.log10(np.sqrt((m ** 2).mean()) + 1e-12))


def onset(x, t0, kind):
    m = x[int(t0 * SR):int((t0 + 2.0) * SR)].mean(axis=1)
    e = np.sqrt(np.convolve(m ** 2, np.ones(220) / 220, "same")) + 1e-12
    if kind == "long":
        ref = np.median(e[int(1.0 * SR):int(1.8 * SR)])
    else:
        ref = e[:int(0.6 * SR)].max()
    return [1000 * float(np.argmax(e > ref * 10 ** (-k / 20))) / SR for k in (20, 10, 6)]


def measure(inst):
    arts, pitches, kind0 = INST[inst]
    M.STATE = STATES / f"{inst}.state"
    out = {}
    for art, ks in arts.items():
        if art == "short" and ks is None:
            continue
        kind = "perc" if kind0 == "perc" else ("long" if art == "long" else "short")
        dur, step = (2.4, 3.2) if kind == "long" else (0.6, 1.6)
        ev, t = [], 0.3
        if ks is not None:
            ev += M.note(1, 0.05, ks, 100, 0.1)
        marks = []

        # each pitch is repeated (round robins: 1-4 recordings per note, +-1-3 dB);
        # loudness is the energy mean over the repeats
        reps = 2 if kind == "long" else 4

        def play(cc1, cc11, vel, tag):
            nonlocal t, ev
            for p in pitches:
                for _ in range(reps):
                    ev += M.cc(1, t - 0.15, 1, cc1) + M.cc(1, t - 0.15, 11, cc11)
                    ev += M.note(1, t, p, vel, dur)
                    marks.append((tag, p, t))
                    t += step
        # CC1 only matters for long notes; velocity only for short / percussion
        for c in (CC1_GRID if kind == "long" else [0, 64, 127]):
            play(c, 127, 100, ("cc1", c))
        for v in CC11_GRID:
            play(127, v, 100, ("cc11", v))
        for v in (VEL_GRID if kind != "long" else [16, 64, 127]):
            play(100, 127, v, ("vel", v))
        play(64, 127, 90, ("onset", 64))
        x = M.render(ev, t + 1.0, f"cal_{inst}_{art}")
        res = {"cc1": {}, "cc11": {}, "vel": {}, "cc1_by_pitch": {}, "vel_by_pitch": {}}
        groups = {}
        for tag, p, t0 in marks:
            groups.setdefault(tag, []).append((p, t0))
        for (what, val), lst in groups.items():
            if what == "onset":
                ons = np.median(np.array([onset(x, t0, kind) for _, t0 in lst]), axis=0)
                res["onset_ms"] = dict(m20=round(float(ons[0]), 1), m10=round(float(ons[1]), 1),
                                       m6=round(float(ons[2]), 1))
            else:
                per = {}
                for p, t0 in lst:
                    per.setdefault(p, []).append(10 ** (loud(x, t0, kind) / 10))
                ls = [(p, 10 * float(np.log10(np.mean(v)))) for p, v in per.items()]
                res[what][val] = round(float(np.median([v for _, v in ls])), 2)
                if what in ("cc1", "vel"):
                    for p, v in ls:
                        res[what + "_by_pitch"].setdefault(str(p), {})[val] = round(v, 2)
        res["keyswitch"] = ks
        res["kind"] = kind
        res["pitches"] = pitches
        out[art] = res
        c1 = res["cc1"]
        print(f"{inst:20s} {art:5s} ks {ks}  CC1 0/32/64/96/127: " +
              " ".join(f"{c1[c]:6.1f}" if c in c1 else "     -" for c in (0, 32, 64, 96, 127)) +
              f"  | CC11 32/64: {res['cc11'][32] - res['cc11'][127]:+.1f} {res['cc11'][64] - res['cc11'][127]:+.1f}"
              f"  | vel 16/127: {res['vel'][16] - res['vel'][127]:+.1f}"
              f"  | onset -10dB {res['onset_ms']['m10']:.0f} ms", flush=True)
    return out


if __name__ == "__main__":
    # one instrument per process: sso_measure caches its engine with the first state
    # loaded, so a second instrument in the same process would play the first one's
    # sounds (this happened once: "horns" measured with the violins' state)
    if len(sys.argv) != 2:
        sys.exit("usage: sso_calibrate.py <inst>   (one instrument per process)")
    inst = sys.argv[1]
    res = measure(inst)
    cal = json.loads(CALIB.read_text()) if CALIB.exists() else {}   # re-read: other processes may have written
    cal[inst] = res
    CALIB.write_text(json.dumps(cal, indent=1))
