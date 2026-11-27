#!/usr/bin/env python3
"""nkm_state.py -- wrap a Kontakt multi file (.nkm) as a Kontakt VST3 state.

A Kontakt 7/8 .nkm file has exactly the layout of the IComponent blob that the
Kontakt VST3 plug-in returns from getState (root 0x76 -> 0x75 preset-chunk
wrapper -> '4KIN'/3 preset with the multi).  So the .nkm bytes become the
IComponent part of a JUCE VST3 state; the IEditController part is taken
from an empty state saved by the plug-in (out/k8_empty.state).

Usage: python nkm_state.py <template.state> <multi.nkm> <out.state>
"""
import sys
from pathlib import Path

from kstate import with_component


def main():
    tmpl, nkm, dst = sys.argv[1:4]
    st = with_component(Path(tmpl).read_bytes(), Path(nkm).read_bytes())
    Path(dst).write_bytes(st)
    print(f"{dst}: {len(st)} bytes")


if __name__ == "__main__":
    main()
