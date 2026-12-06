#!/usr/bin/env python3
"""
muse.py -- play staves with Muse Sounds (Muse Hub) by letting MuseScore Studio
render them.

Muse Sounds instruments are only playable through MuseScore's MuseSampler, and
they perform from *notation* (dynamics, hairpins, slurs, articulations), not
from MIDI CC.  So for each voice of a Muse-played staff this module

  1. writes a one-part MusicXML score from the transcription (concert pitch,
     3/4, D major): notes/rests/ties, slurs, staccato/tenuto/accent/marcato,
     dynamics, hairpins (cresc./dim. as hairpins), and the production's tempo
     map as hidden metronome marks every eighth note (build_midi.bpm_at);
     fermatas are left out because the tempo map already holds bar 41;
  2. converts it to .mscz with the MuseScore CLI, edits audiosettings.json
     inside (the Muse sound to use, no reverb send), and exports a WAV;
  3. aligns the WAV to the production timeline (beat 0 = build_midi.PREROLL)
     by cross-correlating its onset envelope with the expected note onsets.

Unisons: Muse Woodwinds has Flute 1 and Flute 2 but one oboe / clarinet /
bassoon.  Two renders of the same notes with the same sound are identical, so
for those staves a note the 2nd player doubles in unison is removed from the
2nd part and the 1st part is raised by 3 dB for that note (post gain curve),
as for the BBC sections (sources.merge_unisons).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import zipfile
from fractions import Fraction
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
from _paths import REPO  # noqa: E402  (also puts dtm/ on sys.path)
MSCORE = Path(os.environ.get("MUSESCORE", "/Applications/MuseScore 4.app/Contents/MacOS/mscore"))
XML_DIR = ROOT / "midi" / "muse"
WORK = ROOT / "_render_cache.nosync" / "muse"
SR = 44100
DIV = 4  # divisions per quarter (all woodwind values are multiples of a 16th)

# preset -> (MusicXML instrument-sound id, part name, Muse sound name in the mixer, clef)
PRESETS = {
    "muse_flute1": ("wind.flutes.flute", "Flute 1", "Flute 1", "G"),
    "muse_flute2": ("wind.flutes.flute", "Flute 2", "Flute 2", "G"),
    "muse_oboe": ("wind.reed.oboe", "Oboe", "Oboe", "G"),
    "muse_clarinet": ("wind.reed.clarinet.bflat", "Clarinet", "Clarinet in Bb", "G"),
    "muse_bassoon": ("wind.reed.bassoon", "Bassoon", "Bassoon", "F"),
}
STAFF_PRESET = {"fl": ("muse_flute1", "muse_flute2"), "ob": ("muse_oboe", "muse_oboe"),
                "cl": ("muse_clarinet", "muse_clarinet"), "bn": ("muse_bassoon", "muse_bassoon")}

DYN = {"ppp", "pp", "p", "mp", "mf", "f", "ff", "fff"}
ART_XML = {"stc": "<staccato/>", "ten": "<tenuto/>", "acc": "<accent/>", "marc": "<strong-accent/>"}
NOTE_TYPES = {16: ("whole", 0), 12: ("half", 1), 8: ("half", 0), 7: ("quarter", 2), 6: ("quarter", 1),
              4: ("quarter", 0), 3: ("eighth", 1), 2: ("eighth", 0), 1: ("16th", 0)}
SPELL = {0: ("C", 0), 1: ("C", 1), 2: ("D", 0), 3: ("D", 1), 4: ("E", 0), 5: ("F", 0), 6: ("F", 1),
         7: ("G", 0), 8: ("G", 1), 9: ("A", 0), 10: ("B", -1), 11: ("B", 0)}


def preset_for(vid: str) -> str:
    staff, v = vid.split(".")
    return STAFF_PRESET[staff][0 if v == "1" else 1]


def _pitch_xml(midi: int) -> str:
    step, alter = SPELL[midi % 12]
    octave = midi // 12 - 1
    a = f"<alter>{alter}</alter>" if alter else ""
    return f"<pitch><step>{step}</step>{a}<octave>{octave}</octave></pitch>"


def _split(units: int) -> list[int]:
    out = []
    for v in (12, 8, 6, 4, 3, 2, 1):
        while units >= v:
            out.append(v)
            units -= v
    return out


def hairpin_spans(marks: list[tuple[float, str]]) -> list[tuple[float, float, str]]:
    """(start, stop, 'crescendo'|'diminuendo'), same span rule as build_midi.level_curve"""
    marks = sorted(marks)
    ramps = ("<", ">", "cresc", "dim", "dim.", "decresc")
    out = []
    for b0, m in marks:
        if m not in ramps:
            continue
        is_text = m in ("cresc", "dim", "dim.", "decresc")
        later = [b for b, mm in marks if b > b0 + 1e-6 and (mm in DYN or mm in ramps)]
        b1 = min(later + [b0 + (7.5 if is_text else 3.0)])
        b1 = max(b1, b0 + 0.75)
        out.append((b0, b1, "crescendo" if m in ("<", "cresc") else "diminuendo"))
    return out


def voice_musicxml(vid: str, notes, marks, n_bars: int, bpm_at, title: str) -> str:
    """notes: build_midi.Note list (start/dur in beats, concert pitches)"""
    sound, pname, _, clef = PRESETS[preset_for(vid)]
    U = lambda beats: int(round(Fraction(beats).limit_denominator(48) * DIV))  # noqa: E731
    total = n_bars * 3 * DIV
    # timeline items per measure: ('dir', t, xml) and notes as segments
    dirs: dict[int, list[tuple[int, str]]] = {}

    def add_dir(t_units: int, xml: str):
        dirs.setdefault(t_units, []).append(xml)

    for b, m in marks:
        if m in DYN:
            add_dir(U(b), f'<direction placement="below"><direction-type><dynamics><{m}/></dynamics></direction-type></direction>')
    for b0, b1, kind in hairpin_spans(marks):
        add_dir(U(b0), f'<direction placement="below"><direction-type><wedge type="{kind}" number="1"/></direction-type></direction>')
        add_dir(min(U(b1), total), '<direction placement="below"><direction-type><wedge type="stop" number="1"/></direction-type></direction>')
    for k in range(0, total, DIV // 2):          # tempo map, every eighth note
        bpm = round(bpm_at((k + DIV / 4) / DIV), 2)
        add_dir(k, '<direction placement="above"><direction-type><metronome print-object="no"><beat-unit>quarter</beat-unit>'
                   f'<per-minute>{bpm}</per-minute></metronome></direction-type><sound tempo="{bpm}"/></direction>')
    # note events -> list of (start, length, pitches, flags) in units, rests filled
    evs = []
    pos = 0
    for n in sorted(notes, key=lambda n: n.start):
        s, d = U(n.start), U(n.dur)
        if s > pos:
            evs.append((pos, s - pos, None, None))
        evs.append((s, d, n.pitches, n))
        pos = s + d
    if pos < total:
        evs.append((pos, total - pos, None, None))
    # cut at barlines, at every eighth-note grid line and at every direction
    # time, then into notatable values (tied).  MuseScore's MusicXML import
    # drops directions that need an <offset> (mid-note): with <offset> only 127
    # of the 246 tempo marks survived and the Muse parts drifted up to 0.3-0.6 s
    # ahead by the end (muse_t3).  Ties are played as one sustained note.
    bar_len = 3 * DIV
    cuts = sorted(set(range(0, total + 1, DIV // 2)) | set(dirs))
    segs = []  # (start, len, pitches, note, first_piece, last_piece)
    for s, d, p, n in evs:
        pieces = []
        t = s
        while t < s + d:
            bar_end = (t // bar_len + 1) * bar_len
            nxt_cut = next(c for c in cuts if c > t) if t < cuts[-1] else bar_end
            chunk = min(s + d, bar_end, nxt_cut) - t
            for v in _split(chunk):
                pieces.append((t, v))
                t += v
        for i, (t, v) in enumerate(pieces):
            segs.append((t, v, p, n, i == 0, i == len(pieces) - 1))
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">',
           '<score-partwise version="4.0">',
           f"<work><work-title>{escape(title)}</work-title></work>",
           '<part-list><score-part id="P1">'
           f"<part-name>{escape(pname)}</part-name>"
           f'<score-instrument id="P1-I1"><instrument-name>{escape(pname)}</instrument-name>'
           f"<instrument-sound>{sound}</instrument-sound></score-instrument>"
           "</score-part></part-list>", '<part id="P1">']
    di = sorted(dirs)
    for bar in range(n_bars):
        b0, b1 = bar * bar_len, (bar + 1) * bar_len
        out.append(f'<measure number="{bar + 1}">')
        if bar == 0:
            out.append(f"<attributes><divisions>{DIV}</divisions><key><fifths>2</fifths></key>"
                       "<time><beats>3</beats><beat-type>4</beat-type></time>"
                       f"<clef><sign>{clef}</sign><line>{2 if clef == 'G' else 4}</line></clef></attributes>")
        cur = b0
        for t, v, p, n, first, last in [x for x in segs if b0 <= x[0] < b1]:
            for td in [x for x in di if cur <= x < t + v and x >= t]:
                for xml in dirs[td]:
                    off = td - t
                    if off:
                        xml = xml.replace("</direction>", f"<offset>{off}</offset></direction>")
                    out.append(xml)
            typ, dots = NOTE_TYPES[v]
            dot = "<dot/>" * dots
            if p is None:
                out.append(f"<note><rest/><duration>{v}</duration><type>{typ}</type>{dot}</note>")
            else:
                tie_start = not last
                tie_stop = not first
                ties = ("<tie type=\"stop\"/>" if tie_stop else "") + ("<tie type=\"start\"/>" if tie_start else "")
                nots = []
                if tie_stop:
                    nots.append('<tied type="stop"/>')
                if tie_start:
                    nots.append('<tied type="start"/>')
                if first and n.slur_start:
                    nots.append('<slur type="start" number="1"/>')
                if last and n.slur_end:
                    nots.append('<slur type="stop" number="1"/>')
                arts = "".join(ART_XML[a] for a in n.arts if a in ART_XML) if first else ""
                if arts:
                    nots.append(f"<articulations>{arts}</articulations>")
                nx = f"<notations>{''.join(nots)}</notations>" if nots else ""
                for k, mp in enumerate(sorted(p)):
                    chord = "<chord/>" if k else ""
                    out.append(f"<note>{chord}{_pitch_xml(mp)}<duration>{v}</duration>{ties}<type>{typ}</type>{dot}{nx}</note>")
            cur = t + v
        if bar == n_bars - 1:
            out.append('<barline location="right"><bar-style>light-heavy</bar-style></barline>')
        out.append("</measure>")
    out += ["</part>", "</score-partwise>"]
    return "\n".join(out)


# --------------------------------------------------------------------------
# unisons (one Muse sound for both players)
# --------------------------------------------------------------------------
def split_unisons(v1_notes, v2_notes, tm) -> tuple[list, list[tuple[float, float, float]]]:
    """drop 2nd-player notes doubling player 1 (same pitch, same start, overlap
    >= 60 %); return (remaining v2 notes, [(t_on, t_off, +dB)] for player 1)"""
    keep, boosts = [], []
    for n in v2_notes:
        host = next((q for q in v1_notes if q.pitches == n.pitches and abs(q.start - n.start) < 1e-6
                     and min(q.start + q.dur, n.start + n.dur) - n.start >= 0.6 * n.dur), None)
        if host is None:
            keep.append(n)
        else:
            boosts.append((tm.t(host.start), tm.t(host.start + host.dur), 3.0))
    return keep, boosts


def gain_curve_from_boosts(boosts, end_s: float, ramp: float = 0.03) -> list[tuple[float, float]]:
    pts = [(0.0, 0.0)]
    for a, b, db in sorted(boosts):
        a0 = max(pts[-1][0] + 1e-3, a - ramp)
        pts += [(a0, 0.0), (a, db), (b, db), (b + ramp, 0.0)]
    pts.append((max(end_s, pts[-1][0] + 1e-3), 0.0))
    return pts


# --------------------------------------------------------------------------
# MuseScore rendering
# --------------------------------------------------------------------------
def _mscore(args: list[str], log: Path):
    env = dict(os.environ)
    r = subprocess.run([str(MSCORE)] + args, capture_output=True, text=True, env=env)
    log.write_text(r.stdout + r.stderr)
    if r.returncode != 0:
        raise RuntimeError(f"mscore {args}: rc {r.returncode}, see {log}")


# Muse sound ids (museUID) from Muse Hub's instrument index
# (~/Library/Application Support/Muse Hub/Downloads/Instruments/.instruments)
MUSE_UID = {"Flute 1": 118, "Flute 2": 119, "Piccolo": 120, "Oboe": 124, "English Horn": 125,
            "Clarinet in Bb": 127, "Bass Clarinet": 128, "Bassoon": 133, "Contrabassoon": 134, "Harp": 165}
MUSE_PACK = {n: "Muse Woodwinds" for n in MUSE_UID} | {"Harp": "Muse Harp"}


def _edit_audiosettings(mscz: Path, sound_name: str, instrument_sound: str) -> None:
    """write a track entry for the score's only part: the chosen Muse sound,
    reverb sends off, 0 dB (MuseScore leaves 'tracks' empty for a new import)"""
    import re
    tmp = mscz.with_suffix(".tmp.mscz")
    with zipfile.ZipFile(mscz) as zin:
        names = zin.namelist()
        mscx = zin.read(next(n for n in names if n.endswith(".mscx"))).decode()
        part_id = re.search(r'<Part id="([^"]+)"', mscx).group(1)
        inst_id = re.search(r'<Instrument id="([^"]+)"', mscx).group(1)
        aset = json.loads(zin.read("audiosettings.json"))
        uid = str(MUSE_UID[sound_name])
        aset["tracks"] = [{
            "in": {"resourceMeta": {
                "attributes": {"museCategory": MUSE_PACK[sound_name].removeprefix("Muse "), "museName": sound_name,
                               "musePack": MUSE_PACK[sound_name], "museUID": uid, "museVendorName": "Muse Group",
                               "playbackSetupData": instrument_sound},
                "hasNativeEditorSupport": False, "id": uid, "type": "muse_sampler_sound_pack", "vendor": "MuseSounds"},
                "unitConfiguration": {}},
            "instrumentId": inst_id, "partId": part_id,
            "out": {"auxSends": [{"active": False, "signalAmount": 0}, {"active": False, "signalAmount": 0}],
                    "balance": 0, "fxChain": {}, "volumeDb": 0},
            "soloMuteState": {"mute": False, "solo": False}}]
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for n in names:
                data = json.dumps(aset, indent=4).encode() if n == "audiosettings.json" else zin.read(n)
                zout.writestr(n, data)
    tmp.replace(mscz)


def render_xml(xml: Path, out_wav: Path, sound_name: str, instrument_sound: str) -> Path:
    WORK.mkdir(parents=True, exist_ok=True)
    stem = xml.stem
    mscz = WORK / f"{stem}.mscz"
    _mscore(["-o", str(mscz), str(xml)], WORK / f"{stem}.import.log")
    _edit_audiosettings(mscz, sound_name, instrument_sound)
    _mscore(["-o", str(out_wav), str(mscz)], WORK / f"{stem}.export.log")
    return out_wav


def onset_envelope(x: np.ndarray, hop: int = 441) -> np.ndarray:
    m = np.abs(x).mean(axis=1) if x.ndim == 2 else np.abs(x)
    n = len(m) // hop
    e = np.sqrt((m[:n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)
    le = 20 * np.log10(e)
    d = np.maximum(0, np.diff(le, prepend=le[0]))
    return d


def align_offset(x: np.ndarray, onsets_s: list[float], search_s: float = 1.0, hop: int = 441) -> float:
    """seconds to ADD to the render's time axis so that its onsets match onsets_s"""
    env = onset_envelope(x, hop)
    fr = SR / hop
    imp = np.zeros_like(env)
    for t in onsets_s:
        i = int(round(t * fr))
        if 0 <= i < len(imp):
            imp[i] = 1.0
    best, best_k = -1.0, 0
    K = int(search_s * fr)
    for k in range(-K, K + 1):       # imp(t) ~ env(t - k)
        if k >= 0:
            c = float(np.dot(imp[k:], env[:len(env) - k]))
        else:
            c = float(np.dot(imp[:k], env[-k:]))
        if c > best:
            best, best_k = c, k
    return best_k / fr


def calibration_xml(preset: str, pitches: list[int], path: Path) -> tuple[float, float, float]:
    """5 sustained notes at mf for calibrate.py: tempo 60, one 3-s bar of rest,
    then per note a bar 'half note + quarter rest' and a bar of rest.
    Returns (first onset s, note length s, gap s) -- onset i at t0 + i*(len+gap)."""
    from dataclasses import dataclass, field as _f

    @dataclass
    class _N:
        start: float
        dur: float
        pitches: list
        arts: list = _f(default_factory=list)
        slur_start: bool = False
        slur_end: bool = False

    vid = {"muse_flute2": "fl.2"}.get(preset, {"muse_flute1": "fl", "muse_oboe": "ob", "muse_clarinet": "cl",
                                                "muse_bassoon": "bn"}.get(preset, "fl") + ".1")
    notes = [_N(3.0 + 6.0 * i, 2.0, [p]) for i, p in enumerate(pitches)]
    path.write_text(voice_musicxml(vid, notes, [(0.0, "mf")], 2 + 2 * len(pitches), lambda b: 60.0, f"calibration {preset}"))
    return 3.0, 2.0, 4.0


# --------------------------------------------------------------------------
# onset timing (like bbc.measure_timing): Muse instruments speak after the
# notated time (-10 dB of the sustain: Fl1 +77, Fl2 +59, Ob +43, Bn +53 ms;
# Cl -18 ms).  render.py moves each render by this amount so that the
# perceived onsets sit on the production's beat.
# --------------------------------------------------------------------------
TIMING = REPO / "libraries" / "muse_timing.json"


def measure_timing() -> dict:
    import soundfile as sf
    import calibrate
    import sources
    out = {}
    for preset in PRESETS:
        xml = WORK / f"timing_{preset}.musicxml"
        wav = WORK / f"timing_{preset}.wav"
        WORK.mkdir(parents=True, exist_ok=True)
        t0, L, gap = calibration_xml(preset, calibrate.REG[sources.base_preset(preset)], xml)
        render_xml(xml, wav, PRESETS[preset][2], PRESETS[preset][0])
        x, sr = sf.read(wav, always_2d=True)
        env = np.sqrt(np.convolve(x.mean(axis=1) ** 2, np.ones(220) / 220, "same"))
        res = []
        for i in range(5):
            a = t0 + i * (L + gap)
            seg = env[int((a - 0.3) * sr):int((a + 1.6) * sr)]
            sus = np.median(env[int((a + 0.8) * sr):int((a + 1.6) * sr)])
            res.append([1000 * (np.argmax(seg > sus * 10 ** (-k / 20)) / sr - 0.3) for k in (20, 10, 6)])
        r = np.median(np.array(res), axis=0)
        out[preset] = dict(onset_m20_ms=round(float(r[0]), 1), onset_m10_ms=round(float(r[1]), 1),
                           onset_m6_ms=round(float(r[2]), 1), advance_ms=round(float(np.clip(r[1], -150, 150)), 1))
        print(f"  {preset:14s} -10 dB at {r[1]:+5.0f} ms -> advance {out[preset]['advance_ms']:+.0f} ms")
    TIMING.write_text(json.dumps(out, indent=1))
    return out


def advance_ms(preset: str) -> float:
    if not TIMING.exists():
        measure_timing()
    return float(json.loads(TIMING.read_text())[preset]["advance_ms"])


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["timing"]:
        measure_timing()
