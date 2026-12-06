"""
mixing.py -- small mixing helpers shared by the pieces (from Jerusalem's mix.py, A26).

  butter(x, fc, kind, order)   Butterworth high / low pass along axis 0
  eq_board(eq)                 [("peak" | "hshelf" | "lshelf", Hz, dB, Q)] -> Pedalboard filters
  place(x, pan, keep_side)     re-pan a stereo stem: constant-power mid + some of its own side
  tp_limiter(x, ceiling_db)    look-ahead true-peak limiter (4x oversampled); -> (y, max gain reduction dB)
"""
from __future__ import annotations

import numpy as np
import pedalboard as pb
from scipy import signal

SR = 44100


def butter(x, fc, kind, order=2):
    sos = signal.butter(order, fc, btype=kind, fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def eq_board(eq):
    fx = []
    for typ, f, g, q in eq:
        if typ == "peak":
            fx.append(pb.PeakFilter(cutoff_frequency_hz=f, gain_db=g, q=q))
        elif typ == "hshelf":
            fx.append(pb.HighShelfFilter(cutoff_frequency_hz=f, gain_db=g, q=q))
        elif typ == "lshelf":
            fx.append(pb.LowShelfFilter(cutoff_frequency_hz=f, gain_db=g, q=q))
    return fx


def place(x: np.ndarray, pan: float, keep_side: float) -> np.ndarray:
    """rebuild the stereo image: mono (mid) panned with constant power + a
    controlled amount of the sample's own side signal"""
    mid = 0.5 * (x[:, 0] + x[:, 1])
    side = 0.5 * (x[:, 0] - x[:, 1])
    th = (pan + 1) * np.pi / 4
    gl, gr = np.cos(th) * np.sqrt(2), np.sin(th) * np.sqrt(2)
    out = np.stack([mid * gl + keep_side * side, mid * gr - keep_side * side], axis=1)
    return out


def tp_limiter(x: np.ndarray, ceiling_db: float, window_ms: float = 60.0, os: int = 4):
    """look-ahead gain-riding limiter on the 4x oversampled envelope.
    gain(n) = mean over the last W samples of min(g[k..k+W)), g = ceil/|x|:
    the gain ramps down linearly over W before a peak and back up over W
    after it, and is guaranteed <= g at every (oversampled) peak."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    ceil = 10 ** (ceiling_db / 20)
    up = signal.resample_poly(x, os, 1, axis=0)
    env = np.abs(up).max(axis=1)
    g = np.minimum(1.0, ceil / np.maximum(env, 1e-9))
    W = int(window_ms * 1e-3 * SR * os) | 1
    gmin = minimum_filter1d(g, size=W, mode="nearest", origin=-(W // 2))      # min over [n, n+W)
    gs = uniform_filter1d(gmin, size=W, mode="nearest", origin=(W // 2))     # mean over (n-W, n]
    gs = np.minimum(gs, 1.0)
    # back to base rate: decimate the gain (it is smooth) and apply
    g_base = gs[::os][:len(x)]
    y = x * g_base[:, None]
    return y, float(20 * np.log10(g_base.min()))
