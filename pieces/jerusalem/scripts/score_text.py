#!/usr/bin/env python3
"""
score_text.py -- parser / validator for the plain-text transcription of
Parry's own orchestration of "Jerusalem" (Curwen full score, IMSLP #153807).

Transcription format (one file per score page: transcription/page_<P>.txt)
---------------------------------------------------------------------------
    # comment
    @<staff>.<voice>            e.g. @fl.1  @vn1.1  @va.2
    <bar>: <tokens...>          e.g. 6: A5:h ( B5:s A5:s G5:s )

Staff ids (17 staves, score order):
    fl ob cl bn hn12 hn34 tp tb btb timp vn1 vn2 va vox vc cb
Voice .1 = upper / player 1, .2 = lower / player 2 (optional).

Tokens
    R                 whole-bar rest
    =                 (only in a .2 line) same as voice .1 in this bar
    r:<dur>           rest
    <pitch>:<dur>     note, pitch = WRITTEN pitch with key signature and
                      accidentals already applied: C4 = middle C,
                      sharps '#', flats 'b' (e.g. F#5, Bb4, C##4)
    [P1,P2,...]:<dur> chord on one stem
    dur               w h q e s t (32nd), dotted with '.', '..';
                      triplet with suffix 3 (e3 = triplet eighth)
    suffix '~'        tie into the next note   (A5:h~)
    suffix '/xxx'     articulations: acc ten stc fer tr  (A5:q./acc/ten)
    !<word>           dynamics / expression: !pp !p !mp !mf !f !ff !fff
                      !cresc !dim !< !> !rit !allarg !atempo !div !unis
    ( )               slur start / end (standalone tokens)

Usage:
    python score_text.py validate transcription/page_3.txt [...]
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

BEATS_PER_BAR = Fraction(3)  # 3/4 throughout

STAVES = ["fl", "ob", "cl", "bn", "hn12", "hn34", "tp", "tb", "btb", "timp",
          "vn1", "vn2", "va", "vox", "vc", "cb"]

DUR_BASE = {"w": Fraction(4), "h": Fraction(2), "q": Fraction(1),
            "e": Fraction(1, 2), "s": Fraction(1, 4), "t": Fraction(1, 8)}
ARTS = {"acc", "ten", "stc", "fer", "tr", "marc"}

PITCH_RE = re.compile(r"^([A-Ga-g])(##|bb|#|b|n)?(-?\d)$")
TOKEN_RE = re.compile(r"^(?P<body>\[[^\]]+\]|[A-Ga-g](?:##|bb|#|b|n)?-?\d|r)"
                      r":(?P<dur>[whqest](?:\.{0,2})(?:3)?)"
                      r"(?P<tie>~)?(?P<arts>(?:/[a-z]+)*)(?P<tie2>~)?$")
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
ACC = {None: 0, "": 0, "n": 0, "#": 1, "##": 2, "b": -1, "bb": -2}


def pitch_to_midi(p: str) -> int:
    m = PITCH_RE.match(p.strip())
    if not m:
        raise ValueError(f"bad pitch '{p}'")
    letter, acc, octv = m.groups()
    return 12 * (int(octv) + 1) + STEP[letter.upper()] + ACC[acc]


def parse_dur(d: str) -> Fraction:
    trip = d.endswith("3")
    if trip:
        d = d[:-1]
    base = DUR_BASE[d[0]]
    dots = d.count(".")
    val = base
    add = base
    for _ in range(dots):
        add /= 2
        val += add
    if trip:
        val = val * Fraction(2, 3)
    return val


@dataclass
class Event:
    kind: str                 # 'note' | 'rest'
    pitches: list[int]        # written MIDI pitches (empty for rests)
    dur: Fraction             # in quarter notes
    tie: bool = False
    arts: list[str] = field(default_factory=list)
    slur_start: bool = False
    slur_end: bool = False
    marks: list[str] = field(default_factory=list)   # dynamics before note


@dataclass
class Bar:
    number: int
    events: list[Event]
    full_rest: bool = False
    same_as_1: bool = False
    trailing_marks: list[str] = field(default_factory=list)


def parse_bar(text: str, number: int) -> Bar:
    toks = text.split()
    if toks == ["R"] or (toks and toks[-1] == "R" and all(t.startswith("!") for t in toks[:-1])):
        return Bar(number, [Event("rest", [], BEATS_PER_BAR, marks=[t[1:] for t in toks[:-1]])], full_rest=True)
    if toks == ["="]:
        return Bar(number, [], same_as_1=True)
    events: list[Event] = []
    pending_marks: list[str] = []
    pending_slur = False
    for t in toks:
        if t.startswith("!"):
            pending_marks.append(t[1:])
            continue
        if t == "(":
            pending_slur = True
            continue
        if t == ")":
            if not events:
                raise ValueError(f"bar {number}: ')' before any note")
            events[-1].slur_end = True
            continue
        if t == "R":
            events.append(Event("rest", [], BEATS_PER_BAR))
            continue
        m = TOKEN_RE.match(t)
        if not m:
            raise ValueError(f"bar {number}: cannot parse token '{t}'")
        body, dur = m.group("body"), parse_dur(m.group("dur"))
        arts = [a for a in m.group("arts").split("/") if a]
        for a in arts:
            if a not in ARTS:
                raise ValueError(f"bar {number}: unknown articulation '{a}' in '{t}'")
        if body == "r":
            ev = Event("rest", [], dur, marks=pending_marks)
        else:
            if body.startswith("["):
                pitches = [pitch_to_midi(p) for p in body[1:-1].split(",") if p.strip()]
            else:
                pitches = [pitch_to_midi(body)]
            ev = Event("note", pitches, dur, tie=bool(m.group("tie") or m.group("tie2")), arts=arts,
                       slur_start=pending_slur, marks=pending_marks)
            pending_slur = False
        pending_marks = []
        events.append(ev)
    b = Bar(number, events)
    b.trailing_marks = pending_marks
    return b


def parse_file(path: Path) -> dict[str, dict[int, Bar]]:
    """returns {'fl.1': {bar: Bar}, ...}"""
    parts: dict[str, dict[int, Bar]] = {}
    cur = None
    for ln, raw in enumerate(path.read_text().splitlines(), 1):
        # comments: a line starting with '#', or ' # ...' after whitespace
        # (a bare '#' right after a note letter is a sharp, e.g. C#5)
        if raw.lstrip().startswith("#"):
            continue
        line = re.split(r"\s#(?:\s|$)", raw, maxsplit=1)[0].strip()
        if not line:
            continue
        if line.startswith("@"):
            cur = line[1:].strip()
            staff = cur.split(".")[0]
            if staff not in STAVES:
                raise ValueError(f"{path.name}:{ln}: unknown staff '{staff}'")
            parts.setdefault(cur, {})
            continue
        m = re.match(r"^(\d+)\s*:\s*(.*)$", line)
        if not m:
            raise ValueError(f"{path.name}:{ln}: expected '<bar>: tokens', got '{line}'")
        if cur is None:
            raise ValueError(f"{path.name}:{ln}: bar before any @staff line")
        num = int(m.group(1))
        try:
            parts[cur][num] = parse_bar(m.group(2), num)
        except ValueError as e:
            raise ValueError(f"{path.name}:{ln}: {e}") from None
    return parts


def validate(paths: list[Path]) -> int:
    errors = 0
    for p in paths:
        try:
            parts = parse_file(p)
        except ValueError as e:
            print(f"PARSE ERROR {e}")
            errors += 1
            continue
        bars_seen = set()
        for pid, bars in parts.items():
            for num, bar in sorted(bars.items()):
                bars_seen.add(num)
                if bar.same_as_1 or bar.full_rest:
                    continue
                total = sum((e.dur for e in bar.events), Fraction(0))
                if total != BEATS_PER_BAR:
                    errors += 1
                    print(f"{p.name}: {pid} bar {num}: duration {float(total):g} beats (expected 3)")
        missing = []
        for staff in STAVES:
            if f"{staff}.1" not in parts:
                missing.append(f"{staff}.1")
                continue
            have = set(parts[f"{staff}.1"].keys())
            if bars_seen - have:
                missing.append(f"{staff}.1 bars {sorted(bars_seen - have)}")
        for m in missing:
            print(f"{p.name}: missing {m}")
            errors += 1
        print(f"{p.name}: {len(parts)} voices, bars {min(bars_seen) if bars_seen else '-'}-"
              f"{max(bars_seen) if bars_seen else '-'}, {errors} problem(s) so far")
    return errors


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] != "validate":
        print(__doc__)
        sys.exit(2)
    sys.exit(1 if validate([Path(a) for a in sys.argv[2:]]) else 0)
