"""Teaches the instrument recogniser from freely distributed General MIDI soundfonts: train.py render|fit <work dir>

Every preset and drum key is played by FluidSynth, made to sound like a cartridge sample (gax/gm/augment.py) and described by
gax/gm/feats.py. Classes: 0-127 a GM program, 128+k drum key k."""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1' if len(__import__('sys').argv) > 1 and __import__('sys').argv[1] == 'render' else '3'
import sys, glob, numpy as np
R0 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path[:0] = [R0 + '/gax/gm']
import feats as F, augment as A, net as N
SR = 22050; FONTS = ['/usr/share/sounds/sf2/FluidR3_GM.sf2', '/usr/share/sounds/sf2/MuseScore_General_Full.sf2', '/usr/share/sounds/sf2/TimGM6mb.sf2', '/usr/share/sounds/sf2/sf_GMbank.sf2']
RANGE = {**{p: (28, 96) for p in range(128)}, **{p: (24, 60) for p in range(32, 40)}, 43: (28, 60), 42: (36, 72), 47: (36, 60), 58: (28, 60), 70: (34, 70), 67: (36, 70), 9: (60, 100), 14: (55, 84), 72: (60, 98), 112: (60, 96), 115: (55, 84)}


def render(a):
    import fluidsynth
    fi, part, parts, out = a; fs = fluidsynth.Synth(samplerate=SR, gain=.6); fs.setting('synth.reverb.active', 0); fs.setting('synth.chorus.active', 0); s = fs.sfload(FONTS[fi]); r = np.random.default_rng(fi * 100 + part); X = []; Y = []
    def note(ch, k, v, h=1.0):
        fs.noteon(ch, k, v); a = fs.get_samples(int(h * SR)).reshape(-1, 2).mean(1); fs.noteoff(ch, k); b = fs.get_samples(int(.6 * SR) + 1).reshape(-1, 2).mean(1); fs.system_reset(); return np.concatenate([a, b])[:A.N].astype(np.float32)
    jobs = [('m', p, k) for p in range(128) for k in range(*[(RANGE[p][0] + (p * 3 + fi) % 4), RANGE[p][1], 4])] + [('d', kit, k) for kit in (0, 8, 16, 24, 25, 32, 40, 48) for k in range(35, 82)]
    seen = set()
    for t, p, k in jobs[part::parts]:
        if t == 'm':
            if fs.program_select(0, s, 0, p) == -1: continue
            y = note(0, k, int(r.integers(80, 127))); f0 = 440 * 2 ** ((k - 69) / 12)
            if abs(y).max() < 1: continue
            X.append(F.feats(y, f0)); Y.append(p)
            for _ in range(3): z, f = A.melodic(y, f0, r); X.append(F.feats(z, f if 25 < f < 6000 else 0)); Y.append(p)
        else:
            if fs.program_select(9, s, 128, p) == -1: continue
            y = note(9, k, 110)
            if abs(y).max() < 1 or (h := hash(y[:4000].tobytes())) in seen: continue
            seen.add(h); X.append(F.feats(y, 0)); Y.append(128 + k)
            for _ in range(8): X.append(F.feats(A.drum(y, r), 0)); Y.append(128 + k)
    np.savez(out + '/f%d_%d.npz' % (fi, part), X=np.array(X, np.float32), Y=np.array(Y), font=fi); return fi, part, len(X)


def fit(d):
    L = [np.load(f) for f in sorted(glob.glob(d + '/f*_*.npz'))]; X = np.concatenate([l['X'] for l in L]); Y = np.concatenate([l['Y'] for l in L]); fo = np.concatenate([np.full(len(l['Y']), int(l['font'])) for l in L]); mu, sg = X.mean(0), X.std(0) + 1e-3
    Z = np.clip((X - mu) / sg, -6, 6).astype(np.float32); print(Z.shape)
    if len(sys.argv) > 3:                                                # leave one font out: how well does it know a font it never heard?
        h = int(sys.argv[3]); t = fo != h; n = N.train(Z[t], Y[t], np.ones(t.sum()), 216, epochs=10); p = n.proba(Z[~t]); y = Y[~t]; o = np.argsort(-p, 1); m = y < 128
        for nm, q in (('notes', m), ('drums', ~m)): print(h, nm, 'first', (o[q, 0] == y[q]).mean().round(3), 'in five', (o[q, :5] == y[q][:, None]).any(1).mean().round(3), 'family', (o[q, 0] // 8 == y[q] // 8).mean().round(3))
        return
    from multiprocessing import Pool
    for s in range(2):
        n = N.train(Z, Y, np.ones(len(Y)), 216, epochs=12, seed=s); np.savez(d + '/net%d.npz' % s, mu=mu, sg=sg, **{'W%d' % i: w for i, w in enumerate(n.W)}, **{'B%d' % i: b for i, b in enumerate(n.B)}); print('net', s)


class Ear:
    """the trained networks -> class probabilities"""
    def __init__(e, d):
        e.n = []
        for f in sorted(glob.glob(d + '/net*.npz')):
            q = np.load(f); n = N.Net((2, 2)); k = sum(x[0] == 'W' for x in q.files); n.W = [q['W%d' % i] for i in range(k)]; n.B = [q['B%d' % i] for i in range(k)]; e.n.append((q['mu'], q['sg'], n))
    def __call__(e, X): return sum(n.proba(np.clip((np.asarray(X, np.float32) - mu) / sg, -6, 6)) for mu, sg, n in e.n) / len(e.n)
    def emb(e, X): mu, sg, n = e.n[0]; h = n.hidden(np.clip((np.asarray(X, np.float32) - mu) / sg, -6, 6)); return h / (np.linalg.norm(h, axis=1, keepdims=True) + 1e-9)


if __name__ == '__main__':
    d = sys.argv[2] + '/ear'; os.makedirs(d, exist_ok=True)
    if sys.argv[1] == 'render':
        from multiprocessing import Pool; J = [(i, p, 6, d) for p in range(6) for i in range(len(FONTS)) if os.path.exists(FONTS[i])]
        with Pool(3) as p:
            for x in p.imap_unordered(render, J): print(*x, flush=True)
    else: fit(d)
