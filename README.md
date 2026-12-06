# Jerusalem — Parry's orchestral version, produced entirely in code

An instrumental orchestral recording of **"Jerusalem"** (music by C. Hubert H. Parry, words by William Blake), made without a DAW.
Parry's own orchestration (1918; J. Curwen & Sons full score, [IMSLP #153807](https://imslp.org/wiki/Jerusalem_(Parry,_Charles_Hubert_Hastings)), public domain) was transcribed in full, arranged, turned into performance MIDI, rendered with sample libraries, mixed and mastered in Python, and engraved as a full score that a score video follows.

## The score

| | |
|---|---|
| **[Full score (PDF)](score/Jerusalem_full_score.pdf)** | What the recording plays: Parry's orchestration with the parts added for this recording, in concert pitch. 8 pages, A3 |
| [MusicXML](score/Jerusalem_full_score.musicxml) · [MuseScore](score/Jerusalem_full_score.mscz) | The same score, editable (MuseScore Studio 4) |
| [transcription/](transcription/) | Parry's 1918 full score (score pages 2–9) transcribed as text, pitches as written. The format is described in [`scripts/score_text.py`](scripts/score_text.py) |
| [midi/Jerusalem_score_concert.mid](midi/Jerusalem_score_concert.mid) | Score MIDI, concert pitch, with the tempo map |
| [midi/Jerusalem_performance.mid](midi/Jerusalem_performance.mid) | The performance MIDI that is rendered (dynamics, timing, legato) |

Added to Parry's scoring for this recording: the tune in trumpet 1 and horn 1; woodwind and horn 3 doublings in "And did the Countenance Divine"; piccolo, tuba, organ, harp and percussion (cymbals, bass drum, triangle, tam-tam, tubular bells). Everything added is derived from Parry's own score. Elgar's 1922 orchestration was a model in spirit only; its score was not used.

Audio and video files are not stored in this repository.

## How it was made

1. **Transcription**: every part of Parry's full score as text (`transcription/`, checked by `scripts/score_text.py`).
2. **Arrangement and performance** (`scripts/build_midi.py`):
   - Tempo follows the score's markings, moved 80 % of the way towards the bar-by-bar tempo measured in five commercial and broadcast performances. Only the measured numbers are used; the recordings are not in the repository.
   - Dynamics are a continuous curve with beat-level shaping measured from the same performances.
   - Slurs use a hidden-attack legato for strings, woodwinds and brass.
   - Phrases get breaths, notes get slight timing variation, and attacks are aligned between parts.
   - Every entry after a rest starts at its own level.
3. **Rendering** (`scripts/render.py`, no DAW): plug-ins run from Python with DawDreamer, SFZ libraries with sfizz.
   - Spitfire Symphony Orchestra Discover (Kontakt Player 8) layered with BBC Symphony Orchestra Discover: strings, woodwinds, brass, piccolo, harp, tuba.
   - VSCO 2 Community Edition: timpani and percussion.
   - Pipe organ: VCSL with a little of the Bureå Church organ.
4. **Mix and master** (`scripts/mix.py`, `scripts/hall.py`):
   - EQ and compression per part.
   - A synthetic concert-hall response computed for each section's place on the stage (shoebox 28 × 40 × 17 m, about 19,000 m³).
   - Master: partial match EQ, glue compressor and true-peak limiter, at −16 LUFS.
5. **Score and video**:
   - `scripts/arranged_score.py` writes the MusicXML, and MuseScore Studio 4 engraves it from the command line.
   - `scripts/score_video.py` moves a cursor over MuseScore's note positions on the same tempo map as the audio, and makes the MP4 with FFmpeg.
   - `scripts/thumbnail.py` draws the YouTube thumbnails.

The full record — choices, measurements, every version and why it changed — is in **[docs/production_notes.md](docs/production_notes.md)** (sections 1–40).

## Reproducing the current version (A26)

```bash
export PATH="$PWD/_tools.nosync/bin:$PATH"
```

```bash
export JERUSALEM_SOURCES=vsco_bbclayer JERUSALEM_ORGAN=vcslb
```

```bash
cd scripts && ../_env.nosync/venv/bin/python build_midi.py && ../_env.nosync/venv/bin/python render.py && ../_env.nosync/venv/bin/python mix.py --profile final --out a26 --exclude Choir
```

The score and the video:

```bash
_env.nosync/venv/bin/python scripts/arranged_score.py
```

```bash
_env.nosync/venv/bin/python scripts/score_video.py render --mix a26 --height 2160
```

`scripts/run_all.sh` runs the original first-version pipeline (transcription check → MIDI → calibration → rendering → mix → analysis → export).
The `_env.nosync` (Python venv), `_tools.nosync` (sfizz, ffmpeg) and `_render_cache.nosync` folders are local and not in the repository; the environment is described in the production notes.

## Repository layout

| Folder | Contents |
|---|---|
| `score/` | The arranged full score: PDF, MusicXML, MuseScore file, and the engraving style |
| `transcription/` | Text transcription of Parry's full score |
| `midi/` | Score MIDI, performance MIDI, and the per-part render jobs (`jobs/`) |
| `scripts/` | Everything that produces the recording, the score, the video and the thumbnails |
| `docs/` | [Production notes](docs/production_notes.md), [library survey](docs/library_survey.md), all settings (`settings_final.json`), the YouTube description (`youtube_description.txt`, Japanese with an English summary) |
| `analysis/` | Score analysis (`score_analysis.md`) and acoustic measurements (JSON) |
| `research/` | Investigations: running Kontakt / SSO Discover headless (`kontakt_sso/`), plug-ins on the SSD (`ssd_plugins/`), a crash check (`crash_check/`) |
| `libraries/` | Small measured data for the libraries (attack curves, timing). The libraries themselves are not included |

## Version history

Mixes were compared by ear at every step; the production notes give the details and the section for each.

| Version | What changed |
|---|---|
| A | First master, all Virtual Playing Orchestra 3 (VPO3) |
| B / C / D | B: strings and brass from BBC SO Discover, woodwinds and timpani from VPO3 (`JERUSALEM_SOURCES=hybrid`). C: all BBC. D: woodwinds from Muse Sounds (`hybrid_muse`, section 13) |
| A2–A7 | Revisions of A. A3–A6: brass from BBC SO (`vpo_bbcbrass`). A7: a BBC layer under the strings, heavier brass (`vpo_bbclayer`) |
| A8 | Strings from BBC only (`mix.py --layer-only`); a recorded pipe organ (`JERUSALEM_ORGAN=vcsl` or `burea`, `scripts/organ.py`) |
| A9 | Strings layered as in A7; organ VCSL with a little Bureå (`vcslb`); a horn-led introduction |
| A10 | Strings (not double bass), woodwinds and timpani from VSCO 2 CE (`scripts/build_vsco.py`), BBC SO layered under strings and woodwinds (`vsco_bbclayer`) |
| A11 | "Countenance Divine" played by all eight woodwinds (`build_midi.WIND_DOUBLINGS`) |
| A12 | String attacks, flute presence and bar-by-bar tempo brought closer to five real performances (`scripts/reference.py`) |
| A13 | Attacks aligned between parts (`scripts/onsets.py`, `mix.ENSEMBLE_ALIGN`); beat-level shaping copied from real performances (`build_midi.REF_DYNAMICS`) |
| A14 | Breaths at phrase ends (`build_midi.BREATHS`), string slurs checked against the score, the warmer string tone of A11 |
| A15 | Discreet breaths in the melody only; a continuous dynamics curve from real performances (`analysis/ref_level_edit.json`); tempo 80 % of the way to the real performances |
| A16 | A synthetic concert hall per instrument position (`scripts/hall.py`, sections 15–28 lead up to it) |
| A17a–d | Combinations with SSO Discover (`scripts/sso.py`, `JERUSALEM_COMBO`). A17b — SSO Discover with BBC SO layered beneath for strings, woodwinds and brass — became the default of `vsco_bbclayer` (section 29) |
| A18 | Deeper bass (organ pedal an octave lower, body) and a brighter top at the climaxes (section 30) |
| A19 | Cymbals, bass drum, triangle, tam-tam, tubular bells (VSCO 2 CE), harp and piccolo (SSO) (`scripts/colour.py`; `JERUSALEM_COLOUR=0` gives A18; section 31) |
| A20 | Cymbal decay (layered suspended cymbal, l.v.); horn 3 on the "Countenance Divine" tune. A20b halves A18's violin brightening (`JERUSALEM_STR_BRIGHT=0.5`; section 32) |
| A21 | Legato strings: the next note starts early with its attack hidden, crossfaded at the join (`JERUSALEM_LEGATO=0` gives A20). A21g also glides the pitch (`JERUSALEM_LEGATO_GLIDE=0.35`); chosen on 2026-11-29 (section 33) |
| A22 | The same legato for woodwind and brass slurs (`JERUSALEM_LEGATO_FAMS=strings` gives A21g; section 34, with a survey of orchestral DTM techniques) |
| A23a–c | Violins (and brass) with BBC SO as the main layer and SSO beneath (`JERUSALEM_STEM_GAIN`; section 35) |
| A24 | A23c as the default; loudness steps between samples across pitch smoothed (`analysis/pitch_levels.json`). A24m: a real hall (MAIR, St Paul's Hall; `JERUSALEM_HALL_IR=mair`; section 36) |
| A25 | "Countenance" doubling from the first E, whose attack had been pulled up by the previous dynamic (`build_midi.ENTRY_HOLD_AT`); the final held D (Tp 1, Hn 1) 2 dB lower. The synthetic hall was preferred to the real one on 2026-12-06 (section 37) |
| **A26** | **Current.** Every entry after a rest starts at its own level (`build_midi.smooth_level`; `JERUSALEM_ENTRY_SPLIT=0` gives A25; section 38). Score video and engraved score: sections 39–40 |

## Not included (needed to reproduce)

Audio, caches and sample libraries are not in the repository (size and licences; see `.gitignore`).

| What | Where it goes | Source and licence |
|---|---|---|
| Parry, *Jerusalem*, orchestral full score | `source/score/` | IMSLP #153807 (public domain). Only the text transcription is included |
| Five reference performances | `source/audio/` | Commercial and broadcast recordings (copyrighted), not included. `scripts/reference.py` writes only numbers to `analysis/` |
| Virtual Playing Orchestra 3 | `libraries/VPO3/` | Paul Battersby (free). `scripts/build_presets.py` builds `Custom-Jerusalem` |
| GeneralUser GS (converted to SFZ) | `libraries/GeneralUser_GS/` | S. Christian Collins (free) |
| Spitfire BBC Symphony Orchestra Discover | Plug-in and samples | Spitfire Audio (free with registration). `scripts/bbc.py` writes `libraries/BBCSO_states/*.state` |
| Spitfire Symphony Orchestra Discover (Kontakt Player 8) | Plug-in and `libraries/SSO_states/` | Spitfire Audio (free with registration, authorised in Native Access). The states are Kontakt's own encrypted files, tied to the authorisation, so they are not included (how to make them: `research/kontakt_sso/REPORT.md`) |
| VSCO 2 Community Edition (SFZ, 1.1.0) | `../VSCO-2-CE-1.1.0/` (`libraries/VSCO2CE` links to it) | Versilian Studios (CC0), [github.com/sgossner/VSCO-2-CE](https://github.com/sgossner/VSCO-2-CE). `scripts/build_vsco.py` builds the wrappers |
| VCSL pipe organ | `libraries/VCSL_PipeOrgan/` | Versilian Studios, VCSL (CC0), `Aerophones/Edge-blown Aerophones/Pipe Organ` |
| Bureå Church organ | `libraries/Burea_Church/pkg/` | Lars Palo, `BureaChurch.orgue` (CC BY-SA 2.5), unpacked |
| MAIR (real-hall impulse responses, only for `JERUSALEM_HALL_IR=mair`) | `libraries/MAIR/pkg/` | H. Lee and C. Millns, Applied Psychoacoustics Lab, University of Huddersfield. Zenodo record 2639677, `MAIR-Library-and-Renderer-v1.1.zip` (897 MB, CC BY 4.0). St Paul's Hall, Huddersfield |
| sfizz_render, ffmpeg, Python environment | `_tools.nosync/`, `_env.nosync/` | See "Environment" in the production notes; Python packages in `scripts/requirements.lock.txt` |

## Credits

- Music: C. Hubert H. Parry (1848–1918). Words: William Blake (1757–1827). Both in the public domain.
- Sounds: Spitfire Audio Symphony Orchestra Discover and BBC Symphony Orchestra Discover; VSCO 2 Community Edition and the VCSL pipe organ (Versilian Studios, CC0); **Bureå Church organ samples by Lars Palo (CC BY-SA 2.5)**.
- Audio made with the Bureå samples must credit: "Bureå Church organ samples by Lars Palo (CC BY-SA 2.5)".
- Audio made with the MAIR hall (A24m, A25m only) must credit: "Hall impulse responses: MAIR library, H. Lee and C. Millns, Applied Psychoacoustics Lab, University of Huddersfield (CC BY 4.0)". The current version (A26) does not use it.
- Software: Python (NumPy, SciPy, DawDreamer, Pedalboard, pyloudnorm, mido), sfizz, Kontakt Player 8, MuseScore Studio 4, FFmpeg.
