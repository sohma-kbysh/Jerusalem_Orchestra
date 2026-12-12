# Choosing the sounds (measured 2026-12-07)

What the original uses is in [original.md](original.md). Every substitute here is free and local, and each was chosen by measurement, not by name.

## Piano: Salamander Grand Piano (v2)

v1 used Iowa Piano; for v2 (2026-12-08) it was measured again against two more: the Salamander Grand Piano V3 (downloaded for this) and the piano of BBC SO Discover. The material is the same as v1's: channels 0, 1 and 4 of bars 5-16 and 69-76 at 164 bpm (883 notes, velocities 95-127), and chromatic scales. "Brightness" is the 2-5 kHz energy re 200-1000 Hz.

| | Iowa Piano (VST2, +12), v1 | **Salamander Grand Piano V3** (SFZ, sfizz) | BBC SO Discover piano (VST3) |
|---|---|---|---|
| What it is | University of Iowa samples of a Steinway, no release samples | a Yamaha C5, an AB pair 12 cm over the strings, 16 velocity layers, sampled in minor thirds, release samples | Spitfire's piano at Maida Vale, 16-bit, the room recorded in |
| Brightness on the material | -19.7 dB (-16.2 dB with v1's presence EQ) | **-14.4 dB**, no EQ | -15.5 dB, but a 7 dB dip at 1-2 kHz and heavy bass |
| 5-10 kHz re 200-1000 Hz | -42.9 dB (-40.2 with the EQ) | -32.4 dB | -31.3 dB |
| Velocity 95-127 | +4.8 dB, the same tone (one layer above 80) | **+7.6 dB and 4 dB brighter: 5 layers**, steps of 1.5 dB at most | +2.8 dB (compressed) |
| Attack: note-on to -20 dB of the peak | 0.4 ms | 14 ms as shipped (10-21 ms); **2.0 ms on every note** after the fix below | 12 ms: a fixed delay |
| A 16th after its note-off, to -20 / -40 dB (C2-C5) | 203-270 / 311-339 ms | 184-203 / 355-399 ms, with real dampers and release samples | 180-205 / 302-345 ms |
| Keys more than 3 / 4 dB off their neighbours in brightness, spread | 19 / 14, 3.5 dB | 18 / 9, 2.7 dB | 10 / 4, 2.0 dB |
| Tuning A2 / A4 / A6 | -6 / +3 / +16 cents | -6 / **0** / +11 cents | +2 / -2 / +1 cents |
| Noise | hiss -82 to -95 dB re a note's peak | **-101 to -107 dB** | -80 to -89 dB, and a release thump -25 to -30 dB |

Salamander is the one for ZUN's hard, bright, cutting grand. It is brighter with no EQ than Iowa with v1's presence EQ. The source's accents (velocity 100 against 127) fall on different layers, so they get harder, not only louder. It damps the 16ths with real dampers, it is in tune at A4, and its noise floor is 15-20 dB under the others'. The BBC piano is the most even from key to key, but it is mellow and roomy, and its dynamics are compressed: the opposite of ZUN's. Iowa's one layer above velocity 80 is what made v1's piano sound flat.

Its two weaknesses are fixed exactly:

- **Each sample begins with 6-56 ms of quiet key-action noise before the hammer strike** (median 14 ms), so as shipped the piano speaks late, with +-3 ms of jitter. [`dtm/salamander.py`](../../../dtm/salamander.py) writes an SFZ with an `offset=` on each of the 480 note regions that puts the strike (the first frame above -20 dB of the sample's peak) 2 ms after the note-on. The onset on the material: 17.5 ms as shipped, 3.7 ms after.
- **Uneven brightness from key to key** (it is sampled in minor thirds, so groups of three keys share a sample): the 17 keys off by more than 3 dB are rendered as jobs of their own and get a bell at 3.2 kHz of the opposite gain (`build.PIANO_KEY_EQ`). sfizz's voices add up linearly, so this is the same as EQ per key. Spread of brightness across the keys: 3.2 dB → 1.0-1.3 dB.

The "Retuned" SFZ that comes with it only adds a `tune=` per region, which puts A4 4 cents flat and A1-A2 10-18 cents flat against the strings: the plain one is used. Keys F6 and up have no dampers (as on a real grand) and ring on; only 50 notes of the piece are that high. Its AB image is very wide (L/R correlation 0.01) and is narrowed to half its side signal. The MIDI's expression (CC11, the crescendo in bar 5) is applied as a gain after rendering; as velocity it would change the layer.

v1's Iowa Piano, for the record: the University of Iowa samples have one velocity layer above 80, a 0.5 ms attack, and 19 keys more than 3 dB off in brightness. It sounds an octave low (transpose +12) and clamps at 0 dBFS, which `dtm/plugin.py` handles. It needed +1 dB at 1.5 kHz, +4 dB at 3.2 kHz and a +3 dB shelf from 7 kHz.

## Drums: GeneralUser GS one-shots with a real hi-hat choke

- **The converted GeneralUser GS kits do not play right in sfizz.** The SF2 → SFZ conversion lets instrument-level key ranges override the preset's instead of intersecting them, so Agogo and Wood Block zones sound under every key from 0 to 64 (a dull "tok" 8 dB under the kick on every hit). It writes preset-level filter offsets as absolute cutoffs (1.3 Hz on the toms: silent; open hat 53 dB down), and it drops the exclusive classes (no hi-hat choke). The melodic GeneralUser SFZ files probably share the first two faults, which is why this piece plays GeneralUser through FluidSynth.
- **FluidSynth plays the SF2 itself correctly**, but its hi-hat choke is slow: about -20 dB after 185 ms.
- So [`scripts/drumkit.py`](../scripts/drumkit.py) renders every (kit, note, velocity) the part uses once from the SF2 with FluidSynth, and sfizz plays the one-shots. Each sample matches FluidSynth within 0.1 dB at velocity 100.
  - **Hi-hats** 42 / 44 / 46 share one choke group. After a pedal hit, a ringing open hat is 19 dB down in 15-25 ms and 45 dB down by 40-60 ms; unchoked it would ring 4.7 s.
  - **Snares, toms and cymbals** fade a re-struck ring instead of stacking it (the crash falls on every beat from bar 18).

| Notes | Kit | Why |
|---|---|---|
| 35 kick | Standard 1 | tight (gone to -40 dB in 80 ms), 86 Hz. The Power kick rings 0.31 s against a 0.366 s beat |
| 38 / 40 snares | Power (v4) | a big snare with body: see [v4](#the-hall-and-the-snares-v4-2026-12-12). v1-v3: Standard 2, the brightest |
| 37 side stick | Power, with Standard 1's snare 8 dB under it (v4) | v1-v3: Standard 2's |
| 41 / 43 / 45 toms | Room | Standard's toms ring 2.4-3.6 s to -40 dB and would smear the fills |
| 42 / 44 / 46 hats, 49 / 51 / 55 / 57 cymbals | Standard 1 | the brightest hats (closed hat centroid 10.8 kHz) |

Each substitute is matched to the Standard 1 note it replaces (equal peak loudness at velocity 100); the ride gets +3 dB, as GeneralUser's sits 8 dB under its crash.

The original's kit is a processed acoustic one, so the mix gives the kick a click (+4 dB at 3.5 kHz) and the cymbals air (+3 dB from 8 kHz; the GeneralUser cymbal samples stop at 14 kHz), then a bus compressor. The kit's built-in panning is the audience's view, with the hats on the right; the hats stem is mirrored so that they sit left and the cymbals right, as fans hear ZUN's mixes.

The orchestral percussion of VSCO 2 CE and VPO3 was measured too and does not fit: VSCO's GM map has a gong scrape on 42, a gong on 46 and nothing on 43-45 and 57, and VPO3's cymbals add up to 12 ms of random delay.

## The others

| Part | Sound | Notes |
|---|---|---|
| Strings | GeneralUser GS Strings (48) through FluidSynth, with a chorus and +2 dB from 4 kHz | ROM strings with a quick attack, like the original's SD-90 "St.Strings". v1 and v2 had Spitfire SSO Discover sections over them on the long notes. See [Strings in the fast runs](#strings-in-the-fast-runs-v2-2026-12-08) and [v3](#strings-rom-strings-alone-v3-2026-12-11) |
| Bass | GeneralUser GS Fingered Bass (33), with Picked Bass (34) 8 dB under it | the original's is electric. The source's three notes at MIDI 13 / 14 (17-18 Hz) are dropped |
| Marimba (channel 5, bars 60-65) | VSCO 2 CE Marimba (CC0) through sfizz | the only mallet instrument fans hear in the original |
| Saw lead (channel 7, the intro's top line) | `scripts/synth.py`: three detuned band-limited saws (14 cents spread) with an octave above at -4 dB, a low-pass at 6 kHz | after ZUN's "Oct.JP Saw" |
| Channel 4 | the piano, like channels 0 and 1 | what it is in the original is not known (saw, marimba or a second piano); listening to the soundtrack would settle it |

## Strings in the fast runs (v2, 2026-12-08)

In v1 the strings' 16th and 32nd runs (bars 12-26, 36-50, 85-115: notes of 46-91 ms at 164 bpm) were blurred. Measured on the strings bus (dry and its reverb), at the pitch of each short note (0.5 beat or less) 110-150 ms after its note-off, re its level while it sounds (median over 264 notes of the first time round):

| | v1 | v2 |
|---|---|---|
| GS strings alone, dry | -9.7 dB | |
| SSO sections alone, with their reverb | -7.2 dB | (they no longer play these notes) |
| The whole strings bus | **-6.9 dB** | **-15.7 dB** |

Three things rang on, and each is fixed:

- **SSO's long patch is too slow and its hall too long for these notes.** A 91 ms note reaches its peak 147 ms after the note-on, after it has ended, and the hall recorded in the samples is -20 dB only 0.73 s after the note-off. CC17 ("release") 0 is its default and changes nothing; the spiccato still rings 0.34-0.44 s. So the SSO sections now play only the notes of one beat or longer (`build.SSO_MIN_BEATS`), the held chords, where the bow and the hall help. The GS strings play every note.
- **The GS strings' release**: -20 dB 0.21 s after a 16th. It is cut to a third with the SF2 NRPN for generator 38 (releaseVolEnv, -1800 timecents: `build.STRINGS_RELEASE_TC`): -20 dB after 79 ms, -40 dB after 164 ms (was 0.55 s). -1200 gave -14.7 dB on the measure above, -1800 -17.0 dB, -2400 -17.4 dB; beyond -1800 the reverb is what is left.
- **The reverb send**: -7 dB in v1; now -13 dB on the GS strings and -16 dB on the SSO sections, whose samples have their own hall.

## Strings: ROM strings alone (v3, 2026-12-11)

Heard on v2: the strings did not sound like Touhou, while everything else did. On the held chords the SSO sections were louder than the GS strings (active loudness -27.6 to -32.3 LUFS each, -27.2 for the GS strings), so those chords sounded like an orchestra library recorded in a hall. The original's strings are ROM strings (SD-90 "St.Strings", [original.md](original.md)). GeneralUser GS has one string sample set: Fast Strings, Slow Strings and Velo Strings differ only in their envelopes (Fast: -10 dB 50 ms and -3 dB 69 ms after the note-on; brightness at 2-5 kHz -11.5 dB re 200-1000 Hz; L/R correlation 0.87).

Three versions were compared in the mix and solo (bars 7-20: held chords, then the runs), at the same loudness:

| | |
|---|---|
| v2 | GS strings with the SSO sections over the notes of a beat or longer |
| A | GS strings alone |
| **B (chosen by ear)** | GS strings alone with a slow, shallow chorus (0.5 Hz, depth 0.2, 7 ms, mix 0.35; `mix.CHORUS`), +2 dB from 4 kHz and the reverb send -10 dB |

No text source describes the SD-90's "St.Strings" in detail; B's sheen is a guess at the SD-90's own chorus, and the choice is by ear.

With B, the strings' level per section is within -0.4 to +1.7 dB of v2's whole strings bus (trim +5 dB; the same loudness up to the fade). The measure of the fast runs above (a short note's own pitch 110-150 ms after its note-off) is -14.8 dB: 0.9 dB more than v2 (-15.7 dB) from the extra reverb and the chorus, and still 8 dB under v1 (-6.9 dB). The master: -14.0 LUFS up to the fade, true peak -1.04 dBTP.

## The hall and the snares (v4, 2026-12-12)

Heard on v3: the piece should sound as if it were played in a hall, and the drum that goes "tan tan" was too light.

**The hall.** v1-v3 sent every part to one synthetic room (decorrelated noise, 1.6 s, no early reflections). v4 uses a measured hall: St Paul's Hall, Huddersfield, from the MAIR library (H. Lee and C. Millns, University of Huddersfield, CC BY 4.0), as heard from its Decca tree. T20 is 2.4 / 2.4 / 2.2 / 2.1 / 1.8 / 1.4 s at 125 Hz-4 kHz, with the hall's own early reflections. Each part is sent to the response from a loudspeaker at its place on the stage (`mix.HALL_POS`): the piano and the lead from the front centre, the strings from left and right of it, the marimba right of centre, the bass and the drums from the back row. The direct sound is cut and each response scaled to unit energy (`hall.mair_send_ir`), so a send level is still the part's wet / dry energy ratio. The share of energy after 80 ms is about the same as the old room's (-2.9 against -2.6 dB). Every send at +3 dB and at +6 dB over v3's was compared with v3 (bars 7-20, at the same loudness), and +6 dB was chosen by ear.

The hall costs the fast runs some of their clarity. On the measure of [the fast runs](#strings-in-the-fast-runs-v2-2026-12-08) (the strings bus only), a short note's own pitch 110-150 ms after its note-off is at -8.3 dB: v3 -14.8 dB, v1 -6.9 dB. The GS strings themselves still stop short; what is heard is the hall.

**The snares.** The source's drums have 234 side-stick hits (key 37), the groove's off-beat from bar 12 on, a triplet eighth after beats 2 and 4. There are also 41 snare hits (38 and 40): beats 1-4 of the intro, and the fills. v1-v3 played both with GeneralUser's Standard 2 kit, the thinnest of its kits, and the mix thinned the snare further (-2.5 dB at 420 Hz, +2.5 dB from 1.6 kHz). On one hit at velocity 100 (energy at 120-400 Hz re 1.5-6 kHz, the centroid, and the time to -20 dB):

| | snare 38 | side stick 37 |
|---|---|---|
| Standard 2 (v1-v3) | -1.3 dB, 3.2 kHz, 72 ms | -8.5 dB, 2.8 kHz, 51 ms |
| Standard 1 | +8.0 dB, 1.1 kHz, 58 ms | -8.2 dB, 2.2 kHz, 67 ms |
| Power | +7.0 dB, 1.5 kHz, 168 ms | -5.7 dB, 2.2 kHz, 56 ms |
| Room | +10.7 dB, 0.6 kHz, 94 ms | -6.4 dB, 2.1 kHz, 67 ms |

Two candidates were compared with v3's in the mix (bars 2-16, with the hall), at the same level:
- S1: Standard 1's snares and side stick.
- **S2 (chosen by ear)**: Power's snares, big and ringing. The side stick is Power's, with Standard 1's snare 8 dB under it.

Both had no EQ. A key of the kit can now play several layers (`drumkit.build_kit`). The snare stem's trim is +3.7 dB, at v3's loudness.

Every part's level is unchanged from v3. The master: -14.0 LUFS up to the fade, true peak -2.3 dBTP. Its trim is 2.4 dB lower than v3's, because the hall adds that much loudness.

## The strings in the hall (v5, 2026-12-12)

Heard on v4: the strings' runs sounded detached from the hall ("floating"), as if their reverb were too weak. Three versions of bars 10-22 were compared at the same loudness:

- v4.
- R1: the strings' send +4 dB.
- **R2 (chosen by ear)**: R1, with the GS strings' own release. v2-v4 had cut the release to a third with the SF2 NRPN.

v5 therefore has no NRPN (`build.STRINGS_RELEASE_TC = None`). The strings' send is 0 dB (wet = dry energy) and their trim is +4.5 dB, since the longer release is 0.5 dB louder.

On the measure of the fast runs, a short note's own pitch 110-150 ms after its note-off is now -4.6 dB. That is more of each note ringing into the hall than in any earlier version (v4 -8.3, v3 -14.8, v1 -6.9 dB), and it is what was asked for. The master: -14.0 LUFS up to the fade, true peak -2.25 dBTP.

## The piano again: Salamander with Keyzone (v6, 2026-12-13)

None of the three arrangements was kept, and the piano was tried again in more ways instead. Each clip is bars 7-20, with everything else as in v5. Each piano part is at v5's loudness, and each clip at the same loudness:

| | Piano |
|---|---|
| P0 | v5: Salamander |
| P1 | GeneralUser GS Grand Piano (a ROM piano, through FluidSynth) |
| P2 | GeneralUser GS Bright Grand Piano |
| P3 | Keyzone Classic (Bitsonic, a free VST2), a sampled grand |
| P4 | Salamander and GS Bright, equal |
| P5 | Salamander harder and closer: 3:1 compression with a 12 ms attack, +3 dB at 3 kHz, +2 dB from 8 kHz, its hall send -4 dB |

Then P0 and P3 were layered at three balances: equal, Keyzone -6 dB and Salamander -6 dB. **The equal layer was chosen by ear.**

Two other pianos on the machine were not tried. RomPlay 2's patch cannot be chosen without its GUI (program changes do nothing), and Sound Magic's Neo Piano does not load in DawDreamer.

How it is done:

- Each piano part has a second job, `<part>+kz` (`build.PIANO_LAYER`): all the part's notes through Keyzone, with no CC7 or CC11 in its MIDI.
- Keyzone clamps at 0 dBFS at its default level, so `dtm/plugin.py` renders it with CC7 100 (-6.8 dB) and undoes the gain.
- `mix.layered()` moves Keyzone so that its strikes land with Salamander's. Keyzone was 0.6, 3.5 and 1.3 ms later in the right hand, left hand and second part.
- It then sets Keyzone to the Salamander part's loudness, adds the two, and sets the sum to that loudness again.
- The per-key brightness fix stays on Salamander alone.

The piano stems are within 0.3 dB of v5's. The master is -14.0 LUFS up to the fade, with a true peak of -2.2 dBTP.
