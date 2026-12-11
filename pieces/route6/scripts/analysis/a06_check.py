"""a06_check.py -- check the video note union (union.load(90)) against the z4kky audio and the originals.

1. per-bar chroma cosine: union vs z4kky audio (bars 4-79), and union vs the original (z4 bar b <-> original bar
   (b-4) % 19 + 1), with a shuffled-bar baseline.
2. per-note evidence on the z4kky audio (semitone CQT): peak-ness of the pitch over its neighbours during the note
   and the rise at the onset.  Lists the weakest notes.
3. unexplained audio peaks: strong semitone peaks in the z4kky audio that no sounding union note (or its first
   harmonics) accounts for -> candidate missing / wrong notes.
Writes analysis/cache/check.json and prints summaries.
"""
import json
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import *  # noqa
import librosa

g = json.loads((CACHE / "grid.json").read_text())
SR, HOP = 22050, 128
LO = 21  # A0
NSEMI = 96  # A0..G#8


def semitone_db(y):
    C = np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=librosa.midi_to_hz(LO - 1 / 3), n_bins=NSEMI * 3,
                           bins_per_octave=36, filter_scale=1.0))
    C = C.reshape(NSEMI, 3, -1).max(1)
    return C, librosa.times_like(C, sr=SR, hop_length=HOP)


def on_grid(C, t, t0, beat, n16):
    """mean magnitude per 16th from t0."""
    out = np.zeros((C.shape[0], n16))
    edges = t0 + np.arange(n16 + 1) * beat / 4
    idx = np.searchsorted(t, edges)
    for i in range(n16):
        a, b = idx[i], max(idx[i + 1], idx[i] + 1)
        out[:, i] = C[:, a:b].mean(1)
    return out


def main():
    un = union_notes(90)
    bz = g["z4kky"]["beat_s"]
    y, _ = load(Z4, sr=SR)
    Cz, tz = semitone_db(y)
    N16 = 80 * 16
    Z = on_grid(Cz, tz, g["z4kky"]["t_beat0"], bz, N16)  # z4 frames: 16ths from Studio One bar 1
    Zdb = 20 * np.log10(Z + 1e-7)
    Zdb -= Zdb.max()
    np.save(CACHE / "z4_semi16.npy", Zdb)
    # originals: average SS+AW, passes 1+2, one 19-bar cycle
    O = np.zeros((NSEMI, 19 * 16))
    for k in ("SS", "AW"):
        yo, _ = load(ORIG[k], sr=SR)
        Co, to = semitone_db(yo)
        for p in (0, 1):
            O += on_grid(Co, to, g[k]["t_bar1"] + p * g[k]["loop_s"], g[k]["beat_s"], 19 * 16)
    Odb = 20 * np.log10(O / 4 + 1e-7); Odb -= Odb.max()
    np.save(CACHE / "orig_semi16.npy", Odb)

    # ---------- 1. chroma per bar ----------
    def chroma_from_lin(M):
        E = M ** 2
        E = E / (E.max(0, keepdims=True) + 1e-12)
        E = np.where(E > 10 ** (-30 / 10), E, 0)  # keep within 30 dB of the frame peak
        ch = np.zeros((12, M.shape[1]))
        for i in range(NSEMI):
            ch[(LO + i) % 12] += np.sqrt(E[i])
        return ch

    def chroma_from_semi(Sdb, floor=-60):
        lin = np.maximum(Sdb - floor, 0)
        ch = np.zeros((12, Sdb.shape[1]))
        for i in range(NSEMI):
            ch[(LO + i) % 12] += lin[i]
        return ch

    # chroma from linear energy of the semitone CQT (peaks dominate; a dB floor would flatten it)
    Zc = chroma_from_lin(Z)
    Oc = chroma_from_lin(O)
    U = notes_chroma(un, 0, 80 * 4, res=0.25, weight_len=True)
    bars = {}
    rng = np.random.default_rng(0)
    for b in range(4, 80):
        sl = slice((b - 1) * 16, b * 16)
        ob = (b - 4) % 19
        osl = slice(ob * 16, (ob + 1) * 16)
        uz = np.mean(np.sum(norm_cols(U[:, sl]) * norm_cols(Zc[:, sl]), 0))
        uo = np.mean(np.sum(norm_cols(U[:, sl]) * norm_cols(Oc[:, osl]), 0))
        zo = np.mean(np.sum(norm_cols(Zc[:, sl]) * norm_cols(Oc[:, osl]), 0))
        # whole-bar (pitch classes regardless of timing)
        uzb = cos(U[:, sl].sum(1), Zc[:, sl].sum(1))
        uob = cos(U[:, sl].sum(1), Oc[:, osl].sum(1))
        # baseline: union bar vs audio of a random other bar
        base = np.mean([np.mean(np.sum(norm_cols(U[:, sl]) * norm_cols(Zc[:, (r - 1) * 16:r * 16]), 0))
                        for r in rng.choice([x for x in range(4, 80) if (x - b) % 19], 8)])
        bars[b] = dict(season=(b - 4) // 19 + 1, orig_bar=ob + 1, u_vs_z4=round(float(uz), 3), u_vs_orig=round(float(uo), 3),
                       z4_vs_orig=round(float(zo), 3), u_vs_z4_bar=round(uzb, 3), u_vs_orig_bar=round(uob, 3),
                       baseline=round(float(base), 3))
    print("bar season obar  u~z4  u~orig  z4~orig | whole-bar u~z4 u~orig | baseline")
    for b, r in bars.items():
        flag = " <<" if r["u_vs_z4"] < 0.6 else ""
        print(f"{b:3d}  {r['season']}  {r['orig_bar']:2d}   {r['u_vs_z4']:.2f}  {r['u_vs_orig']:.2f}   {r['z4_vs_orig']:.2f}  |  {r['u_vs_z4_bar']:.2f}  {r['u_vs_orig_bar']:.2f} | {r['baseline']:.2f}{flag}")

    # ---------- 2. per-note evidence ----------
    notes_ev = []
    for n in un:
        f0 = int(round(n["s"] * 4))
        nf = max(1, min(int(round(n["d"] * 4)), 4))
        i = n["p"] - LO
        if not (1 <= i < NSEMI - 1) or f0 < 1 or f0 + nf > N16:
            continue
        seg = Zdb[:, f0:f0 + nf]
        level = float(seg[i].mean())
        peak = float(level - max(seg[i - 1].mean(), seg[i + 1].mean()))
        rise = float(Zdb[i, f0:f0 + 1].mean() - Zdb[i, f0 - 1])
        # octave check: is the note an octave off? compare level at p-12 / p+12 being a clearer peak
        def pk(j):
            if not (1 <= j < NSEMI - 1):
                return -99
            return float(seg[j].mean() - max(seg[j - 1].mean(), seg[j + 1].mean()))
        notes_ev.append(dict(s=n["s"], d=n["d"], p=n["p"], name=nm(n["p"]), bar=int(n["s"] // 4) + 1,
                             beat=round(n["s"] % 4 + 1, 2), faint=n["faint"], level=round(level, 1), peak=round(peak, 1),
                             rise=round(rise, 1), peak_semi_below=round(pk(i - 1), 1), peak_semi_above=round(pk(i + 1), 1)))
    pk_arr = np.array([e["peak"] for e in notes_ev])
    lv_arr = np.array([e["level"] for e in notes_ev])
    print(f"\nnotes checked {len(notes_ev)}; peak-ness median {np.median(pk_arr):.1f} dB; level median {np.median(lv_arr):.1f} dB")
    # suspicious: no peak at the pitch AND a neighbour semitone is a clear peak -> likely wrong by a semitone
    semi = [e for e in notes_ev if e["peak"] < -3 and max(e["peak_semi_below"], e["peak_semi_above"]) > 3 and e["level"] > -50]
    print(f"semitone-suspects (pitch not a peak, neighbour is): {len(semi)}")
    for e in sorted(semi, key=lambda e: e["peak"])[:60]:
        nb = "below" if e["peak_semi_below"] > e["peak_semi_above"] else "above"
        print(f"  bar {e['bar']:2d} beat {e['beat']:<5} {e['name']:4s} d={e['d']:<5} faint={e['faint']} level {e['level']:6.1f} peak {e['peak']:5.1f}  neighbour {nb} peak {max(e['peak_semi_below'], e['peak_semi_above']):.1f}")

    # ---------- 3. unexplained audio peaks ----------
    active = np.zeros((NSEMI, N16), bool)  # pitches explained (fundamental + harmonics) by sounding notes
    for n in un:
        f0 = int(round(n["s"] * 4)); f1 = int(round((n["s"] + n["d"]) * 4)) + 2  # + release / reverb
        for h in (0, 12, 19, 24, 28, 31, 34, 36, 38, 40):
            i = n["p"] - LO + h
            for di in (-1, 0, 1) if h >= 24 else (0,):
                if 0 <= i + di < NSEMI:
                    active[i + di, max(f0, 0):min(f1, N16)] = True
    unexpl = []
    for f in range(3 * 16, 79 * 16):
        col = Zdb[:, f]
        for i in range(1, NSEMI - 1):
            if col[i] > -32 and col[i] - max(col[i - 1], col[i + 1]) > 6 and not active[i, f] and LO + i < 100:
                # needs an onset nearby (not a ringing tail) or to persist
                unexpl.append((f, i, float(col[i])))
    # group consecutive frames of the same pitch
    grp = {}
    for f, i, v in unexpl:
        key = (i, f)
        prev = (i, f - 1)
        if prev in grp:
            grp[key] = grp.pop(prev); grp[key]["f1"] = f; grp[key]["v"] = max(grp[key]["v"], v)
        else:
            grp[key] = dict(i=i, f0=f, f1=f, v=v)
    groups = sorted(grp.values(), key=lambda r: -(r["f1"] - r["f0"] + 1) * (r["v"] + 60))
    print(f"\nunexplained audio peaks (> -32 dB, 6 dB over neighbours, no union note/harmonic): {len(groups)} runs")
    unex_out = []
    for r in groups[:70]:
        b = r["f0"] // 16 + 1
        rec = dict(bar=b, beat=round((r["f0"] % 16) / 4 + 1, 2), len16=r["f1"] - r["f0"] + 1, pitch=nm(LO + r["i"]), level=round(r["v"], 1))
        unex_out.append(rec)
        print(f"  bar {b:2d} beat {rec['beat']:<5} {rec['pitch']:4s} len {rec['len16']:2d}/16  {rec['level']:.1f} dB")
    (CACHE / "check.json").write_text(json.dumps(dict(bars=bars, notes=notes_ev, semitone_suspects=semi, unexplained=unex_out), indent=1))


if __name__ == "__main__":
    main()
