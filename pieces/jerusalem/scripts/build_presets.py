#!/usr/bin/env python3
"""
build_presets.py -- derive the custom SFZ "presets" used for this production
from the Virtual Playing Orchestra 3 (VPO3) Performance patches.

Why: the stock VPO3 Performance (-PERF) patches
  * delay the sustain layer by up to 0.05-0.20 s at high CC1 (delay_cc1),
    which makes loud passages drag behind the beat,
  * tie velocity to both loudness (amp_veltrack=60) and attack time,
  * use 2-s releases that smear the hymn's harmony changes.

Here velocity is turned into a pure *articulation* control and CC1 into the
*dynamics* control, so the MIDI generator can drive them independently:

  sustain groups  : attack = A - A*vel/63.5 (vel 0 -> A, vel >= 64 -> 0 s)
                    release = family value, delay_cc1 = 0, amp_veltrack = 25
  short/stacc grp : unchanged except amp_veltrack/delay_random
  CC1             : gain_cc1 (dB at CC127) left as in VPO3, so the generator
                    knows each family's dB-per-CC slope (see FAMILY table).

The generated files live next to the VPO3 folders (same relative depth), so
VPO's relative sample paths ("..\\libs\\...") still resolve.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from _paths import REPO  # noqa: E402  (also puts dtm/ on sys.path)
VPO = REPO / "libraries" / "VPO3" / "Virtual-Playing-Orchestra3"
OUT = VPO / "Custom-Jerusalem"

# preset name -> (source sfz, family)
PRESETS = {
    "flute_solo":        ("Woodwinds/flute-SOLO-PERF.sfz", "wood"),
    "flute_solo_stacc":  ("Woodwinds/flute-SOLO-PERF-staccato.sfz", "wood"),
    "oboe_solo":         ("Woodwinds/oboe-SOLO-PERF.sfz", "wood"),
    "oboe_solo_stacc":   ("Woodwinds/oboe-SOLO-PERF-staccato.sfz", "wood"),
    "clarinet_solo":     ("Woodwinds/clarinet-SOLO-PERF.sfz", "wood"),
    "clarinet_solo_stacc": ("Woodwinds/clarinet-SOLO-PERF-staccato.sfz", "wood"),
    "bassoon_solo":      ("Woodwinds/bassoon-SOLO-PERF.sfz", "wood"),
    "bassoon_solo_stacc": ("Woodwinds/bassoon-SOLO-PERF-staccato.sfz", "wood"),
    "horn_solo":         ("Brass/french-horn-SOLO-PERF.sfz", "brass"),
    "horn_solo_stacc":   ("Brass/french-horn-SOLO-PERF-staccato.sfz", "brass"),
    "trumpet_solo":      ("Brass/trumpet-SOLO-PERF.sfz", "brass"),
    "trumpet_solo_stacc": ("Brass/trumpet-SOLO-PERF-staccato.sfz", "brass"),
    "trombone_solo":     ("Brass/trombone-SOLO-PERF.sfz", "brass"),
    "trombone_solo_stacc": ("Brass/trombone-SOLO-PERF-staccato.sfz", "brass"),
    "basstrombone_solo": ("Brass/bass-trombone-SOLO-PERF.sfz", "brass"),
    "basstrombone_solo_stacc": ("Brass/bass-trombone-SOLO-PERF-staccato.sfz", "brass"),
    "violin1_sec":       ("Strings/1st-violin-SEC-PERF.sfz", "strings"),
    "violin1_sec_stacc": ("Strings/1st-violin-SEC-PERF-staccato.sfz", "strings"),
    "violin2_sec":       ("Strings/2nd-violin-SEC-PERF.sfz", "strings"),
    "violin2_sec_stacc": ("Strings/2nd-violin-SEC-PERF-staccato.sfz", "strings"),
    "viola_sec":         ("Strings/viola-SEC-PERF.sfz", "strings"),
    "viola_sec_stacc":   ("Strings/viola-SEC-PERF-staccato.sfz", "strings"),
    "cello_sec":         ("Strings/cello-SEC-PERF.sfz", "strings"),
    "cello_sec_stacc":   ("Strings/cello-SEC-PERF-staccato.sfz", "strings"),
    "bass_sec":          ("Strings/bass-SEC-PERF.sfz", "strings_bass"),
    "bass_sec_stacc":    ("Strings/bass-SEC-PERF-staccato.sfz", "strings_bass"),
    "choir_mixed":       ("Vocals/choir-MIXED-PERF.sfz", "choir"),
    "timpani":           ("Percussion/timpani-hit-n-roll.sfz", "timp"),
}

# family -> sustain-group overrides
# family -> overrides.  NOTE: in sfizz an SFZ release time is the time for the
# exponential decay to reach e^-9 (= -78 dB), i.e. a 0.55 s release falls
# 142 dB/s (-20 dB after 0.14 s).  v1 used 0.38-0.80 s and phrase ends were
# audibly chopped off (measured -16..-20 dB 0.1 s after note-off, -68..-80 dB
# after 0.4 s), so v2 uses natural decay times (-20 dB after ~0.25-0.45 s).
FAMILY = {
    #               sustain attack/release, release of short (staccato/accent) layers
    "strings":      dict(attack=0.28, release=1.6, short_release=1.0, pitch_random=7, veltrack=25),
    "strings_bass": dict(attack=0.30, release=2.0, short_release=1.2, pitch_random=6, veltrack=25),
    "wood":         dict(attack=0.20, release=0.9, short_release=0.7, pitch_random=None, veltrack=25),
    "brass":        dict(attack=0.22, release=1.0, short_release=0.8, pitch_random=None, veltrack=25),
    "choir":        dict(attack=0.40, release=1.3, short_release=1.0, pitch_random=8, veltrack=25),
    # timpani: VPO3 settings, except that the roll layer (release 0.6 s) gets the
    # same 3 s ring-out as the single strokes so a roll does not stop dead
    "timp":         dict(timp_release=3.0),
}


def is_short_group(header: str) -> bool:
    """staccato / accent layers decay (ampeg_sustain=0) or crossfade in by velocity"""
    return bool(re.search(r"ampeg_sustain\s*=\s*0\b", header) or
                re.search(r"xfin_lovel\s*=\s*63\b", header))


def patch_text(text: str, family: str, stacc_file: bool) -> tuple[str, list[str]]:
    cfg = FAMILY[family]
    if "timp_release" in cfg:
        out = re.sub(r"(<group>[^<]*?)(?=<region>)",
                     lambda m: m.group(1).rstrip() + f"\n// Custom-Jerusalem: ring-out\nampeg_release={cfg['timp_release']}\n\n",
                     text)
        return out, [f"all groups: ampeg_release={cfg['timp_release']}"]
    log = []
    parts = re.split(r"(<group>)", text)
    out = [parts[0]]
    for i in range(1, len(parts), 2):
        body = parts[i + 1]
        # header = text up to the first <region>
        idx = body.find("<region>")
        header, rest = (body, "") if idx < 0 else (body[:idx], body[idx:])
        add = ["", "// ---- Custom-Jerusalem overrides (build_presets.py) ----",
               "delay_cc1=0", "delay_random=0.004",
               f"amp_veltrack={cfg['veltrack']}"]
        if not stacc_file and not is_short_group(header):
            a = cfg["attack"]
            add += [f"ampeg_attack={a}", f"ampeg_vel2attack={-a * 2.0:.3f}",
                    f"ampeg_release={cfg['release']}", "ampeg_vel2release=0"]
            if cfg["pitch_random"] is not None:
                add.append(f"pitch_random={cfg['pitch_random']}")
            log.append(f"sustain group {i // 2 + 1}: attack {a}s->0 by vel 64, release {cfg['release']}s")
        else:
            add.append(f"ampeg_release={cfg['short_release']}")
            # VPO3 staccato layers decay to -78 dB within 0.3-0.6 s even while
            # held (ampeg_sustain=0); give wind/brass ones at least 0.9 s
            if family in ("wood", "brass"):
                m = re.search(r"ampeg_decay\s*=\s*([\d.]+)", header)
                if m is None or float(m.group(1)) < 0.9:
                    add.append("ampeg_decay=0.9")
            if cfg["pitch_random"] is not None:
                add.append(f"pitch_random={cfg['pitch_random']}")
            log.append(f"short group {i // 2 + 1}: release {cfg['short_release']}s")
        out.append("<group>")
        out.append(header.rstrip() + "\n" + "\n".join(add) + "\n\n" + rest)
    return "".join(out), log


def gain_cc1_of(text: str) -> float | None:
    vals = [float(v) for v in re.findall(r"gain_cc1\s*=\s*([\d.]+)", re.sub(r"//[^\n]*", "", text))]
    return max(vals) if vals else None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name, (src, fam) in PRESETS.items():
        sp = VPO / src
        text = sp.read_text(encoding="utf-8", errors="ignore")
        new, log = patch_text(text, fam, stacc_file=name.endswith("_stacc"))
        header = (f"// Custom-Jerusalem preset '{name}'\n// source: VPO3 {src}\n"
                  f"// family: {fam}  overrides: {FAMILY[fam]}\n")
        (OUT / f"{name}.sfz").write_text(header + new, encoding="utf-8")
        manifest[name] = dict(source=src, family=fam, overrides=FAMILY[fam],
                              gain_cc1_db=gain_cc1_of(text), log=log)
    (OUT / "presets_manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"wrote {len(manifest)} presets to {OUT}")
    for k, v in manifest.items():
        print(f"  {k:26s} gain_cc1={v['gain_cc1_db']}  groups={len(v['log'])}")


if __name__ == "__main__":
    main()
