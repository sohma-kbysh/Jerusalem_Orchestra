import sys, mido, numpy as np
sys.path.insert(0, __file__.rsplit('/',1)[0])
import bbcx
from pathlib import Path
SR=44100; G=1.2
for preset in sys.argv[1:]:
    keys=list(range(24,109))
    m = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); m.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000)); now=0
    for i,k in enumerate(keys):
        t=int((0.3+G*i)*960)
        tr.append(mido.Message("note_on", note=k, velocity=100, time=t-now))
        tr.append(mido.Message("note_off", note=k, velocity=0, time=300)); now=t+300
    p = Path("cache/pr.mid"); m.save(p)
    y = bbcx.render_midi(preset, p, 0.3+G*len(keys)+1).mean(axis=1)
    out=[]
    for i,k in enumerate(keys):
        seg=y[int((0.3+G*i)*SR):int((0.3+G*i+0.8)*SR)]
        if np.sqrt(np.mean(seg**2))<1e-4: continue
        s2=seg[int(0.05*SR):]
        S=np.abs(np.fft.rfft(s2*np.hanning(len(s2)),8*len(s2))); f=np.fft.rfftfreq(8*len(s2),1/SR); S[f<25]=0
        pk=f[np.argmax(S)]; out.append(f"{k}:{69+12*np.log2(pk/440):.0f}")
    print(preset, " ".join(out))
