"""GAX instruments as soundfont samples.

plain()  one recording with its own loop: kept as it is, only ping-pong loops unrolled and very short loops repeated.
macro()  a moving instrument (macro rows, walking loop windows) played out for many keys, each with a click-free loop of
         whole macro turns, so that its rhythm is the same on every note of the keyboard.
hit()    a drum: one note played out to its end, with its envelope, volume moves and pitch slides inside the sample."""
import os, sys
import numpy as np
from scipy.signal import resample_poly
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import gax2xm as X
import gaxsim as M
import render as R
FPS = M.FPS


def midi(hz): return 69 + 12 * np.log2(hz / 440)


def limit_rate(y, loop, rate, lo=4000, hi=48000):
    """soundfont rates run from 400 to 50000 Hz: halves or doubles what lies outside"""
    while rate > hi:
        y = resample_poly(y, 1, 2).astype(np.float32); rate /= 2
        if loop: loop = (loop[0] / 2, loop[1] / 2)
    return y, loop, rate


def plain(ins, slot, fs, P):
    """slot read at fs samples a second, period P samples -> dict(pcm, rate, loop, root)"""
    sl = ins['slots'][slot]; d = sl['data'].astype(np.float32) / 128; st = max(0, sl['start']); ls, le = sl['ls'], min(sl['le'], len(d)); loop = None
    if le > ls:
        if sl['bidir']: body = np.concatenate([d[ls:le], d[ls:le][::-1]])
        else: body = d[ls:le]
        n = len(body); head = d[st:ls] if st < ls else np.zeros(0, np.float32)
        if st > ls:                                                             # starts inside the loop
            k = min(st, le - 1) - ls; body = np.concatenate([body[k:], body[:k]])
        rep = max(1, int(np.ceil(256 / n))) + (1 if len(head) < 16 else 0)        # long enough for every player's interpolation
        y = np.concatenate([head] + [body] * rep); a = len(head)
        if a < 16: a += n
        loop = (a, len(y)); y = np.concatenate([y, body[:8] if n >= 8 else np.tile(body, 8)[:8]])
    else: y = d[st:]; y = np.concatenate([y, np.zeros(8, np.float32)])
    rate = fs; k = 0
    while rate > 48000: rate /= 2; k += 1                                         # the same data, named an octave lower
    while rate < 4000: rate *= 2; k -= 1
    return dict(pcm=y, rate=int(round(rate)), loop=loop, root=(midi(rate / P) if P else None), exact=rate, octs=k)


def looped(y, s, e):
    """y up to loop end e with a little of the loop behind it; the loop never begins within the first 16 samples, which some players need"""
    k = max(0, 16 - s); L = y[s:e]
    if k and len(L) <= k: L = np.tile(L, k // len(L) + 1)
    y = np.concatenate([y[:e], L[:k]]); s += k; e += k; return y, s, e


def cycle(ins, T=1500):
    """(first tick of the endless part, its length in ticks), or (None, None) when the macro never repeats"""
    q = R.segments(ins, 0, T); st = [tuple(a) for a in q]; wins = [sl for k, sl in enumerate(ins['slots']) if sl['b2'] and sl['i10'] and sl['u16'] and any(a[0] == k and a[2] for a in q[-240:])]
    L = None
    for n in range(1, 401):
        if st[-800:-n] == st[-800 + n:]: L = n; break
    if L is None: return None, None
    a = T - L
    while a > 0 and st[a - 1] == st[a - 1 + L]: a -= 1
    fresh = any(st[i][3] for i in range(T - L, T))                                # the sample starts anew within a turn: so does its window
    if wins and not fresh:
        w = 1
        for sl in wins:
            m = max(1, (sl['le'] - sl['ls'] - sl['i10']) // max(1, abs(sl['u14']))); w = max(w, 2 * m * sl['u16'])
        k = int(np.ceil(w / L)); L *= max(1, k)
    return a, L


def lasting(ins, note, T=700):
    """(does the instrument, envelope aside, go on for ever?, tick after which it is silent)"""
    q = R.segments(ins, note, T); u = 0.0; last = 0
    for t, (k, pitch, vol, new, snd) in enumerate(q):
        sl = ins['slots'][min(k, len(ins['slots']) - 1)]
        if sl['data'] is None: continue
        if new: u = float(sl['start'])
        if snd and vol and (sl['le'] > sl['ls'] or u < len(sl['data'])): last = t + 1
        u += X.rate_of(pitch) / FPS
    return last > T - 60, last


def macro(ins, note, P_hz, peak_rate=32000, env=False, longest=3.0):
    """one zone: the macro played on GAX note `note` -> dict(pcm, rate, loop or None, turn: seconds of one turn)"""
    q = R.segments(ins, note, 400); fs = max([X.rate_of(a[1]) for a in q if a[4] and a[2]] or [16000]); rate = int(min(peak_rate, max(5000, fs))); on, last = lasting(ins, note)
    if not on:                                                                    # a sound that ends by itself
        y = R.play(ins, note, max(2, min(last + 1, int(6 * FPS))), None, rate, env=env); k = np.where(np.abs(y) > np.abs(y).max() * .002)[0]; y = y[:k[-1] + 1] if len(k) else y[:64]; r = min(len(y), int(rate * .003)); y[len(y) - r:] *= np.linspace(1, 0, r)
        return dict(pcm=np.concatenate([y, np.zeros(16, np.float32)]), rate=rate, loop=None, turn=None)
    a, L = cycle(ins); per = rate / P_hz if P_hz and P_hz > 16 else None; cap = int(longest * FPS); restart = False
    if a is not None:
        g = R.segments(ins, note, a + 2 * L); restart = any(s[3] for s in g[max(a, 1):])
        if L > cap and not restart: a = min(a, cap)
    if a is None or L > cap:                                                      # never settles, or turns very slowly: a stretch faded into itself
        a = min(a or 0, cap); n = cap; y = R.play(ins, note, a + n + 2, None, rate, env=env); s = int(round((a + n * .22) * rate / FPS)); e = int(round((a + n) * rate / FPS))
        if per and e - s > per: e = s + int(round(np.floor((e - s) / per) * per))
        e = min(e, len(y)); m = int(min(s, (e - s) // 3)); w = np.linspace(0, 1, m); c = float(np.dot(y[e - m:e], y[s - m:s]) / np.sqrt(np.dot(y[e - m:e], y[e - m:e]) * np.dot(y[s - m:s], y[s - m:s]) + 1e-9)); c = max(0, min(1, c)); u, v = np.cos(w * np.pi / 2), np.sin(w * np.pi / 2); k = np.sqrt(u * u + v * v + 2 * c * u * v)
        y[e - m:e] = y[e - m:e] * u / k + y[s - m:s] * v / k; y, s, e = looped(y, s, e); return dict(pcm=np.concatenate([y[:e], y[s:s + 8]]), rate=rate, loop=(s, e), turn=None)
    if restart: turns = max(1, int(np.ceil(.25 * FPS / L)))
    else:                                                                         # the wave runs on: take the number of turns that ends nearest to a whole period
        best = (1e9, 1)
        for t in range(1, 65):
            n = t * L * rate / FPS
            if n > longest * rate and t > 1: break
            if n < .12 * rate and t < 64: continue
            e = abs(n / per - round(n / per)) / (n / per) * 1731 if per else 0     # cents
            if e < best[0] - .3: best = (e, t)
            if e < 1.5: break
        turns = best[1]
    n = L * turns; y = R.play(ins, note, a + n + 6, None, rate, env=env); s = int(round(a * rate / FPS)); e = int(round((a + n) * rate / FPS))
    if not restart and per:
        e2 = s + int(round(round((e - s) / per) * per))
        if e2 > s + 8 and abs(e2 - e) <= per * .51: e = e2
        m = int(min(per * 2, (e - s) // 3, s if s else 0))                        # a short cross-fade takes the rest
        if m > 8: w = np.linspace(0, 1, m); y[e - m:e] = y[e - m:e] * (1 - w) + y[s - m:s] * w
    y, s, e = looped(y, s, e); return dict(pcm=np.concatenate([y[:e], y[s:s + 8]]), rate=rate, loop=(s, e), turn=L / FPS)


def hit(ins, note, ticks=None, bend=None, vols=None, off=None, rate=None, longest=3.0, floor=.004):
    """a drum hit as one sample; bend: semitones per tick against `note`; vols: note volume per tick (0-1)"""
    n = int(longest * FPS) if ticks is None else int(min(ticks, longest * FPS)); q = R.segments(ins, note, n); top = max([X.rate_of(a[1] + (max(bend) * 32 if bend else 0)) for a in q if a[4] and a[2]] or [16000])
    rate = rate or int(min(44100, max(8000, top))); b = None if bend is None else list(bend[:n]) + [bend[-1]] * max(0, n - len(bend)); y = R.play(ins, note, n, off, rate, bend=b)
    if vols is not None:
        v = np.array(list(vols[:n]) + [vols[-1]] * max(0, n - len(vols))); y = y * np.interp(np.arange(len(y)) / rate * FPS, np.arange(n) + .5, v).astype(np.float32)
    pk = np.abs(y).max()
    if pk <= 0: return None
    k = np.where(np.abs(y) > pk * floor)[0][-1] + 1; y = y[:k].copy(); m = min(len(y) // 8, int(rate * .004)); r = min(len(y), int(rate * (.02 if k > .97 * n * rate / FPS else .002)))
    y[len(y) - r:] *= np.linspace(1, 0, r); return dict(pcm=np.concatenate([y, np.zeros(16, np.float32)]), rate=rate, loop=None)
