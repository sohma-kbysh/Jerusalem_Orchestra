#!/usr/bin/env python3
"""Summarise probes/*.json written by run_probe.py / probe_plugin.py.

usage: summarize.py [TAG_PREFIX ...]
For each probe: status, basic-test level (first 6 notes = C4/G4/C5 at vel
40 and 90), number of sweep notes that sound, how many of those are pitched
(octave-equivalent, |cents mod 1200| < 60; the detector cannot see f0 above
2 kHz and some instruments transpose), the sounding range and suspicious
notes (sounding but noise-like: spectral flatness > 0.3 and no pitch).
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = "C C# D D# E F F# G G# A A# B".split()


def nn(n):
    return f"{NAMES[n % 12]}{n // 12 - 1}"


def octave_ok(c):
    if c is None:
        return False
    r = c % 1200
    return r < 60 or r > 1140


def main():
    pref = sys.argv[1:] or [""]
    rows = []
    for path in sorted(glob.glob(os.path.join(HERE, "probes", "*.json"))):
        tag = os.path.basename(path)[:-5]
        if not any(tag.startswith(p) for p in pref):
            continue
        d = json.load(open(path))
        if "status" not in d:
            continue
        pn = d.get("per_note", [])
        basic, sweep = pn[:6], pn[6:]
        b_pk = [r["peak_dbfs"] for r in basic if r["peak_dbfs"] is not None]
        sound = [r for r in sweep if r["peak_dbfs"] is not None and r["peak_dbfs"] > -60]
        pitched = [r for r in sound if octave_ok(r["cents_off"])]
        noisy = [nn(r["note"]) for r in sound if r["cents_off"] is None and r["flatness"] > 0.3]
        rng = f"{nn(sound[0]['note'])}-{nn(sound[-1]['note'])}" if sound else "-"
        basic_ok = sum(1 for r in basic if r["peak_dbfs"] is not None and r["peak_dbfs"] > -60)
        rows.append((tag, d["status"], (d.get("reason") or "")[:40], d.get("load_s"), d.get("n_params"),
                     d.get("out_ch"), d.get("peak_dbfs"), d.get("rms_dbfs"),
                     f"{basic_ok}/{len(basic)}", f"{len(sound)}/{len(sweep)}",
                     f"{len(pitched)}/{len(sound)}", rng, ",".join(noisy[:6]),
                     max(b_pk) if b_pk else None))
    hdr = ("tag", "status", "reason", "load_s", "params", "outs", "peak", "rms", "basic",
           "sweep_snd", "pitched", "range", "noisy")
    print(" | ".join(hdr))
    for r in rows:
        print(" | ".join("" if x is None else str(x) for x in r[:13]))


if __name__ == "__main__":
    main()
