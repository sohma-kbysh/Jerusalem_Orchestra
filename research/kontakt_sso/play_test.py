#!/usr/bin/env python3
"""play_test.py -- recall a Kontakt state headless, wait, then play notes and
report levels.  Notes are sent on MIDI channels 1..16 one after another unless
a channel is given.

Usage: ./krun.sh play_test.py <state> [wait_s] [note] [channel(1-16)|all] [out.wav]
"""
import kexit  # noqa: E402  (os._exit at the end: Kontakt crashes in its exit-time destructors)

kexit.install()
import sys
import time
from pathlib import Path

import dawdreamer as daw
import mido
import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
PLUGIN = "/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3"
SR, BLOCK = 44100, 512
state = sys.argv[1]
wait = float(sys.argv[2]) if len(sys.argv) > 2 else 20
note = int(sys.argv[3]) if len(sys.argv) > 3 else 60
chan = sys.argv[4] if len(sys.argv) > 4 else "all"
wav = Path(sys.argv[5]) if len(sys.argv) > 5 else HERE / "out" / "play_test.wav"
chans = list(range(16)) if chan == "all" else [int(chan) - 1]

eng = daw.RenderEngine(SR, BLOCK)
p = eng.make_plugin_processor("k", PLUGIN)
t0 = time.time()
p.load_state(state)
print(f"load_state {time.time() - t0:.1f} s", flush=True)
eng.load_graph([(p, [])])
t0 = time.time()
while time.time() - t0 < wait:      # let Kontakt stream/preload in wall-clock time
    eng.render(0.5)
    time.sleep(0.5)
print(f"waited {time.time() - t0:.1f} s", flush=True)

# absolute-time MIDI file: one 1.5 s note per channel, 2 s apart
mid = mido.MidiFile(ticks_per_beat=960)
tr = mido.MidiTrack()
mid.tracks.append(tr)
tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120)))
now = 0
for k, c in enumerate(chans):
    on = int((0.2 + 2.0 * k) * 1920)
    tr.append(mido.Message("note_on", channel=c, note=note, velocity=100, time=on - now))
    tr.append(mido.Message("note_off", channel=c, note=note, velocity=0, time=int(1.5 * 1920)))
    now = on + int(1.5 * 1920)
tmp = HERE / "out" / "_play.mid"
mid.save(tmp)
p.load_midi(str(tmp), clear_previous=True, beats=False, all_events=True)
eng.load_graph([(p, [])])
dur = 2.0 * len(chans) + 1.0
t0 = time.time()
eng.render(dur)
a = eng.get_audio()
print(f"render {dur:.0f} s in {time.time() - t0:.1f} s", flush=True)
st = a[:2].T.astype(np.float32)
sf.write(wav, st, SR, subtype="FLOAT")
act = [i for i in range(a.shape[0]) if np.abs(a[i]).max() > 1e-6]
print("active outputs:", act, " peak", float(np.abs(a).max()))
for k, c in enumerate(chans):
    seg = st[int((0.2 + 2 * k) * SR):int((1.7 + 2 * k) * SR)]
    print(f"  ch{c + 1:2d}: rms {20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-12):6.1f} dBFS")
p.save_state(str(HERE / "out" / "after_play.state"))
