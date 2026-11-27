#!/usr/bin/env python3
"""
sources.py -- which sample library plays each staff, and the MIDI conventions
that differ between them.

  vpo  : Virtual Playing Orchestra 3 presets via sfizz (Custom-Jerusalem/*.sfz).
         CC1 = dynamics (gain_cc1 slope in build_midi.GAIN_CC1, brass crossfade
         p/f samples), velocity = attack time / articulation.
  bbc  : Spitfire BBC Symphony Orchestra Discover via DawDreamer (bbc.py).
         Measured on this library (2026-11-27):
           * CC1 and CC11 change gain only, timbre unchanged (spectral centroid
             identical at CC1 5..127); CC11 is exactly 20*log10(v/127) dB,
             CC1 only spans ~13.5 dB -> CC1 is held at 127, dynamics via CC11.
           * velocity: no effect on longs; on shorts it is gain (~23 dB, 20->127).
           * pitch bend is ignored -> 2nd-player detune via "Global Tune".
           * the patches are sections (strings, winds a3, horns a4, trumpets
             a3, tenor trombones a3, bass trombones a2): two lines of a staff in
             unison would replay the same samples (comb filtering), so unisons
             are merged into one line with +10*log10(n) dB (merge_unisons).

  muse : Muse Sounds (Muse Hub) rendered by MuseScore Studio from MusicXML
         (muse.py): Muse Woodwinds solo instruments for the winds (Flute 1 /
         Flute 2 / Oboe / Clarinet in Bb / Bassoon).  Notation-driven: the
         dynamics, hairpins, slurs and articulations of the transcription are
         performed by Muse itself; the tempo map is written as tempo marks.

Select with the environment variable JERUSALEM_SOURCES (default "hybrid_muse",
the master since 2026-11-27; "hybrid" = the previous master B).
"""
from __future__ import annotations

import math
import os
from collections import defaultdict

BBC_PRESET = {
    "fl": "bbc_flute", "ob": "bbc_oboe", "cl": "bbc_clarinet", "bn": "bbc_bassoon",
    "hn12": "bbc_horn", "hn34": "bbc_horn", "tp": "bbc_trumpet", "tb": "bbc_trombone",
    "btb": "bbc_basstrombone", "tu": "bbc_tuba",
    "vn1": "bbc_violin1", "vn2": "bbc_violin2", "va": "bbc_viola", "vc": "bbc_cello", "cb": "bbc_bass",
}
# VPO3 preset each BBC preset stands in for (calibration register / target)
BBC_BASE = {
    "bbc_flute": "flute_solo", "bbc_oboe": "oboe_solo", "bbc_clarinet": "clarinet_solo",
    "bbc_bassoon": "bassoon_solo", "bbc_horn": "horn_solo", "bbc_trumpet": "trumpet_solo",
    "bbc_trombone": "trombone_solo", "bbc_basstrombone": "basstrombone_solo",
    "bbc_violin1": "violin1_sec", "bbc_violin2": "violin2_sec", "bbc_viola": "viola_sec",
    "bbc_cello": "cello_sec", "bbc_bass": "bass_sec", "bbc_tuba": "tuba",
}
# SFZ presets that live outside VPO3's Custom-Jerusalem folder
EXTRA_SFZ = {"gu_pipe_organ": "libraries/GeneralUser_GS/sfz/GeneralUser-GS_sf2/000/019_Pipe_Organ.sfz"}
STRINGS = {"vn1", "vn2", "va", "vc", "cb"}
BRASS = {"hn12", "hn34", "tp", "tb", "btb", "tu"}   # "tu": tuba added by the arrangement (BBC only)
WINDS = {"fl", "ob", "cl", "bn"}
SOURCE_SETS = {
    "vpo": set(),                      # = the first (2026-11-27) master
    "hybrid": STRINGS | BRASS,         # BBC strings + brass, VPO3 solo winds + timpani
    "bbc": STRINGS | BRASS | WINDS,    # everything BBC except timpani (VPO roll layer)
    "hybrid_muse": STRINGS | BRASS,
    "vsco_bbclayer": BRASS,            # A10: brass BBC; VSCO + BBC layer elsewhere (VSCO_SETS)    # BBC strings + brass, Muse Woodwinds, VPO3 timpani
    "vpo_bbcbrass": BRASS,             # A's VPO3 performance, brass from BBC SO (A3)
    "vpo_bbclayer": BRASS,             # + BBC SO strings layered under the VPO3 strings (A7)
}
# staves that get a BBC SO section layered under their own (VPO3) part: the
# same performance (timing, lengths, dynamics in CC11), own stems "<stem>_BBC"
LAYER_SETS = {"vpo_bbclayer": STRINGS,
              # A10: VSCO 2 CE plays strings (not the basses: VSCO's is a solo
              # bass), woodwinds and timpani; BBC SO under strings + woodwinds
              "vsco_bbclayer": STRINGS | WINDS}
VSCO_PRESET = {"vn1": "vsco_violin1_sec", "vn2": "vsco_violin2_sec", "va": "vsco_viola_sec", "vc": "vsco_cello_sec",
               "fl": "vsco_flute", "ob": "vsco_oboe", "cl": "vsco_clarinet", "bn": "vsco_bassoon",
               "timp": "vsco_timpani"}
VSCO_SETS = {"vsco_bbclayer": set(VSCO_PRESET)}
VSCO_BASE = {"vsco_violin1_sec": "violin1_sec", "vsco_violin2_sec": "violin2_sec", "vsco_viola_sec": "viola_sec",
             "vsco_cello_sec": "cello_sec", "vsco_flute": "flute_solo", "vsco_oboe": "oboe_solo",
             "vsco_clarinet": "clarinet_solo", "vsco_bassoon": "bassoon_solo", "vsco_timpani": "timpani"}
for _p in list(VSCO_BASE):     # build_vsco.py wrappers (sfizz)
    EXTRA_SFZ[_p] = f"libraries/VSCO_custom/{_p}.sfz"
    if _p != "vsco_timpani":
        EXTRA_SFZ[_p + "_stacc"] = f"libraries/VSCO_custom/{_p}_stacc.sfz"
MUSE_SETS = {"hybrid_muse": WINDS}     # staves played by Muse Sounds (via MuseScore)
MUSE_BASE = {"muse_flute1": "flute_solo", "muse_flute2": "flute_solo", "muse_oboe": "oboe_solo",
             "muse_clarinet": "clarinet_solo", "muse_bassoon": "bassoon_solo"}
SOURCES = os.environ.get("JERUSALEM_SOURCES", "hybrid_muse")  # the master (D) since 2026-11-27
if SOURCES not in SOURCE_SETS:
    raise SystemExit(f"JERUSALEM_SOURCES must be one of {sorted(SOURCE_SETS)}")

# CC11 value that represents ff.  CC11 is linear amplitude, so this leaves
# 20*log10(127/80) = +4.0 dB for fff and merged unisons (a2 = +3 dB).
BBC_FF_CC11 = 80
BBC_SHORT_VEL = 100  # shorts: fixed velocity (+12 accented); level comes from CC11


# organ (A8, organ.py): "gm" = GeneralUser GS (A5-A7), "vcsl" / "burea" =
# recorded pipe organs (manuals org_<set>, pedal org_<set>_ped)
ORGAN = os.environ.get("JERUSALEM_ORGAN", "gm")


def apply(staff: dict) -> dict:
    """return STAFF with the presets of BBC-played staves (and the organ) swapped in"""
    for s in SOURCE_SETS[SOURCES]:
        staff[s]["preset"] = BBC_PRESET[s]
    for s in VSCO_SETS.get(SOURCES, ()):
        staff[s]["preset"] = VSCO_PRESET[s]
    if ORGAN != "gm":
        staff["org"]["preset"] = f"org_{ORGAN}"
        staff["orgp"]["preset"] = f"org_{ORGAN}_ped"
    return staff


def layer_preset(staff: str) -> str | None:
    return BBC_PRESET[staff] if staff in LAYER_SETS.get(SOURCES, set()) else None


def muse_staves() -> set:
    return set(MUSE_SETS.get(SOURCES, set()))


def is_muse(preset: str) -> bool:
    return preset.startswith("muse_")


def is_bbc(preset: str) -> bool:
    return preset.startswith("bbc_")


def base_preset(preset: str) -> str:
    """VPO3 equivalent of a (possibly BBC) preset, keeping a _stacc suffix"""
    stacc = preset.endswith("_stacc")
    b = preset.removesuffix("_stacc")
    b = BBC_BASE.get(b, MUSE_BASE.get(b, VSCO_BASE.get(b, b)))
    return b + ("_stacc" if stacc else "")


# Brass in A3 (vpo_bbcbrass), listening note "the brass is weak overall":
# Discover brass gains level but not brightness with dynamics, so loud brass
# is given extra level (+BRASS_LOUD_DB at ff, fading to 0 at mf and below; the
# brightness part is mix.BRASS_DYN_BRIGHT).  Brass uses a lower CC11 at ff
# (BRASS_FF_CC11) to leave headroom for that boost and merged unisons.
BRASS_PRESETS = {"bbc_horn", "bbc_trumpet", "bbc_trombone", "bbc_basstrombone", "bbc_tuba"}
BRASS_LOUD_DB = 5.0   # a3t3: 3.0 linear gave f +2.6..3.2 LU but ff only +0.6 LU vs A's brass
BRASS_FF_CC11 = 40   # a3t3: 64 hit CC 127 in ff peaks; a4: +4/+5 dB melody lift -> +10 dB headroom
DYN_MF_DB, DYN_FF_DB = -7.0, 0.0   # build_midi.DYN_DB mf / ff


def level_to_cc11(level_db: float, preset: str = "") -> int:
    base = preset.removesuffix("_stacc")
    ff = BRASS_FF_CC11 if base in BRASS_PRESETS else BBC_FF_CC11
    if base in BRASS_PRESETS:
        x = min(1.2, max(0.0, (level_db - DYN_MF_DB) / (DYN_FF_DB - DYN_MF_DB)))
        level_db += BRASS_LOUD_DB * x * x          # steeper towards ff (f: +1.25 dB, ff: +5 dB)
    return int(max(1, min(127, round(ff * 10 ** (level_db / 20.0)))))


def merge_unisons(jobs) -> dict:
    """For BBC presets: a note that a later line plays in unison with an
    earlier line of the same preset (same pitch, onsets within 60 ms, overlap
    >= 60 % of the later note) is removed from the later line, and the earlier
    line is raised by 10*log10(n) dB for that note (n = players).  Jobs are
    ordered by name (fl.1 < fl.2, hn12.1 < hn12.2 < hn34.1 < hn34.2).
    Returns {preset: merged note count}."""
    groups = defaultdict(list)
    for j in jobs:
        if is_bbc(j.preset):
            groups[j.preset].append(j)
    report = {}
    for preset, js in groups.items():
        js.sort(key=lambda j: j.name)
        players: dict[tuple[int, int], int] = {}     # (job idx, note idx) -> players
        merged = 0
        for i in range(1, len(js)):
            keep = []
            for pn in js[i].notes:
                host = None
                for h in range(i):
                    for k, q in enumerate(js[h].notes):
                        if q.pitch != pn.pitch or abs(q.on - pn.on) > 0.06:
                            continue
                        ov = min(q.off, pn.off) - max(q.on, pn.on)
                        if ov >= 0.6 * (pn.off - pn.on):
                            host = (h, k)
                            break
                    if host:
                        break
                if host:
                    players[host] = players.get(host, 1) + 1
                    merged += 1
                else:
                    keep.append(pn)
            js[i].notes = keep
        for (h, k), n in players.items():
            q = js[h].notes[k]
            js[h].boosts.append((q.on, q.off, 10 * math.log10(n)))
        report[preset] = merged
    return report


def level_points_to_cc(job) -> list[tuple[float, int]]:
    """job.level: [(t, dB re ff)] held until the next point; job.boosts:
    [(t_on, t_off, dB)].  -> [(t, CC11)] change list."""
    if not job.level:
        return []
    edges = sorted({t for t, _ in job.level} | {b[0] - 0.02 for b in job.boosts} | {b[1] for b in job.boosts})
    out, last, li = [], None, 0
    pts = job.level
    for t in edges:
        while li + 1 < len(pts) and pts[li + 1][0] <= t:
            li += 1
        L = pts[li][1] if pts[li][0] <= t else pts[0][1]
        L += sum(db for a, b, db in job.boosts if a - 0.02 <= t < b)
        cc = level_to_cc11(L, job.preset)
        if cc != last:
            out.append((max(0.0, t), cc))
            last = cc
    return out
