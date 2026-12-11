"""a10_seasons.py -- how z4kky's four seasons differ (notes and sound), and how each compares with the originals.

Notes: union notes (D3 drum key excluded) per season, as (beat-in-cycle, pitch) sets; Jaccard vs season 1 per
original bar; notes only in one season.
Sound: z4kky audio per season and per bar: band energies, spectral centroid, percussive share (HPSS),
stereo width; semitone-CQT cosine between seasons (same bar) and vs the original.
Figures: fig/seasons_bands.png. Writes analysis/cache/seasons.json
"""
import collections
import json
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
import librosa
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

g = json.loads((CACHE / "grid.json").read_text())
SEAS = ["spring", "summer", "autumn", "winter"]
BAR0 = {1: 4, 2: 23, 3: 42, 4: 61}  # Studio One bar of each season's orig bar 1 (spring 4-22, autumn 23-41 ... as briefed)
# NOTE: the brief lists the order as spring 4-22, autumn 23-41, winter 42-60, summer 61-79.
ORDER = {4: "spring", 23: "autumn", 42: "winter", 61: "summer"}

un = [n for n in union_notes(90) if n["p"] != 50]


def season_sets():
    S = {}
    for b0, name in ORDER.items():
        S[name] = {(round(n["s"] - (b0 - 1) * 4, 2), n["p"]) for n in un if (b0 - 1) * 4 - 0.6 <= n["s"] < (b0 + 18) * 4}
    return S


def main():
    S = season_sets()
    print("notes per season:", {k: len(v) for k, v in S.items()})
    rows = {}
    for ob in range(1, 20):
        lo, hi = (ob - 1) * 4, ob * 4
        sets = {k: {x for x in v if lo <= x[0] < hi} for k, v in S.items()}
        base = sets["spring"]
        rows[ob] = {k: round(len(base & s) / max(1, len(base | s)), 2) for k, s in sets.items() if k != "spring"}
        rows[ob]["n"] = {k: len(s) for k, s in sets.items()}
        only = {k: sorted(s - set().union(*[t for kk, t in sets.items() if kk != k])) for k, s in sets.items()}
        rows[ob]["only"] = {k: [f"{x[0] - lo + 1:g}:{nm(x[1])}" for x in v] for k, v in only.items() if v}
    print("orig bar | Jaccard vs spring: autumn winter summer | notes s/a/w/su")
    for ob, r in rows.items():
        print(f"  {ob:2d}  {r.get('autumn', 0):.2f} {r.get('winter', 0):.2f} {r.get('summer', 0):.2f} | {r['n']}")
    print("\nnotes found in only one season (first 12 per bar/season):")
    for ob, r in rows.items():
        for k, v in r["only"].items():
            print(f"  bar {ob:2d} {k:7s}: {' '.join(v[:12])}{' ...' if len(v) > 12 else ''} ({len(v)})")

    # ---- sound ----
    y2, sr = load(Z4, sr=22050, mono=False)
    y = y2.mean(0)
    S_ = np.abs(librosa.stft(y, n_fft=2048, hop_length=256))
    H, P = librosa.decompose.hpss(S_, margin=1.0)
    f = librosa.fft_frequencies(sr=sr, n_fft=2048)
    t = librosa.times_like(S_, sr=sr, hop_length=256)
    side = np.abs(librosa.stft((y2[0] - y2[1]) / 2, n_fft=2048, hop_length=256))
    mid = np.abs(librosa.stft((y2[0] + y2[1]) / 2, n_fft=2048, hop_length=256))
    bands = [(20, 120), (120, 400), (400, 1600), (1600, 5000), (5000, 11000)]
    bz = g["z4kky"]["beat_s"]
    feat = collections.defaultdict(dict)
    for b0, name in ORDER.items():
        for ob in range(1, 20):
            ta = g["z4kky"]["t_beat0"] + (b0 + ob - 2) * 4 * bz
            m = (t >= ta) & (t < ta + 4 * bz)
            E = (S_[:, m] ** 2).sum(1)
            tot = E.sum()
            fe = {f"{lo}-{hi}": float(10 * np.log10(E[(f >= lo) & (f < hi)].sum() / tot + 1e-12)) for lo, hi in bands}
            fe["level_db"] = float(10 * np.log10(tot / m.sum() + 1e-12))
            fe["centroid_hz"] = float((f[:, None] * S_[:, m]).sum() / S_[:, m].sum())
            fe["perc_share"] = float((P[:, m] ** 2).sum() / ((H[:, m] ** 2).sum() + (P[:, m] ** 2).sum()))
            fe["side_db"] = float(10 * np.log10((side[:, m] ** 2).sum() / (mid[:, m] ** 2).sum()))
            feat[name][ob] = fe
    print("\nper-season averages:")
    for name in ("spring", "summer", "autumn", "winter"):
        avg = {k: np.mean([feat[name][ob][k] for ob in range(1, 20)]) for k in feat[name][1]}
        print(f"  {name:7s} " + "  ".join(f"{k} {v:.2f}" for k, v in avg.items()))
    # semitone cosine between seasons, per bar
    Z = np.load(CACHE / "z4_semi16.npy"); O = np.load(CACHE / "orig_semi16.npy")
    lin = lambda M: np.maximum(M + 50, 0)
    print("\nsemitone-CQT cosine per bar: spring~autumn spring~winter spring~summer | each season ~ original")
    simrows = {}
    for ob in range(1, 20):
        blk = {name: lin(Z[:, (b0 + ob - 2) * 16:(b0 + ob - 1) * 16]) for b0, name in ORDER.items()}
        ob_ = lin(O[:, (ob - 1) * 16:ob * 16])
        r = {f"spring~{k}": round(cos(blk["spring"], blk[k]), 3) for k in ("autumn", "winter", "summer")}
        r.update({f"{k}~orig": round(cos(blk[k], ob_), 3) for k in ("spring", "autumn", "winter", "summer")})
        simrows[ob] = r
        print(f"  {ob:2d} " + " ".join(f"{v:.2f}" for v in r.values()))
    # figure
    fig, axs = plt.subplots(len(bands) + 3, 1, figsize=(16, 16), sharex=True)
    keys = [f"{lo}-{hi}" for lo, hi in bands] + ["level_db", "perc_share", "side_db"]
    for ax, k in zip(axs, keys):
        for name, c in zip(("spring", "summer", "autumn", "winter"), ("tab:green", "tab:red", "tab:orange", "tab:blue")):
            ax.plot(range(1, 20), [feat[name][ob][k] for ob in range(1, 20)], "-o", ms=3, color=c, label=name)
        ax.set_ylabel(k + (" (dB of total)" if "-" in k and "db" not in k else ""), fontsize=8)
        ax.grid(alpha=0.3)
    axs[0].legend(ncol=4)
    axs[-1].set_xticks(range(1, 20)); axs[-1].set_xlabel("bar in the 19-bar cycle (original numbering)")
    fig.suptitle("z4kky: per-season sound features per bar")
    fig.tight_layout(); fig.savefig(FIG / "seasons_bands.png", dpi=70)
    (CACHE / "seasons.json").write_text(json.dumps(dict(notes=rows, sound=feat, sim=simrows), indent=1))


if __name__ == "__main__":
    main()
