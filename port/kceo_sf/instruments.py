"""SF2 instruments for the catalogue entries (catalogue.py): the games' PCM samples at their own rate, tuning and
loop; the PSG as the hardware makes it (pulse duty cycles, the engine's 4-bit wave patterns held step by step,
LFSR noise at the games' settings); volume envelopes from the median per-frame envelope the games apply."""
import os, math
import numpy as np
import sf2
FPS = 59.7275
PSG_AMP = 0.5          # PSG full-scale relative to an 8-bit PCM full-scale (calibrated in calibrate step; see README)


def env_gens(curve, looped, dur_med):
    """attack / decay / sustain / release from a normalised 32-frame envelope (frames at 59.73 Hz)"""
    g = {}
    if not curve: return g
    c = np.asarray(curve, float)
    pk = int(np.argmax(c >= 0.9 * c.max())) if c.max() > 0 else 0
    if pk > 0: g['attackVolEnv'] = sf2.timecents(pk / FPS)
    tail = c[pk:]
    sus = float(np.median(c[-6:])) if len(c) >= 8 else float(c[-1])
    if looped or sus > 0.05:
        if sus < 0.98:
            target = sus + 0.1 * (1 - sus)
            d = int(np.argmax(tail <= target)) if (tail <= target).any() else len(tail)
            g['decayVolEnv'] = sf2.timecents(max(d, 1) / FPS * 2.5)     # SF2 decay is to -100 dB; the 10 % point is ~0.4 of it
            g['sustainVolEnv'] = int(min(1440, round(-200 * math.log10(max(sus, 1e-4)))))
    g['releaseVolEnv'] = sf2.timecents(0.12)
    return g


def pcm_instrument(name, e, pcm8, gens=None):
    true_root = 60 + e['tuning_offset'] + e.get('shift', 0)
    R = int(round(true_root)); corr = int(round(-(true_root - R) * 100))
    pcm = pcm8.astype(np.int16) * 256
    loop = (e['loop_start'], len(pcm)) if e['looped'] and e['loop_start'] < len(pcm) - 4 else None
    s = sf2.Sample(name, pcm, int(round(e['rate'])), R, corr, loop)
    g = env_gens(e.get('env_curve'), bool(loop), e.get('dur_med', 10))
    if not e.get('pitched'):          # a hit: plays at its own pitch on every key (drum use sets the key range)
        pass
    if gens: g.update(gens)
    return sf2.Instrument(name, [sf2.Zone(s, 0, 127, g)]), s


def pulse_sample(duty, name):
    N = 64; hi = int(N * [0.125, 0.25, 0.5, 0.75][duty])
    cyc = np.where(np.arange(N) < hi, 1.0, -1.0)
    cyc -= cyc.mean()
    pcm = (np.tile(cyc, 8) * 32767 * PSG_AMP).astype(np.int16)
    return sf2.Sample(name, pcm, 64 * 440, 69, 0, (0, len(pcm)))


def wave_sample(pattern_hex, name):
    v = np.array([int(c, 16) for c in pattern_hex], float)           # 32 steps, 4-bit
    cyc = np.repeat((v - 7.5) / 7.5, 2)                               # held: 64 samples per cycle
    cyc -= cyc.mean()
    pcm = (np.tile(cyc, 8) * 32767 * PSG_AMP).astype(np.int16)
    # the wave channel's period is 32 steps: MIDI note = wave note + 24 (capture.py) -> cycle = f(note)
    return sf2.Sample(name, pcm, 64 * 440, 69, 0, (0, len(pcm)))


def noise_sample(nr43, name, rate=32768, secs=1.0):
    s, w7, r = nr43 >> 4, (nr43 >> 3) & 1, nr43 & 7
    f = 524288.0 / (r if r else 0.5) / (2 ** (s + 1))                # LFSR clock (Hz)
    n = int(rate * secs); lfsr = 0x7FFF; out = np.empty(n)
    step = f / rate; acc = 0.0; bit = 1
    for i in range(n):
        acc += step
        while acc >= 1:
            acc -= 1
            x = (lfsr ^ (lfsr >> 1)) & 1
            lfsr = (lfsr >> 1) | (x << 14)
            if w7: lfsr = (lfsr & ~0x40) | (x << 6)
            bit = 1 - (lfsr & 1)
        out[i] = bit
    out = (out - out.mean()) * 2
    pcm = (out * 32767 * PSG_AMP).astype(np.int16)
    return sf2.Sample(name, pcm, rate, 60, 0, (0, len(pcm)))


def hw_env(key, vol):
    """the Game Boy hardware envelope: volume steps by one every step/64 s, so a fall from V lasts V*step/64 s"""
    tail = key[-2:] if key[-2:-1] in 'ud' else key[-1:]
    if tail == 's': return {}
    d, step = tail[0], int(tail[1])
    T = max(1.0, vol) * step / 64.0
    if d == 'd':
        return {'decayVolEnv': sf2.timecents(3 * T), 'sustainVolEnv': 1440, 'releaseVolEnv': sf2.timecents(0.05)}
    return {'attackVolEnv': sf2.timecents((15 - min(15, vol)) * step / 64.0), 'releaseVolEnv': sf2.timecents(0.05)}


def psg_instrument(kind, key, e, name, wave_table=None):
    if kind == 'pulse': smp = pulse_sample(int(key[0]), name)
    elif kind == 'wave': smp = wave_sample(e['pattern'] or '0123456789abcdeffedcba9876543210', name)
    else: smp = noise_sample(int(key[:2], 16), name)
    g = env_gens(e.get('env_curve'), True, e.get('dur_med', 10))
    if kind in ('pulse', 'noise'): g.update(hw_env(key, e.get('vol_med', 15)))
    return sf2.Instrument(name, [sf2.Zone(smp, 0, 127, g)]), smp
