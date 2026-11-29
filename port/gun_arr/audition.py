"""Measure the host's instruments on the real driver: one audition song per host.
  melodic samples: transpose 0, 90 frames each  -> MIDI pitch (YIN)
  drum samples:    45 frames each              -> spectral class
  PSG:             pulse / wave notes          -> MIDI pitch of note numbers
Writes data/<code>_inst.json."""
import sys, os, json, subprocess, collections
import numpy as np, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gun
HERE = os.path.dirname(os.path.abspath(__file__))
G2W = os.path.join(HERE, '..', '..', 'tools', 'gsf2wav')
SR = 32768
FR = SR * 280896 / 16777216     # samples per GBA frame


def host_usage(R):
    use = collections.defaultdict(list)
    for s in range(R.nsongs()):
        for i, tr in enumerate(R.song(s)):
            for e in tr:
                if e[1] == 'note': use[e[3]].append((i, e[4], e[2]))
    return use


def yin(x, sr, fmin=40, fmax=2000):
    x = x - x.mean(); n = len(x); tmax = int(sr / fmin); tmin = int(sr / fmax)
    if n < 2 * tmax: return None, 1.0
    W = n - tmax
    d = np.array([np.sum((x[:W] - x[t:t + W]) ** 2) for t in range(tmax)])
    cm = d[1:] * np.arange(1, tmax) / np.maximum(np.cumsum(d[1:]), 1e-9)
    cm = np.concatenate([[1], cm])
    for t in range(tmin, tmax - 1):
        if cm[t] < 0.15 and cm[t] <= cm[t + 1]:
            a, b, c = cm[t - 1], cm[t], cm[t + 1]; p = t + 0.5 * (a - c) / max(a - 2 * b + c, 1e-9)
            return sr / p, cm[t]
    t = int(np.argmin(cm[tmin:])) + tmin
    return sr / t, cm[t]


def midi(f): return 69 + 12 * np.log2(f / 440.0)


def timbre(seg, sr, f0):
    """harmonic profile (dB of h1..h8 relative to the strongest), brightness, decay, noisiness"""
    seg = np.asarray(seg, float)
    n = min(len(seg), 8192)
    x = seg[:n] * np.hanning(n); S = np.abs(np.fft.rfft(x)); f = np.fft.rfftfreq(n, 1 / sr)
    hp = []
    for h in range(1, 9):
        if not f0 or h * f0 > sr / 2 - 50: hp.append(-60.0); continue
        band = (f > h * f0 * 0.97) & (f < h * f0 * 1.03)
        hp.append(float(20 * np.log10(S[band].max() + 1e-9)) if band.any() else -60.0)
    m = max(hp); hp = [max(-60.0, v - m) for v in hp]
    P = S ** 2; cen = float((P * f).sum() / (P.sum() + 1e-9))
    q = len(seg) // 4
    early = np.sqrt((seg[:max(1, q)] ** 2).mean()) + 1e-9; late = np.sqrt((seg[3 * q:] ** 2).mean())
    harm = 0.0
    if f0:
        for h in range(1, 9):
            harm += P[(f > h * f0 * 0.97) & (f < h * f0 * 1.03)].sum()
    return dict(hp=hp, centroid_ratio=float(cen / f0) if f0 else None, decay=float(late / early),
                harmonicity=float(harm / (P.sum() + 1e-9)))


def main(code, lib_dir, work):
    H = gun.HOSTS[code]
    R = gun.Rom(gun.load_psf(os.path.join(lib_dir, H['lib']))[1])
    use = host_usage(R)
    mel = sorted(i for i, v in use.items() if any(x[1] != 0 for x in v) or max(x[0] for x in v) >= 6)
    drum = sorted(i for i in use if i not in mel)
    plan = []; t = 10
    T6, T4, T0, T2 = gun.Track(), gun.Track(), gun.Track(), gun.Track()
    for i in mel:
        T6.note(t, 15, i, 0); T6.off(t + 80); plan.append(('mel', i, t, 80)); t += 90
    for i in drum:
        T4.note(t, 15, i, 0); plan.append(('drum', i, t, 40)); t += 45
    first = True
    for n in (12, 24, 36, 48):
        T0.psg(t, 15, n, first); T0.off(t + 50); plan.append(('pulse', n, t, 50)); t += 60; first = False
    first = True
    for n in (12, 24, 36):
        T2.psg(t, 15, n, first); T2.off(t + 50); plan.append(('wave', n, t, 50)); t += 60; first = False
    tracks = [T0, None, T2, None, T4, None, T6, None, None, None]
    secs = t / 59.7275 + 2
    out = os.path.join(work, 'aud_' + code); os.makedirs(out, exist_ok=True)
    tails = {i: (0xFF if i == 0 else 0xFD) for i in range(10)}
    names = gun.build_set(code, lib_dir, out, [(tracks, t, tails)], 'aud', lambda i: {'title': 'audition'})
    wav = os.path.join(out, 'aud.wav')
    subprocess.run([G2W, os.path.join(out, names[0]), wav, str(SR), f'{secs:.2f}', '0'], check=True)
    w = wave.open(wav); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1)
    # the song starts some frames after power-on: find the first onset
    env = np.abs(a); thr = env.max() * 0.05; start = int(np.argmax(env > thr)) - int(10 * FR)
    res = {'mel': {}, 'drum': {}, 'pulse': {}, 'wave': {}, 'usage': {}}
    for kind, i, t0, dur in plan:
        s = start + int(t0 * FR); seg = a[s + int(2 * FR): s + int(min(dur, 40) * FR)]
        if kind == 'drum':
            seg = a[s: s + int(dur * FR)]
            S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2; f = np.fft.rfftfreq(len(seg), 1 / SR)
            tot = S.sum() + 1e-9
            res['drum'][i] = dict(low=float(S[f < 150].sum() / tot), mid=float(S[(f >= 150) & (f < 2000)].sum() / tot),
                                  high=float(S[f >= 5000].sum() / tot), centroid=float((S * f).sum() / tot),
                                  rms=float(np.sqrt((seg ** 2).mean())), decay=float(np.sqrt((seg[len(seg) // 2:] ** 2).mean()) / (np.sqrt((seg[:len(seg) // 4] ** 2).mean()) + 1e-9)))
        else:
            f0, ap = yin(seg[:4096].astype(float), SR)
            res[kind][i] = dict(f0=f0, midi=float(midi(f0)) if f0 else None, aperiodic=float(ap),
                                rms=float(np.sqrt((seg ** 2).mean())))
            if kind == 'mel':
                full = a[s: s + int(dur * FR)]
                res[kind][i].update(timbre(full, SR, f0))
    for i, v in use.items():
        res['usage'][i] = dict(n=len(v), tracks=sorted(set(x[0] for x in v)), tr_min=min(x[1] for x in v),
                               tr_max=max(x[1] for x in v), vol=int(np.median([x[2] for x in v])))
    pitch_check(code, lib_dir, out, res, mel)
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, 'data', f'{code}_inst.json'), 'w'), indent=1)
    return res


def pitch_check(code, lib_dir, out, res, mel, trs=(-7, 0, 5, 12)):
    """pitch class of each melodic sample from chroma at several transposes: consistent -> 'pc', else
    unreliable; a strong second pitch class at every transpose -> 'chord' (a chord sample)"""
    T6 = gun.Track(); t = 10; plan = []
    for i in mel:
        for tr in trs:
            T6.note(t, 15, i, tr); T6.off(t + 40); plan.append((i, tr, t)); t += 45
    names = gun.build_set(code, lib_dir, out, [([None] * 6 + [T6] + [None] * 3, t, {6: 0xFF})], 'pc', lambda i: {'title': 'pc'})
    wav = os.path.join(out, 'pc.wav')
    subprocess.run([G2W, os.path.join(out, names[0]), wav, str(SR), f'{t / 59.7275 + 1:.2f}', '0'], check=True)
    w = wave.open(wav); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1)
    env = np.abs(a); start = int(np.argmax(env > env.max() * 0.05)) - int(10 * FR)
    prof = collections.defaultdict(list)
    for i, tr, t0 in plan:
        s0 = start + int(t0 * FR); seg = a[s0 + int(2 * FR): s0 + int(38 * FR)]
        n = 8192; seg = seg[:n] if len(seg) >= n else np.pad(seg, (0, n - len(seg)))
        S = np.abs(np.fft.rfft(seg * np.hanning(n))) ** 2; f = np.fft.rfftfreq(n, 1 / SR); ok = (f > 40) & (f < 4000)
        pc = np.zeros(12); np.add.at(pc, np.round(12 * np.log2(f[ok] / 440) + 69).astype(int) % 12, S[ok])
        prof[i].append(np.roll(pc / (pc.sum() + 1e-9), -tr))      # aligned to transpose 0
    for i in mel:
        P = np.array(prof[i]); m = P.mean(0)
        votes = [int(p.argmax()) for p in P]
        top = int(m.argmax()); srt = np.sort(m)[::-1]
        r = res['mel'][i]
        r['pc'] = top; r['pc_consistent'] = votes.count(top) >= 3
        third = max(m[(top + k) % 12] for k in (3, 4, 8, 9))       # a chord sample has a strong third
        r['chord'] = bool(third > 0.45 * m[top] and r.get('aperiodic', 1) > 0.07)
        if r.get('midi') and r.get('aperiodic', 1) < 0.06:
            yp = int(round(r['midi'])) % 12            # periodic: YIN's period is the fundamental
            if m[yp] > 0.3 * m[top]:
                top = yp; r['pc'] = yp; r['pc_consistent'] = True
        if r.get('midi'):
            b = r['midi']; cand = [x for x in range(int(b) - 8, int(b) + 9) if x % 12 == top]
            r['base'] = min(cand, key=lambda x: abs(x - b))
        print('pitch', i, 'pc', top, 'votes', votes, 'chord', r['chord'], 'base', r.get('base'))


if __name__ == '__main__':
    r = main(*sys.argv[1:4])
    for k in ('mel', 'pulse', 'wave'):
        for i, v in r[k].items(): print(k, i, v)
    for i, v in r['drum'].items(): print('drum', i, {a: round(b, 3) for a, b in v.items()})
