# Route 6 (6番道路) — an orchestral arrangement, with a one-hour version

Shota Kageyama's "Route 6 (Spring/Summer)" from *Pokémon Black / White* (Game Freak, 2010), arranged for orchestra and rendered with Spitfire BBC Symphony Orchestra Discover in a measured concert hall. Everything is made in code: the notes, the performance, the mix, the full score and the score video.

The music is copyrighted. This folder publishes the code and the notes on how it was made. The transcribed notes (`scripts/score/summer_score.py`), the MIDI, the arrangement caches, the engraved score and the renders stay local.

## What there is

| File (local) | What it is |
|---|---|
| `renders/route6_bbc_full.mp3` | **The arrangement.** The game's parts plus woodwinds, low brass, timpani, keyboard percussion and climax cymbals. The 1st time round is light, the 2nd time is everyone |
| `renders/route6_bbc_1h.mp3` (`.flac`, and `_mobile.m4a` for phones) | **One-hour version** (60:48). The arranged version (1st and 2nd time) and the normal version (the game's parts as written, twice) alternate, and the end fades out on bars 1-4 of the arranged version. Same hall and balance as `route6_bbc_full`; only the tempo differs (125.4, see "The one-hour loop") |
| `renders/video/route6_bbc_1h_score_2160p.mp4` (and a `.zip` with the score PDF) | **One-hour score video** (4K, 60:51). As for Jerusalem: two pages of the full score side by side, the bar being played tinted, and a red line moving with the sound. The first 3 seconds are a cover |
| `score/route6_full_score.pdf` (`.musicxml`, `.mscz`) | **Full score** (A3, 15 pages). A = arranged version 1st time, B = 2nd time, C = normal version (between repeat signs, played twice). Exactly what the one-hour version plays |
| `renders/route6_bbc_winds.mp3` | **Woodwinds take the tune.** The trumpets' tune goes to oboe and clarinet (with flute an octave up, and piccolo), the violins' tune to flute and clarinet an octave down, and bars 13-14 are an oboe solo. Trumpets and violin I rest the 1st time and play softly behind the 2nd time |
| `renders/route6_bbc_score.mp3` | The game's parts as written, played by BBC SO (15 parts) |
| `renders/route6_ds_score.mp3` | The game's parts through a model of the Nintendo DS sound hardware, with GM sounds standing in for the game's (a separate local project, `BW_DS_Mockup`) |

YouTube description: [docs/youtube_description.txt](docs/youtube_description.txt).

## The source

The base is a full score of "Route 6 (Summer)" in 14 parts (horns, trumpets, tuba, crash, snare, bass drum, harp, violins I-III, violas, cellos), supplied as score images (`source/user_score/`, local) and transcribed by hand into text: `scripts/score/summer_score.py` (local). How it was read and checked: [scripts/score/REPORT.md](scripts/score/REPORT.md). Compared beat by beat with the game's audio, its chords match well (mean correlation 0.88, `scripts/check/score_vs_orig.py`).

The game's "Spring/Summer" and "Autumn/Winter" versions differ only in a few ornaments ([analysis/REPORT.md](analysis/REPORT.md), section 3), so there is one arrangement. The form follows the soundtrack: a pickup and 19 bars, played twice, and the 3rd time fades out in bars 1-4 (about 82 s).

## The parts (`route6_bbc_full`)

| Instrument | Parts | What it does |
|---|---|---|
| Horns | 2 (score) | As written |
| Trumpets | 2 (score) | As written (the tune in bars 1-4 and 15-18, the fanfare in bars 5-6) |
| Tuba | 1 (score) | As written |
| Crash, snare, bass drum | 3 (score) | As written; the snare rolls grow |
| Harp | 1 (score) | As written, notes left ringing a little longer |
| Violins I, II, III, violas, cellos | 5 (score) | As written |
| Piccolo | 1 | 2nd time: bars 11-12 (two octaves above the trumpets), and the tune of bars 13-14 an octave up |
| Flute | 1 | Bars 5-10 and 13-14 with violin I. 2nd time: bars 1-4, 11-12 and 15-19 an octave above the trumpets |
| Oboe | 1 | Bars 5-9 with violin II; bars 15-18 with a trumpet (1st time trumpet 1, 2nd time trumpet 2); 2nd time also bars 1-4 |
| Clarinet | 1 | Bars 1-4 with horn 2; the chromatic descent in bars 13-14; 2nd time also the repeated notes of bars 5-10 and 15-18 |
| Bassoon | 1 | With the cellos (1st time all but bar 19, 2nd time throughout) |
| Trombone | 1 | 2nd time: the tuba an octave up (bars 1-4, 11-12, 15-19) |
| Bass trombone | 1 | 2nd time: the tuba at pitch (the same bars), for weight in the bass |
| Timpani | 1 | With the bass drum, on the bass note of the moment (the game's bass drum is a pitched sound at about 62 Hz). Rolls in bars 10 and 19 |
| Suspended cymbal, triangle | 2 | The crescendo into bar 11 (2nd time also into bar 13), colour in bars 13-14 |
| Glockenspiel (2nd time), celesta (1st time) | 1 each | The tune of bars 13-14 an octave up |
| Double basses | 1 | Pizzicato on the tuba's short notes; arco along the tuba's line without breaks (bars 13-14 with the cellos), to fill out the bass |
| Climax cymbals and bass drum | 2 | At the downbeats of bars 1, 11 and 15, a ringing cymbal and a bass drum with a long tail (strongest the 2nd time). A bass-drum roll leads into bar 11 and into bar 1 of the next time round |

## How it is played

- **Dynamics per bar**: a crescendo from the run in bar 10 into bar 11, soft in bars 13-14, louder in bar 19 towards the next time round. The 2nd time is one step louder.
- **Shape**: long notes swell a little and settle (CC1). Downbeats are accented and off-beat sixteenths light.
- **Articulation**: sixteenths and faster runs use the short articulations (staccatissimo / spiccato). A short sixteenth sounds for about 70% of its written length (0.085 s), leaving a gap before the next note. Long notes are cut a little before the next one (brass by up to 70 ms, the gap of a tongued note).
- **Short notes that ring on**: a short BBC SO sample rings about 0.17 s, longer than a sixteenth at 126 bpm (0.12 s), so each note would run into the next. `render_bbc.py` therefore plays short notes on two lanes in turn and fades each one by 14 dB over 30 ms at its written end, or just before the next note (`short_gate`). The gate is placed at the beat position, before the onset correction below, and the CC1 level is one per part, not per lane. A pickup like the opening E-flat, D-flat, C, or a repeated note, is heard as separate notes.
- **Onset correction**: in BBC SO the time from note-on to an audible note varies with the instrument, the articulation and the pitch (long violins +60 ms, cellos +70 ms, flute G-B +150 ms, short notes +5-20 ms). `scripts/onset_cal.py` measures it for each patch and pitch (`cache/onset_cal.json`), and `render_bbc.py` moves each note earlier so that everything is heard 5 ms after its beat. Long notes reached from a sixteenth run no longer arrive late, and doubled instruments no longer smear.
- **Level steps between pitches**: some BBC SO patches have level steps at sample-zone boundaries (short cellos: G3 about 7 dB below its neighbours and C4 about 6 dB above; short violas step at C4 to C-sharp 4; short clarinet A-flat 3 is -6 dB; long violin II C-sharp 4 is +4 dB, and so on). A second pass of `onset_cal.py` measures each note's level as it is actually played (with the onset correction and the gate), 80 ms after the beat (50-400 ms for long notes) (`cache/level_cal.json`), and takes 90% of each note's deviation from a straight line through the five semitones either side back out (deviations under 1.5 dB are left alone, `level_curve`). No note in a figure sounds as if it was missed.
- **Arrival attacks**: a long note that a sixteenth run lands on (`is_arrival`) gets a short-articulation note at the same pitch on top, so that its start is clear while the long note carries on underneath.
- **The conductor's breath**: the two beats before bar 11 (the C-major tutti) and before bar 1 of the next time round are taken 2 bpm slower (124).
- **Human variation**: a few milliseconds of timing and velocity variation (fixed random seed).
- **Woodwinds** are 2-3 dB louder than in earlier versions, so that they are heard the 1st time round.

## The hall

The samples already carry the room they were recorded in (BBC Maida Vale Studio 1). On top of that comes a hall (`dtm/hall.py`): **a measured hall**, St Paul's Hall at the University of Huddersfield (reverberation time 2.1 s), from the MAIR library: impulse responses from 13 loudspeakers on the stage to a Decca tree behind the conductor, each section using its own place on the stage. In a listening comparison it was preferred to the computed hall, so it became the default (2026-12-07). The computed hall (a shoebox of about 19,000 m³, wall reflections to the 3rd order, reverberation 2.0 s mid, 2.7-2.9 s low) is used with `JERUSALEM_HALL_IR=synth` (the output name gets `_synth`).

The reverb level chosen for slow music (-16 dB) filled the gaps between sixteenths (`scripts/check/reverb_clarity.py`), so this piece uses 3 dB less (-19 dB): the sound of a seat a little nearer the stage.

## The one-hour loop

`arrange_endless.py` writes the sequence "arranged 1st time (L), arranged 2nd time (F), normal (N), normal (N)" twice, then the fade, as one render (about 5 minutes). `make_loop.py` repeats the second "L F N N" (145.6 s) 23 times to make 60 minutes. Every L, F and N has the same notes and the same variation, and is preceded by the same kind of pass, so even the reverb tails and ringing notes join in the same shape.

For that, one cycle is a whole multiple of 1.6 s, a length at which the MIDI ticks, the 0.1 ms rounding and BBC SO's 32-sample processing blocks all line up, so the tempo is 125.4 rather than 126 (the game's is 125.96). BBC SO rotates through different recordings of the same note (round robin), so a few sounds such as the cymbals are not exactly identical. The seam is placed where the two ends differ least (in the middle of a normal-version pass, -44 dB below the music) with a 40 ms crossfade. The normal version is raised 2 dB to match the arranged 1st time, and the whole is at -16 LUFS.

## The score and the score video

`full_score.py` writes MusicXML from the same data that makes the sound (the transcription, `arrange_full`'s doublings, the percussion and the climaxes) and engraves it with MuseScore Studio 4: A3 portrait, 4 bars a page, empty staves hidden, in C. Only piccolo, glockenspiel, celesta and double basses are written an octave off, as is customary.

`score_video.py` works out, for every moment of the hour, which point of the 5-minute render is playing (`make_loop.plan`), turns that into a bar and beat with the render's tempo (`arrange_endless.seconds`), and moves the red line over the note positions MuseScore exported (`.spos`; the number of note columns matches in all 58 bars). Against the render's note onsets the line is 2 ms early. A 145.6 s cycle is exactly 4368 frames, so its video is made once and joined with FFmpeg (after checking that every frame's content is the same).

## Reproducing it

From this folder:

```bash
PY=../../_env.nosync/venv/bin/python
$PY scripts/onset_cal.py --new                                   # onset delay per patch and pitch -> cache/onset_cal.json (only new patches and ranges; without --new, all)
$PY scripts/arrange_full.py full                                 # -> cache/arr_full.json (winds: the woodwinds-lead version -> cache/arr_winds.json)
$PY scripts/render_bbc.py --arr cache/arr_full.json --tag full   # renders the changed parts again, then mixes
$PY scripts/render_bbc.py --arr cache/arr_full.json --tag full --mix   # the mix only
JERUSALEM_HALL_IR=synth $PY scripts/render_bbc.py --arr cache/arr_full.json --tag full --mix   # in the computed hall -> route6_bbc_full_synth
$PY scripts/render_bbc.py --arr cache/arr_winds.json --tag winds # the woodwinds-lead version
$PY scripts/arrange_endless.py                                   # the one-hour source: L F N N twice and the fade -> cache/arr_endless.json
$PY scripts/render_bbc.py --arr cache/arr_endless.json --tag endless
$PY scripts/make_loop.py 60                                      # L F N N repeated to 60 minutes -> renders/route6_bbc_1h.mp3 / .flac
$PY scripts/full_score.py                                        # the full score -> score/ (MusicXML, engraved by MuseScore 4: PDF, page images, note positions)
$PY scripts/score_video.py                                       # the one-hour score video -> renders/video/ (.mp4 and .zip; --preview START DUR for a part)
$PY scripts/balance_score.py full                                # each part's level per section and time round
$PY scripts/arrange_score.py                                     # the parts as written -> cache/arr_score.json and midi/route6_score_gm.mid
$PY scripts/render_bbc.py --arr cache/arr_score.json --tag score
$PY scripts/check/compare_orig.py renders/route6_bbc_full.wav 0.67   # chords and spectral balance against the game's audio
```

Checking: `scripts/check/figure_timing.py [score|full|winds]` finds every sixteenth figure in the piece and lists each note's audible onset and level, and the offsets between instruments.

Needed, not in the repository:

- `scripts/score/summer_score.py`, the transcription (copyrighted notes).
- BBC SO Discover, with its plug-in states in `states/` (written by `scripts/bbcx.py` through `dtm/bbc.py`).
- MuseScore Studio 4 and FFmpeg; for the cover, the Edwin font that ships with MuseScore and Hiragino Mincho (macOS).

## Scripts

| Script | |
|---|---|
| [`arrange_full.py`](scripts/arrange_full.py) | The arrangement: the game's parts plus the doublings in `PLAN`, timpani, rolls, swells and climaxes (`full`, `winds`) |
| [`arrange_score.py`](scripts/arrange_score.py) | The game's parts as written, with dynamics, articulation and the conductor's breath |
| [`arrange_endless.py`](scripts/arrange_endless.py) | The source of the one-hour version |
| [`render_bbc.py`](scripts/render_bbc.py) | Renders each part with BBC SO (two-lane short notes, gate, onset and level correction), then the hall, the mix and the master |
| [`onset_cal.py`](scripts/onset_cal.py), [`onset_measure.py`](scripts/onset_measure.py) | Measure the onset delay and the level of every patch and pitch |
| [`make_loop.py`](scripts/make_loop.py) | The one-hour loop |
| [`full_score.py`](scripts/full_score.py), [`score_video.py`](scripts/score_video.py) | The full score and the score video |
| [`bbcx.py`](scripts/bbcx.py) | BBC SO patches for this piece, on top of `dtm/bbc.py` |
| [`balance_score.py`](scripts/balance_score.py), `check/` | Measurements: levels per part, timing of figures, reverb clarity, comparison with the game's audio |
| `score/` | The transcription's checks: [`build_midi.py`](scripts/score/build_midi.py), [`compare_union.py`](scripts/score/compare_union.py), [REPORT.md](scripts/score/REPORT.md) |
| `analysis/` | Audio analysis of the game's music and of a fan arrangement: [analysis/REPORT.md](analysis/REPORT.md) |
| `video/` | Reading the notes off two fan videos' piano-roll displays, for comparison with the transcription |
| [`arrange.py`](scripts/arrange.py), [`voices.py`](scripts/voices.py), [`render_ds.py`](scripts/render_ds.py), [`balance.py`](scripts/balance.py), `probe_*.py` | The first draft (below) and probes of BBC SO's percussion keys and ranges |

BBC SO Discover's untuned percussion keys (found by playing them): 48 bass drum, 59 bass-drum roll (lasts while held, grows over about 0.9 s), 52 snare, 60 crash (a short note stopped at 0.3 s), 71 suspended cymbal (rings for about 2 s), 53 cymbal crescendo, 64 triangle. The timpani sound an octave below the key, and the glockenspiel has only the range above F5 (77).

## The first draft

Before the score was available, a first version was arranged from a 2012 piano MIDI of the piece (pickup and 19 bars, local) by `arrange.py` and `voices.py` (melody, harmony, accompaniment figures, bass): oboe and flute on the tune the 1st time, strings the 2nd time, ending on an A-flat chord. `render_ds.py` also made a version in a DS-like sound (GeneralUser GS, no interpolation, 32,728 Hz, 10-bit).

## Credits

- Music: Shota Kageyama, "Route 6 (Spring/Summer)" from *Pokémon Black / White* (2010). © Pokémon / Nintendo / Creatures Inc. / GAME FREAK inc. This is an unofficial fan arrangement.
- Sounds: Spitfire Audio BBC Symphony Orchestra Discover.
- Hall: MAIR library, Applied Psychoacoustics Lab, University of Huddersfield (H. Lee and C. Millns, AES 143rd Convention, 2017, e-Brief 356), CC BY 4.0: St Paul's Hall.
- First draft and DS-style versions: GeneralUser GS by S. Christian Collins.
- Software: Python (NumPy, SciPy, mido, DawDreamer, Pedalboard), MuseScore Studio 4, FFmpeg. Programming: Claude Code (Anthropic).
