#!/usr/bin/env python3
"""
sso.py -- Spitfire Symphony Orchestra Discover (Kontakt Player 8, VST3) rendering.

SSO Discover is an encrypted Kontakt Player library.  Kontakt itself saved one
state per instrument (libraries/SSO_states/<inst>.state, MIDI Omni; see
research/kontakt_sso/REPORT.md section 8); a state is recalled in DawDreamer
without the GUI.  Articulations are chosen by keyswitch notes (measured with
research/kontakt_sso/sso_ks_map.py); render_job injects the keyswitch at t = 0,
so a job MIDI only carries notes and CC1 / CC11.

Kontakt has to run in its own process started through research/kontakt_sso/krun.sh
(redirect.dylib: answers Kontakt's modal alerts, keeps its preference writes away
from the user's files) and must leave with os._exit (kexit; Kontakt crashes in its
exit-time destructors).  render_job therefore runs one subprocess per job.

Dynamics (calibration in libraries/SSO_states/calib.json, research/kontakt_sso/
sso_calibrate.py):
  * long presets: CC1 cross-fades the recorded layers and sets the level
    (about -19 dB from CC1 127 to 0); CC11 is a pure gain, 20*log10(v/127);
    velocity has no effect.  level_to_cc gives the CC1 at which CC1 alone
    reaches level_db (so the layer matches the dynamic) and lets CC11 supply
    only what CC1 cannot.
  * short presets (*_stacc) and timpani / harp: the velocity picks the layer
    and sets the level; CC1 has no effect.  level_to_vel gives that velocity;
    level_to_cc returns CC11 for the rest.

Usage:
  python scripts/sso.py test [preset ...]      # self-test (renders through render_job)
  python scripts/sso.py info                   # presets, keyswitches, curves
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = ROOT / "libraries" / "SSO_states"
CALIB = STATE_DIR / "calib.json"
KSSO = ROOT / "research" / "kontakt_sso"
KRUN = KSSO / "krun.sh"
PLUGIN = "/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3"
SR = 44100
BLOCK = 512
TAIL_S = 3.0          # release / room tail rendered after end_s
WARMUP_S = 1.0        # silent render after load_state (load_state already waits for the preload)

# preset -> (instrument state, articulation)
PRESETS = {
    "sso_violins": ("violins", "long"), "sso_violins_stacc": ("violins", "short"),
    "sso_violas": ("violas", "long"), "sso_violas_stacc": ("violas", "short"),
    "sso_celli": ("celli", "long"), "sso_celli_stacc": ("celli", "short"),
    "sso_basses": ("basses", "long"), "sso_basses_stacc": ("basses", "short"),
    "sso_flute": ("flute", "long"), "sso_flute_stacc": ("flute", "short"),
    "sso_piccolo": ("piccolo", "long"), "sso_piccolo_stacc": ("piccolo", "short"),
    "sso_oboe": ("oboe", "long"), "sso_oboe_stacc": ("oboe", "short"),
    "sso_clarinet": ("clarinet", "long"), "sso_clarinet_stacc": ("clarinet", "short"),
    "sso_bassoon": ("bassoon", "long"), "sso_bassoon_stacc": ("bassoon", "short"),
    "sso_horns_a2": ("horns_a2", "long"), "sso_horns_a2_stacc": ("horns_a2", "short"),
    "sso_horn_solo": ("horn_solo", "long"),
    "sso_trumpets_a2": ("trumpets_a2", "long"), "sso_trumpets_a2_stacc": ("trumpets_a2", "short"),
    "sso_tenor_trombones_a2": ("tenor_trombones_a2", "long"),
    "sso_tenor_trombones_a2_stacc": ("tenor_trombones_a2", "short"),
    "sso_bass_trombone": ("bass_trombone", "long"), "sso_bass_trombone_stacc": ("bass_trombone", "short"),
    "sso_tuba": ("tuba", "long"), "sso_tuba_stacc": ("tuba", "short"),
    "sso_timpani": ("timpani", "hit"),
    "sso_harp": ("harp", "hit"),
}

# keyswitch note (MIDI number, C-2 = 0) per instrument and articulation, measured
# headless (sso_ks_map.py / sso_ks_check.py).  Keys in between select articulations
# that exist only in the full SSO ("DEMO NOTE") and are silent.  None: no keyswitch
# is sent (the patch's default articulation).
KEYSWITCH = {
    # strings: Long / Spiccato (short) / Pizzicato / Tremolo
    "violins": {"long": 0, "short": 8, "pizzicato": 15, "tremolo": 22},
    "violas": {"long": 0, "short": 7, "pizzicato": 14, "tremolo": 21},
    "celli": {"long": 0, "short": 7, "pizzicato": 14, "tremolo": 21},
    "basses": {"long": 0, "short": 5, "pizzicato": 11, "tremolo": 16},
    # woodwinds: Long / Short Staccato
    "flute": {"long": 0, "short": 7},
    "piccolo": {"long": 0, "short": 6},
    "oboe": {"long": 0, "short": 5},
    "clarinet": {"long": 0, "short": 3},
    "bassoon": {"long": 0, "short": 6},
    # brass: Long / Short Staccato
    "horns_a2": {"long": 0, "short": 5},
    "horn_solo": {"long": 0},          # Performance patch (legato by overlapping notes)
    "trumpets_a2": {"long": 0, "short": 4},
    "tenor_trombones_a2": {"long": 0, "short": 4},
    "bass_trombone": {"long": 0, "short": 4},
    "tuba": {"long": 0, "short": 4},
    # percussion: single technique (Kickstart patches)
    "timpani": {"hit": None},
    "harp": {"hit": None},
}

# MIDI note offset added to every note: the timpani patch plays concert pitch P on
# key P + 12 (key 60 sounds C3 = MIDI 48; keys 48-72 = C2-C4; keys 84-109 repeat the
# same samples for two-finger playing)
TRANSPOSE = {"timpani": 12}

# playable keys (concert pitch, after TRANSPOSE) at the long / default articulation
RANGE = {"violins": (55, 91), "violas": (48, 88), "celli": (36, 82), "basses": (24, 54),
         "flute": (60, 91), "piccolo": (74, 98), "oboe": (58, 82), "clarinet": (50, 81),
         "bassoon": (34, 59), "horns_a2": (48, 72), "horn_solo": (48, 73), "trumpets_a2": (55, 80),
         "tenor_trombones_a2": (36, 61), "bass_trombone": (31, 55), "tuba": (31, 56),
         "timpani": (36, 60), "harp": (48, 84)}

DYN_REF = {"ff": 0.0, "f": -3.5, "mf": -7.0, "mp": -10.0, "p": -13.5, "pp": -17.5}   # build_midi.DYN_DB


# --------------------------------------------------------------------------
# calibration curves
# --------------------------------------------------------------------------
_CAL = None


def _cal(inst: str, art: str) -> dict:
    global _CAL
    if _CAL is None:
        _CAL = json.loads(CALIB.read_text())
    return _CAL[inst][art]


def _curve(d: dict, ref: str = "127") -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """{value: loudness dBFS} -> (values, dB re the value 'ref', monotone lower bound).

    The measured loudness is not monotonic everywhere: where two recorded layers
    cross-fade the RMS dips by 1-3 dB (bassoon, flute, tuba, horns around CC1 64-96)
    and round robins add +-1 dB.  The lower bound is the running minimum from the
    right, so it ends at 0 dB on 'ref' (ff stays on CC1 127) and the real loudness at
    any value is never below it."""
    xs = np.array(sorted(int(k) for k in d))
    ys = np.array([d[str(k)] for k in xs]) - d[ref]
    lo = np.minimum.accumulate(ys[::-1])[::-1]
    return xs, ys, lo


def _inverse(xs, ys, target):
    """smallest controller value at which the (non-decreasing) curve reaches target"""
    if target <= ys[0]:
        return float(xs[0])
    if target >= ys[-1]:
        return float(xs[-1])
    i = int(np.searchsorted(ys, target))
    x0, x1, y0, y1 = xs[i - 1], xs[i], ys[i - 1], ys[i]
    return float(x0 + (x1 - x0) * (target - y0) / max(y1 - y0, 1e-9))


def _table(c: dict, key: str, pitch: int | None, inst: str) -> dict:
    """the loudness table {value: dB} for key 'cc1' / 'vel': the median over the 5
    calibration pitches, or -- with pitch (concert MIDI note) -- interpolated between
    the two nearest calibration pitches, each relative to its own value 127"""
    by = c.get(key + "_by_pitch")
    if pitch is None or not by:
        return c[key]
    p = pitch + TRANSPOSE.get(inst, 0)          # the calibration used keys
    ps = sorted(int(q) for q in by)
    p = min(max(p, ps[0]), ps[-1])
    i = int(np.searchsorted(ps, p))
    p0, p1 = ps[max(i - 1, 0)], ps[min(i, len(ps) - 1)]
    w = 0.0 if p1 == p0 else (p - p0) / (p1 - p0)
    a, b = by[str(p0)], by[str(p1)]
    return {v: (1 - w) * (a[v] - a["127"]) + w * (b[v] - b["127"]) for v in a}


def _cc11_slope(c: dict) -> float:
    """CC11 law of a patch: gain = k * 20*log10(v/127).  Measured k = 1.00 in every SSO
    patch except the harp (k = 2.0: 64 -> -12 dB, 32 -> -24 dB)"""
    d = c["cc11"]
    ks = [(d[str(v)] - d["127"]) / (20 * np.log10(v / 127)) for v in (16, 32, 48, 64, 80, 96) if str(v) in d]
    return float(np.median(ks))


def _cc11_for(gain_db: float, k: float = 1.0) -> int:
    return int(np.clip(round(127 * 10 ** (min(gain_db, 0.0) / (20 * k))), 1, 127))


def uses_velocity(preset: str) -> bool:
    inst, art = PRESETS[preset]
    return art != "long"


def level_to_cc(preset: str, level_db: float, pitch: int | None = None) -> tuple[int, int]:
    """level in dB re ff (ff 0, mf -7, pp -17.5) -> (CC1, CC11).

    Long presets: CC1 = the value at which CC1 alone reaches level_db (so the
    recorded layer matches the dynamic); CC11 takes off what remains (below the
    level of CC1 0 -- violas, celli, piccolo at pp -- and the 1-3 dB the monotone
    bound leaves).  Velocity-driven presets (*_stacc, timpani, harp): CC1 has no
    effect (returned as 127); CC11 supplies what level_to_vel's velocity cannot reach.
    pitch (concert MIDI note, optional): use the curve at that pitch instead of the
    median over the range -- the layers' levels differ by up to ~5 dB across the
    range, more for velocity layers."""
    inst, art = PRESETS[preset]
    c = _cal(inst, art)
    k = _cc11_slope(c)
    level_db = min(level_db, 0.0)
    if art == "long":
        xs, ys, lo = _curve(_table(c, "cc1", pitch, inst))
        cc1 = int(round(_inverse(xs, lo, level_db)))
        rest = level_db - float(np.interp(cc1, xs, ys))     # <= ~0: CC11 takes off the rest
        return cc1, _cc11_for(rest, k)
    v = level_to_vel(preset, level_db, pitch)
    xs, ys, _ = _curve(_table(c, "vel", pitch, inst))
    rest = level_db - float(np.interp(v, xs, ys))
    return 127, _cc11_for(rest, k)


VEL_MIN = 16          # the calibration's softest velocity


def level_to_vel(preset: str, level_db: float, pitch: int | None = None) -> int:
    """velocity for level_db (dB re ff = velocity 127) in velocity-driven presets
    (*_stacc, timpani, harp); long presets: 100 (velocity has no effect there).
    pitch as in level_to_cc (recommended here: velocity layers differ per note)."""
    inst, art = PRESETS[preset]
    if art == "long":
        return 100
    xs, ys, lo = _curve(_table(_cal(inst, art), "vel", pitch, inst))
    keep = xs >= VEL_MIN
    return int(round(np.clip(_inverse(xs[keep], lo[keep], min(level_db, 0.0)), VEL_MIN, 127)))


def advance_ms(preset: str) -> float:
    """long presets: median time from note-on to -10 dB of the sustained level (CC1 64);
    short / percussion: time to -10 dB of the note's own peak.  render.py can advance
    the audio by this to put the perceived onset on the beat."""
    inst, art = PRESETS[preset]
    return float(_cal(inst, art)["onset_ms"]["m10"])


def ff_level_dbfs(preset: str) -> float:
    """loudness (RMS dBFS) at ff: CC1 127 / velocity 127, CC11 127 (calibration pitches)"""
    inst, art = PRESETS[preset]
    c = _cal(inst, art)
    return float(c["cc1"]["127"] if art == "long" else c["vel"]["127"])


# --------------------------------------------------------------------------
# rendering
# --------------------------------------------------------------------------
def render_job(preset: str, midi_path, out_wav, end_s: float, tail_s: float = TAIL_S,
               timeout: float = 900.0) -> float:
    """render one job MIDI (one track, absolute time 120 bpm / 960 tpq, notes + CC1/CC11)
    to a 44.1 kHz stereo float WAV of end_s + tail_s seconds, in a fresh Kontakt
    process; returns the peak (linear).  Safe to call from a ProcessPoolExecutor."""
    if preset not in PRESETS:
        raise KeyError(f"unknown SSO preset {preset}")
    cmd = [str(KRUN), str(Path(__file__).resolve()), "_render", preset,
           str(Path(midi_path).resolve()), str(Path(out_wav).resolve()), str(end_s), str(tail_s)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    peak = [ln for ln in r.stdout.splitlines() if ln.startswith("SSO_PEAK ")]
    if r.returncode != 0 or not peak:
        tail = "\n".join((r.stdout + r.stderr).splitlines()[-15:])
        raise RuntimeError(f"SSO render of {preset} failed (rc {r.returncode}):\n{tail}")
    return float(peak[-1].split()[1])


def _job_with_keyswitch(preset: str, src: Path, dst: Path):
    """copy a job MIDI with the preset's keyswitch at t = 0 and the instrument's transpose"""
    import mido
    inst, art = PRESETS[preset]
    ks = KEYSWITCH[inst].get(art)
    tr_off = TRANSPOSE.get(inst, 0)
    m = mido.MidiFile(src)
    out = mido.MidiFile(ticks_per_beat=m.ticks_per_beat)
    for tr in m.tracks:
        ev, now = [], 0
        for msg in tr:
            now += msg.time
            if tr_off and msg.type in ("note_on", "note_off"):
                msg = msg.copy(note=int(np.clip(msg.note + tr_off, 0, 127)))
            ev.append((now, 1, msg))
        if tr is m.tracks[0] and ks is not None:
            ev.append((0, 0, mido.Message("note_on", note=ks, velocity=100)))
            ev.append((m.ticks_per_beat // 40, 0, mido.Message("note_off", note=ks, velocity=0)))
        ev.sort(key=lambda e: (e[0], e[1]))
        t2, now = mido.MidiTrack(), 0
        for tick, _, msg in ev:
            t2.append(msg.copy(time=tick - now))
            now = tick
        out.tracks.append(t2)
    out.save(dst)


def _child_render(preset: str, midi: str, out_wav: str, end_s: float, tail_s: float):
    """runs inside the krun.sh process"""
    sys.path.insert(0, str(KSSO))
    import kexit
    kexit.install()                            # leave with os._exit (Kontakt crashes in its destructors)
    import dawdreamer as daw
    import soundfile as sf
    inst, _ = PRESETS[preset]
    out = Path(out_wav)
    tmp = out.with_name(out.stem + f".sso{os.getpid()}.mid")
    _job_with_keyswitch(preset, Path(midi), tmp)
    try:
        eng = daw.RenderEngine(SR, BLOCK)
        p = eng.make_plugin_processor("sso", PLUGIN)
        p.load_state(str(STATE_DIR / f"{inst}.state"))
        eng.load_graph([(p, [])])
        eng.render(WARMUP_S)
        p.load_midi(str(tmp), clear_previous=True, beats=False, all_events=True)
        eng.load_graph([(p, [])])
        eng.render(end_s + tail_s)
        x = eng.get_audio()[:2].T.astype(np.float32).copy()
    finally:
        tmp.unlink(missing_ok=True)
    sf.write(out, x, SR, subtype="FLOAT")
    print(f"SSO_PEAK {float(np.abs(x).max()):.6f}", flush=True)


# --------------------------------------------------------------------------
# self-test
# --------------------------------------------------------------------------
# concert pitches between the calibration pitches (tests the interpolation)
TEST_NOTE = {"violins": 69, "violas": 62, "celli": 52, "basses": 40, "flute": 74, "piccolo": 86,
             "oboe": 69, "clarinet": 62, "bassoon": 48, "horns_a2": 57, "horn_solo": 57,
             "trumpets_a2": 67, "tenor_trombones_a2": 55, "bass_trombone": 45, "tuba": 40,
             "timpani": 45, "harp": 60}


def _test_job(preset: str, path: Path) -> list[tuple[str, float]]:
    """job MIDI in build_midi.write_job_midi's format: pp / mf / ff notes, CC1+CC11 set per note"""
    import mido
    inst, art = PRESETS[preset]
    n = TEST_NOTE[inst]
    m = mido.MidiFile(ticks_per_beat=960)
    tr = mido.MidiTrack()
    m.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120), time=0))
    ev, plan = [], []
    t = 0.6
    dur = 2.5 if art == "long" else 0.4
    for dyn in ("pp", "mf", "ff"):
        lvl = DYN_REF[dyn]
        c1, c11 = level_to_cc(preset, lvl, pitch=n)
        v = level_to_vel(preset, lvl, pitch=n)
        tk = int(round(t * 1920))
        ev += [(tk - 200, 1, mido.Message("control_change", control=1, value=c1)),
               (tk - 200, 1, mido.Message("control_change", control=11, value=c11)),
               (tk, 3, mido.Message("note_on", note=n, velocity=v)),
               (int(round((t + dur) * 1920)), 2, mido.Message("note_off", note=n, velocity=0))]
        plan.append((dyn, t))
        t += dur + 1.5
    ev.sort(key=lambda e: (e[0], e[1]))
    now = 0
    for tick, _, msg in ev:
        tr.append(msg.copy(time=tick - now))
        now = tick
    m.save(path)
    return plan


def _one_test(preset: str, workdir: Path) -> str:
    import soundfile as sf
    inst, art = PRESETS[preset]
    mid = workdir / f"{preset}.mid"
    wav = workdir / f"{preset}.wav"
    plan = _test_job(preset, mid)
    end = plan[-1][1] + 3.0
    t0 = time.time()
    peak = render_job(preset, mid, wav, end)
    dt = time.time() - t0
    x, _ = sf.read(wav, dtype="float32", always_2d=True)
    m = x.mean(axis=1)
    e = np.sqrt(np.convolve(m ** 2, np.ones(220) / 220, "same")) + 1e-12
    out = []
    ref = None
    for dyn, t in plan:
        a, b = (t + 0.9, t + 2.0) if art == "long" else (t, t + 0.4)
        lv = 20 * np.log10(np.sqrt((m[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-12)
        seg = e[int(t * SR):int((t + (2.0 if art == "long" else 1.2)) * SR)]
        r = np.median(e[int((t + 1.0) * SR):int((t + 1.8) * SR)]) if art == "long" else seg.max()
        on = 1000 * np.argmax(seg > r * 10 ** (-10 / 20)) / SR
        out.append((dyn, lv, on))
        ref = lv if dyn == "ff" else ref
    s = "  ".join(f"{d} {lv - ref:+5.1f} dB ({on:3.0f} ms)" for d, lv, on in out)
    return (f"{preset:30s} peak {20 * np.log10(peak + 1e-12):6.1f} dBFS  {s}   "
            f"[pp: CC {level_to_cc(preset, -17.5, TEST_NOTE[inst])} vel {level_to_vel(preset, -17.5, TEST_NOTE[inst])}]"
            f"  {dt:4.1f} s")


def selftest(presets: list[str], workers: int = 2):
    from concurrent.futures import ProcessPoolExecutor
    workdir = ROOT / "_render_cache.nosync" / "sso_test"
    workdir.mkdir(parents=True, exist_ok=True)
    print(f"level re ff per dynamic (target pp -17.5, mf -7.0, ff 0), onset to -10 dB in ms, render time")
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers) as px:
        for line in px.map(_one_test, presets, [workdir] * len(presets)):
            print(line, flush=True)
    print(f"{len(presets)} jobs in {time.time() - t0:.1f} s with {workers} worker(s)")


def info():
    for p, (inst, art) in PRESETS.items():
        try:
            c1 = level_to_cc(p, -17.5), level_to_cc(p, -7.0), level_to_cc(p, 0.0)
            print(f"{p:30s} ks {KEYSWITCH[inst].get(art)!s:4s} range {RANGE[inst]}  advance {advance_ms(p):5.0f} ms  "
                  f"CC(pp/mf/ff) {c1}  vel pp/mf/ff {level_to_vel(p, -17.5)}/{level_to_vel(p, -7)}/{level_to_vel(p, 0)}")
        except KeyError:
            print(f"{p:30s} (not calibrated)")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "_render":
        _child_render(sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]), float(sys.argv[6]))
    elif len(sys.argv) > 1 and sys.argv[1] == "test":
        args = [a for a in sys.argv[2:] if not a.startswith("-j")]
        j = next((int(a[2:]) for a in sys.argv[2:] if a.startswith("-j")), 2)
        selftest(args or list(PRESETS), j)
    elif len(sys.argv) > 1 and sys.argv[1] == "info":
        info()
    else:
        print(__doc__)
