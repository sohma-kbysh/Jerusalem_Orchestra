"""a09_pitchbias.py -- is the pitch reading of the video union biased?  For every pitched note (D3 drum key
excluded), find which of p-2..p+2 is the strongest local spectral peak in the z4kky audio during the note's first
1/8, and tabulate the offset separately for bright and faint notes, by register and by season / page.
Also: same table against the ORIGINAL audio (season mapped to the 19-bar cycle)."""
import collections, json, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
LO = 21
Z = np.load(CACHE / "z4_semi16.npy"); O = np.load(CACHE / "orig_semi16.npy")
un = [n for n in union_notes(90) if n["p"] != 50 and n["s"] >= 11]
def best_off(M, f0, p, nf=2):
    seg = M[:, f0:f0 + nf].mean(1); i = p - LO
    sc = {}
    for d in (-2, -1, 0, 1, 2):
        j = i + d
        sc[d] = seg[j] - max(seg[j - 1], seg[j + 1])
    d = max(sc, key=sc.get)
    return d if sc[d] > 3 else None
res = collections.defaultdict(collections.Counter)
by_bar = collections.defaultdict(collections.Counter)
for n in un:
    f0 = int(round(n["s"] * 4))
    if not (24 <= n["p"] <= 100): continue
    dz = best_off(Z, f0, n["p"])
    b = int(n["s"] // 4) + 1
    ob = (b - 4) % 19
    fo = ob * 16 + int(round((n["s"] % 4) * 4))
    do = best_off(O, fo, n["p"]) if fo + 2 <= O.shape[1] else None
    reg = "low<C3" if n["p"] < 48 else ("mid C3-C5" if n["p"] < 72 else "high>=C5")
    k = ("faint" if n["faint"] else "bright", reg)
    res[("z4",) + k][dz] += 1
    res[("orig",) + k][do] += 1
    by_bar[(b, n["faint"])][dz] += 1
out = {}
for k in sorted(res):
    c = res[k]; tot = sum(c.values())
    row = {str(d): c[d] for d in (-2, -1, 0, 1, 2, None)}
    out["/".join(k)] = row
    print(f"{'/'.join(k):28s} n={tot:4d}  exact {c[0]/tot:5.1%}  -1 {c[-1]/tot:5.1%}  +1 {c[1]/tot:5.1%}  +-2 {(c[-2]+c[2])/tot:5.1%}  no-peak {c[None]/tot:5.1%}")
# bars where faint notes are mostly off by one
print("\nbars with >=3 faint notes and >=50% of them off by one semitone in the z4 audio:")
bad = []
for (b, f), c in sorted(by_bar.items()):
    tot = sum(v for d, v in c.items() if d is not None)
    if f and tot >= 3 and (c[-1] + c[1]) / tot >= 0.5:
        bad.append(dict(z4bar=b, n=tot, minus1=c[-1], plus1=c[1], exact=c[0]))
        print(f"  z4 bar {b:2d}: exact {c[0]}, -1 {c[-1]}, +1 {c[1]} (of {tot} with a peak)")
(CACHE / "pitchbias.json").write_text(json.dumps(dict(table=out, faint_bad_bars=bad), indent=1))
