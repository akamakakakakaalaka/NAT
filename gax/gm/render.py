"""Band-limited playback of a GAX instrument: macro rows, walking loop windows, envelope; no aliasing, any output rate.

play(ins, note, ticks, off, rate) -> float32 (full scale = 1.0). The engine itself reads samples without interpolation;
soundfont players interpolate, so sounds for a soundfont are made (and compared) this way.
"""
import os, sys
import numpy as np
from numba import njit
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gax2xm as X
import gaxsim as M
FPS = M.FPS


@njit(cache=True)
def _walk(d, pos, back, ls, le, bidir, n, out, o):
    """reads n source samples from pos on, round the loop -> (pos, back)"""
    N = len(d)
    for k in range(n):
        out[o + k] = d[pos] if 0 <= pos < N else 0.0
        if le > ls:
            if back:
                pos -= 1
                if pos < ls: pos = ls + 1 if le - ls > 1 else ls; back = 0
            else:
                pos += 1
                if pos >= le:
                    if bidir: pos = le - 1; back = 1
                    else: pos = ls
        elif pos < N: pos += 1
    return pos, back


@njit(cache=True)
def _sinc(src, pos, cut, taps, out):
    """windowed-sinc read of src at the float positions pos; cut = cutoff per output sample (1 = source Nyquist)"""
    n = len(src)
    for i in range(len(pos)):
        p = pos[i]; c = cut[i]; h = int(taps / c) + 1; a = int(np.floor(p)) - h + 1; s = 0.0; w = 0.0
        for j in range(a, a + 2 * h):
            t = p - j; u = t / h
            if u <= -1 or u >= 1: continue
            y = t * c * np.pi; g = (np.sin(y) / y if abs(y) > 1e-6 else 1.0) * (0.5 + 0.5 * np.cos(np.pi * u)); w += g
            if 0 <= j < n: s += src[j] * g
        out[i] = s / w if w else 0.0


def segments(ins, note, ticks, T=None):
    """tick list of the macro: (slot, pitch, volume, restart, sounding)"""
    q = X.simulate(ins, int(round(note * 32)), ticks); return [(a[0], a[1], a[2], a[3] or t == 0, a[5]) for t, a in enumerate(q)]


def play(ins, note, ticks, off=None, rate=22050, env=True, taps=8, bend=None, raw=False):
    """bend: semitones per tick (list); raw: no envelope and no volume"""
    q = segments(ins, note, ticks); lev = M.env_levels(ins['env'], ticks, off) if env and not raw else [255] * ticks
    spt = rate / FPS; edges = np.round(np.arange(ticks + 1) * spt).astype(np.int64); out = np.zeros(edges[-1], np.float32)
    gain = np.zeros(ticks, np.float32); t = 0
    while t < ticks:
        e = t + 1
        while e < ticks and not q[e][3] and q[e][0] == q[t][0]: e += 1                       # one run of one sample
        sl = ins['slots'][min(q[t][0], len(ins['slots']) - 1)]
        if sl['data'] is None or not len(sl['data']): t = e; continue
        d = sl['data'].astype(np.float32); n = edges[e] - edges[t]; step = np.zeros(n)
        for k in range(t, e):
            b = bend[k] * 32 if bend is not None else 0
            step[edges[k] - edges[t]:edges[k + 1] - edges[t]] = X.rate_of(q[k][1] + b) / rate; gain[k] = (q[k][2] / 255 if q[k][4] else 0) if not raw else 1.0
        u = np.cumsum(step) ; ls, le = sl['ls'], min(sl['le'], len(d)); ls, le = (ls, le) if le > ls else (0, 0)
        win = [sl['start'], 1, 0] if sl['b2'] and sl['i10'] and sl['u16'] else None
        pad = 40; tot = int(u[-1]) + 2 * pad + 4; src = np.zeros(tot + pad, np.float32); pos, back, o = int(sl['start']), 0, pad
        if le > ls and pos >= le: pos = ls
        if win is None: _walk(d, pos, back, ls, le, int(bool(sl['bidir'])), tot - pad, src, o)
        else:
            for k in range(t, e):                                                             # the loop window moves on tick borders
                win[2] += 1
                if win[2] % sl['u16'] == 0:
                    w = win[0] + win[1] * sl['u14']
                    if w + sl['i10'] > sl['le'] and win[1] > 0: win[1] = -1
                    elif w < sl['ls'] and win[1] < 0: win[1] = 1
                    w = win[0] + win[1] * sl['u14']
                    if 0 <= w and (w + sl['i10'] <= sl['le'] or win[1] < 0): win[0] = w
                a = max(0, win[0]); b = min(a + sl['i10'], len(d)); m = int(u[edges[k + 1] - edges[t] - 1]) + pad + 1 - (o - pad) if k == e - 1 else int(u[edges[k + 1] - edges[t] - 1]) - (o - pad)
                if m > 0:
                    if pos >= b: pos = a + (pos - a) % max(1, b - a)
                    pos, back = _walk(d, pos, back, a, b, int(bool(sl['bidir'])), min(m, len(src) - o), src, o); o += m
        y = np.zeros(n); _sinc(src, u - step[0] + pad, np.minimum(1.0, 1.0 / step) * .97, taps, y); out[edges[t]:edges[e]] = y / 128
        t = e
    g = gain * np.array(lev, np.float32) / 255; r = max(1, int(rate * .0015)); G = np.repeat(g, np.diff(edges)).astype(np.float32)
    for k in range(1, ticks):                                                                 # no zipper steps
        if g[k] != g[k - 1] and not q[k][3]:
            m = min(r, edges[k + 1] - edges[k]); G[edges[k]:edges[k] + m] = np.linspace(g[k - 1], g[k], m, endpoint=False)
    return out * G


def last_level(ins, off):
    """ticks after a note-off until the envelope is silent"""
    lev = M.env_levels(ins['env'], off + 600, off); k = len(lev)
    while k > off and lev[k - 1] == 0: k -= 1
    return k
