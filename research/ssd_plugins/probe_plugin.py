#!/usr/bin/env python3
"""Headless probe of one instrument plug-in with DawDreamer.

usage: probe_plugin.py PLUGIN_PATH OUT_WAV [--notes 60,67,72] [--vels 40,90]
                       [--seconds 3] [--param IDX=VAL ...] [--midi FILE.mid]
                       [--json OUT.json] [--state STATE_FILE]

Loads the plug-in, prints I/O and parameter info, plays each note at each
velocity (sequentially, 0.5 s apart), renders, and reports peak / RMS.
--midi loads a MIDI file with all events (program changes / CCs) before the
notes, which is how a program can be chosen without the GUI.
Run one plug-in per process (a crashing plug-in only kills this process).
"""
import argparse
import json
import sys
import time

import numpy as np

import dawdreamer as daw

SR = 44100
BLOCK = 512


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plugin")
    ap.add_argument("out_wav")
    ap.add_argument("--notes", default="60,67,72")
    ap.add_argument("--vels", default="40,90")
    ap.add_argument("--seconds", type=float, default=3.0)
    ap.add_argument("--dur", type=float, default=0.45, help="note length (s)")
    ap.add_argument("--gap", type=float, default=0.5, help="note spacing (s)")
    ap.add_argument("--start", type=float, default=0.0, help="first note time")
    ap.add_argument("--sweep", help="LO:HI:STEP extra notes after the basic ones")
    ap.add_argument("--sweep-vels", default="90", help="velocities for the sweep, e.g. 30,70,110")
    ap.add_argument("--param", action="append", default=[])
    ap.add_argument("--midi")
    ap.add_argument("--state")
    ap.add_argument("--json")
    ap.add_argument("--max-params", type=int, default=40)
    a = ap.parse_args()

    res = {"plugin": a.plugin}
    t0 = time.time()
    eng = daw.RenderEngine(SR, BLOCK)
    try:
        p = eng.make_plugin_processor("inst", a.plugin)
    except Exception as e:  # noqa: BLE001
        res["load_error"] = repr(e)
        print("LOAD FAILED:", e)
        dump(res, a.json)
        sys.exit(2)
    res["load_s"] = round(time.time() - t0, 2)
    res["name"] = p.get_name()
    res["in_ch"] = p.get_num_input_channels()
    res["out_ch"] = p.get_num_output_channels()
    if a.state:
        p.load_state(a.state)
    desc = p.get_plugin_parameters_description()
    res["n_params"] = len(desc)
    res["params"] = [
        {k: d.get(k) for k in ("index", "name", "defaultValue", "text", "isDiscrete", "numSteps", "label")}
        for d in desc[: a.max_params]
    ]
    for kv in a.param:
        idx, val = kv.split("=")
        p.set_parameter(int(idx), float(val))
    print(f"loaded {res['name']!r} in {res['load_s']} s; in={res['in_ch']} out={res['out_ch']} params={res['n_params']}")
    for d in res["params"]:
        print(f"  [{d['index']}] {d['name']!r} = {d['defaultValue']} ({d['text']!r})"
              f" discrete={d['isDiscrete']} steps={d['numSteps']}")

    if a.midi:
        p.load_midi(a.midi, clear_previous=True, beats=False, all_events=True)
    notes = [int(n) for n in a.notes.split(",") if n]
    vels = [int(v) for v in a.vels.split(",") if v]
    pairs = [(n, v) for v in vels for n in notes]
    if a.sweep:  # append a range sweep to find dead / damaged zones
        lo, hi, st = (int(x) for x in a.sweep.split(":"))
        for sv in (int(x) for x in a.sweep_vels.split(",")):
            pairs += [(n, sv) for n in range(lo, hi + 1, st)]
    t = a.start
    sched = []
    for n, v in pairs:
        p.add_midi_note(n, v, t, a.dur)
        sched.append((n, v, t))
        t += a.gap
    if t > a.seconds:
        a.seconds = t + 0.5
    eng.load_graph([(p, [])])
    t1 = time.time()
    eng.render(a.seconds)
    res["render_s"] = round(time.time() - t1, 2)
    audio = eng.get_audio()  # (channels, samples)
    res["shape"] = list(audio.shape)
    finite = bool(np.isfinite(audio).all())
    audio = np.nan_to_num(audio)
    ch_peaks = [float(np.max(np.abs(c))) for c in audio]
    res["active_channels"] = [i for i, pk in enumerate(ch_peaks) if pk > 1e-5]
    audio = audio[:2]  # main stereo out; other outs are reported above
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    rms = float(np.sqrt(np.mean(audio ** 2))) if audio.size else 0.0
    db = lambda x: round(20 * np.log10(x), 1) if x > 0 else None  # noqa: E731
    res.update(finite=finite, peak=peak, rms=rms, peak_dbfs=db(peak), rms_dbfs=db(rms),
               silent=peak < 1e-5)
    # per-note window stats (from note on to the next note on)
    per = []
    for i, (n, v, st) in enumerate(sched):
        s0 = int(st * SR)
        s1 = int((sched[i + 1][2] if i + 1 < len(sched) else a.seconds) * SR)
        seg = audio[:, s0:s1]
        if seg.size:
            pk = float(np.max(np.abs(seg)))
            f0, flat = pitch_and_flatness(seg.mean(axis=0))
            exp = 440.0 * 2 ** ((n - 69) / 12)
            cents = round(1200 * np.log2(f0 / exp), 0) if f0 else None
            per.append({"note": n, "vel": v, "peak_dbfs": db(pk),
                        "rms_dbfs": db(float(np.sqrt(np.mean(seg ** 2)))),
                        "f0_hz": round(f0, 1) if f0 else None, "cents_off": cents,
                        "flatness": round(flat, 3)})
    res["per_note"] = per
    import soundfile as sf
    sf.write(a.out_wav, audio.T, SR, subtype="PCM_16")
    print(f"render {res['render_s']} s shape={res['shape']} finite={finite} "
          f"peak={res['peak_dbfs']} dBFS rms={res['rms_dbfs']} dBFS silent={res['silent']} "
          f"active_ch={res['active_channels']}")
    for r in per:
        print(f"  note {r['note']} vel {r['vel']}: peak {r['peak_dbfs']} rms {r['rms_dbfs']} "
              f"f0 {r['f0_hz']} Hz ({r['cents_off']} c) flatness {r['flatness']}")
    dump(res, a.json)


def pitch_and_flatness(x):
    """Rough f0 (autocorrelation, 40 ms .. 340 ms after onset) and spectral
    flatness (0 = tonal, 1 = white noise).  Good enough to tell a pitched
    note from silence / noise / garbage, not a tuner."""
    x = x[int(0.04 * SR): int(0.34 * SR)]
    if x.size < 2048 or np.max(np.abs(x)) < 1e-4:
        return None, 1.0
    x = x - x.mean()
    w = x * np.hanning(x.size)
    spec = np.abs(np.fft.rfft(w, 1 << 16)) + 1e-12
    flat = float(np.exp(np.mean(np.log(spec))) / np.mean(spec))
    ac = np.fft.irfft(np.abs(np.fft.rfft(w, 1 << 16)) ** 2)[: x.size]
    ac /= ac[0]
    lo, hi = int(SR / 2000), int(SR / 30)
    # first strong peak (avoid octave errors by taking the earliest peak
    # within 85 % of the global maximum)
    seg = ac[lo:hi]
    if seg.size == 0:
        return None, flat
    thr = 0.85 * seg.max()
    idx = None
    for i in range(1, seg.size - 1):
        if seg[i] >= thr and seg[i] >= seg[i - 1] and seg[i] >= seg[i + 1]:
            idx = i
            break
    if idx is None or seg[idx] < 0.3:
        return None, flat
    # parabolic interpolation
    a_, b_, c_ = seg[idx - 1], seg[idx], seg[idx + 1]
    off = 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_) if (a_ - 2 * b_ + c_) else 0.0
    return SR / (lo + idx + off), flat


def dump(res, path):
    if path:
        with open(path, "w") as f:
            json.dump(res, f, indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main()
