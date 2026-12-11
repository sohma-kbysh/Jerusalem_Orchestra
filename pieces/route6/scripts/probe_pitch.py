import sys, mido, numpy as np, time
sys.path.insert(0, __file__.rsplit('/',1)[0])
import bbcx
from pathlib import Path
SR=44100
for preset, note in [("bbc_glock",72),("bbc_celeste",60),("bbc_harp",60),("bbc_timpani",45),("bbc_cello_pizz",48),("bbc_xylo",72)]:
    m = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); m.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000))
    tr.append(mido.Message("note_on", note=note, velocity=100, time=240))
    tr.append(mido.Message("note_off", note=note, velocity=0, time=480))
    p = Path("cache/pp.mid"); m.save(p)
    t0=time.time(); y = bbcx.render_midi(preset, p, 2.5).mean(axis=1); dt=time.time()-t0
    seg = y[int(0.3*SR):int(1.3*SR)]
    if np.abs(seg).max() < 1e-5: print(preset, "silent"); continue
    S = np.abs(np.fft.rfft(seg*np.hanning(len(seg)), 8*len(seg))); f = np.fft.rfftfreq(8*len(seg), 1/SR)
    S[f<30]=0
    pk=f[np.argmax(S)]
    print(f"{preset:16s} note {note} expect {440*2**((note-69)/12):7.1f} Hz  strongest {pk:7.1f} Hz  = {69+12*np.log2(pk/440):.2f}  (render {dt:.1f}s)")
