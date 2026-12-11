"""a02_spectro.py -- CQT spectrograms on the bar grid (for looking at by eye).

For each original: pass 1 split into chunks of bars, with bar/beat lines, plus the dB difference
AW - SS (aligned) and the HPSS percussive part.
Usage: a02_spectro.py [chunk_bars]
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
SR, HOP = 22050, 128
BPO = 36
FMIN = librosa.note_to_hz("C1")
NB = BPO * 8  # C1..C9


def cqt_db(y):
    C = np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=FMIN, n_bins=NB - 12, bins_per_octave=BPO, filter_scale=1.0))
    return librosa.amplitude_to_db(C, ref=1.0, top_db=None)


def draw(ax, D, t, t_bar1, beat, b0, b1, vmin, vmax, cmap="magma", title=""):
    m = (t >= t_bar1 + (b0 - 1) * 4 * beat - 0.3) & (t <= t_bar1 + (b1 - 1) * 4 * beat + 0.3)
    ax.imshow(D[:, m], origin="lower", aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax,
              extent=[t[m][0], t[m][-1], 0, D.shape[0]], interpolation="nearest")
    for b in range(b0, b1 + 1):
        for q in range(4):
            x = t_bar1 + ((b - 1) * 4 + q) * beat
            if x > t[m][-1]:
                break
            ax.axvline(x, color="w" if q == 0 else "c", lw=1.2 if q == 0 else 0.3, alpha=0.9 if q == 0 else 0.5)
        ax.text(t_bar1 + (b - 1) * 4 * beat + 0.03, D.shape[0] - 12, str(b), color="w", fontsize=11, weight="bold")
    yt = [i * BPO for i in range(8)]
    ax.set_yticks(yt)
    ax.set_yticklabels([f"C{i + 1}" for i in range(8)])
    for i in range(8):
        ax.axhline(i * BPO, color="gray", lw=0.3)
    ax.set_title(title, fontsize=10, loc="left")


def main(chunk=5):
    Y = {k: load(ORIG[k], sr=SR)[0] for k in ("SS", "AW")}
    # align AW to SS on the sample grid
    sh = int(round(-g["offset_SS_to_AW"]["seconds"] * SR))
    Y["AW"] = np.concatenate([np.zeros(sh, np.float32), Y["AW"]])[:len(Y["SS"])]
    D = {k: cqt_db(Y[k]) for k in Y}
    P = {}
    for k in Y:
        H, Pp = librosa.decompose.hpss(np.abs(librosa.stft(Y[k], n_fft=2048, hop_length=HOP)), margin=2.0)
        P[k] = (H, Pp)
    t = librosa.times_like(D["SS"], sr=SR, hop_length=HOP)
    beat, t1 = g["SS"]["beat_s"], g["SS"]["t_bar1"]
    for b0 in range(1, 20, chunk):
        b1 = min(b0 + chunk, 20)
        fig, axs = plt.subplots(3, 1, figsize=(22, 15), sharex=True)
        draw(axs[0], D["SS"], t, t1, beat, b0, b1, -35, 15, title=f"Spring/Summer, pass 1, bars {b0}-{b1 - 1} (CQT dB)")
        draw(axs[1], D["AW"], t, t1, beat, b0, b1, -35, 15, title="Autumn/Winter (aligned)")
        draw(axs[2], D["AW"] - D["SS"], t, t1, beat, b0, b1, -15, 15, cmap="coolwarm",
             title="AW - SS (dB): red = louder in Autumn/Winter, blue = louder in Spring/Summer")
        fig.tight_layout()
        fig.savefig(FIG / f"spec_orig_bars{b0:02d}-{b1 - 1:02d}.png", dpi=80)
        plt.close(fig)
    # percussive STFT, whole pass 1, both versions
    f = librosa.fft_frequencies(sr=SR, n_fft=2048)
    tp = librosa.times_like(P["SS"][1], sr=SR, hop_length=HOP)
    fig, axs = plt.subplots(2, 1, figsize=(26, 9), sharex=True)
    for ax, k in zip(axs, ("SS", "AW")):
        Pdb = librosa.amplitude_to_db(P[k][1], ref=np.max)
        m = (tp > t1 - 0.5) & (tp < t1 + 19 * 4 * beat + 0.2)
        ax.imshow(Pdb[:600, m], origin="lower", aspect="auto", cmap="magma", vmin=-70, vmax=0,
                  extent=[tp[m][0], tp[m][-1], 0, f[600]])
        for b in range(1, 21):
            ax.axvline(t1 + (b - 1) * 4 * beat, color="w", lw=1)
            ax.text(t1 + (b - 1) * 4 * beat + 0.03, f[600] * 0.93, str(b), color="w", fontsize=11, weight="bold")
        ax.set_ylabel("Hz")
        ax.set_title(f"{k}: HPSS percussive part, pass 1", loc="left")
    fig.tight_layout()
    fig.savefig(FIG / "perc_orig_pass1.png", dpi=70)
    plt.close(fig)
    np.save(CACHE / "cqt_SS.npy", D["SS"]); np.save(CACHE / "cqt_AW.npy", D["AW"])


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
