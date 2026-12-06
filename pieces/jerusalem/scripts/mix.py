#!/usr/bin/env python3
"""
mix.py -- mix the rendered jobs into stems and the stereo master.

Signal flow (all offline, 44.1 kHz float):
  job wav (sfizz) --[voice gain, seat pan, controlled width]--> sum per stem
  stem --[HPF/LPF (scipy butterworth), EQ + Compressor (Pedalboard)]--> dry stem
  dry stem --sends--> ER room + Hall (Zita-Rev1 via DawDreamer Faust), per
                       depth zone (front / mid / rear pre-delay & damping)
  stem out = dry + its reverb returns          -> stems/<n>_<stem>.wav
  sum of stems --[bus EQ, glue comp (Pedalboard), loudness trim,
                  limiter]--> master

Every number lives in MIX (below) so the iteration log in docs/ can refer to
it; mix.py --profile <name> picks an iteration profile.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

import dawdreamer as daw
import numpy as np
import pedalboard as pb
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
import _paths  # noqa: E402,F401  (dtm/: hall, onsets)
CACHE = ROOT / "_render_cache.nosync"
SR = 44100

# --------------------------------------------------------------------------
# mix configuration (iteration 1 = "v1")
# --------------------------------------------------------------------------
# voice -> (gain dB, pan -1..1, keep-side 0..1)
VOICE = {
    "fl.1": (0, -0.12, 0.3), "fl.2": (-1, -0.04, 0.3),
    "ob.1": (0, 0.06, 0.3), "ob.2": (-1, 0.14, 0.3),
    "cl.1": (0, -0.20, 0.3), "cl.2": (-1, -0.12, 0.3),
    "bn.1": (0, 0.20, 0.3), "bn.2": (-1, 0.28, 0.3),
    "hn12.1": (0, -0.40, 0.0), "hn12.2": (-1, -0.34, 0.0),
    "hn34.1": (-0.5, -0.27, 0.0), "hn34.2": (-1.5, -0.20, 0.0),
    "tp.1": (0, 0.12, 0.0), "tp.2": (-1, 0.20, 0.0),
    "tb.1": (0, 0.24, 0.0), "tb.2": (-0.5, 0.30, 0.0), "btb.1": (0, 0.36, 0.0),
    "timp.1": (0, 0.04, 0.0),
    "org.1": (0, 0.0, 0.8), "orgp.1": (0, 0.0, 0.5), "tu.1": (0, 0.42, 0.0),   # arrangement parts
    "vn1.1": (0, -0.56, 0.45), "vn2.1": (0, -0.26, 0.45), "va.1": (0, 0.20, 0.45),
    "vc.1": (0, 0.36, 0.40), "cb.1": (0, 0.40, 0.25),
    "vox.1": (0, 0.0, 0.70),
    # A19 colour parts (colour.py): harp behind the first violins, percussion
    # beside the timpani, piccolo with the flutes
    "picc.1": (0, -0.16, 0.3), "harp.1": (0, -0.62, 0.4),
    "scym.1": (0, 0.14, 0.6), "cym.1": (0, 0.10, 0.6), "bd.1": (0, 0.18, 0.3),
    "tri.1": (0, 0.24, 0.4), "tam.1": (0, 0.30, 0.5), "bells.1": (0, 0.34, 0.5),
}
# stem settings. eq: list of (type, freq, gain_db, q); comp: (thr, ratio, att, rel) or None
STEMS = {
    # v2: base balance comes from calibration.json; gains here are fine trims.
    # trial 1 was far too dark (2-4 kHz 1.8 %, >6 kHz 0.02 % of energy) -> presence/air EQ
    "Violins_I":  dict(gain=0.0, hpf=150, lpf=None, eq=[("peak", 330, -1.5, 1.0), ("peak", 3200, 2.5, 0.9), ("hshelf", 7000, 3.0, 0.7)], comp=(-22, 1.8, 30, 250), zone="front", er=0.42, hall=0.62),
    "Violins_II": dict(gain=-0.5, hpf=150, lpf=None, eq=[("peak", 330, -1.5, 1.0), ("peak", 3200, 2.0, 0.9), ("hshelf", 7000, 2.5, 0.7)], comp=(-22, 1.8, 30, 250), zone="front", er=0.42, hall=0.62),
    "Violas":     dict(gain=0.0, hpf=110, lpf=None, eq=[("peak", 400, -1.5, 1.0), ("peak", 3000, 2.0, 0.9), ("hshelf", 7000, 2.0, 0.7)], comp=(-22, 1.6, 30, 250), zone="front", er=0.42, hall=0.62),
    "Cellos":     dict(gain=0.0, hpf=45, lpf=None, eq=[("lshelf", 140, 1.5, 0.7), ("peak", 260, -1.0, 1.0), ("peak", 2500, 2.0, 1.0), ("hshelf", 6000, 2.0, 0.7)], comp=(-22, 1.6, 30, 250), zone="front", er=0.38, hall=0.56),
    "Basses":     dict(gain=1.5, hpf=30, lpf=9000, eq=[("lshelf", 110, 2.0, 0.7), ("peak", 80, 1.0, 0.9), ("peak", 250, -1.5, 1.0)], comp=(-22, 1.6, 40, 300), zone="front", er=0.3, hall=0.44),
    "Flutes":     dict(gain=0.0, hpf=260, lpf=None, eq=[("hshelf", 8000, 1.5, 0.7)], comp=None, zone="mid", er=0.5, hall=0.78),
    "Oboes":      dict(gain=0.0, hpf=230, lpf=None, eq=[("peak", 1500, -1.0, 1.0), ("hshelf", 6000, 3.0, 0.7)], comp=None, zone="mid", er=0.5, hall=0.78),
    "Clarinets":  dict(gain=-1.5, hpf=130, lpf=None, eq=[("hshelf", 5000, 2.0, 0.7)], comp=None, zone="mid", er=0.5, hall=0.78),
    "Bassoons":   dict(gain=0.0, hpf=50, lpf=None, eq=[("peak", 300, -1.0, 1.0), ("peak", 2500, 2.0, 1.0)], comp=None, zone="mid", er=0.5, hall=0.78),
    "Horns":      dict(gain=-3.5, hpf=55, lpf=None, eq=[("peak", 300, -2.0, 0.9), ("peak", 2500, 1.0, 1.0)], comp=(-20, 1.5, 30, 300), zone="mid", er=0.52, hall=0.85),
    "Trumpets":   dict(gain=0.0, hpf=160, lpf=None, eq=[("hshelf", 6000, 1.5, 0.7)], comp=(-18, 1.5, 20, 200), zone="rear", er=0.52, hall=0.85),
    "Trombones":  dict(gain=0.0, hpf=45, lpf=10000, eq=[("peak", 350, -1.0, 1.0), ("hshelf", 4500, -4.0, 0.7)], comp=(-20, 1.5, 25, 250), zone="rear", er=0.52, hall=0.85),
    "Timpani":    dict(gain=0.0, hpf=35, lpf=None, eq=[("peak", 90, 1.5, 1.0), ("peak", 400, -2.0, 1.2), ("hshelf", 5000, 2.0, 0.7)], comp=None, zone="rear", er=0.55, hall=0.9),
    # arrangement parts (A5): tuba (BBC SO) and organ (GeneralUser GS pipe organ, dry -> plenty of hall)
    "Tuba":       dict(gain=0.0, hpf=28, lpf=8000, eq=[("peak", 250, -1.0, 1.0)], comp=(-20, 1.5, 25, 250), zone="rear", er=0.52, hall=0.85),
    # A7: lpf 3.5 kHz -- the GM organ's upper partials were the stem with the most
    # 4-8 kHz energy in f / ff (25-34 %), heard as a shrill line behind the band
    "Organ":      dict(gain=0.0, hpf=28, lpf=3500, eq=[("peak", 400, -1.5, 0.9)], comp=None, zone="rear", er=0.6, hall=1.1),
    # A19 colour parts (colour.py); levels set by measurement (production notes 31)
    "Piccolo":    dict(gain=0.0, hpf=500, lpf=None, eq=[], comp=None, zone="mid", er=0.5, hall=0.78),
    "Harp":       dict(gain=0.0, hpf=40, lpf=None, eq=[], comp=None, zone="mid", er=0.5, hall=0.78),
    "Percussion": dict(gain=0.0, hpf=25, lpf=None, eq=[], comp=None, zone="rear", er=0.55, hall=0.9),
    "Choir":      dict(gain=-2.0, hpf=120, lpf=None, eq=[("peak", 500, -1.5, 1.0), ("peak", 3000, 2.0, 1.0), ("hshelf", 8000, 2.0, 0.7)], comp=(-24, 1.6, 40, 300), zone="mid", er=0.55, hall=0.95),
}
STEM_ORDER = ["Violins_I", "Violins_I_BBC", "Violins_II", "Violins_II_BBC", "Violas", "Violas_BBC",
              "Cellos", "Cellos_BBC", "Basses", "Basses_BBC", "Flutes", "Flutes_BBC", "Oboes", "Oboes_BBC",
              "Clarinets", "Clarinets_BBC", "Bassoons", "Bassoons_BBC", "Horns", "Horns_BBC", "Trumpets", "Trumpets_BBC", "Trombones", "Trombones_BBC", "Tuba", "Tuba_BBC",
              "Piccolo", "Harp", "Timpani", "Percussion", "Organ", "Choir"]
# Zita-Rev1 per depth zone (pre-delay ms, low-x Hz, T60 low s, T60 mid s, HF damping Hz)
ZONES = {
    "front": dict(predelay=26, f1=220, t60dc=3.1, t60m=2.5, f2=8000),
    "mid":   dict(predelay=18, f1=220, t60dc=3.1, t60m=2.5, f2=7500),
    "rear":  dict(predelay=12, f1=220, t60dc=3.2, t60m=2.6, f2=7000),
}
ER = dict(predelay=6, f1=300, t60dc=0.7, t60m=0.55, f2=7000)
REVERB_RETURN_EQ = dict(hpf=180, lpf=12000)
# A16 "more of a hall-performance feel": the zone / ER reverbs are replaced by
# the convolution with each section's hall response (hall.py).  The physical
# diffuse / direct ratios (+2.4 dB for the front strings ... +7 dB for the
# organ at the back) are for a seat in the hall; a recording's main pair +
# spots hears more direct sound -> HALL_WET_DB for all; the stems' own "hall"
# sends (re HALL_REF_SEND) keep their relative amounts (less for samples
# recorded with room: BBC, VCSL / Bureå).  The returns keep the hall's bass
# (hpf 60 Hz, was 180: a15t1's bass decayed faster than its mids).
HALL_MODE = "conv"
HALL_WET_DB = -17.0   # a16t1 -7, a16t2 -11, a16t3 -13 (Vn I wet/dry -0.6 dB, a15t1 -6.8)
HALL_REF_SEND = 0.62
HALL_RETURN_EQ = dict(hpf=60, lpf=12000)
# A21 listening note "the percussion could have a bit more of the hall":
# extra hall send (dB) per stem (a20t2 wet / dry: Percussion -1.6 dB, Timpani -1.5)
HALL_SEND_DB = {"Percussion": 4.0, "Timpani": 2.0}
# A16: with the hall, the whole piece still had ~3 dB more 100-200 Hz and
# 2-3 dB more 4-8 kHz (re 200-1000 Hz) than the RPO hall recordings (a16t4
# -4.8 / -22.3 dB, RPO -7.7..-8.1 / -24.5..-25.8) -> a gentle master tilt
HALL_MASTER_EQ = [("peak", 150, -2.0, 0.8), ("hshelf", 6000, -1.5, 0.7)]
# mix automation (time in seconds relative to music; resolved from jobs.json)
AUTOMATION = {
    # choir level (dB) per section: verse 1 tender, verse 2 fuller
    "Choir": [(0.0, -1.5), (70.0, -1.5), (78.0, 0.0)],
    # hall send swell on the final chord (dB added to all hall sends)
    "hall_send": [(0.0, 0.0), (-12.0, 0.0), (-3.0, 5.0)],
}
MASTER = dict(eq=[("peak", 400, -1.5, 1.0)],
              glue=(-18, 1.5, 30, 300), target_lufs=-16.0, ceiling_db=-1.3, limiter_release=120,
              match_strength=0.75, match_max_boost=(4.0, 9.0), match_max_cut=6.0)
# exciter per stem: (crossover Hz, drive, mix dB) - parallel tanh saturation of
# the band above the crossover, high-passed again at 1.6x crossover, so only the
# generated harmonics + a little of the top band are added (air without noise)
EXCITER = {"Violins_I": (2500, 3.0, -12), "Violins_II": (2500, 3.0, -14), "Violas": (2200, 3.0, -15),
           "Cellos": (1800, 3.0, -17), "Choir": (2500, 3.0, -16), "Flutes": (3000, 2.5, -18),
           "Oboes": (2500, 2.5, -20), "Clarinets": (2500, 2.5, -20), "Trumpets": (3000, 2.5, -20),
           "Horns": (2000, 2.5, -22)}  # trombones: no exciter (already brightest stem)
# long-term 1/3-octave target relative to 1 kHz (warm orchestral-recording tilt,
# about -4.5..-5 dB/oct above 2 kHz); used by the partial auto match-EQ
TARGET_CURVE = {25: -14, 31.5: -9, 40: -5, 50: -3, 63: -1.5, 80: 0, 100: 1, 125: 1.5, 160: 2,
                200: 2.5, 250: 2.5, 315: 2.5, 400: 2, 500: 1.5, 630: 1, 800: 0.5, 1000: 0,
                1250: -1, 1600: -2, 2000: -3.5, 2500: -5, 3150: -6.5, 4000: -8, 5000: -9.5,
                6300: -11, 8000: -13, 10000: -15.5, 12500: -18.5, 16000: -23, 20000: -30}

# BBC SO Discover stems (sources.py): the samples carry their own stereo seat
# (Maida Vale, "Full Mix Real") and room, and are not dark like VPO3, so the
# VPO3-specific re-panning, presence/air EQ and exciter are not applied and the
# reverb sends are reduced.  A stem counts as BBC when all its jobs are BBC.
# hybrid_t1 kept the samples' own image (keep-side 1.0): the sections are
# recorded with spaced mics (L/R correlation 0.1-0.5, cellos -0.18) and the mix
# came out at correlation 0.26 / side-mid -2.3 dB (VPO master 0.71 / -7.6 dB).
# Now: mid panned to the same seat as the VPO version (VOICE pan) + part of the
# sample's side signal.
BBC_KEEP_SIDE = {"Basses": 0.40, "Horns": 0.35, "Trumpets": 0.35, "Trombones": 0.35, "Tuba": 0.30}
BBC_KEEP_SIDE_DEFAULT = 0.55      # upper strings + cellos
BBC_STEM = dict(eq=[], er_scale=0.35, hall_scale=0.5, exciter=False)
# hybrid_t1: 6.3-16 kHz 4-10 dB under the target (match EQ already at +9 dB),
# violins' centroid 778 Hz (VPO stem 1562 Hz); 300-800 Hz 1-2.6 dB over target
# hybrid_t2: 8-16 kHz still 2.5-5 dB under the VPO master -> shelves raised;
# 125-200 Hz 2-3 dB under target -> cello low shelf (as in the VPO stem EQ)
BBC_STEM_EQ = {
    "Violins_I":  [("peak", 3200, 2.0, 0.9), ("hshelf", 7000, 4.5, 0.7)],
    "Violins_II": [("peak", 3200, 1.5, 0.9), ("hshelf", 7000, 4.0, 0.7)],
    "Violas":     [("peak", 3000, 1.5, 0.9), ("hshelf", 7000, 3.0, 0.7)],
    "Cellos":     [("lshelf", 140, 1.5, 0.7), ("peak", 280, -1.0, 1.0), ("hshelf", 6000, 2.0, 0.7)],
    "Horns":      [("peak", 300, -1.5, 0.9)],
}
# hybrid_t2 stem shares vs the VPO master (LU re mix): cellos -11.1 / -8.9,
# basses -10.6 / -8.7, horns -9.9 / -8.0, trumpets -7.4 / -4.6, trombones
# -7.6 / -5.3.  Discover brass has no p/f sample crossfade (gain only), so it
# does not gain level/brightness at ff the way the VPO brass did.
BBC_STEM_GAIN = {"Cellos": 1.5, "Basses": 1.5, "Horns": 1.0, "Trumpets": 1.5, "Trombones": 1.5}
# muse_t4: with the attack swell flattened (bbc.attack_gain) the BBC strings
# reach their level within each note, so moving passages got louder (stem LU
# re mix vs muse_t3: Vn I +1.4, Vn II +2.1, Va +2.9, Vc +2.8, Hn +0.8, the rest
# about -1.0 because of that).  Trims back to the established balance:
BBC_ATTACK_TRIM = {"Violins_I": -2.4, "Violins_II": -3.1, "Violas": -3.9, "Cellos": -3.8, "Basses": -0.4,
                   "Horns": -1.8, "Trumpets": -0.3, "Trombones": -0.4}
# Muse Woodwinds stems (rendered by MuseScore): dry samples (release -24 dB at
# +0.1 s, -50 dB at +0.3 s), so placement and reverb sends stay as for the VPO
# winds; the VPO-specific air EQ and exciter are not applied.
# A3 (vpo_bbcbrass): BBC brass came out under A's VPO brass (a3t1 stem LU re
# mix vs A2: Hn -9.6/-7.9, Tp -6.5/-4.4, Tb -6.6/-5.1) -> back to A's level;
# the loud-passage emphasis is in sources.level_to_cc11 + BRASS_DYN_BRIGHT.
# a3t4: trumpets ended at +1.9 LU (A -4.6) once the ff boost and +10 dB
# brightness stacked -> trumpet trim -1.0 (was +2.1) and brightness 7 dB (a3t5)
# A6: with the attack lift per lane and per pitch (render.split_lanes,
# bbc.attack_gain) the brass lost its note-change bursts and measured 0.3-0.4 LU
# under a5t2 in f / ff -> +0.4 dB on the four brass stems keeps A5's balance
SOURCE_STEM_GAIN = {"vpo_bbcbrass": {"Horns": 1.7 + 0.4, "Trumpets": -1.0 + 0.4, "Trombones": 1.5 + 0.4,
                                     "Tuba": 0.4}}
# A7 (vpo_bbclayer), listening note "more horns, a weightier sound": horns up
# and rounder (less of the parallel brightness, warm shelf instead of the
# 300 Hz cut), trumpets less bright, trombones and tuba a little up
SOURCE_STEM_GAIN["vpo_bbclayer"] = {"Horns": 2.1 + 2.5, "Trumpets": -0.6 - 0.5, "Trombones": 1.9 + 1.0,
                                    "Tuba": 0.4 + 1.0, "Organ": 1.0}   # organ: back to its share after the lpf
SOURCE_STEM_EQ = {"vpo_bbclayer": {"Horns": [("lshelf", 220, 1.5, 0.7), ("peak", 3500, -1.0, 1.0)]}}
SOURCE_DYN_BRIGHT = {"vpo_bbclayer": {"Horns": (1200, 3.5), "Trumpets": (1500, 5.0)}}
# A7 string layer (sources.LAYER_SETS): a BBC SO section plays the same
# performance under each VPO3 string section, in its own stem "<stem>_BBC"
# with the BBC treatment (own room, reduced sends, no exciter).  Both are
# calibrated to the same loudness, so each is lowered to keep the strings'
# share; the VPO3 sections lose their exciter (the tanh harmonics + the
# master match EQ's +7..9 dB at 5-20 kHz were the "harsh / rough" top).
# a7t1 (-2 / -2.5 dB): strings -6.8 / -7.0 / -7.7 LU re mix in f / verse 2 /
# ff (a6t3 -6.2 / -6.4 / -6.9) and the BBC cellos / basses 1.4-1.9 LU under
# their VPO3 sections -> the strings up ~2 dB, the BBC part leading
# a7t2: strings back to A6's share (-6.0 / -6.2 / -6.9 LU) with the horns
# +3 LU -> low strings +1 dB, upper strings +0.5 dB more (a7t3)
LAYER_STEM_GAIN = {"Violins_I": 0.0, "Violins_II": 0.0, "Violas": 0.0, "Cellos": 1.5, "Basses": 1.5}
VPO_UNDER_LAYER_GAIN = {"Violins_I": -1.5, "Violins_II": -1.5, "Violas": -2.0, "Cellos": -0.5, "Basses": -0.5}
# --layer-only (A7b, "BBC strings only"): the VPO3 section under each layer is
# left out and the BBC layer is raised by what the VPO3 part added to the
# section's loudness in a7t4 (whole piece, stems with reverb: sum re BBC alone
# +1.8 / +1.9 / +2.2 / +3.0 / +3.1 LU), so the strings keep A7's share
LAYER_ONLY_MAKEUP = {"Violins_I": 1.8, "Violins_II": 1.9, "Violas": 2.2, "Cellos": 3.0, "Basses": 3.1}
# A8 recorded pipe organs (organ.py, sources.ORGAN): no 3.5 kHz low-pass or
# 400 Hz cut (those tamed the GM organ), and much less hall -- the samples
# carry the church's own room.  gain_add cancels the GM organ's +1 dB
# (SOURCE_STEM_GAIN, the lpf make-up) and sets the share (REAL_ORGAN_GAIN).
SSO_STEM_EQ: dict = {}
SSO_HALL_SCALE = 0.7
# A17: the family gains that gave each combination (sources.COMBO_PRESETS)
# A16's section shares (a17*p1 -> famgain; JERUSALEM_FAMILY_GAIN overrides,
# "" for none)
# A18 "the occasional presence of the high notes": in loud passages the real
# performances have 5-10 dB more above 6 kHz (re 250-2000 Hz) than A17b
# (verse 2 ff: 8 kHz -27 vs -32 dB, the end -20 vs -30), in soft ones the
# same.  SSO's violins are 4 dB darker than A16's VSCO (6-16 kHz re their
# 250-2000 Hz, loud bars: -31.6 vs -27.3), BBC Discover keeps one timbre at all
# dynamics, and A17b's brass had lost the BBC brass's dynamic brightness (the
# main stems were SSO; the BBC layers are *_BBC) -> the loud moments of the
# high strings / flutes brighten, as in a real section (dynamic_brightness:
# +max_db above fc at the stem's p95, nothing 15 dB below it).  Applies when
# SSO stems are in the mix.
# a18t1 (+3..+6 dB, over 15 dB of each stem's own level): loud bars 8 / 16 kHz
# -5.1 / -8.0 -> -3.7 / -5.2 dB re the real ones, but verse 1 (mf) brighter
# too (+1.6 / -0.7 -> +3.3 / +2.2); a18t2 (the top 9 dB of each stem's level)
# the same: a stem's own loudest moments are not the piece's (the flutes'
# are verse 1's "Countenance Divine", the brass's the intro) -> the brightness
# follows the whole orchestra's level (climax_curve: 0 at CLIMAX_RANGE_DB
# below its p95, 1 at p95), +max_db above fc there.  The BBC brass layers get
# it here instead of their own (A16's) dynamic brightness.
SSO_DYN_BRIGHT = {"Violins_I": (5000, 8.0), "Violins_II": (5000, 7.0), "Violas": (4000, 4.0),
                  "Violins_I_BBC": (5000, 7.0), "Violins_II_BBC": (5000, 6.0), "Violas_BBC": (4000, 4.0),
                  "Flutes": (5000, 5.0), "Flutes_BBC": (5000, 4.0),
                  "Horns_BBC": (1200, 3.5), "Trumpets_BBC": (1500, 5.0), "Trombones_BBC": (1200, 6.0)}
CLIMAX_RANGE_DB = 6.0
# A20 question on A19 "aren't the strings a bit cheap?": A18's brightening put
# the violins' 8-16 kHz (re 250-2000 Hz) in bars 36-41 at -29 dB (A17b -35,
# A16's VSCO -34) -- the samples' bow noise.  JERUSALEM_STR_BRIGHT scales the
# string entries (1 = A18 / A19 / A20, 0.5 = A20b); the cymbals and the
# piccolo now carry part of the climaxes' top.
import os as _os_sb
STR_BRIGHT_SCALE = float(_os_sb.environ.get("JERUSALEM_STR_BRIGHT", "1"))
for _k in ("Violins_I", "Violins_II", "Violas", "Violins_I_BBC", "Violins_II_BBC", "Violas_BBC"):
    SSO_DYN_BRIGHT[_k] = (SSO_DYN_BRIGHT[_k][0], SSO_DYN_BRIGHT[_k][1] * STR_BRIGHT_SCALE)
# A18 "more weight in the bass": A16's master cut at 150 Hz (A16 had ~3 dB more
# 100-200 Hz than the RPO recordings) -- with SSO the instrumental bars have
# 1-4 dB less at 125 Hz than the real performances -> no cut for SSO combos
COMBO_HALL_MASTER_EQ = {"a17b": [("hshelf", 6000, -1.5, 0.7)]}
# A24 (chosen by ear, A23c): BBC SO as the main violins, horns, trombones and
# tuba, SSO 6 dB under it; section loudness as in A22 (JERUSALEM_STEM_GAIN="" for A22)
COMBO_STEM_GAIN = {"a17b": "Violins_I=-4.16,Violins_I_BBC=+2.24,Violins_II=-4.21,Violins_II_BBC=+1.79,"
                           "Horns=-2.91,Horns_BBC=+1.19,Trombones=-3.21,Trombones_BBC=+1.39,Tuba=-3.60,Tuba_BBC=+1.70,"
                           # A24: with render's per-pitch evening, back to A23c's stem loudness
                           # (a24t1 re a23c, whole piece: Vn II BBC +2.3 LU, Va BBC -1.8, Va -0.7, Vc BBC -1.1,
                           # Cb +1.4, Cb BBC +0.8, Hn BBC -0.5, Bn BBC -0.7)
                           "Violins_II_BBC=-2.3,Violas_BBC=+1.8,Violas=+0.7,Cellos_BBC=+1.1,Cellos=-0.3,"
                           "Basses=-1.4,Basses_BBC=-0.8,Horns_BBC=+0.5,Bassoons_BBC=+0.7"}
COMBO_FAMILY_GAIN = {"a17a": "strings=-2.6,winds=+2.3,brass=+0.3",
                     "a17b": "strings=-1.9,winds=+0.1,brass=+1.8",
                     "a17c": "strings=-2.0,winds=-2.6,brass=+4.6",
                     "a17d": "strings=-5.0,winds=+3.5,brass=+1.5"}
ENSEMBLE_ALIGN = True
ENSEMBLE_TARGET_MS = 10.0
REAL_ORGAN_STEM = dict(lpf=None, eq=[], hall=0.55, er=0.3)
REAL_ORGAN_GAIN = {"vcsl": -1.0 + 1.5, "vcslb": -1.0 + 1.0, "burea": -1.0 + 2.0}   # a8vt1 / a8bt1: 1.0-2.1 / 2.1-3.0 LU under the GM organ share
# master match EQ: the boost above 3 kHz is capped lower once real (BBC) string
# air is in the mix -- the VPO3-only mixes needed +9 dB there
SOURCE_MASTER = {"vpo_bbclayer": dict(match_max_boost=(4.0, 4.0))}
# A7: more hall on the BBC brass than the BBC default (its own room is short):
# blends the note changes of the sampled sections (no legato samples) and
# gives the brass a broader, heavier sound.  Multiplies BBC_STEM's hall scale.
SOURCE_BBC_HALL = {"vpo_bbclayer": {"Horns": 1.6, "Trumpets": 1.4, "Trombones": 1.5, "Tuba": 1.4}}
# A10 (vsco_bbclayer): VSCO 2 CE (build_vsco.py) plays Vn I / Vn II / Va / Vc,
# the woodwinds and the timpani, BBC SO under strings and woodwinds; brass,
# organ and the rest as A9.  VSCO is a real recording: the VPO3 stems' EQ
# (presence / air boosts for VPO3's dull samples) is replaced by a milder one.
for _d in (SOURCE_STEM_GAIN, SOURCE_STEM_EQ, SOURCE_DYN_BRIGHT, SOURCE_MASTER, SOURCE_BBC_HALL):
    _d["vsco_bbclayer"] = copy.deepcopy(_d["vpo_bbclayer"])
SOURCE_STEM_EQ["vsco_bbclayer"].update({
    # A14: back towards A11's warmer VSCO strings (a14t1 centroid 722 Hz vs 647)
    "Violins_I": [("lshelf", 220, 0.5, 0.7), ("peak", 330, -1.0, 1.0), ("peak", 2800, -1.5, 0.8), ("hshelf", 7000, -1.0, 0.7)],
    "Violins_II": [("lshelf", 220, 0.5, 0.7), ("peak", 330, -1.0, 1.0), ("peak", 2800, -1.5, 0.8), ("hshelf", 7000, -1.0, 0.7)],
    "Violas": [("lshelf", 200, 0.5, 0.7), ("peak", 300, -1.0, 1.0), ("peak", 2500, -1.0, 0.8)],
    "Cellos": [("lshelf", 140, 1.5, 0.7), ("peak", 260, -1.0, 1.0)],
    # A12 "the flutes / high notes should be heard": presence for flutes and oboes
    "Flutes": [("peak", 2500, 2.0, 1.0), ("hshelf", 8000, 1.5, 0.7)], "Oboes": [("peak", 2000, 1.5, 1.0)],
    "Clarinets": [], "Bassoons": [],
    "Timpani": [("peak", 90, 1.0, 1.0)]})
# A10 "the woodwinds are too weak": the BBC a3 under each VSCO solo
# (the section ~ +2.5 dB over one source); strings: VSCO and BBC as equal partners
SOURCE_LAYER_GAIN = {"vsco_bbclayer": (
    {"Violins_I": 0.0, "Violins_II": 0.0, "Violas": 0.0, "Cellos": 1.5, "Basses": 1.5,
     "Flutes": 2.0, "Oboes": 1.0, "Clarinets": 0.0, "Bassoons": 0.0},          # layer (BBC) re section
    {"Violins_I": 0.0, "Violins_II": 0.0, "Violas": 0.0, "Cellos": 0.0, "Basses": -0.5,
     "Flutes": 1.5 + 3.5, "Oboes": 1.5 + 2.0, "Clarinets": 1.5, "Bassoons": 1.5})}   # main (VSCO / VPO3 Cb)
# A12: a11t2 flutes -11.5..-13.4 LU re the mix in the tutti (10-16 % of the
# 1-4 kHz band) -> Fl +3.5 / BBC Fl +2, Ob +2 / BBC Ob +1 dB, flutes nearer
SOURCE_HALL_SCALE = {"vsco_bbclayer": {"Flutes": 0.6 / 0.78, "Flutes_BBC": 0.6 / 0.78}}
# a10t1 (VSCO 0, BBC -1 dB): woodwinds only +1.0..1.7 LU over A9 -> VSCO +1.5, BBC 0
# level-dependent brightness for the BBC brass stems: (crossover Hz, max dB):
# the band above the crossover is added in parallel with a gain that follows
# the stem's own short-term level, 0 dB 15 dB below its loud level (p95) and
# max_db at p95 and above.
# a3t2 (max 3-4 dB): BBC brass still ~8 dB less energy above 2 kHz (re
# 200-1000 Hz) than A's VPO brass in the ff passage -> a3t3 raises the maxima
# a3t3 (5/7/6 dB): still ~6 dB less above 2 kHz than A's brass at ff -> a3t4
BRASS_DYN_BRIGHT = {"Horns": (1200, 6.0), "Trumpets": (1500, 7.0), "Trombones": (1200, 8.0)}


def dynamic_brightness(x: np.ndarray, fc: float, max_db: float, range_db: float = 15.0) -> np.ndarray:
    hp = butter(x, fc, "highpass", 2)
    m = x.mean(axis=1)
    w = int(0.08 * SR)
    env = np.sqrt(np.convolve(m ** 2, np.ones(w) / w, "same") + 1e-12)
    edb = 20 * np.log10(env)
    loud = np.percentile(edb[edb > edb.max() - 60], 95)
    a = np.clip((edb - (loud - range_db)) / range_db, 0, 1)
    k = int(0.05 * SR)
    a = np.convolve(a, np.ones(k) / k, "same")
    g = (10 ** (max_db / 20) - 1) * a
    return x + hp * g[:, None]


def climax_curve(mixbus: np.ndarray, range_db: float) -> np.ndarray:
    """0..1 per sample: how near the whole orchestra is to its loudest (p95 of
    its 0.4 s level = 1, range_db below = 0), smoothed over 0.3 s"""
    m = np.asarray(mixbus, np.float64).mean(axis=1)
    w = int(0.4 * SR)
    edb = 10 * np.log10(np.convolve(m ** 2, np.ones(w) / w, "same") + 1e-12)
    loud = np.percentile(edb[edb > edb.max() - 40], 95)
    a = np.clip((edb - (loud - range_db)) / range_db, 0, 1)
    k = int(0.3 * SR)
    return np.convolve(a, np.ones(k) / k, "same")


MUSE_STEM_EQ = {}
# muse_t2 (calibrated at mf on single notes) changed the wind balance of the
# hybrid master (stem LU re mix, master -> muse_t2): Fl -6.7 -> -9.1, Ob -8.5
# -> -11.1, Cl -8.8 -> -13.0, Fg -11.4 -> -6.3.  Muse performs the score's
# dynamics with its own range, so the mf calibration does not hold in context;
# these trims restore the measured balance of the master.
MUSE_STEM_GAIN = {"Flutes": 2.4, "Oboes": 2.6, "Clarinets": 4.2, "Bassoons": -5.1}

PROFILES = {"v1": {}, "final": {}}


# --------------------------------------------------------------------------
def butter(x, fc, kind, order=2):
    sos = signal.butter(order, fc, btype=kind, fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def eq_board(eq):
    fx = []
    for typ, f, g, q in eq:
        if typ == "peak":
            fx.append(pb.PeakFilter(cutoff_frequency_hz=f, gain_db=g, q=q))
        elif typ == "hshelf":
            fx.append(pb.HighShelfFilter(cutoff_frequency_hz=f, gain_db=g, q=q))
        elif typ == "lshelf":
            fx.append(pb.LowShelfFilter(cutoff_frequency_hz=f, gain_db=g, q=q))
    return fx


def exciter(x: np.ndarray, fc: float, drive: float, mix_db: float) -> np.ndarray:
    band = butter(x, fc, "highpass", 2)
    peak = np.abs(band).max() + 1e-9
    b = band / peak
    sat = np.tanh(drive * (b + 0.15 * np.abs(b))) / drive  # odd + some even harmonics
    harm = butter(sat * peak, fc * 1.6, "highpass", 4)
    return x + 10 ** (mix_db / 20) * harm


def match_eq(x: np.ndarray, strength: float, max_boost: tuple[float, float], max_cut: float):
    """partial linear-phase match EQ of the long-term spectrum to TARGET_CURVE"""
    mono = x.mean(axis=1)
    f, p = signal.welch(mono, SR, nperseg=16384, noverlap=8192)
    fcs = np.array(list(TARGET_CURVE))
    tgt = np.array(list(TARGET_CURVE.values()), dtype=float)
    lv = []
    for fc in fcs:
        m = (f >= fc / 2 ** (1 / 6)) & (f < fc * 2 ** (1 / 6))
        lv.append(10 * np.log10(p[m].sum() + 1e-20))
    lv = np.array(lv)
    lv -= lv[np.where(fcs == 1000)[0][0]]
    corr = (tgt - lv) * strength
    corr = np.convolve(np.pad(corr, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
    boost_cap = np.where(fcs < 200, max_boost[0], max_boost[1])
    corr = np.clip(corr, -max_cut, boost_cap)
    corr[fcs < 30] = np.minimum(corr[fcs < 30], 0)  # never boost sub-rumble
    ff = np.concatenate([[0], fcs, [SR / 2]])
    gg = np.concatenate([[corr[0]], corr, [corr[-1]]])
    grid = np.linspace(0, SR / 2, 2049)
    gdb = np.interp(np.log10(np.maximum(grid, 10)), np.log10(np.maximum(ff, 10)), gg)
    taps = signal.firwin2(8191, grid, 10 ** (gdb / 20), fs=SR)
    y = signal.fftconvolve(x, taps[:, None], mode="full")[4095:4095 + len(x)]
    return y, dict(zip([float(v) for v in fcs], [round(float(c), 2) for c in corr]))


def place(x: np.ndarray, pan: float, keep_side: float) -> np.ndarray:
    """rebuild the stereo image: mono (mid) panned with constant power + a
    controlled amount of the sample's own side signal"""
    mid = 0.5 * (x[:, 0] + x[:, 1])
    side = 0.5 * (x[:, 0] - x[:, 1])
    th = (pan + 1) * np.pi / 4
    gl, gr = np.cos(th) * np.sqrt(2), np.sin(th) * np.sqrt(2)
    out = np.stack([mid * gl + keep_side * side, mid * gr - keep_side * side], axis=1)
    return out


def zita(x: np.ndarray, z: dict) -> np.ndarray:
    eng = daw.RenderEngine(SR, 512)
    src = eng.make_playback_processor("src", x.T.astype(np.float32).copy())
    rv = eng.make_faust_processor("rev")
    rv.set_dsp_string(f"""import("stdfaust.lib");
process = re.zita_rev1_stereo({z['predelay']}, {z['f1']}, {z['f2']}, {z['t60dc']}, {z['t60m']}, {SR});""")
    eng.load_graph([(src, []), (rv, ["src"])])
    eng.render(len(x) / SR)
    y = eng.get_audio().T
    n = min(len(y), len(x))
    out = np.zeros_like(x)
    out[:n] = y[:n]
    return out


def tp_limiter(x: np.ndarray, ceiling_db: float, window_ms: float = 60.0, os: int = 4):
    """look-ahead gain-riding limiter on the 4x oversampled envelope.
    gain(n) = mean over the last W samples of min(g[k..k+W)), g = ceil/|x|:
    the gain ramps down linearly over W before a peak and back up over W
    after it, and is guaranteed <= g at every (oversampled) peak."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    ceil = 10 ** (ceiling_db / 20)
    up = signal.resample_poly(x, os, 1, axis=0)
    env = np.abs(up).max(axis=1)
    g = np.minimum(1.0, ceil / np.maximum(env, 1e-9))
    W = int(window_ms * 1e-3 * SR * os) | 1
    gmin = minimum_filter1d(g, size=W, mode="nearest", origin=-(W // 2))      # min over [n, n+W)
    gs = uniform_filter1d(gmin, size=W, mode="nearest", origin=(W // 2))     # mean over (n-W, n]
    gs = np.minimum(gs, 1.0)
    # back to base rate: decimate the gain (it is smooth) and apply
    g_base = gs[::os][:len(x)]
    y = x * g_base[:, None]
    return y, float(20 * np.log10(g_base.min()))


def automation_curve(points, n, music_end):
    t = np.arange(n) / SR
    pts = [(p if p >= 0 else music_end + p, v) for p, v in points]
    pts.sort()
    return np.interp(t, [p for p, _ in pts], [v for _, v in pts])


def db(x):
    return 20 * np.log10(np.maximum(x, 1e-12))


def build(profile: str, out_tag: str, write_stems: bool = True, stems_dir: Path | None = None,
          exclude: tuple[str, ...] = (), layer_only: bool = False):
    cfg_stems = copy.deepcopy(STEMS)
    cfg_voice = copy.deepcopy(VOICE)
    master = copy.deepcopy(MASTER)
    for k, v in PROFILES.get(profile, {}).items():
        if k == "STEMS":
            for s, d in v.items():
                cfg_stems[s].update(d)
        elif k == "VOICE":
            cfg_voice.update(v)
        elif k == "MASTER":
            master.update(v)
    meta = json.loads((ROOT / "midi" / "jobs.json").read_text())
    music_end = meta["length_sec"]
    jobs = meta["jobs"]
    stem_presets: dict[str, set] = {}
    for j in jobs:
        stem_presets.setdefault(j["stem"], set()).add(j["preset"])
    bbc_stems = {st for st, ps in stem_presets.items() if all(p.startswith("bbc_") for p in ps)}
    muse_stems = {st for st, ps in stem_presets.items() if all(p.startswith("muse_") for p in ps)}
    sso_stems = {st for st, ps in stem_presets.items() if all(p.startswith("sso_") for p in ps)}
    for name in muse_stems:
        cfg_stems[name]["eq"] = list(MUSE_STEM_EQ.get(name, []))
        cfg_stems[name]["gain"] += MUSE_STEM_GAIN.get(name, 0.0)
    import sources as _src
    layered = {st.removesuffix("_BBC") for st in stem_presets if st.endswith("_BBC")}
    lay_g, main_g = SOURCE_LAYER_GAIN.get(_src.SOURCES, (LAYER_STEM_GAIN, VPO_UNDER_LAYER_GAIN))
    for base in layered:
        cfg_stems[base + "_BBC"] = copy.deepcopy(cfg_stems[base])
        cfg_stems[base + "_BBC"]["gain"] += lay_g.get(base, -2.0)
        cfg_stems[base]["gain"] += main_g.get(base, -2.0)
        if layer_only:
            cfg_stems[base + "_BBC"]["gain"] += LAYER_ONLY_MAKEUP.get(base, 0.0)
    if layer_only:
        exclude = tuple(exclude) + tuple(sorted(layered))
    for name, g in SOURCE_STEM_GAIN.get(_src.SOURCES, {}).items():
        if name in cfg_stems:
            cfg_stems[name]["gain"] += g
    master.update(SOURCE_MASTER.get(_src.SOURCES, {}))
    # A17 library comparison: JERUSALEM_FAMILY_GAIN="strings=+1.2,winds=+3.4,brass=+2.1"
    # moves every stem of a family (layers included) so that all combinations
    # keep A16's section balance and differ in sound only
    fam_of = {"strings": ("Violins_I", "Violins_II", "Violas", "Cellos", "Basses"),
              "winds": ("Flutes", "Oboes", "Clarinets", "Bassoons"),
              "brass": ("Horns", "Trumpets", "Trombones", "Tuba")}
    import os as _os
    fam_spec = _os.environ.get("JERUSALEM_FAMILY_GAIN", COMBO_FAMILY_GAIN.get(_src.COMBO_NAME, ""))
    for part in filter(None, fam_spec.split(",")):
        fam, fam_db = part.split("=")
        for name in cfg_stems:
            if name.removesuffix("_BBC") in fam_of[fam]:
                cfg_stems[name]["gain"] += float(fam_db)
    # A23 "how do SSO's violins sound? -- try it the other way round (BBC main)":
    # extra gain per stem, JERUSALEM_STEM_GAIN="Violins_I=-4.2,Violins_I_BBC=+2.2"
    for part in filter(None, _os.environ.get("JERUSALEM_STEM_GAIN", COMBO_STEM_GAIN.get(_src.COMBO_NAME, "")).split(",")):
        stem, db_ = part.split("=")
        cfg_stems[stem]["gain"] += float(db_)
    for name, k in SOURCE_HALL_SCALE.get(_src.SOURCES, {}).items():
        if name in cfg_stems:
            cfg_stems[name]["hall"] *= k
    org_sets = {p.split("_")[1] for p in stem_presets.get("Organ", ()) if p.startswith("org_")}
    if org_sets:
        cfg_stems["Organ"].update(copy.deepcopy(REAL_ORGAN_STEM))
        cfg_stems["Organ"]["gain"] += REAL_ORGAN_GAIN.get(sorted(org_sets)[0], 0.0)
    dyn_bright = dict(BRASS_DYN_BRIGHT, **SOURCE_DYN_BRIGHT.get(_src.SOURCES, {}))
    for name in bbc_stems:
        s = cfg_stems[name]
        base = name.removesuffix("_BBC")
        s["eq"] = list(BBC_STEM_EQ.get(base, BBC_STEM["eq"]))
        s["er"] = s["er"] * BBC_STEM["er_scale"]
        s["hall"] = s["hall"] * BBC_STEM["hall_scale"] * SOURCE_BBC_HALL.get(_src.SOURCES, {}).get(name, 1.0)
        if name == base:   # layers: LAYER_STEM_GAIN only (the trims below predate the A6 attack fix)
            s["gain"] = s["gain"] + BBC_STEM_GAIN.get(name, 0.0) + BBC_ATTACK_TRIM.get(name, 0.0)
    for name, eq in SOURCE_STEM_EQ.get(_src.SOURCES, {}).items():
        if name in cfg_stems:
            cfg_stems[name]["eq"] = list(eq)
    # A17: SSO stems -- a recorded section with its own room: no VPO3 / VSCO
    # presence EQ, no exciter, a little less hall
    for name in sso_stems:
        cfg_stems[name]["eq"] = list(SSO_STEM_EQ.get(name, []))
        cfg_stems[name]["hall"] *= SSO_HALL_SCALE
    # load + place jobs
    stems: dict[str, np.ndarray] = {}
    length = 0
    loaded = []
    for j in jobs:
        x, sr = sf.read(CACHE / "jobs" / f"{j['name']}.wav", dtype="float32", always_2d=True)
        assert sr == SR
        loaded.append((j, x))
        length = max(length, len(x))
    length += int(6.0 * SR)  # room for the reverb tail (T60 up to 3 s -> -90 dB ~4.5 s)
    # A13: every part moved so its notes are heard ENSEMBLE_TARGET_MS after the
    # note-on (onsets.py: a12t1 had an 85 ms spread between sections)
    import onsets
    align = {}
    if ENSEMBLE_ALIGN:
        for j, x in loaded:
            if j["stem"] in exclude:
                continue
            lag = onsets.job_lag_ms(j["name"], x, ROOT / j["midi"], CACHE / "onset_lags.json")
            if lag is not None:
                align[j["name"]] = float(np.clip(lag - ENSEMBLE_TARGET_MS, -40.0, 80.0))
    calp = ROOT / "midi" / "calibration.json"
    calib = json.loads(calp.read_text())["gain_db"] if calp.exists() else {}
    for j, x in loaded:
        if j["stem"] in exclude:
            continue
        v = j["voice"]
        g, pan, side = cfg_voice.get(v) or cfg_voice[v.split(".")[0] + ".1"]
        if j["preset"].startswith("bbc_"):
            side = BBC_KEEP_SIDE.get(j["stem"].removesuffix("_BBC"), BBC_KEEP_SIDE_DEFAULT)
        g += calib.get(j["preset"], 0.0)
        sh = int(round(align.get(j["name"], 0.0) * SR / 1000))
        if sh > 0:                       # heard late -> earlier
            x = x[sh:]
        elif sh < 0:
            x = np.concatenate([np.zeros((-sh, x.shape[1]), x.dtype), x])
        y = np.zeros((length, 2), np.float32)
        y[:len(x)] = place(x, pan, side) * 10 ** (g / 20)
        stems[j["stem"]] = stems.get(j["stem"], 0) + y
    # stem processing
    hall_auto = automation_curve(AUTOMATION["hall_send"], length, music_end)
    dry, wet = {}, {}
    zone_in = {z: np.zeros((length, 2), np.float32) for z in ZONES}
    er_in = np.zeros((length, 2), np.float32)
    report = {}
    for name in STEM_ORDER:
        if name not in stems:
            continue
        s = cfg_stems[name]
        x = stems[name].astype(np.float64)
        if s.get("hpf"):
            x = butter(x, s["hpf"], "highpass", 2)
        if s.get("lpf"):
            x = butter(x, s["lpf"], "lowpass", 2)
        fx = eq_board(s["eq"])
        if s.get("comp"):
            thr, ratio, att, rel = s["comp"]
            fx.append(pb.Compressor(threshold_db=thr, ratio=ratio, attack_ms=att, release_ms=rel))
        fx.append(pb.Gain(gain_db=s["gain"]))
        y = pb.Pedalboard(fx)(x.T.astype(np.float32), SR).T
        if (name in bbc_stems and name.removesuffix("_BBC") in dyn_bright
                and not (sso_stems and name in SSO_DYN_BRIGHT)):
            y = dynamic_brightness(np.asarray(y, np.float64), *dyn_bright[name.removesuffix("_BBC")])
        if (name in EXCITER and not (name in bbc_stems and not BBC_STEM["exciter"]) and name not in muse_stems
                and name not in layered and name not in sso_stems):
            y = exciter(y.astype(np.float64), *EXCITER[name])
        if name in AUTOMATION:
            y = y * (10 ** (automation_curve(AUTOMATION[name], length, music_end) / 20))[:, None]
        dry[name] = y.astype(np.float32)
        hs = s["hall"] * 10 ** (hall_auto / 20)
        zone_in[s["zone"]] += (y * hs[:, None]).astype(np.float32)
        er_in += (y * s["er"]).astype(np.float32)
        report[name] = dict(peak_db=float(db(np.abs(y).max())), rms_db=float(db(np.sqrt((y ** 2).mean()))))
    if sso_stems:
        a = climax_curve(sum(dry.values()), CLIMAX_RANGE_DB)
        for name, (fc, max_db) in SSO_DYN_BRIGHT.items():
            if name in dry:
                y = np.asarray(dry[name], np.float64)
                dry[name] = (y + butter(y, fc, "highpass", 2) * ((10 ** (max_db / 20) - 1) * a)[:, None]).astype(np.float32)
        report["_climax_curve"] = dict(mean=float(a.mean()), share_above_half=float((a > 0.5).mean()))
    # reverbs (linear -> per-stem returns can be derived by running each
    # stem's sends separately; done only when writing stems)
    def return_eq(r):
        r = butter(r, REVERB_RETURN_EQ["hpf"], "highpass", 2)
        return butter(r, REVERB_RETURN_EQ["lpf"], "lowpass", 2)

    def stem_wet(name, y):
        s = cfg_stems[name]
        if HALL_MODE == "conv":
            import hall
            # the stem's send re its section's default: only the scalings for samples
            # recorded with their own room (BBC, VCSL / Bureå) and the nearer flutes
            # remain -- the zone reverbs' larger sends for winds / timpani are now the
            # hall's geometry (distance)
            base = name.removesuffix("_BBC")
            rel = s["hall"] / STEMS[base]["hall"] if base in STEMS else 1.0
            g = 10 ** ((HALL_WET_DB + HALL_SEND_DB.get(base, 0.0)) / 20) * rel * 10 ** (hall_auto / 20)
            r = hall.apply(y * g[:, None], name)
            r = butter(r, HALL_RETURN_EQ["hpf"], "highpass", 2)
            return butter(r, HALL_RETURN_EQ["lpf"], "lowpass", 2).astype(np.float32)
        hs = s["hall"] * 10 ** (hall_auto / 20)
        r = zita((y * hs[:, None]).astype(np.float32), ZONES[s["zone"]])
        r += zita((y * s["er"]).astype(np.float32), ER)
        return return_eq(r).astype(np.float32)

    if HALL_MODE == "conv" and not write_stems:
        write_stems = True       # the hall is per stem: build the stems' returns anyway
    if write_stems:
        wets = {n: stem_wet(n, dry[n]) for n in dry}
        for n in dry:
            report[n]["wet_to_dry_db"] = float(10 * np.log10((wets[n] ** 2).sum() / ((dry[n] ** 2).sum() + 1e-20)))
        stems_out = {n: dry[n] + wets[n] for n in dry}
        mixbus = sum(stems_out.values())
    else:
        rev = sum(zita(zone_in[z], ZONES[z]) for z in ZONES) + zita(er_in, ER)
        mixbus = sum(dry.values()) + return_eq(rev)
        stems_out = None
    # master bus: partial auto match-EQ -> static EQ -> glue compressor
    match_info = {}
    if master.get("match_strength", 0) > 0:
        mixbus, match_info = match_eq(np.asarray(mixbus, np.float64), master["match_strength"],
                                      master["match_max_boost"], master["match_max_cut"])
    hall_master_eq = COMBO_HALL_MASTER_EQ.get(_src.COMBO_NAME, HALL_MASTER_EQ)
    fx = eq_board(list(master["eq"]) + (hall_master_eq if HALL_MODE == "conv" else []))
    thr, ratio, att, rel = master["glue"]
    fx.append(pb.Compressor(threshold_db=thr, ratio=ratio, attack_ms=att, release_ms=rel))
    pre = pb.Pedalboard(fx)(np.asarray(mixbus).T.astype(np.float32), SR).T
    meter = pyln.Meter(SR)
    lufs_pre = meter.integrated_loudness(pre.astype(np.float64))
    trim = master["target_lufs"] - lufs_pre
    # transparent look-ahead true-peak limiter (4x oversampled).  Pedalboard's
    # Limiter (JUCE) adds a -10 dB/4:1 pre-compressor + makeup gain, which
    # flattened the orchestral dynamics by ~4 dB, so it is not used here.
    out, gr = tp_limiter(pre * 10 ** (trim / 20), master["ceiling_db"], master["limiter_release"])
    # final safety: sample-peak below ceiling
    pk = np.abs(out).max()
    ceil = 10 ** (master["ceiling_db"] / 20)
    if pk > ceil:
        out *= ceil / pk
    # trim leading silence to 0.25 s and fade the tail
    lead = int((0.6 - 0.25) * SR)
    out = out[lead:]
    # keep the whole hall tail: cut only after it has fallen below -90 dBFS and
    # fade the last 2 s (already < -60 dBFS) so the file ends in true silence
    nz = np.where(np.abs(out).max(axis=1) > 10 ** (-90 / 20))[0]
    end = min(len(out), nz[-1] + int(0.2 * SR))
    out = out[:end]
    fade = int(2.0 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
    if stems_out is not None:
        # stems carry the same loudness trim as the master so that they sum to
        # the master's level (before master EQ / glue / limiter)
        g = 10 ** (trim / 20)
        stems_out = {k: v[lead:lead + len(out)] * g for k, v in stems_out.items()}
        for k, v in stems_out.items():
            v[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
    info = dict(profile=profile, combo_name=_src.COMBO_NAME, family_gain=fam_spec, combo=_src.COMBO and {k: list(v) for k, v in _src.COMBO.items()}, sso_stems=sorted(sso_stems), layer_only=layer_only, ensemble_shift_ms={k: round(v, 1) for k, v in align.items()}, bbc_stems=sorted(bbc_stems), muse_stems=sorted(muse_stems), lufs_pre=lufs_pre, trim_db=trim, stems=report, match_eq_db=match_info, limiter_gr_db=gr,
                master_cfg=master, length_s=len(out) / SR)
    return out.astype(np.float32), stems_out, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="v1")
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-stems", action="store_true")
    ap.add_argument("--exclude", default="", help="comma-separated stems to leave out, e.g. Choir")
    ap.add_argument("--layer-only", action="store_true",
                    help="layered string sections: BBC layer only (VPO3 part left out, LAYER_ONLY_MAKEUP)")
    a = ap.parse_args()
    out_dir = ROOT / "renders"
    out_dir.mkdir(exist_ok=True)
    excl = tuple(x for x in a.exclude.split(",") if x)
    master, stems, info = build(a.profile, a.out or a.profile, write_stems=not a.no_stems, exclude=excl,
                               layer_only=a.layer_only)
    info["excluded_stems"] = list(excl)
    tag = a.out or a.profile
    path = out_dir / f"Jerusalem_mix_{tag}.wav"
    sf.write(path, master, SR, subtype="PCM_24")
    if stems is not None:
        sd = CACHE / f"stems_{tag}"
        sd.mkdir(parents=True, exist_ok=True)
        for old in sd.glob("*.wav"):
            old.unlink()
        for i, n in enumerate([n for n in STEM_ORDER if n in stems], 1):
            sf.write(sd / f"{i:02d}_{n}.wav", stems[n], SR, subtype="FLOAT")
    (out_dir / f"Jerusalem_mix_{tag}.json").write_text(json.dumps(info, indent=1))
    print(json.dumps({k: v for k, v in info.items() if k != "stems"}, indent=1))
    print("wrote", path)


if __name__ == "__main__":
    main()
