#!/usr/bin/env python3
"""
analyze_score.py -- musical analysis of the transcribed score (concert pitch):
structure, harmony (beat-wise chord labelling -> Roman numerals in D major),
melody, tempo/dynamics, and the role of every part (range, activity,
doubling of the vocal melody, register function).
Writes analysis/score_analysis.md and .json
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from build_midi import N_BARS, BAR_BEATS, DYN_DB, STAFF, TEMPO_ANCHORS, bpm_at, load_score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis"
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "G#", "A", "Bb", "B"]
TONIC = 2  # D
ROMAN = {0: "I", 2: "ii", 4: "iii", 5: "IV", 7: "V", 9: "vi", 11: "vii"}
TEMPLATES = {"": [0, 4, 7], "m": [0, 3, 7], "7": [0, 4, 7, 10], "m7": [0, 3, 7, 10],
             "maj7": [0, 4, 7, 11], "dim": [0, 3, 6], "dim7": [0, 3, 6, 9], "ø7": [0, 3, 6, 10],
             "aug": [0, 4, 8], "sus4": [0, 5, 7]}
SECTIONS = [("Intro (orchestra)", 1, 3), ("Verse 1 'And did those feet'", 4, 19),
            ("Interlude (orchestra)", 20, 21), ("Verse 2 'Bring me my bow'", 22, 40),
            ("Final chord (fermata)", 41, 41)]


def pitch_name(m):
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def chord_label(weights: np.ndarray, bass_pc: int | None):
    best = None
    for root in range(12):
        for q, iv in TEMPLATES.items():
            tpl = np.zeros(12)
            for i in iv:
                tpl[(root + i) % 12] = 1
            score = (weights * tpl).sum() - 0.6 * (weights * (1 - tpl)).sum() - 0.12 * len(iv)
            if bass_pc is not None and bass_pc == root:
                score += 0.35 * weights.max()
            if best is None or score > best[0]:
                best = (score, root, q)
    _, root, q = best
    deg = (root - TONIC) % 12
    if deg in ROMAN:
        rn = ROMAN[deg]
        if q in ("", "7", "maj7", "aug", "sus4"):
            rn = rn.upper()
        else:
            rn = rn.lower()
    else:
        rn = {1: "bII", 3: "bIII", 6: "#iv", 8: "bVI", 10: "bVII"}[deg]
    suffix = {"": "", "m": "", "7": "7", "m7": "7", "maj7": "M7", "dim": "°", "dim7": "°7",
              "ø7": "ø7", "aug": "+", "sus4": "sus4"}[q]
    inv = ""
    if bass_pc is not None and bass_pc != root:
        iv = (bass_pc - root) % 12
        inv = {3: "6", 4: "6", 7: "64", 10: "42", 6: "64", 9: "42"}.get(iv, f"/{NAMES[bass_pc]}")
    return f"{NAMES[root]}{q}", rn + suffix + (inv if not inv.startswith("/") else ""), \
        inv if inv.startswith("/") else ""


def main():
    voices = load_score()
    total = N_BARS * BAR_BEATS
    res = 4  # quarter-beat grid
    grid_n = total * res
    roll = defaultdict(lambda: np.zeros((grid_n, 128)))
    for vid, vd in voices.items():
        st = vid.split(".")[0]
        for n in vd.notes:
            a, b = int(round(n.start * res)), int(round((n.start + n.dur) * res))
            for p in n.pitches:
                if 0 <= p < 128:
                    roll[st][a:b, p] = 1
    staves = [s for s in STAFF if s in roll]
    allroll = sum(roll[s] for s in staves if s != "timp")
    # ---- harmony per beat
    harmony = []
    for beat in range(total):
        seg = allroll[beat * res:(beat + 1) * res]
        w = np.zeros(12)
        for p in range(128):
            w[p % 12] += seg[:, p].sum()
        if w.sum() == 0:
            harmony.append(None)
            continue
        low = [p for p in range(128) if seg[:, p].sum() > 0]
        bass_pc = min(low) % 12 if low else None
        w = w / w.max()
        name, rn, slash = chord_label(w, bass_pc)
        harmony.append(dict(beat=beat, bar=beat // BAR_BEATS + 1, chord=name, roman=rn,
                            bass=NAMES[bass_pc] if bass_pc is not None else None))
    # ---- melody (voice part)
    mel = sorted(voices["vox.1"].notes, key=lambda n: n.start) if "vox.1" in voices else []
    mp = [n.pitches[0] for n in mel]
    iv = Counter(abs(b - a) for a, b in zip(mp, mp[1:]))
    # ---- part roles
    roles = {}
    vox_roll = roll["vox"] if "vox" in roll else np.zeros((grid_n, 128))
    vox_pc = np.zeros((grid_n, 12))
    for p in range(128):
        vox_pc[:, p % 12] += vox_roll[:, p]
    vox_on = vox_pc.sum(1) > 0
    for st in staves:
        r = roll[st]
        on = r.sum(1) > 0
        ps = np.where(r.sum(0) > 0)[0]
        if len(ps) == 0:
            continue
        pc = np.zeros((grid_n, 12))
        for p in ps:
            pc[:, p % 12] += r[:, p]
        both = on & vox_on
        dbl = float((((pc > 0) & (vox_pc > 0)).any(1) & both).sum() / max(1, vox_on.sum()))
        mean_p = float((r.sum(0) * np.arange(128)).sum() / r.sum())
        lowest_share = 0.0
        if st not in ("timp",):
            lows = 0
            for t in np.where(on)[0]:
                sounding_low = min(np.where(allroll[t] > 0)[0])
                if r[t, sounding_low] > 0:
                    lows += 1
            lowest_share = lows / max(1, on.sum())
        if st == "vox":
            role = "melody (unison voices)"
        elif st == "timp":
            role = "tonic/dominant pedal, rolls on climaxes"
        elif lowest_share > 0.5:
            role = "bass line"
        elif dbl > 0.55 and mean_p > 64:
            role = "melody doubling / descant"
        elif dbl > 0.35:
            role = "partial melody doubling + harmony"
        else:
            role = "inner harmony / counter-line / colour"
        roles[st] = dict(name=STAFF[st]["name"], range=f"{pitch_name(ps.min())}-{pitch_name(ps.max())}",
                         activity_pct=round(100 * on.mean(), 1),
                         melody_pc_doubling_pct=round(100 * dbl, 1),
                         lowest_voice_pct=round(100 * lowest_share, 1),
                         mean_pitch=pitch_name(int(round(mean_p))), role=role)
    # ---- dynamics summary per section
    dyn = {}
    for name, b0, b1 in SECTIONS:
        marks = Counter()
        for vd in voices.values():
            for b, m in vd.marks:
                if (b0 - 1) * 3 <= b < b1 * 3 and m in DYN_DB:
                    marks[m] += 1
        dyn[name] = dict(marks.most_common(4))
    # ---- write
    OUT.mkdir(exist_ok=True)
    data = dict(sections=SECTIONS, harmony=harmony, roles=roles, dynamics=dyn,
                melody=dict(range=f"{pitch_name(min(mp))}-{pitch_name(max(mp))}" if mp else None,
                            notes=len(mp), interval_histogram=dict(sorted(iv.items()))),
                tempo_anchors=TEMPO_ANCHORS)
    (OUT / "score_analysis.json").write_text(json.dumps(data, indent=1))
    L = ["# Jerusalem (Parry, own orchestration 1918/22) - score analysis", "",
         "Source: J. Curwen full score (IMSLP #153807), transcribed to text, concert pitch. "
         "Key D major, 3/4, 41 bars, 'Slow but with animation'.", "",
         "## Structure", "", "| Section | Bars | Main dynamics |", "|---|---|---|"]
    for name, b0, b1 in SECTIONS:
        L.append(f"| {name} | {b0}-{b1} | {', '.join(dyn[name])} |")
    L += ["", "## Harmony (beat-wise, automatic labelling; Roman numerals in D major)", "",
          "| Bar | beat 1 | beat 2 | beat 3 |", "|---|---|---|---|"]
    for bar in range(1, N_BARS + 1):
        cells = []
        for k in range(3):
            h = harmony[(bar - 1) * 3 + k]
            cells.append("-" if h is None else f"{h['chord']} ({h['roman']})")
        L.append(f"| {bar} | " + " | ".join(cells) + " |")
    if mp:
        L += ["", "## Melody (voice part)", "",
              f"- range {data['melody']['range']}, {len(mp)} notes",
              "- interval histogram (semitones: count): " +
              ", ".join(f"{k}: {v}" for k, v in sorted(iv.items()))]
    L += ["", "## Tempo map (bar, beat, BPM anchors)", "",
          ", ".join(f"{b}.{bb}: {t}" for b, bb, t in TEMPO_ANCHORS), "",
          "## Part roles", "",
          "| Part | Range | Active % | Doubles melody (pitch-class) % | Lowest voice % | Role |",
          "|---|---|---|---|---|---|"]
    for st, r in roles.items():
        L.append(f"| {r['name']} | {r['range']} | {r['activity_pct']} | {r['melody_pc_doubling_pct']} | "
                 f"{r['lowest_voice_pct']} | {r['role']} |")
    (OUT / "score_analysis.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:12]))
    for st, r in roles.items():
        print(f"  {st:5s} {r['range']:9s} act {r['activity_pct']:5.1f}%  dbl {r['melody_pc_doubling_pct']:5.1f}%  low {r['lowest_voice_pct']:5.1f}%  {r['role']}")


if __name__ == "__main__":
    main()
