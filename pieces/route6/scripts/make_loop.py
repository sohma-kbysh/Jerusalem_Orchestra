#!/usr/bin/env python3
"""
make_loop.py -- the one-hour version (1時間耐久) from the render of
arrange_endless.py (renders/route6_bbc_endless.wav, the full arrangement and the
normal version taking turns):

    the render up to the cycle's end | the cycle again, K - 1 times | the fade

The cycle (cache/arr_endless.json "loop_s": bar 1 of the second L to bar 1 of
the last pass) repeats exactly in notes and humanising, and what precedes each
copy is the same kind of pass, so a copy can follow the last one directly.
The cycle lasts a multiple of 1.6 s (arrange_endless.CYCLE_S), so the copies'
notes fall on the same ticks and samples; what still differs is BBC SO's round
robins (the ringing cymbal, a few horn and violin notes).  The seam is put
where the cycle's two ends differ least (SEAM REPORT, anywhere in the cycle up
to 0.5 s after bar 1 of the last pass, where its fade begins) and crossfaded
over XFADE_S.

Level: the hour is set to -16 LUFS integrated (the cycle's loudness, measured)
and limited at -1 dBFS, as render_bbc.py does for the short versions.

    python make_loop.py [minutes, default 60]
      -> renders/route6_bbc_1h.mp3 (256 kbps) and .flac (24 bit)
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
TAG = "endless"
OUT = ROOT / "renders" / "route6_bbc_1h"
XFADE_S = 0.04
LATEST_S = 0.5                   # the seam goes at most this far after bar 1 (the fade starts 0.7 s after it)
TARGET_LUFS = -16.0


def plan(minutes: float = 60.0, verbose: bool = True) -> dict:
    """where the hour is cut and how many copies of the cycle it holds (also
    used by score_video.py to follow the hour).  Samples of the render:
    a, b the cycle, P = b - a, seam = b + delta (the first copy starts there,
    from src = a + delta), h half the crossfade."""
    say = print if verbose else (lambda *a, **k: None)
    d = json.loads((ROOT / "cache" / f"arr_{TAG}.json").read_text())
    first = json.loads((ROOT / "cache" / f"mix_route6_bbc_{TAG}.json").read_text())["first_sample"]
    x, sr = sf.read(ROOT / "renders" / f"route6_bbc_{TAG}.wav", dtype="float32", always_2d=True)
    a = round(d["loop_s"][0] * sr) - first
    b = round(d["loop_s"][1] * sr) - first
    P = b - a
    h = int(XFADE_S * sr / 2)

    # --- SEAM REPORT: the audio at the cycle's end vs at its start, everywhere it can be cut
    from scipy.signal import fftconvolve
    lo, hi = -a + sr, int(LATEST_S * sr)
    A, B = x[a + lo:a + hi], x[b + lo:b + hi]
    e = ((B - A) ** 2).sum(1)
    s = (B ** 2).sum(1)
    w = int(0.05 * sr)
    k = np.ones(w) / w
    e_loc = np.maximum(fftconvolve(e, k, "same"), 1e-20)
    s_loc = fftconvolve(s, k, "same") + 1e-3 * s.mean()    # a floor: silence is not "loud music"
    rel = 10 * np.log10(e_loc / s_loc)
    r = rel[w:-w]
    say(f"cycle {P / sr:.3f} s; the cycle's end vs its start (50 ms windows, re the music):")
    say(f"  median {np.median(r):+.1f} dB, 10% {np.percentile(r, 10):+.1f} dB, "
          f"overall {10 * np.log10(e.sum() / s.sum()):+.1f} dB")
    j = int(np.argmin(r)) + w
    delta = lo + j
    say(f"  seam at {delta / sr:+.3f} s re bar 1 of the last pass, difference there {rel[j]:+.1f} dB re the music")

    # --- how many copies for the hour
    copies = max(0, math.ceil((minutes * 60 * sr - len(x)) / P))
    total = len(x) + copies * P
    say(f"render {len(x) / sr:.1f} s + {copies} more copies of the cycle -> {total / sr / 60:.2f} min")
    return dict(x=x, sr=sr, a=a, b=b, P=P, h=h, delta=delta, seam=b + delta, src=a + delta,
                copies=copies, total=total, first=first)


def source_sample(out: int, pl: dict) -> int:
    """the render's sample that the hour plays at its sample `out` (the copies
    replay the cycle; inside the 40 ms crossfades, the incoming copy)"""
    s0 = pl["seam"] - pl["h"]
    if out < s0:
        return out
    k = min((out - s0) // pl["P"] + 1, pl["copies"])
    return out - k * pl["P"]


def main() -> None:
    minutes = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
    pl = plan(minutes)
    x, sr, a, b, P, h = pl["x"], pl["sr"], pl["a"], pl["b"], pl["P"], pl["h"]
    copies, delta = pl["copies"], pl["delta"]

    # --- level: the cycle's loudness -> TARGET_LUFS
    import pyloudnorm as pyln
    lufs = pyln.Meter(sr).integrated_loudness(x[a:b].astype(np.float64))
    gain_db = TARGET_LUFS - lufs
    print(f"cycle loudness {lufs:.1f} LUFS -> gain {gain_db:+.1f} dB")

    # --- stitch (streamed: an hour of float stereo would be 1.3 GB)
    seam = b + delta                         # in the render's samples (the end of the first cycle)
    src = a + delta                          # where each copy starts
    fo = np.linspace(1.0, 0.0, 2 * h, dtype=np.float32)[:, None]
    tmp = ROOT / "cache" / "loop_stitched.wav"
    with sf.SoundFile(tmp, "w", sr, 2, subtype="FLOAT") as f:
        f.write(x[:seam - h])
        for _ in range(copies):
            f.write(x[seam - h:seam + h] * fo + x[src - h:src + h] * (1.0 - fo))
            f.write(x[src + h:seam - h])
        f.write(x[seam - h:])
    OUT.parent.mkdir(exist_ok=True)
    af = f"volume={gain_db:.2f}dB,alimiter=limit=0.89:attack=5:release=80:level=0:latency=1"   # level=0: no auto make-up gain (+1 dB)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(tmp),
                    "-af", af, "-ar", str(sr), "-b:a", "256k", str(OUT.with_suffix(".mp3")),
                    "-af", af, "-ar", str(sr), "-sample_fmt", "s32", "-bits_per_raw_sample", "24",
                    str(OUT.with_suffix(".flac"))], check=True)
    tmp.unlink()
    for ext in (".mp3", ".flac"):
        p = OUT.with_suffix(ext)
        print(f"{p}  {p.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
