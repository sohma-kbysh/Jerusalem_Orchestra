"""common.py -- shared loaders for the Route 6 audio analysis.

Run with the analysis venv:
    _env_analysis.nosync/bin/python scripts/analysis/<script>.py   (from this piece's folder)

Time conventions
- "beat" = quarter note.  For the z4kky song, beat 0 = Studio One bar 1 (as in scripts/video/union.py).
- For the piano MIDI (midi/source_piano_n1133.mid), beat 0 = bar 1 downbeat (pickup at beat -1.5),
  as in scripts/voices.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "analysis" / "fig"
CACHE = ROOT / "analysis" / "cache"
FIG.mkdir(parents=True, exist_ok=True)

ORIG = {
    "SS": ROOT / "source/original/Route 6 (Spring⧸Summer) - Pokemon BW [C6tjVKSK0yk].wav",
    "AW": ROOT / "source/original/Route 6 (Autumn⧸Winter) - Pokemon BW [wJ2VC0EV8TU].wav",
    "SS2": ROOT / "source/original/Route 6 Spring (Summer) - Pokémon Black & White [6SWERarv0zE].wav",
}
Z4 = ROOT / "source/video/z4kky_audio.wav"
PIANO = ROOT / "midi/source_piano_n1133.mid"

NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']


def nm(p: int) -> str:
    return f"{NAMES[p % 12]}{p // 12 - 1}"


def load(path, sr=22050, mono=True):
    x, fs = sf.read(str(path), always_2d=True)
    x = x.T
    if mono:
        x = x.mean(0)
    if fs != sr:
        import librosa
        x = librosa.resample(x, orig_sr=fs, target_sr=sr, res_type="soxr_hq")
    return x.astype(np.float32), sr


def union_notes(top=90):
    """Read-only import of the main session's video note union (do not edit union.py)."""
    sys.path.insert(0, str(ROOT / "scripts" / "video"))
    import union  # noqa
    return union.load(top)


def piano_notes():
    sys.path.insert(0, str(ROOT / "scripts"))
    import voices  # noqa
    return voices.load()


def notes_chroma(notes, b0, b1, res=0.25, weight_len=True):
    """Pitch-class chroma (12 x frames) from a note list with s/d/p in beats, frames of `res` beats."""
    nfr = int(round((b1 - b0) / res))
    C = np.zeros((12, nfr))
    for n in notes:
        s, e = n["s"], n["s"] + n["d"]
        i0 = int(np.floor((s - b0) / res)); i1 = int(np.ceil((e - b0) / res))
        i0, i1 = max(i0, 0), min(i1, nfr)
        if i1 <= i0:
            continue
        # decaying weight: attack strongest
        w = np.exp(-np.arange(i1 - i0) * res / 2.0) if weight_len else np.ones(i1 - i0)
        C[n["p"] % 12, i0:i1] += w
    return C


def notes_pianoroll(notes, b0, b1, res=0.25, lo=21, hi=109):
    nfr = int(round((b1 - b0) / res))
    R = np.zeros((hi - lo, nfr))
    for n in notes:
        i0 = int(np.floor((n["s"] - b0) / res)); i1 = int(np.ceil((n["s"] + n["d"] - b0) / res))
        i0, i1 = max(i0, 0), min(i1, nfr)
        if lo <= n["p"] < hi and i1 > i0:
            R[n["p"] - lo, i0:i1] = 1
    return R


def norm_cols(M, eps=1e-9):
    return M / (np.linalg.norm(M, axis=0, keepdims=True) + eps)


def cos(a, b, eps=1e-9):
    a = a.ravel(); b = b.ravel()
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + eps))
