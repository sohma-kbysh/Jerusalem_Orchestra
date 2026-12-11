#!/usr/bin/env python3
"""
arrange.py -- arrangements over the mockup: the mockup's parts as they are, with extra
instruments written from the source's own harmony and melody.  One set of parts per style:

  orchestra   horns on the chords, flute and then trumpets on the tune, trombones on the
              roots, timpani, a glockenspiel over the last melody (SSO Discover; VSCO 2 CE)
  wagakki     koto arpeggios, shakuhachi on the tune, shamisen off-beats, taiko
              (GeneralUser GS through FluidSynth)
  band        distorted guitar power chords, a warm pad, a saw lead on the tune
              (GeneralUser GS; synth.py)

What the parts are drawn from (the first time round; the other two repeat it):
  chords   one per half bar: the triad (major / minor / diminished) that best covers the
           duration-weighted pitch classes of every channel, its root favoured when it is in
           the bass (channel 3)
  tune     channel 4 where it plays one note at a time (the melody an octave under the
           right hand), else the right hand's top note where it moves in 8ths or slower
  roles    per bar, from the texture: "tune" (the melody, 8ths or slower), "runs" (the
           tune in 16ths), "arp" (the piano's 16th-note figures, no tune), "hold"

Writes midi/jobs/arr_<style>_<part>.mid and midi/arr_<style>.json (render.py renders them
with the mockup's jobs; mix.py --arr <style> mixes them in).  Run after build.py, which
clears midi/jobs/.

    python arrange.py
"""
from __future__ import annotations

import json
from collections import defaultdict
from itertools import combinations

import mido
import numpy as np

from _paths import ROOT  # also puts dtm/ on sys.path

import build
from build import MIDI, SF2, TEMPO_BPM

BEAT = 60.0 / TEMPO_BPM
VSCO = "libraries/VSCO2CE"

# where each section's energy is: the first melody light, the second fuller, the last (B') full
TUNE_1, TUNE_2, TUNE_3 = range(12, 27), range(36, 51), range(85, 116)
ARP_1, ARP_2, ARP_3 = range(5, 12), range(27, 36), range(68, 85)
C_PART = range(51, 68)
INTRO = range(2, 5)
SECTION_STARTS = (5, 12, 27, 36, 51, 60, 68, 85)

# per style: part -> engine settings, its stem's mix settings (target: active LUFS of the stem,
# as mix.py measures it; the piano's right hand is -18; hall: MAIR loudspeakers, its place)
STYLES = {
    "orchestra": {
        "horns":     dict(engine="sso", preset="sso_horns_a2", prog=60),
        "flute":     dict(engine="sso", preset="sso_flute", prog=73),
        "trumpets":  dict(engine="sso", preset="sso_trumpets_a2", prog=56),
        "trombones": dict(engine="sso", preset="sso_tenor_trombones_a2", prog=57),
        "timpani":   dict(engine="sfizz", sfz=f"{VSCO}/Timpani.sfz", prog=47),
        "glock":     dict(engine="sfizz", sfz=f"{VSCO}/Glockenspiel.sfz", prog=9),
    },
    "wagakki": {
        "koto":       dict(engine="sf2", bank=0, prog=107),
        "shakuhachi": dict(engine="sf2", bank=0, prog=77),
        "shamisen":   dict(engine="sf2", bank=0, prog=106),
        "taiko":      dict(engine="sf2", bank=0, prog=116),
    },
    "band": {
        "guitar": dict(engine="sf2", bank=0, prog=30),
        "pad":    dict(engine="sf2", bank=0, prog=89),
        "synlead": dict(engine="synth", prog=81, wave="saw", voices=3, detune_cents=12.0, octave_db=-8.0,
                        cutoff=5000.0, attack=0.008, decay=0.3, sustain=0.8, release=0.2, vib_cents=10.0,
                        vib_delay=0.25),
    },
}
STEMS = {
    "orchestra": {
        # SSO's samples carry their own hall: smaller sends
        "horns":     dict(target=-25.0, pan=-0.35, side=0.6, hpf=60, eq=[], verb=-10.0, hall=(10, 8)),
        "flute":     dict(target=-25.0, pan=0.15, side=0.4, hpf=200, eq=[], verb=-10.0, hall=(11,)),
        "trumpets":  dict(target=-23.0, pan=0.30, side=0.4, hpf=150, eq=[], verb=-10.0, hall=(9, 13)),
        "trombones": dict(target=-27.0, pan=0.45, side=0.4, hpf=50, eq=[], verb=-10.0, hall=(13,)),
        "timpani":   dict(target=-26.0, pan=-0.15, side=0.5, hpf=40, eq=[], verb=-6.0, hall=(8,)),
        "glock":     dict(target=-29.0, pan=0.25, side=0.5, hpf=400, eq=[], verb=-6.0, hall=(11,)),
    },
    "wagakki": {
        "koto":       dict(target=-25.0, pan=-0.35, side=0.6, hpf=120, eq=[], verb=-6.0, hall=(4,)),
        "shakuhachi": dict(target=-23.0, pan=0.25, side=0.4, hpf=200, eq=[], verb=-4.0, hall=(5,)),
        "shamisen":   dict(target=-27.0, pan=0.40, side=0.4, hpf=120, eq=[], verb=-8.0, hall=(6,)),
        "taiko":      dict(target=-25.0, pan=0.0, side=0.5, hpf=40, eq=[], verb=-6.0, hall=(11, 12)),
    },
    "band": {
        "guitar":  dict(target=-23.0, pan=-0.30, side=0.6, hpf=80, eq=[], verb=-12.0, hall=(4, 6)),
        "pad":     dict(target=-27.0, pan=0.0, side=1.0, hpf=150, eq=[], verb=-6.0, hall=(3, 5)),
        "synlead": dict(target=-24.0, pan=0.20, side=0.8, hpf=150, eq=[], verb=-4.0, hall=(1,)),
    },
}

TRIADS = {"": (0, 4, 7), "m": (0, 3, 7), "dim": (0, 3, 6)}
NOTE = "C C# D D# E F F# G G# A A# B".split()


# ----------------------------------------------------------------------------------------
# the source, the first time round
# ----------------------------------------------------------------------------------------
class Score:
    def __init__(self):
        notes, cc11, bars, passes, fade = build.read_source()
        self.bars, self.passes, self.fade = bars, passes, fade
        self.period = passes[1] - passes[0]
        p0, p1 = passes[0], passes[1]
        self.notes = {ch: [n for n in ns if p0 - 1.0 <= n[0] < p1 - 1e-6] for ch, ns in notes.items()}
        self.notes[3] = build.fix_bass(self.notes.get(3, []))

    def bar_span(self, b: int) -> tuple[float, float]:
        return self.bars[b - 1], self.bars[b]

    def beats(self, b: int) -> int:
        return int(round((self.bars[b] - self.bars[b - 1]) / BEAT))

    def halves(self):
        """(bar, start s, end s) per half bar (two beats); bar 83 (2/4) is one"""
        for b in range(2, 117):
            t0, t1 = self.bar_span(b)
            if self.beats(b) == 4:
                yield b, t0, t0 + 2 * BEAT
                yield b, t0 + 2 * BEAT, t1
            else:
                yield b, t0, t1


def chord_of(sc: Score, t0: float, t1: float) -> tuple[int, str, int]:
    """-> (root pc, quality, bass pc) of the half bar"""
    w = np.zeros(12)
    for ch in (0, 1, 2, 3, 4, 5):
        for on, off, p, v in sc.notes.get(ch, []):
            o = min(off, t1) - max(on, t0)
            if o > 0:
                w[p % 12] += o * (v / 127) * (1.5 if ch == 3 else 1.0)
    bass = [n for n in sc.notes.get(3, []) if n[0] < t1 and n[1] > t0]
    bass_pc = min(bass, key=lambda n: (max(n[0], t0), n[2]))[2] % 12 if bass else int(np.argmax(w))
    total = w.sum() + 1e-9
    best = None
    for root in range(12):
        for q, iv in TRIADS.items():
            tones = {(root + i) % 12 for i in iv}
            s = sum(w[pc] for pc in tones) - 0.6 * sum(w[pc] for pc in range(12) if pc not in tones)
            s += 0.35 * total if root == bass_pc else (0.1 * total if bass_pc in tones else 0.0)
            s -= 0.15 * total if q == "dim" else 0.0
            if best is None or s > best[0]:
                best = (s, root, q)
    return best[1], best[2], bass_pc


def tune_of(sc: Score, b: int) -> list[tuple]:
    """the melody notes that start in bar b"""
    t0, t1 = sc.bar_span(b)
    inbar = lambda ns: sorted(n for n in ns if t0 - 1e-4 <= n[0] < t1 - 1e-4)
    c4 = inbar(sc.notes.get(4, []))
    ons = defaultdict(list)
    for n in c4:
        ons[round(n[0], 3)].append(n)
    if c4 and all(len(g) == 1 for g in ons.values()):
        return c4
    c0 = inbar(sc.notes.get(0, []))
    if c0 and not c4 and np.median([n[1] - n[0] for n in c0]) >= 0.7 * BEAT:
        top = defaultdict(list)
        for n in c0:
            top[round(n[0], 3)].append(n)
        return [max(g, key=lambda n: n[2]) for _, g in sorted(top.items())]
    return []


def analyse(sc: Score):
    chords = [(b, t0, t1, *chord_of(sc, t0, t1)) for b, t0, t1 in sc.halves()]
    tune, role = {}, {}
    for b in range(2, 117):
        tune[b] = tune_of(sc, b)
        lens = [n[1] - n[0] for n in tune[b]]
        c0 = [n[1] - n[0] for n in sc.notes.get(0, []) if sc.bar_span(b)[0] <= n[0] < sc.bar_span(b)[1]]
        if tune[b] and np.median(lens) >= 0.45 * BEAT:
            role[b] = "tune"
        elif tune[b]:
            role[b] = "runs"
        elif c0 and np.median(c0) <= 0.3 * BEAT:
            role[b] = "arp"
        else:
            role[b] = "hold"
    return chords, tune, role


# ----------------------------------------------------------------------------------------
# writing parts (the first time round; repeated over the form at the end)
# ----------------------------------------------------------------------------------------
def tones_in(root: int, q: str, lo: int, hi: int) -> list[int]:
    pcs = {(root + i) % 12 for i in TRIADS[q]}
    return [p for p in range(lo, hi + 1) if p % 12 in pcs]


def voicings(root: int, q: str, n: int, lo: int, hi: int):
    third = (root + TRIADS[q][1]) % 12
    for v in combinations(tones_in(root, q, lo, hi), n):
        pcs = [p % 12 for p in v]
        if root not in pcs or third not in pcs:
            continue
        if min(np.diff(v)) < 3 or v[-1] - v[0] > 15:
            continue
        yield v


def voice_lead(chords, bars, n: int, lo: int, hi: int) -> list[tuple[float, float, tuple]]:
    """block chords for the half bars in `bars`, each voicing the closest to the last;
    equal neighbours are tied"""
    out, last = [], None
    for b, t0, t1, root, q, _ in chords:
        if b not in bars:
            continue
        cands = list(voicings(root, q, n, lo, hi)) or [tuple(tones_in(root, q, lo, hi)[:n])]
        mid = (lo + hi) / 2
        cost = (lambda v: sum(abs(a - c) for a, c in zip(v, last))) if last else (lambda v: abs(np.mean(v) - mid))
        v = min(cands, key=cost)
        if out and out[-1][2] == v and abs(out[-1][1] - t0) < 1e-3:
            out[-1] = (out[-1][0], t1, v)
        else:
            out.append((t0, t1, v))
        last = v
    return out


def block(chords_v, vel: int, gap: float = 0.03) -> list:
    return [(t0, t1 - gap, p, vel) for t0, t1, v in chords_v for p in v]


def root_in(root: int, lo: int) -> int:
    return lo + (root - lo) % 12


def fit(p: int, lo: int, hi: int) -> int:
    while p < lo:
        p += 12
    while p > hi:
        p -= 12
    return p


def legato(notes, max_gap: float = 0.12) -> list:
    """each note held to the next one's onset (minus 20 ms) when the gap is short"""
    notes = sorted(notes)
    out = []
    for i, (on, off, p, v) in enumerate(notes):
        if i + 1 < len(notes) and 0 <= notes[i + 1][0] - off < max_gap:
            off = notes[i + 1][0] - 0.02
        out.append((on, off, p, v))
    return out


def tune_notes(tune, bars, shift: int, lo: int, hi: int, vel: int, min_len: float = 0.0) -> list:
    out = []
    for b in bars:
        for on, off, p, v in tune.get(b, []):
            if off - on >= min_len:
                out.append((on, off, fit(p + shift, lo, hi), vel))
    return out


def declash(sc, notes, max_share: float = 0.2) -> list:
    """drop the notes that would make a minor 2nd / major 7th with the source's notes (its
    passing notes and 7ths, outside the triads) for more than max_share of their length"""
    src = sorted(n for ch in (0, 1, 2, 3, 4, 5) for n in sc.notes.get(ch, []))
    starts = np.array([n[0] for n in src])
    longest = max(n[1] - n[0] for n in src)
    out = []
    for on, off, p, v in notes:
        lo, hi = np.searchsorted(starts, on - longest), np.searchsorted(starts, off)
        bad = sum(max(0.0, min(off, e) - max(on, s)) for s, e, q, _ in src[lo:hi] if abs(p - q) % 12 in (1, 11))
        if bad <= max_share * (off - on):
            out.append((on, off, p, v))
    return out


def on_chord(chords, notes) -> list:
    """the notes that are tones of the half bar's chord at their onset"""
    out = []
    for n in notes:
        c = next((c for c in chords if c[1] - 1e-4 <= n[0] < c[2] - 1e-4), None)
        if c and n[2] % 12 in {(c[3] + i) % 12 for i in TRIADS[c[4]]}:
            out.append(n)
    return out


def write_orchestra(sc, chords, tune, role):
    all_bars = set(range(2, 117))
    horn_bars = all_bars - set(TUNE_1)
    horns = []
    for bars, vel in ((set(INTRO), 100), (set(ARP_1) | set(ARP_2), 85), (set(TUNE_2), 80), (set(C_PART), 88),
                      (set(ARP_3), 90), (set(TUNE_3) | {116}, 105)):
        horns += block(voice_lead(chords, bars & horn_bars, 3, 53, 74), vel)
    flute = tune_notes(tune, [b for b in list(TUNE_1) + list(TUNE_2) + list(C_PART) if role[b] == "tune"],
                       12, 72, 91, 95)
    trumpets = tune_notes(tune, [b for b in TUNE_3 if role[b] == "tune"], 0, 62, 82, 105)
    trombones = []
    for b, t0, t1, root, q, bass in chords:
        if b in ARP_3 or b in TUNE_3 or b == 116:
            r = root_in(root, 43)
            trombones += [(t0, t1 - 0.03, r, 95), (t0, t1 - 0.03, r + 7, 90)]
    timpani = []
    tim_bars = set(ARP_1) | set(ARP_2) | set(ARP_3) | set(TUNE_3)
    prev = None
    for b, t0, t1, root, q, bass in chords:
        if b not in tim_bars:
            prev = None
            continue
        r = root_in(root, 40)
        first = abs(t0 - sc.bar_span(b)[0]) < 1e-3
        if first or (root, q) != prev:
            timpani.append((t0, t0 + 0.5 * BEAT, r, 120 if (first and b in SECTION_STARTS) else 95))
        prev = (root, q)
    for b in (11, 35, 84):                       # a pickup into the next section: four 16ths
        t1 = sc.bar_span(b)[1]
        r = root_in(next(c[3] for c in chords if c[0] == b + 1), 40)
        timpani += [(t1 - (4 - k) * BEAT / 4, t1 - (3.5 - k) * BEAT / 4, r, 80 + 10 * k) for k in range(4)]
    glock = tune_notes(tune, [b for b in list(TUNE_2) + list(TUNE_3) if role[b] == "tune"], 12, 72, 96, 85,
                       min_len=0.45 * BEAT)
    glock = on_chord(chords, glock)
    return dict(horns=declash(sc, horns), flute=legato(flute), trumpets=legato(trumpets),
                trombones=declash(sc, trombones), timpani=timpani, glock=declash(sc, glock))


def arp_pattern(chords, bars, lo: int, hi: int, vel: int, step: float) -> list:
    """an up-and-down broken chord in `step` notes over each half bar"""
    out = []
    for b, t0, t1, root, q, _ in chords:
        if b not in bars:
            continue
        ts = tones_in(root, q, lo, hi)
        r0 = next(i for i, p in enumerate(ts) if p % 12 == root)
        seq = ts[r0:r0 + 5] if len(ts) >= r0 + 5 else ts[-5:]
        pat = seq + seq[-2:0:-1]
        n = int(round((t1 - t0) / step))
        for k in range(n):
            out.append((t0 + k * step, t0 + (k + 1) * step + 0.15, pat[k % len(pat)], vel - (0 if k % 2 == 0 else 10)))
    return out


def write_wagakki(sc, chords, tune, role):
    koto = (arp_pattern(chords, set(ARP_1) | set(ARP_2) | set(ARP_3) | set(INTRO), 60, 84, 92, BEAT / 2)
            + arp_pattern(chords, set(TUNE_3), 60, 84, 72, BEAT / 2))
    shaku = tune_notes(tune, [b for b in list(TUNE_1) + list(TUNE_2) + list(C_PART) + list(TUNE_3)
                              if role[b] == "tune"], 0, 62, 88, 100)
    shamisen = []
    for b, t0, t1, root, q, _ in chords:
        if b in TUNE_1 or b in TUNE_2 or b in TUNE_3:
            r = root_in(root, 52)
            for k in range(int(round((t1 - t0) / BEAT))):
                t = t0 + (k + 0.5) * BEAT
                shamisen += [(t, t + 0.3 * BEAT, r, 92), (t, t + 0.3 * BEAT, r + 7, 85)]
    taiko = []
    drum_bars = set(ARP_1) | set(ARP_2) | set(ARP_3) | set(TUNE_2) | set(TUNE_3) | set(C_PART)
    for b in sorted(drum_bars):
        t0, t1 = sc.bar_span(b)
        nb = sc.beats(b)
        for k in range(0, nb, 2):
            vel = 127 if (k == 0 and b in SECTION_STARTS) else (108 if k == 0 else 92)
            taiko.append((t0 + k * BEAT, t0 + (k + 1) * BEAT, 45, vel))
        if b + 1 in SECTION_STARTS or b == 115:     # "doko doko" into the next section
            taiko += [(t0 + (2 + k / 2) * BEAT, t0 + (2.4 + k / 2) * BEAT, 45 if k % 2 == 0 else 48, 85 + 5 * k)
                      for k in range(4)]
    return dict(koto=declash(sc, koto), shakuhachi=legato(shaku), shamisen=declash(sc, shamisen), taiko=taiko)


def write_band(sc, chords, tune, role):
    guitar = []
    drive = set(ARP_1) | set(ARP_2) | set(ARP_3) | set(TUNE_2) | set(TUNE_3)
    for b, t0, t1, root, q, _ in chords:
        r = root_in(root, 40)
        pw = (r, r + 7, r + 12)
        if b in drive:
            for k in range(int(round((t1 - t0) / (BEAT / 2)))):
                t = t0 + k * BEAT / 2
                guitar += [(t, t + 0.42 * BEAT, p, 100 if k % 2 == 0 else 84) for p in pw]
        else:
            guitar += [(t0, t1 - 0.05, p, 92) for p in pw]
    pad = block(voice_lead(chords, set(range(2, 117)), 4, 60, 79), 82)
    lead = tune_notes(tune, [b for b in list(TUNE_2) + list(TUNE_3) if role[b] == "tune"], 12, 67, 91, 110)
    return dict(guitar=declash(sc, guitar), pad=declash(sc, pad), synlead=legato(lead))


WRITERS = {"orchestra": write_orchestra, "wagakki": write_wagakki, "band": write_band}


# ----------------------------------------------------------------------------------------
def over_form(sc: Score, notes: list) -> list:
    """the first time round's notes repeated as the form repeats, cut at the fade's end"""
    out = []
    for k in range(3):
        out += [(on + k * sc.period, off + k * sc.period, p, v) for on, off, p, v in notes
                if on + k * sc.period < sc.fade[1]]
    return sorted(out)


def main():
    sc = Score()
    chords, tune, role = analyse(sc)
    roles = defaultdict(list)
    for b, r in role.items():
        roles[r].append(b)
    print("chords (first 16 half bars):", " ".join(f"{b}:{NOTE[r]}{q}" for b, _, _, r, q, _ in chords[:16]))
    for r, bs in roles.items():
        print(f"  {r:5s} {len(bs):3d} bars: {bs[0]}..{bs[-1]}")
    for style, parts in STYLES.items():
        written = WRITERS[style](sc, chords, tune, role)
        jobs = []
        for part, spec in parts.items():
            notes = build.fix_overlaps(over_form(sc, written[part]))
            name = f"arr_{style}_{part}"
            ev = [(0.0, mido.Message("control_change", control=7, value=127)),
                  (0.0, mido.Message("control_change", control=11, value=127))]
            if spec["engine"] == "sf2":
                ev = [(0.0, mido.Message("control_change", control=0, value=spec["bank"])),
                      (0.0, mido.Message("control_change", control=32, value=0)),
                      (0.0, mido.Message("program_change", program=spec["prog"]))] + ev
            if spec["engine"] == "sso":
                ev = build.sso_level_events(spec["preset"], notes)
            ev += build.note_events(notes)
            build.write_job(MIDI / "jobs" / f"{name}.mid", name, ev)
            job = dict(name=name, engine=spec["engine"], midi=f"midi/jobs/{name}.mid",
                       end=round(max(n[1] for n in notes), 3), notes=len(notes), stem=part)
            if spec["engine"] == "sf2":
                job["sf2"] = SF2
            for k in ("sfz", "bank", "prog", "preset") + build.SYNTH_KEYS:
                if k in spec:
                    job[k] = spec[k]
            jobs.append(job)
            ps = [n[2] for n in notes]
            print(f"  {style:9s} {part:10s} {spec['engine']:5s} {len(notes):5d} notes, "
                  f"{NOTE[min(ps) % 12]}{min(ps) // 12 - 1}-{NOTE[max(ps) % 12]}{max(ps) // 12 - 1}")
        (MIDI / f"arr_{style}.json").write_text(json.dumps(dict(style=style, jobs=jobs), indent=1))


if __name__ == "__main__":
    main()
