#!/usr/bin/env python3
"""
calibrate.py -- measure how loud each Custom-Jerusalem preset actually is at
the same written dynamic (mf, CC1 from build_midi's mapping) and derive gain
offsets so that the orchestra balances like a real one before any mixing.

Trial render 1 showed why this is needed: VPO3's solo woodwind patches came out
~10 dB hotter than its string sections (bassoons 31 % / clarinets 23 % of the
mix energy, all strings together 17 %).

Method: per preset, 5 notes across its natural register (1.6 s sustained, or
0.25 s for *_stacc presets), K-weighted momentary loudness (400 ms) max per
note, power-averaged.  Offset = (target balance) - (measured re Violins I).
Output: midi/calibration.json  {preset: gain_db}
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import mido
import numpy as np
import pyloudnorm as pyln
import soundfile as sf

from build_midi import CC_AT_FF, DYN_DB, GAIN_CC1
from sources import BBC_SHORT_VEL, EXTRA_SFZ, base_preset, is_bbc, is_muse, level_to_cc11

ROOT = Path(__file__).resolve().parents[1]
from _paths import REPO  # noqa: E402  (also puts dtm/ on sys.path)
SFIZZ = REPO / "_tools.nosync" / "bin" / "sfizz_render"
PRESETS = REPO / "libraries" / "VPO3" / "Virtual-Playing-Orchestra3" / "Custom-Jerusalem"
WORK = ROOT / "_render_cache.nosync" / "calibration"
SR = 44100

# concert MIDI notes in each instrument's natural register
REG = {"flute_solo": [69, 74, 76, 79, 81], "oboe_solo": [62, 67, 71, 74, 76],
       "clarinet_solo": [57, 62, 65, 69, 72], "bassoon_solo": [45, 50, 55, 57, 62],
       "horn_solo": [53, 57, 62, 65, 67], "trumpet_solo": [62, 67, 69, 72, 74],
       "trombone_solo": [48, 53, 57, 60, 62], "basstrombone_solo": [38, 43, 45, 50, 53],
       "violin1_sec": [62, 67, 71, 74, 79], "violin2_sec": [62, 67, 71, 74, 79],
       "viola_sec": [55, 60, 62, 67, 69], "cello_sec": [43, 48, 50, 55, 57],
       "bass_sec": [31, 36, 38, 43, 45], "choir_mixed": [62, 64, 67, 69, 71],
       "timpani": [45, 50, 45, 50, 45],
       "tuba": [29, 34, 38, 41, 45], "gu_pipe_organ": [43, 50, 55, 60, 64],
       # A8 recorded organs (organ.py): manuals as the GM organ, pedal = the bass line
       "org_vcsl": [43, 50, 55, 60, 64], "org_burea": [43, 50, 55, 60, 64],
       "org_vcsl_ped": [26, 31, 33, 38, 43], "org_burea_ped": [26, 31, 33, 38, 43],
       "org_vcslb": [43, 50, 55, 60, 64], "org_vcslb_ped": [26, 31, 33, 38, 43]}
# target loudness at equal dynamic, dB relative to the 1st-violin section
# (one player for winds/brass, a whole section for strings)
TARGET = {"violin1_sec": 0.0, "violin2_sec": -1.0, "viola_sec": -1.5, "cello_sec": -1.0,
          "bass_sec": -2.5, "flute_solo": -6.5, "oboe_solo": -6.0, "clarinet_solo": -6.5,
          "bassoon_solo": -7.0, "horn_solo": -3.5, "trumpet_solo": -3.5, "trombone_solo": -3.5,
          "basstrombone_solo": -3.5, "choir_mixed": -2.5, "timpani": -5.0,
          "tuba": -3.5, "gu_pipe_organ": -6.0,   # arrangement parts (A5)
          "org_vcsl": -6.0, "org_burea": -6.0, "org_vcsl_ped": -6.0, "org_burea_ped": -6.0,
          "org_vcslb": -6.0, "org_vcslb_ped": -6.0}
STACC_TARGET_REL = -1.0  # staccato notes a touch under the sustained level


def midi_for(preset: str, stacc: bool) -> Path:
    base = base_preset(preset).replace("_stacc", "")   # register / target of the VPO3 equivalent
    mid = mido.MidiFile(ticks_per_beat=960)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120)))
    if is_bbc(preset):  # BBC SO: CC1 held at 127, dynamics on CC11 (see sources.py)
        tr.append(mido.Message("control_change", control=1, value=127))
        tr.append(mido.Message("control_change", control=11, value=level_to_cc11(DYN_DB["mf"], preset)))
    elif base in GAIN_CC1:
        cc = int(round(CC_AT_FF + DYN_DB["mf"] * 127.0 / GAIN_CC1[base]))
        tr.append(mido.Message("control_change", control=1, value=cc))
    if base == "timpani":
        vel = int(round(127 * 10 ** ((DYN_DB["mf"] - 3.0) / 40.0)))
    elif is_bbc(preset):
        vel = BBC_SHORT_VEL if stacc else 64
    elif base == "gu_pipe_organ" or base.startswith("org_"):
        vel = 100
    else:
        vel = 90 if stacc else 40
    note_len = 0.25 if stacc else (1.0 if base == "timpani" else 1.6)
    gap = 1.4
    tick = lambda s: int(s * 1920)  # noqa: E731  (120 bpm, 960 tpq)
    t_prev = 0
    for i, n in enumerate(REG[base]):
        t_on = 0.5 + i * (note_len + gap)
        tr.append(mido.Message("note_on", note=n, velocity=vel, time=tick(t_on) - t_prev))
        tr.append(mido.Message("note_off", note=n, velocity=0, time=tick(note_len)))
        t_prev = tick(t_on + note_len)
    tr.append(mido.MetaMessage("end_of_track", time=1920 * 2))
    p = WORK / f"{preset}.mid"
    mid.save(p)
    return p


def measure(preset: str) -> float:
    stacc = preset.endswith("_stacc")
    w = WORK / f"{preset}.wav"
    if is_muse(preset):   # MuseScore + Muse Sounds: notation at mf, own timing
        import muse
        xml = WORK / f"{preset}.musicxml"
        t_first, note_len, gap = muse.calibration_xml(preset, REG[base_preset(preset)], xml)
        muse.render_xml(xml, w, muse.PRESETS[preset][2], muse.PRESETS[preset][0])
        x, _ = sf.read(w, dtype="float64", always_2d=True)
        return _loudness(x, t_first, note_len, gap)
    if preset.startswith("sso_"):        # A17: SSO at mf -- CC1 / CC11 (longs) or velocity (shorts)
        import sso
        base = base_preset(preset).replace("_stacc", "")
        mid = mido.MidiFile(ticks_per_beat=960)
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120)))
        pit = REG[base]
        c1, c11 = sso.level_to_cc(preset, DYN_DB["mf"], int(np.median(pit)))
        tr.append(mido.Message("control_change", control=1, value=c1))
        tr.append(mido.Message("control_change", control=11, value=c11))
        note_len = 0.25 if stacc else (1.0 if base == "timpani" else 1.6)
        t_prev = 0
        for i, n in enumerate(pit):
            vel = sso.level_to_vel(preset, DYN_DB["mf"], n) if sso.uses_velocity(preset) else 100
            t_on = int((0.5 + i * (note_len + 1.4)) * 1920)
            tr.append(mido.Message("note_on", note=n, velocity=vel, time=t_on - t_prev))
            tr.append(mido.Message("note_off", note=n, velocity=0, time=int(note_len * 1920)))
            t_prev = t_on + int(note_len * 1920)
        m = WORK / f"{preset}.mid"
        mid.save(m)
        sso.render_job(preset, m, w, 0.5 + 5 * (note_len + 1.4) + 1.0)
        x, _ = sf.read(w, dtype="float64", always_2d=True)
        adv = int(round(sso.advance_ms(preset) * SR / 1000.0))
        return _loudness(x[adv:], 0.5, note_len, 1.4)
    m = midi_for(preset, stacc)
    if preset.startswith("org_"):
        import organ
        x = organ.render_midi(preset, m, 0.5 + 5 * 3.0).astype(np.float64)
        sf.write(w, x, SR, subtype="FLOAT")
    elif is_bbc(preset):
        import bbc
        x = bbc.render_midi(preset, m, 0.5 + 5 * (0.25 if stacc else 1.6) + 5 * 1.4 + 2.0).astype(np.float64)
        adv = int(round(bbc.advance_ms(preset) * SR / 1000.0))  # same alignment as render.py
        x = x[adv:]
        sf.write(w, x, SR, subtype="FLOAT")
    else:
        sfz = REPO / EXTRA_SFZ[preset] if preset in EXTRA_SFZ else PRESETS / f"{preset}.sfz"
        subprocess.run([str(SFIZZ), "--sfz", str(sfz), "--midi", str(m),
                        "--wav", str(w), "-s", str(SR), "-q", "3"], check=True, capture_output=True)
        x, _ = sf.read(w, dtype="float64", always_2d=True)
    note_len = 0.25 if stacc else (1.0 if base_preset(preset) == "timpani" else 1.6)
    return _loudness(x, 0.5, note_len, 1.4)


def _loudness(x, t_first: float, note_len: float, gap: float) -> float:
    meter = pyln.Meter(SR, block_size=0.4)
    vals = []
    for i in range(5):
        t0 = t_first + i * (note_len + gap)
        best = -120.0
        for s in np.arange(t0, t0 + max(note_len, 0.4) + 0.3, 0.05):
            seg = x[int(s * SR):int((s + 0.4) * SR)]
            if len(seg) < int(0.4 * SR):
                continue
            best = max(best, meter.integrated_loudness(seg))
        vals.append(best)
    return float(10 * np.log10(np.mean(10 ** (np.array(vals) / 10))))


def main(only: list[str] | None = None):
    """calibrate.py [preset ...]: with presets, measure only those and keep the
    other measurements of midi/calibration.json"""
    WORK.mkdir(parents=True, exist_ok=True)
    # all VPO3 presets (violin1_sec is the reference) + the BBC / Muse / organ presets in use
    used = {j["preset"] for j in json.loads((ROOT / "midi" / "jobs.json").read_text())["jobs"]}
    names = sorted({p.stem for p in PRESETS.glob("*.sfz")}
                   | {u for u in used if is_bbc(u) or is_muse(u) or u in EXTRA_SFZ or u.startswith("org_")})
    if only:
        old = json.loads((ROOT / "midi" / "calibration.json").read_text())["measured_lufs_momentary"]
        names = sorted(set(old) | set(only))
        meas = {n: (measure(n) if n in only else old[n]) for n in names}
    else:
        meas = {n: measure(n) for n in names}
    ref = meas["violin1_sec"]
    cal = {}
    for n in names:
        base = base_preset(n).replace("_stacc", "")
        tgt = TARGET[base] + (STACC_TARGET_REL if n.endswith("_stacc") else 0.0)
        cal[n] = round(tgt - (meas[n] - ref), 2)
    # a 0.25 s note under-reads in a 400 ms window (temporal integration), so
    # keep staccato presets within -3..+4 dB of their sustain preset
    for n in names:
        if n.endswith("_stacc"):
            base = n.replace("_stacc", "")
            cal[n] = round(cal[base] + float(np.clip(cal[n] - cal[base], -3.0, 4.0)), 2)
    out = dict(method=__doc__.strip().splitlines()[0], reference="violin1_sec",
               measured_lufs_momentary=meas, target_rel_db=TARGET, gain_db=cal)
    (ROOT / "midi" / "calibration.json").write_text(json.dumps(out, indent=1))
    for n in names:
        print(f"  {n:26s} measured {meas[n]:6.1f} LUFS(M)  -> gain {cal[n]:+6.1f} dB")


if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or None)
