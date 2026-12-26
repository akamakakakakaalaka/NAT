"""gather.py <out.pkl> <raw.pkl> [slices.pkl]: the songs read by capture.py as one body, in the layout of port/natq_sf/gm/roles.py, for port/natq_sf/gm/sounds.py; the work is port/gun_sf/gather.py's, with what the Rare driver has beyond it:
an instrument may have several recordings side by side on the keyboard (key split). It counts as one sound, named by its most played recording, and keeps all recordings the songs use, each with its stretch of keys (PCM[...]['zones']);
a kit's keys are the composer's drum keys; drums that Sabre Wulf spreads over the keys of a split count one by one (LOOSE);
Donkey Kong Country 3 (and a few instruments elsewhere) plays loops cut into slices, one per key: many keys in a row with a recording each. Those notes are left out (their keys are not pitches, their recordings no single sounds) and the slices written to slices.pkl."""
import os, sys, pickle, collections, struct, importlib.util
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H))
def module(name, path): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m
G = module('gun_gather', R + '/port/gun_sf/gather.py'); G.RATES = (13379.,)
LOOSE = {('Sabre Wulf', p) for p in (0x0808f19c, 0x0808f2ac, 0x0808f90c)}          # key splits that are no instrument: different drums spread over the keyboard (this game has no kits). Every recording is a sound of its own


def programs(RAW):
    """how the notes of every instrument are spread: {(game, address): {key: Counter of recordings}}, and which are kits"""
    P = collections.defaultdict(lambda: collections.defaultdict(collections.Counter)); kit = {}
    for g, f, r in RAW:
        for z in r['notes']: P[g, z[14]][z[11]][z[4]] += 1; kit[g, z[14]] = z[13]
    return P, kit


def sliced(K, kit):
    """many keys side by side with a recording each: 8 or more in a split, more than 50 in a kit"""
    one = collections.Counter(c.most_common(1)[0][0] for c in K.values()); n = sum(1 for k, c in K.items() if one[c.most_common(1)[0][0]] == 1); return n > 50 if kit else n >= 7 and n > .5 * len(K)


def main(out, raw, cuts=None):
    RAW = pickle.load(open(raw, 'rb')); P, kit = programs(RAW); SL = {p for p, K in P.items() if sliced(K, kit[p])}; pool = {}; left = collections.Counter(); sp = {}
    for g, f, r in RAW:
        keep = []
        for z in r['notes']:
            if (g, z[14]) in SL: left[g] += 1; pool.setdefault((g, z[4]), [r['rec'][z[4][4:]], r['K'], collections.Counter()])[2][z[14], z[11]] += 1
            else: keep.append(z)
        r['notes'] = keep
    print('cut-up loops: %d instruments, %d recordings, notes left out %s' % (len(SL), len(pool), dict(left)))
    if cuts: pickle.dump(pool, open(cuts, 'wb'))
    root = collections.defaultdict(collections.Counter)                          # the key the composer gave a recording as its own pitch
    for g, f, r in RAW:
        for k, c in r['own'].items():
            for (rate, rt, mode, ln, end), n in c.items(): root[g, k][round(rt - 12 * float(np.log2(rate / r['rec'][k][0] / 13379)), 2)] += n
    for p, K in P.items():
        if p in SL or kit[p] or p in LOOSE: continue
        rec = collections.Counter()
        for k, c in K.items(): rec.update(c)
        rec = {x: n for x, n in rec.items() if n >= .004 * sum(rec.values())}
        if len(rec) > 1: sp[p] = {x: sorted(k for k, c in K.items() if c.most_common(1)[0][0] == x) for x in rec}
    t = out + '.raw'; pickle.dump([q for q in RAW if q[2]['notes']], open(t, 'wb'))
    try: G.JOIN = (sp, root, {p for p, k in kit.items() if k}); G.main(out, [t])
    finally: os.remove(t)


if __name__ == '__main__': main(*sys.argv[1:])
