#!/usr/bin/env python3
"""
organ.py -- offline pipe-organ renderer for recorded pipe samples (A8).

Replaces the GeneralUser GS GM organ (one stretched sample per few keys, an
LFO vibrato on CC1 that A5-A7 had full on -> "warbling").  Two free sample
sets of real organs, both played the same way:

  vcsl   Versilian Community Sample Library, "Pipe Organ" (CC0; sampled by
         Simon Dalzell / Ivy Audio): manual Loud / Quiet registrations and a
         16' Loud pedal, one sample every minor third, the church's own room
         in the recording.  libraries/VCSL_PipeOrgan
  burea  Bureå Church, Sweden (Nils Hammarberg 1967), GrandOrgue sample set
         by Lars Palo (CC BY-SA 2.5): every pipe of every stop recorded, with
         loop points and a release marker in each file (WavPack inside .wav,
         decoded with ffmpeg; the RIFF smpl / cue chunks are read from the
         WavPack metadata).  libraries/Burea_Church/pkg

How a note is played (like GrandOrgue): the pipe's attack, then its loop for as
long as the key is held, and at the key release a 40 ms equal-power crossfade
into the recorded release (the pipe's decay + the church).  Every pipe is
retuned to equal temperament at A = 440 (Bureå is recorded ~ +8 cents, VCSL
-10..+9 cents per sample).  Keys pressed twice by the merged lines sound once.

Dynamics: the job's gain curve (dB re mf, applied afterwards by render.py) also
drives the registration: below mf the soft registration, from mf to ff the
loud stops are added (VCSL: crossfade Quiet -> Loud) -- with the loudness the
added stops bring compensated, so the level stays the gain curve's.

Presets: org_<set> (manuals, keys = the notes) and org_<set>_ped (pedal: the
notes are the double-bass line, played on 16' stops: key = note + 12).
"""
from __future__ import annotations

import configparser
import glob
import json
import re
import struct
import subprocess
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import mido
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[1]
SR = 44100
VCSL = ROOT / "libraries" / "VCSL_PipeOrgan"
BUREA = ROOT / "libraries" / "Burea_Church" / "pkg"
XF_S = 0.04          # key-release crossfade into the release sample
TAIL_S = 4.0         # rendered after the last note-off (release + church)

# registration: (stops always on, stops added towards ff); Bureå stops are
# (windchest, name): 001 pedal, 002 Huvudverk (great)
PRESETS = {
    "org_vcsl":      dict(set="vcsl", soft=["Quiet"], loud=["Loud"], pedal=False),
    "org_vcsl_ped":  dict(set="vcsl", soft=["Loud Pedal"], loud=[], pedal=True),
    "org_burea":     dict(set="burea", pedal=False,
                          soft=[("002", "Principal 8'"), ("002", "Gedakt 8'"), ("002", "Oktava 4'")],
                          loud=[("002", "Oktava 2'"), ("002", "Mixtur V"), ("002", "Trumpet 8'")]),
    "org_burea_ped": dict(set="burea", pedal=True,
                          soft=[("001", "Subbas 16'"), ("001", "Principal 8'")],
                          loud=[("001", "Oktava 4'"), ("001", "Basun 16'")]),
}
# A9 "VCSL, with Bureå as a sub -- they must not clash": VCSL plays, Bureå adds
# only what VCSL has not got, and only towards ff -- the Great's 2' and
# mixture (a crown above the 8' VCSL chorus) and the pedal Basun 16' (reed
# weight under the flue 16') -- never a second 8' / 16' flue, which would beat
# against VCSL's.  Levels are re VCSL's output level (_ref_db).  The Bureå
# pipes speak 10-40 ms sooner (time to -10 dB re sustain: C4 VCSL Loud 57 ms,
# Mixtur 30, Oktava 2' 31; pedal C VCSL 78, Basun 48) -> delayed (ms) to land
# with VCSL's attack.
PRESETS.update({
    "org_burea_crown":   dict(set="burea", pedal=False, soft=[], loud=[("002", "Oktava 2'"), ("002", "Mixtur V")]),
    "org_burea_reed_ped": dict(set="burea", pedal=True, soft=[], loud=[("001", "Basun 16'")]),
    "org_vcslb":     dict(combo=[("org_vcsl", 0.0, 0), ("org_burea_crown", -7.0, 15)], pedal=False),
    "org_vcslb_ped": dict(combo=[("org_vcsl_ped", 0.0, 0), ("org_burea_reed_ped", -6.0, 30)], pedal=True),
})
# A18 "more weight in the bass": at the climaxes of the real performances the
# energy below 45 Hz rises to -11..-26 dB re 250-2000 Hz (bars 40-41; the
# intro -32..-36), ours stayed at -44 -- the pedal doubles the bass line at its
# own pitch (D2 73 Hz) and nothing sounds below it.  An organist adds the
# pedal's deepest stop for the full organ: Bureå's Subbas 16' played an octave
# lower (shift -12: key = the bass note, sounding D1 37 Hz), entering only in
# the loudest passages (reg: dB re mf on the job's gain curve, the pedal's
# climaxes are +7..+8).  A stopped pipe at the octave below beats with neither
# VCSL's 16' nor the Basun.  (org_vcslb_ped before A18: without the sub.)
PRESETS.update({
    "org_burea_sub_ped": dict(set="burea", pedal=True, soft=[], loud=[("001", "Subbas 16'")], shift=-12, reg=(5.5, 7.0)),
})
# a18t1 (-3 dB re the pedal): bars 40-41 below 45 Hz -44 -> -31 dB re 250-2000 Hz
# (real -11..-26) -> +3 dB (the lower edge of the real ones; 37 Hz pitched, theirs
# partly unpitched rumble / percussion)
PRESETS["org_vcslb_ped"]["combo"].append(("org_burea_sub_ped", +3.0, 20))
REG_DB = (0.0, 6.0)   # gain-curve dB (re mf) where the loud stops start / are fully on
MANUAL_KEYS = (36, 91)
PEDAL_KEYS = (36, 65)


def is_organ(preset: str) -> bool:
    return preset.startswith("org_")


# ------------------------------------------------------------------ samples
def _riff_chunks(raw: bytes) -> dict:
    out, k = {}, 12 if raw[:4] == b"RIFF" else 0
    while k + 8 <= len(raw):
        cid, n = raw[k:k + 4].decode("latin1"), struct.unpack("<I", raw[k + 4:k + 8])[0]
        out.setdefault(cid, raw[k + 8:k + 8 + n])
        k += 8 + n + (n & 1)
    return out


def _wavpack_riff(b: bytes) -> dict:
    """RIFF header / trailer kept in WavPack metadata (ids 0x21, 0x22)"""
    hdr, trl, i = b"", b"", 0
    while i + 32 <= len(b) and b[i:i + 4] == b"wvpk":
        size = struct.unpack("<I", b[i + 4:i + 8])[0]
        blk, j = b[i + 32:i + 8 + size], 0
        while j + 2 <= len(blk):
            mid, ws = blk[j], blk[j + 1]
            j += 2
            if mid & 0x80:
                ws += blk[j] << 8 | blk[j + 1] << 16
                j += 2
            data = blk[j:j + ws * 2]
            if mid & 0x40:
                data = data[:-1]
            if (mid & 0x3F) == 0x21:
                hdr += data
            elif (mid & 0x3F) == 0x22:
                trl += data
            j += ws * 2
        i += 8 + size
    c = _riff_chunks(hdr)
    c.update(_riff_chunks(trl))
    return c


def _read_burea(path: Path):
    b = path.read_bytes()
    c = _wavpack_riff(b)
    ch = struct.unpack("<HHIIHH", c["fmt "][:16])[1]
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "wv", "-i", str(path), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32).reshape(-1, ch)
    if ch == 1:
        x = np.repeat(x, 2, axis=1)
    d = c["smpl"]
    unity = struct.unpack("<I", d[12:16])[0] + struct.unpack("<I", d[16:20])[0] / 2 ** 32
    nl = struct.unpack("<I", d[28:32])[0]
    loops = [struct.unpack("<IIIIII", d[36 + 24 * k:60 + 24 * k])[2:4] for k in range(nl)]
    cue = None
    if "cue " in c:
        q = c["cue "]
        pts = [struct.unpack("<IIIIII", q[4 + 24 * k:28 + 24 * k])[5] for k in range(struct.unpack("<I", q[:4])[0])]
        cue = max(pts) if pts else None
    return x, unity, loops, cue


def _env_db(m, win):
    m = m[: len(m) // win * win].reshape(-1, win)
    return 10 * np.log10((m ** 2).mean(1) + 1e-20)


def _vcsl_probe(path: Path, nominal_midi: int):
    """VCSL: f0 near the nominal pitch (cents), release point (no markers in the files)"""
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    assert sr == SR
    m = x.mean(1).astype(np.float64)
    win = int(0.02 * SR)
    e = _env_db(m, win)
    on = int(np.argmax(e > e.max() - 30))
    sus = float(np.median(e[on + 25:on + 200]))
    hold = np.where(e >= sus - 4)[0]
    rel = (hold[hold > on + 100][-1] if np.any(hold > on + 100) else len(e) - 50) * win - int(0.05 * SR)
    seg = m[(on + 30) * win:(on + 30) * win + 3 * SR]
    N = 1 << 18
    S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), N))
    best, f_nom = None, 440 * 2 ** ((nominal_midi - 69) / 12)
    for c in np.linspace(-0.5, 0.5, 201):
        f0 = f_nom * 2 ** (c / 12)
        h = np.arange(1, 7) * f0
        v = S[np.round(h[h < 8000] / (SR / N)).astype(int)].sum()
        if best is None or v > best[0]:
            best = (v, c)
    return x, nominal_midi + best[1], rel


_NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


@lru_cache(maxsize=None)
def _vcsl_rank(folder: str):
    """{sounding MIDI: path} for one VCSL folder (names are organ octaves:
    manual C1 = MIDI 36 at 8'; the Loud pedal sounds at 16', C1 = MIDI 24)"""
    out = {}
    for p in sorted(glob.glob(str(VCSL / folder / "*.wav"))):
        nm = re.search(r"_([A-G]#?)(\d)(?:_rr\d)?\.wav$", p)
        pc, octv = _NOTE[nm.group(1)], int(nm.group(2))
        base = 24 if folder == "Loud Pedal" else 36
        out[base + 12 * (octv - 1) + pc] = Path(p)
    return out


@lru_cache(maxsize=None)
def _burea_odf():
    cp = configparser.RawConfigParser(strict=False)
    cp.optionxform = str
    cp.read_string((BUREA / "BureaChurch.organ").read_bytes().decode("latin1"))
    return cp


@lru_cache(maxsize=None)
def _burea_stop(wc: str, name: str):
    """{key: (path, linear amplitude)} for a Bureå stop"""
    cp = _burea_odf()
    for sec in cp.sections():
        if not sec.startswith("Stop"):
            continue
        s = cp[sec]
        if s.get("Name") == name and s.get("WindchestGroup") == wc and "Pipe001" in s:
            amp = float(s.get("AmplitudeLevel", 100)) / 100 * 10 ** (float(s.get("Gain", 0)) / 20)
            first_key = 36 + int(s.get("FirstAccessiblePipeLogicalKeyNumber", 1)) - 1
            first_pipe = int(s.get("FirstAccessiblePipeLogicalPipeNumber", 1))
            out = {}
            for k in range(int(s.get("NumberOfAccessiblePipes", s.get("NumberOfLogicalPipes")))):
                pn = f"Pipe{first_pipe + k:03d}"
                f = s.get(pn, "")
                if not f or f.startswith(("REF:", "DUMMY")):
                    continue
                pa = float(s.get(pn + "AmplitudeLevel", 100)) / 100 * 10 ** (float(s.get(pn + "Gain", 0)) / 20)
                out[first_key + k] = (BUREA / f.replace("\\", "/"), amp * pa)
            return out
    raise KeyError(f"Bureå stop {wc}/{name} not found")


def _retune(x, ratio):
    """play x faster by `ratio` (> 1 = higher), polyphase resampling"""
    if abs(ratio - 1) < 1e-6:
        return x.copy()
    fr = Fraction(ratio).limit_denominator(240)
    return resample_poly(x, fr.denominator, fr.numerator, axis=0).astype(np.float32)


@lru_cache(maxsize=None)
def pipe(set_: str, rank, key: int, pedal: bool):
    """one playable pipe: dict(x, loop, rel) retuned to ET, or None.  key is the
    organ key (pedal: note + 12)."""
    if set_ == "burea":
        stop = _burea_stop(*rank)
        if key not in stop:
            return None
        path, amp = stop[key]
        x, pitch, loops, cue = _read_burea(path)
        target = round(pitch)
        loop = max(loops, key=lambda lp: lp[1] - lp[0]) if loops else None
        rel = cue if cue else len(x) - int(1.5 * SR)
    else:
        bank = _vcsl_rank(rank)
        sound = key - 12 if rank == "Loud Pedal" else key   # 16' pedal sounds an octave down
        if rank == "Quiet Pedal":
            sound = key
        near = min(bank, key=lambda m: (abs(m - sound), m))
        if abs(near - sound) > 2:
            return None
        x, pitch, rel = _vcsl_probe(bank[near], near)
        target, amp, loop = sound, 1.0, None
    ratio = 2 ** ((target - pitch) / 12)
    y = _retune(x, ratio) * amp
    sc = 1 / ratio
    # start at the pipe's speech (-35 dB re peak, 10 ms before)
    m = np.abs(y).max(1)
    on = max(0, int(np.argmax(m > m.max() * 10 ** (-35 / 20))) - int(0.01 * SR))
    loop = None if loop is None else (int(loop[0] * sc) - on, int(loop[1] * sc) - on)
    return dict(x=y[on:], loop=loop, rel=int(rel * sc) - on)


def pipe_note(p: dict, dur_s: float) -> np.ndarray:
    x, rel, xf = p["x"], p["rel"], int(XF_S * SR)
    n_on = max(int(dur_s * SR), int(0.03 * SR))
    need = n_on + xf
    if need <= rel:
        sus = x[:need]
    else:
        if p["loop"] and p["loop"][1] - p["loop"][0] > 2000:
            ls, le = p["loop"]
        else:  # no loop in the file (VCSL): a crossfaded loop over the last 3 s of the sustain
            le = rel - int(0.1 * SR)
            ls = le - int(3.0 * SR)
        body = x[ls:le]
        reps = int(np.ceil((need - ls) / len(body))) + 1
        if p["loop"]:
            sus = np.concatenate([x[:ls]] + [body] * reps)[:need]
        else:
            c = int(0.25 * SR)
            fade = np.sin(np.linspace(0, np.pi / 2, c))[:, None]
            seg = body.copy()
            seg[:c] = body[:c] * fade + x[le:le + c] * fade[::-1] if le + c <= len(x) else body[:c]
            sus = np.concatenate([x[:le]] + [seg] * reps)[:need]
    tail = x[rel:]
    out = np.zeros((n_on + len(tail), 2), np.float32)
    out[:n_on] = sus[:n_on]
    k = min(xf, len(tail), len(sus) - n_on)
    t = np.linspace(0, np.pi / 2, k)[:, None]
    out[n_on:n_on + k] += sus[n_on:n_on + k] * np.cos(t) + tail[:k] * np.sin(t)
    out[n_on + k:n_on + len(tail)] += tail[k:]
    return out


# ------------------------------------------------------------------ playing
def _notes(midi_path: Path):
    m = mido.MidiFile(midi_path)
    t, on, out = 0.0, {}, []
    for msg in m.tracks[0]:
        t += mido.tick2second(msg.time, m.ticks_per_beat, 500000)
        if msg.type == "note_on" and msg.velocity > 0:
            on.setdefault(msg.note, []).append(t)
        elif msg.type in ("note_on", "note_off") and on.get(msg.note):
            out.append((on[msg.note].pop(0), t, msg.note))
    return sorted(out)


def _merge_keys(notes):
    """a key pressed by two merged lines sounds once: overlapping same-key notes join"""
    by_key, out = {}, []
    for a, b, k in sorted(notes):
        if k in by_key and a < by_key[k][1] - 1e-4:
            by_key[k][1] = max(by_key[k][1], b)
            continue
        if k in by_key:
            out.append(tuple(by_key[k]))
        by_key[k] = [a, b, k]
    out += [tuple(v) for v in by_key.values()]
    return sorted(out)


def _key_for(note: int, pedal: bool) -> int:
    lo, hi = PEDAL_KEYS if pedal else MANUAL_KEYS
    k = note + 12 if pedal else note
    while k < lo:
        k += 12
    while k > hi:
        k -= 12
    return k


def _play(preset: str, ranks, notes, n: int) -> np.ndarray:
    cfg = PRESETS[preset]
    y = np.zeros((n, 2), np.float32)
    for a, b, note in notes:
        key = _key_for(note + cfg.get("shift", 0), cfg["pedal"])
        for r in ranks:
            p = pipe(cfg["set"], r, key, cfg["pedal"])
            if p is None:
                continue
            z = pipe_note(p, b - a)
            i = int(round(a * SR))
            z = z[:max(0, n - i)]
            y[i:i + len(z)] += z
    return y


def _chord(pedal: bool):
    return [(0.1, 2.6, k) for k in ([24, 31, 36] if pedal else [48, 55, 60, 64, 67, 72])]


@lru_cache(maxsize=None)
def _ref_db(preset: str) -> float:
    """level of the preset's output on a held mf chord: a full preset is always
    at its soft registration's level (render_midi compensates the loud stops),
    a supporting one (no soft stops) at all its stops' level"""
    cfg = PRESETS[preset]
    n = int(3.0 * SR)
    y = _play(preset, cfg["soft"] or cfg["loud"], _chord(cfg["pedal"]), n)
    s = slice(int(0.6 * SR), int(2.5 * SR))
    return float(10 * np.log10((y[s] ** 2).mean()))


@lru_cache(maxsize=None)
def loud_minus_soft_db(preset: str) -> float:
    """loudness the added (loud) stops bring, on a held mf chord"""
    cfg = PRESETS[preset]
    if not cfg["loud"] or not cfg["soft"]:
        return 0.0
    notes = _chord(cfg["pedal"])
    n = int(3.0 * SR)
    if cfg["set"] == "vcsl":
        a, b = _play(preset, cfg["soft"], notes, n), _play(preset, cfg["loud"], notes, n)
    else:
        a = _play(preset, cfg["soft"], notes, n)
        b = a + _play(preset, cfg["loud"], notes, n)
    s = slice(int(0.6 * SR), int(2.5 * SR))
    return float(10 * np.log10((b[s] ** 2).mean() / (a[s] ** 2).mean()))


def render_midi(preset: str, midi_path: Path, end_s: float, gain_curve=None) -> np.ndarray:
    """render a job MIDI (120 bpm, seconds) -> (n, 2) float32; gain_curve
    [(t, dB re mf)] chooses the registration (the level itself is applied
    by the caller)"""
    cfg = PRESETS[preset]
    if "combo" in cfg:          # A9: main set + supporting stops of another organ
        (main, _, _), *subs = cfg["combo"]
        y = render_midi(main, midi_path, end_s, gain_curve)
        for sub, db, delay_ms in subs:
            g = 10 ** ((db - (_ref_db(sub) - _ref_db(main))) / 20)
            z = render_midi(sub, midi_path, end_s, gain_curve) * g
            d = int(round(delay_ms * SR / 1000))
            y[d:] += z[:len(y) - d]
        return y.astype(np.float32)
    notes = _merge_keys(_notes(midi_path))
    n = int((end_s + TAIL_S) * SR)
    t = np.arange(n) / SR
    if gain_curve:
        gc = np.array(gain_curve, dtype=np.float64)
        g = np.interp(t, gc[:, 0], gc[:, 1])
    else:
        g = np.zeros(n)
    lo, hi = cfg.get("reg", REG_DB)
    w = np.clip((g - lo) / (hi - lo), 0, 1)
    soft = _play(preset, cfg["soft"], notes, n)
    if not cfg["loud"]:
        return soft
    if not cfg["soft"]:          # supporting stops only: they enter with the registration
        return (_play(preset, cfg["loud"], notes, n) * w[:, None]).astype(np.float32)
    loud = _play(preset, cfg["loud"], notes, n)
    comp = 10 ** (-loud_minus_soft_db(preset) * w / 20)
    if cfg["set"] == "vcsl":     # different recordings: equal-power crossfade
        y = soft * np.sqrt(1 - w)[:, None] + loud * np.sqrt(w)[:, None] * 10 ** (-loud_minus_soft_db(preset) / 20)
        return y.astype(np.float32)
    return ((soft + loud * w[:, None]) * comp[:, None]).astype(np.float32)


if __name__ == "__main__":   # quick look: python organ.py <preset> -> pitch of a few pipes
    import sys
    pr = sys.argv[1] if len(sys.argv) > 1 else "org_burea"
    cfg = PRESETS[pr]
    for r in cfg["soft"] + cfg["loud"]:
        ok = [k for k in range(*((PEDAL_KEYS if cfg["pedal"] else MANUAL_KEYS))) if pipe(cfg["set"], r, k, cfg["pedal"])]
        print(pr, r, f"{len(ok)} keys", ok[:3], "...", ok[-2:])
    print("loud - soft", round(loud_minus_soft_db(pr), 2), "dB")
    print(json.dumps({}))
