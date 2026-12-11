"""a15_timbre.py -- harmonic profile, vibrato and tremolo of long melody notes in the original (SS, passes 1+2)
and in z4kky (all seasons), to characterise the lead instrument.
For each note: 8192-pt STFT (44.1 kHz), frames from onset+0.12 s to end-0.05 s; per frame the peak near k*f0
(k=1..10, +-1.5 %) -> mean level rel. to k=1; f0 track -> vibrato (cents, std) and rate (Hz);
fundamental level std (dB) -> tremolo.  Overlaps with accompaniment are possible; read as indicative.
Writes analysis/cache/timbre.json"""
import json, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
import librosa
g = json.loads((CACHE / "grid.json").read_text())
SR = 44100
# (orig bar, beat in bar 1-based, length in beats, midi) -- long melody notes from the piano MIDI
NOTES = [(4, 1, 1.5, 75, "Eb5"), (5, 1, 1.5, 77, "F5"), (5, 3, 2, 79, "G5"), (6, 1, 1.5, 82, "Bb5"),
         (7, 1, 3.5, 77, "F5"), (8, 1, 3, 78, "Gb5"), (9, 1, 4, 80, "Ab5"), (18, 1, 3, 76, "E5"), (19, 1, 2, 72, "C5")]


def analyse(y, t_on, dur, midi):
    f0 = librosa.midi_to_hz(midi)
    n_fft, hop = 8192, 512
    a, b = int((t_on + 0.12) * SR) - n_fft // 2, int((t_on + dur - 0.05) * SR) + n_fft // 2
    seg = y[max(0, a):b]
    S = np.abs(librosa.stft(seg, n_fft=n_fft, hop_length=hop, center=False))
    f = librosa.fft_frequencies(sr=SR, n_fft=n_fft)
    prof, ftrack, amp = [], [], []
    for k in range(1, 11):
        m = (f > k * f0 * 0.985) & (f < k * f0 * 1.015)
        lv = 20 * np.log10(S[m].max(0) + 1e-9)
        prof.append(float(lv.mean()))
        if k == 1:
            amp = lv
            idx = np.where(m)[0]
            for j in range(S.shape[1]):
                i = idx[np.argmax(S[idx, j])]
                if 0 < i < len(f) - 1:
                    al, be, ga = np.log(S[i - 1:i + 2, j] + 1e-12)
                    p = 0.5 * (al - ga) / (al - 2 * be + ga)
                    ftrack.append((i + p) * SR / n_fft)
    prof = np.array(prof) - prof[0]
    cents = 1200 * np.log2(np.array(ftrack) / f0) if len(ftrack) > 2 else np.array([0.0])
    # vibrato rate from the f0 track
    rate = 0.0
    if len(cents) > 8:
        c = cents - cents.mean()
        sp = np.abs(np.fft.rfft(c * np.hanning(len(c)), 256))
        fr = np.fft.rfftfreq(256, hop / SR)
        mm = (fr > 3) & (fr < 9)
        rate = float(fr[mm][np.argmax(sp[mm])])
    return dict(profile_db=[round(x, 1) for x in prof], odd_minus_even_db=round(float(np.mean(prof[[2, 4, 6]]) - np.mean(prof[[1, 3, 5]])), 1),
                vib_cents_std=round(float(np.std(cents)), 1), vib_rate_hz=round(rate, 1), mean_offset_cents=round(float(cents.mean()), 1),
                trem_db_std=round(float(np.std(amp)), 1))


res = {"orig": [], "z4": []}
for k in ("SS",):
    y, _ = load(ORIG[k], sr=SR)
    for ob, bt, ln, p, name in NOTES:
        rs = []
        for pas in (0, 1):
            t_on = g[k]["t_bar1"] + pas * g[k]["loop_s"] + ((ob - 1) * 4 + bt - 1) * g[k]["beat_s"]
            rs.append(analyse(y, t_on, ln * g[k]["beat_s"], p))
        r = rs[0]
        r["profile_db_pass2"] = rs[1]["profile_db"]
        res["orig"].append(dict(bar=ob, note=name, **r))
yz, _ = load(Z4, sr=SR)
for ob, bt, ln, p, name in NOTES:
    for b0, sn in ((4, "spring"), (23, "autumn"), (42, "winter"), (61, "summer")):
        t_on = g["z4kky"]["t_beat0"] + ((b0 + ob - 2) * 4 + bt - 1) * g["z4kky"]["beat_s"]
        res["z4"].append(dict(bar=ob, note=name, season=sn, **analyse(yz, t_on, ln * g["z4kky"]["beat_s"], p)))
print("ORIGINAL (SS pass 1): harmonic levels k=1..10 rel. fundamental (dB) | odd-even | vibrato std cents / rate | tremolo dB std")
for r in res["orig"]:
    print(f"  bar {r['bar']:2d} {r['note']:4s} {' '.join(f'{x:5.0f}' for x in r['profile_db'])} | {r['odd_minus_even_db']:5.1f} | {r['vib_cents_std']:5.1f} c {r['vib_rate_hz']:4.1f} Hz | {r['trem_db_std']:4.1f}   (pass2 {' '.join(f'{x:.0f}' for x in r['profile_db_pass2'][:6])})")
print("z4kky spring:")
for r in res["z4"]:
    if r["season"] == "spring":
        print(f"  bar {r['bar']:2d} {r['note']:4s} {' '.join(f'{x:5.0f}' for x in r['profile_db'])} | {r['odd_minus_even_db']:5.1f} | {r['vib_cents_std']:5.1f} c {r['vib_rate_hz']:4.1f} Hz | {r['trem_db_std']:4.1f}")
(CACHE / "timbre.json").write_text(json.dumps(res, indent=1))
