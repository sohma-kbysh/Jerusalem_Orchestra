#!/usr/bin/env python3
"""
baseline_gm.py -- reference render of the *same* score MIDI as a plain
General-MIDI conversion (FluidSynth + GeneralUser GS 2.0, default reverb/chorus,
no humanisation, no mixing), loudness-matched to the master target so the
analysis can compare like with like.  This is the "plain General MIDI audio
conversion" the production is meant to improve on.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
from _paths import REPO  # noqa: E402  (also puts dtm/ on sys.path)
SF2 = REPO / "libraries" / "GeneralUser_GS" / "GeneralUser-GS.sf2"
TARGET = -16.0


def main():
    mid = ROOT / "midi" / "Jerusalem_score_concert.mid"
    raw = ROOT / "_render_cache.nosync" / "gm_raw.wav"
    raw.parent.mkdir(exist_ok=True)
    subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.4", "-r", "44100", "-O", "float",
                    "-F", str(raw), str(SF2), str(mid)], check=True)
    x, sr = sf.read(raw, dtype="float64", always_2d=True)
    lufs = pyln.Meter(sr).integrated_loudness(x)
    y = x * 10 ** ((TARGET - lufs) / 20)
    pk = np.abs(y).max()
    if pk > 10 ** (-1.3 / 20):
        y *= 10 ** (-1.3 / 20) / pk  # peak-safe (may land slightly under target)
    out = ROOT / "renders" / "Jerusalem_GM_baseline.wav"
    out.parent.mkdir(exist_ok=True)
    sf.write(out, y.astype(np.float32), sr, subtype="PCM_24")
    print(f"GM baseline: raw {lufs:.1f} LUFS -> {out}")


if __name__ == "__main__":
    main()
