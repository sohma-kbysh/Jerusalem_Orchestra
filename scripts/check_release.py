#!/usr/bin/env python3
"""
check_release.py -- measure how notes end.

For every render job, take the notes that are followed by >= 0.6 s without
another note in the same job (phrase ends, notes before rests, the final
chord) and measure the level drop 0.1 / 0.2 / 0.4 s after the note-off
relative to the 100 ms before it (dry sfizz output, i.e. the instrument's own
release).  Also reports the final chord decay in the master (with the hall).
A natural sustained-instrument release in this library context is roughly
-6..-12 dB at +0.1 s and -15..-25 dB at +0.4 s; a much faster drop is heard as
the note being "chopped off".
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import mido
import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sources  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "_render_cache.nosync" / "jobs"
FAM = {"flute": "wood", "oboe": "wood", "clarinet": "wood", "bassoon": "wood",
       "horn": "brass", "trumpet": "brass", "trombone": "brass", "basstrombone": "brass",
       "violin1": "strings", "violin2": "strings", "viola": "strings", "cello": "strings",
       "bass": "strings", "choir": "choir", "timpani": "timp", "tuba": "brass", "gu": "organ"}


def note_spans(midi_path: Path):
    mid = mido.MidiFile(midi_path)
    t, on, spans = 0, {}, []
    for msg in mid.tracks[0]:
        t += msg.time
        sec = t / 1920.0  # job MIDI: 120 bpm, 960 tpq
        if msg.type == "note_on" and msg.velocity > 0:
            on[msg.note] = sec
        elif msg.type in ("note_off", "note_on") and msg.note in on:
            spans.append((on.pop(msg.note), sec, msg.note))
    return sorted(spans)


def rms_db(x):
    return 10 * np.log10((x ** 2).mean() + 1e-20)


def main(tag: str):
    jobs = json.loads((ROOT / "midi" / "jobs.json").read_text())["jobs"]
    res = defaultdict(list)
    for j in jobs:
        fam = FAM[sources.base_preset(j["preset"]).split("_")[0]]
        x, sr = sf.read(CACHE / f"{j['name']}.wav", dtype="float64", always_2d=True)
        m = x.mean(1)
        spans = note_spans(ROOT / j["midi"])
        onsets = np.array([s[0] for s in spans])
        for on, off, _ in spans:
            later = onsets[onsets > off - 1e-3]
            if len(later) and later.min() - off < 0.6:
                continue
            ref = rms_db(m[int((off - 0.10) * sr):int(off * sr)])
            if ref < -70:
                continue
            drops = []
            for d in (0.1, 0.2, 0.4):
                a = int((off + d - 0.01) * sr)
                drops.append(rms_db(m[a:a + int(0.02 * sr)]) - ref)
            res[(fam, j["preset"].endswith("_stacc"))].append(drops)
    out = {}
    print(f"[{tag}] level after note-off (median dB re. the last 100 ms of the note), n = notes")
    for (fam, st), v in sorted(res.items()):
        a = np.median(np.array(v), axis=0)
        key = f"{fam}{' stacc' if st else ''}"
        out[key] = dict(n=len(v), d01=round(float(a[0]), 1), d02=round(float(a[1]), 1), d04=round(float(a[2]), 1))
        print(f"  {key:14s} n={len(v):3d}   +0.1s {a[0]:6.1f}   +0.2s {a[1]:6.1f}   +0.4s {a[2]:6.1f}")
    master = ROOT / "Jerusalem_master.wav"
    if master.exists():
        y, sr = sf.read(master, dtype="float64", always_2d=True)
        mm = y.mean(1)
        env = np.array([rms_db(mm[i:i + int(0.05 * sr)]) for i in range(0, len(mm) - int(0.05 * sr), int(0.05 * sr))])
        pk = int(np.argmax(env[-int(14 / 0.05):])) + len(env) - int(14 / 0.05)
        print("  master final chord: level (dB re. its loudest 50 ms) at +1/+2/+3/+4 s after the loudest point:",
              [round(float(env[min(pk + k * 20, len(env) - 1)] - env[pk]), 1) for k in (1, 2, 3, 4)],
              f"; file ends {len(env) * 0.05 - pk * 0.05:.1f} s after it")
    (ROOT / "analysis" / f"release_check_{tag}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "current")
