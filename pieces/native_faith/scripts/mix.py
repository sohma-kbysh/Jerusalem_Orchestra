#!/usr/bin/env python3
"""
mix.py -- mix and master the rendered parts into
renders/Native_Faith_<tag>.wav (24-bit) and .mp3 (320 kbps).

  each part   its jobs summed (a piano part's key groups get their brightness bell
              first), high-pass, EQ, placed in the stereo field (mixing.place), a
              chorus (the strings), its gain (the source's own GS mixer -- CC7 of its channel, 40 log10 (v / 127)
              -- plus a trim), and its share of the hall (a send, set as a wet / dry
              energy ratio, to a real hall's response from the part's place on its
              stage: HALL_POS); the drums go through a bus compressor
  master      glue compressor -> TARGET_LUFS (measured up to the fade) -> true-peak
              limiter at CEILING_DB -> the soundtrack's 20 s fade-out

    python mix.py [--out TAG] [--solo part,part] [--arr STYLE]

  --arr STYLE  the mockup with arrange.py's parts for STYLE (midi/arr_STYLE.json) mixed in;
               each of those is set to its target loudness (arrange.STEMS)
"""
from __future__ import annotations

import argparse
import json
import subprocess

import numpy as np
import pedalboard as pb
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import fftconvolve, resample_poly

from _paths import ROOT  # also puts dtm/ on sys.path

import hall
import onsets
from mixing import butter, eq_board, place, tp_limiter

SR = 44100
CACHE = ROOT / "_render_cache.nosync" / "jobs"
OUT = ROOT / "renders"
TITLE = "Native Faith (ZUN) - mockup"

# the source's channel volumes (CC7): right hand 127, everything else 100 (the GS default)
GS_CC7 = {"piano_rh": 127}
# per part: trim dB on top of the GS mixer, pan (-1..1), stereo width kept, high-pass Hz, EQ, reverb wet/dry dB.
# Hi-hats left and cymbals right, as heard in ZUN's mixes (docs/original.md)
# The Salamander piano is bright enough as it is for ZUN's hard, cutting St.Concert: 2-5 kHz
# -14.4 dB and 5-10 kHz -32.4 dB re 200-1000 Hz, more than v1's Iowa Piano with its presence
# EQ (-16.2 / -40.2 dB).  Its AB pair is very wide (L/R correlation 0.01): half its side signal
PIANO_EQ = []
# The strings (v3): GS strings alone, ROM strings like the original's SD-90 "St.Strings", with
# a sheen: a chorus (CHORUS) and +2 dB from 4 kHz; trim +5 dB brings them to the level of
# v2's strings (GS with SSO sections over the held notes) up to the fade.  Reverb: at -7 dB in
# v1's room the 16th and 32nd runs blurred (build.py has the rest of that fix); v3 -10 dB, v4 the
# hall, 6 dB more, as every part (below); v5 4 dB more again, with the preset's own release
# (build.py), so the runs sit in the hall (trim 4.5: the longer release is 0.5 dB louder).  The
# str_* stems are SSO sections, used only when build.STRINGS is "both" or "sso"
# a stem's chorus (pedalboard.Chorus, after the stem is placed): slow and shallow, like GS chorus 3
CHORUS = dict(rate_hz=0.5, depth=0.2, centre_delay_ms=7.0, feedback=0.05, mix=0.35)
STEMS = {
    "piano_rh":   dict(trim=-2.5, pan=0.10, side=0.5, hpf=60, eq=PIANO_EQ, verb=-6.0),
    "piano_lh":   dict(trim=-1.5, pan=-0.10, side=0.5, hpf=40, eq=PIANO_EQ, verb=-7.0),
    "piano_2":    dict(trim=-2.5, pan=0.0, side=0.5, hpf=60, eq=PIANO_EQ, verb=-6.0),
    "marimba":    dict(trim=0.0, pan=0.30, side=0.6, hpf=80, eq=[], verb=-3.0),
    "strings":    dict(trim=4.5, pan=0.0, side=1.0, hpf=80, eq=[("hshelf", 4000, 2.0, 0.7)], chorus=CHORUS,
                       verb=0.0),
    "str_vn1":    dict(trim=10.0, pan=-0.45, side=0.5, hpf=150, eq=[], verb=-10.0),
    "str_vn2":    dict(trim=10.0, pan=-0.15, side=0.5, hpf=140, eq=[], verb=-10.0),
    "str_va":     dict(trim=10.0, pan=0.20, side=0.5, hpf=100, eq=[], verb=-10.0),
    "str_vc":     dict(trim=10.0, pan=0.45, side=0.5, hpf=50, eq=[], verb=-10.0),
    "bass":       dict(trim=0.0, pan=0.0, side=0.0, hpf=30, eq=[], verb=-24.0),
    "bass_pick":  dict(trim=-8.0, pan=0.0, side=0.0, hpf=30, eq=[], verb=-24.0),
    "lead":       dict(trim=-2.0, pan=0.0, side=0.8, hpf=150, eq=[], verb=-2.0),
    # drums: GeneralUser GS one-shots (drumkit.py), "processed" like the original's LM-4 studio kit:
    # a click on the kick, air on the cymbals, then the drum bus compressor.  The snares (v4) are
    # Power's, big and full, with no EQ: v1-v3's thin Standard 2 snare, made brighter still here
    # (-2.5 dB at 420 Hz, +2.5 dB from 1.6 kHz), was too light by ear; trim +3.7 dB keeps v3's level
    # The kit's own panning is the audience's view (hats right): side < 0 mirrors it
    "dr_kick":    dict(trim=2.0, pan=0.0, side=0.0, hpf=30, eq=[("peak", 60, 1.5, 0.9), ("peak", 3500, 4.0, 1.0)],
                       verb=-18.0, bus="drums"),
    "dr_snare":   dict(trim=3.7, pan=0.05, side=0.3, hpf=120, eq=[], verb=-6.0, bus="drums"),
    "dr_hats":    dict(trim=0.0, pan=-0.40, side=-0.3, hpf=300, eq=[("hshelf", 9000, 1.5, 0.7)], verb=-10.0,
                       bus="drums"),
    "dr_toms":    dict(trim=0.0, pan=-0.1, side=0.6, hpf=60, eq=[("peak", 4000, 2.0, 1.0)], verb=-6.0, bus="drums"),
    "dr_cymbals": dict(trim=0.0, pan=0.35, side=0.6, hpf=250, eq=[("hshelf", 8000, 3.0, 0.7)], verb=-5.0,
                       bus="drums"),
}
KEY_EQ_HZ, KEY_EQ_Q = 3200.0, 0.7     # the piano's per-key brightness fix (build.PIANO_KEY_EQ)
ALIGN_TARGET_MS = 5.0
ALIGN_MAX_MS = 60.0
# parts moved so that their notes are heard ALIGN_TARGET_MS after the note-on (dtm/onsets.py).  None
# here: every engine used places its notes to the sample and starts within ~2 ms (sfizz, FluidSynth;
# the Salamander piano's strikes are moved to 2 ms by dtm/salamander.py), and SSO's onset is taken
# off in render.py.
# The onset estimate was measured off by -5..+44 ms on these parts (choked hi-hats: +44)
ALIGN = set()
# The hall (v4): "as if played in a hall", asked 2026-12-12.  The MAIR library's St Paul's Hall,
# Huddersfield (H. Lee and C. Millns, University of Huddersfield, CC BY 4.0; T20 2.4 / 2.1 / 1.4 s
# at 125 Hz / 1 kHz / 4 kHz) from its Decca tree, one response per place on the stage (MAIR's
# loudspeakers, dtm/hall.py), the direct sound cut, unit energy: each send above is its part's
# wet / dry energy ratio.  Every send is 6 dB over v3's (chosen by ear over +3 dB); v1-v3 had a
# synthetic room (VERB, 1.6 s) instead
HALL_POS = {"piano_rh": (1,), "piano_lh": (1,), "piano_2": (1,), "lead": (1,), "strings": (3, 5),
            "marimba": (5,), "bass": (12,), "bass_pick": (12,), "str_vn1": (3,), "str_vn2": (4,),
            "str_va": (5,), "str_vc": (6,)}
HALL_DRUMS = (11, 12)                   # the back row, centre
REVERB = "hall"                         # or "room": VERB (v1-v3)
VERB = dict(rt60=1.6, hf_rt60=0.9, predelay_ms=18.0, seed=1)
VERB_RETURN_EQ = (150, 9000)
# bus compressors (threshold dB re the bus's own active loudness, ratio, attack ms, release ms)
BUSES = {"drums": (0.0, 3.0, 8, 120)}
GLUE = (-16.0, 1.6, 20, 200)            # threshold dB, ratio, attack ms, release ms
TARGET_LUFS = -14.0
CEILING_DB = -1.0


def reverb_ir(rt60: float, hf_rt60: float, predelay_ms: float, seed: int, length_s: float = 3.0) -> np.ndarray:
    """a smooth stereo room tail: decorrelated noise per channel, decaying with rt60 in the
    lows / mids and hf_rt60 above ~4 kHz, a short fade-in after the pre-delay"""
    rng = np.random.default_rng(seed)
    n = int(length_s * SR)
    t = np.arange(n) / SR
    ir = np.zeros((n, 2))
    for c in range(2):
        noise = rng.standard_normal(n)
        lo = butter(noise[:, None], 4000, "lowpass", 2)[:, 0]
        hi = noise - lo
        ir[:, c] = lo * 10 ** (-3 * t / rt60) + hi * 10 ** (-3 * t / hf_rt60)
    ir *= np.minimum(1.0, t / 0.03)[:, None]
    d = int(predelay_ms * SR / 1000)
    ir = np.concatenate([np.zeros((d, 2)), ir])[:n]
    return ir / np.sqrt((ir ** 2).sum() / 2)


def active_lufs(x: np.ndarray, meter) -> float:
    env = np.abs(x).max(1)
    on = np.where(env > env.max() * 10 ** (-50 / 20))[0]
    return float(meter.integrated_loudness(x[on[0]:on[-1]].astype(np.float64)))


def stems_of(spec: dict) -> dict[str, list[dict]]:
    """stem -> its jobs (a piano part is several jobs: its keys grouped by their brightness fix)"""
    out = {}
    for job in spec["jobs"]:
        out.setdefault(job.get("stem", job["name"]), []).append(job)
    return out


def load(jobs: list[dict]) -> np.ndarray:
    """the stem's jobs summed; a job with key_eq_db gets its bell at KEY_EQ_HZ first"""
    x = None
    for job in jobs:
        y, sr = sf.read(CACHE / f"{job['name']}.wav", dtype="float32", always_2d=True)
        assert sr == SR
        g = job.get("key_eq_db", 0)
        if g:
            y = pb.Pedalboard([pb.PeakFilter(cutoff_frequency_hz=KEY_EQ_HZ, gain_db=g, q=KEY_EQ_Q)])(
                y.T.copy(), SR).T
        x = y.astype(np.float64) if x is None else x + y
    return x


def layered(x: np.ndarray, jobs: list[dict], meter) -> np.ndarray:
    """x with a second piano (build.PIANO_LAYER's jobs) summed in: moved so that its strikes land
    with x's, set to x's loudness, and the sum set to x's loudness again (the two pianos equal)"""
    y = load(jobs)
    ons = sorted(t for job in jobs for t in onsets.note_ons(ROOT / job["midi"]))
    d = float(np.nanmedian(onsets.lags_ms(y.astype(np.float32), ons))
              - np.nanmedian(onsets.lags_ms(x.astype(np.float32), ons)))
    k = int(round(d * SR / 1000))
    if k > 0:
        y = np.concatenate([y[k:], np.zeros((k, 2))])
    elif k < 0:
        y = np.concatenate([np.zeros((-k, 2)), y[:k]])
    y *= 10 ** ((active_lufs(x, meter) - active_lufs(y, meter)) / 20)
    z = x + y
    print(f"  {jobs[0]['stem']}: {jobs[0]['name']} moved {-d:+.1f} ms and layered")
    return z * 10 ** ((active_lufs(x, meter) - active_lufs(z, meter)) / 20)


def process(name: str, jobs: list[dict], meter) -> tuple[np.ndarray, dict]:
    """one part -> aligned, filtered, placed and at its mix gain (no reverb)"""
    s = STEMS[name]
    lay = [j for j in jobs if j.get("layer")]
    jobs = [j for j in jobs if not j.get("layer")]
    x = load(jobs)
    if lay:
        x = layered(x, lay, meter)
    shift = 0.0
    lag = np.array([np.nan])
    if name in ALIGN:
        ons = sorted(t for job in jobs for t in onsets.note_ons(ROOT / job["midi"]))
        lag = onsets.lags_ms(x.astype(np.float32), ons)
        if np.isfinite(lag).any():
            shift = float(np.clip(np.nanmedian(lag) - ALIGN_TARGET_MS, -ALIGN_MAX_MS, ALIGN_MAX_MS))
    k = int(round(shift * SR / 1000))
    if k > 0:
        x = np.concatenate([x[k:], np.zeros((k, 2))])
    elif k < 0:
        x = np.concatenate([np.zeros((-k, 2)), x[:k]])
    y = butter(x, s["hpf"], "highpass", 2)
    if s["eq"]:
        y = pb.Pedalboard(eq_board(s["eq"]))(y.T.astype(np.float32), SR).T.astype(np.float64)
    y = place(y, s["pan"], s["side"])
    if s.get("chorus"):
        y = pb.Pedalboard([pb.Chorus(**s["chorus"])])(y.T.astype(np.float32), SR).T.astype(np.float64)
    if "target" in s:                     # arrange.py's parts: to a target loudness
        g = s["target"] - active_lufs(y, meter)
    else:
        g = 40 * np.log10(GS_CC7.get(name, 100) / 127) + s["trim"]
    y *= 10 ** (g / 20)
    rep = dict(gain_db=round(g, 1), lufs=round(active_lufs(y, meter), 1),
               onset_lag_ms=None if not np.isfinite(lag).any() else round(float(np.nanmedian(lag)), 1),
               shift_ms=round(shift, 1))
    return y, rep


def compress_bus(y: np.ndarray, settings, meter) -> tuple[np.ndarray, dict]:
    """a bus compressor; its threshold is set re the bus's active loudness, and the
    loudness it takes off is given back (make-up), so it shapes without moving the level"""
    thr, ratio, att, rel = settings
    before = active_lufs(y, meter)
    z = pb.Pedalboard([pb.Compressor(threshold_db=before + thr, ratio=ratio, attack_ms=att, release_ms=rel)])(
        y.T.astype(np.float32), SR).T.astype(np.float64)
    makeup = before - active_lufs(z, meter)
    return z * 10 ** (makeup / 20), dict(lufs=round(before, 1), makeup_db=round(makeup, 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="mix")
    ap.add_argument("--solo", default="")
    ap.add_argument("--arr", default="")
    a = ap.parse_args()
    spec = json.loads((ROOT / "midi" / "jobs.json").read_text())
    if a.arr:
        import arrange
        spec["jobs"] += json.loads((ROOT / "midi" / f"arr_{a.arr}.json").read_text())["jobs"]
        STEMS.update(arrange.STEMS[a.arr])
    solo = set(a.solo.split(",")) if a.solo else None
    meter = pyln.Meter(SR)
    mixbus, report, buses, sends = None, {}, {}, {}
    for name, jobs in stems_of(spec).items():
        if solo and name not in solo:
            continue
        y, report[name] = process(name, jobs, meter)
        if mixbus is None:
            mixbus = np.zeros_like(y)
        bus = STEMS[name].get("bus")
        if bus:
            buses[bus] = y if bus not in buses else buses[bus] + y
        else:
            mixbus += y
        pos = None if REVERB == "room" else STEMS[name].get("hall") or HALL_POS.get(
            name, HALL_DRUMS if name.startswith("dr_") else (1,))
        sends[pos] = sends.get(pos, 0) + y * 10 ** (STEMS[name]["verb"] / 20)
    for bus, y in buses.items():
        y, report[f"bus {bus}"] = compress_bus(y, BUSES[bus], meter)
        mixbus += y
    # the reverb: a send per place on the stage; each part's send level is its wet / dry energy ratio,
    # since each response has unit energy
    wet = 0
    for pos, w in sends.items():
        ir = reverb_ir(**VERB) if pos is None else hall.mair_send_ir(pos)
        wet = wet + np.stack([fftconvolve(w[:, c], ir[:, c])[:len(w)] for c in range(2)], 1)
    wet = butter(butter(wet, VERB_RETURN_EQ[0], "highpass", 2), VERB_RETURN_EQ[1], "lowpass", 2)
    mixbus = mixbus + wet
    thr, ratio, att, rel = GLUE
    pre = pb.Pedalboard([pb.Compressor(threshold_db=thr, ratio=ratio, attack_ms=att, release_ms=rel)])(
        mixbus.T.astype(np.float32), SR).T.astype(np.float64)
    # loudness from the start to the fade; then the soundtrack's fade-out (amplitude (1 - x)^2)
    f0, f1 = (int(t * SR) for t in spec["fade"])
    trim = TARGET_LUFS - meter.integrated_loudness(pre[:f0])
    out, gr = tp_limiter(pre * 10 ** (trim / 20), CEILING_DB)
    out = np.clip(out, -10 ** (CEILING_DB / 20), 10 ** (CEILING_DB / 20))[:f1]
    out[f0:] *= (1 - np.linspace(0, 1, f1 - f0))[:, None] ** 2
    OUT.mkdir(exist_ok=True)
    wav = OUT / f"Native_Faith_{a.out}.wav"
    sf.write(wav, out.astype(np.float32), SR, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav), "-codec:a", "libmp3lame",
                    "-b:a", "320k", "-metadata", f"title={TITLE + (f' ({a.arr} arrangement)' if a.arr else '')}", str(wav.with_suffix(".mp3"))], check=True)
    up = np.abs(resample_poly(out, 4, 1, axis=0)).max()
    info = dict(stems=report, master_trim_db=round(trim, 1), limiter_gr_db=round(gr, 2),
                lufs_to_fade=round(meter.integrated_loudness(out[:f0].astype(np.float64)), 2),
                true_peak_dbfs=round(20 * np.log10(up), 2), length_s=round(len(out) / SR, 2))
    (OUT / f"Native_Faith_{a.out}.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))
    print("wrote", wav, "and .mp3")


if __name__ == "__main__":
    main()
