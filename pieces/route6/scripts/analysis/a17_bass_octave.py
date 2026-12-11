"""a17_bass_octave.py -- do the low union notes sound at the written pitch or an octave lower in the z4kky audio?
For every union note below C4 lasting >= 1/8 (D3 drum key excluded): peak-ness of p, p-12 and p+12 in the z4kky
semitone CQT over the note's first 1/8.  Also lists notes where p-12 is a clear peak and p is not.
Writes analysis/cache/bass_octave.json"""
import json, sys, collections
sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
LO = 21
Z = np.load(CACHE / "z4_semi16.npy")
un = [n for n in union_notes(90) if n["p"] != 50 and n["s"] >= 12 and n["d"] >= 0.5 and n["p"] < 60]
def pk(seg, i):
    if not (1 <= i < len(seg) - 1): return -99.0
    return float(seg[i] - max(seg[i - 1], seg[i + 1]))
rows = []
for n in un:
    f0 = int(round(n["s"] * 4)); seg = Z[:, f0:f0 + 2].mean(1); i = n["p"] - LO
    rows.append(dict(bar=int(n["s"] // 4) + 1, beat=round(n["s"] % 4 + 1, 2), p=n["p"], name=nm(n["p"]), d=n["d"], faint=n["faint"],
                     at=round(pk(seg, i), 1), below=round(pk(seg, i - 12), 1), above=round(pk(seg, i + 12), 1),
                     lv_at=round(float(seg[i]), 1), lv_below=round(float(seg[i - 12]), 1) if i >= 12 else None))
by_reg = collections.defaultdict(lambda: collections.Counter())
for r in rows:
    reg = "<C2" if r["p"] < 36 else ("C2-B2" if r["p"] < 48 else "C3-B3")
    k = "written" if r["at"] > 3 and r["at"] >= r["below"] else ("8vb" if r["below"] > 3 else "unclear")
    by_reg[reg][k] += 1
for reg in ("<C2", "C2-B2", "C3-B3"):
    print(reg, dict(by_reg[reg]))
sus = [r for r in rows if r["below"] > 6 and r["at"] < 0 and r["lv_below"] is not None and r["lv_below"] > -30]
print(f"\nnotes heard an octave lower than written (p-12 a clear peak, p not): {len(sus)}")
grp = collections.defaultdict(list)
for r in sus:
    grp[((r["bar"] - 4) % 19 + 1, r["beat"], r["name"])].append(r["bar"])
for (ob, bt, name), bars in sorted(grp.items()):
    print(f"  orig bar {ob:2d} beat {bt:<5} written {name:4s} heard 8vb  z4 bars {bars}")
(CACHE / "bass_octave.json").write_text(json.dumps(dict(by_register={k: dict(v) for k, v in by_reg.items()}, octave_low=sus), indent=1))
