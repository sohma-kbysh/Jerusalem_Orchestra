"""a11_perc.py -- percussion and texture grid of an audio file on its bar grid (16 steps per bar).

Bands (STFT magnitude, HPSS percussive part for the noise bands):
  K  low drum   : 45-80 Hz, onset (rise) on the full spectrum -- the ~62 Hz pitched drum of the original
  S  snare-like : 2.5-7 kHz percussive, sharp onset
  C  cymbal/hat : 7-14 kHz percussive energy (level) + onset
Also prints, per bar, the sustained/plucked character in three registers: ratio of energy 1/16 after an onset to
the energy at the onset (decay) -> low value = plucked/staccato, ~1 = sustained.
Usage: a11_perc.py SS|AW|z4 [season]   (z4: season 1..4 in the brief's order spring/autumn/winter/summer)
Writes analysis/cache/perc_<src>.json and fig/perc_grid_<src>.png
"""
import json
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
import librosa
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

g = json.loads((CACHE / "grid.json").read_text())
src = sys.argv[1]
season = int(sys.argv[2]) if len(sys.argv) > 2 else 1
SR, HOP = 22050, 64
if src == "z4":
    path, beat = Z4, g["z4kky"]["beat_s"]
    starts = [g["z4kky"]["t_beat0"] + ({1: 4, 2: 23, 3: 42, 4: 61}[season] - 1) * 4 * beat]
    tag = f"z4s{season}"
else:
    path, beat = ORIG[src], g[src]["beat_s"]
    starts = [g[src]["t_bar1"], g[src]["t_bar1"] + g[src]["loop_s"]]
    tag = src
y, _ = load(path, sr=SR)
S = np.abs(librosa.stft(y, n_fft=1024, hop_length=HOP))
H, P = librosa.decompose.hpss(S, margin=2.0)
f = librosa.fft_frequencies(sr=SR, n_fft=1024)
t = librosa.times_like(S, sr=SR, hop_length=HOP)
S4 = np.abs(librosa.stft(y, n_fft=4096, hop_length=HOP))
f4 = librosa.fft_frequencies(sr=SR, n_fft=4096)


def band(M, ff, lo, hi):
    return 10 * np.log10((M[(ff >= lo) & (ff < hi)] ** 2).sum(0) + 1e-10)


kick = band(S, f, 45, 80)  # short window (46 ms) so the onset is not smeared early
snare = band(P, f, 2500, 7000)
cym = band(P, f, 7000, 11000)
low_h = band(H, f, 70, 260); mid_h = band(H, f, 260, 1000); hi_h = band(H, f, 1000, 4000)


def rise(x, w=4):
    r = np.zeros_like(x)
    r[w:] = x[w:] - np.minimum.reduce([x[w - k:-k] for k in range(1, w + 1)])
    return r


feats = dict(K=rise(kick, 6), S=rise(snare), C=cym, Cr=rise(cym))
grid = {k: np.zeros((len(starts), 19 * 16)) for k in feats}
reg = {k: np.zeros((len(starts), 19 * 16)) for k in ("low", "mid", "high")}
for si, t0 in enumerate(starts):
    for i in range(19 * 16):
        ta = t0 + i * beat / 4
        m = (t >= ta - beat / 8) & (t < ta + beat / 8)  # slot centred on the 16th
        for k, v in feats.items():
            grid[k][si, i] = v[m].max() if k != "C" else v[m].mean()
        for k, v in (("low", low_h), ("mid", mid_h), ("high", hi_h)):
            reg[k][si, i] = v[m].mean()
G = {k: v.mean(0) for k, v in grid.items()}
R = {k: v.mean(0) for k, v in reg.items()}
thr = dict(K=12.0, S=np.percentile(G["S"], 85), Cr=np.percentile(G["Cr"], 85))
print(f"{tag}: thresholds", {k: round(float(v), 1) for k, v in thr.items()}, " cymbal-band median", round(float(np.median(G["C"])), 1))
print("bar | K = low drum onsets | S = snare-band onsets | C = cymbal-band onsets   (1 char = 1/16, '|' = beat)")
out = {}
for b in range(19):
    line = {}
    for k in ("K", "S", "Cr"):
        s = ""
        for i in range(16):
            if i % 4 == 0:
                s += "|"
            s += k[0] if G[k][b * 16 + i] > thr[k] else "."
        line[k] = s
    cl = float(np.mean(G["C"][b * 16:(b + 1) * 16]))
    out[b + 1] = dict(line, cym_level=round(cl, 1), low=round(float(R["low"][b * 16:(b + 1) * 16].mean()), 1),
                      mid=round(float(R["mid"][b * 16:(b + 1) * 16].mean()), 1), high=round(float(R["high"][b * 16:(b + 1) * 16].mean()), 1))
    print(f"{b + 1:2d}  {line['K']}  {line['S']}  {line['Cr']}   cym {cl:5.1f} dB  harm low/mid/high {out[b + 1]['low']:.0f}/{out[b + 1]['mid']:.0f}/{out[b + 1]['high']:.0f}")
fig, axs = plt.subplots(7, 1, figsize=(22, 12), sharex=True)
xs = np.arange(19 * 16) / 16 + 1
for ax, (k, v, lab) in zip(axs, [("K", G["K"], "low drum rise (50-75 Hz)"), ("S", G["S"], "snare-band rise (2.5-7k perc)"),
                                 ("Cr", G["Cr"], "cymbal-band rise (7-11k perc)"), ("C", G["C"], "cymbal-band level"),
                                 ("low", R["low"], "harmonic 70-260 Hz"), ("mid", R["mid"], "harmonic 260-1000 Hz"), ("high", R["high"], "harmonic 1-4 kHz")]):
    ax.bar(xs, v - v.min(), width=1 / 16, align="edge", color="k")
    ax.set_ylabel(lab, fontsize=8, rotation=0, ha="right")
    for b in range(1, 21):
        ax.axvline(b, color="r", lw=0.8)
axs[-1].set_xticks(range(1, 20))
fig.suptitle(f"{tag}: percussion and register energy per 1/16 (passes averaged)")
fig.tight_layout(); fig.savefig(FIG / f"perc_grid_{tag}.png", dpi=60)
(CACHE / f"perc_{tag}.json").write_text(json.dumps(out, indent=1))
