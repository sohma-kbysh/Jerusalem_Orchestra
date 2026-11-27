#!/usr/bin/env python3
"""
build_vsco.py -- SFZ wrappers for VSCO 2 Community Edition (Versilian Studios,
CC0, github.com/sgossner/VSCO-2-CE, v1.1.0) that play like this project's
VPO3 Custom-Jerusalem presets, so build_midi.py drives them unchanged (A10):

  strings, woodwinds (sustains)
           VSCO's recorded dynamic layers (velocity splits) become a CC1
           crossfade (equal power): 2 layers over CC1 72 -> 100 (~p -> f), 3
           layers over 60 -> 85 and 90 -> 112; where only one layer is
           recorded for a key it plays at every CC1.  CC1 is also the level
           (gain_cc1 as VPO3: strings 34, winds 29 dB), velocity = attack time
           (VPO3: strings 0.28 s, winds 0.20 s at vel 0 -> 0 s at vel >= 64)
           VSCO's layers are each normalised for velocity scaling (A10 test,
           mf -> ff: clarinet -2.0 dB, flute +2.0, cello +7.9, violin +6.0;
           VPO3 +5.9 / +7.0), so every layer is set to the level of the
           key's loudest layer (sustain RMS 0.25-1.25 s + its volume) and the
           level then follows gain_cc1 alone, as in VPO3
  shorts   (spiccato / staccato) keep VSCO's velocity layers + gain_cc1
  every region: the sample's lead-in is skipped (offset) so it reaches
           -20 dB re its sustain 25 ms (shorts 10 ms) after the note-on --
           a10t2: VSCO clarinet 83-93 ms (VPO3 ~30), Vn I D4 85 ms -- and it
           is tuned to A = 440 ET from its own f0 (a10t2: Vn I A5 -16, Fl
           G5 / C6 -11 cents)
  timpani  VSCO single strokes on their own keys (<= 59) and the real rolls
           (TimpaniRolls) an octave pair higher (+24 keys), the same layout as
           the VPO3 timpani preset (build_midi plays a trill as note + 24);
           the velocity layers crossfade (+-10 around each split) -- A11 rolls
           at velocity 70-88 sat on VSCO's 80/81 split, so a +-3 humanising
           step swapped soft and loud rolls (2 LU in verse 2)

VSCO's double bass is a solo instrument, so the basses stay VPO3 sections.

The library lives at ../VSCO-2-CE-1.1.0 next to the project (or
$JERUSALEM_VSCO_DIR); libraries/VSCO2CE is a symlink to it and the wrappers
in libraries/VSCO_custom reach the samples through it.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VSCO_DIR = Path(os.environ.get("JERUSALEM_VSCO_DIR", ROOT.parent / "VSCO-2-CE-1.1.0"))
LINK = ROOT / "libraries" / "VSCO2CE"
OUT = ROOT / "libraries" / "VSCO_custom"

# preset -> (VSCO sfz, kind)
PRESETS = {
    "vsco_violin1_sec":       ("ViolinEnsSusVib.sfz", "sus"),
    "vsco_violin1_sec_stacc": ("ViolinEnsSpic.sfz", "short"),
    "vsco_violin2_sec":       ("ViolinEnsSusVib.sfz", "sus"),
    "vsco_violin2_sec_stacc": ("ViolinEnsSpic.sfz", "short"),
    "vsco_viola_sec":         ("ViolaEnsSusVib.sfz", "sus"),
    "vsco_viola_sec_stacc":   ("ViolaEnsSpic.sfz", "short"),
    "vsco_cello_sec":         ("CelloEnsSusVib.sfz", "sus"),
    "vsco_cello_sec_stacc":   ("CelloEnsSpic.sfz", "short"),
    # A10 "the woodwinds are too weak / sound electronic"
    "vsco_flute":             ("FluteSusVib.sfz", "sus"),
    "vsco_flute_stacc":       ("FluteStac.sfz", "short"),
    "vsco_oboe":              ("OboeSusVib.sfz", "sus"),
    "vsco_oboe_stacc":        ("OboeStac.sfz", "short"),
    "vsco_clarinet":          ("ClarinetSus.sfz", "sus"),
    "vsco_clarinet_stacc":    ("ClarinetStac.sfz", "short"),
    "vsco_bassoon":           ("BassoonSus.sfz", "sus"),
    "vsco_bassoon_stacc":     ("BassoonStac.sfz", "short"),
}
# build_presets.FAMILY values: (gain_cc1 dB, attack, release, short release)
FAMILY = {"strings": (34, 0.28, 1.6, 1.0), "wood": (29, 0.20, 0.9, 0.7)}
XF_ZONES = {2: [(72, 100)], 3: [(60, 85), (90, 112)]}   # CC1 crossfade zones by number of layers
VELTRACK = 25


def parse(path: Path):
    """[(header, {opcode: value})] in file order; values kept as text"""
    out, cur = [], None
    for raw in path.read_text(encoding="latin1").splitlines():
        line = raw.split("//")[0].strip()
        if not line:
            continue
        for tok in re.findall(r"<[a-z]+>|[A-Za-z0-9_]+=[^=]*?(?=\s+[A-Za-z0-9_]+=|\s*<|$)", line):
            if tok.startswith("<"):
                cur = (tok, {})
                out.append(cur)
            else:
                k, v = tok.split("=", 1)
                cur[1][k.strip()] = v.strip()
    return out


def emit(sections) -> str:
    lines = []
    for hdr, ops in sections:
        lines.append(hdr)
        lines += [f"{k}={v}" for k, v in ops.items()]
    return "\n".join(lines) + "\n"


def vsco_path(sections) -> str:
    for hdr, ops in sections:
        if "default_path" in ops:
            return ops["default_path"].replace("\\", "/")
    return ""


def _load(dp: str, ops: dict):
    import soundfile as sf
    x, sr = sf.read(VSCO_DIR / dp / ops["sample"].replace("\\", "/"), dtype="float64", always_2d=True)
    return x.mean(1), sr


def _region_db(dp: str, ops: dict) -> float:
    import numpy as np
    m, sr = _load(dp, ops)
    m = m[int(0.25 * sr):int(1.25 * sr)]
    return 10 * np.log10((m ** 2).mean() + 1e-20) + float(ops.get("volume", 0))


ONSET_MS = {"sus": 25, "short": 10}


def f0_cents(seg, sr: int, key: int):
    """median f0 of seg re the ET pitch of key (cents), or None"""
    import numpy as np
    n, N = 2048, 1 << 15
    if len(seg) < n:
        return None
    fn = 440 * 2 ** ((key - 69) / 12)
    grid = np.linspace(-50, 50, 201)
    hs = np.arange(1, 6)
    win = np.hanning(n)
    vals = []
    for i in range(0, len(seg) - n, n // 2):
        S = np.abs(np.fft.rfft(seg[i:i + n] * win, N))
        if S.max() < 1e-6:
            continue
        f = fn * 2 ** (grid[:, None] / 1200) * hs[None, :]
        k = np.clip(np.round(f / (sr / N)).astype(int), 0, len(S) - 1)
        v = S[k].sum(1)
        j = int(np.argmax(v))
        if 0 < j < len(grid) - 1:
            vals.append(grid[j])
    return float(np.median(vals)) if len(vals) >= 3 else None


def _fix(dp: str, ops: dict, kind: str) -> dict:
    """offset (lead-in skipped) and tune (cents) for one region"""
    import numpy as np
    m, sr = _load(dp, ops)
    w = int(0.005 * sr)
    e = 10 * np.log10(np.convolve(m ** 2, np.ones(w) / w, "same") + 1e-20)
    a, b = (0.4, 1.4) if kind == "sus" else (0.03, 0.30)
    ref = np.median(e[int(a * sr):int(min(b * sr, len(e)))]) if kind == "sus" else e.max() - 6
    t20 = int(np.argmax(e > ref - 20))
    off = max(0, t20 - int(ONSET_MS[kind] / 1000 * sr))
    out = {}
    if off > 0:
        out["offset"] = str(off)
    # f0 near the key centre: median over 46 ms frames of a harmonic sum
    # (+-50 cents) -- one long window is pulled about by vibrato
    c = f0_cents(m[int(a * sr):int(min(b * sr, len(m)))], sr, int(ops["pitch_keycenter"]))
    if c is not None:
        out["tune"] = str(int(round(float(ops.get("tune", 0)) - c)))
    return out


def layered(src: str, kind: str, family: str) -> str:
    gain, attack, release, short_release = FAMILY[family]
    secs = parse(VSCO_DIR / src)
    dp = vsco_path(secs)
    out = [("<control>", {"default_path": f"../VSCO2CE/{dp}", "set_cc1": "64"}),
           ("<global>", {"ampeg_dynamic": "1", "amp_veltrack": str(VELTRACK), "gain_cc1": str(gain)})]
    if kind == "sus":
        out[1][1].update(ampeg_attack=str(attack), ampeg_vel2attack=f"{-2 * attack:.3f}", ampeg_release=str(release))
    else:
        out[1][1].update(ampeg_attack="0.001", ampeg_release=str(short_release))
    regions = [ops for hdr, ops in secs if hdr == "<region>"]
    if kind == "sus":
        lev = {id(r): _region_db(dp, r) for r in regions}
    for hdr, ops in secs:
        if hdr in ("<control>", "<global>"):
            continue
        ops = {k: v for k, v in ops.items() if k not in ("ampeg_attack", "ampeg_release", "ampeg_dynamic")}
        if hdr == "<region>" and "pitch_keycenter" in ops:
            ops.update(_fix(dp, ops, kind))
        if hdr == "<region>" and kind == "sus":
            # the dynamic layers recorded for this region's keys (round robins share a layer)
            key = (int(ops["lokey"]) + int(ops["hikey"])) // 2
            layers = sorted({int(r.get("lovel", 0)) for r in regions
                             if int(r["lokey"]) <= key <= int(r["hikey"])})
            lo = int(ops.get("lovel", 0))
            same_key = [r for r in regions if int(r["lokey"]) <= key <= int(r["hikey"])]
            top = max(lev[id(r)] for r in same_key)
            own = lev[id(next(r for r in regions if r["sample"] == ops["sample"] and r["lokey"] == ops["lokey"]))]
            ops["volume"] = f"{float(ops.get('volume', 0)) + top - own:.2f}"
            ops.pop("lovel", None)
            ops.pop("hivel", None)
            i = layers.index(lo)
            zones = XF_ZONES.get(len(layers), [])
            if i > 0:                      # fades in over the zone below it
                ops.update(xfin_locc1=str(zones[i - 1][0]), xfin_hicc1=str(zones[i - 1][1]))
            if i < len(layers) - 1:        # fades out over the zone above it
                ops.update(xfout_locc1=str(zones[i][0]), xfout_hicc1=str(zones[i][1]))
            if len(layers) > 1:
                ops["xf_cccurve"] = "power"
        out.append((hdr, ops))
    return emit(out)


def timpani() -> str:
    hits, rolls = parse(VSCO_DIR / "Timpani.sfz"), parse(VSCO_DIR / "TimpaniRolls.sfz")
    out = [("<control>", {}), ("<global>", {"ampeg_attack": "0.005", "ampeg_dynamic": "1"})]
    for secs, shift, rel in ((hits, 0, "12"), (rolls, 24, "3")):
        dp = vsco_path(secs)
        for hdr, ops in secs:
            if hdr in ("<control>", "<global>"):
                continue
            ops = dict(ops)
            if hdr == "<group>":
                ops["ampeg_release"] = rel      # rolls: ring out 3 s (as the VPO3 preset)
            if hdr == "<region>":
                ops["sample"] = f"../VSCO2CE/{dp}{ops['sample'].replace(chr(92), '/')}"
                lo_v, hi_v = int(ops.pop("lovel", 0)), int(ops.pop("hivel", 127))
                if lo_v > 0:
                    ops.update(xfin_lovel=str(max(1, lo_v - 10)), xfin_hivel=str(min(127, lo_v + 10)))
                if hi_v < 127:
                    ops.update(xfout_lovel=str(max(1, hi_v - 9)), xfout_hivel=str(min(127, hi_v + 11)))
                ops["xf_velcurve"] = "power"
                lo, hi = int(ops["lokey"]) + shift, int(ops["hikey"]) + shift
                if shift == 0:
                    hi = min(hi, 59)            # keys >= 60 are the rolls
                ops.update(lokey=str(lo), hikey=str(hi))
                if "pitch_keycenter" in ops:
                    ops["pitch_keycenter"] = str(int(ops["pitch_keycenter"]) + shift)
                if lo > hi:
                    continue
            out.append((hdr, ops))
    return emit(out)


def main():
    if not LINK.exists():
        LINK.symlink_to(VSCO_DIR)
    OUT.mkdir(parents=True, exist_ok=True)
    head = "// generated by scripts/build_vsco.py from VSCO 2 CE (CC0, Versilian Studios)\n"
    for name, (src, kind) in PRESETS.items():
        family = "strings" if "_sec" in name else "wood"
        (OUT / f"{name}.sfz").write_text(head + f"// source: {src}\n" + layered(src, kind, family))
    (OUT / "vsco_timpani.sfz").write_text(head + "// source: Timpani.sfz + TimpaniRolls.sfz (+24 keys)\n" + timpani())
    print(f"{len(PRESETS) + 1} presets -> {OUT}")


if __name__ == "__main__":
    main()
