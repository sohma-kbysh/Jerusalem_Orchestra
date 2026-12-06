#!/usr/bin/env python3
"""
render.py -- render every job in midi/jobs.json (32-bit float WAV, 44.1 kHz):

  VPO3 presets : sfizz_render with the Custom-Jerusalem SFZ preset (threads)
  Muse presets : MuseScore Studio renders the job's MusicXML with Muse Sounds
                 (muse.py); placed at build_midi.PREROLL and moved by the
                 instrument's measured onset time (libraries/muse_timing.json)
  BBC presets  : BBC SO Discover VST3 in DawDreamer (bbc.py, processes); the
                 long patches' slow attack swell is flattened (bbc.attack_gain)
                 and the audio is advanced by the patch's measured onset time
                 (libraries/BBCSO_states/timing.json); a job is rendered in
                 non-overlapping lanes so the attack gain reaches only the new
                 note (render.split_lanes); 2nd players are
                 detuned with the plugin's Global Tune (it ignores pitch bend)

Output: _render_cache.nosync/jobs/<job>.wav   (not synced to iCloud: ~2 GB)
"""
from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
from _paths import REPO  # noqa: E402  (also puts dtm/ on sys.path)
SFIZZ = REPO / "_tools.nosync" / "bin" / "sfizz_render"
PRESETS = REPO / "libraries" / "VPO3" / "Virtual-Playing-Orchestra3" / "Custom-Jerusalem"
CACHE = ROOT / "_render_cache.nosync" / "jobs"
SR = 44100
BBC_TAIL_S = 4.0  # after the last note-off: release + the room in the samples


def _post(job: dict, out: Path) -> tuple[str, float]:
    if job.get("gain_curve"):
        x, sr = sf.read(out, dtype="float32", always_2d=True)
        t = np.arange(len(x)) / sr
        gc = np.array(job["gain_curve"])
        g = 10 ** (np.interp(t, gc[:, 0], gc[:, 1]) / 20.0)
        sf.write(out, x * g[:, None].astype(np.float32), sr, subtype="FLOAT")
    x, _ = sf.read(out, dtype="float32", always_2d=True)
    return job["name"], float(np.abs(x).max())


# level match at each transition: the incoming note(s) are brought to the
# outgoing note's level (power 30-120 ms before T vs 0-100 ms after it,
# clipped), held LEGATO_MATCH_HOLD_S after T and eased out over
# LEGATO_MATCH_RAMP_S -- what the samples still lack of their sustain
LEGATO_MATCH_DB = (-2.0, 4.0)
# glide (portamento) at a transition, a fraction of the interval: the hidden
# note starts that far from its pitch, towards the previous one, and settles
# within the crossfade; the outgoing note bends the same fraction towards the
# new pitch while it fades.  JERUSALEM_LEGATO_GLIDE (0 = off, A21; default 0.35 = A21g)
import os as _os
LEGATO_GLIDE = float(_os.environ.get("JERUSALEM_LEGATO_GLIDE", "0.35"))   # 2026-11-29: A21g chosen by ear
LEGATO_GLIDE_MAX_ST = 7          # larger leaps: no glide
# A22: per family (jobs.json "legato_fam"): (crossfade window before / after T, glide fraction).
# Woodwind slurs change pitch cleanly and fast (no portamento); brass lip
# slurs smear a little; strings as A21g.
LEGATO_FAMILY = {"strings": ((0.03, 0.09), None), "wood": ((0.02, 0.05), 0.0), "brass": ((0.03, 0.07), 0.15)}


def legato_params(job: dict) -> tuple:
    xf, g = LEGATO_FAMILY.get(job.get("legato_fam", "strings"), ((0.03, 0.09), None))
    return xf, (LEGATO_GLIDE if g is None else g)
LANES_CACHE = CACHE.parent / "legato_lanes"


def _warp(y: np.ndarray, s0: int, s1: int, tau: np.ndarray) -> np.ndarray:
    """y[s0:s1] read at the (fractional, absolute) sample positions tau (Catmull-Rom)"""
    i = np.floor(tau).astype(np.int64)
    f = (tau - i)[:, None]
    n = len(y)
    p0, p1, p2, p3 = (y[np.clip(i + d, 0, n - 1)] for d in (-1, 0, 1, 2))
    return p1 + 0.5 * f * (p2 - p0 + f * (2 * p0 - 5 * p1 + 4 * p2 - p3 + f * (3 * (p1 - p2) + p3 - p0)))


def glide_lane(y: np.ndarray, job: dict, ons: list[float], pits: list[int], adv_s: float) -> np.ndarray:
    """pitch glides inside the crossfades (time-varying resampling of each note's region)"""
    leg = job.get("legato") or []
    (a, b), glide = legato_params(job)
    if not glide or not leg or len(leg[0]) < 6:
        return y
    win = a + b
    out = y.copy()
    order = sorted(range(len(ons)), key=lambda q: ons[q])
    n = len(y)
    for j, q in enumerate(order):
        e = next((e for e in leg if int(e[1]) == int(pits[q]) and abs(e[0] - ons[q]) < 0.003), None)
        if e is None:
            continue
        _, p, xi, xo, xf, xt = e
        s0 = max(0, int(round(ons[q] * SR)))
        s1 = min(n, int(round(ons[order[j + 1]] * SR))) if j + 1 < len(order) else n
        t = np.arange(s0, s1) / SR
        d = np.zeros(len(t))                       # read offset (s)
        if xi >= 0 and xf >= 0 and 0 < abs(p - xf) <= LEGATO_GLIDE_MAX_ST:
            ts, te = xi + adv_s - a, xi + adv_s - a + win
            u = np.clip((t - ts) / win, 0, 1)
            cents = glide * (xf - p) * 100 * (1 - u) ** 2                 # starts off-pitch, settles
            r1 = 2 ** (cents / 1200) - 1
            seg = (t <= te)
            acc = np.cumsum(r1[::-1] * seg[::-1])[::-1] / SR             # integral of (r - 1) from t to te
            d -= acc * seg
        if xo >= 0 and xt >= 0 and 0 < abs(xt - p) <= LEGATO_GLIDE_MAX_ST:
            ts = xo + adv_s - a
            u = np.clip((t - ts) / win, 0, 1)
            cents = glide * (xt - p) * 100 * u ** 2                       # bends away as it fades
            d += np.cumsum(2 ** (cents / 1200) - 1) / SR
        if np.any(d):
            out[s0:s1] = _warp(y, s0, s1, (t + d) * SR)
    return out
LEGATO_MATCH_HOLD_S = 0.10
LEGATO_MATCH_RAMP_S = 0.30


def legato_mix(job: dict, lanes: list, adv_s: float) -> np.ndarray:
    """sum the lanes [(audio (n, 2), note-on times, pitches)] with the legato
    gains (legato_gain) and the level match"""
    n = max(len(y) for y, _, _ in lanes)
    ys = [glide_lane(np.pad(y, ((0, n - len(y)), (0, 0))).astype(np.float64), job, ons, pit, adv_s)
          for y, ons, pit in lanes]
    gs = [legato_gain(job, ons, pit, n, adv_s).astype(np.float64) for _, ons, pit in lanes]
    leg = job.get("legato") or []
    if leg:
        where = []          # (lane, on, region end sample, xin, xout)
        for k, (_, ons, pit) in enumerate(lanes):
            order = sorted(range(len(ons)), key=lambda q: ons[q])
            for j, q in enumerate(order):
                e = next((e for e in leg if int(e[1]) == int(pit[q]) and abs(e[0] - ons[q]) < 0.003), None)
                if e is None:
                    continue
                end = int(round(ons[order[j + 1]] * SR)) if j + 1 < len(order) else n
                where.append((k, ons[q], min(n, end), e[2], e[3]))
        pw = [(y ** 2).mean(1) for y in ys]
        lo, hi = LEGATO_MATCH_DB
        for T in sorted({round(w[3], 3) for w in where if w[3] >= 0}):
            ins = [w for w in where if w[3] >= 0 and abs(w[3] - T) < 0.02]
            outs = [w for w in where if w[4] >= 0 and abs(w[4] - T) < 0.02]
            if not ins or not outs:
                continue
            tl = T + adv_s
            a0, a1 = int((tl - 0.12) * SR), int((tl - 0.03) * SR)
            b0, b1 = int(tl * SR), int((tl + 0.10) * SR)
            p_out = sum((pw[w[0]][a0:a1] * gs[w[0]][a0:a1] ** 2).mean() for w in outs)
            p_in = sum(pw[w[0]][b0:b1].mean() for w in ins)
            if p_out <= 0 or p_in <= 0:
                continue
            c = float(np.clip(10 * np.log10(p_out / p_in), lo, hi))
            for k, on, end, _, _ in ins:
                s0 = max(0, int(round(on * SR)))
                t = np.arange(s0, end) / SR
                ramp = np.clip(1 - (t - (tl + LEGATO_MATCH_HOLD_S)) / LEGATO_MATCH_RAMP_S, 0, 1)
                gs[k][s0:end] *= 10 ** (c * ramp / 20)
    return sum(y * g[:, None] for y, g in zip(ys, gs)).astype(np.float32)


# A24 listening note "BBC as the main strings is better, but its dynamics seem
# less stable than SSO's": at one CC the Discover samples' sustain level jumps
# between their sample zones -- BBC Violins 2 C#4 +4 dB, D4 -8 dB (a 12 dB step;
# per-pitch sd: BBC 2.2-4.5 dB, SSO 1.9-3.1).  Measured per preset and pitch
# (one render at a time; analysis/pitch_levels.json, dB re the preset's
# median) and evened out per note in the lanes.  JERUSALEM_PITCH_EVEN=0: off.
PITCH_LEVELS = ROOT / "analysis" / "pitch_levels.json"
PITCH_EVEN_ON = _os.environ.get("JERUSALEM_PITCH_EVEN", "1") != "0"
PITCH_EVEN_MAX_DB = 8.0
_PITCH_DATA = None


def pitch_table(preset: str):
    global _PITCH_DATA
    if not PITCH_EVEN_ON or preset.endswith("_stacc"):
        return None
    if _PITCH_DATA is None:
        _PITCH_DATA = json.loads(PITCH_LEVELS.read_text()) if PITCH_LEVELS.exists() else {}
    return _PITCH_DATA.get(preset)


def pitch_gain(preset: str, ons: list[float], pits: list[int], n: int) -> np.ndarray:
    """per-note gain (each note's lane region, 20 ms ramps) undoing the sample zone's level"""
    tab = pitch_table(preset)
    g = np.ones(n, np.float32)
    if not tab or not ons:
        return g
    ps, lv = np.array(tab["pitches"], float), np.array(tab["level_db"], float)
    order = sorted(range(len(ons)), key=lambda q: ons[q])
    r = int(0.02 * SR)
    for j, q in enumerate(order):
        s0 = max(0, int(round(ons[q] * SR)))
        s1 = min(n, int(round(ons[order[j + 1]] * SR))) if j + 1 < len(order) else n
        dev = float(np.clip(np.interp(pits[q], ps, lv), -PITCH_EVEN_MAX_DB, PITCH_EVEN_MAX_DB))
        g[s0:s1] = 10 ** (-dev / 20)
    k = np.ones(r, np.float32) / r
    return np.convolve(g, k, "same").astype(np.float32)


# A24: SSO Discover does not play outside sso.RANGE (bassoon above A3, tenor
# trombones above C#4, horns above C5, tuba below G1 -- measured silent); there
# the BBC layer alone carries the note -> lifted by what the SSO main adds
SSO_RANGE_FILL_DB = {"wood": 2.5, "brass": 1.0, "strings": 1.0}


def range_fill_gain(job: dict, ons: list[float], pits: list[int], n: int) -> np.ndarray:
    g = np.ones(n, np.float32)
    if not job["stem"].endswith("_BBC"):
        return g
    import sources, sso
    staff = job["voice"].split(".")[0]
    main = sources.SSO_PRESET.get(staff)
    if not main or main not in sso.PRESETS or sources.COMBO.get(staff, (None,))[0] != "sso":
        return g
    lo, hi = sso.RANGE[sso.PRESETS[main][0]]
    fam = {"fl": "wood", "ob": "wood", "cl": "wood", "bn": "wood"}.get(staff, "brass" if staff in ("hn12", "hn34", "tp", "tb", "btb", "tu") else "strings")
    order = sorted(range(len(ons)), key=lambda q: ons[q])
    for j, q in enumerate(order):
        if lo <= pits[q] <= hi:
            continue
        s0 = max(0, int(round(ons[q] * SR)))
        s1 = min(n, int(round(ons[order[j + 1]] * SR))) if j + 1 < len(order) else n
        g[s0:s1] = 10 ** (SSO_RANGE_FILL_DB[fam] / 20)
    r = int(0.02 * SR)
    return np.convolve(g, np.ones(r, np.float32) / r, "same").astype(np.float32)


def cache_lanes(job: dict, lanes: list, adv_s: float):
    """keep a legato job's lane audio, so the crossfades / glides can be redone
    without the plugins (render.py --relegato)"""
    if not job.get("legato"):
        return
    LANES_CACHE.mkdir(parents=True, exist_ok=True)
    meta = []
    for k, (y, ons, pit) in enumerate(lanes):
        sf.write(LANES_CACHE / f"{job['name']}.lane{k}.wav", y.astype(np.float32), SR, subtype="FLOAT")
        meta.append(dict(ons=list(map(float, ons)), pit=list(map(int, pit))))
    (LANES_CACHE / f"{job['name']}.json").write_text(json.dumps(dict(adv_s=adv_s, lanes=meta)))


def relegato(job: dict) -> tuple[str, float]:
    """rebuild a legato job's WAV from its cached lanes (current LEGATO_* settings)"""
    meta = json.loads((LANES_CACHE / f"{job['name']}.json").read_text())
    lanes = [(sf.read(LANES_CACHE / f"{job['name']}.lane{k}.wav", dtype="float32", always_2d=True)[0], m["ons"], m["pit"])
             for k, m in enumerate(meta["lanes"])]
    x = legato_mix(job, lanes, meta["adv_s"])
    adv = int(round(meta["adv_s"] * SR))
    x = np.concatenate([x[adv:], np.zeros((adv, 2), np.float32)]).astype(np.float32)
    out = CACHE / f"{job['name']}.wav"
    sf.write(out, x, SR, subtype="FLOAT")
    return _post(job, out)


def render_sfizz(job: dict) -> tuple[str, float]:
    from build_vsco import ATTACK_PRESETS
    if job["preset"] in ATTACK_PRESETS:
        return render_sfizz_lanes(job)
    out = CACHE / f"{job['name']}.wav"
    from sources import EXTRA_SFZ
    sfz = REPO / EXTRA_SFZ[job["preset"]] if job["preset"] in EXTRA_SFZ else PRESETS / f"{job['preset']}.sfz"
    cmd = [str(SFIZZ), "--sfz", str(sfz),
           "--midi", str(ROOT / job["midi"]), "--wav", str(out),
           "-s", str(SR), "-q", "3", "-p", "128", "-b", "256"]
    for attempt in range(5):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"{job['name']}: {r.stderr[-500:]}")
        bad = silent_notes(out, ROOT / job["midi"])
        if not bad:
            break
        print(f"  {job['name']}: {len(bad)} silent note(s) at {[round(b, 2) for b in bad]}, re-rendering", flush=True)
    return _post(job, out)


def silent_notes(wav: Path, midi: Path) -> list[float]:
    """A21: note-ons with nothing in the render's next second (a21t3: the final
    crash, cym.1 at 41.1, came out silent once -- sfizz streaming the sample
    late under the parallel load; the SFZ now load their samples into RAM,
    hint_ram_based)"""
    import mido
    x, _ = sf.read(wav, dtype="float32", always_2d=True)
    m = x.mean(1)
    t, ons = 0.0, []
    for msg in mido.MidiFile(midi).tracks[0]:
        t += mido.tick2second(msg.time, 960, 500000)
        if msg.type == "note_on" and msg.velocity > 0:
            ons.append(t)
    k = int(0.05 * SR)
    bad = []
    for on in ons:
        seg = m[int((on + 0.02) * SR):int((on + 1.0) * SR)]
        if len(seg) < k:
            continue
        rms = np.sqrt(np.convolve(seg ** 2, np.ones(k) / k, "valid").max())
        if 20 * np.log10(rms + 1e-12) < -80:
            bad.append(on)
    return bad


LANE_GAP_S = 0.6  # a lane takes a note only this long after its previous note-off
# A21 legato (build_midi.LEGATO_*): equal-power crossfade window around each
# transition, s before / after it
LEGATO_XF = (0.03, 0.09)


def legato_gain(job: dict, ons: list[float], pits: list[int], n: int, adv_s: float) -> np.ndarray:
    """per-lane gain for the A21 legato: a note whose attack is hidden (xin) is
    silent until its transition and fades in there; a note that hands over (xout)
    fades out there.  Times are the mix's (after the render's onset advance
    adv_s), so the windows sit adv_s later in the lane's own audio."""
    g = np.ones(n, np.float32)
    leg = job.get("legato")
    if not leg:
        return g
    by_pitch: dict[int, list] = {}
    for on, p, xi, xo, *_ in leg:
        by_pitch.setdefault(int(p), []).append((on, xi, xo))
    a, b = legato_params(job)[0]
    order = sorted(range(len(ons)), key=lambda k: ons[k])
    for j, k in enumerate(order):
        hit = [e for e in by_pitch.get(int(pits[k]), []) if abs(e[0] - ons[k]) < 0.003]
        if not hit:
            continue
        _, xi, xo = hit[0]
        s0 = max(0, int(round(ons[k] * SR)))
        s1 = min(n, int(round(ons[order[j + 1]] * SR))) if j + 1 < len(order) else n
        if s1 <= s0:
            continue
        t = np.arange(s0, s1) / SR
        w = np.ones(s1 - s0)
        if xi >= 0:
            w *= np.sin(0.5 * np.pi * np.clip((t - (xi + adv_s - a)) / (a + b), 0, 1))
        if xo >= 0:
            w *= np.cos(0.5 * np.pi * np.clip((t - (xo + adv_s - a)) / (a + b), 0, 1))
        g[s0:s1] = w
    return g


def split_lanes(midi_path: Path, out_dir: Path, with_offs: bool = False) -> list[tuple]:
    """Split a job MIDI into lanes whose notes never overlap (each note goes to
    the first lane free for LANE_GAP_S); every lane keeps all the controller /
    meta events.  Returns [(lane MIDI, note-on times in s)].

    Why: the attack compensation is a gain on the rendered audio.  Rendered
    as one stream, a legato line's previous note is still sounding (-3 dB re
    the new note's sustain) when the next note-on lifts the gain by up to
    +8 dB, so every note change came out as a +5..+15 dB burst (A5, horns:
    median +8 dB on 98 of 105 notes) -- heard as the brass "breaking up"."""
    import mido
    m = mido.MidiFile(midi_path)
    ev, t = [], 0
    for msg in m.tracks[0]:
        t += msg.time
        ev.append((t, msg))
    tpb = m.ticks_per_beat
    sec = lambda tk: mido.tick2second(tk, tpb, 500000)  # noqa: E731  (job MIDI: 120 bpm)
    notes, on = [], {}
    for i, (tk, msg) in enumerate(ev):
        if msg.type == "note_on" and msg.velocity > 0:
            on.setdefault(msg.note, []).append(i)
        elif msg.type in ("note_on", "note_off") and on.get(msg.note):
            notes.append((on[msg.note].pop(0), i))
    notes.sort(key=lambda p: ev[p[0]][0])
    lane_of, free_at = {}, []
    for a, b in notes:
        t_on = sec(ev[a][0])
        k = next((k for k, f in enumerate(free_at) if f <= t_on + 1e-9), None)
        if k is None:
            k = len(free_at)
            free_at.append(0.0)
        free_at[k] = sec(ev[b][0]) + LANE_GAP_S
        lane_of[a] = lane_of[b] = k
    offs_of = {}
    for a, b in notes:
        offs_of.setdefault(lane_of[a], []).append((sec(ev[a][0]), sec(ev[b][0])))
    out = []
    for k in range(max(1, len(free_at))):
        mid = mido.MidiFile(ticks_per_beat=tpb)
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        prev, ons, pit = 0, [], []
        for i, (tk, msg) in enumerate(ev):
            if msg.type in ("note_on", "note_off") and lane_of.get(i, -1) != k:
                continue
            if msg.type == "end_of_track":
                continue
            tr.append(msg.copy(time=tk - prev))
            prev = tk
            if msg.type == "note_on" and msg.velocity > 0:
                ons.append(sec(tk))
                pit.append(msg.note)
        tr.append(mido.MetaMessage("end_of_track", time=0))
        path = out_dir / f"{midi_path.stem}.lane{k}.mid"
        mid.save(path)
        if with_offs:
            spans = sorted(offs_of.get(k, []))
            out.append((path, ons, pit, [b for _, b in spans]))
        else:
            out.append((path, ons, pit))
    return out


def dropouts(y: np.ndarray, ons: list[float], offs: list[float], adv_s: float) -> list[float]:
    """A21: notes of a lane render that fall silent after their first ~0.5 s
    (a21t2: BBC SO, 23 of the legato notes in vn1 / vn2 / vc, not reproducible
    -- the plugin's disk streaming not keeping up in the offline render once the
    preloaded start of the sample is used up).  Returns their note-on times."""
    m = (y.mean(1) if y.ndim == 2 else y).astype(np.float64)
    def lev(a, b):
        seg = m[max(0, int(a * SR)):max(0, int(b * SR))]
        return 10 * np.log10((seg ** 2).mean() + 1e-20) if len(seg) else -200.0
    bad = []
    for on, off in zip(sorted(ons), sorted(offs)):
        if off - on < 0.65:
            continue
        a = on + adv_s
        if lev(a + 0.5, a + min(0.8, off - on)) < lev(a + 0.08, a + 0.25) - 15:
            bad.append(on)
    return bad


def render_sfizz_lanes(job: dict) -> tuple[str, float]:
    """VSCO string sustains (A12): rendered lane by lane, each note's slow
    swell inverted (build_vsco.attack_gain), as render_bbc does"""
    import build_vsco
    from sources import EXTRA_SFZ
    out = CACHE / f"{job['name']}.wav"
    lanes_dir = CACHE.parent / "sfz_lanes"
    lanes_dir.mkdir(parents=True, exist_ok=True)
    x = None
    for k, (lane_midi, ons, pit) in enumerate(split_lanes(ROOT / job["midi"], lanes_dir)):
        w = lanes_dir / f"{job['name']}.lane{k}.wav"
        r = subprocess.run([str(SFIZZ), "--sfz", str(REPO / EXTRA_SFZ[job["preset"]]), "--midi", str(lane_midi),
                            "--wav", str(w), "-s", str(SR), "-q", "3", "-p", "128", "-b", "256"], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"{job['name']}: {r.stderr[-500:]}")
        y, _ = sf.read(w, dtype="float32", always_2d=True)
        y = y * build_vsco.attack_gain(job["preset"], ons, len(y), pit)[:, None]
        if x is None:
            x = y
        else:
            n = max(len(x), len(y))
            x = np.pad(x, ((0, n - len(x)), (0, 0))) + np.pad(y, ((0, n - len(y)), (0, 0)))
        w.unlink(missing_ok=True)
    sf.write(out, x, SR, subtype="FLOAT")
    return _post(job, out)


def render_bbc(job: dict) -> tuple[str, float]:
    import bbc
    out = CACHE / f"{job['name']}.wav"
    lanes_dir = CACHE.parent / "bbc_lanes"
    lanes_dir.mkdir(parents=True, exist_ok=True)
    # flatten the long patches' slow attack swell (bbc.measure_attack) lane by
    # lane, so the gain at a note-on reaches only the new note, then advance by
    # the onset of the compensated attack
    import time
    lanes = []
    adv_s = bbc.advance_ms(job["preset"]) / 1000.0
    for lane_midi, ons, pit, offs in split_lanes(ROOT / job["midi"], lanes_dir, with_offs=True):
        best = None
        for attempt in range(6):          # A21: re-render a lane whose notes dropped out
            y = bbc.render_midi(job["preset"], lane_midi, job["end"] + BBC_TAIL_S,
                                tune_cents=job.get("tune_cents", 0.0))
            bad = dropouts(y, ons, offs, adv_s) if not job["preset"].endswith("_stacc") else []
            if best is None or len(bad) < len(best[1]):
                best = (y, bad)
            if not bad:
                break
            print(f"  {job['name']} {lane_midi.stem}: {len(bad)} note(s) dropped out, re-rendering", flush=True)
            time.sleep(2.0 * (attempt + 1))
        y, bad = best
        if bad:
            print(f"  WARNING {job['name']} {lane_midi.stem}: still {len(bad)} dropout(s) at {[round(b, 2) for b in bad]}", flush=True)
        y = y * bbc.attack_gain(job["preset"], ons, len(y), pit)[:, None]
        y = y * pitch_gain(job["preset"], ons, pit, len(y))[:, None]
        lanes.append((y * range_fill_gain(job, ons, pit, len(y))[:, None], ons, pit))
    cache_lanes(job, lanes, adv_s)
    x = legato_mix(job, lanes, adv_s)
    adv = int(round(bbc.advance_ms(job["preset"]) * SR / 1000.0))
    x = np.concatenate([x[adv:], np.zeros((adv, 2), np.float32)]).astype(np.float32)
    sf.write(out, x, SR, subtype="FLOAT")
    return _post(job, out)


def render_organ(job: dict) -> tuple[str, float]:
    """recorded pipe organs (organ.py); the gain curve also picks the registration"""
    import organ
    out = CACHE / f"{job['name']}.wav"
    y = organ.render_midi(job["preset"], ROOT / job["midi"], job["end"], job.get("gain_curve"))
    sf.write(out, y, SR, subtype="FLOAT")
    return _post(job, out)


def render_sso(job: dict) -> tuple[str, float]:
    """A17: Spitfire Symphony Orchestra Discover (sso.py: one Kontakt process per
    job, keyswitch added); advanced by the patch's onset (sso.advance_ms)"""
    import sso
    out = CACHE / f"{job['name']}.wav"
    if job.get("legato") or pitch_table(job["preset"]):   # A21: lanes (hidden attacks), A24: per-note evening
        lanes_dir = CACHE.parent / "sso_lanes"
        lanes_dir.mkdir(parents=True, exist_ok=True)
        lanes = []
        for k, (lane_midi, ons, pit) in enumerate(split_lanes(ROOT / job["midi"], lanes_dir)):
            w = lanes_dir / f"{job['name']}.lane{k}.wav"
            sso.render_job(job["preset"], lane_midi, w, job["end"])
            y, _ = sf.read(w, dtype="float32", always_2d=True)
            lanes.append((y * pitch_gain(job["preset"], ons, pit, len(y))[:, None], ons, pit))
            w.unlink(missing_ok=True)
        cache_lanes(job, lanes, sso.advance_ms(job["preset"]) / 1000.0)
        x = legato_mix(job, lanes, sso.advance_ms(job["preset"]) / 1000.0)
    else:
        sso.render_job(job["preset"], ROOT / job["midi"], out, job["end"])
        x, _ = sf.read(out, dtype="float32", always_2d=True)
    adv = int(round(sso.advance_ms(job["preset"]) * SR / 1000.0))
    x = np.concatenate([x[adv:], np.zeros((adv, 2), np.float32)])
    sf.write(out, x, SR, subtype="FLOAT")
    return _post(job, out)


def render_muse(job: dict) -> tuple[str, float]:
    import mido
    import muse
    from build_midi import PREROLL
    out = CACHE / f"{job['name']}.wav"
    raw = muse.WORK / f"{job['name']}.raw.wav"
    muse.render_xml(ROOT / job["musicxml"], raw, job["muse_sound"], muse.PRESETS[job["preset"]][0])
    x, sr = sf.read(raw, dtype="float32", always_2d=True)
    assert sr == SR
    x = np.concatenate([np.zeros((int(round(PREROLL * SR)), 2), np.float32), x])
    m = mido.MidiFile(ROOT / job["midi"])
    t, onsets = 0.0, []
    for msg in m.tracks[0]:
        t += mido.tick2second(msg.time, m.ticks_per_beat, 500000)
        if msg.type == "note_on" and msg.velocity > 0:
            onsets.append(t)
    # constant per-instrument onset correction (muse.measure_timing); the
    # per-part cross-correlation is only a check (it is biased by soft attacks)
    k = int(round(muse.advance_ms(job["preset"]) * SR / 1000.0))
    x = x[k:] if k > 0 else np.concatenate([np.zeros((-k, 2), np.float32), x])
    check = muse.align_offset(x, sorted(set(onsets)), 0.15)
    sf.write(out, x, SR, subtype="FLOAT")
    (muse.WORK / f"{job['name']}.align.json").write_text(
        json.dumps(dict(advance_ms=muse.advance_ms(job["preset"]), residual_xcorr_ms=round(check * 1000, 1))))
    return _post(job, out)


def main(only: list[str] | None = None):
    CACHE.mkdir(parents=True, exist_ok=True)
    meta = json.loads((ROOT / "midi" / "jobs.json").read_text())
    jobs = [j for j in meta["jobs"] if not only or j["name"] in only or j["stem"] in only]
    for old in CACHE.glob("*.wav"):          # jobs can disappear (merged unisons)
        if not only and old.stem not in {j["name"] for j in jobs}:
            old.unlink()
    bbc_jobs = [j for j in jobs if j["preset"].startswith("bbc_")]
    muse_jobs = [j for j in jobs if j["preset"].startswith("muse_")]
    org_jobs = [j for j in jobs if j["preset"].startswith("org_")]
    sso_jobs = [j for j in jobs if j["preset"].startswith("sso_")]
    sfz_jobs = [j for j in jobs if j not in bbc_jobs and j not in muse_jobs and j not in org_jobs and j not in sso_jobs]
    results = []
    with ThreadPoolExecutor(max_workers=8) as tx, ProcessPoolExecutor(max_workers=6) as px, \
            ThreadPoolExecutor(max_workers=3) as mx, ThreadPoolExecutor(max_workers=4) as kx:
        futs = ([tx.submit(render_sfizz, j) for j in sfz_jobs] + [px.submit(render_bbc, j) for j in bbc_jobs]
                + [mx.submit(render_muse, j) for j in muse_jobs] + [px.submit(render_organ, j) for j in org_jobs]
                + [kx.submit(render_sso, j) for j in sso_jobs])   # SSO: ~1.4 GB per Kontakt process
        for f in futs:
            results.append(f.result())
    for name, peak in sorted(results):
        print(f"  rendered {name:14s} peak {20*np.log10(peak+1e-12):6.1f} dBFS")
    print(f"{len(jobs)} jobs rendered ({len(bbc_jobs)} BBC SO, {len(sso_jobs)} SSO, {len(muse_jobs)} Muse, {len(org_jobs)} organ, "
          f"{len(sfz_jobs)} VPO3) -> {CACHE}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--relegato"]:      # A21: redo the legato crossfades / glides from cached lanes
        meta = json.loads((ROOT / "midi" / "jobs.json").read_text())
        for j in meta["jobs"]:
            if j.get("legato") and (len(sys.argv) < 3 or j["name"] in sys.argv[2:]):
                name, peak = relegato(j)
                print(f"  relegato {name:14s} peak {20*np.log10(peak+1e-12):6.1f} dBFS (glide {LEGATO_GLIDE})")
    else:
        main(sys.argv[1:] or None)
