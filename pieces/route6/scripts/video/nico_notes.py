"""Clean the classified runs into notes: drop pale edge duplicates, merge, convert to bars and pitch rows."""
import numpy as np, json
D = json.load(open('cache/nico_runs_cls.json'))
R = D['runs']; PER, PH = D['bar_px'], D['bar_phase']
by = {}
for i, n in enumerate(R): by.setdefault(n['page'], []).append(i)
drop = set()
for k, idx in by.items():
    for i in idx:
        a = R[i]
        for j in idx:
            b = R[j]
            if abs(a['r'] - b['r']) != 1: continue
            ov = min(a['x1'], b['x1']) - max(a['x0'], b['x0'])
            if ov <= 0.5 * (a['x1'] - a['x0']): continue
            # a is an edge of b if a is unclassified/paler
            if (a['cls'] is None and b['cls'] is not None) or (a['cls'] == b['cls'] and a['l'] > b['l'] + 0.04) \
               or (a['cls'] is None and b['cls'] is None and a['l'] > b['l']):
                drop.add(i)
notes = [dict(R[i]) for i in range(len(R)) if i not in drop and R[i]['cls'] is not None]
for n in notes:
    n['bar0'] = (n['X0'] - PH) / PER
    n['bar1'] = (n['X1'] - PH) / PER
json.dump(dict(meta={k: v for k, v in D.items() if k != 'runs'}, notes=notes), open('cache/nico_notes.json', 'w'))
from collections import Counter
print(len(R), 'runs ->', len(notes), 'notes;', Counter(n['cls'] for n in notes))
