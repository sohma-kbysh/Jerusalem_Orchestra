#!/usr/bin/env python3
"""
lanes.py -- read the note lines out of the arrangement-view track lanes of the
z4kky video (top half of the Studio One window).

Each track lane is 9 px high (lane k: separator row 113+9k, then row offsets
1..8).  Studio One draws every note of an event as a 1 px anti-aliased line;
its height in the lane is the note's pitch scaled to the event's pitch range,
so a line between two pixel rows shows as two paler rows.  The luma-weighted
centroid of a line therefore gives its height to a fraction of a row, and the
timing is exact (217 px per bar, as in the editor).

Per page (source/video/pages/pNN_a.png + pNN_b.png):
  * the playhead (a light 1-2 px vertical line) is removed by taking those
    columns from the other frame; page 11 has no b-frame, so a frame at
    148.6 s (playhead far to the right) is cut from the video on the fly
  * luma (video chroma is subsampled, luma is not); per lane and row, the
    background is the median of the in-event pixels near the lane's interior
    colour; a per-column shift from the top rows (offsets 1-2, which notes
    never use) absorbs differently shaded stretches
  * each lane draws its notes either lighter or darker than the lane: the
    polarity is decided per lane over all pages
  * per column: 'blobs' = runs of rows that deviate in the lane's polarity;
    a blob's centroid (row offset, fractional) and intensity

Then all pages are laid on one time axis per lane (X = global pixel column,
X = 0 at the start of bar 1, 217 px per bar; where pages overlap the column
farther from its page edge wins), and blobs are chained into segments of
constant height: a new segment starts where the height jumps (a new pitch) or
the line stops.

Writes cache/lane_segments.json:
  meta: lane geometry, tracks, page X offsets
  pages: {page: {lane: [[x0, x1, y, intensity, width], ...]}}   (screen x, per page)
  lanes: {lane: [[b0, b1, y, intensity, width, multi], ...]}     (beats, merged)
     y: centroid row offset in the lane (1 = top row, 8 = bottom row)
     intensity: summed luma deviation (one clean line ~ the lane's 'contrast')
     multi: 1 if the blob is much stronger/wider than one line (two notes
            on neighbouring heights)
  contrast: {lane: typical intensity of one line}
and source/video/debug_lanes/lanes_pNN_{L,R}.png (lanes 3x, with the found
segments drawn below in colour = height).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PAGES = ROOT / "source" / "video" / "pages"
VIDEO = ROOT / "source" / "video" / "z4kky_Route6_orchestra_gIUvvTng91w.mp4"
DEBUG = ROOT / "source" / "video" / "debug_lanes"
OUT = ROOT / "cache" / "lane_segments.json"
NOTES_JSON = ROOT / "cache" / "video_notes.json"

LX0, LX1 = 198, 1905        # lane area (screen columns)
EDGE = 3                     # ignore columns this close to the lane-area edges
SEP0, PITCH = 113, 9         # separator row of lane 0, lane height
PX_BAR = 217.0
PX_BEAT = PX_BAR / 4
TRACKS = [  # (Studio One track number, name) top to bottom
    (1, "clarinet"), (2, "oboe"), (3, "oboe sub cla"), (8, "harp"), (9, "brass main"),
    (10, "harmo"), (11, "brass sub"), (12, "wood ens"), (13, "high ens"), (14, "str ens"),
    (15, "str main"), (16, "str main 2"), (17, "flute"), (18, "glocken"), (19, "trumpet"),
    (20, "brass atk"), (21, "orch bass"), (22, "upright bass"), (23, "cymbal"),
    (None, "cymbal low"), (26, "timpani"), (27, "snare"), (28, "filt piano"),
]
NAMES = [n for _, n in TRACKS]
EXTRA_B = {11: 148.6}         # pages without a b-frame: cut one at this time (s)
ROW_LO = 2                    # rows that can hold a note line (offsets)
NOISE = 6.0                   # luma deviation below this is noise
BLOB_MIN = 18.0               # a blob needs this peak deviation ...
BLOB_MIN_WHITE = 9.0          # ... less on the white glocken lane
JUMP = 0.22                   # a height change bigger than this (rows) starts a new segment
MIN_SEG = 3                   # px


def luma(img: np.ndarray) -> np.ndarray:
    return img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114


def load(p: Path) -> np.ndarray:
    return np.asarray(Image.open(p).convert("RGB")).astype(np.float32)


def video_frame(t: float) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", str(VIDEO), "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3).astype(np.float32)


def page_image(k: int) -> np.ndarray:
    """the page with the playhead removed (columns where the two frames differ
    are taken from the frame whose pixels there are less white)"""
    a = load(PAGES / f"p{k:02d}_a.png")
    bp = PAGES / f"p{k:02d}_b.png"
    if bp.exists():
        b = load(bp)
    elif k in EXTRA_B:
        b = video_frame(EXTRA_B[k])
    else:
        return a
    ys = slice(SEP0, SEP0 + PITCH * len(TRACKS))
    d = np.abs(a[ys] - b[ys]).mean(-1).mean(0)
    out = a.copy()
    for x in np.where(d > 12)[0]:
        lo, hi = max(0, x - 1), x + 2
        sa = (a[ys, lo:hi].max(-1) - a[ys, lo:hi].min(-1)).mean()
        sb = (b[ys, lo:hi].max(-1) - b[ys, lo:hi].min(-1)).mean()
        out[:, lo:hi] = (b if sa < sb else a)[:, lo:hi]
    return out


def lane_deviation(img: np.ndarray, li: int):
    """RGB deviation from the lane background, rows 0..8 x all columns x 3;
    None if the lane holds no event on this page"""
    y0 = SEP0 + PITCH * li
    px = img[y0:y0 + PITCH]
    Y = luma(px)
    sat = px.max(-1) - px.min(-1)
    in_ev = (Y[1:].mean(0) > 75) | (sat[1:].mean(0) > 60)
    in_ev[:LX0 + EDGE] = False
    in_ev[LX1 - EDGE:] = False
    if in_ev.sum() < 20:
        return None
    # per row background: start from the interior colour (rows 2-7, where
    # lines take a couple of rows at most) and take the median of the row's
    # pixels near it -- a row can hold a line in most columns
    base = np.median(px[2:8][:, in_ev].reshape(-1, 3), axis=0)
    ref = np.zeros((PITCH, 3))
    for r in range(PITCH):
        row = px[r, in_ev]
        if r < 2:
            ref[r] = np.median(row, axis=0)
            continue
        ref[r] = base
        for tol in (45, 25):
            near = np.sqrt(((row - ref[r]) ** 2).sum(-1)) < tol
            ref[r] = np.median(row[near], axis=0) if near.sum() > 0.1 * len(row) else np.median(row, axis=0)
    dev = px - ref[:, None, :]
    # a per column shift from the top rows (never used by notes) absorbs
    # differently shaded stretches of the lane
    shift = dev[1:3].mean(0)
    k = 9
    pad = np.pad(shift, ((k, k), (0, 0)), mode="edge")
    shift = np.stack([np.median(np.lib.stride_tricks.sliding_window_view(pad[:, c], 2 * k + 1), axis=-1)
                      for c in range(3)], -1)
    dev = dev - shift[None]
    dev[:, ~in_ev] = 0
    dev[:ROW_LO] = 0
    return dev, in_ev


def blobs_of(col: np.ndarray, thr: float):
    """col: polarity-corrected deviation per row -> [(centroid, intensity, width)]"""
    out, r = [], ROW_LO
    while r < PITCH:
        if col[r] < NOISE:
            r += 1
            continue
        j = r
        while j < PITCH and col[j] >= NOISE:
            j += 1
        seg = col[r:j]
        if seg.max() >= thr:
            w = seg.sum()
            out.append((float((np.arange(r, j) * seg).sum() / w), float(w), j - r))
        r = j
    return out


def chain(cols: list, x_of, min_len=MIN_SEG):
    """cols[i] = blobs of column i -> segments [x0, x1, y, intensity, width]"""
    open_, done = [], []
    for i, bl in enumerate(cols):
        nxt, used = [], set()
        for s in open_:
            best, bd = None, JUMP
            for j, (c, w, wd) in enumerate(bl):
                if j in used:
                    continue
                d = abs(c - s["ys"][-1] if len(s["ys"]) < 4 else c - np.median(s["ys"][-6:]))
                if d < bd and 0.45 < w / max(np.median(s["ws"][-6:]), 1) < 2.2:
                    best, bd = j, d
            if best is None:
                done.append(s)
            else:
                used.add(best)
                c, w, wd = bl[best]
                s["ys"].append(c), s["ws"].append(w), s["wd"].append(wd)
                s["x1"] = i + 1
                nxt.append(s)
        for j, (c, w, wd) in enumerate(bl):
            if j not in used:
                nxt.append(dict(x0=i, x1=i + 1, ys=[c], ws=[w], wd=[wd]))
        open_ = nxt
    done += open_
    segs = []
    for s in done:
        if s["x1"] - s["x0"] < min_len:
            continue
        # drop the first/last column (transitions) from the statistics when possible
        ys, ws, wd = s["ys"], s["ws"], s["wd"]
        core = slice(1, -1) if len(ys) > 4 else slice(None)
        segs.append([x_of(s["x0"]), x_of(s["x1"]), round(float(np.median(ys[core])), 3),
                     round(float(np.median(ws[core])), 1), round(float(np.median(wd[core])), 2)])
    return sorted(segs, key=lambda t: (t[0], t[2]))


def debug_image(img: np.ndarray, page_segs: dict, k: int):
    y0, y1 = SEP0, SEP0 + PITCH * len(TRACKS)
    crop = img[y0:y1, LX0:LX1].copy()
    mark = np.full_like(crop, 40)
    for li, name in enumerate(NAMES):
        mark[PITCH * li] = 90
        for x0, x1, y, w, wd in page_segs.get(name, []):
            r = int(round(y))
            frac = y - 2
            colr = np.array([255 * (1 - frac / 6), 120, 255 * frac / 6]).clip(0, 255)
            mark[PITCH * li + min(max(r, 1), 8), x0 - LX0:x1 - LX0] = colr
            mark[PITCH * li + min(max(r, 1), 8), x0 - LX0] = (255, 255, 255)
    sc = 3
    a = np.repeat(np.repeat(crop, sc, 0), sc, 1)
    b = np.repeat(np.repeat(mark, sc, 0), sc, 1)
    both = np.concatenate([a, np.full((6, a.shape[1], 3), 255, np.float32), b], 0).clip(0, 255).astype(np.uint8)
    h = both.shape[1] // 2
    Image.fromarray(both[:, :h + 30]).save(DEBUG / f"lanes_p{k:02d}_L.png")
    Image.fromarray(both[:, h - 30:]).save(DEBUG / f"lanes_p{k:02d}_R.png")


def main(debug: bool = True):
    DEBUG.mkdir(parents=True, exist_ok=True)
    meta = {m["page"]: m for m in json.loads(NOTES_JSON.read_text())["meta"]}
    imgs = {k: page_image(k) for k in range(1, 12)}
    devs = {k: {li: lane_deviation(imgs[k], li) for li in range(len(TRACKS))} for k in imgs}
    # line colour per lane: the mean direction of the big deviations over all
    # pages (lighter, darker or another hue than the lane); a pixel's line
    # strength is its deviation projected on that direction
    pol = {}
    for li in range(len(TRACKS)):
        vals = [d[0][ROW_LO:].reshape(-1, 3) for k in devs if (d := devs[k][li]) is not None]
        v = np.concatenate(vals + [np.zeros((0, 3))])
        big = v[np.sqrt((v ** 2).sum(-1)) > 40]
        if len(big) < 20:
            pol[li] = np.array([0.299, 0.587, 0.114]) / 0.668
            continue
        # the two polarities of the same hue would cancel: orient by the luma sign first
        sgn = np.sign(big @ np.array([0.299, 0.587, 0.114]) + 1e-6)
        major = 1.0 if (sgn > 0).sum() >= (sgn < 0).sum() else -1.0
        u = (big[sgn == major]).mean(0)
        pol[li] = u / np.linalg.norm(u)
    # a line's peak row is at least ~1/4 of the lane's full line contrast
    # (a line half-way between two rows); weaker blobs are shading
    thr_of = {}
    for li, name in enumerate(NAMES):
        peaks = np.concatenate([np.maximum(d[0] @ pol[li], 0).max(0) for k in devs
                                if (d := devs[k][li]) is not None] + [np.zeros(0)])
        strong = peaks[peaks > 30]
        full = float(np.percentile(strong, 90)) if len(strong) > 50 else 0.0
        thr_of[li] = max(BLOB_MIN_WHITE if name == "glocken" else BLOB_MIN, 0.25 * full)
    # global canvas per lane
    off = {k: int(round((meta[k]["first_line_bar"] - 1) * PX_BAR - meta[k]["first_line_x"])) for k in imgs}
    XMAX = int(87 * PX_BAR)
    pages_out, lanes_out, contrast = {}, {}, {}
    canv = {li: np.zeros((PITCH, XMAX), np.float32) for li in range(len(TRACKS))}
    qual = {li: np.full(XMAX, -1.0) for li in range(len(TRACKS))}
    for k in imgs:
        pg = {}
        for li, name in enumerate(NAMES):
            d = devs[k][li]
            if d is None:
                pg[name] = []
                continue
            dev, in_ev = d
            e = np.maximum(dev @ pol[li], 0)
            thr = thr_of[li]
            cols = [blobs_of(e[:, x], thr) if in_ev[x] else [] for x in range(LX0, LX1)]
            pg[name] = chain(cols, lambda i: i + LX0)
            # onto the canvas, the column farthest from its page edge wins
            xs = np.where(in_ev)[0]
            X = xs + off[k]
            q = np.minimum(xs - LX0, LX1 - xs).astype(float)
            ok = (X >= 0) & (X < XMAX)
            better = ok.copy()
            better[ok] = q[ok] > qual[li][X[ok]]
            canv[li][:, X[better]] = e[:, xs[better]]
            qual[li][X[better]] = q[better]
        pages_out[k] = pg
        if debug:
            debug_image(imgs[k], pg, k)
    for li, name in enumerate(NAMES):
        thr = thr_of[li]
        valid = qual[li] >= 0
        cols = [blobs_of(canv[li][:, X], thr) if valid[X] else [] for X in range(XMAX)]
        segs = chain(cols, lambda X: X)
        ws = np.array([s[3] for s in segs if s[1] - s[0] >= 20])
        c = float(np.median(ws)) if len(ws) else 0.0
        contrast[name] = round(c, 1)
        lanes_out[name] = [[round(s[0] / PX_BEAT, 4), round(s[1] / PX_BEAT, 4), s[2], s[3], s[4],
                            int(c > 0 and (s[3] > 1.6 * c or s[4] >= 3))] for s in segs]
        print(f"{name:13s} line colour {np.round(pol[li], 2)}  threshold {thr:5.1f}  contrast {c:6.1f}  {len(segs):4d} segments")
    OUT.write_text(json.dumps(dict(
        meta=dict(sep0=SEP0, pitch=PITCH, lx0=LX0, lx1=LX1, px_bar=PX_BAR, page_offset=off,
                  tracks=[dict(num=a, name=b) for a, b in TRACKS]),
        pages=pages_out, lanes=lanes_out, contrast=contrast)))
    print("->", OUT)


if __name__ == "__main__":
    main()
