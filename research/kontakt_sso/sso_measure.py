#!/usr/bin/env python3
"""sso_measure.py -- headless measurements of SSO Discover in Kontakt 8 (DawDreamer).

State: states/sso_main.state (saved once by Kontakt itself, 2026-11-28), 16 instruments,
one per MIDI channel of port A (articulation switching left at its default):
  1 Violins  2 Violas  3 Celli  4 Basses  5 Horns a2  6 Flute  7 Oboe  8 Clarinet
  9 Bassoon  10 Timpani  11 Harp  12 Trumpets a2  13 Tenor Trombones a2
  14 Horn Solo (Performance)  15 Tuba  16 Bass Trombone

Usage: ./krun.sh sso_measure.py check|cc|onset|perc|det <out-prefix>
  check  one note per channel: does every channel sound (fresh process = headless recall)
  cc     long notes at CC1 = 10..127 (CC11 127) and CC11 = 32..127 (CC1 127):
         level and spectral centroid -> does CC1 cross-fade timbres or only change gain
  onset  time from note-on to -20/-10/-6 dB of the sustained level (as bbc.measure_timing)
  perc   timpani / harp: velocity layers (level, centroid), repeated hits (round robins)
  det    a fixed mixed sequence on all channels -> out wav (run twice, compare with
         det_test.py --compare)
"""
import kexit  # noqa: E402  (os._exit at the end: Kontakt crashes in its exit-time destructors)

kexit.install()
import json
import sys
import time
from pathlib import Path

import mido
import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
PLUGIN = "/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3"
STATE = HERE / "states" / "sso_main.state"
SR, BLOCK = 44100, 512
TPB = 960          # 120 bpm -> 1920 ticks per second

CH = {1: "Violins", 2: "Violas", 3: "Celli", 4: "Basses", 5: "Horns a2", 6: "Flute",
      7: "Oboe", 8: "Clarinet", 9: "Bassoon", 10: "Timpani", 11: "Harp",
      12: "Trumpets a2", 13: "Tenor Trombones a2", 14: "Horn Solo", 15: "Tuba",
      16: "Bass Trombone"}
NOTE = {1: 67, 2: 62, 3: 50, 4: 43, 5: 60, 6: 74, 7: 69, 8: 62, 9: 50, 10: 48, 11: 60,
        12: 67, 13: 55, 14: 60, 15: 41, 16: 45}
LONGS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13, 15, 16]

_eng = None
_p = None


def engine():
    global _eng, _p
    if _eng is None:
        import dawdreamer as daw
        _eng = daw.RenderEngine(SR, BLOCK)
        _p = _eng.make_plugin_processor("k", PLUGIN)
        t0 = time.time()
        _p.load_state(str(STATE))
        print(f"load_state {time.time() - t0:.1f} s", flush=True)
        _eng.load_graph([(_p, [])])
    return _eng, _p


def render(events, seconds, tag):
    """events: list of (time_s, mido.Message) -> float32 (n, 2)"""
    eng, p = engine()
    mid = mido.MidiFile(ticks_per_beat=TPB)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120)))
    now = 0
    for t, msg in sorted(events, key=lambda e: (e[0], e[1].type != "control_change")):
        tick = int(round(t * 2 * TPB))
        tr.append(msg.copy(time=tick - now))
        now = tick
    tmp = HERE / "out" / f"_m_{tag}.mid"
    mid.save(tmp)
    p.load_midi(str(tmp), clear_previous=True, beats=False, all_events=True)
    eng.load_graph([(p, [])])
    eng.render(seconds)
    return eng.get_audio()[:2].T.astype(np.float32).copy()


def note(ch, t, n, vel, dur):
    return [(t, mido.Message("note_on", channel=ch - 1, note=n, velocity=vel)),
            (t + dur, mido.Message("note_off", channel=ch - 1, note=n, velocity=0))]


def cc(ch, t, num, val):
    return [(t, mido.Message("control_change", channel=ch - 1, control=num, value=val))]


def env_db(x, win=220):
    m = x.mean(axis=1) if x.ndim == 2 else x
    e = np.sqrt(np.convolve(m ** 2, np.ones(win) / win, "same"))
    return e


def seg_stats(x, a, b):
    m = x[int(a * SR):int(b * SR)].mean(axis=1)
    rms = np.sqrt((m ** 2).mean()) + 1e-12
    w = np.hanning(len(m))
    spec = np.abs(np.fft.rfft(m * w))
    f = np.fft.rfftfreq(len(m), 1 / SR)
    band = (f > 40) & (f < 16000)
    cen = float((f[band] * spec[band]).sum() / (spec[band].sum() + 1e-12))
    return 20 * np.log10(rms), cen


def onset_times(x, t0, ref=(1.0, 1.8), span=2.0):
    e = env_db(x)[int(t0 * SR):int((t0 + span) * SR)]
    sus = np.median(e[int(ref[0] * SR):int(ref[1] * SR)])
    return [1000 * np.argmax(e > sus * 10 ** (-k / 20)) / SR for k in (20, 10, 6)], sus


# ---------------------------------------------------------------------------
def do_check(prefix):
    ev, res = [], {}
    for i, ch in enumerate(CH):
        ev += cc(ch, 0.1, 1, 100) + cc(ch, 0.1, 11, 127)
        ev += note(ch, 0.5 + 1.5 * i, NOTE[ch], 100, 1.0)
    x = render(ev, 0.5 + 1.5 * len(CH) + 1.0, "check")
    sf.write(f"{prefix}_check.wav", x, SR, subtype="FLOAT")
    for i, ch in enumerate(CH):
        t0 = 0.5 + 1.5 * i
        seg = x[int(t0 * SR):int((t0 + 1.2) * SR)]
        pk = 20 * np.log10(np.abs(seg).max() + 1e-12)
        res[CH[ch]] = round(float(pk), 1)
        print(f"  ch{ch:2d} {CH[ch]:20s} note {NOTE[ch]:3d}  peak {pk:6.1f} dBFS", flush=True)
    return res


def do_cc(prefix):
    vals1 = [10, 40, 70, 100, 127]
    vals11 = [32, 64, 96, 127]
    res = {}
    for ch in LONGS:
        ev, t, marks = [], 0.3, []
        for v in vals1:
            ev += cc(ch, t - 0.2, 11, 127) + cc(ch, t - 0.2, 1, v)
            ev += note(ch, t, NOTE[ch], 90, 2.6)
            marks.append(("cc1", v, t))
            t += 4.0
        for v in vals11:
            ev += cc(ch, t - 0.2, 1, 127) + cc(ch, t - 0.2, 11, v)
            ev += note(ch, t, NOTE[ch], 90, 2.6)
            marks.append(("cc11", v, t))
            t += 4.0
        x = render(ev, t + 0.5, f"cc{ch}")
        sf.write(f"{prefix}_cc_ch{ch:02d}.wav", x, SR, subtype="FLOAT")
        r = {"cc1": {}, "cc11": {}}
        for kind, v, t0 in marks:
            lev, cen = seg_stats(x, t0 + 1.0, t0 + 2.4)
            r[kind][v] = (round(lev, 1), round(cen))
        res[CH[ch]] = r
        c1 = r["cc1"]
        c11 = r["cc11"]
        print(f"  {CH[ch]:20s} CC1 10->127: level {c1[10][0]:6.1f} -> {c1[127][0]:6.1f} dB "
              f"({c1[127][0] - c1[10][0]:+5.1f}), centroid {c1[10][1]:5d} -> {c1[127][1]:5d} Hz"
              f"  | CC11 32->127: level {c11[32][0] - c11[127][0]:+5.1f} dB, centroid "
              f"{c11[32][1]:5d} -> {c11[127][1]:5d} Hz", flush=True)
    return res


def do_onset(prefix):
    res = {}
    for ch in LONGS + [14]:
        ev = cc(ch, 0.05, 11, 127) + cc(ch, 0.05, 1, 100)
        notes = [NOTE[ch] + d for d in (-2, 0, 3)]
        for i, n in enumerate(notes):
            ev += note(ch, 0.25 + 3.0 * i, n, 80, 2.0)
        x = render(ev, 9.5, f"on{ch}")
        sf.write(f"{prefix}_onset_ch{ch:02d}.wav", x, SR, subtype="FLOAT")
        ts = [onset_times(x, 0.25 + 3.0 * i)[0] for i in range(3)]
        t20, t10, t6 = np.median(np.array(ts), axis=0)
        res[CH[ch]] = dict(m20=round(float(t20), 1), m10=round(float(t10), 1), m6=round(float(t6), 1))
        print(f"  {CH[ch]:20s} -20 dB {t20:5.0f} ms  -10 dB {t10:5.0f} ms  -6 dB {t6:5.0f} ms", flush=True)
    return res


def do_perc(prefix):
    res = {}
    vels = [16, 32, 48, 64, 80, 96, 112, 127]
    for ch in (10, 11):
        ev = cc(ch, 0.05, 11, 127) + cc(ch, 0.05, 1, 127)
        t = 0.3
        for v in vels:
            ev += note(ch, t, NOTE[ch], v, 1.5)
            t += 2.5
        rep_t = t
        for k in range(8):                       # 8 identical hits, 0.4 s apart
            ev += note(ch, t, NOTE[ch], 96, 0.3)
            t += 0.4
        roll_t = t + 1.0                          # "roll": 32nd notes at 120 bpm for 2 s
        t = roll_t
        while t < roll_t + 2.0:
            ev += note(ch, t, NOTE[ch], 70, 0.05)
            t += 0.0625
        x = render(ev, t + 3.0, f"perc{ch}")
        sf.write(f"{prefix}_perc_ch{ch:02d}.wav", x, SR, subtype="FLOAT")
        r = {"vel": {}}
        for i, v in enumerate(vels):
            t0 = 0.3 + 2.5 * i
            m = x[int(t0 * SR):int((t0 + 0.5) * SR)]
            pk = 20 * np.log10(np.abs(m).max() + 1e-12)
            _, cen = seg_stats(x, t0, t0 + 0.25)
            r["vel"][v] = (round(float(pk), 1), round(cen))
        # round robins: correlation of the first 150 ms of each repeated hit with the first
        segs = [x[int((rep_t + 0.4 * k) * SR):int((rep_t + 0.4 * k) * SR) + int(0.15 * SR)].mean(axis=1)
                for k in range(8)]
        corr = [float(np.corrcoef(segs[0], s)[0, 1]) for s in segs]
        diff = [float(20 * np.log10(np.sqrt(((s - segs[0]) ** 2).mean()) /
                                    (np.sqrt((segs[0] ** 2).mean()) + 1e-12) + 1e-12)) for s in segs]
        r["repeat_corr"] = [round(c, 3) for c in corr]
        r["repeat_diff_db"] = [round(d, 1) for d in diff]
        res[CH[ch]] = r
        print(f"  {CH[ch]}: velocity -> (peak dB, centroid Hz): {r['vel']}", flush=True)
        print(f"    repeated hits: corr with 1st {r['repeat_corr']}  diff dB {r['repeat_diff_db']}", flush=True)
    return res


def do_det(prefix):
    rng = np.random.default_rng(1918)
    ev = []
    for ch in CH:
        ev += cc(ch, 0.05, 11, 127) + cc(ch, 0.05, 1, 90)
    for i in range(48):
        ch = int(rng.integers(1, 17))
        n = NOTE[ch] + int(rng.integers(-3, 6))
        ev += note(ch, 0.5 + 0.4 * i, n, int(rng.integers(40, 121)), 0.6)
    x = render(ev, 22.0, "det")
    sf.write(f"{prefix}_det.wav", x, SR, subtype="FLOAT")
    print(f"  det: peak {np.abs(x).max():.3f}", flush=True)
    return {}


if __name__ == "__main__":
    what, prefix = sys.argv[1], sys.argv[2]
    t0 = time.time()
    out = {"check": do_check, "cc": do_cc, "onset": do_onset, "perc": do_perc, "det": do_det}[what](prefix)
    print(f"{what}: {time.time() - t0:.1f} s", flush=True)
    if out:
        Path(f"{prefix}_{what}.json").write_text(json.dumps(out, indent=1, default=float))
