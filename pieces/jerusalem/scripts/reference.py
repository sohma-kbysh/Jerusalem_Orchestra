#!/usr/bin/env python3
"""
reference.py -- compare our mix with real performances (A12).

The recordings in source/audio (not in the repository: copyrighted) are only
measured here; nothing of them is copied into the outputs except numbers.

  1. align   each recording to our mix by DTW on chroma (12 pitch classes,
             0.1 s frames, normalised + smoothed) -> the time of every beat of
             the score in the recording (our beats are known: TempoMap)
  2. measure per bar: tempo (bpm), loudness (LUFS re the recording's own
             integrated loudness), band balance (low < 250 Hz, mid
             250-2000, high 2-8 kHz -- the flutes' / violins' presence band);
             per chord change: the time from the beat to the loudness peak
             of the 200-2000 Hz band within the next beat ("swell lag")
  3. report  ours vs each recording and vs their median -> analysis/reference_<tag>.json

usage: reference.py <our mix tag> [recordings...]   (cache: _render_cache.nosync/ref/)
"""
from __future__ import annotations

import glob
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_midi as bm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "_render_cache.nosync" / "ref"
SR = 44100
HOP = 0.1
TM = bm.TempoMap(bm.N_BARS * 3 + 6)
OFF = bm.PREROLL - 0.25          # mix.py trims the pre-roll to 0.25 s
BARS = bm.N_BARS


def load(path: Path, tag: str) -> np.ndarray:
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / f"{tag}.wav"
    if not out.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-ar", str(SR), "-ac", "2", str(out)], check=True)
    return sf.read(out, always_2d=True)[0]


def chroma(x: np.ndarray) -> np.ndarray:
    n, h = 8192, int(HOP * SR)
    win = np.hanning(n)
    f = np.fft.rfftfreq(n, 1 / SR)
    ok = (f > 60) & (f < 4000)
    pc = np.round(12 * np.log2(f[ok] / 440) + 69).astype(int) % 12
    C = []
    for i in range(0, len(x) - n, h):
        S = np.abs(np.fft.rfft(x[i:i + n] * win))[ok]
        C.append(np.bincount(pc, weights=S, minlength=12))
    C = np.array(C)
    C = np.log1p(100 * C / (C.sum(1, keepdims=True) + 1e-9))
    k = np.hanning(9)[:, None]       # ~0.9 s smoothing (CENS-like)
    C = np.apply_along_axis(lambda c: np.convolve(c, k[:, 0] / k.sum(), "same"), 0, C)
    return C / (np.linalg.norm(C, axis=1, keepdims=True) + 1e-9)


def dtw(A: np.ndarray, B: np.ndarray, band: float = 0.25):
    """path [(i, j)] aligning A (ours) to B; cosine cost, Sakoe-Chiba band"""
    n, m = len(A), len(B)
    cost = 1 - A @ B.T
    D = np.full((n + 1, m + 1), np.inf)
    D[0, 0] = 0
    ratio = m / n
    for i in range(1, n + 1):
        lo = max(1, int((i - band * n) * ratio))
        hi = min(m, int((i + band * n) * ratio) + 1)
        prev = D[i - 1]
        t = cost[i - 1, lo - 1:hi] + np.minimum(prev[lo - 1:hi], prev[lo:hi + 1])
        row = D[i]
        acc = np.inf
        for k, j in enumerate(range(lo, hi + 1)):
            acc = min(t[k], cost[i - 1, j - 1] + acc)
            row[j] = acc
    i, j, path = n, m, []
    while i > 0 and j > 0:
        path.append((i - 1, j - 1))
        k = np.argmin([D[i - 1, j - 1], D[i - 1, j], D[i, j - 1]])
        i, j = (i - 1, j - 1) if k == 0 else ((i - 1, j) if k == 1 else (i, j - 1))
    return path[::-1]


def warp(path, t_ours: np.ndarray) -> np.ndarray:
    p = np.array(path, dtype=float) * HOP + (8192 / 2) / SR
    # monotone map ours -> reference: mean reference time per our frame
    u, idx = np.unique(p[:, 0], return_inverse=True)
    v = np.bincount(idx, weights=p[:, 1]) / np.bincount(idx)
    return np.interp(t_ours, u, v)


def band_env(x: np.ndarray, lo: float, hi: float, win: float = 0.05) -> np.ndarray:
    sos = butter(4, [lo, hi], "bandpass", fs=SR, output="sos")
    y = sosfiltfilt(sos, x)
    w = int(win * SR)
    return 10 * np.log10(np.convolve(y ** 2, np.ones(w) / w, "same") + 1e-20)


def measure(x: np.ndarray, beat_t: np.ndarray) -> dict:
    """per bar + per beat measures; beat_t = time of every beat 0..N (s)"""
    mono = x.mean(1)
    meter = pyln.Meter(SR, block_size=0.4)
    I = meter.integrated_loudness(x)
    bands = {"low": (30, 250), "mid": (250, 2000), "high": (2000, 8000)}
    env = {k: band_env(mono, *v) for k, v in bands.items()}
    mid = band_env(mono, 200, 2000, 0.03)
    bars = []
    for b in range(BARS):
        a, c = beat_t[3 * b], beat_t[3 * b + 3]
        seg = x[int(a * SR):int(c * SR)]
        L = meter.integrated_loudness(seg) if len(seg) > 0.5 * SR else -70.0
        e = {k: 10 * np.log10(np.mean(10 ** (v[int(a * SR):int(c * SR)] / 10)) + 1e-20) for k, v in env.items()}
        bars.append(dict(bar=b + 1, bpm=round(float(180.0 / (c - a)), 1), lufs_rel=round(float(L - I), 1),
                         high_re_mid=round(float(e["high"] - e["mid"]), 1), low_re_mid=round(float(e["low"] - e["mid"]), 1)))
    lags = []
    for k in range(len(beat_t) - 1):
        a, c = beat_t[k], beat_t[k + 1]
        s0, s1 = int(a * SR), int(min(c, a + 1.2) * SR)
        if s1 - s0 < int(0.2 * SR):
            continue
        seg = mid[s0:s1]
        lags.append(float(np.argmax(seg) / SR))
    return dict(integrated_lufs=round(I, 1), bars=bars, swell_lag_median_ms=round(1000 * float(np.median(lags)), 0),
                swell_lag_p25_p75_ms=[round(1000 * float(np.percentile(lags, q)), 0) for q in (25, 75)])


def main(tag: str, refs: list[str]):
    ours = load(ROOT / "renders" / f"Jerusalem_mix_{tag}.wav", tag)
    beats_ours = np.array([TM.t(b) - OFF for b in range(3 * BARS + 1)])
    A = chroma(ours.mean(1))
    out = {"ours": dict(tag=tag, **measure(ours, beats_ours)), "refs": {}}
    files = refs or sorted(glob.glob(str(ROOT / "source" / "audio" / "*.wav")))
    for i, f in enumerate(files, 1):
        name = Path(f).stem
        x = load(Path(f), f"ref{i}")
        B = chroma(x.mean(1))
        path = dtw(A, B)
        bt = warp(path, beats_ours)
        r = measure(x, bt)
        r["name"] = name
        r["beat_times"] = [round(float(t), 3) for t in bt]
        r["duration_bars_s"] = round(float(bt[-1] - bt[0]), 1)
        out["refs"][f"ref{i}"] = r
        print(f"ref{i}: {name}: bars 1-{BARS} last {r['duration_bars_s']} s (ours {beats_ours[-1] - beats_ours[0]:.1f}), "
              f"swell lag median {r['swell_lag_median_ms']} ms (ours {out['ours']['swell_lag_median_ms']})")
    (ROOT / "analysis" / f"reference_{tag}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "a11t2", sys.argv[2:])
