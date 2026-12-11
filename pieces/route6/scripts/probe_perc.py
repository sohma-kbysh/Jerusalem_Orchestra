import sys, mido, numpy as np
sys.path.insert(0, __file__.rsplit('/',1)[0])
import bbcx
from pathlib import Path
keys = list(range(21, 109))
m = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); m.tracks.append(tr)
tr.append(mido.MetaMessage("set_tempo", tempo=500000))
now = 0
for i, k in enumerate(keys):
    t = int((0.5 + 1.5 * i) * 960)
    tr.append(mido.Message("note_on", note=k, velocity=100, time=t - now))
    tr.append(mido.Message("note_off", note=k, velocity=0, time=240)); now = t + 240
p = Path("cache/probe.mid"); m.save(p)
y = bbcx.render_midi(sys.argv[1], p, 0.5 + 1.5 * len(keys) + 1).mean(axis=1)
SR = 44100
for i, k in enumerate(keys):
    a = int((0.5 + 1.5 * i) * SR); seg = y[a:a + int(1.5 * SR)]
    rms = np.sqrt(np.mean(seg ** 2)) + 1e-12
    if 20 * np.log10(rms) < -60: continue
    S = np.abs(np.fft.rfft(seg[:SR // 2] * np.hanning(SR // 2))); f = np.fft.rfftfreq(SR // 2, 1 / SR)
    cen = (S * f).sum() / S.sum(); pk = f[np.argmax(S)]
    env = np.sqrt(np.convolve(seg ** 2, np.ones(441) / 441, 'same')); e0 = env.max()
    dec = np.argmax((env < e0 * 0.1) & (np.arange(len(env)) > np.argmax(env))) / SR
    print(f"{k:3d} {20*np.log10(rms):6.1f}dB cen {cen:6.0f} peak {pk:6.0f}Hz decay-20dB {dec:.2f}s")
