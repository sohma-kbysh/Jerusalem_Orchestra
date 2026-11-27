#!/usr/bin/env python3
"""
onsets.py -- where a rendered part's notes are actually heard (A13).

For a job (its MIDI + its rendered WAV) the audible onset of each note-on is
the peak of the positive spectral flux (200-4000 Hz, 23 ms frames every 5 ms)
in -60..+120 ms around it; the job's lag is the median over its notes.

a12t1, lag re the note-on: VPO3 basses +60 ms, organ +45, BBC cellos +44,
VSCO clarinets +36..42, tuba +36, ... trumpets -5, BBC Vn I -25 ms: an
85 ms spread between sections -- an orchestra that is not together.  Real
players start slow-speaking instruments early; mix.py does the same by
moving every part so that its median onset lands ENSEMBLE_TARGET_MS after
the note-on (mix.ENSEMBLE_ALIGN).
"""
from __future__ import annotations

import json
from pathlib import Path

import mido
import numpy as np

SR = 44100
HOP, N = int(0.005 * SR), 1024
_WIN = np.hanning(N)
_F = np.fft.rfftfreq(N, 1 / SR)
_BAND = (_F > 200) & (_F < 4000)


def flux(x: np.ndarray) -> np.ndarray:
    m = x.mean(1) if x.ndim == 2 else x
    frames = np.lib.stride_tricks.sliding_window_view(m, N)[::HOP] * _WIN
    S = np.log1p(1000 * np.abs(np.fft.rfft(frames, axis=1))[:, _BAND])
    return np.concatenate([[0.0], np.maximum(0, np.diff(S, axis=0)).sum(1)])


def note_ons(midi_path: Path) -> list[float]:
    mid = mido.MidiFile(midi_path)
    t, ons = 0.0, []
    for msg in mid.tracks[0]:
        t += mido.tick2second(msg.time, mid.ticks_per_beat, 500000)
        if msg.type == "note_on" and msg.velocity > 0:
            ons.append(round(t, 3))
    return sorted(set(ons))


def lags_ms(x: np.ndarray, ons: list[float]) -> np.ndarray:
    fl = flux(x)
    out = []
    for o in ons:
        c = (o * SR - N / 2) / HOP
        a, b = int(c - 0.06 * SR / HOP), int(c + 0.12 * SR / HOP)
        if a < 1 or b >= len(fl) or fl[a:b].max() <= 0:
            continue
        out.append((a + int(np.argmax(fl[a:b])) - c) * HOP / SR * 1000)
    return np.array(out)


def job_lag_ms(name: str, x: np.ndarray, midi_path: Path, cache: Path) -> float | None:
    """median onset lag of a job (None: fewer than 5 notes), cached by file stamps"""
    wav = cache.parent / "jobs" / f"{name}.wav"
    key = f"{name}:{wav.stat().st_mtime_ns}:{Path(midi_path).stat().st_mtime_ns}"
    db = json.loads(cache.read_text()) if cache.exists() else {}
    if key not in db:
        l = lags_ms(x, note_ons(midi_path))
        db = {k: v for k, v in db.items() if not k.startswith(name + ":")}
        db[key] = float(np.median(l)) if len(l) >= 5 else None
        cache.write_text(json.dumps(db))
    return db[key]
