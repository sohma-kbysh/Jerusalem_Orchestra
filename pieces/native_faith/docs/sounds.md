# Choosing the sounds (measured 2026-12-07)

What the original uses is in [original.md](original.md). Every substitute here is free and local, and each was chosen by measurement, not by name.

## Piano: Iowa Piano

Candidates, played on the real material (channels 0, 1 and 4 of bars 5-16 and 69-76: 868 notes, velocities 95-127, up to 8 keys at once) and on chromatic scales A1-A#6 at velocities 90 and 120. "Brightness" is the 2-5 kHz energy re 200-1000 Hz.

| | Iowa Piano (VST2, +12) | VS Upright Piano 1 (VST2) | GeneralUser GS Grand (SFZ, sfizz) |
|---|---|---|---|
| What it is | University of Iowa samples of a Steinway concert grand, no loops | an upright | a looped SF2 piano, converted |
| Brightness on the material | -19.6 dB | -15.2 dB | -28.0 dB (the converter put a fixed 1.33 kHz low-pass on every region) |
| Velocity 95-127 | one layer (80-127), level rising evenly, +3.9 dB | a layer change at 102: +9.6 dB | 5 dB in all, no change of tone, 110 louder than 120 |
| Attack: note-on to -20 dB of the peak | 0.5 ms | 10-24 ms (up to 57 ms) | 3.7 ms |
| A 16th note after its note-off | gone in 0.31-0.34 s | gone | still -21 to -47 dB after 0.5 s |
| Brightness, keys more than 4 dB off their neighbours | 14 | 4 at velocity 120, 18 at 90 | 7 |
| Tuning | stretched: A2 -6, A4 +3, A6 +16 cents | 5 cents flat, the bass 10-26 flat | -8 to +10 cents |

Iowa Piano is the only real concert grand among them, it has the quickest attack and damps the 16ths cleanly, and it never ran out of voices. Its two weaknesses are fixed exactly:

- **Uneven brightness from key to key**: the 19 keys off by more than 3 dB (C4 and C#4 -9.6 dB, A6 -9.1, F6 +8.0, ...) are rendered as jobs of their own and get a bell at 3.2 kHz of the opposite gain (`build.PIANO_KEY_EQ`). The player's voices add up linearly, so this is the same as EQ per key. Spread of brightness across the keys: 3.5 dB → 1.6 dB.
- **A little dull for ZUN's hard, cutting grand**: +1 dB at 1.5 kHz, +4 dB at 3.2 kHz and a +3 dB shelf from 7 kHz on all three piano parts; its spaced-pair image (L/R correlation -0.01) is narrowed to half its side signal.
- It sounds an octave low (transpose +12) and clamps at 0 dBFS: `dtm/plugin.py` renders such a job again with CC7 lowered and undoes the gain. The MIDI's expression (CC11, the crescendo in bar 5) is applied as a gain afterwards, since a CC11 127 sent to the player undid the lowered CC7.

## Drums: GeneralUser GS one-shots with a real hi-hat choke

- **The converted GeneralUser GS kits do not play right in sfizz.** The SF2 → SFZ conversion lets instrument-level key ranges override the preset's instead of intersecting them, so Agogo and Wood Block zones sound under every key from 0 to 64 (a dull "tok" 8 dB under the kick on every hit). It writes preset-level filter offsets as absolute cutoffs (1.3 Hz on the toms: silent; open hat 53 dB down), and it drops the exclusive classes (no hi-hat choke). The melodic GeneralUser SFZ files probably share the first two faults, which is why this piece plays GeneralUser through FluidSynth.
- **FluidSynth plays the SF2 itself correctly**, but its hi-hat choke is slow: about -20 dB after 185 ms.
- So [`scripts/drumkit.py`](../scripts/drumkit.py) renders every (kit, note, velocity) the part uses once from the SF2 with FluidSynth, and sfizz plays the one-shots. Each sample matches FluidSynth within 0.1 dB at velocity 100.
  - **Hi-hats** 42 / 44 / 46 share one choke group. After a pedal hit, a ringing open hat is 19 dB down in 15-25 ms and 45 dB down by 40-60 ms; unchoked it would ring 4.7 s.
  - **Snares, toms and cymbals** fade a re-struck ring instead of stacking it (the crash falls on every beat from bar 18).

| Notes | Kit | Why |
|---|---|---|
| 35 kick | Standard 1 | tight (gone to -40 dB in 80 ms), 86 Hz. The Power kick rings 0.31 s against a 0.366 s beat |
| 37 side stick, 38 / 40 snares | Standard 2 | the brightest: snare centroid 1128 Hz against Standard 1's 427 Hz; side stick 2.2 kHz |
| 41 / 43 / 45 toms | Room | Standard's toms ring 2.4-3.6 s to -40 dB and would smear the fills |
| 42 / 44 / 46 hats, 49 / 51 / 55 / 57 cymbals | Standard 1 | the brightest hats (closed hat centroid 10.8 kHz) |

Each substitute is matched to the Standard 1 note it replaces (equal peak loudness at velocity 100); the ride gets +3 dB, as GeneralUser's sits 8 dB under its crash.

The original's kit is a processed acoustic one, so the mix gives the kick a click (+4 dB at 3.5 kHz), the snare more bite (-2.5 dB at 420 Hz, +2.5 dB shelf from 1.6 kHz) and the cymbals air (+3 dB from 8 kHz; the GeneralUser cymbal samples stop at 14 kHz), then a bus compressor. The kit's built-in panning is the audience's view, with the hats on the right; the hats stem is mirrored so that they sit left and the cymbals right, as fans hear ZUN's mixes.

The orchestral percussion of VSCO 2 CE and VPO3 was measured too and does not fit: VSCO's GM map has a gong scrape on 42, a gong on 46 and nothing on 43-45 and 57, and VPO3's cymbals add up to 12 ms of random delay.

## The others

| Part | Sound | Notes |
|---|---|---|
| Strings | GeneralUser GS Strings (48) through FluidSynth, with Spitfire SSO Discover violins I / II, violas and cellos over them | the ROM strings' quick attack, with a real bow on top. Each chord of the part goes top down to violins I, violins II, then violas; the source velocity becomes the section's level |
| Bass | GeneralUser GS Fingered Bass (33), with Picked Bass (34) 8 dB under it | the original's is electric. The source's three notes at MIDI 13 / 14 (17-18 Hz) are dropped |
| Marimba (channel 5, bars 60-65) | VSCO 2 CE Marimba (CC0) through sfizz | the only mallet instrument fans hear in the original |
| Saw lead (channel 7, the intro's top line) | `scripts/synth.py`: three detuned band-limited saws (14 cents spread) with an octave above at -4 dB, a low-pass at 6 kHz | after ZUN's "Oct.JP Saw" |
| Channel 4 | Iowa Piano, like channels 0 and 1 | what it is in the original is not known (saw, marimba or a second piano); listening to the soundtrack would settle it |
