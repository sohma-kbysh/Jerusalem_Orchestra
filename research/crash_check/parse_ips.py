#!/usr/bin/env python3
"""Summarise macOS .ips crash reports (read-only).

usage: parse_ips.py FILE.ips [--frames N]
Prints: time, proc, parent, exception, faulting thread, top-N frames of the
faulting thread with image names, and the list of non-system images loaded
(plug-ins, dawdreamer, etc.).
"""
import json
import sys


def load(path):
    raw = open(path, errors="replace").read()
    first, _, rest = raw.partition("\n")
    hdr = json.loads(first)
    dec = json.JSONDecoder()
    body, _ = dec.raw_decode(rest.lstrip())
    return hdr, body


def main():
    path = sys.argv[1]
    nfr = 12
    if "--frames" in sys.argv:
        nfr = int(sys.argv[sys.argv.index("--frames") + 1])
    hdr, d = load(path)
    print("FILE", path.split("/")[-1])
    print(" time     ", hdr.get("timestamp"), "| launch", d.get("procLaunch"), "| capture", d.get("captureTime"))
    print(" proc     ", d.get("procName"), d.get("pid"), "| parent", d.get("parentProc"), d.get("parentPid"))
    print(" path     ", d.get("procPath"))
    print(" exc      ", d.get("exception", {}).get("type"), d.get("exception", {}).get("signal"), d.get("exception", {}).get("subtype", ""))
    print(" asi      ", json.dumps(d.get("asi")))
    if d.get("lastExceptionBacktrace"):
        print(" lastExceptionBacktrace present")
    images = d.get("usedImages", [])

    def img(idx):
        if idx is None or idx >= len(images):
            return "?"
        i = images[idx]
        return i.get("name") or i.get("path", "?").split("/")[-1]

    ft = d.get("faultingThread")
    threads = d.get("threads", [])
    print(" faultingThread", ft, "of", len(threads))
    for ti, t in enumerate(threads):
        if ti != ft:
            continue
        print("  thread name:", t.get("name"), "queue:", t.get("queue"))
        for fi, f in enumerate(t.get("frames", [])[:nfr]):
            print("   %2d %-40s %s +%s" % (fi, img(f.get("imageIndex")), f.get("symbol", ""), f.get("symbolLocation", "")))
    # non-system images
    nonsys = []
    for i in images:
        p = i.get("path", "")
        if p.startswith(("/System/", "/usr/lib/", "/usr/libexec/")) or p == "":
            continue
        if "/python3" in p or "cpython-313" in p or "/lib" in p.split("/")[-1][:4] and p.endswith(".dylib") and "/Users/" in p:
            continue
        nonsys.append(p)
    print(" non-system images:", len(nonsys))
    for p in nonsys:
        print("   ", p)


if __name__ == "__main__":
    main()
