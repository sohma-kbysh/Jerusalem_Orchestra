#!/usr/bin/env python3
"""Compare two files block-by-block and summarise where they differ.

usage: diffruns.py REF FILE [FILE ...]
Prints, for each FILE, the number of differing 4 KiB blocks vs REF, the
fraction, and the first few differing block ranges.  Used to characterise
the corruption found in plug-in bundles on the Logitec SSD.
"""
import sys

BS = 4096


def blocks(path):
    with open(path, "rb") as f:
        while True:
            b = f.read(BS)
            if not b:
                return
            yield b


def compare(ref, other):
    runs, cur, nblk, ndiff = [], None, 0, 0
    for i, (a, b) in enumerate(zip(blocks(ref), blocks(other))):
        nblk += 1
        if a != b:
            ndiff += 1
            if cur and cur[1] == i - 1:
                cur[1] = i
            else:
                cur = [i, i]
                runs.append(cur)
    return nblk, ndiff, runs


def main():
    ref = sys.argv[1]
    for other in sys.argv[2:]:
        nblk, ndiff, runs = compare(ref, other)
        lens = sorted({r[1] - r[0] + 1 for r in runs})
        print(f"{other}\n  blocks={nblk} diff={ndiff} ({100*ndiff/max(nblk,1):.1f}%) "
              f"runs={len(runs)} run_lengths(blocks)={lens[:8]}{'...' if len(lens)>8 else ''}")
        print("  first runs (block idx):", [tuple(r) for r in runs[:6]])


if __name__ == "__main__":
    main()
