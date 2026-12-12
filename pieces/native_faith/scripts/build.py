#!/usr/bin/env python3
"""
build.py -- the parts of the mockup, from the fan MIDI of ZUN's "Native Faith"
(東方風神録 ~ Mountain of Faith, 2007).

source/original.mid (local, not published) is a GS-format MIDI: 96 tpq,
363634 us per quarter (165.0 bpm), 4/4 with one 2/4 bar (83), 116 bars, bar 1
empty (channel setup).  Channels:

  0  piano, right hand: the melody in octaves / thirds, 16th-note broken chords
  1  piano, left hand
  2  strings (GS 48): held chords, the melody in thirds, countermelodies
  3  bass (GS 32, "base")
  4  (no program) a second piano layer: the melody an octave lower, arpeggios
  5  (no program) 16th-note arpeggios in bars 60-65 only
  7  square lead (GS 80): the top line of the intro chords, bars 2-3
  9  drums (GS map)

Every note is kept as written (onset, length, pitch, velocity); what changes per
part is what plays it (PARTS) and a few fixes (below).  Two things follow the game's
BGM rather than the MIDI (research: docs/original.md):

  tempo  164 bpm, not 165: the game's loop is 167.561 s, 458.0 beats at 164 bpm,
         which is exactly bars 2-116 of the MIDI (bar 83 is 2/4)
  form   as on the official soundtrack (6:00): the intro, the loop twice, then a
         fade of about 20 s.  The game loops from the end of bar 116 back to bar 2's
         chords (its loop point, 4.995 s in, is bar 5 of the second time round), so
         the parts play bars 2-116 twice and bars 2- a third time, faded out from bar 5

Writes midi/jobs/<job>.mid (one track, 960 tpq, 120 bpm, so 1 beat = 0.5 s),
midi/jobs.json (jobs, engines, bar times) and midi/arrangement.mid (all parts,
GM programs, for listening).  midi/ is not published (it holds the notes of a
copyrighted piece).
"""
from __future__ import annotations

import json
from collections import defaultdict

import mido
import numpy as np

from _paths import ROOT  # also puts dtm/ on sys.path

import sso

SOURCE = ROOT / "source" / "original.mid"
MIDI = ROOT / "midi"
TPQ = 960
SEC_PER_BEAT = 0.5           # job MIDIs: 120 bpm
TEMPO_BPM = 164.0            # the game's BGM (the MIDI: 363634 us = 165.0 bpm)
LOOP_TICKS = (384, 44352)    # bars 2-116 in source ticks (458 beats)
PASSES = 3                   # the third is faded out
FADE_BAR = 5                 # ... from its bar 5 (the end of the second loop)
FADE_S = 20.0
LEAD_S = 0.605               # the game's loop point is 4.995 s in = LEAD_S + bars 2-4

SF2 = "libraries/GeneralUser_GS/GeneralUser-GS.sf2"          # REPO-relative
GS_SFZ = "libraries/GeneralUser_GS/sfz/GeneralUser-GS_sf2"

DRUM_SFZ = "pieces/native_faith/_kit.nosync/drums.sfz"     # REPO-relative, made by drumkit.py
# drum stems: GS note -> stem
DRUM_STEMS = {
    "kick": {35, 36},
    "snare": {37, 38, 39, 40},
    "hats": {42, 44, 46},
    "toms": {41, 43, 45, 47, 48, 50},
    "cymbals": {49, 51, 52, 53, 55, 57, 59},
}

# part -> what plays it.  engine:
#   sf2     a SoundFont preset (bank, prog) through FluidSynth, the reference player
#           for GeneralUser GS (all SF2 generators and modulators; reverb and chorus off)
#   sfizz   an SFZ (REPO-relative or absolute); "remap" moves notes (drums)
#   plugin  a VST2/VST3 instrument through DawDreamer (dtm/plugin.py)
#   sso     Spitfire Symphony Orchestra Discover; the source velocity becomes
#           the section's level (CC1 / CC11, sso.level_to_cc)
#   synth   scripts/synth.py
# prog: the GM program for midi/arrangement.mid (and the SF2 preset when engine is sf2)
# What the original uses (fan identification of ZUN's sounds, docs/original.md): a hard,
# bright concert grand (Edirol Super Quartet "St.Concert"), ROM strings with a quick
# attack (Roland SD-90 "St.Strings"), an octave-doubled saw lead (SD-90 "Oct.JP Saw"),
# a marimba (SD-90 "St.Marimba"), an electric bass (Super Quartet "Jazz Bass" + "Rock
# Bass") and a processed acoustic kit (Steinberg LM-4 Mark II "Gator Kit").
# The piano: Salamander Grand Piano V3 (a Yamaha C5, 16 velocity layers; dtm/salamander.py
# moves each sample's hammer strike to 2 ms after the note-on), chosen by measurement over
# Iowa Piano (v1) and BBC SO Discover's piano (docs/sounds.md): the brightest with no EQ, the
# accents (velocity 100 / 127) on different layers, real damping, the lowest noise.  Its
# brightness varies from key to key; PIANO_KEY_EQ evens that out: those keys are rendered as
# jobs of their own and get a bell at 3.2 kHz (gain dB) in the mix, which is exact since
# sfizz's voices add linearly
PIANO = dict(engine="sfizz", sfz="libraries/Salamander/SalamanderGrandPiano-aligned.sfz", prog=0, keyfix=True)
# v6: with Keyzone Classic (Bitsonic's free grand) layered at the same loudness: each piano part also
# has a job "<part>+kz" of all its notes, which mix.py moves to Salamander's strikes and sums in.
# Chosen by ear (2026-12-13) from v5's Salamander, GS Grand, GS Bright, Keyzone, Salamander + GS
# Bright, a harder Salamander, and Salamander + Keyzone at three balances (docs/sounds.md).  None: off
PIANO_LAYER = "/Library/Audio/Plug-Ins/VST/Keyzone Classic.vst"
# -(brightness at 2-5 kHz re 200-1000 Hz re the 7-key running median), over the layers the
# part uses (velocity 125 / 100 / 108 / 116), 2 dB steps, keys off by more than 3 dB
PIANO_KEY_EQ = {40: -6, 41: 4, 45: -4, 46: -4, 49: -4, 53: -4, 58: -4, 60: 4, 61: 6, 68: 4, 69: 4, 70: 4,
                77: 6, 78: 6, 79: 8, 84: -8, 85: -8}
STRINGS_RELEASE_TC = None    # v2-v4: -1800 (see the strings, below); v5: the preset's own release
PARTS = {
    "piano_rh": dict(channels=[0], **PIANO),
    "piano_lh": dict(channels=[1], **PIANO),
    "piano_2": dict(channels=[4], **PIANO),          # its sound in the original is not known: piano
    "marimba": dict(channels=[5], engine="sfizz", sfz="libraries/VSCO2CE/Marimba.sfz", prog=12),
    "strings": dict(channels=[2], engine="sf2", bank=0, prog=48,        # ROM strings, as the original's
                    **({"release_tc": STRINGS_RELEASE_TC} if STRINGS_RELEASE_TC else {})),
    "bass": dict(channels=[3], engine="sf2", bank=0, prog=33),          # fingered ...
    "bass_pick": dict(channels=[3], engine="sf2", bank=0, prog=34),     # ... with a picked bass under it
    "lead": dict(channels=[7], engine="synth", prog=81, wave="saw", voices=3, detune_cents=14.0,
                 octave_db=-4.0, cutoff=6000.0, attack=0.006, decay=0.4, sustain=0.8, release=0.25,
                 vib_cents=8.0, vib_delay=0.3),
    # GeneralUser GS drum sounds as one-shots with a real hi-hat choke (drumkit.py)
    **{f"dr_{s}": dict(channels=[9], notes=n, engine="sfizz", sfz=DRUM_SFZ, prog=0, drums=True)
       for s, n in DRUM_STEMS.items()},
}

# the strings: GS strings alone (STRINGS = "gs", v3), ROM strings like the original's (SD-90
# "St.Strings"); mix.py gives them a chorus and a little air, as the SD-90's effects would.
# v1 and v2 had Spitfire Symphony Orchestra Discover sections over them ("both"; "sso" for
# SSO alone): with a real bow and the hall in their samples, the held chords sounded like an
# orchestra library, not like ZUN.  GS alone, GS with the chorus, and v2 were compared in the
# mix (bars 7-20) and the GS strings with the chorus chosen by ear (2026-12-11).
# For "both" / "sso": each chord of channel 2, top down, goes to violins I, violins II, then
# violas; a note under a section's floor goes down a section.  SSO plays only the notes of
# SSO_MIN_BEATS or longer: its long patch reaches its level after a short note has ended (a
# 91 ms note peaks at 147 ms) and the hall in its samples rings on (-20 dB 0.73 s after the
# note-off; the spiccato 0.34-0.44 s), which blurred the 16th and 32nd runs (bars 12-26,
# 36-50, 85-115).
# v2-v4 shortened the GS strings' release (to -20 dB 0.21 s after a 16th) by STRINGS_RELEASE_TC
# timecents (SF2 NRPN 120 / generator 38, releaseVolEnv).  In v4's hall that made the runs sound
# cut off from the room ("floating"); v5 keeps the preset's own release, with more hall (mix.py),
# compared with v4 and with more hall alone and chosen by ear (2026-12-12)
STRINGS = "gs"
SSO_MIN_BEATS = 1.0
STRING_SECTIONS = [("str_vn1", "sso_violins", 40, 62), ("str_vn2", "sso_violins", 40, 58),
                   ("str_va", "sso_violas", 41, 55), ("str_vc", "sso_celli", 42, 36)]   # name, preset, prog, floor
SYNTH_KEYS = ("wave", "voices", "detune_cents", "octave_db", "cutoff", "attack", "decay", "sustain", "release",
              "vib_cents", "vib_hz", "vib_delay")

# fixes
BASS_LOWEST = 28             # E1: lower notes are dropped -- D0 / C#0 (MIDI 14 / 13, 17-18 Hz) under
                             # D2 / A1, a sub-octave doubling or a transcription error
SAME_PITCH_GAP_S = 0.005     # a note struck again while it is held: the old one ends this much before
MIN_LEN_S = 0.02
CC_STEP_S = 0.05             # sso: level curve resolution


def read_source():
    """-> notes per channel [(on s, off s, pitch, velocity)] over the whole form,
    CC11 per channel [(s, value)], bar start times of the first time round (bar 1 ..),
    the start of each time round (s), the fade (start s, end s)"""
    mid = mido.MidiFile(SOURCE)
    tpq = mid.ticks_per_beat
    spt = 60.0 / TEMPO_BPM / tpq
    a, b = LOOP_TICKS
    period = b - a
    sec = lambda tick, k=0: LEAD_S + (tick - a + k * period) * spt
    meters, raw, cc = [], defaultdict(list), defaultdict(list)
    seq = 0                                     # file order of the note-ons: kept for notes struck together
    for tr in mid.tracks:                       # (the last of a pair of hi-hats is the one that sounds)
        tick, on = 0, {}
        for msg in tr:
            tick += msg.time
            if msg.type == "time_signature":
                meters.append((tick, msg.numerator, msg.denominator))
            elif msg.type == "note_on" and msg.velocity > 0:
                on[(msg.channel, msg.note)] = (tick, msg.velocity, seq)
                seq += 1
            elif msg.type in ("note_on", "note_off") and (msg.channel, msg.note) in on:
                s0, v, q = on.pop((msg.channel, msg.note))
                raw[msg.channel].append((s0, tick, msg.note, v, q))
            elif msg.type == "control_change" and msg.control == 11:
                cc[msg.channel].append((max(tick, a), msg.value))
    meters = sorted(set(meters))
    bar_ticks, tick, k = [], 0, 0
    while tick <= b:
        while k + 1 < len(meters) and meters[k + 1][0] <= tick:
            k += 1
        bar_ticks.append(tick)
        _, num, den = meters[k]
        tick += num * tpq * 4 // den
    fade0 = sec(bar_ticks[FADE_BAR - 1], PASSES - 1)
    fade = (fade0, fade0 + FADE_S)
    notes, cc11 = defaultdict(list), defaultdict(list)
    for ch, ns in raw.items():
        assert all(a <= s0 and e <= b for s0, e, _, _, _ in ns), ch
        ns = sorted(ns, key=lambda n: (n[0], n[4]))
        for k in range(PASSES):
            notes[ch] += [(sec(s0, k), sec(e, k), p, v) for s0, e, p, v, _ in ns if sec(s0, k) < fade[1]]
    for ch, evs in cc.items():
        for k in range(PASSES):
            cc11[ch] += [(sec(t, k), v) for t, v in evs]
        cc11[ch].sort()
    bars = [sec(t) for t in bar_ticks]
    passes = [sec(a, k) for k in range(PASSES)]
    return notes, cc11, bars, passes, fade


def fix_bass(notes):
    return [n for n in notes if n[2] >= BASS_LOWEST]


def fix_overlaps(notes):
    """one pitch sounds once at a time: a held note ends just before it is struck again;
    exact duplicates (same onset and pitch) keep the louder one"""
    notes = sorted(notes)
    keep = {}
    for n in notes:
        key = (round(n[0], 4), n[2])
        if key not in keep or n[3] > keep[key][3]:
            keep[key] = n
    out = [list(n) for n in sorted(keep.values())]
    last = {}                                  # pitch -> index of its latest note
    for i, n in enumerate(out):
        k = last.get(n[2])
        if k is not None and out[k][1] > n[0] - SAME_PITCH_GAP_S:
            out[k][1] = max(out[k][0] + MIN_LEN_S, n[0] - SAME_PITCH_GAP_S)
        last[n[2]] = i
    return [tuple(n) for n in out]


def note_events(notes, remap=None, ch=0):
    ev = []
    for on, off, p, v in notes:
        q = remap.get(p, p) if remap else p
        ev += [(on, mido.Message("note_on", channel=ch, note=q, velocity=v)),
               (off, mido.Message("note_off", channel=ch, note=q, velocity=0))]
    return ev


def sso_level_events(preset: str, notes) -> list:
    """the section's level follows the source velocity: dB re ff = 40 log10 (v / 127)
    (GS), held from each onset to the next"""
    pitch = int(np.median([p for _, _, p, _ in notes]))
    ev, last = [], (None, None)
    groups = defaultdict(int)
    for on, _, _, v in notes:
        groups[round(on, 3)] = max(groups[round(on, 3)], v)
    for t, v in sorted(groups.items()):
        c1, c11 = sso.level_to_cc(preset, 40 * np.log10(v / 127), pitch)
        t0 = max(0.0, t - 0.03)
        if c1 != last[0]:
            ev.append((t0, mido.Message("control_change", control=1, value=c1)))
        if c11 != last[1]:
            ev.append((t0, mido.Message("control_change", control=11, value=c11)))
        last = (c1, c11)
    return ev


def split_strings(notes) -> dict[str, list]:
    """chords top down -> violins I, violins II, violas (more voices: violas); a note under
    a section's floor goes to the first section below whose floor it reaches"""
    groups = defaultdict(list)
    for n in notes:
        groups[round(n[0], 3)].append(n)
    out = defaultdict(list)
    for _, g in sorted(groups.items()):
        for rank, n in enumerate(sorted(g, key=lambda n: -n[2])):
            k = min(rank, 2)
            while n[2] < STRING_SECTIONS[k][3]:
                k += 1
            out[STRING_SECTIONS[k][0]].append(n)
    return {k: sorted(v) for k, v in out.items()}


def expand_parts() -> dict:
    parts = dict(PARTS)
    if STRINGS == "sso":
        del parts["strings"]
    if STRINGS in ("sso", "both"):
        for name, preset, prog, _ in STRING_SECTIONS:
            parts[name] = dict(channels=[2], engine="sso", preset=preset, prog=prog, split=name)
    return parts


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


def part_notes(name: str, spec: dict, src, cc11):
    notes = [n for ch in spec["channels"] for n in src[ch]]
    if "split" in spec:
        notes = split_strings(fix_overlaps(notes)).get(spec["split"], [])
        if spec["engine"] == "sso":
            notes = [n for n in notes if n[1] - n[0] >= SSO_MIN_BEATS * 60.0 / TEMPO_BPM - 0.02]
    if "notes" in spec:
        notes = [n for n in notes if n[2] in spec["notes"]]
    if name.startswith("bass"):
        notes = fix_bass(notes)
    if not spec.get("drums"):
        notes = fix_overlaps(notes)
    return sorted(notes, key=lambda n: n[0])        # stable: notes struck together keep the file's order


def main():
    src, cc11, bars, passes, fade = read_source()
    (MIDI / "jobs").mkdir(parents=True, exist_ok=True)
    for f in (MIDI / "jobs").glob("*.mid"):
        f.unlink()
    jobs, tracks = [], []
    todo = []
    for name, spec in expand_parts().items():
        notes = part_notes(name, spec, src, cc11)
        if spec.get("keyfix"):
            for g in sorted({0, *PIANO_KEY_EQ.values()}):
                sub = [n for n in notes if PIANO_KEY_EQ.get(n[2], 0) == g]
                todo.append((name if g == 0 else f"{name}~{g:+d}", dict(spec, stem=name, key_eq_db=g), sub))
            if PIANO_LAYER:
                lay = {k: v for k, v in spec.items() if k not in ("sfz", "keyfix")}
                todo.append((f"{name}+kz", dict(lay, engine="plugin", plugin=PIANO_LAYER, stem=name, layer=True), notes))
        else:
            todo.append((name, spec, notes))
    for name, spec, notes in todo:
        if not notes:
            continue
        ch = 9 if spec.get("drums") else 0
        ev = [(0.0, mido.Message("control_change", channel=ch, control=7, value=127)),
              (0.0, mido.Message("control_change", channel=ch, control=11, value=127))]
        if spec["engine"] == "plugin":
            # no CC7 / CC11: dtm/plugin.py lowers CC7 when the player clamps, and Iowa Piano takes
            # CC11 as the same volume (a CC11 127 undoes it)
            ev = []
        if name.startswith("piano"):
            # the source's expression (CC11, the crescendo in bar 5) is applied by render.py as a
            # gain envelope, 40 log10 (v / 127) dB as in GS: as velocity it would change the layer
            expr = sorted((round(t, 4), v) for c in spec["channels"] for t, v in cc11.get(c, []))
            if any(v != 127 for _, v in expr):
                spec = dict(spec, expression=expr)
        if spec["engine"] == "sf2":
            ev = [(0.0, mido.Message("control_change", channel=ch, control=0, value=0 if ch == 9 else spec["bank"])),
                  (0.0, mido.Message("control_change", channel=ch, control=32, value=0)),
                  (0.0, mido.Message("program_change", channel=ch, program=spec["prog"]))] + ev
            if spec.get("release_tc"):
                # SF2 NRPN: MSB 120, LSB = generator; data = 8192 + offset / 2 (2 timecents a step)
                d = 8192 + int(spec["release_tc"]) // 2
                ev += [(0.0, mido.Message("control_change", channel=ch, control=c, value=v))
                       for c, v in ((99, 120), (98, 38), (6, d >> 7), (38, d & 127))]
        if spec["engine"] == "sso":
            ev = sso_level_events(spec["preset"], notes)
        ev += note_events(notes, spec.get("remap"), ch)
        write_job(MIDI / "jobs" / f"{name}.mid", name, ev)
        job = dict(name=name, engine=spec["engine"], midi=f"midi/jobs/{name}.mid",
                   end=round(max(n[1] for n in notes), 3), notes=len(notes))
        if spec["engine"] == "sf2":
            job["sf2"] = SF2
        job["stem"] = spec.get("stem", name)
        for k in ("sfz", "bank", "prog", "release_tc", "plugin", "transpose", "preset", "release", "key_eq_db",
                  "expression", "layer") + SYNTH_KEYS:
            if k in spec:
                job[k] = spec[k]
        jobs.append(job)
        if not spec.get("layer"):
            tracks.append((name, spec["prog"], spec.get("drums", False), note_events(notes)))
    # one track per part in arrangement.mid
    merged = {}
    for name, prog, drums, ev in tracks:
        key = name.split("~")[0]
        if key in merged:
            merged[key][3].extend(ev)
        else:
            merged[key] = [key, prog, drums, list(ev)]
    tracks = list(merged.values())
    (MIDI / "jobs.json").write_text(json.dumps(dict(
        lead_s=LEAD_S, bpm=TEMPO_BPM, bars=[round(b, 4) for b in bars], passes=[round(p, 4) for p in passes],
        fade=[round(f, 4) for f in fade], jobs=jobs), indent=1))
    # all parts in one file (GM programs), for listening
    m = mido.MidiFile(ticks_per_beat=TPQ)
    m.tracks.append(mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=500000, time=0)]))
    ch_free = iter([c for c in range(16) if c != 9])
    for title, prog, drums, ev in tracks:
        ch = 9 if drums else next(ch_free)
        tr = mido.MidiTrack([mido.MetaMessage("track_name", name=title, time=0)])
        if not drums:
            tr.append(mido.Message("program_change", channel=ch, program=prog, time=0))
        now = 0
        for t, msg in sorted(ev, key=lambda e: (e[0], e[1].type == "note_on")):
            tick = int(round(t / SEC_PER_BEAT * TPQ))
            tr.append(msg.copy(channel=ch, time=tick - now))
            now = tick
        m.tracks.append(tr)
    m.save(MIDI / "arrangement.mid")
    for j in jobs:
        what = (j.get("preset") or j.get("plugin") or j.get("sfz", "").split("/")[-1]
                or (f"GS {j['bank']}:{j['prog']}" if j["engine"] == "sf2" else j["engine"]))
        print(f"  {j['name']:12s} {j['engine']:6s} {what:32s} {j['notes']:5d} notes, ends {j['end']:7.2f} s")
    print(f"{len(bars) - 1} bars a time round ({passes[1] - passes[0]:.3f} s at {TEMPO_BPM} bpm), "
          f"{len(passes)} times; fade {fade[0]:.2f}-{fade[1]:.2f} s")


if __name__ == "__main__":
    main()
