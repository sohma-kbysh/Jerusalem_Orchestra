"""a14_z4tracks.py -- z4kky's orchestration per bar, from the lane session's provisional
cache/lane_segments.json ('lanes': track -> [[beat_start, beat_end, ...], ...], beats from Studio One bar 1).
Read-only use of another session's intermediate file: re-run when midi/video_tracks.mid exists.
Prints, per original bar (1-19) and season, which tracks have notes; writes analysis/cache/z4_tracks.json and
fig/z4_tracks.png (track x bar activity, 76 bars)."""
import json, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
d = json.loads((ROOT / "cache" / "lane_segments.json").read_text())
tracks = [t["name"] for t in d["meta"]["tracks"]]
act = np.zeros((len(tracks), 80))
for ti, name in enumerate(tracks):
    for seg in d["lanes"].get(name, []):
        s, e = seg[0], seg[1]
        for b in range(int(s // 4), int(np.ceil(e / 4))):
            if 0 <= b < 80:
                ov = min(e, (b + 1) * 4) - max(s, b * 4)
                act[ti, b] += max(0, ov) / 4
act = np.clip(act, 0, 1)
SEAS = {4: "spring", 23: "autumn", 42: "winter", 61: "summer"}
out = {}
for ob in range(19):
    row = {}
    for b0, sname in SEAS.items():
        b = b0 - 1 + ob
        row[sname] = [tracks[i] for i in range(len(tracks)) if act[i, b] > 0.1]
    out[ob + 1] = row
    common_ = set(row["spring"]).intersection(*[set(v) for v in row.values()])
    diff = {k: sorted(set(v) - common_) for k, v in row.items() if set(v) - common_}
    print(f"orig bar {ob + 1:2d}: all seasons: {', '.join(t for t in tracks if t in common_)}")
    if diff:
        print("            only some: " + "; ".join(f"{k}: {', '.join(v)}" for k, v in diff.items()))
fig, ax = plt.subplots(figsize=(22, 8))
ax.imshow(act[:, 3:79], aspect="auto", cmap="Greys", vmin=0, vmax=1, extent=[3.5, 79.5, len(tracks) - 0.5, -0.5])
ax.set_yticks(range(len(tracks))); ax.set_yticklabels(tracks)
for b0 in SEAS:
    ax.axvline(b0 - 0.5, color="r")
    ax.text(b0, -0.8, SEAS[b0], color="r")
ax.set_xticks(range(4, 80, 2)); ax.set_xlabel("Studio One bar")
ax.set_title("z4kky: track activity per bar (provisional, from cache/lane_segments.json)")
fig.tight_layout(); fig.savefig(FIG / "z4_tracks.png", dpi=60)
(CACHE / "z4_tracks.json").write_text(json.dumps(dict(source="cache/lane_segments.json (provisional)", by_orig_bar=out), indent=1))
