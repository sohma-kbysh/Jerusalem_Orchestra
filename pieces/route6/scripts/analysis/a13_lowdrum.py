"""a13_lowdrum.py -- hits of the ~62 Hz pitched low drum in the original (and the same band in z4kky).
55-70 Hz band of a 4096-pt STFT (186 ms window, centred frames): a hit is a local maximum of the band envelope that
rises >= 8 dB within 0.25 s; its onset time is where the rising envelope crosses (peak - 6 dB), which cancels the
window's early smear for a sustained tone.  Positions are rounded to the 16th grid.
Usage: a13_lowdrum.py SS|AW|z4   -> analysis/cache/lowdrum_<src>.json"""
import json, sys, collections
sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
import librosa, scipy.signal as ss
g = json.loads((CACHE / "grid.json").read_text())
src = sys.argv[1]; SR = 22050
if src == "z4":
    path, beat, t0 = Z4, g["z4kky"]["beat_s"], g["z4kky"]["t_beat0"]
    to_bar = lambda tm: (tm - t0) / beat  # beats from Studio One bar 1
else:
    path, beat, t0 = ORIG[src], g[src]["beat_s"], g[src]["t_bar1"]
    to_bar = lambda tm: (tm - t0) / beat
y, _ = load(path, sr=SR)
S = np.abs(librosa.stft(y, n_fft=4096, hop_length=64))
f = librosa.fft_frequencies(sr=SR, n_fft=4096); t = librosa.times_like(S, sr=SR, hop_length=64)
fm = (f >= 55) & (f <= 70)
env = 10 * np.log10((S[fm] ** 2).sum(0) + 1e-10)
pk, _ = ss.find_peaks(env, distance=int(0.15 * SR / 64))
hits = []
for p in pk:
    back = max(0, p - int(0.25 * SR / 64))
    if env[p] - env[back:p + 1].min() < 8 or env[p] < env.max() - 35:
        continue
    j = p
    while j > back and env[j] > env[p] - 6:
        j -= 1
    b = to_bar(t[j])
    hits.append(dict(t=float(t[j]), beat=float(b), q16=int(round(b * 4)), dev_ms=float((b * 4 - round(b * 4)) * beat / 4 * 1000), level=float(env[p] - env.max())))
print(f"{src}: {len(hits)} hits; deviation from 16th grid median {np.median([h['dev_ms'] for h in hits]):.1f} ms")
by = collections.defaultdict(set)
for h in hits:
    by[h["q16"] // 16 + 1].add(h["q16"] % 16)
first, last = (4, 79) if src == "z4" else (1, 41)
for b in range(first, last + 1):
    s = "".join(("|" if i % 4 == 0 else "") + ("x" if i in by[b] else ".") for i in range(16))
    lab = f"z4 {b:2d} (orig {(b - 4) % 19 + 1:2d})" if src == "z4" else f"pass {(b - 1) // 19 + 1} bar {(b - 1) % 19 + 1:2d}"
    print(f"  {lab}  {s}")
(CACHE / f"lowdrum_{src}.json").write_text(json.dumps(hits, indent=1))
