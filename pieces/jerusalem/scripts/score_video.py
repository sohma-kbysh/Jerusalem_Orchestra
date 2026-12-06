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
# video: a score source gives page images, cursor key points and bar boxes
#   keys: (t audio s, page, x_top, x_bottom, bar)    bars: bar -> (page, x0, x1, y0, y1)
# --------------------------------------------------------------------------
def tempo_map():
    return bm.TempoMap(bm.N_BARS * bm.BAR_BEATS + 6)


class ScanSource:
    """Parry's printed score (the IMSLP scan), cursor from the detected note columns."""
    name = "parry"

    def __init__(self):
        tm = tempo_map()
        onsets = bar_onsets()
        self.layouts = {p: page_layout(p, onsets) for p in PAGES}
        self.spreads = SPREADS
        self.pages = {p: Image.open(PAGE_DIR / f"hi-{p}.png").convert("RGB").crop(CROP) for p in list(PAGES) + [1]}
        self.cover = self.pages[1]
        keys, bars = [], {}
        for p, lay in self.layouts.items():
            lines = lay["lines"]
            y0, y1 = lay["y0"] - 45 - CROP[1], lay["y1"] + 45 - CROP[1]
            for i, bar in enumerate(lay["bars"]):
                lt = lines[i - 1] if i else (bar["left"], bar["left"])
                rt = bar["right"]
                b0 = (bar["bar"] - 1) * bm.BAR_BEATS
                bars[bar["bar"]] = (p, min(lt) + 4 - CROP[0], max(rt) - 4 - CROP[0], y0, y1)
                for beat, x in bar["cols"]:
                    u = (x - (lt[0] + lt[1]) / 2) / max((rt[0] + rt[1]) / 2 - (lt[0] + lt[1]) / 2, 1)
                    xt = lt[0] + (rt[0] - lt[0]) * u
                    xb = lt[1] + (rt[1] - lt[1]) * u
                    keys.append((tm.t(b0 + beat) - MIX_LEAD, p, xt - CROP[0], xb - CROP[0], bar["bar"]))
                if i == len(lay["bars"]) - 1:
                    keys.append((tm.t(b0 + bm.BAR_BEATS) - MIX_LEAD - 1e-4, p, rt[0] - 8 - CROP[0], rt[1] - 8 - CROP[0], bar["bar"]))
        self.keys = sorted(keys, key=lambda k: k[0])
        self.bars = bars


SCORE_DIR = ROOT / "score"
ENGRAVED = "Jerusalem_full_score"
POS_SCALE = 300 / 14400          # .spos / .mpos units -> px of the 300 dpi PNG pages
HEAD_DX = 10                     # segment x is the note heads' left edge: aim at their middle


def _positions(path: Path):
    import xml.etree.ElementTree as ET
    r = ET.parse(path).getroot()
    el = {e.get("id"): dict(x=float(e.get("x")) * POS_SCALE, y=float(e.get("y")) * POS_SCALE,
                            sx=float(e.get("sx")) * POS_SCALE, sy=float(e.get("sy")) * POS_SCALE,
                            page=int(e.get("page")) + 1) for e in r.find("elements")}
    ev = [(e.get("elid"), int(e.get("position"))) for e in r.find("events")]
    return el, ev


def musicxml_onsets(path: Path) -> dict[int, list[Fraction]]:
    """every note / rest start (quarters from the barline) per bar of a MusicXML file"""
    import xml.etree.ElementTree as ET
    r = ET.parse(path).getroot()
    on: dict[int, set] = {}
    for part in r.iter("part"):
        div = 1
        for m in part.iter("measure"):
            b = int(m.get("number"))
            pos = Fraction(0)
            for el in m:
                if el.tag == "attributes" and el.find("divisions") is not None:
                    div = int(el.find("divisions").text)
                elif el.tag == "note":
                    d = Fraction(int(el.find("duration").text), div)
                    if el.find("chord") is None:
                        on.setdefault(b, set()).add(pos)
                        pos += d
                elif el.tag == "backup":
                    pos -= Fraction(int(el.find("duration").text), div)
                elif el.tag == "forward":
                    pos += Fraction(int(el.find("duration").text), div)
    return {b: sorted(s) for b, s in on.items()}


class EngravedSource:
    """The arranged score (arranged_score.py, engraved by MuseScore): the cursor
    follows MuseScore's own segment positions."""
    name = "arranged"

    def __init__(self):
        tm = tempo_map()
        pdir = SCORE_DIR / "pages"
        pngs = sorted(pdir.glob(f"{ENGRAVED}-*.png"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
        self.pages = {}
        for f in pngs:
            im = Image.open(f)
            bg = Image.new("RGB", im.size, "white")
            bg.paste(im, mask=im.split()[-1] if im.mode == "RGBA" else None)
            self.pages[int(f.stem.rsplit("-", 1)[1])] = bg
        n = len(self.pages)
        self.spreads = [tuple(p for p in (k, k + 1) if p <= n) for k in range(1, n + 1, 2)]
        if len(self.spreads[-1]) == 1:
            self.spreads[-1] = (n - 1, n)
        me, mv = _positions(pdir / f"{ENGRAVED}.mpos")
        se, sv = _positions(pdir / f"{ENGRAVED}.spos")
        onsets = musicxml_onsets(SCORE_DIR / f"{ENGRAVED}.musicxml")
        mstart = [pos for _, pos in mv] + [10 ** 9]
        bars = {}
        for b, (mid, _) in enumerate(mv, 1):
            m = me[mid]
            bars[b] = [m["page"], m["x"], m["x"] + m["sx"], m["y"] - 30, m["y"] + m["sy"] + 30]
        keys = []
        for b in range(1, len(mv) + 1):
            segs = sorted(((pos, se[i]) for i, pos in sv if mstart[b - 1] <= pos < mstart[b]), key=lambda t: t[0])
            beats = onsets.get(b, [Fraction(0)])
            if len(segs) != len(beats):        # fall back to time within the bar
                print(f"  bar {b}: {len(segs)} segments, {len(beats)} onsets -> by time")
                span = mstart[b] - mstart[b - 1] if b < len(mv) else 1500
                beats = [Fraction(pos - mstart[b - 1], span) * 3 for pos, _ in segs]
            b0 = (b - 1) * bm.BAR_BEATS
            for beat, (_, s) in zip(beats, segs):
                x = s["x"] + HEAD_DX
                keys.append((tm.t(b0 + float(beat)) - MIX_LEAD, s["page"], x, x, b))
            pg, x0, x1, y0, y1 = bars[b]
            first_on_page = b == 1 or bars[b - 1][0] != pg
            if first_on_page and segs:          # not over the clefs and key signature
                bars[b][1] = max(x0, segs[0][1]["x"] - 25)
            last_on_page = b == len(mv) or bars.get(b + 1, [None])[0] != pg
            if last_on_page:
                keys.append((tm.t(b0 + bm.BAR_BEATS) - MIX_LEAD - 1e-4, pg, x1 - 8, x1 - 8, b))
        self.keys = sorted(keys, key=lambda k: k[0])
        self.bars = {b: tuple(v) for b, v in bars.items()}
        self.cover = make_cover(self.pages[1].size)


def make_cover(size) -> Image.Image:
    from PIL import ImageFont
    w, h = size
    im = Image.new("RGB", size, "white")
    dr = ImageDraw.Draw(im)
    fdir = Path("/Applications/MuseScore 4.app/Contents/Resources/fonts/edwin")
    def font(style, pt):
        for f in [fdir / f"Edwin-{style}.otf", Path("/System/Library/Fonts/Supplemental/Times New Roman.ttf")]:
            if f.exists():
                return ImageFont.truetype(str(f), int(pt * h / 4962))
        return ImageFont.load_default()
    def centre(y, text, f, fill=(0, 0, 0)):
        tw = dr.textlength(text, font=f)
        dr.text(((w - tw) / 2, y * h / 4962), text, font=f, fill=fill)
    m = int(0.05 * w)
    dr.rectangle([m, m, w - m, h - m], outline=(0, 0, 0), width=max(2, int(6 * h / 4962)))
    dr.rectangle([m + int(0.012 * w), m + int(0.012 * w), w - m - int(0.012 * w), h - m - int(0.012 * w)],
                 outline=(0, 0, 0), width=max(1, int(2 * h / 4962)))
    centre(900, "JERUSALEM", font("Roman", 260))
    centre(1350, "Words by William Blake", font("Italic", 90))
    centre(1520, "Music by C. Hubert H. Parry", font("Roman", 110))
    centre(2350, "FULL SCORE", font("Roman", 120))
    centre(2560, "Parry's orchestration (1918)", font("Roman", 80))
    centre(2680, "with the parts added for this recording:", font("Roman", 80))
    centre(2830, "piccolo, tuba, organ, harp, percussion;", font("Italic", 80))
    centre(2950, "the tune in trumpet and horn, woodwind doublings", font("Italic", 80))
    centre(3200, "Score in C", font("Roman", 80))
    return im


class Cursor:
    def __init__(self, keys):
        self.keys = keys
        self.t = np.array([k[0] for k in keys])

    def at(self, t: float):
        i = int(np.searchsorted(self.t, t, side="right")) - 1
        i = min(max(i, 0), len(self.keys) - 1)
        k0 = self.keys[i]
        if i + 1 < len(self.keys) and self.keys[i + 1][1] == k0[1] and t > k0[0]:
            k1 = self.keys[i + 1]
            u = min(max((t - k0[0]) / max(k1[0] - k0[0], 1e-6), 0.0), 1.0)
            return k0[1], k0[2] + (k1[2] - k0[2]) * u, k0[3] + (k1[3] - k0[3]) * u, k0[4]
        return k0[1], k0[2], k0[3], k0[4]


class Renderer:
    def __init__(self, src, height: int):
        self.src = src
        self.H = height
        self.W = height * 16 // 9
        pw0, ph0 = next(iter(src.pages.values())).size
        margin = round(height * 0.01)
        self.s = (height - 2 * margin) / ph0
        pw, ph = round(pw0 * self.s), round(ph0 * self.s)
        gap = round(height * 0.025)
        x_left = (self.W - 2 * pw - gap) // 2
        self.slot_x = [x_left, x_left + pw + gap]
        self.slot_y = margin
        bg = (28, 28, 30)
        scaled = {p: np.asarray(im.resize((pw, ph), Image.LANCZOS)) for p, im in src.pages.items()}
        self.spreads = {}
        for sp in src.spreads:
            f = np.empty((self.H, self.W, 3), np.uint8)
            f[:] = bg
            for slot, p in enumerate(sp):
                f[self.slot_y:self.slot_y + ph, self.slot_x[slot]:self.slot_x[slot] + pw] = scaled[p]
            self.spreads[sp] = f
        f = np.empty((self.H, self.W, 3), np.uint8)
        f[:] = bg
        xs = (self.W - pw) // 2
        f[self.slot_y:self.slot_y + ph, xs:xs + pw] = np.asarray(src.cover.resize((pw, ph), Image.LANCZOS))
        self.title = f
        self.page_spread = {}
        for sp in src.spreads:                  # a page in two spreads: the later one
            for p in sp:
                self.page_spread[p] = sp
        self.bar_tint = np.array([1.0, 0.93, 0.70])
        self.cursor_rgb = np.array([215.0, 45.0, 35.0])

    def sx(self, p: int, x: float) -> float:
        return self.slot_x[self.page_spread[p].index(p)] + x * self.s

    def sy(self, y: float) -> float:
        return self.slot_y + y * self.s

    def frame(self, state) -> np.ndarray:
        p, xt, xb, bar = state
        f = self.spreads[self.page_spread[p]].copy()
        _, x0, x1, y0, y1 = self.src.bars[bar]
        ya, yb = int(round(self.sy(y0))), int(round(self.sy(y1)))
        xa, xb_ = int(round(self.sx(p, x0))), int(round(self.sx(p, x1)))
        reg = f[ya:yb, xa:xb_].astype(np.float32)
        f[ya:yb, xa:xb_] = (reg * self.bar_tint).astype(np.uint8)
        rows = np.arange(ya, yb)
        u = (rows - ya) / max(yb - ya - 1, 1)
        xs = self.sx(p, xt) + (self.sx(p, xb) - self.sx(p, xt)) * u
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
    src = EngravedSource() if args.score == "arranged" else ScanSource()
    cur = Cursor(src.keys)
    rnd = Renderer(src, args.height)
    wav = ROOT / "renders" / f"Jerusalem_mix_{args.mix}.wav"
    import soundfile as sf
    audio_len = sf.info(str(wav)).duration
    intro, fade, xfade = args.intro, 0.6, 0.25
    fps = args.fps
    total = intro + audio_len
    t_start = args.start if args.start is not None else 0.0
    t_end = min(total, t_start + args.dur) if args.dur else total
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{args.out or 'Jerusalem_' + args.mix + '_' + src.name}_{args.height}p.mp4"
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
    turn_t = {}
    for k0, k1 in zip(cur.keys, cur.keys[1:]):
        if rnd.page_spread[k0[1]] != rnd.page_spread[k1[1]]:
            turn_t[k1[0]] = True
    for fi in range(n):
        tv = t_start + fi / fps
        ta = tv - intro
        if ta < first_t - 0.6:
            f = (rnd.title * min(tv / fade, 1.0)).astype(np.uint8)
            if ta > first_t - 0.6 - xfade:
                u = (ta - (first_t - 0.6 - xfade)) / xfade
                f = (f * (1 - u) + rnd.frame(cur.at(first_t)) * u).astype(np.uint8)
        else:
            f = rnd.frame(cur.at(max(ta, first_t)))
            for tt in turn_t:
                if tt - xfade < ta < tt:
                    u = (ta - (tt - xfade)) / xfade
                    f = (f * (1 - u) + rnd.frame(cur.at(tt)) * u).astype(np.uint8)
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
    ap.add_argument("--score", choices=["arranged", "parry"], default="arranged",
                    help="arranged: the engraved score of what the recording plays (default); parry: the scan of Parry's 1918 full score")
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
