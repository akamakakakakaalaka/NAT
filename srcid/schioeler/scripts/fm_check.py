"""Tell FM (synth) renders from PCM recordings inside a SoundFont, so that fonts built from FM renders count only through
their PCM samples (a synth render is not a recording, so it cannot be a source product).

For each sample, the steady part (from 20% in) is compared with itself one period later (sub-sample period, gain matched).
A synth render repeats almost exactly; a recording does not. Residual in dB of the cycle-to-cycle difference:
  below -35 dB   'synthetic'   (FM-PCM GM's soft electric pianos: -44 to -47 dB)
  -35 to -25 dB  'borderline'
  above -25 dB   'recording'   (FM-PCM GM's harmonica, voices, strings, pianos: -4 to -21 dB)
  no period      'aperiodic'   (drums, noise)
  too short      'short'
A match on a font listed in fm_fonts.json counts only if its sample is 'recording' or 'aperiodic'.

usage: python3 -I fm_check.py <font.sf2> <name in reports> "<why>" [fm_fonts.json]   (adds or replaces that font's entry)"""
import sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ms')); sys.path.insert(0, HERE)
import sf2


def resid(x, N=4096, maxlag=2400):
    x = np.asarray(x, dtype=np.float64); n = len(x)
    st = n // 5
    if n - st < N + maxlag + 4: st = max(0, n - N - maxlag - 4)
    seg = x[st:]
    if len(seg) < N + 40: return None
    seg = seg - seg.mean(); a = seg[:N]; ea = np.dot(a, a)
    if ea < 1e-9: return None
    L = min(maxlag, len(seg) - N - 2)
    r = np.array([np.dot(a, seg[l:l + N]) / np.sqrt(ea * np.dot(seg[l:l + N], seg[l:l + N]) + 1e-18) for l in range(L + 1)])
    below = np.where(r[12:] < 0.5)[0]
    if not len(below): return None
    s0 = 12 + below[0]; P = s0 + int(np.argmax(r[s0:]))
    if P >= L or r[P] < 0.6: return 'aperiodic'
    y0, y1, y2 = r[P - 1], r[P], r[P + 1]; Pf = P + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-12)
    t = np.arange(len(seg)); sh = np.interp(t - Pf, t, seg)
    m = slice(int(Pf) + 2, min(len(seg), int(Pf) + 2 + 4 * N))
    y, z = seg[m], sh[m]; g = np.dot(y, z) / (np.dot(z, z) + 1e-12)
    return round(float(10 * np.log10(np.sum((y - g * z) ** 2) / (np.sum(y ** 2) + 1e-12) + 1e-12)), 1)


def klass(v):
    if v is None: return 'short'
    if v == 'aperiodic': return 'aperiodic'
    return 'synthetic' if v < -35 else 'borderline' if v < -25 else 'recording'


if __name__ == '__main__':
    src, name, why = sys.argv[1:4]
    out = sys.argv[4] if len(sys.argv) > 4 else os.path.join(HERE, 'fm_fonts.json')
    d = sf2.read(src); seen = set(); S = {}
    for s in d['shdr']:
        nm = s['name'].strip(); k = (s['start'], s['end'])
        if nm == 'EOS' or k in seen: continue
        seen.add(k); v = resid(d['smpl'][s['start']:s['end']])
        S[nm] = dict(cls=klass(v), resid_db=v if isinstance(v, float) else None)
    db = json.load(open(out)) if os.path.exists(out) else {}
    import collections
    db[name] = dict(why=why, counts=dict(collections.Counter(x['cls'] for x in S.values())), samples=S)
    json.dump(db, open(out, 'w'), indent=1, ensure_ascii=False)
    print(name, db[name]['counts'])
