#!/usr/bin/env python3
"""sso_timbre.py -- from out/sso/a_cc_chXX.wav (sso_measure.py cc): octave-band
spectrum of the sustained part (1.0-2.4 s after note-on) normalised to its own total
energy, for CC1 = 10/40/70/100/127 and CC11 = 32/64/96/127.  A gain-only control leaves
the normalised spectrum unchanged (0 dB in every band)."""
import sys
import numpy as np
import soundfile as sf
SR = 44100
NAMES = {1: "Violins", 2: "Violas", 3: "Celli", 4: "Basses", 5: "Horns a2", 6: "Flute", 7: "Oboe",
         8: "Clarinet", 9: "Bassoon", 12: "Trumpets a2", 13: "Tenor Trombones a2", 15: "Tuba", 16: "Bass Trombone"}
CENTERS = [125, 250, 500, 1000, 2000, 4000, 8000]
CC1 = [10, 40, 70, 100, 127]
CC11 = [32, 64, 96, 127]

def bands(x, t0):
    m = x[int((t0 + 1.0) * SR):int((t0 + 2.4) * SR)].mean(axis=1)
    s = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    e = np.array([s[(f >= c / np.sqrt(2)) & (f < c * np.sqrt(2))].sum() for c in CENTERS])
    return 10 * np.log10(e / e.sum() + 1e-15)

prefix = sys.argv[1] if len(sys.argv) > 1 else "out/sso/a"
print("share of energy above 1.4 kHz (dB of total) and largest band change, CC1 40 -> 127")
for ch, name in NAMES.items():
    x, _ = sf.read(f"{prefix}_cc_ch{ch:02d}.wav", dtype="float64")
    b1 = {v: bands(x, 0.3 + 4.0 * i) for i, v in enumerate(CC1)}
    b11 = {v: bands(x, 0.3 + 4.0 * (5 + j)) for j, v in enumerate(CC11)}
    hi = lambda b: 10 * np.log10((10 ** (b[4:] / 10)).sum())
    d1 = b1[127] - b1[40]
    d11 = b11[127] - b11[32]
    print(f"  {name:20s} hi-share CC1 " + " ".join(f"{v}:{hi(b1[v]):6.1f}" for v in CC1)
          + f" | max band change CC1 40->127 {np.abs(d1).max():5.1f} dB, CC11 32->127 {np.abs(d11).max():4.1f} dB")
