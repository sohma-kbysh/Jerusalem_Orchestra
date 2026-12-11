import subprocess, numpy as np, sys
V = "source/video2/1001Parsonal - ポケモンBW 6番道路の一年間BGM(フルオケ音源) [lNlQkC6Ln2E].mp4"
W, H, FPS = 480, 360, 15
p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", V, "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
fr = []
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr.append(np.frombuffer(b, np.uint8).reshape(H, W, 3))
F = np.array(fr).astype(np.int16)
np.save("cache/nico_frames.npy", F.astype(np.uint8))
roll = F[:, :, 50:]
d = np.abs(np.diff(roll, axis=0)).mean(axis=(1, 2, 3))
print(len(F), "frames")
ch = [i + 1 for i, v in enumerate(d) if v > 4]
print("big changes at s:", [round(i / FPS, 2) for i in ch])
print("median frame diff", np.median(d))
# playhead: dark vertical line column per frame
xs = []
for i in range(0, len(F), 15):
    g = F[i, 5:355, 50:].mean(-1)
    col = (g < 90).mean(0)
    xs.append((round(i / FPS, 1), int(np.argmax(col)) + 50, round(float(col.max()), 2)))
print(xs[:60])
