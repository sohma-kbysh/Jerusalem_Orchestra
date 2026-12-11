# Route 6 (Summer): transcribing the full score — report

The transcription itself (`summer_score.py`, `mismatches.txt`) and the MIDI are kept out of the published repository, because the music is copyrighted.

Source score: the score images supplied for this project, `source/user_score/score_page1-4.png` (MuseScore, ♩=126, A♭ major; a pickup plus 19 bars, with a repeat sign at the end).
No MusicXML or MIDI was supplied, so the notes were read from the images.

## Outputs

| File | Contents |
|---|---|
| `scripts/score/summer_score.py` | The notes of all 14 parts, written as text (entered at written pitch, output at concert pitch). Checks the length of every bar. |
| `scripts/score/build_midi.py` | Builds `midi/summer_score.mid` from the data above |
| `scripts/score/compare_union.py` | Compares against z4kky's union (it only imports `scripts/video/union.py` and does not edit it). Notes that do not match are written to `mismatches.txt`. |
| `midi/summer_score.mid` | One track per part, concert pitch, ♩=126, 4/4, with GM program numbers |

## How the MIDI is built

- **Format**: Format 1, TPQ 480.
- **Lead-in bar**: Bar 1 of the MIDI is a lead-in bar, with the pickup in its last eighth. Bar n of the score is bar n+1 of the MIDI and bar n+60 in Studio One. In other words, placing the start of the MIDI at bar 60 in Studio One lines everything up (Studio One beat = MIDI beat + 236).
- **Conductor track**: holds the tempo, time signature, key signature (A♭, changing to C at bar 11) and markers.
- **Tracks, programs, channels**:

  | Part | Program | Channel |
  |---|---|---|
  | Hn1, Hn2 | 60 | 1, 2 |
  | Tpt1, Tpt2 | 56 | 3, 4 |
  | Tuba | 58 | 5 |
  | Harp | 46 | 6 |
  | Vn I, II, III | 40 | 7, 8, 9 |
  | Percussion | — | 10 (GM: Crash 49 / Snare 38 / BD 36) |
  | Vla | 41 | 11 |
  | Vc | 42 | 12 |

- **Transposition**: Horn (in F) is moved by −7 semitones and Trumpet (in B♭) by −2 to give concert pitch.
- **Note lengths**:
  - Staccato notes sound for half their written value.
  - The snare tremolo (three strokes) is written out as 32nd notes.
  - A single percussion hit lasts a 16th at most.
  - Tied notes are joined into one note.
- **Dynamics**: pp 40 / p 52 / mp 64 / mf 80 / f 96 / ff 110.
- **Note count**: 997 notes (1079 note-ons with the snare rolls written out), 38.1 seconds in all.

## Comparison with the union

- **Alignment**: The offset that gives the most matches is +236 beats. Bar 1 of the score corresponds to bar 61 in Studio One.
- **Method**: Notes are matched by pitch and onset. Each column of the table is cumulative: the matches in the column to its left, plus the notes rescued by the condition below.

  | Column | Counted as a match when |
  |---|---|
  | Exact | same pitch, same onset |
  | +oct | an octave difference also counts as a match |
  | +16th | being off by one 16th note also counts as a match |
  | +held | the same pitch is already sounding in the union (because the union merges repeated notes and ties into one note) |

| Part | Notes | Exact | +oct | +16th | +held |
|---|---:|---:|---:|---:|---:|
| Horn 1 | 62 | 73% | 82% | 87% | 89% |
| Horn 2 | 52 | 63% | 85% | 88% | 92% |
| Trumpet 1 | 76 | 88% | 91% | 93% | 96% |
| Trumpet 2 | 76 | 79% | 88% | 93% | 93% |
| Tuba | 67 | 67% | 91% | 93% | 93% |
| Harp | 80 | 29% | 59% | 71% | 88% |
| Violin I | 40 | 82% | 92% | 95% | 95% |
| Violin II | 59 | 64% | 78% | 85% | 88% |
| Violin III | 99 | 62% | 70% | 81% | 93% |
| Viola | 96 | 62% | 74% | 83% | 88% |
| Cello | 71 | 51% | 85% | 87% | 87% |
| **All pitched parts** | **778** | **64%** | **80%** | **86%** | **91%** |

**Percussion**: The union has no GM percussion lanes. The hits of each part were checked against every pitch in the union to find the lane that fits best.

| Part | Best-matching lane | Match rate |
|---|---|---:|
| Crash | D♭3 (49) | 88% |
| Snare | D3 (50) | 71% |
| BD | D3 (50) / D♭3 (49) | 65% / 54% |

The union does not keep Snare and BD in separate lanes (percussion is mixed together across D♭3–E♭3).

### Misreadings (corrected)

- **Hn1 bar 10, the last two 16ths**: The second accidental had been read as a flat, but on enlarging it turned out to be a natural. The correct reading is written B♮4–A♮4, concert E4–D4. This makes a line that descends to the C4 in bar 11.
- **Tpt1 bar 18**: The half note and the tied eighth had been read as E5 in the fourth space, but they are actually F5 on the fifth line (the written key signature is D major, so F♯5, concert E5). The correct reading is `F#5/2~ F#5/8 r/8 E5/4`. Found by the main session when comparing against the original recording.

For the other mismatches, the bars in question were re-read on enlarged images, and every one was confirmed to be as written in the score.

| Part re-read | Bars |
|---|---|
| Hn | 1, 4, 8, 9, 10, 15 |
| Tpt | pickup, 1, 2, 4, 5, 7, 8, 16 |
| Tuba | 1, 2, 8 |
| Vn | 7, 10, 14 |
| Vn3, Vla, Vc | 11, 12, 19 |
| Vla | 14 |
| Vc | 1, 4, 8 |

### Comparison with the original recording (`scripts/check/score_vs_orig.py`, written by the main session)

For each beat, the pitch classes in the score were correlated with the chroma of the original recording (Spring and Summer, 2 loops).

- The mean rose from 0.872 to 0.877. Correcting Tpt1 in bar 18 cleared the flags on beats 1 and 2 of bar 18.
- Beats still below 0.8: 2.2, 5.2, 7.4, 11.4, 15.4, 16.1, 17.3, 18.3, 19.1, 19.3, 19.4.
- Every part in those bars was re-read on enlarged images, and all of them were as written in the score. These were judged to be differences in harmony from the original, or differences in how much weight passing notes carry.

| Beat | Score | Original |
|---|---|---|
| 7.4 | D♭ chord over an A♭ pedal (Tuba A♭1, Vc A♭3 whole notes) | Closer to E♭7 |
| 17.3 | F triad | Fmaj7, with E added |
| 18.3 | G B D E (Vla D4, Vn3 B4) | Cmaj7/G, which includes C |

### Differences between the score and z4kky (the score taken as correct)

All pitches are concert pitch. Each of z4kky's seasons is its own arrangement (according to `route6-analysis.md`, "the same skeleton, with the instrument assignments done independently"), so it is natural for the inner voices and bass to differ.

| Place | Score | z4kky (union) |
|---|---|---|
| Tpt1 bar 7, beat 4.75 | C♭5 (written D♭5) | C5 |
| Tpt1 bar 8, beat 4 | A♭4 | A4 |
| Tpt2 bar 4, beat 3 | F4 (half note) | D♭4 / A♭4 |
| Tpt2 bar 5, beat 4.75 | C5 | B♭4 |
| Tpt2 bar 16, beat 4.75 | G4 (written A4) | G♭4 |
| Tpt2 pickup and bar 2, beat 4.5 | C4–B♭3 | None (only the Tpt1 line) |
| Hn1 bar 4, beats 1 and 3; bar 5, beat 4 | G4, F4 | A lower voice (E♭4, D♭4, etc.) |
| Hn1 bar 10, beat 4.5 | E4 | C4 |
| Hn1/Hn2 16th-note exchanges (Hn1 bars 8, 9, 15; Hn2 bars 1, 2, 7, 16) | Present | The lower voice is missing |
| Tuba bar 1, beat 2.75 | B♭1 | A♭1 |
| Tuba bar 2, beat 2.5 | C2 | D♭2 still held |
| Tuba bar 8, beat 4 | G♭2 | D♭2 |
| Tuba bar 10 | D♭3 A♭2 D♭3 G1 | D♭2 (beats 1 and 3) and G1 |
| Tuba bar 16 | Quarter notes G2 E2 F♯2 D2 | The same dotted-quarter-plus-eighth rhythm as the Vc |
| Vn2 bar 7, beat 4.5 | G♮4 | G♭4 |
| Vn2 bar 14, beat 3.75 | C♯4 | D4 (B3–C4–D4) |
| Vn1/Vn2 bar 10, beat 4 | G5 D5 B4 G4 / D5 G4 D4 B3 | A different figure: G5, then B4, C5, B4 |
| Vn1/Vn2 bar 12, beat 4.5 | Pickup (E5 D5 / C5 B4) | None |
| Vla/Vc bars 11–12 | Repeated eighths and 16ths (Vc: G3 G3 – G3 B3 C4 G3 C4, etc.) | Sustained C3/E3/C4 |
| Vla bar 14, beat 2.75 | A♯3 (chromatic passing note) | None (the Vn3 F♯4 is there) |
| Vn3/Vla, second half of bar 19 | Rising chromatic 16ths | Only partly. This is the seam with the next season, where the union overlaps with other notes |
| Vc bar 1, beat 4; bar 4, beat 1; bar 8, beat 4 | E♭3, A♭3, A3 | None |

### Breakdown of the mismatches (778 notes)

| Kind | Notes | Cause |
|---|---:|---|
| Octave difference | 122 | The union doubles at different octaves (the concert octaves of Tuba, Vc, Hn2, Harp) |
| Off by a 16th | 49 | The figures do not start at the same point |
| Held | 36 | The union merges repeated notes and ties into one note (the repeated-note figures in Vn3 and Vla) |
| Still unmatched | 71 | 10 of these are the Harp's 32nd-note arpeggios, which do not fit the union's 16th grid. The other 61 are the notes in the "Differences" table above, plus inner voices that are covered by other voices and do not show up in the union |

## Remaining uncertainties

- The pickup overlaps the last bar of the previous season (Spring), so the comparison with the union is unreliable there (e.g. the second note of the Tpt1 pickup).
- The snare tremolo is written out as 32nds. To use BBC SO's roll articulation instead, replace the notes that carry the `tremolo` flag.
- Dynamics use only the markings present in the score. Hairpins such as crescendos are not reflected in the velocities.
