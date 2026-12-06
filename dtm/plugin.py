#!/usr/bin/env python3
"""
plugin.py -- headless rendering of a one-track MIDI file through a VST2 / VST3
instrument (DawDreamer).

For instruments that need no GUI to pick their sound: one bundle = one
instrument (the Maize Sampler players Iowa Piano and VS Upright Piano 1, see
research/ssd_plugins/REPORT.md), or any plugin whose sound is recalled from a
saved state file (PluginProcessor.save_state / load_state).

The MIDI is read with mido: any tick resolution, the file's whole tempo map
(set_tempo in any track), the note, controller (CC64 etc.), pitch-bend and
pressure events of every track.  Notes are transposed, then everything is
written again as a sample-exact temporary file (ticks_per_beat 22050 at
120 bpm: one tick = one sample at 44.1 kHz) that DawDreamer loads with
all_events.  Every render builds a fresh RenderEngine and keeps the temporary
MIDI in its own temporary directory, so several processes can render at once.

Some players clamp their output at 0 dBFS (both pianos below: the Native Faith
piano part, velocities 95-127, hit the clamp on 7 000 / 91 000 samples).  A
clamped job is rendered again with CC7 (volume) lowered and the measured CC7
gain undone, so the WAV can exceed 0 dBFS and the mix sets the level.

Known instruments (no parameters, audio on outputs 0-1 only; CC7 / CC11 are
pure gain, CC64 works, pitch bend is +-2 semitones).  Send them no CC11: on
Iowa Piano a CC11 127 in the job undid the lowered CC7 (Native Faith,
2026-12-07: it still clamped with CC7 60); apply expression as a gain on the
rendered WAV instead.
  Iowa Piano (VST2)          ~/Library/Audio/Plug-Ins/VST/Iowa Piano.vst
                             sounds an octave low: transpose=+12 (without it
                             keys A#0-G#1 are silent).  Velocity layers
                             1-~40 / ~40-79 / 80-127 (the level is continuous);
                             voices sum linearly (bit-exact)
  VS Upright Piano 1 (VST2)  ~/Library/Audio/Plug-Ins/VST/VSUpright_v1_AU.vst
                             layers 1-64 / 65-101 / 102-127 (+9 dB step at 102),
                             2-way round robin

Usage:
  python dtm/plugin.py <plugin> <midi> <out.wav> [--transpose N] [--tail S]
                       [--end S] [--state FILE]
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import numpy as np

SR = 44100
BLOCK = 512
WARMUP_S = 0.5      # silent pre-roll before the MIDI (lets a sampler finish loading)
_TPQ = SR // 2      # temporary MIDI: 22050 ticks per quarter at 120 bpm = 1 tick per sample
# Iowa Piano and VS Upright clamp their output at +-1.0 (VS Upright: one note
# at velocity 127 peaks at -3 dBFS, so chords clip).  Both take CC7 as a pure
# gain applied before the clamp (60 dB over 0..127, linear in dB; Iowa's
# default level = CC7 ~118, VS Upright's = 127), so a clamped job is rendered
# again with CC7 lowered and the gain measured on one probe note is undone.
CLAMP = 0.9999
HEADROOM_CC7 = (100, 80, 60)  # tried in turn: -12.8 / -22.2 / -31.6 dB re CC7 127 on these players

IOWA = Path.home() / "Library/Audio/Plug-Ins/VST/Iowa Piano.vst"
VS_UPRIGHT = Path.home() / "Library/Audio/Plug-Ins/VST/VSUpright_v1_AU.vst"
IOWA_TRANSPOSE = 12

_KEEP = {"note_on", "note_off", "control_change", "pitchwheel", "aftertouch", "polytouch"}


def midi_events(midi: Path, transpose: int = 0) -> list[tuple[int, "mido.Message"]]:
    """(sample, message) of every note / controller event, on the file's tempo map"""
    import mido
    m = mido.MidiFile(midi)
    if m.type == 2:
        raise ValueError(f"{midi}: type-2 MIDI (independent sequences) is not supported")
    tempo, sec, out, dropped = 500000, 0.0, [], 0
    for msg in mido.merge_tracks(m.tracks):           # tempo map across all tracks
        sec += mido.tick2second(msg.time, m.ticks_per_beat, tempo)
        if msg.type == "set_tempo":
            tempo = msg.tempo
            continue
        if msg.type not in _KEEP:
            continue
        if msg.type in ("note_on", "note_off", "polytouch") and transpose:
            n = msg.note + transpose
            if not 0 <= n <= 127:
                dropped += 1
                continue
            msg = msg.copy(note=n)
        out.append((int(round(sec * SR)), msg.copy(time=0)))
    if dropped:
        print(f"plugin.py: {dropped} events outside 0-127 after transpose {transpose:+d} dropped",
              file=sys.stderr)
    return out


def _write_sample_midi(events, path: Path) -> None:
    import mido
    m = mido.MidiFile(ticks_per_beat=_TPQ)
    tr = mido.MidiTrack()
    m.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000, time=0))
    now = 0
    for s, msg in events:                              # merge_tracks order is kept (stable)
        tr.append(msg.copy(time=s - now))
        now = s
    m.save(path)


def _render_events(plugin, events, n: int, state) -> np.ndarray:
    """one fresh RenderEngine: events -> float32 (n, 2), outputs 0-1"""
    import dawdreamer as daw
    with tempfile.TemporaryDirectory(prefix="plugin_render_") as tmp:
        mid = Path(tmp) / "job.mid"
        _write_sample_midi(events, mid)
        eng = daw.RenderEngine(SR, BLOCK)
        p = eng.make_plugin_processor("inst", str(plugin))
        if state is not None:
            p.load_state(str(state))
        eng.load_graph([(p, [])])
        if WARMUP_S:
            eng.render(WARMUP_S)
        p.load_midi(str(mid), clear_previous=True, beats=False, all_events=True)
        eng.load_graph([(p, [])])
        eng.render(n / SR + BLOCK / SR)               # at least n samples
        a = eng.get_audio()
    if a.shape[0] == 0:
        raise RuntimeError(f"{plugin}: no audio outputs")
    x = (a[:2] if a.shape[0] >= 2 else np.repeat(a[:1], 2, axis=0)).T.astype(np.float32)
    return np.concatenate([x, np.zeros((max(0, n - len(x)), 2), np.float32)])[:n]


def _cc7_gain(plugin, state, events, value: int) -> float | None:
    """level with CC7 = value re the plugin's default level, from the job's first
    note rendered twice (fresh instances: same round-robin sample); None if CC7
    is not a pure gain"""
    import mido
    on = next(((s, m) for s, m in events if m.type == "note_on" and m.velocity > 0), None)
    if on is None:
        return None
    note = [(int(0.1 * SR), on[1]), (int(0.6 * SR), mido.Message("note_off", channel=on[1].channel, note=on[1].note))]
    cc = [(0, mido.Message("control_change", channel=on[1].channel, control=7, value=value))]
    a = _render_events(plugin, note, int(1.5 * SR), state)
    b = _render_events(plugin, cc + note, int(1.5 * SR), state)
    ea, eb = float((a ** 2).sum()), float((b ** 2).sum())
    if ea <= 0 or eb <= 0:
        return None
    g = np.sqrt(eb / ea)
    return g if float(np.abs(a * g - b).max()) < 1e-3 * float(np.abs(b).max()) + 1e-6 else None


def render_midi(plugin: str | Path, midi: Path, out_wav: Path, end_s: float, tail_s: float,
                transpose: int = 0, state: Path | None = None) -> None:
    """render `midi` through the instrument `plugin` (a .vst / .vst3 bundle) and write
    out_wav: float32 stereo, exactly (end_s + tail_s) * SR samples, outputs 0-1.
    If the output reaches the clamp, the job is rendered again with CC7 lowered
    (HEADROOM_CC7) and the gain restored afterwards; the WAV may then exceed 0 dBFS."""
    import mido
    import soundfile as sf
    n = int(round((end_s + tail_s) * SR))
    events = midi_events(Path(midi), transpose)
    x = _render_events(plugin, events, n, state)
    clamped = float(np.abs(x).max()) >= CLAMP
    if clamped:
        why = "the MIDI sets CC7"
        if not any(m.type == "control_change" and m.control == 7 for _, m in events):
            chans = sorted({m.channel for _, m in events if hasattr(m, "channel")})
            for v in HEADROOM_CC7:
                g = _cc7_gain(plugin, state, events, v)
                if g is None:
                    why = "CC7 is not a pure gain"
                    break
                cc = [(0, mido.Message("control_change", channel=c, control=7, value=v)) for c in chans]
                y = _render_events(plugin, cc + events, n, state)
                why = f"even with CC7 {v}"
                if float(np.abs(y).max()) < CLAMP:
                    x, clamped = y / np.float32(g), False
                    print(f"plugin.py: {Path(midi).name}: clamped at the default level; rendered with "
                          f"CC7 {v} ({20 * np.log10(g):+.1f} dB) and restored", file=sys.stderr)
                    break
        if clamped:
            print(f"plugin.py: {Path(midi).name}: output clamped at 0 dBFS ({why})", file=sys.stderr)
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out_wav, x, SR, subtype="FLOAT")


def midi_end_s(midi: Path) -> float:
    """time of the file's last note / controller event"""
    ev = midi_events(Path(midi))
    return ev[-1][0] / SR if ev else 0.0


def main():
    import argparse
    import time
    ap = argparse.ArgumentParser(description="render a one-track MIDI file through a VST2/VST3 instrument")
    ap.add_argument("plugin")
    ap.add_argument("midi", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--transpose", type=int, default=0,
                    help="semitones added to every note (Iowa Piano: 12)")
    ap.add_argument("--end", type=float, default=None, help="seconds (default: the last MIDI event)")
    ap.add_argument("--tail", type=float, default=3.0, help="seconds after --end (default 3)")
    ap.add_argument("--state", type=Path, default=None, help="plugin state file to load")
    a = ap.parse_args()
    tr = a.transpose
    end = a.end if a.end is not None else midi_end_s(a.midi)
    t0 = time.time()
    render_midi(a.plugin, a.midi, a.out, end, a.tail, transpose=tr, state=a.state)
    import soundfile as sf
    x, _ = sf.read(a.out, dtype="float32")
    print(f"{a.out}: {len(x) / SR:.2f} s, transpose {tr:+d}, peak {20 * np.log10(np.abs(x).max() + 1e-12):.1f} dBFS,"
          f" {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
