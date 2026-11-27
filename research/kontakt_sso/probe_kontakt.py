#!/usr/bin/env python3
"""probe_kontakt.py -- does Kontakt 8 (VST3) load in DawDreamer 0.9.0 without a GUI?

Saves the empty plugin state and the parameter list under research/kontakt_sso/out/.
Usage: _env.nosync/venv/bin/python research/kontakt_sso/probe_kontakt.py [7|8]
"""
import kexit  # noqa: E402  (os._exit at the end: Kontakt crashes in its exit-time destructors)

kexit.install()
import json
import sys
import time
from pathlib import Path

import dawdreamer as daw
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
VER = sys.argv[1] if len(sys.argv) > 1 else "8"
PLUGIN = f"/Library/Audio/Plug-Ins/VST3/Kontakt {VER}.vst3"
SR, BLOCK = 44100, 512

t0 = time.time()
eng = daw.RenderEngine(SR, BLOCK)
p = eng.make_plugin_processor("k", PLUGIN)
print(f"loaded {PLUGIN} in {time.time() - t0:.1f} s")
print("inputs", p.get_num_input_channels(), "outputs", p.get_num_output_channels())
params = p.get_parameters_description()
print("parameters:", len(params))
for d in params[:12]:
    print("  ", d)
(OUT / f"k{VER}_params.json").write_text(json.dumps(params, indent=1, default=str))
p.save_state(str(OUT / f"k{VER}_empty.state"))
print("state bytes", (OUT / f"k{VER}_empty.state").stat().st_size)

# render 2 s with a note to see whether an empty Kontakt makes any sound
p.add_midi_note(60, 100, 0.5, 1.0)
eng.load_graph([(p, [])])
t0 = time.time()
eng.render(2.0)
a = eng.get_audio()
print(f"render 2 s in {time.time() - t0:.2f} s, shape {a.shape}, peak {np.abs(a).max():.3g}")
