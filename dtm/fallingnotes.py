#!/usr/bin/env python3
"""
fallingnotes.py -- a falling-notes piano video: the notes fall onto an 88-key keyboard as glowing
outlined bars, the keys light up as they are played, sparks rise from the struck keys, and a line
of light runs along the top of the keyboard.  Drawn frame by frame from the notes (no Synthesia,
no screen capture), so the picture is exactly in time with the mix it is muxed with.

    from fallingnotes import render, midi_notes
    render(notes, "mix.wav", "out.mp4", fade=(340.1, 360.1))

notes: (start s, end s, pitch, velocity, hand) -- hand 0 is drawn pale gold with white keys,
hand 1 deeper gold with gold keys.  Frames are drawn in parallel, each worker piping its share to
its own ffmpeg (H.264); the pieces are joined and the audio added (AAC 320 kbps).

    python fallingnotes.py OUT.mp4 AUDIO.wav MIDI[:L] [MIDI[:L] ...] [--still T]
      MIDI:L   that file's notes drawn as the left hand (default: right)
      --still  write one frame at T seconds as OUT.png instead (to check the look)
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mido
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

W, H, FPS = 1920, 1080, 60
LO, HI = 21, 108                  # A0-C8
KEY_TOP = 612                     # y of the keyboard's top edge; the notes fall above it
WHITE_H, BLACK_H = 200, 126
SPEED = 450.0                     # px a second: a note is in sight for KEY_TOP / SPEED = 1.36 s
NOTE_W = {False: 0.56, True: 0.50}   # bar width / white-key width, for white and black keys
RADIUS = 6
HANDS = {0: dict(note=(1.00, 0.88, 0.60), key=(1.00, 0.97, 0.90)),
         1: dict(note=(1.00, 0.70, 0.22), key=(1.00, 0.76, 0.28))}
SPARK_HOT, SPARK_COOL = np.array([1.0, 0.93, 0.80]), np.array([1.0, 0.55, 0.18])
LINE = np.array([1.0, 0.50, 0.15])
BLACK_PC = {1, 3, 6, 8, 10}
BLACK_OFF = {1: -0.10, 3: 0.10, 6: -0.12, 8: 0.0, 10: 0.12}
LIFE_MAX = 1.6
GRAVITY = 70.0                    # px/s^2, slowing the rising sparks


def midi_notes(path: Path) -> list[tuple[float, float, int, int]]:
    """(start s, end s, pitch, velocity) of every note in a MIDI file"""
    out, held, t = [], {}, 0.0
    for msg in mido.MidiFile(path):
        t += msg.time
        if msg.type == "note_on" and msg.velocity > 0:
            held.setdefault((msg.channel, msg.note), []).append((t, msg.velocity))
        elif msg.type in ("note_on", "note_off") and held.get((msg.channel, msg.note)):
            s, v = held[(msg.channel, msg.note)].pop(0)
            out.append((s, t, msg.note, v))
    return sorted(out)


# ------------------------------------------------------------------------------------------------
def layout() -> tuple[dict, float]:
    """pitch -> (x0, x1, black) in px"""
    ww = W / 52
    keys, wi = {}, 0
    for p in range(LO, HI + 1):
        if p % 12 in BLACK_PC:
            c, bw = (wi + BLACK_OFF[p % 12]) * ww, 0.58 * ww
            keys[p] = (c - bw / 2, c + bw / 2, True)
        else:
            keys[p] = (wi * ww, (wi + 1) * ww, False)
            wi += 1
    return keys, ww


KEYS, WW = layout()
CX = {p: (a + b) / 2 for p, (a, b, _) in KEYS.items()}


def statics() -> dict:
    """the parts of the picture that do not move: the keyboard (unlit), its shading, the lanes"""
    yy = np.linspace(0, 1, WHITE_H)[:, None]
    white = 0.80 + 0.14 * np.clip(yy / 0.85, 0, 1) - 0.30 * np.clip((yy - 0.93) / 0.07, 0, 1)
    shade_w = np.repeat(white, W, 1)
    for p, (x0, x1, black) in KEYS.items():
        if not black:
            shade_w[:, int(round(x0))] = 0.25          # the gap between white keys
    yb = np.linspace(0, 1, BLACK_H)[:, None]
    shade_b = 0.6 + 0.4 * np.clip((yb - 0.80) / 0.2, 0, 1) * (yb < 0.94)  # a lit front edge
    keys = np.repeat(shade_w[:, :, None], 3, 2) * 0.66      # dim, so that the lit keys stand out
    for p, (x0, x1, black) in KEYS.items():
        if black:
            a, b = int(round(x0)), int(round(x1))
            keys[:BLACK_H, a:b] = (0.05 * shade_b)[:, :, None] + 0.02
    lanes = np.zeros((KEY_TOP, W, 3), np.float32)
    for p in range(LO, HI + 1):
        if p % 12 in (0, 5):                          # a faint line at each C and F
            x = int(round(KEYS[p][0]))
            lanes[:, x] = 0.045 if p % 12 == 0 else 0.025
    under = np.zeros((H - KEY_TOP - WHITE_H, W, 3), np.float32)
    under[:] = (0.05 * np.exp(-np.linspace(0, 4, len(under))))[:, None, None]
    return dict(keys=keys.astype(np.float32), shade_w=shade_w.astype(np.float32),
                shade_b=shade_b.astype(np.float32), lanes=lanes, under=under)


def sparks(notes, seed: int = 7) -> dict:
    """every spark of the piece, sorted by birth: a burst as a key is struck, a few more while held"""
    rng = np.random.default_rng(seed)
    cols = {k: [] for k in ("birth", "x0", "vx", "vy", "life", "amp", "freq", "phase", "bright")}
    for s, e, p, v, hand in notes:
        if p not in KEYS:
            continue
        vel = v / 127
        nb, dur = int(8 + 16 * vel), min(e - s, 0.8)
        nh = int(dur * 40)
        n = nb + nh
        cols["birth"].append(np.concatenate([s + rng.uniform(0, 0.03, nb), s + rng.uniform(0, dur, nh)]))
        cols["x0"].append(CX[p] + rng.uniform(-0.35, 0.35, n) * WW)
        cols["vx"].append(rng.normal(0, 22, n))
        cols["vy"].append(-rng.uniform(80, 320, n) * (0.6 + 0.4 * vel))
        cols["life"].append(rng.uniform(0.5, LIFE_MAX, n))
        cols["amp"].append(rng.uniform(3, 22, n))
        cols["freq"].append(rng.uniform(0.8, 2.5, n))
        cols["phase"].append(rng.uniform(0, 2 * np.pi, n))
        cols["bright"].append(rng.uniform(0.5, 1.0, n) * (0.6 + 0.4 * vel) * 1.6)
    a = {k: np.concatenate(v).astype(np.float32) for k, v in cols.items()}
    o = np.argsort(a["birth"], kind="stable")
    return {k: v[o] for k, v in a.items()}


# ------------------------------------------------------------------------------------------------
class Painter:
    def __init__(self, notes, fade):
        self.notes = sorted(n for n in notes if n[2] in KEYS)
        self.starts = np.array([n[0] for n in self.notes])
        self.maxdur = max(n[1] - n[0] for n in self.notes)
        self.st = statics()
        self.sp = sparks(self.notes)
        self.fade = fade

    def frame(self, t: float) -> np.ndarray:
        st = self.st
        i0 = np.searchsorted(self.starts, t - self.maxdur)
        i1 = np.searchsorted(self.starts, t + KEY_TOP / SPEED)
        vis = [n for n in self.notes[i0:i1] if n[1] > t]
        on = [n for n in vis if n[0] <= t]

        # the falling notes: outlined bars with a faint fill
        img = Image.new("RGB", (W, KEY_TOP))
        d = ImageDraw.Draw(img)
        for s, e, p, v, hand in vis:
            x0, x1, black = KEYS[p]
            w = NOTE_W[black] * WW
            cx = (x0 + x1) / 2
            yb = KEY_TOP - (s - t) * SPEED
            yt = KEY_TOP - (e - t) * SPEED + 2
            if yb - yt < 8:
                yt = yb - 8
            playing = s <= t
            b = 1.0 if playing else 0.70 + 0.30 * v / 127
            c = np.array(HANDS[hand]["note"])
            d.rounded_rectangle([cx - w / 2, yt, cx + w / 2, yb + (RADIUS if playing else 0)], RADIUS,
                                fill=tuple(int(x) for x in c * (0.22 if playing else 0.10) * 255),
                                outline=tuple(int(x) for x in c * b * 255), width=2)
        notes = np.asarray(img, np.float32) / 255

        # the keyboard, the played keys lit
        keys = st["keys"].copy()
        glow_keys = np.zeros_like(keys)
        lit = {}
        for s, e, p, v, hand in on:
            if v >= lit.get(p, (0, 0))[0]:
                lit[p] = (v, hand)
        for p, (v, hand) in sorted(lit.items(), key=lambda e: KEYS[e[0]][2]):     # white keys first
            x0, x1, black = KEYS[p]
            a, b = int(round(x0)) + (0 if black else 1), int(round(x1))
            c = np.array(HANDS[hand]["key"], np.float32) * (0.75 + 0.25 * v / 127)
            if black:
                keys[:BLACK_H, a:b] = (0.45 + 0.55 * st["shade_b"])[:, :, None] * c
                glow_keys[:BLACK_H, a:b] = c * 0.40
            else:
                keys[:, a:b] = st["shade_w"][:, a:b, None] * c
                glow_keys[:, a:b] = c * 0.30
        for p, (x0, x1, black) in KEYS.items():          # black keys back over lit white keys
            if black and p not in lit:
                a, b = int(round(x0)), int(round(x1))
                keys[:BLACK_H, a:b] = st["keys"][:BLACK_H, a:b]

        # light: the line along the keyboard, the sparks
        light = np.zeros((H, W, 3), np.float32)
        xs = np.arange(W, dtype=np.float32)
        inten = np.full(W, 0.28, np.float32)
        for p, (v, hand) in lit.items():
            inten += 1.1 * (v / 127) * np.exp(-((xs - CX[p]) / 45) ** 2)
        col = LINE[None, :] * inten[:, None] + np.clip(inten - 0.7, 0, None)[:, None] * 0.7
        light[KEY_TOP - 2:KEY_TOP + 2] = col[None]
        sp = self.sp
        j0, j1 = np.searchsorted(sp["birth"], t - LIFE_MAX), np.searchsorted(sp["birth"], t, "right")
        age = t - sp["birth"][j0:j1]
        k = age < sp["life"][j0:j1]
        if k.any():
            g = {n: v[j0:j1][k] for n, v in sp.items()}
            a = age[k]
            x = g["x0"] + g["vx"] * a + g["amp"] * np.sin(2 * np.pi * g["freq"] * a + g["phase"]) * np.minimum(1, 3 * a)
            y = KEY_TOP - 3 + g["vy"] * a + 0.5 * GRAVITY * a * a
            f = a / g["life"]
            alpha = g["bright"] * (1 - f) ** 1.6 * np.minimum(1, a / 0.02)
            m = (x >= 1) & (x < W - 1) & (y >= 1) & (y < H - 1)
            x, y, alpha, f = x[m].astype(np.int32), y[m].astype(np.int32), alpha[m], f[m]
            c = (SPARK_HOT[None] * (1 - f[:, None]) + SPARK_COOL[None] * f[:, None]) * alpha[:, None]
            flat = light.reshape(-1, 3)
            for dx, dy, w in ((0, 0, 1.0), (1, 0, 0.5), (0, 1, 0.5), (1, 1, 0.3), (-1, 0, 0.2), (0, -1, 0.2)):
                np.add.at(flat, (y + dy) * W + x + dx, (c * w).astype(np.float32))

        # the picture, and its bloom
        out = np.empty((H, W, 3), np.float32)
        out[:KEY_TOP] = st["lanes"] + notes
        out[KEY_TOP:KEY_TOP + WHITE_H] = keys
        out[KEY_TOP + WHITE_H:] = st["under"]
        out += light
        emit = light
        emit[:KEY_TOP] += notes
        emit[KEY_TOP:KEY_TOP + WHITE_H] += glow_keys
        small = emit.reshape(H // 4, 4, W // 4, 4, 3).mean((1, 3))
        bloom = 0.9 * gaussian_filter(small, (2.5, 2.5, 0)) + 0.6 * gaussian_filter(small, (9, 9, 0))
        up = np.stack([np.asarray(Image.fromarray(bloom[:, :, c]).resize((W, H), Image.BILINEAR))
                       for c in range(3)], 2)
        out += up
        b = 1.0
        if t < 0.4:
            b = t / 0.4
        if self.fade and t > self.fade[0]:
            b = max(0.0, 1 - (t - self.fade[0]) / (self.fade[1] - self.fade[0])) ** 1.5
        return (np.clip(out * b, 0, 1) * 255 + 0.5).astype(np.uint8)


_P: Painter | None = None


def _init(notes, fade):
    global _P
    _P = Painter(notes, fade)


def _segment(args) -> str:
    f0, f1, path = args
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "19", "-pix_fmt", "yuv420p", "-threads", "2", path], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        ff.stdin.write(_P.frame(f / FPS).tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError(f"ffmpeg failed on frames {f0}-{f1}")
    return path


def render(notes, audio: str | Path, out: str | Path, fade=None, workers: int | None = None,
           seg_s: float = 15.0) -> None:
    info = sf.info(str(audio))
    n = int(math.ceil(info.duration * FPS))
    workers = workers or max(1, (os.cpu_count() or 4) - 2)
    with tempfile.TemporaryDirectory() as tmp:
        step = int(seg_s * FPS)
        segs = [(f, min(n, f + step), str(Path(tmp) / f"seg{f // step:04d}.mp4")) for f in range(0, n, step)]
        with ProcessPoolExecutor(workers, initializer=_init, initargs=(notes, fade)) as ex:
            for i, p in enumerate(ex.map(_segment, segs)):
                print(f"  {i + 1}/{len(segs)} segments", flush=True)
        lst = Path(tmp) / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for _, _, p in segs))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                        "-shortest", "-movflags", "+faststart", str(out)], check=True)


def still(notes, t: float, out: str | Path, fade=None) -> None:
    Image.fromarray(Painter(notes, fade).frame(t)).save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("audio")
    ap.add_argument("midi", nargs="+")
    ap.add_argument("--still", type=float)
    a = ap.parse_args()
    notes = []
    for m in a.midi:
        path, _, hand = m.partition(":")
        notes += [(s, e, p, v, 1 if hand.upper() == "L" else 0) for s, e, p, v in midi_notes(Path(path))]
    if a.still is not None:
        still(notes, a.still, Path(a.out).with_suffix(".png"))
    else:
        render(notes, a.audio, a.out)


if __name__ == "__main__":
    main()
