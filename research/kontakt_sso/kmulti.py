"""kmulti.py -- read / replace the Kontakt multi ("Bank") chunk inside a Kontakt
VST3 IComponent blob or a .nkm file (same layout).

  root(0x76) -> wrapper DSIN 0x75 -> embedded item -> '4KIN'/3 -> DSIN 0x74 item
  0x74 item: +0x00 u64 size, +0x28 u64 frames size, +0x3c u64 frame-0x74 length,
             +0x6c payload = u8 flag | u32 raw | u32 packed | FastLZ data
  raw (decompressed) = item(frames 0x1) -> DSIN 0x6d item, whose payload (at
  +0xb4: u64 length, then classic chunks) is: Bank 0x03 | [0x0f02] | 0x4b | ...
"""
from __future__ import annotations

import struct

from fastlz import pack_payload, unpack_payload
from nitree import parse_item


def _u64(b, o):
    return struct.unpack_from("<Q", b, o)[0]


def locate(comp: bytes) -> dict:
    root = parse_item(comp, 0)
    wrap = root["children"][0]
    assert wrap["item_id"] == 0x75
    emb = 0x13F
    assert comp[emb + 12:emb + 16] == b"hsin"
    k3 = parse_item(comp, emb)["children"][0]
    assert (k3["domain"], k3["item_id"]) == ("4KIN", 3)
    i74 = [c for c in k3["children"] if c["domain"] == "DSIN" and c["item_id"] == 0x74][0]
    o = i74["off"]
    pay = o + 0x6C
    flag, raw = unpack_payload(comp[pay:])
    packed = struct.unpack_from("<I", comp, pay + 5)[0]
    return dict(root=0, wrap=wrap["off"], wrap_frames=wrap["frames_off"], wrap_f75=wrap["frames_off"] + 0x14,
                emb=emb, k3=k3["off"], i74=o, pay=pay, pay_len=9 + packed, flag=flag, raw=raw)


def get_raw(comp: bytes) -> bytes:
    return locate(comp)["raw"]


def set_raw(comp: bytes, raw: bytes) -> bytes:
    L = locate(comp)
    new = pack_payload(raw, L["flag"])
    delta = len(new) - L["pay_len"]
    out = bytearray(comp[:L["pay"]] + new + comp[L["pay"] + L["pay_len"]:])
    for pos in (L["root"], L["wrap"], L["wrap_frames"], L["wrap_f75"], L["emb"], L["k3"],
                L["i74"], L["i74"] + 0x28, L["i74"] + 0x3C):
        struct.pack_into("<Q", out, pos, _u64(out, pos) + delta)
    assert get_raw(bytes(out)) == raw
    return bytes(out)


# ---- classic chunk helpers on the decompressed multi -----------------------
BODY = 0xBC          # first classic chunk inside raw (after 0x6d item header + u64 length)
LEN6D = 0xB4         # u64 length of the 0x6d payload


def top_chunks(raw: bytes) -> list[tuple[int, int, int]]:
    """[(offset, id, total_len_incl_header)] of the top-level classic chunks"""
    out, p = [], BODY
    end = len(raw)
    while p + 6 <= end:
        cid, n = struct.unpack_from("<HI", raw, p)
        if cid == 0 or p + 6 + n > end:
            break
        out.append((p, cid, 6 + n))
        p += 6 + n
    return out


def splice(raw: bytes, at: int, remove: int, insert: bytes) -> bytes:
    """replace raw[at:at+remove] by insert and fix the enclosing item sizes"""
    delta = len(insert) - remove
    out = bytearray(raw[:at] + insert + raw[at + remove:])
    # enclosing: outer item size @0, its frames? (frames hold only DSIN 1), 0x6d item @0x54,
    # 0x6d frames size @0x54+0x28, u64 length @0xb4
    root = parse_item(raw, 0)
    i6d = root["children"][0]
    for pos in (0, i6d["off"], i6d["frames_off"], LEN6D):
        struct.pack_into("<Q", out, pos, _u64(out, pos) + delta)
    return bytes(out)
