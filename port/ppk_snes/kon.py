#!/usr/bin/env python3
"""The songs of the Konami SNES games on this driver as music: notes with their sounds and every driver setting, on bars, with chords and the job of each voice.

  Game(i)             the samples and instruments of one set
  Model(g, j)         song j of it: v[voice] = [note], nb bars of bt ticks (48 a quarter), loop (bar), fq (seconds a quarter), ch (a chord a beat), key, scale
note: t, e (ticks), key (the midi pitch it is heard at), drum (kind or None), st (the driver's settings), vel, len, gate

KON names the work directory with songs/<set>.pkl (the driver's events) and snes/ten/snes/<set>.pkl (the samples: root, kind, overtones)."""
import os, sys, pickle, hashlib, collections, bisect, functools, struct
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), 'nick_natsume')]
import clock, voice, music as M
W = os.environ.get('KON', '.')
STAT = ('inst', 'pan', 'tvol', 'vib', 'rnd', 'echo', 'rel', 'env', 'port', 'pen', 'det', 'tr')
PITCH = 71.217                # 12 log2(pitch register / 1000h) = key + tuning - PITCH
# the octave (or octave and fifth) the recogniser heard too low, by the first six letters of the sample's name; checked by overtones and by how the notes fit the other voices
OCT = {**{h: 12 for h in 'c28757 5816ba 7a59b1 e1b090 0abe16 677338 6a7eb6 9bb1da 799236 03ecca fa18eb 947208'.split()}, 'deaacf': 19, '98ead5': 19}
KIND = dict(kick='K', snare='S', tom='T', hat='H', cym='C', perc='P')


def brr_len(m, a):
    n = 0
    while a + 9 * n + 9 <= 0x10000:
        n += 1
        if m[a + 9 * n - 9] & 1: return n
    return 0


def sample(m, srcn, d=0x400):
    """(hash, raw BRR, loop block or -1) of a directory entry"""
    sa, lo = struct.unpack_from('<HH', m, d + 4 * srcn); n = brr_len(m, sa)
    if not 0 < n <= 7000: return None
    raw = bytes(m[sa:sa + 9 * n]); lp = raw[-9] & 2; lb = (lo - sa) // 9 if lp and sa <= lo < sa + 9 * n and (lo - sa) % 9 == 0 else (-2 if lp else -1)
    return hashlib.sha1(raw + bytes([lb & 255, lb >> 8 & 255])).hexdigest()[:14], raw, lb


def record(m, D, inst, I=None):
    """the 7 bytes of an instrument ('c3' common, 'b3' bank, 'd60' drum key, 's2' what voice 2 was set to when the file was made)"""
    n = int(inst[1:])
    if inst[0] == 's': return I[n]
    if inst[0] == 'c': o = D['inst'] + 7 * n
    elif inst[0] == 'd': o = D['drum'] + 7 * n
    elif 'bankt' not in D: o = D['inst'] + 7 * (n + D['ncom'])
    else: y = m[D['bankv']]; o = (m[D['bankt'] + y] | m[D['bankt'] + y + 1] << 8) + 7 * n
    return tuple(m[o:o + 7])
def tuning(r): return r[1] - 256 * (r[1] > 127) + (r[2] - 256 * (r[2] > 127)) / 256


class Game:
    def __init__(self, i):
        self.i = i; self.songs = pickle.load(open('%s/songs/%d.pkl' % (W, i), 'rb')); p = '%s/p/work/ten/snes/%d.pkl' % (W, i); self.S = pickle.load(open(p, 'rb')) if os.path.exists(p) else {}; self.raw = {}; self.m = {}; self.V = voice.Sounds(self.raw); self.dk = {}
    def sound(self, s, inst):
        """-> dict(h sample, rec, tune)"""
        k = (id(s), inst)
        if k in self.m: return self.m[k]
        r = record(s['m'], s['D'], inst, s.get('init')); q = sample(s['m'], r[0], s['dsp'][0x5d] << 8); o = None
        if q: o = dict(h=q[0], rec=tuple(r), tune=tuning(r), fine=r[2], brr=self.raw.setdefault(q[0], q[1:]))
        self.m[k] = o; return o
    def hit(self, x, n):
        """numbers and kind of a drum note"""
        p = int(round(n['pitch'] + x['tune'] - PITCH)); e = n['env'] or (None, None); a = (x['rec'][3] if e[0] is None else e[0], x['rec'][4] if e[1] is None else e[1]); k = (x['h'], p, a)
        if k not in self.dk:
            s = self.S[x['h']]; d = self.V.drum(*k); d = d and dict(d); far = abs(p - 12 * np.log2(max(1, s['med']) / 4096)); self.dk[k] = (kind(s['P'], d, max(.3, 1 - far / 12)), d)
        return self.dk[k]
    def __getstate__(self): d = dict(self.__dict__); d['m'] = {}; return d
    def info(self, h):
        c = self.__dict__.setdefault('ic', {})
        if h not in c: c[h] = self._info(h)
        return c[h]
    def _info(self, h):
        """what a sample is: dict(root, drum kind or None, gm program, family, sus (holds), P)"""
        s = self.S.get(h)
        if s is None: return None
        P = s['P']; d = float(P[128:].sum()); dr = (d > .5 and not (s['pitched'] and s['lv'][4] > -6)) or not s['pitched']; kd = int(P[128:].argmax()); gm = int(P[:128].argmax()); return dict(root=s['m0'] + OCT.get(h[:6], 0), isdrum=dr, drumi=kd, gm=gm, pd=d, pitched=s['pitched'], lv=s['lv'], loop=s['loop'], s=s)


def grid(c):
    """quarter, beats, first bar line of a clock.one song, in its own ticks"""
    if c is None: return None
    V = [[n for n in v if n['L'] < 250 or len(v) > 30 and n['vel']] for i, v in enumerate(c['V'])]; on = [(n['T'], n['L'], v, n) for v, N in enumerate(V) if v not in c['own'] for n in N]
    if len(on) < 8: return None
    T = np.array([x[0] for x in on]); W_ = np.array([min(2., (x[1] / 12) ** .5) for x in on]); r = float(np.median([x for _, x in c['rate']])) if c['rate'] else 50.; lo = T.min(); hi = c['end']; best = None; L = [(b - a, a) for a, b, v in c['loops'] if v not in c['own'] and b - a > 0]; big = max([x for x, _ in L], default=0); st = collections.Counter(a for x, a in L if x == big)
    at = collections.defaultdict(set); [at[n['T']].add((v, n['raw'] if n['perc'] else n['inst'])) for _, _, v, n in on]; ev = sorted(at); k = 1 if r < 115 else 2 if r < 160 else 4
    for q0, pr in ((24, .3), (18, 0), (36, 0), (48, .05), (12, -.1), (32, -.05), (16, -.15), (20, -.2), (30, -.2)):
        q = q0 * k; bpm = 60 * r / q
        if not 52 <= bpm <= 225: continue
        for beats in (4, 3):
            B = q * beats; F = np.bincount(T % B, weights=W_, minlength=B); F = F / W_.sum(); G = F + .6 * (np.roll(F, 1) + np.roll(F, -1)) * (q >= 24)
            h = [len(at[t] & at.get(t + B, set())) / len(at[t]) for t in ev[::max(1, len(ev) // 500)] if t + B < hi]; rep = float(np.mean(h)) if h else 0
            cand = {(a % B) for a in st} | {int(lo) % B} | {int(x) for x in np.argsort(-G)[:12]}; top = None
            for o in cand:
                A = np.roll(G, -o); s16 = A[::q // 4].sum() if q % 4 == 0 else 0; s6 = A[::q // 6].sum() if q % 6 == 0 else 0; tri = s6 > s16 + .04 or not s16; f = max(s16, s6); bt = A[::q].sum(); s = .9 * f + .45 * bt + .9 * A[0] + .3 * A[2 * q if beats == 4 else 0] + (.45 * st[next((a for a in st if (a - o) % B == 0), 0)] / max(1, sum(st.values())) if any((a - o) % B == 0 for a in st) else 0) + (.12 if (lo - o) % B == 0 else 0)
                if top is None or s > top[0]: top = (float(s), o, bool(tri), float(f))
            sq = (.3 if big % B == 0 else -.3) + (.15 if big % (4 * B) == 0 else 0) if big else 0; sc = top[0] + .9 * rep + sq + pr - .5 * abs(np.log2(bpm / 125)) - (.2 if beats == 3 else 0)
            if best is None or sc > best[0]: best = (sc, q, beats, top[1], top[2], top[3], rep, bpm)
    return best and dict(score=best[0], q=best[1], beats=best[2], first=best[3], tri=best[4], fit=best[5], rep=best[6], bpm=best[7], big=big, ls=st.most_common(1)[0][0] if st else None)


def s8(x): return x - 256 if x > 127 else x
def lev(n, x):
    """loudness of a note, 0..1, as the driver's curve sees it (roughly linear in dB there)"""
    v = max(0, min(127, n['vel'] + n['lv'])); w = v * (n['tvol'] if n['tvol'] is not None else 255) / 256 - x['rec'][6]; return max(0., w / 127)
GROUP = dict(K=(35, 36), S=(37, 38, 39, 40), T=(41, 43, 45, 47, 48, 50), H=(42, 44, 54, 69, 70, 82), C=(46, 49, 51, 52, 53, 55, 57, 59))
def kind(P, h, near=1.):
    """K kick, S snare or clap, T tom, H closed or pedal hat, C cymbal or open hat, P other: what the hit measures like (h), and what the recogniser hears in the sample (P, worth `near`: less when played far from its usual pitch)"""
    P = P[128:]; q = {g: float(sum(P[k] for k in K)) for g, K in GROUP.items()}; q['P'] = max(0., float(P.sum()) - sum(q.values())); z = sum(q.values()) + .05; q = {k: near * v / z for k, v in q.items()}
    if h:
        q[h['k']] = q.get(h['k'], 0) + .55
        if h['hi'] > .5 and h['mid'] > 2200: q['S'] -= .5; q['K'] -= .6; q['T'] -= .5
        if h['lo'] > .6: q['C'] -= .6; q['H'] -= .6; q['S'] -= .3
        if h['lo'] > .6 and h['mid'] < 130: q['K'] += .4
        if h['hi'] > .5 and h['mid'] > 2200: q['C' if h['ln'] > .2 else 'H'] += .35
        if h['ln'] < .14: q['C'] -= .35
    return max(q, key=q.get)


class Model:
    """song j of a game on bars"""
    def __init__(self, G, j, c=None, g=None):
        s = G.songs[j]; c = c or clock.one(s); g = g or grid(c); self.G = G; self.game = G.i; self.n = j; self.title = os.path.basename(s['f'])[:-4]; self.c, self.g, self.s = c, g, s; self.v = {}; self.ok = bool(g)
        if not g: return
        k = 48 / g['q']; B = g['q'] * g['beats']; self.beats = g['beats']; self.bt = 48 * g['beats']; lp = [(b, a) for a, b, v in c['loops'] if v not in c['own'] and b - a == g['big']]; end = min([b for b, a in lp], default=c['end']); self.rate = float(np.median([x for _, x in c['rate']])) if c['rate'] else 50.; self.fq = g['q'] / self.rate
        f = g['first']; lo = min(c['first'], 0); f = f - B * int(np.ceil((f - lo) / B - 1e-9)) if f > lo + B // 2 else f; self.first = f                # the first bar line at or before the first note (a short pickup stays outside)
        end = max(b for b, a in lp) if lp else c['end']; self.nb = max(1, int(np.ceil((end - f) / B - .02))); self.loop = int(round((min(a for b, a in lp) - f) / B)) if lp else None; gr = (12, 16, 6) if g['tri'] else (12, 6)
        mv = (abs(struct.unpack_from('b', s['dsp'], 0x0c)[0]), abs(struct.unpack_from('b', s['dsp'], 0x1c)[0])); self.mvol = max(1, max(mv)); self.echo = self.ech()
        for v, N in enumerate(c['V']):
            o = []
            for n in N:
                if n['inst'] is None: continue
                x = G.sound(s, n['inst']); i = x and G.info(x['h'])
                if not i: continue
                t, e = (n['T'] - f) * k, (n['T'] - f + min(n['G'], n['L'])) * k
                if t < -2 or n['T'] >= end or not lev(n, x): continue
                if n['perc'] and n['pitch'] >= 96: n = dict(n, pitch=n['pitch'] - 96)                          # a transposition of 96 wraps to none (Biker Mice, Staff)
                key = i['root'] + n['pitch'] + x['tune'] - PITCH; dr = dn = None
                if i['isdrum'] or n['perc']: dr, dn = G.hit(x, n)
                o.append(dict(t=float(t), e=float(max(e, t + 1)), key=int(round(key)) if not dr else n['raw'] if n['perc'] else 1000 + int(n['pitch'] + .5), true=key, drum=dr, h=x['h'], snd=x, lev=lev(n, x), len=n['L'] * k, n=n, sl=n.get('slide'), hit=dn))
            if o: self.v[v] = o
        pit = [(x['t'], x['e'], x['key'], .3 + x['lev']) for v in self.v.values() for x in v if not x['drum']]; self.key = M.key_of(pit) if pit else (0, False); self.scale = {(self.key[0] + i) % 12 for i in (M.MINOR if self.key[1] else M.MAJOR)}
        self.ch = M.chords(pit, max(1, self.nb * self.beats), beats=self.beats, scale=self.scale)
    def chord(self, t): return self.ch[max(0, min(len(self.ch) - 1, int((t + 1e-6) // 48)))]
    def ech(self):
        d = self.s['dsp']; b = lambda a: struct.unpack_from('b', d, a)[0]; x = dict(edl=d[0x7d] & 15, efb=b(0x0d), evl=b(0x2c), evr=b(0x3c), eon=d[0x4d], fir=[b(0x0f + 16 * i) for i in range(8)])
        for V in self.s['V']:
            for e in V:
                if e['k'] == 'c' and e['c'] == 0xF4 and len(e['x']) == 3: x.update(eon=e['x'][0], evl=s8(e['x'][1]), evr=s8(e['x'][2]))
                if e['k'] == 'c' and e['c'] == 0xF5 and len(e['x']) >= 2: x.update(edl=e['x'][0] & 15, efb=s8(e['x'][1]))
        return x
    def name(self): return '%d:%d %s' % (self.game, self.n, self.title)


if __name__ == '__main__':
    for i in map(int, sys.argv[1:]):
        G = Game(i)
        for j, s in enumerate(G.songs):
            if 'V' not in s: continue
            c = clock.one(s); g = c and grid(c)
            if g: print(i, j, s['f'].split('/')[-1][:34].ljust(34), 'q%d x%d first %d %s fit %.2f rep %.2f bpm %.0f loop %s %.2f bars @%s' % (g['q'], g['beats'], g['first'], 'tri' if g['tri'] else '   ', g['fit'], g['rep'], g['bpm'], g['big'], g['big'] / g['q'] / g['beats'], None if g['ls'] is None else round((g['ls'] - g['first']) / g['q'] / g['beats'], 2)))
