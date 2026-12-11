"""compare_union.py -- check the score transcription against the note union
read from z4kky's video (scripts/video/union.py, imported, not edited).

1. finds the beat offset score -> Studio One by maximising exact
   (pitch, onset) matches of the pitched parts;
2. per part: share of score notes with a union note of the same pitch at the
   same onset (exact), of the same pitch class (octave error allowed),
   with a union note within a 16th of the onset at the same pitch, and with
   a union note of the same pitch already sounding at the onset ("held": the
   union merges repeated and tied notes);
3. percussion: union has no GM drum lanes, so each drum part is matched
   against every union pitch and the best lane is reported;
4. writes the unmatched notes to mismatches.txt (for re-reading the images).

    python compare_union.py [top_pitch=90]"""
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "scripts" / "video"))
import summer_score as S
import union

NAMES = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
nm = lambda p: f"{NAMES[p % 12]}{p // 12 - 1}"
DRUMS = {"cym", "sd", "bd"}


def q(x):
    return round(x * 4) / 4  # the union is on a 16th grid


def main(top=90):
    U = union.load(top)
    score = S.notes()
    pitched = [n for n in score if n["part"] not in DRUMS]
    uset = {(n["p"], n["s"]) for n in U}

    # 1. offset
    best = max(range(200, 280), key=lambda off: sum((n["p"], q(n["s"] + off)) in uset for n in pitched))
    off = best
    so_bar1 = (S.bar_start(1) + off) / 4 + 1
    lo, hi = S.bar_start(0) + off - 0.01, S.bar_start(S.N_BARS + 1) + off
    W = [n for n in U if lo <= n["s"] < hi]
    by_onset = defaultdict(list)
    for n in W:
        by_onset[n["s"]].append(n)
    print(f"offset {off} beats: score bar 1 = Studio One bar {so_bar1:g}; "
          f"{len(W)} union notes in the summer window")

    # 2. pitched parts
    rows, miss = [], []
    for part in S.PARTS:
        if part["key"] in DRUMS:
            continue
        ns = [n for n in pitched if n["part"] == part["key"]]
        ex = pc = near = held = 0
        for n in ns:
            t = q(n["s"] + off)
            here = by_onset.get(t, [])
            if any(u["p"] == n["p"] for u in here):
                ex += 1
                continue
            if any((u["p"] - n["p"]) % 12 == 0 for u in here):
                pc += 1
                kind = "octave"
            elif any(u["p"] == n["p"] for d in (-0.25, 0.25) for u in by_onset.get(t + d, [])):
                near += 1
                kind = "shifted 16th"
            elif any(u["p"] == n["p"] and u["s"] < t < u["s"] + u["d"] for u in W):
                held += 1
                kind = "held"
            else:
                kind = "missing"
            ctx = sorted({u["p"] for d in (-0.25, 0, 0.25) for u in by_onset.get(t + d, [])
                          if abs(u["p"] - n["p"]) <= 4})
            miss.append((part["key"], n["bar"], n["beat"], nm(n["p"]), n["written"], kind,
                         " ".join(nm(p) for p in ctx)))
        rows.append((part["name"], len(ns), ex, pc, near, held))

    # 3. drums: best lane per part
    drows = []
    for part in S.PARTS:
        if part["key"] not in DRUMS:
            continue
        ns = [n for n in score if n["part"] == part["key"]]
        onsets = [q(n["s"] + off) for n in ns]
        lanes = {}
        for p in range(30, 70):
            have = {u["s"] for u in W if u["p"] == p}
            lanes[p] = sum(t in have for t in onsets)
        top3 = sorted(lanes.items(), key=lambda kv: -kv[1])[:3]
        drows.append((part["name"], len(ns), top3))

    # report
    print(f"\n{'part':12s} {'notes':>5s} {'exact':>6s} {'+oct':>6s} {'+16th':>6s} {'+held':>6s}")
    tot = [0, 0, 0, 0, 0]
    for name, n, ex, pc, near, held in rows:
        print(f"{name:12s} {n:5d} {ex / n:6.0%} {(ex + pc) / n:6.0%} {(ex + pc + near) / n:6.0%}"
              f" {(ex + pc + near + held) / n:6.0%}")
        for i, v in enumerate((n, ex, pc, near, held)):
            tot[i] += v
    n, ex, pc, near, held = tot
    print(f"{'all pitched':12s} {n:5d} {ex / n:6.0%} {(ex + pc) / n:6.0%} {(ex + pc + near) / n:6.0%}"
          f" {(ex + pc + near + held) / n:6.0%}")
    print("\ndrums (onset matches in the best union lanes):")
    for name, n, top3 in drows:
        print(f"  {name:12s} {n:3d} hits: " + ", ".join(f"{nm(p)}({p}) {c / n:.0%}" for p, c in top3))

    with open(HERE / "mismatches.txt", "w") as f:
        f.write(f"# offset {off} beats (score bar 1 = Studio One bar {so_bar1:g})\n")
        f.write("# part bar beat concert written kind | union pitches within a 16th and 4 semitones\n")
        for m in miss:
            f.write("%-5s %2d %5.3g %-4s %-4s %-12s | %s\n" % m)
    print(f"\n{len(miss)} unmatched pitched notes -> {HERE / 'mismatches.txt'}")
    return off, rows, drows, miss


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 90)
