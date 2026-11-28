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
SFIZZ = ROOT / "_tools.nosync" / "bin" / "sfizz_render"
PRESETS = ROOT / "libraries" / "VPO3" / "Virtual-Playing-Orchestra3" / "Custom-Jerusalem"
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


def render_sfizz(job: dict) -> tuple[str, float]:
    from build_vsco import ATTACK_PRESETS
    if job["preset"] in ATTACK_PRESETS:
        return render_sfizz_lanes(job)
    out = CACHE / f"{job['name']}.wav"
    from sources import EXTRA_SFZ
    sfz = ROOT / EXTRA_SFZ[job["preset"]] if job["preset"] in EXTRA_SFZ else PRESETS / f"{job['preset']}.sfz"
    cmd = [str(SFIZZ), "--sfz", str(sfz),
           "--midi", str(ROOT / job["midi"]), "--wav", str(out),
           "-s", str(SR), "-q", "3", "-p", "128", "-b", "256"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{job['name']}: {r.stderr[-500:]}")
    return _post(job, out)


LANE_GAP_S = 0.6  # a lane takes a note only this long after its previous note-off


def split_lanes(midi_path: Path, out_dir: Path) -> list[tuple[Path, list[float]]]:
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
        out.append((path, ons, pit))
    return out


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
        r = subprocess.run([str(SFIZZ), "--sfz", str(ROOT / EXTRA_SFZ[job["preset"]]), "--midi", str(lane_midi),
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
    x = None
    for lane_midi, ons, pit in split_lanes(ROOT / job["midi"], lanes_dir):
        y = bbc.render_midi(job["preset"], lane_midi, job["end"] + BBC_TAIL_S,
                            tune_cents=job.get("tune_cents", 0.0))
        y = y * bbc.attack_gain(job["preset"], ons, len(y), pit)[:, None]
        if x is None:
            x = y
        else:
            n = max(len(x), len(y))
            x = np.pad(x, ((0, n - len(x)), (0, 0))) + np.pad(y, ((0, n - len(y)), (0, 0)))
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
    main(sys.argv[1:] or None)
