"""Stitch the Domino pages into one long canvas (global X), with bar numbers per 19-bar cycle."""
import numpy as np, json
from PIL import Image, ImageDraw
P = np.load('cache/nico_pages.npy')
D = json.load(open('cache/nico_runs.json'))
offs, PER, PH = D['offs'], D['bar_px'], D['bar_phase']
XL, XR = 47, 479
W = offs[-1] + (XR - XL)
C = np.zeros((360, W, 3), np.uint8)
for k in range(len(P)):
    lo = 0 if k == 0 else 20
    hi = (XR - XL) if k == len(P) - 1 else (offs[k + 1] - offs[k]) + 20
    C[:, offs[k] + lo: offs[k] + hi] = P[k][:, XL + lo: XL + hi]
np.save('cache/nico_canvas.npy', C)
if __name__ == '__main__':
    import sys
    S = '/private/tmp/claude-501/s/128397976081/scratchpad/'
    for ci in range(6):
        for half in range(2):
            b0 = 19 * ci + half * 10 - 0.5
            x0 = int(PH + b0 * PER); x1 = int(PH + (b0 + 10) * PER)
            x0 = max(0, x0); x1 = min(W, x1)
            im = Image.fromarray(C[0:235, x0:x1]).resize(((x1 - x0) * 2, 470), Image.NEAREST)
            d = ImageDraw.Draw(im)
            for b in range(11):
                bx = (PH + (19 * ci + half * 10 + b) * PER - x0) * 2
                d.text((bx + 3, 2), str(half * 10 + b + 1), fill=(255, 0, 0))
            # pitch labels at C rows
            for r in range(0, 64, 12):
                d.text((2, (0.83 + 3.764 * r) * 2 - 5), f'C{(96 - r) // 12 - 1}', fill=(0, 0, 255))
            im.save(S + f'canvas_c{ci}_{half}.png')
