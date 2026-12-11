"""a04_form.py -- form and harmony of the original, per bar / half bar.

- beat-synchronous chroma of the original (Spring/Summer, passes 1+2 averaged, AW added)
- bar x bar self-similarity (fig/form_selfsim.png)
- chord per half bar by template matching (maj/min/7/dim/aug) + lowest strong pitch (bass)
- piano MIDI (n1133) vs audio: chroma cosine per bar
Writes analysis/cache/form.json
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


def beat_feats(key, passes=(0, 1), res=0.5):
    """chroma (12 x n) and bass pitch salience (C1..C4) sampled per `res` beats over 19 bars, averaged over passes."""
    y, _ = load(ORIG[key], sr=SR)
    Cq = librosa.feature.chroma_cqt(y=y, sr=SR, hop_length=HOP, bins_per_octave=36)
    Cl = np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz("C1"), n_bins=48, bins_per_octave=12))
    t = librosa.times_like(Cq, sr=SR, hop_length=HOP)
    beat = g[key]["beat_s"]
    n = int(76 / res)
    out_c, out_b = np.zeros((12, n)), np.zeros((48, n))
    for p in passes:
        t0 = g[key]["t_bar1"] + p * g[key]["loop_s"]
        for i in range(n):
            m = (t >= t0 + i * res * beat) & (t < t0 + (i + 1) * res * beat)
            out_c[:, i] += Cq[:, m].mean(1)
            out_b[:, i] += Cl[:, m].mean(1)
    return out_c / len(passes), out_b / len(passes)


QUAL = {"": [0, 4, 7], "m": [0, 3, 7], "7": [0, 4, 7, 10], "maj7": [0, 4, 7, 11], "m7": [0, 3, 7, 10],
        "dim": [0, 3, 6], "aug": [0, 4, 8], "sus4": [0, 5, 7], "add9": [0, 2, 4, 7], "6": [0, 4, 7, 9]}


def chord_of(c, bass_pc):
    best = []
    for r in range(12):
        for q, iv in QUAL.items():
            tmpl = np.zeros(12)
            tmpl[[(r + i) % 12 for i in iv]] = 1
            s = cos(c, tmpl) - 0.02 * (len(iv) > 3) + (0.03 if r == bass_pc else 0)
            best.append((s, NAMES[r] + q))
    best.sort(reverse=True)
    return best[0][1], best[0][0], best[1][1]


def main():
    C_ss, B_ss = beat_feats("SS")
    C_aw, B_aw = beat_feats("AW")
    C = (C_ss + C_aw) / 2
    B = (B_ss + B_aw) / 2
    # per bar chroma
    Cb = np.stack([C[:, b * 8:(b + 1) * 8].mean(1) for b in range(19)], 1)
    Sb = norm_cols(Cb).T @ norm_cols(Cb)
    pn = piano_notes()
    Pc = notes_chroma(pn, 0, 76, res=0.5)
    rows = []
    for h in range(38):
        c = C[:, h * 4:(h + 1) * 4].mean(1)
        bs = B[:, h * 4:(h + 1) * 4].mean(1)
        # bass: strongest of the lowest two octaves (C1..B2), relative
        bass = int(np.argmax(bs[:24] * np.linspace(1.0, 0.8, 24)))
        ch, sc, alt = chord_of(c, bass % 12)
        pc = Pc[:, h * 4:(h + 1) * 4].sum(1)
        pch, psc, _ = chord_of(pc, None if True else 0) if pc.sum() else ("-", 0, "")
        rows.append(dict(bar=h // 2 + 1, half=h % 2 + 1, chord=ch, score=round(sc, 3), alt=alt, bass=nm(bass + 24),
                         piano_chord=pch, top_pcs=[NAMES[i] for i in np.argsort(c)[::-1][:4]]))
    per_bar_piano = []
    for b in range(19):
        a = C[:, b * 8:(b + 1) * 8]
        p = Pc[:, b * 8:(b + 1) * 8]
        per_bar_piano.append(round(float(np.mean(np.sum(norm_cols(a) * norm_cols(p), 0))), 3))
    for r in rows:
        print(f"bar {r['bar']:2d}.{r['half']}  audio {r['chord']:6s} ({r['score']:.2f}, alt {r['alt']:6s}) bass {r['bass']:4s} | piano {r['piano_chord']:6s} | top {r['top_pcs']}")
    print("piano-vs-audio chroma per bar:", per_bar_piano)
    fig, axs = plt.subplots(1, 2, figsize=(16, 7))
    im = axs[0].imshow(Sb, cmap="viridis", vmin=0.5, vmax=1, origin="lower", extent=[0.5, 19.5, 0.5, 19.5])
    axs[0].set_xticks(range(1, 20)); axs[0].set_yticks(range(1, 20))
    axs[0].set_title("Original: bar x bar chroma similarity (SS+AW, passes 1+2)")
    plt.colorbar(im, ax=axs[0])
    axs[1].imshow(norm_cols(C), aspect="auto", origin="lower", cmap="magma", extent=[0, 19, -0.5, 11.5])
    axs[1].set_yticks(range(12)); axs[1].set_yticklabels(NAMES)
    axs[1].set_xticks(range(19)); axs[1].set_xticklabels(range(1, 20))
    axs[1].grid(axis="x", color="w", lw=0.5)
    axs[1].set_title("Original chroma per 8th (x = bar start)")
    fig.tight_layout()
    fig.savefig(FIG / "form_selfsim.png", dpi=80)
    np.save(CACHE / "orig_chroma_8th.npy", C)
    np.save(CACHE / "orig_bass_8th.npy", B)
    (CACHE / "form.json").write_text(json.dumps(dict(halfbars=rows, piano_vs_audio_per_bar=per_bar_piano,
                                                     selfsim=np.round(Sb, 3).tolist()), indent=1))
    # top similar bar pairs
    pairs = sorted(((Sb[i, j], i + 1, j + 1) for i in range(19) for j in range(i + 1, 19)), reverse=True)[:12]
    print("most similar bar pairs:", [(round(float(s), 3), i, j) for s, i, j in pairs])


if __name__ == "__main__":
    main()
