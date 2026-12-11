#!/usr/bin/env python3
"""
drumkit.py -- the drum kit: GeneralUser GS drum sounds as one-shots, mapped in an
SFZ that sfizz plays with a real hi-hat choke.  Writes _kit.nosync/drums.sfz,
_kit.nosync/samples/*.flac and _kit.nosync/kit.json (local: the samples are
GeneralUser GS's, rendered).

Why not the converted SFZ kits in libraries/GeneralUser_GS/sfz (measured
2026-12-07, docs/sounds.md): the SF2 -> SFZ conversion lets instrument-level
key ranges override the preset's instead of intersecting them (Agogo and Wood
Block zones sound under every key 0-64), writes preset-level filter offsets as
absolute cutoffs (1.3 Hz on the toms: silent) and drops the exclusive classes
(no hi-hat choke).  FluidSynth plays the SF2 itself correctly, but its choke
is slow (about -20 dB after 185 ms).  So each (kit, note, velocity) the part
uses is rendered once from GeneralUser-GS.sf2 with FluidSynth (reverb and chorus
off, the source's 10-tick notes, so the SF2 release is included), and sfizz
plays the one-shots: hats 42 / 44 / 46 in one choke group (any hat cuts a
ringing hat in 80 ms; note_polyphony 1 for a re-struck open hat, which off_by
does not choke), snares, toms and cymbals fading a re-struck ring.

    python drumkit.py [--force]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import mido
import numpy as np
import soundfile as sf

from _paths import REPO, ROOT

SF2 = REPO / "libraries" / "GeneralUser_GS" / "GeneralUser-GS.sf2"
KIT = ROOT / "_kit.nosync"
SOURCE = ROOT / "source" / "original.mid"
SR = 44100
NOTE_S = 10 / 96 * 60 / 164          # the source's drum notes: 10 ticks at 96 tpq
FLUID_DELAY = 64                     # FluidSynth starts a tick-0 note at sample 64
SFIZZ_UNITY_DB = 7.37                # sfizz_render plays a sample at -7.37 dB with CC7 127 (measured)
GRID = (16, 40, 64, 90, 115, 127)    # velocity layers besides the ones the source uses

STD1, STD2, ROOM, POWER = 0, 1, 8, 16
KIT_NAME = {STD1: "Standard 1", STD2: "Standard 2", ROOM: "Room", POWER: "Power"}
HAT_OFF_S = 0.08
# key: (GS kit program, its note, trim dB (matched to Standard 1's note at velocity 100), re-strike fade s, hat)
#   kick        Standard 1 (Standard Kick 2): tight, 86 Hz, gone in 80 ms at 164 bpm four-on-the-floor
#   kick alt    Power (gated kick): more sub and click, but rings 0.31 s; on key 36, unused
#   snares      Power (v4): a big snare, body (120-400 Hz) +7 dB re 1.5-6 kHz, -20 dB 170 ms after the hit.
#               v1-v3 had Standard 2's, the brightest and thinnest (-1.3 dB, centroid 3.2 kHz): too light by ear
#   side stick  Power's (the groove's off-beat, 234 hits), with Standard 1's snare 8 dB under it for weight (v4)
#   toms        Room: Standard's ring 2.4-3.6 s to -40 dB and would smear the fills
#   hats, cymbals        Standard 1: the brightest hats
KEYS = {
    35: (STD1, 35, 0.0, None, False),
    36: (POWER, 35, -2.5, None, False),
    37: [(POWER, 37, 0.0, None, False), (STD1, 38, -8.0, 0.10, False)],
    38: (POWER, 38, -2.4, 0.10, False),
    40: (POWER, 40, -2.0, 0.10, False),
    41: (ROOM, 41, -1.0, 0.10, False),
    43: (ROOM, 43, -1.5, 0.10, False),
    45: (ROOM, 45, 0.5, 0.10, False),
    42: (STD1, 42, 0.0, HAT_OFF_S, True),
    44: (STD1, 44, 0.0, HAT_OFF_S, True),
    46: (STD1, 46, 0.0, HAT_OFF_S, True),
    49: (STD1, 49, 0.0, 0.20, False),
    51: (STD1, 51, 3.0, 0.20, False),         # GeneralUser's ride is 8 dB under its crash
    55: (STD1, 55, 0.0, 0.20, False),
    57: (STD1, 57, 0.0, 0.20, False),
}


def source_velocities() -> dict[int, set[int]]:
    out: dict[int, set[int]] = {}
    for msg in mido.MidiFile(SOURCE):
        if msg.type == "note_on" and msg.velocity > 0 and msg.channel == 9:
            out.setdefault(msg.note, set()).add(msg.velocity)
    return out


def oneshot(prog: int, note: int, vel: int, path: Path, length_s: float = 16.0) -> None:
    """one drum hit from the SF2 (FluidSynth), trimmed after it falls 90 dB under its peak"""
    with tempfile.TemporaryDirectory() as td:
        mid, wav = Path(td) / "hit.mid", Path(td) / "hit.wav"
        tr = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=500000, time=0),
                             mido.Message("program_change", channel=9, program=prog, time=0),
                             mido.Message("note_on", channel=9, note=note, velocity=vel, time=0),
                             mido.Message("note_off", channel=9, note=note, velocity=0,
                                          time=int(round(NOTE_S * 960 * 2))),
                             mido.Message("control_change", channel=9, control=110, value=0,
                                          time=int(length_s * 960 * 2))])
        m = mido.MidiFile(ticks_per_beat=960)
        m.tracks.append(tr)
        m.save(mid)
        subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "1.0", "-r", str(SR), "-O", "float",
                        "-T", "wav", "-F", str(wav), str(SF2), str(mid)], check=True, capture_output=True)
        x, sr = sf.read(wav, dtype="float64", always_2d=True)
    assert sr == SR
    x = x[FLUID_DELAY:]
    a = np.abs(x).max(1)
    end = min(len(x), np.where(a > a.max() * 10 ** (-90 / 20))[0][-1] + int(0.02 * SR))
    x = x[:end].copy()
    nf = min(int(0.01 * SR), len(x))
    x[-nf:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, nf)))[:, None]
    sf.write(path, x, SR, subtype="PCM_24")


def build_kit(keys: dict, kit: Path, force: bool = False) -> Path:
    """keys: key -> layer or [layers], a layer (GS kit program, its note, trim dB, re-strike fade s,
    hat); every layer of a key sounds on it.  Writes kit/drums.sfz, kit/kit.json, kit/samples/"""
    (kit / "samples").mkdir(parents=True, exist_ok=True)
    used = source_velocities()
    lines = ["// Native Faith drum kit: GeneralUser GS 2.0.3 one-shots (FluidSynth), built by drumkit.py",
             "<control>", " default_path=samples/", " set_cc7=127", "",
             "<global>", f" loop_mode=one_shot amp_veltrack=0 pitch_keytrack=0 global_volume={SFIZZ_UNITY_DB}", ""]
    manifest = {}
    for key in sorted(keys):
        layers = keys[key] if isinstance(keys[key], list) else [keys[key]]
        manifest[key] = []
        for prog, src, trim, off_s, hat in layers:
            vels = sorted(used.get(35 if key == 36 else key, set()) | set(GRID))   # the key's own velocities
            opts = [f"volume={trim:g}"] if trim else []
            if hat:
                opts += ["group=1", "off_by=1"]
            if off_s:
                opts += ["note_polyphony=1", "off_mode=time", f"off_time={off_s}"]
            lines.append(f"<group> // key {key} <- {KIT_NAME[prog]} (bank 128 prog {prog}) note {src}")
            if opts:
                lines.append(" " + " ".join(opts))
            for i, v in enumerate(vels):
                lo = 1 if i == 0 else (vels[i - 1] + v) // 2 + 1
                hi = 127 if i == len(vels) - 1 else (v + vels[i + 1]) // 2
                fn = f"gs{prog:03d}_n{src}_v{v:03d}.flac"
                if force or not (kit / "samples" / fn).exists():
                    oneshot(prog, src, v, kit / "samples" / fn)
                lines.append(f"<region> key={key} lovel={lo} hivel={hi} sample={fn}")
            lines.append("")
            manifest[key].append(dict(kit=KIT_NAME[prog], program=prog, note=src, trim_db=trim,
                                      refire_fade_s=off_s, hat_choke=hat, velocity_layers=vels))
            print(f"  {key}: {KIT_NAME[prog]:10s} note {src}, {len(vels)} layers", flush=True)
    (kit / "drums.sfz").write_text("\n".join(lines))
    (kit / "kit.json").write_text(json.dumps(manifest, indent=1))
    print("wrote", kit / "drums.sfz")
    return kit / "drums.sfz"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    build_kit(KEYS, KIT, a.force)


if __name__ == "__main__":
    main()
