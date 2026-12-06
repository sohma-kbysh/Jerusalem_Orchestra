#!/usr/bin/env python3
"""
mix.py -- mix and master the rendered parts into
renders/Arpeggios_in_G_<tag>.wav (24-bit) and .mp3 (320 kbps).

  each part   high-pass, EQ, re-panned (mixing.place), set to its level re the
              harp (LEVEL_RE_HARP, loudness over the part's own span), plus
              its share of the synthetic hall (dtm/hall.py: a response for its
              place on the stage; the harp stands front left, as a soloist),
              set as a wet / dry energy ratio (WET_TO_DRY_DB); moved in time so
              that its notes are heard ALIGN_TARGET_MS after the note-on (dtm/onsets.py)
  master      glue compressor -> TARGET_LUFS -> true-peak limiter at CEILING_DB

    python mix.py [--out TAG]
"""
from __future__ import annotations

import argparse
import json
import subprocess

import numpy as np
import pedalboard as pb
import pyloudnorm as pyln
import soundfile as sf

from _paths import ROOT  # also puts dtm/ on sys.path

import hall
import onsets
from mixing import butter, eq_board, place, tp_limiter

SR = 44100
CACHE = ROOT / "_render_cache.nosync" / "jobs"
OUT = ROOT / "renders"
TITLE = "Arpeggios in G"

hall.POS["Harp_Solo"] = (-2.5, 3.5, 1.2)    # front left, nearer than the strings

# per part: pan (-1 left .. +1 right), its own stereo width kept, high-pass Hz, EQ, hall stem
STEMS = {
    "Harp":       dict(pan=-0.20, side=0.7, hpf=40, eq=[("peak", 250, -1.0, 1.0), ("hshelf", 5000, 1.0, 0.7)],
                       hall="Harp_Solo"),
    "Violins_I":  dict(pan=-0.55, side=0.4, hpf=180, eq=[("hshelf", 7000, -1.5, 0.7)], hall="Violins_I"),
    "Violins_II": dict(pan=-0.25, side=0.4, hpf=160, eq=[("hshelf", 7000, -1.5, 0.7)], hall="Violins_II"),
    "Violas":     dict(pan=0.25, side=0.4, hpf=110, eq=[], hall="Violas"),
    "Cellos":     dict(pan=0.50, side=0.4, hpf=50, eq=[("peak", 300, -1.0, 1.0)], hall="Cellos"),
    "Basses":     dict(pan=0.70, side=0.3, hpf=30, eq=[], hall="Basses"),
}
# loudness of each part re the harp's (LUFS over the span where the part plays):
# the strings stay a cushion under the line: about 5.5 dB below it together,
# and about 3 dB below at the top of their crescendo (t2: 1.6 dB, too close)
LEVEL_RE_HARP = {"Harp": 0.0, "Violins_I": -12.0, "Violins_II": -13.0, "Violas": -12.0,
                 "Cellos": -11.0, "Basses": -15.0}
# hall share, wet / dry energy (Jerusalem A26: strings -7..-8 dB, harp -5.9 dB at the back);
# a little more room than Jerusalem for a quiet piece
WET_TO_DRY_DB = {"Harp": -5.0, "Violins_I": -6.5, "Violins_II": -6.5, "Violas": -6.5, "Cellos": -6.5,
                 "Basses": -5.0}
ALIGN_TARGET_MS = 10.0       # as Jerusalem (mix.ENSEMBLE_TARGET_MS)
ALIGN_MAX_MS = 100.0
HALL_RETURN_EQ = (60, 12000)
GLUE = (-20.0, 1.5, 30, 300)  # threshold dB, ratio, attack ms, release ms
TARGET_LUFS = -16.0          # as Jerusalem
CEILING_DB = -1.0


def active_lufs(x: np.ndarray, meter) -> float:
    """integrated loudness over the span where the part sounds (> -50 dB re its peak)"""
    env = np.abs(x).max(1)
    on = np.where(env > env.max() * 10 ** (-50 / 20))[0]
    return float(meter.integrated_loudness(x[on[0]:on[-1]].astype(np.float64)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="mix")
    a = ap.parse_args()
    jobs = json.loads((ROOT / "midi" / "jobs.json").read_text())["jobs"]
    meter = pyln.Meter(SR)
    parts = {}
    for job in jobs:
        x, sr = sf.read(CACHE / f"{job['name']}.wav", dtype="float32", always_2d=True)
        assert sr == SR
        parts[job["stem"]] = (job, x)
    n = max(len(x) for _, x in parts.values())
    harp_lufs = active_lufs(parts["Harp"][1], meter)
    mixbus = np.zeros((n, 2), np.float64)
    report = {}
    for stem, (job, x) in parts.items():
        s = STEMS[stem]
        lag = onsets.lags_ms(x, onsets.note_ons(ROOT / job["midi"]))
        shift = float(np.clip(np.nanmedian(lag) - ALIGN_TARGET_MS, -ALIGN_MAX_MS, ALIGN_MAX_MS))
        k = int(round(shift * SR / 1000))
        x = np.concatenate([x[k:], np.zeros((k, 2), x.dtype)]) if k > 0 else np.concatenate([np.zeros((-k, 2), x.dtype), x])
        y = np.zeros((n, 2), np.float64)
        y[:min(n, len(x))] = x[:n]
        y = butter(y, s["hpf"], "highpass", 2)
        y = pb.Pedalboard(eq_board(s["eq"]))(y.T.astype(np.float32), SR).T.astype(np.float64) if s["eq"] else y
        y = place(y, s["pan"], s["side"])
        g = harp_lufs + LEVEL_RE_HARP[stem] - active_lufs(y, meter)
        y *= 10 ** (g / 20)
        wet = hall.apply(y.astype(np.float32), s["hall"]).astype(np.float64)
        wet = butter(butter(wet, HALL_RETURN_EQ[0], "highpass", 2), HALL_RETURN_EQ[1], "lowpass", 2)
        wet *= 10 ** ((WET_TO_DRY_DB[stem] - 10 * np.log10((wet ** 2).sum() / (y ** 2).sum())) / 20)
        mixbus += y + wet
        report[stem] = dict(gain_db=round(g, 1), lufs=round(active_lufs(y, meter), 1),
                            wet_to_dry_db=round(10 * np.log10((wet ** 2).sum() / (y ** 2).sum()), 1),
                            onset_lag_ms=round(float(np.nanmedian(lag)), 1), shift_ms=round(shift, 1))
    thr, ratio, att, rel = GLUE
    pre = pb.Pedalboard([pb.Compressor(threshold_db=thr, ratio=ratio, attack_ms=att, release_ms=rel)])(
        mixbus.T.astype(np.float32), SR).T.astype(np.float64)
    trim = TARGET_LUFS - meter.integrated_loudness(pre)
    out, gr = tp_limiter(pre * 10 ** (trim / 20), CEILING_DB)
    out = np.clip(out, -10 ** (CEILING_DB / 20), 10 ** (CEILING_DB / 20))
    # 0.5 s before the first sound; after the hall tail has fallen below -90 dBFS, a 1.5 s fade
    nz = np.where(np.abs(out).max(1) > 10 ** (-90 / 20))[0]
    out = out[max(0, nz[0] - int(0.5 * SR)):nz[-1] + int(0.2 * SR)]
    fade = int(1.5 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
    OUT.mkdir(exist_ok=True)
    wav = OUT / f"Arpeggios_in_G_{a.out}.wav"
    sf.write(wav, out.astype(np.float32), SR, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav), "-codec:a", "libmp3lame",
                    "-b:a", "320k", "-metadata", f"title={TITLE}", str(wav.with_suffix(".mp3"))], check=True)
    up = np.abs(__import__("scipy.signal", fromlist=["resample_poly"]).resample_poly(out, 4, 1, axis=0)).max()
    info = dict(stems=report, harp_lufs=round(harp_lufs, 1), master_trim_db=round(trim, 1), limiter_gr_db=round(gr, 2),
                lufs=round(meter.integrated_loudness(out.astype(np.float64)), 2),
                true_peak_dbfs=round(20 * np.log10(up), 2), length_s=round(len(out) / SR, 2))
    (OUT / f"Arpeggios_in_G_{a.out}.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))
    print("wrote", wav, "and .mp3")


if __name__ == "__main__":
    main()
