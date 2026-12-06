#!/usr/bin/env python3
"""
build.py -- the arrangement: the source's single line for harp, with soft
sustained strings on the chords it outlines.

source/original.mid is one line of 68 notes: broken chords in G major, 4 ticks
per beat, no tempo (so 120 bpm), a real-time take with 8.5 s of silence before
it and 63 s after.  The line is kept as played -- every onset, length and pitch,
at 120 bpm -- and moved so that its first note is at LEAD_S.

Parts:
  harp      the line itself (the VSCO 2 harp as evened out in VPO3, through
            sfizz); each string rings until the chord changes, then is damped
  strings   violins I / II, violas, celli, basses: the chord of each group,
            held, with smooth voice leading.  They come in one by one -- the
            first G is the harp alone -- grow towards the return of G at the
            top of the line (beat 70.5) and die away on the last chord.
            Spitfire Symphony Orchestra Discover (dtm/sso.py).

Why not SSO Discover's harp (measured t1-t6, 2026-12-07): across the notes this
line uses most (B3-E4, 40 of its 68 notes) it is dull (1-4 kHz -30..-36 dB re
200-1000 Hz, against -10..-20 dB on the other notes) and B3 / C4 die away
within a second; its calibration ends at about -7.5 dB re ff, above which every
note gets velocity 113 -- a different top layer, a buzzy pluck on A4.  The VPO3
harp is even (attack peaks within 0.7 dB from D3 to B4) and rings evenly.

Writes midi/jobs/<part>.mid (one track, 960 tpq, 120 bpm, notes + CC1 / CC11),
midi/jobs.json and midi/arrangement.mid (all parts, GM programs, for listening
or notation).
"""
from __future__ import annotations

import json

import mido
import numpy as np

from _paths import ROOT  # also puts dtm/ on sys.path

import sso

SOURCE = ROOT / "source" / "original.mid"
MIDI = ROOT / "midi"
TPQ = 960
SEC_PER_BEAT = 0.5          # the source has no tempo: 120 bpm
FIRST_BEAT = 17.0           # the source's first note
LEAD_S = 1.0                # ... placed here
SEED = 20240513             # the source file's date

# The chord of each group of the line (source beats).  Every note of the line
# must be in its chord; PASSING lists the exceptions (beat, pitch).
CHORDS = [(17.0, "G"), (33.0, "D7"), (37.0, "G"), (48.0, "C"), (55.0, "G"), (57.5, "D7"),
          (70.5, "G"), (82.5, "C"), (85.5, "D7"), (93.5, "G"), (97.5, "A")]
PITCH_CLASSES = {"G": {7, 11, 2}, "D7": {2, 6, 9, 0}, "C": {0, 4, 7}, "A": {9, 1, 4}}
PASSING = {(27.0, 57), (27.5, 60)}          # A3, C4: thirds rising over G
END_BEAT = 105.5                            # the strings' last chord ends 2 s after the line's

# string voicings (concert MIDI notes): violins I, violins II, violas, celli, basses
PARTS = [("vn1", "sso_violins", "Violins_I", 40), ("vn2", "sso_violins", "Violins_II", 40),
         ("va", "sso_violas", "Violas", 41), ("vc", "sso_celli", "Cellos", 42),
         ("cb", "sso_basses", "Basses", 43)]
VOICING = {"G": (71, 67, 62, 43, 31), "D7": (72, 66, 62, 50, 38),
           "C": (72, 67, 64, 48, 36), "A": (73, 69, 64, 45, 33)}
ENTRY = {"va": 33.0, "vc": 33.0, "vn2": 48.0, "vn1": 57.5, "cb": 57.5}

# levels, dB re ff (ff 0, mf -7, p -13.5, pp -17.5), at source beats
HARP_SFZ = "libraries/VPO3/Virtual-Playing-Orchestra3/Strings/harp-sustain.sfz"   # REPO-relative
HARP_DAMP_S = 0.6           # its release (VPO3: 6 s) -- the hand that damps the strings
HARP_LEVEL = [(17, -13.0), (33, -12.0), (48, -11.0), (57.5, -10.5), (70.5, -6.5), (78.5, -8.0),
              (82.5, -9.0), (85.5, -9.5), (93.5, -11.0), (97.5, -12.0), (101, -13.0)]
HARP_BASS_DB = 0.8          # the first note of each chord (its bass)
HARP_SPREAD_DB = 0.6        # per-note variation (sd)
HARP_RING_S = (0.3, 4.0)    # a string rings until the chord changes + 0.3 s, at most 4 s
HARP_LAST_RING_S = 8.0      # the last chord is not damped
PASSING_RING_S = 0.25       # passing notes are damped this long after their written length
STRING_LEVEL = [(33, -19.0), (40, -17.0), (55, -15.0), (70.5, -13.0), (78.5, -13.5), (85.5, -14.0),
                (93.5, -15.0), (97.5, -16.0), (103, -22.0), (105.5, -26.0)]
SWELL_DB = 1.0              # each chord change: a small swell, peak 1 beat after, gone 3 beats later
ENTRY_FADE_BEATS = 2.0      # a part comes in from -8 dB under the section's level
CC_STEP_S = 0.1


def sec(beat: float) -> float:
    return (beat - FIRST_BEAT) * SEC_PER_BEAT + LEAD_S


def read_line() -> list[tuple[float, float, int]]:
    """source notes -> [(beat, length in beats, pitch)]"""
    m = mido.MidiFile(SOURCE)
    tpb = m.ticks_per_beat
    tick, on, out = 0, {}, []
    for msg in mido.merge_tracks(m.tracks):
        tick += msg.time
        if msg.type == "note_on" and msg.velocity > 0:
            on[msg.note] = tick
        elif msg.type in ("note_on", "note_off") and msg.note in on:
            s = on.pop(msg.note)
            out.append((s / tpb, (tick - s) / tpb, msg.note))
    out.sort()
    assert len(out) == 68 and out[0][0] == FIRST_BEAT, (len(out), out[0])
    return out


def chord_at(beat: float) -> tuple[int, str]:
    i = max(k for k, (b, _) in enumerate(CHORDS) if b <= beat + 1e-9)
    return i, CHORDS[i][1]


def check_chords(line):
    for b, _, p in line:
        _, ch = chord_at(b)
        if p % 12 not in PITCH_CLASSES[ch] and (b, p) not in PASSING:
            raise ValueError(f"beat {b}: {p} is not in {ch}")


def curve(points, beat: float) -> float:
    return float(np.interp(beat, [b for b, _ in points], [v for _, v in points]))


def _length(line, k: int) -> float:
    return line[k][1]


def sfz_velocity(level_db: float) -> int:
    """SFZ's default velocity curve (amp_veltrack 100): gain = (velocity / 127) ** 2"""
    return int(np.clip(round(127 * 10 ** (level_db / 40)), 1, 127))


def harp_part(line, rng) -> list[tuple[float, float, int, int]]:
    """-> [(on s, off s, pitch, velocity)]"""
    notes = []
    for k, (b, _, p) in enumerate(line):
        i, _ = chord_at(b)
        change = CHORDS[i + 1][0] if i + 1 < len(CHORDS) else END_BEAT
        on = sec(b)
        off = min(sec(change) + HARP_RING_S[0], on + HARP_RING_S[1])
        if i == len(CHORDS) - 1:
            off = on + HARP_LAST_RING_S
        if (b, p) in PASSING:
            off = on + _length(line, k) * SEC_PER_BEAT + PASSING_RING_S
        first = k == 0 or chord_at(line[k - 1][0])[0] != i
        level = curve(HARP_LEVEL, b) + (HARP_BASS_DB if first else 0.0) + rng.normal(0.0, HARP_SPREAD_DB)
        notes.append([on, off, p, sfz_velocity(level)])
    # a string struck again stops just before
    for k, n in enumerate(notes):
        for m in notes[k + 1:]:
            if m[2] == n[2] and m[0] < n[1]:
                n[1] = max(n[0] + 0.05, m[0] - 0.02)
                break
    return [tuple(n) for n in notes]


def string_part(idx: int, entry: float) -> list[tuple[float, float, int]]:
    """-> [(on s, off s, pitch)]: the voicing's line, tied over repeated pitches"""
    spans = []
    for i, (b, ch) in enumerate(CHORDS):
        end = CHORDS[i + 1][0] if i + 1 < len(CHORDS) else END_BEAT
        if end <= entry:
            continue
        p = VOICING[ch][idx]
        start = max(b, entry)
        if spans and spans[-1][2] == p:
            spans[-1][1] = end
        else:
            spans.append([start, end, p])
    # a new pitch overlaps the old by 60 ms (no gap between chords)
    return [(sec(a), sec(e) + (0.06 if e < END_BEAT else 0.0), p) for a, e, p in spans]


def string_levels(entry: float) -> list[tuple[float, float]]:
    """[(s, dB re ff)] every CC_STEP_S from the entry to the end"""
    changes = [b for b, _ in CHORDS if b > entry]
    out = []
    for t in np.arange(sec(entry) - 0.2, sec(END_BEAT) + 1e-9, CC_STEP_S):
        b = (t - LEAD_S) / SEC_PER_BEAT + FIRST_BEAT
        L = curve(STRING_LEVEL, max(b, STRING_LEVEL[0][0]))
        for c in changes:                      # swell after each chord change
            d = b - c
            if 0 <= d < 3:
                L += SWELL_DB * (d if d < 1 else (3 - d) / 2)
        if b < entry + ENTRY_FADE_BEATS:       # the entry: from -8 dB under
            L -= 8.0 * (1 - max(0.0, b - entry) / ENTRY_FADE_BEATS)
        out.append((max(0.0, float(t)), L))
    return out


def write_job(path, name, events):
    """events: [(s, msg)] -> one-track 960 tpq 120 bpm job MIDI"""
    tr = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=500000, time=0),
                         mido.MetaMessage("track_name", name=name, time=0)])
    now = 0
    for t, msg in sorted(events, key=lambda e: (e[0], e[1].type == "note_on")):
        tick = int(round(t / SEC_PER_BEAT * TPQ))
        tr.append(msg.copy(time=tick - now))
        now = tick
    m = mido.MidiFile(ticks_per_beat=TPQ)
    m.tracks.append(tr)
    m.save(path)


def main():
    rng = np.random.default_rng(SEED)
    line = read_line()
    check_chords(line)
    (MIDI / "jobs").mkdir(parents=True, exist_ok=True)
    jobs, tracks = [], []

    harp = harp_part(line, rng)
    ev = [(0.0, mido.Message("control_change", control=1, value=127)),
          (0.0, mido.Message("control_change", control=11, value=127))]
    for on, off, p, v in harp:
        ev += [(on, mido.Message("note_on", note=p, velocity=v)), (off, mido.Message("note_off", note=p, velocity=0))]
    write_job(MIDI / "jobs" / "harp.mid", "harp", ev)
    jobs.append(dict(name="harp", engine="sfizz", sfz=HARP_SFZ, release=HARP_DAMP_S, stem="Harp",
                     midi="midi/jobs/harp.mid", end=round(max(n[1] for n in harp), 3), notes=len(harp)))
    tracks.append(("Harp", 46, ev))

    for idx, (name, preset, stem, prog) in enumerate(PARTS):
        notes = string_part(idx, ENTRY[name])
        pitch = int(np.median([p for _, _, p in notes]))
        ev, last = [], (None, None)
        for t, L in string_levels(ENTRY[name]):
            c1, c11 = sso.level_to_cc(preset, L, pitch)
            if c1 != last[0]:
                ev.append((t, mido.Message("control_change", control=1, value=c1)))
            if c11 != last[1]:
                ev.append((t, mido.Message("control_change", control=11, value=c11)))
            last = (c1, c11)
        for on, off, p in notes:
            ev += [(on, mido.Message("note_on", note=p, velocity=100)), (off, mido.Message("note_off", note=p, velocity=0))]
        write_job(MIDI / "jobs" / f"{name}.mid", name, ev)
        jobs.append(dict(name=name, engine="sso", preset=preset, stem=stem, midi=f"midi/jobs/{name}.mid",
                         end=round(max(n[1] for n in notes), 3), notes=len(notes)))
        tracks.append((stem.replace("_", " "), prog, ev))

    (MIDI / "jobs.json").write_text(json.dumps(dict(sec_per_beat=SEC_PER_BEAT, lead_s=LEAD_S,
                                                    first_beat=FIRST_BEAT, jobs=jobs), indent=1))
    # all parts in one file (GM programs), for listening or notation
    m = mido.MidiFile(ticks_per_beat=TPQ)
    m.tracks.append(mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=500000, time=0),
                                    mido.MetaMessage("time_signature", numerator=4, denominator=4, time=0)]))
    for ch, (title, prog, ev) in enumerate(tracks):
        tr = mido.MidiTrack([mido.MetaMessage("track_name", name=title, time=0),
                             mido.Message("program_change", channel=ch, program=prog, time=0)])
        now = 0
        for t, msg in sorted(ev, key=lambda e: (e[0], e[1].type == "note_on")):
            tick = int(round(t / SEC_PER_BEAT * TPQ))
            tr.append(msg.copy(channel=ch, time=tick - now))
            now = tick
        m.tracks.append(tr)
    m.save(MIDI / "arrangement.mid")
    for j in jobs:
        print(f"  {j['name']:5s} {j.get('preset', 'sfizz harp'):13s} {j['notes']:3d} notes, ends {j['end']:6.2f} s")
    print("chords:", " ".join(f"{ch}@{sec(b):.2f}s" for b, ch in CHORDS))


if __name__ == "__main__":
    main()
