# Unused plugins on the SSD: installation and headless playback tests

Target: the instrument plugins that were in `/Volumes/Logitec1TB-SSD/VST/`
Date: 2026-11-27
Test environment: Intel iMac (x86_64), DawDreamer 0.9.0 (`_env.nosync/venv`)

## Conclusion (key points first)

- **Four plugins can be used headless**: Iowa Piano (VST2), VS Upright Piano (VST2), Sketch Chromatic Perc (VST3), and Sketch Piccolo (VST3, repaired version).
- **Many of the files on the SSD are corrupted.** The first part of each file is correct, but from some position to the end it has been replaced by other data. Reading again gives the same result, so this is corruption of the stored contents, not a load error.
  - 23 of the 24 instruments in VSCO2 Orchestra cannot be read.
  - 21 of the 23 instruments in Sketching Orchestra cannot be read.
  - This is not a problem with the installation work.
- Corrupted plugins stall or crash the host's (Cubase etc.) plugin scan. So after copying them once, I **removed them**. The original files on the SSD were not touched at all.
- **Iowa Piano sounds one octave low** (220 Hz for the A4 key). When using it in production, transpose the MIDI notes by **+12**.
- I copied the AU versions (.component), but macOS does not register them, so they cannot be used for now. The VST2 version of the same binary works, so using VST2 is enough for headless use.

## Overview table

| Plugin | Format | Install location | Headless load | Sounds | Patch selection | Problems |
|---|---|---|---|---|---|---|
| Iowa Piano | VST2 | `~/Library/Audio/Plug-Ins/VST/Iowa Piano.vst` | Yes (22 s the first time, about 3 s afterwards) | Yes | Not needed (single instrument) | **One octave low**. Keys A#0 to G#1 are silent. With +12, the full range A0 to C8 is produced (confirmed sounding up to key 120). The extracted folder on the SSD was corrupted, so it was extracted from the intact `Iowa_Piano.vst.zip`. |
| Iowa Piano | AU | `~/Library/Audio/Plug-Ins/Components/Iowa Piano.component` | No (not registered as an AU) | - | - | `auval -v aumu Vddv BIGC` returns "didn't find the component". The file itself is identical to the zip and intact. |
| VS Upright Piano 1 (Versilian) | VST2 | `~/Library/Audio/Plug-Ins/VST/VSUpright_v1_AU.vst` | Yes (about 1 to 5 s) | Yes | Not needed (single instrument) | No problems. All keys A0 to C8 sound, with pitch within ±10 cents. |
| VS Upright Piano 1 | AU (copy of the same bundle) | `~/Library/Audio/Plug-Ins/Components/VSUpright_v1_AU.component` | No (not registered as an AU) | - | - | Same reason as the Iowa AU. |
| VSCO2 Orchestra | VST2 | **Removed** (copied once, then taken out) | No | Only Xylophone works | See the note below | 23 of 24 instruments are broken. On load, it either stops at a "specify the sample location" dialog (11 instruments) or crashes (12 instruments). Swapping in a healthy player does not fix it, so the samples themselves are corrupted. |
| Sketch Chromatic Perc | VST3 | `~/Library/Audio/Plug-Ins/VST3/Sketch Chromatic Perc.vst3` | Yes (about 2 to 6 s) | Yes (C3 to F6) | Not needed (single instrument) | No problems. |
| Sketch Piccolo | VST3 (**repaired version**) | `~/Library/Audio/Plug-Ins/VST3/Sketch Piccolo.vst3` | Yes (about 1 to 3 s) | Yes (F5 to C8) | Not needed (single instrument) | The original player binary was corrupted, so it was replaced with a healthy player from the same set (see below). The samples are the originals. Only G#7 is about 12 dB quieter than its neighbours. |
| The other 21 Sketch instruments | VST3 | **Not installed, or removed** | No | No | - | See the table below. |
| PianoOne | VST for Windows (.dll) | Not installed | - | - | - | Cannot be used on a Mac. |
| Neo Piano mini | - | Already present in `/Library/Audio/Plug-Ins` | Not tested (out of scope) | - | - | The .pkg was not run. |

### Breakdown of Sketching Orchestra (23 instruments)

Every Sketch bundle should contain the same player binary for every instrument. So I treated 4 byte-identical copies as the "healthy" reference and compared against them.

| State | Instruments | Result |
|---|---|---|
| Player healthy (8). Tested as VST3 as is | Chromatic Perc | Yes: installed |
| | Flute, Timpani, Trombone Two, Viola Section | No: stopped at the sample-location dialog, then removed |
| | Horn, Upright 1, Violin | No: crashed, then removed |
| Player corrupted (15). Tested with a healthy player swapped in (done on test-only copies) | Piccolo | Yes: installed (repaired version) |
| | Bassoon, Cello Section, Double Bass, Harp, Oboe, Organ, Piano, Trombone, Trumpet, Tuba, Violin Section | No: stopped at the sample-location dialog |
| | Clarinet, Organ Soft, Percussion | No: crashed |

### Breakdown of VSCO2 Orchestra (24 instruments, each tested separately)

- **Works**: x - Xylophone (the sounding pitch is one octave higher, which is correct for a xylophone)
- **Fails: sample-location dialog**: a Violin, c Viola Section, e Double Bass, f Trumpet, g Horn, j Tuba, l Flute, n Clarinet, o Bassoon, s Organ Soft, t Harp
- **Fails: crash**: b Violin Section, d Cello Section, h Trombone, i Old Trombone, k Piccolo, m Oboe, p Piano, q Upright 1, r Organ, u Percussion, v Marimba, w Glockenspiel

## Numbers from the basic test

The test plays C4, G4 and C5 at velocities 40 and 90 (0.45 s each, at 0.5 s intervals) and renders 3 seconds. The numbers were measured on channels 0-1 of the main output.

| Plugin | Max peak | RMS | Peak at vel 40 | Peak at vel 90 | Silent? |
|---|---|---|---|---|---|
| Iowa Piano (VST2) | -12.5 dBFS | -27.0 dBFS | about -27 dB | about -13 dB | Not silent |
| VS Upright (VST2) | -13.4 dBFS | -28.3 dBFS | -24 to -27 dB | -13 to -14 dB | Not silent |
| Sketch Chromatic Perc (VST3) | -15.7 dBFS | - | -30 to -33 dB | -16 to -19 dB | Not silent |
| Sketch Piccolo (VST3) (C4 to C5 is out of range, so the test used C6, G6 and C7) | -23.3 dBFS | -36.7 dBFS | -38 to -45 dB | -23 to -30 dB | Not silent |
| (Reference) VSCO2 Xylophone | -14.0 dBFS | - | about -29 dB | about -14 dB | Not silent |

In addition to the basic test, I also checked the following.

- **Full-keyboard sweep**: every semitone from A0 to C8 was played at velocities 30, 70 and 110. By pitch estimation (octaves not distinguished), more than 90 % of the sounding notes had the correct pitch. Apart from what is listed in the table above, there were no anomalies such as noise-like sounds or particular notes being extremely quiet.
- For the percussion instrument (Chromatic Perc), the partials are not at integer multiples, so the pitch estimate is only a rough guide.

## Notes for headless use

- All of these are sample libraries built on an engine called **Maize Sampler Player**.
  - The VST2 versions have 0 parameters that can be controlled from outside.
  - The 2081 parameters of the VST3 versions are only Bypass and proxy parameters for MIDI CC.
  - In other words, there are no parameters that change the timbre. One bundle is one instrument, so there is no need to select a patch.
- There are 16 to 32 output channels, but sound comes out only on 0-1. Take it out with `get_audio()[:2]`.
- DawDreamer 0.9.0 can also load VST2.

```python
import dawdreamer as daw
eng = daw.RenderEngine(44100, 512)
p = eng.make_plugin_processor("iowa", "/Users/sohma/Library/Audio/Plug-Ins/VST/Iowa Piano.vst")
p.add_midi_note(60 + 12, 90, 0.0, 1.0)   # Iowa Piano gives the correct pitch with +12
eng.load_graph([(p, [])])
eng.render(3.0)
audio = eng.get_audio()[:2]
```

- **How to choose an instrument in a bundle with multiple instruments (VSCO2 Orchestra)** (for when a healthy VSCO2 is obtained again in the future)
  - The default instrument at load time is the **first `.mse` file in directory order** among the `.mse` files in `Contents/Resources`. This is the order on APFS, not name order; in VSCO2 the Clarinet comes first.
  - **MIDI program change has no effect** (confirmed with `pc_test.py`).
  - The plugin's saved state (`save_state`) contains the file name of the selected `.mse` in plain text. So it should be possible to choose an instrument once in the GUI (`open_editor`), run `save_state`, and recall it afterwards with `load_state`. This is untested.
  - The most reliable method is to make a bundle containing just one `.mse` for each instrument. This test also used this method (using APFS clones adds almost no disk space).
- If the instrument's samples cannot be found, the plugin shows a folder-selection dialog and stops. When running unattended, add a mechanism that watches for this and stops it, like `run_probe.py`.

## Why the AUs are not registered

- The `.component` files of Iowa / VS Upright have no AudioComponents entry in Info.plist. They are of the old Carbon type that registers itself only through a `thng` resource (`MSP.rsrc`).
- Components of the same type that are in `/Library` (ESL RomPlay, Yamaha REV-X, etc.) are registered. But the ones placed in the user folder (`~/Library`) were not registered. Because the policy is not to use sudo, I did not put them in `/Library`.
- How to check: after logging out and logging in again, run `python3 -I research/ssd_plugins/list_au.py`. If `BIGC` / `VERS` appear in the list, they are registered.
- Do not use `auval -a` or `auval -s aumu`. They launch every plugin, so they stop at the Yamaha REV-X license-check dialog or crash on Kontakt 8.
- For headless use there is a VST2 version of the same binary, so this causes no real trouble.

## About the file corruption on the SSD (evidence)

- **Iowa Piano.vst (extracted folder)**: I compared it with the intact `Iowa_Piano.vst.zip`. In 4 KiB units, 29 % of the MSP binary and 98 % of the 858 MB `.mse` differed (in the `.mse`, everything from 14.5 MB onward is different data). `Iowa Piano.component` matched the zip exactly.
- **Sketch player binaries**: all 23 have the same size (44,032,256 bytes) and should all be identical. In 15 of them, the x86_64 code section was corrupted. In the other 8, the rear part of the i386 section was corrupted.
- **zip files**: the 5 Sketching Orchestra zips, PianoOne.zip and Neo_Piano_mini_Mac.zip cannot be extracted. A zip keeps its directory (the central directory) at the end of the file, and that end had become different data. It is thought that the directory was lost through the same kind of corruption as in the other files, where "the second half is replaced by other data", so the download was not necessarily cut off partway. Only the 2 Iowa zips were intact.
- **State of the SSD**: it is APFS, and because it is connected over USB, SMART information cannot be obtained. The file dates are 2016 to 2021, so the corruption may have happened during an earlier copy. I did not examine the other folders on the SSD.
- **Cause (estimated)**: every file is corrupted in the form "correct up to a certain position, other data from there to the end, file size unchanged".
  - This is the typical way files break when the file's size and layout information was written but part of the contents was never actually written. For example, the drive was unplugged without ejecting, lost power, or went to sleep during or just after a large copy. In the part that was not written, data from another file that used to be in that place remains.
  - If it were flash memory wear, it would normally show up as read errors or scattered bit errors, and it would rarely break so cleanly in "only the second half" like this.
  - The creation dates keep the original dates (2014 to 2021) carried over by copying, so I could not determine when the corruption happened. The VST folder itself was created on 2021-07-10, and the Sketching Orchestra zips were also downloaded that day.
  - The Iowa Piano .component, which came from the same source file, was intact while the .vst was corrupted, so the way files are broken varies from file to file.
- APFS has no checksums for file contents, so Disk Utility's First Aid cannot detect this kind of corruption.
- If you want to use a healthy VSCO2 and Sketching Orchestra, you need to obtain them again from the distributor (not downloaded this time).

## Whether to obtain them again (investigated 2026-11-28)

- The corrupted VSCO2 Orchestra.vst and Sketching Orchestra were both repackaged by a third party called BigCat, who repacked the VSCO 2 CE samples into Maize format. Versilian, the distributor, does not recommend this BigCat version either ([distribution page](https://versilian-studios.com/vsco-community/)). **There is no need to obtain this plugin version again.**
- `ダウンロード/VSCO2_Orchestra.vst.zip` (in the SSD's Downloads folder, 1.79 GB) also could not be extracted, because of the same corruption.
- If obtaining it again, the distributor's official **SFZ version of VSCO 2 CE** is more suitable.
  - Source: [github.com/sgossner/VSCO-2-CE](https://github.com/sgossner/VSCO-2-CE). The owner is Sam Gossner / Versilian Studios LLC, the license is CC0, and the version is 1.1.0 (2019-01-17).
  - Contents: 75 SFZ files, 3,168 WAV files, about 3.0 GB. It can be played directly with sfizz, so the Maize "specify the sample location dialog" problem does not occur.
- The project's VPO3 already contains 7 of these instruments (Glock, Cello Section, Harp, Solo Contrabass, Solo Violin, Viola Section, Flute; 108 MB).
- The main additions would be **`TimpaniRolls.sfz` (timpani rolls)**, brass (muted Horn, muted Trumpet, Trombone, Tuba), woodwinds (Oboe, Clarinet, Bassoon, Piccolo), the string-ensemble libraries by playing technique, Organ (with pedals), and Tubular Bells.
  - Another session's survey (library-survey) said it was "unconfirmed whether timpani rolls exist", but VSCO 2 CE turned out to include them.
- The GitHub API can give the hash (git blob SHA-1) of each WAV. After downloading, checking all files against it lets you confirm that they were written correctly to this SSD.

## Result of obtaining and checking VSCO 2 CE (SFZ version) (2026-11-28, done with the user's approval)

- **Source**: `https://github.com/sgossner/VSCO-2-CE/archive/refs/tags/1.1.0.zip`
  - Tag 1.1.0 points to commit `2809277`. The only difference from the latest SFZ branch is README.md, so the contents are current.
  - The downloaded file was 2,297,598,334 bytes (about 2.3 GB).
- **Location**: `/Volumes/Logitec1TB-SSD/Music/VSCO-2-CE-1.1.0/`
  - The library itself is directly under the folder and is 5.2 GB after extraction (including the zip below).
  - The original zip is kept at `_download/VSCO-2-CE-1.1.0.zip`.
  - Nothing was added to or changed in the project's `libraries/`.
- **Zip inspection**: `unzip -t` found no problems. It contains no executables (the contents are WAV, SFZ, text, .ariax files for ARIA, and a few demo mp3/rar/zip files).
- **Check of all files**: I compared the size and git hash of every file against GitHub's listing (3,273 files, 3,088 MiB) (`verify_git_tree.py`, result in `probes/vsco2ce_verify.txt`). **All 3,273 matched**, with no missing files and no extra files.
  - Note: the check took only 11 seconds, right after writing, so it may have read from the in-memory cache. To confirm that the files really remain correct on the SSD, run the same command again after unplugging and replugging the SSD or after a restart.

```bash
python3 -I /Volumes/Logitec1TB-SSD/Music/Jerusalem_Orchestra/research/ssd_plugins/verify_git_tree.py /Volumes/Logitec1TB-SSD/Music/Jerusalem_Orchestra/research/ssd_plugins/vsco2ce_1.1.0_tree.json /Volumes/Logitec1TB-SSD/Music/VSCO-2-CE-1.1.0
```

- **Playback test with sfizz**: with the project's `_tools.nosync/bin/sfizz_render`, I played all 75 SFZ files (`sfz_probe.py`, results in `probes/vsco2ce_sfz_probe.txt` and `probes/vsco2ce_sfz_summary.json`).
  - All 75 **loaded with no errors or warnings and produced sound**.
  - The correct pitch comes out across each instrument's range (octave differences were treated as the same). Apart from the percussion GM-StylePerc, there were no noise-like sounds.
  - Ranges of the main instruments (velocity 90, checked with a sweep every 3 semitones):

| Instrument | Range that sounded |
|---|---|
| TimpaniRolls | C2 to D#4 |
| Timpani | C2 to F#4 |
| Tuba | F#1 to D#4 |
| Trombone | C2 to A4 |
| Trumpet | up to D#6 |
| FHorn | up to F#5 |
| Contrabass | C1 to D#4 |
| OrganPedal | C2 to A4 |
| TubularBells | up to A7 |
| UprightPiano | A0 to C8 |

  - For instruments whose lower limit is not given in the table, the lower limit could not be measured exactly, because the reverberation of the note played just before the sweep falls into the lowest-note (A0) section.
  - For the timpani rolls, the pitch could not be confirmed, because automatic pitch detection is not possible for them.
- **How to use**: just pass `/Volumes/Logitec1TB-SSD/Music/VSCO-2-CE-1.1.0/<instrument>.sfz` to sfizz. Unlike the plugin version, it does not stop at a dialog.
  - `*-KS.sfz` files switch playing technique with keyswitches in the low range. It is easier to use the SFZ files split by technique (Sus / Stac / Pizz / Trem, etc.). Once obtained again, the same test can be re-run with `run_probe.py`.

## How to undo

Commands to delete what was installed (they do not affect the original files on the SSD):

```bash
rm -rf ~/Library/Audio/Plug-Ins/VST/"Iowa Piano.vst" ~/Library/Audio/Plug-Ins/VST/VSUpright_v1_AU.vst
```

```bash
rm -rf ~/Library/Audio/Plug-Ins/Components/"Iowa Piano.component" ~/Library/Audio/Plug-Ins/Components/VSUpright_v1_AU.component
```

```bash
rm -rf ~/Library/Audio/Plug-Ins/VST3/"Sketch Chromatic Perc.vst3" ~/Library/Audio/Plug-Ins/VST3/"Sketch Piccolo.vst3"
```

Other notes:

- Maize Sampler Player records the name and time of the first instrument loaded in `~/Library/Application Support/Maize Sampler Player/pluginsettings.dat`. This was written automatically during testing.
- The removed items (VSCO2, 7 Sketch instruments) and the copies used for repair tests were kept in a temporary session folder, which has already been deleted. They can be copied again from the SSD if needed.

## Files in this folder

| File | Contents |
|---|---|
| `probe_plugin.py` | Loads one plugin, gets the parameter list, plays notes, measures peak, RMS, pitch and noisiness, and writes a WAV |
| `run_probe.py` | Runs `probe_plugin.py` as a child process. If it stops at a dialog or a timeout, it is terminated within a few seconds and the stack at that moment is saved to `probes/*.hang.txt` |
| `summarize.py` | Summarises `probes/*.json` into a table |
| `list_au.py` | Lists the registered AUs without launching them |
| `pc_test.py`, `make_pc_midi.py` | Test of whether program change switches instruments |
| `diffruns.py`, `msecross.py`, `entropy_profile.py` | Tools for investigating the corruption (block-by-block differences, VSCO2 vs Sketch comparison, entropy distribution) |
| `probes/` | JSON and logs of each test, stacks from when a dialog stopped it, `auval` output, summary text |
| `renders/` | Short test sounds (16 MB) |
