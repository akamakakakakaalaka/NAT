"""gather.py <out.pkl> <raw.pkl>…: the songs read by capture.py (one file or several) as one body, in the layout of port/natq_sf/gm/roles.py, for port/natq_sf/gm/sounds.py; the work is port/gun_sf/gather.py's
Left out before that:
  a song that is another one of the same game once more (alternative endings, a copy for another menu): its notes would count twice;
  recordings longer than 3 seconds that do not loop, in songs that are little more than such recordings played from the start: streamed music, not instruments (streams.json lists them)."""
import os, sys, pickle, collections, importlib.util, json, hashlib
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H))
def module(name, path): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m
G = module('gun_gather', R + '/port/gun_sf/gather.py'); G.RATES = (13378.,)
TITLE = {'ct_part': 'CT Special Forces 3', '2 Games in One! - Gauntlet + Rampart': 'Gauntlet + Rampart', "3 Games in One! - Yars' Revenge + Asteroids + Pong": "Yars' Revenge + Asteroids + Pong"}


def one_game(g, f, r):
    """the banks of a game with several of them (its own name + ' #n') as one game"""
    h, _, n = g.partition(' #'); h = TITLE.get(h, h); a = h.split(' - ')
    for art in ('The', 'A'):
        if a[0].endswith(', ' + art): a[0] = art + ' ' + a[0][:-2 - len(art)]
    h = ' - '.join(a)
    if n:
        ren = lambda k: n + '.' + k
        for z in r['notes']: z[4] = 'rec ' + ren(z[4][4:]); z[14] += 1000 * int(n)
        r['rec'] = {ren(k): v for k, v in r['rec'].items()}; f = n + '.' + f
    return h, f, r


def main(out, *raw):
    RAW = [one_game(*q) for f in raw for q in pickle.load(open(f, 'rb'))]; keep = []; seen = {}; left = collections.Counter(); ST = []
    for g, f, r in RAW:
        n = len(r['notes']); q = collections.Counter((z[4], z[11]) for z in r['notes']); same = next((h for h, c in seen.items() if h[0] == g and sum((q & c).values()) > .9 * max(n, sum(c.values()))), None)
        if same: left['song again'] += 1; continue
        seen[g, f] = q; long = {k for k, (rate, ls, e, b) in r['rec'].items() if ls is None and len(b) / (rate * 13378) > 3}; t = sum(z[2] for z in r['notes']); share = sum(z[2] for z in r['notes'] if z[4][4:] in long) / max(t, 1)
        if share > .6: left['stream'] += 1; ST.append((g, f, n, round(share, 2), sorted(long))); continue
        keep.append((g, f, r))
    print(dict(left), 'streams:', ST); json.dump(ST, open(os.path.dirname(os.path.abspath(out)) + '/streams.json', 'w')); t = out + '.raw'; pickle.dump(keep, open(t, 'wb')); del RAW, keep
    try: G.main(out, [t])
    finally: os.remove(t)


if __name__ == '__main__': main(*sys.argv[1:])
