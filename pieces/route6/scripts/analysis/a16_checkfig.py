"""a16_checkfig.py -- figure of the per-bar chroma agreement (analysis/cache/check.json) for bars 4-79."""
import json, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
c = json.loads((CACHE / "check.json").read_text())["bars"]
b = sorted(int(k) for k in c)
fig, ax = plt.subplots(figsize=(20, 5))
for key, col, lab in (("u_vs_z4", "tab:blue", "union notes ~ z4kky audio"), ("u_vs_orig", "tab:orange", "union notes ~ original audio"),
                      ("z4_vs_orig", "tab:green", "z4kky audio ~ original audio"), ("baseline", "gray", "baseline: union ~ z4 audio of another bar")):
    ax.plot(b, [c[str(x)][key] for x in b], "-o", ms=3, color=col, label=lab)
for x0 in (4, 23, 42, 61):
    ax.axvline(x0 - 0.5, color="r", lw=1)
for x in b:
    ob = (x - 4) % 19 + 1
    if ob in (11, 12, 16, 17, 18):
        ax.axvspan(x - 0.5, x + 0.5, color="y", alpha=0.15)
ax.set_xticks(range(4, 80, 1)); ax.set_xticklabels([str(x) if (x - 4) % 19 == 0 or x % 5 == 0 else "" for x in range(4, 80)])
ax.set_xlabel("Studio One bar (seasons start at 4, 23, 42, 61; yellow = original bars 11-12, 16-18)")
ax.set_ylabel("mean chroma cosine per 1/16")
ax.legend(ncol=4, loc="lower left"); ax.grid(alpha=0.3); ax.set_ylim(0.2, 1.0)
fig.tight_layout(); fig.savefig(FIG / "check_chroma_per_bar.png", dpi=70)
print(FIG / "check_chroma_per_bar.png")
