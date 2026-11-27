#!/usr/bin/env python3
"""Cross-check two .mse containers that should hold the same samples
(VSCO2 Orchestra.vst/Resources/x.mse vs Sketching Orchestra x.vst3.mse).

usage: msecross.py A.mse B.mse
Walks A in 64 KiB blocks and checks whether each block appears in B at the
current byte shift (re-synchronising with a local search when needed).
Prints the matching ranges of A.  Regions where the two copies disagree mean
at least one copy is damaged there.
"""
import sys

BS = 64 * 1024
A, B = sys.argv[1], sys.argv[2]
a = open(A, "rb").read()
b = open(B, "rb").read()
shift = 0
matched = []  # [start, end) in A
nblk = nmatch = 0
for pos in range(0, len(a) - BS + 1, BS):
    nblk += 1
    blk = a[pos:pos + BS]
    ok = b[pos + shift:pos + shift + BS] == blk
    if not ok:
        # re-sync: look for the first 256 bytes of the block near the old shift
        lo = max(0, pos + shift - 4 * BS)
        hi = min(len(b), pos + shift + 4 * BS + BS)
        j = b.find(blk[:256], lo, hi)
        if j >= 0 and b[j:j + BS] == blk:
            shift = j - pos
            ok = True
    if ok:
        nmatch += 1
        if matched and matched[-1][1] == pos:
            matched[-1][1] = pos + BS
        else:
            matched.append([pos, pos + BS])
MiB = 2 ** 20
print(f"{A.split('/')[-1]}  vs  {B.split('/')[-1]}")
print(f"  A={len(a)/MiB:.1f} MiB B={len(b)/MiB:.1f} MiB  matching blocks {nmatch}/{nblk} "
      f"({100*nmatch/max(nblk,1):.1f}%)  ranges={len(matched)}")
for s, e in matched[:8]:
    print(f"    A[{s/MiB:.2f} .. {e/MiB:.2f} MiB]")
first_div = matched[0][1] if matched and matched[0][0] == 0 else 0
print(f"  identical prefix: {first_div/MiB:.2f} MiB ({100*first_div/len(a):.1f}% of A)")
