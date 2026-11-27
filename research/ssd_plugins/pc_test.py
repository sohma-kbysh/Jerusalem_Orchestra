#!/usr/bin/env python3
"""Does a MIDI Program Change switch instruments in a multi-.mse Maize
Sampler Player bundle?  usage: pc_test.py PLUGIN PROGRAM [PROGRAM ...]

Render 1 sends only the program change (from a generated MIDI file), then we
wait (the player may load the new instrument on a background thread), then
render 2 plays probe notes.  Prints the peak of each probe note per program.
"""
import os
import sys
import tempfile
import time

import mido
import numpy as np

import dawdreamer as daw

SR = 44100
PROBE = [55, 60, 84, 100]


def pc_file(n):
    mf = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack()
    mf.tracks.append(tr)
    tr.append(mido.Message("program_change", program=n, channel=0, time=0))
    tr.append(mido.MetaMessage("end_of_track", time=480))
    path = os.path.join(tempfile.mkdtemp(), f"pc{n}.mid")
    mf.save(path)
    return path


def notes_peaks(eng, p):
    p.clear_midi()
    for i, n in enumerate(PROBE):
        p.add_midi_note(n, 90, 0.1 + 0.5 * i, 0.4)
    eng.render(0.1 + 0.5 * len(PROBE) + 0.3)
    a = eng.get_audio()[:2]
    out = []
    for i, n in enumerate(PROBE):
        seg = a[:, int((0.1 + 0.5 * i) * SR):int((0.6 + 0.5 * i) * SR)]
        pk = float(np.max(np.abs(seg)))
        out.append((n, round(20 * np.log10(pk), 1) if pk > 1e-6 else None))
    return out


def main():
    plugin = sys.argv[1]
    for prog in sys.argv[2:]:
        eng = daw.RenderEngine(SR, 512)
        p = eng.make_plugin_processor("inst", plugin)
        eng.load_graph([(p, [])])
        before = notes_peaks(eng, p)
        if prog != "none":
            p.clear_midi()
            p.load_midi(pc_file(int(prog)), clear_previous=True, beats=False, all_events=True)
            eng.render(0.5)
            time.sleep(6)
        after = notes_peaks(eng, p)
        print(f"program {prog}: before {before}  after {after}")


if __name__ == "__main__":
    main()
