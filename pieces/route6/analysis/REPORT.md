# Route 6 (6番道路) from Pokémon Black/White: analysis of the reference audio

Nothing was judged by listening. All judgements come from spectrograms (inspected by eye), onsets, band energy, chroma, a semitone-resolution CQT, and harmonic/percussive source separation (HPSS). All numbers are in `analysis/cache/*.json`, figures are in `analysis/fig/`, and scripts are in `scripts/analysis/` (listed in the last section).

**Bar-number convention**: "original bar n" = bar n of the piano MIDI (n1133) = z4kky (Studio One) **bars n+3, n+22, n+41, n+60** (spring, autumn, winter, summer). z4kky bar b → original bar = (b−4) mod 19 + 1.

---

## 0. Key points

1. **The original's effective tempo is 125.96 BPM** (the nominal 126, slowed slightly by the DS sound driver; theoretical value 125.97). The loop is **36.201 s = exactly 19 bars**, and it returns to the start of bar 1.
2. **The Spring/Summer and Autumn/Winter versions have almost the same notes and instruments.** Compared in cells of one semitone × one eighth note, the mean difference is 1.3 dB, hardly more than the difference between the first and second passes of the same file (1.1 dB). Only about 20 small notes clearly differ (§3).
3. **z4kky's four seasons do not correspond to the original's two versions.** All four seasons share the same framework. The differences are z4kky's own instrument swaps (concentrated in bars 1–4; winter adds glockenspiel, and so on).
4. **In the original's low end, a pitched drum (timpani-like) sounds at about 62 Hz (near B1).** Its partials are at about 98 Hz and about 110 Hz, and automatic bass extraction mistakes them for G2/A2. The bass proper lies mainly in octaves 2–3 (A♭2–F3). Only in bars 13–14 is the bass a sustained line descending by semitones (A2→A♭2→G2→F♯2 | F2→G2).
5. On the transcription `union.load(90)`:
   - **The 508 notes on D3 (MIDI 50) are percussion keys** (97% are sixteenth notes, with no pitched energy). **C♯3 and E♭3 (the GM crash and ride keys), as well as E3 and G3, also contain many percussion notes** (§5.2).
   - **There is not a single D2.** The audio has a clear D2 on beats 2–3 of bar 14 (in all four seasons). Other low octaves are missing too (§5.3).
   - **Faintly drawn notes (faint) tend to be read one semitone low**: for 16–20% of them the audio peak is one semitone higher (1–3% for bright notes). About 40% of these are "shadows" that appear directly below a bright note at the same moment (§5.4).
   - The four seasons of z4kky's audio are nearly identical in bars 5–14, yet the transcriptions agree between seasons with a Jaccard index of only 0.71–0.74. **A cross-season majority vote can reduce reading errors** (§5.6).
6. **Errors in the piano MIDI (n1133)**: bar 8 is **G-flat minor (A♮)** in both the original and z4kky. The piano MIDI has B♭ (G-flat major). The bass at the start of bar 12 is F in the original and the transcription, but D in the piano MIDI (§2).

---

## 1. Tempo, bar grid and loop (`a01_grid.py` → `cache/grid.json`)

### Original (game audio; all three files are about 82 s: two passes, fading out at the start of the third)

| | Spring/Summer `[C6tjVKSK0yk]` | Autumn/Winter `[wJ2VC0EV8TU]` | Spring (separate upload) `[6SWERarv0zE]` |
|---|---|---|---|
| First note | 0.569 s | 0.551 s | 0.550 s |
| Start of bar 1 (pass 1) | **0.854 s** | 0.828 s | 0.829 s |
| Bar 1 of pass 2 | 37.055 s | 37.029 s | 37.030 s |
| Bar 1 of pass 3 | 73.256 s | 73.230 s | 73.231 s |
| Offset relative to Spring/Summer | — | −0.0246 s (waveform correlation 0.921) | −0.0251 s (waveform correlation **0.994** = same recording) |

- Beat 0.47633 s, bar 1.90532 s. Onset deviation from the beat grid: median 1 ms, interquartile range 8–11 ms.
- The piece opens with a pickup of two sixteenths, E♭–D♭ (piano MIDI beats −0.5, −0.25). At the pickup, E♭5 and D♭5 and their harmonics are strong (it may sound an octave above the piano MIDI's E♭4–D♭4). At the loop point (bar 19, beat 4) an E♭7 chord sounds (B♭4, E♭4, D♭5, bass E♭3). The pickup's E♭ and D♭ coincide with chord tones, so it could not be determined whether the pickup is repeated on each loop.
- The fade-out runs from about 74 s to 81.2 s (bars 1–4 of pass 3).

### z4kky's audio (`source/video/z4kky_audio.wav`)

- Exactly **126 BPM**. **Audio time = −3.734 s + beat × 60/126** (beat 0 = bar 1 in Studio One).
- Bar 3 = 0.076 s, bar 4 = 1.980 s, bar 23 = 38.171 s, bar 42 = 74.361 s, bar 61 = 110.552 s, bar 80 = 146.742 s. The first note is at 1.705 s (the pickup in the second half of beat 4 of bar 3).
- How this was checked: the position (searched in 2 ms steps) at which the onsets of all transcribed notes best match the audio onset strength. The chroma built from the transcription matches the audio chroma at 0.756 at this position, 0.72–0.73 at ±1/4 beat, and 0.56–0.59 at ±1 beat.
- Note: z4kky's attacks in the mid range (200–1000 Hz) are on average 36 ms ahead of the grid (probably the common DAW correction that moves slow-attack sounds earlier). This does not affect analysis at sixteenth-note resolution.

---

## 2. Form and harmony (original bar numbers) (`a04_form.py`, `a08_lines.py` → `cache/form.json`, `fig/form_selfsim.png`)

Chords were found by matching the audio chroma (Spring/Summer + Autumn/Winter, averaged over passes 1 and 2) against chord templates every half bar. The melody is the piano MIDI's melody, checked to agree with the audio (original and z4kky).

| Section | Bar | Harmony (per half bar) | Melody / features |
|---|---|---|---|
| Pickup | — | — | E♭–D♭ (sixteenths) |
| A | 1 | A♭ | C4–E♭4–A♭4–C5 arpeggio (quarters) |
| | 2 | D♭ \| C7/E (bass E♭→E) | B♭4–F4–A♭4–G4, pickup E♭–D♭ |
| | 3 | Fm \| A♭/C | Same melody as bar 1 (similarity 0.97) |
| | 4 | D♭maj7 (add9) | E♭5–F5–A♭4 |
| B | 5 | B♭m7 \| E♭7 (C also sounds) | F5–E♭5 F5–G5 |
| | 6 | Cm7 \| Fm7/E♭ | B♭5 B♭5 C6–A♭5–G5 |
| | 7 | D♭ | F5 (dotted half), E♭5 F5 |
| | 8 | **G♭m** (F♯, A, C♯; peaks at A3/A4, no B♭) | G♭5 (3 beats)–E♭5 |
| | 9 | D♭ | A♭5 (whole note) |
| | 10 | D♭ → G7 (beat 4) | Rising sixteenth-note run (D♭5…D♭6…B4–G4) |
| C1 (break) | 11 | C (maj7; B also sounds) | An eighth on beat 1, then **a rest on beat 2**, resuming in the second half of beat 2 |
| | 12 | F \| G (bass F3 → G; no D peak in the original) | Same break rhythm as bar 11. Long silent stretches |
| C2 | 13 | C/A → C/A♭ → C/G → D/F♯ (bass A2–A♭2–G2–F♯2) | C5–E5–G5–C6 |
| | 14 | F (Dm/F; bass F2) \| G | A5–F5–A5–G5. z4kky adds D2 here, so the bass runs F2→D2→G2→A♭2 |
| C3 | 15 | Am (C6) \| Am/E (G♯ also sounds) | E4 E4 A4 B4 |
| | 16 | Am7/G \| D/F♯ (bass G–F♯–D) | C5 A4 C5 E5 A5 |
| | 17 | F | A4 … F5 |
| | 18 | Cmaj7/G \| G (sus4) | E5 (3 beats)–D5 |
| T (turnaround) | 19 | A♭ \| E♭ (bass A♭–E♭–B♭–E♭) | C5 (2 beats)–E♭4–G4 → back to bar 1 |

- The key is A-flat major. Bars 11–18 move to C major and A minor, and bar 19 returns to A♭.
- Pairs of bars with high similarity: 7 and 9 (0.99), 2 and 5 (0.98), 6 and 19 (0.98), 1 and 3 (0.97).
- The piano MIDI's per-bar chroma match is 0.55–0.82. The lowest are bars 11 and 12 (the break bars, which have long rests). **The one certain error in the piano MIDI is the B♭ in bar 8 (it should be A♮).** The bass at the start of bar 12 is D in the piano MIDI, but F in the original and the transcription.

---

## 3. Spring/Summer vs Autumn/Winter, and z4kky's four seasons (`a02_spectro.py`, `a10_seasons.py`)

### The original's two versions

- Difference in the long-term average spectrum: the Autumn/Winter version is +1.2 dB below 200 Hz and −1.1 dB at 400–1600 Hz. Elsewhere the difference is within ±0.4 dB. The stereo width is also the same (side/mid −9.2 dB vs −8.9 dB).
- In cells of one semitone × one eighth note, out of about 12,000 valid cells **only 22** differ by 4 dB or more in the same direction in both passes:
  - Louder in Autumn/Winter: bar 1 beat 4 F♯2, bar 2 beat 2.5 G2, bar 4 beats 2–2.5 F2 and E2, bar 15 beat 3 E2 and F2 (low passing notes). Bar 9 beat 4.5 F6, bar 10 beat 2 G5/A♭5, bar 10 beat 4 C♯6/D6, bar 18 beat 2.5 A♭6.
  - Louder in Spring/Summer: bar 2 beat 2 D6, bar 8 beat 3 A5/B♭5, bar 17 beat 2 B5/C6, bar 18 beats 3–3.5 B♭5/B5, bar 19 beat 4.5 B♭5/B5.
  - In many places two adjacent semitones change together. These are probably differences in grace notes, trills or bell-type sounds.
- **Conclusion: there is almost no need for separate arrangements.** A single arrangement based on the Spring/Summer version is faithful to the original in all four seasons. If a difference is wanted, swapping the few ornaments above by season is enough.
- `[6SWERarv0zE]` is the same recording as `[C6tjVKSK0yk]` (waveform correlation 0.994, offset 25 ms).

### z4kky's four seasons (treated as in the brief: spring 4–22, autumn 23–41, winter 42–60, summer 61–79)

- **They do not correspond to the original's two versions**: at the 22 cells above, z4kky's four seasons have nearly the same level (they do not reproduce the Spring/Summer vs Autumn/Winter differences).
- The note framework is common to all four seasons. The per-bar match of the semitone CQT is 0.96–1.00 (mostly 0.99–1.00 in bars 5–19). Per-band energy, percussive share and stereo width are also nearly the same (`fig/seasons_bands.png`). Only winter is +1.5 dB at 5–11 kHz and +0.6–1.3 dB at 20–120 Hz.
- Waveform correlation (spring against each season, shifted by 19 bars): overall autumn 0.79, winter 0.85, summer 0.84. Per bar, **bars 1–4 are low, at 0.45–0.82** (instrument swaps), and bars 11–14 are 0.90–0.99 (almost identical playing).
- Track usage (from the interim data of the lane-separation session, `cache/lane_segments.json`; **provisional**, `fig/z4_tracks.png`):

| Original bars | All four seasons | Differences by season |
|---|---|---|
| 1–4 | clarinet, harp(2–4), harmo, brass sub, high ens, orch bass, upright bass, cymbal, timpani, snare | Spring: brass main, flute, str ens / Autumn: oboe sub cla / Winter: brass main, flute, **glocken** / Summer: brass main, str ens |
| 5–6 | brass main, harmo, brass sub, str main, trumpet, orch bass, upright bass, timpani, snare (cymbal) | Autumn: high ens, oboe sub cla / Summer: brass atk |
| 7–9 | clarinet, brass main, brass sub, str main, flute, trumpet(7–8), orch bass, upright bass, timpani, snare, filt piano(7–8) | Autumn: oboe sub cla, high ens / Winter: glocken / Summer: brass atk |
| 10 | brass main, brass sub, high ens, str main, orch bass, upright bass, cymbal, timpani, snare | Autumn: oboe sub cla / Winter: glocken |
| 11–12 | oboe, brass main, trumpet, orch bass, upright bass, snare (cymbal, timpani in 11) | None |
| 13–14 | brass main, harmo, str main, str main 2, orch bass, upright bass, filt piano (14: clarinet, high ens, trumpet, brass atk) | Winter: glocken |
| 15–18 | clarinet, brass main, wood ens, high ens, trumpet, brass atk, upright bass, timpani, snare | Autumn and summer: orch bass / Winter: glocken(17–18) |
| 19 | harp, str ens, trumpet, brass atk, orch bass, upright bass, cymbal, timpani | Spring, autumn and winter: clarinet / Summer: glocken |

---

## 4. Instruments and timbre of the original, bar by bar

Instrument names cannot be determined from the audio alone. Below are the features that could be measured and what they support. z4kky's track layout (the table in §3) matches the original's chroma at 0.86–0.93 per bar, and its distribution across registers fits the original well. It can serve as a working hypothesis for the instruments.

### Low drum (about 62 Hz, timpani-like) (read by eye from `fig/low_SSp1_*.png`)

The fundamental is about 62 Hz (between B1 and C2), with partials at about 98 Hz and about 110 Hz (ratio 1 : 1.6 : 1.8). Long-window spectrograms show the strokes about 0.1 s early. The strokes below were read with this corrected:

| Bar | Strokes |
|---|---|
| 1, 3 | Beat 1 |
| 2, 4 | Beats 1 and 4 (lead-in to the next bar) |
| 5, 6 | Beats 1 and 4 |
| 7–10 | Beats 1 and 3 (bar 10 also on beat 4) |
| 11, 12 | Beats 1 and 3 (together with the break rhythm) |
| 13 | Beat 1 only |
| 14 | None (the sustained bass descends) |
| 15, 16 | Beat 1 only |
| 17, 18 | Beats 1 and 3 |
| 19 | Beats 1, 3 and 4 |

Automatic detection (`a13_lowdrum.py`) was not used: its frequencies overlap the bass's C2 and C♯2, and its results did not agree between passes.

### Bass

- Bars 1–12 and 15–19: the notes are fairly short and decay (a pizzicato or plucked character). The main register is A♭2–F3 (the piano MIDI's low octave, A♭1 and D♭2, barely sounds).
- Bars 13–14: sustained notes A2–A♭2–G2–F♯2 | F2–G2. The lines continue clearly in the spectrogram.
- z4kky doubles the bass an octave lower (A♭1, C2 and D♭2 are strong). Its low end is heavier than the original's.

### Percussive noise (`a11_perc.py` → `fig/perc_grid_SS.png`, `fig/high_SS_*.png`)

Onsets in the HPSS percussive component, in the 2.5–7 kHz band (snare band) and the 7–11 kHz band (cymbal band), counted on a sixteenth-note grid:

- Bars 1–5: a light cymbal-band sound on beat 3 (every bar; on beat 1 in bar 6). Snare band on beats 1 and 3 of bar 2, beat 3 of bars 3–4, and beat 1 of bars 5–6.
- **Bar 10**: bright hits every eighth note during the run (C.C. | C.C. | C.C. | C...). **From beat 4 to the start of bar 11, about 1 s of noise extending up to 10 kHz** (a cymbal crescendo, or a crash leading into the break).
- **Bars 11–12 (break)**: full-ensemble hits on beat 1, the second half of beat 2 (beats 2.5 and 2.75), and beat 3. Beat 2 is silent; in bar 12 only high bell partials (8.8 kHz, 10.2 kHz) remain there.
- **Bars 15–18**: a steady eighth-note pattern in the snare and cymbal bands (S.S. | S.S. …). On beat 1 of bar 15 a cymbal-like noise lasts about 0.5 s.
- Bar 19: a hit on beat 1, and a cymbal-type sound on beat 3.
- Bars 13–14 have almost no percussive noise.
- z4kky (spring) also has percussion in the same places (bars 11–12, and the eighth-note pattern in bars 15–18), and its placement matches the original well.

### Melody timbre (`a15_timbre.py` → `cache/timbre.json`)

Values measured on the sustained melody notes of bars 5–9 (F5, G5, B♭5, G♭5, A♭5). They overlap the accompaniment, so treat them as approximate:

- Harmonics 2–4 lie within −8 to +5 dB of the fundamental, and the level falls from the 5th harmonic on (−16 to −30 dB at harmonics 7–10). **A bright sound rich in harmonics**, not a flute or a near-sinusoidal bell. Close to brass (trumpet, horn), oboe, or the harmonica/accordion family.
- Vibrato is small (standard deviation 5–10 cents, 3–5 Hz). Level fluctuation is 2.5–6 dB (possibly beating between two instruments at the same pitch).
- E♭5 in bar 4 and E5 in bar 18 have a 2nd harmonic stronger than the fundamental (+4 to +10 dB). This may be an octave-up doubling (glockenspiel or similar) or a switch to another instrument.
- The same notes in z4kky (spring) show the same tendency (harmonics 2–4 at −1 to −10 dB). z4kky layers brass main, trumpet, str main, harmo, flute and clarinet here, so its timbre points in the right direction.

### High bell (glockenspiel type)

- In bars 10–12 there are thin pitched lines at 8.8–10.2 kHz (they remain during the rests in bars 11–12). This is evidence that a bell-type instrument is playing.
- The notes found only in the Autumn/Winter version, such as F6 on beat 4.5 of bar 9 and C♯6/D6 on beat 4 of bar 10, are also in this register.
- z4kky uses glocken only in winter (and in bar 19 of summer).

---

## 5. Checking the transcription `union.load(90)` (`a06_check.py`, `a07_check2.py`, `a09_pitchbias.py`, `a17_bass_octave.py`)

### 5.1 Per-bar chroma match (`fig/check_chroma_per_bar.png`, `cache/check.json`)

| | Mean |
|---|---|
| Transcription vs z4kky audio (per sixteenth) | 0.753 |
| Transcription vs original audio | 0.726 |
| z4kky audio vs original audio | 0.900 |
| Control: transcription vs z4kky audio of a different bar | 0.423 |

- Every bar is well above the control: **no bar is misaligned or wholly wrong**.
- Lower values are in original bars 11–12 (0.62–0.73; long rests and moments of percussion only) and 16–18 (0.68–0.69; because of the eighth-note percussion pattern and the percussion keys mixed into the transcription).
- In original bars 13 and 16, "transcription vs original" (0.81, 0.78) is higher than "transcription vs z4kky" (0.71, 0.68). This is because z4kky's audio contains low notes that the transcription lacks (5.3 below).

### 5.2 Percussion keys mixed into the transcription

| Note | Count | Sixteenth-note share | On-beat share | Share with a pitch peak in the audio | Verdict |
|---|---|---|---|---|---|
| **D3 (50)** | 508 | 0.97 | 0.32 | 0.13 | **Percussion (snare-type pattern)** |
| **C♯3 (49)** | 119 | 0.24 | 0.85 | 0.17 | **Mostly percussion** (the GM crash key; frequent at the start of bars) |
| E♭3 (51) | 166 | 0.59 | 0.54 | 0.25 | Much percussion mixed in (the GM ride key) |
| G3 (55) | 67 | 0.51 | 0.51 | 0.21 | Percussion possibly mixed in |
| E3 (52) | 49 | 0.33 | 0.51 | 0.29 | Percussion possibly mixed in |
| Reference: C3 / F3 | 59 / 65 | — | — | 0.54 / 0.63 | Ordinary notes |

- The D3 pattern stops in original bars 13 and 19 (z4kky 16, 22, 35, 41, …) and has only two notes in bar 14. This is the shape of a percussion part.
- **When building pitched parts, remove the notes of the percussion tracks (cymbal, cymbal low, snare, timpani).** Once the lane-separation result (`midi/video_tracks.mid`) exists, they can be removed track by track.

### 5.3 Missing low notes

- **The transcription has no D2 at all** (although it has 57 C♯2 and 26 E♭2). Something may be wrong with how the D2 row is read.
- Strong notes that are in z4kky's audio in all four seasons but not in the transcription (at least 8 dB louder than the adjacent semitones, and not explained as a harmonic of any note):

| Original bar, beat | Audio | Nearest note in the transcription |
|---|---|---|
| Bar 14, beats 2–2.5 | **D2** (−13.5 dB), D4 | D3 (0.75 beats) |
| Bar 14, beat 4 | **A♭2** (−11.3 dB) | A♭3 |
| Bar 18, beats 2, 2.5, 4, 4.5 | **D3** (−12.5 dB; overlaps the D3 removed as percussion) | — |
| Bar 19, beats 3.5–4.5 | **B♭1** (−10 dB) | B♭2 |
| Bar 3, beat 3.5 | F2 | — |
| Bar 16, beat 1.5 | E2 | — |

  The octave below a transcribed note is sounding. So either the lower octave (a double-bass doubling) was missed in reading, or that track is set to sound an octave below its written pitch. However, many low notes do sound as written, so the whole track cannot be said to be shifted by an octave (`cache/bass_octave.json`).
- In bar 18, the percussion key D3 and a pitched D3 (the fifth of G7) fall on the same key. Remove only the D3s on the percussion track.

### 5.4 Semitone offset of faintly drawn notes (faint) (`cache/pitchbias.json`)

For the first eighth note of each note, the position of the strongest peak within ±2 semitones of the written pitch p was counted (D3 excluded):

| | Count | Exactly p | p−1 | **p+1** | ±2 | No peak |
|---|---|---|---|---|---|---|
| Bright notes, C3–C5 | 2043 | 54% | 1.4% | 3.2% | 15% | 26% |
| **Faint, C3–C5** | 343 | 42% | 6.1% | **19.5%** | 15% | 18% |
| Bright notes, C5 and above | 340 | 76% | 0% | 1.5% | 15% | 7% |
| **Faint, C5 and above** | 88 | 50% | 4.5% | **15.9%** | 24% | 6% |

- **Faint notes are often read one semitone lower than they really are.**
- Of the 84 faint notes whose audio peak was one semitone higher, **32 have a bright note one semitone higher at the same moment** ("shadows" directly below a bright note; they can be deleted). 36 fall while a bright note one semitone higher is already sounding. 14 are isolated.
- Isolated examples (one semitone higher looks correct): z4kky bar 4 beats 2.5 and 2.75 D4, bar 5 beat 2.25 E4 and beat 3.5 D4, bar 6 beat 3.25 D4, bar 7 beats 1.25–1.75 D4, bar 10 beats 1.5, 1.75 and 2.25 G4 (→ A♭4), bar 11 beat 4.5 F4 (→ F♯4), bar 16 beats 4.25 and 4.5 B5 (→ C6). All of them stand out against A-flat major or G-flat minor, and one semitone higher they fit the chord.
- Bars with many faint semitone offsets: z4kky 10, 31, 39, 41, 52, 68, 79.
- **Proposal**: discard faint notes that have a bright note ±1 semitone away at the same start time. Move isolated faint notes up a semitone if the audio peak is one semitone higher (`best_off` in `a09_pitchbias.py` can decide this).

### 5.5 Notes that disagree at the same place in all four seasons (probably not reading errors)

| Original bar, beat | Transcription | Audio peak | Interpretation |
|---|---|---|---|
| Bar 2, beat 4.5 | E♭4 | E4 | The pickup E♭ (a passing note) over the sustained E of C7/E |
| Bar 3, beat 1 | F4 | E4 | The E from the previous bar is still sounding |
| Bar 6, beat 1 | C4 | C♯4 | Hidden by the accompaniment's D♭ |
| Bar 14, beat 4.75 | A♭4 | G4 | A passing note within the G chord |
| Bar 19, beat 4 | E3 | E♭3 | A passing note within E♭7 (or E♭3 is correct) |

Only the E3 on beat 4 of bar 19 is also harmonically unnatural (it is an E♭7 bar), so it is likely to be E♭3.

### 5.6 Cross-season majority vote

- The transcription's agreement between seasons (Jaccard, against spring) averages autumn 0.71, winter 0.74, summer 0.73. Bars 1–4 and 19 are at 0.40–0.67; bars 11–12 and 16–17 are at 0.86–1.00.
- z4kky's audio, on the other hand, is **almost the same in all four seasons in bars 5–14** (semitone CQT match 0.99–1.00, waveform correlation 0.72–0.99). Most notes that differ between seasons in this range are probably reading fluctuations.
- **Proposal**: for original bars 5–14 (z4kky 8–17, 27–36, 46–55, 65–74), match the four seasons' readings by (beat, pitch) and keep the notes present in three or more. Keep only glocken (winter), brass atk (summer), and oboe sub cla and high ens (autumn) as season-specific. Bars 1–4 and 15–19 have different instrumentation in each season, so compare them track by track.
- The list of notes that occur in only one season is in the output of `a10_seasons.py` (e.g. in original bar 13, 11 notes including C3, E3 and G3 appear only in winter).

---

## 6. Files

Run: `_env_analysis.nosync/bin/python scripts/analysis/<script>.py` (from this piece's folder) (librosa 1.0.1, numba 0.62.1, Python 3.13, x86_64). Files belonging to other sessions are only read (`union.py`, `voices.py`, `cache/lane_segments.json`).

| Script | Content | Output |
|---|---|---|
| `common.py` | Loading, notes → chroma | — |
| `a01_grid.py` | Tempo, loop, position of bar 1, z4kky time mapping | `cache/grid.json` |
| `a02_spectro.py` | CQT of the original (Spring/Summer, Autumn/Winter, difference), percussive component | `fig/spec_orig_bars*.png`, `fig/perc_orig_pass1.png` |
| `a03_zoom.py` | Zoomed CQT of any bar (notes can be overlaid) | `fig/zoom_*.png` |
| `a04_form.py` | Chords per half bar, bar similarity, match with the piano MIDI | `cache/form.json`, `fig/form_selfsim.png` |
| `a05_lowzoom.py` | Zoom on 30–700 Hz (drum and bass) | `fig/low_*.png` |
| `a06_check.py` | Chroma of transcription vs audio (per bar), semitone CQT grid | `cache/check.json`, `cache/z4_semi16.npy`, `cache/orig_semi16.npy` |
| `a07_check2.py` | Percussion keys, semitone-offset candidates, bass mismatches, unexplained notes | `cache/check2.json` |
| `a08_lines.py` | Automatic extraction of the original's bass and top voice (reference only; disturbed by the drum's partials) | `cache/lines_s1.json` |
| `a09_pitchbias.py` | Statistics of pitch offsets for bright and faint notes | `cache/pitchbias.json` |
| `a10_seasons.py` | Comparison of z4kky's four seasons (notes and audio) | `cache/seasons.json`, `fig/seasons_bands.png` |
| `a11_perc.py` | Percussion on a sixteenth-note grid | `cache/perc_*.json`, `fig/perc_grid_*.png` |
| `a12_highzoom.py` | Zoom on 0–11 kHz (shapes of percussion and bells) | `fig/high_*.png` |
| `a13_lowdrum.py` | Automatic detection of the low drum (not used, §4) | `cache/lowdrum_SS.json` |
| `a14_z4tracks.py` | Active ranges of z4kky's tracks (from interim data) | `cache/z4_tracks.json`, `fig/z4_tracks.png` |
| `a15_timbre.py` | Melody harmonics and vibrato | `cache/timbre.json` |
| `a16_checkfig.py` | Figure for 5.1 | `fig/check_chroma_per_bar.png` |
| `a17_bass_octave.py` | Whether low notes sound as written or an octave lower | `cache/bass_octave.json` |

### Not yet verified

- The instrument names for the original's middle and upper voices (oboe or harmonica, and so on) are only estimates from harmonic measurements and z4kky's layout.
- The low-drum strokes were read by eye from the figures (pass 1). Pass 2 looks the same, but has not been checked stroke by stroke.
- The z4kky track table comes from interim data of the lane-separation session. Once `midi/video_tracks.mid` exists, rebuild it by pointing `a14_z4tracks.py` at that file.
