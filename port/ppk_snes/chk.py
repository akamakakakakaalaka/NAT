#!/usr/bin/env python3
"""chk.py <dir with built.pkl> [game ...]: every SPC file against its plan, on the sound chip.

  keys    share of the planned notes that the chip starts at the planned time (within 22 ms), over the whole song and the repeat      extra  notes that start without being planned
  sample  the planned sample      pitch  within 10 cents or two steps of the register (notes without glides)      level  both sides within 2 steps of 127      env  the planned envelope registers
$SPCLOG names a program that plays an SPC file and writes a 32-byte record for every key-on ('log file out seconds', see DT)."""
import collections, glob, os, pickle, subprocess, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import kon
from kon import PITCH
DT = np.dtype([('k', 'u1'), ('v', 'u1'), ('s', 'u1'), ('a1', 'u1'), ('a2', 'u1'), ('g', 'u1'), ('f', 'u1'), ('z', 'u1'), ('t', '<u4'), ('p', '<u2'), ('l', 'i1'), ('r', 'i1'), ('st', '<u2'), ('lo', '<u2'), ('x', 'u1', 12)])
LOG = os.environ.get('SPCLOG', kon.W + '/bin/spct'); CAP = 200


def one(a):
    x, r = a; b = open(r['file'], 'rb').read(); m = b[0x100:0x10100]; cur = np.array(list(m[0x2210:0x2290])); pan = np.array(list(m[0x2290:0x2290 + 41])); out = '/dev/shm/chk_%d.bin' % os.getpid(); secs = min(CAP, r['one'] + r['rep'] + .5); subprocess.run([LOG, 'log', r['file'], out, str(secs)], check=True); L = np.fromfile(out, DT); os.remove(out); L = L[L['k'] == 1]; hs = {}
    def smp(s):
        if s not in hs: q = kon.sample(m, int(s), 0x400); hs[s] = q[0] if q else '?'
        return hs[s]
    T = [t for t, _ in r['tempo']] + [10 ** 9]; sec = lambda t: sum(max(0, min(t, T[i + 1]) - T[i]) * 256 / 125 / v for i, (_, v) in enumerate(r['tempo'])); n = hit = sm = ph = pn = vo = en = 0; ex = 0; late = []; pl = 0
    d = collections.Counter()
    for v in range(8):
        A = L[L['v'] == v]['t'][:40] / 32000.; [d.update(np.round((A - sec(e['t'])) * 500).astype(int).tolist()) for e in (r['E'].get(v) or [])[:40]]
    d = {k: c for k, c in d.items() if -5 <= k <= 60}; off = max(d, key=lambda k: d[k] + d.get(k + 1, 0) + d.get(k - 1, 0)) / 500 if d else .024
    for v in range(8):
        N = r['E'].get(v) or []; A = L[L['v'] == v]; at = A['t'] / 32000.; P = [(sec(e['t']), e) for e in N]; P += [(sec(e['t']) + r['rep'], e) for e in N if r['loop'] is not None and e['t'] >= r['loop']]; P = [q for q in P if q[0] < secs - .1]; used = set(); run = off                                           # run: the driver's clock is up to .05 % slow, so the offset is followed
        for t, e in sorted(P, key=lambda q: q[0]):
            n += 1; z = int(np.argmin(abs(at - t - run))) if len(at) else -1
            if z < 0 or abs(at[z] - t - run) > .022: continue
            used.add(z); q = A[z]; hit += 1; late.append(at[z] - t); run += .1 * (at[z] - t - run); sm += smp(q['s']) == e['h']; w = max(0, (e['vel'] * e['tvol'] >> 8) - e['att']); p = e.get('pan'); p = e['spn'] if p in (None, 'i') else p; p = min(40, p & 63); c = cur[min(127, w)]; l, rr = c * pan[p] >> 8, c * pan[40 - p] >> 8; d1 = max(abs(l - abs(int(q['l']))), abs(rr - abs(int(q['r'])))); d2 = max(abs(l - abs(int(q['r']))), abs(rr - abs(int(q['l'])))); vo += min(d1, d2) <= 2; pl += d1 <= 2; ev = e.get('env') or (None, None) if not e.get('drum') else (None, None); ad = tuple(y if z2 is None else z2 for z2, y in zip(ev, e['adsr'])); en += (int(q['a1']), int(q['a2'])) == ad or not ad[0] & 128 and int(q['a1']) & 128 == 0
            if not (e.get('slide') or e.get('port') or e.get('pen') or e.get('vib')): pn += 1; w = 4096 * 2 ** (((e['pitch'] - 128 if e['pitch'] >= 128 else e['pitch']) + e['tune'] - PITCH) / 12); ph += abs(int(q['p']) - w) < max(2.5, w * .006)
        ex += sum(1 for i, t in enumerate(at) if i not in used and t < min(secs - .2, r['one'] + r['rep'] + off - .03))
    return x, dict(n=n, hit=hit, sm=sm, pn=pn, ph=ph, vo=vo, pl=pl, en=en, ex=ex, late=float(np.median(late)) if late else 0, slow=float(max(late) - off) if late else 0, drift=float(np.ptp(np.percentile(late, (2, 98)))) if late else 0, secs=secs)


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    R = pickle.load(open(sys.argv[1] + '/built.pkl', 'rb')); J = [(x, r) for x, r in R.items() if 'file' in r and (len(sys.argv) < 3 or x[0] in sys.argv[2:])]
    with ProcessPoolExecutor(4) as e: O = dict(e.map(one, J, chunksize=4))
    for g in dict.fromkeys(x[0] for x, _ in J):
        v = [o for x, o in O.items() if x[0] == g]; S = lambda k: sum(o[k] for o in v); print('%-3s files %3d notes %6d keys %.2f%% extra %d sample %.2f%% pitch %.2f%% level %.2f%% (left is left %.2f%%) env %.2f%% start %.4f s' % (g, len(v), S('n'), 100 * S('hit') / S('n'), S('ex'), 100 * S('sm') / S('hit'), 100 * S('ph') / max(1, S('pn')), 100 * S('vo') / S('hit'), 100 * S('pl') / S('hit'), 100 * S('en') / S('hit'), np.median([o['late'] for o in v])))
    bad = [(x, {k: o[k] for k in ('n', 'hit', 'sm', 'pn', 'ph', 'vo', 'en', 'ex')}) for x, o in O.items() if min(o['hit'] / max(1, o['n']), o['sm'] / max(1, o['hit']), o['vo'] / max(1, o['hit']), o['ph'] / o['pn'] if o['pn'] else 1) < .97 or o['ex'] > .02 * o['n']]; print('below 97 %:', len(bad)); [print('  ', *b) for b in bad[:25]]
