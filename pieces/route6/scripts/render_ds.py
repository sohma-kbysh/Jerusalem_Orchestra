#!/usr/bin/env python3
"""
render_ds.py -- a "DS-style" mockup of the same arrangement.

The Nintendo DS plays sequenced, sample-based music: 16 hardware channels of
short (often low-rate) instrument samples, mixed without interpolation and
output at 32728 Hz with ~10-bit resolution.  Approximation here:

  1. the GM version of the arrangement (midi/arrangement_gm.mid) through
     GeneralUser GS in FluidSynth, with sample interpolation switched off
     (nearest sample, as the DS mixer does)
  2. resampled to 32728 Hz by sample-and-hold (no anti-alias filter)
  3. requantised to 10 bits (no dither)
  4. back to 44.1 kHz for the MP3

Also writes the clean GM render (steps 1 only) for comparison.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[1]
SF2 = ROOT.parents[1] / "libraries" / "GeneralUser_GS" / "GeneralUser-GS.sf2"
DS_RATE = 32728
BITS = 10


def fluid(midi: Path, out: Path, interp: int) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(f"interp {interp}\n")
        cmds = f.name
    subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.5", "-r", "44100", "-f", cmds, "-F", str(out),
                    str(SF2), str(midi)], check=True, capture_output=True)


def trim(x: np.ndarray, sr: int) -> np.ndarray:
    env = np.abs(x).max(axis=1)
    a = max(0, int(np.argmax(env > 1e-3)) - int(0.3 * sr))
    b = len(x) - int(np.argmax(env[::-1] > 10 ** (-70 / 20))) + int(0.5 * sr)
    return x[a:min(len(x), b)]


def ds_ify(x: np.ndarray, sr: int) -> np.ndarray:
    n = int(len(x) * DS_RATE / sr)
    idx = np.minimum((np.arange(n) * sr / DS_RATE).astype(int), len(x) - 1)
    y = x[idx]                                    # sample-and-hold, aliasing kept
    y = y * (0.95 / np.abs(y).max())
    q = 2 ** (BITS - 1)
    y = np.round(y * q) / q                       # 10-bit, no dither
    return resample_poly(y, 44100, DS_RATE, axis=0).astype(np.float32)


def mp3(wav: Path) -> Path:
    out = wav.with_suffix(".mp3")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav), "-af",
                    "loudnorm=I=-16:TP=-1.5:LRA=14", "-ar", "44100", "-b:a", "256k", str(out)], check=True)
    return out


def main():
    (ROOT / "renders").mkdir(exist_ok=True)
    midi = ROOT / "midi" / "arrangement_gm.mid"
    raw = ROOT / "cache" / "gm_nointerp.wav"
    fluid(midi, raw, 0)
    x, sr = sf.read(raw, dtype="float32")
    x = trim(x, sr)
    ds = ROOT / "renders" / "route6_ds_style.wav"
    sf.write(ds, ds_ify(x, sr), 44100, subtype="PCM_16")
    print(mp3(ds))
    clean = ROOT / "cache" / "gm_clean.wav"
    fluid(midi, clean, 4)
    y, sr = sf.read(clean, dtype="float32")
    y = trim(y, sr)
    out = ROOT / "renders" / "route6_gm_clean.wav"
    sf.write(out, y * (0.9 / np.abs(y).max()), sr, subtype="PCM_16")
    print(mp3(out))


if __name__ == "__main__":
    main()
