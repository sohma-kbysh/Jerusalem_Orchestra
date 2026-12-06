#!/usr/bin/env python3
"""
bbc.py -- headless Spitfire BBC Symphony Orchestra Discover rendering.

The BBC SO plugin normally needs its GUI to pick an instrument.  Each NKS file
that ships with the library (NKS/*.nksf) holds a complete plugin state in its
PCHK chunk (JUCE "VC2!" + Spitfire XML).  Here that state is

  1. edited so that exactly one articulation is active (a_active),
  2. wrapped the way JUCE's VST3 host stores state (VstW / CcnK FBCh fxBank
     inside <VST3PluginState><IComponent> JUCE-base64 </IComponent>), and
  3. loaded into the VST3 with DawDreamer's PluginProcessor.load_state.

No GUI and no Spitfire App interaction is needed; the result is reproducible.
States are cached in libraries/BBCSO_states/<preset>.state.

Usage:
  python bbc.py states            # (re)build all state files in PRESETS
  python bbc.py list              # list patches and their articulations
"""
from __future__ import annotations

import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = Path("/Library/Audio/Plug-Ins/VST3/BBC Symphony Orchestra.vst3")
LIB = Path("/Volumes/Logitec1TB-SSD/Spitfire/Spitfire Audio - BBC Symphony Orchestra")
NKS_DIR = LIB / "NKS"
STATE_DIR = ROOT / "libraries" / "BBCSO_states"
SR = 44100
BLOCK = 512

# preset -> (NKS patch, articulation).  Discover has one long and one short
# technique per instrument; *_stacc presets use the short one, like VPO3.
PRESETS = {
    "bbc_violin1": ("Strings_Violins_1", "Long"),
    "bbc_violin1_stacc": ("Strings_Violins_1", "Short Spiccato"),
    "bbc_violin2": ("Strings_Violins_2", "Long"),
    "bbc_violin2_stacc": ("Strings_Violins_2", "Short Spiccato"),
    "bbc_viola": ("Strings_Violas", "Long"),
    "bbc_viola_stacc": ("Strings_Violas", "Short Spiccato"),
    "bbc_cello": ("Strings_Celli", "Long"),
    "bbc_cello_stacc": ("Strings_Celli", "Short Spiccato"),
    "bbc_bass": ("Strings_Basses", "Long"),
    "bbc_bass_stacc": ("Strings_Basses", "Short Spiccato"),
    "bbc_flute": ("Woodwinds_Flutes_a3", "Long"),
    "bbc_flute_stacc": ("Woodwinds_Flutes_a3", "Short Staccatissimo"),
    "bbc_oboe": ("Woodwinds_Oboes_a3", "Long"),
    "bbc_oboe_stacc": ("Woodwinds_Oboes_a3", "Short Staccatissimo"),
    "bbc_clarinet": ("Woodwinds_Clarinets_a3", "Long"),
    "bbc_clarinet_stacc": ("Woodwinds_Clarinets_a3", "Short Staccatissimo"),
    "bbc_bassoon": ("Woodwinds_Bassoons_a3", "Long"),
    "bbc_bassoon_stacc": ("Woodwinds_Bassoons_a3", "Short Staccatissimo"),
    "bbc_horn": ("Brass_Horns_a4", "Long"),
    "bbc_horn_stacc": ("Brass_Horns_a4", "Short Staccatissimo"),
    "bbc_trumpet": ("Brass_Trumpets_a3", "Long"),
    "bbc_trumpet_stacc": ("Brass_Trumpets_a3", "Short Staccatissimo"),
    "bbc_trombone": ("Brass_Tenor_Trombones_a3", "Long"),
    "bbc_trombone_stacc": ("Brass_Tenor_Trombones_a3", "Short Staccatissimo"),
    "bbc_basstrombone": ("Brass_Bass_Trombones_a2", "Long"),
    "bbc_basstrombone_stacc": ("Brass_Bass_Trombones_a2", "Short Staccatissimo"),
    "bbc_tuba": ("Brass_Tuba", "Long"),
    "bbc_tuba_stacc": ("Brass_Tuba", "Short Staccatissimo"),
}

# --------------------------------------------------------------------------
# JUCE MemoryBlock base64 (custom alphabet, little-endian 6-bit groups)
# --------------------------------------------------------------------------
_B64 = ".ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+"


def juce_b64_decode(s: str) -> bytes:
    size, data = s.split(".", 1)
    n = 0
    for i, ch in enumerate(data):
        n |= _B64.index(ch) << (6 * i)
    size = int(size)
    return (n & ((1 << (8 * size)) - 1)).to_bytes(size, "little")


def juce_b64_encode(b: bytes) -> str:
    n = int.from_bytes(b, "little")
    k = (len(b) * 8 + 5) // 6
    return f"{len(b)}." + "".join(_B64[(n >> (6 * i)) & 63] for i in range(k))


# --------------------------------------------------------------------------
# NKS (RIFF 'NIKS') -> Spitfire XML
# --------------------------------------------------------------------------
def nks_chunks(path: Path) -> dict[str, bytes]:
    b = path.read_bytes()
    assert b[:4] == b"RIFF" and b[8:12] == b"NIKS", path
    i, out = 12, {}
    while i + 8 <= len(b):
        cid = b[i:i + 4].decode("latin1")
        n = struct.unpack("<I", b[i + 4:i + 8])[0]
        out[cid] = b[i + 8:i + 8 + n]
        i += 8 + n + (n & 1)
    return out


def patch_xml(patch: str) -> str:
    pchk = nks_chunks(NKS_DIR / f"BBCSO_Discover_{patch}.nksf")["PCHK"]
    vc2 = pchk[4:]  # skip PCHK version word
    assert vc2[:4] == b"VC2!"
    # the stored size field is not reliable in these files (it can exceed the
    # chunk); JUCE clamps it too, so read up to the terminating NUL
    return vc2[8:].split(b"\x00", 1)[0].decode("utf-8")


def articulations(xml: str) -> list[str]:
    return [m.split(" - ")[-1] for m in re.findall(r'<SETTING id="a_name" value="([^"]*)"', xml)]


def select_articulation(xml: str, artic: str) -> str:
    """make exactly one articulation active (a_active 2 = selected)"""
    parts = re.split(r"(<ARTIC>)", xml)
    found = False
    out = [parts[0]]
    for k in range(1, len(parts), 2):
        body = parts[k + 1]
        name = re.search(r'<SETTING id="a_name" value="([^"]*)"', body).group(1).split(" - ")[-1]
        on = name == artic and not found
        found |= on
        body = re.sub(r'(<SETTING id="a_active" value=")[^"]*(")', rf'\g<1>{2 if on else 0}\g<2>', body, count=1)
        out += [parts[k], body]
    if not found:
        raise KeyError(f"articulation {artic!r} not in {articulations(xml)}")
    return "".join(out)


def _component_template() -> bytes:
    """the plugin's own (empty) VST3 component state, as JUCE's host saves it"""
    import dawdreamer as daw
    eng = daw.RenderEngine(SR, BLOCK)
    p = eng.make_plugin_processor("tmpl", str(PLUGIN))
    tmp = STATE_DIR / "_template.bin"
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    p.save_state(str(tmp))
    b = tmp.read_bytes()
    tmp.unlink()
    s = re.search(rb"<IComponent>([^<]*)</IComponent>", b).group(1).decode()
    return juce_b64_decode(s)


def build_state(xml: str, template: bytes) -> bytes:
    head, rest = template[:16], template[16:]
    assert head[:4] == b"VstW" and rest[:4] == b"CcnK" and rest[8:12] == b"FBCh"
    xb = xml.encode("utf-8") + b"\x00"
    chunk = b"VC2!" + struct.pack("<I", len(xb) - 1) + xb
    pre = bytearray(rest[:160])                       # fxBank header (opaque chunk)
    pre[156:160] = struct.pack(">I", len(chunk))      # chunk size
    bank = bytes(pre) + chunk
    bank = bank[:4] + struct.pack(">I", len(bank) - 8) + bank[8:]
    comp = head + bank
    outer = ('<?xml version="1.0" encoding="UTF-8"?> <VST3PluginState><IComponent>'
             + juce_b64_encode(comp) + "</IComponent></VST3PluginState>").encode()
    return b"VC2!" + struct.pack("<I", len(outer)) + outer + b"\x00"


def build_all_states(names=None) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    tmpl = _component_template()
    for name, (patch, artic) in PRESETS.items():
        if names and name not in names:
            continue
        xml = select_articulation(patch_xml(patch), artic)
        (STATE_DIR / f"{name}.state").write_bytes(build_state(xml, tmpl))
        print(f"  {name:24s} <- {patch} / {artic}")


def state_path(preset: str) -> Path:
    p = STATE_DIR / f"{preset}.state"
    if not p.exists():
        build_all_states([preset])
    return p


# --------------------------------------------------------------------------
# rendering
# --------------------------------------------------------------------------
WARMUP_S = 4.0     # silent pre-roll so the sampler has loaded its patch
P_GLOBAL_TUNE = 11  # "Global Tune": 0..1 = -36..+36 semitones (pitch bend is ignored)
TIMING = STATE_DIR / "timing.json"


# library tuning (A6): f0 of sustained notes, median over the range, re A440
# equal temperament -- Trumpets a3 +3.5 cents (+2.5..+5.9), Horns a4 +4.6
# (+6.5 above Bb4, where they double the tune); trombones / bass trombones /
# tuba within +-3, VPO3 strings scatter +-5..9 around 0 from note to note.
# The trumpets and horns double the tune in unison with VPO3 violins / choir
# (ARRANGEMENT), so their offset is taken out with the Global Tune.
LIBRARY_TUNE_CENTS = {"trumpet": -3.5, "horn": -5.0}


def render_midi(preset: str, midi_path: Path, seconds: float, tune_cents: float = 0.0) -> np.ndarray:
    """render an absolute-time MIDI file (job MIDI) -> float32 (n, 2)"""
    tune_cents += LIBRARY_TUNE_CENTS.get(preset.replace("bbc_", "").removesuffix("_stacc"), 0.0)
    import dawdreamer as daw
    eng = daw.RenderEngine(SR, BLOCK)
    p = eng.make_plugin_processor("bbc", str(PLUGIN))
    p.load_state(str(state_path(preset)))
    eng.load_graph([(p, [])])
    eng.render(WARMUP_S)                       # let the patch load
    if tune_cents:
        p.set_parameter(P_GLOBAL_TUNE, 0.5 + tune_cents / 100.0 / 72.0)
    p.load_midi(str(midi_path), clear_previous=True, beats=False, all_events=True)
    eng.load_graph([(p, [])])
    eng.render(seconds)
    return eng.get_audio().T.astype(np.float32).copy()


# concert MIDI note in each instrument's middle register (for timing tests)
MID_NOTE = {"violin1": 67, "violin2": 67, "viola": 60, "cello": 50, "bass": 43, "flute": 76,
            "oboe": 69, "clarinet": 62, "bassoon": 50, "horn": 62, "trumpet": 69, "trombone": 57,
            "basstrombone": 45, "tuba": 41}
ADVANCE_MAX_MS = 150.0


def measure_timing() -> dict:
    """Onset of each long patch: time from note-on to -20 / -10 / -6 dB of the
    sustained level (median over 3 notes).  Spitfire longs speak slowly (BBC SO
    Violins ~40 ms to -20 dB but ~370 ms to -6 dB), so render.py advances BBC
    audio by the -10 dB time (capped) to put the perceived onset on the beat.
    'Tightness' cannot be changed by the host here (host automation is off in
    the plugin settings), so this is done after rendering instead."""
    import mido
    out = {}
    tmp = STATE_DIR / "_timing.mid"
    for name in PRESETS:
        if name.endswith("_stacc"):
            continue
        base = name.replace("bbc_", "")
        m = mido.MidiFile(ticks_per_beat=960)
        tr = mido.MidiTrack()
        m.tracks.append(tr)
        tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120)))
        notes = [MID_NOTE[base] + d for d in (-2, 0, 3)]
        now = 0
        for i, n in enumerate(notes):
            t_on = int((0.25 + 3.0 * i) * 1920)
            tr.append(mido.Message("note_on", note=n, velocity=80, time=t_on - now))
            tr.append(mido.Message("note_off", note=n, velocity=0, time=2 * 1920))
            now = t_on + 2 * 1920
        m.save(tmp)
        x = render_midi(name, tmp, 9.5).mean(axis=1)
        env = np.sqrt(np.convolve(x ** 2, np.ones(220) / 220, "same"))
        res = []
        for i in range(3):
            t0 = 0.25 + 3.0 * i
            e = env[int(t0 * SR):int((t0 + 2.0) * SR)]
            sus = np.median(e[int(1.0 * SR):int(1.8 * SR)])
            res.append([1000 * np.argmax(e > sus * 10 ** (-k / 20)) / SR for k in (20, 10, 6)])
        t20, t10, t6 = np.median(np.array(res), axis=0)
        out[name] = dict(onset_m20_ms=round(float(t20), 1), onset_m10_ms=round(float(t10), 1),
                         onset_m6_ms=round(float(t6), 1), advance_ms=round(float(min(t10, ADVANCE_MAX_MS)), 1))
        # short patch: onset = time to -10 dB of each note's own peak
        xs = render_midi(name + "_stacc", tmp, 9.5).mean(axis=1)
        es = np.sqrt(np.convolve(xs ** 2, np.ones(220) / 220, "same"))
        ts = []
        for i in range(3):
            t0 = 0.25 + 3.0 * i
            e = es[int(t0 * SR):int((t0 + 1.0) * SR)]
            ts.append(1000 * np.argmax(e > e.max() * 10 ** (-10 / 20)) / SR)
        s10 = float(np.median(ts))
        out[name + "_stacc"] = dict(onset_m10_ms=round(s10, 1), advance_ms=round(min(s10, ADVANCE_MAX_MS), 1))
        print(f"  {name:20s} -20 dB {t20:5.0f} ms  -10 dB {t10:5.0f} ms  -6 dB {t6:5.0f} ms"
              f"  -> advance {out[name]['advance_ms']:.0f} ms   (short: {s10:.0f} ms)")
    tmp.unlink(missing_ok=True)
    TIMING.write_text(__import__("json").dumps(out, indent=1))
    return out


def advance_ms(preset: str) -> float:
    """long patches: -10 dB time of the attack-compensated envelope
    (attack.json); shorts: timing.json"""
    import json
    if not preset.endswith("_stacc"):
        if not ATTACK.exists():
            measure_attack()
        d = json.loads(ATTACK.read_text()).get(preset)
        if d is not None:
            return float(min(d["compensated_m10_ms"], ADVANCE_MAX_MS))
    if not TIMING.exists():
        measure_timing()
    return float(json.loads(TIMING.read_text()).get(preset, {}).get("advance_ms", 0.0))


# --------------------------------------------------------------------------
# attack compensation.  Discover's long patches start with a slow swell
# (Violins I: -10 dB at 219 ms, -6 dB at 408 ms; Celli -6 dB at 510 ms) and
# its "Tightness" control has no effect (state PARAMETERS, articulation
# setting and CC18 all tried).  Heard as "notes start quietly and grow"
# (listening note, 2026-11-27).  The measured attack envelope a(t) is
# inverted after rendering: gain 1/a(t) for each note-on, capped at
# ATTACK_MAX_DB and released once a(t) reaches -1 dB, then the onset advance
# is re-measured on the compensated curve.
#
# A6: the swell depends strongly on the register -- Horns a4 at Bb4..E5 reach
# -3..-5 dB at 50 ms, at G3..G4 only -12..-19 dB -- so one curve measured
# around D4 over-lifted the high notes (the horn melody of A4/A5 came out
# with +8 dB spikes on every note, "the high brass breaking up").  a(t) is
# now measured every ATTACK_STEP semitones over the instrument's range,
# smoothed over neighbouring pitches, normalised to the level the note has
# reached at 0.3-0.7 s (the note lengths of this piece), and each note-on
# gets the curve of its own pitch.
# --------------------------------------------------------------------------
ATTACK = STATE_DIR / "attack.json"
ATTACK_MAX_DB = 8.0
ATTACK_RES = 0.005  # s
ATTACK_STEP = 3     # semitones between measured pitches
ATTACK_REF_S = (0.3, 0.7)
ATTACK_LEN_S = 0.6  # length of the compensation curve
# concert MIDI range measured per instrument
# A12: the string sections keep swelling after 0.7 s (in A11 the BBC strings
# reached -3 dB of a note's peak in 16-21 ms but -1 dB only after 500-700 ms,
# the brass after 70-85 ms: heard as the strings' full level coming "a beat
# late"; real orchestras: the whole -1 dB at ~250-450 ms, reference.py) ->
# strings measured on 2.4 s notes, reference level 1.2-2.0 s, curve 1.4 s
ATTACK_LONG = {"violin1", "violin2", "viola", "cello", "bass"}
ATTACK_LONG_NOTE_S, ATTACK_LONG_GAP_S, ATTACK_LONG_REF_S, ATTACK_LONG_LEN_S = 2.4, 3.6, (1.2, 2.0), 1.4
# A14: the strings' compensation leaves the first 60 ms alone (lifting the
# bow's bite by up to 8 dB doubled the onset 3-8 kHz bursts: "cheaper")
ATTACK_LONG_RAMP_S = 0.06
ATTACK_RANGE = {"violin1": (55, 91), "violin2": (55, 86), "viola": (48, 81), "cello": (36, 74),
                "bass": (28, 62), "flute": (60, 93), "oboe": (58, 88), "clarinet": (50, 86),
                "bassoon": (34, 72), "horn": (41, 77), "trumpet": (55, 82), "trombone": (40, 72),
                "basstrombone": (34, 65), "tuba": (28, 58)}


def measure_attack(only: list[str] | None = None) -> dict:
    import json
    import mido
    out = json.loads(ATTACK.read_text()) if ATTACK.exists() and only else {}
    tmp = STATE_DIR / "_attack.mid"
    w = int(ATTACK_RES * SR)
    for name in PRESETS:
        if name.endswith("_stacc") or (only and name not in only):
            continue
        base = name.replace("bbc_", "")
        long_ = base in ATTACK_LONG
        note_s, gap = (ATTACK_LONG_NOTE_S, ATTACK_LONG_GAP_S) if long_ else (1.2, 2.5)
        ref_s = ATTACK_LONG_REF_S if long_ else ATTACK_REF_S
        n_t = int((ATTACK_LONG_LEN_S if long_ else ATTACK_LEN_S) / ATTACK_RES)
        lo, hi = ATTACK_RANGE[base]
        pitches = list(range(lo, hi + 1, ATTACK_STEP))
        m = mido.MidiFile(ticks_per_beat=960)
        tr = mido.MidiTrack()
        m.tracks.append(tr)
        tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120)))
        tr.append(mido.Message("control_change", control=1, value=127))
        tr.append(mido.Message("control_change", control=11, value=90))
        now = 0
        for i, n in enumerate(pitches):
            t_on = int((0.25 + gap * i) * 1920)
            tr.append(mido.Message("note_on", note=n, velocity=80, time=t_on - now))
            tr.append(mido.Message("note_off", note=n, velocity=0, time=int(note_s * 1920)))
            now = t_on + int(note_s * 1920)
        m.save(tmp)
        x = render_midi(name, tmp, 0.25 + gap * len(pitches) + 1.0).mean(axis=1)
        raw = []
        k = int(0.02 * SR)
        for i in range(len(pitches)):
            a = int((0.25 + gap * i) * SR)
            seg = x[a:a + int((ref_s[1] + 0.1) * SR)]
            env = np.sqrt(np.convolve(seg ** 2, np.ones(k) / k, "same") + 1e-20)[::w]
            ref = np.median(env[int(ref_s[0] / ATTACK_RES):int(ref_s[1] / ATTACK_RES)])
            raw.append(env[:n_t] / (ref + 1e-12))
        raw = np.array(raw)
        curves, gains, m10 = [], [], []
        for i in range(len(pitches)):
            a_t = np.median(raw[max(0, i - 1):i + 2], axis=0)          # smooth over neighbouring pitches
            a_t = np.maximum.accumulate(np.minimum(a_t, 1.0))           # monotone rise, no overshoot
            g = np.minimum(1.0 / np.maximum(a_t, 1e-6), 10 ** (ATTACK_MAX_DB / 20))
            g[a_t >= 10 ** (-1 / 20)] = 1.0
            comp = a_t * g
            curves.append([round(float(v), 4) for v in a_t])
            gains.append([round(float(v), 4) for v in g])
            m10.append(float(np.argmax(comp >= 10 ** (-10 / 20)) * ATTACK_RES * 1000))
        raw_m10 = [float(np.argmax(np.maximum.accumulate(r) >= 10 ** (-10 / 20)) * ATTACK_RES * 1000) for r in raw]
        out[name] = dict(pitches=pitches, curve=curves, gain=gains, per_pitch_compensated_m10_ms=m10,
                         raw_m10_ms=float(np.median(raw_m10)), compensated_m10_ms=float(np.median(m10)),
                         ref_s=list(ref_s))
        print(f"  {name:20s} raw -10 dB {np.median(raw_m10):5.0f} ms -> compensated {np.median(m10):5.0f} ms  "
              f"(lift at 50 ms by pitch: " + " ".join(f"{p}:{20*np.log10(gg[10]):.0f}" for p, gg in zip(pitches, gains)) + ")")
    tmp.unlink(missing_ok=True)
    ATTACK.write_text(json.dumps(out))
    return out


def attack_gain(preset: str, onsets_s, n_samples: int, pitches=None) -> np.ndarray:
    """per-sample gain inverting the patch's attack swell at each note-on
    (note-on times on the render's own time axis, i.e. before the advance);
    pitches: the note-on pitches (the curve of the nearest measured pitch)"""
    import json
    if not ATTACK.exists():
        measure_attack()
    data = json.loads(ATTACK.read_text()).get(preset.removesuffix("_stacc"))
    g = np.ones(n_samples, np.float32)
    if data is None or preset.endswith("_stacc"):
        return g
    meas = np.array(data["pitches"])
    curves = []
    ramp = ATTACK_LONG_RAMP_S if preset.removesuffix("_stacc").replace("bbc_", "") in ATTACK_LONG else 0.0
    for gc in data["gain"]:
        gc = np.array(gc, np.float32)
        tt = np.arange(len(gc)) * ATTACK_RES
        c = np.interp(np.arange(int(tt[-1] * SR)) / SR, tt, gc).astype(np.float32)
        if ramp:
            c = 1 + (c - 1) * np.clip(np.arange(len(c)) / (ramp * SR), 0, 1).astype(np.float32)
        curves.append(c)
    if pitches is None:
        pitches = [int(np.median(meas))] * len(onsets_s)
    for t, p in zip(onsets_s, pitches):
        a = int(round(t * SR))
        if a >= n_samples:
            continue
        curve = curves[int(np.argmin(np.abs(meas - p)))]
        b = min(n_samples, a + len(curve))
        g[a:b] = np.maximum(g[a:b], curve[:b - a])
    k = int(0.004 * SR)  # 4 ms smoothing of the gain steps
    return np.convolve(g, np.ones(k, np.float32) / k, "same").astype(np.float32)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "states"
    if cmd == "list":
        for f in sorted(NKS_DIR.glob("BBCSO_Discover_*.nksf")):
            patch = f.stem.replace("BBCSO_Discover_", "")
            print(f"{patch:28s}", " | ".join(articulations(patch_xml(patch))))
    elif cmd == "states":
        build_all_states(sys.argv[2:] or None)
    elif cmd == "timing":
        measure_timing()
    elif cmd == "attack":
        measure_attack(sys.argv[2:] or None)


if __name__ == "__main__":
    main()
