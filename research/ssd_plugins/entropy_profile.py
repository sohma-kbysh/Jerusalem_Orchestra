#!/usr/bin/env python3
"""Byte-entropy profile of large files in 1 MiB blocks.

usage: entropy_profile.py FILE [FILE ...]
Prints a compact profile string per file (one char per 1 MiB block:
'#' >= 7.9 bits/byte, '+' >= 7.5, '-' >= 6.0, '.' below, '0' all zero) and a
summary.  Used to look for the 'foreign data' tails seen in the corrupted
copies on the SSD (sample containers are normally compressed => ~8 bits/byte).
"""
import sys

import numpy as np

MB = 1 << 20


def ent(block):
    a = np.frombuffer(block, dtype=np.uint8)
    if not a.any():
        return -1.0
    h = np.bincount(a, minlength=256).astype(np.float64)
    p = h[h > 0] / a.size
    return float(-(p * np.log2(p)).sum())


def sym(e):
    if e < 0:
        return "0"
    if e >= 7.9:
        return "#"
    if e >= 7.5:
        return "+"
    if e >= 6.0:
        return "-"
    return "."


for path in sys.argv[1:]:
    es = []
    with open(path, "rb") as f:
        while True:
            b = f.read(MB)
            if not b:
                break
            es.append(ent(b))
    prof = "".join(sym(e) for e in es)
    e = np.array([x for x in es if x >= 0]) if es else np.array([0.0])
    print(f"{path}\n  blocks={len(es)} mean={e.mean():.3f} min={e.min():.3f} "
          f"low(<7.5)={int((e < 7.5).sum())} zero={es.count(-1.0)}")
    for i in range(0, len(prof), 100):
        print("  " + prof[i:i + 100])
