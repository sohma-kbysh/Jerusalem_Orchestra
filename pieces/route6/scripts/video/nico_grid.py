import numpy as np
from PIL import Image
F = np.load('cache/nico_frames.npy', mmap_mode='r')
FPS = 15
flips = [1.53, 9.8, 16.4, 23.07, 29.67, 36.33, 42.93, 49.53, 56.13, 62.73, 69.33, 75.93, 82.53, 89.2, 95.8,
         102.47, 109.07, 115.67, 122.27, 128.93, 135.53, 142.13, 148.73, 155.33, 161.93, 168.6, 175.2, 181.8,
         188.4, 195.0, 201.6, 208.2, 214.8, 221.47, 228.07, 229.5]
pages = []
for k in range(len(flips) - 1):
    a, b = int(flips[k] * FPS) + 3, int(flips[k + 1] * FPS) - 3
    if b <= a: continue
    seg = np.array(F[a:b])
    med = np.median(seg, axis=0).astype(np.uint8)
    pages.append(med)
    Image.fromarray(med).save(f'source/video2/nico_pages/p{k:02d}.png')
np.save('cache/nico_pages.npy', np.array(pages))
print(len(pages))
g = np.array(pages[3]).astype(float).mean(-1)
col = g[5:355].mean(0)
print(' '.join(f'{x}:{int(v)}' for x, v in enumerate(col) if v < 225))
