#!/usr/bin/env python3
"""survey.py <pool.pkl> <models.pkl>: put every Natsume song on its bar grid and list it"""
import pickle, sys, collections, warnings
from concurrent.futures import ProcessPoolExecutor
import music as M, donor
warnings.filterwarnings('ignore')


class Lite:
    """the pitch offsets of one song's sounds, without the image"""
    def __init__(self, D, s): self.o = {(sl, x['st']['ins']): D.off(sl, x['st']) for sl, v in s['T'].items() for x in v if x['st']['mode'] != 2 and sl != 3}
    def off(self, sl, st): return self.o.get((sl, st['ins']), 0)


def f(a):
    g, s, D = a; b = M.bars_of(s['T'], s['loop'], s['end'], s.get('blk')); return M.Model(g, s, b, D) if b else None


if __name__ == '__main__':
    P = pickle.load(open(sys.argv[1], 'rb')); DN = donor.load(P); J = [(g, dict(s), Lite(DN[g], s)) for g, r in P.items() for s in r['songs'] if s['end'] > 240]
    with ProcessPoolExecutor(4) as ex: R = [m for m in ex.map(f, J, chunksize=8) if m]
    pickle.dump(R, open(sys.argv[2], 'wb'))
    SH = dict(bass='B', lead='L', arp='A', stab='S', harm='H', pad='P', echo='E')
    for m in R:
        L = m.g
        if m.nb < 6 or L['fit'] < .8: continue
        R4 = []
        for b in range(0, m.nb, 4):
            o = ''
            for s in (0, 1, 2, 8, 9):
                c = collections.Counter(SH[m.role[(s, q)][0]] for q in range(b, min(m.nb, b + 4)) if (s, q) in m.role); o += c.most_common(1)[0][0] if c else '-' if s != 9 else ''
            d9 = sum(len([x for x in m.bar(9, q) if x['drum']]) for q in range(b, min(m.nb, b + 4))) / 4; m9 = sum(len([x for x in m.bar(9, q) if not x['drum']]) for q in range(b, min(m.nb, b + 4))); d3 = sum(len(m.bar(3, q)) for q in range(b, min(m.nb, b + 4))) / 4; o += ('m' if m9 else '') + '%d/%d' % (d9, d3)
            R4.append(o)
        c = []
        for o in R4:
            if c and c[-1][0] == o: c[-1][1] += 1
            else: c.append([o, 1])
        ins = collections.Counter(x['st']['ins'] for x in m.v.get(8, []) if not x['drum'])
        print('%s|%d|%s|%.0f|%d%s|%d|L%s|%s%s|f%.2f r%.2f|i%s|%s' % (m.game[:14], m.n, (m.title or '')[:22], 60 * 59.7275 / m.fq, m.beats, 't' if L['tri'] else '', m.nb, m.loop, M.NAMES[m.key[0]], 'm' if m.key[1] else '', L['fit'], L['rep'], ','.join(str(k) for k, _ in ins.most_common(3)), ' '.join(o + ('x%d' % n if n > 1 else '') for o, n in c[:9])))
