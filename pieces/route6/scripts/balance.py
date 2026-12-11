"""balance.py -- level of each stem while it plays, per section and pass
(gains of render_bbc.GAIN_DB applied), to check melody / accompaniment."""
import json, sys
import numpy as np, soundfile as sf
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import render_bbc as R
import arrange as A
d = json.loads((R.ROOT / "cache" / "arrangement.json").read_text())
SR = R.SR
secs = []
for P in (0, 1):
    for k, (a, b) in A.SECTIONS.items():
        t0 = A.seconds(A.LEAD + A.LOOP * P + 4 * (max(a, 1) - 1)); t1 = A.seconds(A.LEAD + A.LOOP * P + 4 * b)
        secs.append((f"{k}{P+1}", t0, t1))
secs.append(("END", A.seconds(A.END_BEAT), A.seconds(A.END_BEAT + A.END_LEN)))
stem = {n: sf.read(R.STEMS / f"{n}.wav", dtype="float32")[0].mean(1) * 10 ** (R.GAIN_DB.get(n, 0) / 20) for n in d["jobs"]}
tab = {}
for name, t0, t1 in secs:
    for n, job in d["jobs"].items():
        m = np.zeros(len(stem[n]), bool)
        for x in job["notes"]:
            if x["on"] < t1 and x["off"] > t0:
                m[int(max(x["on"], t0) * SR):int(min(x["off"] + 0.15, t1) * SR)] = True
        if m.sum() >= 0.6 * SR:
            tab[(n, name)] = 20 * np.log10(np.sqrt(np.mean(stem[n][m] ** 2)) + 1e-12)
print(f"{'stem':17s}" + "".join(f"{s[0]:>6s}" for s in secs))
for n in d["jobs"]:
    print(f"{n:17s}" + "".join(f"{tab[(n, s[0])]:6.0f}" if (n, s[0]) in tab else "      " for s in secs))
print()
for s in secs:
    items = sorted(((v, n) for (n, k), v in tab.items() if k == s[0]), reverse=True)
    print(f"{s[0]:4s} " + ", ".join(f"{n} {v:.0f}" for v, n in items))
