"""GAX envelopes as soundfont envelopes (delay, attack, hold, decay, sustain, release) plus tremolo.

GAX envelopes are straight lines in amplitude between points on a 59.7 Hz clock; a soundfont's attack is a straight line too,
but decay and release fall in even steps of dB. fit() finds the soundfont envelope nearest to the engine's own over the time
the notes of the songs actually last."""
import os, sys, functools
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gaxsim as M
FPS = M.FPS


def model(p, t):
    """amplitude of attack a, hold h, decay d (seconds for 100 dB), sustain s (dB down) at times t"""
    a, h, d, s = p; y = np.where(t < a, t / max(a, 1e-4), 1.0); u = t - a - h
    return np.where(u > 0, 10 ** (-np.minimum(u * 100 / max(d, 1e-3), s) / 20), y)


def _key(env): return None if not env else (tuple(map(tuple, env['pts'])), env['sus'], tuple(env['loop']))


@functools.lru_cache(None)
def _fit(key, span):
    env = dict(pts=[list(p) for p in key[0]], sus=key[1], loop=key[2]); n = int(max(30, min(600, round(span * FPS))))
    y = np.array(M.env_levels(env, n), float) / 255; pk = y.max(); out = dict(a=0.0, h=0.0, d=100.0, s=0.0, gain=float(pk), trem=None)
    if pk <= 0: return dict(out, gain=0.0)
    l0, l1 = env['loop']; P = env['pts']
    if l0 < len(P) and l1 < len(P) and P[l1][0] > P[l0][0] and (env['sus'] == 255 or env['sus'] >= len(P) or P[env['sus']][0] > P[l1][0]):     # a looped stretch: tremolo
        a, b = P[l0][0], P[l1][0]; w = np.array(M.env_levels(env, b + 1), float)[a:b + 1] / 255; m = w.mean()
        if m > 0 and b - a <= 90 and w.max() > w.min() * 1.12:
            out['trem'] = dict(hz=FPS / (b - a + 1), db=float(min(20, 10 * np.log10(max(w.max(), 1e-3) / max(w.min(), w.max() / 100)))), at=a / FPS)
        y = y.copy(); y[min(a, n):] = m; pk = y.max(); out['gain'] = float(pk)
    y = y / pk; t = (np.arange(n) + .5) / FPS; w = np.ones(n); w[int(n * .7):] = .5; Y = y ** .5
    k = int(np.argmax(y >= .97)); hold = int(np.argmax(np.append(y[k:] < .85, True))); end = y[-1]
    def err(q):
        a, h, d = np.exp(q[:3]); s = q[3]; bad = max(0, -s) + max(0, s - 100) + max(0, h - 20) + max(0, d - 400) * .01
        return float((w * (model((a, h, d, min(max(s, 0), 100)), t) ** .5 - Y) ** 2).sum() / w.sum() + bad)
    best = None
    tail = np.where(y < .1)[0]; tail = [i for i in tail if i > k]; te = (tail[0] if tail else n) / FPS
    for h0 in (max(hold / FPS * .6, .004), .004):
        for s0 in (min(100, max(0, -20 * np.log10(max(end, 1e-4)))), 100.0, 3.0):
            for d0 in (max(.05, te * 3), max(.05, te)):
                r = minimize(err, [np.log(max(k / FPS * (1 - y[0] * .8), .002)), np.log(h0), np.log(d0), s0], method='Nelder-Mead', options=dict(maxiter=400, xatol=1e-3, fatol=1e-7))
                if best is None or r.fun < best.fun: best = r
    a, h, d = np.exp(best.x[:3]); s = float(min(max(best.x[3], 0), 100)); out.update(a=0.0 if a < .004 else float(a), h=0.0 if h < .004 else float(h), d=float(min(d, 100)), s=s, err=float(best.fun ** .5))
    if s < .4: out.update(d=1.0, s=0.0, h=0.0)
    return out


def release(env):
    """seconds for 100 dB after the key goes up, or None when the engine cuts the note dead"""
    if not env or env['sus'] == 255 or env['sus'] >= len(env['pts']): return None
    o = env['pts'][env['sus']][0] + 1; y = np.array(M.env_levels(env, o + 900, o), float)[o:]; z = np.where(y <= 0)[0]
    if y[0] <= 0: return .02
    k = int(z[0]) if len(z) else 900; q = np.where(y < y[0] * .25)[0]; k12 = q[0] if len(q) else k          # time to fall 12 dB
    return max(.03, (k12 + 1) / FPS * 100 / 12)


def fit(env, span):
    """span: seconds of the note to match -> dict(a, h, d, s, gain, trem, err)"""
    if not env: return dict(a=0.0, h=0.0, d=1.0, s=0.0, gain=1.0, trem=None, err=0.0)
    return dict(_fit(_key(env), round(float(span), 1)))
