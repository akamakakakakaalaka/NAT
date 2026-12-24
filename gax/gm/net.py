"""A small feed-forward classifier in plain numpy: two hidden layers, dropout, mixing of examples, label smoothing, Adam."""
import numpy as np


class Net:
    def __init__(n, sizes, seed=0):
        r = np.random.default_rng(seed); n.r = r; n.W = [(r.standard_normal((a, b)) * np.sqrt(2 / a)).astype(np.float32) for a, b in zip(sizes, sizes[1:])]; n.B = [np.zeros(b, np.float32) for b in sizes[1:]]
        n.W[-1] *= .1; n.m = [np.zeros_like(p) for p in n.W + n.B]; n.v = [np.zeros_like(p) for p in n.W + n.B]; n.t = 0

    def hidden(n, X):
        h = X
        for W, B in zip(n.W[:-1], n.B[:-1]): h = np.maximum(h @ W + B, 0)
        return h

    def logits(n, X): return n.hidden(X) @ n.W[-1] + n.B[-1]

    def proba(n, X, step=8192):
        out = []
        for i in range(0, len(X), step):
            z = n.logits(X[i:i + step]); z -= z.max(1, keepdims=True); e = np.exp(z); out.append(e / e.sum(1, keepdims=True))
        return np.concatenate(out)

    def step(n, X, T, w, lr, drop, wd):
        """one update on inputs X, target distributions T, weights w"""
        r = n.r; hs = [X]; masks = []; k = len(n.W) - 1
        for i in range(k):
            h = np.maximum(hs[-1] @ n.W[i] + n.B[i], 0)
            if drop[i]: m = (r.random(h.shape, np.float32) >= drop[i]).astype(np.float32) / (1 - drop[i]); h = h * m
            else: m = None
            hs.append(h); masks.append(m)
        z = hs[-1] @ n.W[-1] + n.B[-1]; z -= z.max(1, keepdims=True); p = np.exp(z); p /= p.sum(1, keepdims=True); loss = float(-(w * (T * np.log(p + 1e-9)).sum(1)).sum() / w.sum())
        g = (p - T) * (w / w.sum())[:, None]; gW = [None] * (k + 1); gB = [None] * (k + 1)
        for i in range(k, -1, -1):
            gW[i] = hs[i].T @ g + wd * n.W[i]; gB[i] = g.sum(0)
            if i:
                g = g @ n.W[i].T
                if masks[i - 1] is not None: g = g * masks[i - 1]
                g = g * (hs[i] > 0)
        n.t += 1; b1, b2 = .9, .999; c = lr * np.sqrt(1 - b2 ** n.t) / (1 - b1 ** n.t)
        for q, gr, m, v in zip(n.W + n.B, gW + gB, n.m, n.v): m *= b1; m += (1 - b1) * gr; v *= b2; v += (1 - b2) * gr * gr; q -= c * m / (np.sqrt(v) + 1e-8)
        return loss


def train(X, y, w, classes, hidden=(1024, 512), epochs=14, batch=512, lr=8e-4, drop=(.25, .45), noise=.12, mix=.25, smooth=.06, wd=2e-6, seed=0, note=None):
    """X standardised float32, y class numbers, w weights -> Net. Examples are drawn so that rare classes appear about as often as common ones."""
    n = Net((X.shape[1],) + tuple(hidden) + (classes,), seed); r = np.random.default_rng(seed + 1); cnt = np.bincount(y, minlength=classes).astype(float); p = w * (np.maximum(cnt, 1)[y] ** -.6); p /= p.sum(); steps = len(X) // batch; tot = steps * epochs; k = 0; cum = np.cumsum(p)
    for e in range(epochs):
        L = 0.0
        for _ in range(steps):
            i = np.searchsorted(cum, r.random(batch)).clip(0, len(X) - 1); x = X[i]; T = np.full((batch, classes), smooth / classes, np.float32); T[np.arange(batch), y[i]] += 1 - smooth
            if mix: j = r.permutation(batch); a = r.beta(mix, mix, batch).astype(np.float32); a = np.maximum(a, 1 - a)[:, None]; x = x * a + x[j] * (1 - a); T = T * a + T[j] * (1 - a)
            if noise: x = x + noise * r.standard_normal(x.shape, np.float32)
            q = k / tot; rate = lr * min(1, k / 300) * (.5 + .5 * np.cos(np.pi * q)) + 1e-6; L += n.step(x, T, np.ones(batch, np.float32), rate, drop, wd); k += 1
        if note: note(e, L / steps, n)
    return n
