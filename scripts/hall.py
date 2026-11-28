#!/usr/bin/env python3
"""
hall.py -- a synthetic concert-hall response for each section's place on the
stage (A16, "more of a hall-performance feel").

The mix used to send the stems to three generic algorithmic reverbs (zita,
front / mid / rear) plus a short one for early reflections: no room shape,
no positions, and a decay longer in the mids than in the bass (a15t1, from
the final cut-off: 500 Hz-1 kHz 2.2-2.3 s, 125-250 Hz 1.7 s).  The RPO
recordings measure 1.3-1.6 s in the mids and 1.7-2.1 s in the bass.

Here every stem gets its own stereo impulse response, computed for a shoebox
concert hall (HALL, ~19,000 m3) with the orchestra on the stage in its usual
seating (POS) and a spaced pair of microphones a little in front of the stage
(MICS):

  early part  the image sources of the six walls up to REFL_ORDER reflections
              (delay and 1/r re the direct sound; per-order wall absorption,
              each order a little darker), the direct sound itself left out:
              the dry stem is the direct sound
  late part   from ~40 ms: decorrelated noise per microphone, split into
              octave bands each decaying with the hall's RT60 there (RT60),
              its level set by the diffuse-field / direct energy ratio at the
              section's distance, (d / r_c)^2, faded in under the reflections

Far sections (brass, timpani, organ) thus get later, relatively stronger
reflections and more reverberance than the front strings: depth.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
C = 343.0
HALL = (28.0, 40.0, 17.0)               # width x, length y (stage end y = 0), height z
RT60 = {63: 2.6, 125: 2.4, 250: 2.2, 500: 2.1, 1000: 2.0, 2000: 1.8, 4000: 1.4, 8000: 0.9}
# a16t1 (RT60 500 Hz 1.85 s, early part at full strength): wet / dry +4..+10 dB
# over a15t1 but, after the final cut-off, 0.6 / 1.0 s at -29 / -40 dB
# (RPO -22..-25 / -33..-35, a15t1 -22.5 / -31.6): too much early energy, too
# little tail -> reflections -6 dB, tail +3 dB, RT60 ~+20 % (here)
EARLY_GAIN = 0.5
TAIL_GAIN = 1.41
# a16t2: still 0.6 / 1.0 / 1.5 s at -28 / -36 / -51 dB (RPO -22..-25 /
# -33..-35 / -41..-47); 125 / 4000 Hz decays 1.7 / 0.8 s (RPO 1.9-2.0 / 1.0)
# -> tail +6 dB more, reflections -3 dB more, longer bass and treble decay
RT60 = {63: 2.9, 125: 2.7, 250: 2.4, 500: 2.1, 1000: 2.0, 2000: 1.9, 4000: 1.6, 8000: 1.1}
EARLY_GAIN = 0.35
TAIL_GAIN = 2.8
DEPTH_EXP = 1.0
WALL_R = 0.86                           # pressure reflection factor (energy ~0.74) at mid frequencies
FLOOR_R = 0.55                          # stage floor + seated audience: the 3 ms floor bounce would comb-filter
REFL_ORDER = 3
CRIT_DIST = 8.0                         # m: critical distance for a directive orchestral source
TAIL_START_S = 0.04
IR_S = 3.4
MICS = ((-0.6 + 14.0, 15.0, 4.0), (0.6 + 14.0, 15.0, 4.0))   # spaced pair, 1.2 m apart, 15 m from the stage wall
# seating (x from the hall's centre line, y from the stage wall, z height)
POS = {
    "Violins_I": (-5.5, 9.0, 1.2), "Violins_II": (-2.5, 7.5, 1.2), "Violas": (2.5, 7.5, 1.2),
    "Cellos": (5.0, 9.0, 1.0), "Basses": (7.5, 7.0, 1.3),
    "Flutes": (-1.5, 6.0, 1.5), "Oboes": (1.5, 6.0, 1.5), "Clarinets": (-1.5, 4.8, 1.6), "Bassoons": (1.5, 4.8, 1.6),
    "Horns": (-5.5, 4.2, 1.8), "Trumpets": (1.0, 3.2, 2.0), "Trombones": (4.0, 3.2, 2.0), "Tuba": (6.0, 3.5, 2.0),
    "Timpani": (-1.0, 2.2, 2.2), "Organ": (0.0, 0.6, 9.0), "Choir": (0.0, 1.2, 3.0),
    # A19 colour parts
    "Piccolo": (-3.0, 6.0, 1.5), "Harp": (-9.0, 7.0, 1.2), "Percussion": (2.5, 1.8, 2.2),
}
_BANDS = sorted(RT60)


def _band_filters():
    out = []
    for i, fc in enumerate(_BANDS):
        lo = fc / np.sqrt(2) if i > 0 else 20.0
        hi = min(fc * np.sqrt(2), SR / 2 - 200) if i < len(_BANDS) - 1 else SR / 2 - 200
        out.append((fc, butter(2, [lo, hi], "bandpass", fs=SR, output="sos")))
    return out


def _early(src, mic, n):
    """image-source reflections (order 1..REFL_ORDER) re the direct sound"""
    W, L, H = HALL
    sx, sy, sz = src[0] + W / 2, src[1], src[2]
    mx, my, mz = mic
    d0 = np.sqrt((sx - mx) ** 2 + (sy - my) ** 2 + (sz - mz) ** 2)
    by_order = [np.zeros(n) for _ in range(REFL_ORDER + 1)]
    R = REFL_ORDER
    for i in range(-R, R + 1):
        ix = i * W + (sx if i % 2 == 0 else W - sx)
        for j in range(-R, R + 1):
            iy = j * L + (sy if j % 2 == 0 else L - sy)
            for k in range(-R, R + 1):
                order = abs(i) + abs(j) + abs(k)
                if order == 0 or order > R:
                    continue
                iz = k * H + (sz if k % 2 == 0 else H - sz)
                n_floor = (abs(k) + 1) // 2 if k < 0 else abs(k) // 2
                d = np.sqrt((ix - mx) ** 2 + (iy - my) ** 2 + (iz - mz) ** 2)
                t = (d - d0) / C
                s = int(round(t * SR))
                if 0 <= s < n:
                    by_order[order][s] += (d0 / d) * WALL_R ** (order - n_floor) * FLOOR_R ** n_floor
    out = np.zeros(n)
    for order, h in enumerate(by_order):
        if order == 0 or not h.any():
            continue
        # each reflection order a little darker (absorption rises with frequency)
        fc = 9000 / (1 + 0.6 * (order - 1))
        out += sosfilt(butter(1, fc, "lowpass", fs=SR, output="sos"), h)
    return out, d0


def _tail(n, seed, d0):
    rng = np.random.default_rng(seed)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for fc, sos in _band_filters():
        noise = sosfilt(sos, rng.standard_normal(n))
        y += noise * 10 ** (-3 * t / RT60[fc])            # -60 dB after RT60
    fade = np.clip((t - TAIL_START_S * 0.5) / TAIL_START_S, 0, 1) ** 2
    y *= fade
    # diffuse energy re the direct sound's (unit impulse) energy: (d0 / r_c)^DEPTH_EXP
    # (physically 2; a16t3 made the winds / brass / timpani +6..+8 dB wet -> 1)
    target = (d0 / CRIT_DIST) ** DEPTH_EXP
    return y * np.sqrt(target / (np.sum(y ** 2) + 1e-20))


@lru_cache(maxsize=None)
def impulse(stem: str) -> np.ndarray:
    """(n, 2) response (reflections + late tail, no direct sound) for a stem"""
    base = stem.removesuffix("_BBC")
    src = POS.get(base, (0.0, 6.0, 1.5))
    n = int(IR_S * SR)
    chans = []
    for m, mic in enumerate(MICS):
        e, d0 = _early(src, mic, n)
        seed = (sum(map(ord, base)) * 7 + m * 101) % (2 ** 31)
        chans.append(EARLY_GAIN * e + TAIL_GAIN * _tail(n, seed, d0))
    return np.stack(chans, axis=1).astype(np.float32)


def apply(x: np.ndarray, stem: str) -> np.ndarray:
    """the hall's response to a stem (mono sum of x), stereo, same length as x"""
    from scipy.signal import oaconvolve
    h = impulse(stem)
    m = x.mean(1) if x.ndim == 2 else x
    out = np.stack([oaconvolve(m, h[:, c])[:len(m)] for c in range(2)], axis=1)
    return out.astype(np.float32)


if __name__ == "__main__":
    for st in ("Violins_I", "Cellos", "Clarinets", "Horns", "Trumpets", "Timpani", "Organ"):
        h = impulse(st)
        e = (h ** 2).sum(0)
        early = (h[:int(0.08 * SR)] ** 2).sum(0)
        src = POS[st]
        d0 = np.sqrt((src[0] + HALL[0] / 2 - MICS[0][0]) ** 2 + (src[1] - MICS[0][1]) ** 2 + (src[2] - MICS[0][2]) ** 2)
        first = np.argmax(np.abs(h[:, 0]) > 1e-4) / SR * 1000
        print(f"{st:10s} distance {d0:5.1f} m  reverb / direct {10 * np.log10(e.mean()):+5.1f} dB  "
              f"early (<80 ms) {10 * np.log10(early.mean()):+5.1f} dB  first reflection {first:4.1f} ms  "
              f"L/R corr {np.corrcoef(h[int(0.2 * SR):, 0], h[int(0.2 * SR):, 1])[0, 1]:+.2f}")
