#!/usr/bin/env python3
"""kontakt_start_test.py -- after the chown of /Users/Shared/Native Instruments:
does Kontakt 7/8 (VST3) start in DawDreamer WITHOUT krun.sh / redirect.dylib?
Before the fix it aborted in the ProductScan thread (create_directories EACCES).
Ends with os._exit(0) to skip Kontakt's crashing static destructors (separate issue).
usage: _env.nosync/venv/bin/python -I research/crash_check/kontakt_start_test.py [7|8]
"""
import os
import sys
import time

import dawdreamer as daw
import numpy as np

ver = sys.argv[1] if len(sys.argv) > 1 else "8"
eng = daw.RenderEngine(44100, 512)
t0 = time.time()
p = eng.make_plugin_processor("k", f"/Library/Audio/Plug-Ins/VST3/Kontakt {ver}.vst3")
eng.load_graph([(p, [])])
time.sleep(5.0)            # give the ProductScan thread time to run (it aborted ~1 s after load before)
eng.render(1.0)
a = eng.get_audio()
print(f"Kontakt {ver}: loaded+scanned OK in {time.time() - t0:.1f} s, audio {a.shape}, finite={bool(np.isfinite(a).all())}", flush=True)
print("installed_products exists:", os.path.isdir("/Users/Shared/Native Instruments/installed_products"), flush=True)
sys.stdout.flush(); sys.stderr.flush()
os._exit(0)
