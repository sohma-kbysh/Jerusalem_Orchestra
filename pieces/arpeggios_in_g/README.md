# Arpeggios in G (working title)

A 42-second line of broken chords in G major, given sounds: the line played by a harp exactly as it was recorded, with soft strings underneath on the chords it outlines.

## The source

`source/original.mid` (local, not published) is one MIDI line of 68 notes:

- **No melody, only harmony.** Every note belongs to the chord of its group (two passing notes aside). It does not match a known tune; it reads like a played or improvised accompaniment.
- **A real-time take.** It was recorded at 4 ticks per beat (16th-note resolution at 120 bpm) with no tempo set, with 8.5 s of silence before the first note and 63 s after the last. Onsets fall off the beat (dotted eighths, a quick repeated D4), as in free playing. Every note carries an empty lyric event.
- **Range** D3–B4.

The chords, in the order the line outlines them (seconds as arranged):

| Time | 1.0 | 9.0 | 11.0 | 16.5 | 20.0 | 21.3 | 27.8 | 33.8 | 35.3 | 39.3 | 41.3 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Chord | G | D7 | G | C | G | D7 | G | C | D7 | G | **A** |

That is I – V7 – I – IV – I – V7 – I – IV – V7 – I, ending on A major (V of V). The line stops there, unresolved, as if it were about to go on to D.

## The arrangement

- **Harp**: the line itself, every onset, length and pitch as played (at 120 bpm), starting 1 s in. Each string rings until the chord changes and is then damped (release 0.6 s), as a harpist's hand would. The last chord rings out. Dynamics: p, growing to mf at the return of G at the top of the line (27.8 s), then back to p.
- **Strings**: violins I and II, violas, cellos and basses hold each chord in five-part voicings with smooth voice leading. Repeated notes are tied, and each chord change brings a slight swell.
  - Violas and cellos come in at the first D7 (9 s), violins II at the first C (16.5 s), and violins I and basses at the long D7 (21.3 s). The first G is the harp alone.
  - The strings stay about 3 dB or more under the harp, grow with it towards 27.8 s and die away on the last A major chord.

## Sounds and mix

| Part | Instrument |
|---|---|
| Harp | VSCO 2 CE harp (Versilian Studios, CC0), as evened out and brightened in Virtual Playing Orchestra 3 (`Strings/harp-sustain.sfz`), through sfizz |
| Strings | Spitfire Symphony Orchestra Discover (Kontakt Player 8, `dtm/sso.py`) |

- **Why not SSO Discover's harp.** It was the first choice, but it was measured and dropped. Across B3–E4, the notes this line uses most (40 of 68), it is dull: 1–4 kHz at −30 to −36 dB re 200–1000 Hz, against −10 to −20 dB on its other notes. B3 and C4 also die away within a second. Its velocity calibration ends at about −7.5 dB re ff, and above that every note gets velocity 113, a different layer with a buzzy pluck on A4. The VPO3 harp is even: attack peaks within 0.7 dB from D3 to B4, with an even ring.
- **Hall.** Each part goes into the synthetic concert hall (`dtm/hall.py`) from its place on the stage, with the harp front left as a soloist. Hall share as wet / dry energy: harp −5 dB, strings −6.5 dB, basses −5 dB.
- **Timing.** Each part is moved in time so that its notes are heard 10 ms after the note-on (`dtm/onsets.py`); the cellos' slow attack needed 80 ms.
- **Master.** Gentle glue compression and −16 LUFS integrated, with a true-peak limit at −1 dBTP (0.2 dB of gain reduction).

## Reproducing

From the repository root:

```bash
export PATH="$PWD/_tools.nosync/bin:$PATH" PY="$PWD/_env.nosync/venv/bin/python"
```

```bash
cd pieces/arpeggios_in_g/scripts && $PY build.py && $PY render.py && $PY mix.py --out v1 && $PY check.py v1
```

| Script | |
|---|---|
| [`build.py`](scripts/build.py) | Reads the source, checks every note against its chord, writes the parts (`midi/jobs/*.mid`, `midi/jobs.json`) and `midi/arrangement.mid` (all parts, General MIDI programs) |
| [`render.py`](scripts/render.py) | Renders the parts (SSO Discover through Kontakt, the harp through sfizz) into `_render_cache.nosync/`; only parts whose MIDI or settings changed are rendered again |
| [`mix.py`](scripts/mix.py) | Levels, EQ, panning, hall, timing and master → `renders/Arpeggios_in_G_<tag>.wav` (24-bit) and `.mp3` (320 kbps) |
| [`check.py`](scripts/check.py) | The measurements used while mixing: balance over time, loudness shape, spectrum, harp attacks |

`source/original.mid` must be in place (it is not in the repository). Rendering the five string parts needs SSO Discover authorised in Native Access.

## Credits

- Harp samples: VSCO 2 Community Edition, Versilian Studios (CC0), via Virtual Playing Orchestra 3 by Paul Battersby.
- Strings: Spitfire Audio Symphony Orchestra Discover.
- Software: Python (NumPy, SciPy, mido, Pedalboard, pyloudnorm), sfizz, Kontakt Player 8, FFmpeg.
