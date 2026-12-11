"""Extract notes from the Domino piano-roll video (lNlQkC6Ln2E), one run per note, with its colour.
Rows: y_center(r) = Y0 + DY*r, r=0 is a C (top), pitch = C_TOP - r.  Columns: global X across pages."""
import numpy as np, json
P = np.load('cache/nico_pages.npy').astype(float)
Y0, DY = 0.83, 3.764
XL, XR = 47, 479
def satmap(p):
    mx, mn = p.max(-1), p.min(-1)
    return (mx - mn) / (mx + 1)
def mask(p):
    return (satmap(p) > 0.25).astype(float)[5:355, XL:XR]
# page offsets
offs = [0]
for k in range(len(P) - 1):
    a, b = mask(P[k]), mask(P[k + 1]); W = XR - XL
    best = max(((a[:, s:] * b[:, :W - s]).sum() / (min(a[:, s:].sum(), b[:, :W - s].sum()) + 1), s) for s in range(300, 400))
    offs.append(offs[-1] + best[1])
    print(k, best)
# bar phase per page from vertical grid lines (dark grey columns)
def gridcols(p):
    g = p[5:355, XL:XR].mean(-1)
    s = satmap(p)[5:355, XL:XR]
    grey = ((g < 215) & (s < 0.08)).mean(0)
    return grey
prof = {}
for k in range(len(P)):
    gc = gridcols(P[k])
    for x, v in enumerate(gc):
        X = offs[k] + x
        prof.setdefault(X, []).append(v)
Xs = np.array(sorted(prof)); pv = np.array([np.median(prof[X]) for X in Xs])
best = None
for per in np.arange(100.5, 102.0, 0.02):
    for ph in np.arange(0, per, 0.5):
        idx = np.round((np.arange(ph, Xs[-1], per))).astype(int)
        idx = idx[idx < len(pv)]
        sc = pv[idx].mean()
        if best is None or sc > best[0]: best = (sc, per, ph)
print('bar grid', best)
_, PER, PH = best
# runs
runs = []
for k in range(len(P)):
    p = P[k]; s = satmap(p)
    x_hi = XR if k == len(P) - 1 else min(XR, XL + (offs[k + 1] - offs[k]) + 20)
    x_lo = XL if k == 0 else XL + 20
    for r in range(0, 96):
        yc = Y0 + DY * r
        y = int(round(yc))
        if y < 3 or y > 356: continue
        ys = [y - 1, y, y + 1]
        cols = []
        for x in range(x_lo, x_hi):
            cand = [(s[yy, x], yy) for yy in ys]
            sv, yy = max(cand)
            cols.append((x, sv, p[yy, x]))
        cur = []
        def flush():
            if len(cur) >= 2:
                c = np.array([q[2] for q in cur]).mean(0)
                runs.append(dict(page=k, r=r, x0=cur[0][0], x1=cur[-1][0] + 1, X0=offs[k] + cur[0][0] - XL,
                                 X1=offs[k] + cur[-1][0] + 1 - XL, rgb=[round(v, 1) for v in c]))
        for x, sv, c in cols:
            if sv > 0.12:
                if cur:
                    pc = np.array([q[2] for q in cur[-3:]]).mean(0)
                    if np.abs(c - pc).max() > 45:
                        flush(); cur = []
                cur.append((x, sv, c))
            else:
                flush(); cur = []
        flush()
json.dump(dict(offs=offs, bar_px=PER, bar_phase=PH, Y0=Y0, DY=DY, runs=runs), open('cache/nico_runs.json', 'w'))
print(len(runs), 'runs')
