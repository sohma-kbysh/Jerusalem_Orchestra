"""fastlz.py -- FastLZ (level 1 / level 2) decompressor and a level-1 'store'
compressor, as used inside Kontakt preset chunks (DSIN 0x74/0x75 payloads):

  payload = u8 flag (1) | u32 raw_size | u32 packed_size | FastLZ data
"""
from __future__ import annotations

import struct


def decompress(src: bytes, maxout: int | None = None) -> bytes:
    level = (src[0] >> 5) + 1
    out = bytearray()
    ip = 0
    ctrl = src[ip] & 31
    ip += 1
    n = len(src)
    while True:
        if ctrl >= 32:
            ln = (ctrl >> 5) - 1
            ofs = (ctrl & 31) << 8
            ref = len(out) - ofs - 1
            if ln == 7 - 1:
                if level == 1:
                    ln += src[ip]
                    ip += 1
                else:
                    while True:
                        c = src[ip]
                        ip += 1
                        ln += c
                        if c != 255:
                            break
            c = src[ip]
            ip += 1
            ref -= c
            if level == 2 and c == 255 and ofs == (31 << 8):
                ofs = (src[ip] << 8) + src[ip + 1]
                ip += 2
                ref = len(out) - ofs - 8191 - 1
            ln += 3
            if ref < 0:
                raise ValueError("bad reference")
            for _ in range(ln):
                out.append(out[ref])
                ref += 1
        else:
            ctrl += 1
            out += src[ip:ip + ctrl]
            ip += ctrl
        if ip >= n:
            break
        ctrl = src[ip]
        ip += 1
        if maxout and len(out) > maxout:
            break
    return bytes(out)


def store(raw: bytes) -> bytes:
    """valid FastLZ level-1 stream made only of literal runs (no compression)"""
    out = bytearray()
    for i in range(0, len(raw), 32):
        chunk = raw[i:i + 32]
        out.append(len(chunk) - 1)
        out += chunk
    return bytes(out)


def unpack_payload(p: bytes) -> tuple[int, bytes]:
    flag, raw, packed = p[0], *struct.unpack_from("<II", p, 1)
    data = decompress(p[9:9 + packed])
    assert len(data) == raw, (len(data), raw)
    return flag, data


def pack_payload(raw: bytes, flag: int = 1) -> bytes:
    z = store(raw)
    return bytes([flag]) + struct.pack("<II", len(raw), len(z)) + z
