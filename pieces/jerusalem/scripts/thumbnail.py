"""YouTube thumbnails for the score video (1280 x 720).

Only the piece: the title and the composer, no other words.
  a  dawn over green hills ("England's green and pleasant land",
     "Bring me my bow of burning gold"), drawn here from noise
  b  dark, the finale page of the arranged score tilted on the right
  c  a cream title page with a strip of the finale
  d  the flag of England (St George's Cross) waving, the title on the red bar:
     modelled folds (creased troughs, foreshortened pattern, sewn seams), lit
     in linear light with a sheen, slight soft focus and grain, like a photograph
  e  as a, with the flag of England flying on a pole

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


def dawn(seed=7, overlay=None) -> np.ndarray:
    """overlay(img, ridges) draws on the landscape before the vignette."""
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
    ridges = []
    for i, (base, amp, knots, col, haze) in enumerate(layers):
        ridge = H * (base - amp * noise1d(W, knots, rng, W / knots / 2.2)
                     - 0.004 * noise1d(W, knots * 6, rng, W / knots / 14))
        ridges.append(ridge)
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
    if overlay is not None:
        img = overlay(img, ridges)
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


# ------------------------------------------------------- St George's Cross

ST_GEORGE_RED = np.array([200, 16, 46], np.float32)
FLAG_WHITE = np.array([244, 242, 236], np.float32)


def cloth(X, Y, waves):
    """Height field of a waving cloth: sum of a * sin(2pi (x/lx + y/ly) + ph)."""
    z = np.zeros_like(X)
    for lx, ly, ph, a in waves:
        z += a * np.sin(2 * np.pi * (X / lx + Y / ly) + ph)
    return z


def flag_colour(u, v, cx, cy, t):
    """The cross (centre cx, cy, width t) at flag coordinates u, v, anti-aliased."""
    d = np.minimum(np.abs(u - cx), np.abs(v - cy))
    red = np.clip(t / 2 - d + 0.5, 0, 1)[..., None]
    return FLAG_WHITE * (1 - red) + ST_GEORGE_RED * red


def shade(z, light=(-0.75, -0.65), strength=3.0, depth=0.08):
    """Light and shadow of the folds: the slope towards the light, and the troughs darker."""
    gy, gx = np.gradient(z)
    lit = 1 + strength * (gx * light[0] + gy * light[1])
    zn = z / (np.abs(z).max() + 1e-9)
    return np.clip(lit + depth * zn, 0.62, 1.15)


def to_linear(c):
    c = np.asarray(c, np.float32) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(lin):
    lin = np.clip(lin, 0, 1)
    return 255 * np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


def fabric_height(rng):
    """Height (px) of a flag blowing to the right: broad folds running from the
    upper left to the lower right, rounded on top and creased in the troughs,
    their strength changing along them, and small wrinkles."""
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    warp = (noise2d(W, H, 1600, rng, octaves=2) - 0.5) * 900
    z = np.zeros((H, W), np.float32)
    # wavelength px, direction of the wave (deg from horizontal), height px, sharpness
    for lam, th, a, sharp in [(1250, 34, 230, 0.55), (760, 40, 95, 0.45), (470, 28, 28, 0.3)]:
        c, sn = np.cos(np.radians(th)), np.sin(np.radians(th))
        ph = 2 * np.pi * (X * c + Y * sn + warp * (lam / 1150) ** 0.5) / lam + rng.uniform(0, 2 * np.pi)
        f = sharp * np.abs(np.sin(ph / 2)) + (1 - sharp) * (0.5 + 0.5 * np.sin(ph))
        amod = 0.35 + 1.2 * noise2d(W, H, 1800, rng, octaves=2)
        z += a * amod * f
    z += 4 * (noise2d(W, H, 140, rng, octaves=2) - 0.5)
    return gaussian_filter(z, 3.5)


def realistic_flag(cx, cy, t, seed=11):
    """A close photograph of the flag of England, in sRGB 0..255; the cross is
    centred at (cx, cy) on screen with width t."""
    rng = np.random.default_rng(seed)
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    z = fabric_height(rng)
    gy, gx = np.gradient(z)
    # the cloth is longer than its picture where it turns away: the pattern is foreshortened there
    sx = np.cumsum(np.sqrt(1 + gx ** 2) - 1, axis=1)
    sy = np.cumsum(np.sqrt(1 + gy ** 2) - 1, axis=0)
    sx -= sx[:, [int(cx)]]
    sy -= sy[[int(cy)], :]
    zc = z - z.mean()
    # seen a little from the left and below: the pattern moves with the height of the cloth
    u = X + sx + 0.38 * zc
    v = Y + sy - 0.24 * zc + 22 * np.sin(2 * np.pi * X / 1900 + 0.6)
    albedo = to_linear(flag_colour(u, v, cx, cy, t))
    # the cross is sewn on: a fine seam along its edges and a row of stitches just inside
    d = t / 2 - np.minimum(np.abs(u - cx), np.abs(v - cy))     # > 0 inside the cross
    seam = np.exp(-(d / 1.6) ** 2) * 0.22 + np.exp(-((d - 9) / 1.3) ** 2) * 0.10
    albedo *= (1 - seam)[..., None]
    z = z + 1.5 * np.exp(-((d - 4) / 4) ** 2)                 # the folded hem stands up a little
    gy, gx = np.gradient(z)
    # light from the upper left, seen from the front
    n = np.stack([-gx, -gy, np.ones_like(z)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    L = np.array([-0.62, -0.50, 0.60]); L /= np.linalg.norm(L)
    Hv = L + np.array([0, 0, 1.0]); Hv /= np.linalg.norm(Hv)
    diff = np.clip(n @ L, 0, 1)
    cav = gaussian_filter(z, 45) - z                          # deep in a crease: less light reaches
    ao = np.clip(1 - np.clip(cav, 0, None) / (4 * cav.std() + 1e-6), 0.35, 1)
    light = (0.18 * ao + 1.0 * diff * ao ** 0.6)[..., None] * np.array([1.0, 0.97, 0.92])
    spec = (0.16 * np.clip(n @ Hv, 0, 1) ** 18 * ao)[..., None]     # the sheen of polyester
    lin = albedo * light * 1.30 + spec * np.array([1.0, 0.98, 0.95])
    # the cloth texture, faintly
    lin *= 1 + 0.035 * (noise2d(W, H, 5, rng, octaves=2) - 0.5)[..., None]
    lin *= (1 - 0.28 * smoothstep(0.30, 1.0, np.hypot((X - 0.55 * W) / W, (Y - 0.45 * H) / H) * 1.5))[..., None]
    img = to_srgb(lin)
    # a little out of focus away from the title, and grain
    soft = np.stack([gaussian_filter(img[..., k], 2.6) for k in range(3)], -1)
    m = smoothstep(0.35, 0.9, np.hypot((X - 0.58 * W) / W, (Y - 0.40 * H) / H) * 1.7)[..., None]
    img = img * (1 - m) + soft * m
    img += rng.normal(0, 2.2, img.shape)
    return img.clip(0, 255)


def variant_d(_sc=None) -> Image.Image:
    """The flag of England filling the frame, the title on the red bar."""
    cx, cy, t = 0.165 * W, 0.40 * H, 0.27 * H
    cv = Image.fromarray(realistic_flag(cx, cy, t).astype(np.uint8)).convert("RGBA")
    x0, x1 = cx + t / 2 + 90, W - 110
    f = fit(TITLE, x1 - x0)
    dr = ImageDraw.Draw(cv)
    l, tt, r, b = dr.textbbox((0, 0), TITLE, font=f)
    xt = (x0 + x1 - (r - l)) / 2 - l
    shadowed_text(cv, (xt, cy - (b - tt) / 2 - tt), TITLE, f, CREAM, shadow=(50, 0, 8), alpha=0.65, blur=16)
    shadowed_text(cv, ((x0 + x1) / 2, cy + t / 2 + 120), COMPOSER, serif(64), (34, 26, 30),
                  shadow=(255, 255, 255), alpha=0.55, blur=8, track=0.30, anchor="m")
    return cv.convert("RGB")


def flag_on_pole(img, x_pole, y_top, y_base, fw, rng):
    """A St George's Cross on a pole, flying to the right, drawn into img."""
    fh = fw * 3 / 5
    pad = int(0.25 * fh)
    hh, ww = int(fh + 2 * pad), int(fw + 40)
    Y, X = np.mgrid[0:hh, 0:ww].astype(np.float32)
    grow = np.clip(X / fw, 0, 1) ** 0.8                     # still at the pole
    z = cloth(X, Y, [(fw * 0.62, fw * 2.4, 0.9, 1.0), (fw * 0.33, -fw * 1.6, 2.4, 0.35)]) * grow * 0.075 * fw
    u = X * (1 - 0.06 * grow) + 0.2 * z                      # the free end pulled in a little by the folds
    v = (Y - pad) - z
    inside = np.clip(np.minimum.reduce([u + 0.5, fw - u + 0.5, v + 0.5, fh - v + 0.5]), 0, 1)
    col = flag_colour(u, v, fw / 2, fh / 2, fh / 5) * shade(z)[..., None]
    col *= np.array([1.0, 0.90, 0.78])                       # in the light of the sunrise
    rim = np.exp(-np.clip(v, 0, None) / 6)[..., None] * inside[..., None]
    col += rim * np.array([255, 200, 130]) * 0.25
    ox, oy = int(x_pole), int(y_top - pad)
    ys, xs = slice(max(oy, 0), min(oy + hh, H)), slice(ox, min(ox + ww, W))
    a = inside[ys.start - oy:ys.stop - oy, xs.start - ox:xs.stop - ox, None]
    c = col[ys.start - oy:ys.stop - oy, xs.start - ox:xs.stop - ox]
    img[ys, xs] = img[ys, xs] * (1 - a) + c * a
    # the pole and its finial, dark against the sky
    pw = max(6, fw * 0.016)
    pole = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(pole)
    dr.rectangle([x_pole - pw, y_top - 2 * pw, x_pole, y_base], fill=255)
    dr.ellipse([x_pole - pw / 2 - 1.6 * pw, y_top - 2 * pw - 3.2 * pw, x_pole - pw / 2 + 1.6 * pw, y_top - 2 * pw],
               fill=255)
    m = np.asarray(pole.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32)[..., None] / 255
    img[:] = img * (1 - m) + np.array([34, 30, 34], np.float32) * m
    return img


def variant_e(_sc=None) -> Image.Image:
    """Dawn over green hills, the flag of England flying on the left."""
    def overlay(img, ridges):
        x_pole = 0.12 * W
        y_base = min(r[int(x_pole)] for r in ridges[-2:]) + 30
        return flag_on_pole(img, x_pole, 0.22 * H, y_base, 0.25 * W, None)
    cv = Image.fromarray(dawn(overlay=overlay)).convert("RGBA")
    xc = 0.69 * W
    f = fit(TITLE, 1300)
    dr = ImageDraw.Draw(cv)
    l, t, r, b = dr.textbbox((0, 0), TITLE, font=f)
    y = 190
    shadowed_text(cv, (xc - (r - l) / 2 - l, y - t), TITLE, f, CREAM, shadow=(10, 12, 30), alpha=0.55, blur=20)
    y += (b - t) + 60
    shadowed_text(cv, (xc, y), COMPOSER, serif(56), CREAM, shadow=(10, 12, 30), alpha=0.6, blur=10,
                  track=0.30, anchor="m")
    return cv.convert("RGB")


VARIANTS = {"a": variant_a, "b": variant_b, "c": variant_c, "d": variant_d, "e": variant_e}


def main(names):
    names = names or list(VARIANTS)
    sc = Score() if set(names) & {"b", "c"} else None
    OUT.mkdir(parents=True, exist_ok=True)
    for n in names:
        im = VARIANTS[n](sc).resize((W // 2, H // 2), Image.LANCZOS)
        path = OUT / f"thumbnail_{n}.jpg"
        im.save(path, quality=92, optimize=True)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1:])
