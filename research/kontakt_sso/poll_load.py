#!/usr/bin/env python3
"""poll_load.py -- after load_state, wait in wall-clock time and probe with short
notes until Kontakt makes sound; report when the re-saved state changes.

Usage: ./krun.sh poll_load.py <state> [max_wait_s] [note]
"""
import kexit  # noqa: E402  (os._exit at the end: Kontakt crashes in its exit-time destructors)

kexit.install()
import sys
import time
from pathlib import Path

import dawdreamer as daw
import numpy as np

HERE = Path(__file__).resolve().parent
PLUGIN = "/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3"
SR, BLOCK = 44100, 512
state = sys.argv[1]
max_wait = float(sys.argv[2]) if len(sys.argv) > 2 else 90
note = int(sys.argv[3]) if len(sys.argv) > 3 else 67

eng = daw.RenderEngine(SR, BLOCK)
p = eng.make_plugin_processor("k", PLUGIN)
t0 = time.time()
p.load_state(state)
print(f"load_state {time.time() - t0:.1f} s", flush=True)
ref = Path(state).read_bytes()
tmp = HERE / "out" / "_poll.state"
start = time.time()
while time.time() - start < max_wait:
    p.clear_midi()
    p.add_midi_note(note, 100, 0.05, 0.6)
    eng.load_graph([(p, [])])
    eng.render(1.0)
    a = eng.get_audio()
    p.save_state(str(tmp))
    s = tmp.read_bytes()
    print(f"t={time.time() - start:5.1f} s peak {np.abs(a).max():.3g}  state {len(s)} B"
          f" {'(unchanged)' if s == ref else '(CHANGED)'}", flush=True)
    if np.abs(a).max() > 1e-4:
        break
    time.sleep(2.0)
