# Arrangements over the mockup (2026-12-12)

The user asked for "a few instruments layered over" the mockup (v5), and wanted to hear several kinds. Three versions keep the mockup's parts as they are and add parts written by [`arrange.py`](../scripts/arrange.py):

| Style | Added parts | Instruments |
|---|---|---|
| orchestra | horns on the chords; flute on the tune (B, B2, C), then trumpets (B'); trombones on the roots (D, B'); timpani; a glockenspiel on the tune (B2, B') | SSO Discover (horns a2, flute, trumpets a2, tenor trombones a2) through Kontakt; VSCO 2 CE timpani and glockenspiel through sfizz |
| wagakki | koto in 8th-note broken chords (the arpeggio sections; softer under B'); shakuhachi on the tune; shamisen root-and-fifth off-beats (the B sections); taiko on beats 1 and 3, with fills into each section | GeneralUser GS (Koto 107, Shakuhachi 77, Shamisen 106, Taiko 116) through FluidSynth |
| band | distorted guitar power chords, in 8ths where the piece drives and held elsewhere; a warm pad on four-note chords throughout; a saw lead on the tune (B2, B') | GeneralUser GS (Distortion Guitar 30, Warm Pad 89) through FluidSynth; the saw lead from `synth.py` |

Heard on 2026-12-13, none of the three was kept: v6 changed the piano instead ([sounds](sounds.md)).

Each part is written once, for the first time round, and repeated as the form repeats. Every note the source plays the first time round comes back at the same place the second time, so the repeat is exact.

## What the parts are drawn from

- **Chords.** There is one chord per half bar: the major, minor or diminished triad that best covers the pitch classes of every channel, weighted by duration. A root that is also in the bass (channel 3) is favoured. 82% of the source's sounding time falls on the chosen triads' tones.
- **Tune.** Where channel 4 plays one note at a time, it is the tune. In the B sections it doubles the right hand's top line an octave lower. Elsewhere the tune is the right hand's top note, wherever that moves in 8ths or slower (the long notes of section C).
- **Roles, per bar.**
  - "tune": the tune moves in 8ths or slower; 66 bars.
  - "runs": the tune moves in 16ths (C, bars 55-59 and 63-67); 9 bars. Nothing doubles these.
  - "arp": the piano's 16th-note figures, with no tune; 35 bars.
  - "hold": everything else; 5 bars.
- **Against the source's own notes.** The triads leave out the source's passing notes and 7ths. So a chord part drops any note that would rub a semitone (minor 2nd or major 7th) against a source note for more than a fifth of its length. Before this, the chord parts spent 21-24% of their sounding time in such rubs, and the glockenspiel 40%. Afterwards they spend at most 0.6%. The source's own figure is 10.6%.
  - Parts that double the tune keep the source's own intervals: 17-19%.

## Levels

Each added part is set to a target loudness of its own, the active LUFS of the whole stem (see `arrange.STEMS`). The table gives the result, first time round: each part's dry loudness in dB relative to the mockup's parts, per section. Every added part together is in the last column.

| Section | orchestra | wagakki | band |
|---|---|---|---|
| intro (2-4) | -7 | -7 | -6 |
| A arpeggios (5-11) | -11 | -7 | -7 |
| B melody (12-26) | -11 | -7 | -8 |
| A' (27-35) | -11 | -7 | -7 |
| B melody 2 (36-50) | -8 | -5 | -5 |
| C (51-67) | -7 | -7 | -6 |
| D (68-84) | -6 | -6 | -6 |
| B' (85-115) | -4 | -5 | -5 |

The orchestra builds through the piece, the way the mockup does: horns alone at first, the full section by B'. The other two styles stay at about the same level throughout.

The master is still -14.0 LUFS up to the fade, with a true peak of -1.9 to -2.2 dBTP. Each section is within 0.4 dB of v5. The wagakki version has 3 dB more at 63 Hz (the taiko).

## Mixing

`mix.py --arr STYLE` adds `midi/arr_STYLE.json`'s jobs to the mockup's. Each added part has its own place in the MAIR hall (`hall`) and its own send:

- the SSO parts get smaller sends (-10 dB), since their samples carry their own hall;
- the shakuhachi and the saw lead get the largest (-4 dB).

## Reproducing

```bash
cd pieces/native_faith/scripts
$PY build.py && $PY arrange.py && $PY render.py -j 2
for s in orchestra wagakki band; do $PY mix.py --arr $s --out arr_${s}_v1; done
```

`build.py` clears `midi/jobs/`, so `arrange.py` runs after it. `render.py` renders the mockup's jobs and every `midi/arr_*.json`. The orchestra needs SSO Discover authorised in Native Access, and Kontakt; the other two need only the free libraries.
