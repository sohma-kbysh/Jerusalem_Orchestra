# Jerusalem (And did those feet in ancient time) — Production Notes

A record of making C. H. H. Parry's **orchestral version by Parry himself (1918, Curwen edition full score)** without any GUI DAW,
using Python + sfizz + Pedalboard + DawDreamer + FFmpeg. All numbers are measured values
(the raw data is in the JSON files and figures in `analysis/` and in `docs/settings_final.json`).

> **Revised 2026-11-27**: the current `Jerusalem_master.*`, `stems/` and `alt/` use a "hybrid" setup (`JERUSALEM_SOURCES=hybrid`): the five string parts and the brass are played by **Spitfire BBC SO Discover**,
> and the woodwinds, timpani and choir by VPO3. The background and numbers are in section 12.
> Sections 1–11 record the first, all-VPO3 version, which can be reproduced with `JERUSALEM_SOURCES=vpo`
> (reproduction mix on this Mac: `renders/Jerusalem_mix_vpo_repro.wav`).

> **Paths** (2026-12-07): the repository now holds several pieces. Paths in these notes are relative to this piece's folder, `pieces/jerusalem/`.
> The shared engines `dtm/` (`bbc.py`, `sso.py`, `organ.py`, `hall.py`, `onsets.py`), `libraries/`, `research/`, `docs/library_survey.md`,
> `requirements.lock.txt`, `_env.nosync/` and `_tools.nosync/` are at the repository root.

---

## 1. Deliverables

| File | Contents |
|---|---|
| `Jerusalem_master.wav` | Master, 24-bit PCM / 44.1 kHz, 2:21.7, **orchestra only** |
| `Jerusalem_master.mp3` | Same, MP3 320 kbps CBR (LAME), with ID3 tags |
| `stems/01..13_*.wav` | 13 stems by instrument group (24-bit; dry plus each group's own reverb component, before the master bus, with the same loudness trim as the master). The correlation between the sum of all stems and the master is 0.966, and the level difference is 0.9 dB (the difference is the master-bus EQ and compressor) |
| `stems/14_Choir_optional.wav` | Optional stem in which the vocal part (unison) is played by a wordless choir ("Ah") |
| `alt/Jerusalem_with_choir_master.wav/.mp3` | Alternative version with the vocal part added as a choir |
| `midi/Jerusalem_score_concert.mid` | Score MIDI transcribed from the full score (concert pitch, GM sounds, with tempo map) |
| `midi/Jerusalem_performance.mid` | Performance MIDI actually rendered (humanized, with CC1 dynamics) |
| `transcription/page_2..9.txt` | Text transcription of all 41 bars and 16 systems of the full score (pitches as written, dynamics, articulation) |
| `scripts/` | The complete set of reproducible production scripts (`run_all.sh` runs the whole process) |
| `analysis/` | Music analysis (`score_analysis.md`) and acoustic analysis (JSON / PNG) |
| `renders/Jerusalem_GM_baseline.wav/.mp3` | For comparison: the same score simply turned into General MIDI (FluidSynth + GeneralUser GS) |
| `docs/settings_final.json` | All settings for sample libraries, presets, performance and effects |

## 2. Input: Creating the Orchestral MIDI

* Because **no orchestral MIDI of Jerusalem was publicly available** (IMSLP, CPDL, mfiles and so on have only piano or choral versions),
  the **orchestral full score by Parry himself** on IMSLP (#153807, public domain, 9 pages) was imaged at 300 dpi and every part was transcribed.
* Instrumentation: Fl 2, Ob 2, Cl 2 (in A), Fg 2, Hn 4 (in F), Tp 2 (in F), Tenor Tb 2, Bass Tb, Timp, vocal part (unison), five string parts.
* The pages were transcribed in parallel by 8 agents, one per page. The format is defined in `score_text.py`, and the number of beats in each bar (3 beats in 3/4) has been verified.
* Quality checks
  * Pitches were recorded as written, and transposing instruments were converted to concert pitch in `build_midi.py`: Cl in A −3, Hn in F −7, Tp in F +5, Cb −12 (semitones).
  * An automatic beat-by-beat harmony analysis (`analysis/score_analysis.md`) matched verse 1 (bars 6–19) and verse 2 (bars 25–38) as having the same harmonic progression.
  * Semitone clashes between long sustained notes were checked, and all 3 detected places turned out to be legitimate harmony, such as Parry's characteristic Gmaj7 (IV7).
  * **One editorial correction**: the third eighth note of Hn 1 in bar 37 is printed as C5 (concert F♮), but was made C#5 (concert F#).
    It is a place where Cl 2 and Vn 2 double the descending scale A–G–F#–E in unison, and the missing ♯ was judged to be an engraving omission (noted in the file).
  * Slurred notes of the same pitch across a page break were treated as ties (because each page was transcribed separately).
* 41 bars in all (only 6 bars on the last page), D major, 3/4, "Slow but with animation".

## 3. Music Analysis (summary; details in `analysis/score_analysis.md`)

| Section | Bars | Contents |
|---|---|---|
| Introduction (orchestra) | 1–3 | f → ff. Fl and Vn I play the famous introductory tune A.–A–G–F# / B.–B–C#–E / E–D–C#–B–A–G |
| Verse 1 "And did those feet" | 4–19 | mf → p → (cresc.) → f. Bar 18 poco rit. |
| Interlude (orchestra) | 20–21 | Tempo I, f to ff |
| Verse 2 "Bring me my bow" | 22–40 | mf → f → ff. Bar 35 Allargando, bar 38 Ritenuto, bar 39 Tempo I, bar 40 Ritenuto |
| Close | 41 | ff, fermata (D major triad) |

* Harmony: centred on I, IV, vi, ii and V. IVmaj7 (bass G under the melodic F#), the modal colour of Em and Am (v), D7 (C♮) → G, and so on.
* Melody (vocal part): range B3 to E5, 133 notes. Stepwise motion (seconds) is the most frequent at 62 times, and thirds occur 31 times.
* Roles of the parts: Vn I doubles 77% of the melody, Ob 65% and Cl 61%. Only **1.2%** of the melody is not doubled by any instrument
  → because **the melody stands on the orchestra alone**, the master is orchestra only, and the choir is made a separate version.
* The bass is Cb (lowest note E1), Vc, Bass Tb and Fg 2. The inner voices are Va, Hn, Cl 2 and Vn II. Timp is a pedal on D (the tonic) and the rolls at the climax.

## 4. Survey and Selection of Sample Libraries

| Candidate | Decision |
|---|---|
| Spitfire BBC SO Discover (free, installed) | The plugin is there, but **the sample content itself is not installed**. Re-downloading it requires logging in to the Spitfire App through its GUI, and loading instruments would also go through the plugin GUI → rejected for automation and reproducibility |
| Spitfire LABS (installed) | Samples not installed. It also does not cover the whole orchestra |
| **Virtual Playing Orchestra 3** (Paul Battersby, free, SFZ) | **Adopted**. It has section and solo strings, woodwinds, brass, Timp and choir. It is a selection of the best of the SSO, VSCO2-CE, Univ. of Iowa, No Budget Orchestra and Mattias Westlund libraries. It has dynamics by CC1, and sustain / accent / staccato switched by velocity. wav 3.2 (603 MB) + SFZ scripts 3.3 |
| GeneralUser GS 2.0.3 | Used only for the GM baseline rendering for comparison |

License: VPO3 follows the license of each library it contains (CC0, CC BY-SA, CC Sampling+, and unrestricted for Iowa) (`libraries/VPO3/.../Documentation/license.htm`).

## 5. Production Environment

* Homebrew: ffmpeg 9.1, fluidsynth 2.6.3, cmake 4.5.1
* **sfizz** (f5c6e29, 2025-03-17) was built from source and `sfizz_render` is used.
  By default it **writes 16-bit**, so quantization noise accumulates across the many stems at low volume.
  Therefore a **patch to write 32-bit float WAV** was applied (`_tools.nosync/sfizz_render_float32.patch`).
* Python 3.13 venv: dawdreamer 0.9.0, pedalboard 0.9.26, mido 1.3.3, pretty_midi, numpy, scipy, soundfile, pyloudnorm 0.2.0, matplotlib
  (`requirements.lock.txt` at the repository root)
* Folders kept inside iCloud but not synchronised were given names ending in `.nosync`: `_env.nosync` (venv), `_tools.nosync` (sfizz),
  `_render_cache.nosync` (intermediate files, about 3 GB).

## 6. Sound Assignments and Presets

| Part | Preset (`Custom-Jerusalem/*.sfz`) | Original VPO3 patch (main sample library) |
|---|---|---|
| Fl 1/2 | flute_solo (+_stacc) | flute-SOLO-PERF (VSCO2-CE) |
| Ob 1/2 | oboe_solo | oboe-SOLO-PERF (SSO) |
| Cl 1/2 | clarinet_solo | clarinet-SOLO-PERF (No Budget Orch.) |
| Fg 1/2 | bassoon_solo | bassoon-SOLO-PERF (SSO + Iowa) |
| Hn 1–4 | horn_solo | french-horn-SOLO-PERF (Iowa) |
| Tp 1/2 | trumpet_solo | trumpet-SOLO-PERF (Iowa) |
| Tb 1/2 | trombone_solo | trombone-SOLO-PERF (Iowa) |
| Bass Tb | basstrombone_solo | bass-trombone-SOLO-PERF (SSO) |
| Timp | timpani | timpani-hit-n-roll (NBO + Other). Trills are played with the roll layer (+24 semitones) |
| Vn I / Vn II | violin1_sec / violin2_sec | 1st/2nd-violin-SEC-PERF (SSO) |
| Va | viola_sec | viola-SEC-PERF (Mattias Westlund + VSCO2-CE) |
| Vc | cello_sec | cello-SEC-PERF (NBO + VSCO2-CE) |
| Cb | bass_sec | bass-SEC-PERF (SSO) |
| Vocal part (alt version only) | choir_mixed | choir-MIXED-PERF (SSO Chorus) |

The woodwinds and brass use solo patches, one player per part (the same number of players as in the real instrumentation), and the strings use section patches.

**Preset modifications (`build_presets.py`)**: The PERF patches of VPO3 have a setting (`delay_cc1`) that delays the sustain layer by 0.05 to 0.20 seconds as CC1 gets larger.
Because this makes notes lag behind the beat in loud passages, it was set to 0. Velocity was made to control only the speed of the attack and the
articulation (from 64 up, the staccato layer is added by crossfade) (`amp_veltrack` 25%),
and the volume is controlled by CC1. The release was first shortened to 0.38–0.8 seconds to avoid muddy harmony, but **the release time in sfizz is the time to decay to −78 dB (e^−9)**, and at 0.55 seconds it takes only 0.14 seconds to reach −20 dB. As a result, in listening it was pointed out that "the notes at the ends of phrases are cut off" (section 10). In the end, the time to −78 dB was set to 1.6 seconds for strings (2.0 seconds for Cb), 0.9 seconds for woodwinds, 1.0 seconds for brass and 1.3 seconds for the choir. The staccato layers are 0.7 to 1.2 seconds, and the decay of woodwinds and brass is 0.9 seconds or more. The Timp roll layer was lengthened from 0.6 seconds to 3 seconds so that it leaves a tail like the strike sound.

**Loudness calibration (`calibrate.py`)**: Each preset was played with 5 notes at the same mf, and the momentary loudness was measured.
In the first test, the VPO3 solo woodwinds were about 10 dB louder than the string sections, and Fg was 31% of the total energy, Cl 23% and all the strings together 17%.
The correction amounts were therefore decided to match target ratios based on the Vn I section (strings 0 to −2.5 dB, one woodwind player −6 to −7 dB, one brass player −3.5 dB).
Examples: Fg −11.9 dB, Ob −8.1 dB, Fl −7.3 dB, Cl −6.7 dB, Tp −3.8 dB, Hn −2.4 dB.

## 7. Performance Expression (`build_midi.py`)

* **Tempo**: The markings in the score (poco rit., Tempo I, Allargando, Ritenuto, fermata) were used as reference points for BPM, and the points between them were joined linearly.
  The basic tempo is ♩≒57. A breath of about −2 is put at the end of each phrase, the tempo goes to 47 at the Allargando, and the final fermata is stretched to about 2.3 times.
* **Dynamics**: A volume curve (dB) for each part is made from the pp to ff, cresc./dim. and hairpins in the score
  (pp −17.5, p −13.5, mf −7, f −3.5, ff 0). It is converted to CC1 to match the slope of gain_cc1 in each preset.
  In brass, the soft and loud samples crossfade by CC1, so the tone also changes with the dynamics.
  Within a slur, the phrase swells by up to +1.2 dB towards the highest note, and the last note of the slur is tapered by up to −1.8 dB. A very small 0.21 Hz fluctuation is also added.
* **Articulation**
  * Slurs: the note length is overlapped by +70 ms for strings and +45 ms for winds, and the attack of connected notes is made slower (controlled by velocity).
  * Accents: velocity 92 or more (a sharp head from the staccato layer).
  * Tenuto: the full length of the note value.
  * Staccato: played with the dedicated `*_stacc` presets. The length is 0.2 to 0.45 seconds, leaving the decay to the sample itself.
  * At the end of a slur, or when the next note follows immediately with no slur: shortened by only 35 ms for strings (bow change) and 60 ms for winds (tonguing). A note before a rest gets its full note value (+60 ms). The last note of each part is extended to 0.25 seconds after the cutoff and tapered by −5 dB over the last 0.6 seconds (the natural decay of lifting the bow).
  * Divisi chords: CC1 is lowered according to the number of sounding notes (−6·log10(n) dB).
* **Humanization** (reproducible with random seed 1916)
  * Timing deviation (standard deviation): strings 7 ms, woodwinds 8 ms, brass 8 ms. Average deviation by section: woodwinds +4 ms, brass +8 ms.
  * Velocity deviation: standard deviation 3.
  * Each note of a chord is sounded 0 to 8 ms apart.
  * The second player is delayed by +9 ms and given a ±4 cent pitch bend (to prevent phase interference from the same sample overlapping).
  * sfizz's pitch_random (7 cent for strings) is also used.

## 8. Mixing and Mastering (`mix.py`; all settings are in `docs/settings_final.json`)

1. **Placement**: The stereo image of each sample was rebuilt by splitting it into mid (panned with equal power) and side (amount adjusted). The samples varied
   from the fully mono Iowa to the unnatural width of the SSO violins, with a correlation of −0.14.
   Placement: Vn I −0.56, Vn II −0.26, Va +0.20, Vc +0.36, Cb +0.40, Hn −0.40 to −0.20, Tp +0.12 to 0.20, Tb +0.24 to 0.36, woodwinds near the centre.
2. **Per-stem processing**: Butterworth HPF / LPF (scipy) → Pedalboard EQ (peak, shelf) → Compressor (strings 1.6 to 1.8:1, brass 1.5:1).
   In addition, an **exciter** (harmonics made by distorting everything above 2 to 3 kHz with tanh, added in parallel only above 1.6 times the original band)
   made up for the high frequencies missing in the samples without raising the noise. The trombones are an exception because their high end is the strongest, so a −4 dB shelf at 4.5 kHz and a 10 kHz LPF were applied.
3. **Space**: **Zita-Rev1** (the Faust version, run on **DawDreamer**) was used in 3 depth zones (front, middle, back).
   The pre-delays are 26, 18 and 12 ms, the reverberation time T60 is 2.5 to 2.6 s in the mid range and 3.1 to 3.2 s in the low range, and the high-frequency damping starts at 7 to 8 kHz.
   A room for early reflections (T60 0.55 s) was added to this, and the reverb return was given a 180 Hz HPF and a 12 kHz LPF.
   Wet/dry ratio: strings −6.7 to −8.0 dB, woodwinds −6.0 to −6.9 dB, brass −4.8 to −5.6 dB, low range −10 to −14 dB.
4. **Automation**: Dynamics by CC1 (all parts), tempo fluctuation, and a swell of the send to the hall by +5 dB on the last chord (the tail of the close).
   In the alt version, the choir level is −1.5 dB in verse 1 and 0 dB in verse 2.
5. **Master bus**: **partial automatic match EQ** (corrects 75% of the difference from the target curve; linear-phase FIR, with the correction limited to −6 to +4 dB (low range) / +9 dB (high range))
   → 400 Hz −1.5 dB → glue compressor (−18 dB, 1.5:1, 30/300 ms) → normalized to −16 LUFS
   → **a self-made look-ahead true-peak limiter** (4x oversampling, 120 ms look-ahead and release window, ceiling −1.3 dBTP).
   The Pedalboard Limiter (JUCE) was not adopted because its internal −10 dB, 4:1 pre-compressor and makeup gain raised the loudness by about 4 dB and crushed the dynamics.

## 9. Results of the Acoustic Analysis

### Final master (`Jerusalem_master.wav`)

| Metric | Value | Guideline |
|---|---|---|
| Integrated loudness | **−16.0 LUFS** | Kept more modest than streaming (−14) to preserve the orchestra's dynamics |
| True peak | **−1.6 dBTP** (−1.6 also in MP3) | ≤ −1 dBTP |
| Clipping | 0 samples | 0 |
| LRA | **12.7 LU** | Typical range for commercial orchestral recordings (10 to 15) |
| PLR / crest factor | 14.4 dB / 17.5 dB | Not crushed |
| Short-term (3 s) range | −24.8 (lowest 10%) to −12.1 (highest 5%), maximum −11.0 LUFS | p to ff |
| Limiter gain reduction | 0 dB (final version) | Transparent |
| L/R balance / correlation / Side/Mid | −1.2 dB (right slightly larger) / 0.71 / −7.6 dB | Natural stereo image. Holds up in mono too |
| Noise floor above 8 kHz in quiet passages | −69 to −80 dB | Hiss is not noticeable even with the high-frequency boost |

### 1/3-octave band spectrum (1 kHz = 0 dB)

| | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k | 12.5k | 16k |
|---|---|---|---|---|---|---|---|---|---|---|
| Target curve | −1.5 | +1.5 | +2.5 | +1.5 | 0 | −3.5 | −8.0 | −13.0 | −18.5 | −23.0 |
| **Final master** | −5.8 | +2.7 | +3.6 | +1.7 | 0 | −1.3 | −7.7 | −15.2 | −23.2 | −29.8 |
| GM baseline | −18.0 | −7.3 | −3.1 | −0.4 | 0 | −5.8 | −11.5 | −17.6 | −30.9 | −41.2 |

Compared with the GM baseline, the low range (63 to 250 Hz) extends by +6 to 12 dB and the high range (12.5 to 16 kHz) by +8 to 11 dB.
The stereo correlation went from 0.96 to 0.73, giving an enveloping width.
The largest stem in each band is Vn I (melody) at 2 to 4 kHz and 8 to 10 kHz, Tb (ff brass) at 5 kHz, and at 250 to 630 Hz Hn and Cl are neck and neck.

### History of improvements

| Trial | Bars | Main problem (measured values) | Countermeasure |
|---|---|---|---|
| trial1 | 6–10, 31–35 | Extremely dark (2 to 4 kHz 1.8%, 6 kHz and above 0.02%), Fg 31% and Cl 23% dominant, strings 17% in total | Loudness calibration of presets, stem EQ |
| trial2 | same | Strings improved to 43% in total. Hn 25%, 4 kHz −13.6 dB, 63 Hz −16 dB | Hn −3 dB, exciter, match EQ introduced |
| trial3 | same | 4 kHz improved to −10.1, 8 kHz to −18.6, 12.5 kHz and above 8 to 10 dB short | Stronger match EQ (0.75), more exciter |
| trial4 | all 41 bars | L/R −1.9 dB, 7 suspected clicks (on investigation, false detections caused by the brass-like waveform of Tb) | Review of placement |
| trial5 | whole piece | **Wet/dry at −13 to −22 dB, almost dry**, heavy on the right (low-range energy of Vc, Cb and Tb) | Sends about 2.8 times larger, low instruments nearer the centre |
| trial6 | whole piece | Wet/dry −6 to −11 dB, L/R −1.0 dB. LRA 13.4 (verse 1 sinks to −29 LUFS) | Narrower correspondence between dynamics and dB, tidied up 400 Hz |
| final | whole piece | Tb stands out by 5 to 6 dB at 4 to 10 kHz, Hn occupies 250 to 630 Hz | Reduced the high range of Tb and removed the exciter, Hn 300 Hz −2 dB |
| v2 (points raised after listening) | whole piece | "The strings cut off the last note too much" → all sections were measured with `check_release.py`. The levels 0.1 / 0.4 seconds after the note ended were: woodwinds −19.5 / −80 dB, brass −16 / −68 dB, strings −11 dB. The last chord also dropped by −31.5 dB in 1 second | Releases made a natural length (section 6), note-length rules corrected (section 7), last notes tapered naturally, hall T60 +0.2 s, send to the hall +5 dB at the close |
| Result of v2 | whole piece | Levels at +0.1 / +0.4 seconds: woodwinds −7.4 / −22.5 dB, brass −6.4 / −17.8 dB, strings −3.1 / −7.4 dB. The last chord decays naturally with a tail of about 23 dB/s (T60 ≈ 2.6 s) | — |

## 10. Limitations and Ideas for Future Improvement

* The VPO3 strings (SSO) have no true legato samples, so legato was reproduced by layering notes and controlling the attack.
  If the BBC SO Discover samples are downloaded again from the Spitfire App, the setup can be switched to loading it as a VST3 in DawDreamer (though choosing the instruments in the GUI is needed once at first).
* The vocal part becomes a choir without lyrics (alt version). A choir with lyrics needs singing voice synthesis (for example Synthesizer V, which is installed).
* I (the producer) cannot hear sound with my ears, so my judgements are based on measurements (loudness, spectrum, band dominance, wet/dry, L/R, click detection).
  Final preferences (amount of reverb, presence of the choir, sense of tempo) can be adjusted after listening by changing the numbers in `mix.py` and `build_midi.py`.

## 11. How to Reproduce

```bash
cd "~/Library/Mobile Documents/com~apple~CloudDocs/Cubase/Jerusalem_Orchestra"
./scripts/run_all.sh final
```
The whole process runs in this order: verification of the transcription → preset generation → MIDI generation → music analysis → calibration → rendering → mixing (main version and choir version) → GM baseline → acoustic analysis → export (about 2 minutes 20 seconds).

---

## 12. Continued Production: Introducing BBC SO Discover (2026-11-27, iMac / Logitec SSD)

### 12.1 Working Location and Environment

* The working copy is **`/Volumes/Logitec1TB-SSD/Music/Jerusalem_Orchestra`** (APFS, the same SSD as the BBC SO samples).
  The iCloud side (`Cubase/Jerusalem_Orchestra`) is left as the first finished version. Folders with `.nosync` are not synchronised by iCloud, so
  the venv and sfizz were rebuilt on this Mac.
* sfizz f5c6e29 was built with the clang from Xcode 26.5. The `-Wmissing-template-arg-list-after-template-kw` error in the new clang was
  lowered to a warning, and the 32-bit float WAV patch was recreated (`_tools.nosync/sfizz_render_float32.patch`).
* Homebrew could not be used on this macOS (26, Intel) because it needs the Command Line Tools, so for ffmpeg the PyPI package
  `imageio-ffmpeg` (ffmpeg 9.0.2, including libmp3lame and ebur128) was linked at `_tools.nosync/bin/ffmpeg`.
  Since fluidsynth is not available, the existing GM baseline (`renders/Jerusalem_GM_baseline.wav`) is used.
* **Reproduction check**: When the whole process was run again with the VPO3-only setup (`JERUSALEM_SOURCES=vpo`), the performance MIDI and all job MIDI files matched the originals
  byte for byte. The master matched at −16.00 LUFS, with a correlation of 0.998 and a residual of −24 dB. Within this Mac, rendering is
  exactly the same every time. The difference from the original is numerical error from the different CPU and compiler.

### 12.2 Playing BBC SO Discover Without a GUI (`dtm/bbc.py`)

The PCHK chunk of the NKS files that come with the library (`NKS/BBCSO_Discover_*.nksf`) contains the plugin's state as it is
(JUCE's "VC2!" and Spitfire's XML). This is processed as follows:

1. `a_active` in the XML is rewritten so that only the articulation to be used (Long or Short) is enabled,
2. it is wrapped in the format that a JUCE VST3 host saves (`VstW` → the fxBank of `CcnK/FBCh` → `<VST3PluginState><IComponent>`, JUCE's own base64),
3. and it is loaded into the VST3 with DawDreamer's `load_state`.

In this way it can be rendered in the same state every time, without the Spitfire App or any GUI (the same input gives bit-identical output).
The state files are kept in `libraries/BBCSO_states/*.state` (they can be regenerated with `python bbc.py states`).

### 12.3 Behaviour of BBC SO Discover (measured)

| Item | Result | Handling |
|---|---|---|
| CC1 (Dynamics) | Changes only the volume. The spectral centroid is identical for CC1 = 5 to 127. The range is an S-shaped curve of about 13.5 dB | CC1 fixed at 127 |
| CC11 (Expression) | Exactly 20·log10(value/127) dB | **Dynamics are by CC11**. ff = 80 (+4 dB of headroom) |
| Velocity | Has no effect on long articulations (the attack is also the same). For short articulations it changes only the volume (about 23 dB from 20 to 127) | Short fixed at 100 (accent 112), volume by CC11 |
| Pitch bend | Ignored | The offset of the second player (±4 cent) is done with "Global Tune" (parameter 11, ±36 semitones). Measured: +4 cent → 394.25 Hz (from 393.31 Hz) |
| Tightness | Cannot be changed from the host (host automation is disabled in the plugin settings) | The audio is shifted earlier after rendering (see below) |
| Attack (long) | To −10 dB: Vn I 219 ms, Vn II 182, Va 198, Vc 321, Cb 58, Hn 75, Tp 39, Tb 51 ms and so on | The audio is shifted earlier by the time to −10 dB (up to 150 ms, `timing.json`) |
| Dropped notes | No dropouts in all 1,276 notes | — |

* The Discover patches are sections (five string parts, woodwinds a3, Horns a4, Trumpets a3, Tenor Tb a3, Bass Tb a2).
  When two melodic lines that use the same patch go into unison, the same sample sounds twice (a comb filter). Therefore,
  **the unison notes are removed from the later voice, and the earlier voice is raised by 10·log10(number of players) dB (+3 dB for two players)** (`sources.merge_unisons`).
  In the hybrid setup 107 notes were merged (Hn 97, Tp 4, Tb 5, Vc 1).

### 12.4 Choice of Sample Libraries (`scripts/sources.py`)

Switched with `JERUSALEM_SOURCES`.

| Name | BBC SO Discover | VPO3 |
|---|---|---|
| `vpo` | None | All parts (the first finished version) |
| `hybrid` (default) | Five string parts, Hn, Tp, Tb, Bass Tb | Fl, Ob, Cl, Fg (solo = the real number of players), Timp (roll layer), choir |
| `bbc` | The above plus four woodwinds (a3) | Timp, choir |

For calibration (`calibrate.py`), the BBC presets are also measured in the same way (5 notes at mf, momentary loudness) and
matched to the same target values as the corresponding VPO3 presets (based on the Vn I section). Main BBC corrections: Hn −9.3, Tb −7.2, Tp −3.9,
Bass Tb −3.1, Cb −4.0, Vc −1.6, Vn I +1.6, Vn II +2.4, Va +7.8 dB.

### 12.5 Changes to the Mix (`mix.py`)

The BBC samples already contain the hall sound of Maida Vale and the seat positions, and they are not dark like VPO3. Therefore the BBC stems were
not given the VPO3 processing (mono conversion and repositioning, high-range EQ, exciter), and the reverb sends were reduced (ER ×0.35, hall ×0.5).

| Trial | Main results (numbers are measured) | Countermeasure |
|---|---|---|
| hybrid_t1 | Because the width of the samples was left as it is, L/R correlation 0.26, Side/Mid −2.3 dB (VPO version 0.71 / −7.6). The correlation of each section alone is 0.1 to 0.5 (Vc is −0.18). The centroid of Vn I is 778 Hz (VPO version 1,562 Hz), and 6.3 to 16 kHz is 4 to 10 dB below the target. 50 Hz is on target (the VPO version is 18 dB short) | Pan the mid component to the same seat as the VPO version, and keep only 0.35 to 0.55 of the sample's side. EQ on the strings with 3 kHz and 7 kHz shelves |
| hybrid_t2 | Correlation 0.55, Side/Mid −5.3 dB. Low strings and brass are 2 to 3 LU smaller than the VPO version | Raise the high shelf, Vc / Cb / brass +1 to 1.5 dB |
| hybrid_t3 | −15.9 LUFS, LRA 11.8 LU, −1.6 dBTP, correlation 0.53. Stem ratios Vc −9.8 / Cb −9.6 / Hn −9.5 / Tp −6.5 / Tb −6.7 LU (VPO version −8.9 / −8.7 / −8.0 / −4.6 / −5.3). 8 kHz is about 3 dB darker than the VPO version | Decide by listening (brightness, amount of brass) |
| bbc_t1 (all BBC, first) | −16.0 LUFS, LRA 11.9 LU, −1.3 dBTP, correlation 0.49. The woodwinds are 2 to 4 LU smaller than in the hybrid version (Ob −12.1 / −8.5, Cl −12.4 / −8.8, Fg −13.6 / −11.4 LU). 256 notes were merged for unisons (Fl 44, Ob 71, Cl 25, Fg 9, Hn 97 and so on). 8 kHz is another 1.3 dB darker than hybrid_t3 | Not adjusted. If it is adopted, the woodwind level and EQ need to be refined |

* The reverberation of the last chord is almost the same as in the VPO version (estimated T60 2.4 s, VPO version 2.1 s). What was removed by reducing the sends is made up for by the reverberation inside the samples.
* **Limitation**: The Discover brass does not switch samples with dynamics (volume only). The tone does not get brighter at ff as it does with the VPO3 brass.

### 12.6 A/B Comparison and How to Run

`renders/listen/` (all matched to around −16 LUFS)

* `A_VPO3_original_master.mp3`: the first finished version (all VPO3)
* `B_hybrid_BBCstrings_brass_t3.mp3`: strings and brass from BBC SO, woodwinds and timpani from VPO3
* `C_allBBC_winds_a3_t1.mp3`: woodwinds also from BBC SO (a3)

```bash
cd /Volumes/Logitec1TB-SSD/Music/Jerusalem_Orchestra
JERUSALEM_SOURCES=hybrid ./scripts/run_all.sh final     # vpo | hybrid | bbc
```
A setup that uses BBC SO needs the Logitec SSD (samples) and `/Library/Audio/Plug-Ins/VST3/BBC Symphony Orchestra.vst3`.
`run_all.sh` overwrites `Jerusalem_master.*` and `stems/` with `export.py`, so run it only after the setup to adopt has been decided.

## 13. Introducing Muse Sounds (2026-11-27, `JERUSALEM_SOURCES=hybrid_muse`)

### 13.1 Available sample libraries and how they are played

* The only Muse Sounds on this Mac are **Muse Woodwinds** (17 instruments including Flute 1 / Flute 2 / Oboe / Clarinet in B♭ / Bassoon, 4.4 GB), Muse Harp,
  and VSL Bass Trombones a9 (Muse Hub index: `~/Library/Application Support/Muse Hub/Downloads/Instruments/.instruments`).
  The free bundle "MuseSounds Core", which includes Muse Strings and others, is not installed: auth.musehub.com returns a generic Azure certificate
  (ERR_CERT_COMMON_NAME_INVALID), so signing in is impossible.
* The sample files are in a proprietary format (.spx and "StaffPad Sample File" .sts) and can be played only by MuseScore's MuseSampler.
  So rendering is done with the **MuseScore Studio 4.7.7 command line** (`mscore -o out.wav in.mscz`). With 4.6.5, MuseSampler failed to initialise.
* `scripts/muse.py`: builds one MusicXML file per part from the transcription (concert pitch, 3/4, D major; notes, rests, ties, slurs,
  staccato / tenuto / accents, dynamics, hairpins, and the tempo map as hidden tempo marks on every eighth note).
  No fermatas are written (because the tempo map already stretches bar 41).
  It converts the MusicXML to .mscz, writes the Muse sounds into the `audiosettings.json` inside (museUID: Flute 1 = 118, Flute 2 = 119, Oboe = 124,
  Clarinet in B♭ = 127, Bassoon = 133) with the reverb send set to 0, and then renders to WAV (32-bit float).
  Rendering the same musical example with Oboe / Flute 1 / Flute 2 confirmed that the sounds switch (spectral centroid 1053 / 756 / 589 Hz).
* Muse reads the notation and plays it by itself (dynamics, slurs, articulations). Our CC curves and humanisation are not used.

### 13.2 Timing and unisons

* Reproduction of the tempo map: on ob.1, the offset of the note onsets in the first, middle and last parts of the piece is constant at +30 / +40 / +40 ms (no cumulative tempo error).
* Onset delay (single notes, up to −10 dB of the sustained level): Fl 1 +77, Fl 2 +59, Ob +43, Fg +53 ms, Cl −18 ms
  → the audio is shifted by this amount for each instrument (`libraries/muse_timing.json`, re-measure with `python muse.py timing`).
  Alignment by per-part cross-correlation was also tried, but it was dragged around by the soft attacks and scattered by 0 to 120 ms, so it was not adopted; it is kept for checking.
* Muse has only one each of Ob / Cl / Fg, so the second players' unisons (Ob 71 notes, Cl 25 notes, Fg 9 notes) are merged into the first player with +3 dB
  (gain curve in post-processing). The flutes use different sounds for Flute 1 / Flute 2.
* The Muse woodwinds are dry (about −24 dB 0.1 s after the sound stops, and about −50 dB at 0.3 s), with a left-right correlation of 0.29.
  The mix uses the same placement and reverb sends as the VPO woodwinds. The high-frequency EQ and exciter used for VPO were removed.

### 13.3 Balance

| Test | Result | Countermeasure |
|---|---|---|
| muse_t1 | The calibration did not include the Muse presets (correction 0 dB). Alignment was by per-part cross-correlation | Added to the calibration; alignment changed to a constant value per instrument |
| muse_t2 | Calibrated with mf single notes, in the piece the levels relative to B (the hybrid-version master) were Fg +5.1, Cl −4.2, Ob −2.6, Fl −2.4 LU, because Muse plays the notated dynamics with its own range | Return each stem to B's ratio (`mix.MUSE_STEM_GAIN`: Fl +2.4, Ob +2.6, Cl +4.2, Fg −5.1 dB) |
| muse_t3 | −16.0 LUFS, LRA 12.5 LU (B is 11.8), −1.6 dBTP, correlation 0.52. The woodwind ratios are within 0.3 to 0.7 LU of B (Fl −7.4 / Ob −9.2 / Cl −9.5 / Fg −12.1 LU). 2–8 kHz is 0.6 to 1.3 dB darker than B | Judge by listening (`renders/listen/D_hybrid_MuseWoodwinds_t3.mp3`) |

### 13.4 Fixes after listening (muse_t5 = D2)

Comments from listening: "The woodwind rhythm is not together at all" and "The strings enter quietly and then get louder partway through, which feels wrong".

* **Woodwind misalignment (cause and fix)**: MuseScore skipped the tempo marks in the MusicXML that were placed in the middle of a note (those with `<offset>`),
  and imported only 127 of 246. Because decelerations such as ritardandos were missing, the Muse woodwinds got faster as the piece went on.
  Compared with the same parts in the VPO version, measured by the cross-correlation of the onsets per pitch band (3 s window), Cl 1 went from −70 → −360 ms and Fl 1 from −130 → −510 ms.
  The first check, with a 45 s window, had missed this accumulation.
  → Notes are split with ties at the eighth-note grid and at the positions of the marks, and all tempo marks are placed at the head of a note (246/246 imported).
  The accumulation disappeared, and the offset became constant over the whole piece (Ob 1 −30 to −90 ms, Cl 1 −20 to −120 ms).
* **Swelling strings (cause and fix)**: Discover's long articulations have a slow attack (to −6 dB: Vn I 408 ms, Vc 510 ms).
  Tightness had no effect, whether as a parameter, a per-articulation setting, or CC18.
  → The attack curve of each patch was measured (`bbc.py attack`, `libraries/BBCSO_states/attack.json`), and after rendering an inverse curve was applied to each note head
  (up to +8 dB, ending when it reaches −1 dB) to flatten it. The amount of advance was changed to the point at −10 dB after correction (Vn I 150 → 65 ms, Vc 110 ms, etc.).
  At the 50 new entries of Violins I, the levels at +50/+100/+200/+300 ms relative to the sustained part became +0.1 / −1.7 / +0.2 / −0.6 dB
  (before the correction they swelled from around −10 dB).
* **Re-aligned timing**: Muse Ob 1 is +10 ms relative to BBC Vn I (where the melody is doubled) (central half 0 to +30 ms). Muse Fl 1 / Cl 1 / Fg 1 are −40 / +10 / −20 ms relative to
  BBC Va. For reference, B's VPO Ob 1 was 70 ms late relative to Vn I.
* **Balance**: The strings now reach the level of the sustained part and became louder in the moving passages (muse_t4: Va +2.9, Vc +2.8, Vn II +2.1, Vn I +1.4 LU).
  They were returned to the original ratios with `mix.BBC_ATTACK_TRIM`. All stems of muse_t5 are within 0.3 LU of muse_t3 / B.
  −15.9 LUFS, LRA 10.8 LU, −2.1 dBTP, correlation 0.52.

(Environment note) After installing the Command Line Tools, ffmpeg 9.1 and fluidsynth 2.6.3 were installed with Homebrew (the same versions as in the first production).
`run_all.sh` uses these, and uses the imageio-ffmpeg version (`_tools.nosync/fallback/ffmpeg`) only when they are absent. GM-based rendering can be run again too.

## 14. Back to A and adjusting "Countenance Divine" (A2, 2026-11-27)

Conclusion from listening: D2 (BBC string attack correction + Muse woodwinds) "conveys that a lot of effort went into controlling it, but as a performance it is hard to accept".
**As a performance, A (all VPO3) is the most natural** → return to A (`JERUSALEM_SOURCES=vpo`) as the base.
Another comment: "It gets too quiet at 'And did the Countenance Divine'".

* **Cause**: In lines 5 and 6 of verse 1 (bar 12 second half of beat 3 to bar 16), Parry leaves the melody to the voices and layers it with **a single p clarinet**.
  The Vn I (100%) and Ob (94%), which layer the melody in the other lines, drop out, and the Fl, brass and Timp rest too. In the instrumental version with no voices, the melody almost disappears.
  A's short-term loudness is −26.6 to −27.2 LUFS in bars 11 to 14, the lowest in the piece. It is 3 to 5 dB lower than the other lines of verse 1.
* **Adjustment** (`build_midi.LEVEL_EDITS`, added to the notated dynamics curve. It was confirmed that `JERUSALEM_LEVEL_EDITS=0` returns the performance MIDI to the same as A):
  * The whole passage +3.5 dB (from the second half of beat 3 of bar 12; it returns gradually to 0 dB by beat 3 of bar 15 so as to blend into the crescendo from the start of bar 14)
  * Clarinet 1 (melody) an additional +4.5 dB (until the start of bar 16)
* **Result** (A → A2): the dip in bars 12 to 14, relative to bars 8 to 10 and 16, went from −4.6 → −2.5 dB. Bars 13 to 14 went from −27.2 / −26.1 → −24.2 / −24.1 LUFS.
  The clarinet stem in this passage, relative to the whole, went from −5.2 → −3.6 LU. −16.0 LUFS, LRA 12.2 LU, −1.4 dBTP, correlation 0.71 (the same as A).
  The first attempt (+1.5 dB / +4.5 dB) made the dip shallower only to −3.5 dB.
* Listening: `renders/listen/A2_VPO3_Countenance_lifted.mp3`.
* For reference (not measured): the durations of real performances are 2:24 to 3:09 (MusicaNova Orchestra in the Parry version 2:58, BBC Proms in the Elgar version 2:24). This version is 2:21, on the fast side.

## 15. Brass to BBC SO (A3, `JERUSALEM_SOURCES=vpo_bbcbrass`)

Listening: A2 is "perfect as music but the sound sources sound cheap" and "the brass is weak overall". Request: "Please use BBC for the brass".
→ The A2 performance (the dynamics and timing for VPO3, including `LEVEL_EDITS`) is left as it is, and Hn ×4 / Tp ×2 / Tb ×2 / B.Tb are switched to BBC SO Discover.
The BBC processing is the same as in sections 12 to 13 (state files made from NKS, dynamics by CC11, merging unisons, attack correction, Global Tune).

| Test | Brass stems (LU, relative to the whole mix: Hn / Tp / Tb) | Brass in the ff section (bars 36 to 41) | Countermeasure |
|---|---|---|---|
| A2 (VPO) | −7.9 / −4.4 / −5.1 | −4.2 LU, above 2 kHz (relative to 200 Hz to 1 kHz) −8.9 dB | — |
| a3t1 | −9.6 / −6.5 / −6.6 (weaker than A) | — | Return to A's level (`mix.SOURCE_STEM_GAIN`) |
| a3t2 | −6.6 / −3.0 / −4.4 | −3.6 LU, −17 dB (dark) | Boost at f to ff (`sources.BRASS_LOUD_DB`), high frequencies according to strength (`mix.BRASS_DYN_BRIGHT`) |
| a3t3 | −6.0 / −2.1 / −3.8 | −3.1 LU, −14.7 dB | CC11 was stuck at 127 on the ff peaks (up to 23 times for the horns) → brass ff set to CC11 = 48 |
| a3t4 | −5.5 / +1.9 / −4.0 | −1.8 LU, −10.3 dB | Trumpets too loud → volume −3.1 dB, upper limit of the high frequencies +7 dB |
| **a3t5** | **−4.9 / −2.4 / −3.3** | **−2.9 LU, −14.4 dB** | To listening |

a3t5: the brass ratios are, f (bars 17 to 21) −2.4 LU (A −5.7), f in verse 2 −4.6 LU (A −8.4), ff −2.9 LU (A −4.2).
In the weak part of verse 1 it is −10.8 LU (A −8.5). −16.0 LUFS, LRA 13.4 LU, −1.3 dBTP, correlation 0.69.
The dip at "Countenance Divine" is −2.8 dB (A2 −2.5).

* Discover's brass does not switch samples with dynamics. The "volume growth" and "brightness" of loud playing are compensated by the extra CC11 and by adding high frequencies according to strength.
  The brightness at ff is about 5 dB less than the VPO brass (a crossfade of p and f samples).
* `BRASS_LOUD_DB` / `BRASS_FF_CC11` / `BRASS_DYN_BRIGHT` affect every configuration that uses the BBC brass (including hybrid and hybrid_muse).
* Listening: `renders/listen/A3_A2_with_BBC_brass.mp3`.

## 16. An arrangement that layers the melody onto the brass (A4, `build_midi.ARRANGEMENT`)

Listening: even with A3, "I can hardly hear the brass. Aren't they playing the main melody at all?" → Exactly.
The brass in Parry's version is inner harmony: the proportion of melody notes they layer is Hn 1-2 32%, Hn 3-4 19%, Tp 13%, Tb 20% (`analysis/score_analysis.md`).
The Tp plays the melody only in the climax of bars 35 to 39 (Tp 1 82%), and in verse 1 (bars 4 to 19) the Tp and Tb rest.
Request: "Add an arrangement that layers the main melody onto the brass. Use the Elgar version as a reference".

* **What was learned about the Elgar version (1922, Leeds Festival)**: 2 Fl + Picc, 2 Ob + Ca, 2 Cl + B.Cl, 2 Fg + C.Fg / **4 Hn, 3 to 4 Tp, 3 Tb, Tuba** / Timp, percussion,
  2 Hp, organ, strings (as listed by Wise Music / J. Curwen). It is described as "more florid" and "more vaunting".
  The autograph full score is in the Bodleian Library and is not public online. The current score is sold or rented, so how it is written bar by bar could not be confirmed.
  → Only the direction "use the brass thickly and let them sing the melody" is taken as a reference; the concrete writing is our own arrangement.
* **Arrangement** (concert pitch. It replaces that part's original notes within the section, and the dynamic marks of that part are kept. The second players, Hn 3-4 and Tb stay with Parry's harmony):

| Section | Part | Content |
|---|---|---|
| Bars 1 to 4 (introduction) | Tp 1 | The Vn I melody. Notes above E5 are lowered by one octave (A4–A4–G4–F#4 / B4–B4–C#5–E5 / E5–D5–C#5–B4–A4–G4 / A4) |
| Bars 16 to 19 "And was Jerusalem builded here…" | Hn 1 | The vocal melody (at the same pitch) |
| Bars 20 to 22 (interlude) | Tp 1 | The Vn I melody (same rule as the introduction) |
| Bar 22 to the end (verse 2) | Hn 1 | The vocal melody |
| Bar 26 to the end "Bring me my spear…" | Tp 1 | The vocal melody |

  At first the dynamic marks were also copied from the vocal part, but then Hn 1 would stay at the p of bar 12 until bar 22 (the voices have p at bar 12 and no further dynamic marks added).
  So it was changed to use the dynamics each part originally had (such as f at bar 17 for Hn 1).
* With `JERUSALEM_ARRANGEMENT=0` and `JERUSALEM_LEVEL_EDITS=0`, the performance MIDI was confirmed to match A byte for byte. The full-score MIDI (`Jerusalem_score_concert.mid`) stays as Parry wrote it.
* a4t1: the brass ratios (relative to the whole mix) are the weak part of verse 1 −11.1, f (bars 17 to 21) −2.7, f in verse 2 −5.0, ff −2.9 LU.
  The stems are Hn −4.8, Tp −5.4, Tb −3.5 LU. −16.0 LUFS, LRA 13.4 LU, −2.2 dBTP, correlation 0.70.
  68 notes were merged in the horn unison (97 → 68, because Hn 1 moved to the melody).
* Listening: `renders/listen/A4_brass_melody_arrangement.mp3`.

## 17. Thickening with organ and tuba (A5)

Listening: A4 "did not change much". The ideal that was named is the recording by the Royal Philharmonic Orchestra & Chorus / Carl Davis
(from "The Best Proms Album Ever", 2009. Since it is a Proms-type album it is probably the Elgar version, but this is unconfirmed). The next policy is "thicken the instrumentation with organ and so on".

* **Lift the brass that carry the melody** (`build_midi.ARRANGEMENT_LEVELS`, effective only when the arrangement is enabled): in the melody sections Tp 1 +5 dB, Hn 1 +4 dB.
  To leave headroom for the boost, the brass ff was set to CC11 = 40 (+10 dB of headroom).
* **New parts** (`build_midi.EXTRA_PARTS`. Copied from Parry's own voices):
  * Organ manuals `org.1`: layers the harmony of Vn II, Va and Vc (381 notes). Organ pedals `orgp.1`: layers the Cb bass line (88 notes).
    The sections are the introduction (bars 1 to 4) and from the end of verse 1 to the end of the piece (from the second half of beat 3 of bar 16).
    The dynamics follow Va (manuals) and Cb (pedals).
  * Tuba `tu.1` (the Tuba of BBC SO Discover; only in configurations that use the BBC brass): layers the Cb bass line (80 notes).
    The sections are the introduction, bars 16 to 22, and bar 26 to the end.
* **Organ sample library**: HALion Sonic SE could be loaded without the GUI (32 outputs), but the program is empty.
  The Pipe Organ sound (`FCP_SMT_048_HS_Pipe_Organ_01.vstsound`) is protected by Syncrosoft; it cannot be extracted, and should not be.
  → GeneralUser GS 019 Pipe Organ (the SFZ copied to `libraries/GeneralUser_GS/sfz/`, sfizz). CC1 is vibrato, so dynamics are by a gain curve after rendering (0 dB at mf).
  To switch to the HALion organ, one must choose the preset once in the GUI and save the state.
* **Tuba**: the BBC Tuba has a fast attack (30 ms to −10 dB; advance after correction 15 ms, short 31 ms).
* **Verse 1 level**: the loud parts became thicker, and normalising to −16 LUFS left verse 1 2.5 to 3.5 dB lower (a5t1: bars 12 to 14 −27.5 to −29.7 LUFS, LRA 14.3 LU).
  → The whole of verse 1 (bar 4 second half of beat 3 to bar 16) +2.5 dB (a5t2).
* a5t2: each bar of verse 1 is within ±0.7 dB of A2. The dip at "Countenance Divine" is −2.9 dB.
  The brass ratios (relative to the whole mix) are f −2.1, f in verse 2 −2.4 (A2 −8.4), ff −2.8 LU. The ratio above 2 kHz at f in verse 2 is −11.9 dB (A4 −17.5).
  The organ ratio is −9.5 to −10.5 LU. The stems are Hn −4.7 / Tp −1.9 / Tb −5.8 / Tuba −11.6 / Organ −7.5 LU.
  −16.0 LUFS, LRA 11.8 LU, −2.2 dBTP, correlation 0.76.
* Listening: `renders/listen/A5_organ_tuba_brass_forward.mp3`.

## 18. Fixing the brass "disorder" (A6)

Listening: the direction of A5 is good. But "the sound is badly disordered (probably the high brass)".

* **Cause 1: the attack correction was overapplied** (`bbc.attack_gain`).
  The BBC long notes have a slow attack, so the note heads are lifted by up to +8 dB (section 13.4). This was being applied to the whole note after rendering.
  * In legato, at the head of a new note the previous note is still sounding at about −3 dB. The correction lifted that previous note along with it, so the sound swelled every time the note changed.
    In A5's Hn 1, the note heads (0 to 120 ms) were a median +8.7 dB louder than the sustained part (220 to 400 ms), and 98 of 105 notes exceeded +4 dB (up to +16 dB).
  * The correction curve was a single one near D4. Horns a4 reaches −3 to −5 dB at 50 ms for B♭4 to E5 (−12 to −19 dB for G3 to G4), so the higher the melody, the more the correction overdid it.
  * Fix 1: `render.split_lanes`. The notes of a job are split into non-overlapping lanes for rendering (a note goes into a lane that is free 0.6 s after the end of the previous note. The brass use 2 to 4 lanes).
    The correction is applied only to the new notes of each lane. The controllers are copied to all lanes.
  * Fix 2: `bbc.measure_attack` now measures over the whole range (every 3 semitones, smoothed with the median of neighbouring pitches).
    The reference is the level at 0.3 to 0.7 s (the length of notes in this piece; before it was 1.0 to 1.7 s). Each note uses the curve closest to its own pitch.
    The advance after correction became Hn 45 → 30, Tb 15 → 10, Tuba 15 → 25 ms, with Tp and BTb unchanged.
  * Result: the amount by which note heads exceed the sustained part (median) went Hn 1 +8.7 → +2.3, Hn 2 +6.9 → +1.3, Tp 1 +3.1 → +0.2, Tb 1 +3.8 → +1.7 dB.
    Short 20 ms spikes (more than 4 dB above the median of the surrounding 400 ms) went, in the Horns stem 220 → 9, Trumpets 106 → 45 (above 6 dB: 26 → 0), Trombones 43 → 9 times.
    Spikes at 1.5 to 6 kHz in the master went 52 → 28 times (A2: 28 times).
  * Most of the spikes remaining in the trumpets occur in the middle of held notes. For example at B4 it is always near 0.76 s. This is a fluctuation of the sample itself (beating of three tones and swelling of the timbre).
* **Cause 2: pitch**. The fundamental frequency of sustained notes was measured (in cents relative to A440 equal temperament).
  * BBC Trumpets a3 is +3.5 (+2.5 to +5.9), Horns a4 is +4.6 (+6.5 at B♭4 and above).
    Trombones, bass trombones and tuba are within ±3. The VPO3 strings scatter by ±5 to 9 from note to note, but have no overall bias.
  * The Tp and Hn layer the melody at the same pitch as the VPO3 Vn I and the voices, so they beat.
    → `bbc.LIBRARY_TUNE_CENTS` (Tp −3.5, Hn −5.0) is added to the Global Tune. After correction the Tp median is 0.0 and the Hn +0.1 cents. The second players' ±3.98 cents is added on top.
* **Volume**: with the swelling of the correction gone, the brass dropped 0.3 to 0.4 LU at f / ff compared with a5t2.
  → The four brass stems +0.4 dB with `mix.SOURCE_STEM_GAIN` (a6t3).
* a6t3: the brass ratios are f −2.3, f in verse 2 −2.6, ff −2.8 LU (a5t2: −2.1 / −2.4 / −2.8). Each bar of verse 1 is within ±0.5 dB of a5t2.
  The dip at "Countenance Divine" is −2.9 dB. −16.0 LUFS, LRA 11.2 LU, −2.1 dBTP, no clipping, correlation 0.75.
* Listening: `renders/listen/A6_brass_cleaned.mp3`.

## 19. BBC layer for the strings and heavier brass (A7, `JERUSALEM_SOURCES=vpo_bbclayer`)

The comments from listening (A6) were as follows.
* "The brass note endings are still rough"
* "The strings lack weight and sound synthetic"
* "Something in the background is shrill (violas?) and rough"
* "The single violin notes at 'walk upon England's' stand out"
* "I want a heavier sound for the horns and so on. Use BBC well"
* "I want tracks for each instrument too"

* **An error in the A6 listening file**: a6t1 to t3 were mixed without `--exclude Choir`.
  As a result A6 contained the VPO3 choir (the wordless voices), which the master (and A2 to A5) does not have. Some of the high sounds in the background may have been this. It is removed from A7 on.
* **Portato**: the dots on Vn I, Vn II and Cl at "up-on Eng-land's" in bars 6 to 7 are inside a slur.
  They were being played with staccato samples, and in A6 the Vn I was about 10 dB louder than the notes before and after.
  → Dots inside a slur are sustained notes played slightly separated (`build_midi`: up to 90 ms shorter than the note value, speed the same as tenuto).
* **Brass joins**: in A6 the level dropped by a median of −6 to −8 dB where notes change (VPO3 Vn I was −2.5 dB).
  There were two causes: the separating notes were made 60 ms shorter, and the BBC attack is slow.
  → For BBC long notes that are immediately followed by another note, the note is extended into the next one. Slurs use `BBC_SLUR_OVERLAP` 120 ms, tonguing uses `BBC_TONGUE_OVERLAP` 50 ms.
  Overlaps of the same pitch are also allowed (no problem since they are rendered in separate lanes).
  Result: Hn 1 −6.2 → −4.1, Tp 1 −6.3 → −3.3, Tuba −7.1 → −3.8 dB. Tb 1 stays at −5.9 dB.
  Most of the remainder is fluctuation of the samples themselves (Tenor Trombones a3 fluctuates by ±6 dB in the first second of a held note).
  → The hall reverberation of the BBC brass is set to 1.4 to 1.6 times the BBC standard (`mix.SOURCE_BBC_HALL`), blending the joins with the hall.
* **BBC layer for the strings** (`sources.LAYER_SETS`): under each of the five VPO3 string parts, the same section of BBC SO plays the same performance (timing, length, dynamics by CC11) as a layer.
  The jobs are `<part>_bbc` and the stems `<stem>_BBC`. BBC-specific processing is used (own reverberation, reduced sends, no exciter).
  The attack correction is that of A6 (per lane, per pitch). The BBC string pitch is about 0 in median (Vn I +2.4, Vn II −0.8, Va −1.2, Vc −0.7 cents), so it is not corrected.
  The volume was balanced with the BBC side as the main one (`LAYER_STEM_GAIN`, `VPO_UNDER_LAYER_GAIN`, a7t3).
* **Causes of the shrill, rough sound**:
  * The exciter on the VPO3 strings (processing that distorts the high frequencies with tanh).
  * The master's automatic EQ lifting 5 to 20 kHz by +7 to +9 dB (the upper limit). This was to compensate for the VPO3 being muffled.
  * The high harmonics of the GM organ. In the loud parts at 4 to 8 kHz, the organ accounted for 25 to 34 %.
  → The layered VPO3 strings have no exciter. The upper limit of the automatic EQ's high frequencies is +4 dB (`SOURCE_MASTER`). The organ gets a 3.5 kHz low-pass and +1 dB.
  Result: spikes at 1.5 to 6 kHz in the master are 11 times (A5 52, A6 28). In the loud parts at 4 to 8 kHz, the organ's share is 12 %.
* **Heavier horns and brass** (`SOURCE_STEM_GAIN` / `SOURCE_STEM_EQ` / `SOURCE_DYN_BRIGHT`):
  * Hn +2.5 dB. The cut at 300 Hz was dropped, replaced by a +1.5 dB shelf at 220 Hz and −1 dB at 3.5 kHz. The added brightness 6 → 3.5 dB.
  * Tp −0.5 dB, brightness 7 → 5 dB. Tb +1, Tuba +1 dB.
* **Volume adjustment** (`build_midi.SOURCE_LEVEL_EDITS`):
  With the BBC strings, bars 8 to 10 of verse 1 became 1.5 dB louder, and the dip at "Countenance Divine" became −3.7 dB (A2 −2.5). → Bars 12 to 14 +1 dB.
  Vn I in verse 1 was 2 to 3 LU more forward than in A2 → Vn I in verse 1 −1.5 dB.
* a7t4 (no choir): the change in ratio relative to the whole mix against A5 (a5t2) is, horns +1.5 to 2.3 LU (f −4.1, verse 2 −4.8, ff −5.6), strings +0.6 to 1.1 LU (−5.5 / −5.7 / −6.4).
  The brass as a whole is the same (−2.1 / −2.4 / −2.4) but darker (ratio above 2 kHz −21 / −15 / −16 dB). The dip at "Countenance Divine" is −2.6 dB.
  −16.0 LUFS, LRA 10.1 LU, −1.9 dBTP, no clipping, correlation 0.67.
* Listening: `renders/listen/A7_bbc_strings_heavier_brass.mp3`. Per instrument: `renders/listen/A7_stems/` (20 files. With in-mix levels and reverberation; adding them together gives A7).

## 20. Strings with BBC only (A7b), a real pipe organ, a horn-led intro (A8)

* **A7b (`mix.py --layer-only`)**: in the five string parts where VPO3 and BBC overlap, VPO3 is removed and only BBC is used (a mix-only switch).
  The removed part is made up by raising the BBC side (`LAYER_ONLY_MAKEUP`): Vn I +1.8, Vn II +1.9, Va +2.2, Vc +3.0, Cb +3.1 dB.
  These values are the level that VPO3 was contributing in a7t4 (over the whole piece, including reverberation). The string ratios match A7 to within 0.1 LU.
* **The cause of the organ's "wobble"**: the job MIDI had a process "fix CC1 at 127 for BBC SO", and it was also applied to non-BBC jobs that build their volume with CC11.
  With the GeneralUser GS organ CC1 is vibrato (8.2 Hz, up to 50 cents), so in A5 to A7 the vibrato was at maximum throughout the piece (the p5–p95 of the wobble was 89 cents).
  → CC1 = 127 is now applied only to BBC SO jobs (`build_midi.write_job_midi` / `write_performance_midi`). A7b (a7bt2) has the GM organ after this fix.
* **A real pipe organ** (`dtm/organ.py`, `JERUSALEM_ORGAN=gm|vcsl|burea`, presets `org_<set>` / `org_<set>_ped`):
  * `vcsl`: Versilian Community Sample Library "Pipe Organ" (CC0, recorded by Simon Dalzell / Ivy Audio). `libraries/VCSL_PipeOrgan`.
    Manuals have Loud and Quiet, and the pedals have Loud (16 foot). The samples are every minor third, with the church's reverberation included. There is no loop or release-point information, so the release point is derived from how the level falls.
  * `burea`: GrandOrgue samples of the Bureå church in Sweden (Nils Hammarberg, 1967) (Lars Palo, CC BY-SA 2.5). `libraries/Burea_Church`.
    Every pipe of every stop is recorded, and each file carries loop and release marks. The extension is .wav but the content is WavPack, so it is unpacked with ffmpeg, and the smpl / cue information is read from the original RIFF preserved in the WavPack.
    Stop configuration:
    * The manual basis is Principal 8', Gedakt 8', Oktava 4'. As it gets stronger, Oktava 2', Mixtur V and Trumpet 8' are added.
    * The pedal basis is Subbas 16', Principal 8'. As it gets stronger, Oktava 4' and Basun 16' are added.
  * It is played the same way as in GrandOrgue. From the attack of the pipe it enters the loop, and at the moment of release it is connected over 40 ms to the recorded tail (the pipe's decay and the church's reverberation).
    Each pipe is tuned to A = 440 equal temperament (Bureå is about +8 cents in the recording, VCSL −10 to +9 cents per sample).
    When several layered voices press the same key, it sounds only once.
    The pedals play the contrabass line at 16 foot (key = note + 12).
  * Dynamics are applied by the gain curve as before (mf = 0 dB). In addition, stronger stops are added from mf to ff (for VCSL, a crossfade from Quiet to Loud).
    The volume increase from the added stops (Bureå: manuals +2.2 dB, pedals +4.0 dB) is subtracted, so the volume follows the gain curve and only the timbre changes.
  * Mix (`REAL_ORGAN_STEM`): the 3.5 kHz low-pass and the 400 Hz cut that were for the GM organ are dropped. Since the samples carry the church's reverberation, the hall is 1.1 → 0.55 and early reflections 0.6 → 0.3.
    The volume (`REAL_ORGAN_GAIN`) matches the organ's ratio relative to the whole mix to A7. At f / verse 2 / ff it is VCSL −11.2 / −10.8 / −10.9, Bureå −11.4 / −11.0 / −10.8 LU (A7b −11.5 / −11.2 / −10.2).
  * Checks: the pitch fluctuation of sustained notes is 3 to 4 cents for the manuals (Bureå's C4 overlaps three ranks and is 13 cents), and 8 cents or less at the third harmonic for the pedals. Click-like sharp peaks above 3 kHz are at the same level as A7 (peak / 50 ms RMS up to +4 dB).
* **The intro brass** (the comment on listening: "The trumpets are a bit too strong. I want the low-register thickness of the horns and so on", `ARRANGEMENT` / `ARRANGEMENT_LEVELS`):
  * Hn 1 plays the melody one octave below the trumpet (rule `top<=E4`, F#3 to E4).
  * The lift of the Tp 1 melody is +5 → +2.5 dB.
  * Horns +3 to +5 dB, trombones +1.5 to +2 dB, tuba +2 dB (bars 1 to 4 and a half).
  * Result (a8vt2, ratio relative to the whole mix, A7b → A8):
    * Hn −7.7 → −5.2, Tp −5.0 → −8.3, Tb −11.7 → −9.9, Tu −12.2 → −9.7 LU.
    * The total of Hn, Tb and Tu is −5.3 → −3.0 LU.
    * The whole intro is +1.2 LU.
  * The trial a8vt1 (Tp +0, Tb +4 dB) overdid it, with Tp −12.8 and Tb −5.8 LU.
  * Because the number of horn notes increased, the sequence of random numbers shifted, and the fluctuation of strings, timpani and voices (fine timing wobble) differs slightly from A7 (the way the fluctuation is applied is the same).
* Overall (no choir, strings BBC only): A7b −16.0 LUFS / LRA 10.0 / −1.9 dBTP, A8 VCSL −16.0 / 9.8 / −2.7, A8 Bureå −15.9 / 9.8 / −2.8.
  No clipping in any. The left-right correlations are 0.63 / 0.56 / 0.53 (the organ recordings are wide).
* Listening (`renders/listen/`): `A7b_bbc_strings_only.mp3` (a7bt2), `A8_VCSL_organ_horn_intro.mp3` (a8vt2), `A8_Burea_organ_horn_intro.mp3` (a8bt3).
  Per instrument: `A8_stems/` (the 15 files of the VCSL version, and `15_Organ_Burea.mp3`).
* The current jobs and cache are Bureå (`JERUSALEM_ORGAN=burea`). To return to VCSL, run `build_midi.py` and re-render with `render.py Organ`.
* Licences: VCSL is CC0. Bureå is CC BY-SA 2.5, so when publishing, credit it as "Bureå Church organ samples by Lars Palo (CC BY-SA 2.5)".

## 21. Adding Bureå modestly to VCSL, returning the strings to the layered form, tidying the intro (A9)

Comments from listening (A8 / A7b): "VCSL is good. You can add Bureå as a support, but make sure they don't clash", "With BBC strings alone the synthetic feel has lessened, but weight and stability are lacking", "The trumpets in the intro are still loud, and when it ends the volume drops off noticeably".

* **Organ `JERUSALEM_ORGAN=vcslb`** (`organ.PRESETS["org_vcslb"]`, `org_vcslb_ped`): VCSL is the main one. Bureå is added only for what VCSL lacks, in the loud parts (from mf to ff, matching the amount of stops being added).
  * Manuals: Oktava 2' and Mixtur V (high harmonics sitting on top of VCSL's 8 foot, `org_burea_crown`), at −7 dB relative to the VCSL output.
  * Pedals: Basun 16' (the weight of the reed pipe added under the flue 16 foot, `org_burea_reed_ped`) at −6 dB.
  * A second 8 foot or 16 foot flue pipe is not layered (it would beat with the VCSL pipes).
  * Bureå pipes start sounding 10 to 40 ms earlier (to −10 dB: at C4 VCSL Loud 57 ms, Mixtur 30, Oktava 2' 31. Pedal C: VCSL 78, Basun 48). → The manuals are delayed by 15 ms and the pedals by 30 ms.
  * Reference level (`_ref_db`): the main sample library has the same volume as the output (weak-note stop configuration), the auxiliary has the volume with all stops sounding.
  * Checks:
    * In sustained ff notes, the fluctuation of the fundamental frequency is the same with and without Bureå (C4 10.2 cents, C5 5.3 cents. It is VCSL's recording itself).
    * The amplitude fluctuation of the 2nd to 6th harmonics (p5–p95) is 9 to 18 dB with VCSL alone. Adding Bureå makes each harmonic rise and fall, but the average is the same (about 12.3 → 12.6 dB).
    * Clicks are at the same level as A7.
  * Ratios (relative to the whole mix, f / verse 2 / ff): −11.0 / −10.1 / −10.0 LU (A8 VCSL −11.2 / −10.8 / −10.9). `REAL_ORGAN_GAIN["vcslb"]` is −0.5 dB relative to VCSL.
* **Strings**: return to the A7 layering (BBC SO under VPO3) (mix without `--layer-only`). Better string sample libraries are in `docs/library_survey.md` (at the repository root) (SSO Discover is the first candidate, and registration in Native Access is required).
* **Intro** (`ARRANGEMENT_LEVELS`):
  * The lift for Tp 1 and 2 is 0 dB (a9t1 was −2 dB, which overdid the reduction: Tp −15.5 LU, 7 dB below the horns).
  * Hn 1 is +3 (melody), the other horns +1.5, Tb +0.5, BTb and Tu +1 dB.
  * From beat 3 of bar 3 to the end of the intro, everyone −1.5 dB (lowered over 1.5 beats). The entry of verse 1 (bar 4 beat 2.5 to bar 6) +1 dB (brought back over 3 beats).
  * Result (a9t2):
    * The intro (bars 1 to 4 and a half) is Hn −5.3, Tp −12.5, Tb −11.0, Tu −10.3 LU (A7 was −7.9 / −5.2 / −11.8 / −12.3). At bar 3, the peak, the Tp is 3 dB below the horns.
    * The whole intro is −13.0 LUFS (A7 −12.5).
    * The step from bar 4 to bar 4 and a half is 3.5 dB (A7 6.5 dB). Bars 5 to 7 of verse 1 are +0.4 to 0.9 dB over A7, and bars 8 to 16 are within ±0.7 dB.
* Overall (a9t2, no choir): −16.0 LUFS, LRA 10.2 LU, −2.6 dBTP, no clipping, left-right correlation 0.60.
* Listening: `renders/listen/A9_VCSL_Burea_organ_layered_strings.mp3`. Per instrument: `renders/listen/A9_stems/` (20 files. VPO3 and `_BBC` strings are separate).
* The current jobs and cache are A9 (`JERUSALEM_SOURCES=vpo_bbclayer JERUSALEM_ORGAN=vcslb`).

## 22. Strings, woodwinds and timpani from VSCO 2 CE, BBC layered onto the woodwinds too (A10, `JERUSALEM_SOURCES=vsco_bbclayer`)

Comments from listening (A9): "BBC strings alone lack weight and stability. I want other good string sample libraries", "The woodwinds have been far too weak all the way through A9", "From 'And did the Countenance Divine' the melody is only woodwinds, and suddenly it sounds like one sample library, weak, small and electronic".

* **VSCO 2 Community Edition** (Versilian Studios, CC0, v1.1.0. Obtained and verified by another session. `/Volumes/Logitec1TB-SSD/Music/VSCO-2-CE-1.1.0`, with `libraries/VSCO2CE` a symbolic link to it).
  `scripts/build_vsco.py` makes wrapper SFZs in `libraries/VSCO_custom/`, played in the same way as VPO3's Custom-Jerusalem (`build_midi` is unchanged).
  * Sustained notes: VSCO's dynamic layers (velocity splits) are turned into a CC1 crossfade (equal power). Two layers are CC1 72→100, three layers 60→85 and 90→112. For a key with only one layer, that layer sounds at any CC1.
    VSCO's layers are balanced on the assumption that each is given its volume by velocity (in a trial, mf→ff was inconsistent: clarinet −2.0, flute +2.0, cello +7.9 dB). So each layer is matched to the volume of the loudest layer of the same key (RMS and volume of the sustained part at 0.25 to 1.25 seconds), and the change in volume is applied only by `gain_cc1` (strings 34, woodwinds 29 dB, the same as VPO3).
    → mf→ff is +5.7 to 6.6 dB (VPO3 +5.9 to 7.0). Velocity sets the attack time (same as VPO3: strings 0.28 seconds, woodwinds 0.20 seconds).
  * Short notes (spiccato / staccato): VSCO's velocity layers are used as they are, with `gain_cc1` added.
  * Per sample:
    * The silence at the head is skipped (`offset`). It is arranged so that reaching −20 dB takes 25 ms for sustained notes and 10 ms for short notes. Before the fix, the clarinet was 83 to 93 ms (VPO3 about 30 ms) and Vn I's D4 85 ms.
    * Each is tuned from its own fundamental frequency to A = 440 equal temperament (`tune`). The fundamental frequency is found as the median over 46 ms windows. With one long window, the estimate wobbled by 17 cents due to the flute's vibrato.
    * Result: pitch within ±2 cents, attack in the same range as VPO3.
  * Timpani: VSCO's single strokes are placed up to key 59, and the real rolls (TimpaniRolls) at +24 keys. The layout is the same as VPO3, so the structure of playing trills at "note + 24" is unchanged.
  * Contrabass stays as the VPO3 section, since VSCO's is a solo instrument.
* **Combination** (`sources.VSCO_SETS` / `LAYER_SETS["vsco_bbclayer"]`):
  * VSCO is the main one: Vn I, Vn II, Va, Vc, four kinds of woodwinds, and timpani.
  * BBC SO is layered underneath: strings and woodwinds (`<stem>_BBC`).
  * The brass, organ (`vcslb`) and intro are as in A9. The process of overlapping BBC long notes onto the next note was extended to the woodwinds (`wood` in `fam`).
* **Mix** (`mix.SOURCE_*["vsco_bbclayer"]`, `SOURCE_LAYER_GAIN`):
  * The EQ for VPO3 was removed and replaced by a modest EQ for VSCO. What was removed is the high-frequency lift compensating for the muffled VPO3 (for Vn I, 3.2 kHz +2.5, 7 kHz and above +3 dB).
  * The strings layer VSCO and BBC at equal level (BBC for Vc and Cb +1.5 dB).
  * For the woodwinds, VSCO +1.5 dB, with BBC a3 layered at 0 dB (with VSCO 0 and BBC −1 dB in a10t1, the gain over A9 was only +1.0 to 1.7 LU).
  * "Countenance Divine" (bar 12 beat 2.5 to bar 16): the melody is only Clarinet 1 (Vn I and oboe rest) → Cl 1 +3.5 dB (`SOURCE_LEVEL_EDITS["vsco_bbclayer"]`; at +2 dB in a10t1 it was behind the strings).
* Result (a10t3, compared with A9, ratio relative to the whole mix):
  * Woodwinds: verse 1 −7.0 → −4.7, Countenance −5.8 → −2.8, f −11.7 → −8.4, verse 2 −11.2 → −9.1, ff −10.3 → −7.7 LU.
  * Clarinet: Countenance −6.5 → −3.6 LU (ahead of the strings at −5.2). This whole passage is +1.2 LU.
  * Strings: the ratios in the loud parts are the same (−5.9 / −5.5 / −6.4) but darker (centre frequency at f 494 → 434 Hz).
  * Brass and organ: −0.3 to 0.5 LU (because the woodwinds increased). The intro is the same.
  * Overall: −16.0 LUFS, LRA 8.4 LU (A9 10.2: the weak parts became louder), −2.4 dBTP, no clipping, spikes at 1.5 to 6 kHz 0, left-right correlation 0.62.
* Because the sequence of random numbers shifted (the number of BBC jobs for the woodwinds increased), the fine fluctuation of each part differs slightly from A9.
* Listening: `renders/listen/A10_VSCO_strings_winds_timpani.mp3`. Per instrument: `renders/listen/A10_stems/` (24 files. VSCO / VPO3 and `_BBC` are separate).
* The current jobs and cache are A10 (`JERUSALEM_SOURCES=vsco_bbclayer JERUSALEM_ORGAN=vcslb`, run `build_vsco.py` first).

## 23. "Countenance Divine" with all the woodwinds (A11)

Comment from listening (A10): "Aren't other woodwind instruments playing besides the clarinet? It's an orchestra, you know".
The woodwinds are all in, four kinds × 2 players (each VSCO + BBC). However, in Parry's score, during verse 1 (bars 5 to 19) the flutes rest throughout, and the oboes rest in bars 5 to 7 and 13 to 15. In particular, in bar 12 beat 2.5 to bar 16 the melody is only Clarinet 1.

* **`build_midi.WIND_DOUBLINGS`**: eight woodwinds play from bar 12 beat 2.5 to bar 16 beat 2.5.
  * Ob 1 is at the same pitch as the melody (the vocal part), and Fl 1 is one octave above it. The melody is E4 to B4, which is the flute's weak lowest register.
  * Ob 2 is at the same pitch as the Cl 2 harmony, and Fl 2 is one octave above it.
  * The dynamics of the added parts copy the marks of the part they double (Cl 1 / Cl 2). They do not use their own mark from before the rest (the f of the intro), and return to their own marks when the section ends.
  * Volume (`ARRANGEMENT_LEVELS`): Fl 1 −3, Ob 1 +2, Fl 2 −5, Ob 2 0 dB. With Ob −2 / −4 dB in a11t1, the Ob was −13.4 LU, 8 dB behind the clarinet. Because the melody is now doubled, the lift of Cl 1 went from +3.5 → +1.5 dB.
* **Timpani** (`build_vsco.py`): the boundaries of VSCO's dynamic layers (80 / 81 for rolls, 60 / 61 and 110 / 111 for single strokes) are crossfaded with ±10 velocity.
  The rolls in A11 straddled the boundary at velocity 70 to 88. The humanising fluctuation of just ±3 swapped weak and strong rolls, changing verse 2 by 2 LU.
* Result (a11t2):
  * "Countenance Divine" (bars 12.5 to 16.5, relative to the mix): Cl −5.4, Fl −9.3, Ob −10.0, Bn −11.7 LU. The woodwinds as a whole are −2.2 LU (A9 −5.8, A10 −2.8), ahead of the strings (−5.5).
  * The other parts are the same as A10. The timpani are −16.0 in verse 2 and −20.6 LU at ff (A9 −19.9 / −18.5).
  * Overall: −16.0 LUFS, LRA 8.4 LU, −3.1 dBTP, no clipping.
* Listening: `renders/listen/A11_full_woodwinds_Countenance.mp3`, woodwinds only: `A11_woodwinds_only.mp3`, per instrument: `A11_stems/`.

## 24. Refining against real performances (A12, `scripts/reference.py`)

Comments from listening (A11): "I want the high sounds such as the flutes to be heard properly", "The string sample library has become cleaner and weightier, but the maximum volume seems to arrive a beat late. It is probably a quirk of the sample library, so please grasp it precisely and adjust".
In addition, the user placed five reference performances in `source/audio`. All are in D major, 146 to 171 seconds, 48 kHz.

| | Recording |
|---|---|
| ref1 | BBC Proms 75 (Elgar arrangement) |
| ref2 | Classic FM |
| ref3 | Peter Breiner |
| ref4 | RPO (chorus and orchestra) |
| ref5 | RPO (Elgar arrangement) |

The recordings are copyrighted, so they are not put in the repository. `reference.py` outputs only numbers.

* **`reference.py`**: each recording is time-aligned with our mix by DTW on chroma (12 notes, 0.1 seconds), and where the beats of the score lie in the recording is found. Then, for each bar, the following are measured (`analysis/reference_<tag>.json`).
  * Tempo
  * Loudness (relative to the recording's own overall value)
  * The ratio of 2 to 8 kHz / the low frequencies to 250 to 2000 Hz
  
  Many of the recordings include a chorus, so the level difference between the parts with voices and without voices cannot be compared directly with ours, which has no chorus.
* **The nature of the string "lateness"** (at beats where the strings start a new note, the time from the onset in the recording until it reaches the maximum within the beat minus 1 dB):
  * The whole mix of a11t2 is 91 to 128 ms, the references 243 to 605 ms. Ours was of a form that "is fully sounding at the start" compared with the real ones.
  * Per instrument: brass 71 to 85 ms, VSCO strings 186 to 259 ms, BBC strings 502 to 698 ms (16 to 21 ms to −3 dB), VPO3 contrabass 399 to 645 ms.
    → Against the brass that are fully sounding at the head of the beat, the strings' maximum was more than half a beat late.
  * Causes:
    * The reference of the BBC attack correction was the level at 0.3 to 0.7 seconds, which did not compensate for the strings continuing to swell for nearly another second afterwards.
    * The weak layers of VSCO (violin, viola) have a large swell in the recording itself (12 to 14 dB below the sustained level at 0.2 seconds, 0.9 seconds to reach −1 dB). Even in the strong layer the violin takes 0.48 seconds to reach −1 dB.
  * Countermeasures:
    * `bbc.ATTACK_LONG`: the five kinds of strings are measured with 2.4-second notes, the reference is 1.2 to 2.0 seconds, and the correction length is 1.4 seconds (upper limit 8 dB).
    * `build_vsco.XF_ZONES_STRINGS`: the strings switch to the strong layer at CC1 60→84 (from mf upwards, only the strong layer).
    * `build_vsco.measure_attack` / `render.render_sfizz_lanes`: for VSCO's sustained string notes too, the swell is measured per pitch as with BBC, drawn per lane, and corrected note by note (reaching −1 dB at CC1 96, violins 350 to 515 → 105 ms).
  * Result (a12t1): VSCO strings 81 to 114 ms, BBC strings 335 to 340 ms, strings as a whole 117 to 203 ms (a11t2 248 to 263), brass 83 to 91 ms, whole mix 207 to 290 ms (closer to the references).
* **Tempo** (`build_midi.REF_TEMPO_SCALE`): the tempo for each bar is brought only halfway toward the median of the three recordings whose overall length is close to ours (ref1 / ref2 / ref4: bars 1 to 41 are 139.5 / 139.6 / 138.6 seconds). The shape within a bar (`TEMPO_ANCHORS`) is kept, and interpolation is done between the bar centres.
  * The references take a bigger breath than ours at the ends of phrases (bar 8 48.8 bpm, ours 56.4. Bar 10 50.6 / 57.0. Bar 16 52.4 / 57.7. Bar 31 50.6 / 56.6).
  * They return gradually to Tempo I in the interlude (bar 20 49.8 / 59.5).
  * The final ritenuto is broadened greatly (bar 40 31.6 / 43.2).
  * → Bars 1 to 41 went from 137.6 → 140.0 seconds (the three references are 139.2 to 139.8 seconds). Bar 20 56.2 bpm, bar 40 38.7 bpm. It can be turned off with `JERUSALEM_REF_TEMPO=0`.
* **Flutes and high woodwinds**: in a11t2 the flutes are −11.5 to −13.4 LU relative to the mix in the tutti parts, and their share of 1 to 4 kHz is 10 to 16 %.
  * VSCO Fl +3.5 dB, BBC Fl +2 dB, Ob +2 / +1 dB.
  * Fl gets +2 dB at 2.5 kHz and a +1.5 dB shelf at 8 kHz, Ob +1.5 dB at 2 kHz.
  * The hall reverberation of Fl is 0.78 → 0.6 (`SOURCE_HALL_SCALE`).
  * "Countenance Divine": Fl 1 (an octave up) −3 → −1 dB, the melody Cl 1 +2.5 dB.
  * Result (a12t2): the Fl gains +2.2 to 2.7 LU in each part (intro −11.0, Countenance −7.0, interlude −9.0, verse 2 −9.3, ff −10.4). The share of 1 to 4 kHz is 15 to 24 %. Countenance is Cl −6.8, Fl −7.0, Ob −9.0 LU.
* Overall (a12t2): −16.0 LUFS, LRA 7.5 LU (a11t2 8.4), −1.7 dBTP, no clipping, 144.1 seconds.
* Listening: `renders/listen/A12_strings_on_time_flutes_ref_tempo.mp3`, per instrument: `A12_stems/`.

## 25. Aligning the ensemble and copying phrase shaping from real performances (A13)

Comment from listening (A12): "It has become much better, but the playing technique still sounds poor". Three typical causes of programmed music sounding poor were measured.

1. **Vertical alignment (ensemble togetherness)** (`dtm/onsets.py`): for each job, the offset of the actually audible attack (the peak of the 200 to 4000 Hz spectral flux, −60 to +120 ms) from the MIDI note head is measured.
   * Median in a12t1:
     * Late: VPO3 contrabass +60, organ +45, BBC cello +44, VSCO clarinet +36 to 42, tuba +36 ms.
     * Early: trumpet −5, BBC first violin −25 ms.
   * There was an offset of about 85 ms between sections. The BBC horns and strings also have a large note-to-note scatter (interquartile range 70 to 127 ms. Part of this is the measurement being disturbed by the level fluctuation of the samples themselves).
   * → `mix.ENSEMBLE_ALIGN`: for each job, shift so that the median comes `ENSEMBLE_TARGET_MS` = 10 ms after the note head (−40 to +80 ms). This is equivalent to playing slow-speaking instruments early. The result is a median of +10 ms for all sections.
2. **Note connection**: the dip at 200 to 2000 Hz at the moment the melody note changes is −1.9 dB in a12t1 and −2.9 to −4.4 dB in the references. It is on the too-smooth side rather than choppy, so it is not changed this time.
3. **Phrase shaping**: the loudness per beat is compared with a 4-bar moving average (using the time alignment of `reference.py`).
   * The reference recordings agree well with one another in the shape per beat. Even in the interlude without voices r = 0.76 to 0.93, with a standard deviation of about 2 dB.
   * a12t1 is flat (verse 1 1.4, verse 2 0.8 dB) and the shape also differed (interlude r = 0.15 to 0.43, verse 1 0.21 to 0.42).
   * → `build_midi.REF_DYNAMICS`: for each beat, 60 % of (the median of ref1 / ref2 / ref4 / ref5 − ours) is added to the dynamics of all parts (±3 dB). The larger flow over 4 bars (section balance) is left as it is.
     After a13t1, 60 % of the remaining difference is added once more (±4 dB in total). It can be turned off with `JERUSALEM_REF_DYNAMICS=0`.
   * Result (a13t2, correlation with the references):
     * Intro 0.91 to 0.97, verse 1 0.83 to 0.92, interlude 0.78 to 0.86, verse 2 0.88 to 0.94.
     * Even with ref3 (Peter Breiner), which was not used for copying, it rose: verse 1 0.27 → 0.50, verse 2 0.60 → 0.69, interlude −0.09 → 0.27.
     * Depth of the shaping: verse 1 1.9 dB (reference 2.8), verse 2 1.3 (1.9), interlude 1.6 (2.2). The remainder was taken to be due to the chorus's articulation.
* Overall (a13t2): −16.0 LUFS, LRA 7.6 LU, −2.4 dBTP, no clipping.
* Not yet done:
  * Fine timing within a beat (stretching and shrinking beat by beat). The precision of the time alignment (0.1 seconds) is insufficient, so it was not measured.
  * Note-to-note scatter (BBC horns and strings).
* Listening: `renders/listen/A13_ensemble_together_ref_phrasing.mp3`, per instrument: `A13_stems/`.

## 26. String breaths and slurs, and the strings' timbre that got thinner since A12 (A14)

Comments from listening (A13): "It has become much better. But the strings seem to have become a little cheap (did you change anything?)", "The places of the string slurs and breaths are very important. Examine the original score and the performance examples carefully and adjust".

* **String timbre** (changed in A12 and A13): comparison with A11 (the VSCO strings Vn / Va / Vc inside the mix).
  * A13: below 200 Hz (relative to 200 to 1000 Hz) −5.4 → −6.3 dB, centre frequency 647 → 668 Hz, spikes at 3 to 8 kHz at the start of notes −2.0 → +1.8 dB.
  * For the BBC strings, spikes +0.8 → +2.0 dB.
  * There were two causes. Only the strong layer was played at mf (thin and hard), and the attack correction was lifting up to 8 dB even the bow contact (the first few tens of ms).
  * Countermeasures:
    * `build_vsco.XF_ZONES_STRINGS` returned to the same as A11 (72→100).
    * The swell correction was re-measured at mf (CC1 90), with an upper limit of 6 dB (`ATTACK_MAX_DB`). The first 60 ms is not lifted (`ATTACK_RAMP_S`; for the BBC strings also `bbc.ATTACK_LONG_RAMP_S`).
    * EQ for the VSCO Vn / Va: 2.5 to 2.8 kHz −1 to 1.5 dB, 7 kHz and above −1 dB, around 200 Hz +0.5 dB.
  * Result (a14t4): centre frequency 652 Hz (A11 647), spikes −0.1 dB, below 200 Hz −5.9 dB (A11 −5.4). The spikes of the BBC strings are +1.5 dB.
    The strings take 149 to 198 ms to reach −1 dB (A13 126 to 152, the references' whole mix 243 to 605). After correction the violins are 180 to 290 ms.
* **Slurs**: the string places marked "UNSURE" in the transcription were re-examined in the 300 dpi score.
  The slur of Vn II in bar 10 ends before the pair of eighth notes (just 2 notes. The eighth notes are a new bow) → the transcription was corrected. Vn I / Va in bars 9 to 10 and the strings in bars 17 to 20 (f accents, tenuto, the poco rit. slur) agree with the transcription.
  The way slurs are played is as before. Inside a slur there is a 70 ms overlap, and where the bow changes there is a 35 ms gap.
* **Breaths** (`build_midi.BREATHS`):
  * The end of each line of the vocal part (after a long note, where the anacrusis of the next line follows) and the same shape in Vn I in the intro and interlude, 25 places in all, were taken as phrase ends.
  * In the reference performances the 200 to 2000 Hz level falls there by a median of 4.7 to 5.7 dB (ref1 / 2 / 4 / 5). In some recordings there is a nearly silent gap of 50 to 170 ms around "time", "green", "Shine forth" and before the Allargando.
  * We treated phrase ends the same as other bow changes, 35 ms, and the dip was 3.1 dB.
  * → Parts that move on to the next note at a phrase end release the note 0.15 seconds earlier. At the 8 places where two or more recordings fall by 7 dB or more (bars 5.5, 6.67, 14.5, 15.5, 29.5, 33.5, 35.5, 37.5) it is 0.22 seconds. The BBC layer is also dropped there. It can be turned off with `JERUSALEM_BREATHS=0`.
  * Result: the median dip is 5.8 dB (references 5.2 to 5.6).
* Shaping (correlation with the references): intro 0.89 to 0.98, verse 1 0.81 to 0.91, interlude 0.77 to 0.88, verse 2 0.89 to 0.93.
  Depth of shaping: verse 1 2.1 dB, interlude 1.8, verse 2 1.4 (A13 1.9 / 1.6 / 1.3).
* Overall (a14t4): −16.0 LUFS, LRA 7.5 LU, −3.0 dBTP, no clipping.
* Listening: `renders/listen/A14_breaths_warmer_strings.mp3`, per instrument: `A14_stems/`.

## 27. Inconspicuous breaths, continuous dynamics, and moving closer to the real performances (A15)

Comments from listening (A14): "The breaths are too obvious. They can be much less noticeable. It is odd that everyone stops at once", "The dynamics are applied all at once too much. I want more continuity", "Be more conscious of reproducing the original performance data".

* **Breaths** (`build_midi.phrase_tune` / `TUNE_AT` / `BREATH_SCALE`): at a phrase end, only the parts that play that final note with the same note name as the melody (the melody and the parts that double it) stop.
  The length is 0.65 times that of A14 (0.10 seconds, 0.14 seconds in the deep places). The harmony parts stay with the usual bow change (35 ms).
  The dip at phrase ends is 3.3 dB (A13 3.1, A14 5.8, references with chorus 5.2 to 5.6).
* **Continuity of dynamics**:
  * The per-beat correction (`REF_DYNAMICS`) of A13 and A14 joined the beat centres with a polyline, and all parts moved at the same time. This is dropped in favour of a continuous curve (`analysis/ref_level_edit.json`, every 1/4 beat).
    The curve is A14's correction plus 60 % of (the median of ref1 / 2 / 4 / 5 − a14t4), smoothed with a Hann window of about 1.5 beats. This time it also includes flows larger than 4 bars (±5 dB).
  * The melody leads the shaping and the accompaniment follows gently: Vn I, Fl, Ob, Cl, Tp, Hn 1-2 at 1.0 times, the others at 0.6 times (`REF_LEVEL_LEAD`).
  * The smoothing of switches between dynamic marks went from 1/16 beat × 9 (0.56 beat) to × 17 (about 1 beat).
* **Tempo** (`REF_TEMPO_SCALE`): brought closer to the median of the three references, from 50 % to 80 %. Bars 1 to 41 are 141.7 seconds (references 139.2 to 139.8).
* Result (a15t1, compared with the median of ref1 / 2 / 4 / 5):
  * Flow of volume every 1/4 beat: correlation 0.90, deviation 2.15 dB (a14t4 0.83 / 2.61). With the individual recordings 0.79 to 0.89. Even with ref3, which was not used for copying, 0.74.
  * Volume per bar: correlation 0.95, deviation 1.0 dB (a14t4 0.87 / 1.7). Intro bars 1 to 3 are −1.8 / −0.5 / −0.4 dB (a14t4 −0.4 / +1.1 / +1.3, references −3.9 / −3.4 / −2.4).
  * Tempo per bar: correlation 0.97, deviation 1.5 bpm (a14t4 0.95 / 1.9).
  * Median change per beat: 1.17 dB (references 1.6 to 2.0, including the chorus's articulation).
* Overall: −16.0 LUFS, LRA 8.4 LU, −2.1 dBTP, no clipping, 145.9 seconds.
* Listening: `renders/listen/A15_subtle_breaths_continuous_dynamics.mp3`, per instrument: `A15_stems/`.

## 28. The sound of a concert hall (A16, `dtm/hall.py`)

Comment from listening (A15): "I would like a little more of the feeling of a performance in a hall. Can you create something like reverberation?".

* Until now: the stems were sent to three generic computed reverbs (zita) (front, middle and rear sections) and to a short early reflection. The shape of the hall, the positions of the instruments and the positions of the microphones were not considered.
  The reverberation time after the last chord of a15t1 (T20 × 3) is, at 125 / 250 / 500 / 1k / 2k / 4k Hz, 1.73 / 1.76 / 2.32 / 2.19 / 1.51 / 1.05 seconds. The mid range is long and the low range short.
  The two RPO recordings (ref4 / ref5) are 1.88 to 2.04 / 1.70 to 2.09 / 1.30 to 1.59 / 1.39 to 1.53 / 1.44 to 1.55 / 1.00 to 1.02 seconds (ref1 / ref2 could not be measured because of applause and the like).
* **`hall.py`**: a box-shaped hall of 40 m long × 28 m wide × 17 m high is assumed, and for each stem a stereo impulse response is synthesised from the seat position on the stage (`POS`) to two microphones on the audience side (`MICS`). The microphones are 1.2 m apart, 15 m from the stage wall, at a height of 4 m.
  * Early reflections: image sources of the 6 walls up to 3 reflections. The delay relative to the direct sound and 1/r, the wall reflectance, and darkening as reflections increase. The floor has a reflectance of 0.55 (because the floor reflection 3 ms later becomes a comb filter). The direct sound itself is not included (the dry stem is the direct sound).
  * Late reverberation: noise uncorrelated for each microphone is decayed with an RT60 per octave band (2.9 → 1.1 seconds from 63 Hz to 8 kHz). It is raised from beneath the early reflections.
    The amount is set by (distance / critical distance 8 m)^`DEPTH_EXP`. The farther back the instrument, the more there is (physically it is the square, but in a16t3 the woodwinds, brass and timpani were too reverberant at +6 to +8 dB, so the first power is used).
  * Adjusting the distribution:
    * In a16t1 the early reflections were strong and the late reverberation weak (after the chord at 0.6 / 1.0 seconds it was −29 / −40 dB. RPO is −22 to −25 / −33 to −35).
    * → `EARLY_GAIN` 0.35, `TAIL_GAIN` 2.8, and RT60 made about 20 % longer.
* **Mix** (`mix.HALL_MODE = "conv"`): instead of the reverb for each section, each stem goes through `hall.apply`.
  * The overall amount is `HALL_WET_DB` = −17 dB.
  * The send amount of each stem keeps only the ratio relative to the standard of that section. It is smaller for BBC / VCSL and Bureå because the recordings already contain reverberation, and the flute is closer. What had been a larger send for the woodwinds and timpani in front is now determined by distance.
  * The low-cut of the reverberation is 180 → 60 Hz (keeping the hall's low-frequency reverberation).
  * The master gets a gently sloped EQ (`HALL_MASTER_EQ`): 150 Hz −2 dB, 6 kHz and above −1.5 dB.
* Result (a16t5):
  * Reverberation time: at 125 / 250 / 500 / 1k / 2k / 4k Hz, 2.13 / 1.90 / 1.57 / 1.56 / 1.37 / 1.11 seconds (a16t4). The left-right correlation of the reverberation is 0.34 (RPO 0.08 to 0.39).
  * Amount of reverberation (wet / dry): Vn I −6.8 → −4.9, Vc −11.4 → −3.6, Fl −7.6 → −5.8, Cl −6.3 → −1.6, Hn −8.4 → −5.0, Tp −9.8 → −5.9, Timp −10.3 → −1.5, organ −8.9 → −7.2 dB. Modest in front, and more the farther back.
  * 100 to 200 Hz of the whole piece (relative to 200 to 1000 Hz): −4.8 → −6.1 dB (RPO −7.7 to −8.1).
  * Overall: −16.0 LUFS, LRA 9.0 LU, −2.5 dBTP, no clipping, left-right correlation 0.49 (a15t1 0.62).
* Listening: `renders/listen/A16_concert_hall.mp3`, per instrument: `A16_stems/` (including reverberation).

## 29. Comparing combinations of sample libraries (A17, SSO Discover, `JERUSALEM_COMBO`)

Listening feedback (A15): "There seem to be several good sample libraries, such as SSO, so I would like to combine them in various ways and try which is best."

* **Rendering SSO Discover** (`dtm/sso.py`, created by another session, "Automated rendering verification of Spitfire SSO Discover for Kontakt"; details in sections 8 and 9 of `research/kontakt_sso/REPORT.md`):
  * Kontakt 8 Player is run without a GUI, in a separate process per job (`krun.sh`), and loads the state of each instrument (`libraries/SSO_states/`, an encrypted state saved by Kontakt itself; it is tied to the license and to this Mac's authorization, so it is not put in the repository).
  * The articulation is chosen by putting a keyswitch at t = 0.
  * Sustained notes: CC1 controls the crossfade between dynamic layers and the volume (12 to 42 dB over 0→127), and CC11 controls the remaining volume. `sso.level_to_cc` turns our volume (dB re ff) into a CC1 / CC11 pair.
  * Short notes, timpani and harp: velocity selects the layer and the volume (`level_to_vel`).
  * One job takes 5 to 6 seconds (about 4.5 seconds of that is startup and loading), and one process takes about 1.4 GB. `render.py` runs 4 in parallel.
  * Limitations: there is no timpani roll (the timpani stay VSCO). The double bass attack is slow (about 230 ms). There are no section legato and no Violins 2. The horns are a2.
* **Integration**:
  * `sources.SSO_PRESET` / `SSO_BASE` / `is_sso`.
  * With `JERUSALEM_COMBO="str=sso+bbc,ww=vsco+bbc,br=sso,timp=vsco"`, for each section (strings, woodwinds, brass, timpani) you choose the main sample library (vpo / bbc / vsco / sso) and the BBC layered underneath (`+bbc`). If nothing is specified, it works as before (`SOURCE_SETS` / `VSCO_SETS` / `LAYER_SETS`).
  * `build_midi`: SSO carries the volume in dB, as BBC does (layering of long notes, the fade of the last note, merging of overlapping same notes), and finally `sources.level_points_to_sso` converts it into CC1 / CC11 and the velocity of short notes (`Job.cc_extra`).
  * `render.render_sso`: after rendering, shifts the audio earlier by `sso.advance_ms`. `calibrate.py` also measures SSO at mf.
  * `mix`: SSO stems have no EQ, no exciter, and a hall send of 0.7 times. A stem for the BBC brass layer was added.
  * Bug: when BBC was layered under SSO, the volume curve was not passed to the BBC side (CC11 stayed at 100). The LRA of a17b / a17c shrank to 4.3 to 4.5 LU, and the layered BBC was 4 to 5 dB too loud. → Fixed.
* **For a fair comparison** (`JERUSALEM_FAMILY_GAIN` in `mix.py`): the output level differs from one sample library to another. SSO brass is 6 to 9 dB quieter than BBC (BBC brass had been adding up to +5 dB in loud passages). The volume of the woodwind mix had assumed "VSCO + BBC".
  So for each combination we mix once, measure the ratios of strings, woodwinds and brass (verse 1, verse 2, ff), shift the volume per section by the difference from A16 (a16t5), and mix again.
  After this alignment the difference is 0.0 dB for all combinations.
* **Combinations** (the timpani are always the VSCO roll. Organ, hall, intro, expression and tempo are the same as A16):

| Version | Strings | Woodwinds | Brass | Alignment applied (strings / woodwinds / brass, dB) | LRA | Center frequency |
|---|---|---|---|---|---|---|
| A16 (a16t5) | VSCO + BBC | VSCO + BBC | BBC | — | 9.0 | 669 Hz |
| A17a | SSO | SSO | SSO | −2.6 / +2.3 / +0.3 | 11.8 | 638 Hz |
| A17b | SSO + BBC | SSO + BBC | SSO + BBC | −1.9 / +0.1 / +1.8 | 10.0 | 664 Hz |
| A17c | SSO + BBC | VSCO + BBC | SSO | −2.0 / −2.6 / +4.6 | 10.0 | 634 Hz |
| A17d | VSCO + BBC | SSO | SSO | −5.0 / +3.5 / +1.5 | 11.5 | 659 Hz |

  * SSO brass and woodwinds sound with real dynamic layers, so the dynamic range (LRA) is wide.
  * The overall level is around −16.0 LUFS for all of them, with no clipping.
* Listening: `renders/listen/A17a_SSO_all.mp3`, `A17b_SSO_plus_BBC_layers.mp3`, `A17c_SSO+BBC_strings_VSCO+BBC_winds_SSO_brass.mp3`, `A17d_VSCO+BBC_strings_SSO_winds_brass.mp3` (to compare against: `A16_concert_hall.mp3`).
* (At the time of the comparison, the render cache was in the A17d state, and `midi/` had no combination specified = A16. From "What was chosen" below, both are A17b.)
* **What was chosen** (2026-11-28, listening feedback): "A17b is the best."
  * The names a17a to d were registered in `sources.COMBO_PRESETS`, and `COMBO_DEFAULT` made **a17b** the default for `vsco_bbclayer`. `JERUSALEM_COMBO=none` gives the A16 sample libraries, and `JERUSALEM_COMBO=a17c` and so on give the other combinations.
  * The alignment amounts are kept per combination in `mix.COMBO_FAMILY_GAIN` (overridden by `JERUSALEM_FAMILY_GAIN`, and `""` for none).
  * A rebuild with the defaults (a17b2) was compared with A17b to check: the difference is −92 dB (maximum 0.00002), with no time offset. It is the same sound.
* **Hall sound** ("Is this assumed to be hall acoustics?"):
  * A17b has the same synthetic hall as A16 (`hall.py`, a response per seat on the stage, `HALL_WET_DB` −17).
  * SSO was recorded at AIR Lyndhurst Hall (London) and BBC SO at Maida Vale Studio 1, so the samples include the reverberation of each room. For that reason the hall send of SSO stems is 0.7 times (about −3 dB), and BBC is also kept modest with a BBC-specific factor.
  * Decay after cutting the last chord (broadband, difference from the level just before the cut):

| | 0.3 s | 0.6 s | 1.0 s | 1.5 s |
|---|---|---|---|---|
| A16 (a16t5) | −15.6 | −22.6 | −33.1 | −49.5 |
| A17b | −16.1 | −23.2 | −32.3 | −48.6 |
| Real (ref3 to 5) | −15.2 to −17.9 | −21.3 to −25.9 | −28.2 to −37.2 | −33.9 to −44.6 |

  * Reverberation time (per octave, T20 × 3): A17b is 2.75 s at 125 Hz, 2.05 at 250 Hz, 1.77 at 500 Hz, 1.62 at 1 kHz, 1.54 at 2 kHz, 1.24 at 4 kHz. The real ones (ref4 / ref5) are 1.9 to 2.0 at 125 Hz, 1.3 to 1.6 at 500 Hz, 1.4 to 1.5 at 1 kHz. A16 is 2.25 s at 125 Hz.
  * The amount of reverberation up to 1 second after the cut is within the range of the real recordings. At 1.5 seconds it is 4 to 15 dB lower than the real ones (the real recordings also contain audience and venue noise, so part of the difference may be that).
  * Only in the bass (125 Hz), the room sound of SSO and the synthetic hall overlap, and it is 0.7 to 0.8 s longer than the real ones.

## 30. Bass weight and the presence of the high notes at climaxes (A18)

Listening feedback (A17b): "The weight of the bass and the occasional presence of the high notes are still slightly weak."

* **What was measured** (using the beat mapping of `reference.py a17b`, the octave bands for each section were compared, as a ratio to 250 to 2000 Hz, with the median of the 5 real recordings. Many of the recordings include a choir, so the bars without singing (bars 1 to 3, 21 to 22, 40 to 41) are mainly looked at):
  * 125 Hz (the body resonance of cellos, double basses and low brass): 1 to 4 dB lower than the real ones in bars without singing. The master 150 Hz −2 dB that was added for A16 (A16 had about 3 dB more than the real ones at 100 to 200 Hz) was too strong for SSO.
  * Below 45 Hz: in the real ones this rises to −11 to −26 dB in the final climax (bars 40 to 41) (−32 to −36 in the intro). A17b stayed at −44 dB. The organ pedal is at the same pitch as the bass line (D2, 73 Hz), and nothing was sounding below that.
    (With an 8192-point FFT, leakage from 45 to 60 Hz made 22 to 44 Hz look more than 10 dB higher. It was measured again with 32768 points.)
  * Above 6 kHz: in the soft passages (verse 1) it is the same as the real ones. In the loud passages it is 5 to 8 dB lower than the real ones (ff in verse 2) and 10 to 16 dB lower (the ending).
    * The SSO violins are 4 dB darker than the VSCO violins of A16 (in the loud bars, 6 to 16 kHz relative to their own 250 to 2000 Hz, −31.6 / −27.3 dB).
    * BBC Discover does not change timbre with dynamics.
    * Because the main brass of A17b is SSO, the dynamics-dependent brightness that had been applied to BBC brass (`BRASS_DYN_BRIGHT`) was no longer applied (the BBC layer is `*_BBC`).
  * The automatic correction of the whole mix (`match_eq`) was stuck at the +4 dB limit in the lows (31.5 to 160 Hz) and the highs (4 kHz and above).
* **Bass**:
  * `mix.COMBO_HALL_MASTER_EQ`: for a17b, the master 150 Hz −2 dB is dropped (the 6 kHz −1.5 dB is kept).
  * `organ.py`: a Bureå Subbas 16' is added to the pedal one octave lower (`org_burea_sub_ped`, `shift=-12`: the key = the bass note, sounding at D1, 37 Hz). It enters only in the loudest passages (+5.5 to +7 dB above mf on the pedal volume curve, `reg`). This is the same as an organist adding the lowest stop on the full organ. Since it is a stopped pipe, it does not beat against the VCSL 16' or the Basun.
  * For the volume, a18t1 (−3 dB relative to the pedal) gave −44 → −31 dB below 45 Hz in bars 40 to 41. So it was set to +3 dB, placing it at the lower end of the real range (about −25 dB).
    This band in the real recordings also contains unpitched low sounds (percussion and venue sound), so nothing more was added.
* **High notes** (`mix.SSO_DYN_BRIGHT`, `climax_curve`):
  * a18t1: brightened by the volume of each part (`dynamic_brightness`, the top 15 dB). In loud passages, −5.1 / −8.0 → −3.7 / −5.2 dB (8 / 16 kHz, difference from the real ones). But verse 1 also became brighter (+1.6 / −0.7 → +3.3 / +2.2).
  * a18t2 (top 9 dB only) was the same. The loudest point of a part is not necessarily the climax of the piece (for the flute it is "Countenance Divine" in verse 1, for the brass it is the intro).
  * a18t3: the brightness is decided by the volume of the whole orchestra. It is 1 at the p95 of the whole-orchestra volume measured every 0.4 seconds, and 0 at 6 dB below that (`CLIMAX_RANGE_DB`). Following that curve, the region above each part's fc is raised by up to +max_db.
    * Strings: Vn I +8, Vn II +7, Va +4 (the BBC layer +7 / +6 / +4)
    * Flute: +5 (BBC +4)
    * BBC brass layer: +3.5 to +6
* **Result** (a18t3, difference from the real ones, 8 / 16 kHz):

| Section | A17b | A18 |
|---|---|---|
| Verse 1 (9 to 16) | +1.5 / −1.0 | +1.4 / −0.9 |
| ff of verse 2 | −5.0 / −8.0 | −2.9 / −3.9 |
| Ending (40 to 41) | −10.1 / −16.1 | −7.0 / −11.2 |
| Interlude (21 to 22) | −4.2 / −6.0 | −3.2 / −3.7 |
| Intro (1 to 3) | +2.3 / +0.6 | +3.0 / +2.5 |

  * 125 Hz: in bars without singing, −3.4 to +0.1 → −1.5 to +1.6 dB.
  * Below 45 Hz: in the ending −33.2 → −13.3, in the ff of verse 2 −19.3 → −6.1 dB (difference from the median of the real ones).
  * Overall: −16.0 LUFS, LRA 10.0 → 9.8 LU, peak −1.9 dBFS, the limiter is not working. The section ratios stay the same as A16 (within 0.1 dB). The decay of the hall sound is also unchanged.
* Listening: `renders/listen/A18_low_weight_high_presence.mp3` (to compare against: `A17b_SSO_plus_BBC_layers.mp3`).

## 31. Adding orchestral colour (A19, `scripts/colour.py`)

Listening feedback (A18): "Try adding various instruments that appear in an orchestra at suitable places, for example cymbals on the last chord."

Instruments that are not in Parry's score were added as part of the arrangement (treated the same as the organ and tuba in A5; Elgar's 1922 arrangement also adds organ, tuba, brass and harp). The only material that decides the notes is the chords and climaxes of the score itself.

| Instrument | Sample library | Where it enters |
|---|---|---|
| Piccolo | SSO Discover | The last verse (bar 35, beat 2.5 to the end). It doubles the melody of Fl 1 one octave higher. Above D7 it is at the same pitch as Fl 1 (the SSO piccolo does not sound above D7: in a19t1, 100 and above is −43 to −91 dB) |
| Harp | SSO Discover | Verse 1 (bars 5 to 16): an arpeggio at the start of each bar and on each beat where the chord changes. The chord is built from the notes the parts other than the melody are sounding on that beat (at the start of a bar, the bass plus the top 4 notes; on other beats only the top 3 notes, 3 dB quieter). A D major glissando (D3→D6) at the end of the interlude (bar 23, beat 1→2). A big chord at the climaxes (36.1, 41.1) |
| Suspended cymbal | VSCO 2 CE | A crescendo roll, placed so that it peaks at the beat start of 3.1 (ff of the intro), 17.1 (f at "And was Jerusalem"), 22.1 (ff of the interlude), 36.1 (ff at "Till we have built") and 41.1 (the end). At the end it is Long (7.2 seconds, together with the timpani roll from bar 39) |
| Crash cymbals, bass drum, triangle | VSCO 2 CE | 36.1 and 41.1 |
| Tam-tam | VSCO 2 CE | 41.1 (soft, under the last chord) |
| Tubular bells | VSCO 2 CE | D5 and A4 at 41.1 (the last chord is D major. 36.1 is E minor, so no bells there) |

* The percussion plays VSCO 2 CE samples through 2 small SFZ files (`libraries/VSCO_custom/vsco_perc.sfz` and `vsco_bells.sfz`, written by `colour.write_sfz` at every build). The dynamic layer is chosen by velocity.
* What is sounding at the cut of the last chord is stopped together with the orchestra (decays of 1.2 seconds for the cymbals, 2 seconds for the tam-tam, 2.5 seconds for the bells. Changed in A20: section 32).
* Peak position of the suspended cymbal: for Short, in a19t2 it peaked 0.1 seconds earlier than the beat start → corrected from 1.53 to 1.43 seconds (±5 ms in a19t3).
* Mix: new stems Piccolo (next to the flute), Harp (behind the first violins, left) and Percussion (next to the timpani). `hall.POS` has the same positions. The stem volumes all remain at 0 dB.
* With `JERUSALEM_COLOUR=0` it returns to the A18 instrumentation without these.
* **Measured results** (a19t3):
  * Volume of each stem relative to the whole mix:
    * Harp: −13.2 LU in verse 1 (about the same as the violas, −14.2), −10.5 LU in the interlude (glissando).
    * Piccolo: −16.2 LU in the last verse (flute −15.6).
    * Percussion: −16.9 LU for 1.5 seconds from 36.1 (it takes up 81 % of 6 to 16 kHz). −11.8 LU for 2.5 seconds from 41.1 (58 %).
  * The difference from the real ones at 8 / 16 kHz in the ending (bars 40 to 41): −7.0 / −11.2 → −5.8 / −6.4 dB.
  * Overall: −16.0 LUFS, LRA 9.8 → 9.6 LU, peak −1.9 dBFS. The ratios of strings, woodwinds and brass stay the same as A16.
* Listening: `renders/listen/A19_orchestral_colours.mp3` (to compare against: `A18_low_weight_high_presence.mp3`).

## 32. Cymbal tail, the horn at "Countenance Divine", and the high strings (A20, A20b)

Listening feedback (A19): "What are you using for the strings? Don't they sound a bit cheap?" "Of the added instruments, are those that were not originally recorded in a hall, as BBC was, given the hall treatment?" "The cymbal sounds like a 'pang' with no tail." "At places like 'And did the Countenance Divine', the horns could support the melody more. What are the horns doing now?"

* **Hall treatment**: all stems get the hall sound of `hall.py`. For sample libraries whose recordings already contain room sound, the send is reduced (BBC SO 0.5 times, SSO 0.7 times, real organ). VSCO 2 CE (including the percussion) is not reduced. The percussion is next to the timpani (back of the stage), with reverberation / direct sound −1.0 dB (a19t3).
* **Cymbal**:
  * Cause 1: the VSCO crash cymbals (cymbal-crash1) are at −35 dB 1 second after the hit and −52 dB at 2 seconds in 5 to 16 kHz (the mallet-struck suspended cymbal susCymb1-hit is −13 / −24 dB).
  * Cause 2: at 36.1 the sound was stopped at 4 seconds (the roll too was 3 seconds after its peak). The hall's 8 kHz reverberation is only 1.1 seconds, so the reverberation cannot make up for it either.
  * Result (a19t3): the percussion's 5 to 16 kHz was 12.4 / 20.3 dB below the whole mix's 5 to 16 kHz at 1 / 2 seconds from 36.1, and was buried in the orchestra.
  * What was fixed (`colour.py`):
    * With every crash cymbal, a mallet-struck suspended cymbal (a second player) is layered (`RING`, the fff layer, +6 dB).
    * Struck instruments are not stopped but allowed to ring out (l.v., 9 seconds). The roll lasts 7 seconds from its peak.
    * At the cut of the last chord, they are stopped slowly (cymbals 3 to 3.5 seconds, triangle 2.5 seconds, bass drum 1.5 seconds, tam-tam 5 seconds, bells 4 seconds).
  * Result (a20t2): the percussion's 5 to 16 kHz relative to the whole mix's 5 to 16 kHz.
    * 36.1: −1.6 / −6.9 / −16.7 dB after 1 / 2 / 3 seconds (a19t3 −12.4 / −20.3 / −29.5).
    * 41.1: −1.9 / −8.9 / −20.8 dB (−6.7 / −16.0 / −29.6).
    * a20t1 (the layered cymbal at its recorded volume, with the f layer at 36.1) gave −9.5 / −17.8 dB, which was not enough.
* **Horn**:
  * Parry's score: in bars 12 to 16 ("And did the Countenance Divine / Shine forth upon our clouded hills"), Hn 1 is a p inner voice, not the melody. Hn 2 has only a few notes, and Hn 3 and 4 rest. The melody is Cl 1 plus Ob 1 (in unison) and Fl 1 (one octave higher) added in A11.
  * In our arrangement the horn plays the melody in 3 other places (Hn 1):
    * The intro: one octave below the trumpet.
    * Bar 16, beat 2.5 to bar 20 ("And was Jerusalem builded here").
    * Bar 22, beat 2.5 to the end.
  * What was fixed: from bar 12 beat 2.5 to bar 16 beat 2.5, Hn 3 doubles the melody in unison (E4 to D5, `build_midi.WIND_DOUBLINGS`). The dynamics follow Cl 1. Hn 1 stays as Parry's inner voice. When building the harp chords, Hn 3 in this section is excluded as melody (`colour.MELODY_SPANS`).
  * Volume (12.2.5 to 16.2.5, relative to the whole mix):
    * a20t1 (+3 dB): Hn −5.0 LU, Cl −8.0 LU. The horn became the leading voice.
    * a20t2 (−1.5 dB): Hn −6.6, Cl −7.4, Fl −7.1, Ob −11.4 LU (a19t3: Hn −11.3, Cl −6.7).
  * The section's volume went from −18.9 → −18.2 LUFS. The brass ratio in verse 1 (bars 8 to 16.5) is +4.5 dB. Verse 2 and the ending are unchanged.
* **Strings** (A17b):
  * Sample libraries: under the Violins / Violas / Celli / Basses of SSO Discover (sustained and short notes), the Violins 1 / Violins 2 / Violas / Celli / Basses of BBC SO Discover are layered.
  * Both are the free Discover versions. They have no section legato (the connection between notes is made by layering and attack control). There are few dynamic layers and few repetition variations, and the microphone position is fixed to one. SSO has no Violins 2, so Vn II is also the same sound as Vn I (they overlap at the same pitch for only 4 seconds).
  * A possible factor on our side: the climax brightness of A18 (`SSO_DYN_BRIGHT`). The 8 to 16 kHz of Vn I in bars 36 to 41 (relative to 250 to 2000 Hz) is −29.0 dB (A17b −35.3, VSCO of A16 −33.7). It is the bow-noise band, so it can sound hard and thin.
  * **A20b**: a version with the strings' part halved (`JERUSALEM_STR_BRIGHT=0.5`, `mix.STR_BRIGHT_SCALE`). Vn I in bars 36 to 41 is −21.5 / −32.5 dB at 4 to 8 / 8 to 16 kHz (A20 −19.5 / −29.0). Part of the climax highs is taken over by the cymbals and piccolo. The default stays at 1 (A20).
  * A free string library with real legato is Muse Strings (Muse Sounds; the mechanism for rendering with MuseScore is in `muse.py`). But this Mac has only an empty folder. The Muse Hub sign-in host auth.musehub.com returned a certificate for a different name (`*.azurewebsites.net`) again on 2026-11-28, and it remains unusable (section 13.1).
* Overall:
  * a20t2: −16.0 LUFS, LRA 9.5 LU, peak −1.4 dBTP.
  * a20t2b: −16.0 LUFS, LRA 9.6 LU, peak −1.4 dBTP.
* Listening: `renders/listen/A20_cymbal_ring_horn_tune.mp3`, `A20b_softer_violin_top.mp3` (to compare against: `A19_orchestral_colours.mp3`).

## 33. Making legato from libraries without legato, percussion reverberation, and the horn one octave lower (A21, A21g)

Listening feedback (A20): "I still mind the lack of legato. Is there a way to make legato even with libraries that have no legato? Please research and experiment." "A20b is good too, but I think A20 is fine." "The percussion could have a bit more hall reverberation." "Could the horn go one octave lower and loud? Would that be strange for a horn?" "In the strings at the end, 'B D G F♯ E F♯', the 'G F♯ E' sounds as if it has staccato; it should be a bit softer. It stands out a little."

* The emphasis of the high strings stays as in A20 (`JERUSALEM_STR_BRIGHT=1`).

### 33.1 Legato (`build_midi.LEGATO_*`, `render.legato_gain` / `legato_mix` / `glide_lane`)

* What was researched: the common way to make legato from a library with no legato recordings is to use a script to play the next note "from the middle of the sample" and crossfade it with the previous note (HISE "Synthetic Legato": a shift of the sample start position + crossfade + pitch glide; "Sample offset" in Arctic Strings and others). The Discover versions of SSO and BBC SO cannot be modified inside the plug-in, so the same thing is done outside the rendering.
* Until now (A20): the next note within a slur was simply played overlapping the previous note by 70 to 120 ms. The bow attack could be heard at every new note.
* The method of A21 (strings only: SSO main and BBC layer):
  * A note continuing from the previous note in a slur starts sounding `LEGATO_PRE_S` = 0.45 seconds earlier, in a separate lane (`render.split_lanes`). Until the join its volume is 0, so the attack cannot be heard.
  * Around the join T (T − 30 ms to T + 90 ms), an equal-power crossfade with the previous note is made. The previous note is extended until T + 0.25 seconds.
  * At the join, 30 to 120 ms before it in the previous note and 0 to 100 ms of the new note are compared, and the volume of the new note is matched to the previous note (−2 to +4 dB). This correction is held for 0.1 seconds and then returned over 0.3 seconds.
  * The window is moved later within the lane audio by the amount of the post-render advance (SSO 75 ms, BBC 80 ms).
  * `JERUSALEM_LEGATO=0` returns to the A20 way of playing.
* Experiments:
  * a21t1 (0.25 seconds before instead of 0.45): the hidden note had not yet grown fully. A long SSO note settles in 0.4 to 0.5 seconds. In Vn I, right after the join it was 2.6 dB quieter than the previous note, and the median of the dip was −5.4 dB (A20 −2.3). → Extended to 0.45 seconds, and a volume-matching step was added.
  * a21t2: in the BBC layer, the hidden note sometimes dropped out entirely (4 places in vn1, 14 in vn2, 5 in vc). All of them were the lane rendered first in the job. They sound if played again, so the plug-in is not keeping up with loading from disk (it goes silent where the preloaded part is used up). → For each lane, notes that drop by 15 dB or more after the first 0.5 seconds are searched for, and if found it is rendered again (`render.dropouts`, up to 6 times). It did not happen in a21t3. It was not present in the A20 rendering.
  * a21t3: even in sfizz, the crash cymbals of the last chord (cym.1 at 41.1) went silent once. → `hint_ram_based=1`, which loads the samples into RAM, was put in the VSCO SFZ (percussion, bells, the wrapper of `build_vsco`). In addition, if the 1 second from the start of a note is silent, it is rendered again (`render.silent_notes`).
* Result (a21t5, median per join, A20 → A21):
  * The jump of 2 to 8 kHz at the start of a new note (80 ms, relative to the following 150 to 300 ms):
    * Vn I: +1.4 → +0.2 dB (BBC +1.0 → −0.1).
    * Vn II: +1.4 → −0.1 dB (BBC +1.7 → +1.0).
    * Va: +1.5 → −0.3 dB (BBC +3.1 → −1.3).
    * Vc: +1.4 → −0.5 dB (BBC +3.9 → +0.3).
    * Cb: BBC +2.0 → −0.8 dB.
  * Volume dip (20 ms RMS, relative to the average before and after): −2.9 to −5.1 dB. A20 was −1.9 to −8.4 dB. With the same way of measuring, the middle of an unchanging sustained note is −2.5 to −4.2 dB.
* **A21g**: a version that also glides the pitch at the join (`JERUSALEM_LEGATO_GLIDE=0.35`, portamento).
  * The new note starts from a point shifted 35 % of the pitch difference toward the previous note, and settles to the correct pitch within the crossfade (about 90 ms). The previous note, while fading out, moves the same amount toward the next note. Leaps larger than 7 semitones are not glided.
  * It is done by resampling with a time-varying read speed (Catmull-Rom interpolation). With a sine wave, it was confirmed that 64 starts from 62.6 and reaches 64.00 at T + 90 ms, with constant volume.
  * The lane audio is kept in `_render_cache.nosync/legato_lanes/`, so `render.py --relegato` can rebuild only the way of joining without playing the plug-in again.

### 33.2 Other points

* **The last "G F♯ E"** (bar 40: in Vn I, a G5 tenuto and dotted staccato sixteenth notes F#5 and E5. Fl and Picc are the same):
  * Bar 40 is ritenuto (37 to 50 bpm, a sixteenth note is about 0.4 seconds), yet it had been played with short-note samples. It was 4 dB louder than the surrounding notes in Vn I and 7 to 8 dB in Fl.
  * → The dots there are played as portato (sustained notes with a small gap, `RIT_PORTATO_BARS`), and the 3 notes of Vn I, Fl and Picc are −1.5 dB.
  * Result: relative to the chord at 40.1, F# of Fl +1.4 → −4.2 dB, E −0.9 → −6.8 dB, F# of Vn I −8.9 → −9.9 dB.
* **Percussion hall**: the hall send is +4 dB for the percussion and +2 dB for the timpani (`mix.HALL_SEND_DB`). Reverberation / direct sound goes from −1.6 → +2.2 dB for the percussion and −1.5 → +0.5 dB for the timpani.
* **Horn** ("Countenance Divine", 12.2.5 to 16.2.5):
  * Hn 3 plays the melody not in unison but one octave lower (E3 to D4, the middle range where the horn sounds richest). It sits under the woodwinds' unison and octave above.
  * For the volume, CC1 / CC11 of the SSO horn reached the upper limit (127) and could not get any louder (even a +5.5 dB lift gave the same −6.7 LU as +3 dB). → A post-gain applied to the audio after rendering was added (`build_midi.POST_GAIN_EDITS`, `Job.gain_curve`). Lift +3 dB, post-gain +5 dB.
  * Result: Hn −4.6 LU, Cl −8.1, Fl −7.9, Ob −12.2 LU (a20t2: Hn −6.6, Cl −7.4). The section's volume goes from −18.2 → −17.6 LUFS.
* Overall:
  * a21t5: −16.0 LUFS, LRA 9.4 LU, peak −1.3 dBTP.
  * a21t5g: −16.0 LUFS, LRA 9.5 LU, peak −1.3 dBTP.
  * Instrument group ratios relative to A20: verse 2 and the ending are within ±0.2 dB. Verse 1: brass +2.4 dB (horn), strings and woodwinds −0.5 dB.
* Listening:
  * `renders/listen/A21_legato_strings.mp3`, `A21g_legato_glide.mp3`.
  * `A21_legato_compare_bars4-12.mp3`: bar 4 beat 3 to bar 12 (the first half of verse 1), in the order A20 → A21 → A21g.
* Listening feedback: "A21g is wonderful" → the pitch glide of 0.35 was made the default (`render.LEGATO_GLIDE`).

## 34. Researching methods for making an orchestra in a DAW, and trying those still applicable (A22)

Request: "Please research a full range of methods, such as tips for actually making an orchestra with DTM, and try any that still seem applicable."

### 34.1 Methods researched, and their status in this production

Sources: Production Expert, Ask.Audio, Sonarworks, Soundfly (Flypaper), Sound on Sound (the Sampled Orchestra series), the Native Instruments blog, the Orchestral Tools help, VI-Control, the Steinberg forum, Mix and others (mainly practitioners' articles and forums, not an established standard).

| Method | In this production |
|---|---|
| Dynamics by CC1 (crossfade of layers whose timbre changes), volume by CC11 | Done (SSO: `sso.level_to_cc`; BBC: CC11 and climax brightness) |
| Compensate the delay of the note start by advancing it (negative track delay) | Done (`bbc.advance_ms`, `sso.advance_ms`, aligned with `onsets.py`) |
| Humanize the timing. Stagger chords slightly, give each part a habit of lateness | Done (`HUMAN`, 4 to 8 ms stagger in chords, the second player a little late with ±4 cent) |
| Vary the tempo (rubato), broaden at phrase ends | Done (tempo copied from real performances, A12, A15) |
| Put breaths in the winds | Done (`BREATHS`, A14, A15) |
| Legato: slight overlap of notes, crossfade, glide | Strings are in A21g. **Woodwinds and brass are this time (A22)** |
| Do not hold long notes at the same volume. Swell within the phrase | Done (continuous dynamics copied from real performances, swells within slurs, a 0.21 Hz fluctuation) |
| Do not cut the final note abruptly. Do not swell it | Done (settled by −5 dB over the last 0.6 seconds, release) |
| Drive vibrato with a CC (applied later on long notes, deeper for the melody) | **Tried → not used** (34.2) |
| Layer several sample libraries and blend them with EQ | Done (A17b: SSO + BBC, EQ per stem) |
| Reverberation per instrument position. Depth by early reflections. Cut the lows of the reverberation | Done (`hall.py`, `HALL_RETURN_EQ` 60 Hz) |
| Keep compression modest | **Checked → unchanged** (34.2) |
| divisi (playing the chord split among players) | Each note of a chord is simply lowered by 10·log10(n)·0.6 dB. The Discover versions have no divided sections |
| Mix microphone positions | The Discover versions have only one mix. Not possible |
| Add reverberation with impulse responses measured in real halls | Not yet. Needs a download (34.3) |
| Put the second violins on the right (antiphonal seating) | Not yet. Currently both first and second are on the left (34.3) |

### 34.2 What was tried

* **Vibrato (CC21 of SSO)**:
  * Until now CC21 had never been sent. Measuring showed that the unsent state was the same as CC21 = 127 (the deepest). Both strings and woodwinds had been in deep vibrato all the time. The horn a2 has no vibrato control.
  * How CC21 acts (Violins A4, CC1 90, `scratchpad/vib`):
    * Vibrato depth (standard deviation of pitch): 3.0 cent at 127 to 112, 2.7 at 100, 1.2 to 1.7 at 88 and below, 0.8 at 0.
    * Volume: relative to 127, −3.7 dB at 100, −6.7 to −7.2 dB (a trough) at 48 to 88, −3.8 dB at 0. The center frequency also moves, between 758 and 883 Hz.
    * Celli and Flute have the same shape (the troughs are −8 dB and −7 dB).
  * Applying vibrato later in the middle of a long note passes through this trough. The volume and timbre fluctuate, so it is not used. CC21 stays at 127.
* **Compressor**: the LRAs of the 5 real performances are 10.0 / 9.4 / 18.4 / 9.7 / 10.6 LU (ref3 is a quiet recording at −22.9 LUFS). Ours is 9.4 to 9.5 LU, within the same range as the other 4. The light compressor on the stems (ratio 1.5 to 1.8) is kept.
* **Woodwind and brass legato (A22)**:
  * The same method as in 33.1 is used for woodwind and brass slurs (`LEGATO_FAMS`. `JERUSALEM_LEGATO_FAMS=strings` gives A21g).
  * Settings per instrument group (`render.LEGATO_FAMILY`):
    * Woodwinds: crossfade from T − 20 ms to T + 50 ms, no pitch glide. In woodwind slurs the pitch moves cleanly and quickly.
    * Brass: T − 30 to T + 70 ms, glide of only 15 % of the pitch difference (the note changes with the lips).
    * Strings: as in A21g (T − 30 to T + 90 ms, 35 %).
  * Targets: Cl 1 55 places, Bn 1 40, Cl 2 33, Hn 2 31, Ob 1 28, Bn 2 27, Hn 1 15, Fl 1 11, and others.
  * Result (a22t1, the jump of 2 to 8 kHz at the start of a new note, median, A21g → A22):
    * Ob 1: +4.7 → +0.2 dB (BBC +4.8 → −0.3).
    * Cl 1: +2.3 → +1.4 dB (BBC +4.4 → +0.1).
    * Bn 1: +3.3 → 0.0 dB (BBC +5.5 → −0.5).
    * Hn 2: +4.8 → −0.1 dB (BBC +4.4 → +2.2).
    * Hn 1: +4.0 → −0.4 dB.
    * Fl 1: +0.5 → −0.6 dB.
  * The volume dip is −1.8 to −6.2 dB (A21g −1.8 to −6.9). Only Bn 1 became deeper, −3.7 → −5.9 dB.
  * Re-rendering never happened this time.
* Overall (a22t1): −16.0 LUFS, LRA 9.4 LU, peak −1.3 dBTP. The instrument group ratios relative to A21g are within ±0.2 dB.
* Listening: `renders/listen/A22_wind_brass_legato.mp3`, `A22_wind_legato_compare_bars8-17.mp3` (bar 8 beat 3 to bar 17 beat 2.5, in the order A21g → A22).

### 34.3 Not yet tried

* **Impulse responses of real halls**: OpenAIR and others publish ones measured in real concert venues. A download is needed.
* **Antiphonal seating**: placing the second violins on the right. British orchestras in the time of Parry and Elgar usually used this layout. Currently both first and second are on the left.

## 35. Swapping the roles of SSO and BBC for the violins and brass (A23a to c, mix only)

Listening feedback (A22): "I wonder about the SSO violins. I would like to hear a pattern reversed from BBC." "I would also like to hear the horns and so on done with BBC."

* In the current mix (a22t1, the whole piece, LU relative to the whole mix), SSO and BBC were already sounding at about the same loudness. The difference between main and layer is not in volume but in processing (SSO: no EQ, hall send 0.7 times; BBC: brightness EQ, send 0.5 times).

| | SSO | BBC |
|---|---|---|
| Vn I | −13.7 | −14.1 |
| Vn II | −15.2 | −15.7 |
| Va | −16.8 | −14.4 |
| Vc | −17.1 | −14.4 |
| Cb | −17.4 | −16.1 |
| Hn | −10.8 | −8.9 |
| Tp | −14.7 | −6.0 |
| Tb | −11.9 | −10.5 |
| Tu | −14.1 | −13.4 |

* The volume of each stem can now be added from outside (`JERUSALEM_STEM_GAIN="Violins_I=-4.16,Violins_I_BBC=+2.24"`). In every version, the volume of the whole section is kept as in A22 (±0.1 LU).
  * **A23a**: for the violins (Vn I, Vn II), BBC is the main. SSO is layered 6 dB below it.
  * **A23b**: the violins are BBC only. The SSO violins are not played (`--exclude Violins_I,Violins_II`, BBC +3.2 / +2.4 dB).
  * **A23c**: in addition to A23a, the horns, trombones and tuba also have BBC as the main, with SSO 6 dB below. The trumpets are left as they are, since BBC is already 8.7 dB above.
* Overall: all of them are −16.0 LUFS, LRA 9.3 LU, peak −1.3 dBTP.
* Listening:
  * `renders/listen/A23a_violins_bbc_main.mp3`, `A23b_violins_bbc_only.mp3`, `A23c_violins_brass_bbc_main.mp3`.
  * `A23_violins_brass_bbc_main_compare_intro.mp3`: the intro (bars 1 to 4), in the order A22 → A23a → A23b → A23c.

## 36. BBC as the main, evening out the loudness steps by pitch, the entry of "Countenance", and a real hall (A24, A24m)

Listening feedback (A23):
* "BBC as the main is better. But the dynamics seem less stable than with SSO. What do you think?"
* "When it goes into 'And did the Countenance', in 'E E F♯ G', only the E sounds strong, with various sounds coming in. Verse 2 is all natural. What is the cause?"
* "Try using real free data (the sound of a hall)."

A23c (BBC as the main for the violins, and for the horns, trombones and tuba) was made the default (`mix.COMBO_STEM_GAIN`).

### 36.1 Why the BBC dynamics sound unstable: loudness steps of the samples by pitch

* Fluctuation within a note (in places where no new note enters, the spread of the 50 ms volume from its 0.6-second average): BBC 1.45 to 2.21 dB, SSO 1.09 to 1.80 dB. The 5 to 95 % range of Vn I is 8.0 dB for BBC and 5.4 dB for SSO.
* The spread of the loudness of each note (the sustained-part volume minus the intended volume 20·log10(CC11)) (a23c):
  * Vn II BBC 3.86 dB, Vc BBC 3.81 dB.
  * The spread of the differences between adjacent notes: 4.5 to 4.8 dB.
* Cause: even when played with the same CC, the Discover samples have loudness steps at boundaries every few semitones.
  * The notes used in the piece were played one by one and measured (`scratchpad/pscan.py`, one at a time in sequence. When played in parallel, BBC dropped notes and could not be measured).
  * BBC Vn II: G#3 to C#4 is +3 to +4 dB, D4 to G4 is −7 to −8 dB (12 dB between C#4 and D4).
  * The spread by pitch (standard deviation): BBC 1.4 to 4.5 dB (Vn II 4.5, Va 3.6, Cb 3.7), SSO 1.9 to 3.9 dB.
* Countermeasure:
  * Using the measured table (`analysis/pitch_levels.json`, 28 timbres), a gain is applied lane by lane to the section of each note to cancel the steps (`render.pitch_gain`, up to ±8 dB). For BBC it applies to all long notes; for SSO, to the jobs rendered by lane (the legato jobs, and long notes that are in the table). It can be removed with `JERUSALEM_PITCH_EVEN=0`.
  * After the evening-out, the level of each stem was returned to A23c (Vn II BBC −2.3 dB, Va BBC +1.8 dB, and so on; `COMBO_STEM_GAIN`).
* Result (a23c → a24t5):
  * The spread per note: Vn I BBC 2.25 → 1.98 dB, Vn II BBC 3.85 → 1.31 dB, Va BBC 2.43 → 1.67 dB, Vc BBC 3.83 → 2.12 dB.
  * The difference between adjacent notes: Vn II 4.53 → 1.73 dB, Vc 4.76 → 2.91 dB.
* Found along the way:
  * SSO Discover does not sound notes outside `sso.RANGE` (silent when measured). Bassoon B3 (59) and above, tenor trombone D4 and above, horn C#5 and above, tuba E1.
  * There, only the BBC layer had been sounding. → For those notes, the BBC layer is raised by +2.5 dB for woodwinds and +1 dB for brass and strings (`render.range_fill_gain`).

### 36.2 The entry "E" of "Countenance"

* At bar 12 beat 2.5 ("And"), the following three overlapped.
  1. The overall lift (since A2, +3.5 dB and +1.0 dB). It was also applied to the last eighth note of the slur (C#4 / A3) in Vn II and Va, which end the phrase there.
  2. The C#4 of BBC Vn II is on the upper side of the step in 36.1 (12 dB louder than the preceding D4). In a23c, at the first "E", Vn II was −3.6 dB and the melodic Cl was −5.2 dB (relative to the mix at bar 12 beat 3.5), so Vn II was louder than the melody.
  3. The woodwind doublings (Fl one octave higher, Ob, Fl 2 and Ob 2) and Hn 3 one octave lower all entered together from this note.
* In the same place of verse 2, none of these is present.
* What was fixed:
  * The lift is as before. But it is not applied to those eighth notes of Vn II and Va (cancelled by −4.5 dB).
  * The doublings and Hn 3 enter from 13.1 ("Coun-"). The entry "And did the" is Cl 1 only, as in Parry's original.
  * The doublings enter 4 dB lower at 13.1 and reach their original level by 13.3. The lift and post-gain of Hn 3 also grow over 13.1 to 13.2.
  * Experiment: a24t1 delayed the lift itself to 13.1. The entry dropped by 5 dB and jumped +4.8 dB at 13.1, so it was dropped.
* Result (a24t5, relative to the mix at 12.3.5):
  * The first "E": Vn II −9.0 dB, Cl −4.2 dB.
  * The mix at 13.1 is +3.9 dB (the clarinet itself is +4.9 dB at the start of the new slur. a23c also +4.1).
  * In the absolute value of the master, "Coun-" is −27.7 dB, almost the same as a23c (−28.3). The 3 notes of the entry became 1.5 to 2 dB lighter.

### 36.3 A real hall (A24m, `JERUSALEM_HALL_IR=mair`)

* Data used: MAIR (Microphone Array Impulse Response library, H. Lee and C. Millns, Applied Psychoacoustics Lab, University of Huddersfield, AES 143rd Convention 2017 e-Brief 356, CC BY 4.0).
  * St Paul's Hall, Huddersfield (RT60 2.1 s). 13 loudspeaker positions on the stage recorded with various microphone arrangements.
  * `MAIR-Library-and-Renderer-v1.1.zip` of Zenodo record 2639677 (897 MB, md5 matched). It is placed in `libraries/MAIR/pkg/` (not put in the repository).
* Loudspeaker positions: read from the arrival time of the direct sound (difference from S01) and the left-right difference.
  * First row (floor, 1.3 m): from the left S02 S03 S04 | S01 | S05 S06 S07. 3.9 to 6 m from the microphones.
  * Second row (on the riser, 2.1 m): from the left S10 S08 S11 | S12 S09 S13. About 2.6 m further back.
  * Assignment (`hall.MAIR_POS`):
    * Strings: Vn I S03, Vn II S04, Va S05, Vc S06, Cb S07, harp S02.
    * Woodwinds: Fl, Cl, Picc S11; Ob, Bn S12.
    * Brass: Hn S10, Tp S12, Tb S09, Tu S13.
    * Percussion and others: timpani S08, percussion S09, organ and choir the average of S11 and S12.
* Microphones: a Decca tree (L / C / R, at a height of 2.6 m), made stereo with L + 0.7·C and R + 0.7·C.
* Processing (`hall.mair_impulse`):
  * The direct sound and the reflection from the stage floor (from 1 ms before to 6 ms after the direct sound) are cut. The stem's sound plays the role of the direct sound.
  * Divided by the energy of the direct sound (the same reference as the synthetic hall).
  * The last 0.3 seconds of the file are faded to remove noise.
* Amount of reverberation:
  * As is, reverberation / direct sound is −6 to −13 dB (the main microphone is close). The synthetic hall is +9 to +12 dB.
  * Even with +19.2 dB overall, in the mix there was 3.6 to 7.6 dB more reverberation (more for the timpani and horn, which have more bass). → It was matched, part by part, to the same amount as the synthetic hall (`MAIR_TRIM_DB`).
  * Result: the difference in reverberation / direct sound is ±0.8 dB.
* Differences:
  * Reverberation: 2.13 to 2.25 seconds, calculated from −10 to −25 dB (synthetic 1.82 to 1.87 seconds).
  * Early reflections (up to 80 ms): about half of the whole reverberation (synthetic about 1/4).
  * Instruments on the back riser: 3 to 5 dB more reverberation than the strings in front.
  * After the final cut: −15.0 / −22.5 / −29.7 / −38.6 / −48.0 dB at 0.3 / 0.6 / 1.0 / 1.5 / 2.0 seconds (synthetic −16.0 / −20.6 / −29.4 / −39.1 / −47.9).
  * Overall timbre: 63 to 125 Hz is −0.6 to −0.8 dB, 8 to 16 kHz is −0.6 dB. The stereo width is the same (L/R correlation 0.56 / 0.54).

### 36.4 Overall and listening

* a24t5 (synthetic hall): −16.0 LUFS, LRA 10.2 LU, peak −1.8 dBTP.
* a24t6m (measured hall): −16.0 LUFS, LRA 10.1 LU, peak −2.4 dBTP.
* The volume of each part is −0.5 to +0.1 dB relative to a23c. The instrument group ratios are within ±0.6 dB (brass in verse 1 +0.9).
* Listening:
  * `renders/listen/A24_bbc_main_even_pitch.mp3` (synthetic hall, the default), `A24m_measured_hall_MAIR.mp3` (measured hall).
  * `A24_countenance_entry_compare.mp3`: bars 11 to 14, in the order A23c → A24.
  * `A24m_hall_compare_intro_ending.mp3`: the intro (A24 → A24m) and bar 39 to the end (A24 → A24m).

## 37. Layering "Countenance" from the "E", the start of the first "E", and the sustained final "D" (A25, A25m)

Listening feedback (A24):
* "Now the other way round: don't the sounds increase from the G of 'E E F♯ G'? I want it to come in from the E E."
* "I feel that the long sustained 'D' at the very end is slightly too loud."

### 37.1 The real cause: the smoothing of the volume curve was reaching into the rests

* The volume curve of the performance (dynamic markings, lifts, and the expression copied from real performances) is smoothed over a width of about 1 beat before being made into CC (`smooth(…, 17)` in `perform`, A15).
* For a note that enters after a rest, the curve during the rest (that instrument's previous dynamic, unchanged) gets mixed into this smoothing. The layering instruments switch at once from the f of the intro to the p of the clarinet, so the start of their first note is loud and drops to its proper level within the note.
* The onset of bar 12 beat 2.5 (the first "E") (after smoothing − the proper value):
  * Fl 1 +5.5 dB, Fl 2 +6.1 dB, Ob 2 +6.9 dB (after a rest), Hn 3 +1.9 dB, Cl 1 +1.7 dB.
  * Cl 2 and Bn 1, 2 enter from the previous phrase (5 dB louder) without a rest, so +2.3 dB.
  * In CC, Fl 1 starts sounding at CC1 88 and falls to 25 in 0.4 seconds.
* What was heard in A23 as "only the first E is strong, with various sounds coming in" was mainly this (together with the eighth notes of Vn II in 36.2). In A24 the layering was entered from 13.1, so the same thing was happening at "Coun-" (and it had been cancelled by an entry 4 dB lower).
* Over the whole piece, there are 33 places where an entry after a rest is off by 1 dB or more (Ob 1 8.2.5 +4.0, Hn 1 9.3 +4.4, Tb 27.2.5 +4.3, and so on). They were not fixed this time.

### 37.2 What was fixed (`build_midi`)

* `ENTRY_HOLD_AT = [(12, 2.5)]`, `smooth_level`: at the head of a phrase that starts on this beat (not a note in the middle of a slur), the note starts sounding at its own level.
  * After a rest: the rest part is filled with the entry value before smoothing (so the CC read at the note start also becomes the entry value).
  * Entering from the previous note without a rest: from the note start onward, only the places the smoothing had raised are lowered. The previous note is left as it is. Vc, Cb and Hn 1 (which enter with a swell), which the smoothing had lowered, are left as they are.
  * The change is only between bar 12 beat 1.5 and 2.9.
* The doublings (Fl 1, 2, Ob 1, 2, and Hn 3 one octave lower) enter from 12.2.5 ("And"), the same as in A23 (`WIND_DOUBLINGS`).
  * The entry is kept 2 dB modest, and they reach their original level by 13.1 ("Coun-") (`ENTRY_DB`, `JERUSALEM_ENTRY_DB`).
  * Since Hn 3's CC is stuck at the upper limit, the same shape is made with the slope of the post-gain (`POST_GAIN_EDITS`) (+3 dB at 12.2.5, +5 dB at 13.1).
* Result (each note at 12.2.5 / 12.3 / 12.3.5 / 13.1, the mix volume relative to the average of the 3 entry notes):

  | | First "E" | "E" | "F♯" | "G" (Coun-) |
  |---|---|---|---|---|
  | 5 real performances (with choir) | −2.9 to −0.5 (median −2.5) | −0.5 to +1.0 | +0.9 to +3.0 | −0.5 to +6.4 (median +4.3) |
  | a23c | +0.8 | −1.2 | +0.5 | +2.0 |
  | a24t5 | −0.1 | +0.3 | −0.1 | +2.7 |
  | a25t1 (layering from the "E"; the smoothing not fixed) | −0.4 | −0.1 | +0.5 | +3.4 |
  | a25t2 (= A25) | −1.2 | +0.4 | +0.8 | +4.1 |

  * As in the real performances, A25's first "E" is the weakest, and it grows toward "Coun-". The note onset (the maximum of the first 100 ms) is also −26.1 dB for the first "E", −24.9 for the next "E", and −22.7 for the "F♯".
  * The doublings sound from the first "E" (relative to the mix: Fl −11.6 dB, Ob −18.0, Hn −13.5. In A24 they were silent until the "G").

### 37.3 The sustained final "D"

* The last note of the singing (D4 at 39.1, 9 beats) is held by Tp 1 and Hn 1, which carry the melody (`ARRANGEMENT`, +5 / +4 dB). On top of that, the strings play "B D G F♯ E F♯".
* In 39.3 to bar 41, Hn BBC (83 % of its notes are D) is −9.0 dB relative to the sum of the stems, and Tp BBC −9.8 dB. They were the loudest after the BBC trombone.
* What was fixed: the start of "land" is left as it is, and from 39.3 it is lowered by 2 dB (`POST_GAIN_EDITS`, `END_D_DB`, `JERUSALEM_END_D_DB`). The CC is stuck at the upper limit, so it is lowered by post-gain.
* Result (the share of D4 in the mix, a24t5 → a25t1):
  * 39.3 to 40.1: −6.6 → −8.8 dB.
  * Bar 41: −7.7 → −9.3 dB.
  * Bar 40: −8.5 → −8.1 dB (Hn 2 to 4 and Tb 1 also play D4, so lowering the sustained notes makes no difference).

### 37.4 Overall and listening

* a25t2 (synthetic hall): −16.0 LUFS, LRA 9.6 LU (A24 10.2), peak −1.5 dBFS. The volume of each part is within ±0.4 dB of A24.
* a25t2m (measured hall, `JERUSALEM_HALL_IR=mair`): −16.0 LUFS, LRA 9.6 LU, peak −1.8 dBFS.
* Only the jobs of the woodwinds, Hn 3, Hn 1 and Tp 1 were re-rendered. The others are as in the previous rendering. The random numbers for humanization use a single sequence across all parts, so when the number of layered notes increases, the MIDI times of later parts also shift by a few ms, but the notes of the parts that were not re-rendered are from the previous MIDI.
* Listening:
  * `renders/listen/A25_countenance_entry_compare.mp3`: bars 11 to 13, in the order A23c → A24 → A25.
  * `A25_ending_compare.mp3`: bar 38 beat 3 to the end, A24 → A25.
  * `A25_entry_from_mi_softer_end_d.mp3` (synthetic hall, the default), `A25m_measured_hall_MAIR.mp3` (measured hall).
  * `A25_vs_A25m_hall_compare.mp3`: a listening comparison of the halls (3 minutes 21 seconds). The intro, the start of verse 1 (4.2.5 to 8.2.5), Countenance (12.2 to 16.2), the interlude (20 to 22.3), the build-up (35 to 39) and the ending (39 to the end), in the order synthetic → measured. One beep before is synthetic, and two beeps are measured.
* 2026-12-06: after the listening comparison, the synthetic hall (A25) was chosen ("I think the synthetic is better"). The default remains the synthetic hall. The real hall can be used with `JERUSALEM_HALL_IR=mair`.

## 38. Entries after rests at their own level everywhere (A26)

The offset found in 37.1, "the smoothing of the volume curve reaches into the rests", was fixed not only for the entry of "Countenance" but for the whole piece ("Fix the other entries too").

### 38.1 What was fixed (`build_midi.smooth_level`)

* For each "group of continuing notes" separated by rests (`ENTRY_REST_BEATS` = 1/4 beat or more), the smoothing of about 1 beat is applied separately. The first and last values of a group are extended outward as they are.
* The curve inside a rest:
  * It starts from the last value of the previous group (the tail stays at that level).
  * It moves smoothly to the value of the next entry over at most 1 beat (`ENTRY_RAMP_BEATS`).
  * From 1/4 beat before the entry (`ENTRY_SWITCH_BEATS`) it is at the entry value. CC is written every 1/8 beat and then smoothed by a further ±1/8 beat, so the CC read at the note start is its own value.
  * Trial a26t1 switched at once 1/4 beat before the entry inside the rest. The tail of the previous chord dropped suddenly, so it was dropped (for the organ, 13 dB in 0.3 seconds).
* The rule (37.2) for parts that go into the next phrase without a rest, applied only to the entry of "Countenance" (12.2.5), is unchanged.
* `JERUSALEM_ENTRY_SPLIT=0` returns to A25.

### 38.2 Results

* There are 107 entries after rests (excluding the choir). The difference between the onset value and the part's own level:
  * In A25, 27 places were off by 1 dB or more (up to 4.9 dB).
  * In A26, at most 0.6 dB (the amount of ordinary smoothing within a group).
* Main ones (A25 → A26):
  * 8.2.5 Ob 1 +4.2 → +0.2.
  * 9.3 Hn 1 +4.3 → −0.1, Hn 2 +2.8 → −0.1.
  * 16.2.5 organ pedal +3.0 → +0.1, Tu +3.0 → +0.1.
  * 27.2.5 Tb 1, 2 +4.9 / +4.3 → +0.5, Btb +2.8 → +0.5.
  * 33.3 Tb +1.5 → +0.1.
  * 34.1 timpani −2.8 → +0.1 (it had been entering softly).
  * 20.2 from ±1.5 → ±0.1.
* The change seen in the sound (the difference between the volume of the first 0.25 seconds of the onset and the volume from 0.25 to 0.8 seconds after it):
  * Ob 8.2.5: +0.5 → −2.9 dB.
  * Hn 9.3: −0.5 → −6.5 dB.
  * Organ and Tu 16.2.5: −0.8 → −3.4 dB.
  * Tb 27.2.5: −2.8 → −5.0 dB.
  * Tb 33.3: 0.0 → −2.7 dB.
  * Timpani 34.1: −4.8 → −2.7 dB.
* The last note before a rest: of 127 places, the last 1/4 beat changed by 1 dB or more in only 2. They are Hn 3 +1.3 and Fl 1 +1.1 at 16.2.5, and both are the end of a layer. The drop that was being pulled down by the next entry is gone.
* Inside a group (1/2 beat or more inward from the ends) there is no change. The entry of "Countenance" is the same (in the mix E −27.9 / E −25.8 / F# −26.4 / G −22.9 dB; A25 was −28.0 / −26.1 / −25.8 / −22.8).
* Overall:
  * −16.0 LUFS, LRA 9.6 LU, peak −1.5 dBFS (the same as A25). The volume of each part is within ±0.2 dB of A25.
  * The MIDI of 61 of 69 jobs changed, so all jobs were rendered again. The state described in 37.4, in which the MIDI of the parts not re-rendered is shifted by a few ms, is also gone.
* Check for notes that are not sounding: there were no dropouts.
  * Those that came out low were the top of the SSO range (bassoon B3, bass trombone G3), notes merged with other parts at the same pitch, and the hidden pre-sounding of the legato (silent at the onset position, which is correct).
  * All of them have the same MIDI values as A25.
* Listening:
  * `renders/listen/A26_entries_compare.mp3` (1 minute 19 seconds): bars 8 to 10, 15.3 to 17, 26.3 to 28 and 33 to 35, in the order A25 → A26. One beep before is A25, and two beeps are A26.
  * `A26_entries_own_level.mp3`: the whole piece (synthetic hall).

## 39. A video with the score scrolling by (score video, with the A26 sound)

2026-12-07. The request was for "a video that fits exactly, as if actually being performed". A live-action-style video would need video generation, and external AI video does not match the notes either, so none was made. Instead, a cursor line moving at the same tempo as the sound was overlaid on Parry's full score (a scan of IMSLP #153807).

* How it was made: `scripts/score_video.py` (Python and ffmpeg only, no video generation).
  * Times: the same `build_midi.TempoMap` as the performance MIDI is used, and the time of a sound = `TempoMap.t(beat) − 0.35 seconds` (the amount by which mix.py cuts 0.35 seconds of leading silence). Measuring 15 strong entries in the A26 sound, the onset of the sound is a median of 27 ms later than calculated (within 1 frame, 33 ms).
  * Barlines: picked up automatically from the page images (`source/score/pages_300dpi/hi-2` to `9.png`, 1 system and 5 bars per page, 6 bars on the last page). The scan's tilt makes the top and bottom shift by up to 7 px, so the cursor line is also tilted slightly to match the barlines.
  * Within a bar: the cursor line does not move at constant speed but passes through the columns of notes. The columns are the starts of the notes and rests of all parts in the transcription (`transcription/`). The positions are decided by dynamic programming, searching for note ink only in the staves (16 staves) where something is written on that beat and combining this with a guide for the spacing (the length to the power 0.6). At first all staves were searched together, so the sound of a single part was pulled off by a strong chord (about 50 px in bar 8 of page 3, for example). It was fixed by doing it per staff.
  * For checking: `python score_video.py debug` outputs page images with the columns and barlines drawn, to `renders/video/debug/`.
* Appearance:
  * A spread of 2 pages (2·3, 4·5, 6·7, 8·9). The current bar is pale yellow, and a red cursor line moves.
  * The first 3 seconds are the cover. When the spread changes, it switches with a 0.25-second overlap. It fades to dark over the last 2 seconds.
* Output (`renders/video/`, not put in the repository):
  * `Jerusalem_A26_score_2160p.mp4` (4K, 2 minutes 29 seconds, 42 MB)
  * `Jerusalem_A26_score_1080p.mp4` (1080p, 21 MB)
  * The sound is A26 (`Jerusalem_mix_a26t2.wav`) delayed by 3 seconds (3.000 seconds confirmed by cross-correlation). AAC 320 kbps.
* When making it with the sound of another version: `python score_video.py render --mix <tag>`.

## 40. Making an arranged full score and replacing the score video with it

2026-12-07. After seeing the video of section 39: "The cover can stay as the original, but since we made an arrangement, make a new score of it and make the video with that."

* Full score: `scripts/arranged_score.py` → `score/Jerusalem_full_score.musicxml`, `.mscz`, `.pdf`.
  * The content is what sounds in the recording. It consists of the voices that have gone through `apply_arrangement` after `build_midi.load_score` (the melody in trumpet 1 and horn 1, the woodwind and Hn 3 doublings of "Countenance", the piccolo, the organ and the tuba). To that were added the harp of colour.py (the chords of verse 1, the glissando in bar 23, bars 36 and 41) and the percussion.
  * The choir is not in the recording (mix.py `--exclude Choir`), so it is not in the full score either.
  * Concert pitch (Score in C). Only the piccolo and the double bass are written an octave away, as usual.
  * Parts with 2 players on one staff (Fl, Ob, Cl, Bn, Hn 1·2, Hn 3·4, Tp, Tb, Va, Vc):
    * When only 1 player plays in that bar, it is written as 1 voice.
    * When the rhythm is the same, it is written as a chord.
    * When it differs, it is split into 2 voices, upper and lower.
  * The organ manual is split into right hand and left hand at C4. The pedal is on the third staff. The harp is also split at C4.
  * Percussion: suspended cymbal (roll and crescendo, heading toward the point of arrival), one percussion staff (cymbals, triangle, bass drum and tam-tam written apart by staff position and notehead), and tubular bells.
  * The spelling of note names (sharp or flat) follows the spelling that the concert-pitch parts of the transcription use in each bar.
  * Dynamics, crescendo and decrescendo, accent, tenuto and staccato, slurs, fermatas, trills and the tempo words (Slow but with animation, poco rit., Tempo I°, Allargando, Ritenuto) were copied from the transcription.
* Engraving: the command line of MuseScore Studio 4.7.7 (`mscore -S score/score_style.mss`).
  * A3 portrait, 5 bars per page (the same division as Parry; 6 bars at the end), 8 pages in all.
  * Staves that are only rests on that page are hidden. The number of staves is at most 26 (bars 36 to 41).
  * The first time, the strings ran off the page in bars 36 to 41, so the 4 percussion instruments were combined into 1 staff and everything was made a little smaller (staff-line spacing 1.3 mm).
  * The harp glissando was written as a line crossing staves, from D3 on the lower staff to D6 on the upper staff. At first the cross-staff setting was not loaded, and the line disappeared.
* Position of the cursor line: the note positions (`.spos`) and bar frames (`.mpos`) that MuseScore writes out are used.
  * The unit is 1/48 px in a 300 dpi image. The match was checked by overlaying them on the image.
  * Times are not used: the order of the notes in each bar is matched against the MusicXML start positions and turned into beats. MuseScore extends time at fermatas, so using the times directly would shift bar 39.
  * Turning the beats into sound times with `TempoMap` is the same as in section 39. In all 41 bars, the number of notes and the number of start positions matched.
* Cover: newly made ("JERUSALEM", words and music credits, "Full score", and an explanation of the added parts).
* Output (`renders/video/`):
  * `Jerusalem_A26_arranged_score_2160p.mp4` (4K, 2 minutes 29 seconds, 22 MB)
  * `Jerusalem_A26_arranged_score_1080p.mp4` (14 MB)
  * The sound matches A26 with a 3.000-second delay.
  * The video with Parry's scan can be made with `--score parry` (the video of section 39).
