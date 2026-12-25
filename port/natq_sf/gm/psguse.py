"""psguse.py <roles.pkl> [out.json]: how the PSG channels are used in the songs: per channel and part the share of notes, sounds, register, note length, vibrato; the noise drums with their place in the bar and what sounds with them"""
import sys, pickle, json, collections
import numpy as np
CH = ('square 1', 'square 2', 'wave', 'noise'); PARTS = ('bass', 'lead', 'chords', 'harmony', 'arpeggio', 'double', 'echo', 'counter', 'pad')


def main(p, out=None):
    D = pickle.load(open(p, 'rb')); S = D['songs']; qt = D['kind'] == 'qt'; R = {}; by = collections.defaultdict(list); T0 = {}; pcm = collections.defaultdict(dict); used = collections.defaultdict(set)
    for z in D['notes']:
        T0[z[0]] = min(T0.get(z[0], 1 << 30), z[2]); used[z[0]].add(min(z[1], 4))
        if z[1] < 4: by[z[1]].append(z)
        if z[1] >= 4: pcm[z[0]][z[2]] = z
    n = len(S); print(D['kind'], n, 'songs; with', ', '.join('%s %.0f %%' % (CH[c] if c < 4 else 'samples', 100 * sum(c in u for u in used.values()) / n) for c in range(5)))
    for c in (0, 1, 2):
        Z = by[c]; r = collections.Counter(z[17] or 'short' for z in Z); print('\n%s: %d notes' % (CH[c], len(Z))); R[CH[c]] = {}
        for q in PARTS:
            V = [z for z in Z if z[17] == q]
            if len(V) < .02 * len(Z): continue
            m = np.array([z[4] for z in V]); L = np.array([z[3] for z in V]); snd = collections.Counter(z[5] for z in V).most_common(3); vib = np.mean([bool(dict(S[z[0]]['sts'][z[16]]).get('vib') and any(dict(S[z[0]]['sts'][z[16]])['vib'])) for z in V]); games = len({S[z[0]]['game'] for z in V}); fall = []
            for z in V[::max(1, len(V) // 400)]:
                v = S[z[0]]['traces'][z[7]][:z[3]].astype(float)
                if len(v) >= 12 and v.max() > 0: fall.append(20 * np.log10(max(v[min(len(v) - 1, 14)], .02 * v.max()) / v.max()))
            R[CH[c]][q] = d = dict(share=round(100 * len(V) / len(Z), 1), keys=[int(x) for x in np.percentile(m, (10, 50, 90))], frames=float(np.median(L)), vibrato=round(100 * float(vib)), games=games, after_quarter_second=round(float(np.median(fall)), 1) if fall else None, sounds=[(a, round(100 * b / len(V))) for a, b in snd])
            print('  %-9s %4.0f %%  keys %d-%d-%d  %2.0f frames  vibrato %2d %%  after 1/4 s %s dB  %s' % (q, d['share'], *d['keys'], d['frames'], d['vibrato'], d['after_quarter_second'], ', '.join('%s %d %%' % x for x in d['sounds'])))
    N = collections.defaultdict(list)
    for z in by[3]: N[z[13] if not qt else 'macro %s' % dict(S[z[0]]['sts'][z[16]])['macro']].append(z)
    print('\nnoise: %d notes' % len(by[3])); R['noise'] = {}
    for k, V in sorted(N.items(), key=lambda x: -len(x[1])):
        if len(V) < 40: continue
        g = np.zeros(4); w = collections.Counter()
        for z in V:
            t = z[12] / 24 if z[12] is not None else (z[2] - T0[z[0]]) / S[z[0]]['bt'] * 4 if S[z[0]]['bt'] else None
            if t is not None: i = int(round(t)) % 16; g[0 if i % 8 == 0 else 1 if i % 8 == 4 else 2 if i % 2 == 0 else 3] += 1
            a = next((pcm[z[0]][z[2] + d] for d in (0, 1, -1) if z[2] + d in pcm[z[0]]), None); w[(str(a[13]) if a[15] else 'pitched') if a else 'alone'] += 1
        g = 100 * g / max(1, g.sum()); R['noise'][str(k)] = dict(notes=len(V), games=len({S[z[0]]['game'] for z in V}), beat13=round(g[0]), beat24=round(g[1]), eighths=round(g[2]), sixteenths=round(g[3]), together=w.most_common(4)); print('  %-8s %6d  beats 1+3 %2.0f %%  beats 2+4 %2.0f %%  eighths %2.0f %%  sixteenths %2.0f %%  with %s' % (k, len(V), *g, ', '.join('%s %.0f %%' % (a, 100 * b / len(V)) for a, b in w.most_common(4))))
    if out: json.dump(R, open(out, 'w'), indent=1, default=float)


if __name__ == '__main__': main(*sys.argv[1:3])
