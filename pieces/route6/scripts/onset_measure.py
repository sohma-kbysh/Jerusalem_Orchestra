"""onset_measure.py -- when a rendered note is heard to start.

The energy at the note's own pitch (harmonics 1-4, +-35 cents, 23 ms frames
every 2 ms); the onset is the first frame, after the dip that precedes the
note, at -6 dB of the note's peak.  Used by onset_cal.py (calibration of each
patch and pitch) and check/figure_timing.py (the figures of the piece)."""
from __future__ import annotations

import numpy as np

N, HOP_S = 1024, 0.002


def pitch_curve(x: np.ndarray, sr: int, p: int, t0: float, t1: float):
    hop = int(round(HOP_S * sr))
    f = np.fft.rfftfreq(N, 1 / sr)
    hz = 440 * 2 ** ((p - 69) / 12)
    mask = np.zeros_like(f, bool)
    for h in (1, 2, 3, 4):
        mask |= (f > hz * h * 2 ** (-0.35 / 12) - 15) & (f < hz * h * 2 ** (0.35 / 12) + 15)
    w = np.hanning(N)
    ts, v = [], []
    k = max(N // 2, int(t0 * sr))
    while k < int(t1 * sr) and k + N // 2 <= len(x):
        v.append(np.sum(np.abs(np.fft.rfft(x[k - N // 2:k + N // 2] * w))[mask] ** 2))
        ts.append(k / sr)
        k += hop
    return np.array(ts), 10 * np.log10(np.array(v) + 1e-12)


def pitch_onset(x: np.ndarray, sr: int, on: float, p: int, short: bool) -> tuple[float, float]:
    """(onset - on in seconds, peak dB) of the note at pitch p meant to start at `on`"""
    ts, e = pitch_curve(x, sr, p, on - 0.08, on + (0.12 if short else 0.25))
    if len(e) == 0:
        return float("nan"), -120.0
    win = (ts >= on - 0.03) & (ts <= on + (0.09 if short else 0.22))
    pk = e[win].max()
    dip_win = (ts >= on - 0.06) & (ts <= on + 0.02)
    i0 = np.flatnonzero(dip_win)[np.argmin(e[dip_win])]
    after = np.flatnonzero((np.arange(len(e)) >= i0) & (e >= pk - 6))
    return (float(ts[after[0]] - on) if len(after) else float("nan")), float(pk)
