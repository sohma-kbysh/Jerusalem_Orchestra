#!/usr/bin/env python3
"""
extract.py -- read the notes off the Studio One piano roll in the z4kky video.

The editor shows every track's notes (multi-track editing, "Note Color:
Pitch"), so this gives the union of all notes: exact pitch rows and times.

Per page (source/video/pages/pNN_a.png, pNN_b.png -- two frames of the same
page with the playhead at different places):
  * the playhead column of each frame is masked by taking the other frame
  * pitch rows come from the keyboard (black-key runs, F# at the top)
  * along each row, columns are 'bright' (an opaque note), 'faint' (a note
    drawn translucent) or empty; a note's right edge is drawn darker, which
    splits repeated notes of the same pitch
  * x -> bar from the bar lines of the grid (217 px per bar)

Writes cache/video_notes.json: [{page, bar (float, 1-based Studio One bar),
dur_bars, row (keyboard index, 0 = lowest visible), label_pitch, faint}]
"""
from __future__ import annotations

import colorsys
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PAGES = ROOT / "source" / "video" / "pages"
X0, X1 = 236, 1904          # editor note area
Y0, Y1 = 415, 932
KEY_X = 200                 # a column through the keyboard's black keys
PX_BAR = 217.0


def hsv(img: np.ndarray):
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    mx, mn = img.max(-1), img.min(-1)
    v = mx
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return s, v


def playhead_x(img: np.ndarray) -> int | None:
    """the playhead: a light, unsaturated vertical line through the whole editor"""
    s, v = hsv(img[Y0:Y1, X0:X1])
    score = ((v > 0.55) & (s < 0.15)).mean(axis=0)
    i = int(np.argmax(score))
    return X0 + i if score[i] > 0.6 else None


def merge_frames(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    out = a.copy()
    for img, other in ((a, b), (b, a)):
        x = playhead_x(img)
        if x is not None:
            out[:, max(0, x - 3):x + 4] = other[:, max(0, x - 3):x + 4]
    return out


def key_rows(img: np.ndarray) -> np.ndarray:
    """y centre of every semitone row, top to bottom, from the black keys"""
    col = img[Y0 - 5:Y1 + 5, KEY_X].mean(-1)
    dark = col < 0.45
    runs, i = [], 0
    while i < len(dark):
        if dark[i]:
            j = i
            while j < len(dark) and dark[j]:
                j += 1
            if j - i >= 4:
                runs.append((i + j - 1) / 2 + Y0 - 5)
            i = j
        else:
            i += 1
    runs = np.array(runs)
    # black keys top->bottom: F# D# C# A# G# F# ...  semitone offsets from F#
    pattern = [0, 3, 5, 8, 10]
    k = np.arange(len(runs))
    semis = np.array([12 * (i // 5) + pattern[i % 5] for i in k])
    a, b = np.polyfit(semis, runs, 1)     # y = a*semi + b, semi counted downward from top F#
    return a, b


def _dips(v: np.ndarray, thr: float = 0.88, min_gap: int = 5) -> list[int]:
    """indices where a note boundary (a darker 1-3 px edge) cuts a run"""
    cuts = []
    n = len(v)
    for k in range(3, n - 3):
        lo, hi = max(0, k - 6), min(n, k + 7)
        ref = min(np.max(v[lo:k]), np.max(v[k + 1:hi]))
        if v[k] < thr * ref and v[k] == np.min(v[max(0, k - 2):k + 3]):
            # the boundary is just after the dark edge
            e = k + 1
            while e < n and v[e] < thr * ref:
                e += 1
            if not cuts or e - cuts[-1] >= min_gap:
                cuts.append(e)
    return cuts


def segments(row_state: np.ndarray, row_v: np.ndarray):
    """row_state: 0 empty, 1 faint, 2 bright per column -> [(x0, x1, faint)]
    bright notes: runs of bright columns (+ their darker end edge), split at
    dark edges; faint notes: runs of faint or bright-covered columns that hold
    >= 4 faint columns not belonging to a bright note's end edge"""
    n = len(row_state)
    out = []
    used = np.zeros(n, bool)          # columns explained by bright notes (body + end edge)
    i = 0
    while i < n:
        if row_state[i] != 2:
            i += 1
            continue
        j = i
        while j < n and row_state[j] == 2:
            j += 1
        body = np.median(row_v[i:j])
        e = j                           # darker end edge: up to 5 px of 'faint' right after
        while e < n and e - j < 5 and row_state[e] >= 1 and row_v[e] < 0.8 * body:
            e += 1
        cuts = [i] + [i + c for c in _dips(row_v[i:j])] + [e]
        for c0, c1 in zip(cuts, cuts[1:]):
            if c1 - c0 >= 4:
                out.append((c0, c1, 0))
        used[i:e] = True
        i = e
    faint_cols = (row_state >= 1) & ~used
    cover = used
    i = 0
    while i < n:
        if not (faint_cols[i] or cover[i]):
            i += 1
            continue
        j = i
        while j < n and (faint_cols[j] or cover[j]):
            j += 1
        if faint_cols[i:j].sum() >= 4:
            # visible faint stretches; boundaries inside them split the note
            vv = np.where(faint_cols[i:j], row_v[i:j], np.nan)
            cuts = [0]
            fv = np.nan_to_num(vv, nan=np.nanmax(vv))
            for c in _dips(fv, thr=0.85):
                cuts.append(c)
            cuts.append(j - i)
            for c0, c1 in zip(cuts, cuts[1:]):
                if faint_cols[i + c0:i + c1].sum() >= 4:
                    # trim leading / trailing covered columns only if a bright note
                    # sits there with a visible faint edge before it (rare); keep as is
                    out.append((i + c0, i + c1, 1))
        i = j
    return [(a, b, f) for a, b, f in out]


def bar_lines(img: np.ndarray) -> np.ndarray:
    """x of the bar lines (brighter grey verticals) in the empty part of the grid"""
    s, v = hsv(img[Y0:Y1, X0:X1])
    grey = ((s < 0.12) & (v > 0.3) & (v < 0.6)).mean(axis=0)
    xs = np.where(grey > 0.45)[0] + X0
    # group neighbouring columns
    groups, cur = [], [xs[0]] if len(xs) else []
    for x in xs[1:]:
        if x - cur[-1] <= 2:
            cur.append(x)
        else:
            groups.append(np.mean(cur))
            cur = [x]
    if cur:
        groups.append(np.mean(cur))
    return np.array(groups)


def page_notes(k: int, first_bar_guess: float):
    a = np.asarray(Image.open(PAGES / f"p{k:02d}_a.png").convert("RGB")).astype(np.float32) / 255
    bp = PAGES / f"p{k:02d}_b.png"
    img = merge_frames(a, np.asarray(Image.open(bp).convert("RGB")).astype(np.float32) / 255) if bp.exists() else a
    slope, icpt = key_rows(img)
    s, v = hsv(img)
    state = np.zeros(img.shape[:2], np.int8)
    state[(s > 0.25) & (v > 0.22)] = 1
    state[(s > 0.38) & (v > 0.45)] = 2
    # bar grid: bar lines are the brightest grey verticals, PX_BAR apart
    s0, v0 = s[Y0:Y1, X0:X1], v[Y0:Y1, X0:X1]
    prof = np.nanmean(np.where(s0 < 0.2, v0, np.nan), axis=0)
    best = max((np.nanmean(prof[(ph + PX_BAR * np.arange(8)).astype(int)[(ph + PX_BAR * np.arange(8)) < len(prof) - 1]]), ph)
               for ph in np.arange(0, PX_BAR, 0.5))
    phase = best[1]
    first_line_x = X0 + phase
    first_line_bar = round(first_bar_guess + phase / PX_BAR)
    bl = [first_line_x]
    notes = []
    n_rows = int((Y1 - icpt) / slope) + 1
    for semi in range(-1, n_rows + 1):
        yc = icpt + slope * semi
        if yc < Y0 + 2 or yc > Y1 - 2:
            continue
        ys = [int(round(yc)) - 1, int(round(yc)), int(round(yc)) + 1]
        st = np.median(state[ys, X0:X1], axis=0).astype(np.int8)
        vv = np.median(v[ys, X0:X1], axis=0)
        for x0, x1, ff in segments(st, vv):
            bar0 = first_line_bar + (X0 + x0 - first_line_x) / PX_BAR
            notes.append(dict(page=k, x0=X0 + x0, x1=X0 + x1, bar=bar0, dur_bars=(x1 - x0) / PX_BAR,
                              semi_from_top_fsharp=semi, faint=round(ff, 2)))
    return notes, dict(page=k, slope=slope, icpt=icpt, first_line_x=float(first_line_x), first_line_bar=first_line_bar,
                       n_barlines=len(bl))


def main():
    allnotes, meta = [], []
    for k in range(1, 12):
        guess = 2.585 + 7.62 * (k - 1)
        ns, m = page_notes(k, guess)
        allnotes += ns
        meta.append(m)
        print(f"page {k:2d}: {len(ns):4d} segments  rows y={m['icpt']:.1f}+{m['slope']:.3f}*semi  "
              f"first bar line x={m['first_line_x']:.1f} = bar {m['first_line_bar']}  ({m['n_barlines']} lines)")
    (ROOT / "cache").mkdir(exist_ok=True)
    (ROOT / "cache" / "video_notes.json").write_text(json.dumps(dict(meta=meta, notes=allnotes)))


if __name__ == "__main__":
    main()
