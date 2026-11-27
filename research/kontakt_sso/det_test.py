#!/usr/bin/env python3
"""det_test.py -- determinism / drop-out test of headless Kontakt rendering.

Plays a fixed pseudo-random sequence (40 notes, 2 per second, pitch 36..96,
velocity 30..120) after a wall-clock warm-up and writes the result.
Run it twice and compare with --compare.

Usage: ./krun.sh det_test.py <state> <out.wav> [warm_s]
       python det_test.py --compare a.wav b.wav
"""
import kexit  # noqa: E402  (os._exit at the end: Kontakt crashes in its exit-time destructors)

kexit.install()
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

SR, BLOCK = 44100, 512
rng = np.random.default_rng(1918)
NOTES = [(0.5 + 0.5 * i, int(rng.integers(36, 97)), int(rng.integers(30, 121))) for i in range(40)]


def compare(a, b):
    x, _ = sf.read(a, dtype="float32")
    y, _ = sf.read(b, dtype="float32")
    n = min(len(x), len(y))
    d = x[:n] - y[:n]
    print(f"identical: {np.array_equal(x, y)}  max|diff| {np.abs(d).max():.3g}"
          f"  residual {20 * np.log10(np.sqrt((d ** 2).mean()) / np.sqrt((x ** 2).mean()) + 1e-12):.1f} dB")
    env = np.sqrt(np.convolve(x.mean(axis=1) ** 2, np.ones(441) / 441, "same"))
    quiet = []
    for t, note, vel in NOTES:
        seg = env[int(t * SR):int((t + 0.3) * SR)]
        pk = 20 * np.log10(seg.max() + 1e-12)
        if pk < -70:
            quiet.append((t, note, vel, round(pk, 1)))
    print(f"notes without sound: {len(quiet)} / {len(NOTES)}", quiet[:5])


def render(state, out, warm):
    import dawdreamer as daw
    import mido
    eng = daw.RenderEngine(SR, BLOCK)
    p = eng.make_plugin_processor("k", "/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3")
    p.load_state(state)
    eng.load_graph([(p, [])])
    t0 = time.time()
    while time.time() - t0 < warm:
        eng.render(0.5)
        time.sleep(0.5)
    mid = mido.MidiFile(ticks_per_beat=960)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120)))
    ev = []
    for t, note, vel in NOTES:
        ev.append((t, 1, note, vel))
        ev.append((t + 0.4, 0, note, 0))
    ev.sort()
    now = 0
    for t, on, note, vel in ev:
        tick = int(round(t * 1920))
        tr.append(mido.Message("note_on" if on else "note_off", note=note, velocity=vel, time=tick - now))
        now = tick
    tmp = Path(out).with_suffix(".mid")
    mid.save(tmp)
    p.load_midi(str(tmp), clear_previous=True, beats=False, all_events=True)
    eng.load_graph([(p, [])])
    t0 = time.time()
    eng.render(22.0)
    dt = time.time() - t0
    a = eng.get_audio()[:2].T.astype(np.float32)
    sf.write(out, a, SR, subtype="FLOAT")
    print(f"rendered 22 s in {dt:.2f} s ({22 / dt:.0f}x realtime), peak {np.abs(a).max():.3f}")


if __name__ == "__main__":
    if sys.argv[1] == "--compare":
        compare(sys.argv[2], sys.argv[3])
    else:
        render(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 15)
