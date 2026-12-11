#!/usr/bin/env python3
"""
arrange_endless.py -- the source of the one-hour version (1時間耐久).

The full arrangement (route6_bbc_full: its light pass L and full pass F) and the
normal version (route6_bbc_score: the game's own parts, two passes N N) take
turns, everything else as route6_bbc_full (the measured hall, the same gains):

    L F N N | L F N N | L (bars 1-4, fading)          9 passes, about 5.5 minutes

make_loop.py keeps everything up to bar 1 of the second L, repeats the cycle
"L F N N" (bar 1 of pass 4 to bar 1 of pass 8) as often as the hour needs, and
ends with the fade.  Every L, F and N pass has the same notes and the same
humanising (arrange_full keyed=True), and each is preceded by the same kind of
pass, so where one copy of the cycle meets the next the reverb and the notes
still ringing from the pass before are the same as in the render.

An L pass after the normal version starts as the piece itself does (crash of
strength 1, no bass-drum roll); the normal version is left as it is, with its
own percussion only.

Writes cache/arr_endless.json (+ "loop_s": the cycle, in seconds of the render)
  -> render_bbc.py --arr cache/arr_endless.json --tag endless
  -> make_loop.py [minutes]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "score"))
import arrange_full as AF  # noqa: E402
import arrange_score as AS  # noqa: E402

SEQ = ["L", "F", "N", "N", "L", "F", "N", "N", "L"]   # the last: bars 1-4, fading out
FADE_PASS = len(SEQ) - 1
CYCLE = (4, 8)            # bar 1 of pass 4 .. bar 1 of pass 8
NTAG = " [N]"             # the normal version's stems ("Horns 1 [N]": hall and gains by prefix)
N_TRIM_DB = 2.0           # the normal version re the arrangement: N passes -17.9 LUFS vs L -16.0, F -15.0 -> as loud as L
LOOP, BAR1 = AS.LOOP, AS.BAR1
# The cycle must last a whole number of 1.6 s (70,560 samples), so that every
# note of a later copy falls on the same MIDI tick (render_bbc: 960 ticks/s), the
# same 0.1 ms rounding and the same place in BBC SO's 32-sample processing grid
# (measured: at 144.885 s the copies' notes were half a tick apart, at 144.9 s 10
# or 22 samples -- 6,390,090 = 10 mod 32; aligned, the parts matched to -35..-50
# dB).  145.6 s: the hour is played at 125.4 bpm instead of 126 (the game: 125.96),
# the breath before bars 11 and 1 still 2 bpm slower.
CYCLE_S = 145.6
DIP_BEATS = sum(n for _, n in AS.DIPS)


def _cycle(tempo: float) -> float:
    return 4 * (LOOP * 60.0 / tempo + DIP_BEATS * (60.0 / (tempo - AS.DIP_BPM) - 60.0 / tempo))


TEMPO = AS.TEMPO
for _ in range(60):                       # the tempo whose 4 passes last CYCLE_S
    TEMPO *= _cycle(TEMPO) / CYCLE_S
EXTRA_S = 60.0 / (TEMPO - AS.DIP_BPM) - 60.0 / TEMPO
DIP_TEMPO = TEMPO - AS.DIP_BPM


def seconds(beat: float) -> float:
    """arrange_score.seconds over all the passes (at TEMPO): slower before bar 11 and bar 1"""
    t = beat * 60.0 / TEMPO
    extra = EXTRA_S
    for p in range(len(SEQ)):
        for b0, n in AS.DIPS:
            t += extra * min(max(beat - (b0 + p * LOOP), 0.0), n)
    return t


def climax() -> dict:
    out = {}
    for p, lvl in enumerate(SEQ):
        if lvl == "F":
            out[p] = AF.CLIMAX[1]                     # preceded by an L, as in the piece
        elif lvl == "L":
            out[p] = [c for c in AF.CLIMAX[0] if p != FADE_PASS or c[0] <= 4]
    return out


def main() -> None:
    assert abs(seconds(BAR1 + CYCLE[1] * LOOP) - seconds(BAR1 + CYCLE[0] * LOOP) - CYCLE_S) < 1e-9
    print(f"tempo {TEMPO:.3f} bpm, breath {DIP_TEMPO:.3f} (the piece: {AS.TEMPO:.0f} / {AS.TEMPO - AS.DIP_BPM:.0f})")
    full_passes = [(p, lvl) for p, lvl in enumerate(SEQ) if lvl != "N"]
    jobs = AF.to_jobs(AF.events(full_passes, FADE_PASS, climax(), keyed=True), seconds)
    ev_n = AS.score_events()
    for p, lvl in enumerate(SEQ):
        if lvl != "N":
            continue
        for stem, preset, s, d, pitch, dyn in ev_n:
            if s < BAR1:
                continue                              # the pickup only starts the piece
            s += p * LOOP
            j = jobs.setdefault(stem + NTAG, dict(preset=preset, notes=[]))
            j["notes"].append(dict(on=round(seconds(s), 4), off=round(seconds(s + d), 4), p=pitch,
                                   dyn=int(max(20, min(120, dyn)))))
    for j in jobs.values():
        j["notes"].sort(key=lambda n: (n["on"], n["p"]))
    gains = {**AF.GAIN_DB, **{k + NTAG: v + N_TRIM_DB for k, v in AS.GAIN_DB.items()}}
    fade0 = seconds(BAR1 + FADE_PASS * LOOP) + 0.7
    fade1 = seconds(BAR1 + FADE_PASS * LOOP + 4 * AF.FADE_BARS)
    loop_s = [seconds(BAR1 + CYCLE[0] * LOOP), seconds(BAR1 + CYCLE[1] * LOOP)]
    path = ROOT / "cache" / "arr_endless.json"
    path.write_text(json.dumps(dict(end_s=fade1 + 1.0, fade_s=[fade0, fade1], gain_db=gains,
                                    hall_stem=AF.HALL_STEM, hall_wet_db=AS.HALL_WET_DB,
                                    loop_s=loop_s, seq=SEQ, jobs=jobs), indent=0))
    print(f"{sum(len(j['notes']) for j in jobs.values())} notes in {len(jobs)} stems, "
          f"{fade1:.1f} s, cycle {loop_s[0]:.2f}-{loop_s[1]:.2f} s ({loop_s[1] - loop_s[0]:.2f} s) -> {path}")


if __name__ == "__main__":
    main()
