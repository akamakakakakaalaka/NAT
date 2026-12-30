"""Hardware envelopes that follow a measured level curve: the GBA sound's attack, decay and release on an SNES sample with a decay of its own"""
import math, numpy as np
FPS = 59.7275; FS = 32000
RT = [0, 2048, 1536, 1280, 1024, 768, 640, 512, 384, 320, 256, 192, 160, 128, 96, 80, 64, 48, 40, 32, 24, 20, 16, 12, 10, 8, 6, 5, 4, 3, 2, 1]
_d = [2047]
while _d[-1] > 0: e = _d[-1]; _d.append(max(0, e - ((e - 1) >> 8) - 1))
DEC = np.array(_d); T = 240                                              # level after n decay steps; ticks looked at
ATT = {a: (64 * RT[a * 2 + 1] / FS if a < 15 else 2 / FS) for a in range(16)}


def table():
    t = (np.arange(T) + .5) * FS / FPS; P = []; C = []; last = len(DEC) - 1
    for sl in range(8):
        ns = int(np.nonzero(DEC <= (sl + 1) * 256)[0][0]) if sl < 7 else 0
        for d in range(8):
            if sl == 7 and d: continue
            rd = RT[d * 2 + 16]; ts = ns * rd
            for r in range(32):
                n = np.minimum(last, np.where(t < ts, t // rd, ns + ((t - ts) // RT[r] if r else 0))).astype(int); P.append((d << 4 | 0x80, sl << 5 | r)); C.append(DEC[n])
    return P, 20 * np.log10(np.array(C) / 2047 + 1e-4)


ENV, DB = table()


def db(x, floor=-48): x = np.asarray(x, float); return np.maximum(20 * np.log10(x / (x.max() + 1e-12) + 1e-9), floor)


def stretch(c, r, loop):
    """level curve of a sample read r times as fast"""
    i = np.arange(T) * r; return np.interp(i, np.arange(len(c)), c, right=(float(np.mean(c[-6:])) if loop else 0.))


def attack(c):
    """seconds until a level curve is up (its window is two ticks wide); a sound that starts within 10 dB of its peak is up at once, however it swells later"""
    c = np.asarray(c, float); m = c[:60].max(); i = int(np.nonzero(c >= .8 * m)[0][0]) if m > 0 else 0; return 0. if i <= 1 or c[:2].max() >= .32 * m else (i - .5) / FPS / .8


def fit(want, raw, length):
    """want, raw: level curves per tick (any scale). -> (adsr1, adsr2, gain curve in dB per tick still needed, error in dB)"""
    n = int(np.clip(length, 6, T)); w = np.asarray(want, float); w = w[:T] if len(w) >= T else np.concatenate([w, np.full(T - len(w), w[-1])]); a, b = db(w), db(raw); ta = attack(w); tr = attack(raw); at = 15
    if ta > .02 and ta > tr * 1.3: at = min(range(16), key=lambda k: abs(math.log((ATT[k] + .004) / (ta + .004))))
    s = int(np.clip(max(ta, tr) * FPS + 1, 1, n - 3)); k = np.arange(s, n); W = 10 ** (np.maximum(a[k], -40) / 30) * np.linspace(1, .4, len(k)); W /= W.sum()
    x = b[None, k] + DB[:, k - s]; x = np.maximum(x, -60); g = ((a[k] - x) * W).sum(1); d = np.maximum(x + g[:, None], -48) - a[k]; q = np.sqrt((d * d * W).sum(1)); over = (x + g[:, None]).max(1) - a[k].max(); j = int((q + .5 * np.maximum(over - 3, 0)).argmin())          # an envelope that is gone at once looks steady: its start gives it away
    c = np.zeros(T); c[k] = a[k] - (x[j] + g[j]); c[n:] = c[n - 1]; c[:s] = c[s]; c = np.where(a > -34, c, 0) - g[j] * 0
    return ENV[j][0] | at, ENV[j][1], c, float(q[j])


def soften(c, n, lim=2.):
    """software volume steps for what the hardware envelope cannot do: [(tick, dB)], only where it is out by more than lim dB"""
    o = []; cur = 0.
    c = np.convolve(np.pad(c, 1, 'edge'), [.25, .5, .25], 'valid')
    for t in range(0, min(n, len(c)), 2):
        v = float(np.clip(c[t], -30, 5))
        if abs(v - cur) > lim: o.append((t, v)); cur = v
    return o


def release(ticks):
    """GAIN value (exponential fall) that is 20 dB down after this many ticks; None: key off"""
    s = ticks / FPS
    if s < .016: return None
    n = 589.; r = min(range(1, 32), key=lambda k: abs(math.log(n * RT[k] / FS / s))); return 0xA0 | r


if __name__ == '__main__':
    t = np.arange(T); f = lambda x: 10 ** (x / 20)
    for nm, w in (('steady', np.ones(T)), ('decay 30 dB/s', f(-30 * t / FPS)), ('fast then held', np.maximum(f(-90 * t / FPS), .3)), ('slow in', np.minimum(1, t / 20))): r = fit(w, np.ones(T), 100); print(nm, hex(r[0]), hex(r[1]), 'err %.2f dB' % r[3], soften(r[2], 100)[:4])
    print([(x, hex(release(x) or 0)) for x in (.5, 2, 5, 10, 20, 40, 100)])
