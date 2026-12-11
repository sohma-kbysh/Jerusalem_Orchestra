"""bbcx.py -- BBC SO Discover presets for this piece, on top of the Jerusalem
project's dtm/bbc.py (headless state loading, attack data).  Extra presets
(pizzicato, harp, celeste, tuned and untuned percussion, piccolo) are selected
by articulation *index* (some patches repeat the same short name) and cached
in ../states, so the Jerusalem repository is left untouched."""
from __future__ import annotations
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1] / "dtm"))   # the repository's shared engines
import bbc  # noqa: E402

STATES = HERE / "states"
EXTRA = {
    # preset: (patch, articulation index)
    "bbc_violin1_pizz": ("Strings_Violins_1", 2),
    "bbc_violin2_pizz": ("Strings_Violins_2", 2),
    "bbc_viola_pizz": ("Strings_Violas", 2),
    "bbc_cello_pizz": ("Strings_Celli", 2),
    "bbc_bass_pizz": ("Strings_Basses", 2),
    "bbc_violin1_trem": ("Strings_Violins_1", 3),
    "bbc_harp": ("Percussion_Harp_and_Celeste", 0),
    "bbc_celeste": ("Percussion_Harp_and_Celeste", 1),
    "bbc_timpani": ("Percussion_Percussion", 0),
    "bbc_perc": ("Percussion_Percussion", 1),
    "bbc_tubular": ("Percussion_Tuned_Percussion", 0),
    "bbc_marimba": ("Percussion_Tuned_Percussion", 1),
    "bbc_xylo": ("Percussion_Tuned_Percussion", 2),
    "bbc_glock": ("Percussion_Tuned_Percussion", 3),
    "bbc_piccolo": ("Woodwinds_Piccolo", 0),
    "bbc_piccolo_stacc": ("Woodwinds_Piccolo", 1),
    "bbc_piano": ("Piano", 0),
}


def select_index(xml: str, idx: int) -> str:
    parts = re.split(r"(<ARTIC>)", xml)
    out = [parts[0]]
    for j, k in enumerate(range(1, len(parts), 2)):
        body = re.sub(r'(<SETTING id="a_active" value=")[^"]*(")',
                      rf'\g<1>{2 if j == idx else 0}\g<2>', parts[k + 1], count=1)
        out += [parts[k], body]
    return "".join(out)


_tmpl = None


def state_path(preset: str) -> Path:
    if preset in bbc.PRESETS:
        return bbc.STATE_DIR / f"{preset}.state"
    p = STATES / f"{preset}.state"
    if not p.exists():
        global _tmpl
        if _tmpl is None:
            _tmpl = bbc._component_template()
        patch, idx = EXTRA[preset]
        STATES.mkdir(parents=True, exist_ok=True)
        p.write_bytes(bbc.build_state(select_index(bbc.patch_xml(patch), idx), _tmpl))
    return p


bbc.state_path = state_path  # render_midi looks it up at call time
render_midi = bbc.render_midi
