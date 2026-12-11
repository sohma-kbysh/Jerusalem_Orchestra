import numpy as np, json, colorsys
D = json.load(open('cache/nico_runs.json'))
P = np.load('cache/nico_pages.npy').astype(float)
Y0, DY = D['Y0'], D['DY']
CLS = [  # name, hue range, L range
    ('red', (340, 368), (.48, .80)), ('brown', (6, 23), (.56, .72)), ('orange', (23, 40), (.42, .63)),
    ('mustard', (40, 56), (.58, .78)), ('lime', (56, 82), (.58, .78)), ('ltgreen', (92, 116), (.52, .72)),
    ('green2', (120, 147), (.55, .75)), ('teal', (147, 175), (.48, .60)), ('ltblue', (196, 214), (.53, .67)),
    ('blue', (214, 233), (.50, .67)), ('dkblue', (226, 250), (.33, .50)), ('purple', (262, 296), (.56, .72))]
def classify(h, l):
    for name, (h0, h1), (l0, l1) in CLS:
        hh = h if h >= h0 else h + 360
        if h0 <= hh < h1 and l0 <= l < l1: return name
    return None
notes = []
for r in D['runs']:
    p = P[r['page']]; y = int(round(Y0 + DY * r['r']))
    best = None
    for yy in (y - 1, y, y + 1):
        seg = p[yy, r['x0']:r['x1']]
        mx, mn = seg.max(-1), seg.min(-1)
        s = ((mx - mn) / (mx + 1)).mean()
        if best is None or s > best[0]: best = (s, np.median(seg, 0))
    h, l, s = colorsys.rgb_to_hls(*(best[1] / 255))
    c = classify(h * 360, l)
    notes.append(dict(r, h=round(h * 360, 1), l=round(l, 3), s=round(s, 3), cls=c))
json.dump(dict(D, runs=notes), open('cache/nico_runs_cls.json', 'w'))
from collections import Counter
print(Counter(n['cls'] for n in notes))
