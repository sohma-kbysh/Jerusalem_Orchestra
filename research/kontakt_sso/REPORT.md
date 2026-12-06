# Report on Spitfire Symphony Orchestra Discover (SSO Discover) for Kontakt

Investigation date: 2026-11-27. Target: `/Volumes/Logitec1TB-SSD/Spitfire/Spitfire Symphony Orchestra - Discover/`
Kontakt 8.7.2 (VST3), DawDreamer 0.9.0 (shared venv), Intel iMac / macOS 26. All numbers are measured on this Mac
(items marked "manual" are from the official Spitfire manual).

**Addendum (2026-11-28)**: The user authorized SSO Discover and updated Kontakt 8 to 8.14.1. I loaded 16 SSO instruments into Kontakt, saved the state,
and then reloaded it without a GUI and took measurements. The results are in **§8** (the summary table below reflects the pre-authorization situation; §8 takes precedence).

**Summary after authorization (§8)**

| Question | Answer |
|---|---|
| Can the SSO state be reloaded without a GUI? | **Yes.** The encrypted state saved by Kontakt was loaded in a separate process, and all 16 channels sounded (load about 5 s, about 40 times real time). |
| Timpani roll | **None.** The samples are single hits only (15 notes × 7 layers). Repeated hits at the same strength use the same sample (no round-robin), so a roll built from repeated hits sounds mechanical. |
| Is CC1 a dynamic-layer crossfade? | **For brass the timbre clearly changes** (for Horns a2 the proportion above 1.4 kHz goes from −55 to −17 dB as CC1 goes 10→127). Woodwinds change moderately, and **strings change little** (per-band change 3 to 6 dB, volume +8 to 21 dB). CC11 changes volume only (spectral change 0.0 dB). |
| Long-note onset (−10 dB) | Vn 70 ms, Va 101, Vc 134, Cb 293, Horns a2 87, woodwinds 33 to 88, Tp 44 ms. **Considerably faster than BBC (Vn 219 ms).** |
| Horns a2 / solo woodwinds / harp | All usable. Long notes have 3 to 4 layers. The harp has 4 layers, played by velocity. |
| Determinism | Renders from two processes are not bit-for-bit identical. The difference is −81 dB (inaudible). |

## 0. Conclusions (summary)

| Question | Answer |
|---|---|
| 1. Registration / license | **Not registered, not authorized.** There is no Native Access authorization token (RAS3), and no library registration (plist / installed_products / pal.db). Both Kontakt 7 and 8 are the **Player edition** (free). As it stands, the encrypted instruments cannot be read, and even if they could, they would run in demo mode (sound stops after 15 minutes). The user must do "Add Serial" then "Add Product" in Native Access (§1). |
| 2. Does it run without a GUI? | **Kontakt 8 itself runs without a GUI.** It loads into DawDreamer, and state restoration and rendering work. Kontakt's state has the same format as an .nkm (multi). With an unencrypted instrument, I could build a multi with a script and make it sound (with Piano Uno: two renders were bit-for-bit identical, 40/40 notes, about 40 times real time). However, **SSO instruments are encrypted**, so the only way to get a state for SSO is to have Kontakt itself save it once (once, in the GUI, after authorization; `ksso.py capture`). |
| 3. Contents | The string sections (Vn a16 / Va a12 / Vc a10 / Cb a8) have only Long, Pizz, Spicc and Tremolo, with **no legato**. **There is no Violins 2.** Horns are **a2** (BBC is a4). Legato exists only in three Performance patches (Solo Violin, Horn Solo, Cor Anglais). According to the manual, **CC1 crossfades the recorded dynamic layers** (BBC Discover, as measured, changes volume only), and CC11 is volume. Articulations are switched by keyswitch / UACC (CC32) / fixed (Articulation lock). **Measurements on SSO of the timbre change from CC1, onset and determinism cannot be done until authorization is complete.** |
| 4. Verdict | It is a candidate to replace strings and brass from BBC (the sample size is 5.3 GB, about 24 times BBC Discover, and the dynamics are real layers). However, "no legato" and "no Vn II" are the same as or worse than BBC. The required work is in §5. **Authorization and measurement with a prototype script come first.** |

## 1. Registration and license status (read-only)

| What was checked | Result |
|---|---|
| `.nicnt` (ProductHints) | Product name "Spitfire Symphony Orchestra - Discover", UPID 0e288df4-…, SNPID **8H4**, AuthSystem **RAS3**, Kontakt 7.6.0 or later, NKS supported, for Kontakt Player (nativeContent=true) |
| `/Library/Preferences/com.native-instruments.Spitfire Symphony Orchestra - Discover.plist` | **Absent** (Native Access creates it at registration. It exists for BBC SO, Factory Selection, etc.) |
| `~/Library/Application Support/Native Instruments/Service Center/pal.db` (Native Access's install record) | **SSO Discover is not among** the 467 entries |
| `/Users/Shared/Native Instruments/installed_products/*.json` | Since 12:03 Kontakt has written out 10 products, but **SSO Discover is not among them** |
| `/Users/Shared/Native Instruments/Native Access/ras3/*.jwt` (per-product authorization tokens) | 15 products (equivalent to Komplete Start: Kontakt 6/7/8, Factory Selection, Play Series, etc.). **There is no token for SSO Discover (0e288df4…)** |
| Kontakt edition | The token serial prefix is Kontakt 8 = **KP8**, Kontakt 7 = **KP7**, Kontakt 6 = K6P, so all are the **Player edition** |
| `NativeAccess.xml` | A catalog of 2,630 products (it does not say which are owned). It has an entry for SSO Discover |
| Download source | The library is in the Spitfire App's location, not in Native Access's default location (`/Volumes/Logitec1TB-SSD/Native Instruments/Content`, which is empty), and its dates are 2025-12-01 08:07 to 08:11 (right after BBC SO) → **it was only downloaded with the Spitfire App and has not been registered in Native Access** |

How unauthorized libraries are handled, confirmed from strings in the Kontakt 8 binary:
"This library is not yet activated, therefore you can only use it in demo mode. … Would you like to activate the library now?"
"Audio stops after 15 minutes". Encrypted instruments also cannot be decrypted without the key that is handed over at registration.

**What the user needs to do** (Spitfire's official procedure):

1. Find the serial number. It is in Spitfire's "download ready" email, or in the Product Hub (<https://www.spitfireaudio.com/pages/product-hub>). According to the FAQ, SSO Discover is a free product for email subscribers.
2. In Native Access (log in with your Native ID), click **Add Serial** at the lower left, paste the serial, and click Add Serial.
3. In the Library view, click **Add Product**, choose `/Volumes/Logitec1TB-SSD/Spitfire/Spitfire Symphony Orchestra - Discover`, and click Add Product.

I did not log in to Native Access and did not touch registration or licensing.

## 2. A problem found along the way (resolved): ownership of `/Users/Shared/Native Instruments`

* At startup, Kontakt 7/8 creates `/Users/Shared/Native Instruments/installed_products`. On this Mac the folder was owned by **uid 502** (a leftover from a migration), so it could not be created, and
  `boost::filesystem::create_directories: Permission denied` **killed the whole process** (with DawDreamer and with auvaltool alike. It would probably have been the same in a DAW).
* During the investigation I worked around this with `redirect/redirect.dylib` (a DYLD interposer), which redirects this path and Kontakt's user settings etc. to `research/kontakt_sso/fake_home`.
* **At 12:03 the user ran `chown -R sohma "/Users/Shared/Native Instruments" "/Users/Shared/NI Resources"`**, and Kontakt 7/8 now starts even without the redirection (confirmed by the crash_check session).

## 3. Running Kontakt 8 without a GUI from DawDreamer

### 3.1 Loading

* `make_plugin_processor` can load Kontakt 8.vst3. The first time takes 11.6 s, and subsequent times about 1.3 s. It has 64 output channels and 4,145 parameters (with generic names like `#000`…). The empty state is 5,097 bytes.
* Kontakt has a path for hosts without a GUI (`NI::AB::InterfaceVST3Headless`). It proceeds as `setState` → `BInstrument::setChunkHeadless` → `BEngine::LoadPatchMem`.
  If loading fails, it holds the state pending (`cacheDelayedChunk`) and shows a modal warning:
  "One or more Kontakt instances cannot be recalled correctly, perhaps due to missing content. Please open any Kontakt instance in your host …"
  A Python host has no window and no event loop, so this warning **waits forever**. Therefore `redirect/alert.m` replaces `-[NSAlert runModal]`. It writes the message text to the log and returns the second button ("No", "Later"). It does not activate or deactivate anything.
* When Python exits, Kontakt crashes during Qt cleanup (SIGSEGV, exit code 139. The output had already been written by then). Each time, a "Python quit unexpectedly" dialog appeared.
  I put `kexit.py` (`os._exit` from atexit; exit with 1 if there is an unhandled exception, 0 otherwise) into every script that loads Kontakt.
  In the 12:23 check, across 6 kinds of runs (including ones through lldb and ones deliberately made to fail), the exit codes were as expected (0 or 1). No new crash reports appeared.

### 3.2 State format (analysis results)

* It is JUCE's `VC2!` + XML. The contents of `<IComponent>` are an NI container (hsin/DSIN) with **the same structure as an .nkm (multi) file**:
  root `0x76` → wrapper `0x75` → Kontakt preset `4KIN/3` → `DSIN 0x74` (the preset chunk: FastLZ compressed; for Player libraries it is **encrypted**)
  → once expanded, it is Kontakt's native chunk sequence: Bank `0x03` | `0x0f02` (**only in a state**; an .nkm does not have it) | filename table `0x4b`.
* Inside the Bank: … | `0x37` (program list) → slot `0x29` → [`0x2b`, `0x47`, `0x36` = count + the Program itself]. The contents of an .nki are Program `0x28` | `0x47` | filename table `0x4b`.
* Tools for analysis and assembly: `nitree.py` (show the structure), `fastlz.py`, `kmulti.py`, `kstate.py`, `build_multi.py`. Kontakt's own error strings were checked with `kdebug.sh` (which reads `BEngine::s_strChunkLoadError` with lldb).

### 3.3 Test results

| State loaded | Result |
|---|---|
| An empty state saved by Kontakt itself | Restored |
| An .nki preset put into the state as is (SSO Violins, Factory Selection's Muted Trumpet, Kontakt's Empty.nki) | Rejected (warning). Placing an instrument in the position of a multi is not possible |
| A bundled multi .nkm (Piano Uno's Jazzz / Akku) used as a state as is | `unexpected data chunk (file corrupt)` (status code 3). The cause is that the .nkm has no `0x0f02` |
| `0x0f02` of an empty state inserted into Jazzz | **Restored** (Kontakt recognized 2 slots, and the re-saved state also changed). However, it was silent. It is a multi using Kontakt 8's Tools (Chords), and the Tools may not run without a GUI (unconfirmed) |
| **A self-built multi** (empty Bank + the Program of `Piano Uno.nki` in slot 1 + filename table) | **It sounded.** Rendered in 2 processes with a **bit-for-bit match**, 40 of 40 notes sounded, 22 s rendered in 0.53 to 0.57 s (about 40 times real time), onset +1 ms (the start of the sample). By the time `load_state` returned, preloading was already done, and no waiting was needed |
| Two Kontakt 8.2.1 states found in Cubase's `Across_the_stars.cpr` | The whole multi was encrypted. Restoration failed with status code 11. This is probably because the libraries used are not on this Mac, but **this is unconfirmed** |

**On encryption (important)**: The Program chunk of an SSO .nki is encrypted and cannot be expanded with FastLZ. For a multi that contains an instrument from an encrypted library, Kontakt saves **the whole multi encrypted** (confirmed in a Cubase state).
Therefore **a state for SSO cannot be created by a script**. It is necessary to have Kontakt itself save it once after authorization. Whether that state can be reloaded without a GUI is the first thing to check after authorization.

**Re-check with Kontakt 8.14.1 (2026-11-28 07:20)**: The user updated Kontakt 8 to 8.14.1 in Native Access (the tests above were on the pre-update version). The following also passed on 8.14.1.
* Restoration of the empty state (saved before the update).
* Restoration and sounding of the self-built Piano Uno multi (`ksso.py test`, peak 0.090).
* Two renders of `det_test.py` were bit-for-bit identical, and were **also bit-for-bit identical with the pre-update render (`det_pu_1.wav`)**. 40 of 40 notes sounded, at about 35 times real time.
* All exit codes were 0, and no new crash reports appeared (still 37).

The newly appearing log `PresetSlotManager::selectSlot: slot not found` does not affect the results.

## 4. Contents of SSO Discover (the parts of the files that can be read, and the official manual)

| Section | Patches | Articulations |
|---|---|---|
| Symphonic Strings | Violins 1 (a16), Violas (a12), Celli (a10), Basses (a8), each "All techniques" | Long, Short Pizzicato, Short Spiccato, Tremolo (**no legato, no Violins 2**) |
| Solo Strings | Solo Violin - Performance | Performance legato |
| Symphonic Brass | Horns (a2), Trumpets (a2), Tenor Trombones (a2), Bass Trombone Solo, Tuba Solo | Long, Short Staccato |
| | Horn Solo - Performance | Performance legato |
| Symphonic Woodwinds | Flute, Oboe, Clarinet, Bassoon (each Solo), Piccolo, Bass Clarinet | Long, Short Staccato |
| | Cor Anglais - Performance | Performance legato |
| Others | Mixed / Woodwind Ensembles (Orchestrator Long/Short), percussion, harp, piano | — |

* Articulations that exist only in the full SSO product are also shown in the UI as "DEMO NOTE", but when selected they play only one note (manual).
* **Controllers** (manual):
  * **Dynamics (CC1)**: "crossfades the recorded dynamic layers" → possibly an advantage over BBC Discover (volume only as measured, timbre unchanged).
  * **Expression (CC11)**: volume.
  * **Vibrato**: crossfade from senza to molto.
  * **Release**: the amount of release trigger.
  * **Tightness**: trims the start of the note to make the onset faster (in BBC this could not be controlled from the host).
  * Performance patches have **Bow Emph.** (emphasis of the bow in legato).
* **Switching articulations**: keyswitches (red keys; several can be pressed to layer them), **UACC** (CC32; in the v2 standard Long generic = 1, Legato generic = 20, etc.), UACC KS (one key, by velocity), **Articulation locked**, and the Articulation Mapper (switching by CC range, velocity, or playing speed; the default legato detection is a note gap of 0 to 250 ms).
* **Microphones**: Close / Tree / Ambient / Outrigger (strings also have Leader). The mix can be switched per articulation. Recorded at AIR Lyndhurst Hall.
* Sample size: 5.3 GB in total (Violins 494 MB, Violas 384, Celli 400, Basses 140, Horns a2 146 MB). **BBC SO Discover is 221 MB in total.**
* **Not yet measured on SSO**: the change in spectral centroid by CC1, onset up to −10 dB, determinism, and the effect of Tightness. After authorization, measure them with `ksso.py` and a procedure equivalent to `bbc.measure_timing`.

## 5. Verdict: can it replace the strings and horns of BBC SO Discover?

**Promising points**

* The dynamics are a crossfade of real layers (manual). The sample size is 24 times larger, and the microphone positions can be chosen.
* The onset can be tightened with Tightness.
* Kontakt's rendering is deterministic and fast (measured with Piano Uno).

**Weak points**

* There is **no** legato for section strings (the same as BBC Discover).
* **There is no Violins 2.** If both Vn I and Vn II are played with the same patch, then, as with BBC, the same samples are layered in unison.
* Horns are **a2** (BBC is a4). For horn melodies, the legato of Horn Solo can be used.
* User action is needed before it can be used.

**Required work (in order)** (as of 2026-11-28. Steps 1 to 3 are done; the results are in §8)

1. ~~User: authorize and register SSO Discover in Native Access~~ → done.
2. ~~Create the state once in the GUI~~ → done (`states/sso_main.state`, 16 instruments, §8.1).
3. ~~Reload without a GUI, and measure CC1, CC11, onset and determinism~~ → done (§8.2 to 8.7). **Remaining**: the keyswitch position for each instrument (`sso_ks_probe.py`), checking for gaps across the full range, and the onset of the short articulations.
4. If adopted: add it as a new sample library in `sources.py`. DYLD variables take effect only at process startup, so launch each job as a subprocess via `krun.sh` and finish with `os._exit(0)`.
5. Caution: according to another session's report, old files on this SSD (VSTs from 2016 to 2021) were corrupted. SSO's samples have no hash for verification, so verify by loading and by rendering the full range.

## 8. Measurements after authorization (2026-11-28, Kontakt Player 8.14.1)

### 8.1 Creating the state (once in the GUI)

* I opened Kontakt's screen with `ksso.py capture`. The screen-operation tool cannot handle a Python process (it has no app identifier). So I made a small launcher app, `KSSOHost.app`, and gave the same process the identifier `local.research.kssohost`. Its content is `redirect/kssohost.c`, which just execs `krun.sh ksso.py …`.
* Kontakt's screen is built with Qt and has no accessibility information, so it could not be operated from the background. With the user's permission I operated the whole screen, loaded 16 instruments from SSO Discover in the browser, and assigned MIDI channels (the settings files had already been redirected to `fake_home/` by `krun.sh`).
* Saved: `states/sso_main.state` (4.4 MB, the whole multi encrypted). The articulation switching method was left at the default keyswitches.

| ch | Instrument | ch | Instrument |
|---|---|---|---|
| 1 | Violins - All techniques | 9 | Bassoon Solo |
| 2 | Violas | 10 | Tuned - Timpani |
| 3 | Celli | 11 | Other - Harp |
| 4 | Basses | 12 | Trumpets a2 |
| 5 | Horns a2 | 13 | Tenor Trombones a2 |
| 6 | Flute Solo | 14 | Horn Solo - Performance |
| 7 | Oboe Solo | 15 | Tuba Solo |
| 8 | Clarinet Solo | 16 | Bass Trombone Solo |

### 8.2 Reloading without a GUI (the biggest unknown)

**It worked.** The result of running `./krun.sh sso_measure.py check` in a new process:

* `load_state` took 5.2 s. With no waiting, all 16 channels sounded (peaks of −12 to −33 dBFS).
* No warning dialog appeared, the exit code was 0, and no crash report appeared.

An encrypted state of an authorized library can be read without a GUI, as long as Kontakt saved it itself.

### 8.3 CC1 and CC11 (`sso_measure.py cc`, `sso_timbre.py`)

Conditions: long notes of 2.6 s, velocity 90. I analyzed 1.0 to 2.4 s, where the sound had settled.

* "High-band ratio" is the proportion (in dB) of the band above 1.4 kHz relative to the whole.
* "Max band change" is the largest difference between octave-band spectra, each normalized by its own total energy, at CC1 40 and 127. An operation that changes only volume gives 0 dB.

| Instrument | Volume CC1 10→127 | High-band ratio CC1 10 / 40 / 70 / 100 / 127 (dB) | Max band change CC1 40→127 | CC11 32→127 |
|---|---|---|---|---|
| Violins | +14.1 dB | −6.4 / −6.9 / −7.5 / −7.6 / −7.5 | 3.2 dB | Volume 12 dB, spectral change 0.0 |
| Violas | +8.5 | −8.2 / −7.8 / −6.0 / −4.8 / −4.7 | 4.4 | Same |
| Celli | +12.4 | −15.1 / −15.2 / −15.5 / −15.6 / −15.5 | 2.6 | Same |
| Basses | +20.9 | −35.1 / −34.6 / −34.2 / −30.4 / −31.2 | 5.9 | Same |
| **Horns a2** | +17.4 | **−55.5 / −41.5 / −31.8 / −20.7 / −17.3** | **37.1** | Same |
| Flute | +18.2 | −22.1 / −9.5 / −9.4 / −10.6 / −10.2 | 11.6 | Same |
| Oboe | +15.6 | −18.2 / −16.0 / −15.8 / −18.4 / −18.4 | 3.8 | Same |
| Clarinet | +14.4 | −16.8 / −6.1 / −7.6 / −5.8 / −5.0 | 6.9 | Same |
| Bassoon | +18.2 | −31.6 / −30.8 / −31.3 / −29.4 / −29.6 | 4.0 | Same |
| **Trumpets a2** | +19.1 | −13.2 / −9.2 / −3.9 / −4.6 / −3.9 | **27.0** | Same |
| **Tenor Trombones a2** | +20.9 | −47.9 / −38.9 / −25.2 / −13.9 / −13.8 | **27.6** | Same |
| **Tuba** | +21.2 | −62.5 / −60.3 / −59.0 / −40.0 / −37.5 | **23.5** | Same |
| **Bass Trombone** | +18.7 | −46.8 / −36.3 / −24.9 / −21.8 / −20.2 | **16.2** | Same |

* **Brass**: CC1 really switches between dynamic layers. It is round at p and bright at ff. BBC Discover changed only volume, so this is the biggest difference.
* **Woodwinds**: Flute and Clarinet become brighter from CC1 10→40. Above that it is mainly volume. Oboe and Bassoon change little.
* **Strings**: there is a layer crossfade (timbre change of 3 to 6 dB), but the timbral difference is small. The main change is volume. Judging by sample names, the string long notes have 3 layers: pp / mf / ff.
* **CC11**: pure volume for every instrument (spectral change 0.0 dB).

### 8.4 Onset of long notes (`sso_measure.py onset`, the same method as BBC's `measure_timing`)

Conditions: CC1 100, velocity 80, median of 3 notes. The values are the time to reach −20 / −10 / −6 dB relative to the sustained level.

| Instrument | −20 dB | −10 dB | −6 dB |
|---|---|---|---|
| Violins | 37 ms | **70 ms** | 122 ms |
| Violas | 48 | 101 | 119 |
| Celli | 56 | 134 | 190 |
| Basses | 110 | 293 | 343 |
| Horns a2 | 40 | 87 | 117 |
| Horn Solo (Performance) | 28 | 67 | 94 |
| Flute / Oboe / Clarinet / Bassoon | 9 / 53 / 24 / 27 | 46 / 88 / 33 / 36 | 55 / 177 / 44 / 51 |
| Trumpets a2 / Tenor Trombones a2 | 12 / 69 | 44 / 138 | 76 / 209 |
| Tuba / Bass Trombone | 5 / 35 | 26 / 47 | 47 / 63 |

Comparison: for BBC SO Discover, Violins I take 219 ms to −10 dB and 408 ms to −6 dB, and Celli take 510 ms to −6 dB (recorded in `scripts/bbc.py`).
SSO's upper three string sections reach −10 dB in 70 to 134 ms, which is **1/2 to 1/3 of BBC**. Only Basses are slow (293 ms). The "onset compensation" and "advancing" that are needed in the current BBC renders are almost unnecessary with SSO, or can be much smaller.

### 8.5 Timpani and harp (`sso_measure.py perc`)

* **Timpani**:
  * In the sample catalog (the names in the `.nkc`) there is only `Timp_hit`, 15 notes × 7 layers. **There are no roll samples.** Marimba and vibraphone do have rolls.
  * From velocity 16→127, the peak goes from −45 → −9 dB and the spectral centroid from 300 → 1,300 Hz. There are dynamic layers with different timbres.
  * In 8 repeated hits at the same velocity, the correlation of the first 30 ms from the second hit onward is 0.98 to 0.999, so **there is no round-robin**.
  * If a roll is built from hits at 16 per second, the starts do not line up (peak variation 23 dB) and it sounds mechanical.
  * → **A roll cannot be made with SSO Discover.** Keep using the VPO3 roll layer as now, or try VCSL and others.
* **Harp** (Other - Harp):
  * By sample name, Harp_Norm has 4 layers: p / mf / f / ff.
  * From velocity 16→127 the peak goes from −58 → −18 dB.
  * Repeated hits at the same velocity use the same sample (correlation 1.000).

### 8.6 Switching articulations (keyswitches, `sso_ks_probe.py`)

The switching method is left at the default keyswitches, and it also switches by MIDI notes without a GUI. On Violins (ch 1), I pressed key k and then played a test note, with these results:

* 0 = **Long** (sustained)
* 8 = a short note (sustain −27 dB, centroid 2.0 kHz → presumed **Spiccato**)
* 15 = a short, dark note (centroid 1.1 kHz → presumed **Pizzicato**)
* 22 = sustained (presumed **Tremolo**)
* Other keys are **silent**: the "DEMO NOTE" articulations that exist only in the full product.

The key positions should differ by instrument, so check each instrument with `sso_ks_probe.py` before using it. Alternatively, set UACC (CC32) in the GUI and save again.

### 8.7 Determinism

With `sso_measure.py det`, I rendered the same sequence of 48 notes on 16 channels in 2 processes.

* **They do not match bit for bit.** The RMS of the difference is −81 dB relative to the signal, and the peak of the difference is −93 to −119 dBFS, at an inaudible level.
* Piano Uno (unencrypted) matched bit for bit, so this seems to be a tiny fluctuation on the Spitfire script side (unconfirmed).
* If a cache is used for comparison, it must be compared with a tolerance rather than for an exact match.

### 8.8 Dynamic layers known from the sample catalog (`out/sso_articulations.txt`)

Counted from the sample names left in UTF-16 in the `.nkc`. Items with a count of 1 to 4 are for the full product's DEMO NOTE.

| Instrument | Layers |
|---|---|
| Violins / Violas / Celli long (vib / nonvib) | 3 layers: pp / mf / ff |
| Basses long | p / mf / f |
| Spiccato | 3 to 4 layers, RR 2 to 4 |
| Horns a2 long | 4 layers: pp / mp / mf / ff, RR 2 |
| Trumpets / Tenor Trombones / Bass Trombone long | 4 layers |
| Tuba long | 3 layers |
| Solo woodwind long | 3 layers: pp / mf / ff |
| `leg-ints` of the string sections | Only 1 layer at ff, about 20 intervals. It is for DEMO NOTE, and section legato cannot be used |

### 8.9 Verdict for this piece (Jerusalem)

1. **Timpani roll**: SSO Discover does not have one. Keep the roll as the current VPO3 (or try VCSL). SSO can be used for single hits (7 layers).
2. **CC1 dynamics**: real for brass. Being able to draw p to ff of horns, trumpets and trombones with CC1 is a big improvement over BBC Discover. For strings the effect is small: the timbre is almost the same and the volume changes.
3. **Onset**: strings (Vn / Va / Vc), brass and woodwinds are faster than BBC. The "slow onset" problem that is now compensated in post-processing is almost eliminated with SSO (except Basses).
4. **Horns a2, solo woodwinds, harp**:
   * Horns a2: 4 layers, with the largest timbral change from CC1. The number of players is a2, so to get an a4 equivalent, layer it twice or use it together with BBC.
   * Solo woodwinds: Fl / Ob / Cl / Bn all have 3 layers and a fast onset. For the two players of each in Parry's score, setting up two solo patches gives the actual number of players.
   * Harp: 4 layers.
5. **Operation without a GUI**: possible. Just reading `states/sso_main.state` makes 16 instruments usable. Articulations are switched by keyswitches (MIDI notes).

### 8.10 Creating states without taking over the screen or pointer (verified around 2026-11-28 08:00)

The user asked for "operations that complete inside the window, without taking over the whole screen or the pointer", so I tried that.

* **Operations that work**: With the Kontakt window opened by `KSSOHost.app`, the following operations reached it through the method of operating from behind the screen-operation tool (`app_*`). None of them brought the window to the front or moved the pointer (I checked the system pointer position before and after the operations).
  * Clicking a library tile
  * Scrolling the preset list
  * Double-clicking a preset to load an instrument
  * Pressing the close button at the upper left (→ the state is saved)
* **Accessibility information is not needed**: Kontakt still exposes nothing (0 elements), but clicks by coordinates are delivered as they are. The environment variable that enables Qt accessibility had no effect and was not needed.
* **Operations that do not work**: things that open as a separate window. The MIDI channel pull-down menu and the "What's New" screen at first launch fall into this, and both clicks and key input from behind are refused. What was refused in the first attempt was because "What's New" was showing.
* **Automatic assignment does not work**: Whether Kontakt's setting `midiChannelAssignmentK76` was set to 0 or 1 (tested only in the setting in the redirect target `fake_home/`, and restored after the test), loading by double-click in the browser left MIDI at Omni.

**Conclusion: if there is one state per instrument (MIDI Omni), it can be made without taking over the screen.**

* Procedure: `open -n KSSOHost.app --args capture <name>` → click the SSO Discover tile → scroll the list → double-click the instrument → close.
* For rendering, start one Kontakt instance per instrument and load each one's state (this matches the current setup of outputting stems per instrument).
* Prototypes: `states/sso/bass_clarinet.state`, `states/sso/piccolo.state`. Both sounded without a GUI in a new process (`sso_state_probe.py`).
  * Bass Clarinet: −23 to −28 dBFS at MIDI 36 to 55
  * Piccolo: −23 to −31 dBFS at MIDI 79 to 96. 72 is out of range
* `states/sso_main.state`, which combines 16 instruments into one, needs menu operations for assigning channels, so remaking it would require operating the whole screen. The current state can be used as it is.

**States created for all 33 instruments (2026-11-28 08:05 to 08:25, all by operation from behind)**

In `states/sso/` I saved all 33 presets of SSO Discover, one instrument at a time (MIDI Omni).

| Category | state |
|---|---|
| Strings | violins, violas, celli, basses, solo_violin |
| Woodwinds | piccolo, flute, oboe, cor_anglais, clarinet, bass_clarinet, bassoon, woodwind_ensembles |
| Brass | horns_a2, horn_solo, trumpets_a2, tenor_trombones_a2, bass_trombone, tuba |
| Percussion and keyboards | timpani, glockenspiel, xylophone, marimba, vibraphone, tubular_bells, celeste, grand_piano, harp, drums_high, drums_low, metal, toys |
| Ensembles | mixed_ensembles |

* **Tools for the procedure**:
  * `next_capture.sh <name>`: waits for the previous screen to close and be saved, then opens the next screen and prints the window number.
  * `redirect/kwin`: finds the window number of Kontakt's screen.
  * After that, one instrument takes 3 operations: click the tile → scroll the list (about 40 px per step) → double-click → close.
* **A constraint found along the way**: clicks from behind are **refused when the Kontakt window is hidden behind another app's window**. When the user brought Brave to the front at nearly full screen, it stopped at Celli. The same happened when it was placed in a different Space.
* **Countermeasure (approved by the user)**:
  * I added a `KSSO_FLOAT=1` feature to `redirect/alert.m`. It brings Kontakt's screen to the front every second with `-orderFrontRegardless`. The app does not become active, and the keyboard and pointer stay with the user.
  * `next_capture.sh` starts with this setting.
  * `NSFloatingWindowLevel`, which I tried first, could not be used because the window disappears from the screen-operation tool's list.
* **Verification**: With `sso_verify_all.sh`, I loaded all 33 in new processes without a GUI and played MIDI 24 to 96 every 6 semitones (results in `out/sso_verify_all.txt`).
  * **All 33 sounded.** Peaks were −8 to −26 dBFS. No crash reports appeared.
  * The three string sections sounded on only 2/13 notes, but this was because the first test note, MIDI 24, is a keyswitch and switched to an articulation that exists only in the full product (silent). When replayed from MIDI 36, everything within the range sounded: Violins 60 to 90, Violas 48 to 90, Celli 36 to 78.
  * Percussion (drums / metal / toys) has sound only on specific keys, so the small number of notes that sounded is normal.

### 8.11 Items that can be controlled by keyswitch and MIDI (2026-11-28, around 09:00, measured without a GUI)

**Keyswitches** (`sso_ks_map.py`, `sso_ks_check.py`. C-2 = 0):

* How judged: after pressing a key, I played two test notes (a fifth apart), and if both sounded, I judged the key to be a Discover articulation. The "DEMO NOTE" articulations that exist only in the full product play only the preview note, or are silent.
* All the keys in between are for DEMO NOTE.
* Results are in `out/ksmap/*.json` and `run.log`.

| Instrument | Long | Short (Spiccato / Staccato) | Pizzicato | Tremolo |
|---|---|---|---|---|
| Violins | 0 | 8 | 15 | 22 |
| Violas / Celli | 0 | 7 | 14 | 21 |
| Basses | 0 | 5 | 11 | 16 |
| Flute | 0 | 7 | | |
| Piccolo | 0 | 6 | | |
| Oboe | 0 | 5 | | |
| Clarinet | 0 | 3 | | |
| Bass Clarinet | 0 | 2 | | |
| Bassoon | 0 | 6 | | |
| Horns a2 | 0 | 5 | | |
| Trumpets a2, Tenor Trombones a2, Bass Trombone, Tuba | 0 | 4 | | |

* **Patches with no keyswitches**: Horn Solo / Solo Violin / Cor Anglais (Performance patches), Timpani, Harp, and keyboard percussion.
* **Timpani key offset**: to sound the actual pitch P, press key P + 12. Keys 48 to 72 are the actual pitches C2 to C4. Keys 84 to 109 repeat the same samples (a layout for hitting with two fingers), and are no substitute for a roll (correlation 0.99).

**CC** (`sso_cc_probe.py`. On Violins and Horns a2, I compared each CC at 0 and 127):

| CC | Function |
|---|---|
| CC1 | Dynamics |
| CC7 | Volume |
| CC11 | Expression. Volume only |
| CC17 | Release (at 127 the release is longer) |
| CC21 | Vibrato (a depth of +16 cents on Violins) |
| CC23 | A volume-type knob whose default value is 127 (−5 dB at 100, silent at 0). It has no effect if it is not sent |

* I found no CC that moves Tightness.

## 9. Production rendering module `scripts/sso.py` (2026-11-28, requested by the parent session)

At the request of the parent session (the main Jerusalem session), I created `scripts/sso.py` (new) and `libraries/SSO_states/` (the states of 17 instruments and `calib.json`). I did not change the existing `scripts/`. I have not committed anything.

**API** (imported from `scripts/`; used the same way as bbc.py):

* `PRESETS`: 31 of them. `sso_<instrument>` is the long note, and `sso_<instrument>_stacc` is the short note.
  * The instruments are violins / violas / celli / basses / flute / piccolo / oboe / clarinet / bassoon / horns_a2 / trumpets_a2 / tenor_trombones_a2 / bass_trombone / tuba.
  * In addition there are sso_horn_solo / sso_timpani / sso_harp.
* `render_job(preset, midi, out_wav, end_s, tail_s=3.0) -> peak`:
  * Renders a job MIDI (1 track, 120 bpm / 960 tpq) in a separate process via `krun.sh`.
  * Adds a keyswitch at t = 0, and shifts the keys by +12 for timpani.
  * The output is a 44.1 kHz stereo float WAV (end_s + a 3 s tail).
  * It can be called from a `ProcessPoolExecutor`.
* `level_to_cc(preset, level_db, pitch=None) -> (cc1, cc11)`
* `level_to_vel(preset, level_db, pitch=None) -> velocity`
* `uses_velocity(preset)`
* `advance_ms(preset)`
* `ff_level_dbfs(preset)`
* Commands for checking: `python scripts/sso.py info` and `python scripts/sso.py test [-jN] [preset…]`

**Handling of dynamics** (`sso_calibrate.py`: for each instrument, 5 pitches, and the average of 4 strikes for short notes and 2 strikes for long notes):

* **Long**: CC1 changes the volume while switching the dynamic layers (12 to 42 dB over CC1 0 to 127). Velocity has no effect.
  * `level_to_cc` picks "the value at which CC1 alone reaches the target volume", so the layer matches the dynamic marking. Any shortfall or excess is adjusted with CC11.
  * The pp of Violas / Celli / Piccolo is still too loud even at CC1 = 0, so it is lowered with CC11.
* **Short, timpani, harp**: velocity determines the layer and the volume, and CC1 has no effect. `level_to_vel` determines the velocity, and the rest is adjusted with CC11.
* **CC11**: 20·log10(v/127) in every patch. Only for the harp, 40·log10(v/127).
* **Volume dips at layer boundaries** (1 to 3 dB for bassoon, flute, tuba and horns) are handled by making the curve monotonic with the minimum taken from the right. ff always becomes CC1 = 127.
* **Specifying pitch**: the volume of a layer varies by a few dB with pitch. If `pitch` is passed, the curve for that pitch is interpolated and used.

**Self-test** (`out/sso_selftest.log`. At pitches not used in calibration, I played pp / mf / ff and measured the difference from ff):

* For most of the 31 presets, it fell within ±3 dB of the target.
* Large deviations: Bassoon long pp (−11.8, target −17.5), Violas long pp and mf (+3.9 / +3.2 dB), and some of the shorts (±3 to 4 dB).
* 31 jobs with 2 processes in parallel took 89 s. That is 5 to 6 s per job, of which about 4.5 s is Kontakt's startup.
* The actual job `bn.1` (142.5 s) could be rendered in 8.2 s.

**Onset** (`advance_ms`. For long notes at CC1 64, the median over 5 pitches of the time to −10 dB):

| Instrument | Long (ms) | Short (ms) |
|---|---|---|
| Violins | 75 | 41 |
| Violas | 122 | 37 |
| Celli | 132 | 32 |
| Basses | **231** | 37 |
| Flute | 43 | 41 |
| Piccolo | 56 | 27 |
| Oboe | 92 | 27 |
| Clarinet | 25 | 31 |
| Bassoon | 38 | 12 |
| Horns a2 | 89 | 20 |
| Horn Solo | 22 | |
| Trumpets | 33 | 18 |
| Tenor Trombones | 78 | 34 |
| Bass Trombone | 68 | 50 |
| Tuba | 43 | 40 |
| Timpani | | 28 |
| Harp | | 16 |

* It varies with dynamics and pitch. For example, Violins are pp 190 / mf 125 / ff 55 ms, and Celli and Tenor Trombones are 150 to 280 ms.

**Parallel execution**:

* Each process uses up to 1.4 GB of memory and less than one CPU core.
* With 2 in parallel, I confirmed that the results match bit for bit those of running alone.
* I have not tried 3 or more in parallel (this Mac has 40 GB and 16 threads; up to 4 in parallel is probably comfortable).
* Several processes writing the same redirect-target settings (`fake_home/`) did not corrupt them (OK with `plutil -lint`).

**Constraints**:

* There is no timpani roll. There is no round-robin either.
* Basses long notes have a slow onset (about 230 ms).
* There is no section legato. There is no Violins 2. Horns are a2.
* Results rendered in 2 processes do not match bit for bit (the difference is −81 dB).
* Tightness cannot be controlled from CC.
* The states depend on Kontakt 8.14.1 and on this Mac's SSO authorization. When Kontakt is updated, verify with `sso_verify_all.sh`.
* To run it, `krun.sh` / `redirect.dylib` / `kexit.py` in `research/kontakt_sso/` are required.

**Correction of an error made along the way**:

* In the middle of calibration, I suspected that "when rendering in parallel, sample loading cannot keep up and sound drops out". The actual cause was that, when `sso_calibrate.py` was given 2 instruments, it reused the first instrument's engine. The second one, Horns, was measured with Violins' sound.
* After fixing it to one instrument per process, the results match between parallel and single runs.

## 6. Files (all in `research/kontakt_sso/`)

| File | Contents |
|---|---|
| `ksso.py` | **Prototype**: `capture` (create the state once in the GUI), `test`, `render`, `render_midi()` |
| `krun.sh` | Starts Python with `redirect.dylib` inserted (automatic answer to warnings, redirection of settings writes during tests) |
| `redirect/redirect.c`, `redirect/alert.m`, `redirect/redirect.dylib` | Path redirection, logging of file operations, automatic answering of NSAlert |
| `nitree.py`, `fastlz.py`, `kmulti.py`, `kstate.py`, `nkm_state.py`, `build_multi.py` | Analysis of the NI container, expansion and recompression, assembly of multis |
| `kdebug.sh`, `kdbg.py` | Get Kontakt's load error strings and status codes with lldb |
| `probe_kontakt.py`, `load_test.py`, `poll_load*.py`, `play_test.py`, `det_test.py` | Test scripts |
| `states/pianouno_multi.state` | The state of the self-built multi (proof that it sounds without a GUI) |
| `out/det_pu_*.wav` | Renders of the determinism test (Piano Uno) |
| `out/cpr_state_*.bin`, `states/cpr_ats_*.state` | Kontakt states read out of a Cubase project (the project itself was not changed) |
| `out/sso_manual.txt` | Text extracted from the official manual PDF (for reference) |
| `kexit.py` | Exit handling for scripts that load Kontakt (`os._exit`; avoids the crash at exit) |
| `KSSOHost.app`, `redirect/kssohost.c` | Launcher app. It gives an app identifier to the Python process that opens Kontakt's screen, so that the screen-operation tool can handle it. Usage: `open -n KSSOHost.app --args capture <name>` |
| `states/sso_main.state` | **The state of 16 SSO Discover instruments** (saved by Kontakt; channel assignment in §8.1) |
| `sso_measure.py` | Measurements of SSO: `check` / `cc` / `onset` / `perc` / `det` |
| `sso_timbre.py` | Octave-band spectrum comparison for CC1 / CC11 |
| `sso_ks_probe.py` | Finds keyswitch positions without a GUI |
| `out/sso/*.wav`, `out/sso/*.json` | Renders and numbers from the measurements |
| `out/sso_sample_names.txt`, `out/sso_articulations.txt` | Sample names read from the `.nkc`, and the tally of articulations, dynamic layers and RR |
| `states/sso/*.state`, `sso_state_probe.py` | **States of all 33 SSO Discover instruments** (one instrument each, MIDI Omni; created without taking over the screen, §8.10) and the script to check them |
| `next_capture.sh`, `redirect/kwin`, `redirect/kwin.swift` | Helpers for creating states by operation from behind: wait for the previous screen to be saved, open the next screen at the front, and print the window number |
| `sso_verify_all.sh`, `out/sso_verify_all.txt` | The check that loads and plays all states without a GUI, and its results |
| `sso_ks_map.py`, `sso_ks_map_all.sh`, `sso_ks_check.py`, `out/ksmap/` | Map of keyswitches and keys that sound (§8.11) |
| `sso_cc_probe.py`, `out/ksmap/*_cc.json` | Which CC moves what (§8.11) |
| `sso_calibrate.py`, `out/calib_all.log`, `out/sso_selftest.log` | Calibration of volume and onset for `scripts/sso.py`, and the self-test results (§9) |
| `next_view.sh`, `ksso.py view` | Only display a state (the image could not be captured while the screen was locked, or in a display where the state was loaded first) |
| (outside) `scripts/sso.py`, `libraries/SSO_states/` | The production rendering module, and the states of 17 instruments with `calib.json` (§9. Newly created at the parent session's request) |
| `states/ax_probe.state` | A by-product of trying operation from behind (Bass Clarinet, Omni) |
| `out/kontakt8_fakeprefs_backup.plist` | A copy of the `fake_home/` settings taken before the §8.10 test (restored from this after the test) |

## 7. Changes that happened outside this folder during the investigation (report)

Early in the investigation, before the redirection was put in place (08:36 to 08:51), I started Kontakt 8, and Kontakt created or rewrote the following as normal first-launch behavior:

* It newly created `~/Library/Application Support/Native Instruments/Kontakt 8/` (komplete.db3, user_config.db3, default/, etc.). I tried to move it, but permission was denied, so I left it as it is.
* It newly created `~/Library/Preferences/com.native-instruments.Kontakt 8.plist` (defaults only).
* It newly created `~/Library/Caches/Kontakt 8/`.
* It added 9 rows for Kontakt 8's bundled content to `inst_state` in Native Access's `pal.db`.
* It recreated the -wal / -shm of `~/Library/Application Support/Native Instruments/Shared/favorites.db3` (normal SQLite processing; the main file is unchanged).

From 08:52 on, my tests redirected all of these to `fake_home/`. `~/Library/Application Support/Native Instruments/Kontakt 7/` and `/Users/Shared/Native Instruments/installed_products/`, created at 12:03, were created by a confirmation run that started Kontakt without redirection right after the user's chown (according to the crash_check session's notes; my runs were with redirection).
I did not touch the settings of Kontakt or Native Access, plugin settings, `scripts/` `midi/` `renders/` `stems/` `docs/` or `libraries/`.

**External changes that occurred in the 2026-11-28 measurements** (all normal Kontakt behavior; confirmed in `out/fileops.log`):

* Kontakt rewrote 11 of SSO Discover's `Samples/*.nkc` (caches of sample locations) between 07:23 and 07:35. The sample bodies (`.nkx`) are unchanged.
* It rewrote `Piano Uno 1.0.nkc` at 07:20 (during the re-check on 8.14.1).
* It updated the -wal / -shm of `~/Library/Application Support/Native Instruments/Shared/favorites.db3`. The main file remains as of 2022.
* Kontakt's browser extracted images and other things of other libraries to a temporary folder in `/var/folders/…/T/`.
* Other user settings were redirected to `fake_home/`. It was the user (via Native Access) who updated Kontakt to 8.14.1.

Sources: [SSO Discover installation procedure](https://support.spitfireaudio.com/en/articles/12769367-how-do-i-install-spitfire-symphony-orchestra-discover), [SSO Discover FAQ](https://support.spitfireaudio.com/en/articles/12808705-spitfire-symphony-orchestra-discover-faq), [User Manual PDF](https://www.spitfireaudio.com/cdn/shop/files/Spitfire_Symphony_Orchestra_Discover_User_Manual_243f9566-7728-418c-bff3-7de6bf0d37a3.pdf), [Product page](https://www.spitfireaudio.com/products/spitfire-symphony-orchestra-discover)
