"""a12_highzoom.py -- 0-11 kHz linear STFT (short window) of a few bars, to see the shape of percussive noise
(snare vs tambourine vs hat vs cymbal) and of bell-like high notes.  Usage: a12_highzoom.py SS 15 16 | z4 18 19"""
import json, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
import librosa
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
g = json.loads((CACHE / "grid.json").read_text())
src = sys.argv[1]; b0, b1 = int(sys.argv[2]), int(sys.argv[3])
SR = 22050
if src == "z4":
    path, beat = Z4, g["z4kky"]["beat_s"]; t_of = lambda b: g["z4kky"]["t_beat0"] + b * beat
else:
    path, beat = ORIG[src], g[src]["beat_s"]; t_of = lambda b: g[src]["t_bar1"] + b * beat
y, _ = load(path, sr=SR)
S = librosa.amplitude_to_db(np.abs(librosa.stft(y, n_fft=512, hop_length=64)), ref=1.0)
f = librosa.fft_frequencies(sr=SR, n_fft=512); t = librosa.times_like(S, sr=SR, hop_length=64)
ta, tb = t_of((b0 - 1) * 4) - 0.1, t_of(b1 * 4) + 0.05
m = (t >= ta) & (t <= tb)
fig, ax = plt.subplots(figsize=(6 * (b1 - b0 + 1), 7))
ax.imshow(S[:, m], origin="lower", aspect="auto", cmap="magma", extent=[t[m][0], t[m][-1], 0, f[-1]],
          vmin=np.percentile(S[:, m], 35), vmax=S[:, m].max())
for b in range(b0, b1 + 1):
    for q in range(4):
        for s16 in range(4):
            x = t_of((b - 1) * 4 + q + s16 / 4)
            ax.axvline(x, color="w" if (q == 0 and s16 == 0) else ("c" if s16 == 0 else "gray"), lw=1.4 if (q == 0 and s16 == 0) else (0.6 if s16 == 0 else 0.2))
    ax.text(t_of((b - 1) * 4) + 0.02, f[-1] * 0.95, str(b), color="w", fontsize=13, weight="bold")
ax.set_ylabel("Hz"); ax.set_title(f"{src} bars {b0}-{b1}: 0-11 kHz, 23 ms window (thin lines = 16ths)", loc="left")
fig.tight_layout(); out = FIG / f"high_{src}_{b0:02d}-{b1:02d}.png"; fig.savefig(out, dpi=72); print(out)
