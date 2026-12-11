"""score_vs_orig.py -- pitch content of the transcribed score (summer_score.py)
against the soundtrack audio, beat by beat; lists the beats that disagree."""
import glob, sys
import numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'score'))
import summer_score as S
src = (ROOT / 'scripts/check/compare_orig.py').read_text().split("orig = mono(")[0]
exec(src)
orig = mono(glob.glob(str(ROOT / 'source/original/*C6tjVKSK0yk*.wav'))[0])
O = (chroma_frames(orig, 0.854, 19, 4) + chroma_frames(orig, 0.854 + 19 * BAR, 19, 4)) / 2
O = np.roll(O, -3, axis=-1)     # chroma index 0 = A  ->  index 0 = C
NM = ['C','Db','D','Eb','E','F','Gb','G','Ab','A','Bb','B']
notes = [n for n in S.notes() if n['part'] not in ('cym', 'sd', 'bd')]
cs = []
for b in range(19):
    for q in range(4):
        t0 = 4 + 4 * b + q; t1 = t0 + 1
        v = np.zeros(12)
        for n in notes:
            ov = min(n['s'] + n['d'], t1) - max(n['s'], t0)
            if ov > 0: v[n['p'] % 12] += ov
        v /= np.linalg.norm(v) + 1e-9
        c = (v * O[b, q]).sum(); cs.append(c)
        if c < float(sys.argv[1]) if len(sys.argv) > 1 else 0.8:
            o = O[b, q]
            print(f"bar {b+1:2d} beat {q+1}: {c:.2f}  orig {' '.join(NM[i] for i in np.argsort(-o)[:5])}"
                  f"  score {' '.join(NM[i] for i in np.argsort(-v)[:5] if v[i] > 0)}")
print('mean %.3f' % np.mean(cs))
