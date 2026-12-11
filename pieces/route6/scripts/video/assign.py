#!/usr/bin/env python3
"""
assign.py -- give every note of the editor union (scripts/video/union.py) to
the Studio One tracks whose arrangement lanes (scripts/video/lanes.py ->
cache/lane_segments.json) show a line at that time.

What the lanes tell (measured, see lanes.py):
  * timing: exact -- every line starts / stops on the 16th grid; a line stops
    at a rest, and a new segment starts where the height jumps
  * height: only a coarse register.  Studio One maps the part's pitch range
    onto ~3 logical pixels of the 9 px lane, so a lane shows 2-4 height
    levels; notes of different pitch often share a level, and consecutive
    notes on one level join into one line (their boundary is invisible)

Model, per lane:
  * the lane's segments (lines of one level) are tiled by notes: a path of
    union notes, each starting where the previous ends, from the segment's
    start to its end.  Where no union note fits, a 'hidden' tile takes the
    pitch of a longer union note that covers the gap (the lane's note is
    drawn under it in the editor), else an 'unknown' tile (no pitch found)
  * the cost of a tile: one per note (prefer long notes), register (each
    level holds a pitch band; the bands are re-estimated each round and kept
    in order: a higher line = higher pitches), distance from the lane's
    usual register, voice leading from the previous note of the lane, and a
    small charge for taking a note other lanes already explain (spreads chord
    tones over lanes that share a rhythm) / bonus for an unexplained one
  * lanes are solved one after another, several rounds, until the
    assignment settles
Then a union note still unexplained becomes a chord tone (second voice, low
confidence) of a lane that has the same rhythm: one of the lane's notes or
lines starts and ends with it, or one of its notes starts with it inside a
line.  Other notes stay unassigned -- they may belong to tracks the
arrangement does not show (4-7, 24-25) -- with the lanes whose line covers
them listed as candidates in the report.

Percussion (snare, cymbal, timpani) is treated the same way, with a strong
pull to the lane's own few pitches and no voice leading.  Snare and cymbal
are solved first; a note they take (p 49-52 mostly) costs a melodic lane a
lot, since the drum hits sit on the same keys as C#3-E3.

Writes
  cache/track_notes.json      {track: [{s, d, p, conf, kind, faint}]}   (beats; beat 0 = bar 1)
        kind: 'union' (a union note), 'hidden' (pitch of a covering union
        note, timing from the lane), 'chord' (second voice added at the end)
  cache/track_assign_report.json   per-track statistics, unassigned union
        notes, lane stretches without a note
  midi/video_tracks.mid       one MIDI track per Studio One track, tempo 126
  source/video/debug_lanes/assign_pNN.png   lanes with the assigned notes
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import union  # noqa: E402  (the main session's note union; imported, not edited)

ROOT = HERE.parents[1]
SEGS = ROOT / "cache" / "lane_segments.json"
OUT_JSON = ROOT / "cache" / "track_notes.json"
OUT_REPORT = ROOT / "cache" / "track_assign_report.json"
OUT_MID = ROOT / "midi" / "video_tracks.mid"
DEBUG = ROOT / "source" / "video" / "debug_lanes"
TOP_PITCH = 90
TEMPO = 126
Q = 4                                   # ticks per beat (16ths)

# register prior per track: (centre pitch, spread) -- only a starting point,
# re-estimated from the assignment each round
PRIOR = {
    "clarinet": (66, 9), "oboe": (72, 8), "oboe sub cla": (64, 9), "harp": (60, 14),
    "brass main": (64, 9), "harmo": (62, 10), "brass sub": (57, 9), "wood ens": (66, 10),
    "high ens": (72, 10), "str ens": (60, 12), "str main": (70, 9), "str main 2": (64, 9),
    "flute": (76, 8), "glocken": (76, 9), "trumpet": (67, 8), "brass atk": (62, 10),
    "orch bass": (37, 6), "upright bass": (39, 6), "cymbal": (50, 2.5), "cymbal low": (45, 6),
    "timpani": (45, 5), "snare": (50.5, 1.5), "filt piano": (62, 12),
}
PERC = {"snare", "cymbal", "timpani", "cymbal low"}
DRUMS = {"snare", "cymbal", "cymbal low"}     # unpitched: a note they take is a drum hit, not a melodic note
DRUM_TAKEN = 4.0        # charge for a melodic lane taking a note a drum lane explains
PRIOR_KEEP = 0.4        # share of the prior register kept when it is re-estimated
ROUNDS = 10
UNKNOWN_COST = 2.0      # a stretch of line with no note found (plus 0.4 per 16th)
FREEZE_AFTER = 6        # rounds after which the register model stops moving (lets the claims settle)
LEVEL_GAP = 0.2         # rows: segment heights farther apart than this are different levels


# ---------------------------------------------------------------- data
def load_notes():
    ns = union.load(TOP_PITCH)
    out = []
    for i, n in enumerate(ns):
        a = int(round(n["s"] * Q))
        b = max(a + 1, int(round((n["s"] + n["d"]) * Q)))
        out.append(dict(id=i, a=a, b=b, p=int(n["p"]), faint=bool(n["faint"])))
    return out


def load_lanes():
    d = json.loads(SEGS.read_text())
    lanes = {}
    for name, segs in d["lanes"].items():
        ss = []
        for b0, b1, y, w, wd, multi in segs:
            if b1 - b0 < 0.12:
                continue
            a = int(round(b0 * Q))
            b = int(round(b1 * Q))
            if b <= a:
                b = a + 1
            ss.append(dict(a=a, b=b, y=y, b0=b0, b1=b1, multi=multi))
        ss.sort(key=lambda s: (s["a"], s["y"]))
        # contiguous pieces on one level are one line (a page seam or a
        # short wobble split them)
        merged = []
        for s in ss:
            for m in merged[::-1][:4]:
                if m["b"] == s["a"] and abs(m["y"] - s["y"]) < 0.12:
                    w0, w1 = m["b"] - m["a"], s["b"] - s["a"]
                    m["y"] = (m["y"] * w0 + s["y"] * w1) / (w0 + w1)
                    m["b"], m["b1"] = s["b"], s["b1"]
                    break
            else:
                merged.append(dict(s))
        # levels: cluster the heights
        ys = sorted(set(round(s["y"], 3) for s in merged))
        groups = []
        for y in ys:
            if groups and y - groups[-1][-1] <= LEVEL_GAP:
                groups[-1].append(y)
            else:
                groups.append([y])
        centres = [float(np.mean(g)) for g in groups]
        for s in merged:
            s["lvl"] = int(np.argmin([abs(s["y"] - c) for c in centres]))
        lanes[name] = dict(segs=merged, levels=centres)
    return lanes, d


# ---------------------------------------------------------------- model
class LaneModel:
    def __init__(self, name, n_levels):
        self.name = name
        c, sp = PRIOR.get(name, (60, 12))
        self.centre, self.spread = float(c), float(sp)
        self.perc = name in PERC
        self.bands = None            # list of (lo, hi) per level, or None
        self.n_levels = n_levels

    def cost(self, p, lvl, last, claims_other, hidden=False, drum_taken=False):
        drum = self.name in DRUMS
        c = 0.4 if drum else 1.0         # drum hits are short and many: a note costs less
        if drum_taken and not self.perc:
            c += DRUM_TAKEN
        z = (p - self.centre) / self.spread
        c += 0.35 * z * z if not self.perc else 1.2 * z * z
        if self.bands is not None and self.bands[lvl] is not None:
            lo, hi = self.bands[lvl]
            out = max(0, lo - p, p - hi)
            c += 0.45 * out
        if last is not None and not self.perc:
            c += min(abs(p - last), 14) / 5.0
        if claims_other == 0:
            c -= 0.6
        else:
            c += 0.25 * claims_other
        if hidden:
            c += 2.0 if drum else 1.2
        return c

    def update(self, picks):
        """picks: [(pitch, level, weight)] of this lane's union/hidden tiles"""
        if len(picks) < 3:
            return
        ps = np.array([p for p, _, _ in picks], float)
        ws = np.array([w for _, _, w in picks], float)
        order = np.argsort(ps)
        cw = np.cumsum(ws[order]) / ws.sum()
        med = ps[order][np.searchsorted(cw, 0.5)]
        # move the prior towards the data, keep some of it
        c0, s0 = PRIOR.get(self.name, (60, 12))
        self.centre = PRIOR_KEEP * c0 + (1 - PRIOR_KEEP) * med
        q10, q90 = ps[order][np.searchsorted(cw, 0.1)], ps[order][min(len(ps) - 1, np.searchsorted(cw, 0.9))]
        self.spread = max(3.0 if self.perc else 5.0, 0.5 * s0 + 0.5 * (q90 - q10) / 2.0)
        # bands per level, ordered: level 0 (top line) = highest pitches
        per = defaultdict(list)
        for p, l, w in picks:
            per[l].append((p, w))
        meds = {}
        for l, v in per.items():
            pp = np.array([a for a, _ in v], float)
            ww = np.array([b for _, b in v], float)
            o = np.argsort(pp)
            cw = np.cumsum(ww[o]) / ww.sum()
            meds[l] = (pp[o][np.searchsorted(cw, 0.5)], pp[o][np.searchsorted(cw, 0.15)],
                       pp[o][min(len(pp) - 1, np.searchsorted(cw, 0.85))], ww.sum())
        bands = [None] * self.n_levels
        for l, (m, lo, hi, w) in meds.items():
            if w >= 2:
                bands[l] = [lo - 2, hi + 2]
        # keep the bands in order: a lower line never holds higher pitches
        known = [l for l in range(self.n_levels) if bands[l] is not None]
        for i, j in zip(known, known[1:]):
            if bands[i] is None or bands[j] is None:
                continue
            mi, mj = meds[i][0], meds[j][0]
            if mi < mj:          # data disagree with the order: drop the weaker level's band
                weak = i if meds[i][3] < meds[j][3] else j
                bands[weak] = None
            else:
                cut = (bands[i][0] + bands[j][1]) / 2
                if bands[i][0] < bands[j][1]:
                    bands[i][0] = cut
                    bands[j][1] = cut
        self.bands = bands


def tile_segment(seg, model, notes_by_start, active_at, claims, lane_name, last):
    """min-cost tiling of one lane segment; returns (cost, tiles)
    tiles: (kind, note_id or None, a, b, pitch)"""
    A, B = seg["a"], seg["b"]
    INF = 1e18
    # dp over positions; state carries the last pitch for voice leading
    best = {A: {last: (0.0, None)}}
    for t in range(A, B):
        if t not in best:
            continue
        for lp, (c0, _) in list(best[t].items()):
            moves = []
            for n in notes_by_start.get(t, ()):
                k = claims_other(claims, n["id"], lane_name)
                dt = drum_taken(claims, n["id"], lane_name)
                if n["b"] > B + 1:
                    # rings on past the lane's line: the lane's note may lie under
                    # it (same onset and pitch, shorter) -- a hidden note, ending
                    # at the line's end or at a later onset inside the line
                    hc = model.cost(n["p"], seg["lvl"], lp, k, hidden=True, drum_taken=dt)
                    for e in [u for u in range(t + 1, B) if u in notes_by_start][:6] + [B]:
                        moves.append(("hidden", n["id"], e, n["p"], hc))
                    continue
                end = min(n["b"], B)
                moves.append(("union", n["id"], end, n["p"], model.cost(n["p"], seg["lvl"], lp, k, drum_taken=dt)
                               + (0.4 if n["b"] == B + 1 else 0.0)))
            # hidden: a union note that started earlier and covers t (the lane's
            # note lies under it in the editor)
            for n in active_at.get(t, ()):
                if n["a"] >= t:
                    continue
                end = min(n["b"], B)
                k = claims_other(claims, n["id"], lane_name)
                dt = drum_taken(claims, n["id"], lane_name)
                moves.append(("hidden", n["id"], end, n["p"],
                              model.cost(n["p"], seg["lvl"], lp, k, hidden=True, drum_taken=dt)))
            # unknown: no pitch, up to the next onset of any union note
            nxt = t + 1
            while nxt < B and nxt not in notes_by_start:
                nxt += 1
            moves.append(("unknown", None, nxt, lp, UNKNOWN_COST + 0.4 * (nxt - t)))
            for kind, nid, end, p, c in moves:
                if end <= t:
                    continue
                key = p if kind != "unknown" else lp
                tot = c0 + c
                slot = best.setdefault(end, {})
                if key not in slot or tot < slot[key][0]:
                    slot[key] = (tot, (t, lp, kind, nid, p))
    if B not in best:
        return INF, []
    lp = min(best[B], key=lambda k: best[B][k][0])
    cost = best[B][lp][0]
    tiles, t = [], B
    while t != A:
        _, bk = best[t][lp]
        t0, lp0, kind, nid, p = bk
        tiles.append((kind, nid, t0, t, p if kind != "unknown" else None))
        t, lp = t0, lp0
    return cost, tiles[::-1]


def drum_taken(claims, nid, lane):
    c = claims.get(nid)
    return bool(c and (c & DRUMS) - {lane})


def claims_other(claims, nid, lane):
    c = claims.get(nid)
    if not c:
        return 0
    return len(c - {lane})


# ---------------------------------------------------------------- main
def solve(notes, lanes):
    by_start = defaultdict(list)
    active_at = defaultdict(list)
    for n in notes:
        by_start[n["a"]].append(n)
        for t in range(n["a"], n["b"]):
            active_at[t].append(n)
    models = {name: LaneModel(name, len(l["levels"])) for name, l in lanes.items()}
    claims = defaultdict(set)
    result = {}
    # lanes with the clearest rhythm first: percussion and bass, then the rest
    order = sorted(lanes, key=lambda n: (n not in PERC, n not in ("orch bass", "upright bass"),
                                         -len(lanes[n]["segs"])))
    for rnd in range(ROUNDS):
        changed = 0
        for name in order:
            lane, model = lanes[name], models[name]
            old = result.get(name)
            for nid in [t[1] for t in (old or []) if t[1] is not None]:
                claims[nid].discard(name)
            tiles_all, last, last_end = [], None, -999
            for seg in lane["segs"]:
                lp = last if seg["a"] - last_end <= 2 * Q else None
                cost, tiles = tile_segment(seg, model, by_start, active_at, claims, name, lp)
                for kind, nid, a, b, p in tiles:
                    tiles_all.append((kind, nid, a, b, p, seg["lvl"], cost))
                ps = [t[4] for t in tiles if t[4] is not None]
                if ps:
                    last, last_end = ps[-1], seg["b"]
            for t in tiles_all:
                if t[1] is not None:
                    claims[t[1]].add(name)
            if old is None or [x[:5] for x in old] != [x[:5] for x in tiles_all]:
                changed += 1
            result[name] = tiles_all
            picks = [(p, l, (b - a) ** 0.5) for kind, nid, a, b, p, l, _ in tiles_all if kind in ("union", "hidden")]
            if rnd < FREEZE_AFTER:
                model.update(picks)
        print(f"round {rnd + 1}: {changed} lanes changed")
        if changed == 0 and rnd >= 2:
            break
    return result, models, claims


def confidence(tile, notes_by_id, by_start, model, claims, lane):
    """how clearly this note beats the other union notes with the same timing"""
    kind, nid, a, b, p, lvl, _ = tile
    if kind == "unknown":
        return 0.0
    n = notes_by_id[nid]
    rivals = [m for m in by_start.get(n["a"], ()) if m["b"] == n["b"] and m["id"] != nid] if kind == "union" else []
    base = model.cost(p, lvl, None, 0)
    costs = [model.cost(m["p"], lvl, None, 0) for m in rivals]
    w = [math.exp(-(c - base)) for c in costs]
    conf = 1.0 / (1.0 + sum(w))
    if kind == "hidden":
        conf *= 0.5
    # exact timing (the union note starts and ends with the tile) is a good sign
    if kind == "union" and n["b"] != b:
        conf *= 0.8
    return round(conf, 2)


CHORD_MATCH = {"tile": (0.0, 0.35), "segment": (0.3, 0.3), "onset": (0.8, 0.2),
               "inside": (1.0, 0.15)}   # (cost, confidence); 'inside' only for drum lanes
CHORD_MAX_COST = 3.5
CANDIDATES: dict = {}       # union id -> lanes whose line covers the note (for the report)


def add_second_voices(notes, lanes, result, models, claims):
    """union notes nobody explains: a chord tone of a lane whose line has the
    same rhythm -- the note starts and ends with one of the lane's notes
    ('tile'), or with one of its lines ('segment'), or starts with one of its
    notes inside a line that covers it ('onset').  Other notes stay unassigned
    (they may belong to tracks the arrangement does not show); the lanes whose
    line covers them are kept as candidates for the report"""
    info = {}
    for name, lane in lanes.items():
        A = np.zeros(400 * Q, bool)
        lv = np.full(400 * Q, -1)
        for sg in lane["segs"]:
            A[sg["a"]:sg["b"]] = True
            lv[sg["a"]:sg["b"]] = sg["lvl"]
        segab = {(sg["a"], sg["b"]): sg["lvl"] for sg in lane["segs"]}
        prim = [t for t in result.get(name, []) if t[0] in ("union", "hidden")]
        tileab = {(t[2], t[3]): t[5] for t in prim}
        tileon = {t[2] for t in prim}
        info[name] = (A, lv, segab, tileab, tileon)
    extra = defaultdict(list)
    for n in notes:
        if claims.get(n["id"]):
            continue
        best, cands = None, []
        for name, (A, lv, segab, tileab, tileon) in info.items():
            if n["b"] > len(A) or A[n["a"]:n["b"]].mean() < 0.99:
                continue
            cands.append(name)
            ab = (n["a"], n["b"])
            if ab in tileab:
                how, lvl = "tile", tileab[ab]
            elif ab in segab:
                how, lvl = "segment", segab[ab]
            elif n["a"] in tileon:
                how, lvl = "onset", int(lv[n["a"]])
            elif name in DRUMS:
                how, lvl = "inside", int(lv[n["a"]])
            else:
                continue
            c = models[name].cost(n["p"], lvl, None, 1) + CHORD_MATCH[how][0]
            if best is None or c < best[0]:
                best = (c, name, lvl, how)
        if best and best[0] < CHORD_MAX_COST:
            c, name, lvl, how = best
            extra[name].append(("chord", n["id"], n["a"], n["b"], n["p"], lvl, CHORD_MATCH[how][1]))
            claims[n["id"]].add(name)
        else:
            CANDIDATES[n["id"]] = cands
    for name, v in extra.items():
        result[name] = sorted(result[name] + v, key=lambda t: (t[2], t[4] or 0))
    return sum(len(v) for v in extra.values())


def write_midi(tracks: dict, names: list, path: Path):
    import mido
    mid = mido.MidiFile(ticks_per_beat=480)
    meta = mido.MidiTrack()
    meta.append(mido.MetaMessage("track_name", name="Route 6 (z4kky video, track lanes)", time=0))
    meta.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(TEMPO), time=0))
    meta.append(mido.MetaMessage("time_signature", numerator=4, denominator=4, time=0))
    mid.tracks.append(meta)
    for ch_i, name in enumerate(names):
        tr = mido.MidiTrack()
        tr.append(mido.MetaMessage("track_name", name=name, time=0))
        ch = 9 if name in ("snare", "cymbal", "cymbal low") else (ch_i % 15 if ch_i % 15 < 9 else ch_i % 15 + 1)
        ev = []
        for n in tracks.get(name, []):
            on = int(round(n["s"] * 480))
            off = int(round((n["s"] + n["d"]) * 480)) - 10
            vel = 90 if n["kind"] == "union" else 60
            ev.append((on, 1, n["p"], vel))
            ev.append((max(off, on + 30), 0, n["p"], 0))
        ev.sort(key=lambda e: (e[0], e[1]))
        t0 = 0
        for t, kind, p, v in ev:
            msg = "note_on" if kind else "note_off"
            tr.append(mido.Message(msg, note=p, velocity=v, channel=ch, time=t - t0))
            t0 = t
        mid.tracks.append(tr)
    path.parent.mkdir(parents=True, exist_ok=True)
    mid.save(str(path))


def debug_images(lanes, tracks, segdata):
    """per page: the lane strip with the lane's segments (top) and the assigned notes' pitch as text-less
    marks (bottom): green = union note, blue = hidden, orange = chord, red = no note found"""
    from PIL import Image
    import lanes as lanes_mod
    meta = {m["page"]: m for m in json.loads((ROOT / "cache" / "video_notes.json").read_text())["meta"]}
    names = [t["name"] for t in segdata["meta"]["tracks"]]
    for k in range(1, 12):
        img = lanes_mod.page_image(k)
        m = meta[k]
        y0, y1 = lanes_mod.SEP0, lanes_mod.SEP0 + lanes_mod.PITCH * len(names)
        crop = img[y0:y1].copy()
        mark = np.full_like(crop, 35)

        def x_of(beat):
            return m["first_line_x"] + (beat / 4 + 1 - m["first_line_bar"]) * lanes_mod.PX_BAR

        for li, name in enumerate(names):
            mark[lanes_mod.PITCH * li] = 80
            for n in tracks.get(name, []):
                xa, xb = int(round(x_of(n["s"]))), int(round(x_of(n["s"] + n["d"]))) - 1
                xa, xb = max(xa, lanes_mod.LX0), min(xb, lanes_mod.LX1)
                if xb <= xa:
                    continue
                col = {"union": (60, 220, 90), "hidden": (70, 140, 255), "chord": (255, 160, 40)}[n["kind"]]
                # height inside the lane: pitch mapped over 20..100
                r = 1 + int(round(7 * (1 - (n["p"] - 20) / 80)))
                mark[lanes_mod.PITCH * li + min(max(r, 1), 8), xa:xb] = col
                mark[lanes_mod.PITCH * li + min(max(r, 1), 8), xa] = (255, 255, 255)
            for u in REPORT_UNMATCHED.get(name, []):
                xa, xb = int(round(x_of(u["s"]))), int(round(x_of(u["s"] + u["d"])))
                xa, xb = max(xa, lanes_mod.LX0), min(xb, lanes_mod.LX1)
                if xb > xa:
                    mark[lanes_mod.PITCH * li + 4, xa:xb] = (255, 40, 40)
        sc = 2
        a = np.repeat(np.repeat(crop[:, lanes_mod.LX0:lanes_mod.LX1], sc, 0), sc, 1)
        b = np.repeat(np.repeat(mark[:, lanes_mod.LX0:lanes_mod.LX1], sc, 0), sc, 1)
        both = np.concatenate([a, np.full((4, a.shape[1], 3), 255, np.float32), b], 0).clip(0, 255).astype(np.uint8)
        Image.fromarray(both).save(DEBUG / f"assign_p{k:02d}.png")


REPORT_UNMATCHED: dict = {}


def main():
    notes = load_notes()
    lanes, segdata = load_lanes()
    names = [t["name"] for t in segdata["meta"]["tracks"]]
    notes_by_id = {n["id"]: n for n in notes}
    by_start = defaultdict(list)
    for n in notes:
        by_start[n["a"]].append(n)
    result, models, claims = solve(notes, lanes)
    n_chord = add_second_voices(notes, lanes, result, models, claims)

    tracks, unmatched = {}, defaultdict(list)
    for name in names:
        out = []
        for tile in result.get(name, []):
            kind, nid, a, b, p, lvl, _ = tile
            if kind == "unknown":
                unmatched[name].append(dict(s=a / Q, d=(b - a) / Q, level=lvl))
                continue
            n = notes_by_id[nid]
            if kind == "union":
                s, e = n["a"], min(n["b"], b)
            elif kind == "chord":
                s, e = n["a"], n["b"]
            else:
                s, e = a, b
            conf = confidence(tile, notes_by_id, by_start, models[name], claims, name) if kind != "chord" else tile[6]
            out.append(dict(s=s / Q, d=(e - s) / Q, p=int(p), conf=conf, kind=kind, faint=n["faint"],
                            union_id=nid, level=lvl))
        # merge unknown stretches that touch
        mm = []
        for u in unmatched[name]:
            if mm and abs(mm[-1]["s"] + mm[-1]["d"] - u["s"]) < 1e-6:
                mm[-1]["d"] += u["d"]
            else:
                mm.append(dict(u))
        unmatched[name] = mm
        tracks[name] = sorted(out, key=lambda n: (n["s"], -n["p"]))
    REPORT_UNMATCHED.update(unmatched)

    used = set(nid for v in claims.values() for nid in [])
    used = {nid for nid, c in claims.items() if c}
    unassigned = [dict(s=n["a"] / Q, d=(n["b"] - n["a"]) / Q, p=n["p"], faint=n["faint"],
                       candidate_lanes=CANDIDATES.get(n["id"], []))
                  for n in notes if n["id"] not in used]
    # statistics
    stats = {}
    for name in names:
        v = tracks[name]
        segs = lanes[name]["segs"] if name in lanes else []
        line_ticks = sum(s["b"] - s["a"] for s in segs)
        unk_ticks = sum(u["d"] * Q for u in unmatched[name])
        kinds = defaultdict(int)
        for n in v:
            kinds[n["kind"]] += 1
        stats[name] = dict(notes=len(v), **kinds,
                           mean_conf=round(float(np.mean([n["conf"] for n in v])), 2) if v else None,
                           line_beats=line_ticks / Q, unmatched_beats=unk_ticks / Q,
                           pitch_range=[min(n["p"] for n in v), max(n["p"] for n in v)] if v else None,
                           register_centre=round(models[name].centre, 1) if name in models else None,
                           levels=[round(y, 2) for y in lanes[name]["levels"]] if name in lanes else [],
                           bands=models[name].bands if name in models else None)
    share = defaultdict(int)
    for nid, c in claims.items():
        if c:
            share[len(c)] += 1
    report = dict(
        n_union=len(notes), n_assigned=len(used), n_unassigned=len(unassigned), n_chord_added=n_chord,
        lanes_per_note=dict(sorted(share.items())), tracks=stats,
        unassigned_notes=unassigned,
        unmatched_lane_segments={k: v for k, v in unmatched.items() if v},
    )
    OUT_JSON.write_text(json.dumps(tracks, indent=0))
    OUT_REPORT.write_text(json.dumps(report, indent=1, default=lambda o: [float(x) for x in o] if isinstance(o, (list, tuple)) else o))
    write_midi(tracks, names, OUT_MID)
    print(f"union notes {len(notes)}: assigned {len(used)} ({100 * len(used) / len(notes):.1f}%), "
          f"unassigned {len(unassigned)}, chord voices added {n_chord}")
    print("lanes per assigned note:", dict(sorted(share.items())))
    print(f"{'track':13s} notes  union hidden chord  conf  line(beats) no-note(beats)  range")
    for name in names:
        s = stats[name]
        print(f"{name:13s} {s['notes']:5d}  {s.get('union', 0):5d} {s.get('hidden', 0):6d} {s.get('chord', 0):5d}  "
              f"{s['mean_conf'] if s['mean_conf'] is not None else '-':>4}  {s['line_beats']:9.1f}  {s['unmatched_beats']:9.1f}"
              f"     {s['pitch_range']}")
    DEBUG.mkdir(parents=True, exist_ok=True)
    debug_images(lanes, tracks, segdata)
    print("->", OUT_JSON, OUT_REPORT, OUT_MID)


if __name__ == "__main__":
    main()
