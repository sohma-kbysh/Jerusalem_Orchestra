#!/usr/bin/env python3
"""
check.py -- measurements of a mix (the checks used while mixing, 2026-12-07):

  harp per 3 s        loudness (LUFS) of the harp as mixed
  strings re harp     all strings against the harp, per 3 s (the line must stay on top)
  mix short-term      the master's loudness per 3 s (the shape of the piece)
  bands               energy per band re 200-1000 Hz, of the master and of the harp
  harp attacks        attack peaks (an outlier is an odd sample) and > 8 kHz re peak
                      (an outlier is a click or a buzzy layer)

    python check.py TAG        (renders/Arpeggios_in_G_TAG.wav / .json)
"""
from __future__ import annotations

import json
import sys

import mido
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

from _paths import ROOT

SR = 44100


def main():
    tag = sys.argv[1]
    info = json.loads((ROOT / "renders" / f"Arpeggios_in_G_{tag}.json").read_text())
    print({k: v for k, v in info.items() if k != "stems"})
    for k, v in info["stems"].items():
        print(f"  {k:11s} {v}")
    m = pyln.Meter(SR, block_size=0.4)
    strings = h = None
    for j in json.loads((ROOT / "midi" / "jobs.json").read_text())["jobs"]:
        y, _ = sf.read(ROOT / "_render_cache.nosync" / "jobs" / f"{j['name']}.wav", dtype="float64", always_2d=True)
        y *= 10 ** (info["stems"][j["stem"]]["gain_db"] / 20)
        if j["stem"] == "Harp":
            h = y
        else:
            strings = y if strings is None else strings[:len(y)] + y[:len(strings)]

    def lufs(z, a, b):
        try:
            return round(m.integrated_loudness(z[int(a * SR):int(b * SR)]), 1)
        except ValueError:
            return float("nan")

    mix, _ = sf.read(ROOT / "renders" / f"Arpeggios_in_G_{tag}.wav", dtype="float64")
    print("harp per 3 s     :", [lufs(h, a, a + 3) for a in range(0, 48, 3)])
    print("strings re harp  :", [round(lufs(strings, a, a + 3) - lufs(h, a, a + 3), 1) for a in range(9, 45, 3)], "(from 9 s)")
    print("mix short-term   :", [lufs(mix, a, a + 3) for a in range(0, int(len(mix) / SR) - 2, 3)])

    def bands(z):
        z = z.mean(1)
        f = np.fft.rfftfreq(len(z), 1 / SR)
        P = np.abs(np.fft.rfft(z)) ** 2
        b = lambda a, c: 10 * np.log10(P[(f >= a) & (f < c)].sum())  # noqa: E731
        r = b(200, 1000)
        return {k: round(b(*v) - r, 1) for k, v in {"40-100": (40, 100), "100-200": (100, 200), "1-4k": (1000, 4000),
                                                     "4-8k": (4000, 8000), "8-16k": (8000, 16000)}.items()}
    print("mix bands re 200-1000 Hz :", bands(mix))
    print("harp bands re 200-1000 Hz:", bands(h))
    hp = signal.sosfilt(signal.butter(4, 8000, "highpass", fs=SR, output="sos"), h.mean(1))
    t, pk, br = 0.0, [], []
    for msg in mido.MidiFile(ROOT / "midi" / "jobs" / "harp.mid").tracks[0]:
        t += mido.tick2second(msg.time, 960, 500000)
        if msg.type == "note_on" and msg.velocity > 0:
            a, b = int(t * SR), int((t + 0.12) * SR)
            P = np.abs(h[a:b]).max()
            pk.append(20 * np.log10(P))
            br.append(20 * np.log10(np.abs(hp[a:b]).max() / P))
    print(f"harp attacks: peak median {np.median(pk):.1f}, max {max(pk):.1f}, sd {np.std(pk):.1f} dB; "
          f"> 8 kHz re peak median {np.median(br):.1f}, max {max(br):.1f} dB")


if __name__ == "__main__":
    main()
