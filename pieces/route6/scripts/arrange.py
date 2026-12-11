#!/usr/bin/env python3
"""
arrange.py -- orchestrate the piano reduction (n1133.mid) of Pokemon B/W
"Route 6" for orchestra.  First draft, made to be adjusted.

Form: pickup + 19 bars, played twice (pass 1 lighter, woodwind-led; pass 2
fuller, strings and brass), then a final A-flat chord.

Sections of the source (bars):
  A   0-4   theme in quarter-note chords (A-flat major)
  B   5-9   theme in octaves / sixths over bass + off-beat chords
  R   10    16th-note run (D-flat -> G7)
  C1  11-12 C major, marcato chords
  C2  13-14 melody over 16th-note arpeggios and a chromatic bass
  C3  15-18 A minor -> G, off-beat accompaniment
  T   19    A-flat -> E-flat7, back to the top

Writes
  midi/arrangement.mid   one track per instrument + articulation, musical
                         time, tempo map (for a DAW / BBC SO by hand)
  midi/arrangement_gm.mid  the same on 16 GM channels (soundfont renders)
  cache/arrangement.json   notes with absolute seconds, for render_bbc.py
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import mido

import voices

ROOT = Path(__file__).resolve().parents[1]
LEAD = 4.0          # one lead-in bar so the pickup has a bar of its own
LOOP = 76.0         # beats per pass (19 bars)
TEMPO = 126.0
END_BEAT = LEAD + 2 * LOOP          # final chord
END_LEN = 6.0
RIT = (LEAD + 2 * LOOP - 4, 104.0)  # ritardando through the last bar of pass 2
END_TEMPO = 96.0

SECTIONS = {"A": (0, 4), "B": (5, 9), "R": (10, 10), "C1": (11, 12), "C2": (13, 14), "C3": (15, 18), "T": (19, 19)}

# track name -> (BBC preset, GM program, GM channel, sounding range)
TRACKS = {
    "Flute":             ("bbc_flute", 73, 0, (60, 96)),
    "Flute stacc":       ("bbc_flute_stacc", 73, 0, (60, 96)),
    "Oboe":              ("bbc_oboe", 68, 1, (58, 91)),
    "Clarinet":          ("bbc_clarinet", 71, 2, (50, 89)),
    "Clarinet stacc":    ("bbc_clarinet_stacc", 71, 2, (50, 89)),
    "Bassoon":           ("bbc_bassoon", 70, 3, (34, 75)),
    "Bassoon stacc":     ("bbc_bassoon_stacc", 70, 3, (34, 75)),
    "Horns":             ("bbc_horn", 60, 4, (41, 77)),
    "Horns stacc":       ("bbc_horn_stacc", 60, 4, (41, 77)),
    "Trumpets":          ("bbc_trumpet", 56, 5, (54, 82)),
    "Trumpets stacc":    ("bbc_trumpet_stacc", 56, 5, (54, 82)),
    "Trombones":         ("bbc_trombone", 57, 6, (40, 72)),
    "Trombones stacc":   ("bbc_trombone_stacc", 57, 6, (40, 72)),
    "Tuba":              ("bbc_tuba", 58, 7, (28, 58)),
    "Tuba stacc":        ("bbc_tuba_stacc", 58, 7, (28, 58)),
    "Timpani":           ("bbc_timpani", 47, 8, (36, 62)),
    "Percussion":        ("bbc_perc", 0, 9, (0, 127)),
    "Glockenspiel":      ("bbc_glock", 9, 10, (77, 108)),
    "Harp":              ("bbc_harp", 46, 11, (24, 103)),
    "Violins I":         ("bbc_violin1", 48, 12, (55, 100)),
    "Violins I spicc":   ("bbc_violin1_stacc", 48, 12, (55, 100)),
    "Violins II":        ("bbc_violin2", 48, 12, (55, 96)),
    "Violins II spicc":  ("bbc_violin2_stacc", 48, 12, (55, 96)),
    "Violins II pizz":   ("bbc_violin2_pizz", 45, 14, (55, 96)),
    "Violas":            ("bbc_viola", 48, 13, (48, 88)),
    "Violas spicc":      ("bbc_viola_stacc", 48, 13, (48, 88)),
    "Violas pizz":       ("bbc_viola_pizz", 45, 14, (48, 88)),
    "Celli":             ("bbc_cello", 48, 13, (36, 76)),
    "Celli spicc":       ("bbc_cello_stacc", 48, 13, (36, 76)),
    "Celli pizz":        ("bbc_cello_pizz", 45, 15, (36, 76)),
    "Basses":            ("bbc_bass", 48, 13, (28, 60)),
    "Basses pizz":       ("bbc_bass_pizz", 45, 15, (28, 60)),
}
# BBC SO Discover untuned percussion keys (probed, see probe_perc2.py)
BD, SN, CRASH, SUS, SWELL, TRI = 48, 52, 60, 71, 53, 64
GM_DRUM = {BD: 36, SN: 38, CRASH: 49, SUS: 51, SWELL: 57, TRI: 81}
TIMP_KEY_OFFSET = 12   # BBC Discover timpani sound an octave below the key

# dynamics (CC1 for longs, velocity for shorts) per (section, pass)
DYN = {("A", 0): 62, ("B", 0): 70, ("R", 0): 74, ("C1", 0): 84, ("C2", 0): 76, ("C3", 0): 68, ("T", 0): (68, 96),
       ("A", 1): 86, ("B", 1): 92, ("R", 1): 96, ("C1", 1): 106, ("C2", 1): 98, ("C3", 1): 88, ("T", 1): (88, 112)}

NOTES = voices.load()
OUT: dict[str, list[dict]] = {t: [] for t in TRACKS}
rng = random.Random(6)


def section_of(beat: float) -> str:
    bar = int(beat // 4) + 1 if beat >= 0 else 0
    for k, (a, b) in SECTIONS.items():
        if a <= bar <= b:
            return k
    raise ValueError(beat)


def take(role: str | tuple, sec: str, pas: int) -> list[dict]:
    roles = (role,) if isinstance(role, str) else role
    return [dict(n, s=n["s"] + LEAD + LOOP * pas) for n in NOTES
            if n["role"] in roles and section_of(n["s"]) == sec]


def dyn_at(sec: str, pas: int, s_abs: float) -> float:
    d = DYN[(sec, pas)]
    if isinstance(d, tuple):
        a, b = SECTIONS[sec]
        t0 = LEAD + LOOP * pas + 4 * (a - 1)
        x = min(1.0, max(0.0, (s_abs - t0) / (4 * (b - a + 1))))
        return d[0] + (d[1] - d[0]) * x
    return d


def fit(p: int, lo: int, hi: int) -> int:
    while p < lo:
        p += 12
    while p > hi:
        p -= 12
    return p


def add(track: str, notes: list[dict], sec: str, pas: int, tr: int = 0, dyn: float = 0.0,
        pick: str | None = None, dur: float | None = None) -> None:
    """pick: 'top' / 'bottom' of each onset group; dur: fixed length (beats)"""
    lo, hi = TRACKS[track][3]
    if pick:
        by = {}
        for n in notes:
            by.setdefault(n["s"], []).append(n)
        notes = [max(g, key=lambda n: n["p"]) if pick == "top" else min(g, key=lambda n: n["p"]) for g in by.values()]
    for n in notes:
        d = dyn_at(sec, pas, n["s"]) + dyn
        OUT[track].append(dict(s=n["s"], d=dur if dur else n["d"], p=fit(n["p"] + tr, lo, hi),
                               dyn=max(1, min(127, round(d)))))


def bass_lines(sec: str, pas: int):
    """celli = upper note of each bass onset, basses = an octave below it"""
    by = {}
    for n in take("bass", sec, pas):
        by.setdefault(n["s"], []).append(n)
    vc, cb = [], []
    for s, g in sorted(by.items()):
        hi_ = max(g, key=lambda n: n["p"])
        lo_ = min(g, key=lambda n: n["p"])
        vc.append(dict(hi_))
        cb.append(dict(lo_) if lo_ is not hi_ else dict(hi_, p=hi_["p"] - 12))
    return vc, cb


def perc(key: int, beat: float, vel: int, dur: float = 0.5) -> None:
    OUT["Percussion"].append(dict(s=beat, d=dur, p=key, dyn=vel))


def timp(pitch: int, beat: float, vel: int, dur: float = 0.5) -> None:
    OUT["Timpani"].append(dict(s=beat, d=dur, p=pitch, dyn=vel))


def timp_roll(pitch: int, b0: float, b1: float, v0: int, v1: int, step: float = 0.125) -> None:
    k, n = 0, int(round((b1 - b0) / step))
    for k in range(n):
        timp(pitch, b0 + k * step, round(v0 + (v1 - v0) * k / max(1, n - 1)), step)


def bar(pas: int, b: int, beat: float = 0.0) -> float:
    return LEAD + LOOP * pas + 4 * (b - 1) + beat


# --------------------------------------------------------------------------
for P in (0, 1):
    # ---------------- A: theme in quarter-note chords ----------------
    s = "A"
    mel, mel2 = take("mel", s, P), take("mel2", s, P)
    vc, cb = bass_lines(s, P)
    if P == 0:
        add("Oboe", mel, s, P)
        add("Clarinet", mel2, s, P, dyn=-4)
        add("Harp", mel2, s, P, dyn=-10)
        add("Celli pizz", vc, s, P)
        add("Basses pizz", cb, s, P)
    else:
        add("Violins I", mel, s, P)
        add("Flute", mel, s, P, tr=12, dyn=-6)
        add("Violins II", mel2, s, P, dyn=-4)
        add("Clarinet", mel2, s, P, dyn=-8)
        add("Horns", mel2, s, P, tr=-12, dyn=-16)
        add("Glockenspiel", [n for n in mel if n["d"] >= 1], s, P, tr=24, dyn=-20)
        add("Celli pizz", vc, s, P)
        add("Basses pizz", cb, s, P)
        add("Bassoon stacc", vc, s, P, dyn=-14)
        perc(CRASH, bar(P, 1), 70, 2)
        timp(44, bar(P, 1), 80)
    # ---------------- B: theme in octaves over off-beat chords ----------------
    s = "B"
    mel, mel2, inner = take("mel", s, P), take("mel2", s, P), take("inner", s, P)
    vc, cb = bass_lines(s, P)
    if P == 0:
        add("Flute", mel, s, P)
        add("Oboe", mel2, s, P, dyn=-10)
        add("Violins II pizz", inner, s, P, pick="top", dyn=-6)
        add("Violas pizz", inner, s, P, pick="bottom", dyn=-6)
        add("Celli pizz", vc, s, P)
        add("Basses pizz", cb, s, P)
    else:
        add("Violins I", mel, s, P)
        add("Flute", mel, s, P, dyn=-6)
        add("Violins II", mel2, s, P, dyn=-6)
        add("Oboe", mel2, s, P, dyn=-10)
        add("Violas spicc", inner, s, P, dyn=-10)
        add("Clarinet stacc", inner, s, P, pick="top", dyn=-18)
        add("Glockenspiel", [n for n in mel if n["d"] >= 1], s, P, tr=12, dyn=-22)
        add("Celli spicc", vc, s, P, dyn=-8)
        add("Basses pizz", cb, s, P)
        add("Bassoon stacc", vc, s, P, dyn=-14)
        add("Horns", [n for n in mel2 if n["d"] >= 2], s, P, tr=-12, dyn=-18)
        perc(SUS, bar(P, 5), 55, 2)
        timp(49, bar(P, 5), 70)
        timp(49, bar(P, 7), 66)
    # ---------------- R: the 16th-note run ----------------
    s = "R"
    mel, inner = take("mel", s, P), take("inner", s, P)
    vc, cb = bass_lines(s, P)
    add("Flute", mel, s, P, dyn=-2 if P == 0 else -6)
    add("Harp", mel, s, P, dyn=-4)
    add("Violins II pizz" if P == 0 else "Violins II spicc", inner, s, P, pick="top", dyn=-8)
    add("Violas pizz" if P == 0 else "Violas spicc", inner, s, P, pick="bottom", dyn=-8)
    add("Celli pizz", vc, s, P)
    add("Basses pizz", cb, s, P)
    if P == 1:
        add("Violins I", mel, s, P, dyn=-4)
        add("Glockenspiel", mel, s, P, tr=12, dyn=-24)
        add("Bassoon stacc", vc, s, P, dyn=-14)
    perc(SWELL, bar(P, 10, 2.5), 40 if P == 0 else 60, 1.5)
    # ---------------- C1: C major, marcato chords ----------------
    s = "C1"
    mel, mel2, inner = take("mel", s, P), take("mel2", s, P), take("inner", s, P)
    vc, cb = bass_lines(s, P)
    add("Violins I spicc", mel, s, P)
    add("Violins II spicc", mel2, s, P, dyn=-4)
    add("Violas spicc", mel2, s, P, tr=-12, dyn=-6)
    add("Horns stacc", mel + mel2, s, P, dyn=-8)
    add("Celli spicc", vc, s, P)
    add("Basses pizz", cb, s, P)
    add("Bassoon stacc", vc, s, P, dyn=-8)
    timp(48, bar(P, 11), 84 if P else 72)
    timp(48, bar(P, 11, 0.5), 74 if P else 62)
    timp(40, bar(P, 11, 2), 78 if P else 66)
    timp(43, bar(P, 12, 2), 78 if P else 66)
    timp(43, bar(P, 12, 3), 82 if P else 70)
    if P == 1:
        add("Trumpets stacc", mel, s, P, dyn=-10)
        add("Trombones stacc", mel2, s, P, tr=-12, dyn=-12)
        add("Tuba stacc", cb, s, P, dyn=-12)
        perc(CRASH, bar(P, 11), 80, 2)
        perc(BD, bar(P, 11), 70)
        for n in mel:
            perc(SN, n["s"], 52 if abs(n["s"] % 1) < 1e-6 else 40, 0.25)
    # ---------------- C2: melody over 16th-note arpeggios ----------------
    s = "C2"
    mel, mel2, inner = take("mel", s, P), take("mel2", s, P), take("inner", s, P)
    vc, cb = bass_lines(s, P)
    add("Violins I", mel, s, P)
    add("Violins II", mel2, s, P, dyn=-6)
    add("Harp", inner, s, P, dyn=-2)
    add("Clarinet stacc", inner, s, P, dyn=-14 if P else -10)
    add("Celli", vc, s, P, dyn=-4)
    add("Basses", cb, s, P, dyn=-6)
    if P == 1:
        add("Flute", mel, s, P, dyn=-8)
        add("Horns", mel2, s, P, dyn=-14)
        add("Bassoon", vc, s, P, dyn=-14)
        add("Violas spicc", inner, s, P, dyn=-18)
        perc(SUS, bar(P, 13), 50, 2)
    # ---------------- C3: A minor, off-beat accompaniment ----------------
    s = "C3"
    mel, mel2, inner = take("mel", s, P), take("mel2", s, P), take("inner", s, P)
    vc, cb = bass_lines(s, P)
    if P == 0:
        add("Oboe", mel, s, P)
        add("Clarinet", mel2, s, P, dyn=-4)
        add("Violins II pizz", inner, s, P, pick="top", dyn=-6)
        add("Violas pizz", inner, s, P, pick="bottom", dyn=-6)
    else:
        add("Violins I", mel, s, P)
        add("Oboe", mel, s, P, dyn=-8)
        add("Violins II", mel2, s, P, dyn=-6)
        add("Clarinet", mel2, s, P, dyn=-10)
        add("Violas spicc", inner, s, P, dyn=-10)
        add("Harp", inner, s, P, pick="top", dyn=-12)
        add("Bassoon stacc", vc, s, P, dyn=-14)
    add("Celli pizz", vc, s, P)
    add("Basses pizz", cb, s, P)
    # ---------------- T: A-flat -> E-flat7 ----------------
    s = "T"
    mel, mel2, inner = take("mel", s, P), take("mel2", s, P), take("inner", s, P)
    vc, cb = bass_lines(s, P)
    if P == 0:   # leave room for the pickup into pass 2
        mel = [dict(n, d=min(n["d"], bar(0, 19, 3.5) - n["s"])) for n in mel]
    add("Horns", mel + mel2, s, P, dyn=-6)
    add("Clarinet", mel2, s, P, dyn=-6)
    add("Oboe", mel, s, P, dyn=-4)
    add("Violas", inner, s, P, dyn=-8)
    add("Celli", vc, s, P)
    add("Basses", cb, s, P)
    if P == 1:
        add("Violins I", mel, s, P)
        add("Violins II", mel2, s, P)
        add("Trumpets", mel, s, P, dyn=-8)
        add("Trombones", mel2, s, P, tr=-12, dyn=-8)
        add("Tuba", cb, s, P, dyn=-8)
        add("Bassoon", vc, s, P, dyn=-8)
    timp(44, bar(P, 19), 70 if P == 0 else 84)
    timp_roll(39, bar(P, 19, 3), bar(P, 19, 4), 50, 90 if P else 72)
    perc(SWELL, bar(P, 19, 2.6), 60 if P == 0 else 80, 1.4)

# ---------------- ending: A-flat major ----------------
E = END_BEAT
chord = {
    "Flute": [80, 84], "Oboe": [75, 72], "Clarinet": [68, 72], "Bassoon": [44, 56],
    "Horns": [56, 60, 63, 68], "Trumpets": [68, 72], "Trombones": [51, 56], "Tuba": [32],
    "Violins I": [75, 80], "Violins II": [68, 72], "Violas": [60, 63], "Celli": [44, 51], "Basses": [32],
}
for t, ps in chord.items():
    for p in ps:
        OUT[t].append(dict(s=E, d=END_LEN, p=p, dyn=110))
for i, p in enumerate([44, 48, 51, 56, 60, 63, 68, 72, 75, 80, 84, 87, 92]):
    OUT["Harp"].append(dict(s=E + i * 0.0625, d=END_LEN, p=p, dyn=90))
for p in (92, 96, 99):
    OUT["Glockenspiel"].append(dict(s=E, d=2, p=p, dyn=80))
perc(CRASH, E, 96, 4)
perc(BD, E, 90, 2)
timp_roll(44, E, E + END_LEN - 1, 100, 60)
timp(44, E + END_LEN - 1, 70)


# --------------------------------------------------------------------------
# time map and output
# --------------------------------------------------------------------------
def bpm_at(b: float) -> float:
    r0, r1 = RIT
    if b < r0:
        return TEMPO
    if b < END_BEAT:
        return TEMPO + (r1 - TEMPO) * (b - r0) / (END_BEAT - r0)
    return END_TEMPO


def tempo_points():
    pts = [(0.0, TEMPO)]
    b = RIT[0]
    while b < END_BEAT:
        pts.append((b, bpm_at(b)))
        b += 0.25
    pts.append((END_BEAT, END_TEMPO))
    return pts


def seconds(beat: float) -> float:
    t, prev = 0.0, tempo_points()
    for (b0, bpm), (b1, _) in zip(prev, prev[1:] + [(1e9, None)]):
        if beat <= b0:
            break
        t += (min(beat, b1) - b0) * 60.0 / bpm
    return t


TPQ = 480


def write_daw_midi(path: Path) -> None:
    mf = mido.MidiFile(ticks_per_beat=TPQ, type=1)
    t0 = mido.MidiTrack()
    t0.append(mido.MetaMessage("track_name", name="Route 6 (B/W) orchestra draft", time=0))
    t0.append(mido.MetaMessage("time_signature", numerator=4, denominator=4, time=0))
    now = 0
    for b, bpm in tempo_points():
        tk = round(b * TPQ)
        t0.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=tk - now))
        now = tk
    mf.tracks.append(t0)
    for ch_i, (name, (preset, prog, ch, _)) in enumerate(TRACKS.items()):
        notes = OUT[name]
        if not notes:
            continue
        tr = mido.MidiTrack()
        tr.append(mido.MetaMessage("track_name", name=name, time=0))
        chn = 9 if name == "Percussion" else ch_i % 16 if ch_i % 16 != 9 else 15
        ev = [(0, 0, mido.Message("program_change", channel=chn, program=prog))]
        long_ = not any(x in preset for x in ("stacc", "pizz", "perc", "timp", "glock", "harp"))
        last = None
        for n in sorted(notes, key=lambda n: n["s"]):
            tk = round(n["s"] * TPQ)
            p = n["p"] + (TIMP_KEY_OFFSET if name == "Timpani" else 0)
            if long_ and n["dyn"] != last:
                ev.append((tk, 1, mido.Message("control_change", channel=chn, control=1, value=n["dyn"])))
                last = n["dyn"]
            ev.append((tk, 3, mido.Message("note_on", channel=chn, note=p, velocity=n["dyn"])))
            ev.append((round((n["s"] + n["d"]) * TPQ) - 1, 2, mido.Message("note_off", channel=chn, note=p, velocity=0)))
        now = 0
        for tk, _, m in sorted(ev, key=lambda e: (e[0], e[1])):
            tr.append(m.copy(time=tk - now))
            now = tk
        mf.tracks.append(tr)
    mf.save(path)


def write_gm_midi(path: Path) -> None:
    """16 channels; GM drum keys; dynamics as velocity + CC11"""
    PAN = {0: 54, 1: 74, 2: 50, 3: 78, 4: 40, 5: 80, 6: 92, 7: 100, 8: 60, 9: 64, 10: 70, 11: 30, 12: 44, 13: 84, 14: 56, 15: 88}
    VOL = {0: 92, 1: 90, 2: 88, 3: 80, 4: 82, 5: 78, 6: 76, 7: 76, 8: 86, 9: 84, 10: 62, 11: 92, 12: 100, 13: 96, 14: 104, 15: 108}
    mf = mido.MidiFile(ticks_per_beat=TPQ, type=1)
    mf.tracks.append(mido.MidiFile(ROOT / "midi" / "arrangement.mid").tracks[0])
    chans: dict[int, list] = {}
    for name, (preset, prog, ch, _) in TRACKS.items():
        for n in OUT[name]:
            p = GM_DRUM.get(n["p"], n["p"]) if name == "Percussion" else n["p"]
            chans.setdefault(ch, []).append((n, p, prog))
    for ch, items in sorted(chans.items()):
        tr = mido.MidiTrack()
        ev = [(0, 0, mido.Message("program_change", channel=ch, program=items[0][2])),
              (0, 0, mido.Message("control_change", channel=ch, control=7, value=VOL[ch])),
              (0, 0, mido.Message("control_change", channel=ch, control=10, value=PAN[ch])),
              (0, 0, mido.Message("control_change", channel=ch, control=91, value=50))]
        for n, p, _ in items:
            a, b = round(n["s"] * TPQ), round((n["s"] + n["d"]) * TPQ) - 1
            v = max(1, min(127, round(28 + n["dyn"] * 0.78)))
            ev.append((a, 3, mido.Message("note_on", channel=ch, note=p, velocity=v)))
            ev.append((b, 2, mido.Message("note_off", channel=ch, note=p, velocity=0)))
        now = 0
        for tk, _, m in sorted(ev, key=lambda e: (e[0], e[1])):
            tr.append(m.copy(time=tk - now))
            now = tk
        mf.tracks.append(tr)
    mf.save(path)


def write_jobs(path: Path) -> None:
    jobs = {}
    for name, (preset, prog, ch, _) in TRACKS.items():
        if not OUT[name]:
            continue
        ns = []
        jit = {}
        for n in OUT[name]:
            j = jit.setdefault(n["s"], rng.uniform(-0.006, 0.006))
            p = n["p"] + (TIMP_KEY_OFFSET if name == "Timpani" else 0)
            ns.append(dict(on=max(0.0, seconds(n["s"]) + j), off=seconds(n["s"] + n["d"]) + j, p=p, dyn=n["dyn"]))
        jobs[name] = dict(preset=preset, notes=sorted(ns, key=lambda n: n["on"]))
    path.write_text(json.dumps(dict(end_s=seconds(END_BEAT + END_LEN), jobs=jobs), indent=0))


if __name__ == "__main__":
    (ROOT / "midi").mkdir(exist_ok=True)
    (ROOT / "cache").mkdir(exist_ok=True)
    write_daw_midi(ROOT / "midi" / "arrangement.mid")
    write_gm_midi(ROOT / "midi" / "arrangement_gm.mid")
    write_jobs(ROOT / "cache" / "arrangement.json")
    used = {k: len(v) for k, v in OUT.items() if v}
    print(f"{len(used)} tracks, {sum(used.values())} notes, {seconds(END_BEAT + END_LEN):.1f} s")
    for k, v in used.items():
        ps = [n["p"] for n in OUT[k]]
        print(f"  {k:18s} {v:4d} notes  range {min(ps)}-{max(ps)}")
