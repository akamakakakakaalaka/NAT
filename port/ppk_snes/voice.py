#!/usr/bin/env python3
"""The sounds of the SNES side as the driver plays them: BRR sample + pitch + ADSR -> samples, and the numbers they are compared by.

  Sounds(raw)     raw: {hash: (BRR, loop block)}
    .tone(h, root, key, adsr)    overtones 1-10 and level after .05 .15 .4 .9 s (as in nick_natsume/sound.py)
    .drum(h, pitch, adsr)        numbers of a drum hit (sound.hit): kind, middle of the spectrum, length, share of lows and highs"""
import os, sys, math, functools
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), 'nick_natsume')]
import sound
RATE = [0, 2048, 1536, 1280, 1024, 768, 640, 512, 384, 320, 256, 192, 160, 128, 96, 80, 64, 48, 40, 32, 24, 20, 16, 12, 10, 8, 6, 5, 4, 3, 2, 1]; FS = 32000


def brr(raw, loops=0, loop=-1):
    """BRR -> samples (float, 16 bit scale); the loop appended `loops` more times with its own filter memory"""
    o = []; p1 = p2 = 0; n = len(raw) // 9; seq = list(range(n)) + (list(range(loop, n)) * loops if loop >= 0 else [])
    for b in seq:
        h = raw[9 * b]; sh = h >> 4; f = h >> 2 & 3
        for i in range(16):
            s = raw[9 * b + 1 + i // 2]; s = s >> 4 if i % 2 == 0 else s & 15; s = s - 16 if s > 7 else s; s = (s << sh) >> 1 if sh <= 12 else (-2048 if s < 0 else 0)
            if f == 1: s += p1 + (-p1 >> 4)
            elif f == 2: s += (p1 << 1) + (-(p1 * 3) >> 5) - p2 + (p2 >> 4)
            elif f == 3: s += (p1 << 1) + (-(p1 * 13) >> 6) - p2 + (p2 * 3 >> 4)
            s = max(-32768, min(32767, s)); s = (s << 1 & 0xffff); s = s - 65536 if s > 32767 else s; p2 = p1; p1 = s; o.append(s)
    return np.array(o, float)


@functools.lru_cache(None)
def env(a1, a2, secs=1.0, step=64):
    """level (0..1) every `step` samples with the key held; a1 with bit 7 clear: GAIN in a2"""
    n = int(secs * FS / step); o = np.zeros(n); e = 0; st = 0
    if not a1 & 128:
        g = a2
        if not g & 128: return np.full(n, (g & 127) * 16 / 2047)
        r = RATE[g & 31]; md = g >> 5 & 3
        for i in range(n):
            o[i] = e / 2047; k = step // r if r else 0
            for _ in range(k): e = e - 32 if md == 0 else e - ((e - 1 >> 8) + 1) if md == 1 else e + 32 if md == 2 else e + (32 if e < 0x600 else 8); e = max(0, min(2047, e))
        return o
    ar, dr, sl, sr = a1 & 15, a1 >> 4 & 7, a2 >> 5, a2 & 31; R = (RATE[ar * 2 + 1], RATE[dr * 2 + 16], RATE[sr] if sr else 0); acc = 0
    for i in range(n * step // 8):
        if i % (step // 8) == 0: o[i // (step // 8)] = e / 2047
        r = R[st]
        if not r: continue
        acc += 8
        while acc >= r:
            acc -= r
            if st == 0:
                e += 1024 if ar == 15 else 32
                if e >= 2040: e = min(e, 2047); st = 1; break
            else:
                e -= (e - 1 >> 8) + 1; e = max(e, 0)
                if st == 1 and e >> 8 <= sl: st = 2; break
    return o


class Sounds:
    def __init__(self, raw): self.raw = raw; self.w = {}
    def wave(self, h):
        """-> samples long enough for a second at low pitch, loop start, loop length"""
        if h not in self.w:
            r, lb = self.raw[h]; n = len(r) // 9 * 16
            if lb >= 0: x = brr(r, 1, lb); L = n - lb * 16; self.w[h] = (x, n, L)
            else: self.w[h] = (brr(r), None, 0)
        return self.w[h]
    def play(self, h, ratio, adsr, secs=1.0):
        x, n, L = self.wave(h); m = int(secs * FS); p = np.arange(m) * ratio
        if n is not None: p = np.where(p >= n, n + (p - n) % L, p)
        i = p.astype(int); ok = i < len(x) - 1; y = np.zeros(m); i, f = i[ok], (p - p.astype(int))[ok]; y[ok] = x[i] * (1 - f) + x[np.minimum(i + 1, len(x) - 1)] * f; e = env(adsr[0], adsr[1], secs); return y * np.interp(np.arange(m) / 64, np.arange(len(e)), e)
    @functools.lru_cache(None)
    def tone(self, h, root, key, adsr):
        y = self.play(h, 2 ** ((key - root) / 12), adsr, 1.0); hz = 440 * 2 ** ((key - 69) / 12)
        if abs(y).max() < 50: return None
        return np.concatenate([sound.over(y[1600:], FS, hz), sound.shape(y, FS, None)])
    @functools.lru_cache(None)
    def drum(self, h, pitch, adsr): return sound.hit(self.play(h, 2 ** (pitch / 12), adsr, 1.0) / 32768., FS)
    @functools.lru_cache(None)
    def loud(self, h, pitch, adsr):
        """level (rms of the loudest 60 ms) of a note at full volume, in dB"""
        y = self.play(h, 2 ** (pitch / 12), adsr, .5); q = np.convolve(y ** 2, np.ones(1920) / 1920, 'valid')[::64]; return 10 * math.log10(q.max() + 1e-3)
