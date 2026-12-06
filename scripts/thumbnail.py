"""YouTube thumbnails for the score video (1280 x 720).

Only the piece: the title and the composer, no other words.
  a  dawn over green hills ("England's green and pleasant land",
     "Bring me my bow of burning gold"), drawn here from noise
  b  dark, the finale page of the arranged score tilted on the right
  c  a cream title page with a strip of the finale

Drawn at 2x and saved as JPEG under renders/video/. The score is page 8 of the
arranged score (score/pages, made by arranged_score.py), with the bar tint and
the red cursor as in the video.

    python scripts/thumbnail.py            # all variants
    python scripts/thumbnail.py a          # some of them
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter, gaussian_filter1d

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "renders" / "video"
W, H = 2560, 1440                         # drawn at 2x
SUPP = Path("/System/Library/Fonts/Supplemental")

TITLE = "JERUSALEM"
COMPOSER = "C. HUBERT H. PARRY"
TINT = np.array([1.0, 0.93, 0.70])        # as in the video
GOLD = (232, 196, 120)
CREAM = (250, 244, 230)

PAGE, BAR = 8, 39                         # "Till we have built Jerusalem", Tempo I


def serif(size):
    return ImageFont.truetype(str(SUPP / "Bodoni 72.ttc"), int(size), index=0)


def fit(text, width, start=420):
    """The largest serif whose text is at most width wide."""
    dr = ImageDraw.Draw(Image.new("L", (1, 1)))
    size = start
    while size > 10 and dr.textlength(text, font=serif(size)) > width:
        size -= 2
    return serif(size)


def spaced(dr, xy, text, f, fill, track=0.0, anchor="l"):
    """Text with letter spacing (track as a fraction of the font size)."""
    x, y = xy
    widths = [dr.textlength(c, font=f) for c in text]
    total = sum(widths) + track * f.size * (len(text) - 1)
    if anchor == "m":
        x -= total / 2
    for c, cw in zip(text, widths):
        dr.text((x, y), c, font=f, fill=fill)
        x += cw + track * f.size
    return total


def shadowed_text(cv, xy, text, f, fill, shadow=(0, 0, 0), alpha=0.45, blur=18, track=0.0, anchor="l"):
    """Text over a soft blurred shadow, so it reads on any background."""
    sh = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    spaced(ImageDraw.Draw(sh), xy, text, f, shadow + (int(255 * alpha),), track, anchor)
    cv.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    return spaced(ImageDraw.Draw(cv), xy, text, f, fill, track, anchor)


class Score:
    def __init__(self):
        import score_video as sv
        self.src = sv.EngravedSource()
        self.page = np.asarray(self.src.pages[PAGE]).astype(np.float32)
        _, x0, x1, y0, y1 = self.src.bars[BAR]
        self.bar = (x0, x1, y0, y1)
        xs = sorted(k[2] for k in self.src.keys if k[4] == BAR and k[1] == PAGE)
        self.cursor_x = xs[len(xs) // 2] if xs else (x0 + x1) / 2

    def crop(self, box, size, cursor_px=6.0):
        """Page region box=(x0, y0, x1, y1) in page px, resized to size, with
        the bar tint and the cursor (cursor_px wide in output px)."""
        img = self.page.copy()
        x0, x1, y0, y1 = (int(round(v)) for v in self.bar)
        img[y0:y1, x0:x1] *= TINT
        im = Image.fromarray(img.clip(0, 255).astype(np.uint8))
        bx0, by0, bx1, by1 = box
        out = im.crop(box).resize(size, Image.LANCZOS)
        s = size[0] / (bx1 - bx0)
        cx = (self.cursor_x - bx0) * s
        ya, yb = (y0 - by0) * s, (y1 - by0) * s
        line = Image.new("RGBA", size, (0, 0, 0, 0))
        ImageDraw.Draw(line).rectangle([cx - cursor_px / 2, max(ya, 0), cx + cursor_px / 2, min(yb, size[1])],
                                       fill=(215, 45, 35, 220))
        out = out.convert("RGBA")
        out.alpha_composite(line)
        return out.convert("RGB")


def gradient(size, top, bottom):
    w, h = size
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, np.float32)[None, None] * (1 - t) + np.array(bottom, np.float32)[None, None] * t
    return Image.fromarray(np.broadcast_to(a, (h, w, 3)).astype(np.uint8))


def paste_card(canvas, card, xy, angle, shadow=40, blur=28):
    """Paste card rotated by angle with a soft drop shadow; xy is the top-left
    of the rotated bounding box."""
    rot = card.convert("RGBA").rotate(angle, resample=Image.BICUBIC, expand=True)
    mask = rot.split()[-1]
    sh = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    sh.putalpha(mask.point(lambda v: int(v * 0.6)))
    pad = blur * 3
    big = Image.new("RGBA", (rot.width + 2 * pad, rot.height + 2 * pad), (0, 0, 0, 0))
    big.paste(sh, (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(blur))
    x, y = xy
    canvas.alpha_composite(big, (x - pad + shadow // 2, y - pad + shadow))
    canvas.alpha_composite(rot, (x, y))


# -------------------------------------------------------------- the landscape

def noise1d(n, knots, rng, smooth):
    v = rng.normal(size=knots)
    y = np.interp(np.linspace(0, knots - 1, n), np.arange(knots), v)
    y = gaussian_filter1d(y, smooth, mode="nearest")
    return (y - y.mean()) / (y.std() + 1e-9)


def noise2d(w, h, cell, rng, octaves=5, stretch=1.0):
    """Fractal value noise in 0..1; cell is the largest feature in px."""
    out = np.zeros((h, w), np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        c = cell / 2 ** o
        gw, gh = max(2, int(w / (c * stretch)) + 2), max(2, int(h / c) + 2)
        g = Image.fromarray(rng.random((gh, gw)).astype(np.float32), mode="F")
        out += amp * np.asarray(g.resize((w, h), Image.BICUBIC))
        total += amp
        amp *= 0.5
    out /= total
    return (out - out.min()) / (out.max() - out.min())


def ramp(t, stops):
    """Piecewise-linear colour ramp; stops = [(t, (r, g, b)), ...]."""
    ts = np.array([s[0] for s in stops])
    cs = np.array([s[1] for s in stops], np.float32)
    return np.stack([np.interp(t, ts, cs[:, k]) for k in range(3)], -1)


def smoothstep(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def dawn(seed=7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    t = Y / H
    sx, sy = 0.70 * W, 0.640 * H                                # the sun, just over the far hills
    sky = ramp(t, [(0.00, (22, 30, 62)), (0.22, (52, 56, 104)), (0.42, (138, 104, 136)),
                   (0.54, (222, 146, 112)), (0.64, (252, 204, 138)), (0.75, (255, 226, 168))])
    d = np.hypot((X - sx) / W, (Y - sy) / W)
    glow = 0.95 * np.exp(-(d / 0.045) ** 2) + 0.55 * np.exp(-d / 0.16) + 0.20 * np.exp(-d / 0.45)
    sky += glow[..., None] * np.array([255, 214, 150], np.float32) * 0.75
    # rays
    ang = np.arctan2(Y - sy, X - sx)
    rays = noise1d(2048, 90, rng, 3.0)
    r = np.interp((ang + np.pi) / (2 * np.pi) * 2047, np.arange(2048), rays)
    rays_a = np.clip(r - 0.3, 0, None) * 0.045 * np.exp(-d / 0.35) * (Y < sy)
    sky += rays_a[..., None] * np.array([255, 225, 170], np.float32)
    # clouds, long and thin, lit from below near the sun
    n = noise2d(W, H, 420, rng, octaves=5, stretch=3.2)
    band = smoothstep(0.10, 0.22, t) * (1 - smoothstep(0.44, 0.56, t))
    ca = smoothstep(0.52, 0.78, n) * band * 0.75
    near = np.exp(-d / 0.30)
    ccol = (ramp(t, [(0.0, (70, 66, 112)), (0.30, (150, 108, 140)), (0.5, (236, 150, 118))])
            + near[..., None] * np.array([90, 70, 30], np.float32))
    edge = np.clip(gaussian_filter(ca, 3) - gaussian_filter(np.roll(ca, -10, axis=0), 3), 0, 1)
    ccol += edge[..., None] * np.array([255, 200, 140], np.float32) * 1.5
    img = sky * (1 - ca[..., None]) + ccol * ca[..., None]
    haze_col = np.array([250, 206, 150], np.float32)
    # hills, far to near: (ridge height, amplitude, knots, colour, haze)
    layers = [(0.650, 0.020, 9, (100, 138, 92), 0.58),
              (0.700, 0.032, 7, (84, 138, 66), 0.40),
              (0.765, 0.040, 6, (64, 124, 50), 0.22),
              (0.850, 0.048, 5, (44, 100, 38), 0.08),
              (0.950, 0.050, 4, (24, 62, 28), 0.0)]
    xs = np.arange(W)
    for i, (base, amp, knots, col, haze) in enumerate(layers):
        ridge = H * (base - amp * noise1d(W, knots, rng, W / knots / 2.2)
                     - 0.004 * noise1d(W, knots * 6, rng, W / knots / 14))
        below = Y - ridge[None, :]
        a = np.clip(below + 0.5, 0, 1)
        depth = np.clip(below / (0.25 * H), 0, 1)
        c = np.array(col, np.float32) * (1 - 0.25 * depth[..., None])
        tex = noise2d(W, H, 160, rng, octaves=4) - 0.5        # fields and hedges, faintly
        c *= 1 + 0.10 * tex[..., None] * (1 - haze)
        c = c * (1 - haze) + haze_col * haze
        facing = np.exp(-((xs - sx) / (0.30 * W)) ** 2)[None, :]
        rim = np.exp(-np.clip(below, 0, None) / (5 + 6 * haze)) * (0.55 + 0.45 * facing) * (1 - 0.4 * i / 4)
        c += rim[..., None] * np.array([255, 210, 140], np.float32) * 0.55
        img = img * (1 - a[..., None]) + c * a[..., None]
        if i + 1 < len(layers):                                 # mist in the valley before the next hills
            nb = layers[i + 1][0] * H
            mist = 0.30 * np.exp(-((Y - (nb - 0.012 * H)) / (0.035 * H)) ** 2) * (1 - 0.15 * i) * a
            img = img * (1 - mist[..., None]) + haze_col * mist[..., None]
    vig = 1 - 0.28 * smoothstep(0.35, 0.95, np.hypot((X - W / 2) / W, (Y - H / 2) / H) * 1.6)
    img *= vig[..., None]
    return img.clip(0, 255).astype(np.uint8)


def variant_a(_sc=None) -> Image.Image:
    """Dawn over green hills, the title in the sky."""
    cv = Image.fromarray(dawn()).convert("RGBA")
    f = fit(TITLE, 1700)
    dr = ImageDraw.Draw(cv)
    l, t, r, b = dr.textbbox((0, 0), TITLE, font=f)
    y = 150
    shadowed_text(cv, ((W - (r - l)) / 2 - l, y - t), TITLE, f, CREAM, shadow=(10, 12, 30), alpha=0.55, blur=22)
    y += (b - t) + 70
    shadowed_text(cv, (W / 2, y), COMPOSER, serif(62), CREAM, shadow=(10, 12, 30), alpha=0.6, blur=10,
                  track=0.32, anchor="m")
    return cv.convert("RGB")


# ----------------------------------------------------------- the score ones

def variant_b(sc: "Score") -> Image.Image:
    """Dark: the title on the left, the finale page tilted on the right."""
    cv = gradient((W, H), (18, 26, 42), (8, 12, 22)).convert("RGBA")
    box = (1300, 110, 3420, 2760)                        # bars 38-41, piccolo to percussion
    cw = 1500
    card = sc.crop(box, (cw, round(cw * (box[3] - box[1]) / (box[2] - box[0]))), cursor_px=7)
    paste_card(cv, card, (1130, 70), angle=-4)
    dr = ImageDraw.Draw(cv)
    x = 120
    f = fit(TITLE, 1040)
    l, t, r, b = dr.textbbox((0, 0), TITLE, font=f)
    y = (H - (b - t)) / 2 - 90
    dr.text((x - l, y - t), TITLE, font=f, fill=GOLD)
    y += (b - t) + 45
    dr.line([x, y, x + 1040, y], fill=GOLD, width=4)
    y += 55
    spaced(dr, (x, y), COMPOSER, serif(58), (225, 228, 235), track=0.22)
    return cv.convert("RGB")


def variant_c(sc: "Score") -> Image.Image:
    """Classic: a cream title page, a strip of the finale below."""
    cream = (246, 241, 229)
    cv = Image.new("RGBA", (W, H), cream + (255,))
    dr = ImageDraw.Draw(cv)
    ink = (28, 26, 24)
    m = 70
    dr.rectangle([m, m, W - m, H - m], outline=ink, width=6)
    dr.rectangle([m + 22, m + 22, W - m - 22, H - m - 22], outline=ink, width=2)
    f = fit(TITLE, 1800)
    l, t, r, b = dr.textbbox((0, 0), TITLE, font=f)
    y = 200
    dr.text(((W - (r - l)) / 2 - l, y - t), TITLE, font=f, fill=ink)
    y += (b - t) + 70
    spaced(dr, (W / 2, y), COMPOSER, serif(62), ink, track=0.28, anchor="m")
    box = (1330, 170, 3130, 870)                         # a strip of the finale
    sw = W - 2 * (m + 22) - 4
    strip = sc.crop(box, (sw, round(sw * (box[3] - box[1]) / (box[2] - box[0]))), cursor_px=10)
    sy0 = 800
    sh_ = H - m - 22 - 2 - sy0
    arr = np.asarray(strip.crop((0, 0, sw, sh_))).astype(np.float32)
    fade = np.clip(np.linspace(0, 1, sh_)[:, None, None] / 0.25, 0, 1)
    arr = arr * fade + np.array(cream, np.float32) * (1 - fade)
    cv.paste(Image.fromarray(arr.astype(np.uint8)), (m + 22 + 2, sy0))
    return cv.convert("RGB")


VARIANTS = {"a": variant_a, "b": variant_b, "c": variant_c}


def main(names):
    names = names or list(VARIANTS)
    sc = Score() if set(names) - {"a"} else None
    OUT.mkdir(parents=True, exist_ok=True)
    for n in names:
        im = VARIANTS[n](sc).resize((W // 2, H // 2), Image.LANCZOS)
        path = OUT / f"thumbnail_{n}.jpg"
        im.save(path, quality=92, optimize=True)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1:])
