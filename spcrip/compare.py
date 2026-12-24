#!/usr/bin/env python3
"""Which ripped songs does an existing SPC set already have? Both are played and compared note by note.
    python3 compare.py rip_dir set_dir [--sec 90]"""
import sys, os, glob, subprocess, tempfile, hashlib
import numpy as np
TOOL = os.environ.get('SPCNOTES', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build', 'spcnotes'))
NOTE = np.dtype([('t', '<f4'), ('voice', '<u2'), ('pitch', '<u2'), ('src', '<u2'), ('vol', '<u2')])


CACHE = os.environ.get('SPCCACHE', os.path.join(tempfile.gettempdir(), 'spcrip-cache'))


def cached(files, sec, jobs):
    """play(), kept on disk by content"""
    os.makedirs(CACHE, exist_ok=True); key = {f: os.path.join(CACHE, hashlib.sha1(open(f, 'rb').read()).hexdigest()[:20] + '_%d.npz' % sec) for f in files}
    todo = [f for f in files if not os.path.exists(key[f])]
    for f, (n, r) in zip(todo, play(todo, sec, jobs=jobs) if todo else []):
        with open(key[f] + '.%d' % os.getpid(), 'wb') as h: np.savez(h, n=n, r=r)
        os.replace(key[f] + '.%d' % os.getpid(), key[f])
    out = []
    for f in files: z = np.load(key[f]); out.append((z['n'], z['r']))
    return out


def play(files, sec=90, wav=None, jobs=4):
    """[(notes, loudness per 0.1 s)] per file"""
    parts = [files[k::jobs] for k in range(jobs)]; run = []
    for p in parts:
        if not p: continue
        t = tempfile.mktemp(suffix='.bin'); q = subprocess.Popen([TOOL, str(sec), t] + (['-w', wav] if wav else []), stdin=subprocess.PIPE); q.stdin.write(('\n'.join(p) + '\n').encode()); q.stdin.close(); run.append((q, t, p))
    out = {}
    for q, t, p in run:
        assert q.wait() == 0; b = open(t, 'rb').read(); os.remove(t); o = 0
        for f in p:
            n, m = np.frombuffer(b, '<u4', 2, o); o += 8; a = np.frombuffer(b, NOTE, n, o); o += int(n) * NOTE.itemsize; r = np.frombuffer(b, '<f4', m, o); o += int(m) * 4; out[f] = (a, r)
    return [out[f] for f in files]


def alike(a, b, sec=90):
    """share of the shorter's notes that the other plays at the same time (one constant shift), pitch and voice equal;
    also how many notes that rests on"""
    a, b = a[:900], b[:900]
    if not len(a) or not len(b): return 0., 0
    sec = min(sec, *(x['t'][-1] + 1 for x in (a, b) if len(x) == 900), sec)
    ka = a['voice'].astype(int) << 14 | a['pitch']; kb = b['voice'].astype(int) << 14 | b['pitch']
    best = 0., 0; ia = {}
    for i, k in enumerate(ka.tolist()): ia.setdefault(k, []).append(i)
    d = [a['t'][i] - t for k, t in zip(kb.tolist(), b['t'].tolist()) for i in ia.get(k, ())[:400]]
    if not d: return best
    d = np.array(d); d = d[np.abs(d) < sec]
    if not len(d): return best
    h = np.bincount(np.round((d + sec) / .02).astype(int)); h = np.convolve(h, [1, 1, 1], 'same')
    for c in np.argsort(-h)[:4]:
        s = c * .02 - sec; lo, hi = max(a['t'][0], b['t'][0] + s) - .05, min(sec, sec + s) - .5
        A = (a['t'] >= lo) & (a['t'] <= hi); B = (b['t'] + s >= lo) & (b['t'] + s <= hi); n = min(A.sum(), B.sum())
        if n < min(len(a), len(b), 4) or n < .25 * min(len(a), len(b)): continue
        tb = {}
        for k, t in zip(kb[B].tolist(), (b['t'][B] + s).tolist()): tb.setdefault(k, []).append(t)
        hit = sum(1 for k, t in zip(ka[A].tolist(), a['t'][A].tolist()) if any(abs(t - u) < .06 for u in tb.get(k, ())))
        v = hit / max(A.sum(), B.sum()) if n else 0
        if v > best[0]: best = float(v), int(n)
    return best


def grams(a):
    """set of (voice, two pitches in a row) of the first notes: a cheap first look"""
    out = set()
    for v in range(8):
        p = a['pitch'][a['voice'] == v][:400].astype(int); out |= set((v << 28 | p[:-1] << 14 | p[1:]).tolist()) if len(p) > 1 else {v << 28 | int(x) for x in p}
    return out


def tune(a, k=4):
    """runs of k pitches in one voice, as a set: does not care about tempo or start"""
    out = set()
    for v in range(8):
        p = a['pitch'][a['voice'] == v].tolist(); out |= {tuple(p[i:i + k]) for i in range(len(p) - k + 1)}
    return {x for x in out if len(set(x)) > 1}


def same_tune(a, b):
    """share of the shorter song's runs that the other one has too (0 when there is little to go by)"""
    x, y = tune(a), tune(b); n = min(len(x), len(y)); return len(x & y) / n if n >= 8 else 0.


def ranked(n, set_notes, set_grams, sec, top=6):
    """[(score, notes, index)] of the set's songs nearest to n, best first"""
    g = grams(n); c = np.array([len(g & h) / max(1, min(len(g), len(h))) for h in set_grams])
    out = []
    for j in np.argsort(-c)[:top]: v, k = alike(n, set_notes[j], sec); u = same_tune(n, set_notes[j]); out.append((max(u, v), k, int(j)))
    return sorted(out, reverse=True)


if __name__ == '__main__':
    sec = 60; J = int(os.environ.get('JOBS', 4)); A = sorted(glob.glob(glob.escape(sys.argv[1]) + '/*.spc')); B = sorted(glob.glob(glob.escape(sys.argv[2]) + '/**/*.spc', recursive=True)); P = cached(A + B, sec, J); pa, pb = P[:len(A)], P[len(A):]
    used = set(); G = [grams(m) for m, _ in pb]
    for f, (n, r) in zip(A, pa):
        s = ranked(n, [m for m, _ in pb], G, sec); used.add(s[0][2]) if s[0][0] > .5 else 0
        print('%-8s notes %4d loud %5.0f end %4.1f | %s' % (os.path.basename(f)[:-4], len(n), r.max() if len(r) else 0, np.flatnonzero(r > 30)[-1] / 10 if (r > 30).any() else 0, ' ; '.join('%.2f(%d) %s' % (v, k, os.path.basename(B[j])[:44]) for v, k, j in s[:2])))
    print('in the set but not matched:', [os.path.basename(B[j]) for j in range(len(B)) if j not in used])
