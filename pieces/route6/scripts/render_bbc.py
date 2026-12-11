#!/usr/bin/env python3
"""
render_bbc.py -- render cache/arrangement.json with BBC SO Discover and mix.

Per track: long patches are split into monophonic lanes (so the attack
compensation of one note does not lift another), each lane rendered headless
(bbcx -> Jerusalem dtm/bbc.py), the slow Spitfire swell flattened
(bbc.attack_gain) and the audio advanced by the patch's onset time.  Stems are
short patches gated to their written length (short_gate), stems
grouped by orchestral section, sent to the hall (dtm/hall.py; the measured MAIR hall) and
summed.

  python render_bbc.py            # render all tracks (cached) + mix
  python render_bbc.py --mix      # mix only, from the cached stems
  JERUSALEM_HALL_IR=synth python render_bbc.py --mix ...  # the shoebox hall model -> *_synth
"""
from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mido
import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bbcx  # noqa: E402
from bbcx import bbc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def _opt(flag: str, default: str) -> str:
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


# --arr cache/x.json --tag x : another arrangement, with its own stems and render name
ARR = ROOT / _opt("--arr", "cache/arrangement.json")
TAG = _opt("--tag", "")
STEMS = ROOT / "cache" / (f"stems_{TAG}" if TAG else "stems")
LANES = ROOT / "cache" / (f"lanes_{TAG}" if TAG else "lanes")
OUT_NAME = f"route6_bbc_{TAG}" if TAG else "route6_bbc"
# The hall: this piece uses the measured one (MAIR, St Paul's Hall, Huddersfield; the
# user preferred it to the shoebox model, 2026-12-07).  dtm/hall.py reads the choice
# from JERUSALEM_HALL_IR when mix() imports it; JERUSALEM_HALL_IR=synth for the model,
# whose mix gets its own name.
import os  # noqa: E402
os.environ.setdefault("JERUSALEM_HALL_IR", "mair")
if os.environ["JERUSALEM_HALL_IR"] != "mair":
    OUT_NAME += "_" + os.environ["JERUSALEM_HALL_IR"]
SR = bbc.SR
TAIL_S = 4.0

GAIN_DB = {   # balanced from balance.py (level of each stem while it plays, per section)
    "Flute": 0.0, "Flute stacc": 0.0, "Oboe": 1.0, "Clarinet": -4.0, "Clarinet stacc": 6.0,
    "Bassoon": -2.0, "Bassoon stacc": 6.0, "Horns": -13.0, "Horns stacc": -5.0,
    "Trumpets": -3.0, "Trumpets stacc": -3.0, "Trombones": -3.0, "Trombones stacc": -3.0,
    "Tuba": -3.0, "Tuba stacc": -3.0, "Timpani": -2.0, "Percussion": 3.0, "Glockenspiel": 5.0,
    "Harp": 8.0, "Violins I": 1.0, "Violins I spicc": 0.0, "Violins II": -1.0, "Violins II spicc": 3.0,
    "Violins II pizz": 5.0, "Violas": 0.0, "Violas spicc": -2.0, "Violas pizz": 5.0, "Celli": -3.0,
    "Celli spicc": 0.0, "Celli pizz": 6.0, "Basses": -8.0, "Basses pizz": -2.0,
}
HALL_STEM = {"Flute": "Flutes", "Oboe": "Oboes", "Clarinet": "Clarinets", "Bassoon": "Bassoons",
             "Horns": "Horns", "Trumpets": "Trumpets", "Trombones": "Trombones", "Tuba": "Tuba",
             "Timpani": "Timpani", "Percussion": "Percussion", "Glockenspiel": "Percussion", "Harp": "Harp",
             "Violins I": "Violins_I", "Violins II": "Violins_II", "Violas": "Violas", "Celli": "Cellos",
             "Basses": "Basses"}
HALL_WET_DB = -16.0
HALL_SEND_DB = {"Percussion": 4.0, "Timpani": 2.0}


def is_long(preset: str) -> bool:
    return preset in bbc.PRESETS and not preset.endswith("_stacc")


# Short patches (Staccatissimo / Spiccato) play their whole sample whatever the
# note-off: the brass shorts hold their body ~0.17 s and keep a room tail near
# -15 dB for another 0.3 s, longer than a 16th at 126 bpm (0.12 s).  Heard as
# the pickups "running into each other" (listening note, 2026-12-07).  Short
# stems are therefore rendered in two alternating lanes and each note is cut
# after its written length: hold to its off, then a GATE_FADE_S fade down to
# GATE_FLOOR_DB (the hall send supplies the reverb).
GATE_FLOOR_DB = -14.0
GATE_FADE_S = 0.03
GATE_OPEN_S = 0.012


def is_short(preset: str) -> bool:
    return preset.endswith("_stacc")


def short_gate(notes: list[dict], n: int, adv_s: float) -> np.ndarray:
    """gain curve (plugin time) for one lane of a short patch.  A note is held
    to its off, but never past the start of the next note of the stem
    (x["next"], plugin time): repeated 16ths (A-flat A-flat D-flat D-flat ...)
    otherwise ran into each other, the next sample starting 30-40 ms before
    its beat (the onset advance) while the last one was still at full level."""
    floor = 10 ** (GATE_FLOOR_DB / 20)
    g = np.full(n, floor, np.float32)
    fade = int(GATE_FADE_S * SR)
    ramp = floor + (1 - floor) * 0.5 * (1 + np.cos(np.linspace(0, np.pi, fade)))
    opn = int(GATE_OPEN_S * SR)
    rise = floor + (1 - floor) * np.linspace(0, 1, opn)
    for x in notes:
        # x["on"] is when the sample starts (moved earlier by the onset fix);
        # the note is heard from its own time to its written end, and the next
        # note is heard at its own time: both + adv_s in plugin time
        a = max(0, int((x["on"] - GATE_OPEN_S) * SR))
        end = x.get("off0", x["off"]) + adv_s
        if x.get("next") is not None:
            end = min(end, x["next"] + adv_s - GATE_FADE_S + 0.01)
        end = max(x.get("on0", x["on"]) + adv_s + 0.04, end)
        b = min(n, int(end * SR))
        seg = np.concatenate([rise, np.ones(max(0, b - a - opn)), ramp])[: max(0, min(n, b + fade) - a)]
        g[a:a + len(seg)] = np.maximum(g[a:a + len(seg)], seg)
    return g


# Onset calibration (onset_cal.py): how late each patch is heard to start, per
# pitch, after the attack compensation and the patch's own advance.  Every note
# is moved so that it is heard ONSET_TARGET_MS after its time: Violins I long
# notes came 60 ms after the shorts, the Flutes' G5-B5 120-150 ms.
ONSET_CAL_FILE = ROOT / "cache" / "onset_cal.json"
ONSET_CAL = json.loads(ONSET_CAL_FILE.read_text()) if ONSET_CAL_FILE.exists() else {}
ONSET_TARGET_MS = 5.0
ONSET_FIX_MS = (-15.0, 150.0)


def onset_fix_s(preset: str, p: int) -> float:
    """seconds to move a note earlier: the median of its pitch's measured onset
    and its neighbours' (+-2 semitones; the nearest measured pitches outside)"""
    cal = ONSET_CAL.get(preset)
    if not cal:
        return 0.0
    pts = sorted((int(k), v) for k, v in cal.items())
    near = [v for k, v in pts if abs(k - p) <= 2] or [min(pts, key=lambda kv: abs(kv[0] - p))[1]]
    return float(np.clip(np.median(near) - ONSET_TARGET_MS, *ONSET_FIX_MS)) / 1000.0


# Level calibration (onset_cal.py, same notes): some pitches of a patch come out
# far louder or softer than their neighbours (Clarinets staccatissimo A-flat 3
# -6 dB, Celli spiccato G3 -5 dB, Violins II long C#4 +10 dB) -- heard as notes
# of a figure that "are not played".  Each note gets -LEVEL_FIX_SHARE of its
# pitch's deviation (re a line through +-5 semitones), when over LEVEL_FIX_MIN_DB.
LEVEL_CAL_FILE = ROOT / "cache" / "level_cal.json"
LEVEL_CAL = json.loads(LEVEL_CAL_FILE.read_text()) if LEVEL_CAL_FILE.exists() else {}
LEVEL_FIX_SHARE, LEVEL_FIX_MIN_DB, LEVEL_FIX_MAX_DB = 0.9, 1.5, 12.0


def level_fix_db(preset: str, p: int) -> float:
    from onset_cal import level_dev
    lv = LEVEL_CAL.get(preset)
    if not lv:
        return 0.0
    dev = level_dev(lv).get(p)
    if dev is None:   # outside the measured range: the nearest measured pitch's
        dev = level_dev(lv)[min((int(k) for k in lv), key=lambda q: abs(q - p))]
    if abs(dev) < LEVEL_FIX_MIN_DB:
        return 0.0
    return float(-np.clip(dev, -LEVEL_FIX_MAX_DB, LEVEL_FIX_MAX_DB) * LEVEL_FIX_SHARE)


def level_curve(notes: list[dict], n: int, preset: str) -> np.ndarray:
    """per-note gain (plugin time) for one lane: each note's fix from 12 ms
    before it until 12 ms before the lane's next note, 10 ms ramps"""
    g = np.ones(n, np.float32)
    ramp = int(0.01 * SR)
    ns = sorted(notes, key=lambda m: m["on"])
    for i, m in enumerate(ns):
        db = level_fix_db(preset, m["p"])
        if db == 0.0:
            continue
        a = max(0, int((m["on"] - 0.012) * SR))
        b = min(n, int((ns[i + 1]["on"] - 0.012) * SR)) if i + 1 < len(ns) else n
        if b <= a:
            continue
        seg = np.full(b - a, 10 ** (db / 20), np.float32)
        r = min(ramp, len(seg) // 2)
        if r > 0:
            seg[:r] = np.linspace(1.0, seg[r], r)
            seg[-r:] = np.linspace(seg[-r - 1], 1.0, r)
        g[a:b] = seg
    return g


def timed(notes: list[dict], preset: str) -> list[dict]:
    """the notes moved by their onset fix, each short one told where the next
    note of the stem starts (for the gate)"""
    out = []
    for n in notes:
        f = onset_fix_s(preset, n["p"])
        m = dict(n, on=max(0.0, round(n["on"] - f, 4)), off=round(n["off"] - f, 4), on0=n["on"], off0=n["off"])
        if "env" in n:
            m["env"] = [[round(t - f, 4), v] for t, v in n["env"]]
        out.append(m)
    out.sort(key=lambda m: (m["on"], m["p"]))
    ons0 = sorted(m["on0"] for m in out)
    for m in out:   # the next note's own (unmoved) time
        m["next"] = next((t for t in ons0 if t > m["on0"] + 0.02), None)
    return out


def lanes_of(notes: list[dict], long_: bool, short_: bool = False) -> list[list[dict]]:
    if short_:
        return [ln for ln in (notes[0::2], notes[1::2]) if ln]
    if not long_:
        return [notes]
    lanes: list[list[dict]] = []
    for n in notes:
        for ln in lanes:
            if ln[-1]["off"] <= n["on"] + 0.01:
                ln.append(n)
                break
        else:
            lanes.append([n])
    return lanes


def lane_midi(notes: list[dict], path: Path, long_: bool, cc1: int | None = None) -> None:
    """absolute time: 120 bpm, 480 tpq -> 960 ticks per second.  Short lanes
    keep one CC1 for the whole stem (cc1): the two lanes of a short stem
    must not differ in level"""
    mf = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack()
    mf.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000, time=0))
    ev = [(0, 0, mido.Message("control_change", control=11, value=100)),
          (0, 0, mido.Message("control_change", control=1, value=cc1 if cc1 is not None else notes[0]["dyn"]))]
    for n in notes:
        a = round(n["on"] * 960)
        if long_:
            ev.append((max(0, a - 10), 1, mido.Message("control_change", control=1, value=n["dyn"])))
            for t, v in n.get("env", []):   # optional CC1 shape over the note: [[seconds, value], ...]
                ev.append((round(t * 960), 1, mido.Message("control_change", control=1, value=int(v))))
        ev.append((a, 3, mido.Message("note_on", note=n["p"], velocity=n.get("vel", n["dyn"]))))
        ev.append((round(n["off"] * 960), 2, mido.Message("note_off", note=n["p"], velocity=0)))
    now = 0
    for tk, _, m in sorted(ev, key=lambda e: (e[0], e[1])):
        tr.append(m.copy(time=tk - now))
        now = tk
    mf.save(path)


def dropouts(y: np.ndarray, notes: list[dict]) -> list[float]:
    m = y.mean(axis=1)
    bad = []
    for n in notes:
        a, b = int((n["on"] + 0.05) * SR), int(min(n["off"], n["on"] + 0.4) * SR)
        if b > a and np.sqrt(np.mean(m[a:b] ** 2)) < 10 ** (-80 / 20):
            bad.append(n["on"])
    return bad


def render_track(args) -> str:
    name, job, end_s = args
    out = STEMS / f"{name}.wav"
    import hashlib
    key = [job, end_s, ONSET_CAL.get(job["preset"]), ONSET_TARGET_MS, LEVEL_CAL.get(job["preset"]),
           LEVEL_FIX_SHARE, LEVEL_FIX_MIN_DB, LEVEL_FIX_MAX_DB] + (
        [GATE_FLOOR_DB, GATE_FADE_S, GATE_OPEN_S, "next-unmoved", "cc1-stem"] if is_short(job["preset"]) else [])
    h = hashlib.sha1(json.dumps(key, sort_keys=True).encode()).hexdigest()
    tag = out.with_suffix(".sha1")
    if out.exists() and (not tag.exists() or tag.read_text() == h):
        return f"{name}: cached"
    preset = job["preset"]
    notes = timed(job["notes"], preset)
    long_ = is_long(preset)
    short_ = is_short(preset)
    adv_s = bbc.advance_ms(preset) / 1000.0
    x = None
    lanes = lanes_of(notes, long_, short_)
    for i, ln in enumerate(lanes):
        p = LANES / f"{name.replace(' ', '_')}_{i}.mid"
        lane_midi(ln, p, long_, None if long_ else notes[0]["dyn"])
        best = None
        for attempt in range(4):
            y = bbcx.render_midi(preset, p, end_s + TAIL_S)
            bad = dropouts(y, ln)
            if best is None or len(bad) < len(best[1]):
                best = (y, bad)
            if not bad:
                break
        y, bad = best
        if long_:
            y = y * bbc.attack_gain(preset, [n["on"] for n in ln], len(y), [n["p"] for n in ln])[:, None]
        elif short_:
            y = y * short_gate(ln, len(y), adv_s)[:, None]
        y = y * level_curve(ln, len(y), preset)[:, None]
        x = y if x is None else x + y
    adv = int(round(bbc.advance_ms(preset) * SR / 1000.0))
    x = np.concatenate([x[adv:], np.zeros((adv, 2), np.float32)]).astype(np.float32)
    sf.write(out, x, SR, subtype="FLOAT")
    tag.write_text(h)
    return f"{name}: {len(lanes)} lane(s), advance {adv / SR * 1000:.0f} ms" + (f", DROPOUTS {bad}" if bad else "")


def mix() -> Path:
    import hall
    data = json.loads(ARR.read_text())
    gains = {**GAIN_DB, **data.get("gain_db", {})}
    hall_stem = {**HALL_STEM, **data.get("hall_stem", {})}
    groups: dict[str, np.ndarray] = {}
    dry = None
    report = []
    for name in data["jobs"]:
        y, _ = sf.read(STEMS / f"{name}.wav", dtype="float32")
        y = y * 10 ** (gains.get(name, 0.0) / 20)
        report.append((name, 20 * np.log10(np.sqrt(np.mean(y ** 2)) + 1e-12)))
        base = next(v for k, v in sorted(hall_stem.items(), key=lambda kv: -len(kv[0])) if name.startswith(k))
        dry = y if dry is None else dry[:max(len(dry), len(y))] + np.pad(y, ((0, max(0, len(dry) - len(y))), (0, 0)))
        g = groups.get(base)
        groups[base] = y if g is None else g + y
    wet = np.zeros_like(dry)
    for base, y in groups.items():
        g = 10 ** ((data.get("hall_wet_db", HALL_WET_DB) + HALL_SEND_DB.get(base, 0.0)) / 20)
        wet[:len(y)] += g * hall.apply(y, base)
    x = dry + wet
    # trim leading silence to 0.3 s before the first sound, fade the tail
    env = np.abs(x).max(axis=1)
    first = max(0, int(np.argmax(env > 1e-3)) - int(0.3 * SR))
    x = x[first:]
    # where the render starts in song time (make_loop.py cuts by song time)
    (ROOT / "cache" / f"mix_{OUT_NAME}.json").write_text(json.dumps(dict(first_sample=int(first), sr=SR)))
    last = len(x) - int(np.argmax(env[::-1] > 10 ** (-70 / 20))) + int(0.5 * SR)
    x = x[:min(len(x), last)]
    fade = data.get("fade_s")  # [start, end] in seconds of the song (before the trim)
    if fade:
        t = (np.arange(len(x)) + first) / SR
        g = np.clip((fade[1] - t) / (fade[1] - fade[0]), 0, 1) ** 2
        x *= g[:, None]
        x = x[:int((fade[1] - first / SR + 0.05) * SR)]
    x *= 0.9 / np.abs(x).max()
    out = ROOT / "renders" / f"{OUT_NAME}.wav"
    out.parent.mkdir(exist_ok=True)
    sf.write(out, x, SR, subtype="PCM_24")
    mp3 = out.with_suffix(".mp3")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(out), "-af",
                    "alimiter=limit=0.89:attack=5:release=80,loudnorm=I=-16:TP=-1.5:LRA=14",
                    "-ar", "44100", "-b:a", "256k", str(mp3)], check=True)
    for name, db in report:
        print(f"  {name:18s} {db:6.1f} dBFS rms")
    return mp3


def main():
    sys.path.insert(0, str(ROOT.parents[1] / "dtm"))
    if "--mix" not in sys.argv:
        STEMS.mkdir(parents=True, exist_ok=True)
        LANES.mkdir(parents=True, exist_ok=True)
        data = json.loads(ARR.read_text())
        skip = {sys.argv.index(f) + 1 for f in ("--arr", "--tag") if f in sys.argv}
        only = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and i not in skip]
        for name in only:
            (STEMS / f"{name}.wav").unlink(missing_ok=True)
        jobs = [(k, v, data["end_s"]) for k, v in data["jobs"].items()]
        with ProcessPoolExecutor(4) as ex:
            for msg in ex.map(render_track, jobs):
                print(" ", msg, flush=True)
    print(mix())


if __name__ == "__main__":
    main()
