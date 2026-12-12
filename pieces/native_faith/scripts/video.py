#!/usr/bin/env python3
"""
video.py -- the piano's falling-notes video (dtm/fallingnotes.py) over a finished mix: the right
hand and the second piano part (channels 0 and 4) pale gold, the left hand (channel 1) gold.

    python video.py v6              -> renders/Native_Faith_v6_piano.mp4
    python video.py v6 --still 20   -> renders/Native_Faith_v6_piano_20s.png (one frame)
"""
from __future__ import annotations

import argparse
import json

from _paths import ROOT  # also puts dtm/ on sys.path

import fallingnotes

HAND = {"piano_rh": 0, "piano_2": 0, "piano_lh": 1}


def notes() -> tuple[list, list]:
    spec = json.loads((ROOT / "midi" / "jobs.json").read_text())
    out = []
    for j in spec["jobs"]:
        stem = j.get("stem", j["name"])
        if stem in HAND and not j.get("layer"):
            out += [(s, e, p, v, HAND[stem]) for s, e, p, v in fallingnotes.midi_notes(ROOT / j["midi"])]
    return sorted(out), spec["fade"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--still", type=float)
    a = ap.parse_args()
    ns, fade = notes()
    out = ROOT / "renders" / f"Native_Faith_{a.tag}_piano"
    if a.still is not None:
        fallingnotes.still(ns, a.still, f"{out}_{a.still:g}s.png", fade)
        print("wrote", f"{out}_{a.still:g}s.png")
    else:
        print(f"{len(ns)} notes")
        fallingnotes.render(ns, ROOT / "renders" / f"Native_Faith_{a.tag}.wav", f"{out}.mp4", fade)
        print("wrote", f"{out}.mp4")


if __name__ == "__main__":
    main()
