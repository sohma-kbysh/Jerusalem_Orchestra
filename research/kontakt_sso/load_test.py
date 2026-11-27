#!/usr/bin/env python3
"""load_test.py -- load a constructed Kontakt state and play a few notes.

Usage: ./krun.sh load_test.py <state> [warmup_s] [note]
Writes out/load_test.wav and prints levels per second, then re-saves the
plugin's own state (out/after_load.state) so its tree can be inspected.
"""
import kexit  # noqa: E402  (os._exit at the end: Kontakt crashes in its exit-time destructors)

kexit.install()
import sys
import time
from pathlib import Path

import dawdreamer as daw
import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
PLUGIN = "/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3"
SR, BLOCK = 44100, 512
state = sys.argv[1]
warm = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
note = int(sys.argv[3]) if len(sys.argv) > 3 else 67

eng = daw.RenderEngine(SR, BLOCK)
t0 = time.time()
p = eng.make_plugin_processor("k", PLUGIN)
print(f"plugin {time.time() - t0:.1f} s")
t0 = time.time()
ok = p.load_state(state)
print(f"load_state -> {ok} in {time.time() - t0:.1f} s")
eng.load_graph([(p, [])])
t0 = time.time()
eng.render(warm)
print(f"warm-up render {warm} s in {time.time() - t0:.1f} s; peak {np.abs(eng.get_audio()).max():.3g}")
p.save_state(str(HERE / "out" / "after_load.state"))
for k, t in enumerate((0.5, 3.0, 5.5)):
    p.add_midi_note(note + (0, 2, 4)[k], 100, t, 2.0)
eng.load_graph([(p, [])])
t0 = time.time()
eng.render(9.0)
a = eng.get_audio()
print(f"render 9 s in {time.time() - t0:.1f} s; shape {a.shape}")
st = a[:2].T
sf.write(HERE / "out" / "load_test.wav", st, SR, subtype="FLOAT")
act = [i for i in range(a.shape[0]) if np.abs(a[i]).max() > 0]
print("active output channels:", act)
for s in range(9):
    seg = st[s * SR:(s + 1) * SR]
    print(f"  {s}-{s + 1} s: rms {20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-12):6.1f} dBFS")
