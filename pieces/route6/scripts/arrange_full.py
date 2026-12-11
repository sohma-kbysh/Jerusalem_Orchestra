#!/usr/bin/env python3
"""
arrange_full.py -- a fuller orchestration built on the game's own parts.

Every part of the user's full score (scripts/score/summer_score.py) is kept
exactly; the added parts only double or colour what is already there, so the
harmony and voice leading stay the game's:

  Piccolo, Flutes, Oboes, Clarinets, Bassoons   double melody / counter-lines
  Trombones                                     the tuba line an octave up
  Timpani                                       tuned to the bass on the bass-drum hits
                                                (the game's bass drum is pitched, ~62 Hz),
                                                rolls into bars 11 and 1
  Suspended cymbal swell, triangle              into bar 11, colour in 13-14
  Glockenspiel / Celeste                        the violin melody of 13-14, 8va
  Violins I                                     the trumpet tune 8va where they rest
  Double basses                                 arco under 13-14 and 1-4, pizz with the tuba

  Double basses (arco)  sustain the tuba's line under its staccato in both
                        passes, bass trombones double it at pitch in the pass-2
                        tutti (the user: "a little more weight in the low end")
  Crash, bass drum, bass-drum roll   the big arrivals (CLIMAX): the score's own
                        crash (key 60) is a choked 0.3 s clash, so the arrivals
                        of bar 1, 11 and 15 get a ringing cymbal (key 71) and a
                        bass drum left to ring, bar 11 and the loop back to bar 1
                        a bass-drum roll into them (key 59)

Variants (python arrange_full.py [full|winds]):
  full    the above
  winds   the woodwinds take the tunes (PLAN_WINDS): the trumpet tune goes to
          oboes + clarinets (+ flutes 8va, piccolo), the violin tune to flutes
          + clarinets 8vb, an oboe solo in 13-14; the trumpets and violins I
          step back (SCORE_MOD_WINDS: out in pass 1, softer in pass 2)

Form as on the soundtrack: pickup + 19 bars twice + bars 1-4 fading out.
Pass 1 (and the fade) is the lighter orchestration (L), pass 2 the full one (F).

Detail ("shape"):
  dynamics per bar (crescendo through the run of bar 10 into 11 and through 19,
  softer 13-14), one step louder in pass 2; a swell over each long note (CC1);
  downbeat accents and lighter off-beat 16ths; snare rolls that grow; harp
  notes left to ring; a few milliseconds of timing and a little velocity
  spread (seeded, so every render is the same).

Writes cache/arr_<variant>.json -> render_bbc.py --arr cache/arr_<variant>.json --tag <variant>
"""
from __future__ import annotations

import json
import random
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "score"))
import summer_score as S  # noqa: E402
import arrange_score as AS  # noqa: E402

TEMPO, LOOP, BAR1 = AS.TEMPO, AS.LOOP, AS.BAR1
VARIANT = next((a for a in sys.argv[1:] if a in ("full", "winds")), "full")
NOTES = S.notes()
PASSES = [(0, "L"), (1, "F"), (2, "L")]   # pass 3: bars 1-4 while fading out
FADE_BARS = 4

INST = {  # stem: (long preset, short preset, playable range)
    "Piccolo": ("bbc_piccolo", "bbc_piccolo_stacc", (74, 105)),
    "Flutes": ("bbc_flute", "bbc_flute_stacc", (60, 96)),
    "Oboes": ("bbc_oboe", "bbc_oboe_stacc", (58, 91)),
    "Clarinets": ("bbc_clarinet", "bbc_clarinet_stacc", (50, 91)),
    "Bassoons": ("bbc_bassoon", "bbc_bassoon_stacc", (34, 72)),
    "Trombones": ("bbc_trombone", "bbc_trombone_stacc", (40, 72)),
    "Trombones bass": ("bbc_basstrombone", "bbc_basstrombone_stacc", (28, 65)),
    "Basses": ("bbc_bass", "bbc_bass_stacc", (28, 60)),
    "Violins I": ("bbc_violin1", "bbc_violin1_stacc", (55, 100)),
    "Glockenspiel": ("bbc_glock", "bbc_glock", (77, 108)),
    "Celeste": ("bbc_celeste", "bbc_celeste", (60, 103)),
}
for k, (stem, lp, sp) in AS.PART.items():
    INST.setdefault(stem, (lp, sp, (0, 127)))

# (levels, stem, source part, (first bar, last bar), transposition) -- doublings
PLAN = [
    ("F", "Flutes", "tpt1", (0, 4), 12),
    ("LF", "Flutes", "vn1", (5, 10), 0),
    ("F", "Flutes", "tpt1", (11, 12), 12),
    ("LF", "Flutes", "vn1", (13, 14), 0),
    ("F", "Flutes", "tpt1", (15, 19), 12),
    ("F", "Oboes", "vn2", (1, 4), 0),
    ("LF", "Oboes", "vn2", (5, 9), 0),
    ("L", "Oboes", "tpt1", (15, 18), 0),
    ("F", "Oboes", "tpt2", (15, 18), 0),
    ("LF", "Clarinets", "hn2", (1, 4), 0),
    ("F", "Clarinets", "vla", (5, 10), 0),
    ("LF", "Clarinets", "vn3", (13, 14), 0),
    ("F", "Clarinets", "vn3", (15, 18), 0),
    ("LF", "Bassoons", "vc", (1, 12), 0),
    ("LF", "Bassoons", "vc", (13, 18), 0),
    ("F", "Bassoons", "vc", (19, 19), 0),
    ("F", "Piccolo", "tpt1", (11, 12), 24),
    ("F", "Piccolo", "vn1", (13, 14), 12),
    ("F", "Trombones", "tuba", (1, 4), 12),
    ("F", "Trombones", "tuba", (11, 12), 12),
    ("F", "Trombones", "tuba", (15, 19), 12),
    ("LF", "Basses", "vc", (13, 14), 0),
    ("LF", "Basses", "tuba", (1, 12), 0, {"legato": True}),     # arco under the staccato tuba
    ("LF", "Basses", "tuba", (15, 19), 0, {"legato": True}),
    ("F", "Trombones bass", "tuba", (1, 4), 0),
    ("F", "Trombones bass", "tuba", (11, 12), 0),
    ("F", "Trombones bass", "tuba", (15, 19), 0),
    ("F", "Violins I", "tpt1", (1, 4), 12),
    ("F", "Violins I", "tpt1", (15, 18), 12),
    ("F", "Glockenspiel", "vn1", (13, 14), 12),
    ("L", "Celeste", "vn1", (13, 14), 12),
]

# the woodwinds' version: the same low end, percussion and colour, the tunes in
# the woodwinds.  Tune A = the trumpet tune (pickup, 1-4, 11-12, 14-19), tune B =
# the violin tune (5-10, 13-14).
_COMMON = [x for x in PLAN if x[1] in ("Bassoons", "Basses", "Trombones", "Trombones bass", "Glockenspiel", "Celeste")]
PLAN_WINDS = _COMMON + [
    ("LF", "Oboes", "tpt1", (0, 4), 0),
    ("LF", "Clarinets", "tpt1", (0, 4), 0),
    ("F", "Flutes", "tpt1", (0, 4), 12),
    ("LF", "Flutes", "vn1", (5, 10), 0),
    ("LF", "Clarinets", "vn1", (5, 10), -12),
    ("F", "Oboes", "vn1", (5, 9), 0),
    ("LF", "Flutes", "tpt1", (11, 12), 12),
    ("LF", "Oboes", "tpt1", (11, 12), 0),
    ("LF", "Clarinets", "tpt1", (11, 12), 0),
    ("F", "Piccolo", "tpt1", (11, 12), 24),
    ("L", "Oboes", "vn1", (12, 14), 0),            # an oboe solo in the quiet bars
    ("F", "Flutes", "vn1", (12, 14), 0),
    ("F", "Clarinets", "vn1", (12, 14), -12),
    ("F", "Piccolo", "vn1", (13, 14), 12),
    ("LF", "Flutes", "tpt1", (14, 19), 12),
    ("LF", "Oboes", "tpt1", (14, 19), 0),
    ("F", "Clarinets", "tpt1", (14, 19), 0),
    ("F", "Piccolo", "tpt1", (15, 19), 12),
]
# (levels, score part, (first bar, last bar), CC1 / velocity offset or None = out)
SCORE_MOD_WINDS = [
    ("L", "tpt1", (0, 4), None), ("L", "tpt1", (11, 12), None), ("L", "tpt1", (14, 19), None),
    ("F", "tpt1", (0, 4), -16), ("F", "tpt1", (11, 12), -14), ("F", "tpt1", (14, 19), -16),
    ("LF", "tpt1", (5, 10), -14),                  # the counter-line under the flutes
    ("L", "vn1", (5, 9), None), ("L", "vn1", (12, 14), None),
    ("F", "vn1", (5, 9), -16), ("F", "vn1", (12, 14), -16),
]
if VARIANT == "winds":
    PLAN = PLAN_WINDS


def score_mod(part: str, bar: int, level: str):
    """CC1 / velocity offset of a score note in this variant, None = left out"""
    if VARIANT != "winds":
        return 0.0
    for levels, k, (b0, b1), v in SCORE_MOD_WINDS:
        if k == part and level in levels and b0 <= bar <= b1:
            return v
    return 0.0


# the big arrivals: pass -> [(bar, strength 1..3, bass-drum roll into it)]; a
# roll into bar 11 and into the loops back to bar 1
CLIMAX = {0: [(1, 1, False), (11, 2, True), (15, 1, False)],
          1: [(1, 2, True), (11, 3, True), (15, 2, False)],
          2: [(1, 2, True)]}
CRASH_KEY, BD_KEY, BD_ROLL_KEY = 71, 48, 59
CRASH_VEL = {1: 80, 2: 98, 3: 114}
BD_VEL = {1: 82, 2: 100, 3: 116}
ROLL_VEL = {1: 70, 2: 80, 3: 92}

PERC_KEY = {"cym": 60, "sd": 52, "bd": 48, "swell": 53, "tri": 64}
GAIN_DB = {**AS.GAIN_DB,
           "Piccolo": -6.0, "Piccolo stacc": 0.0, "Flutes": 0.0, "Flutes stacc": 5.0,
           "Oboes": -1.0, "Oboes stacc": 9.0, "Clarinets": -3.0, "Clarinets stacc": 14.0,
           "Bassoons": -4.0, "Bassoons stacc": 14.0, "Trombones": -7.0, "Trombones stacc": 3.0,
           "Trombones bass": -7.0, "Trombones bass stacc": 1.0,
           "Basses": -8.0, "Basses stacc": 0.0, "Timpani": 1.0, "Glockenspiel": 10.0, "Celeste": 10.0, "Harp": 9.0,
           "Percussion crash": 0.0, "Percussion bd": 6.0, "Percussion roll": 3.0}
GAIN_DB_WINDS = {**GAIN_DB,
                 "Flutes": 3.0, "Flutes stacc": 8.0, "Oboes": 2.0, "Oboes stacc": 12.0,
                 "Clarinets": 0.0, "Clarinets stacc": 16.0, "Piccolo": -4.0, "Piccolo stacc": 2.0,
                 # CC1 alone (SCORE_MOD_WINDS) took the trumpet / violin tunes down only ~1 dB
                 "Trumpets 1": AS.GAIN_DB["Trumpets 1"] - 4.0, "Trumpets 1 stacc": AS.GAIN_DB["Trumpets 1 stacc"] - 3.0,
                 "Violins I": AS.GAIN_DB["Violins I"] - 3.0}
if VARIANT == "winds":
    GAIN_DB = GAIN_DB_WINDS
HALL_STEM = {**AS.HALL_STEM, "Piccolo": "Piccolo", "Flutes": "Flutes", "Oboes": "Oboes",
             "Clarinets": "Clarinets", "Bassoons": "Bassoons", "Trombones": "Trombones",
             "Timpani": "Timpani", "Glockenspiel": "Percussion", "Celeste": "Harp"}


seconds = AS.seconds       # with the conductor's breath before bars 11 and 1


def bar_of(s: float) -> int:
    return int((s - BAR1) // 4) + 1 if s >= BAR1 else 0


def fit(p: int, lo: int, hi: int) -> int:
    while p < lo:
        p += 12
    while p > hi:
        p -= 12
    return p


SHORT = {id(n): AS.is_short(n, NOTES) for n in NOTES}
ARRIVAL = {id(n): AS.is_arrival(n, NOTES) for n in NOTES}   # short-patch attack on figure arrivals


def bar_shape(s: float) -> float:
    """dynamic offset (CC1 steps) along the 19 bars"""
    b = bar_of(s)
    x = (s - BAR1) / 4 - (b - 1)          # 0..1 within the bar
    if b == 4:
        return -3 + 0 * x
    if b == 9:
        return 2.0
    if b == 10:
        return -6 + 16 * x                 # crescendo through the run into bar 11
    if b in (11, 12):
        return 4.0
    if b == 13:
        return -9 + 3 * x
    if b == 14:
        return -6 + 4 * x
    if b == 18:
        return 2.0
    if b == 19:
        return 8 * x                       # grow back into bar 1
    return 0.0


def keyed_rng(*key) -> random.Random:
    """a generator of its own for one event, from what the event is (not from
    how many came before): every pass of a kind gets the same humanising, so the
    one-hour version (arrange_endless.py) can repeat a stretch without a seam"""
    return random.Random(zlib.crc32("|".join(map(str, key)).encode()))


def make_events(passes=PASSES, fade_pass=2, climax=CLIMAX, keyed=False):
    """-> list of dicts: stem, preset, s (song beat), d, p, dyn, kind (long/short/perc/harp/ring).
    passes: (pass index on the song's time line, level L / F); fade_pass plays bars
    1-4 only; keyed: per-event humanising (keyed_rng) instead of one sequence"""
    rng = random.Random(6)
    out = []
    first_pass = passes[0][0]

    def add(stem, preset, kind, s, d, p, dyn, level, accent=0.0):
        s_rel = s - off_of[s_key[0]]
        dyn = dyn + (6 if level == "F" else 0) + bar_shape(s_rel) + accent
        r = keyed_rng(level, stem, kind, round(s_rel, 4), p, round(dyn, 3)) if keyed else rng
        out.append(dict(stem=stem, preset=preset, kind=kind, s=s, d=d, p=p,
                        dyn=int(max(24, min(124, round(dyn + r.uniform(-3, 3))))),
                        jit=r.gauss(0, 0.003)))

    off_of = {}
    s_key = [0]
    for pas, level in passes:
        off = pas * LOOP
        s_key[0] = pas
        off_of[pas] = off

        def keep(n_s):
            if n_s < BAR1 and pas != first_pass:
                return False                     # the pickup is played once
            return not (pas == fade_pass and n_s >= BAR1 + 4 * FADE_BARS)

        # --- the score's own parts
        for n in NOTES:
            if not keep(n["s"]):
                continue
            k, s = n["part"], n["s"] + off
            on_beat = abs((n["s"] - BAR1) % 1) < 1e-6
            downbeat = abs((n["s"] - BAR1) % 4) < 1e-6
            if k in ("cym", "sd", "bd"):
                key = PERC_KEY[k]
                if n["tremolo"]:
                    m = round(n["d"] / 0.125)
                    for i in range(m):
                        add("Percussion", "bbc_perc", "perc", s + i * 0.125, 0.1, key,
                            n["vel"] - 14 + 12 * i / max(1, m - 1), level)
                else:
                    acc = 6 if downbeat else (2 if on_beat else -6)
                    add("Percussion", "bbc_perc", "perc", s, 0.25, key, n["vel"], level, acc)
                if k == "bd":
                    timp(n, s, level)
                continue
            stem, lp, sp = AS.PART[k]
            acc = 4 if downbeat else (0 if on_beat else -4)
            mod = score_mod(k, n["bar"], level)
            if mod is None:
                continue
            acc += mod
            if k == "harp":
                add(stem, lp, "harp", s, n["d"], n["p"], n["vel"], level, acc)
            elif SHORT[id(n)]:
                add(stem + " stacc", sp, "short", s, n["d"], n["p"], n["vel"], level, acc)
            else:
                add(stem, lp, "long", s, n["d"], n["p"], n["vel"], level, (acc - mod) * 0.5 + mod)
                if ARRIVAL[id(n)]:
                    add(stem + " stacc", sp, "short", s, 0.25, n["p"], n["vel"] + AS.ATTACK_LAYER_DB, level, acc)
            if k == "tuba" and n["staccato"]:
                add("Basses pizz", "bbc_bass_pizz", "short", s, n["d"], n["p"], n["vel"], level, acc)
        # --- doublings
        for levels, stem, src, (b0, b1), tr, *opt in PLAN:
            if level not in levels:
                continue
            legato = bool(opt and opt[0].get("legato"))
            lp, sp, (lo, hi) = INST[stem]
            for n in NOTES:
                if n["part"] != src or not (b0 <= n["bar"] <= b1) or not keep(n["s"]):
                    continue
                s = n["s"] + off
                p = fit(n["p"] + tr, lo, hi)
                on_beat = abs((n["s"] - BAR1) % 1) < 1e-6
                acc = 0 if on_beat else -4
                if stem in ("Glockenspiel", "Celeste"):
                    add(stem, lp, "harp", s, n["d"], p, n["vel"] - 6, level, acc)
                elif SHORT[id(n)] and not (legato and n["d"] > 0.25 + 1e-9):
                    add(stem + " stacc", sp, "short", s, n["d"], p, n["vel"], level, acc)
                else:
                    add(stem, lp, "long", s, n["d"], p, n["vel"], level, acc)
                    if ARRIVAL[id(n)]:
                        add(stem + " stacc", sp, "short", s, 0.25, p, n["vel"] + AS.ATTACK_LAYER_DB, level, acc)
        # --- added percussion colour
        b10 = S.bar_start(10) + off
        add("Percussion", "bbc_perc", "perc", b10 + 2.0, 2.0, PERC_KEY["swell"], 72, level)
        roll("Timpani", b10 + 2.0, b10 + 4.0, 43, 60, 92, level)          # G2 into C major
        if level == "F":
            b12 = S.bar_start(12) + off
            add("Percussion", "bbc_perc", "perc", b12 + 2.0, 2.0, PERC_KEY["swell"], 64, level)
            b19 = S.bar_start(19) + off
            roll("Timpani", b19 + 3.0, b19 + 4.0, 39, 62, 90, level)       # E-flat2 back to A-flat
        for bar, k, rolled in climax.get(pas, []):
            t = S.bar_start(bar) + off
            out.append(dict(stem="Percussion crash", preset="bbc_perc", kind="ring", s=t, d=6.0,
                            p=CRASH_KEY, dyn=CRASH_VEL[k], jit=0.0))
            out.append(dict(stem="Percussion bd", preset="bbc_perc", kind="ring", s=t, d=4.0,
                            p=BD_KEY, dyn=BD_VEL[k], jit=0.0))
            if rolled:
                t0 = (S.bar_start(10) + off if bar == 11 else S.bar_start(19) + off - LOOP) + 2.0
                out.append(dict(stem="Percussion roll", preset="bbc_perc", kind="perc", s=t0, d=2.0,
                                p=BD_ROLL_KEY, dyn=ROLL_VEL[k], jit=0.0))
        if pas != fade_pass:
            b13 = S.bar_start(13) + off
            add("Percussion", "bbc_perc", "perc", b13, 0.25, PERC_KEY["tri"], 70, level)
            if level == "F":
                for t in (b13 + 2, b13 + 4, b13 + 6):
                    add("Percussion", "bbc_perc", "perc", t, 0.25, PERC_KEY["tri"], 60, level)
    return out


EVENTS_TIMP = []


def bass_at(t: float) -> int | None:
    cand = [n["p"] for n in NOTES if n["part"] in ("tuba", "vc") and n["s"] <= t + 1e-6 < n["s"] + n["d"]]
    return min(cand) if cand else None


def timp(n, s, level):
    """timpani with the bass drum: every hit in pass 2, the downbeats in pass 1"""
    downbeat = abs((n["s"] - BAR1) % 4) < 1e-6
    if level == "L" and not downbeat:
        return
    p = bass_at(n["s"])
    if p is None:
        return
    EVENTS_TIMP.append(("hit", s, fit(p, 41, 53), n["vel"] - 4 + (6 if level == "F" else 0)))


def roll(stem, s0, s1, p, v0, v1, level):
    EVENTS_TIMP.append(("roll", s0, s1, p, v0 + (4 if level == "F" else 0), v1 + (4 if level == "F" else 0)))


def events(passes=PASSES, fade_pass=2, climax=CLIMAX, keyed=False) -> list[dict]:
    """make_events + the timpani"""
    EVENTS_TIMP.clear()
    ev = make_events(passes, fade_pass, climax, keyed)
    rng = random.Random(7)
    for e in EVENTS_TIMP:
        if e[0] == "hit":
            _, s, p, v = e
            r = keyed_rng("timp", round(s % LOOP, 4), p) if keyed else rng
            ev.append(dict(stem="Timpani", preset="bbc_timpani", kind="perc", s=s, d=0.5, p=p + 12,
                           dyn=int(max(30, min(120, v))), jit=r.gauss(0, 0.002)))
        else:
            _, s0, s1, p, v0, v1 = e
            m = round((s1 - s0) / 0.125)
            for i in range(m):
                ev.append(dict(stem="Timpani", preset="bbc_timpani", kind="perc", s=s0 + i * 0.125, d=0.1,
                               p=p + 12, dyn=int(v0 + (v1 - v0) * i / max(1, m - 1)), jit=0.0))
    return ev


def to_jobs(ev: list[dict], seconds=seconds) -> dict[str, dict]:
    """events -> render_bbc jobs (notes in seconds)"""
    jobs: dict[str, dict] = {}
    for e in ev:
        on = seconds(e["s"]) + e["jit"]
        d_s = seconds(e["s"] + e["d"]) - seconds(e["s"])
        if e["kind"] == "long":
            off = on + AS.long_len(e["stem"], d_s)
        elif e["kind"] == "short":
            off = on + AS.short_len(e["d"]) * d_s / e["d"]
        elif e["kind"] == "harp":
            off = on + max(d_s, 1.6)
        elif e["kind"] == "ring":                       # crash / bass drum left to ring
            off = on + d_s
        else:
            off = on + min(d_s, 1.2) if e["p"] != PERC_KEY["swell"] else on + d_s
        n = dict(on=round(max(0.0, on), 4), off=round(off, 4), p=e["p"], dyn=e["dyn"])
        if e["kind"] == "long" and e["d"] >= 1.5:      # a swell over long notes
            v = e["dyn"]
            n["env"] = [[round(on + 0.35 * d_s, 4), min(127, v + 6)], [round(on + 0.9 * d_s, 4), max(20, v - 8)]]
            n["dyn"] = max(20, v - 4)
        j = jobs.setdefault(e["stem"], dict(preset=e["preset"], notes=[]))
        assert j["preset"] == e["preset"], (e["stem"], e["preset"], j["preset"])
        j["notes"].append(n)
    for j in jobs.values():
        j["notes"].sort(key=lambda n: (n["on"], n["p"]))
    return jobs


def write_jobs(path: Path) -> None:
    jobs = to_jobs(events())
    fade0 = seconds(BAR1 + 2 * LOOP) + 0.7
    fade1 = seconds(BAR1 + 2 * LOOP + 4 * FADE_BARS)
    path.write_text(json.dumps(dict(end_s=fade1 + 1.0, fade_s=[fade0, fade1], gain_db=GAIN_DB,
                                    hall_stem=HALL_STEM, hall_wet_db=AS.HALL_WET_DB, jobs=jobs), indent=0))
    print(f"{sum(len(j['notes']) for j in jobs.values())} notes in {len(jobs)} stems -> {path}")
    for k, j in sorted(jobs.items()):
        print(f"  {k:20s} {j['preset']:22s} {len(j['notes'])}")


if __name__ == "__main__":
    write_jobs(ROOT / "cache" / f"arr_{VARIANT}.json")
