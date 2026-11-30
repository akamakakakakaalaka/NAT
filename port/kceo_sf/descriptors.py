"""Physical descriptors of every unique sound at the pitch it is heard at, for telling instruments apart:
attack (10-90 %), the sample's own decay (time to -20 dB after the peak), whether it loops and how steady the loop is
(amplitude modulation depth / rate: tremolo, chorus), harmonic amplitudes h1..h12 (dB), spectral slope (dB/octave over
the harmonics), odd/even balance, number of harmonics within 30 dB, inharmonicity (partials' deviation from h*f0, in
cents), noise share (energy off the harmonics), brightness change from attack to sustain, and the spectral envelope's
peaks in Hz (formants: voices and many acoustic instruments keep them at fixed frequencies whatever the pitch).
usage: descriptors.py <catalogue dir> <labels_auto.json> <out descriptors.json>"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from review import play, SR


def harmonics(seg, f0, nh=12):
    n = len(seg); w = np.hanning(n)
    S = np.abs(np.fft.rfft(seg * w, max(16384, 1 << int(math.ceil(math.log2(n)))))); f = np.fft.rfftfreq(max(16384, 1 << int(math.ceil(math.log2(n)))), 1 / SR)
    P = S ** 2; amps = []; devs = []; on = np.zeros(len(f), bool)
    for h in range(1, nh + 1):
        c = h * f0
        if c > SR / 2 * 0.95: amps.append(None); continue
        tol = min(0.04 * c, 0.4 * f0)
        m = (f > c - tol) & (f < c + tol); on |= m
        i = np.argmax(np.where(m, S, -1)); amps.append(20 * math.log10(S[i] + 1e-9))
        if S[i] > 0: devs.append((h, 1200 * math.log2(f[i] / c)))
    top = max(a for a in amps if a is not None)
    amps = [round(a - top, 1) if a is not None else None for a in amps]
    noise = float(P[(f > f0 * 0.5) & (f < 8000) & ~on].sum() / (P[(f > f0 * 0.5) & (f < 8000)].sum() + 1e-12))
    return amps, devs, noise, S, f


def envelope_peaks(S, f):
    """smoothed spectral envelope (1/3 octave) peaks between 200 Hz and 5 kHz"""
    lf = np.log2(np.maximum(f, 1)); out = []
    grid = np.arange(math.log2(150), math.log2(6000), 1 / 24)
    env = []
    for g in grid:
        m = np.abs(lf - g) < 1 / 6
        env.append(10 * math.log10((S[m] ** 2).mean() + 1e-12) if m.any() else -120)
    env = np.array(env)
    for i in range(1, len(env) - 1):
        if env[i] >= env[i - 1] and env[i] >= env[i + 1] and env[i] > env.max() - 20 and 200 < 2 ** grid[i] < 5000:
            out.append((int(round(2 ** grid[i])), round(float(env[i] - env.max()))))
    return out[:5]


def describe(pcm8, e, target, pitched):
    root = e.get('root', 60 + e['tuning_offset'])
    ratio = 2 ** ((target - root) / 12)
    y = play(pcm8, e['rate'], e['loop_start'], e['looped'], ratio, 2.0)
    y = y - y.mean()
    if len(y) < 2048: y = np.pad(y, (0, 2048 - len(y)))
    env = np.sqrt(np.convolve(y ** 2, np.ones(110) / 110, 'same')) + 1e-9
    pk = int(np.argmax(env)); peak = env[pk]
    a10 = int(np.argmax(env > 0.1 * peak)); a90 = int(np.argmax(env > 0.9 * peak))
    below = np.where(env[pk:] < peak * 0.1)[0]
    own = (below[0] / SR) if len(below) else None        # None: never falls 20 dB in 2 s (sustains / loops)
    d = dict(attack_ms=round((a90 - a10) / SR * 1000), peak_ms=round(pk / SR * 1000), own_decay_s=round(own, 2) if own else None,
             length_s=round(len(pcm8) / e['rate'], 2), heard_length_s=round(len(pcm8) / e['rate'] / ratio, 2))
    # level 0.5 s / 1.0 s after the peak (dB): how it decays
    for t in (0.25, 0.5, 1.0):
        i = pk + int(t * SR); d[f'lvl_{t}'] = round(20 * math.log10(env[i] / peak), 1) if i < len(env) else None
    f0 = 440 * 2 ** ((target - 69) / 12)
    # attack spectrum (first 60 ms from the start of the attack) vs body
    a0 = a10; seg_a = y[a0:a0 + int(0.06 * SR)]
    b0 = pk + int(0.08 * SR); seg_b = y[b0:b0 + 8192] if len(y) - b0 > 2048 else y[pk:pk + 8192]
    if pitched:
        amps, devs, noise, S, f = harmonics(seg_b, f0)
        av = [a for a in amps if a is not None]
        hs = [h + 1 for h, a in enumerate(amps) if a is not None]
        slope = float(np.polyfit(np.log2(hs[:10]), av[:10], 1)[0]) if len(av) >= 3 else None
        odd = [10 ** (amps[i] / 10) for i in (2, 4, 6, 8) if i < len(amps) and amps[i] is not None]
        even = [10 ** (amps[i] / 10) for i in (1, 3, 5, 7) if i < len(amps) and amps[i] is not None]
        inh = [abs(c) for h, c in devs if h >= 4 and amps[h - 1] is not None and amps[h - 1] > -35]
        d.update(h=amps, slope_db_oct=round(slope, 1) if slope is not None else None,
                 odd_even_db=round(10 * math.log10((np.mean(odd) + 1e-9) / (np.mean(even) + 1e-9)), 1) if odd and even else None,
                 nharm30=sum(1 for a in av if a > -30), inharm_cents=round(float(np.median(inh)), 1) if inh else None,
                 noise=round(noise, 2))
        if len(seg_a) > 512:
            amps_a, _, noise_a, _, _ = harmonics(seg_a, f0)
            cen = lambda A: sum((h + 1) * 10 ** (a / 10) for h, a in enumerate(A) if a is not None) / sum(10 ** (a / 10) for a in A if a is not None)
            d['bright_attack'] = round(cen(amps_a), 2); d['bright_body'] = round(cen(amps), 2); d['noise_attack'] = round(noise_a, 2)
        d['formants'] = envelope_peaks(S, f)
    if True:                                             # broadband shape, for every sound (hits and noisy pitched ones)
        seg_h = y[a10:a10 + 4096]
        if len(seg_h) < 1024: seg_h = y[:4096]
        S = np.abs(np.fft.rfft(seg_h * np.hanning(len(seg_h)), 16384)); f = np.fft.rfftfreq(16384, 1 / SR); P = S ** 2
        cen = float((P * f).sum() / P.sum())
        flat = float(np.exp(np.log(S[(f > 40) & (f < 9000)] + 1e-9).mean()) / (S[(f > 40) & (f < 9000)].mean() + 1e-9))
        bands = [(40, 150), (150, 400), (400, 1000), (1000, 3000), (3000, 6000), (6000, 11000)]
        tot = P.sum() + 1e-12
        d.update(centroid=round(cen), flatness=round(flat, 3), band_share=[round(float(P[(f >= a) & (f < b)].sum() / tot), 2) for a, b in bands])
        if not pitched: d['formants'] = envelope_peaks(S, f)
        # dominant low resonance (drum pitch) and its decay
        m = (f > 40) & (f < 1500); i = np.argmax(np.where(m, S, 0)); d['main_hz'] = round(float(f[i]))
    # steadiness of the sustained part: amplitude modulation depth and rate (tremolo / chorus / loop wobble)
    if own is None and len(env) > pk + int(0.6 * SR):
        tail = env[pk + int(0.2 * SR):pk + int(1.8 * SR)]
        tail = tail[::55]; fs = SR / 55
        if len(tail) > 32:
            depth = 20 * math.log10(np.percentile(tail, 95) / max(np.percentile(tail, 5), 1e-9))
            T = np.abs(np.fft.rfft((tail - tail.mean()) * np.hanning(len(tail)), 1024)); fr = np.fft.rfftfreq(1024, 1 / fs)
            mm = (fr > 1.5) & (fr < 15)
            d['am_depth_db'] = round(depth, 1); d['am_rate_hz'] = round(float(fr[mm][np.argmax(T[mm])]), 1) if mm.any() else None
    return d


def main(cdir, lp, outp):
    cat = json.load(open(os.path.join(cdir, 'catalogue.json'))); L = json.load(open(lp)); out = {}
    for h, r in L.items():
        k0 = max(r['keys'], key=lambda k: cat['pcm'][k]['notes']); e = cat['pcm'][k0]
        pcm8 = np.load(os.path.join(cdir, 'pcm', e['file']))
        target = r['median'] if r['pitched'] else e.get('root', 60 + e['tuning_offset'])
        try: out[h] = describe(pcm8, e, target, r['pitched'])
        except Exception as ex: out[h] = dict(error=str(ex))
    json.dump(out, open(outp, 'w'), indent=1)
    print(len(out), 'sounds described')


if __name__ == '__main__':
    main(*sys.argv[1:4])
