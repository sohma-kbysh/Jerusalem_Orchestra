"""build_midi.py -- summer_score.py -> midi/summer_score.mid

One track per part (score order), concert pitch, quarter = 126, 4/4.
MIDI bar 1 is a lead-in bar whose last eighth holds the pickup; MIDI bar n+1
is score bar n (= Studio One bar n+60).  Staccato notes sound for half their
written value, snare rolls (tremolo) are written out as 32nd notes, drum hits
are at most a 16th long.  Percussion is on channel 10 with GM notes
crash 49, snare 38, bass drum 36."""
import sys
from pathlib import Path
import mido

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import summer_score as S

ROOT = HERE.parents[1]
OUT = ROOT / "midi" / "summer_score.mid"
TPQ = 480
CHANNEL = {"hn1": 0, "hn2": 1, "tpt1": 2, "tpt2": 3, "tuba": 4, "harp": 5, "vn1": 6,
           "vn2": 7, "vn3": 8, "cym": 9, "sd": 9, "bd": 9, "vla": 10, "vc": 11}


def sounding(n):
    """Expand one score note into (start, length, pitch, velocity) events."""
    if n["tremolo"]:
        k = round(n["d"] / 0.125)
        return [(n["s"] + i * 0.125, 0.1, n["p"], n["vel"]) for i in range(k)]
    if n["written"] == "x":
        return [(n["s"], min(n["d"], 0.25) * 0.9, n["p"], n["vel"])]
    length = n["d"] * (0.5 if n["staccato"] else 1.0)
    return [(n["s"], length, n["p"], n["vel"])]


def track_from(events):
    tr, now = mido.MidiTrack(), 0
    for tk, _, m in sorted(events, key=lambda e: (e[0], e[1])):
        tr.append(m.copy(time=tk - now))
        now = tk
    return tr


def build():
    mf = mido.MidiFile(type=1, ticks_per_beat=TPQ)
    bar1 = S.bar_start(1) * TPQ
    conductor = [
        (0, 0, mido.MetaMessage("track_name", name="Route 6 (Summer) - score transcription")),
        (0, 0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(S.TEMPO))),
        (0, 0, mido.MetaMessage("time_signature", numerator=4, denominator=4)),
        (0, 0, mido.MetaMessage("key_signature", key="Ab")),
        (round(S.bar_start(0) * TPQ), 0, mido.MetaMessage("marker", text="pickup")),
        (round(bar1), 0, mido.MetaMessage("marker", text="bar 1 (Studio One bar 61)")),
        (round(S.bar_start(11) * TPQ), 0, mido.MetaMessage("key_signature", key="C")),
        (round(S.bar_start(11) * TPQ), 1, mido.MetaMessage("marker", text="bar 11 (C major)")),
        (round((S.bar_start(S.N_BARS) + 4) * TPQ), 0, mido.MetaMessage("marker", text="end (repeat to bar 1)")),
    ]
    mf.tracks.append(track_from(conductor))
    all_notes = S.notes()
    for part in S.PARTS:
        ch = CHANNEL[part["key"]]
        ev = [(0, 0, mido.MetaMessage("track_name", name=part["name"]))]
        if ch != 9:
            ev.append((0, 0, mido.Message("program_change", channel=ch, program=part["program"])))
        for n in all_notes:
            if n["part"] != part["key"]:
                continue
            for s, d, p, v in sounding(n):
                a, b = round(s * TPQ), round((s + d) * TPQ) - 1
                ev.append((a, 2, mido.Message("note_on", channel=ch, note=p, velocity=v)))
                ev.append((b, 1, mido.Message("note_off", channel=ch, note=p, velocity=0)))
        mf.tracks.append(track_from(ev))
    mf.save(OUT)
    return mf


if __name__ == "__main__":
    mf = build()
    n_on = sum(1 for t in mf.tracks for m in t if m.type == "note_on")
    print(f"{len(mf.tracks) - 1} part tracks, {n_on} note-ons, {mf.length:.2f} s -> {OUT}")
