"""The pitch of a sample from what its wave does: the shortest time after which it repeats itself.
A looped sample is laid out as the chip plays it (its loop over and over), so a loop of whole cycles gives the pitch exactly."""
import math
import numpy as np

SR = 32000; LOW, HIGH = 27.5, 5000.0


def steady(x, loop, n=16384):
    """a stretch of the sound that lasts: the loop as played, or the part after the attack of a one-shot"""
    x = np.asarray(x, np.float64)
    if loop is not None:
        y = x[loop:]; return np.tile(y, -(-n // len(y)) + 1)[:n] if len(y) < n else y[:n]
    e = np.convolve(x * x, np.ones(320) / 320, 'same'); q = int(np.argmax(e)); z = np.flatnonzero(e > e.max() * 10 ** -3); end = int(z[-1]) + 1; a = min(q + 480, max(0, end - 4096)); return x[a:min(end, a + n)]


def nac(y, top):
    """how alike the sound and itself t samples later are, for t = 0..top (normalised autocorrelation)"""
    n = len(y); top = min(top, n * 2 // 3); f = np.fft.rfft(y, 2 * n); r = np.fft.irfft(np.abs(f) ** 2)[:top + 1]; c = np.concatenate([[0], np.cumsum(y * y)]); t = np.arange(top + 1)
    return r / np.sqrt(np.maximum((c[n - t] - c[0]) * (c[n] - c[t]), 1e-9))


def period(x, loop, share=.9, least=.5):
    """(period in samples, how well the sound repeats after it 0-1, [(period, likeness)] of the other candidates)"""
    y = steady(x, loop); y = y - y.mean()
    if len(y) < 200 or not np.abs(y).max(): return None, 0., []
    r = nac(y, int(SR / LOW)); lo = max(3, int(SR / HIGH)); i = np.arange(max(1, lo), len(r) - 1); pk = i[(r[i] >= r[i - 1]) & (r[i] > r[i + 1])]
    if not len(pk): return None, 0., []
    def fine(k): a, b, c = r[k - 1], r[k], r[k + 1]; d = a - 2 * b + c; s = .5 * (a - c) / d if d else 0.; return k + s, float(b - .25 * (a - c) * s)
    P = [fine(int(k)) for k in pk]; best = max(v for _, v in P)
    if best < least: return None, best, []
    # high notes: a period is only a few samples long, so its repeats are lined up with interpolation
    T, v = next((t, v) for t, v in P if v >= share * best); return T, v, sorted(P, key=lambda q: -q[1])[:8]


def refine(x, loop, T):
    """T from many periods: the loop holds a whole number of them, or the farthest repeat that still lines up"""
    if loop is not None:
        L = len(x) - loop; c = round(L / T)
        if c >= 1 and abs(1200 * math.log2(L / c / T)) < (35 if L < 3000 else 12): return L / c, c
    y = steady(x, loop); y = y - y.mean(); r = nac(y, int(min(len(y) // 2, 40 * T))); t = T
    for k in (2, 4, 8, 16, 32):
        c = k * t; a, b = int(c - .04 * T * k ** .5 - 1), int(c + .04 * T * k ** .5 + 2)
        if b + 1 >= len(r) or a < 1: break
        q = a + int(np.argmax(r[a:b + 1]))
        if r[q] < .75 * r[int(round(T))] or q in (a, b): break
        d = r[q - 1] - 2 * r[q] + r[q + 1]; t = (q + (.5 * (r[q - 1] - r[q + 1]) / d if d else 0)) / k
    return t, None


def midi(T): return 69 + 12 * math.log2(SR / T / 440)


def root(x, loop, share=.9):
    T, v, P = period(x, loop, share)
    if T is None: return None, dict(like=round(v, 3))
    t, c = refine(x, loop, T); return midi(t), dict(like=round(v, 3), cycles=c, also=[(round(midi(a), 2), round(b, 3)) for a, b in P[:6]])


def candidates(x, loop, floor=.7):
    """every pitch the sample could be heard at: [(MIDI, likeness relative to the best, octaves longer than the shortest)]"""
    y = steady(x, loop); y = y - y.mean()
    if len(y) < 200 or not np.abs(y).max(): return [], 0.
    r = nac(y, int(SR / LOW)); i = np.arange(max(3, int(SR / HIGH)), len(r) - 1); pk = i[(r[i] >= r[i - 1]) & (r[i] > r[i + 1])]
    if not len(pk): return [], 0.
    d = r[pk - 1] - 2 * r[pk] + r[pk + 1]; s = np.where(d < 0, .5 * (r[pk - 1] - r[pk + 1]) / np.where(d < 0, d, -1), 0); v = r[pk] - .25 * (r[pk - 1] - r[pk + 1]) * s; best = float(v.max()); out = []
    for k, a, b in zip(pk, s, v):
        if b < floor * best: continue
        t = float(k + a)
        if out and any(abs(12 * math.log2(t / u)) < .5 for u, *_ in out): continue
        out.append((t, float(b)))
        if len(out) == 14: break
    return [(midi(refine(x, loop, t)[0]), v / best, math.log2(t / out[0][0])) for t, v in out], best


def choose(C, frac=None, tau=0., many=True, key=None, centre=None, wide=11.):
    """the likeliest of candidates(): the shortest good period, on the semitone grid the game plays (`frac`: how far its pitches
    are off whole semitones), in the register the instrument is used in (`key`: mean semitone it is played at, `centre`)"""
    best = None
    for m, v, o in C:
        s = 9 * math.log(v) - .8 * o
        if frac is not None and many: d = ((m + frac - tau + .5) % 1 - .5) * 100; s += math.log(.85 * math.exp(-.5 * (d / 9) ** 2) + .05)
        if key is not None and centre is not None: s -= min(4., .5 * ((m + key - centre) / wide) ** 2)
        if best is None or s > best[0]: best = (s, m)
    return best and best[1]


def odd(x, loop, m, n=32768):
    """dB of the strongest odd partial (1, 3, 5, 7, 9) of the pitch m against the strongest of all: a pitch an octave too low
    repeats just as well, but has nothing there"""
    y = steady(x, loop, n); y = (y - y.mean()) * np.hanning(len(y)); S = np.abs(np.fft.rfft(y, 65536)); f = 440 * 2 ** ((m - 69) / 12) * 65536 / SR; a = {}
    for k in range(1, 25):
        i, j = int(f * k - max(4, .25 * f)), int(f * k + max(4, .25 * f)) + 1
        if j >= len(S): break
        a[k] = float(S[max(0, i):j].max())
    if not a: return 0.
    return 20 * math.log10(max([a.get(k, 0) for k in (1, 3, 5, 7, 9)]) / max(a.values()) + 1e-9)


def lines(x, loop, n=1 << 17):
    """the spectrum of the lasting part on a semitone scale: (midi pitch, power) of every bin from 25 Hz up"""
    y = steady(x, loop, 32768); y = y - y.mean(); P = np.abs(np.fft.rfft(y * np.hanning(len(y)), n)) ** 2; k = np.arange(int(25 * n / SR), int(14000 * n / SR)); return 69 + 12 * np.log2(k * SR / n / 440), P[k]


HARM = 12 * np.log2(np.arange(1, 13))


def share(L, m, wide=.4):
    """how much of the sound is on the first twelve harmonics of the pitch m, 0..1"""
    q, P = L; d = q - m
    if max(float(P[np.abs(d - h) < wide].max(initial=0.)) for h in HARM[:3]) < P.max() * 10 ** -3.5: return 0.       # with nothing on 1, 2 and 3 it is not the pitch
    h = np.clip(np.round(2 ** (d / 12)), 1, 12); return float(P[np.abs(d - 12 * np.log2(h)) < wide].sum() / max(P.sum(), 1e-9))


def settle(x, loop, m, frac=None, tau=0., semi=0.):
    """a pitch must have the sound on its harmonics. A bass is alike at any short distance, so a ripple passed for its period; two detuned
    voices were averaged to a pitch between the notes. -> the pitch, or a better one: of those the strongest partials can belong to, the one
    with most of the sound on its harmonics, and of equals the highest"""
    L = lines(x, loop); s0 = share(L, m)
    if s0 >= .5: return m
    q, P = L[0], L[1].copy(); C = []; top = P.max(); w = q[1] - q[0]
    for _ in range(8):
        i = int(P.argmax())
        if P[i] < top * .03: break
        z = np.abs(q - q[i]) < .5; c = float((q[z] * L[1][z]).sum() / L[1][z].sum()); C += [c - h for h in HARM[:8]]; P[z] = 0
    if frac is not None: C = [c - e if abs(e) < .45 else c for c in C for e in [(c + frac - tau + .5) % 1 - .5]]      # onto the semitone grid the game plays on
    C = [(share(L, c), c) for c in C if c + semi >= 24 and c >= 24 and odd(x, loop, c) > -24]
    if not C: return m
    b = max(C)[0]; c = max(c for v, c in C if v >= b - .06); return c if b >= max(.45, s0 + .25) else m


def attack(x, loop, r):
    """cents the end of the attack is sharp of the loop (None: not clear). Not every loop is cut to exactly the note"""
    if loop is None or loop < 1500: return None
    a = np.asarray(x[max(640, loop - 9000):loop], float); T = SR / (440 * 2 ** ((r - 69) / 12))
    if len(a) < max(900, 4 * T): return None
    a = a - a.mean(); q = nac(a, int(min(len(a) // 2, T * 1.15 + 3))); lo, hi = int(T / 1.13), int(T * 1.13) + 2; w = q[lo:hi + 1]
    if len(w) < 3: return None
    j = int(w.argmax()) + lo
    if j in (lo, hi) or j + 1 >= len(q) or q[j] < .85: return None
    d = q[j - 1] - 2 * q[j] + q[j + 1]; t = j + (.5 * (q[j - 1] - q[j + 1]) / d if d else 0)
    if len(a) > 6 * T: t, _ = refine(a, None, t)
    return 1200 * math.log2(T / t)


def retune(f):
    """measure the samples of one alt set again and tune them together: the game plays all of them on one semitone grid"""
    import json, os
    d = os.path.dirname(f); m = json.load(open(f)); Z = np.load(os.path.join(d, 'samples.npz')); I = {}; R = []
    for i in m['instruments']:
        for z in i['zones']: I.setdefault(z['s'], []).append((i, z))
    for k, s in m['samples'].items():
        C, b = candidates(Z['s' + k], s['loop']); c = {int(a): n for a, n in s['semis'].items()}; n = sum(c.values()); p = s['pitch']
        if 'frac' not in s: og = p.get('off_grid'); s['frac'] = None if s['root'] is None or og is None else (og / 100 - (s['root'] + (p.get('to_grid') or 0) / -100)) % 1
        R.append((k, s, C, b, s['frac'], n >= 8 and len(c) >= 3))
    t = 0.
    for _ in range(2):
        off = [(choose(C, fr, t) + fr + .5) % 1 - .5 for k, s, C, b, fr, w in R if fr is not None and w and b >= .9 and C]
        t = float(np.median(off)) if len(off) >= 4 else 0.
    n = 0
    for k, s, C, b, fr, w in R:
        old = s['root']; s['like'] = round(b, 3); s['cand'] = [[round(a, 3), round(v, 3), round(o, 2)] for a, v, o in C]; s['tau'] = round(t, 4)
        r = choose(C, fr, t, w) if b >= .55 else None
        if r is not None and fr is not None and b < .9 and w:               # not steady enough to be sure to the cent: the grid is
            e = (r + fr - t + .5) % 1 - .5; r -= e if abs(e) < .35 else 0
        c = attack(Z['s' + k], s['loop'], r) if r is not None and b >= .8 else None; s.pop('attack', None)
        if c is not None and abs(c) > 12:
            s['attack'] = round(c, 1)
            if fr is not None and w:                                        # the game was tuned by ear to the attack rather than the loop
                e = [abs((v + fr - t + .5) % 1 - .5) * 100 for v in (r, r + c / 100)]
                if e[1] + 5 < e[0]: held = [i.get('held') or 0 for i, z in I.get(int(k), []) if i['kind'] != 'drum']; r += c / 100 * (.5 if held and max(held) * SR > 2 * s['loop'] else 1)
        s['root'] = None if r is None else round(r, 4); n += (old is None) != (r is None) or old is not None and abs(old - r) > .3
        if r is None: continue
        for i, z in I.get(int(k), []):
            if old is None:                                                 # its keys were counted from a guessed root of 60
                if i.get('guessed'): z['root'] = s['root']; i['guessed'] = False; i.update({q: round(i[q] + r - 60, 2) for q in ('key_lo', 'key_hi', 'key_mean')})
                continue
            if z.get('root') is not None and abs(z['root'] - old) < .02: z['root'] = s['root']
            if i['kind'] != 'drum' and i.get('key_mean') is not None:
                for q in ('key_lo', 'key_hi', 'key_mean'): i[q] = round(i[q] + r - old, 2)
    m['tau'] = round(t, 4); json.dump(m, open(f + '.new', 'w')); os.replace(f + '.new', f); return os.path.basename(d), len(R), n, t


def audible(x, loop, semi):
    """the pitch of a sound whose loop holds no repeat but itself: the shortest period it nearly repeats after, among those the game
    would play above 37 Hz (`semi`: semitones it is mostly played at). None: it has no pitch"""
    y = steady(x, loop); y = y - y.mean(); top = int(SR / (440 * 2 ** ((26 - semi - 69) / 12)))
    if loop is not None: top = min(top, int(.9 * (len(x) - loop)))
    if len(y) < 200 or not np.abs(y).max() or top < 8: return None
    r = nac(y, top); i = np.arange(3, len(r) - 1); pk = i[(r[i] >= r[i - 1]) & (r[i] > r[i + 1])]
    if not len(pk): return None
    best = r[pk].max()
    if best < .5: return None
    k = int(next(k for k in pk if r[k] >= .9 * best)); d = r[k - 1] - 2 * r[k] + r[k + 1]; t = k + (.5 * (r[k - 1] - r[k + 1]) / d if d else 0); m = midi(refine(x, loop, t)[0]); return m if m < 96 else None   # hiss


def deep(f):
    """correct the samples of one alt set whose pitch would have the game play them below hearing -> [(set, sample)] that changed"""
    import json, os
    d = os.path.dirname(f); m = json.load(open(f)); Z = None; out = []
    for k, s in m['samples'].items():
        if s['root'] is None or s.get('deep'): continue
        c = {int(a): n for a, n in s['semis'].items()}; km = float(np.repeat(list(c), np.minimum(1000, np.maximum(1, list(c.values())))).mean() if c else 0)
        if s['root'] + km >= 26 and s['root'] >= 30: continue
        Z = Z or np.load(os.path.join(d, 'samples.npz')); old = s['root']; r = audible(Z['s' + k].astype(float), s['loop'], km); s['deep'] = old; s['root'] = None if r is None else round(r, 4); s['cand'] = [] if r is None else [[round(r, 3), 1., 0.]]; out.append((os.path.basename(d), int(k)))
        for i in m['instruments']:
            for z in i['zones']:
                if z['s'] != int(k) or z.get('root') is None: continue
                z['root'] = s['root'] if r is not None else 60.
                if i['kind'] != 'drum' and i.get('key_mean') is not None:
                    i['guessed'] = r is None
                    for q in ('key_lo', 'key_hi', 'key_mean'): i[q] = round(i[q] + z['root'] - old, 2)
    if out: json.dump(m, open(f + '.new', 'w')); os.replace(f + '.new', f)
    return out


def settled(f):
    """settle() for all samples of one alt set -> [(set, sample)] that changed"""
    import json, os
    d = os.path.dirname(f); m = json.load(open(f)); Z = np.load(os.path.join(d, 'samples.npz')); out = []
    for k, s in m['samples'].items():
        if s['root'] is None or 'settled' in s: continue
        n = sum(s['semis'].values()); km = sum(int(a) * b for a, b in s['semis'].items()) / max(1, n); old = s['root']; r = settle(Z['s' + k].astype(float), s['loop'], old, s.get('frac'), m.get('tau', 0.), km)
        if abs(r - old) < .05: continue
        s['settled'] = old; s['root'] = round(r, 4); s['cand'] = [[round(r, 3), 1., 0.]]; out.append((os.path.basename(d), int(k)))
        for i in m['instruments']:
            for z in i['zones']:
                if z['s'] != int(k) or z.get('root') is None: continue
                z['root'] = s['root']
                if i['kind'] != 'drum' and i.get('key_mean') is not None:
                    i['guessed'] = False
                    for q in ('key_lo', 'key_hi', 'key_mean'): i[q] = round(i[q] + r - old, 2)
    if out: json.dump(m, open(f + '.new', 'w')); os.replace(f + '.new', f)
    return out


if __name__ == '__main__':                                                  # root.py <alt dir> [workers]
    import glob, os, sys
    from multiprocessing import Pool
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 2) as P:
        for g, a, n, t in P.imap(retune, sorted(glob.glob(os.path.join(sys.argv[1], '*', 'alt.json')))): print(g[:50].ljust(50), a, 'samples,', n, 'moved, grid %+.1f cents' % (100 * t), flush=True)
