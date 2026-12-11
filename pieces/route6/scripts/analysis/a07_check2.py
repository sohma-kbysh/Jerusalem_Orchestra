"""a07_check2.py -- cleaner transcription checks on top of a06 (needs analysis/cache/z4_semi16.npy, orig_semi16.npy).

1. drum keys: pitches whose notes are almost all 1/16 on a fixed key and show no pitched energy -> excluded.
2. semitone suspects (pitch not a spectral peak, a neighbouring semitone is), grouped by position in the 19-bar
   cycle so that errors repeated in every season (arrangement / systematic) are told apart from one-off misreads.
3. bass line: lowest strong audio pitch per 8th (z4kky) vs lowest union note sounding then.
4. unexplained strong audio peaks, grouped across seasons.
Writes analysis/cache/check2.json, prints a summary.
"""
import collections
import json
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa

LO, NSEMI = 21, 96
Z = np.load(CACHE / "z4_semi16.npy")
O = np.load(CACHE / "orig_semi16.npy")
un = union_notes(90)
N16 = Z.shape[1]


def pos(s):
    """z4 beat -> (season, orig bar, beat-in-bar)"""
    b = int(s // 4) + 1
    return (b - 4) // 19 + 1, (b - 4) % 19 + 1, round(s % 4 + 1, 2)


# ---------- 1. drum keys ----------
by_p = collections.defaultdict(list)
for n in un:
    by_p[n["p"]].append(n)
drum_keys = []
for p, ns in by_p.items():
    short = np.mean([n["d"] <= 0.25 for n in ns])
    i = p - LO
    pk = []
    for n in ns:
        f = int(round(n["s"] * 4))
        if 0 < f < N16 and 1 <= i < NSEMI - 1:
            pk.append(Z[i, f] - max(Z[i - 1, f], Z[i + 1, f]))
    if len(ns) >= 100 and short > 0.9 and np.median(pk) < 0:
        drum_keys.append(dict(pitch=nm(p), midi=p, n=len(ns), short=round(float(short), 2), median_peak_db=round(float(np.median(pk)), 1)))
DK = {d["midi"] for d in drum_keys}
print("drum keys:", drum_keys)
pitched = [n for n in un if n["p"] not in DK]

# ---------- 2. semitone suspects ----------
sus = collections.defaultdict(list)
for n in pitched:
    f0 = int(round(n["s"] * 4)); nf = max(1, min(int(round(n["d"] * 4)), 4)); i = n["p"] - LO
    if not (2 <= i < NSEMI - 2) or f0 < 1 or f0 + nf > N16 or n["s"] < 12:
        continue
    seg = Z[:, f0:f0 + nf].mean(1)
    peak = seg[i] - max(seg[i - 1], seg[i + 1])
    pb = seg[i - 1] - max(seg[i - 2], seg[i])
    pa = seg[i + 1] - max(seg[i], seg[i + 2])
    if peak < -3 and max(pb, pa) > 6 and max(seg[i - 1], seg[i + 1]) > -40:
        se, ob, bt = pos(n["s"])
        sus[(ob, bt, n["p"])].append(dict(season=se, z4bar=int(n["s"] // 4) + 1, faint=n["faint"], d=n["d"],
                                         peak=round(float(peak), 1), better=nm(n["p"] - 1 if pb > pa else n["p"] + 1)))
rows = []
for (ob, bt, p), L in sus.items():
    rows.append(dict(orig_bar=ob, beat=bt, pitch=nm(p), better=L[0]["better"], seasons=sorted({x["season"] for x in L}),
                     z4bars=sorted({x["z4bar"] for x in L}), faint=[x["faint"] for x in L], worst_peak=min(x["peak"] for x in L)))
rows.sort(key=lambda r: (-len(r["seasons"]), r["orig_bar"], r["beat"]))
print(f"\nsemitone suspects (pitched notes): {sum(len(v) for v in sus.values())} notes at {len(rows)} positions")
print(" in all 4 seasons:")
for r in rows:
    if len(r["seasons"]) == 4:
        print(f"   orig bar {r['orig_bar']:2d} beat {r['beat']:<5} {r['pitch']:4s} -> audio peak at {r['better']:4s}  z4 bars {r['z4bars']}  faint {r['faint']}")
print(" in 1-2 seasons (likely reading errors):")
for r in rows:
    if len(r["seasons"]) <= 2 and r["worst_peak"] < -8:
        print(f"   z4 bars {r['z4bars']} beat {r['beat']:<5} {r['pitch']:4s} -> {r['better']:4s}  peak {r['worst_peak']}  faint {r['faint']}")

# ---------- 3. bass line ----------
bass_rows = []
for e in range(3 * 8 + 0, 79 * 8):  # 8ths from bar 4
    f = e * 2
    col = Z[:, f:f + 2].mean(1)
    cand = [i for i in range(1, 60 - LO) if col[i] > -22 and col[i] > col[i - 1] and col[i] > col[i + 1]]
    a_low = LO + cand[0] if cand else None
    snd = [n["p"] for n in pitched if n["s"] <= e / 2 + 1e-6 < n["s"] + n["d"]]
    u_low = min(snd) if snd else None
    if a_low is None or u_low is None:
        continue
    if a_low % 12 != u_low % 12:
        # does union have the audio's bass pitch class anywhere low (<= C3) at that time?
        low_pcs = {p % 12 for p in snd if p < 48}
        se, ob, bt = pos(e / 2)
        bass_rows.append(dict(z4bar=int(e // 8) + 1, season=se, orig_bar=ob, beat=bt, audio_low=nm(a_low), union_low=nm(u_low),
                              audio_pc_in_union_low=(a_low % 12) in low_pcs))
grp = collections.defaultdict(list)
for r in bass_rows:
    grp[(r["orig_bar"], r["beat"], r["audio_low"], r["union_low"])].append(r["season"])
print(f"\nbass mismatches (audio lowest peak vs union lowest note, pitch class): {len(bass_rows)} eighths")
for (ob, bt, a, u), ss in sorted(grp.items(), key=lambda kv: (-len(kv[1]), kv[0][0], kv[0][1])):
    if len(ss) >= 2:
        print(f"   orig bar {ob:2d} beat {bt:<4} audio {a:4s} union {u:4s} seasons {sorted(ss)}")

# ---------- 4. unexplained peaks ----------
expl = np.zeros((NSEMI, N16), bool)
for n in pitched:
    f0 = int(round(n["s"] * 4)); f1 = int(round((n["s"] + n["d"]) * 4)) + 2
    for h in (0, 12, 19, 24, 28, 31, 34, 36):
        i = n["p"] - LO + h
        for di in ((-1, 0, 1) if h >= 24 else (0,)):
            if 0 <= i + di < NSEMI:
                expl[i + di, max(f0, 0):min(f1, N16)] = True
un_rows = collections.defaultdict(list)
for f in range(3 * 16, 79 * 16, 2):
    col = Z[:, f:f + 2].mean(1)
    for i in range(1, 79 - LO):
        if col[i] > -25 and col[i] - max(col[i - 1], col[i + 1]) > 8 and not expl[i, f:f + 2].any():
            se, ob, bt = pos(f / 4)
            un_rows[(ob, bt, nm(LO + i))].append((se, round(float(col[i]), 1)))
print("\nunexplained strong peaks (> -25 dB, 8 dB over neighbours), by cycle position:")
items = sorted(un_rows.items(), key=lambda kv: (-len({s for s, _ in kv[1]}), kv[0][0], kv[0][1]))
for (ob, bt, p), L in items[:60]:
    print(f"   orig bar {ob:2d} beat {bt:<5} {p:4s} seasons {sorted({s for s, _ in L})}  max {max(v for _, v in L)} dB")
(CACHE / "check2.json").write_text(json.dumps(dict(drum_keys=drum_keys, semitone_suspects=rows,
                                                   bass_mismatch=[dict(orig_bar=k[0], beat=k[1], audio=k[2], union=k[3], seasons=sorted(v)) for k, v in grp.items()],
                                                   unexplained=[dict(orig_bar=k[0], beat=k[1], pitch=k[2], seasons=sorted({s for s, _ in v})) for k, v in items]), indent=1))
