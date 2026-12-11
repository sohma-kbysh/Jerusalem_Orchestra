#!/usr/bin/env python3
"""
score_video.py -- the one-hour version (renders/route6_bbc_1h.flac) as a score
video: the full score (full_score.py, engraved by MuseScore) two pages at a
time, the bar being played tinted, and a cursor that moves with the sound.
As Jerusalem's score_video.py (pieces/jerusalem/scripts), adapted to the hour.

The cursor: the hour plays the 5-minute render of arrange_endless.py
(L F N N  L F N N  L-fade) with its cycle "L F N N" copied in 23 more times
(make_loop.plan / source_sample).  So for every moment of the hour this finds
the moment of the render it plays, and from the render's own time line
(arrange_endless.seconds, the same tempo and breaths the notes were rendered
with) which bar and beat that is.  Inside a bar the cursor passes through the
note columns: MuseScore's segment positions (.spos), in order, one per written
note / rest start (checked: every measure has as many segments as starts).
The sound is heard 5 ms after the written beat (onset_cal), which is checked
here against the render's onsets (CHECK).

Sections: A = the arranged version 1st time (L), B = 2nd time (F), C = the
normal version (N, between repeat signs).

The video repeats too: the cycle lasts 145.6 s = 4368 frames at 30 fps, so the
frames of one cycle are encoded once and the copies are joined with FFmpeg's
concat (stream copy); the frames before and after are encoded on their own.
Every frame's content is checked to repeat before it is reused.

    python score_video.py [--height 2160] [--fps 30] [--preview START DUR]
      -> renders/video/route6_bbc_1h_score_<height>p.mp4 and .zip (with the score PDF)
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import zipfile
from fractions import Fraction
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "score"))
import arrange_endless as AE  # noqa: E402
import full_score as FS  # noqa: E402
import make_loop as ML  # noqa: E402

PAGE_DIR = ROOT / "score" / "pages"
OUT_DIR = ROOT / "renders" / "video"
AUDIO = ROOT / "renders" / "route6_bbc_1h.flac"
POS_SCALE = 300 / 14400          # .spos / .mpos units -> px of the 300 dpi PNG pages
HEAD_DX = 10                     # a segment's x is the note heads' left edge: aim at their middle
HEARD_S = 0.005                  # onset_cal puts every note's audible start 5 ms after its beat
INTRO = 3.0                      # the cover, before the sound
XFADE = 0.25                     # page turns
SECTION_OF = {"L": "A", "F": "B", "N": "C"}
FONT_MINCHO = "/System/Library/Fonts/ヒラギノ明朝 ProN.ttc"
EDWIN = Path("/Applications/MuseScore 4.app/Contents/Resources/fonts")


# --------------------------------------------------------------------------
# the score's geometry
# --------------------------------------------------------------------------
def _positions(path: Path):
    r = ET.parse(path).getroot()
    return [dict(x=float(e.get("x")) * POS_SCALE, y=float(e.get("y")) * POS_SCALE,
                 sx=float(e.get("sx")) * POS_SCALE, sy=float(e.get("sy")) * POS_SCALE,
                 page=int(e.get("page")) + 1) for e in r.find("elements")]


def score_geometry():
    """per written measure (full_score.measure_list order): page, box, and the
    x of each note column with its beat in the bar"""
    ms = sorted(_positions(PAGE_DIR / f"{FS.NAME}.mpos"), key=lambda m: (m["page"], m["y"], m["x"]))
    segs = _positions(PAGE_DIR / f"{FS.NAME}.spos")
    onsets = FS.onsets_per_measure()
    ml = FS.measure_list()
    assert len(ms) == len(ml), (len(ms), len(ml))
    out = []
    for i, m in enumerate(ms):
        cols = sorted(s["x"] for s in segs if s["page"] == m["page"] and abs(s["y"] - m["y"]) < 50
                      and m["x"] - 1 <= s["x"] < m["x"] + m["sx"] - 1)
        beats = onsets[i]
        assert len(cols) == len(beats), (i, ml[i], len(cols), len(beats))
        x0 = m["x"]
        if i == 0 or ms[i - 1]["page"] != m["page"]:       # not over the clefs and key signature
            x0 = max(x0, cols[0] - 25)
        out.append(dict(page=m["page"], x0=x0, x1=m["x"] + m["sx"], y0=m["y"] - 30, y1=m["y"] + m["sy"] + 30,
                        cols=[(float(b), x + HEAD_DX) for b, x in zip(beats, cols)]))
    return out


# --------------------------------------------------------------------------
# the cursor on the render's time line
# --------------------------------------------------------------------------
def render_keys(geo, first: int, sr: int):
    """keys (t s of the 5-minute render, page, x, measure index) for every
    note column the render plays"""
    seq = AE.SEQ
    ml = FS.measure_list()
    index = {(sec, b): i for i, (sec, _, b) in enumerate(ml)}
    keys = []
    for p, lvl in enumerate(seq):
        sec = SECTION_OF[lvl]
        bars = list(range(0, 20) if p == 0 else range(1, 20))
        if p == AE.FADE_PASS:
            bars = list(range(1, 1 + 4))
        for j, b in enumerate(bars):
            i = index[(sec, b)]
            g = geo[i]
            beat0 = AE.BAR1 + p * AE.LOOP + (b - 1) * 4 if b >= 1 else AE.BAR1 - 0.5
            for beat, x in g["cols"]:
                t = AE.seconds(beat0 + beat) + HEARD_S - first / sr
                keys.append((t, g["page"], x, i))
            nxt = index[(sec, bars[j + 1])] if j + 1 < len(bars) else None
            if nxt is None or geo[nxt]["page"] != g["page"]:      # to the barline before the page turns
                t = AE.seconds(beat0 + float(FS.bar_len(b))) + HEARD_S - first / sr - 1e-4
                keys.append((t, g["page"], g["x1"] - 8, i))
    keys.sort(key=lambda k: k[0])
    return keys


def spreads(n: int) -> list[tuple]:
    """two pages facing: 1-2, 3-4, ... (A's last page faces B's first); with an
    odd number of pages the last one (C's last) on its own"""
    return [tuple(p for p in (k, k + 1) if p <= n) for k in range(1, n + 1, 2)]


class Cursor:
    def __init__(self, keys, page_spread: dict):
        self.keys = keys
        self.t = np.array([k[0] for k in keys])
        self.turns = np.array([k1[0] for k0, k1 in zip(keys, keys[1:])
                               if page_spread[k0[1]] != page_spread[k1[1]]])

    def at(self, t: float):
        """(page, x, measure)"""
        i = int(np.searchsorted(self.t, t, side="right")) - 1
        i = min(max(i, 0), len(self.keys) - 1)
        k0 = self.keys[i]
        if i + 1 < len(self.keys) and self.keys[i + 1][1] == k0[1] and t > k0[0]:
            k1 = self.keys[i + 1]
            u = min(max((t - k0[0]) / max(k1[0] - k0[0], 1e-6), 0.0), 1.0)
            return k0[1], k0[2] + (k1[2] - k0[2]) * u, k0[3]
        return k0[1], k0[2], k0[3]


def check_timing(keys, sr: int):
    """the keys against the render's onsets: the offset that best lines up a
    note-onset envelope of renders/route6_bbc_endless.wav with the downbeats"""
    import soundfile as sf
    x, _ = sf.read(ROOT / "renders" / "route6_bbc_endless.wav", dtype="float32", always_2d=True)
    hop = 441
    m = np.abs(x).mean(axis=1)
    n = len(m) // hop
    e = np.sqrt((m[:n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)
    le = 20 * np.log10(e)
    env = np.maximum(0, np.diff(le, prepend=le[0]))
    fr = sr / hop
    best = None
    for off_ms in range(-60, 61, 2):
        c = 0.0
        for k in keys:
            j = int(round((k[0] + off_ms / 1000) * fr))
            if 0 <= j < n:
                c += env[j]
        if best is None or c > best[0]:
            best = (c, off_ms)
    print(f"CHECK: the note columns line up best with the render's onsets {best[1]:+d} ms from the keys "
          f"(+-10 ms is one hop of the envelope)")


# --------------------------------------------------------------------------
# drawing
# --------------------------------------------------------------------------
def load_pages() -> dict[int, Image.Image]:
    out = {}
    for f in PAGE_DIR.glob(f"{FS.NAME}-*.png"):
        im = Image.open(f)
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.split()[-1] if im.mode == "RGBA" else None)
        out[int(f.stem.rsplit("-", 1)[1])] = bg
    return out


def make_cover(size) -> Image.Image:
    w, h = size
    im = Image.new("RGB", size, "white")
    dr = ImageDraw.Draw(im)

    def font(style, pt, jp=None):
        path = jp or str(EDWIN / f"Edwin-{style}.otf")
        return ImageFont.truetype(path, int(pt * h / 4962))

    def centre(y, text, f):
        tw = dr.textlength(text, font=f)
        dr.text(((w - tw) / 2, y * h / 4962), text, font=f, fill=(0, 0, 0))
    m = int(0.05 * w)
    dr.rectangle([m, m, w - m, h - m], outline=(0, 0, 0), width=max(2, int(6 * h / 4962)))
    k = int(0.012 * w)
    dr.rectangle([m + k, m + k, w - m - k, h - m - k], outline=(0, 0, 0), width=max(1, int(2 * h / 4962)))
    centre(850, "ROUTE 6", font("Roman", 250))
    centre(1250, "6番道路", font("", 130, FONT_MINCHO))
    centre(1560, "Pokémon Black / White", font("Italic", 100))
    centre(1720, "Music by Shota Kageyama", font("Roman", 100))
    centre(2450, "FULL SCORE", font("Roman", 120))
    centre(2680, "Orchestral arrangement — one-hour version", font("Roman", 85))
    centre(2850, "the arranged version (1st and 2nd time)", font("Italic", 75))
    centre(2960, "and the normal version (the game's own parts, twice)", font("Italic", 75))
    centre(3070, "in turn", font("Italic", 75))
    centre(3330, "Score in C", font("Roman", 75))
    return im


class Renderer:
    def __init__(self, pages: dict[int, Image.Image], geo, height: int):
        self.geo = geo
        self.H = height
        self.W = height * 16 // 9
        pw0, ph0 = pages[1].size
        margin = round(height * 0.01)
        self.s = (height - 2 * margin) / ph0
        pw, ph = round(pw0 * self.s), round(ph0 * self.s)
        gap = round(height * 0.025)
        x_left = (self.W - 2 * pw - gap) // 2
        self.slot_x = [x_left, x_left + pw + gap]
        self.slot_y = margin
        self.margin_w = x_left
        self.spreads = spreads(max(pages))
        bg = (28, 28, 30)
        scaled = {p: np.asarray(im.resize((pw, ph), Image.LANCZOS)) for p, im in pages.items()}
        self.page_x = {}
        self.base = {}
        for sp in self.spreads:
            f = np.empty((self.H, self.W, 3), np.uint8)
            f[:] = bg
            xs = self.slot_x if len(sp) == 2 else [(self.W - pw) // 2]
            for slot, p in enumerate(sp):
                f[self.slot_y:self.slot_y + ph, xs[slot]:xs[slot] + pw] = scaled[p]
                self.page_x[p] = xs[slot]
            self.base[sp] = f
        self.page_spread = {p: sp for sp in self.spreads for p in sp}
        f = np.empty((self.H, self.W, 3), np.uint8)
        f[:] = bg
        xs = (self.W - pw) // 2
        f[self.slot_y:self.slot_y + ph, xs:xs + pw] = np.asarray(make_cover(pages[1].size).resize((pw, ph), Image.LANCZOS))
        self.title = f
        self.bar_tint = np.array([1.0, 0.93, 0.70])
        self.cursor_rgb = np.array([215.0, 45.0, 35.0])

    def sx(self, p: int, x: float) -> float:
        return self.page_x[p] + x * self.s

    def sy(self, y: float) -> float:
        return self.slot_y + y * self.s

    def frame(self, state) -> np.ndarray:
        p, xc, i = state
        f = self.base[self.page_spread[p]].copy()
        g = self.geo[i]
        ya, yb = int(round(self.sy(g["y0"]))), int(round(self.sy(g["y1"])))
        xa, xb = int(round(self.sx(p, g["x0"]))), int(round(self.sx(p, g["x1"])))
        reg = f[ya:yb, xa:xb].astype(np.float32)
        f[ya:yb, xa:xb] = (reg * self.bar_tint).astype(np.uint8)
        xs = self.sx(p, xc)
        half = max(self.H / 2160 * 3.0, 1.2)
        alpha = 0.85
        for dx in range(-int(half) - 2, int(half) + 3):
            c = int(np.floor(xs)) + dx
            cov = min(max(half + 0.5 - abs(c + 0.5 - xs), 0.0), 1.0) * alpha
            if cov > 0 and 0 <= c < self.W:
                col = f[ya:yb, c].astype(np.float32)
                f[ya:yb, c] = (col * (1 - cov) + self.cursor_rgb * cov).astype(np.uint8)
        return f


# --------------------------------------------------------------------------
# the hour's frames
# --------------------------------------------------------------------------
class Timeline:
    def __init__(self, fps: int):
        self.fps = fps
        self.pl = ML.plan(60, verbose=False)
        self.sr = self.pl["sr"]
        import soundfile as sf
        self.audio_len = sf.info(str(AUDIO)).frames / self.sr
        assert sf.info(str(AUDIO)).frames == self.pl["total"], "the hour was made with another plan"
        self.geo = score_geometry()
        self.keys = render_keys(self.geo, self.pl["first"], self.sr)
        n_pages = max(g["page"] for g in self.geo)
        self.page_spread = {p: sp for sp in spreads(n_pages) for p in sp}
        self.cur = Cursor(self.keys, self.page_spread)
        self.first_t = self.keys[0][0]
        self.total = INTRO + self.audio_len
        self.n = int(round(self.total * fps))
        self.cycle_frames = self.pl["P"] * fps / self.sr

    def src_t(self, ta: float) -> float:
        """the render's time that the hour plays at its time ta (s)"""
        o = int(round(ta * self.sr))
        return ML.source_sample(o, self.pl) / self.sr

    def state(self, fi: int):
        """everything a frame shows, hashable: (kind, ...)"""
        tv = fi / self.fps
        ta = tv - INTRO
        fade_in = round(min(tv / 0.6, 1.0), 3)
        tail = self.total - tv
        fade_out = round(max(min(tail / 2.0, 1.0), 0.0), 3)
        if ta < self.first_t - 0.6:
            mix = None
            if ta > self.first_t - 0.6 - XFADE:
                mix = (self.cur.at(self.first_t), round((ta - (self.first_t - 0.6 - XFADE)) / XFADE, 4))
            return ("title", fade_in, mix)
        ts = self.src_t(max(ta, 0.0))
        ts = max(ts, self.first_t)
        st = self._round(self.cur.at(ts))
        blend = None
        j = int(np.searchsorted(self.cur.turns, ts, side="right"))     # the next page turn
        if j < len(self.cur.turns):
            tt = float(self.cur.turns[j])
            # ... if the hour gets there without a jump back (the copies' seam)
            if tt - XFADE < ts < tt and abs(self.src_t(ta + (tt - ts)) - tt) < 1e-3:
                blend = (self._round(self.cur.at(tt)), round((ts - (tt - XFADE)) / XFADE, 2))
        return ("score", st, blend, fade_out)

    @staticmethod
    def _round(s):
        """0.1 px of the 300 dpi page (0.04 px of the 4K frame): the copies of the
        cycle, a whole number of samples apart, round to the same frames"""
        return (s[0], round(s[1], 1), s[2])


def draw(rnd: Renderer, st) -> np.ndarray:
    if st[0] == "title":
        _, fade_in, mix = st
        f = (rnd.title * fade_in).astype(np.uint8)
        if mix:
            sc, u = mix
            f = (f * (1 - u) + rnd.frame(sc) * u).astype(np.uint8)
        return f
    _, sc, blend, fade_out = st
    f = rnd.frame(sc)
    if blend:
        sc2, u = blend
        f = (f * (1 - u) + rnd.frame(sc2) * u).astype(np.uint8)
    if fade_out < 1.0:
        f = (f * fade_out).astype(np.uint8)
    return f


def encode(rnd: Renderer, states: list, out: Path, fps: int, crf: int):
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{rnd.W}x{rnd.H}", "-r", str(fps), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-tune", "stillimage",
           "-pix_fmt", "yuv420p", "-r", str(fps), str(out)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    last, last_f = None, None
    for k, st in enumerate(states):
        if st != last:
            last_f, last = draw(rnd, st), st
        ff.stdin.write(last_f.tobytes())
        if k % (fps * 20) == 0:
            print(f"    {out.name}: {k / fps:6.1f} / {len(states) / fps:.1f} s", flush=True)
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError(f"ffmpeg failed for {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--height", type=int, default=2160)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--preview", nargs=2, type=float, metavar=("START", "DUR"),
                    help="only these seconds of the hour, encoded directly (with sound)")
    args = ap.parse_args()
    fps = args.fps
    tl = Timeline(fps)
    check_timing(tl.keys, tl.sr)
    rnd = Renderer(load_pages(), tl.geo, args.height)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    work = OUT_DIR / "parts"
    work.mkdir(exist_ok=True)
    name = f"route6_bbc_1h_score_{args.height}p"

    if args.preview:
        t0, dur = args.preview
        f0, f1 = int(t0 * fps), int((t0 + dur) * fps)
        states = [tl.state(fi) for fi in range(f0, f1)]
        silent = work / "preview_v.mp4"
        encode(rnd, states, silent, fps, args.crf)
        out = OUT_DIR / f"preview_{int(t0)}s.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(AUDIO),
                        "-filter_complex", f"[1:a]atrim=start={max(t0 - INTRO, 0):.3f},asetpts=PTS-STARTPTS,"
                        f"adelay={int(max(INTRO - t0, 0) * 1000)}:all=1,apad[a]",
                        "-map", "0:v", "-map", "[a]", "-shortest", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                        str(out)], check=True)
        print("wrote", out)
        return

    # --- every frame's content, then the repeating stretch
    NP = tl.cycle_frames
    assert abs(NP - round(NP)) < 1e-9, NP
    NP = int(round(NP))
    print(f"{tl.n} frames ({tl.total:.1f} s), cycle {NP} frames")
    states = [tl.state(fi) for fi in range(tl.n)]
    f0 = next(f for f in range(tl.n - 2 * NP) if states[f:f + NP] == states[f + NP:f + 2 * NP])
    M = 1
    while f0 + (M + 1) * NP <= tl.n and states[f0 + M * NP:f0 + (M + 1) * NP] == states[f0:f0 + NP]:
        M += 1
    fT = f0 + M * NP
    print(f"head frames 0-{f0}, the cycle {f0}-{f0 + NP} x {M}, tail {fT}-{tl.n} "
          f"({(f0 + NP + tl.n - fT) / fps:.0f} s of video to encode)")

    parts = [("head", states[:f0]), ("cycle", states[f0:f0 + NP]), ("tail", states[fT:])]
    files = {}
    for tag, sts in parts:
        files[tag] = work / f"{name}_{tag}.mp4"
        print(f"  encoding {tag} ({len(sts)} frames)")
        encode(rnd, sts, files[tag], fps, args.crf)
    lst = work / f"{name}_concat.txt"
    lst.write_text("".join(f"file '{files[t]}'\n" for t in ["head"] + ["cycle"] * M + ["tail"]))
    out = OUT_DIR / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-i", str(AUDIO), "-filter_complex", f"[1:a]adelay={int(INTRO * 1000)}:all=1,apad[a]",
                    "-map", "0:v", "-map", "[a]", "-shortest", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", str(out)], check=True)
    print("wrote", out, f"{out.stat().st_size / 1e6:.0f} MB")
    z = out.with_suffix(".zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(out, out.name)
        zf.write(ROOT / "score" / f"{FS.NAME}.pdf", f"{FS.NAME}.pdf")
    print("wrote", z, f"{z.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
