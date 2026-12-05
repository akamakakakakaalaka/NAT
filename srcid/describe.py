"""Measured character of every SBM sample, for the preset descriptions: pitch and tuning, envelope (attack, peak time,
decay slope, sustain), loop, harmonic profile, inharmonicity, noise share, spectral balance, vibrato/tremolo."""
import json, numpy as np, soundfile as sf, glob, warnings, sys
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import sf2, librosa
from scipy.signal import stft, find_peaks
INFO = json.load(open('sbm/info.json')); D = sf2.read('up/sbm.sf2'); P = sf2.presets(D)
NOTE = lambda m: librosa.midi_to_note(m, unicode=False) if m is not None else '-'
use = {}
for p in P:
    for ins in p['insts']:
        for z in ins['zones']:
            use.setdefault(z['sample'], []).append((p['name'], p['bank'], p['prog'], z['kr'], {k: v for k, v in z['gens'].items() if k != 53}))
def feats(i):
    I = INFO[i]; x, r = sf.read(sorted(glob.glob(f'sbm/{i:02d}_*.wav'))[0], dtype='float32'); x = x - x.mean()
    o = dict(i=i, name=I['name'], rate=r, n=len(x), dur_ms=round(len(x) / r * 1000), bits=8, root=I['root'], corr=I['corr'],
             loop='none (one-shot)' if I['ls'] == I['le'] else f"{I['ls']}-{I['le']}")
    e = np.sqrt(np.convolve(x ** 2, np.ones(32) / 32, 'same')) + 1e-9; edb = 20 * np.log10(e / e.max())
    pk = int(np.argmax(e)); o['peak_ms'] = round(pk / r * 1000, 1)
    a10 = int(np.argmax(edb > -20)); o['attack_ms'] = round((pk - a10) / r * 1000, 1)
    t = np.arange(len(x)) / r; seg = (t > t[pk] + 0.02) & (edb > -45)
    o['decay_db_s'] = round(float(np.polyfit(t[seg], edb[seg], 1)[0]), 1) if seg.sum() > 20 else None
    o['end_db'] = round(float(edb[-max(16, len(x) // 50):].mean()), 1)
    f, tt, Z = stft(x, fs=r, nperseg=256 if r < 8000 else 1024); A = np.abs(Z)
    S = (A ** 2).mean(1); o['centroid_hz'] = round(float((S * f).sum() / S.sum())); o['rolloff85_hz'] = round(float(f[np.searchsorted(np.cumsum(S) / S.sum(), 0.85)]))
    o['band_edge_hz'] = round(float(f[np.where(10 * np.log10(S / S.max() + 1e-20) > -50)[0].max()]))
    flat = np.exp(np.mean(np.log(S + 1e-20))) / np.mean(S); o['flatness'] = round(float(flat), 3)
    if I['voiced'] > 0.5 and I['f0']:
        f0 = I['f0']; o['f0_hz'] = round(f0, 1); o['note'] = NOTE(int(round(I['f0midi']))) + f" {100 * (I['f0midi'] - round(I['f0midi'])):+.0f} c"
        X = np.abs(np.fft.rfft(x * np.hanning(len(x)), 1 << 16)); fx = np.fft.rfftfreq(1 << 16, 1 / r)
        H = []; dev = []
        for k in range(1, 13):
            if k * f0 > r / 2 - 20: break
            m = (fx > k * f0 * 0.94) & (fx < k * f0 * 1.06)
            j = np.argmax(X[m]); H.append(20 * np.log10(X[m][j] + 1e-12)); dev.append(1200 * np.log2(fx[m][j] / (k * f0)))
        H = np.array(H) - max(H); o['harmonics_db'] = [round(float(h)) for h in H]
        o['odd_even_db'] = round(float(np.mean(H[0::2][:4]) - np.mean(H[1::2][:4])), 1) if len(H) >= 4 else None
        o['inharm_cents'] = [round(float(d)) for d in dev[:8]]
        fl = int(2 ** np.ceil(np.log2(r / 30 * 2.2)))
        ff, vv, _ = librosa.pyin(np.pad(x, (fl, fl)), fmin=max(30, f0 / 2), fmax=min(r / 2 - 1, f0 * 2), sr=r, frame_length=fl, hop_length=max(16, fl // 8))
        g = ff[vv]
        if len(g) > 8:
            c = 1200 * np.log2(g / np.median(g)); o['pitch_wobble_cents'] = round(float(np.percentile(c, 95) - np.percentile(c, 5)))
            o['pitch_drift_cents'] = round(float(np.mean(c[-len(c) // 4:]) - np.mean(c[:len(c) // 4])))
            hop = max(16, fl // 8) / r; cc = c - np.convolve(c, np.ones(9) / 9, 'same')
            if len(cc) > 32:
                sp = np.abs(np.fft.rfft(cc * np.hanning(len(cc)))); fq = np.fft.rfftfreq(len(cc), hop); m = (fq > 3) & (fq < 9)
                if m.any(): o['vibrato_hz'] = round(float(fq[m][np.argmax(sp[m])]), 1)
        # aperiodic (noise) share: energy between harmonics
        tot = (X ** 2).sum(); harm = sum((X[(fx > k * f0 * 0.97) & (fx < k * f0 * 1.03)] ** 2).sum() for k in range(1, int(r / 2 / f0)))
        o['noise_share'] = round(float(1 - harm / tot), 3)
    # tremolo: envelope modulation 3-12 Hz after the attack
    ee = e[pk + int(0.03 * r):]
    if len(ee) > r * 0.25:
        d = 20 * np.log10(ee[::8] + 1e-9); d = d - np.convolve(d, np.ones(31) / 31, 'same'); sp = np.abs(np.fft.rfft(d * np.hanning(len(d)))); fq = np.fft.rfftfreq(len(d), 8 / r)
        m = (fq > 3) & (fq < 12)
        if m.any(): o['tremolo_hz'] = round(float(fq[m][np.argmax(sp[m])]), 1); o['tremolo_db'] = round(float(np.percentile(d, 95) - np.percentile(d, 5)), 1)
    o['sf2'] = [dict(preset=u[0], bank=u[1], prog=u[2], keys=f'{NOTE(u[3][0])}-{NOTE(u[3][1])}' if u[3][0] != u[3][1] else NOTE(u[3][0]), gens=u[4]) for u in use.get(i, [])]
    return o
if __name__ == '__main__':
    F = [feats(i) for i in range(len(INFO))]
    json.dump(F, open('deep/describe_feats.json', 'w'), indent=1, default=str)
    for o in F: print(json.dumps({k: v for k, v in o.items() if k not in ('sf2',)}, default=str)[:600]); print('   sf2:', [(s['preset'], s['bank'], s['prog'], s['keys']) for s in o['sf2']][:8])
