#!/usr/bin/env python3
"""kstate.py -- build a Kontakt 7/8 VST3 state that contains a given .nki, without the GUI.

Observed layout of Kontakt's VST3 IComponent blob (see nitree.py):

  root item (DSIN 0x76 RepositoryRoot)              u64 size @0x00
    child DSIN 0x75 (preset-chunk wrapper)          u64 size @0xd2, frame sizes @0xfa, @0x10e
      embedded item                                 u64 size @0x13f
        child '4KIN' id 3  (the Kontakt preset: an empty multi in the template)

An .nki file is:  root item -> child '4KIN' id 3 (the instrument preset).
So the instrument's '4KIN'/3 item is transplanted into the template in place of
the empty multi and the five enclosing size fields are corrected.

Usage:  python kstate.py <template.state> <file.nki> <out.state>
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from bbc import juce_b64_decode, juce_b64_encode  # noqa: E402

from nitree import parse_item  # noqa: E402


def component_of(state: bytes) -> bytes:
    s = re.search(rb"<IComponent>([^<]*)</IComponent>", state).group(1).decode()
    return juce_b64_decode(s)


def with_component(state: bytes, comp: bytes) -> bytes:
    xml = state[8:].split(b"\x00", 1)[0]
    xml = re.sub(rb"<IComponent>[^<]*</IComponent>",
                 b"<IComponent>" + juce_b64_encode(comp).encode() + b"</IComponent>", xml)
    return b"VC2!" + struct.pack("<I", len(xml)) + xml + b"\x00"


def kontakt_item(nki: bytes) -> bytes:
    root = parse_item(nki, 0)
    ch = [c for c in root["children"] if c["domain"] == "4KIN" and c["item_id"] == 3]
    assert len(ch) == 1, root["children"]
    c = ch[0]
    return nki[c["off"]:c["off"] + c["size"]]


def build(template_state: bytes, nki: bytes) -> bytes:
    comp = bytearray(component_of(template_state))
    root = parse_item(bytes(comp), 0)
    wrap = root["children"][0]
    assert wrap["domain"] == "DSIN" and wrap["item_id"] == 0x75
    # embedded item inside the wrapper's frame payload: find its 4KIN/3 child header
    emb_off = 0x13f
    assert comp[emb_off + 12:emb_off + 16] == b"hsin"
    hdr = comp.find(b"4KIN\x03\x00\x00\x00", emb_off) - 4
    old_off = hdr + 12
    old_size = struct.unpack_from("<Q", comp, old_off)[0]
    new_item = kontakt_item(nki)
    delta = len(new_item) - old_size
    out = bytearray(comp[:old_off] + new_item + comp[old_off + old_size:])
    for pos in (0x00, wrap["off"], wrap["frames_off"], 0x10e, emb_off):
        v = struct.unpack_from("<Q", out, pos)[0]
        struct.pack_into("<Q", out, pos, v + delta)
    parse_item(bytes(out), 0)  # sanity: the tree still parses
    return with_component(template_state, bytes(out))


def main():
    tmpl, nki, dst = sys.argv[1:4]
    st = build(Path(tmpl).read_bytes(), Path(nki).read_bytes())
    Path(dst).write_bytes(st)
    print(f"{dst}: {len(st)} bytes")


if __name__ == "__main__":
    main()
