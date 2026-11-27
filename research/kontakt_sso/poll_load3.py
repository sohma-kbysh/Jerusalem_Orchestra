#!/usr/bin/env python3
"""poll_load3.py -- like poll_load2.py, but pumps the macOS main run loop
(CFRunLoopRunInMode via ctypes) while waiting, so that Kontakt's main-thread
timers / dispatched tasks can run even though DawDreamer has no event loop.

Usage: ./krun.sh poll_load3.py <state> [pre_wait_s] [max_wait_s] [note]
"""
import kexit  # noqa: E402  (os._exit at the end: Kontakt crashes in its exit-time destructors)

kexit.install()
import ctypes
import sys
import time
from pathlib import Path

import dawdreamer as daw
import numpy as np

CF = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
CF.CFRunLoopRunInMode.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_bool]
CF.CFRunLoopRunInMode.restype = ctypes.c_int32
kCFRunLoopDefaultMode = ctypes.c_void_p.in_dll(CF, "kCFRunLoopDefaultMode")


def pump(seconds: float):
    end = time.time() + seconds
    while time.time() < end:
        CF.CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.05, False)


HERE = Path(__file__).resolve().parent
PLUGIN = "/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3"
SR, BLOCK = 44100, 512
state = sys.argv[1]
pre = float(sys.argv[2]) if len(sys.argv) > 2 else 20
max_wait = float(sys.argv[3]) if len(sys.argv) > 3 else 60
note = int(sys.argv[4]) if len(sys.argv) > 4 else 60

eng = daw.RenderEngine(SR, BLOCK)
p = eng.make_plugin_processor("k", PLUGIN)
eng.load_graph([(p, [])])
t0 = time.time()
while time.time() - t0 < pre:
    eng.render(0.25)
    pump(0.5)
print(f"pre-wait {time.time() - t0:.1f} s", flush=True)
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
    pump(2.0)
