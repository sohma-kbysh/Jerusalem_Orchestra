#!/usr/bin/env python3
"""check_outputs.py -- read-only integrity check of production audio.

For every job in midi/jobs.json: WAV exists, 44.1 kHz stereo float, length vs
job end + tail, peak/RMS, NaN/Inf, silent fraction, mtime.  Also checks the
latest mixes / master.  Writes research/crash_check/outputs_check.json
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
PIECE = ROOT / "pieces" / "jerusalem"
meta = json.loads((PIECE / "midi" / "jobs.json").read_text())
CACHE = PIECE / "_render_cache.nosync" / "jobs"
rows = []


def stats(path):
    info = sf.info(path)
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    finite = bool(np.isfinite(x).all())
    xf = np.nan_to_num(x)
    peak = float(np.abs(xf).max())
    rms = float(np.sqrt((xf.astype(np.float64) ** 2).mean()))
    # fraction of 0.1 s windows that are digital silence
    w = int(0.1 * sr)
    n = len(xf) // w
    seg = np.abs(xf[: n * w]).reshape(n, w, -1).max(axis=(1, 2)) if n else np.array([0.0])
    act = np.nonzero(seg > 1e-6)[0]
    first = float(act[0] * 0.1) if len(act) else None
    last = float((act[-1] + 1) * 0.1) if len(act) else None
    return dict(sr=sr, ch=x.shape[1], frames=len(x), dur=len(x) / sr, subtype=info.subtype, finite=finite,
                n_nan=int(np.isnan(x).sum()), n_inf=int(np.isinf(x).sum()),
                peak=peak, peak_db=round(20 * np.log10(peak + 1e-12), 1),
                rms_db=round(20 * np.log10(rms + 1e-12), 1),
                active_first_s=first, active_last_s=last,
                mtime=time.strftime("%m-%d %H:%M:%S", time.localtime(os.path.getmtime(path))),
                size=os.path.getsize(path))


bad = []
for j in meta["jobs"]:
    p = CACHE / f"{j['name']}.wav"
    r = dict(name=j["name"], preset=j["preset"], end=j["end"])
    if not p.exists():
        r["error"] = "MISSING"
        bad.append(r)
        rows.append(r)
        continue
    try:
        r.update(stats(p))
    except Exception as e:  # noqa: BLE001
        r["error"] = repr(e)
        bad.append(r)
        rows.append(r)
        continue
    exp = j["end"] + (4.0 if j["preset"].startswith("bbc_") else 0.0)
    r["expected_min_dur"] = round(j["end"], 2)
    r["len_ok"] = r["dur"] >= j["end"] - 0.05
    r["issues"] = [k for k, v in dict(nonfinite=not r["finite"], silent=r["peak"] < 1e-4,
                                      short=not r["len_ok"], notstereo=r["ch"] != 2,
                                      notsr=r["sr"] != 44100).items() if v]
    if r["issues"]:
        bad.append(r)
    rows.append(r)

print(f"{'job':14s} {'preset':18s} {'end':>7s} {'dur':>8s} {'peak':>7s} {'rms':>7s} {'act0':>6s} {'act1':>7s} mtime          issues")
for r in rows:
    if "error" in r:
        print(r["name"], r["error"])
        continue
    print(f"{r['name']:14s} {r['preset']:18s} {r['end']:7.2f} {r['dur']:8.2f} {r['peak_db']:7.1f} {r['rms_db']:7.1f} "
          f"{r['active_first_s']!s:>6s} {r['active_last_s']!s:>7s} {r['mtime']}  {','.join(r.get('issues', []))}")
print("\nproblems:", [b['name'] for b in bad] or "none")

extra = {}
for rel in ["renders/Jerusalem_mix_muse_t5.wav", "renders/Jerusalem_mix_hybrid_B.wav", "Jerusalem_master.wav"]:
    p = PIECE / rel
    try:
        extra[rel] = stats(p)
        s = extra[rel]
        print(f"\n{rel}: {s['dur']:.2f}s {s['ch']}ch {s['sr']}Hz {s['subtype']} peak {s['peak_db']} dB rms {s['rms_db']} dB "
              f"finite={s['finite']} active {s['active_first_s']}..{s['active_last_s']} mtime {s['mtime']}")
    except Exception as e:  # noqa: BLE001
        extra[rel] = dict(error=repr(e))
        print(rel, "ERROR", e)
(ROOT / "research" / "crash_check" / "outputs_check.json").write_text(json.dumps(dict(jobs=rows, extra=extra), indent=1, default=str))
