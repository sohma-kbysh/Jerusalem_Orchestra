#!/usr/bin/env python3
"""bbc_exit_test.py -- does the production BBC SO path crash at exit/teardown?

Uses dtm/bbc.py (imported read-only, not modified) exactly like render.py does:
bbc.render_midi(preset, midi, seconds) in either
  single : this process, then normal interpreter exit
  pool   : ProcessPoolExecutor(2) workers (as render.py does with 6), normal pool shutdown
Output goes only to research/crash_check/out/.
usage: _env.nosync/venv/bin/python -I research/crash_check/bbc_exit_test.py single|pool [n_jobs]
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "dtm"))
OUT = Path(__file__).resolve().parent / "out"
CASES = [("bbc_violin1", "midi/jobs/vn1.1.mid"), ("bbc_cello", "midi/jobs/vc.1.mid"),
         ("bbc_horn", "midi/jobs/hn12.1.mid"), ("bbc_trumpet", "midi/jobs/tp.1.mid")]


def work(i):
    import bbc
    preset, midi = CASES[i % len(CASES)]
    t0 = time.time()
    x = bbc.render_midi(preset, ROOT / "pieces" / "jerusalem" / midi, 2.0)
    sf.write(OUT / f"bbc_exit_{i}.wav", x, 44100, subtype="FLOAT")
    return i, preset, x.shape, float(np.abs(x).max()), bool(np.isfinite(x).all()), round(time.time() - t0, 1)


if __name__ == "__main__":
    mode = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    if mode == "single":
        print("RESULT", work(0), flush=True)
    else:
        with ProcessPoolExecutor(max_workers=2) as px:
            for r in px.map(work, range(n)):
                print("RESULT", r, flush=True)
    print("END OF MAIN (normal interpreter shutdown follows)", flush=True)
