#!/usr/bin/env python3
"""What the sounds of both sides are like, in the same numbers, so that a DS part and a Natsume voice can be compared.

  tone(...)   a pitched sound: strength of overtones 1-10 (dB under the strongest) and its level 0.05, 0.15, 0.4 and 0.9 s after the start
  drum(...)   a drum: kind (K kick, S snare/clap, H short high, C long high, T tom, P other), middle of its spectrum, length, share of lows and highs
Nothing from any game is stored in this file."""
import functools, math
import numpy as np
from scipy.signal import resample_poly
AT = (.05, .15, .4, .9); SR = 22050


def over(x, rate, hz):
    """levels of overtones 1..10 of a wave whose pitch is hz at this rate"""
    x = np.asarray(x, float)
    if len(x) < 32 or hz <= 0: return np.full(10, -30.)
    n = min(len(x), 8192); w = x[len(x) // 4 if len(x) > 4 * n else 0:][:n]; w = w * np.hanning(len(w)); N = max(16384, len(w)); F = np.abs(np.fft.rfft(w, N)); o = []
    for k in range(1, 11):
        c = k * hz * N / rate; d = max(2, N / len(w) * 1.5, c * .03); a, b = int(max(1, c - d)), int(min(len(F), c + d + 1)); o.append(F[a:b].max() if b > a else 1e-9)
    o = 20 * np.log10(np.array(o) + 1e-9); return np.maximum(-40, o - o.max())


def shape(x, rate, loop):
    """level of a sample (dB under its peak) at the times AT, its loop held"""
    x = np.abs(np.asarray(x, float)); h = max(1, int(.03 * rate)); pk = max([x[i:i + h].max() for i in range(0, min(len(x), int(rate)), h)] + [1e-9]); o = []
    for t in AT:
        i = int(t * rate)
        if loop is not None and i >= len(x) - h: L = max(1, len(x) - loop); i = loop + (i - loop) % L; s = x[max(0, i - h // 2):i + max(h, 1)]; s = s if len(s) else x[loop:]
        else: s = x[i:i + h]
        o.append(20 * math.log10(max(1e-3, (s.max() if len(s) else 0) / pk)))
    return np.maximum(-40, np.array(o))


def sus(v): return 0. if v >= 127 else -60. if v <= 0 else max(-60., 40 * math.log10(v / 127))
def fall(v): return 1e9 if v >= 127 else (0x3C00 if v == 126 else v * 2 + 1 if v < 50 else 0x1E00 // (126 - v)) / 128 * 192 / 10          # dB a second of the DS sequence player


class DS:
    def __init__(self, sets): self.s = sets; self.b = {}
    def reg(self, g, bank, prog, key):
        if (g, bank) not in self.b: self.b[(g, bank)] = self.s[g].bank(bank)
        b = self.b[(g, bank)]; R = b['prog'].get(prog, []); return b, next((r for r in R if r[0] <= key <= r[1]), None)
    @functools.lru_cache(None)
    def tone(self, g, bank, prog, key):
        b, r = self.reg(g, bank, prog, key)
        if r is None: return None
        lo, hi, war, wv, root, at, dc, su, rl, pan, kind = r; hz = 440 * 2 ** ((key - 69) / 12)
        if kind == 2: d = (wv + 1) / 8; o = np.array([20 * math.log10(abs(math.sin(math.pi * k * d)) / k + 1e-3) for k in range(1, 11)]); o -= o.max(); e = np.zeros(4)
        elif kind == 1:
            x, rate, lp = self.s[g].wave(b['war'][war], wv); rr = rate * 2 ** ((key - root) / 12); o = over(x, rr, hz); e = shape(x, rr, lp)
        else: return None
        e = e + np.array([max(sus(su), -fall(dc) * t) for t in AT]); return np.concatenate([o, np.maximum(-40, e)])
    @functools.lru_cache(None)
    def drum(self, g, bank, prog, key):
        b, r = self.reg(g, bank, prog, key)
        if r is None: return None
        lo, hi, war, wv, root, at, dc, su, rl, pan, kind = r
        if kind != 1: return dict(k='H', mid=7000., ln=.05, lo=0., hi=1.)
        x, rate, lp = self.s[g].wave(b['war'][war], wv); rr = rate * 2 ** ((key - root) / 12); n = len(x); t = np.arange(n) / rr; f = fall(dc); return hit(x * 10 ** (np.maximum(sus(su), -f * t) / 20), rr)


def hit(x, rate):
    """a drum's numbers"""
    x = np.asarray(x, float)
    if len(x) < 64: return None
    if rate > SR * 1.05 or rate < SR * .95: q = np.interp(np.arange(0, len(x) / rate, 1 / SR), np.arange(len(x)) / rate, x)
    else: q = x
    q = q[:SR * 2]; h = 220; e = np.array([np.sqrt((q[i:i + h] ** 2).mean()) for i in range(0, max(1, len(q) - h + 1), h)]); i0 = int(np.argmax(e > e.max() * .3)); lv = np.flatnonzero(e > e.max() * 10 ** (-20 / 20)); ln = (lv[-1] - i0 + 1) * h / SR if len(lv) else .01
    w = q[i0 * h:i0 * h + int(.12 * SR)]; F = np.abs(np.fft.rfft(w * np.hanning(len(w) * 2)[len(w):], 8192)) ** 2; fr = np.fft.rfftfreq(8192, 1 / SR); s = F.sum() + 1e-12; lo, hi = F[fr < 180].sum() / s, F[fr > 3000].sum() / s; mid = float(np.exp((np.log(fr[1:]) * F[1:]).sum() / max(F[1:].sum(), 1e-12))); z = F / (F.max() + 1e-12); flat = float(np.mean(z[(fr > 200) & (fr < 6000)] > 1e-3))
    k = 'K' if lo > .55 and hi < .2 else ('C' if ln > .33 else 'H') if hi > .45 and lo < .15 and mid > 2200 else 'T' if flat < .3 and mid < 700 else 'S' if flat > .45 or mid > 500 else 'P'
    return dict(k=k, mid=mid, ln=float(ln), lo=float(lo), hi=float(hi))


DUTY = (.125, .25, .5, .75)
@functools.lru_cache(None)
def duty(d): o = np.array([20 * math.log10(abs(math.sin(math.pi * k * DUTY[d & 3])) / k + 1e-3) for k in range(1, 11)]); return np.maximum(-40, o - o.max())


class Nat:
    """the sounds of one Natsume game (donor.Donor)"""
    def __init__(self, D): self.D = D
    @functools.lru_cache(None)
    def _tone(self, slot, ins, dt, key):
        if slot < 2: return np.concatenate([duty(dt), np.array([0, -2., -4., -6.])])
        if slot == 2: c = np.array(self.D.cycle(ins), float); F = np.abs(np.fft.rfft(c - c.mean())); k = max(1, -(self.D.wave_off(ins)) // 12); base = 2 ** round((self.D.wave_off(ins) + 12) / 12); o = np.array([F[i * base] if i * base < len(F) else 1e-3 for i in range(1, 11)]); o = 20 * np.log10(o + 1e-3); return np.concatenate([np.maximum(-40, o - o.max()), np.array([0, -1., -2., -3.])])
        a = self.D.ins(ins)
        if a is None: return None
        x, r, root, lp = self.D.pcm(a); rr = r * 2 ** ((key - root) / 12); hz = 440 * 2 ** ((key + int(round(self.D.true(a)[0] - root)) - 69) / 12); return np.concatenate([over(x, rr, hz), shape(x, rr, lp[0] if lp else None)])
    def tone(self, slot, x): st = x['st']; return self._tone(slot, st['ins'] if slot in (2, 8, 9) else 0, st['duty'] if slot < 2 else 0, int(round(x['key'] - x['off'])))
    @functools.lru_cache(None)
    def drum(self, slot, key):
        if slot == 9:
            a = self.D.drum(key)
            if not a: return None
            x, r, root, lp = self.D.pcm(a); return hit(x / 128., r * 2 ** ((key - root) / 12))
        s = self.D.noise(key)
        if not s: return None
        i = 0; w = 1; p = None; t = 0; first = None; top = 0; end = 0
        while i < len(s):
            b = s[i]
            if b == 0xE1: w = s[i + 1]; i += 2
            elif b == 0xE2: p = s[i + 1]; first = p if first is None else first; i += 2
            elif b & 0xF0 == 0xD0: top = max(top, b & 15); t += w; end = t if (b & 15) >= max(2, top * .15) else end; i += 1
            elif b == 0xFF: break
            else: i += 1
        p = first if first is not None else 0x11; f = 524288 / max(.5, p & 7) / 2 ** ((p >> 4) + 1); ln = end / 59.7275; return dict(k='S' if f < 30000 else 'C' if ln > .33 else 'H', mid=float(min(9000, f / 4)), ln=float(ln), lo=0., hi=float(f > 30000))


def near(a, b):
    """likeness of two tones, 0..1"""
    if a is None or b is None: return .5
    return float(np.exp(-(np.abs(np.maximum(a[:10], -30) - np.maximum(b[:10], -30)).mean() / 14 + np.abs(a[10:] - b[10:]).mean() / 22)))
def alike(a, b):
    """likeness of two drums, 0..1"""
    if a is None or b is None: return .5
    return float(np.exp(-(abs(math.log2(a['mid'] / b['mid'])) * .35 + abs(math.log2(max(a['ln'], .02) / max(b['ln'], .02))) * .3 + abs(a['lo'] - b['lo']) * .6 + abs(a['hi'] - b['hi']) * .5)))
