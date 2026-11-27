#!/usr/bin/env python3
"""Write tiny MIDI files that only send a Program Change at t=0 (channel 1),
for selecting an instrument in multi-instrument Maize Sampler bundles via
DawDreamer's load_midi(..., all_events=True).
usage: make_pc_midi.py OUTDIR N [N ...]   -> OUTDIR/pc_N.mid"""
import os
import sys

import mido

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
for n in map(int, sys.argv[2:]):
    mf = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack()
    mf.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000, time=0))
    tr.append(mido.Message("program_change", program=n, channel=0, time=0))
    tr.append(mido.Message("control_change", control=7, value=100, channel=0, time=10))
    tr.append(mido.MetaMessage("end_of_track", time=480))
    mf.save(os.path.join(out, f"pc_{n}.mid"))
    print("wrote", os.path.join(out, f"pc_{n}.mid"))
