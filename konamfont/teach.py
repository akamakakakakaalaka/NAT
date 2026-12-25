"""Teaches a recogniser what SNES instruments are: CLAP embeddings (hear.py) of good GM fonts, plus samples of SNES games that
people have named by hand (labels.py). Tested on soundfonts it has not seen.
usage: teach.py <model.joblib> <ear_gm.npz> <alt dir>:<ear.npz>:<labels.json>[:<cls dir>]..."""
import sys, os, json, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'dsgm'), os.path.join(HERE, '..', 'port', 'kceo_sf'), os.path.join(HERE, '..', 'port', 'gun_arr')]
import gm
SAY = {'konami sound': None, 'percussion': None, 'dry brass': 61, 'wet brass': 61, 'rhodes piano': 4, 'double bass': 43, 'sub sine': 80, 'attack vibraphone': 11, 'piano octave': 0, 'sine wave': 80, 'saw wave': 81, 'star theme': 103, 'fantasia': 88}
SIB = [{0, 1, 2, 3}, {4, 5}, {6, 7}, {8, 9, 10, 14, 98, 112}, {11, 12, 13}, {16, 17, 18}, {19, 20}, {21, 22, 23}, {24, 25, 26, 27, 28}, {29, 30, 84}, {32, 33, 34, 35}, {36, 37}, {38, 39, 87}, {40, 41, 110}, {42, 43}, {44, 48, 49, 50, 51},
       {52, 53, 54, 91, 85}, {56, 57, 59}, {61, 62, 63}, {58, 60}, {64, 65, 66, 67}, {68, 69, 70, 71, 111}, {72, 73, 74, 75, 76, 77, 78, 79}, {80, 81, 82, 83}, set(range(88, 104)), {104, 105, 106, 107, 108, 15}, {47, 116, 117, 118}, {113, 115}]


HITS = [('hat_open', r'open.*(hat|hh)|(hat|hh).*open|\bohh?\b|\boh\b'), ('hat_pedal', r'pedal.*(hat|hh)|foot.?hat'), ('hat_closed', r'(clos|clsd).*(hat|hh)|(hat|hh).*(clos|clsd)|\bchh?\b|hi-?\s?hats?\b|\bhh\b|hihat'), ('kick', r'kick|bass ?drum|\bbd\b'),
        ('rim', r'side ?stick|rim ?shot|\brim\b'), ('snare', r'snare|\bsd\b'), ('clap', r'clap'), ('tom', r'\btoms?\b'), ('ride_bell', r'ride ?bell'), ('ride', r'\bride(\b| ?\d|_?cym)'), ('china', r'chin(a|ese)'), ('splash', r'splash'), ('crash', r'crash|cymbal'), ('cowbell', r'cow ?bell'),
        ('tambourine', r'tambourine|\btamb'), ('conga', r'conga'), ('bongo', r'bongo'), ('timbale', r'timbale'), ('agogo', r'agogo'), ('shaker', r'shaker|marac|cabasa'), ('whistle', r'(samba|police) whistle'), ('guiro', r'guiro'), ('claves', r'clave'), ('woodblock', r'wood ?block'), ('cuica', r'cuica'),
        ('triangle', r'triangle(?! wave| lead)'), ('castanets', r'castanet'), ('vibraslap', r'vibra ?slap'), ('scratch', r'scratch'), ('jingle', r'jingle|sleigh')]


def hit(names):
    """the drum a hand-made soundfont says a sample is, or None. names: [[font, instrument, sample, bank, ...]]"""
    for x in names:
        for n in (x[2], x[1] if x[3] != 128 else ''):
            for r, w in HITS:
                if re.search(w, n, re.I): return r
    return None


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


class Lda:
    """linear discriminants with a shrunk common covariance: as good as a trained network on a thousand examples, and immediate"""
    def __init__(self, shrink=.3, temp=1.): self.shrink, self.temp = shrink, temp

    def fit(self, X, y, w):
        self.classes_ = np.unique(y); M = np.array([np.average(X[y == c], 0, w[y == c]) for c in self.classes_]); R = X - M[np.searchsorted(self.classes_, y)]; C = (R * w[:, None]).T @ R / w.sum(); C = (1 - self.shrink) * C + self.shrink * np.trace(C) / len(C) * np.eye(len(C))
        g = np.average(X, 0, w); n = np.array([w[y == c].sum() for c in self.classes_])[:, None]; M = (M * n + 2 * g) / (n + 2)      # a program with one or two examples is not sure of its place
        self.W = np.linalg.solve(C, M.T).T; self.b = -.5 * (M * self.W).sum(1); return self

    def predict_proba(self, X): v = (X @ self.W.T + self.b) * self.temp; v = np.exp(v - v.max(1, keepdims=True)); return v / v.sum(1, keepdims=True)


def fit(X, y, w, shrink=.3, temp=.15): return Lda(shrink, temp).fit(X, y, w)


MIX, TEMP = .3, .6                                                       # share of the 72-feature network (dsgm/classify.py) and calibration, both by cross-validation


def unit(X, m): X = X - m; return X / np.linalg.norm(X, axis=1, keepdims=True)


def programs(M, E, logp=None):
    """log-probabilities of the 128 programs for CLAP embeddings `E` of SNES samples and the network's `logp` for the same (rows of nan: none)"""
    v = unit(E, M['snes']) @ M['lda'].W.T + M['lda'].b; q = np.full((len(E), 128), -30.); q[:, M['lda'].classes_] = v * M['lda'].temp; ls = lambda q: (lambda u: u - np.log(np.exp(u).sum(1, keepdims=True)))(q - q.max(1, keepdims=True)); q = ls(q)
    if logp is not None: l = ls(np.where(np.isfinite(logp), logp, 0.)); q = q + MIX * np.where(np.isfinite(logp).all(1, keepdims=True), np.log(np.clip(np.exp(l), 1e-5, 1)), 0)
    return ls(q * TEMP)


def main(out, gmp, *sets):
    """the recordings of GM fonts and of SNES games lie apart (short, dull, looped samples): each kind is measured from its own centre"""
    import joblib
    z = np.load(gmp); X = z['E'].astype(np.float64); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = list(z['y']); F = ['gm:' + str(f) for f in z['font']]; seen = set(); S = []; A = []; have = set()
    for s in sets:
        a, e, l, c = (s.split(':') + [''])[:4]; L = json.load(open(l)); q = np.load(e); P = q['P'].astype(np.float64); P /= np.linalg.norm(P, axis=1, keepdims=True); N = network(a, c)
        for (g, k), v in zip(json.loads(str(q['ids'])), P):
            if (g, k) not in have: have.add((g, k)); A.append(v)
            h = (L.get(g) or {}).get(str(k)); p = label(h) if h else None
            if p is None or p >= 120 or (h[0]['font'], h[0]['sample']) in seen or not os.path.exists(os.path.join(a, g)): continue
            seen.add((h[0]['font'], h[0]['sample'])); S.append((v, p, h[0]['font'], N.get((g, k), np.full(128, np.nan))))
    ms, mg = np.mean(A, 0), X.mean(0); XS = np.array([x[0] for x in S]); YS = np.array([x[1] for x in S]); FS = np.array([x[2] for x in S]); LS = np.array([x[3] for x in S]); print(len(X), 'notes of GM fonts,', len(S), 'named samples of SNES games,', len(set(YS)), 'programs')
    def make(t): return dict(lda=fit(np.concatenate([unit(X, mg), unit(XS[t], ms)]), np.concatenate([Y, YS[t]]), np.concatenate([np.full(len(X), .5), np.ones(int(t.sum()))])), snes=ms)
    fonts = sorted(set(FS)); fold = {f: i % 8 for i, f in enumerate(np.random.default_rng(1).permutation(fonts))}; K = np.array([fold[f] for f in FS]); Q = np.zeros((len(S), 128))
    for k in range(8): t = K != k; Q[~t] = programs(make(t), XS[~t], LS[~t])
    o = np.argsort(-Q, 1); mx = np.exp(Q.max(1)); kd = np.array([close(a, b) for a, b in zip(o[:, 0], YS)]); print(f'on soundfonts it has not heard: exact {np.mean(o[:, 0] == YS):.2f}, the same kind of instrument {kd.mean():.2f}, in the top 5 {np.mean([b in a[:5] for a, b in zip(o, YS)]):.2f}')
    print('sure of itself -> same kind:', ', '.join(f'{a:.1f}-{b:.1f}: {kd[(mx >= a) & (mx < b)].mean():.2f} ({int(((mx >= a) & (mx < b)).sum())})' for a, b in ((0, .2), (.2, .35), (.35, .5), (.5, .7), (.7, 1.01))))
    joblib.dump(make(np.ones(len(S), bool)), out)


def network(alt_dir, cls_dir):
    """{(set, sample): log-probabilities} of dsgm's classifier"""
    import glob, alt
    out = {}
    if not cls_dir: return out
    for f in glob.glob(os.path.join(alt_dir, '*', 'alt.json')):
        m = json.load(open(f)); c = os.path.join(cls_dir, alt.slug(m['path']) + '.json')
        if not os.path.exists(c): continue
        C = {r['id']: r for r in json.load(open(c))['instruments']}; g = os.path.basename(os.path.dirname(f))
        for i in m['instruments']:
            if i['kind'] != 'drum' and 'logp' in C.get(i['id'], {}): out[(g, int(i['zones'][0]['s']))] = np.array(C[i['id']]['logp'], float)
    return out


if __name__ == '__main__': import teach; teach.main(*sys.argv[1:])         # by its own name, so that the saved model can be read elsewhere
