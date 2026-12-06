#!/usr/bin/env python3
"""
build_midi.py -- turn the text transcription of Parry's orchestral score of
"Jerusalem" into
  1. midi/Jerusalem_score_concert.mid      clean score MIDI (concert pitch,
                                            GM programs, tempo map) - also the
                                            input of the FluidSynth GM baseline
  2. midi/Jerusalem_performance.mid        the humanised performance MIDI
                                            (all voices, CC1 dynamics)
  3. midi/jobs/<job>.mid + jobs.json       one render job per voice x patch,
                                            absolute-time MIDI for sfizz_render

Performance model (see docs/production_notes.md):
  * tempo map from the score's tempo words (rit./Tempo I/Allargando/Ritenuto,
    fermata) with gentle phrase-end breathing
  * dynamics: score marks (pp..ff, cresc./dim., hairpins) -> level curve (dB)
    -> CC1 per voice, scaled by each patch's gain_cc1 slope
  * articulation: slurs -> legato overlap + slow attack (velocity), accents ->
    velocity >= 96 (VPO staccato layer), tenuto -> full length,
    staccato -> separate *_stacc patch, timpani trill -> roll layer (+24)
  * humanisation: per-section timing bias + gaussian jitter, velocity jitter,
    chord spread, slight detune + delay on 2nd players to avoid phasing
  * sound sources (sources.py, JERUSALEM_SOURCES=vpo|hybrid|bbc): staves played
    by BBC SO Discover get CC11 dynamics (CC1 held at 127), fixed short
    velocity, and unisons between lines of one section merged (+3 dB)
"""
from __future__ import annotations

import json
import os
import math
import random
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

import mido
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_text import STAVES, parse_file  # noqa: E402
import sources  # noqa: E402
import colour  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TRANS = Path(os.environ.get("JERUSALEM_TRANS", ROOT / "transcription"))
MIDI_DIR = ROOT / "midi"
JOB_DIR = MIDI_DIR / "jobs"
SEED = 1916  # year of composition -> reproducible humanisation
PAGE_TURNS = (5, 10, 15, 20, 25, 30, 35)  # last bar on each score page
N_BARS = 41  # pages 1-7 hold 5 bars each, the last page 6 (bars 36-41)
BAR_BEATS = 3
PREROLL = 0.6  # seconds of silence before bar 1

# --------------------------------------------------------------------------
# instrumentation
# --------------------------------------------------------------------------
STAFF = {
    #        name                 transpose preset              family   stem         GM program
    "fl":   dict(name="Flutes", tr=0, preset="flute_solo", fam="wood", stem="Flutes", gm=73),
    "ob":   dict(name="Oboes", tr=0, preset="oboe_solo", fam="wood", stem="Oboes", gm=68),
    "cl":   dict(name="Clarinets in A", tr=-3, preset="clarinet_solo", fam="wood", stem="Clarinets", gm=71),
    "bn":   dict(name="Bassoons", tr=0, preset="bassoon_solo", fam="wood", stem="Bassoons", gm=70),
    "hn12": dict(name="Horns 1&2 in F", tr=-7, preset="horn_solo", fam="brass", stem="Horns", gm=60),
    "hn34": dict(name="Horns 3&4 in F", tr=-7, preset="horn_solo", fam="brass", stem="Horns", gm=60),
    "tp":   dict(name="Trumpets in F", tr=+5, preset="trumpet_solo", fam="brass", stem="Trumpets", gm=56),
    "tb":   dict(name="Tenor Trombones", tr=0, preset="trombone_solo", fam="brass", stem="Trombones", gm=57),
    "btb":  dict(name="Bass Trombone", tr=0, preset="basstrombone_solo", fam="brass", stem="Trombones", gm=57),
    "timp": dict(name="Timpani", tr=0, preset="timpani", fam="timp", stem="Timpani", gm=47),
    "vn1":  dict(name="Violins I", tr=0, preset="violin1_sec", fam="strings", stem="Violins_I", gm=48),
    "vn2":  dict(name="Violins II", tr=0, preset="violin2_sec", fam="strings", stem="Violins_II", gm=48),
    "va":   dict(name="Violas", tr=0, preset="viola_sec", fam="strings", stem="Violas", gm=48),
    "vox":  dict(name="Voice (unison chorus)", tr=0, preset="choir_mixed", fam="choir", stem="Choir", gm=52),
    "vc":   dict(name="Violoncellos", tr=0, preset="cello_sec", fam="strings", stem="Cellos", gm=48),
    "cb":   dict(name="Doublebasses", tr=-12, preset="bass_sec", fam="strings", stem="Basses", gm=43),
    # added by the arrangement (A5): not in Parry's score
    "org":  dict(name="Organ (manuals)", tr=0, preset="gu_pipe_organ", fam="organ", stem="Organ", gm=20),
    "orgp": dict(name="Organ (pedal)", tr=0, preset="gu_pipe_organ", fam="organ", stem="Organ", gm=20),
    "tu":   dict(name="Tuba", tr=0, preset="bbc_tuba", fam="brass", stem="Tuba", gm=59),
    # A19 (colour.py): the last verse's piccolo
    "picc": dict(name="Piccolo", tr=0, preset="sso_piccolo", fam="wood", stem="Piccolo", gm=72),
}
sources.apply(STAFF)  # swap in BBC SO presets for the staves sources.SOURCES selects
# dB of gain per full CC1 sweep for each preset (from VPO3 gain_cc1)
GAIN_CC1 = {"flute_solo": 29, "oboe_solo": 29, "clarinet_solo": 29, "bassoon_solo": 29,
            "horn_solo": 24, "trumpet_solo": 24, "trombone_solo": 24, "basstrombone_solo": 28,
            "violin1_sec": 34, "violin2_sec": 34, "viola_sec": 34, "cello_sec": 34,
            "bass_sec": 34, "choir_mixed": 24}
# sustain attack (s) at velocity 0 in the custom presets (build_presets.FAMILY)
ATTACK_MAX = {"strings": 0.28, "wood": 0.20, "brass": 0.22, "choir": 0.40, "organ": 0.05}
HUMAN = {  # timing bias (s), timing sd (s), legato overlap (s), velocity sd
    "strings": (0.000, 0.007, 0.070, 3.0),
    "wood":    (0.004, 0.008, 0.045, 3.0),
    "brass":   (0.008, 0.008, 0.045, 3.0),
    "choir":   (0.010, 0.010, 0.090, 2.0),
    "timp":    (0.000, 0.004, 0.000, 3.0),
    "organ":   (0.000, 0.003, 0.020, 0.0),
}
# BBC SO longs (A7): no legato samples and a slow onset, so a note that is
# followed at once by the next one is held into it (A6 measured a -6..-8 dB
# dip at every brass note change, VPO3 violins -2.5 dB): slurred notes by
# BBC_SLUR_OVERLAP, tongued / re-bowed ones by BBC_TONGUE_OVERLAP.  The job is
# rendered in non-overlapping lanes (render.split_lanes), so same-key
# overlaps are allowed there.
BBC_SLUR_OVERLAP = 0.12
BBC_TONGUE_OVERLAP = 0.05
# dB per written dynamic (ff = 0).  v1 used pp -20 / p -15 / mf -7.5; trial 6
# measured LRA 13.4 LU with verse 1 dipping to -29 LUFS short-term, so the
# scale was narrowed slightly (commercial orchestral releases ~10-12 LU)
DYN_DB = {"ppp": -21.0, "pp": -17.5, "p": -13.5, "mp": -10.0, "mf": -7.0,
          "f": -3.5, "ff": 0.0, "fff": 1.5}
CC_AT_FF = 116  # CC1 value that represents ff (leaves headroom for fff)

# --------------------------------------------------------------------------
# orchestra-only level edits (A2, listening note 2026-11-27: "And did the
# Countenance Divine" is too quiet).  In bars 12-15 Parry gives the tune to
# the voices with a single p clarinet doubling it (Vn I and Ob, which double
# the tune elsewhere at 94-100 %, drop out; Fl, brass and timpani rest).  With
# no voices on the master the line nearly disappears: in A bars 11-14 were the
# quietest of the piece (-26.6..-27.2 LUFS short-term, 3-5 dB under the rest of
# verse 1).  Edits: (voice or "*", start (bar, beat 1-based), end, dB,
# ramp-in beats, ramp-out beats after the end), added to the written-dynamics
# level curve.  A2 v1 (+1.5 dB passage, +4.5 dB Cl 1) only took the dip from
# -4.6 to -3.5 dB vs bars 8-10/16; v2 lifts the passage +3.5 dB and lets the
# lift fade into the bar-14 crescendo (gone by bar 15 beat 2.5).
# Set JERUSALEM_LEVEL_EDITS=0 to render the score's dynamics unchanged (= A).
# --------------------------------------------------------------------------
LEVEL_EDITS = [
    # A21: bar 40's 'sol fa mi' (G ten, F# E dotted 16ths) a little softer -- with the
    # portato (RIT_PORTATO_BARS) Fl F# -4.2, E -6.8 dB (a20t2 +1.4 / -0.9) re the mix at 40.1
    ("vn1.1",  (40, 3.0), (40, 3.95), -1.5, 0.25, 0.05),
    ("fl.1",   (40, 3.0), (40, 3.95), -1.5, 0.25, 0.05),
    ("picc.1", (40, 3.0), (40, 3.95), -1.5, 0.25, 0.05),
    ("cl.1", (12, 2.5), (16, 1.0), +4.5, 0.5, 1.5),   # the tune: clarinet 1 as soloist
    ("*",    (12, 2.5), (14, 1.0), +3.5, 0.5, 4.5),   # the whole passage less sunk
    # A24 listening note "entering 'And did the Countenance', only the first E of
    # 'mi mi fa sol' sounds strong, with all kinds of sounds in it (verse 2 is
    # natural)".  At 12.2.5 the lift above (+4.5 dB with SOURCE_LEVEL_EDITS)
    # also caught the strings' phrase end -- Vn II / Va's last slurred eighth
    # (C#4 / A3), BBC Vn II's C#4 besides 12 dB over its D4 (render.pitch_gain)
    # -- and the winds' and the horn's doublings entered on the same note.  ->
    # no lift on that eighth (they rest after it); the doublings start at 13.1
    # (WIND_DOUBLINGS).  (a24t1 instead moved the lift to 13.1: pickup 5 dB
    # down, +4.8 dB onto 'Coun-'.)
    ("vn2.1", (12, 2.0), (12, 3.0), -4.5, 0.5, 0.25),
    ("va.1",  (12, 2.0), (12, 3.0), -4.5, 0.5, 0.25),
]
LEVEL_EDITS_ON = os.environ.get("JERUSALEM_LEVEL_EDITS", "1") != "0"

# --------------------------------------------------------------------------
# brass melody arrangement (A4, 2026-11-27).  Listening note on A3: "the brass
# is hardly heard -- does it ever play the tune?"  In Parry's own scoring the
# brass is inner harmony: of the tune's notes Hn 1-2 double 32 %, Hn 3-4 19 %,
# Tp 13 % (only in the bar 35-39 climax, Tp 1 82 %), Tb 20 %; Tp/Tb rest in all
# of verse 1.  Elgar's 1922 re-orchestration (4 Hn, 3-4 Tp, 3 Tb, Tuba, organ;
# "more florid", "more vaunting") was the model in spirit only -- its score is
# not public, so this is our own arrangement: the 1st trumpet and 1st horn
# take the tune in the places below (their own notes in the span are
# replaced, their own dynamics kept; 2nd players, Hn 3-4 and trombones keep
# Parry's harmony).
# (target, source, start (bar, beat), end (bar, beat), pitch rule)
#   "top<=E5": highest note of the source, octaves down until <= E5 (MIDI 76)
#   "unison" : the source's (single) note as is
# Set JERUSALEM_ARRANGEMENT=0 for Parry's scoring unchanged.
# --------------------------------------------------------------------------
ARRANGEMENT = [
    ("tp.1",   "vn1.1", (1, 1),    (4, 2.5),  "top<=E5"),   # introduction tune
    # A8 listening note "the trumpet is a bit too strong in the introduction --
    # more horn / low thickness": Hn 1 plays the tune an octave under the trumpet
    ("hn12.1", "vn1.1", (1, 1),    (4, 2.5),  "top<=E4"),
    ("hn12.1", "vox.1", (16, 2.5), (20, 1),   "unison"),    # v1 'And was Jerusalem builded here...'
    ("tp.1",   "vn1.1", (20, 2),   (22, 2.5), "top<=E5"),   # interlude tune
    ("hn12.1", "vox.1", (22, 2.5), (42, 1),   "unison"),    # verse 2 'Bring me my bow...' to the end
    ("tp.1",   "vox.1", (26, 2.5), (42, 1),   "unison"),    # from 'Bring me my spear...' to the end
]
# A10 listening note "only the clarinet -- aren't the other woodwinds in?  It's
# an orchestra": from 'And did the Countenance Divine' to the end of verse 1
# Parry gives the tune to Cl 1 alone (flutes rest all of verse 1, oboes in
# bars 13-15).  Here the whole wind section plays it: Ob 1 doubles the tune
# in unison and Fl 1 an octave above (the tune lies at E4-B4, the flute's
# weak bottom octave), Ob 2 doubles Cl 2's harmony and Fl 2 an octave above
# it.  The added parts take
# the dynamics of the line they double (dyn source), not their own last
# mark (the intro's f), and get their own marks back after the span.
# (target, source of the notes, dyn source, start, end, transposition)
WIND_DOUBLINGS = [
    # A25 listening note on A24 "now more sound comes in from the 'sol' -- I want it from
    # 'mi mi'": from the pickup again (A24 had them from 13.1), entering 3 dB under and
    # growing to their level by 13.1 (ARRANGEMENT_LEVELS, POST_GAIN_EDITS)
    ("fl.1", "vox.1", "cl.1", (12, 2.5), (16, 2.5), +12),
    ("ob.1", "vox.1", "cl.1", (12, 2.5), (16, 2.5), 0),
    ("fl.2", "cl.2", "cl.2", (12, 2.5), (16, 2.5), +12),
    ("ob.2", "cl.2", "cl.2", (12, 2.5), (16, 2.5), 0),
    # A20 listening note on A19: "at 'And did the Countenance Divine' the horns
    # could support the tune more".  Parry: Hn 1 has an inner line (p, bars
    # 11-15), Hn 2 a few notes, Hn 3-4 rest until bar 16; the horn tune starts
    # only at 16.2.5 (ARRANGEMENT, Hn 1).  -> Hn 3 doubles the tune in unison
    # (E4-D5, the horn's singing middle) with the winds, Hn 1 keeps Parry's line.
    # A21 question "could the horn go an octave lower, and loud?": E3-D4, the
    # horn's full middle register, under the winds' unison / octave
    ("hn34.1", "vox.1", "cl.1", (12, 2.5), (16, 2.5), -12),
]
# A19 (colour.py): new voices doubling a line (target, source of notes and
# dynamics, start, end, transposition, highest pitch: above it the note is
# doubled in unison instead -- SSO's piccolo is silent above D7, a19t1)
COLOUR_DOUBLINGS = [("picc.1", "fl.1", (35, 2.5), (42, 1), +12, 98)]
ARRANGEMENT_ON = os.environ.get("JERUSALEM_ARRANGEMENT", "1") != "0"
# A21: louder than the samples' controllers reach -- a post-render gain on the
# voice's jobs (Job.gain_curve).  a21t3: Hn 3 at +5.5 dB came out as at +3
# (-6.7 LU): SSO's horns at CC1 105-127 / CC11 125-127, the BBC layer's CC11 at 127.
# (voice, start, end, dB, ramp-in beats, ramp-out beats)
ENTRY_DB = float(os.environ.get("JERUSALEM_ENTRY_DB", "-2.0"))   # A25: the Countenance doublings' entry on 12.2.5
END_D_DB = float(os.environ.get("JERUSALEM_END_D_DB", "-2.0"))   # A25: the held D4 at the end
POST_GAIN_EDITS = [
    # A25: from the pickup, +5 dB reached on 13.1: the ramp starts before the first E so that it
    # enters ENTRY_DB under (A24: from 13.1, grown by 13.2)   # a21t4 +2.5: Horns -5.7 LU (Cl -7.6)
    ("hn34.1", (13, 1.0), (16, 2.5), +5.0, 1.5 * 5.0 / max(-ENTRY_DB, 0.5), 0.5),   # 12.2.5: +5 + ENTRY_DB
    # A25 listening note "the one holding 're' on and on at the very end is a little loud":
    # the tune's last note (vox.1 39.1, D4 for 9 beats, under the strings' 'ti re sol fa mi
    # fa') held by the tune-carrying Tp 1 and Hn 1 (ARRANGEMENT, +5 / +4 dB): in bars 39.3-41
    # Horns BBC (83 % pitch class D) -9.0 and Tp BBC -9.8 dB re the stem sum, the loudest after
    # the BBC trombones.  The attack on 'land' stays; then 2 dB softer from 39.3
    ("hn12.1", (39, 3.0), (42, 1.0), END_D_DB, 1.5, 0.5),
    ("tp.1",   (39, 3.0), (42, 1.0), END_D_DB, 1.5, 0.5),
]
# A4 listening note: "barely different" -> the tune-carrying brass is lifted
# within its spans (applied only with the arrangement on):
ARRANGEMENT_LEVELS = [
    ("tp.1",   (1, 1),    (4, 2.5),  +0.0, 0.5, 0.5),   # A8: was +5 (too strong in the intro)
    ("tp.2",   (1, 1),    (4, 2.5),  +0.0, 0.5, 0.5),   # a9t1 (-2 dB): Tp -15.5 LU, 7 dB under the horns
    # A8: intro carried by the horns, the low brass under them.  a8vt1 (tp 0,
    # hn +4/+2, tb +4, tu +3): Tp -12.8, Hn -6.3, Tb -5.8, Tu -9.0 LU re mix
    # (A7b -5.0 / -7.7 / -11.7 / -12.2) and the intro +1.6 LU -> a8vt2 (tp
    # +2.5, hn +5/+3, tb +1.5, tu +2).  Listening note on a8vt2: "the trumpet
    # in the intro is still big, and the level drops obviously after it":
    # in bar 3 Tp was as loud as in A7 (-16.2 LUFS) and the intro's peak
    # 1.8 LU over A7 (12 LU above verse 1) -> A9: all lifts smaller
    ("hn12.1", (1, 1),    (4, 2.5),  +3.0, 0.5, 0.5),
    ("hn12.2", (1, 1),    (4, 2.5),  +1.5, 0.5, 0.5),
    ("hn34.1", (1, 1),    (4, 2.5),  +1.5, 0.5, 0.5),
    ("hn34.2", (1, 1),    (4, 2.5),  +1.5, 0.5, 0.5),
    ("tb.1",   (1, 1),    (4, 2.5),  +0.5, 0.5, 0.5),
    ("tb.2",   (1, 1),    (4, 2.5),  +0.5, 0.5, 0.5),
    ("btb.1",  (1, 1),    (4, 2.5),  +1.0, 0.5, 0.5),
    ("tu.1",   (1, 1),    (4, 2.5),  +1.0, 0.5, 0.5),
    # A11 woodwind doublings of the Countenance tune (WIND_DOUBLINGS): under the clarinets
    ("fl.1",   (12, 2.5), (16, 2.5), -1.0, 0.5, 0.5),   # an octave above; a11t2 -3 dB: Fl -9.3 LU ("flutes / high notes should be heard")
    ("ob.1",   (12, 2.5), (16, 2.5), +2.0, 0.5, 0.5),   # a11t1 (-2 / -4): Ob -13.4 LU, 8 dB under the clarinets
    ("fl.2",   (12, 2.5), (16, 2.5), -5.0, 0.5, 0.5),
    ("ob.2",   (12, 2.5), (16, 2.5), +0.0, 0.5, 0.5),
    ("hn34.1", (12, 2.5), (16, 2.5), +3.0, 0.5, 0.5),
    # A25: the doublings enter 3 dB under on the pickup's first E (12.2.5) and grow to their
    # level by 'Coun-' (13.1).  (A24 started them on 13.1, 4 dB under, grown by 13.3: a24t4
    # with the flute's octave as loud as the clarinet there had the mix +4.4 dB on 'Coun-')
    ("fl.1",   (12, 2.5), (12, 2.5), ENTRY_DB, 0.01, 1.5),
    ("ob.1",   (12, 2.5), (12, 2.5), ENTRY_DB, 0.01, 1.5),
    ("fl.2",   (12, 2.5), (12, 2.5), ENTRY_DB, 0.01, 1.5),
    ("ob.2",   (12, 2.5), (12, 2.5), ENTRY_DB, 0.01, 1.5),   # A20: Hn 3 on the tune; a20t1 (+3): Hn -5.0 LU over Cl -8.0, a20t2 -1.5; A21 8vb: a21t1 +3 -> Hn -6.8 LU (+ POST_GAIN_EDITS)
    # ... and the step from the intro (peak -10.4 LUFS in bar 3) down to verse 1
    # (-20 LUFS) eased: the intro's last bar tapers, verse 1 starts 1 dB up
    ("*",      (3, 3),    (4, 2.5),  -1.5, 1.5, 0.5),
    ("*",      (4, 2.5),  (6, 1),    +1.0, 0.5, 3.0),
    ("tp.1",   (20, 2),   (22, 2.5), +5.0, 0.5, 0.5),
    ("tp.1",   (26, 2.5), (42, 1),   +5.0, 0.5, 0.5),
    ("hn12.1", (16, 2.5), (20, 1),   +4.0, 0.5, 0.5),
    ("hn12.1", (22, 2.5), (42, 1),   +4.0, 0.5, 0.5),
    # a5t1: with organ + tuba + lifted brass in the loud sections, verse 1
    # (bars 4-15) sat 2.5-3.5 dB lower than in A2 after loudness
    # normalisation (bars 12-14 at -27.5..-29.7 LUFS) -> lift verse 1
    ("*",      (4, 2.5),  (16, 1),   +2.5, 1.0, 1.5),
]
# A5 "thicker, Elgar-like" (Elgar 1922 adds organ, tuba, more brass, harps):
# new parts copied from Parry's own lines -- organ manuals double the string
# harmony (Vn II, Va, Vc), organ pedal and tuba double the double-bass line.
# (new voice, source voices, voice whose dynamics it follows, spans)
ORGAN_SPANS = [((1, 1), (4, 2.5)), ((16, 2.5), (42, 1))]
TUBA_SPANS = [((1, 1), (4, 2.5)), ((16, 2.5), (22, 2.5)), ((26, 2.5), (42, 1))]
EXTRA_PARTS = [
    ("org.1",  ["vn2.1", "va.1", "vc.1"], "va.1", ORGAN_SPANS),
    ("orgp.1", ["cb.1"],                  "cb.1", ORGAN_SPANS),
    ("tu.1",   ["cb.1"],                  "cb.1", TUBA_SPANS),
]


def apply_arrangement(voices: dict) -> dict:
    """return a copy of the voices with the ARRANGEMENT applied"""
    import copy
    if not ARRANGEMENT_ON:
        return voices
    voices = copy.deepcopy(voices)
    eps = 1e-6
    for tgt, src, (b0, t0), (b1, t1), rule in ARRANGEMENT:
        s0 = (b0 - 1) * BAR_BEATS + (t0 - 1)
        s1 = (b1 - 1) * BAR_BEATS + (t1 - 1)
        T, S = voices[tgt], voices[src]
        keep = []
        for n in T.notes:
            if s0 - eps <= n.start < s1 - eps:
                continue
            if n.start < s0 - eps and n.start + n.dur > s0 + eps:
                n.dur = s0 - n.start
            keep.append(n)
        new = []
        for n in S.notes:
            if not (s0 - eps <= n.start < s1 - eps):
                continue
            pch = max(n.pitches)
            if rule.startswith("top<="):
                cap = {"E5": 76, "E4": 64}[rule[5:]]
                while pch > cap:
                    pch -= 12
            m = copy.copy(n)
            m.voice, m.pitches, m.arts = tgt, [pch], list(n.arts)
            new.append(m)
        # dynamics: the part keeps its OWN marks (its place in the orchestral
        # texture, e.g. Hn 1 f at bar 17) -- the voice part's marks would leave
        # the horn at p from bar 12 to 22
        T.notes = sorted(keep + new, key=lambda n: n.start)
    def last_dyn(marks, at):
        ex = [(b, m) for b, m in sorted(marks) if m in DYN_DB and b <= at + eps]
        return ex[-1][1] if ex else None
    for tgt, src, dyn_src, (b0, t0), (b1, t1), shift in WIND_DOUBLINGS:
        s0 = (b0 - 1) * BAR_BEATS + (t0 - 1)
        s1 = (b1 - 1) * BAR_BEATS + (t1 - 1)
        T, S, D = voices[tgt], voices[src], voices[dyn_src]
        keep = []
        for n in T.notes:
            if s0 - eps <= n.start < s1 - eps:
                continue
            if n.start < s0 - eps and n.start + n.dur > s0 + eps:
                n.dur = s0 - n.start
            keep.append(n)
        new = []
        for n in S.notes:
            if s0 - eps <= n.start < s1 - eps:
                m = copy.copy(n)
                m.voice, m.pitches, m.arts = tgt, [max(n.pitches) + shift], list(n.arts)
                new.append(m)
        T.notes = sorted(keep + new, key=lambda n: n.start)
        start, resume = last_dyn(D.marks, s0), last_dyn(T.marks, s1)
        T.marks = sorted([(b, m) for b, m in T.marks if not (s0 - eps <= b < s1 - eps)]
                         + ([(s0, start)] if start else [])
                         + [(b, m) for b, m in D.marks if s0 - eps <= b < s1 - eps]
                         + ([(s1, resume)] if resume else []))
    for tgt, src, (b0, t0), (b1, t1), shift, top in (COLOUR_DOUBLINGS if colour.ON else []):
        s0 = (b0 - 1) * BAR_BEATS + (t0 - 1)
        s1 = (b1 - 1) * BAR_BEATS + (t1 - 1)
        S, vd = voices[src], VoiceData(tgt)
        for n in S.notes:
            if s0 - eps <= n.start < s1 - eps:
                m = copy.copy(n)
                p = max(n.pitches) + shift
                m.voice, m.pitches, m.arts = tgt, [p if p <= top else p - shift], list(n.arts)
                vd.notes.append(m)
        start = last_dyn(S.marks, s0)
        vd.marks = ([(s0, start)] if start else []) + [(b, m) for b, m in S.marks if s0 - eps <= b < s1 - eps]
        voices[tgt] = vd
    for vid, srcs, dyn_src, spans in EXTRA_PARTS:
        staff = vid.split(".")[0]
        if staff == "tu" and not sources.has_tuba():
            continue                       # tuba only where BBC SO plays the brass
        vd = VoiceData(vid)
        seen = set()
        D = voices[dyn_src]
        for (b0, t0), (b1, t1) in spans:
            s0 = (b0 - 1) * BAR_BEATS + (t0 - 1)
            s1 = (b1 - 1) * BAR_BEATS + (t1 - 1)
            for src in srcs:
                for n in voices[src].notes:
                    if not (s0 - eps <= n.start < s1 - eps):
                        continue
                    for pch in n.pitches:
                        key = (round(n.start, 4), pch)
                        if key in seen:
                            continue
                        seen.add(key)
                        m = copy.copy(n)
                        m.voice, m.pitches, m.arts = vid, [pch], [a for a in n.arts if a != "stc"]
                        vd.notes.append(m)
            before = [m for b, m in sorted(D.marks) if b <= s0 + eps and m in DYN_DB]
            if before:
                vd.marks.append((s0, before[-1]))
            vd.marks += [(b, m) for b, m in D.marks if s0 + eps < b < s1 - eps]
        vd.notes.sort(key=lambda n: n.start)
        vd.marks.sort()
        voices[vid] = vd
    return voices


# per source set (A7, vpo_bbclayer): the BBC string layer made bars 8-10
# 1.5 dB louder, so the "Countenance Divine" dip deepened to -3.7 dB (A2 -2.5)
# and Vn I (VPO3 + BBC layer) came out 2-3 LU over A2 in verse 1 (bars 5, 9-10)
SOURCE_LEVEL_EDITS = {"vpo_bbclayer": [("*", (12, 2.5), (14, 1.0), +1.0, 0.5, 4.5),
                                       ("vn1.1", (4, 2.5), (16, 1.0), -1.5, 0.5, 1.5)]}
# A10 listening note "from 'And did the Countenance Divine' the tune is the
# woodwinds' alone -- one thin, quiet, electronic-sounding source": bars
# 12.5-16 the 1st clarinet carries the tune by itself (Vn I and Ob rest) ->
# its line lifted there (and VSCO + BBC clarinets instead of one VPO3 solo)
SOURCE_LEVEL_EDITS["vsco_bbclayer"] = SOURCE_LEVEL_EDITS["vpo_bbclayer"] + [
    ("cl.1", (12, 2.5), (16, 1.0), +2.5, 1.0, 1.5)]   # a10t1 (+2): Cl -5.3 LU, under the strings (-4.0); a10t3 +3.5; A11 +1.5; a12t1: Fl 8va -6.9 over Cl -7.2 -> +2.5


# A13: phrasing from real performances (scripts/reference.py + the beat-level
# analysis in docs/production_notes.md section 25).  Per beat, the loudness
# re its 4-bar moving average: the recordings share one contour (r = 0.76-0.93
# between them in the interlude, where no one sings) with an sd of ~2 dB;
# a12t1 was flatter (1.3 dB) and shaped differently (r = 0.17-0.43 there).
# Each beat gets 60 % of (median of BBC Proms / Classic FM / RPO x2  - ours),
# within +-3 dB, for every voice -- the phrase arcs and breaths only: the
# 4-bar trend (the sections' balance) is left as it is.  0: off.
# Second pass on a13t1 (shape r = 0.81-0.89 in the verses but still shallower:
# sd 1.5 / 1.2 dB vs 2.8 / 1.9): + 60 % of the remaining difference, total +-4 dB.
REF_DYNAMICS_ON = os.environ.get("JERUSALEM_REF_DYNAMICS", "1") != "0"
# A15 listening note on A14: "the dynamics are put on all at once -- think of
# continuity; reproduce the original performances more".  The per-beat steps
# above (interpolated corner to corner, every part in lockstep) are replaced
# by a continuous curve (analysis/ref_level_edit.json, every 1/4 beat):
# the A14 edit + 60 % of (median of ref1/2/4/5 - a14t4) at quarter-beat
# resolution, the 4-bar trend included this time, smoothed over ~1.5 beats.
# The tune leads the phrasing, the accompaniment follows more gently:
# weight 1.0 for the parts that usually carry or double the tune, 0.6 else.
REF_LEVEL_FILE = ROOT / "analysis" / "ref_level_edit.json"
REF_LEVEL_LEAD = {"vn1", "fl", "ob", "cl", "tp", "hn12"}
REF_DYNAMICS = [
    1.9, 0.3, 0.0, -0.5, -0.7, -1.1, 1.1, -1.0, -1.6, -1.1, 0.3, -1.4, 1.9, 3.2, 0.5,
    1.3, -0.0, 3.3, 0.1, -2.3, -1.2, -2.2, -4.0, 1.1, 2.4, 3.5, 2.8, 2.8, -2.4, -0.6,
    -0.4, 0.6, 1.5, 2.7, -4.0, -2.0, 1.4, 1.2, -0.4, 0.6, -1.7, 0.2, 2.1, 0.7, -0.1,
    -0.7, -4.0, 0.6, 3.7, 1.4, 1.0, 0.2, -1.5, 0.9, 0.9, 0.6, 0.2, -1.4, 1.7, -2.1,
    -1.8, -0.9, -1.9, -0.9, -3.6, -1.8, 0.8, -0.8, 4.0, 4.0, 3.6, -0.7, 0.9, -1.9, 0.2,
    1.1, 0.5, -2.1, -1.8, -0.2, 0.1, -0.2, 3.1, -0.4, 0.3, -1.9, 0.2, 1.3, -0.9, -0.2,
    2.4, -1.3, -1.3, -1.2, -0.7, -0.4, 0.1, -1.9, 1.3, 1.9, 1.8, 0.5, 0.0, -2.8, 0.7,
    1.5, 0.4, -0.2, 0.7, 0.1, 0.2, -0.8, 0.2, -0.4, -0.4, -0.8, 1.3, 0.3, 0.0, -0.3,
    0.0, 0.0, 0.0,
]


# A14 listening note "the strings' slurs and breathing places matter a lot --
# study the score and the performances".  The slurs are as printed (Curwen
# full score, checked against the transcription) and played as before: inside
# a slur 70 ms overlap, a bow change 35 ms.  But a phrase end (the voice's long
# note before the next line's pickup; Vn I in the intro / interlude) was a bow
# change like any other, and the parts ran on.  The real performances lift
# there: the 200-2000 Hz dip at the 25 phrase ends is 4.7-5.7 dB in four of
# them (median), 3.1 dB in a13t2, with near-silent gaps of 50-170 ms in
# several of them after "time", "green", around "Shine forth" and before the
# Allargando.  -> every part that moves at a phrase end lifts BREATHS[beat]
# seconds before it (deep breaths 0.22 s where >= 2 recordings dip >= 7 dB),
# no overlap there.  Key: the beat (from 0) where the phrase-end note ends.
BREATHS = {1.5: 0.15, 4.5: 0.15, 10.5: 0.15, 13.5: 0.22, 17: 0.22, 22.5: 0.15, 25.5: 0.15, 28.5: 0.15, 34.5: 0.15, 37.5: 0.15, 40.5: 0.22, 43.5: 0.22, 46.5: 0.15, 52.5: 0.15, 59.5: 0.15, 70.5: 0.15, 74: 0.15, 79.5: 0.15, 85.5: 0.22, 91.5: 0.15, 94.5: 0.15, 97.5: 0.22, 103.5: 0.22, 106.5: 0.15, 109.5: 0.22}
BREATHS_ON = os.environ.get("JERUSALEM_BREATHS", "1") != "0"
# A15 listening note on A14: "far too obvious -- everybody stopping at once is
# odd; it can be much less noticeable".  Only the parts playing the tune's
# phrase-end note (same pitch class as the voice / Vn I there) breathe, for
# BREATH_SCALE of the time above (0.10 / 0.14 s); harmony parts keep their
# ordinary bow change.
BREATH_SCALE = 0.65
TUNE_AT: dict = {}


def phrase_tune(voices) -> dict:
    """{beat where a phrase-end note ends: its pitch class} (voice line; Vn I in the intro / interlude)"""
    out = {}
    vox = sorted(voices["vox.1"].notes, key=lambda n: n.start)
    for a, b in zip(vox, vox[1:]):
        if a.dur >= 1.5 and b.start - (a.start + a.dur) < 1.01:
            out[round(a.start + a.dur, 4)] = max(a.pitches) % 12
    vn = sorted(voices["vn1.1"].notes, key=lambda n: n.start)
    for a, b in zip(vn, vn[1:]):
        if (a.start < 12 or 57 <= a.start < 69) and a.dur >= 1.5 and b.start - (a.start + a.dur) < 1.01:
            out.setdefault(round(a.start + a.dur, 4), max(a.pitches) % 12)
    return out


def level_edit_curve(vid: str, grid: np.ndarray) -> np.ndarray:
    out = np.zeros_like(grid)
    if REF_DYNAMICS_ON and vid.split(".")[0] != "vox":
        if REF_LEVEL_FILE.exists():
            rl = json.loads(REF_LEVEL_FILE.read_text())
            xs = rl["first_beat"] + rl["step_beats"] * np.arange(len(rl["edit_db"]))
            w = 1.0 if vid.split(".")[0] in REF_LEVEL_LEAD else 0.6
            out += w * np.interp(grid, xs, rl["edit_db"])
        else:
            out += np.interp(grid, np.arange(len(REF_DYNAMICS)) + 0.5, REF_DYNAMICS)
    if not LEVEL_EDITS_ON:
        return out
    edits = LEVEL_EDITS + (ARRANGEMENT_LEVELS if ARRANGEMENT_ON else []) + SOURCE_LEVEL_EDITS.get(sources.SOURCES, [])
    for who, (b0, t0), (b1, t1), db, r_in, r_out in edits:
        if who not in ("*", vid):
            continue
        s0 = (b0 - 1) * BAR_BEATS + (t0 - 1)
        s1 = (b1 - 1) * BAR_BEATS + (t1 - 1)
        w = np.clip(np.minimum((grid - (s0 - r_in)) / r_in, ((s1 + r_out) - grid) / r_out), 0, 1)
        out += db * w
    return out

# --------------------------------------------------------------------------
# tempo map: (bar, beat-in-bar 0..3, bpm) anchors, linear in between
# Score: "Slow but with animation"; bar 18 poco rit.; bar 20 Tempo I;
# bar 35 Allargando; 38 Ritenuto; 39 Tempo I; 40 Ritenuto; 41 fermata.
# --------------------------------------------------------------------------
TEMPO_ANCHORS = [
    (1, 0, 60), (3, 0, 59), (3, 2, 55), (4, 0, 57),    # intro, broaden into verse 1
    (5, 2.5, 57), (6, 2, 55), (6, 3, 57),               # breath after "ancient time"
    (8, 0, 57), (9, 2, 55), (10, 0, 57),
    (12, 0, 57), (13, 2, 55), (14, 0, 57),
    (16, 0, 58), (17, 3, 57),                           # cresc. towards "Jerusalem"
    (18, 0, 56), (19, 2, 47),                           # poco rit.
    (20, 0, 60), (21, 3, 58),                           # Tempo I (interlude)
    (22, 0, 57), (23, 2.5, 55), (24, 0, 57),            # verse 2
    (26, 0, 58), (27, 2, 56), (28, 0, 59),              # "Bring me my spear" (f)
    (30, 0, 59), (31, 2, 56), (32, 0, 57),
    (34, 0, 58), (34, 3, 57),
    (35, 0, 56), (35, 3, 47),                           # Allargando
    (36, 0, 50), (37, 0, 49), (37, 3, 48),              # "built Jerusalem" broad (ff)
    (38, 0, 48), (38, 3, 41),                           # Ritenuto ("& pleasant")
    (39, 0, 52), (39, 3, 51),                           # Tempo I ("land", f <)
    (40, 0, 50), (40, 3, 37),                           # Ritenuto
    (41, 0, 27), (41, 3, 21),                           # fermata (held ~2.3x)
]
FERMATA_EXTRA_BEATS = 0.0


# A12: per-bar tempo scale from real performances (scripts/reference.py on
# a11t2): each bar moved half-way to the median bpm of the three recordings
# whose bars 1-41 last as long as ours (BBC Proms 75, Classic FM, RPO choir &
# orchestra: 139.5 / 139.6 / 138.6 s; ours 137.6 -> 140.1 s).  They breathe
# more at phrase ends (bar 8 48.8 bpm vs ours 56.4, 10 50.6 vs 57.0, 16 52.4
# vs 57.7, 31 50.6 vs 56.6), return to Tempo I gradually at the interlude
# (bar 20 49.8 vs 59.5) and broaden far more in the last ritenuto (bar 40
# 31.6 vs 43.2).  The shape inside each bar (TEMPO_ANCHORS) is kept; the
# factor is interpolated between bar centres.  JERUSALEM_REF_TEMPO=0: off.
REF_TEMPO_SCALE = [0.95, 1.07, 0.955, 0.976, 1.0, 1.0, 1.027, 0.953, 1.026, 0.976, 1.027, 0.953, 1.082, 0.976,
                   1.0, 0.927, 0.952, 1.0, 1.0, 0.89, 0.951, 0.943, 0.921, 0.931, 1.0, 0.953, 0.975, 0.951,
                   0.974, 0.975, 0.952, 0.976, 0.976, 0.986, 1.0, 1.047, 1.0, 0.926, 0.952, 0.785, 1.0]
# A15 "reproduce the real performances more": 80 % of the way (was 50 %)
REF_TEMPO_ON = os.environ.get("JERUSALEM_REF_TEMPO", "1") != "0"


def _anchor_bpm(beat: float) -> float:
    pts = [((b - 1) * BAR_BEATS + bb, t) for b, bb, t in TEMPO_ANCHORS]
    if beat <= pts[0][0]:
        return pts[0][1]
    for (b0, t0), (b1, t1) in zip(pts, pts[1:]):
        if b0 <= beat <= b1:
            if b1 == b0:
                return t1
            u = (beat - b0) / (b1 - b0)
            return t0 + (t1 - t0) * u
    return pts[-1][1]


def bpm_at(beat: float) -> float:
    bpm = _anchor_bpm(beat)
    if REF_TEMPO_ON:
        centres = np.arange(len(REF_TEMPO_SCALE)) * BAR_BEATS + BAR_BEATS / 2
        bpm *= float(np.interp(beat, centres, REF_TEMPO_SCALE))
    return bpm


class TempoMap:
    def __init__(self, total_beats: float, step: float = 1 / 48):
        self.step = step
        n = int(math.ceil(total_beats / step)) + 8
        beats = np.arange(n + 1) * step
        sec_per_beat = 60.0 / np.array([bpm_at(b + step / 2) for b in beats])
        self.beats = beats
        self.secs = np.concatenate([[0.0], np.cumsum(sec_per_beat[:-1] * step)]) + PREROLL

    def t(self, beat: float) -> float:
        return float(np.interp(beat, self.beats, self.secs))


# --------------------------------------------------------------------------
# score loading
# --------------------------------------------------------------------------
@dataclass
class Note:
    voice: str
    start: float            # beats from bar 1 beat 0
    dur: float              # beats (ties merged)
    pitches: list[int]      # concert MIDI pitches
    arts: list[str]
    slur_start: bool = False
    slur_end: bool = False
    in_slur: bool = False
    bar: int = 0


@dataclass
class VoiceData:
    vid: str
    notes: list[Note] = field(default_factory=list)
    marks: list[tuple[float, str]] = field(default_factory=list)  # (beat, mark)


def load_score() -> dict[str, VoiceData]:
    pages = sorted(TRANS.glob("page_*.txt"), key=lambda p: int(p.stem.split("_")[1]))
    raw: dict[str, dict] = {}
    for p in pages:
        for vid, bars in parse_file(p).items():
            raw.setdefault(vid, {}).update(bars)
    all_bars = sorted({b for v in raw.values() for b in v})
    # page turns: each page was transcribed separately, so a curve leaving the
    # last note of a page towards the SAME pitch was written as a slur start.
    # A curve joining identical pitches across the turn is a tie.
    for vid, bars in raw.items():
        for b in PAGE_TURNS:
            a, c = bars.get(b), bars.get(b + 1)
            if a is None or c is None or a.same_as_1 or c.same_as_1 or not a.events or not c.events:
                continue
            last, first = a.events[-1], c.events[0]
            if (last.kind == first.kind == "note" and last.slur_start and not last.tie
                    and sorted(last.pitches) == sorted(first.pitches)):
                last.tie = True
                last.slur_start = False
                first.slur_start = True if not first.slur_end else first.slur_start
    voices: dict[str, VoiceData] = {}
    for vid in sorted(raw, key=lambda v: (STAVES.index(v.split(".")[0]), v)):
        staff = vid.split(".")[0]
        tr = STAFF[staff]["tr"]
        vd = VoiceData(vid)
        pending_tie: Note | None = None
        in_slur = False
        for bnum in all_bars:
            bar = raw[vid].get(bnum)
            if bar is not None and bar.same_as_1:
                bar = raw.get(f"{staff}.1", {}).get(bnum)
            if bar is None:
                pending_tie = None
                continue
            pos = Fraction(0)
            for ev in bar.events:
                beat = float((bnum - 1) * BAR_BEATS + pos)
                for m in ev.marks:
                    vd.marks.append((beat, m))
                if ev.kind == "rest":
                    pending_tie = None
                    pos += ev.dur
                    continue
                pitches = [p + tr for p in ev.pitches]
                if pending_tie is not None and sorted(pending_tie.pitches) == sorted(pitches):
                    pending_tie.dur += float(ev.dur)
                    pending_tie.arts = sorted(set(pending_tie.arts) | set(ev.arts))
                    if ev.slur_start and not ev.slur_end:
                        in_slur = True
                        pending_tie.in_slur = True
                    if ev.slur_end:
                        pending_tie.slur_end = True
                        in_slur = False
                    pending_tie = pending_tie if ev.tie else None
                    pos += ev.dur
                    continue
                if ev.slur_start:
                    in_slur = True
                n = Note(vid, beat, float(ev.dur), pitches, list(ev.arts),
                         slur_start=ev.slur_start, slur_end=ev.slur_end,
                         in_slur=in_slur, bar=bnum)
                if ev.slur_end:
                    in_slur = False
                vd.notes.append(n)
                pending_tie = n if ev.tie else None
                pos += ev.dur
            for m in bar.trailing_marks:
                vd.marks.append((float(bnum * BAR_BEATS), m))
        voices[vid] = vd
    return voices


# --------------------------------------------------------------------------
# dynamics
# --------------------------------------------------------------------------
def level_curve(vd: VoiceData, staff_default: float, total_beats: float, res: float = 1 / 16):
    """piecewise-linear dynamic level (dB, ff = 0) sampled every `res` beats"""
    grid = np.arange(0, total_beats + 4, res)
    lev = np.full_like(grid, np.nan)
    marks = sorted(vd.marks)
    explicit = [(b, DYN_DB[m]) for b, m in marks if m in DYN_DB]
    base = explicit[0][1] if explicit else staff_default
    # 1) step function of explicit dynamics
    cur = base
    idx = 0
    for i, g in enumerate(grid):
        while idx < len(explicit) and explicit[idx][0] <= g + 1e-9:
            cur = explicit[idx][1]
            idx += 1
        lev[i] = cur
    # 2) ramps: hairpins and cresc./dim.
    RAMPS = ("<", ">", "cresc", "dim", "dim.", "decresc")
    ramp_marks = [(b, m) for b, m in marks if m in RAMPS]
    for k, (b0, m) in enumerate(ramp_marks):
        later = [b for b, mm in marks if b > b0 + 1e-6 and (mm in DYN_DB or mm in RAMPS)]
        nxt_explicit = [(b, v) for b, v in explicit if b > b0 + 1e-6]
        is_text = m in ("cresc", "dim", "dim.", "decresc")
        max_span = 7.5 if is_text else 3.0
        b1 = min([b for b in later] + [b0 + max_span])
        b1 = max(b1, b0 + 0.75)
        i0 = int(round(b0 / res))
        i1 = min(int(round(b1 / res)), len(grid) - 1)
        if i1 <= i0:
            continue
        start = lev[i0]
        up = m in ("<", "cresc")
        target = None
        if nxt_explicit and nxt_explicit[0][0] <= b0 + max_span + 1.5:
            tv = nxt_explicit[0][1]
            if (up and tv > start) or (not up and tv < start):
                target = tv
        if target is None:
            delta = (5.0 if is_text else 3.5)
            if not up:
                # a '>' right after a '<' swell returns to the pre-swell level
                prev = [mm for bb, mm in ramp_marks[:k] if b0 - bb <= 3.0]
                delta = (3.5 if prev and prev[-1] == "<" else delta)
            target = start + (delta if up else -delta)
        seg = np.linspace(start, target, i1 - i0 + 1)
        lev[i0:i1 + 1] = seg
        # hold the reached level until the next explicit dynamic
        nb = nxt_explicit[0][0] if nxt_explicit else total_beats + 4
        j1 = min(int(round(nb / res)), len(grid))
        if j1 > i1 + 1:
            hold_val = target
            # '>' after '<' returns; text cresc. holds
            lev[i1 + 1:j1] = np.where(np.isnan(lev[i1 + 1:j1]), hold_val, hold_val)
    return grid, lev


# A25: the ~1-beat smoothing of the level curve (perform) also reached back into the rest
# before an entry, where the curve holds the voice's previous dynamic: at the Countenance
# pickup (12.2.5) the wind doublings' first E started 5.5-6.9 dB over their own level
# (Fl 1 / Fl 2 / Ob 2, coming from the intro's f) and fell to it within the note, Hn 3 +1.9;
# Cl 2 and the bassoons, starting the new phrase straight after the last one (5 dB louder),
# +2.3 -- the "strong first E with all kinds of sounds in it" of A23.
# A26 (asked after A25: "fix the other entries too"): the same held for 33 more entries
# after a rest (Ob 1 8.2.5 +4.0, Hn 1 9.3 +4.4, Tb 27.2.5 +4.3 ...), and the other way round
# the last notes before a rest were pulled towards the next entry's dynamic.  ->
#  - each stretch of sound (notes with no rest of ENTRY_REST_BEATS or more between them) is
#    smoothed on its own, its first and last values held outward (smooth's edge padding);
#  - in a rest the curve holds the stretch's last value (the release tail), eases over to the
#    next entry's value in up to ENTRY_RAMP_BEATS (a26t1 switched at once: the organ's tail fell
#    13 dB in 0.3 s at 16.2) and has it ENTRY_SWITCH_BEATS before the entry, so the CC its
#    attack reads is its own (CCs are written every 1/8 beat, then smoothed over +-1/8 beat).
#  - straight after a note, at ENTRY_HOLD_AT only (A25): a note that starts a phrase (not a
#    slur's continuation), where the smoothing raised its start, gets the curve as if its own
#    level had been there before (the previous note is left as it was; where the smoothing
#    lowered an onset -- Vc / Cb / Hn 1 swelling in at 12.2.5 -- it stays).
# JERUSALEM_ENTRY_SPLIT=0: A25 (the rest rule at ENTRY_HOLD_AT only).
ENTRY_HOLD_AT = [(12, 2.5)]
ENTRY_SPLIT_ON = os.environ.get("JERUSALEM_ENTRY_SPLIT", "1") != "0"
ENTRY_REST_BEATS = 0.25
ENTRY_SWITCH_BEATS = 0.25
ENTRY_RAMP_BEATS = 1.0


def stretches(notes) -> list[list[float]]:
    out: list[list[float]] = []
    for m in sorted(notes, key=lambda m: m.start):
        a, b = m.start, m.start + m.dur
        if out and a < out[-1][1] + ENTRY_REST_BEATS:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def smooth_level(x: np.ndarray, notes, n: int = 17, res: int = 16) -> np.ndarray:
    y = smooth(x, n)
    if ENTRY_SPLIT_ON and notes:
        z = y.copy()
        segs = [(int(round(a * res)), min(len(x), max(int(round(b * res)), int(round(a * res)) + 1)))
                for a, b in stretches(notes)]
        segs = [(i0, i1) for i0, i1 in segs if i0 < len(x)]
        for i0, i1 in segs:
            z[i0:i1] = smooth(x[i0:i1], n)
        sw = int(round(ENTRY_SWITCH_BEATS * res))
        rl = int(round(ENTRY_RAMP_BEATS * res))
        z[:segs[0][0]] = z[segs[0][0]]
        for (p0, p1), (i0, i1) in zip(segs, segs[1:]):
            k = max(p1, i0 - sw)            # from here on: the entry's own level
            r = max(p1, k - rl)             # the release tail eases over to it from here
            z[p1:r] = z[p1 - 1]
            if k > r:
                z[r:k] = z[p1 - 1] + (z[i0] - z[p1 - 1]) * (np.arange(k - r) + 1) / (k - r + 1)
            z[k:i0] = z[i0]
        z[segs[-1][1]:] = z[segs[-1][1] - 1]
        y = z
    for b, t in ENTRY_HOLD_AT:
        s = (b - 1) * BAR_BEATS + (t - 1)
        if not any(abs(m.start - s) < 1e-6 and (not m.in_slur or m.slur_start) for m in notes):
            continue
        prev_end = max([m.start + m.dur for m in notes if m.start < s - 1e-6] + [-1e9])
        i = int(round(s * res))
        xh = x.copy()
        if prev_end <= s - ENTRY_REST_BEATS:
            if not ENTRY_SPLIT_ON:          # (with the split, already so)
                i0 = max(0, int(round(prev_end * res)), i - res)
                xh[i0:i] = x[i]
                y[i0:] = smooth(xh, n)[i0:]
        else:
            xh[max(0, i - res):i] = x[i]
            y[i:] = np.minimum(y[i:], smooth(xh, n)[i:])
    return y


def smooth(x: np.ndarray, n: int) -> np.ndarray:
    if n <= 1:
        return x
    k = np.hanning(n)
    k /= k.sum()
    pad = np.pad(x, (n // 2, n - 1 - n // 2), mode="edge")
    return np.convolve(pad, k, mode="valid")


# --------------------------------------------------------------------------
# performance rendering
# --------------------------------------------------------------------------
@dataclass
class PNote:
    on: float
    off: float
    pitch: int
    vel: int
    xin: float = -1.0       # A21 legato: the note's audible start (its attack is hidden), s
    xout: float = -1.0      # A21 legato: where the next slurred note takes over, s
    xfrom: int = -1         # A21 legato glide: the pitch the hidden note comes from
    xto: int = -1           # A21 legato glide: the pitch the handing-over note goes to


@dataclass
class Job:
    name: str
    preset: str
    stem: str
    voice: str
    notes: list[PNote] = field(default_factory=list)
    cc1: list[tuple[float, int]] = field(default_factory=list)
    bend: int = 0
    gain_curve: list[tuple[float, float]] = field(default_factory=list)  # (sec, dB) post gain
    ctl: int = 1                                                         # dynamics controller
    level: list[tuple[float, float]] = field(default_factory=list)       # BBC: (sec, dB re ff)
    boosts: list[tuple[float, float, float]] = field(default_factory=list)  # BBC: merged unisons
    cc_extra: list[tuple[float, int, int]] = field(default_factory=list)  # SSO: (sec, controller, value)
    musicxml: str = ""                                                   # Muse: score to render
    muse_sound: str = ""


# A21 listening note "the missing legato bothers me -- is there a way to make
# a library without legato samples play legato?"  SSO / BBC SO Discover have
# no legato transitions: every slurred note starts with its own bow attack
# (70-120 ms overlaps only blur it).  The usual scripted fake legato (HISE
# "Synthetic Legato", Kontakt legato scripts: sample start offset + crossfade)
# done offline: a slurred note is struck LEGATO_PRE_S early in a lane of its
# own (render.split_lanes) and stays silent until the transition, where it
# crossfades with the previous note (render.legato_gain) -- its attack is
# never heard, the line does not dip, the room in the samples is already
# built up.  Strings only (the SSO main and the BBC layer).  0: off (A20).
LEGATO_ON = os.environ.get("JERUSALEM_LEGATO", "1") != "0"
# A22 (DTM-orchestra tips: "fluid woodwind lines need legato") -> the winds and brass too
# (JERUSALEM_LEGATO_FAMS=strings for A21g)
LEGATO_FAMS = set(os.environ.get("JERUSALEM_LEGATO_FAMS", "strings,wood,brass").split(","))
# a21t1 (0.25 s): the hidden SSO note was still growing (Vn I, median 2.6 dB
# under the outgoing note right after the crossfade; SSO longs settle at
# ~0.4-0.5 s) -> 0.45 s, and render.legato_mix matches the levels
LEGATO_PRE_S = 0.45
LEGATO_TAIL_S = 0.25    # the previous note is held this long past the transition (faded out there)
# A21 listening note "the staccato on 'sol fa mi' in the strings' last bar
# stands out": bar 40 is a Ritenuto (37-50 bpm, 16ths ~0.4 s); the short
# samples came out 4 dB (Vn I) / 7-8 dB (Fl) over the notes around them ->
# the dots there are played portato (sustained, slightly separated)
RIT_PORTATO_BARS = {40}


def vel_for_attack(att: float, fam: str) -> int:
    a = ATTACK_MAX[fam]
    att = min(max(att, 0.0), a)
    return int(round(63.0 * (1.0 - att / a)))


def perform(voices: dict[str, VoiceData]):
    rng = random.Random(SEED)
    nrng = np.random.default_rng(SEED)
    total_beats = N_BARS * BAR_BEATS
    tm = TempoMap(total_beats + 6)
    global TUNE_AT
    TUNE_AT = phrase_tune(voices)
    jobs: list[Job] = []
    for vid, vd in voices.items():
        staff, vno = vid.split(".")
        cfg = STAFF[staff]
        fam = cfg["fam"]
        if not vd.notes:
            continue
        bbc = sources.is_bbc(cfg["preset"])
        sso = sources.is_sso(cfg["preset"])      # A17: SSO takes the BBC path (dB level, overlaps)
        bias, tsd, overlap, vsd = HUMAN[fam]
        second = vno == "2"
        if second:  # 2nd player: a little later, slightly detuned
            bias += 0.009
        default = DYN_DB["mf"]
        if not any(m in DYN_DB for _, m in vd.marks):
            other = voices.get(f"{staff}.1")
            if other is not None and other is not vd:
                vd.marks = sorted(vd.marks + [(b, m) for b, m in other.marks])
        grid, lev = level_curve(vd, default, total_beats)
        if fam != "timp":
            lev = lev + level_edit_curve(vid, grid)
        notes = sorted(vd.notes, key=lambda n: n.start)

        # phrase shaping: inside a slur lean towards the top note, taper the end
        shape = np.zeros_like(lev)
        if fam != "timp":
            for i, n in enumerate(notes):
                if n.slur_start:
                    grp = [n]
                    for m in notes[i + 1:]:
                        grp.append(m)
                        if m.slur_end or not m.in_slur:
                            break
                    if len(grp) >= 2:
                        top = max(max(g.pitches) for g in grp)
                        for g in grp:
                            i0, i1 = int(g.start * 16), int((g.start + g.dur) * 16)
                            hi = (max(g.pitches) - (top - 12)) / 12.0
                            shape[i0:i1] += 1.2 * max(0.0, min(1.0, hi))
                        last = grp[-1]
                        i0, i1 = int(last.start * 16), int((last.start + last.dur) * 16)
                        if i1 > i0:
                            shape[i0:i1] -= np.linspace(0, 1.8, i1 - i0)
        lev_db = smooth_level(lev + shape, notes)   # A15: ~1 beat (was 9 = 0.56 beat): changes run on, not in steps

        main = Job(f"{vid}", cfg["preset"], cfg["stem"], vid)
        stac = Job(f"{vid}_stacc", cfg["preset"] + "_stacc", cfg["stem"], vid)
        # A7: BBC SO section layered under the VPO3 strings (sources.LAYER_SETS)
        lay_preset = sources.layer_preset(staff)
        lmain = Job(f"{vid}_bbc", lay_preset, cfg["stem"] + "_BBC", vid) if lay_preset else None
        lstac = Job(f"{vid}_bbc_stacc", lay_preset + "_stacc", cfg["stem"] + "_BBC", vid) if lay_preset else None
        if second:
            cents = 4 if STAVES.index(staff) % 2 == 0 else -4
            main.bend = stac.bend = int(cents / 200.0 * 8192)
            if lmain:
                lmain.bend = lstac.bend = main.bend

        made: dict[int, tuple] = {}     # A21: note index -> (main PNotes, layer PNotes, slurs on)
        for i, n in enumerate(notes):
            nxt = notes[i + 1] if i + 1 < len(notes) else None
            end_beat = n.start + n.dur
            t_on = tm.t(n.start)
            t_end = tm.t(end_beat)
            dur_s = t_end - t_on
            gap_to_next = (nxt.start - end_beat) if nxt else 99
            legato = n.in_slur and not n.slur_end and nxt is not None and gap_to_next < 1e-6 and nxt.in_slur
            if fam == "choir":
                legato = nxt is not None and gap_to_next < 1e-6
            arts = set(n.arts)
            stacc = "stc" in arts and fam not in ("timp", "choir", "organ")
            # dots under a slur = portato (bars 6-7 "up-on Eng-land's"): a
            # sustained, gently separated note -- the staccato samples there
            # came out ~10 dB over the neighbouring notes (A6, Vn I)
            portato = stacc and (n.in_slur or getattr(n, "bar", None) in RIT_PORTATO_BARS)
            if portato:
                stacc = False
                legato = False
            lvl = float(np.interp(n.start, grid, lev_db))
            # ---------------- length ----------------
            # v2 lengths: v1 shortened every slur end / detached note by up to
            # 120 ms and stopped staccatos after <= 0.3 s, which (with the too
            # short releases) chopped phrase ends.  Now: a bow change / tongued
            # re-articulation is a small gap, notes before rests get their full
            # value, staccato samples decay by themselves, and the last note of
            # each part is held a little into the cut-off.
            sep = {"strings": 0.035, "choir": 0.03}.get(fam, 0.06)
            if fam == "timp":
                off = t_end if "tr" in arts else t_on + max(0.25, dur_s * 0.9)
            elif stacc:
                off = t_on + max(0.20, min(0.55 * dur_s, 0.45))
            elif portato:
                off = t_end - min(0.09, 0.25 * dur_s)
            elif legato:
                off = t_end + overlap
            elif nxt is None:
                off = t_end + 0.25
            elif "ten" in arts:
                off = t_end - (0.01 if gap_to_next < 1e-6 else -0.06)
            elif gap_to_next < 1e-6:
                off = t_end - min(sep, 0.1 * dur_s)
            else:
                off = t_end + 0.06
            off_bbc = off
            if not stacc and fam in ("brass", "strings", "wood") and nxt is not None and gap_to_next < 1e-6:
                off_bbc = max(off, t_end + (BBC_SLUR_OVERLAP if legato else BBC_TONGUE_OVERLAP))
            breath = BREATHS.get(round(end_beat, 4)) if BREATHS_ON else None
            if (breath and fam != "timp" and not stacc and nxt is not None and gap_to_next < 1e-6
                    and max(n.pitches) % 12 == TUNE_AT.get(round(end_beat, 4), -1)
                    and dur_s > 3 * breath * BREATH_SCALE):
                off = off_bbc = t_end - breath * BREATH_SCALE    # A15: the tune breathes
                legato = False
            # ---------------- velocity (articulation) ----------------
            prev = notes[i - 1] if i > 0 else None
            connected_from_prev = (prev is not None and abs(prev.start + prev.dur - n.start) < 1e-6
                                   and prev.in_slur and not prev.slur_end and n.in_slur)
            if fam == "choir":
                connected_from_prev = prev is not None and abs(prev.start + prev.dur - n.start) < 1e-6
            dyn01 = min(1.0, max(0.0, (lvl - DYN_DB["p"]) / (DYN_DB["ff"] - DYN_DB["p"])))
            if fam == "timp":
                vel = int(round(127 * 10 ** ((lvl - 3.0) / 40.0)))
                if "acc" in arts:
                    vel += 10
            elif fam == "organ":  # no velocity dynamics on an organ; level = post gain curve
                vel = 100
            elif stacc and bbc:   # BBC shorts: velocity is pure gain -> fixed, CC11 = dynamics
                vel = sources.BBC_SHORT_VEL + (12 if ("acc" in arts or "marc" in arts) else 0)
            elif stacc:
                vel = 70 + int(40 * dyn01)
            elif "acc" in arts or "marc" in arts:
                vel = 92 + int(22 * dyn01)
            elif portato:
                vel = 58 + int(6 * dyn01)
            elif connected_from_prev:
                att = min(0.20, 0.22 * dur_s)
                vel = vel_for_attack(att, fam)
            elif "ten" in arts:
                vel = 58 + int(6 * dyn01)
            else:
                # fresh entry: soft dynamics bloom in, loud ones bite
                if dyn01 < 0.45:
                    vel = vel_for_attack(0.10 - 0.15 * dyn01, fam)
                else:
                    vel = 60 + int(16 * dyn01)
            vel += int(round(nrng.normal(0, vsd)))
            vel = int(min(127, max(1, vel)))
            # ---------------- timing ----------------
            jitter = float(np.clip(nrng.normal(0, tsd), -2.5 * tsd, 2.5 * tsd))
            on = t_on + bias + jitter
            off = off + bias + jitter * 0.5
            off_bbc = off_bbc + bias + jitter * 0.5
            if fam == "timp" and "tr" in arts:
                pitches = [p + 24 for p in n.pitches]       # VPO roll layer
            else:
                pitches = n.pitches
            target = stac if stacc else main
            off_main = off_bbc if (bbc or sso) else off          # both already carry bias + jitter
            # A21 legato: hide this note's attack if the previous note slurs into it
            leg_ok = LEGATO_ON and fam in LEGATO_FAMS and not stacc
            hide = leg_ok and connected_from_prev and (i - 1) in made and made[i - 1][2]
            mine_main, mine_lay = [], []
            for k, p in enumerate(sorted(pitches)):
                spread = (k * 0.004 + rng.uniform(0, 0.004)) if len(pitches) > 1 else 0.0
                pre = LEGATO_PRE_S if (hide and (bbc or sso)) else 0.0
                pn = PNote(on + spread - pre, max(on + spread + 0.06, off_main), p, vel)
                if pre:
                    pn.xin = on + spread
                target.notes.append(pn)
                mine_main.append(pn)
            if lmain is not None:
                ltarget = lstac if stacc else lmain
                lvel = sources.BBC_SHORT_VEL + (12 if ("acc" in arts or "marc" in arts) else 0) if stacc else 64
                off_l = off_bbc
                for k, p in enumerate(sorted(pitches)):
                    spread = (k * 0.004 + rng.uniform(0, 0.004)) if len(pitches) > 1 else 0.0
                    pre = LEGATO_PRE_S if hide else 0.0
                    pn = PNote(on + spread - pre, max(on + spread + 0.06, off_l), p, lvel)
                    if pre:
                        pn.xin = on + spread
                    ltarget.notes.append(pn)
                    mine_lay.append(pn)
            if hide:      # the previous note hands over here
                pm, pl, _ = made[i - 1]
                prev_p = sorted({q.pitch for q in pm + pl})
                for q in mine_main + mine_lay:
                    if q.xin >= 0:
                        q.xfrom = min(prev_p, key=lambda v: abs(v - q.pitch))
                for q in (pm if (bbc or sso) else []) + pl:
                    q.xout = on
                    q.xto = min(pitches, key=lambda v: abs(v - q.pitch))
                    q.off = max(q.off, on + LEGATO_TAIL_S)
            if leg_ok:
                made[i] = (mine_main, mine_lay, legato)

        # avoid same-key overlaps (a note-off would kill the re-struck note);
        # BBC jobs are rendered in non-overlapping lanes (render.split_lanes)
        for job in (main, stac, lmain, lstac):
            if job is None:
                continue
            job.notes.sort(key=lambda x: (x.on, x.pitch))
            if sources.is_bbc(job.preset) and not job.preset.endswith("_stacc"):
                continue
            if any(pn.xin >= 0 or pn.xout >= 0 for pn in job.notes):
                continue        # A21: legato jobs are rendered in lanes too
            last_by_key: dict[int, PNote] = {}
            for pn in job.notes:
                pv = last_by_key.get(pn.pitch)
                if pv is not None and pv.off > pn.on - 0.015:
                    pv.off = max(pv.on + 0.05, pn.on - 0.015)
                last_by_key[pn.pitch] = pn

        # ---------------- CC1 / gain curves ----------------
        n_chord = np.ones_like(lev_db)
        for n in notes:
            if len(n.pitches) > 1 and fam == "strings":
                i0, i1 = int(n.start * 16), int((n.start + n.dur) * 16)
                n_chord[i0:i1] = len(n.pitches)
        chord_comp = -10 * np.log10(n_chord) * 0.6  # divisi: thinner per note
        lev_total = smooth(lev_db + chord_comp, 5)
        if fam == "timp":
            # no CC volume in the timpani patch: post-render gain curve,
            # relative to the level each note was struck at
            ref = np.zeros_like(lev_total)
            cur = lev_total[0]
            for n in notes:
                i0 = int(n.start * 16)
                ref[i0:] = float(np.interp(n.start, grid, lev_db))
            rel = lev_total - ref
            for b, g in zip(grid[::2], rel[::2]):
                main.gain_curve.append((tm.t(float(b)), float(g)))
        elif fam == "organ":
            # GeneralUser pipe organ (sfizz): CC1 is vibrato there, so the
            # level is a post-render gain curve, 0 dB at mf (= calibration)
            for b, L in zip(grid[::2], lev_total[::2]):
                main.gain_curve.append((tm.t(float(b)), float(L - DYN_DB["mf"])))
            main.ctl = 11
            main.cc1 = [(0.0, 127)]
        elif bbc or sso:
            # BBC SO (and SSO, A17): keep the level in dB; converted to CC11 after unisons
            # are merged across lines (sources.level_points_to_cc)
            wobble_phase = rng.uniform(0, 6.28)
            for b, L in zip(grid[::2], lev_total[::2]):
                tsec = tm.t(float(b))
                wob = 0.6 * math.sin(2 * math.pi * 0.21 * tsec + wobble_phase)  # breathing
                main.level.append((tsec, float(L + wob)))
                stac.level.append((tsec, float(L + wob)))
                if lmain is not None:       # A17: a BBC layer under SSO gets the same level
                    lmain.level.append((tsec, float(L + wob)))
                    lstac.level.append((tsec, float(L + wob)))
        else:
            G = GAIN_CC1[sources.base_preset(cfg["preset"])]
            last = None
            wobble_phase = rng.uniform(0, 6.28)
            for b, L in zip(grid[::2], lev_total[::2]):
                tsec = tm.t(float(b))
                wob = 0.6 * math.sin(2 * math.pi * 0.21 * tsec + wobble_phase)  # breathing
                cc = int(round(CC_AT_FF + (L + wob) * 127.0 / G))
                cc = max(0, min(127, cc))
                if lmain is not None:       # BBC layer: the same level in dB (CC11 later)
                    lmain.level.append((tsec, float(L + wob)))
                    lstac.level.append((tsec, float(L + wob)))
                if cc != last:
                    main.cc1.append((tsec, cc))
                    stac.cc1.append((tsec, cc))
                    last = cc
        # final note of the part: lift off the fermata with a short taper
        # (-5 dB over the last 0.6 s) instead of stopping at full level
        if fam not in ("timp", "organ") and main.cc1 and notes:
            last = notes[-1]
            t1 = tm.t(last.start + last.dur) + 0.25
            t0 = t1 - 0.85
            G = GAIN_CC1[sources.base_preset(cfg["preset"])]
            base = [v for t, v in main.cc1 if t <= t0]
            v0 = base[-1] if base else main.cc1[0][1]
            ramp = [(t0 + k * 0.05, int(round(v0 - (5.0 * 127.0 / G) * min(1.0, k * 0.05 / 0.6))))
                    for k in range(int(0.85 / 0.05) + 1)]
            main.cc1 = [(t, v) for t, v in main.cc1 if t < t0] + [(t, max(0, v)) for t, v in ramp]
        for lj in ([main] if (bbc or sso) else []) + ([lmain] if lmain is not None else []):
            if not (lj.level and notes):     # same -5 dB / 0.6 s taper, in dB
                continue
            last = notes[-1]
            t1 = tm.t(last.start + last.dur) + 0.25
            t0 = t1 - 0.85
            base = [v for t, v in lj.level if t <= t0]
            v0 = base[-1] if base else lj.level[0][1]
            ramp = [(t0 + k * 0.05, v0 - 5.0 * min(1.0, k * 0.05 / 0.6)) for k in range(int(0.85 / 0.05) + 1)]
            lj.level = [(t, v) for t, v in lj.level if t < t0] + ramp
        for job in (main, stac, lmain, lstac):
            if job is not None and job.notes:
                jobs.append(job)
    merged = sources.merge_unisons(jobs)
    jobs = [j for j in jobs if j.notes]
    for job in jobs:
        if sources.is_bbc(job.preset):
            job.ctl = 11
            job.cc1 = sources.level_points_to_cc(job)
        elif sources.is_sso(job.preset):        # A17: CC1 (layer + level) and CC11 (the rest)
            cc1, cc11, vels = sources.level_points_to_sso(job)
            job.ctl = 1
            job.cc1 = cc1
            job.cc_extra = [(t, 11, v) for t, v in cc11]
            for i, v in vels:
                job.notes[i].vel = v
    if merged:
        print("merged unisons (BBC sections):", {k: v for k, v in merged.items() if v})
    return jobs, tm


# --------------------------------------------------------------------------
# MIDI writers
# --------------------------------------------------------------------------
TPQ = 960
ABS_BPM = 120.0  # absolute-time job MIDI: 1 beat = 0.5 s


def sec_to_tick(t: float) -> int:
    return int(round(t * (ABS_BPM / 60.0) * TPQ))


def write_job_midi(job: Job, path: Path):
    mid = mido.MidiFile(ticks_per_beat=TPQ)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(ABS_BPM), time=0))
    tr.append(mido.MetaMessage("track_name", name=job.name, time=0))
    ev = []
    if job.bend:
        ev.append((0, 0, mido.Message("pitchwheel", pitch=job.bend)))
    first = job.cc1[0][1] if job.cc1 else 100
    if job.ctl != 1 and sources.is_bbc(job.preset):
        # BBC SO: CC1 (dynamics, gain-only in Discover) held at max.  Not for
        # the GeneralUser organ (ctl 11 too): CC1 is its vibrato (8.2 Hz, up to
        # 50 cents) -- A5-A7 had it full on, heard as the organ "warbling"
        ev.append((0, 0, mido.Message("control_change", control=1, value=127)))
    ev.append((0, 1, mido.Message("control_change", control=job.ctl, value=first)))
    for t, v in job.cc1:
        ev.append((sec_to_tick(t), 1, mido.Message("control_change", control=job.ctl, value=v)))
    for t, c, v in job.cc_extra:
        ev.append((sec_to_tick(t), 1, mido.Message("control_change", control=c, value=v)))
    for n in job.notes:
        ev.append((sec_to_tick(n.on), 3, mido.Message("note_on", note=n.pitch, velocity=n.vel)))
        ev.append((sec_to_tick(n.off), 2, mido.Message("note_off", note=n.pitch, velocity=0)))
    ev.sort(key=lambda e: (e[0], e[1]))
    now = 0
    for tick, _, msg in ev:
        msg.time = tick - now
        now = tick
        tr.append(msg)
    tr.append(mido.MetaMessage("end_of_track", time=TPQ))
    mid.save(path)


def write_score_midi(voices: dict[str, VoiceData], tm: TempoMap, path: Path):
    """clean concert-pitch score MIDI with a real tempo map (for GM baseline)"""
    mid = mido.MidiFile(ticks_per_beat=TPQ)
    conductor = mido.MidiTrack()
    mid.tracks.append(conductor)
    conductor.append(mido.MetaMessage("track_name", name="Jerusalem (Parry) - conductor", time=0))
    conductor.append(mido.MetaMessage("time_signature", numerator=3, denominator=4, time=0))
    conductor.append(mido.MetaMessage("key_signature", key="D", time=0))
    last = 0
    for k in range(0, N_BARS * BAR_BEATS * 4 + 1):
        beat = k / 4
        bpm = bpm_at(beat)
        tick = int(beat * TPQ)
        conductor.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=tick - last))
        last = tick
    ch_map = {}
    ch = 0
    for vid, vd in voices.items():
        staff = vid.split(".")[0]
        if staff not in ch_map:
            ch_map[staff] = 9 if staff == "timp" else (ch if ch != 9 else ch + 1)
            if staff != "timp":
                ch = ch_map[staff] + 1
        c = ch_map[staff] if staff != "timp" else 15
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        tr.append(mido.MetaMessage("track_name", name=f"{STAFF[staff]['name']} [{vid}]", time=0))
        tr.append(mido.Message("program_change", channel=c, program=STAFF[staff]["gm"] - 1, time=0))
        grid, lev = level_curve(vd, DYN_DB["mf"], N_BARS * BAR_BEATS)
        ev = []
        for n in vd.notes:
            lvl = float(np.interp(n.start, grid, lev))
            vel = int(min(127, max(20, 127 * 10 ** ((lvl - 2) / 40))))
            for p in n.pitches:
                ev.append((int(n.start * TPQ), 1, mido.Message("note_on", channel=c, note=p, velocity=vel)))
                ev.append((int((n.start + n.dur) * TPQ) - 10, 0, mido.Message("note_off", channel=c, note=p, velocity=0)))
        ev.sort(key=lambda e: (e[0], e[1]))
        now = 0
        for tick, _, msg in ev:
            msg.time = tick - now
            now = tick
            tr.append(msg)
    mid.save(path)


def write_performance_midi(jobs: list[Job], path: Path):
    mid = mido.MidiFile(ticks_per_beat=TPQ)
    head = mido.MidiTrack()
    mid.tracks.append(head)
    head.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(ABS_BPM), time=0))
    for i, job in enumerate(jobs):
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        c = i % 16
        if c == 9:
            c = 10
        src = f"{job.preset} (BBC SO Discover)" if sources.is_bbc(job.preset) else f"{job.preset}.sfz"
        tr.append(mido.MetaMessage("track_name", name=f"{job.name} -> {src}", time=0))
        ev = [(sec_to_tick(t), 1, mido.Message("control_change", channel=c, control=job.ctl, value=v)) for t, v in job.cc1]
        if job.ctl != 1 and sources.is_bbc(job.preset):   # not the organ (CC1 = its vibrato)
            ev.insert(0, (0, 0, mido.Message("control_change", channel=c, control=1, value=127)))
        for n in job.notes:
            ev.append((sec_to_tick(n.on), 2, mido.Message("note_on", channel=c, note=n.pitch, velocity=n.vel)))
            ev.append((sec_to_tick(n.off), 0, mido.Message("note_off", channel=c, note=n.pitch, velocity=0)))
        ev.sort(key=lambda e: (e[0], e[1]))
        now = 0
        for tick, _, msg in ev:
            msg.time = tick - now
            now = tick
            tr.append(msg)
    mid.save(path)


def muse_jobs(voices: dict[str, VoiceData], jobs: list[Job], tm: TempoMap) -> list[Job]:
    """replace the jobs of Muse-played staves by one MusicXML job per voice
    (Muse performs the notation itself; see muse.py)"""
    staves = sources.muse_staves()
    if not staves:
        return jobs
    import muse
    (MIDI_DIR / "muse").mkdir(parents=True, exist_ok=True)
    for old in (MIDI_DIR / "muse").glob("*.musicxml"):
        old.unlink()
    out, done = [], set()
    merged = {}
    for job in jobs:
        staff = job.voice.split(".")[0]
        if staff not in staves:
            out.append(job)
            continue
        if job.voice in done:
            continue
        done.add(job.voice)
        vd = voices[job.voice]
        notes, boosts = list(vd.notes), []
        v1, v2 = voices.get(f"{staff}.1"), voices.get(f"{staff}.2")
        p1, p2 = muse.STAFF_PRESET[staff]
        if p1 == p2 and v1 is not None and v2 is not None:      # one Muse sound for both players
            keep, b = muse.split_unisons(v1.notes, v2.notes, tm)
            if job.voice == v2.vid:
                notes = keep
                merged[staff] = len(v2.notes) - len(keep)
            else:
                boosts = b
        if not notes:
            continue
        preset = muse.preset_for(job.voice)
        sound, _, name, _ = muse.PRESETS[preset]
        xml = MIDI_DIR / "muse" / f"{job.voice}.musicxml"
        xml.write_text(muse.voice_musicxml(job.voice, notes, vd.marks, N_BARS, bpm_at,
                                           f"Jerusalem (Parry) - {job.voice}"))
        mj = Job(job.voice, preset, job.stem, job.voice)
        mj.notes = [PNote(tm.t(n.start), tm.t(n.start + n.dur), pch, 64) for n in notes for pch in n.pitches]
        mj.gain_curve = muse.gain_curve_from_boosts(boosts, tm.t(N_BARS * BAR_BEATS) + 8) if boosts else []
        mj.musicxml, mj.muse_sound = str(xml.relative_to(ROOT)), name
        out.append(mj)
    if merged:
        print("Muse: 2nd-player unisons merged into player 1 (+3 dB):", merged)
    return out


def main():
    voices = load_score()                      # Parry's score (also the score MIDI)
    played = apply_arrangement(voices)         # + brass melody arrangement
    jobs, tm = perform(played)
    jobs = muse_jobs(played, jobs, tm)
    for vid, (b0, t0), (b1, t1), db, r_in, r_out in (POST_GAIN_EDITS if ARRANGEMENT_ON else []):
        s0, s1 = (b0 - 1) * BAR_BEATS + (t0 - 1), (b1 - 1) * BAR_BEATS + (t1 - 1)
        pts = [(0.0, 0.0), (tm.t(s0 - r_in), 0.0), (tm.t(s0), db), (tm.t(s1), db), (tm.t(s1 + r_out), 0.0),
               (tm.t(N_BARS * BAR_BEATS) + 60.0, 0.0)]
        for j in jobs:
            if j.voice == vid and not j.gain_curve:
                j.gain_curve = pts
    if colour.ON:                              # A19: percussion, harp
        jobs += colour.jobs(played, tm, Job, PNote, level_curve, DYN_DB["mf"], N_BARS * BAR_BEATS)
    JOB_DIR.mkdir(parents=True, exist_ok=True)
    for old in JOB_DIR.glob("*.mid"):
        old.unlink()
    meta = []
    for job in jobs:
        p = JOB_DIR / f"{job.name}.mid"
        write_job_midi(job, p)
        meta.append(dict(name=job.name, preset=job.preset, stem=job.stem, voice=job.voice,
                         midi=str(p.relative_to(ROOT)), notes=len(job.notes),
                         gain_curve=job.gain_curve,
                         tune_cents=round(job.bend * 200.0 / 8192, 2),
                         end=max(n.off for n in job.notes),
                         **({"legato": [[n.on, n.pitch, n.xin, n.xout, n.xfrom, n.xto] for n in job.notes if n.xin >= 0 or n.xout >= 0],
                             "legato_fam": STAFF[job.voice.split(".")[0]]["fam"]}
                            if any(n.xin >= 0 or n.xout >= 0 for n in job.notes) else {}),
                         **(dict(musicxml=job.musicxml, muse_sound=job.muse_sound) if job.musicxml else {})))
    (MIDI_DIR / "jobs.json").write_text(json.dumps(dict(jobs=meta, length_sec=tm.t(N_BARS * BAR_BEATS)), indent=1))
    write_score_midi(voices, tm, MIDI_DIR / "Jerusalem_score_concert.mid")
    write_performance_midi(jobs, MIDI_DIR / "Jerusalem_performance.mid")
    print(f"{len(voices)} voices -> {len(jobs)} render jobs; music ends at {tm.t(N_BARS * BAR_BEATS):.1f}s")
    for j in meta:
        print(f"  {j['name']:12s} {j['preset']:24s} {j['notes']:4d} notes")


if __name__ == "__main__":
    main()
