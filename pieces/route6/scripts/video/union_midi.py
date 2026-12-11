"""union_midi.py -- the note union from the video as MIDI (for listening /
checking): register bands on separate GM channels, 126 bpm, Studio One bars."""
import sys
from pathlib import Path
import mido
sys.path.insert(0, str(Path(__file__).resolve().parent))
import union
ROOT = Path(__file__).resolve().parents[2]
TPQ = 480
ns = union.load(90)
mf = mido.MidiFile(ticks_per_beat=TPQ)
t0 = mido.MidiTrack(); mf.tracks.append(t0)
t0.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(126)))
t0.append(mido.MetaMessage("time_signature", numerator=4, denominator=4))
bands = [("high (>=C5)", 72, 200, 0, 73), ("mid (C4-B4)", 60, 72, 1, 48), ("low-mid (C3-B3)", 48, 60, 2, 48), ("bass (<C3)", 0, 48, 3, 32)]
for name, lo, hi, ch, prog in bands:
    tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage("track_name", name=name))
    ev = [(0, 0, mido.Message("program_change", channel=ch, program=prog))]
    for n in ns:
        if lo <= n["p"] < hi:
            a = round(n["s"] * TPQ); b = round((n["s"] + n["d"]) * TPQ) - 1
            v = 70 if n["faint"] else 90
            ev.append((a, 2, mido.Message("note_on", channel=ch, note=n["p"], velocity=v)))
            ev.append((b, 1, mido.Message("note_off", channel=ch, note=n["p"], velocity=0)))
    now = 0
    for tk, _, m in sorted(ev, key=lambda e: (e[0], e[1])):
        tr.append(m.copy(time=tk - now)); now = tk
mf.save(ROOT / "midi" / "video_union.mid")
print(len(ns), "notes ->", ROOT / "midi" / "video_union.mid")
