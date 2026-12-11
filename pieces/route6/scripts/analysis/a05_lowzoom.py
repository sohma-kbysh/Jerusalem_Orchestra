"""a05_lowzoom.py -- low-register (30-700 Hz) linear STFT on the bar grid, to tell bass notes from drums.
Usage: a05_lowzoom.py SS 1 4 [pass]   |  a05_lowzoom.py z4 4 7"""
import json, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
import librosa
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
g = json.loads((CACHE / "grid.json").read_text())
src = sys.argv[1]; b0, b1 = int(sys.argv[2]), int(sys.argv[3]); pas = int(sys.argv[4]) if len(sys.argv) > 4 else 1
SR = 11025
if src == "z4":
    path, beat = Z4, g["z4kky"]["beat_s"]; t_of = lambda b: g["z4kky"]["t_beat0"] + b * beat
else:
    path, beat = ORIG[src], g[src]["beat_s"]; t_of = lambda b: g[src]["t_bar1"] + (pas - 1) * g[src]["loop_s"] + b * beat
y, _ = load(path, sr=SR)
S = librosa.amplitude_to_db(np.abs(librosa.stft(y, n_fft=4096, hop_length=64)), ref=1.0)
f = librosa.fft_frequencies(sr=SR, n_fft=4096); t = librosa.times_like(S, sr=SR, hop_length=64)
ta, tb = t_of((b0 - 1) * 4) - 0.2, t_of(b1 * 4) + 0.05
m = (t >= ta) & (t <= tb); fm = (f >= 30) & (f <= 700)
fig, ax = plt.subplots(figsize=(5 * (b1 - b0 + 1), 9))
ax.imshow(S[fm][:, m], origin="lower", aspect="auto", cmap="magma", extent=[t[m][0], t[m][-1], 30, 700],
          vmin=np.percentile(S[fm][:, m], 50), vmax=S[fm][:, m].max())
ax.set_yscale("log"); 
ticks = [librosa.note_to_hz(n) for n in ["C1","E1","G1","C2","E2","G2","C3","E3","G3","C4","E4","G4","C5","E5"] if 30 <= librosa.note_to_hz(n) <= 700]
ax.set_yticks(ticks); ax.set_yticklabels([librosa.hz_to_note(x) for x in ticks])
for b in range(b0, b1 + 1):
    for q in range(4):
        ax.axvline(t_of((b - 1) * 4 + q), color="w" if q == 0 else "c", lw=1.4 if q == 0 else 0.4)
    ax.text(t_of((b - 1) * 4) + 0.02, 600, str(b), color="w", fontsize=13, weight="bold")
ax.set_title(f"{src} pass {pas} bars {b0}-{b1}: 30-700 Hz", loc="left")
fig.tight_layout(); out = FIG / f"low_{src}p{pas}_{b0:02d}-{b1:02d}.png"; fig.savefig(out, dpi=72); print(out)
