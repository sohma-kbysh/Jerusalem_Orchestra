#!/usr/bin/env python3
"""summarize_reports.py -- classify today's python*/mscore*/auvaltool* .ips reports (read-only).
Writes a markdown table to research/crash_check/crash_table.md and prints counts.
"""
import glob
import json
import os
import re
from collections import Counter
from pathlib import Path

D = os.path.expanduser("~/Library/Logs/DiagnosticReports")
OUT = Path(__file__).resolve().parent / "crash_table.md"
rows = []
for f in sorted(glob.glob(D + "/*-2026-11-27-*.ips")):
    name = os.path.basename(f)
    if not re.match(r"(python|mscore|auvaltool)", name):
        continue
    raw = open(f, errors="replace").read()
    hdr, _, rest = raw.partition("\n")
    d = json.JSONDecoder().raw_decode(rest.lstrip())[0]
    imgs = [i.get("path", "") for i in d.get("usedImages", [])]
    ft = d.get("faultingThread", 0)
    th = d["threads"][ft]
    fr = th["frames"]

    def im(fr_):
        i = fr_.get("imageIndex")
        u = d["usedImages"][i] if i is not None and i < len(d["usedImages"]) else {}
        return u.get("name") or u.get("path", "?").split("/")[-1]

    first_plugin = next((f_ for f_ in fr if im(f_) not in ("libsystem_kernel.dylib", "libsystem_pthread.dylib", "libsystem_c.dylib",
                                                           "libsystem_malloc.dylib", "libc++abi.dylib", "libobjc.A.dylib",
                                                           "libstdc++.6.dylib", "libdyld.dylib", "dyld", "CoreFoundation")), fr[0])
    mods = sorted({os.path.basename(p).replace(".vst3", "") for p in imgs
                   if p.endswith(("/MSP", "Kontakt 7", "Kontakt 8", "BBC Symphony Orchestra"))
                   or "BBC Symphony" in p or "libMuseSampler" in p})
    exc = d["exception"]["type"] + "/" + d["exception"]["signal"]
    ln = " ".join(sorted(set(["BBC SO"] if any("BBC Symphony" in p for p in imgs) else [])))
    rows.append(dict(file=name, launch=d["procLaunch"][11:19], crash=hdr and json.loads(hdr)["timestamp"][11:19], proc=d["procName"],
                     pid=d["pid"], parent=f'{d["parentProc"]}({d["parentPid"]})', exc=exc, thread=th.get("name") or "main",
                     module=im(first_plugin), func=first_plugin.get("symbol", "")[:70], mods=",".join(mods), bbc=bool(ln)))


def group(r):
    if "MSP" in r["mods"]:
        return "MSP (VSCO2/Iowa/Sketching VST2; ssd_plugins)"
    if r["thread"] == "ProductScan":
        return "Kontakt ProductScan abort (installed_products not writable)"
    if "Kontakt" in r["mods"]:
        return "Kontakt 8 exit-time SIGSEGV (QApplication dtor)"
    if r["proc"] == "mscore":
        return "mscore crashpad fork pre-exec"
    return "other"


for r in rows:
    r["group"] = group(r)
c = Counter(r["group"] for r in rows)
lines = ["| report | launch | crash | proc | parent | exception | module / frame | group |", "|---|---|---|---|---|---|---|---|"]
for r in rows:
    lines.append(f"| {r['file']} | {r['launch']} | {r['crash']} | {r['proc']} | {r['parent']} | {r['exc']} | {r['module']}: {r['func']} | {r['group']} |")
OUT.write_text("\n".join(lines) + "\n\n" + "\n".join(f"- {k}: {v}" for k, v in c.most_common()) + "\n")
print("\n".join(lines))
print()
for k, v in c.most_common():
    print(v, k)
print("total", len(rows), "| with BBC SO image loaded:", sum(r["bbc"] for r in rows))
