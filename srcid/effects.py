"""Turn one deep.compare result (SBM vs a copy of the same recording) into a plain-language list of what differs:
resampling, band limit, bit depth, EQ, volume curve, envelope, length, extra events, distortion/noise, harmonics."""
import json, math, numpy as np
INFO = json.load(open('sbm/info.json'))
def native_hz(o): return o['cand_edge_native'] * INFO[o['target']]['rate'] / 2 / o['stretch']
def effects(o, seg=None):
    t = o['target']; rate = INFO[t]['rate']; L = []
    s = o['stretch']
    L.append(f"resampled: SBM stores the sound with {s:.3f}x the samples of this copy "
             f"({'downsampled' if s < 0.98 else 'upsampled' if s > 1.02 else 'same sample count'}"
             f"{', %.1fx fewer samples' % (1 / s) if s < 0.98 else ''})" + (", polarity inverted" if o.get('sign', 1) < 0 else ''))
    sbm_edge = o['tgt_edge'] * rate / 2; ch = native_hz(o)
    if ch > sbm_edge * 1.15:
        L.append(f"band limit: SBM keeps only up to ~{int(sbm_edge)} Hz; this copy has content up to ~{int(min(ch, 20000))} Hz "
                 f"(everything above {int(sbm_edge)} Hz removed by the downsampling / low-pass)")
    elif ch < sbm_edge * 0.85:
        L.append(f"this copy is duller than SBM (content only to ~{int(ch)} Hz vs SBM ~{int(sbm_edge)} Hz) - "
                 "it is a more degraded copy, not the source of SBM's version")
    if o['cand_bits'] > 9:
        L.append(f"bit depth: this copy has ~{o['cand_bits']:.0f}-bit resolution; SBM is 8-bit "
                 f"(quantisation noise ~{o['tgt_8bit_floor_db']:.0f} dB below the signal)")
    eq = {int(float(k)): v for k, v in (o.get('eq_db') or {}).items()}
    if len(eq) >= 2:
        med = float(np.median(list(eq.values()))); rel = {k: round(v - med, 1) for k, v in eq.items()}
        if max(rel.values()) - min(rel.values()) >= 3:
            L.append('EQ (SBM relative to this copy, per octave band): ' + ', '.join(f"{k} Hz {v:+.0f} dB" for k, v in sorted(rel.items())))
    g = o.get('gain_curve_db') or []
    if len(g) >= 4:
        mid = float(np.median(g)); st = float(np.mean(g[:3])) - mid; en = float(np.mean(g[-3:])) - mid
        if st > 3: L.append(f"volume: first ~60 ms of SBM is {st:+.0f} dB louder than the rest relative to this copy (attack boosted / compressed tail)")
        if st < -3: L.append(f"volume: first ~60 ms of SBM is {st:+.0f} dB quieter (softened attack / fade-in)")
        if en < -3: L.append(f"volume: SBM fades out by {en:+.0f} dB towards the end (fade-out added or faster decay)")
        if en > 3: L.append(f"volume: SBM's end is {en:+.0f} dB louder (slower decay / tail raised)")
    et, ec = o.get('env_t') or {}, o.get('env_c') or {}
    if et and ec and et.get('attack_ms') is not None and ec.get('attack_ms') is not None:
        if abs(et['attack_ms'] - ec['attack_ms']) > 25:
            L.append(f"attack time: SBM {et['attack_ms']:.0f} ms vs this copy {ec['attack_ms']:.0f} ms")
        if et.get('decay_db_s') and ec.get('decay_db_s') and abs(et['decay_db_s'] - ec['decay_db_s']) > 10:
            L.append(f"decay: SBM {et['decay_db_s']:.0f} dB/s vs this copy {ec['decay_db_s']:.0f} dB/s")
    dur = INFO[t]['dur']; cl = o['cand_len_s_tgt']
    if o['cover'] < 0.9: L.append(f"length: this copy is shorter - it covers only {o['cover'] * 100:.0f}% of SBM's {dur * 1000:.0f} ms")
    elif cl > dur * 1.15: L.append(f"length: SBM is cut at {dur * 1000:.0f} ms; this copy runs {cl * 1000:.0f} ms (SBM truncated)")
    for e in (o.get('events') or [])[:4]:
        if e['share'] > 0.3:
            L.append(f"event at {e['ms']:.0f}-{e['ms_end']:.0f} ms: {e['where']} (leftover {e['share'] * 100:.0f}% of the sound there, centred ~{e['centroid_hz']} Hz)")
    r = o.get('residual') or {}
    if r.get('level_growth', 1) > 1.6: L.append(f"leftover grows on loud peaks ({r['level_growth']}x): clipping / saturation or a level-dependent processor")
    if r.get('flatness', 0) > 0.35: L.append("leftover is noise-like (flat spectrum): added noise, dither or heavier quantisation")
    elif r.get('peaks_hz'): L.append(f"leftover is tonal around {r['peaks_hz'][0]} Hz: harmonic balance / interpolation differences")
    hd = o.get('harm_diff_db')
    if hd and max(map(abs, hd[:8])) >= 4:
        L.append('harmonics (SBM minus copy, dB): ' + ' '.join(f"{v:+.0f}" for v in hd[:8]))
    try:
        ev = [e for e in micro_events(o) if e['jump_db'] >= 8 and e['below_peak_db'] < 55]
        for e in sorted(ev, key=lambda e: -e['jump_db'])[:4]:
            L.append(f"small blip at {e['ms']} ms, {e['where']}: +{e['jump_db']:.0f} dB jump in {', '.join(sorted(set(e['bands'])))}, "
                     f"{e['below_peak_db']:.0f} dB below the main sound (click / splice / thump)")
        if len(ev) > 4: L.append(f"({len(ev) - 4} more blips of the same kind)")
    except Exception: pass
    if seg:
        L.append(f"time-resolved agreement: attack {seg['attack']}, tail {seg['tail']}" + (f", weakest {seg['worst'][0]} at {seg['worst'][1]} ms" if seg.get('worst') else ''))
    return L

def micro_events(o, thr=6.0):
    """small clicks / thumps / blips present in only one copy: per octave band, frames that jump above their own
    +-5-frame neighbourhood in one copy but not in the other. Level given relative to the loudest band level at that time."""
    from scipy.signal import stft
    a = np.load(f"deep/arr/{o['arr']}.npz"); t, y = a['tl'], a['yq']; rate = INFO[o['target']]['rate']
    nper = 128 if rate < 8000 else 512
    f, tt, Zt = stft(t, fs=rate, nperseg=nper, noverlap=nper * 3 // 4); _, _, Zy = stft(y, fs=rate, nperseg=nper, noverlap=nper * 3 // 4)
    Lt, Ly = 20 * np.log10(np.abs(Zt) + 1e-9), 20 * np.log10(np.abs(Zy) + 1e-9)
    edge = o['common_band_hz']; out = []
    bands = [(lo, lo * 2) for lo in (50, 100, 200, 400, 800, 1600, 3200, 6400) if lo * 2 <= edge * 1.05]
    for lo, hi in bands:
        m = (f >= lo) & (f < hi)
        if not m.any(): continue
        bt, by = Lt[m].mean(0), Ly[m].mean(0)
        top = np.maximum(Lt.max(0), -200)
        for k in range(3, len(tt) - 3):
            nb = np.r_[k - 5:k - 1, k + 2:k + 6]; nb = nb[(nb >= 0) & (nb < len(tt))]
            et = bt[k] - np.median(bt[nb]); ey = by[k] - np.median(by[nb])
            if et > thr and ey < thr / 2 and bt[k] > top[k] - 60:
                out.append(dict(ms=int(tt[k] * 1000), band=f'{lo}-{hi} Hz', jump_db=round(float(et), 1), where='only in SBM',
                                below_peak_db=round(float(top[k] - bt[k]), 1)))
            elif ey > thr and et < thr / 2 and by[k] > np.maximum(Ly.max(0), -200)[k] - 60:
                out.append(dict(ms=int(tt[k] * 1000), band=f'{lo}-{hi} Hz', jump_db=round(float(ey), 1), where='only in this copy',
                                below_peak_db=round(float(np.maximum(Ly.max(0), -200)[k] - by[k]), 1)))
    # merge same-time hits across bands
    out.sort(key=lambda e: (e['ms'], -e['jump_db'])); merged = []
    for e in out:
        if merged and abs(e['ms'] - merged[-1]['ms']) <= 40 and e['where'] == merged[-1]['where']:
            merged[-1]['bands'].append(e['band']); merged[-1]['jump_db'] = max(merged[-1]['jump_db'], e['jump_db'])
        else: merged.append(dict(e, bands=[e['band']]))
    return [e for e in merged if e['ms'] > 15]          # the first frame is the onset, judged separately
