#!/usr/bin/env python3
"""build_multi.py -- build a Kontakt VST3 state with one instrument in slot 1,
from Kontakt's own empty state + an UNENCRYPTED .nki (e.g. Kontakt 8 factory
Piano Uno).  Encrypted library instruments (Spitfire SSO, Factory Selection)
cannot be built this way: their Program chunk is encrypted inside the .nki.

Layout used (decompressed multi, see kmulti.py):
  top-level chunks: Bank 0x03 | 0x0f02 (state-only; .nkm files lack it) | 0x4b filename table | trailer
  Bank children:    0x47 | 5 x 0x06 | 0x3e | 0x37 program list | 0x48 | 0x49
  0x37 program list: u16 flags | u16 0 u32 0 | slot 0x29 ...
  slot 0x29:        39-byte header | u16 0 u32 len | 0x2b | 0x47 | 0x36 (u32 1 + Program body)
  .nki (decompressed): Program 0x28 | 0x47 | 0x4b filename table

Usage: python build_multi.py <empty.state> <slot_template.nkm> <instrument.nki> <out.state> [flags]
  slot_template.nkm: a Kontakt 8 multi whose first slot supplies the slot header/0x2b/0x47
"""
import struct
import sys
from pathlib import Path

from fastlz import unpack_payload
from kmulti import BODY, LEN6D, get_raw, set_raw, top_chunks
from kstate import component_of, with_component
from nitree import load, parse_item


def chunk(cid: int, data: bytes) -> bytes:
    return struct.pack("<HI", cid, len(data)) + data


def children(b: bytes, start: int, end: int):
    out, p = [], start
    while p < end:
        cid, n = struct.unpack_from("<HI", b, p)
        out.append((p, cid, 6 + n))
        p += 6 + n
    assert p == end, (p, end)
    return out


def nki_raw(path: str) -> bytes:
    b = load(path)
    k3 = parse_item(b, 0)["children"][0]
    i74 = [c for c in k3["children"] if c["item_id"] == 0x74][0]
    return unpack_payload(b[i74["off"] + 0x6C:])[1]


def bank_children_start(raw: bytes, bank_off: int) -> int:
    """the Bank's fixed header is followed by a run of child chunks up to its end"""
    n = struct.unpack_from("<I", raw, bank_off + 2)[0]
    d, end = bank_off + 6, bank_off + 6 + n
    for s in range(d, d + 4000):
        try:
            children(raw, s, end)
            first = struct.unpack_from("<H", raw, s)[0]
            if first == 0x47:
                return s
        except (AssertionError, struct.error):
            continue
    raise ValueError("bank children not found")


def build(empty_state: bytes, slot_tmpl_nkm: bytes, nki_path: str, flags: int = 1) -> bytes:
    comp = component_of(empty_state)
    raw = get_raw(comp)
    tops = top_chunks(raw)
    (b_off, b_id, b_len), (f_off, f_id, f_len), (n_off, n_id, n_len) = tops
    assert (b_id, f_id, n_id) == (0x03, 0x0F02, 0x4B)
    trailer = raw[n_off + n_len:]
    # --- slot template from a real multi
    traw = get_raw(slot_tmpl_nkm)
    tb = top_chunks(traw)[0][0]
    cs = bank_children_start(traw, tb)
    t37 = [c for c in children(traw, cs, tb + 6 + struct.unpack_from("<I", traw, tb + 2)[0]) if c[1] == 0x37][0]
    slot_off = t37[0] + 6 + 8                       # after u16 flags + empty chunk header
    sid, slen = struct.unpack_from("<HI", traw, slot_off)
    assert sid == 0x29
    sd = slot_off + 6
    slot_hdr = traw[sd:sd + 39]
    c0 = sd + 39
    inner = children(traw, c0 + 6, c0 + 6 + struct.unpack_from("<I", traw, c0 + 2)[0])
    c2b = [traw[p:p + n] for p, c, n in inner if c == 0x2B][0]
    c47 = [traw[p:p + n] for p, c, n in inner if c == 0x47][0]
    # --- the instrument
    ir = nki_raw(nki_path)
    itop = top_chunks(ir)
    prog = [ir[p:p + n] for p, c, n in itop if c == 0x28][0]
    fnt = [ir[p:p + n] for p, c, n in itop if c == 0x4B][0]
    c36 = chunk(0x36, struct.pack("<I", 1) + prog[6:])
    cont = c2b + c47 + c36
    slot = chunk(0x29, slot_hdr + struct.pack("<HI", 0, len(cont)) + cont)
    new37 = chunk(0x37, struct.pack("<H", flags) + struct.pack("<HI", 0, 0) + slot)
    # --- new bank: replace its 0x37 child
    bs = bank_children_start(raw, b_off)
    bch = children(raw, bs, b_off + b_len)
    p37 = [c for c in bch if c[1] == 0x37][0]
    bank_data = raw[b_off + 6:p37[0]] + new37 + raw[p37[0] + p37[2]:b_off + b_len]
    body = chunk(0x03, bank_data) + raw[f_off:f_off + f_len] + fnt + trailer
    new_raw = bytearray(raw[:BODY] + body)
    delta = len(new_raw) - len(raw)
    i6d = parse_item(raw, 0)["children"][0]
    for pos in (0, i6d["off"], i6d["frames_off"], LEN6D):
        struct.pack_into("<Q", new_raw, pos, struct.unpack_from("<Q", new_raw, pos)[0] + delta)
    return with_component(empty_state, set_raw(comp, bytes(new_raw)))


def main():
    empty, tmpl, nki, dst = sys.argv[1:5]
    flags = int(sys.argv[5], 0) if len(sys.argv) > 5 else 1
    st = build(Path(empty).read_bytes(), Path(tmpl).read_bytes(), nki, flags)
    Path(dst).write_bytes(st)
    print(f"{dst}: {len(st)} bytes")


if __name__ == "__main__":
    main()
