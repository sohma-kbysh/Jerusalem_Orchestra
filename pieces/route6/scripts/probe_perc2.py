import sys, mido, numpy as np, soundfile as sf
sys.path.insert(0, __file__.rsplit('/',1)[0])
import bbcx
from pathlib import Path
keys = [int(k) for k in sys.argv[2].split(',')]
G = 4.0
m = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); m.tracks.append(tr)
tr.append(mido.MetaMessage("set_tempo", tempo=500000)); now = 0
for vel in (60, 120):
  for i, k in enumerate(keys):
    j = i + (len(keys) if vel == 120 else 0)
    t = int((0.5 + G * j) * 960)
    tr.append(mido.Message("note_on", note=k, velocity=vel, time=t - now))
    tr.append(mido.Message("note_off", note=k, velocity=0, time=240)); now = t + 240
p = Path("cache/probe2.mid"); m.save(p)
y = bbcx.render_midi(sys.argv[1], p, 0.5 + G * 2 * len(keys) + 1)
sf.write(f"cache/probe_{sys.argv[1]}.wav", y, 44100)
y = y.mean(axis=1); SR = 44100
bands = [(20, 120), (120, 400), (400, 1500), (1500, 5000), (5000, 16000)]
for j in range(2 * len(keys)):
    k = keys[j % len(keys)]
    a = int((0.5 + G * j) * SR); seg = y[a:a + int(G * SR)]
    env = 20*np.log10(np.sqrt(np.convolve(seg ** 2, np.ones(441) / 441, 'same'))+1e-9); pkt = np.argmax(env); e0 = env[pkt]
    d20 = np.argmax((env < e0 - 20) & (np.arange(len(env)) > pkt)) / SR
    d40 = np.argmax((env < e0 - 40) & (np.arange(len(env)) > pkt)) / SR
    S = np.abs(np.fft.rfft(seg[:SR] * np.hanning(SR))) ** 2; f = np.fft.rfftfreq(SR, 1 / SR)
    be = [10*np.log10(S[(f >= lo) & (f < hi)].sum() / S.sum() + 1e-12) for lo, hi in bands]
    print(f"{k:3d} v{60 if j < len(keys) else 120:3d} peak {e0:6.1f}dB attack {pkt/SR*1000:4.0f}ms d20 {d20:.2f}s d40 {d40:.2f}s bands " + " ".join(f"{b:5.1f}" for b in be))
