#!/usr/bin/env python3
"""The DS songs in bars: load(folder of 2SF sets) -> {id: Song}. Notes come from the sequence data (sdat.py); drums, tune, bass and backing are told apart from the notes themselves."""
import glob, collections, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdat, music as M

GAMES = {'VI': 'Nicktoons - Battle for Volcano Island', 'TB': 'Nicktoons - Attack of the Toybots', 'GD': 'SpongeBob SquarePants Featuring Nicktoons - Globs of Doom'}
FULL = {'VI': 'Nicktoons: Battle for Volcano Island', 'TB': 'Nicktoons: Attack of the Toybots', 'GD': 'SpongeBob SquarePants featuring Nicktoons: Globs of Doom'}

class Song:
    def __init__(self, game, s, i):
        r = s.seq(i); self.id = '%s %s' % (game, r['name'].replace('BGM_', '')); self.game, self.name, self.r = game, r['name'], r; b = s.bank(r['bank']); self.loop = r['loop']; self.bpm = max(set(t[1] for t in r['tempo']), key=lambda v: sum((r['tempo'][k + 1][0] if k + 1 < len(r['tempo']) else r['end']) - t[0] for k, t in enumerate(r['tempo']) if t[1] == v))
        N = [n for n in r['notes'] if n['len'] > 0]; by = collections.defaultdict(list)
        for n in N: by[(n['trk'], n['prog'])].append(n)
        self.parts = {}; self.drums = []; off = min([x['t'] for x in N] or [0]); off = off if off < 4 else 1 if self.loop == 1 else 0; self.off = off
        for (t, p), v in sorted(by.items()):
            rg = b['prog'].get(p, []); one = np.mean([x[0] == x[1] for x in rg]) if rg else 0; dr = p >= 120 or (len(rg) >= 5 and one > .7)
            for n in v:
                x = dict(t=n['t'] - off, e=n['t'] - off + n['len'], key=n['key'], vel=n['vel'] / 127, vol=n['vol'] / 127 * n['exp'] / 127, trk=t, prog=p, pan=n['pan'], bend=n.get('bends', []), sec=n['sec'])
                if dr: self.drums.append(x)
                else:
                    q = self.parts.setdefault((t, p), []); 
                    if n['tie'] and q and q[-1]['e'] >= x['t'] - 1 and q[-1]['key'] == x['key']: q[-1]['e'] = x['e']; continue
                    q.append(x)
        self.end = r['end'] - off - (1 if self.loop == 1 and r['end'] % 48 == 1 else 0); self.end = round(self.end / 24) * 24 if abs(self.end - round(self.end / 24) * 24) <= 2 else self.end
        ls = max(0, (self.loop or 0) - off); self.ls = round(ls / 24) * 24 if abs(ls - round(ls / 24) * 24) <= 2 else ls

    def meter(self):
        """beats a bar by how well a bar repeats the next, triplet feel by the off-beats"""
        on = collections.defaultdict(set); al = []
        for x in self.drums: on[round(x['t'] / 6) * 6].add(('d', x['key'])); al.append(x['t'])
        for k, v in self.parts.items():
            for x in v: on[round(x['t'] / 6) * 6].add(k); al.append(x['t'])
        def rep(B):
            h = [len(on[t] & on.get(t + B, set())) / len(on[t]) for t in on if t + B < self.end]; return np.mean(h) if h else 0
        r = {n: rep(48 * n) for n in (3, 4)}; al = np.array(al) % 48; f = lambda g: np.mean([min(abs(a - q) for q in g) <= 2 for a in al]); return r, dict(six=f((0, 12, 24, 36, 48)), tri=f((0, 16, 32, 48)), tri6=f((0, 8, 16, 24, 32, 40, 48)))


def top(v, tol=3):
    """the upper line of a part: highest of the notes that start together, cut at the next start"""
    d = {}
    for x in sorted(v, key=lambda x: x['t']):
        k = next((q for q in d if abs(q - x['t']) <= tol), x['t'])
        if k not in d or x['key'] > d[k]['key']: d[k] = dict(x, t=k)
    o = [d[k] for k in sorted(d)]
    for a, b in zip(o, o[1:]): a['e'] = min(a['e'], b['t'])
    return o


class Read:
    """a DS song in bars of 4: chords, key, bass part, features and tune score of every part in every bar"""
    def __init__(self, s, lead=None):
        lead = int(s.ls % 192) if lead is None else lead; lead = 0 if lead < 6 or lead > 186 else lead          # the loop point stands on a bar line: what is left over is the pickup
        self.s = s; self.id = s.id; self.bt = 192; self.lead = lead                    # lead: ticks before the first bar line
        self.nb = max(1, int(np.ceil((s.end - lead - 6) / 192))); P = {k: [dict(x, t=x['t'] - lead, e=x['e'] - lead) for x in v] for k, v in s.parts.items()}; self.P = P; self.D = [dict(x, t=x['t'] - lead, e=x['e'] - lead) for x in s.drums]
        pit = [(x['t'], x['e'], x['key'], (x['vel'] * x['vol']) ** .5) for v in P.values() for x in v]; self.key = M.key_of(pit); self.scale = {(self.key[0] + i) % 12 for i in (M.MINOR if self.key[1] else M.MAJOR)}
        self.ch = M.chords(pit, self.nb * 4, scale=self.scale); self.F = {}
        for k, v in P.items():
            T = top(v); f = []
            for b in range(self.nb):
                q = [x for x in T if b * 192 - 4 <= x['t'] < b * 192 + 188]; raw = [x for x in v if b * 192 - 4 <= x['t'] < b * 192 + 188]
                if not q: f.append(None); continue
                p = np.array([x['key'] for x in q]); t = np.array([x['t'] for x in q]); f.append(dict(n=len(q), poly=len(raw) / len(q), med=float(np.median(p)), kinds=len(set(p.tolist())), step=float(np.mean(np.abs(np.diff(p)) <= 4)) if len(p) > 1 else 0., rep=float(np.mean(np.diff(p) == 0)) if len(p) > 1 else 0., even=float(np.std(np.diff(t))) if len(t) > 2 else 99., gap=float(np.median(np.diff(t))) if len(t) > 1 else 192., ln=float(np.mean([x['e'] - x['t'] for x in q])), loud=float(np.mean([x['vel'] * x['vol'] for x in q])), low=float(p.min())))
            self.F[k] = f
        self.bass = max(P, key=lambda k: sum((1 if self.F[k][b] and self.F[k][b]['med'] <= min(g[b]['med'] for g in self.F.values() if g[b]) + .1 and self.F[k][b]['med'] < 57 else 0) * self.F[k][b]['n'] ** .3 if self.F[k][b] else 0 for b in range(self.nb))) if P else None

    def tune(self, k, b):
        """how much part k sounds like the tune in bar b"""
        f = self.F[k][b]
        if f is None or k == self.bass: return -1.
        s = 1.2 * min(1, f['loud'] / .6) + .7 * min(1, max(0, (f['med'] - 52) / 20)) - max(0, f['med'] - 92) * .05
        s += .5 * f['step'] + .35 * min(1, f['kinds'] / 4) - .8 * max(0, f['rep'] - .35) - .5 * min(1, f['poly'] - 1)
        if f['gap'] <= 26 and f['even'] < 3 and f['n'] >= 10: s -= .7                 # an even run of sixteenths: a figure, not a tune
        if f['n'] <= 1: s -= .5
        elif f['n'] <= 2 and f['ln'] > 80: s -= .3
        return s


    def path(self, step=2, stay=.45, least=.9):
        """the part with the tune in every block of `step` bars (None: no tune), by a Viterbi search that dislikes changes"""
        K = [k for k in self.P if k != self.bass] + [None]; n = -(-self.nb // step); X = np.zeros((n, len(K)))
        for i in range(n):
            for j, k in enumerate(K):
                v = [self.tune(k, b) if self.F[k][b] else 0. for b in range(i * step, min(self.nb, i * step + step))] if k else [least]; X[i, j] = np.mean(v)
        D = X[0].copy(); P = np.zeros((n, len(K)), int)
        for i in range(1, n): j = int(D.argmax()); c = stay * (.6 if i * step % 4 == 0 else 1); s = D >= D[j] - c; P[i] = np.where(s, np.arange(len(K)), j); D = np.where(s, D, D[j] - c) + X[i]
        o = [int(D.argmax())]
        for i in range(n - 1, 0, -1): o.append(P[i][o[-1]])
        return [K[j] for j in o[::-1]]


def load(root):
    O = {}
    for g, d in GAMES.items():
        s = sdat.load(glob.glob(os.path.join(root, d, '*.2sflib'))[0])
        for i, a in enumerate(s.info['seq']):
            if a: x = Song(g, s, i); O[x.id] = x
    return O


if __name__ == '__main__':
    ch = '.123456789abcdefghijklmnopqrstuvwxyz'
    if len(sys.argv) > 2:
        for k, s in load(sys.argv[1]).items():
            if not k.startswith(sys.argv[2]): continue
            r = Read(s); nb = r.nb; print('== %s bpm %d %s%s bars %d loop@%g lead %d' % (k, s.bpm, M.NAMES[r.key[0]], 'm' if r.key[1] else '', nb, (s.ls - r.lead) / 192, r.lead)); out = []; last = None
            for b in range(nb):
                c = [M.cname(r.ch[b * 4 + i]) for i in range(4)]; c = [x for i, x in enumerate(c) if i == 0 or x != c[i - 1]]; q = ' '.join(c); out.append('%' if q == last else q); last = q
            print('  ch ' + '|'.join(out)); ps = sorted(r.P, key=lambda p: -np.median([x['key'] for x in r.P[p]])); L = {p: chr(65 + i) for i, p in enumerate(ps)}; L[None] = '.'
            for p in ps:
                F = r.F[p]; t = [r.tune(p, b) for b in range(nb) if F[b]]; f = [x for x in F if x]
                if f: print('  %s %3d m%2.0f v%.1f s%.1f%s|%s|' % (L[p], p[1], np.median([x['key'] for x in r.P[p]]), np.mean([x['loud'] for x in f]), np.mean(t), 'B' if p == r.bass else 'p' if np.mean([x['poly'] for x in f]) > 1.3 else ' ', ' '.join(''.join(ch[min(35, x['n'])] if x else '.' for x in F[i:i + 4]) for i in range(0, nb, 4))))
            print('  TUNE            |%s|' % ' '.join(''.join(L[r.path()[b // 2]] for b in range(i, min(nb, i + 4))) for i in range(0, nb, 4)))
            print('  drums           |%s|' % ' '.join(''.join(ch[min(35, sum(1 for x in r.D if b * 192 - 4 <= x['t'] < b * 192 + 188))] for b in range(i, min(nb, i + 4))) for i in range(0, nb, 4)))
        sys.exit()
    for k, s in load(sys.argv[1]).items():
        r, f = s.meter(); print('%-16s bpm %3d off %2d end %6d = %6.2f bars of 4, loop %5d  rep3 %.2f rep4 %.2f  six %.2f tri %.2f/%.2f  parts %d drums %d' % (k, s.bpm, s.off, s.end, s.end / 192, s.ls, r[3], r[4], f['six'], f['tri'], f['tri6'], len(s.parts), len(s.drums)))
