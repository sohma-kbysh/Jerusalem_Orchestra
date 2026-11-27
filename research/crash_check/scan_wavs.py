#!/usr/bin/env python3
"""scan_wavs.py -- read-only: open every given WAV fully, report unreadable / NaN / Inf / silent."""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

bad = 0
n = 0
for pat in sys.argv[1:]:
    for p in sorted(Path(".").glob(pat)):
        n += 1
        try:
            x, sr = sf.read(p, dtype="float32", always_2d=True)
        except Exception as e:  # noqa: BLE001
            print("UNREADABLE", p, repr(e)); bad += 1; continue
        fin = bool(np.isfinite(x).all()); pk = float(np.abs(np.nan_to_num(x)).max())
        flag = "" if fin and pk > 1e-4 and len(x) > sr else "  <-- CHECK"
        if flag:
            bad += 1
        print(f"{str(p):62s} {len(x)/sr:8.2f}s {x.shape[1]}ch peak {20*np.log10(pk+1e-12):6.1f} dB finite={fin}{flag}")
print(f"\nscanned {n} files, {bad} flagged")
