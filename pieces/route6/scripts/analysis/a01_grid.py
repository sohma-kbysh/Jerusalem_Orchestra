"""a01_grid.py -- tempo, beat grid, loop points and bar-1 positions.

Originals (game rips): loop period from waveform cross-correlation, beat phase from the onset
envelope, bar numbers from the piano MIDI chroma.
z4kky: tempo and offset from onset envelope + chroma of the video note union.
Writes analysis/cache/grid.json.
"""
import json
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
import librosa
import scipy.signal as ss

CACHE.mkdir(parents=True, exist_ok=True)
out = {}

# ---------- originals ----------
SR = 44100
X = {k: load(ORIG[k], sr=SR)[0] for k in ORIG}


def loop_lag(y, a0=5.0, a1=25.0, l0=36.10, l1=36.30):
    a = y[int(a0 * SR):int(a1 * SR)]
    lo, hi = int((a0 + l0) * SR), int((a1 + l1) * SR)
    b = y[lo:hi]
    c = ss.correlate(b, a, mode="valid", method="fft")
    n = np.sqrt(ss.correlate(b ** 2, np.ones_like(a), mode="valid", method="fft")) * np.linalg.norm(a)
    r = c / n
    i = int(np.argmax(r))
    # parabolic refinement
    if 0 < i < len(r) - 1:
        d = 0.5 * (r[i - 1] - r[i + 1]) / (r[i - 1] - 2 * r[i] + r[i + 1])
    else:
        d = 0
    return (lo + i + d) / SR - a0, float(r[i])


def file_offset(ref, y, a0=5.0, a1=25.0, pad=1.0):
    a = ref[int(a0 * SR):int(a1 * SR)]
    b = y[int((a0 - pad) * SR):int((a1 + pad) * SR)]
    c = ss.correlate(b, a, mode="valid", method="fft")
    n = np.sqrt(ss.correlate(b ** 2, np.ones_like(a), mode="valid", method="fft")) * np.linalg.norm(a)
    r = c / n
    i = int(np.argmax(r))
    return i / SR - pad, float(r[i])


lags = {k: loop_lag(X[k]) for k in X}
L = float(np.mean([lags[k][0] for k in X]))
BEAT = L / 76
print("loop lags", lags, "-> beat %.6f s, BPM %.4f" % (BEAT, 60 / BEAT))
# DS sequencer: 64*2728/33513982 s per update, tempo/240 ticks per update, 48 ticks per quarter
upd = 64 * 2728 / 33513982
ds_bpm = 126 / 240 / upd / 48 * 60
print("DS nominal tempo 126 -> effective %.4f BPM" % ds_bpm)

pn = piano_notes()
P = notes_chroma(pn, -2, 76, res=0.25)
Pn = norm_cols(P)
for k in ["SS", "AW", "SS2"]:
    y = librosa.resample(X[k], orig_sr=SR, target_sr=22050)
    sr, hop = 22050, 64
    oenv = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    tt = librosa.times_like(oenv, sr=sr, hop_length=hop)
    phs = np.arange(0, BEAT, 0.001)
    sc = [np.interp(np.arange(ph, tt[-1] - 1, BEAT), tt, oenv).sum() for ph in phs]
    ph = float(phs[int(np.argmax(sc))])
    # chroma sampled at sixteenths; bar 1 = the pass-2 downbeat that best matches the piano MIDI, minus L
    Cq = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=256)
    tc = librosa.times_like(Cq, sr=sr, hop_length=256)
    grid = ph + np.arange(int((tt[-1] - ph) / BEAT * 4)) * BEAT / 4
    A = norm_cols(np.stack([np.interp(grid + BEAT / 8, tc, Cq[i]) for i in range(12)]))
    best = max((np.mean(np.sum(Pn * A[:, j:j + P.shape[1]], 0)), j) for j in range(A.shape[1] - P.shape[1]))
    t_bar1_pass2 = grid[best[1]] + 2 * BEAT
    t_bar1 = t_bar1_pass2 - L
    # onset deviation from grid: local peak positions near each beat in pass 1+2
    devs = []
    for b in range(-1, 2 * 76):
        t = t_bar1 + b * BEAT
        m = (tt > t - 0.06) & (tt < t + 0.06)
        if m.sum():
            devs.append(tt[m][np.argmax(oenv[m])] - t)
    first = float(np.nonzero(np.abs(X[k]) > 1e-3)[0][0] / SR)
    out[k] = dict(beat_s=BEAT, bpm=60 / BEAT, loop_s=L, t_bar1=float(t_bar1), t_bar1_pass2=float(t_bar1_pass2),
                  t_bar1_pass3=float(t_bar1 + 2 * L), piano_match=float(best[0]), first_sound=first,
                  onset_dev_median_ms=float(np.median(devs) * 1000), onset_dev_iqr_ms=float(np.subtract(*np.percentile(devs, [75, 25])) * 1000))
    print(k, json.dumps(out[k], indent=None))

for k in ["AW", "SS2"]:
    off, r = file_offset(X["SS"], X[k])
    out[f"offset_SS_to_{k}"] = dict(seconds=off, corr=r)
    print("SS ->", k, "offset %.4f s corr %.4f" % (off, r))

# ---------- z4kky ----------
y, sr = load(Z4, sr=22050)
hop = 64
oenv = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
tt = librosa.times_like(oenv, sr=sr, hop_length=hop)
un = union_notes(90)
# tempo search around 126 + phase (onset comb)
res = []
for bpm in np.arange(125.5, 126.5, 0.01):
    bb = 60 / bpm
    for ph in np.arange(0, bb, 0.002):
        g = np.arange(ph, 148, bb)
        res.append((np.interp(g, tt, oenv).sum(), bpm, ph))
res.sort(reverse=True)
print("z4kky onset-comb best (score,bpm,phase):", res[:3])
bpm_z = 126.0
bz = 60 / bpm_z
# offset from note union: onset template vs onset envelope
onsets = np.zeros(int(320 * 4))
for n in un:
    i = int(round(n["s"] * 4))
    if 0 <= i < len(onsets):
        onsets[i] += 1
cands = []
for t0 in np.arange(-6.0, 0.0, 0.002):  # t(beat 0) in audio seconds
    g = t0 + np.arange(len(onsets)) / 4 * bz
    v = np.interp(g, tt, oenv, left=0, right=0)
    cands.append((float(np.dot(v, onsets)), float(t0)))
cands.sort(reverse=True)
t0 = cands[0][1]
print("z4kky onset template best t(beat0):", cands[:5])
# chroma cross-check at that offset (and +- 1 beat)
Cq = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=256)
tc = librosa.times_like(Cq, sr=sr, hop_length=256)
U = norm_cols(notes_chroma(un, 12, 316, res=0.25))
for dt in [-bz, -bz / 2, -bz / 4, 0, bz / 4, bz / 2, bz]:
    g = t0 + dt + 12 * bz + np.arange(U.shape[1]) / 4 * bz + bz / 8
    A = norm_cols(np.stack([np.interp(g, tc, Cq[i]) for i in range(12)]))
    print("  chroma corr at t0%+.3f: %.3f" % (dt, np.mean(np.sum(U * A, 0))))
out["z4kky"] = dict(bpm=bpm_z, beat_s=bz, t_beat0=t0)
out["z4kky"]["note"] = "audio_time = t_beat0 + beat * 60/126; beat 0 = Studio One bar 1"
out["z4kky"]["onset_comb_best"] = dict(bpm=res[0][1], phase=res[0][2])
for b in (3, 4, 23, 42, 61, 80):
    out["z4kky"][f"t_bar{b}"] = t0 + (b - 1) * 4 * bz
print(json.dumps(out["z4kky"], indent=1))
(CACHE / "grid.json").write_text(json.dumps(out, indent=1))
