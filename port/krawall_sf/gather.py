"""gather.py <out.pkl> <raw.pkl>…: the songs read by capture.py as one body, in the layout of port/natq_sf/gm/roles.py, for port/natq_sf/gm/sounds.py; the work is port/gun_sf/gather.py's
Left out before that:
  a set of rips that holds another game's ROM (LEFT);
  a song that is another one of the same game once more (a second rip of it, alternative endings, a copy for another menu): its notes would count twice. One rip can also hold a whole module whose songs are there one by one. So a song goes when four fifths of its runs of six notes (keys and distances) occur in the songs kept before it;
  recordings longer than 3 seconds that do not loop, in songs that are little more than such recordings (less than a note a second): streamed music, not instruments (streams.json lists them)."""
import os, sys, pickle, collections, importlib.util, json
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); RATE = 16384.
def module(name, path): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m
G = module('gun_gather', R + '/port/gun_sf/gather.py'); G.RATES = (RATE,)
LEFT = {'Lord of the Rings, The - The Return of the King': 'its rip holds the ROM of The Third Age'}


def title(g):
    a = g.split(' - ')
    for i, x in enumerate(a):
        for art in ('The', 'A'):
            if x.endswith(', ' + art): a[i] = art + ' ' + x[:-2 - len(art)]
    return ' - '.join(a)


def runs(r, n=6):
    """every run of n notes of a channel, as keys and distances in time (in steps of three frames)"""
    C = collections.defaultdict(list); o = collections.Counter()
    for z in r['notes']: C[z[0]].append((z[1], z[11]))
    for v in C.values():
        q = [(k, min(200, round((b[0] - a[0]) / 3))) for a, b, k in ((x, y, x[1]) for x, y in zip(v, v[1:]))]
        for a in range(len(q) - n + 1): o[tuple(q[a:a + n])] += 1
    return o


def main(out, *raw):
    RAW = [(title(g), f, r) for q in raw for g, f, r in pickle.load(open(q, 'rb')) if g not in LEFT]; keep = []; seen = {}; left = collections.Counter(); ST = []; AG = []; KN = collections.defaultdict(set)
    order = {'Native game GSF': 0, 'Original Krawall module and bank': 1}; RAW.sort(key=lambda q: (q[0], order.get(q[2]['source'], 2), q[1]))                  # of two rips the one from the original data stays
    for g, f, r in RAW:
        n = len(r['notes']); a = collections.Counter((z[4], z[11]) for z in r['notes']); q = runs(r); m = sum(q.values()); K = KN[g]
        same = next((k for (h, k), c in seen.items() if h == g and sum((a & c).values()) > .9 * max(n, sum(c.values()))), None)
        if not same and m >= 24:
            near = lambda x: x in K or any((*x[:-1], (x[-1][0], x[-1][1] + d)) in K for d in (-1, 1))
            inn = sum(c for x, c in q.items() if near(x)) / m; same = 'notes %.2f' % inn if inn > .8 else None
        if same: left['song again'] += 1; AG.append((g, f, same)); continue
        seen[g, f] = a; K |= set(q); long = {k for k, (rate, ls, e, x) in r['rec'].items() if ls is None and len(x) / (rate * RATE) > 3}; t = sum(z[2] for z in r['notes']); share = sum(z[2] for z in r['notes'] if z[4][4:] in long) / max(t, 1)
        if share > .6 and n < max(8, r['sec']): left['stream'] += 1; ST.append((g, f, n, round(share, 2), sorted(long))); continue
        keep.append((g, f, r))
    d = os.path.dirname(os.path.abspath(out)); print(dict(left), 'left', LEFT); json.dump(ST, open(d + '/streams.json', 'w'), indent=0); json.dump(AG, open(d + '/again.json', 'w'), indent=0); t = out + '.raw'; pickle.dump(keep, open(t, 'wb')); del RAW, keep
    try: G.main(out, [t])
    finally: os.remove(t)


if __name__ == '__main__': main(*sys.argv[1:])
