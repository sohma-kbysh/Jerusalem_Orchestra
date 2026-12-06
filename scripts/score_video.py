#!/usr/bin/env python3
"""Score-following video: Parry's own full score (IMSLP #153807, the 300 dpi
page images in source/score/pages_300dpi) with a cursor that moves with the
rendered performance.

The cursor is driven by the same tempo map that build_midi.py uses for the
performance MIDI, so it is in step with the audio by construction:
    audio time = TempoMap.t(beat) - MIX_LEAD   (mix.py trims 0.35 s of lead-in)
Inside a bar it does not move evenly: it passes through the printed note
columns.  The columns come from the transcription (every event start in every
part) and are snapped to the note heads found on the scan.

    python score_video.py debug                  # page overlays -> renders/video/debug/
    python score_video.py render [--mix a26t2] [--height 2160] [--fps 30]
                                 [--start S --dur S] [--out NAME]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_midi as bm  # noqa: E402
from score_text import STAVES, parse_file  # noqa: E402

PAGE_DIR = ROOT / "source" / "score" / "pages_300dpi"
OUT_DIR = ROOT / "renders" / "video"
MIX_LEAD = 0.6 - 0.25          # mix.py: "trim leading silence to 0.25 s"

# image page -> (first bar, last bar)
PAGES = {2: (1, 5), 3: (6, 10), 4: (11, 15), 5: (16, 20), 6: (21, 25), 7: (26, 30), 8: (31, 35), 9: (36, 41)}
# approximate x of the barline that ENDS each bar (300 dpi scan); refined on the image
BARLINES = {
    2: [1006, 1368, 1730, 2093, 2463],
    3: [767, 1185, 1609, 2027, 2447],
    4: [787, 1211, 1633, 2062, 2490],
    5: [761, 1180, 1605, 2031, 2461],
    6: [793, 1211, 1633, 2054, 2477],
    7: [750, 1169, 1590, 2014, 2434],
    8: [793, 1214, 1630, 2053, 2475],
    9: [720, 1097, 1473, 1850, 2227, 2452],
}
SPREADS = [(2, 3), (4, 5), (6, 7), (8, 9)]
CROP = (40, 30, 2650, 3490)     # common page crop (x0, y0, x1, y1) on the scan


# --------------------------------------------------------------------------
# score geometry
# --------------------------------------------------------------------------
def load_dark(p: int) -> np.ndarray:
    return np.asarray(Image.open(PAGE_DIR / f"hi-{p}.png").convert("L")) < 140


def system_rows(a: np.ndarray) -> tuple[int, int]:
    rows = np.where(a.sum(1) > a.shape[1] * 0.2)[0]
    return int(rows.min()), int(rows.max())


def refine_barlines(a: np.ndarray, y0: int, y1: int, xs: list[int]) -> list[tuple[int, int]]:
    """(x at the top staff, x at the bottom staff) of each barline: the scan is
    slightly skewed / bowed, by up to ~7 px."""
    q = (y1 - y0) // 4
    out = []
    for x in xs:
        top = a[y0:y0 + q, x - 25:x + 25].sum(0)
        bot = a[y1 - q:y1, x - 25:x + 25].sum(0)
        out.append((x - 25 + int(np.argmax(top)), x - 25 + int(np.argmax(bot))))
    return out


def head_profile(a: np.ndarray, y0: int, y1: int) -> np.ndarray:
    """Column profile of solid blobs (note heads, rests) with staff lines,
    beams and hairpins removed."""
    sub = a[y0 - 40:y1 + 40]
    horiz = ndi.binary_opening(sub, structure=np.ones((1, 35), bool))
    rest = sub & ~horiz
    yy, xx = np.mgrid[-5:6, -5:6]
    blob = ndi.binary_opening(rest, structure=(xx ** 2 + yy ** 2) <= 25)
    prof = blob.sum(0).astype(float)
    return ndi.uniform_filter1d(prof, 9)


def bar_onsets() -> dict[int, dict[Fraction, set[str]]]:
    """Every printed event start (notes and rests, not whole-bar rests) per bar,
    in quarter notes from the barline -> the staves that print something there."""
    raw: dict[str, dict] = {}
    for f in sorted((ROOT / "transcription").glob("page_*.txt")):
        for vid, bars in parse_file(f).items():
            raw.setdefault(vid, {}).update(bars)
    on: dict[int, dict] = {}
    for vid, bars in raw.items():
        staff = vid.split(".")[0]
        for b, bar in bars.items():
            if bar.same_as_1:
                bar = raw.get(f"{staff}.1", {}).get(b, bar)
            if bar.full_rest:
                continue
            pos = Fraction(0)
            for ev in bar.events:
                on.setdefault(b, {}).setdefault(pos, set()).add(staff)
                pos += ev.dur
    return {b: dict(sorted(d.items())) for b, d in on.items()}


def staff_bands(a: np.ndarray, mids: list[float], width: float) -> list[tuple[int, int]] | None:
    """(top line, bottom line) of the 16 staves, from the bar whose staff
    lines come out cleanest (beams and hairpins confuse the others)."""
    best = None
    for i, r in enumerate(mids):
        x0, x1 = int((mids[i - 1] if i else r - width) + 8), int(r - 8)
        rs = a[:, x0:x1].mean(1)
        runs: list[list[int]] = []
        for y in np.where(rs > 0.45)[0]:
            if runs and y - runs[-1][-1] <= 2:
                runs[-1].append(int(y))
            else:
                runs.append([int(y)])
        ys = [float(np.mean(r_)) for r_ in runs if len(r_) <= 9]
        st: list[list[float]] = []
        for y in ys:
            if st and y - st[-1][-1] < 28:
                st[-1].append(y)
            else:
                st.append([y])
        st = [s for s in st if len(s) == 5]
        if len(st) == len(STAVES) and best is None:
            best = [(int(s[0]), int(s[-1])) for s in st]
    return best


def snap_columns(prof, L: int, R: int, beats: list[float], sigma: float = 45.0, weight: float = 0.6,
                 lo: int | None = None) -> list[int]:
    """Place the onset columns: a spacing model (width ~ duration^0.6) snapped
    to the best evidence, keeping the order (dynamic programming).  prof is a
    column profile for the bar, or a list of one profile per onset."""
    bounds = beats + [3.0]
    w = np.array([(bounds[i + 1] - bounds[i]) ** 0.6 for i in range(len(beats))])
    model = L + (R - L) * np.concatenate([[0], np.cumsum(w)[:-1]]) / w.sum()
    xs = np.arange(L - 60 if lo is None else max(L - 60, lo), R, 2)
    profs = prof if isinstance(prof, list) else [prof] * len(beats)
    k, n = len(beats), len(xs)
    gap = 7                                     # >= 14 px between columns
    score = np.full((k, n), -np.inf)
    back = np.zeros((k, n), int)
    for i in range(k):
        seg = profs[i][xs]
        pn = seg / max(seg.max(), 1e-9)
        local = pn - weight * ((xs - model[i]) / sigma) ** 2
        if i == 0:
            score[0] = local
            continue
        prev = score[i - 1]
        best = np.full(n, -np.inf)
        arg = np.zeros(n, int)
        run, ra = -np.inf, 0
        for j in range(n):
            jj = j - gap
            if jj >= 0 and prev[jj] > run:
                run, ra = prev[jj], jj
            best[j], arg[j] = run, ra
        score[i] = best + local
        back[i] = arg
    j = int(np.argmax(score[-1]))
    path = [j]
    for i in range(k - 1, 0, -1):
        j = back[i, j]
        path.append(j)
    return [int(xs[j]) for j in reversed(path)]


def page_layout(p: int, onsets: dict[int, list[Fraction]]):
    """Per bar: dict(bar, left, right=(xt, xb) barline, cols=[(beat_in_bar, x)])."""
    a = load_dark(p)
    y0, y1 = system_rows(a)
    lines = refine_barlines(a, y0, y1, BARLINES[p])
    prof = head_profile(a, y0, y1)
    first, last = PAGES[p]
    mids = [(t + b) / 2 for t, b in lines]
    width = float(np.median(np.diff(mids)))
    bands = staff_bands(a, mids, width)
    staff_prof = {}
    if bands:
        horiz = ndi.binary_opening(a, structure=np.ones((1, 35), bool))
        ink = a & ~horiz                         # staff lines, beams, ties, hairpins removed
        for name, (top, bot) in zip(STAVES, bands):
            sp = ndi.uniform_filter1d(ink[top - 20:bot + 21].sum(0).astype(float), 9)
            for (xt, xb) in lines:              # barlines are not note columns
                sp[min(xt, xb) - 14:max(xt, xb) + 15] = 0
            staff_prof[name] = sp
    bars = []
    for i, b in enumerate(range(first, last + 1)):
        right = mids[i]
        left_line = mids[i - 1] if i else None
        L = (left_line + 30) if i else (right - width + 30)
        R = right - 22
        ons = onsets.get(b, {Fraction(0): set()})
        beats = [float(x) for x in ons]
        who = list(ons.values())
        if beats[0] != 0:
            beats, who = [0.0] + beats, [set()] + who
        lo, hi = int(L) - 60, int(R)
        evid = []
        for staves in who:
            ps = [staff_prof[s] / max(staff_prof[s][lo:hi].max(), 1.0) for s in staves if s in staff_prof]
            evid.append(np.mean(ps, axis=0) if ps else prof)
        cols = snap_columns(evid, int(L), int(R), beats, sigma=60.0, weight=0.3,
                            lo=int(left_line + 16) if i else int(right - width + 10))
        bars.append(dict(bar=b, left=(left_line if i else cols[0] - 45), right=lines[i], cols=list(zip(beats, cols))))
    return dict(page=p, y0=y0, y1=y1, lines=lines, bars=bars)


def debug_pages():
    onsets = bar_onsets()
    d = OUT_DIR / "debug"
    d.mkdir(parents=True, exist_ok=True)
    for p in PAGES:
        lay = page_layout(p, onsets)
        im = Image.open(PAGE_DIR / f"hi-{p}.png").convert("RGB")
        dr = ImageDraw.Draw(im)
        for xt, xb in lay["lines"]:
            dr.line([(xt, lay["y0"]), (xb, lay["y1"])], fill=(0, 90, 255), width=5)
        for bar in lay["bars"]:
            for beat, x in bar["cols"]:
                dr.line([(x, lay["y0"] - 60), (x, lay["y1"] + 60)], fill=(230, 30, 30), width=3)
                dr.text((x + 4, lay["y0"] - 90), f"{bar['bar']}.{beat + 1:g}", fill=(230, 30, 30))
        im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(d / f"page{p}.png")
        print(p, [(b["bar"], [x for _, x in b["cols"]]) for b in lay["bars"]])


# --------------------------------------------------------------------------
# video
# --------------------------------------------------------------------------
class Cursor:
    """time (s, audio clock) -> (page, x_top, x_bottom, bar box) on the scan."""

    def __init__(self, layouts: dict[int, dict]):
        tm = bm.TempoMap(bm.N_BARS * bm.BAR_BEATS + 6)
        self.layouts = layouts
        keys = []   # (t, page, x_top, x_bot, bar)
        for p, lay in layouts.items():
            lines = lay["lines"]
            for i, bar in enumerate(lay["bars"]):
                lt = lines[i - 1] if i else (bar["left"], bar["left"])
                rt = bar["right"]
                b0 = (bar["bar"] - 1) * bm.BAR_BEATS
                for beat, x in bar["cols"]:
                    u = (x - (lt[0] + lt[1]) / 2) / max((rt[0] + rt[1]) / 2 - (lt[0] + lt[1]) / 2, 1)
                    dx_t = lt[0] + (rt[0] - lt[0]) * u - x
                    dx_b = lt[1] + (rt[1] - lt[1]) * u - x
                    keys.append((tm.t(b0 + beat) - MIX_LEAD, p, x + dx_t, x + dx_b, bar["bar"]))
                if i == len(lay["bars"]) - 1:      # end of the page: run to the last barline
                    keys.append((tm.t(b0 + bm.BAR_BEATS) - MIX_LEAD - 1e-4, p, rt[0] - 8, rt[1] - 8, bar["bar"]))
        keys.sort(key=lambda k: k[0])
        self.keys = keys
        self.t = np.array([k[0] for k in keys])
        self.end_t = keys[-1][0]

    def at(self, t: float):
        i = int(np.searchsorted(self.t, t, side="right")) - 1
        i = min(max(i, 0), len(self.keys) - 1)
        k0 = self.keys[i]
        if i + 1 < len(self.keys) and self.keys[i + 1][1] == k0[1] and t > k0[0]:
            k1 = self.keys[i + 1]
            u = min(max((t - k0[0]) / max(k1[0] - k0[0], 1e-6), 0.0), 1.0)
            xt = k0[2] + (k1[2] - k0[2]) * u
            xb = k0[3] + (k1[3] - k0[3]) * u
        else:
            xt, xb = k0[2], k0[3]
        return k0[1], xt, xb, k0[4]


class Renderer:
    def __init__(self, layouts: dict[int, dict], height: int):
        self.layouts = layouts
        self.H = height
        self.W = height * 16 // 9
        cx0, cy0, cx1, cy1 = CROP
        margin = round(height * 0.01)
        self.s = (height - 2 * margin) / (cy1 - cy0)
        pw = round((cx1 - cx0) * self.s)
        ph = round((cy1 - cy0) * self.s)
        gap = round(height * 0.025)
        x_left = (self.W - 2 * pw - gap) // 2
        self.slot_x = [x_left, x_left + pw + gap]
        self.slot_y = margin
        self.pw, self.ph = pw, ph
        bg = (28, 28, 30)
        self.pages = {}
        for p in list(PAGES) + [1]:
            im = Image.open(PAGE_DIR / f"hi-{p}.png").convert("RGB").crop(CROP).resize((pw, ph), Image.LANCZOS)
            self.pages[p] = np.asarray(im)
        self.spreads = {}
        for sp in SPREADS:
            f = np.empty((self.H, self.W, 3), np.uint8)
            f[:] = bg
            for slot, p in enumerate(sp):
                f[self.slot_y:self.slot_y + ph, self.slot_x[slot]:self.slot_x[slot] + pw] = self.pages[p]
            self.spreads[sp] = f
        f = np.empty((self.H, self.W, 3), np.uint8)
        f[:] = bg
        xs = (self.W - pw) // 2
        f[self.slot_y:self.slot_y + ph, xs:xs + pw] = self.pages[1]
        self.title = f
        self.page_spread = {p: sp for sp in SPREADS for p in sp}
        self.bar_tint = np.array([1.0, 0.93, 0.70])
        self.cursor_rgb = np.array([215.0, 45.0, 35.0])

    def to_screen(self, p: int, x: float, y: float) -> tuple[float, float]:
        slot = self.page_spread[p].index(p)
        return self.slot_x[slot] + (x - CROP[0]) * self.s, self.slot_y + (y - CROP[1]) * self.s

    def frame(self, cursor_state) -> np.ndarray:
        p, xt, xb, bar = cursor_state
        sp = self.page_spread[p]
        f = self.spreads[sp].copy()
        lay = self.layouts[p]
        y0s = self.to_screen(p, 0, lay["y0"] - 45)[1]
        y1s = self.to_screen(p, 0, lay["y1"] + 45)[1]
        ya, yb = int(round(y0s)), int(round(y1s))
        # current bar: a light tint
        b = next(bb for bb in lay["bars"] if bb["bar"] == bar)
        i = lay["bars"].index(b)
        lx = lay["lines"][i - 1] if i else (b["left"], b["left"])
        rx = b["right"]
        xa = int(round(self.to_screen(p, min(lx) + 4, 0)[0]))
        xb_ = int(round(self.to_screen(p, max(rx) - 4, 0)[0]))
        reg = f[ya:yb, xa:xb_].astype(np.float32)
        f[ya:yb, xa:xb_] = (reg * self.bar_tint).astype(np.uint8)
        # cursor: a slightly tilted line, anti-aliased horizontally
        rows = np.arange(ya, yb)
        u = (rows - ya) / max(yb - ya - 1, 1)
        xs = self.to_screen(p, xt, 0)[0] + (self.to_screen(p, xb, 0)[0] - self.to_screen(p, xt, 0)[0]) * u
        half = max(self.H / 2160 * 3.0, 1.2)
        alpha = 0.85
        for dx in range(-int(half) - 2, int(half) + 3):
            cols = np.floor(xs).astype(int) + dx
            cov = np.clip(half + 0.5 - np.abs(cols + 0.5 - xs), 0, 1) * alpha
            ok = (cols >= 0) & (cols < self.W) & (cov > 0)
            r, c, a = rows[ok], cols[ok], cov[ok][:, None]
            f[r, c] = (f[r, c] * (1 - a) + self.cursor_rgb * a).astype(np.uint8)
        return f


def render(args):
    onsets = bar_onsets()
    layouts = {p: page_layout(p, onsets) for p in PAGES}
    cur = Cursor(layouts)
    rnd = Renderer(layouts, args.height)
    wav = ROOT / "renders" / f"Jerusalem_mix_{args.mix}.wav"
    import soundfile as sf
    audio_len = sf.info(str(wav)).duration
    intro, fade, xfade = args.intro, 0.6, 0.25
    fps = args.fps
    total = intro + audio_len
    t_start = args.start if args.start is not None else 0.0
    t_end = min(total, t_start + args.dur) if args.dur else total
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{args.out or 'Jerusalem_' + args.mix + '_score'}_{args.height}p.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{rnd.W}x{rnd.H}", "-r", str(fps), "-i", "-",
           "-ss", f"{max(t_start - intro, 0):.3f}", "-i", str(wav),
           "-filter_complex", f"[1:a]adelay={int(max(intro - t_start, 0) * 1000)}:all=1,apad[a]",
           "-map", "0:v", "-map", "[a]", "-shortest",
           "-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf), "-tune", "stillimage",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart",
           "-c:a", "aac", "-b:a", "320k", str(out)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(round((t_end - t_start) * fps))
    first_t = cur.keys[0][0]
    turn_t = {}                       # spread change times (audio clock)
    for k0, k1 in zip(cur.keys, cur.keys[1:]):
        if rnd.page_spread[k0[1]] != rnd.page_spread[k1[1]]:
            turn_t[k1[0]] = (rnd.page_spread[k0[1]], rnd.page_spread[k1[1]])
    for fi in range(n):
        tv = t_start + fi / fps
        ta = tv - intro
        if ta < first_t - 0.6:
            f = rnd.title.copy()
            a = min(tv / fade, 1.0)
            f = (f * a).astype(np.uint8)
            if ta > first_t - 0.6 - xfade:          # title -> first spread
                u = (ta - (first_t - 0.6 - xfade)) / xfade
                g = rnd.frame(cur.at(first_t))
                f = (f * (1 - u) + g * u).astype(np.uint8)
        else:
            f = rnd.frame(cur.at(max(ta, first_t)))
            for tt, (sa, sb) in turn_t.items():     # page turn: fade the new spread in just before the downbeat
                if tt - xfade < ta < tt:
                    u = (ta - (tt - xfade)) / xfade
                    g = rnd.frame(cur.at(tt))
                    f = (f * (1 - u) + g * u).astype(np.uint8)
            tail = total - tv
            if tail < 2.0:
                f = (f * max(tail / 2.0, 0)).astype(np.uint8)
        ff.stdin.write(f.tobytes())
        if fi % (fps * 10) == 0:
            print(f"  {tv:6.1f} s", flush=True)
    ff.stdin.close()
    ff.wait()
    print("wrote", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["debug", "render"])
    ap.add_argument("--mix", default="a26t2")
    ap.add_argument("--height", type=int, default=2160)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--intro", type=float, default=3.0)
    ap.add_argument("--start", type=float, default=None)
    ap.add_argument("--dur", type=float, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    if args.cmd == "debug":
        debug_pages()
    else:
        render(args)


if __name__ == "__main__":
    main()
