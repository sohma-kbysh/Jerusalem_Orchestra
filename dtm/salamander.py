#!/usr/bin/env python3
"""
salamander.py -- the Salamander Grand Piano V3 (Alexander Holm, CC BY 3.0; Yamaha C5,
16 velocity layers, sampled in minor thirds) as an SFZ whose hammer strikes land on
the note-on.

Every note sample begins with 6-56 ms of quiet key-action noise before the strike
(median 14 ms; measured 2026-12-08 for Native Faith), so as shipped the piano speaks
about 14 ms late, with +-3 ms of jitter from sample to sample.  This writes
libraries/Salamander/SalamanderGrandPiano-aligned.sfz: the shipped
SalamanderGrandPiano-V3+20200602.sfz with an offset= on each of its 480 note
regions, so that the sample's first frame above 0.1 x its peak (-20 dB) is played
LEAD_MS after the note-on.  Release, pedal and hammer-noise samples are left as
they are.  It starts with <control> default_path=pkg/<folder>/, which the piece
render scripts turn absolute (they make a copy with absolute sample paths).

Not the "Retuned" SFZ: it only adds tune= per region, which puts A4 4 cents flat
and A1-A2 10-18 cents flat against the strings; the plain one has A4 at -0.1 cents.

Get the library (742 MB) from https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html,
SalamanderGrandPiano-SFZ+FLAC-V3+20200602.tar.gz, unpacked into libraries/Salamander/pkg/.

    python dtm/salamander.py
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "libraries" / "Salamander"
PKG = LIB / "pkg" / "SalamanderGrandPiano-SFZ+FLAC-V3+20200602"
SHIPPED = PKG / "SalamanderGrandPiano-V3+20200602.sfz"
SFZ = LIB / "SalamanderGrandPiano-aligned.sfz"
LEAD_MS = 2.0
STRIKE = 0.1                    # the strike: the first frame above this fraction of the sample's peak
NOTE_SAMPLE = re.compile(r"sample=(samples/[A-G]#?\d+v\d+\.flac)")


def strike_frame(path: Path) -> tuple[int, int]:
    """(frame of the strike, sample rate)"""
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    env = np.abs(x).max(1)
    return int(np.argmax(env > env.max() * STRIKE)), sr


def main():
    text = SHIPPED.read_text().replace("\r\n", "\n")
    if "default_path" in text:
        raise SystemExit(f"{SHIPPED.name} has a default_path of its own: check before rewriting it")
    leads = []

    def add_offset(m):
        frame, sr = strike_frame(PKG / m.group(1))
        off = max(0, frame - int(round(LEAD_MS * sr / 1000)))
        leads.append(frame / sr * 1000)
        return f"{m.group(0)} offset={off}"

    body = NOTE_SAMPLE.sub(add_offset, text)
    rel = PKG.relative_to(LIB).as_posix()
    SFZ.write_text(f"// {SHIPPED.name} with each note sample's hammer strike {LEAD_MS:g} ms after the note-on\n"
                   f"// (written by dtm/salamander.py)\n<control> default_path={rel}/\n\n" + body)
    a = np.array(leads)
    print(f"{len(a)} note regions; strike was {np.median(a):.1f} ms in (median; {a.min():.1f}-{a.max():.1f}) "
          f"-> {LEAD_MS:g} ms\nwrote {SFZ}")


if __name__ == "__main__":
    main()
