"""compare_orig.py -- how close is a render to the game's audio?
Per bar: chroma correlation (8th-note frames) against the soundtrack
(Spring/Summer, both passes averaged); long-term spectrum difference in
octave bands.   python compare_orig.py render.wav BAR1_SECONDS"""
import sys, glob
import numpy as np, soundfile as sf

SR = 44100
BAR = 4 * 60 / 125.96
def mono(f):
    x, sr = sf.read(f, dtype='float32'); assert sr == SR
    return x.mean(1) if x.ndim > 1 else x
def chroma_frames(x, t0, nbars, sub=8):
    n = 8192; win = np.hanning(n)
    f = np.fft.rfftfreq(n, 1 / SR)
    ok = (f > 55) & (f < 4000)
    pc = np.round(12 * np.log2(f[ok] / 440.0)).astype(int) % 12
    out = []
    for i in range(nbars * sub):
        c = int((t0 + (i + 0.5) * BAR / sub) * SR)
        seg = x[max(0, c - n // 2): c + n // 2]
        if len(seg) < n: seg = np.pad(seg, (0, n - len(seg)))
        mag = np.abs(np.fft.rfft(seg * win))[ok] ** 2
        v = np.bincount(pc, mag, 12)
        out.append(v / (np.linalg.norm(v) + 1e-12))
    return np.array(out).reshape(nbars, sub, 12)
def ltas(x):
    n = 4096; hop = 2048
    S = np.mean([np.abs(np.fft.rfft(x[i:i + n] * np.hanning(n))) ** 2 for i in range(0, len(x) - n, hop)], 0)
    f = np.fft.rfftfreq(n, 1 / SR)
    edges = [31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
    return np.array([10 * np.log10(S[(f >= a) & (f < b)].mean() + 1e-20) for a, b in zip(edges, edges[1:])]), edges
orig = mono(glob.glob('source/original/*C6tjVKSK0yk*.wav')[0])
O = (chroma_frames(orig, 0.854, 19) + chroma_frames(orig, 0.854 + 19 * BAR, 19)) / 2
r = mono(sys.argv[1]); b1 = float(sys.argv[2])
R = (chroma_frames(r, b1, 19) + chroma_frames(r, b1 + 19 * BAR, 19)) / 2
cc = [(O[b] * R[b]).sum(-1).mean() for b in range(19)]
print('chroma corr per bar:', ' '.join(f'{c:.2f}' for c in cc), ' mean %.3f' % np.mean(cc))
lo, e = ltas(orig[int(0.854 * SR):int((0.854 + 38 * BAR) * SR)])
lr, _ = ltas(r[int(b1 * SR):int((b1 + 38 * BAR) * SR)])
lo -= lo.max(); lr -= lr.max()
print('octave bands (Hz):  ' + ' '.join(f'{a:>6d}' for a in e[:-1]))
print('render - original:  ' + ' '.join(f'{d:6.1f}' for d in lr - lo))
