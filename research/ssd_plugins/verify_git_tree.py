#!/usr/bin/env python3
"""Verify an extracted GitHub archive against the repo's git tree.

usage: verify_git_tree.py TREE_JSON ROOT_DIR [--prefix P]
TREE_JSON is the output of GET /repos/{o}/{r}/git/trees/{ref}?recursive=1.
Every blob in the tree must exist under ROOT_DIR with the same size and the
same git blob SHA-1 (sha1(b"blob <size>\\0" + content)).  Prints a summary,
lists missing / extra / mismatching files, and exits non-zero on any problem.
Run with python3 -I; ROOT_DIR is only read.
"""
import hashlib
import json
import os
import sys


def blob_sha(path, size):
    h = hashlib.sha1(b"blob %d\0" % size)
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    tree = json.load(open(sys.argv[1]))
    root = sys.argv[2]
    if tree.get("truncated"):
        print("WARNING: tree listing is truncated")
    blobs = {x["path"]: x for x in tree["tree"] if x["type"] == "blob"}
    missing, size_bad, sha_bad, ok = [], [], [], 0
    nbytes = 0
    for i, (p, x) in enumerate(sorted(blobs.items())):
        fp = os.path.join(root, p)
        if not os.path.isfile(fp):
            missing.append(p)
            continue
        sz = os.path.getsize(fp)
        if sz != x["size"]:
            size_bad.append((p, sz, x["size"]))
            continue
        if blob_sha(fp, sz) != x["sha"]:
            sha_bad.append(p)
            continue
        ok += 1
        nbytes += sz
        if (i + 1) % 500 == 0:
            print(f"  ... {i+1}/{len(blobs)} checked", flush=True)
    extra = []
    for d, _, fs in os.walk(root):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), root)
            if rel not in blobs:
                extra.append(rel)
    print(f"tree files={len(blobs)} ok={ok} ({nbytes/2**20:.1f} MiB) missing={len(missing)} "
          f"size_mismatch={len(size_bad)} hash_mismatch={len(sha_bad)} extra_on_disk={len(extra)}")
    for title, lst in (("MISSING", missing), ("SIZE", size_bad), ("HASH", sha_bad), ("EXTRA", extra)):
        for item in lst[:20]:
            print(f"  {title}: {item}")
    sys.exit(0 if not (missing or size_bad or sha_bad) else 1)


if __name__ == "__main__":
    main()
