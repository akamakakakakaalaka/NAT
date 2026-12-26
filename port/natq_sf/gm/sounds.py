"""sounds.py <roles.pkl> <work dir>: every sound of one driver's games and how the songs use it -> <work>/sounds.pkl, the layout of port/kceo_sf/gm/sounds.py, with u['parts'] (roles.py) and u['drum'] (General MIDI drum keys the kits play it on)
A PSG instrument is one duty (or duty switch, or wave) with one course of loudness: envelope settings that sound alike are one. Noise drums are one per run of NR43 values."""
import sys, os, pickle, collections, math, hashlib, json
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(os.path.dirname(H))); sys.path[:0] = [H, R + '/port/kceo_sf']
from usage import fit_envelope
FPS = 59.7275; DUTY = (.125, .25, .5, .75); SR = 32768


# ---------------------------------------------------------------- the PSG as recordings
def strikes(x, rate, loop):
    """does the loop go back from the faded end to the loud start? Then it strikes the sound again, which the songs avoid by letting go before (or use as a repeat): it is no loop to hold a note on"""
    a, b = loop; w = max(8, int(.03 * rate)); q = lambda i: 20 * np.log10(np.sqrt((x[i:i + w] ** 2).mean()) + 1e-6); return b - a >= 2 * w and q(a) - q(b - w) > 5


def settle(b):
    """a bend course without the rate of the note before, which the timer still holds in the first one or two frames; [] when nothing else moves"""
    b = [float(x) for x in b]
    if len(b) > 2: b[:2] = [b[2]] * 2
    return b if len(b) > 2 and np.ptp(b[:-1]) > .3 else []


def pulse(f, duty, n, sr=SR, ph=0.):
    """band-limited pulse wave of a frequency course f (Hz per sample or one number)"""
    p = ph + np.cumsum(np.full(n, float(f)) if np.isscalar(f) else f) / sr; fm = float(np.max(f)); K = max(1, min(400, int(min(.46 * sr, 16000) / fm))); y = np.zeros(n)
    for k in range(1, K + 1):
        a = 2 / (np.pi * k) * np.sin(np.pi * k * duty)
        if abs(a) > 1e-5: y += a * np.cos(2 * np.pi * k * (p - duty / 2)) * (1 if k < .8 * K else np.cos((k - .8 * K) / (.2 * K + 1) * np.pi / 2))
    return y


def wave(f, cyc, n, sr=SR):
    p = np.cumsum(np.full(n, float(f)) if np.isscalar(f) else f) / sr; c = np.repeat(np.asarray(cyc, float) - np.mean(cyc), 32); C = np.fft.rfft(c) / len(c); fm = float(np.max(f)); K = max(1, min(len(C) - 1, 400, int(min(.46 * sr, 16000) / fm))); y = np.zeros(n)
    for k in range(1, K + 1):
        if abs(C[k]) > 1e-5: y += 2 * abs(C[k]) * np.cos(2 * np.pi * k * p + np.angle(C[k])) * (1 if k < .8 * K else np.cos((k - .8 * K) / (.2 * K + 1) * np.pi / 2))
    return y / 7.5


def noise(nr43, vol, sr=SR, tail=0):
    """a noise drum: the shift register clocked as the registers say frame by frame (ratio, shift << 4, 7-bit pattern << 8), at the volumes of the frames"""
    out = []; reg = 0x7FFF; ph = 0.; cur = 1.
    for q, v in zip(nr43, vol):
        r = q & 7; s = (q >> 4) & 15; w = bool(q >> 8 & 1); f = 524288 / (r or .5) / 2 ** (s + 1); step = f / sr; n = int(sr / FPS); y = np.empty(n)
        for i in range(n):
            left = step; a = 0.; pos = ph
            if step <= 0 or s > 13: y[i] = cur; continue
            while True:
                room = 1 - pos
                if left < room: a += cur * left; pos += left; break
                a += cur * room; left -= room; pos = 0.
                b = (reg ^ (reg >> 1)) & 1; reg = (reg >> 1) | (b << 14)
                if w: reg = (reg & ~0x40) | (b << 6)
                cur = 1. if not reg & 1 else -1.
            ph = pos; y[i] = a / step
        out.append(y * v)
    return np.concatenate(out) if out else np.zeros(16)


def zone(s, key, sr=SR):
    """(recording, rate, root, loop) of a PSG instrument at one key: the attack with its duty switch and pitch slide, then one or more clean cycles to loop
    (four or more where one lasts 29 ms: gax/gm/onefont.py cross-fades loops of 30 ms and up, and finds the right end only if its window holds a whole cycle)"""
    w = s['psg']; f0 = 440 * 2 ** ((key - 69) / 12)
    while f0 * 24 > sr: sr *= 2
    while f0 * 128 < sr and sr > 22050 and s['kind'] == 'wave': sr //= 2
    sl = np.array(w.get('slide') or [0.]); fr = max(w.get('switch', 0), len(sl) if np.abs(sl).max() > .05 else 0); per = sr / f0; m = max(1, int(math.ceil(256 / per))); m *= 4 if per * m > .029 * sr else 1; L = int(round(per * m)); rate = sr * (L / (per * m))
    a = int(math.ceil(fr / FPS * sr / L)) * L; n = a + 2 * L; t = np.arange(n) / sr * FPS; f = rate / L * m * 2 ** (np.interp(t, np.arange(len(sl) + 1), np.append(sl, 0.)) / 12) if a else rate / L * m
    f = np.full(n, rate / L * m) if np.isscalar(f) else f; f[a:] = rate / L * m; ph0 = 1 - (np.cumsum(f)[a - 1] / rate % 1 if a else 0)                        # the looped part starts in step with itself
    def shape(d): return wave(f, w['cyc'], n, rate) if 'cyc' in w else pulse(f, DUTY[d], n, rate)
    y = shape(w.get('duty', 0))
    if w.get('switch'): z = shape(w['duty0']); k = int(w['switch'] / FPS * sr); x = np.clip((np.arange(n) - k + 16) / 32, 0, 1); y = z * (1 - x) + y * x
    del ph0; return (y * .5).astype(np.float32), float(rate), float(key), (a + L if a else 0, a + 2 * L if a else L)


# ---------------------------------------------------------------- courses of loudness
def ring(v, q):
    """a noise drum's own frames: from its first sound to the first silence (what follows is the next hit)"""
    v = np.asarray(v).astype(float); q = np.asarray(q).astype(int); i = np.flatnonzero(v > 0)
    if not len(i): return v[:0], q[:0]
    z = np.flatnonzero(v[i[0]:] == 0); e = i[0] + (z[0] if len(z) else len(v) - i[0]); return v[i[0]:e], q[i[0]:e]


def runs(q): return [int(x) for i, x in enumerate(q) if i == 0 or q[i - 1] != x]


def level(tr, L):
    """loudness of a note in dB under its top, frame by frame while held"""
    v = np.asarray(tr[:L], float); i = int(np.flatnonzero(v)[0]) if v.any() else 0; v = v[i:] if i <= 2 else v; m = v.max() if len(v) else 0
    return 20 * np.log10(np.maximum(v, m * .02) / m) if m > 0 else np.zeros(0)


def fit_loop(x, a, b, P):
    """loop end moved by less than a wave to where the recording runs on most smoothly from there to the loop start"""
    if b - a < 32: return None
    if not P or b - a < P: return a, b
    w = int(max(24, min(1.5 * P, b - a))); f = np.concatenate([x[a:], np.zeros(w)])[:w]; best = None
    for e in range(max(a + int(P * .9), int(b - .55 * P)), min(len(x), int(b + .55 * P)) + 1):
        g = np.concatenate([x[e:], np.zeros(w)])[:w] if e + w <= len(x) else None; h = x[max(0, e - w):e]; k = x[max(0, a - w):a]
        d = float(((g - f) ** 2).mean()) if g is not None else float(((h[-len(k):] - k) ** 2).mean()) if len(k) >= 16 else float((x[min(e, len(x) - 1)] - x[a]) ** 2 + (x[e - 1] - x[max(0, a - 1)] if a else 0) ** 2)
        if best is None or d < best[0]: best = d, e
    return a, best[1]


AT = (0, 2, 4, 8, 14, 22, 34, 50, 80)
def course(T):
    """median loudness at the frames AT over many notes (held at the last value the notes reach), and the release"""
    V = [level(t, L) for t, L in T]; V = [v for v in V if len(v)]; c = []
    for a in AT:
        q = [v[a] for v in V if len(v) > a]; c.append(float(np.median(q)) if len(q) >= max(2, .02 * len(V)) else c[-1] if c else 0.)
    r = [int(np.count_nonzero(np.asarray(t[L:L + 40]))) for t, L in T]; return np.array(c), float(np.median(r)) if r else 0.


def main(rp, W):
    D = pickle.load(open(rp, 'rb')); S = D['songs']; qt = D['kind'] == 'qt'; os.makedirs(W, exist_ok=True); G = collections.defaultdict(list); T0 = {}; NQ = {}
    for i, z in enumerate(D['notes']): T0[z[0]] = min(T0.get(z[0], 1 << 30), z[2])
    # ------------------------------------------------ sound of every note
    tr = lambda z, k: S[z[0]]['traces'][z[k]]; sts = lambda z: dict(S[z[0]]['sts'][z[16]]); cls = {}; groups = collections.defaultdict(list); snd = [None] * len(D['notes'])
    for i, z in enumerate(D['notes']):
        k = z[5].split()[0]
        if k == 'pcm': snd[i] = z[5]; continue
        if k == 'noise':
            v, q = ring(tr(z, 7)[:z[3] if qt else None], tr(z, 9)); r = '-'.join('%x' % x for x in runs(q)[:8])
            if qt: k = 'noise m%s' % sts(z)['macro']; NQ.setdefault(k, collections.Counter())[r] += 1
            else: k = 'noise %d %s' % (z[13], r)
            snd[i] = k; continue
        st = sts(z); e = st.get('env'); e = (e if st.get('envon', True) else 'off') if not qt else (e, st.get('penv')); groups[z[5], e].append(i)
    by = collections.defaultdict(list)
    for (t, e), ix in groups.items():
        pick = sorted(ix, key=lambda i: -D['notes'][i][3])[:max(40, len(ix) // 3)][:400]; c, r = course([(tr(D['notes'][i], 7), D['notes'][i][3]) for i in pick]); p = [tr(D['notes'][i], 8)[:min(24, D['notes'][i][3])].astype(float) / 20 for i in ix[:200]]; n = 24; sl = []
        for f in range(n):
            q = [x[f] - np.median(x[len(x) // 2:]) for x in p if len(x) > max(6, f)]
            if len(q) < max(2, len(p) // 4): break
            sl.append(float(np.median(q)))
        q = np.array(sl) if qt and e[1] and len(sl) else np.zeros(1); q = q if np.abs(q[:4]).max() > .35 else np.zeros(1); by[t].append((len(ix), c, r, q, ix, e))
    for t, v in by.items():
        v.sort(key=lambda x: -x[0]); C = []
        for n, c, r, q, ix, e in v:
            w = np.array([1.5, 1.5, 1.2, 1, 1, 1, .8, .6, .4]); dist = lambda o: float(np.sqrt((w * (np.clip(c, -24, 0) - np.clip(o[1], -24, 0)) ** 2).sum() / w.sum())) + .12 * abs(r - o[2]) + 3 * float(np.abs(np.resize(np.append(q, np.zeros(24)), 24)[:6] - np.resize(np.append(o[3], np.zeros(24)), 24)[:6]).max())
            b = min(C, key=dist) if C else None
            if b is not None and dist(b) < 2.6: b[4] += ix; b[0] += n
            else: C.append([n, c, r, q, list(ix), e])
        C.sort(key=lambda x: -x[0]); tot = sum(x[0] for x in C); keep = [x for x in C if x[0] >= max(40, .01 * tot)][:9] or C[:1]
        for x in C:
            if not any(x is y for y in keep): b = min(keep, key=lambda o: np.abs(np.clip(x[1], -24, 0) - np.clip(o[1], -24, 0)).mean() + 3 * np.abs(x[3][:1] - o[3][:1]).max()); b[4] += x[4]
        for j, x in enumerate(keep):
            nm = '%s e%d' % (t, j); G[nm] = dict(slide=x[3].tolist() if np.abs(x[3]).max() > 0 else None, tuple=x[5])
            for i in x[4]: snd[i] = nm
    # ------------------------------------------------ usage
    U = collections.defaultdict(lambda: dict(n=0, songs=set(), keys=collections.Counter(), dur=[], gate=[], role=collections.Counter(), parts=collections.Counter(), drum=collections.Counter(), grid=np.zeros(16), also=collections.Counter(), vt=[], ft=[], vib=0, slur=0, tail=[], per=collections.Counter(), win=collections.Counter(), lev=[])); seen = collections.defaultdict(set)
    for i, z in enumerate(D['notes']):
        k = snd[i]; u = U[k]; s = S[z[0]]; m = z[4]; st = sts(z)
        if z[1] >= 4 or (qt and z[5].startswith('pcm')): m += D['pcm'][z[5][4:]]['root']
        u['n'] += 1; u['songs'].add(z[0]); u['per'][s['game']] += 1; seen[z[0]].add(k); u['dur'].append(z[3]); u['gate'].append(z[3]); u['keys'][round(m * 4) / 4] += 1; u['parts']['drum' if z[15] or z[1] == 3 else z[17] or 'short'] += 1
        if z[15]: u['drum'][z[13]] += 1
        g = z[12] / 24 if z[12] is not None else (z[2] - T0[z[0]]) / s['bt'] * 4 if s['bt'] else None
        if g is not None: u['grid'][int(round(g)) % 16] += 1
        if z[17]: u['role']['n'] += 1; u['role']['bass'] += z[17] == 'bass'; u['role']['top'] += z[17] in ('lead', 'arpeggio'); u['role']['poly'] += z[17] in ('chords', 'harmony', 'pad')
        vb = st.get('vib'); u['vib'] += bool(vb and any(vb)); u['win'][z[14]] += 1; u['lev'].append(z[6])
        if len(u['vt']) < 600 or z[3] > 40 and len(u['vt']) < 900: v = tr(z, 7); j = int(np.flatnonzero(v)[0]) if v.any() and v[0] == 0 else 0; u['vt'].append((v[j:].astype(float).tolist(), max(1, z[3] - j))); u['tail'].append(int(np.count_nonzero(v[z[3]:]))); on = np.flatnonzero(v[j:z[3]] == 0); u['ft'].append((tr(z, 8)[:j + on[0] if len(on) else z[3]].astype(float) / 20).tolist())                  # the rate means nothing once the recording has stopped
    for si, q in seen.items():
        for k in q: U[k]['also'].update(x for x in q if x != k)
    out = []
    def med(T, least=3):
        n = sorted(map(len, T)); L = n[max(0, len(n) - max(least, len(n) // 10))] if len(n) >= least else n[-1]; return [float(np.median([t[i] for t in T if len(t) > i])) for i in range(min(L, 180))]
    for k, u in U.items():
        kind = k.split()[0]; s = dict(kind=kind, key=k, cut=False, note_shift=0, tuning=0, u=u, ids=dict(u['per'])); kmed = float(np.median(np.repeat(list(u['keys']), list(u['keys'].values())))) if u['keys'] else 60.
        if kind == 'pcm':
            p = D['pcm'][k[4:]]; pcm = p['pcm'].astype(np.float32) / 128; loop = p['loop']; isdrum = sum(u['drum'].values()) > .5 * u['n']; many = len([1 for a, b in u['keys'].items() if b >= max(2, .01 * u['n'])])
            if qt:
                w = [(c, x) for x, c in u['win'].items() if x and x[1] > x[2]]; T = (p['size'] - 58) * 994 // 1000               # window in percent of the length the driver plays: end, and where it goes back to
                if w and sum(c for c, x in w) > .25 * u['n']: x = max(w)[1]; loop = fit_loop(pcm, int(T * x[2] / 100), min(len(pcm), int(T * x[1] / 100)), p['rate'] / (440 * 2 ** ((p['midi'] - 69) / 12)) if p['midi'] and p['clear'] > .5 else 0)
            s.update(pcm=pcm, rate=p['rate'], loop=loop, pitched=not isdrum and p['midi'] is not None and (p['clear'] > .7 and (many >= 3 or loop is not None or p.get('tonal', False)) or many >= 6), root=float(p['root']), nominal=float(p['nominal']), midi=p['midi'], clear=p['clear'], at=p['at'])
            if not s['pitched']: s['root'] = 60. - float(np.median(np.repeat([m for m in u['keys']], list(u['keys'].values())))) + p['root']          # 60 plays it as the songs do
            if loop is not None and strikes(pcm, p['rate'], loop): s['loop'] = None
            if p.get('zones') and s['pitched']:                                                                    # an instrument of several recordings: all of them, with the keys they sound at
                s['zones'] = []; s['root0'] = s['root']
                for h, r, a, b in p['zones']: q = D['pcm'][h]; x = q['pcm'].astype(np.float32) / 128; s['zones'].append(dict(pcm=x, rate=q['rate'], root=float(r), loop=None if q['loop'] is None or strikes(x, q['rate'], q['loop']) else q['loop'], lo=a, hi=b))
        elif kind == 'noise':
            nz = [i for i in range(len(D['notes'])) if snd[i] == k]; R = [ring(tr(D['notes'][i], 7)[:D['notes'][i][3] if qt else None], tr(D['notes'][i], 9)) for i in nz[:3000]]
            if qt:                                                                          # a macro's usual run of registers; single frames of the hit before it are left out
                c = collections.Counter({r: n * (1 + 2 * r.count('-')) for r, n in NQ[k].items()}).most_common(1)[0][0]; R = [r for r in R if '-'.join('%x' % x for x in runs(r[1])[:8]) == c]
            v, q = max(R, key=lambda r: len(r[0])); y = noise(q[:150], v[:150] / v.max()) * .5; w = min(64, len(y) // 8); y[-w:] *= np.linspace(1, 0, w); s.update(pcm=y.astype(np.float32), rate=float(SR), loop=None, pitched=False, root=60., nr43=q[:40].tolist())
        else:
            t = k.split()[1]; g = G[k]
            if kind == 'wave': psg = dict(cyc=list(D['wav'][t]['cyc']))
            else: a, _, b = t.partition('>'); psg = dict(duty=int(a)) if not b else dict(duty0=int(a), duty=int(b.split('@')[0]), switch=int(b.split('@')[1]))
            if g['slide']: psg['slide'] = g['slide']
            s.update(psg=psg, pitched=True, tuple=g['tuple']); y, r, root, loop = zone(s, round(kmed)); s.update(pcm=y, rate=r, root=root, loop=loop)
        out.append(s)
    out.sort(key=lambda s: ({'pcm': 0, 'pulse': 1, 'wave': 2, 'noise': 3}[s['kind']], -s['u']['n']))
    for i, s in enumerate(out):
        u = s['u']; T = [t for t, _ in u['vt']]; ds = [d for _, d in u['vt']]; s['id'] = i; s['env'] = fit_envelope(T, ds, [t[d:d + 12] for t, d in zip(T, ds)]) if T else {}; s['env']['course'] = course(list(zip(T, ds)))[0].round(1).tolist()
        top = [np.array(t, float) / max(1e-9, max(t)) for t in T if t and max(t) > 0]; s['vol'] = med(top) if top and s['kind'] != 'noise' else [1.]; f = [x for x in u['ft'] if x]; s['bend'] = settle(med(f)) if f and s['kind'] == 'pcm' else []; s['vib'] = None
        s['tail'] = float(np.median(u['tail'])) if u['tail'] else 0.; s['sec'] = len(s['pcm']) / s['rate']; u['vibshare'] = u['vib'] / u['n']; u['level'] = float(np.median(u['lev']))
        for k in ('vt', 'ft', 'vib', 'tail', 'lev'): del u[k]
        u['songs'] = len(u['songs']); u['also'] = u['also'].most_common(40); u['dur'] = u['dur'][:3000]; u['gate'] = u['gate'][:3000]; u['win'] = dict(u['win'])
    pickle.dump(out, open(W + '/sounds.pkl', 'wb')); print(W, len(out), 'sounds', dict(collections.Counter(s['kind'] for s in out)), 'pitched pcm', sum(s['pitched'] for s in out if s['kind'] == 'pcm'), '; over 3 s:', [(s['id'], round(s['sec'], 1), bool(s['loop'])) for s in out if s['sec'] > 3])


if __name__ == '__main__': main(*sys.argv[1:3])
