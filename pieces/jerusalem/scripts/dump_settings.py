#!/usr/bin/env python3
"""dump_settings.py -- write docs/settings_final.json: every sound-source,
preset, performance and mix setting used for the final master."""
from __future__ import annotations

import json
from pathlib import Path

import _paths  # noqa: F401  (dtm/ on sys.path)
import bbc
import build_midi
import build_presets
import mix
import muse
import sources

ROOT = Path(__file__).resolve().parents[1]


def main():
    out = dict(
        description="All sound-source, preset, performance and mix settings used for Jerusalem_master (profile 'final').",
        instrumentation=build_midi.STAFF,
        preset_overrides=build_presets.FAMILY,
        preset_sources={k: v[0] for k, v in build_presets.PRESETS.items()},
        sound_sources=dict(selection=sources.SOURCES, bbc_staves=sorted(sources.SOURCE_SETS[sources.SOURCES]),
                           bbc_patches={k: list(v) for k, v in bbc.PRESETS.items()},
                           bbc_ff_cc11=sources.BBC_FF_CC11, bbc_short_velocity=sources.BBC_SHORT_VEL,
                           bbc_onset_advance=json.loads(bbc.TIMING.read_text()) if bbc.TIMING.exists() else None,
                           bbc_mix=dict(keep_side=mix.BBC_KEEP_SIDE, keep_side_default=mix.BBC_KEEP_SIDE_DEFAULT,
                                        sends=mix.BBC_STEM, eq=mix.BBC_STEM_EQ, gain=mix.BBC_STEM_GAIN)),
        muse=dict(staves=sorted(sources.muse_staves()), presets=muse.PRESETS, sound_uid=muse.MUSE_UID,
                  onset_advance=json.loads(muse.TIMING.read_text()) if muse.TIMING.exists() else None,
                  mix_eq=mix.MUSE_STEM_EQ, mix_gain=mix.MUSE_STEM_GAIN,
                  musescore=str(muse.MSCORE)),
        calibration_gain_db=json.loads((ROOT / "midi/calibration.json").read_text())["gain_db"],
        dynamics_db=build_midi.DYN_DB, cc1_at_ff=build_midi.CC_AT_FF, gain_cc1_db=build_midi.GAIN_CC1,
        humanisation={k: dict(timing_bias_s=v[0], timing_sd_s=v[1], legato_overlap_s=v[2], velocity_sd=v[3])
                      for k, v in build_midi.HUMAN.items()},
        tempo_anchors_bar_beat_bpm=build_midi.TEMPO_ANCHORS, seed=build_midi.SEED,
        voice_gain_pan_side=mix.VOICE, stems=mix.STEMS, exciter=mix.EXCITER,
        reverb_zones_zita=mix.ZONES, early_reflections_zita=mix.ER, reverb_return_eq=mix.REVERB_RETURN_EQ,
        automation=mix.AUTOMATION, master=mix.MASTER, target_curve_rel_1k=mix.TARGET_CURVE,
        final_mix_report=json.loads((ROOT / "renders/Jerusalem_mix_final.json").read_text()),
    )
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/settings_final.json").write_text(json.dumps(out, indent=1, default=str))
    print("wrote docs/settings_final.json")


if __name__ == "__main__":
    main()
