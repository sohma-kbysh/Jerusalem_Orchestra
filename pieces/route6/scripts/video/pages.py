"""pages.py -- find the editor 'pages' of the z4kky video (the piano roll is
static until the playhead reaches the right edge, then jumps)."""
import subprocess, numpy as np, json, sys
V = "source/video/z4kky_Route6_orchestra_gIUvvTng91w.mp4"
W, H, FPS = 480, 270, 10
p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", V, "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo",
                      "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
frames = []
while True:
    b = p.stdout.read(W * H)
    if len(b) < W * H:
        break
    frames.append(np.frombuffer(b, np.uint8).reshape(H, W).astype(np.int16))
F = np.array(frames)
ed = F[:, 105:232, 82:476]       # editor note area (scaled /4)
top = F[:, 29:80, 82:476]        # arrangement lanes
d_ed = np.abs(np.diff(ed, axis=0)).mean(axis=(1, 2))
d_top = np.abs(np.diff(top, axis=0)).mean(axis=(1, 2))
print("frames", len(F))
for i, (a, b) in enumerate(zip(d_ed, d_top)):
    if a > 3 or b > 3:
        print(f"t={(i + 1) / FPS:6.1f}s  editor diff {a:5.1f}  lanes diff {b:5.1f}")
