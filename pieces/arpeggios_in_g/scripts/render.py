#!/usr/bin/env python3
"""
render.py -- render midi/jobs.json into _render_cache.nosync/jobs/<name>.wav
(44.1 kHz stereo float).

  engine "sso"    Spitfire Symphony Orchestra Discover (dtm/sso.py: one Kontakt
                  Player process per job); the WAV is moved earlier by the patch's
                  onset time (sso.advance_ms), so what is heard starts on the note
  engine "sfizz"  an SFZ instrument through sfizz_render; the job's "release"
                  replaces the SFZ's ampeg_release (a copy with absolute sample
                  paths is written to _render_cache.nosync/<name>.sfz)

A job is rendered again only when its MIDI, instrument or settings have changed
(the hash is kept next to the WAV); --force renders everything.

    python render.py [--force] [-j N] [job ...]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

from _paths import REPO, ROOT  # also puts dtm/ on sys.path

import sso

CACHE = ROOT / "_render_cache.nosync" / "jobs"
SFIZZ = REPO / "_tools.nosync" / "bin" / "sfizz_render"
SR = 44100
TAIL_S = 5.0                 # after the last note-off: the harp's ring and the strings' release


def job_hash(job: dict) -> str:
    h = hashlib.sha1((ROOT / job["midi"]).read_bytes())
    if job["engine"] == "sfizz":
        h.update((REPO / job["sfz"]).read_bytes())
    h.update(f"{job.get('preset')} {job.get('release')} {job['end']} {TAIL_S}".encode())
    return h.hexdigest()


def sfz_copy(job: dict) -> Path:
    """the job's SFZ with its release and absolute sample paths"""
    src = REPO / job["sfz"]
    text = re.sub(r"ampeg_release=[0-9.]+", f"ampeg_release={job['release']}", src.read_text())
    text = re.sub(r"(?m)^sample=(.+)$",
                  lambda m: "sample=" + str((src.parent / m.group(1).strip().replace("\\", "/")).resolve()), text)
    dst = CACHE.parent / f"{job['name']}.sfz"
    dst.write_text(f"// {job['sfz']} with ampeg_release={job['release']} (render.py)\n" + text)
    return dst


def render(job: dict) -> tuple[str, float]:
    out = CACHE / f"{job['name']}.wav"
    adv = 0
    if job["engine"] == "sso":
        sso.render_job(job["preset"], ROOT / job["midi"], out, job["end"], TAIL_S)
        x, sr = sf.read(out, dtype="float32", always_2d=True)
        adv = int(round(sso.advance_ms(job["preset"]) * SR / 1000.0))
        x = np.concatenate([x[adv:], np.zeros((adv, 2), np.float32)])
    else:
        r = subprocess.run([str(SFIZZ), "--sfz", str(sfz_copy(job)), "--midi", str(ROOT / job["midi"]),
                            "--wav", str(out), "-s", str(SR), "-q", "3", "-p", "128", "-b", "256"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"{job['name']}: {r.stderr[-500:]}")
        x, sr = sf.read(out, dtype="float32", always_2d=True)
        n = int((job["end"] + TAIL_S) * SR)
        x = np.concatenate([x, np.zeros((max(0, n - len(x)), 2), np.float32)])[:n]
    assert sr == SR
    sf.write(out, x, SR, subtype="FLOAT")
    (CACHE / f"{job['name']}.json").write_text(json.dumps(dict(hash=job_hash(job), advance_samples=adv)))
    return job["name"], float(np.abs(x).max())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("-j", type=int, default=2, help="Kontakt processes at once")
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    jobs = json.loads((ROOT / "midi" / "jobs.json").read_text())["jobs"]
    todo = []
    for job in jobs:
        if a.names and job["name"] not in a.names:
            continue
        meta = CACHE / f"{job['name']}.json"
        if not a.force and meta.exists() and json.loads(meta.read_text())["hash"] == job_hash(job):
            print(f"  {job['name']:5s} cached")
            continue
        todo.append(job)
    with ProcessPoolExecutor(max_workers=a.j) as px:
        for name, peak in px.map(render, todo):
            print(f"  {name:5s} rendered, peak {20 * np.log10(peak + 1e-12):6.1f} dBFS", flush=True)


if __name__ == "__main__":
    main()
