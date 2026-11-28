#!/usr/bin/env python3
"""ksso.py -- prototype: Kontakt 8 (VST3) in DawDreamer without a GUI, for
Spitfire Symphony Orchestra Discover (or any Kontakt library).

Start it through ./krun.sh (it sets DYLD_INSERT_LIBRARIES for
redirect/redirect.dylib; DYLD variables only work at process start).
Since the user ran (2026-11-27 12:03)
    chown -R sohma "/Users/Shared/Native Instruments" "/Users/Shared/NI Resources"
the path redirect is no longer needed for Kontakt to start, but the NSAlert
handler still is: Kontakt's headless path shows modal alerts ("cannot be
recalled ... missing content", demo-mode prompt) that block a Python host
forever.  krun.sh also keeps the test runs away from the real Kontakt prefs.

Commands
  capture <name>   ONE-OFF, needs the GUI: opens Kontakt's editor on an empty
                   state; load the .nki(s) by drag & drop (one instrument per
                   MIDI channel if you like), set articulation lock / mics,
                   then CLOSE the window.  The state is saved to
                   states/<name>.state and immediately re-tested headless.
                   (Encrypted library instruments - all Spitfire Kontakt
                   libraries - cannot be built by script: Kontakt encrypts the
                   whole multi with the library key, so Kontakt must save it.)
  test <name>      headless: recall states/<name>.state and play a few notes
  render <name> <midi> <seconds> <out.wav>
                   headless render of an absolute-time MIDI file
Python use: render_midi(state_path, midi_path, seconds) -> float32 (n, 2)
"""
from __future__ import annotations

import kexit  # noqa: E402  (os._exit at the end: Kontakt crashes in its exit-time destructors)

kexit.install()

import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PLUGIN = "/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3"
EMPTY = HERE / "out" / "k8_empty.state"
STATES = HERE / "states"
SR, BLOCK = 44100, 512


def _engine(state: Path | None):
    import dawdreamer as daw
    eng = daw.RenderEngine(SR, BLOCK)
    p = eng.make_plugin_processor("kontakt", PLUGIN)
    if state is not None:
        p.load_state(str(state))   # blocks until the instrument and its preload buffers are in
    eng.load_graph([(p, [])])
    return eng, p


def render_midi(state: Path, midi_path: Path, seconds: float) -> np.ndarray:
    """absolute-time MIDI (job MIDI) -> float32 (n, 2); Kontakt outputs 1/2"""
    eng, p = _engine(state)
    p.load_midi(str(midi_path), clear_previous=True, beats=False, all_events=True)
    eng.load_graph([(p, [])])
    eng.render(seconds)
    return eng.get_audio()[:2].T.astype(np.float32).copy()


def capture(name: str) -> Path:
    eng, p = _engine(EMPTY if EMPTY.exists() else None)
    print("Kontakt's window opens now: load the instrument(s), then close the window.")
    p.open_editor()                # blocks until the window is closed
    STATES.mkdir(exist_ok=True)
    dst = STATES / f"{name}.state"
    p.save_state(str(dst))
    print(f"saved {dst} ({dst.stat().st_size} bytes)")
    return dst


def view(state: Path) -> None:
    """open Kontakt's editor on an existing state, only to look at it (nothing is saved)"""
    eng, p = _engine(state)
    p.open_editor()                # blocks until the window is closed


def test(name: str, note: int = 60) -> None:
    import mido
    st = STATES / f"{name}.state"
    tmp = HERE / "out" / f"_test_{name}.mid"
    mid = mido.MidiFile(ticks_per_beat=960)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120)))
    tr.append(mido.Message("note_on", note=note, velocity=100, time=480))
    tr.append(mido.Message("note_off", note=note, velocity=0, time=1920 * 2))
    mid.save(tmp)
    t0 = time.time()
    a = render_midi(st, tmp, 4.0)
    print(f"{name}: {time.time() - t0:.1f} s, peak {np.abs(a).max():.3g}")


def main():
    cmd = sys.argv[1]
    if cmd == "capture":
        capture(sys.argv[2])
        test(sys.argv[2])
    elif cmd == "test":
        test(sys.argv[2])
    elif cmd == "view":
        view(Path(sys.argv[2]))
    elif cmd == "render":
        import soundfile as sf
        name, midi, secs, out = sys.argv[2], Path(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
        sf.write(out, render_midi(STATES / f"{name}.state", midi, secs), SR, subtype="FLOAT")


if __name__ == "__main__":
    main()
