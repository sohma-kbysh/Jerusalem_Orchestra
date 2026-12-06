#!/usr/bin/env python3
"""
export.py -- write the deliverables from a finished mix profile.

main  (export.py final):
  Jerusalem_master.wav        24-bit PCM, 44.1 kHz  (orchestra only)
  Jerusalem_master.mp3        MP3 320 kbps CBR (LAME via ffmpeg), ID3 tags
  stems/NN_<Instrument>.wav   24-bit; dry + own reverb returns, pre master bus,
                              carrying the master's loudness trim
alt   (export.py final_with_choir --alt):
  alt/Jerusalem_with_choir_master.wav / .mp3   (voice part as wordless choir)
  stems/14_Choir_optional.wav
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
TITLE = "Jerusalem (And did those feet in ancient time)"


def source_comment() -> str:
    """which libraries the rendered jobs actually used (from midi/jobs.json)"""
    import json
    presets = {j["preset"] for j in json.loads((ROOT / "midi" / "jobs.json").read_text())["jobs"]}
    bbc = any(p.startswith("bbc_") for p in presets)
    mus = any(p.startswith("muse_") for p in presets)
    vpo = any(not p.startswith(("bbc_", "muse_")) for p in presets)
    parts = ((["Spitfire BBC SO Discover (VST3 via DawDreamer)"] if bbc else [])
             + (["Muse Sounds (MuseScore Studio)"] if mus else []) + (["VPO3 samples via sfizz"] if vpo else []))
    return " + ".join(parts)


def write_pair(src: Path, wav: Path, mp3: Path, title: str):
    x, sr = sf.read(src, dtype="float64", always_2d=True)
    wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(wav, x, sr, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav),
                    "-codec:a", "libmp3lame", "-b:a", "320k", "-ar", "44100",
                    "-metadata", f"title={title}",
                    "-metadata", "artist=C. Hubert H. Parry (own orchestration) - programmatic production",
                    "-metadata", "composer=C. Hubert H. Parry", "-metadata", "lyricist=William Blake",
                    "-metadata", f"comment={source_comment()}; mixed with Pedalboard + DawDreamer",
                    str(mp3)], check=True)


def write_stem(p: Path, dst: Path):
    y, sr = sf.read(p, dtype="float64", always_2d=True)
    pk = np.abs(y).max()
    if pk >= 1.0:
        print(f"warning: stem {p.name} peaks at {20*np.log10(pk):.2f} dBFS, scaled for 24-bit")
        y = y / pk * 0.999
    sf.write(dst, y, sr, subtype="PCM_24")


def main(tag: str, alt: bool):
    src = ROOT / "renders" / f"Jerusalem_mix_{tag}.wav"
    cache = ROOT / "_render_cache.nosync" / f"stems_{tag}"
    sdir = ROOT / "stems"
    if alt:
        write_pair(src, ROOT / "alt" / "Jerusalem_with_choir_master.wav",
                   ROOT / "alt" / "Jerusalem_with_choir_master.mp3", TITLE + " [with wordless choir]")
        sdir.mkdir(exist_ok=True)
        for p in cache.glob("*_Choir.wav"):
            write_stem(p, sdir / "14_Choir_optional.wav")
        print("exported alt master + choir stem")
        return
    write_pair(src, ROOT / "Jerusalem_master.wav", ROOT / "Jerusalem_master.mp3", TITLE)
    if sdir.exists():
        shutil.rmtree(sdir)
    sdir.mkdir()
    for p in sorted(cache.glob("*.wav")):
        write_stem(p, sdir / p.name)
    print("exported Jerusalem_master.wav/.mp3 +", len(list(sdir.glob("*.wav"))), "stems")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0] if args else "final", "--alt" in sys.argv)
