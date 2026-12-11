"""a03_zoom.py -- zoomed spectrograms of one audio file on its bar grid, with note names.

Usage:
  a03_zoom.py orig SS 1 4            # Spring/Summer, bars 1..4 (pass 1)
  a03_zoom.py orig AW 8 9 --pass 2
  a03_zoom.py z4 4 7                 # z4kky bars 4..7 (Studio One numbering)
  options: --lo C2 --hi C8 --notes   (--notes overlays union.load(90) for z4, piano MIDI for orig)
Output: analysis/fig/zoom_<src>_<b0>-<b1>.png  (CQT 48 bins/oct; top: full mix, bottom: HPSS percussive STFT)
"""
import argparse
import json
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
import librosa
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("args", nargs="+")
ap.add_argument("--pass", dest="pas", type=int, default=1)
ap.add_argument("--lo", default="C2")
ap.add_argument("--hi", default="C8")
ap.add_argument("--notes", action="store_true")
ap.add_argument("--out", default=None)
a = ap.parse_args()
g = json.loads((CACHE / "grid.json").read_text())
SR, HOP, BPO = 22050, 96, 48
if a.src == "orig":
    key, b0, b1 = a.args[0], int(a.args[1]), int(a.args[2])
    path = ORIG[key]
    beat = g[key]["beat_s"]
    t_of = lambda b: g[key]["t_bar1"] + (a.pas - 1) * g[key]["loop_s"] + b * beat  # b in beats from bar 1
    notes = piano_notes() if a.notes else []
    tag = f"{key}p{a.pas}"
else:
    b0, b1 = int(a.args[0]), int(a.args[1])
    path = Z4
    beat = g["z4kky"]["beat_s"]
    t_of = lambda b: g["z4kky"]["t_beat0"] + b * beat
    notes = union_notes(90) if a.notes else []
    tag = "z4"
    # union beats count from Studio One bar 1 = beat 0 -> same convention as t_of
ta, tb = t_of((b0 - 1) * 4) - 0.25, t_of(b1 * 4) + 0.1
y, sr = load(path, sr=SR)
y = y[max(0, int((ta - 1) * SR)):int((tb + 1) * SR)]
off = max(0.0, ta - 1)
fmin = librosa.note_to_hz(a.lo)
nb = int(round((librosa.note_to_midi(a.hi) - librosa.note_to_midi(a.lo)) / 12 * BPO))
C = np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=fmin, n_bins=nb, bins_per_octave=BPO, filter_scale=1.5))
D = librosa.amplitude_to_db(C, ref=1.0)
t = librosa.times_like(C, sr=SR, hop_length=HOP) + off
S = np.abs(librosa.stft(y, n_fft=1024, hop_length=HOP))
H, P = librosa.decompose.hpss(S, margin=2.0)
Pd = librosa.amplitude_to_db(P, ref=1.0)
m = (t >= ta) & (t <= tb)
fig, axs = plt.subplots(2, 1, figsize=(max(12, 5.5 * (b1 - b0 + 1)), 15), gridspec_kw=dict(height_ratios=[3, 1]), sharex=True)
ax = axs[0]
lo_m = librosa.note_to_midi(a.lo)
ax.imshow(D[:, m], origin="lower", aspect="auto", cmap="magma", vmin=np.percentile(D[:, m], 40), vmax=D[:, m].max(),
          extent=[t[m][0], t[m][-1], lo_m - 0.5 * 12 / BPO, lo_m + nb * 12 / BPO - 0.5 * 12 / BPO], interpolation="nearest")
for p in range(int(lo_m), int(lo_m + nb * 12 / BPO)):
    if p % 12 == 0:
        ax.axhline(p, color="gray", lw=0.5)
ax.set_yticks(range(int(lo_m), int(lo_m + nb * 12 / BPO), 1))
ax.set_yticklabels([nm(p) if p % 12 in (0, 4, 7) else "" for p in range(int(lo_m), int(lo_m + nb * 12 / BPO), 1)], fontsize=7)
for b in range(b0, b1 + 1):
    for q in range(4):
        x = t_of((b - 1) * 4 + q)
        ax.axvline(x, color="w" if q == 0 else "c", lw=1.4 if q == 0 else 0.4)
        axs[1].axvline(x, color="w" if q == 0 else "c", lw=1.4 if q == 0 else 0.4)
    ax.text(t_of((b - 1) * 4) + 0.02, lo_m + nb * 12 / BPO - 3, str(b), color="w", fontsize=13, weight="bold")
for n in notes:
    s, e = t_of(n["s"]), t_of(n["s"] + n["d"])
    if e < ta or s > tb:
        continue
    ax.plot([s, e], [n["p"], n["p"]], color="lime", lw=0.9, alpha=0.8)
    ax.plot([s], [n["p"]], "|", color="lime", ms=6)
ax.set_title(f"{tag} bars {b0}-{b1}  CQT ({BPO}/oct)" + ("  green = notes" if notes else ""), loc="left")
fmax = 8000
fi = int(fmax / (SR / 1024))
tp = librosa.times_like(P, sr=SR, hop_length=HOP) + off
mp = (tp >= ta) & (tp <= tb)
axs[1].imshow(Pd[:fi, mp], origin="lower", aspect="auto", cmap="magma", vmin=np.percentile(Pd[:fi, mp], 30), vmax=Pd[:fi, mp].max(),
              extent=[tp[mp][0], tp[mp][-1], 0, fmax])
axs[1].set_ylabel("Hz (percussive)")
fig.tight_layout()
out = a.out or f"zoom_{tag}_{b0:02d}-{b1:02d}.png"
fig.savefig(FIG / out, dpi=72)
print(FIG / out)
