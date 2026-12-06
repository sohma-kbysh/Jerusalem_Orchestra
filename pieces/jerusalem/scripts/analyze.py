#!/usr/bin/env python3
"""
analyze.py -- technical analysis of a mix (and optionally its stems).

  * EBU R128 (ffmpeg ebur128, true peak): integrated LUFS, LRA, true peak
  * sample peak, clipped samples, crest factor, PLR, short-term loudness curve
  * 1/3-octave long-term spectrum + slope (dB/oct, 100 Hz-10 kHz), band shares
  * stereo: L/R balance, correlation, side/mid ratio
  * stems: loudness share, spectral centroid, which stem dominates each band
  * plots (PNG) + JSON

usage: analyze.py <mix.wav> [--stems DIR] [--compare other.wav] [--tag name]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pyloudnorm as pyln  # noqa: E402
import soundfile as sf  # noqa: E402
from scipy import signal  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis"
BANDS = [("sub", 20, 60), ("bass", 60, 250), ("low-mid", 250, 500), ("mid", 500, 2000),
         ("upper-mid", 2000, 4000), ("presence", 4000, 6000), ("air", 6000, 20000)]
THIRD = 1000 * 2.0 ** (np.arange(-17, 14) / 3.0)  # 20 Hz .. 20 kHz


def ebur128(path: Path) -> dict:
    r = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", str(path), "-filter_complex",
                        "ebur128=peak=true:framelog=quiet", "-f", "null", "-"],
                       capture_output=True, text=True)
    s = r.stderr[r.stderr.rfind("Summary:"):]
    get = lambda pat: float(re.search(pat, s).group(1))  # noqa: E731
    return dict(integrated_lufs=get(r"I:\s+(-?[\d.]+) LUFS"), lra_lu=get(r"LRA:\s+(-?[\d.]+) LU"),
                true_peak_dbtp=get(r"Peak:\s+(-?[\d.inf]+) dBFS"))


def third_octave(x: np.ndarray, sr: int):
    mono = x.mean(axis=1)
    f, p = signal.welch(mono, sr, nperseg=16384, noverlap=8192)
    lv = []
    for fc in THIRD:
        lo, hi = fc / 2 ** (1 / 6), fc * 2 ** (1 / 6)
        m = (f >= lo) & (f < hi)
        lv.append(10 * np.log10(p[m].sum() + 1e-20))
    return np.array(lv), f, p


def band_shares(f, p):
    tot = p[(f >= 20) & (f <= 20000)].sum()
    return {n: float(100 * p[(f >= lo) & (f < hi)].sum() / tot) for n, lo, hi in BANDS}


def short_term(x, sr, win=3.0, hop=0.5):
    meter = pyln.Meter(sr)
    out = []
    for s in np.arange(0, len(x) / sr - win, hop):
        seg = x[int(s * sr):int((s + win) * sr)].astype(np.float64)
        v = meter.integrated_loudness(seg) if np.abs(seg).max() > 1e-5 else -70
        out.append((s + win / 2, max(v, -70)))
    return np.array(out)


def analyze_file(path: Path) -> dict:
    x, sr = sf.read(path, dtype="float64", always_2d=True)
    r = ebur128(path)
    peak = np.abs(x).max()
    rms = np.sqrt((x ** 2).mean())
    third, f, p = third_octave(x, sr)
    sel = (THIRD >= 100) & (THIRD <= 10000)
    slope = np.polyfit(np.log2(THIRD[sel]), third[sel], 1)[0]
    L, R = x[:, 0], x[:, 1]
    mid, side = (L + R) / 2, (L - R) / 2
    st = short_term(x, sr)
    loud = st[st[:, 1] > -60, 1]
    r.update(dict(
        file=str(path.name), duration_s=len(x) / sr,
        sample_peak_dbfs=float(20 * np.log10(peak)),
        clipped_samples=int((np.abs(x) >= 0.999).sum()),
        crest_factor_db=float(20 * np.log10(peak / rms)),
        plr_db=float(r["true_peak_dbtp"] - r["integrated_lufs"]),
        short_term_max_lufs=float(st[:, 1].max()),
        short_term_p10_p95=[float(np.percentile(loud, 10)), float(np.percentile(loud, 95))],
        spectral_slope_db_per_oct=float(slope),
        band_share_pct=band_shares(f, p),
        lr_balance_db=float(10 * np.log10((L ** 2).mean() / (R ** 2).mean())),
        lr_correlation=float(np.corrcoef(L, R)[0, 1]),
        side_to_mid_db=float(10 * np.log10((side ** 2).mean() / (mid ** 2).mean())),
        third_octave_db=[float(v) for v in third],
    ))
    r["_short_term"] = st
    return r


def analyze_stems(stem_dir: Path, mix_lufs: float):
    rows = {}
    spectra = {}
    meter = None
    for p in sorted(stem_dir.glob("*.wav")):
        x, sr = sf.read(p, dtype="float64", always_2d=True)
        meter = meter or pyln.Meter(sr)
        lufs = meter.integrated_loudness(x) if np.abs(x).max() > 1e-6 else -70
        third, f, pw = third_octave(x, sr)
        cen = float((f * pw).sum() / (pw.sum() + 1e-20))
        name = p.stem.split("_", 1)[1]
        rows[name] = dict(lufs=float(lufs), rel_to_mix_lu=float(lufs - mix_lufs),
                          peak_dbfs=float(20 * np.log10(np.abs(x).max() + 1e-12)),
                          centroid_hz=cen)
        spectra[name] = third
    dom = {}
    names = list(spectra)
    mat = np.array([spectra[n] for n in names])
    for i, fc in enumerate(THIRD):
        order = np.argsort(mat[:, i])[::-1]
        top, second = order[0], order[1]
        dom[f"{fc:.0f}"] = dict(top=names[top], margin_db=float(mat[top, i] - mat[second, i]),
                                second=names[second])
    return rows, spectra, dom


def plots(res: dict, tag: str, stems=None, compare=None):
    OUT.mkdir(exist_ok=True)
    fig, ax = plt.subplots(3, 1, figsize=(11, 12))
    t3 = np.array(res["third_octave_db"])
    ref = t3[np.argmin(abs(THIRD - 1000))]
    ax[0].semilogx(THIRD, t3 - ref, "o-", label=f"{res['file']} (slope {res['spectral_slope_db_per_oct']:.1f} dB/oct)")
    if compare:
        c3 = np.array(compare["third_octave_db"])
        ax[0].semilogx(THIRD, c3 - c3[np.argmin(abs(THIRD - 1000))], "s--", alpha=.7,
                       label=f"{compare['file']} (slope {compare['spectral_slope_db_per_oct']:.1f} dB/oct)")
    for s in (-3, -4.5, -6):
        ax[0].semilogx(THIRD, s * np.log2(THIRD / 1000), ":", color="gray", lw=.8)
    ax[0].set_title("Long-term 1/3-octave spectrum (0 dB @ 1 kHz; dotted = -3/-4.5/-6 dB/oct)")
    ax[0].set_xlim(20, 20000)
    ax[0].set_ylim(-45, 15)
    ax[0].grid(True, which="both", alpha=.3)
    ax[0].legend()
    st = res["_short_term"]
    ax[1].plot(st[:, 0], st[:, 1], label="short-term (3 s)")
    ax[1].axhline(res["integrated_lufs"], color="r", ls="--", label=f"integrated {res['integrated_lufs']:.1f} LUFS")
    if compare:
        cs = compare["_short_term"]
        ax[1].plot(cs[:, 0], cs[:, 1], alpha=.6, label=f"{compare['file']} short-term")
    ax[1].set_ylim(-45, -5)
    ax[1].set_xlabel("s")
    ax[1].set_title(f"Loudness over time  (LRA {res['lra_lu']:.1f} LU, TP {res['true_peak_dbtp']:.1f} dBTP)")
    ax[1].grid(alpha=.3)
    ax[1].legend()
    if stems:
        rows = stems[0]
        names = list(rows)
        ax[2].barh(names, [rows[n]["rel_to_mix_lu"] for n in names])
        ax[2].set_xlabel("stem loudness relative to mix (LU)")
        ax[2].set_title("Instrument balance")
        ax[2].grid(alpha=.3)
        ax[2].invert_yaxis()
    fig.tight_layout()
    fig.savefig(OUT / f"analysis_{tag}.png", dpi=110)
    plt.close(fig)
    if stems:
        rows, spectra, _ = stems
        fig, ax = plt.subplots(figsize=(11, 6))
        for n, s3 in spectra.items():
            ax.semilogx(THIRD, s3, label=n)
        ax.set_xlim(20, 20000)
        ax.set_title("Stem spectra (1/3 octave, absolute dB)")
        ax.grid(True, which="both", alpha=.3)
        ax.legend(ncol=3, fontsize=8)
        fig.tight_layout()
        fig.savefig(OUT / f"stem_spectra_{tag}.png", dpi=110)
        plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mix")
    ap.add_argument("--stems")
    ap.add_argument("--compare")
    ap.add_argument("--tag", default=None)
    a = ap.parse_args()
    res = analyze_file(Path(a.mix))
    tag = a.tag or Path(a.mix).stem
    comp = analyze_file(Path(a.compare)) if a.compare else None
    st = analyze_stems(Path(a.stems), res["integrated_lufs"]) if a.stems else None
    plots(res, tag, st, comp)
    out = {k: v for k, v in res.items() if not k.startswith("_")}
    if comp:
        out["compare"] = {k: v for k, v in comp.items() if not k.startswith("_") and k != "third_octave_db"}
    if st:
        out["stems"] = st[0]
        out["band_dominance"] = st[2]
    OUT.mkdir(exist_ok=True)
    (OUT / f"analysis_{tag}.json").write_text(json.dumps(out, indent=1))
    show = {k: v for k, v in out.items() if k not in ("third_octave_db", "band_dominance", "stems", "compare")}
    print(json.dumps(show, indent=1))
    if st:
        print("stems (LU rel. to mix):")
        for n, r in st[0].items():
            print(f"  {n:11s} {r['rel_to_mix_lu']:+6.1f} LU  peak {r['peak_dbfs']:6.1f}  centroid {r['centroid_hz']:6.0f} Hz")
    if comp:
        print("compare:", json.dumps(out["compare"], indent=1))


if __name__ == "__main__":
    main()
