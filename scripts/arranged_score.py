#!/usr/bin/env python3
"""The arranged score: what the recording actually plays, as a full score.

Parry's own orchestration (transcription/) + this production's arrangement
(build_midi.apply_arrangement: the tune in Tp 1 / Hn 1, the Countenance
doublings, piccolo, organ, tuba; colour.py: harp and percussion), in concert
pitch.  The voice part is left out (the recording is instrumental: mix.py
--exclude Choir).

Written as MusicXML (score/Jerusalem_full_score.musicxml) and engraved by
MuseScore Studio 4 from the command line: PDF, MuseScore file, one PNG per
page, and the segment / measure positions (.spos / .mpos) that
score_video.py uses to move its cursor.  Page breaks as in Parry's score
(5 bars a page, the last 6); empty staves are hidden page by page.

    python arranged_score.py              # write + engrave
    python arranged_score.py --no-engrave # MusicXML only
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from fractions import Fraction as F
from pathlib import Path
from xml.sax.saxutils import escape

os.environ.setdefault("JERUSALEM_SOURCES", "vsco_bbclayer")
os.environ.setdefault("JERUSALEM_ORGAN", "vcslb")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import build_midi as bm  # noqa: E402
import colour  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "score"
NAME = "Jerusalem_full_score"
MSCORE = os.environ.get("MSCORE", "/Applications/MuseScore 4.app/Contents/MacOS/mscore")
BAR = F(3)
N_BARS = bm.N_BARS
TOTAL = BAR * N_BARS
DIV = 8                                     # MusicXML divisions per quarter
PAGE_STARTS = [6, 11, 16, 21, 26, 31, 36]   # as in Parry's score

# --------------------------------------------------------------------------
# parts (score order).  staves: list of (clef, ...).  players: voice ids,
# one per player; two players share a staff (voices 1 / 2 or one chord).
# --------------------------------------------------------------------------
G, Fc, C3, PERC = ("G", 2), ("F", 4), ("C", 3), ("percussion", 0)


@dataclass
class Part:
    pid: str
    name: str
    short: str
    clef: tuple
    players: list[str] = field(default_factory=list)
    octave: int = 0            # written = sounding - 12 * octave (picc +1, cb -1)
    lines: int = 5
    group: str = ""


PARTS = [
    Part("picc", "Piccolo", "Picc.", G, ["picc.1"], octave=1, group="ww"),
    Part("fl", "Flutes 1, 2", "Fl.", G, ["fl.1", "fl.2"], group="ww"),
    Part("ob", "Oboes 1, 2", "Ob.", G, ["ob.1", "ob.2"], group="ww"),
    Part("cl", "Clarinets in A 1, 2", "Cl.", G, ["cl.1", "cl.2"], group="ww"),
    Part("bn", "Bassoons 1, 2", "Bn.", Fc, ["bn.1", "bn.2"], group="ww"),
    Part("hn12", "Horns in F 1, 2", "Hn. 1, 2", G, ["hn12.1", "hn12.2"], group="br"),
    Part("hn34", "Horns in F 3, 4", "Hn. 3, 4", G, ["hn34.1", "hn34.2"], group="br"),
    Part("tp", "Trumpets in F 1, 2", "Tpt.", G, ["tp.1", "tp.2"], group="br"),
    Part("tb", "Tenor Trombones 1, 2", "Tbn.", Fc, ["tb.1", "tb.2"], group="br"),
    Part("btb", "Bass Trombone", "B. Tbn.", Fc, ["btb.1"], group="br"),
    Part("tu", "Tuba", "Tba.", Fc, ["tu.1"], group="br"),
    Part("timp", "Timpani", "Timp.", Fc, ["timp.1"]),
    Part("scym", "Suspended Cymbal", "S. Cym.", PERC, lines=1, group="perc"),
    Part("perc", "Percussion (Cym., Tri., B. D., Tam-t.)", "Perc.", PERC, group="perc"),
    Part("bells", "Tubular Bells", "T. Bells", G, group="perc"),
    Part("harp", "Harp", "Hp.", G),                      # 2 staves
    Part("org", "Organ", "Org.", G),                     # 3 staves (manuals, pedal)
    Part("vn1", "Violins I", "Vn. I", G, ["vn1.1"], group="str"),
    Part("vn2", "Violins II", "Vn. II", G, ["vn2.1"], group="str"),
    Part("va", "Violas", "Va.", C3, ["va.1", "va.2"], group="str"),
    Part("vc", "Violoncellos", "Vc.", Fc, ["vc.1", "vc.2"], group="str"),
    Part("cb", "Double Basses", "Cb.", Fc, ["cb.1"], octave=-1, group="str"),
]
# tempo and expression words as Parry prints them
TEMPO_WORDS = {"rit": "rit.", "allarg": "Allargando", "atempo": "Tempo Iᵒ"}
RIT_WORDS = {18: "poco rit.", 37: "Ritenuto", 40: "Ritenuto"}


# --------------------------------------------------------------------------
# spelling: the transcription's own spelling of each pitch class, bar by bar
# (concert-pitch staves only), else sharps for D major / Bb
# --------------------------------------------------------------------------
STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
ACC = {"": 0, "#": 1, "##": 2, "b": -1, "bb": -2, "n": 0}
DEFAULT_SPELL = {0: ("C", 0), 1: ("C", 1), 2: ("D", 0), 3: ("D", 1), 4: ("E", 0), 5: ("F", 0),
                 6: ("F", 1), 7: ("G", 0), 8: ("G", 1), 9: ("A", 0), 10: ("B", -1), 11: ("B", 0)}
CONCERT_STAVES = {"fl", "ob", "bn", "tb", "btb", "timp", "vn1", "vn2", "va", "vox", "vc", "cb"}


def bar_spellings() -> dict[int, dict[int, tuple[str, int]]]:
    out: dict[int, dict] = {}
    staff = None
    for f in sorted((ROOT / "transcription").glob("page_*.txt")):
        for line in f.read_text().splitlines():
            line = re.sub(r"\s#\s.*$", "", line)
            if line.startswith("@"):
                staff = line[1:].split(".")[0].strip()
                continue
            m = re.match(r"\s*(\d+):(.*)", line)
            if not m or staff not in CONCERT_STAVES:
                continue
            for letter, acc, _ in re.findall(r"(?<![!\w])([A-G])(##|#|bb|b|n)?(\d)", m.group(2)):
                pc = (STEPS[letter] + ACC[acc or ""]) % 12
                out.setdefault(int(m.group(1)), {})[pc] = (letter, ACC[acc or ""])
    return out


SPELL = bar_spellings()


def spell(midi: int, bar: int) -> tuple[str, int, int]:
    pc = midi % 12
    step, alter = SPELL.get(bar, {}).get(pc, DEFAULT_SPELL[pc])
    octave = (midi - alter - STEPS[step]) // 12 - 1
    return step, alter, octave


# --------------------------------------------------------------------------
# notes -> segments -> notated pieces
# --------------------------------------------------------------------------
@dataclass
class Seg:
    s: F
    e: F
    pitches: list[int]
    tie_stop: set = field(default_factory=set)
    tie_start: set = field(default_factory=set)
    arts: set = field(default_factory=set)
    slur_start: bool = False
    slur_stop: bool = False
    extra: dict = field(default_factory=dict)   # arpeggiate, tremolo, gliss, unpitched


def fr(x: float) -> F:
    return F(x).limit_denominator(48)


def chordify(notes, slurs: bool = True) -> list[Seg]:
    """one voice of chords covering the piece; overlapping notes are cut at
    the next note of the same pitch, held notes become ties"""
    ivs = []
    for n in notes:
        for p in n.pitches:
            ivs.append([fr(n.start), fr(n.start + n.dur), p, n])
    ivs.sort(key=lambda iv: (iv[2], iv[0]))
    for a, b in zip(ivs, ivs[1:]):
        if a[2] == b[2] and a[1] > b[0]:
            a[1] = b[0]
    ivs = [iv for iv in ivs if iv[1] > iv[0]]
    bounds = sorted({F(0), TOTAL} | {iv[0] for iv in ivs} | {iv[1] for iv in ivs})
    segs: list[Seg] = []
    for s, e in zip(bounds, bounds[1:]):
        snd = [iv for iv in ivs if iv[0] <= s < iv[1]]
        if not snd:
            if segs and not segs[-1].pitches:
                segs[-1].e = e
            else:
                segs.append(Seg(s, e, []))
            continue
        sg = Seg(s, e, sorted({iv[2] for iv in snd}))
        sg.tie_stop = {iv[2] for iv in snd if iv[0] < s}
        sg.tie_start = {iv[2] for iv in snd if iv[1] > e}
        starting = [iv[3] for iv in snd if iv[0] == s]
        for n in starting:
            sg.arts |= set(n.arts)
            if slurs:
                sg.slur_start |= bool(n.slur_start and not n.slur_end)
                sg.slur_stop |= bool(n.slur_end)
        segs.append(sg)
    return segs


NOTE_VALUES = [(F(3), "half", 1), (F(2), "half", 0), (F(3, 2), "quarter", 1), (F(1), "quarter", 0),
               (F(3, 4), "eighth", 1), (F(1, 2), "eighth", 0), (F(3, 8), "16th", 1), (F(1, 4), "16th", 0),
               (F(1, 8), "32nd", 0)]


def split_in_bar(s: F, e: F, rest: bool) -> list[tuple[F, F]]:
    out = []
    while s < e:
        if rest and s == 0 and e == BAR:
            out.append((s, e))
            break
        lim = e - s
        if s.denominator != 1 or (rest and not (s == 0 and lim >= 2)):
            lim = min(lim, (s // 1 + 1) - s)
        d = next(v for v, _, _ in NOTE_VALUES if v <= lim)
        out.append((s, s + d))
        s += d
    return out


@dataclass
class Piece:
    bar: int
    s: F                 # in the bar
    d: F
    seg: Seg
    first: bool
    last: bool


def pieces(segs: list[Seg]) -> dict[int, list[Piece]]:
    out: dict[int, list[Piece]] = {b: [] for b in range(1, N_BARS + 1)}
    for sg in segs:
        parts = []
        s = sg.s
        while s < sg.e:
            b = int(s // BAR)
            e = min(sg.e, (b + 1) * BAR)
            for ps, pe in split_in_bar(s - b * BAR, e - b * BAR, not sg.pitches):
                parts.append((b + 1, ps, pe - ps))
            s = e
        for i, (b, ps, d) in enumerate(parts):
            out[b].append(Piece(b, ps, d, sg, i == 0, i == len(parts) - 1))
    return out


def rhythm(ps: list[Piece]):
    return [(p.s, p.d, bool(p.seg.pitches)) for p in ps]


def is_empty(ps: list[Piece]) -> bool:
    return all(not p.seg.pitches for p in ps)


def merge_pieces(a: list[Piece], b: list[Piece]) -> list[Piece]:
    out = []
    for x, y in zip(a, b):
        sx, sy = x.seg, y.seg
        sg = Seg(sx.s, sx.e, sorted(set(sx.pitches) | set(sy.pitches)))
        sg.tie_stop = (sx.tie_stop if x.first else set(sx.pitches)) | (sy.tie_stop if y.first else set(sy.pitches))
        sg.tie_start = (sx.tie_start if x.last else set(sx.pitches)) | (sy.tie_start if y.last else set(sy.pitches))
        sg.arts = (sx.arts if x.first else set()) | (sy.arts if y.first else set())
        sg.slur_start = sx.slur_start and x.first
        sg.slur_stop = sx.slur_stop and x.first
        sg.extra = dict(sx.extra)
        out.append(Piece(x.bar, x.s, x.d, sg, True, True))
    return out


# --------------------------------------------------------------------------
# MusicXML writing
# --------------------------------------------------------------------------
def note_xml(p: Piece, bar: int, voice: int, staff: int | None, octave: int, stem: str | None,
             slur_open: dict, slur_key) -> list[str]:
    sg = p.seg
    dur = int(p.d * DIV)
    typ = next(((t, dots) for v, t, dots in NOTE_VALUES if v == p.d), None)
    out = []
    if not sg.pitches:
        if p.d == BAR and p.s == 0:
            out.append(f"<note><rest measure=\"yes\"/><duration>{dur}</duration><voice>{voice}</voice>"
                       + (f"<staff>{staff}</staff>" if staff else "") + "</note>")
        else:
            out.append(f"<note><rest/><duration>{dur}</duration><voice>{voice}</voice><type>{typ[0]}</type>"
                       + "<dot/>" * typ[1] + (f"<staff>{staff}</staff>" if staff else "") + "</note>")
        return out
    tie_stop = sg.tie_stop if p.first else set(sg.pitches)
    tie_start = sg.tie_start if p.last else set(sg.pitches)
    arts = sg.arts if p.first else set()
    pitches = sorted(sg.pitches)
    for k, midi in enumerate(pitches):
        x = ["<note>"]
        if k:
            x.append("<chord/>")
        if "unpitched" in sg.extra:
            ds, _, do = spell(midi, 1) if P_LINES5(midi) else ("B", 0, 4)
            x.append(f"<unpitched><display-step>{ds}</display-step><display-octave>{do}</display-octave></unpitched>")
        else:
            step, alter, octv = spell(midi - 12 * octave, bar)
            x.append(f"<pitch><step>{step}</step>" + (f"<alter>{alter}</alter>" if alter else "")
                     + f"<octave>{octv}</octave></pitch>")
        x.append(f"<duration>{dur}</duration>")
        if midi in tie_stop:
            x.append("<tie type=\"stop\"/>")
        if midi in tie_start:
            x.append("<tie type=\"start\"/>")
        x.append(f"<voice>{voice}</voice><type>{typ[0]}</type>" + "<dot/>" * typ[1])
        if stem:
            x.append(f"<stem>{stem}</stem>")
        if "unpitched" in sg.extra:
            x.append(f"<notehead>{PERC_HEAD.get(midi, 'x')}</notehead>")
        if staff:
            x.append(f"<staff>{sg.extra.get('cross', staff)}</staff>")
        nt = []
        if midi in tie_stop:
            nt.append("<tied type=\"stop\"/>")
        if midi in tie_start:
            nt.append("<tied type=\"start\"/>")
        if k == 0:
            if sg.slur_stop and p.first and slur_open.get(slur_key):
                nt.append("<slur type=\"stop\" number=\"1\"/>")
                slur_open[slur_key] = False
            if sg.slur_start and p.first and not slur_open.get(slur_key):
                nt.append("<slur type=\"start\" number=\"1\"/>")
                slur_open[slur_key] = True
            art = []
            if "acc" in arts:
                art.append("<accent/>")
            if "marc" in arts:
                art.append("<strong-accent/>")
            if "ten" in arts:
                art.append("<tenuto/>")
            if "stc" in arts:
                art.append("<staccato/>")
            if art:
                nt.append("<articulations>" + "".join(art) + "</articulations>")
            if "fer" in arts:
                nt.append("<fermata type=\"upright\"/>")
            if "tr" in arts:
                nt.append("<ornaments><trill-mark/></ornaments>")
            if sg.extra.get("tremolo") and p.first:
                nt.append(f"<ornaments><tremolo type=\"single\">{sg.extra['tremolo']}</tremolo></ornaments>")
            if sg.extra.get("gliss") and p.first:
                nt.append(f"<glissando type=\"{sg.extra['gliss']}\" number=\"1\" line-type=\"wavy\">gliss.</glissando>")
        if sg.extra.get("tremolo") and not p.first and k == 0:
            nt.append(f"<ornaments><tremolo type=\"single\">{sg.extra['tremolo']}</tremolo></ornaments>")
        if sg.extra.get("arpeggiate") and p.first:
            nt.append("<arpeggiate/>")
        if nt:
            x.append("<notations>" + "".join(nt) + "</notations>")
        x.append("</note>")
        out.append("".join(x))
    return out


def P_LINES5(midi: int) -> bool:
    """unpitched notes of the 5-line percussion staff sit at their own position"""
    return midi in PERC_HEAD


def direction(inner: str, offset: F, placement: str, staff: int | None, voice: int = 1) -> str:
    off = f"<offset>{int(offset * DIV)}</offset>" if offset else ""
    st = f"<staff>{staff}</staff>" if staff else ""
    return (f"<direction placement=\"{placement}\"><direction-type>{inner}</direction-type>"
            f"{off}<voice>{voice}</voice>{st}</direction>")


def dyn_xml(m: str) -> str:
    return f"<dynamics><{m}/></dynamics>"


def words_xml(t: str, italic: bool = True, bold: bool = False) -> str:
    st = (" font-style=\"italic\"" if italic else "") + (" font-weight=\"bold\"" if bold else "")
    return f"<words{st}>{escape(t)}</words>"


class Marks:
    """dynamics, hairpins and words of one staff, bar by bar"""

    def __init__(self):
        self.items: dict[int, list[tuple[F, str]]] = {}

    def add(self, beat: F, xml: str):
        b = int(beat // BAR) + 1
        b = min(b, N_BARS)
        self.items.setdefault(b, []).append((beat - (b - 1) * BAR, xml))


def staff_marks(vds: list, segs_by_voice: list[list[Seg]], strings: bool = False) -> Marks:
    """the players' marks, merged (a mark at the same beat once)"""
    mk = Marks()
    seen = set()
    all_marks = sorted({(fr(b), m) for vd in vds for b, m in vd.marks})
    sounding_end = max((sg.e for segs in segs_by_voice for sg in segs if sg.pitches), default=F(0))
    hp_n = 0
    placed: list = []
    for i, (b, m) in enumerate(all_marks):
        if (b, m) in seen or b >= TOTAL:
            continue
        seen.add((b, m))
        if m in bm.DYN_DB:
            # the two players' same mark a little apart: once
            if any((m == m2 and abs(b - b2) <= 1) or abs(b - b2) <= F(1, 2) for b2, m2 in placed):
                continue
            placed.append((b, m))
            mk.add(b, direction(dyn_xml(m), F(0), "below", None))
        elif m in ("<", ">"):
            nxt = [bb for bb, _ in all_marks[i + 1:] if bb > b]
            end = min(nxt[0] if nxt else b + 2, b + 4, sounding_end, TOTAL - F(1, 8))
            if end <= b:
                continue
            hp_n = hp_n % 6 + 1
            kind = "crescendo" if m == "<" else "diminuendo"
            mk.add(b, direction(f"<wedge type=\"{kind}\" number=\"{hp_n}\"/>", F(0), "below", None))
            mk.add(end, direction(f"<wedge type=\"stop\" number=\"{hp_n}\"/>", F(0), "below", None))
        elif m == "cresc":
            mk.add(b, direction(words_xml("cresc."), F(0), "below", None))
        elif m in ("div", "unis") and strings:
            mk.add(b, direction(words_xml("div." if m == "div" else "unis."), F(0), "above", None))
    return mk


def tempo_words(played) -> list[tuple[F, str]]:
    first: dict[tuple[int, str], F] = {(1, "Slow but with animation"): F(0)}
    for vd in played.values():
        for b, m in vd.marks:
            if m in TEMPO_WORDS:
                bar = int(fr(b) // BAR) + 1
                t = RIT_WORDS.get(bar, TEMPO_WORDS[m]) if m == "rit" else TEMPO_WORDS[m]
                first[(bar, t)] = min(first.get((bar, t), fr(b)), fr(b))
    return sorted((b, t) for (_, t), b in first.items())


# --------------------------------------------------------------------------
# the added parts: harp, percussion
# --------------------------------------------------------------------------
class N:
    def __init__(self, start, dur, pitches, arts=()):
        self.start, self.dur, self.pitches, self.arts = float(start), float(dur), list(pitches), list(arts)
        self.slur_start = self.slur_end = False


def _b(bb) -> float:
    return colour._beat(bb)


def harp_notes(played) -> tuple[list[N], list[tuple[float, str]]]:
    chords = []
    b0, b1 = _b(colour.HARP_VERSE1[0]), _b(colour.HARP_VERSE1[1])
    prev = None
    for b in np.arange(b0, b1 + 1e-6, 1.0):
        h = colour._sounding(played, b)
        if len({p % 12 for p in h}) < 2:
            continue
        key = (min(h) % 12, tuple(sorted({p % 12 for p in h})))
        down = abs(b % 3) < 1e-6
        if not down and key == prev:
            continue
        prev = key
        basses, upper = colour._voicing(h, 38, 57, 74)
        chords.append((float(b), (basses + upper[:4]) if down else upper[:3]))
    for bb in colour.HARP_CLIMAX:
        b = _b(bb)
        basses, upper = colour._voicing(colour._sounding(played, b), 26, 55, 86, octaves=2)
        chords.append((b, basses + upper))
    chords.sort(key=lambda c: c[0])
    notes = []
    for i, (b, ps) in enumerate(chords):
        nxt = chords[i + 1][0] if i + 1 < len(chords) else float(TOTAL)
        d = min(nxt - b, 3.0) if b < _b((41, 1)) else 3.0
        notes.append(N(b, d, ps, ["fer"] if b >= _b((41, 1)) else []))
    g0, g1 = _b(colour.HARP_GLISS[0]), _b(colour.HARP_GLISS[1])
    gliss = [N(g0, g1 - g0, [50]), N(g1, 1.0, [86])]
    marks = []
    for b, _ in chords:
        dyn = [m for bb, m in sorted(played["va.1"].marks) if m in bm.DYN_DB and bb <= b + 1e-6]
        if dyn and (not marks or marks[-1][1] != dyn[-1]):
            marks.append((b, dyn[-1]))
    return notes + gliss, marks


def perc_parts(tm) -> dict[str, list[N]]:
    def beat_of(t):
        return float(np.interp(t, tm.secs, tm.beats))
    out: dict[str, list[N]] = {"scym": [], "perc": [], "bells": []}
    for bb, key, vel in colour.SWELLS:
        arrive = _b(bb)
        start = round(beat_of(tm.t(arrive) - colour.SWELL_PEAK_S[key]) * 2) / 2
        n = N(start, arrive - start, [71])
        n.tremolo = 3
        out["scym"].append(n)
        out["scym"].append(N(arrive, 3.0 if bb == (41, 1) else 1.0, [71], ["acc"] + (["fer"] if bb == (41, 1) else [])))
    hits: dict[float, set] = {}
    for name in ("cym", "tri", "bd", "tam"):
        for bb, _, _ in colour.HITS[f"{name}.1"]:
            hits.setdefault(_b(bb), set()).add(PERC_POS[name])
    for b, ps in sorted(hits.items()):
        out["perc"].append(N(b, 3.0, sorted(ps), ["fer"] if b >= _b((41, 1)) else []))
    out["bells"].append(N(_b((41, 1)), 3.0, [p for _, p, _ in colour.BELLS], ["fer"]))
    return out


PERC_DYN = {"scym": [((3, 1), "mf"), ((17, 1), "mf"), ((22, 1), "f"), ((36, 1), "f"), ((41, 1), "ff")],
            "perc": [((36, 1), "f"), ((41, 1), "ff")], "bells": [((41, 1), "f")]}
# the percussion staff: staff position (as a pitch) and note head of each instrument
PERC_POS = {"tri": 81, "cym": 79, "tam": 72, "bd": 65}
PERC_HEAD = {81: "triangle", 79: "x", 72: "circle-x", 65: "normal"}
PERC_TEXT = {36: "Cym. Tri. B.D.", 41: "+ Tam-t. (p)"}


# --------------------------------------------------------------------------
def build(out_xml: Path):
    voices = bm.load_score()
    played = bm.apply_arrangement(voices)
    tm = bm.TempoMap(N_BARS * bm.BAR_BEATS + 6)
    tw = tempo_words(played)
    harp, harp_marks = harp_notes(played)
    perc = perc_parts(tm)

    # what each part writes: list of staves; staff = list of voices (pieces per bar) + marks
    part_staves: dict[str, list[dict]] = {}
    for P in PARTS:
        if P.pid in perc:
            notes = perc[P.pid]
            segs = chordify(notes, slurs=False)
            for sg in segs:
                for n in notes:
                    if fr(n.start) <= sg.s < fr(n.start + n.dur) and getattr(n, "tremolo", 0):
                        sg.extra["tremolo"] = n.tremolo
                if P.clef == PERC and sg.pitches:
                    sg.extra["unpitched"] = True
            mk = Marks()
            for bb, m in PERC_DYN[P.pid]:
                mk.add(fr(_b(bb)), direction(dyn_xml(m), F(0), "below", None))
            for n in notes:
                if getattr(n, "tremolo", 0):
                    mk.add(fr(n.start), direction("<wedge type=\"crescendo\" number=\"1\"/>", F(0), "below", None))
                    mk.add(fr(n.start + n.dur), direction("<wedge type=\"stop\" number=\"1\"/>", F(0), "below", None))
            if P.pid in ("perc", "bells"):
                for n in notes:
                    bar = int(n.start // 3) + 1
                    txt = ("l.v. " + PERC_TEXT[bar]) if P.pid == "perc" else "l.v."
                    mk.add(fr(n.start), direction(words_xml(txt), F(0), "above", None))
            part_staves[P.pid] = [dict(clef=P.clef, voices=[pieces(segs)], marks=mk)]
        elif P.pid == "harp":
            chords, gl = harp[:-2], harp[-2:]          # the glissando: both notes on the upper staff's voice
            rh = [N(n.start, n.dur, [p for p in n.pitches if p >= 60], n.arts) for n in chords] + gl
            lh = [N(n.start, n.dur, [p for p in n.pitches if p < 60], n.arts) for n in chords]
            staves = []
            for hand in (rh, lh):
                segs = chordify([n for n in hand if n.pitches], slurs=False)
                for sg in segs:
                    if sg.pitches and len(sg.pitches) > 1 and not sg.tie_stop:
                        sg.extra["arpeggiate"] = True
                    if sg.s == fr(_b(colour.HARP_GLISS[0])) and sg.pitches == [50]:
                        sg.extra["gliss"] = "start"
                        sg.extra["cross"] = 2                # the low D drawn on the lower staff
                    if sg.s == fr(_b(colour.HARP_GLISS[1])) and sg.pitches == [86]:
                        sg.extra["gliss"] = "stop"
                staves.append(segs)
            mk = Marks()
            for b, m in harp_marks:
                mk.add(fr(b), direction(dyn_xml(m), F(0), "below", None))
            part_staves["harp"] = [dict(clef=G, voices=[pieces(staves[0])], marks=mk),
                                   dict(clef=Fc, voices=[pieces(staves[1])], marks=Marks())]
        elif P.pid == "org":
            org = played["org.1"].notes
            rh = [N(n.start, n.dur, [p for p in n.pitches if p >= 60], n.arts) for n in org]
            lh = [N(n.start, n.dur, [p for p in n.pitches if p < 60], n.arts) for n in org]
            ped = [N(n.start, n.dur, [p + 12 for p in n.pitches], n.arts) for n in played["orgp.1"].notes]
            mk = staff_marks([played["org.1"]], [chordify(org, False)])
            part_staves["org"] = [dict(clef=G, voices=[pieces(chordify([n for n in rh if n.pitches], False))], marks=mk),
                                  dict(clef=Fc, voices=[pieces(chordify([n for n in lh if n.pitches], False))], marks=Marks()),
                                  dict(clef=Fc, voices=[pieces(chordify(ped, False))],
                                       marks=staff_marks([played["orgp.1"]], [chordify(played["orgp.1"].notes, False)]))]
        else:
            vds = [played[v] for v in P.players if v in played]
            segs = [chordify(vd.notes) for vd in vds]
            part_staves[P.pid] = [dict(clef=P.clef, voices=[pieces(s) for s in segs],
                                       marks=staff_marks(vds, segs, strings=P.group == "str"))]

    # the topmost staff with notes on each page carries the tempo words
    pages = [(1, 5)] + [(s, s + 4) for s in PAGE_STARTS[:-1]] + [(36, 41)]
    top_part = {}
    for b0, b1 in pages:
        for P in PARTS:
            st = part_staves[P.pid]
            if any(not is_empty(v[b]) for s in st for v in s["voices"] for b in range(b0, b1 + 1)):
                top_part[(b0, b1)] = P.pid
                break
    for beat, text in tw:
        bar = int(beat // BAR) + 1
        pg = next(p for p in pages if p[0] <= bar <= p[1])
        part_staves[top_part[pg]][0]["marks"].add(beat, direction(words_xml(text, italic=False, bold=True), F(0), "above", None))

    x = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">',
         '<score-partwise version="4.0">',
         "<work><work-title>Full score in C: Parry's orchestration (1918) with added parts</work-title></work>",
         "<movement-title>Jerusalem</movement-title>",
         "<identification><creator type=\"composer\">C. Hubert H. Parry</creator>"
         "<creator type=\"lyricist\">Words: William Blake</creator>"
         "<creator type=\"arranger\">Parry's orchestration (1918) with added parts. Score in C</creator>"
         "<encoding><software>arranged_score.py</software></encoding></identification>",
         "<part-list>"]
    open_group = None
    gnum = 0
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

    for P in PARTS:
        staves = part_staves[P.pid]
        x.append(f'<part id="{P.pid}">')
        slur_open: dict = {}
        for bar in range(1, N_BARS + 1):
            x.append(f'<measure number="{bar}">')
            if bar in PAGE_STARTS:
                x.append('<print new-page="yes"/>')
            if bar == 1:
                a = [f"<divisions>{DIV}</divisions>"]
                a.append("<key><fifths>2</fifths></key>" if P.clef != PERC else "<key print-object=\"no\"><fifths>0</fifths></key>")
                a.append("<time><beats>3</beats><beat-type>4</beat-type></time>")
                if len(staves) > 1:
                    a.append(f"<staves>{len(staves)}</staves>")
                for k, st in enumerate(staves, 1):
                    sign, line = st["clef"]
                    num = f' number="{k}"' if len(staves) > 1 else ""
                    a.append(f"<clef{num}><sign>{sign}</sign>" + (f"<line>{line}</line>" if line else "") + "</clef>")
                if P.lines != 5:
                    a.append(f"<staff-details><staff-lines>{P.lines}</staff-lines></staff-details>")
                if P.octave:
                    a.append(f"<transpose><diatonic>0</diatonic><chromatic>0</chromatic>"
                             f"<octave-change>{P.octave}</octave-change></transpose>")
                x.append("<attributes>" + "".join(a) + "</attributes>")
            pos = F(0)
            for k, st in enumerate(staves, 1):
                stf = k if len(staves) > 1 else None
                vbase = (k - 1) * 4
                if pos:
                    x.append(f"<backup><duration>{int(pos * DIV)}</duration></backup>")
                    pos = F(0)
                # marks of this staff in this bar, as directions before the notes
                for off, xml in sorted(st["marks"].items.get(bar, []), key=lambda t: t[0]):
                    xml = xml.replace("<voice>1</voice>", f"<voice>{vbase + 1}</voice>")
                    if stf:
                        xml = xml.replace("</direction>", f"<staff>{stf}</staff></direction>", 1) \
                            if "<staff>" not in xml else xml
                    if off:
                        xml = xml.replace("<voice>", f"<offset>{int(off * DIV)}</offset><voice>", 1)
                    x.append(xml)
                vs = [v[bar] for v in st["voices"]]
                if len(vs) == 2:
                    a, b = vs
                    if is_empty(b):
                        layout = [(a, 1, None)]
                    elif is_empty(a):
                        layout = [(b, 1, None)]
                    elif rhythm(a) == rhythm(b):
                        layout = [(merge_pieces(a, b), 1, None)]
                    else:
                        layout = [(a, 1, "up"), (b, 2, "down")]
                else:
                    layout = [(vs[0], 1, None)]
                for j, (ps, vnum, stem) in enumerate(layout):
                    if j:
                        x.append(f"<backup><duration>{int(BAR * DIV)}</duration></backup>")
                    for p in ps:
                        x += note_xml(p, bar, vbase + vnum, stf, P.octave, stem, slur_open, (k, vnum))
                    pos = BAR
            if bar == N_BARS:
                x.append('<barline location="right"><bar-style>light-heavy</bar-style></barline>')
            x.append("</measure>")
        x.append("</part>")
    x.append("</score-partwise>")
    out_xml.parent.mkdir(parents=True, exist_ok=True)
    out_xml.write_text("\n".join(x))
    print("wrote", out_xml)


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
    <maxStaffSpread>24</maxStaffSpread>
    <maxAkkoladeDistance>24</maxAkkoladeDistance>
    <hideEmptyStaves>1</hideEmptyStaves>
    <dontHideStavesInFirstSystem>0</dontHideStavesInFirstSystem>
    <showMeasureNumber>1</showMeasureNumber>
    <showMeasureNumberOne>0</showMeasureNumberOne>
    <measureNumberSystem>1</measureNumberSystem>
    <lastSystemFillLimit>0</lastSystemFillLimit>
    <concertPitch>1</concertPitch>
    <createMultiMeasureRests>0</createMultiMeasureRests>
  </Style>
</museScore>
"""


def engrave(xml: Path):
    style = OUT / "score_style.mss"
    style.write_text(STYLE)
    pages = OUT / "pages"
    pages.mkdir(exist_ok=True)
    for old in pages.glob("*.png"):
        old.unlink()
    for ext, dest in [("mscz", OUT / f"{NAME}.mscz"), ("pdf", OUT / f"{NAME}.pdf"),
                      ("spos", pages / f"{NAME}.spos"), ("mpos", pages / f"{NAME}.mpos")]:
        subprocess.run([MSCORE, "-S", str(style), "-o", str(dest), str(xml)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run([MSCORE, "-S", str(style), "-r", "300", "-o", str(pages / f"{NAME}.png"), str(xml)], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
