"""Makes a clean soundfont note sound like a cartridge sample: one recording stretched over the keyboard, 8 bits, low rate,
cut short, looped, and shaped by whatever envelope the composer put on it."""
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly
from fractions import Fraction
SR = 22050; N = int(1.6 * SR); HOLD = SR


def stretch(y, s):
    """read s semitones faster or slower"""
    if abs(s) < .3: return y
    r = Fraction(2 ** (-s / 12)).limit_denominator(40); return resample_poly(y, r.numerator, r.denominator).astype(np.float32)


def hold(y, h, f0):
    """a held note of HOLD samples from one that was held for h samples: loop the end of the held part (whole periods, cross-faded)"""
    if h >= HOLD: return y[:HOLD]
    P = SR / f0 if f0 else SR / 100; L = max(1, round(.22 * SR / P)) * P; L = int(round(L)); a = h - L
    if a < L // 2: return np.pad(y[:h], (0, HOLD - h))
    out = np.zeros(HOLD, np.float32); out[:h] = y[:h]; x = min(L // 3, 600); b = h
    loop = y[a:h].copy(); w = np.linspace(0, 1, x); loop[-x:] = loop[-x:] * (1 - w) + y[a - x:a] * w; out[h - x:h] = loop[-x:]
    while b < HOLD: m = min(L, HOLD - b); out[b:b + m] = loop[:m]; b += m
    return out


def quality(y, rng, lo=1800):
    fc = float(np.exp(rng.uniform(np.log(lo), np.log(10500))))
    if fc < 9500: y = sosfilt(butter(8, fc / (SR / 2), output='sos'), y)
    p = np.abs(y).max() + 1e-9; b = rng.uniform(28, 127); return (np.round(y / p * b) / b).astype(np.float32)


def melodic(y, f0, rng):
    """-> (clip, its f0)"""
    s = float(np.clip(rng.normal(0, 4.5), -12, 12)) if rng.random() < .75 else 0.0; r = 2 ** (s / 12); z = stretch(y, s); f = f0 * r; h = int(HOLD / r)
    body = hold(z, min(h, len(z)), f); rel = z[h:h + N - HOLD] if h < len(z) else np.zeros(0, np.float32); t = np.arange(N - HOLD) / SR
    if rng.random() < .5 or len(rel) < 200 or h > HOLD:                                        # an own, short release
        k = body[-1500:]; P = SR / f; L = max(1, round(1400 / P)) * P; tail = np.interp((np.arange(N - HOLD) % L) + HOLD - L, np.arange(HOLD), body) * np.exp(-t / rng.uniform(.002, .12))
    else: tail = np.pad(rel, (0, N - HOLD - len(rel)))
    x = np.concatenate([body, tail]).astype(np.float32); T = np.arange(N) / SR; q = rng.random()
    if q < .28: x *= np.exp(-T * 6.9 / rng.uniform(.2, 4))
    elif q < .45: x *= np.clip(1 - T / rng.uniform(.12, 1.6), 0, 1)
    elif q < .55: a = rng.uniform(.05, .4); lv = rng.uniform(.15, .7); x *= np.maximum(1 - T / a * (1 - lv), lv)
    if rng.random() < .15: a = int(rng.uniform(.01, .25) * SR); x[:a] *= np.linspace(0, 1, a)
    return quality(x, rng), f


def drum(y, rng):
    s = float(np.clip(rng.normal(0, 4), -10, 10)) if rng.random() < .75 else 0.0; x = stretch(y, s); x = np.pad(x, (0, max(0, N - len(x))))[:N]; T = np.arange(N) / SR; q = rng.random()
    if q < .3: x = x * np.exp(-T * 6.9 / rng.uniform(.1, 1.2))
    elif q < .5: a = rng.uniform(.04, .6); x = x * np.clip((a - T) / .02, 0, 1)
    return quality(x, rng, 2200)
