#!/usr/bin/env python3
"""
arrange_score.py -- the game's own instrumentation, from the user's full score
"Route 6 (Summer)" (transcribed in scripts/score/summer_score.py), for BBC SO
Discover and for the DS mock-up.

The original (soundtrack and game) loops one 19-bar arrangement; the spring /
summer and autumn / winter versions differ only in a few small notes
(analysis/REPORT.md section 3).  So this follows the soundtrack's form:
pickup + 19 bars, played twice, then bars 1-4 a third time while fading out.

Parts -> BBC SO Discover (score part, its articulations):
  Horn 1/2        Horns a4             Long / Short Staccatissimo (staccato dots)
  Trumpet 1/2     Trumpets a3          Long / Short Staccatissimo
  Tuba            Tuba                 Long / Short Staccatissimo
                  + Basses pizzicato doubling the staccato tuba at pitch (the
                    game's bass is short and plucked-sounding, REPORT.md 4)
  Crash, Snare, Bass drum   Untuned percussion (keys 60, 52, 48)
  Harp            Harp
  Violin I / II   Violins 1 / Violins 2   Long / Short Spiccato
  Violin III      Violins 2 (own stem)    Long / Short Spiccato
  Viola, Cello    Violas, Celli           Long / Short Spiccato
Staccato notes, and 16th/32nd notes inside runs, take the short patch.

Writes
  cache/arr_score.json        notes in seconds, for render_bbc.py --arr ... --tag score
  midi/route6_score_gm.mid    the same on GM channels (DS mock-up / soundfont)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import mido

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "score"))
import summer_score as S  # noqa: E402

TEMPO = 126.0                 # the game's effective tempo is 125.96 (REPORT.md 1)
LOOP = 76.0                   # beats per pass
BAR1 = S.bar_start(1)         # beat of bar 1 in summer_score's time line (4.0)
PASSES = 2
FADE_BARS = 4                 # third pass: bars 1-4, fading out, as on the soundtrack

PERC_KEY = {"cym": 60, "sd": 52, "bd": 48}     # BBC Discover untuned percussion
PART = {  # key: (stem, long preset, short preset)
    "hn1": ("Horns 1", "bbc_horn", "bbc_horn_stacc"),
    "hn2": ("Horns 2", "bbc_horn", "bbc_horn_stacc"),
    "tpt1": ("Trumpets 1", "bbc_trumpet", "bbc_trumpet_stacc"),
    "tpt2": ("Trumpets 2", "bbc_trumpet", "bbc_trumpet_stacc"),
    "tuba": ("Tuba", "bbc_tuba", "bbc_tuba_stacc"),
    "harp": ("Harp", "bbc_harp", "bbc_harp"),
    "vn1": ("Violins I", "bbc_violin1", "bbc_violin1_stacc"),
    "vn2": ("Violins II", "bbc_violin2", "bbc_violin2_stacc"),
    "vn3": ("Violins III", "bbc_violin2", "bbc_violin2_stacc"),
    "vla": ("Violas", "bbc_viola", "bbc_viola_stacc"),
    "vc": ("Celli", "bbc_cello", "bbc_cello_stacc"),
}
GAIN_DB = {  # balanced with balance_score.py: trumpets lead bars 1-4, violins I lead 5-10
    "Horns 1": -13.0, "Horns 1 stacc": 2.0, "Horns 2": -15.0, "Horns 2 stacc": 1.0,
    "Trumpets 1": -2.0, "Trumpets 1 stacc": 6.0, "Trumpets 2": -4.0, "Trumpets 2 stacc": 5.0,
    "Tuba": -6.0, "Tuba stacc": 9.0, "Basses pizz": -6.0, "Percussion": 2.0, "Harp": 7.0,
    "Violins I": 3.0, "Violins I stacc": 1.0, "Violins II": 0.0, "Violins II stacc": 8.0,
    "Violins III": -4.0, "Violins III stacc": 10.0, "Violas": 0.0, "Violas stacc": 3.0,
    "Celli": -5.0, "Celli stacc": 10.0,
}
# The hall (Jerusalem dtm/hall.py: RT60 2.0 s, tuned on concert recordings of a
# slow hymn) at render_bbc's -16 dB filled the gaps between this piece's 16ths:
# 40 ms into the next note the previous one was 12 dB down dry, 7.6 dB with the
# hall (check/reverb_clarity.py).  3 dB drier here: -8.9 dB, a nearer seat.
HALL_WET_DB = -19.0
HALL_STEM = {"Horns": "Horns", "Trumpets": "Trumpets", "Tuba": "Tuba", "Basses": "Basses",
             "Percussion": "Percussion", "Harp": "Harp", "Violins I": "Violins_I",
             "Violins II": "Violins_II", "Violins III": "Violins_II", "Violas": "Violas",
             "Celli": "Cellos"}


# A conductor's breath (merrybad.com/post-4281, "指揮者を意識してBPMを変更する"):
# the last two beats before the two big arrivals -- the C-major tutti of bar 11
# and the loop back to bar 1 -- are taken 2 bpm slower.  (start beat, beats)
# in summer_score's time line, repeated every pass.
DIPS = [(S.bar_start(10) + 2.0, 2.0), (S.bar_start(19) + 2.0, 2.0)]
DIP_BPM = 2.0


def seconds(beat: float) -> float:
    t = beat * 60.0 / TEMPO
    extra = 60.0 / (TEMPO - DIP_BPM) - 60.0 / TEMPO
    for p in range(PASSES + 1):
        for b0, n in DIPS:
            t += extra * min(max(beat - (b0 + p * LOOP), 0.0), n)
    return t


def in_run(n: dict, notes: list[dict]) -> bool:
    """a 16th/32nd note with at least two more short notes of the same part
    right before or after it (runs, arpeggios, fanfare figures)"""
    if n["d"] > 0.25 + 1e-9:
        return False
    same = sorted((m for m in notes if m["part"] == n["part"]), key=lambda m: m["s"])
    i = same.index(n)
    chain = 1
    for step in (-1, 1):
        j, t = i, n
        while 0 <= j + step < len(same):
            m = same[j + step]
            gap = (t["s"] - (m["s"] + m["d"])) if step < 0 else (m["s"] - (t["s"] + t["d"]))
            if m["d"] <= 0.25 + 1e-9 and abs(gap) < 1e-6:
                chain += 1
                j, t = j + step, m
            else:
                break
    return chain >= 3


def is_short(n: dict, notes: list[dict]) -> bool:
    """short patch: staccato notes, every 16th or shorter (the long patches are
    too slow to speak at 126 bpm and smear pickups such as E-flat D-flat | C),
    and notes inside runs"""
    if n["part"] in ("harp", "cym", "sd", "bd"):
        return False
    return n["staccato"] or n["d"] <= 0.25 + 1e-9 or in_run(n, notes)


def is_arrival(n: dict, notes: list[dict]) -> bool:
    """a long note that a figure of short notes leads straight into (the C of
    E-flat D-flat | C).  The long patches speak 20-110 ms after the short ones
    (figure_timing.py: Violins I +62 ms, Flutes +120 ms), so the figure seemed
    to stumble on its arrival; such notes get a short-patch attack layered on
    top (ATTACK_LAYER) and the long note sustains under it."""
    if n["part"] in ("harp", "cym", "sd", "bd") or is_short(n, notes):
        return False
    return any(m["part"] == n["part"] and m is not n and m["d"] <= 0.25 + 1e-9
               and abs(m["s"] + m["d"] - n["s"]) < 1e-6 for m in notes)


ATTACK_LAYER_DB = -2   # the attack layer's velocity re the note's own (a slight accent, on a strong beat)


def short_len(d: float) -> float:
    """sounding length (beats) of a short-patch note: a 16th 0.18 beat (0.085 s,
    ~70 %), so that runs and repeated notes have a gap to speak in (at 0.21
    beat the gate's fade met the next note: "running together"); an 8th or
    longer half its value"""
    return max(d * 0.5, min(0.18, d * 0.72))


BRASS = ("Horns", "Trumpets", "Tuba", "Trombones")
WINDS = ("Piccolo", "Flutes", "Oboes", "Clarinets", "Bassoons")


def long_len(stem: str, d_s: float) -> float:
    """sounding length (s) of a long-patch note of notated length d_s: a small
    gap before the next note, as a player's tonguing / bow change (brass most)"""
    if stem.startswith(BRASS):
        gap = min(0.07, 0.2 * d_s)
    elif stem.startswith(WINDS):
        gap = min(0.05, 0.15 * d_s)
    else:
        gap = min(0.035, 0.1 * d_s)
    return d_s - gap


def score_events():
    """summer_score notes -> list of (stem, preset, beat, length, pitch, dyn)
    in summer_score's own beats (one pass, pickup included)."""
    notes = S.notes()
    out = []
    for n in notes:
        k = n["part"]
        if k in PERC_KEY:
            key = PERC_KEY[k]
            if n["tremolo"]:   # snare roll: 32nd notes over the written value
                for i in range(round(n["d"] / 0.125)):
                    out.append(("Percussion", "bbc_perc", n["s"] + i * 0.125, 0.1, key,
                                n["vel"] if i == 0 else n["vel"] - 12))
            else:
                out.append(("Percussion", "bbc_perc", n["s"], 0.25, key, n["vel"]))
            continue
        stem, long_p, short_p = PART[k]
        short = is_short(n, notes)
        if k == "harp":
            out.append((stem, long_p, n["s"], max(n["d"], 0.5), n["p"], n["vel"]))
        elif short:
            out.append((stem + " stacc", short_p, n["s"], short_len(n["d"]), n["p"], n["vel"]))
        else:
            out.append((stem, long_p, n["s"], long_len(stem, n["d"] * 60.0 / TEMPO) * TEMPO / 60.0, n["p"], n["vel"]))
            if is_arrival(n, notes):
                out.append((stem + " stacc", short_p, n["s"], 0.21, n["p"], n["vel"] + ATTACK_LAYER_DB))
        if k == "tuba" and n["staccato"]:
            out.append(("Basses pizz", "bbc_bass_pizz", n["s"], n["d"] * 0.5, n["p"], n["vel"]))
    return out


def song_events():
    """all passes; song beat 0 = the lead-in bar of summer_score (pickup at 3.5)"""
    ev = score_events()
    out = []
    for p in range(PASSES + 1):
        for stem, preset, s, d, pitch, dyn in ev:
            if s < BAR1 and p > 0:
                continue                      # the pickup is played once
            if p == PASSES and s >= BAR1 + 4 * FADE_BARS:
                continue
            out.append((stem, preset, s + p * LOOP, d, pitch, dyn))
    return out


def write_jobs(path: Path) -> None:
    jobs: dict[str, dict] = {}
    for stem, preset, s, d, pitch, dyn in song_events():
        j = jobs.setdefault(stem, dict(preset=preset, notes=[]))
        assert j["preset"] == preset, (stem, preset)
        j["notes"].append(dict(on=round(seconds(s), 4), off=round(seconds(s + d), 4), p=pitch,
                               dyn=int(max(20, min(120, dyn)))))
    for j in jobs.values():
        j["notes"].sort(key=lambda n: (n["on"], n["p"]))
    fade0 = seconds(BAR1 + PASSES * LOOP) + 0.7
    fade1 = seconds(BAR1 + PASSES * LOOP + 4 * FADE_BARS)
    path.write_text(json.dumps(dict(end_s=fade1 + 1.0, fade_s=[fade0, fade1], gain_db=GAIN_DB,
                                    hall_stem=HALL_STEM, hall_wet_db=HALL_WET_DB, jobs=jobs), indent=0))
    print(f"{sum(len(j['notes']) for j in jobs.values())} notes in {len(jobs)} stems, "
          f"fade {fade0:.1f}-{fade1:.1f} s -> {path}")


GM = {  # part: (channel, program, name)
    "hn1": (0, 60, "Horn 1"), "hn2": (1, 60, "Horn 2"), "tpt1": (2, 56, "Trumpet 1"),
    "tpt2": (3, 56, "Trumpet 2"), "tuba": (4, 58, "Tuba"), "harp": (5, 46, "Harp"),
    "vn1": (6, 48, "Violin I"), "vn2": (7, 48, "Violin II"), "vn3": (8, 48, "Violin III"),
    "vla": (10, 48, "Viola"), "vc": (11, 48, "Cello"),
    "cym": (9, 0, "Crash Cymbal"), "sd": (9, 0, "Snare Drum"), "bd": (9, 0, "Bass Drum"),
}
GM_DRUM = {"cym": 49, "sd": 38, "bd": 36}
GM_DRUM_VEL = {"cym": 0.8, "sd": 0.8, "bd": 0.7}   # the GM kit's bass drum is far boomier than the game's
GM_VOLUME = {0: 100, 1: 92, 2: 108, 3: 98, 4: 100, 5: 104, 6: 112, 7: 102, 8: 88, 9: 80, 10: 88, 11: 96}  # CC7 per channel


def write_gm(path: Path) -> None:
    """the score parts only (no added basses), musical time, for the DS mock-up"""
    tpq = 480
    notes = S.notes()
    mf = mido.MidiFile(type=1, ticks_per_beat=tpq)
    cond = mido.MidiTrack()
    cond.append(mido.MetaMessage("track_name", name="Route 6 - game instrumentation (score)"))
    cond.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(TEMPO)))
    cond.append(mido.MetaMessage("time_signature", numerator=4, denominator=4))
    mf.tracks.append(cond)
    for key, (ch, prog, name) in GM.items():
        ev = []
        for p in range(PASSES + 1):
            for n in notes:
                if n["part"] != key or (n["s"] < BAR1 and p > 0):
                    continue
                if p == PASSES and n["s"] >= BAR1 + 4 * FADE_BARS:
                    continue
                s = n["s"] + p * LOOP
                if key in GM_DRUM:
                    hits = [(s + i * 0.125, n["vel"] - (12 if i else 0)) for i in range(round(n["d"] / 0.125))] \
                        if n["tremolo"] else [(s, n["vel"])]
                    for t, v in hits:
                        v = max(1, round(v * GM_DRUM_VEL[key]))
                        ev.append((round(t * tpq), 1, mido.Message("note_on", channel=9, note=GM_DRUM[key], velocity=v)))
                        ev.append((round((t + 0.1) * tpq), 0, mido.Message("note_off", channel=9, note=GM_DRUM[key], velocity=0)))
                    continue
                d = n["d"] * (0.5 if n["staccato"] else 0.97)
                ev.append((round(s * tpq), 1, mido.Message("note_on", channel=ch, note=n["p"], velocity=n["vel"])))
                ev.append((round((s + d) * tpq), 0, mido.Message("note_off", channel=ch, note=n["p"], velocity=0)))
        tr = mido.MidiTrack()
        tr.append(mido.MetaMessage("track_name", name=name))
        if ch != 9:
            tr.append(mido.Message("program_change", channel=ch, program=prog))
        if key not in ("sd", "bd"):
            tr.append(mido.Message("control_change", channel=ch, control=7, value=GM_VOLUME[ch]))
        now = 0
        for tk, _, m in sorted(ev, key=lambda e: (e[0], e[1])):
            tr.append(m.copy(time=tk - now))
            now = tk
        mf.tracks.append(tr)
    mf.save(path)
    print(f"GM: {len(mf.tracks) - 1} tracks, {mf.length:.1f} s -> {path}")


if __name__ == "__main__":
    write_jobs(ROOT / "cache" / "arr_score.json")
    write_gm(ROOT / "midi" / "route6_score_gm.mid")
