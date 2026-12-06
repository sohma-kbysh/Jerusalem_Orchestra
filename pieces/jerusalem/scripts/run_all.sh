#!/bin/zsh
# Reproduce the whole production from the transcription to the deliverables.
#   pieces/jerusalem/scripts/run_all.sh [profile]        (default profile: final)
# Requirements (see pieces/jerusalem/docs/production_notes.md "Environment"; paths below are
# from the repository root):
#   _env.nosync/venv  (python 3.13: dawdreamer pedalboard mido pretty_midi soundfile pyloudnorm matplotlib scipy)
#   _tools.nosync/bin/sfizz_render (sfizz built from source, float32 WAV patch)
#   libraries/VPO3, libraries/GeneralUser_GS, ffmpeg, fluidsynth (optional)
#   BBC SO Discover (VST3 + samples on the Logitec SSD) when JERUSALEM_SOURCES uses it
# Sound sources: JERUSALEM_SOURCES=vpo|hybrid|bbc|hybrid_muse (default hybrid_muse; sources.SOURCE_SETS;
#   "vpo" reproduces the 2026-11-27 all-VPO3 master)
# Organ: JERUSALEM_ORGAN=gm|vcsl|burea|vcslb (default gm; recorded pipe organs in dtm/organ.py, A8/A9;
#   A9 = JERUSALEM_SOURCES=vpo_bbclayer JERUSALEM_ORGAN=vcslb)
set -euo pipefail
HERE="${0:A:h}"
ROOT="${HERE:h}"          # this piece: pieces/jerusalem
REPO="${ROOT:h:h}"        # the repository: _env.nosync, _tools.nosync, dtm/, libraries/
PY="$REPO/_env.nosync/venv/bin/python"
PROFILE="${1:-final}"
# project-local tools first (sfizz_render); ffmpeg / fluidsynth from Homebrew,
# with the imageio-ffmpeg build in the venv as a fallback for ffmpeg
export PATH="$REPO/_tools.nosync/bin:$PATH"
if ! command -v ffmpeg >/dev/null; then
  export PATH="$REPO/_tools.nosync/fallback:$PATH"
fi
cd "$ROOT/scripts"
"$PY" score_text.py validate "$ROOT"/transcription/page_*.txt
"$PY" build_presets.py
"$PY" build_midi.py
"$PY" analyze_score.py
"$PY" calibrate.py
"$PY" render.py
"$PY" mix.py --profile "$PROFILE" --out "$PROFILE" --exclude Choir
"$PY" mix.py --profile "$PROFILE" --out "${PROFILE}_with_choir"
if command -v fluidsynth >/dev/null; then
  "$PY" baseline_gm.py
else
  echo "fluidsynth not found: keeping the existing renders/Jerusalem_GM_baseline.wav"
fi
"$PY" analyze.py "$ROOT/renders/Jerusalem_mix_$PROFILE.wav" \
      --stems "$ROOT/_render_cache.nosync/stems_$PROFILE" \
      --compare "$ROOT/renders/Jerusalem_GM_baseline.wav" --tag "$PROFILE"
"$PY" export.py "$PROFILE"
"$PY" export.py "${PROFILE}_with_choir" --alt
"$PY" check_release.py final
"$PY" dump_settings.py
