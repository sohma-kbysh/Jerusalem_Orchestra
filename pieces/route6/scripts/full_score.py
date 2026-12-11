#!/usr/bin/env python3
"""
full_score.py -- the full score of what the one-hour version plays, in concert
pitch, for the score video (score_video.py).

Three sections, each starting on a new page with bar 1:
  A  the arrangement, 1st time (arrange_full, level L; with the pickup)
  B  the arrangement, 2nd time (level F)
  C  the game's own parts (the normal version), between repeat signs: twice
The one-hour version plays A B C C, A B C C, ... and ends with bars 1-4 of A.

Every part comes from the data the recording is rendered from: the user's
score (scripts/score/summer_score.py, its written notes, ties, staccatos,
tremolos and dynamics) and arrange_full's PLAN (doublings, with the same octave
fitting), timpani, triangle, the suspended-cymbal swells, the big arrivals
(CLIMAX as arrange_endless plays them: suspended cymbal and bass drum on bars
1, 11 and 15, bass-drum rolls into bar 11 and, at the end of A, into B) and the
double basses (arco under the tuba, pizzicato with its staccato notes).
The crescendos of bars 10 and 19 are arrange_full.bar_shape.

Written as MusicXML and engraved by MuseScore Studio 4 from the command line,
as Jerusalem's arranged_score.py does: A3 portrait, 4 bars a page, empty staves
hidden.  The section breaks (bar numbers from 1 again, full instrument names)
are added to the MuseScore file after the import.

    python full_score.py              # -> score/route6_full_score.{musicxml,mscz,pdf}, score/pages/
    python full_score.py --no-engrave
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field
from fractions import Fraction as F
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "score"))
import arrange_full as AF  # noqa: E402
import summer_score as S  # noqa: E402

OUT = ROOT / "score"
NAME = "route6_full_score"
MSCORE = os.environ.get("MSCORE", "/Applications/MuseScore 4.app/Contents/MacOS/mscore")
DIV = 8                                   # MusicXML divisions per quarter (32nd = 1)
BAR = F(4)
PICKUP = F(1, 2)
PAGE_BARS = 4                             # bars 1-4 (with the pickup in A), 5-8, 9-12, 13-16, 17-19
SECTIONS = [("A", "L", "Arranged version, 1st time"),
            ("B", "F", "Arranged version, 2nd time"),
            ("C", "N", "Normal version (the game's own parts), twice")]
KEY_AT = {0: -4, 1: -4, 11: 0}            # bar -> fifths (Ab major, C major from bar 11)
STRENGTH_DYN = {1: "mf", 2: "f", 3: "ff"}

G, Fc, C3, PERC = ("G", 2), ("F", 4), ("C", 3), ("percussion", 0)


@dataclass
class Part:
    pid: str
    name: str
    short: str
    clef: tuple
    octave: int = 0            # written = sounding - 12 * octave
    lines: int = 5
    group: str = ""
    head: str = "normal"       # unpitched note head


PARTS = [
    Part("picc", "Piccolo", "Picc.", G, octave=1, group="ww"),
    Part("fl", "Flute", "Fl.", G, group="ww"),
    Part("ob", "Oboe", "Ob.", G, group="ww"),
    Part("cl", "Clarinet", "Cl.", G, group="ww"),
    Part("bn", "Bassoon", "Bn.", Fc, group="ww"),
    Part("hn", "Horns 1, 2", "Hn. 1, 2", G, group="br"),
    Part("tp", "Trumpets 1, 2", "Tpt. 1, 2", G, group="br"),
    Part("tb", "Trombone", "Tbn.", Fc, group="br"),
    Part("btb", "Bass Trombone", "B. Tbn.", Fc, group="br"),
    Part("tu", "Tuba", "Tba.", Fc, group="br"),
    Part("timp", "Timpani", "Timp.", Fc),
    Part("tri", "Triangle", "Tri.", PERC, lines=1, group="perc", head="triangle"),
    Part("cym", "Crash Cymbals", "Cym.", PERC, lines=1, group="perc", head="x"),
    Part("scym", "Suspended Cymbal", "S. Cym.", PERC, lines=1, group="perc", head="x"),
    Part("sd", "Snare Drum", "S. D.", PERC, lines=1, group="perc"),
    Part("bd", "Bass Drum", "B. D.", PERC, lines=1, group="perc"),
    Part("glock", "Glockenspiel", "Glk.", G, octave=2),
    Part("cel", "Celesta", "Cel.", G, octave=1),
    Part("hp", "Harp", "Hp.", G),
    Part("vn1", "Violins I", "Vn. I", G, group="str"),
    Part("vn2", "Violins II", "Vn. II", G, group="str"),
    Part("vn3", "Violins III", "Vn. III", G, group="str"),
    Part("va", "Violas", "Va.", C3, group="str"),
    Part("vc", "Violoncellos", "Vc.", Fc, group="str"),
    Part("cba", "Double Basses, arco", "Cb. arco", Fc, octave=-1, group="str"),
    Part("cbp", "Double Basses, pizz.", "Cb. pizz.", Fc, octave=-1, group="str"),
]
PART_BY_ID = {P.pid: P for P in PARTS}
STEM_PART = {"Piccolo": "picc", "Flutes": "fl", "Oboes": "ob", "Clarinets": "cl", "Bassoons": "bn",
             "Trombones": "tb", "Trombones bass": "btb", "Basses": "cba", "Violins I": "vn1",
             "Glockenspiel": "glock", "Celeste": "cel"}
SCORE_PART = {"hn1": "hn", "hn2": "hn", "tpt1": "tp", "tpt2": "tp", "tuba": "tu", "cym": "cym", "sd": "sd",
              "bd": "bd", "harp": "hp", "vn1": "vn1", "vn2": "vn2", "vn3": "vn3", "vla": "va", "vc": "vc"}
SRC = {p["key"]: p for p in S.PARTS}

# --------------------------------------------------------------------------
# pitches: (step, alter, octave), spelled
# --------------------------------------------------------------------------
LETTERS = "CDEFGAB"
STEP_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def parse_name(nm: str) -> tuple[str, int, int]:
    step, rest, alter = nm[0], nm[1:], 0
    while rest and rest[0] in "#b":
        alter += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return step, alter, int(rest)


def midi(p) -> int:
    step, alter, octv = p
    return 12 * (octv + 1) + STEP_PC[step] + alter


def transpose(p, semis: int):
    """spelled transposition: the score's horn (-7, a fifth) and trumpet (-2), octaves"""
    steps = {-7: -4, -2: -1, 0: 0}.get(semis)
    if steps is None:
        assert semis % 12 == 0, semis
        steps = 7 * semis // 12
    step, alter, octv = p
    dn = octv * 7 + LETTERS.index(step) + steps
    o2, l2 = divmod(dn, 7)
    m = midi(p) + semis
    return LETTERS[l2], m - (12 * (o2 + 1) + STEP_PC[LETTERS[l2]]), o2


# --------------------------------------------------------------------------
# tokens: one notated note / chord / rest of one voice
# --------------------------------------------------------------------------
@dataclass
class Tok:
    beats: F
    base: int                  # 1 2 4 8 16 32
    dots: int
    kind: str                  # n (pitched) r (rest) x (unpitched hit)
    pitches: list = field(default_factory=list)   # sounding (step, alter, octave)
    ties: set = field(default_factory=set)        # pitches tied into the next token
    stacc: bool = False
    trem: int = 0
    accent: str = ""           # "" | "acc" | "marc"
    dyn: str | None = None
    words: list = field(default_factory=list)
    wedge: bool = False        # a crescendo hairpin starts at this note
    wedge_end: bool = False    # ... and ends after this token (at its end)


VALUES = [(F(4), 1, 0), (F(3), 2, 1), (F(2), 2, 0), (F(3, 2), 4, 1), (F(1), 4, 0), (F(3, 4), 8, 1),
          (F(1, 2), 8, 0), (F(3, 8), 16, 1), (F(1, 4), 16, 0), (F(1, 8), 32, 0)]


def fill(s: F, length: F) -> list[tuple[F, int, int]]:
    """notatable values covering [s, s + length) of a 4/4 bar: whole and dotted
    half only from beat 1, halves on beats 1 and 3, shorter values within a beat"""
    out = []
    while length > 0:
        for v, base, dots in VALUES:
            if v > length:
                continue
            if v >= 1:
                if s.denominator != 1:
                    continue
                if v == 4 or v == 3:
                    if s != 0:
                        continue
                elif v == 2 and s not in (0, 2):
                    continue
                elif v == F(3, 2) and s not in (0, 2):
                    continue
            elif (s // 1) != ((s + v - F(1, 1000)) // 1):
                continue
            out.append((v, base, dots))
            s += v
            length -= v
            break
        else:
            raise ValueError(f"cannot notate {length} at {s}")
    return out


def rest_bar(length: F) -> list[Tok]:
    if length == BAR:
        return [Tok(BAR, 1, 0, "r")]
    return [Tok(v, b, d, "r") for v, b, d in fill(F(0), length)]


def parse_bar(text: str, semis: int = 0, octaves_fn=None, unpitched: bool = False) -> list[Tok]:
    """summer_score's token string -> tokens (concert, spelled).  octaves_fn(midi)
    -> extra octaves for a doubling (arrange_full.fit)"""
    out, dyn = [], None
    for tok in text.split():
        if tok.startswith("@"):
            dyn = tok[1:]
            continue
        pitch, dur = tok.split("/")
        flags = ""
        while dur and dur[-1] in "~'z":
            flags = dur[-1] + flags
            dur = dur[:-1]
        dots = len(dur) - len(dur.rstrip("."))
        base = int(dur.rstrip("."))
        beats = F(4, base) * (2 - F(1, 2 ** dots))
        if pitch == "r":
            t = Tok(beats, base, dots, "r")
        elif pitch == "x" or unpitched:
            t = Tok(beats, base, dots, "x", stacc="'" in flags, trem=3 if "z" in flags else 0)
        else:
            p = transpose(parse_name(pitch), semis)
            if octaves_fn:
                p = transpose(p, 12 * octaves_fn(midi(p)))
            t = Tok(beats, base, dots, "n", [p], {p} if "~" in flags else set(),
                    stacc="'" in flags, trem=3 if "z" in flags else 0)
        if dyn and t.kind != "r":
            t.dyn, dyn = dyn, None
        out.append(t)
    return out


def bar_len(bar: int) -> F:
    return PICKUP if bar == 0 else BAR


def src_bar(key: str, bar: int, **kw) -> list[Tok]:
    part = SRC[key]
    text = part["bars"].get(bar)
    if text is None:
        return rest_bar(bar_len(bar))
    return parse_bar(text, part["transpose"], **kw)


def is_empty(toks: list[Tok]) -> bool:
    return all(t.kind == "r" for t in toks)


def running_dyn(key: str, before_bar: int) -> str:
    dyn = "mf"
    for b in range(0, before_bar):
        for m in re.findall(r"@(\w+)", SRC[key]["bars"].get(b, "")):
            dyn = m
    return dyn


def starts(toks: list[Tok]) -> list[F]:
    out, s = [], F(0)
    for t in toks:
        out.append(s)
        s += t.beats
    return out


# --------------------------------------------------------------------------
# what each staff plays, per section: {pid: [voice: {bar: [Tok]}]}
# --------------------------------------------------------------------------
def bars_of(section: str) -> range:
    return range(0, 20) if section == "A" else range(1, 20)


def doubling(stem: str, level: str, section: str) -> dict[int, list[Tok]]:
    out: dict[int, list[Tok]] = {}
    lo, hi = AF.INST[stem][2]
    for levels, st, src, (b0, b1), tr, *opt in AF.PLAN:
        if st != stem or level not in levels:
            continue
        legato = bool(opt and opt[0].get("legato"))
        semis = SRC[src]["transpose"]
        for b in range(b0, b1 + 1):
            if b not in bars_of(section):
                continue
            fn = (lambda m, tr=tr: (AF.fit(m + tr, lo, hi) - m) // 12)
            toks = src_bar(src, b, octaves_fn=fn)
            if legato:
                for t in toks:
                    if t.beats > F(1, 4):
                        t.stacc = False
            first = next((t for t in toks if t.kind != "r"), None)
            if b == max(b0, bars_of(section)[0]) and first and not first.dyn:
                first.dyn = running_dyn(src, b)
            if not is_empty(toks):
                assert b not in out, (stem, b)
                out[b] = toks
    if stem in ("Glockenspiel", "Celeste"):
        for toks in out.values():
            for t in toks:
                t.stacc = False
    return out


def hits_bar(hits: list[tuple[F, F, Tok]], length: F = BAR) -> list[Tok]:
    """tokens of one voice from (start, length, prototype) hits, rests between"""
    out, s = [], F(0)
    for h0, hl, proto in sorted(hits, key=lambda h: h[0]):
        if h0 > s:
            out += [Tok(v, b, d, "r") for v, b, d in fill(s, h0 - s)]
        pieces = fill(h0, hl)
        for i, (v, b, d) in enumerate(pieces):
            t = Tok(v, b, d, proto.kind, list(proto.pitches), set(proto.pitches) if i < len(pieces) - 1 else set(),
                    stacc=proto.stacc, trem=proto.trem)
            if i == 0:
                t.accent, t.dyn, t.words, t.wedge = proto.accent, proto.dyn, list(proto.words), proto.wedge
            if i == len(pieces) - 1:
                t.wedge_end = proto.wedge_end
            out.append(t)
        s = h0 + hl
    if s < length:
        out += [Tok(v, b, d, "r") for v, b, d in fill(s, length - s)]
    return out


def spelled_bass(beat_abs: float):
    """the lowest tuba / cello note sounding at this beat of summer_score, spelled"""
    cand = []
    for n in AF.NOTES:
        if n["part"] in ("tuba", "vc") and n["s"] <= beat_abs + 1e-6 < n["s"] + n["d"]:
            cand.append(n)
    if not cand:
        return None
    n = min(cand, key=lambda n: n["p"])
    return transpose(parse_name(n["written"]), SRC[n["part"]]["transpose"])


def climax_of(level: str, section: str) -> list[tuple[int, int]]:
    """(bar, strength) of the big arrivals; rolls: (bar, beat, strength) in this section"""
    if level == "L":
        return [(b, k) for b, k, _ in AF.CLIMAX[0]]
    if level == "F":
        return [(b, k) for b, k, _ in AF.CLIMAX[1]]
    return []


def section_staves(section: str, level: str) -> dict[str, list[dict[int, list[Tok]]]]:
    st: dict[str, list[dict[int, list[Tok]]]] = {P.pid: [{}] for P in PARTS}
    bars = bars_of(section)
    # --- the score's own parts
    for key, pid in SCORE_PART.items():
        v = 1 if key in ("hn2", "tpt2") else 0
        while len(st[pid]) <= v:
            st[pid].append({})
        for b in bars:
            toks = src_bar(key, b, unpitched=key in ("cym", "sd", "bd"))
            if b == bars[0] and section != "A":            # the dynamic in force at the section's start
                first = next((t for t in toks if t.kind != "r"), None)
                if first and not first.dyn:
                    first.dyn = running_dyn(key, 20)
            st[pid][v][b] = toks
    # pizzicato basses: the tuba's staccato notes
    was_playing = False
    for b in bars:
        toks = src_bar("tuba", b)
        out = []
        for t in toks:
            if t.kind == "n" and t.stacc:
                t.stacc = False
                out.append(t)
            else:
                out.append(Tok(t.beats, t.base, t.dots, "r"))
        if not is_empty(out) and not was_playing:          # an entry: the tuba's dynamic
            first = next(t for t in out if t.kind != "r")
            first.dyn = first.dyn or running_dyn("tuba", b + 1)
        was_playing = not is_empty(out)
        st["cbp"][0][b] = out
    if level == "N":
        return st
    # --- doublings
    for stem, pid in STEM_PART.items():
        for b, toks in doubling(stem, level, section).items():
            if pid in st and b in st[pid][0] and not is_empty(st[pid][0][b]):
                raise ValueError(f"{pid} bar {b}: own part and doubling")
            st[pid][0][b] = toks
    # --- timpani: with the bass drum (level L: downbeats only), rolls into 11 (and 1)
    hits: dict[int, list] = {}
    rolls: dict[int, list] = {}
    for n in AF.NOTES:
        if n["part"] != "bd" or n["bar"] not in bars:
            continue
        b = n["bar"]
        beat = F(n["s"] - S.bar_start(b)).limit_denominator(32)
        if level == "L" and beat != 0:
            continue
        p = spelled_bass(n["s"])
        if p is None:
            continue
        p = transpose(p, 12 * ((AF.fit(midi(p), 41, 53) - midi(p)) // 12))
        hits.setdefault(b, []).append((beat, F(n["d"]).limit_denominator(32), Tok(0, 4, 0, "n", [p])))
    t = Tok(0, 4, 0, "n", [("G", 0, 2)], trem=3, dyn="mp", wedge=True, wedge_end=True)
    rolls.setdefault(10, []).append((F(2), F(2), t))
    if level == "F":
        rolls.setdefault(19, []).append((F(3), F(1), Tok(0, 4, 0, "n", [("E", -1, 2)], trem=3, dyn="mp", wedge=True, wedge_end=True)))
    st["timp"] = two_voices(hits, rolls, bars)
    if hits.get(bars[0]):
        first = st["timp"][0][bars[0]]
        next(x for x in first if x.kind != "r").dyn = "mf"
    # --- triangle, suspended cymbal (swells into bars 11 and 13, the arrivals), bass drum
    tri = [(13, F(0))] + ([(13, F(2)), (14, F(0)), (14, F(2))] if level == "F" else [])
    tri_bars: dict[int, list] = {}
    for b, beat in tri:
        tri_bars.setdefault(b, []).append((beat, F(1), Tok(0, 4, 0, "x", dyn="mf" if (b, beat) == (13, 0) else None)))
    st["tri"] = [{b: hits_bar(h) for b, h in tri_bars.items()}]
    scym: dict[int, list] = {}
    swells = [10] + ([12] if level == "F" else [])
    for b in swells:
        scym.setdefault(b, []).append((F(2), F(2), Tok(0, 4, 0, "x", trem=3, dyn="p", wedge=True, wedge_end=True)))
    for b, k in climax_of(level, section):
        scym.setdefault(b, []).append((F(0), F(1), Tok(0, 4, 0, "x", accent="marc" if k == 3 else "acc",
                                                       dyn=STRENGTH_DYN[k], words=["l.v."])))
    st["scym"] = [{b: hits_bar(h) for b, h in scym.items()}]
    # bass drum: the score's hits, the arrivals accented, rolls (voice 2) into bar 11 and, in A, into B
    for b, k in climax_of(level, section):
        toks = st["bd"][0][b]
        t0 = next(t for t in toks if t.kind != "r")
        assert starts(toks)[toks.index(t0)] == 0, b
        t0.accent = "marc" if k == 3 else "acc"
    bd_rolls: dict[int, list] = {10: [(F(2), F(2), Tok(0, 4, 0, "x", trem=3, dyn="mp", wedge=True, wedge_end=True))]}
    if section == "A":
        bd_rolls[19] = [(F(2), F(2), Tok(0, 4, 0, "x", trem=3, dyn="mp", wedge=True, wedge_end=True))]
    st["bd"].append({b: hits_bar(h) for b, h in bd_rolls.items()})
    # --- the crescendos of arrange_full.bar_shape: through bar 10 into 11, through 19
    for P in PARTS:
        if P.clef == PERC or P.pid == "timp":
            continue
        for b in (10, 19):
            toks = st[P.pid][0].get(b)
            if not toks or is_empty(toks):
                continue
            notes = [t for t in toks if t.kind != "r"]
            if notes[0] is toks[-1] or any(t.wedge for t in toks):
                continue
            notes[0].wedge = True                 # to the barline
            toks[-1].wedge_end = True
    return st


def two_voices(v1: dict[int, list], v2: dict[int, list], bars) -> list[dict[int, list[Tok]]]:
    a = {b: hits_bar(h, bar_len(b)) for b, h in v1.items()}
    c = {b: hits_bar(h, bar_len(b)) for b, h in v2.items()}
    return [a, c]


# --------------------------------------------------------------------------
# MusicXML
# --------------------------------------------------------------------------
def merge_same_rhythm(a: list[Tok], b: list[Tok]) -> list[Tok] | None:
    if [(t.beats, t.kind == "r") for t in a] != [(t.beats, t.kind == "r") for t in b]:
        return None
    out = []
    for x, y in zip(a, b):
        if x.kind == "r":
            out.append(x)
            continue
        ps = sorted(set(x.pitches) | set(y.pitches), key=midi)
        t = Tok(x.beats, x.base, x.dots, x.kind, ps, x.ties | y.ties, x.stacc or y.stacc, max(x.trem, y.trem),
                x.accent or y.accent, x.dyn or y.dyn, x.words + y.words, x.wedge or y.wedge, x.wedge_end or y.wedge_end)
        out.append(t)
    return out


def note_xml(t: Tok, voice: int, stem: str | None, P: Part, tie_in: set) -> list[str]:
    dur = int(t.beats * DIV)
    typ = {1: "whole", 2: "half", 4: "quarter", 8: "eighth", 16: "16th", 32: "32nd"}[t.base]
    if t.kind == "r":
        if t.base == 1 and t.beats == BAR:
            return [f"<note><rest measure=\"yes\"/><duration>{dur}</duration><voice>{voice}</voice></note>"]
        return [f"<note><rest/><duration>{dur}</duration><voice>{voice}</voice><type>{typ}</type>"
                + "<dot/>" * t.dots + "</note>"]
    out = []
    pitches = t.pitches if t.kind == "n" else [None]
    for k, p in enumerate(pitches):
        x = ["<note>"]
        if k:
            x.append("<chord/>")
        if p is None:
            x.append("<unpitched><display-step>D</display-step><display-octave>5</display-octave></unpitched>")
        else:
            step, alter, octv = transpose(p, -12 * P.octave) if P.octave else p
            x.append(f"<pitch><step>{step}</step>" + (f"<alter>{alter}</alter>" if alter else "")
                     + f"<octave>{octv}</octave></pitch>")
        x.append(f"<duration>{dur}</duration>")
        stop, start = p is not None and p in tie_in, p is not None and p in t.ties
        if stop:
            x.append("<tie type=\"stop\"/>")
        if start:
            x.append("<tie type=\"start\"/>")
        x.append(f"<voice>{voice}</voice><type>{typ}</type>" + "<dot/>" * t.dots)
        if stem:
            x.append(f"<stem>{stem}</stem>")
        if p is None and P.head != "normal":
            x.append(f"<notehead>{P.head}</notehead>")
        nt = []
        if stop:
            nt.append("<tied type=\"stop\"/>")
        if start:
            nt.append("<tied type=\"start\"/>")
        if k == 0:
            art = []
            if t.accent == "acc":
                art.append("<accent/>")
            if t.accent == "marc":
                art.append("<strong-accent/>")
            if t.stacc:
                art.append("<staccato/>")
            if art:
                nt.append("<articulations>" + "".join(art) + "</articulations>")
            if t.trem and not stop:
                nt.append(f"<ornaments><tremolo type=\"single\">{t.trem}</tremolo></ornaments>")
        if nt:
            x.append("<notations>" + "".join(nt) + "</notations>")
        x.append("</note>")
        out.append("".join(x))
    return out


def direction(inner: str, placement: str, voice: int, extra: str = "") -> str:
    return (f"<direction placement=\"{placement}\"{extra}><direction-type>{inner}</direction-type>"
            f"<voice>{voice}</voice></direction>")


def measure_list() -> list[tuple[str, str, int]]:
    """(section, level, bar) of every written measure"""
    return [(sec, lvl, b) for sec, lvl, _ in SECTIONS for b in bars_of(sec)]


def page_starts() -> set[int]:
    """indices into measure_list() that start a page"""
    out = set()
    for i, (sec, _, b) in enumerate(measure_list()):
        if i and (b == 1 and sec != "A" or b in (5, 9, 13, 17)):
            out.add(i)
    return out


def build(out_xml: Path) -> dict:
    content = {sec: section_staves(sec, lvl) for sec, lvl, _ in SECTIONS}
    ml = measure_list()
    pstarts = page_starts()
    # the topmost staff with notes on each page carries the headings
    pages, cur = [], []
    for i in range(len(ml)):
        if i in pstarts and cur:
            pages.append(cur)
            cur = []
        cur.append(i)
    pages.append(cur)
    top_of_page = {}
    for pg in pages:
        for P in PARTS:
            if any(not is_empty(v.get(ml[i][2], [])) for i in pg for v in content[ml[i][0]][P.pid]):
                top_of_page[pg[0]] = P.pid
                break
    headings = {}
    for sec, _, text in SECTIONS:
        i = next(k for k, m in enumerate(ml) if m[0] == sec)
        headings[i] = text

    x = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">',
         '<score-partwise version="4.0">',
         "<work><work-title>Pokémon Black / White -- full score in C</work-title></work>",
         "<movement-title>Route 6</movement-title>",
         "<identification><creator type=\"composer\">Shota Kageyama</creator>"
         "<creator type=\"arranger\">Orchestral arrangement for the one-hour version</creator>"
         "<encoding><software>full_score.py</software></encoding></identification>",
         # MusicXML units: a staff (4 spaces of 1.3 mm) = 40 tenths, the A3 page in tenths
         # (no <page-layout>: with one, MuseScore's import overrides the style's page and spreading)
         "<defaults><scaling><millimeters>5.2</millimeters><tenths>40</tenths></scaling></defaults>",
         *[f'<credit page="1"><credit-type>{k}</credit-type><credit-words default-x="{x}" default-y="{y}" '
           f'justify="{j}" valign="top" font-size="{fs}">{escape(v)}</credit-words></credit>'
           for k, v, x, y, j, fs in (("title", "Route 6", 1142, 3150, "center", 22),
                                     ("subtitle", "Pokémon Black / White — orchestral arrangement", 1142, 3040, "center", 13),
                                     ("lyricist", "Full score in C", 92, 2975, "left", 10),
                                     ("composer", "Shota Kageyama", 2192, 2975, "right", 10))],
         "<part-list>"]
    open_group, gnum = None, 0
    for P in PARTS:
        if P.group != open_group:
            if open_group:
                x.append(f'<part-group type="stop" number="{gnum}"/>')
            if P.group:
                gnum += 1
                x.append(f'<part-group type="start" number="{gnum}"><group-symbol>bracket</group-symbol>'
                         f'<group-barline>yes</group-barline></part-group>')
            open_group = P.group
        x.append(f'<score-part id="{P.pid}"><part-name>{escape(P.name)}</part-name>'
                 f'<part-abbreviation>{escape(P.short)}</part-abbreviation></score-part>')
    if open_group:
        x.append(f'<part-group type="stop" number="{gnum}"/>')
    x.append("</part-list>")

    onsets: dict[int, set] = {}
    for P in PARTS:
        x.append(f'<part id="{P.pid}">')
        tie_in: dict[int, set] = {}
        wedge_open: dict[int, bool] = {}
        key = prev_key = None
        for i, (sec, lvl, bar) in enumerate(ml):
            imp = ' implicit="yes"' if bar == 0 else ""
            x.append(f'<measure number="{i}"{imp}>')
            if i in pstarts:
                x.append('<print new-page="yes"/>')
            a = []
            if i == 0:
                a.append(f"<divisions>{DIV}</divisions>")
            key = KEY_AT[bar] if bar in KEY_AT else key
            if i == 0 or key != prev_key:
                a.append(f"<key><fifths>{key}</fifths></key>" if P.clef != PERC
                         else "<key print-object=\"no\"><fifths>0</fifths></key>")
            if i == 0:
                a.append("<time><beats>4</beats><beat-type>4</beat-type></time>")
                sign, line = P.clef
                a.append(f"<clef><sign>{sign}</sign>" + (f"<line>{line}</line>" if line else "") + "</clef>")
                if P.lines != 5:
                    a.append(f"<staff-details><staff-lines>{P.lines}</staff-lines></staff-details>")
                if P.octave:
                    a.append(f"<transpose><diatonic>0</diatonic><chromatic>0</chromatic>"
                             f"<octave-change>{P.octave}</octave-change></transpose>")
            prev_key = key
            if a:
                x.append("<attributes>" + "".join(a) + "</attributes>")
            if sec == "C" and bar == 1:
                x.append('<barline location="left"><bar-style>heavy-light</bar-style><repeat direction="forward"/></barline>')
            if top_of_page.get(i) == P.pid:
                if i in headings:
                    x.append(direction(f"<words font-weight=\"bold\" font-size=\"13\">{escape(headings[i])}</words>", "above", 1))
                if i == 0:
                    x.append(direction("<metronome parentheses=\"no\"><beat-unit>quarter</beat-unit><per-minute>126</per-minute></metronome>",
                                       "above", 1) .replace("</direction>", "<sound tempo=\"126\"/></direction>"))
            vs = [v.get(bar) or rest_bar(bar_len(bar)) for v in content[sec][P.pid]]
            if len(vs) == 2:
                a1, b1 = vs
                if is_empty(b1):
                    layout = [(a1, 1, None)]
                elif is_empty(a1):
                    layout = [(b1, 1, None)]
                else:
                    m = merge_same_rhythm(a1, b1) if P.clef != PERC and P.pid != "timp" else None
                    layout = [(m, 1, None)] if m else [(a1, 1, "up"), (b1, 2, "down")]
            else:
                layout = [(vs[0], 1, None)]
            for j, (toks, vnum, stem) in enumerate(layout):
                if j:
                    x.append(f"<backup><duration>{int(bar_len(bar) * DIV)}</duration></backup>")
                s = F(0)
                for t in toks:
                    onsets.setdefault(i, set()).add(s)
                    if t.dyn:
                        x.append(direction(f"<dynamics><{t.dyn}/></dynamics>", "below", vnum))
                    for w in t.words:
                        x.append(direction(f"<words font-style=\"italic\">{escape(w)}</words>", "above", vnum))
                    if t.wedge and not wedge_open.get(vnum):
                        x.append(direction(f'<wedge type="crescendo" number="{vnum}"/>', "below", vnum))
                        wedge_open[vnum] = True
                    x += note_xml(t, vnum, stem, P, tie_in.get(vnum, set()))
                    if t.wedge_end and wedge_open.get(vnum):
                        x.append(direction(f'<wedge type="stop" number="{vnum}"/>', "below", vnum))
                        wedge_open[vnum] = False
                    if t.kind != "r":
                        tie_in[vnum] = set(t.ties)
                    s += t.beats
                assert s == bar_len(bar), (P.pid, sec, bar, s)
            if bar == 19:
                if sec == "C":
                    x.append('<barline location="right"><bar-style>light-heavy</bar-style><repeat direction="backward"/></barline>')
                else:
                    x.append('<barline location="right"><bar-style>light-light</bar-style></barline>')
            x.append("</measure>")
        x.append("</part>")
    x.append("</score-partwise>")
    out_xml.parent.mkdir(parents=True, exist_ok=True)
    out_xml.write_text("\n".join(x))
    print("wrote", out_xml, f"({len(ml)} measures)")
    return {i: sorted(s) for i, s in onsets.items()}


def onsets_per_measure() -> dict[int, list[F]]:
    """every note / rest start (beats from the barline) per written measure, all staves"""
    with tempfile.TemporaryDirectory() as d:
        return build(Path(d) / "x.musicxml")


STYLE = """<?xml version="1.0" encoding="UTF-8"?>
<museScore version="4.70">
  <Style>
    <pageWidth>11.69</pageWidth>
    <pageHeight>16.54</pageHeight>
    <pagePrintableWidth>10.75</pagePrintableWidth>
    <pageEvenLeftMargin>0.47</pageEvenLeftMargin>
    <pageOddLeftMargin>0.47</pageOddLeftMargin>
    <pageEvenTopMargin>0.4</pageEvenTopMargin>
    <pageEvenBottomMargin>0.4</pageEvenBottomMargin>
    <pageOddTopMargin>0.4</pageOddTopMargin>
    <pageOddBottomMargin>0.4</pageOddBottomMargin>
    <Spatium>1.3</Spatium>
    <staffDistance>4.5</staffDistance>
    <akkoladeDistance>4.5</akkoladeDistance>
    <enableVerticalSpread>1</enableVerticalSpread>
    <maxStaffSpread>60</maxStaffSpread>
    <maxAkkoladeDistance>60</maxAkkoladeDistance>
    <hideEmptyStaves>1</hideEmptyStaves>
    <dontHideStavesInFirstSystem>0</dontHideStavesInFirstSystem>
    <showMeasureNumber>1</showMeasureNumber>
    <showMeasureNumberOne>0</showMeasureNumberOne>
    <measureNumberSystem>1</measureNumberSystem>
    <lastSystemFillLimit>0</lastSystemFillLimit>
    <concertPitch>0</concertPitch>
    <createMultiMeasureRests>0</createMultiMeasureRests>
  </Style>
</museScore>
"""


def add_section_breaks(mscz: Path) -> None:
    """a section break (bar numbers from 1, full names) after the last bar of A and of B"""
    ml = measure_list()
    last = [i for i, (sec, _, b) in enumerate(ml) if b == 19 and sec != "C"]
    tmp = mscz.with_suffix(".tmp.mscz")
    with zipfile.ZipFile(mscz) as zin:
        names = zin.namelist()
        mname = next(n for n in names if n.endswith(".mscx"))
        mscx = zin.read(mname).decode()
        st = mscx.index('<Staff id="1">', mscx.index("</Part>"))
        en = mscx.index("</Staff>", st)
        staff = mscx[st:en]
        pos = [m.start() for m in re.finditer(r"<Measure[ >]", staff)]
        assert len(pos) == len(ml), (len(pos), len(ml))
        brk = ("<LayoutBreak>\n<subtype>section</subtype>\n</LayoutBreak>\n")
        for i in sorted(last, reverse=True):
            gt = staff.index(">", pos[i]) + 1
            staff = staff[:gt] + "\n" + brk + staff[gt:]
        mscx = mscx[:st] + staff + mscx[en:]
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for n in names:
                zout.writestr(n, mscx.encode() if n == mname else zin.read(n))
    tmp.replace(mscz)


def engrave(xml: Path) -> None:
    style = OUT / "score_style.mss"
    style.write_text(STYLE)
    pages = OUT / "pages"
    pages.mkdir(exist_ok=True)
    for old in pages.glob("*.png"):
        old.unlink()
    mscz = OUT / f"{NAME}.mscz"
    run = lambda *a: subprocess.run([MSCORE, *a], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # noqa: E731
    run("-S", str(style), "-o", str(mscz), str(xml))
    add_section_breaks(mscz)
    for dest in (OUT / f"{NAME}.pdf", pages / f"{NAME}.spos", pages / f"{NAME}.mpos"):
        run("-o", str(dest), str(mscz))
    run("-r", "300", "-o", str(pages / f"{NAME}.png"), str(mscz))
    print("engraved:", sorted(p.name for p in pages.iterdir()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-engrave", action="store_true")
    args = ap.parse_args()
    xml = OUT / f"{NAME}.musicxml"
    build(xml)
    if not args.no_engrave:
        engrave(xml)


if __name__ == "__main__":
    main()
