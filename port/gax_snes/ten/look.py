"""What each sound of a song became: look.py <work dir> <game part> <song part>"""
import os, sys, glob, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import make as M, notes as NT, lib as LB, collections
W = os.path.abspath(sys.argv[1]); os.chdir(os.path.dirname(W)); P = M.Palette(W); top = lambda p, n=3: ' '.join('%s%d:%.2f' % ('d' if a > 127 else '', a - 128 if a > 127 else a, p[a]) for a in np.argsort(-p)[:n])
for p in sorted(glob.glob(W + '/gba/*.pkl')):
    n = os.path.basename(p)[:-4]
    if sys.argv[2].lower() not in n.lower(): continue
    g, X = NT.sounds(W, n, P.E)
    for s in g['songs']:
        if sys.argv[3].lower() not in s['title'].lower(): continue
        A, info = M.arrange(P, g, X, s); print('==', n, '|', s['title'], {k: v for k, v in info.items() if k in ('tune', 'echo', 'ext', 'act', 'times', 'sec', 'set')}); C = collections.defaultdict(list); [C[(q['role'], q.get('u'), q['h'], q.get('add', 0), q.get('g', ''))].append(q) for q in A['Q']]
        for (r, u, h, add, gg), L in sorted(C.items(), key=lambda x: (x[0][0], -len(x[1]))):
            v = A['V'].get(u); S = P.S[h]; home = max((S['uses'][i]['n'], LB.NAME[i]) for i in S['uses'] if i in LB.TEN)[1]; k = np.median([q['k'] for q in L]); a = np.median([q['a'] for q in L]); sh = v.shape(k, 40) if v and v.h == h else None
            print('  %-5s%s %-9s n%-4d k%-3.0f len%-4.0f lev %5.1f pan %4.1f' % (r, '+' if add else ' ', gg or (u or ('', ''))[1], len(L), k, np.median([q['z'] - q['t'] for q in L]), 20 * math.log10(a + 1e-9), L[0]['pan']), '| GBA', top(v.e['P']) if v else '-', 'life', v.e['life'][:2] if v else '', '-> %s %s' % (h[:6], home[:18]), top(S['P']), 'fit %.2f' % dict((c[0], c[1]) for c in P.map[(g['game'], u)])[h] if v and v.h == h else '', 'env %02x%02x sw%d err %.1f rel %.0f' % (*sh[0], len(sh[1]), sh[3], np.median([q['rel'] for q in L])) if sh else '')
