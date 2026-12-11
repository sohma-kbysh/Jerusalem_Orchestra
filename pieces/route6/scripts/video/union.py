"""union.py -- page notes (cache/video_notes.json) -> one quantised note list
in beats (beat 0 = bar 1 of the Studio One song), MIDI pitch."""
import json, sys
import numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
TOP_FSHARP_LABEL = None   # set by calibrate(): MIDI pitch of the top keyboard row


def load(top_pitch: int):
    d = json.loads((ROOT / "cache" / "video_notes.json").read_text())
    raw = []
    for n in d["notes"]:
        s = (n["bar"] - 1) * 4
        e = s + n["dur_bars"] * 4
        raw.append(dict(s=s, e=e, p=top_pitch - n["semi_from_top_fsharp"], faint=n["faint"], page=n["page"],
                        x0=n["x0"], x1=n["x1"]))
    # page overlap: a note cut at the right edge of page k continues at the left edge of k+1
    raw.sort(key=lambda n: (n["p"], n["s"]))
    merged = []
    for n in raw:
        if merged:
            m = merged[-1]
            if m["p"] == n["p"] and m["faint"] == n["faint"] and n["page"] == m["page"] + 1 and \
                    abs(n["s"] - m["e"]) < 0.15 and (m["x1"] > 1895 or n["x0"] < 242):
                m["e"] = max(m["e"], n["e"]); m["page"] = n["page"]; m["x1"] = n["x1"]
                continue
            if m["p"] == n["p"] and m["faint"] == n["faint"] and n["page"] != m["page"] and \
                    abs(n["s"] - m["s"]) < 0.1:
                m["e"] = max(m["e"], n["e"])
                continue
        merged.append(dict(n))
    # quantise: onsets and ends to 1/16 (0.25 beat), min length 1/16
    out = []
    for n in merged:
        s = round(n["s"] * 4) / 4
        e = max(s + 0.25, round(n["e"] * 4) / 4)
        out.append(dict(s=s, d=e - s, p=n["p"], faint=n["faint"], rs=n["s"] * 4 - round(n["s"] * 4)))
    # drop faint notes that only shadow a bright note (same start, ending within 1/16)
    bright = {}
    for n in out:
        if not n["faint"]:
            bright.setdefault((n["p"], n["s"]), []).append(n)
    keep = []
    for n in out:
        if n["faint"]:
            same = bright.get((n["p"], n["s"]), [])
            if any(abs((b["s"] + b["d"]) - (n["s"] + n["d"])) <= 0.25 for b in same):
                continue
        keep.append(n)
    # identical duplicates
    seen, uniq = set(), []
    for n in sorted(keep, key=lambda n: (n["s"], n["p"], -n["d"])):
        k = (n["s"], n["p"], n["d"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(n)
    return uniq


if __name__ == "__main__":
    ns = load(int(sys.argv[1]) if len(sys.argv) > 1 else 90)
    print(len(ns), "notes;", sum(n["faint"] for n in ns), "faint")
