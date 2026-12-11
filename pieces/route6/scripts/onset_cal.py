#!/usr/bin/env python3
"""onset_cal.py -- how late each BBC patch is heard to start, per pitch.

Discover's patches speak at different speeds, and not only per instrument:
in the full version the Flutes' G5-B5 came 120-150 ms after the beat, their
C5-F#5 within 2-16 ms; Violins I long notes +62 ms, the short patches +5..+20
(check/figure_timing.py, 2026-12-07).  Heard as figures that stumble onto
their long note and doublings that do not sound together.

For every patch used by the arrangements, a lane of single notes over its
range (CC1 / velocity 90; long notes 0.6 s, shorts 0.1 s) goes through the
same chain as render_bbc.py (attack compensation, gate, onset advance) and
onset_measure.pitch_onset gives each pitch's onset.  render_bbc.py moves every
note by (its pitch's onset - TARGET_MS), so all are heard together.

    python onset_cal.py            # -> cache/onset_cal.json
    python onset_cal.py --new      # only patches not yet measured, or now used over a wider range
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
OUT = ROOT / "cache" / "onset_cal.json"
LEVELS = ROOT / "cache" / "level_cal.json"   # each pitch's level (dB, 150 Hz high-pass), same notes
LANES = ROOT / "cache" / "lanes_cal"


def used_presets() -> dict[str, tuple[int, int]]:
    rng: dict[str, list[int]] = {}
    for tag in ("score", "full", "winds"):
        f = ROOT / "cache" / f"arr_{tag}.json"
        if not f.exists():
            continue
        for job in json.loads(f.read_text())["jobs"].values():
            pr = job["preset"]
            ps = [n["p"] for n in job["notes"]]
            r = rng.setdefault(pr, [999, -1])
            r[0], r[1] = min(r[0], min(ps)), max(r[1], max(ps))
    return {k: (v[0], v[1]) for k, v in rng.items()}


def calibrate(args):
    preset, lo, hi = args
    sys.argv = [sys.argv[0]]
    sys.path.insert(0, str(ROOT.parents[1] / "dtm"))
    import render_bbc as R
    from onset_measure import pitch_onset
    short = R.is_short(preset)
    if any(k in preset for k in ("perc", "timpani", "harp", "celeste", "glock", "pizz")):
        return preset, {}
    step, length = (0.6, 0.1) if short else (1.3, 0.6)
    notes = [dict(on=1.0 + i * step, off=1.0 + i * step + length, p=p, dyn=90)
             for i, p in enumerate(range(lo, hi + 1))]
    LANES.mkdir(parents=True, exist_ok=True)
    mid = LANES / f"{preset}.mid"
    R.lane_midi(notes, mid, not short)
    y = R.bbcx.render_midi(preset, mid, notes[-1]["off"] + 2.0)
    adv_s = R.bbc.advance_ms(preset) / 1000.0
    if R.is_long(preset):
        y = y * R.bbc.attack_gain(preset, [n["on"] for n in notes], len(y), [n["p"] for n in notes])[:, None]
    adv = int(round(adv_s * R.SR))
    x = np.concatenate([y[adv:], np.zeros((adv, 2), np.float32)]).mean(1)
    from scipy.signal import butter, sosfilt
    out = {}
    for n in notes:
        dt, pk = pitch_onset(x, R.SR, n["on"], n["p"], short)
        if np.isfinite(dt) and pk > -100:
            out[n["p"]] = round(dt * 1000, 1)
    # levels as heard in the piece: the same notes again, moved by the onset
    # fix just measured and (shorts) cut by the gate as render_bbc does; the
    # level over what is heard of each note from its own time (shorts 80 ms,
    # longs 0.05-0.4 s).  The sample's start, its peak, or a window from a
    # measured onset all misjudged notes whose loudness comes late (Celli
    # spiccato G3: as loud as B3 at its peak, 10 dB softer in its first 80 ms)
    R.ONSET_CAL[preset] = {str(k): v for k, v in out.items()}
    tn = R.timed(notes, preset)
    for m in tn:
        m["next"] = None
    mid2 = LANES / f"{preset}_t.mid"
    R.lane_midi(tn, mid2, not short, 90)
    y2 = R.bbcx.render_midi(preset, mid2, notes[-1]["off"] + 2.0)
    if short:
        y2 = y2 * R.short_gate(tn, len(y2), adv_s)[:, None]
    elif R.is_long(preset):
        y2 = y2 * R.bbc.attack_gain(preset, [m["on"] for m in tn], len(y2), [m["p"] for m in tn])[:, None]
    x2 = np.concatenate([y2[adv:], np.zeros((adv, 2), np.float32)]).mean(1)
    xh = sosfilt(butter(2, 150, "highpass", fs=R.SR, output="sos"), x2)
    lvl = {}
    for m in tn:
        a, b = (m["on0"], m["on0"] + 0.08) if short else (m["on0"] + 0.05, m["on0"] + 0.4)
        lvl[m["p"]] = round(10 * np.log10(np.mean(xh[int(a * R.SR):int(b * R.SR)] ** 2) + 1e-12), 1)
    return preset, (out, lvl)


def main():
    jobs = [(k, lo, hi) for k, (lo, hi) in sorted(used_presets().items())]
    table = json.loads(OUT.read_text()) if OUT.exists() else {}
    levels = json.loads(LEVELS.read_text()) if LEVELS.exists() else {}
    if "--new" in sys.argv:   # the other patches keep their values (and their rendered stems stay cached)
        def covered(k, lo, hi):
            ps = [int(q) for q in table.get(k, {})]
            return bool(ps) and min(ps) <= lo and max(ps) >= hi
        jobs = [j for j in jobs if not covered(*j)]
        print("calibrating", [j[0] for j in jobs])
    with ProcessPoolExecutor(4) as ex:
        for preset, res in ex.map(calibrate, jobs):
            if res:
                res, lvl = res
                table[preset] = {str(k): v for k, v in res.items()}
                levels[preset] = {str(k): v for k, v in lvl.items()}
                v = np.array(list(res.values()))
                dev = level_dev(levels[preset])
                worst = max(dev.items(), key=lambda kv: abs(kv[1]))
                print(f"  {preset:22s} {len(v):3d} pitches  onset median {np.median(v):+6.1f} ms  "
                      f"range {v.min():+6.1f}..{v.max():+6.1f}   level off its neighbours: worst {worst[0]} {worst[1]:+.1f} dB")
    OUT.write_text(json.dumps(table, indent=0))
    LEVELS.write_text(json.dumps(levels, indent=0))
    print(OUT, LEVELS)


def level_dev(lv: dict) -> dict[int, float]:
    """each pitch's level re a straight line through its neighbours (+-5
    semitones, itself excluded): an odd pitch stands out, and a step between
    two sample zones (Violas spiccato C4 -> C#4: +9 dB) is spread over a ramp"""
    pts = {int(k): v for k, v in lv.items()}
    out = {}
    for p, v in pts.items():
        near = [(q, w) for q, w in pts.items() if q != p and abs(q - p) <= 5]
        both = any(q < p for q, _ in near) and any(q > p for q, _ in near)
        if len(near) >= 3 and both:      # at the range's ends a line would extrapolate a zone step
            a, b = np.polyfit([q for q, _ in near], [w for _, w in near], 1)
            ref = a * p + b
        elif near:
            ref = float(np.median([w for _, w in near]))
        else:
            ref = v
        out[p] = round(v - ref, 1)
    return out


if __name__ == "__main__":
    main()
