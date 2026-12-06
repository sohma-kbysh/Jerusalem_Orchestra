#!/usr/bin/env python3
"""
synth.py -- a small subtractive synth for lead lines (engine "synth" in render.py).

Each note: band-limited oscillators (PolyBLEP square / saw), `voices` of them spread
over detune_cents and across the stereo field, an optional layer an octave up
(octave_db re the main layer; ZUN's "Oct.JP Saw" is such an octave-doubled saw),
delayed vibrato, an ADSR, a low-pass (two one-pole stages) whose cutoff follows
velocity, and the velocity as gain (40 log10 (v / 127), as GS).

Job keys (all optional): wave ("square" | "saw"), voices, detune_cents, octave_db,
attack, decay, sustain (0..1), release (s), cutoff (Hz at velocity 127), vib_cents,
vib_hz, vib_delay (s).
"""
from __future__ import annotations

import mido
import numpy as np
import soundfile as sf
from scipy.signal import lfilter

SR = 44100
DEFAULTS = dict(wave="square", voices=2, detune_cents=6.0, octave_db=None, attack=0.004, decay=0.25, sustain=0.75, release=0.12,
                cutoff=5000.0, vib_cents=12.0, vib_hz=5.5, vib_delay=0.25)


def notes_of(midi) -> list[tuple[float, float, int, int]]:
    m = mido.MidiFile(midi)
    t, on, out = 0.0, {}, []
    for msg in m:                                  # iterating a MidiFile gives seconds
        t += msg.time
        if msg.type == "note_on" and msg.velocity > 0:
            on[msg.note] = (t, msg.velocity)
        elif msg.type in ("note_on", "note_off") and msg.note in on:
            s, v = on.pop(msg.note)
            out.append((s, t, msg.note, v))
    return sorted(out)


def _polyblep(phase: np.ndarray, dt: np.ndarray) -> np.ndarray:
    y = np.zeros_like(phase)
    a = phase < dt
    x = phase[a] / dt[a]
    y[a] = x + x - x * x - 1
    b = phase > 1 - dt
    x = (phase[b] - 1) / dt[b]
    y[b] = x * x + x + x + 1
    return y


def osc(freq: np.ndarray, wave: str, phase0: float) -> np.ndarray:
    dt = freq / SR
    phase = (phase0 + np.cumsum(dt)) % 1.0
    if wave == "saw":
        return 2 * phase - 1 - _polyblep(phase, dt)
    sq = np.where(phase < 0.5, 1.0, -1.0)
    return sq + _polyblep(phase, dt) - _polyblep((phase + 0.5) % 1.0, dt)


def voice(on: float, off: float, pitch: int, vel: int, p: dict, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int((off - on + p["release"]) * SR) + 1
    t = np.arange(n) / SR
    f0 = 440.0 * 2 ** ((pitch - 69) / 12)
    vib = np.clip((t - p["vib_delay"]) / 0.3, 0, 1) * p["vib_cents"] * np.sin(2 * np.pi * p["vib_hz"] * t)
    out = np.zeros((n, 2))
    nv = max(1, int(p["voices"]))
    layers = [(0, 1.0)] + ([(12, 10 ** (p["octave_db"] / 20))] if p["octave_db"] is not None else [])
    for shift, g in layers:
        for i in range(nv):
            d = p["detune_cents"] * ((i / (nv - 1) - 0.5) if nv > 1 else 0.0)
            pan = (i / (nv - 1) - 0.5) * 0.8 if nv > 1 else 0.0
            f = f0 * 2 ** ((vib + d + 100 * shift) / 1200)
            v = osc(f, p["wave"], rng.random()) * g / np.sqrt(nv)
            out[:, 0] += v * np.sqrt(0.5 - pan / 2)
            out[:, 1] += v * np.sqrt(0.5 + pan / 2)
    # ADSR
    held = off - on
    env = np.where(t < p["attack"], t / p["attack"],
                   p["sustain"] + (1 - p["sustain"]) * np.exp(-(t - p["attack"]) / max(p["decay"], 1e-3)))
    k = int(held * SR)
    if k < n:
        env[k:] = env[k] * np.exp(-(t[k:] - held) / (p["release"] / 4))
    # low-pass, cutoff by velocity (two one-pole stages)
    fc = p["cutoff"] * (0.35 + 0.65 * vel / 127)
    a = np.exp(-2 * np.pi * fc / SR)
    for _ in range(2):
        out = lfilter([1 - a], [1, -a], out, axis=0)
    return out * env[:, None] * 10 ** (40 * np.log10(vel / 127) / 20) * 0.3


def render(job: dict, midi, out_wav, length_s: float) -> None:
    p = {**DEFAULTS, **{k: job[k] for k in DEFAULTS if k in job}}
    y = np.zeros((int(length_s * SR), 2))
    for i, (on, off, pitch, vel) in enumerate(notes_of(midi)):
        v = voice(on, off, pitch, vel, p, seed=i)
        a = int(on * SR)
        e = min(len(y), a + len(v))
        y[a:e] += v[:e - a]
    sf.write(out_wav, y.astype(np.float32), SR, subtype="FLOAT")
