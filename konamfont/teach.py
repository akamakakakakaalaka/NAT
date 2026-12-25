"""Teaches a recogniser what SNES instruments are: CLAP embeddings (hear.py) of good GM fonts, plus samples of SNES games that
people have named by hand (labels.py). Tested on soundfonts it has not seen.
usage: teach.py <model.joblib> <ear_gm.npz> <alt dir>:<ear.npz>:<labels.json>..."""
import sys, os, json, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'dsgm'), os.path.join(HERE, '..', 'port', 'kceo_sf')]
import gm
SAY = {'konami sound': None, 'percussion': None, 'dry brass': 61, 'wet brass': 61, 'rhodes piano': 4, 'double bass': 43, 'sub sine': 80, 'attack vibraphone': 11, 'piano octave': 0, 'sine wave': 80, 'saw wave': 81, 'star theme': 103, 'fantasia': 88}
SIB = [{0, 1, 2, 3}, {4, 5}, {6, 7}, {8, 9, 10, 14, 98, 112}, {11, 12, 13}, {16, 17, 18}, {19, 20}, {21, 22, 23}, {24, 25, 26, 27, 28}, {29, 30, 84}, {32, 33, 34, 35}, {36, 37}, {38, 39, 87}, {40, 41, 110}, {42, 43}, {44, 48, 49, 50, 51},
       {52, 53, 54, 91, 85}, {56, 57, 59}, {61, 62, 63}, {58, 60}, {64, 65, 66, 67}, {68, 69, 70, 71, 111}, {72, 73, 74, 75, 76, 77, 78, 79}, {80, 81, 82, 83}, set(range(88, 104)), {104, 105, 106, 107, 108, 15}, {47, 116, 117, 118}, {113, 115}]


def label(h):
    """GM program a hand-made soundfont gives a sample, or None"""
    for x in h:
        for b, p, n, lo, hi in x['uses']:
            if b == 128: return None
            if 'OSNES' in x['font'] and b == 0: return p                 # in GM order
            for s in (n, x['sample']):
                k = s.strip().strip('"').lower()
                if k in SAY:
                    if SAY[k] is not None: return SAY[k]
                    continue
                q = gm.name_program(s)
                if q is not None and q < 120: return q
    return None


def close(p, q): return p == q or any(p in s and q in s for s in SIB)


def fit(X, y, w):
    from sklearn.linear_model import LogisticRegression
    return LogisticRegression(C=12.0, max_iter=400).fit(X * 4, y, sample_weight=w)


def main(out, gmp, *sets):
    import joblib
    z = np.load(gmp); X = [z['E'].astype(np.float32)]; Y = list(z['y']); F = ['gm:' + str(f) for f in z['font']]; seen = set()
    for s in sets:
        a, e, l = s.split(':'); L = json.load(open(l)); q = np.load(e); P = q['P'].astype(np.float32)
        for (g, k), v in zip(json.loads(str(q['ids'])), P):
            h = (L.get(g) or {}).get(str(k)); p = label(h) if h else None
            if p is None or (h[0]['font'], h[0]['sample']) in seen: continue
            seen.add((h[0]['font'], h[0]['sample'])); X.append(v[None]); Y.append(p); F.append(h[0]['font'])
    X = np.concatenate(X); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.array(Y); F = np.array(F); sn = ~np.char.startswith(F.astype(str), 'gm:'); print(len(Y), 'examples,', int(sn.sum()), 'from SNES games,', len(set(Y[sn])), 'programs')
    W = np.where(sn, 2.0, 1.0); f = sorted(set(F[sn])); fold = {n: i % 5 for i, n in enumerate(f)}; k = np.array([fold.get(x, -1) for x in F])
    for nm, use in (('GM fonts only', ~sn), ('with the named SNES samples', np.ones(len(Y), bool))):
        r = []
        for i in range(5):
            t = use & (k != i); v = k == i
            if not v.any(): continue
            m = fit(X[t], Y[t], W[t]); pr = m.predict_proba(X[v] * 4); o = m.classes_[np.argsort(-pr, 1)]; r += [(o_[0] == y, y in o_[:5], close(o_[0], y), o_[0] // 8 == y // 8, any(close(q, y) for q in o_[:3])) for o_, y in zip(o, Y[v])]
        print(f'{nm}: exact {np.mean([a[0] for a in r]):.2f}  same kind {np.mean([a[2] for a in r]):.2f}  family {np.mean([a[3] for a in r]):.2f}  in the top 5 {np.mean([a[1] for a in r]):.2f}  kind in the top 3 {np.mean([a[4] for a in r]):.2f}   ({len(r)} samples of fonts it has not seen)')
    joblib.dump(fit(X, Y, W), out)


if __name__ == '__main__': main(*sys.argv[1:])
