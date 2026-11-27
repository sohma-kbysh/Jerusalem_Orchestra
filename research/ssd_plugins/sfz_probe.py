#!/usr/bin/env python3
"""Render test notes through one or more .sfz files with sfizz_render and
report per-instrument level / pitch / noise (same metrics as probe_plugin.py).

usage: sfz_probe.py OUT_DIR SFZ [SFZ ...]
Notes: C4, G4, C5 at vel 40 and 90 (basic), then a sweep 21..108 step 3 at
vel 90.  Each note 0.35 s long, 0.4 s apart.  Writes OUT_DIR/<name>.wav and
OUT_DIR/sfz_summary.json, prints one line per instrument.
"""
import json
import os
import subprocess
import sys
import tempfile

import mido
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
SFIZZ = os.path.join(HERE, "..", "..", "_tools.nosync", "bin", "sfizz_render")
SR = 44100
GAP, DUR = 0.4, 0.35
NAMES = "C C# D D# E F F# G G# A A# B".split()


def nn(n):
    return f"{NAMES[n % 12]}{n // 12 - 1}"


def schedule():
    pairs = [(n, v) for v in (40, 90) for n in (60, 67, 72)]
    pairs += [(n, 90) for n in range(21, 109, 3)]
    return pairs


def write_midi(path, pairs):
    mf = mido.MidiFile(ticks_per_beat=480)  # 120 bpm -> 960 ticks / s
    tr = mido.MidiTrack()
    mf.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000, time=0))
    tps = 960
    ev = []
    for i, (n, v) in enumerate(pairs):
        ev.append((round(i * GAP * tps), mido.Message("note_on", note=n, velocity=v)))
        ev.append((round((i * GAP + DUR) * tps), mido.Message("note_off", note=n, velocity=0)))
    ev.sort(key=lambda e: (e[0], e[1].type == "note_on"))
    now = 0
    for t, m in ev:
        tr.append(m.copy(time=t - now))
        now = t
    tr.append(mido.MetaMessage("end_of_track", time=tps))
    mf.save(path)


def pitch_and_flatness(x):
    x = x[int(0.04 * SR): int(0.34 * SR)]
    if x.size < 2048 or np.max(np.abs(x)) < 1e-4:
        return None, 1.0
    x = x - x.mean()
    w = x * np.hanning(x.size)
    sp = np.fft.rfft(w, 1 << 16)
    mag = np.abs(sp) + 1e-12
    flat = float(np.exp(np.mean(np.log(mag))) / np.mean(mag))
    ac = np.fft.irfft(np.abs(sp) ** 2)[: x.size]
    ac /= ac[0]
    lo, hi = int(SR / 2000), int(SR / 30)
    seg = ac[lo:hi]
    thr = 0.85 * seg.max()
    for i in range(1, seg.size - 1):
        if seg[i] >= thr and seg[i] >= seg[i - 1] and seg[i] >= seg[i + 1]:
            if seg[i] < 0.3:
                return None, flat
            a_, b_, c_ = seg[i - 1], seg[i], seg[i + 1]
            den = a_ - 2 * b_ + c_
            off = 0.5 * (a_ - c_) / den if den else 0.0
            return SR / (lo + i + off), flat
    return None, flat


def db(x):
    return round(20 * np.log10(x), 1) if x > 1e-9 else None


def analyse(wav, pairs):
    a, sr = sf.read(wav, always_2d=True)
    assert sr == SR, sr
    a = np.nan_to_num(a.T)
    m = a.mean(axis=0)
    per = []
    for i, (n, v) in enumerate(pairs):
        s0, s1 = int(i * GAP * SR), int((i + 1) * GAP * SR)
        seg = a[:, s0:s1]
        pk = float(np.max(np.abs(seg))) if seg.size else 0.0
        f0, flat = pitch_and_flatness(m[s0:s1])
        exp = 440.0 * 2 ** ((n - 69) / 12)
        cents = round(1200 * np.log2(f0 / exp)) if f0 else None
        per.append({"note": n, "vel": v, "peak_dbfs": db(pk), "f0_hz": round(f0, 1) if f0 else None,
                    "cents_off": cents, "flatness": round(flat, 3)})
    pk = float(np.max(np.abs(a))) if a.size else 0.0
    rms = float(np.sqrt(np.mean(a ** 2))) if a.size else 0.0
    return {"peak_dbfs": db(pk), "rms_dbfs": db(rms), "finite": True, "per_note": per}


def octave_ok(c):
    return c is not None and (c % 1200 < 60 or c % 1200 > 1140)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    pairs = schedule()
    mid = os.path.join(tempfile.mkdtemp(), "probe.mid")
    write_midi(mid, pairs)
    results = {}
    for sfz in sys.argv[2:]:
        name = os.path.splitext(os.path.basename(sfz))[0]
        wav = os.path.join(out, name + ".wav")
        p = subprocess.run([SFIZZ, "--sfz", sfz, "--midi", mid, "--wav", wav, "-s", str(SR), "--use-eot"],
                           capture_output=True, text=True, timeout=300)
        log = (p.stdout + p.stderr)
        warn = [l for l in log.splitlines() if any(k in l.lower() for k in ("error", "could not", "missing", "fail", "unknown"))]
        r = {"sfz": sfz, "returncode": p.returncode, "warnings": warn[:20], "n_warnings": len(warn)}
        if p.returncode == 0 and os.path.exists(wav):
            r.update(analyse(wav, pairs))
            basic = r["per_note"][:6]
            sweep = r["per_note"][6:]
            snd = [x for x in sweep if x["peak_dbfs"] is not None and x["peak_dbfs"] > -60]
            r["basic_sounding"] = sum(1 for x in basic if x["peak_dbfs"] is not None and x["peak_dbfs"] > -60)
            r["sweep_sounding"] = len(snd)
            r["sweep_pitched"] = sum(1 for x in snd if octave_ok(x["cents_off"]))
            r["range"] = f"{nn(snd[0]['note'])}-{nn(snd[-1]['note'])}" if snd else "-"
            r["noisy"] = [nn(x["note"]) for x in snd if x["cents_off"] is None and x["flatness"] > 0.3]
        results[name] = r
        print(f"{name:26s} rc={r['returncode']} warn={r['n_warnings']:3d} peak={r.get('peak_dbfs')} "
              f"basic={r.get('basic_sounding')}/6 sweep={r.get('sweep_sounding')}/{len(pairs)-6} "
              f"pitched={r.get('sweep_pitched')} range={r.get('range')} noisy={','.join(r.get('noisy', [])[:5])}",
              flush=True)
    json.dump(results, open(os.path.join(out, "sfz_summary.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
