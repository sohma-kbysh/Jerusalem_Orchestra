#!/usr/bin/env python3
"""nitree.py -- print the item tree of an NI container ("hsin" / "DSIN" / "4KIN").

Works on .nki / .nkm files and on the IComponent blob of a Kontakt VST3 state.
Layout (observed; matches the community reverse-engineering of NISound files):

  Item   = u64 size | u32 1 | 'hsin' | u32 1 | u32 0 | uuid[16] | Frames | Children
  Frames = u64 size | frame...            frame = 'DSIN' | u32 item_id | u32 ver | payload
                                          (frames nest: payload starts with the next frame)
  Children = u32 version | u32 count | (u32 0 | domain[4] | u32 item_id | Item)*

Usage: python nitree.py file [file...]
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def u64(b, o):
    return struct.unpack_from("<Q", b, o)[0]


def parse_item(b: bytes, o: int, depth=0, out=None, path="root"):
    """returns dict(item) ; o points at the item's u64 size"""
    size = u64(b, o)
    assert b[o + 12:o + 16] == b"hsin", (hex(o), b[o:o + 20])
    uuid = b[o + 24:o + 40].hex()
    fo = o + 40
    fsize = u64(b, fo)
    frames = []
    # frame stack: DSIN id ver ... nested; each level is 'DSIN' u32 id u32 ver u32 ?
    p = fo + 8
    end_frames = fo + fsize
    while p + 12 <= end_frames and b[p:p + 4] == b"DSIN":
        fid, fver = u32(b, p + 4), u32(b, p + 8)
        frames.append((p, fid, fver))
        p += 12
        # after the 12-byte frame header comes a u32 length of the inner frame (or payload)
        if p + 4 <= end_frames and b[p + 4:p + 8] == b"DSIN":
            p += 4
            continue
        if p + 8 <= end_frames and b[p + 8:p + 12] == b"DSIN":
            p += 8
            continue
        break
    co = end_frames
    cver, ccount = u32(b, co), u32(b, co + 4)
    node = dict(off=o, size=size, uuid=uuid, frames=[(fid, fver) for _, fid, fver in frames],
                frames_off=fo, frames_size=fsize, children=[], child_off=co)
    if out is not None:
        out.append(f"{'  ' * depth}@{o:#08x} size={size:<8} frames={[f'{i:#x}' for _, i, _ in frames]}"
                   f" children={ccount}")
    q = co + 8
    for k in range(ccount):
        dom = b[q + 4:q + 8].decode("latin1")
        iid = u32(b, q + 8)
        if out is not None:
            out.append(f"{'  ' * (depth + 1)}child {k}: domain={dom} id={iid:#x} @{q:#x}")
        child = parse_item(b, q + 12, depth + 2, out, f"{path}/{k}")
        child.update(domain=dom, item_id=iid, hdr_off=q)
        node["children"].append(child)
        q = q + 12 + child["size"]
    return node


def load(path: str) -> bytes:
    b = Path(path).read_bytes()
    if b[:4] == b"VC2!":  # JUCE VST3 state
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
        from bbc import juce_b64_decode
        s = re.search(rb"<IComponent>([^<]*)</IComponent>", b).group(1).decode()
        b = juce_b64_decode(s)
    return b


def main():
    for f in sys.argv[1:]:
        b = load(f)
        out = []
        root = parse_item(b, 0, 0, out)
        print(f"== {f}  ({len(b)} bytes, root size {root['size']})")
        print("\n".join(out))


if __name__ == "__main__":
    main()
