# Crash investigation report (2026-11-27)

Scope: all .ips files in `~/Library/Logs/DiagnosticReports/`, `/Library/Logs/DiagnosticReports/`, the macOS unified log (ReportCrash, 06:30-08:54),
the render logs of the main session, and the scripts and logs of the two research sessions (`research/kontakt_sso/`, `research/ssd_plugins/`).
No production script or output was changed (diagnosis only). Working files were written only to `research/crash_check/`.

> Since 2026-12-07, the Jerusalem paths quoted here (`midi/`, `renders/`, `stems_*/`, `_render_cache.nosync/`) are under `pieces/jerusalem/`, and `scripts/bbc.py` is `dtm/bbc.py`.

## Conclusion

1. **The cause of "Python quit unexpectedly" is not the production pipeline but the plugin tests of the two research sessions.**
   There were 21 `python3.13` crash reports today (plus 2 `auvaltool` and 2 `mscore`).
   **0 processes had Spitfire BBC SO loaded** (I checked the used images in all reports).
2. **The production output is intact.** The WAVs of all 28 jobs in `midi/jobs.json` are healthy (no NaN/Inf, no silence, lengths OK).
   The latest mix and master also read without problems.
3. The suspicion of a "crash at plugin teardown" was **ruled out for BBC SO** (see section 3 below).
   There is one crash at exit, but it is in a Kontakt 8 research script, and it did not affect the results that had already been rendered.
4. No fix to the production scripts is needed.

## 1. Breakdown of the crashes (25 reports; times are JST; the full list is in `research/crash_check/crash_table.md`)

| Group | Count | Time | Process / parent | Crash location | Cause |
|---|---|---|---|---|---|
| A. Heap corruption in `MSP` plugins (VST2 of VSCO2 Orchestra / Iowa Piano / Sketching Orchestra) | **18** (python3.13) | 08:49:32-08:56:13 | `python3.13` <- `run_probe.py` (ssd_plugins session). The plugins were copies in `/private/tmp/.../scratchpad/vsco2*/` | `malloc_zone_error` (SIGABRT) during `MSEUtil::ReadStringFromFile` / `MInstrument::Load` / `juce::String` construction. One at exit in `~MInstrument`, one SIGILL (via abort) | The plugin files on the SSD are corrupted (sibling note `ssd-plugins-corruption-heads-up.md`), and reading a broken length value corrupts the heap. **This is the very purpose of the test** (`run_probe.py` tries them one at a time in separate processes, and the watcher kills any hang) |
| B. Kontakt 7/8 ProductScan thread abort | **4** (python3.13 x2: 08:24:35 / 08:30:09, auvaltool x2: 08:34:22 / 08:34:33) | 08:24-08:34 | `probe_kontakt.py 8` / `probe_kontakt.py 7` (kontakt_sso session), `auvaltool` (ssd_plugins session) | `boost::filesystem::create_directories` throws an exception -> `std::terminate` -> abort | `/Users/Shared/Native Instruments` is owned by **uid 502** (a leftover of the old environment; the real user is 501) and is not writable, so Kontakt cannot create `installed_products` and always aborts at startup. Confirmed by the auval log line `Permission denied "/Users/Shared/Native Instruments/installed_products"`. The kontakt_sso session worked around it at 08:36 with `redirect.dylib` (a DYLD injection), and **there have been no crashes of this type since** |
| C. SIGSEGV at exit in Kontakt 8 | **1** | 08:51:30 (started 08:51:06) | `load_test.py` via `krun.sh` (kontakt_sso) | NULL reference in `exit()` -> `QApplication::~QApplication` -> `qAccessibleCleanup` | Thought to be a bug in the exit handling of Kontakt's built-in Qt (in headless runs it hits a state with no QApplication). `load_test.log` / `load_test.wav` / `after_load.state` had **already been written at 08:51:29**, so the results are intact |
| D. crashpad child process of `mscore` | **2** | 07:55:25 / 07:55:26 | `/Applications/MuseScore 4.app` (parent is launchd) | `crashpad::DoubleForkAndExec` -> `LogMessage` FATAL ("crashed on child side of fork pre-exec") | `MuseScore 4.app` was updated at 07:55:22 (now 4.7.7). On the launch right after that, it is presumed to have failed before exec'ing the crash-reporting helper (crashpad_handler) (from the stack and asi). **It was not the rendering by mscore itself.** It has not recurred in the later Muse renders (08:11 to 08:44) |

Total: Python 21 + auvaltool 2 + mscore 2 = 25 (the number of reports keeps growing while the research sessions are running).

**There were no Python crashes from 07:00 to 08:24.** The dialogs the user saw during this period (when the main session's BBC/VPO3/Muse renders were running) were from other apps, not Python:
`Brave Browser` x5 (07:04-07:06), `browser-ax` (07:05), `com.apple.AuthenticationServices.Helper` x2 (07:48, 08:16), `MTLCompilerService` (08:21), `mscore` x2 (07:55).
The first `python3.13` report is at 08:24:42 (the Kontakt 8 test).
In the macOS unified log (ReportCrash) as well, 16 python3.13 crashes were processed between 06:30 and 08:54, all after 08:24 (consistent with the .ips files).

### Conspicuous but unrelated to this matter
- `AdskLicensingService` (the Autodesk license daemon, root) **has been crashing in a restart loop since 06:39 this morning**
  (814 or more times in the unified log, 32 reports kept in `/Library/Logs/DiagnosticReports/`).
  It is an `EXC_GUARD` (`mach_msg_trap() ... not allowed on this platform`) and looks like an incompatibility with macOS 26.
  Because it is a root daemon no dialog appears, but it uses a little of the log and CPU. If you do not use Autodesk products, consider disabling or removing it (I did not touch it).

## 2. Time cross-check with the production renders

| Production activity (last-modified time of the log) | Python crashes in that period |
|---|---|
| `run_vpo_repro` 07:23, `run_hybrid_t1` 07:27, `mix_t2/t3` 07:30/07:32, `run_bbc_t1` 07:35, `restore_hybrid` 07:36, `run_hybrid_final` 07:42 | None |
| `run_muse_t1` 08:11, `restore_hybrid2` 08:12, `run_muse_t2` 08:17, `restore_hybrid3` 08:18, `run_muse_t3` 08:21 | None (only `MTLCompilerService` at 08:21) |
| `run_D_final` until 08:26 | The Kontakt 8 test crash at 08:24:35 **merely overlapped** (the report's used images are `dawdreamer.so` + `Kontakt 8.vst3`, with no BBC SO. The parent is `probe_kontakt.py`) |
| Last write of all job WAVs 08:35:17-08:35:52 (18 BBC jobs + Muse + VPO3), `mix_t4` 08:38, `mix_t5` 08:43 | None |
| (Reference) Research session activity: `probe_kontakt.py` 08:24, Kontakt 7 test 08:30, auval 08:34, `redirect.dylib` 08:36, `load_test` 08:51, VSCO2 brute-force `run_probe.py` 08:48-08:56 | The crashes correspond one to one with these times (parent process, used images, and `exit -6` in `vsco2_*.json` all match) |

The production logs (`run_*.log`, `restore_hybrid*.log`, `mix_t*.log`, `an_t*.log`) contain no lines with crash / abort / error / Traceback / BrokenProcessPool.

## 3. Verifying the suspicion "DawDreamer + Spitfire crash at exit"

- None of the 25 reports lists an image of `BBC Symphony Orchestra.vst3`.
- **Minimal reproduction** (`bbc_exit_test.py`, which imports `render_midi` from `dtm/bbc.py` as is; the production script is unchanged):
  - Single process x3: `bbc_violin1` with 4 s warm-up + 2 s rendering -> normal interpreter exit. **All 3 times exit code 0, no new .ips.**
  - `ProcessPoolExecutor(2)` x2 (4 jobs each: violin1 / cello / horn / trumpet, built the same way as `render.py`) -> normal pool shutdown. **Both times exit code 0, no new .ips.**
  - In total, 11 plugin creations and destructions, with output finite and not silent.
  - Two new .ips files appeared during the test (`085556`, `085613`), but in both the loaded image is `MSP`, with no BBC SO, and the parent is `run_probe.py` (`python3`) of ssd_plugins.
    All 5 of my runs had `zsh` as parent and exit code 0, and the only plugin was BBC SO, so these are not from my processes.
- From the above, the production path that loads BBC SO headless does not reproduce a crash at exit (at least in this environment and state).
- Caveat: the full render of 6 parallel x 18 jobs, the same as production, was not re-run because of the constraint "do not run production scripts".
  However, no crash reports appeared during the full render at 08:35 (which included the 18 BBC jobs) either.
- There was one crash at exit itself, in group C (Kontakt 8). Its form, "crashing after the output is written", is just as you suspected, but it is not BBC SO.

## 4. Soundness of the outputs (`check_outputs.py` / `scan_wavs.py`, read-only)

- For **all 28 jobs** in `midi/jobs.json`, `_render_cache.nosync/jobs/*.wav` exists.
  44.1 kHz, 2 ch, float. **0** NaN/Inf, peak -26.0 to -1.5 dBFS, no silence.
  The length is `end` + 4.00 s (= `BBC_TAIL_S`) for the 18 BBC jobs, and `end` + 1.3 to 3.0 s (the tail) for the others; none is short.
  The end of the sounding region also reaches near `end`, so there is no sign of being cut off partway (e.g. `va.2` end 77.12 s -> sounding until 80.5 s).
- `renders/Jerusalem_mix_muse_t5.wav` (141.43 s, peak -2.1 dB, RMS -18.9 dB), `renders/Jerusalem_mix_hybrid_B.wav` (141.58 s, -1.6 dB),
  and `Jerusalem_master.wav` (141.58 s, PCM_24, peak -1.6 dB, RMS -18.9 dB) were all read in full and are finite.
- In addition, I read in full 16 files in `renders/*.wav` and 26 files in `stems_muse_t5/` and `stems_final/`, 42 files in total, with 0 anomalies.
- Details: `research/crash_check/outputs_check.json`.
- Side note (unrelated to the crashes): the WAVs in `jobs/` are from the last full render at 08:35 (Muse configuration), and the master is a hybrid-type mix from 07:41.

## 5. Proposals (none applied)

1. **Kontakt 7/8 (group B): the root fix is a one-time manual command** (same as the note in `redirect.c`; it needs privileges, so the user runs it):
   ```bash
   sudo chown -R "$(whoami)" "/Users/Shared/Native Instruments"
   ```
   This should stop the abort at Kontakt startup even without `krun.sh` / `redirect.dylib` (not run, not verified). To confirm, check that `/bin/ls -ldn "/Users/Shared/Native Instruments"` shows 501.
2. **Crash at exit in Kontakt 8 (group C)**: the minimal fix is to call `os._exit(0)` at the end of the research `load_test.py` / `poll_load.py` etc., after flushing the output.
   It is not needed in the production scripts (not reproduced with BBC SO).
3. **MSP crashes (group A)** are the expected failures of the test. Only while the dialogs are annoying, at the user's discretion, you can set
   ```bash
   defaults write com.apple.CrashReporter DialogType none
   ```
   and, when finished, undo it with
   ```bash
   defaults delete com.apple.CrashReporter DialogType
   ```
   (the .ips reports are still kept). Alternatively, wait for the ssd_plugins session to finish. I did not change the setting.
   The plugin files themselves are corrupted on the SSD, so, as in the sibling note, I recommend comparing hashes against another source.
4. **mscore (group D)**: no action needed (only 2 times, right after the replacement). If it recurs, check the execute permission and quarantine attribute (`xattr`) of `crashpad_handler`.
5. **Production (`render.py` / `bbc.py` / `calibrate.py` / `muse.py`)**: no change needed. I do not propose "add `os._exit(0)`" or "release the plugins explicitly", because there is no evidence for them this time
   (it is safer not to put changes whose effect is unconfirmed into production).

## 6. Addendum (12:05): measures taken with the user's approval, and their results

| Target | Cause | What was done | Result |
|---|---|---|---|
| `AdskLicensingService` (root daemon) | Autodesk Licensing 9.1.0.86 left behind by AutoCAD for Mac 2020 from 2019 (`ACDMAC2020JA` in the log). AutoCAD itself is no longer installed, and on macOS 26 it fails with `EXC_GUARD` at every launch. Because of `KeepAlive` it restarted about every 10 seconds, and the loop continued even after the 09:12 restart (814 or more times today, launchd `runs = 736`) | `sudo launchctl bootout` and `sudo launchctl disable` (12:03:05). No files were deleted | launchd removed the service and it is registered as disabled (it will not start after a reboot either). The last crash was at 12:02:58, with none since |
| `/Users/Shared/Native Instruments`, `/Users/Shared/NI Resources` | Owned by uid 502 (a user that does not exist on this Mac; a leftover of migration) and not writable. Kontakt 7/8 could not create `installed_products` and aborted | `sudo chown -R sohma` (12:03) | Both folders are now uid 501, with all contents transferred as well. A write test also succeeded. **Without `redirect.dylib`, loading Kontakt 8 / 7 into DawDreamer -> rendering 1 second -> exit code 0, no crash report** (`kontakt_start_test.py`) |

How to undo (Autodesk):
`sudo launchctl enable system/com.autodesk.AdskLicensingService`, then
`sudo launchctl bootstrap system /Library/LaunchDaemons/com.autodesk.AdskLicensingService.plist`.
To remove it completely, use Autodesk's official uninstaller.

### Kontakt 8 "at exit" crash (kontakt_sso session) -> resolved from 12:19 onward

**12:24 addendum:** the kontakt_sso session added `research/kontakt_sso/kexit.py`.
It flushes stdout/stderr at atexit and then calls `os._exit`, and all 8 scripts that load Kontakt call `kexit.install()` first.
By my check, the last Python crash was at 12:19:18 (a run from before the fix), and there have been 0 since. The last Autodesk crash remains at 12:02.
Caveat: `kexit` sets exit code 1 only for an uncaught exception. Even if a script explicitly returns non-zero, such as `sys.exit(2)`, the exit code becomes 0.

The following is the record from before the fix.


- The 8 Python crashes that increased after 09:01 (09:01, 09:02, 11:15 x3, 11:55, 11:57, 11:59) are **all the same type as group C**:
  `exit()` -> `~QApplication` of Kontakt 8 -> SIGSEGV in `qAccessibleCleanup`.
  They come from the test scripts of the kontakt_sso session run via `krun.sh` / `kdebug.sh`.
- The fix: at the end of each script in that session, call `os._exit(0)` after flushing the output. This skips the C++ static destructors.
  With `kontakt_start_test.py`, I confirmed that in this form both Kontakt 7 and 8 exit with code 0 without crashing.
- I have asked that session twice by message (11:17, 12:05). The files are being edited by another session, so I did not rewrite them directly.
- **If Kontakt is built into production** (as workers of the ProcessPoolExecutor in `render.py`), it will crash at exit for the same reason.
  A worker function cannot terminate before returning its result. It is safer not to use a pool, to run one job per subprocess, and to call `os._exit(0)` at the end.

### Reference (not addressed; harmless at present)

There are other folders still owned by uid 502:
`/Library/Application Support/Waves`, `/Library/Audio/Plug-Ins/WPAPI`, `/Users/Shared/Adobe/*`, `/Users/Shared/Canon_Inc_IC/*`, `/Users/Shared/UnrealEngine/Launcher`, and others.
No crashes caused by these appeared today. If symptoms appear, such as Waves plugins failing to save settings or licenses, the same `chown` will fix them.

## Appendix: files created (all inside `research/crash_check/`)

- `parse_ips.py` ... summary of an .ips (time, parent, exception, frames, loaded images)
- `summarize_reports.py` -> `crash_table.md` ... classification table and counts for all reports
- `check_outputs.py` -> `outputs_check.json` ... inspection of the job WAVs and the mix/master
- `scan_wavs.py` ... full-read inspection of any WAV
- `bbc_exit_test.py` + `out/` ... reproduction test of the BBC SO crash at exit (logs and short WAVs)
- `fix_sudo.sh` ... a record of the two approved administrator operations and how to undo them. In practice, because root could not read the files on the external SSD, the same commands were run directly via osascript
- `kontakt_start_test.py` ... check that Kontakt 7/8 can start without `redirect.dylib` after the chown (exits with `os._exit(0)`)
