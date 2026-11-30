"""The octave each pitched PCM sample really sounds in.
The catalogue's root is 60 + tuning_offset (+ the audio-based pitch-class shift): the pitch class is right, the octave
is the MP2000 convention (header rate = C4), which these games do not follow (their sequencer writes frequencies
directly, and each sample sounds at its recorded pitch). Played under General MIDI, a sample an octave off puts the
whole part an octave off.
The octave comes from the harmonic series: going up from two octaves below the catalogue's root, while the odd
multiples of the candidate (1f, 3f, 5f, 7f) carry almost nothing next to the even ones (2f, 4f, 6f, 8f), the real
fundamental is at 2f. Above the catalogue's root, energy at f/2, 3f/2, 5f/2 would mean the real one is lower.
usage: octave.py <catalogue dir> <out sample_octave.json> [skip game ...]"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def steady(pcm8, rate, loop_start, looped, n=8192):
    """the sample's own recording after the attack, not the tiled loop: a loop that spans several cycles with small
    differences between them repeats at the loop's rate, which adds partials at that rate that are no pitch"""
    d = pcm8.astype(float); d = d - d.mean()
    env = np.sqrt(np.convolve(d ** 2, np.ones(64) / 64, 'same')); pk = int(env.argmax())
    a = pk + int(0.01 * rate)
    seg = d[a:a + n]
    if len(seg) < 1024:
        if looped and loop_start < len(d) - 16:
            body = d[loop_start:]; seg = np.concatenate([d[a:]] + [body] * (2048 // max(1, len(body)) + 1))[:2048]
        else:
            seg = d[:n]
    return seg


def band_energy(P, f, centres, tol=0.025):
    tot = 0.0
    for c in centres:
        m = (f > c * (1 - tol)) & (f < c * (1 + tol))
        if m.any(): tot += P[m].max()
    return tot


def octave_of(pcm8, rate, loop_start, looped, root):
    """(octave correction, info): the lowest clear peak of the sample's own pitch class. A peak counts when it is
    within 25 dB of the strongest one above 50 Hz and stands 10 dB over the spectrum around it. For a single note
    that is its fundamental (or, if the fundamental is missing, the first partial heard as the pitch); for a chord
    sample it is the lowest note of the chord's root. The pitch class itself comes from the catalogue (YIN + the
    audio-based shift)."""
    seg = steady(pcm8, rate, loop_start, looped)
    if len(seg) < 512: return 0, dict(how='short')
    w = max(3, int(rate / 45))                       # take out the slow drift / rumble that 8-bit samples carry
    seg = seg - np.convolve(seg, np.ones(w) / w, 'same')
    S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 65536)); f = np.fft.rfftfreq(65536, 1 / rate); P = S ** 2
    nyq = rate / 2 * 0.9
    f_cat = 440 * 2 ** ((root - 69) / 12)
    band = (f > 50) & (f < nyq)
    Sd = 10 * np.log10(P + 1e-12); ref = Sd[band].max()
    from scipy.signal import find_peaks
    pk, _ = find_peaks(Sd, distance=8)
    found = []
    for p in pk:
        if not band[p] or Sd[p] < ref - 25: continue
        st = 12 * math.log2(f[p] / f_cat); d = st - 12 * round(st / 12)
        if abs(d) >= 0.7: continue
        around = (f > f[p] * 0.8) & (f < f[p] * 1.25) & (np.abs(f - f[p]) > f[p] * 0.03)
        if Sd[p] < np.median(Sd[around]) + 10: continue
        found.append((float(f[p]), round(float(Sd[p] - ref)), int(round(st / 12))))
    if not found: return 0, dict(how='unclear')
    found.sort(); cl = []                            # one entry per cluster (beating / vibrato splits a partial)
    for x in found:
        if cl and x[0] < cl[-1][-1][0] * 1.03: cl[-1].append(x)
        else: cl.append([x])
    found = [max(c, key=lambda x: x[1]) for c in cl]
    hz, db, k = found[0]
    def amp(c):
        m = (f > c * 0.985) & (f < c * 1.015)
        return float(S[m].max()) if m.any() and c < nyq else 0.0
    how = 'peak'
    # octave ambiguity (subharmonic-to-harmonic ratio): when the odd multiples of the lowest peak are weak next to
    # the even ones, what is heard is the octave above (a loop spanning two cycles, a 16' foundation, a sub-octave)
    for _ in range(3):
        odd = sum(amp(h * hz) for h in (1, 3, 5, 7, 9)); even = sum(amp(h * hz) for h in (2, 4, 6, 8, 10))
        if even > 0 and odd / even < 0.4 and 2 * hz < nyq / 2:
            hz *= 2; k += 1; how = 'peak-octave-up'
        else: break
    return k, dict(how=how, hz=round(hz), db=db, series=[(round(a), b) for a, b, _ in found[:6]])


def main(cdir, outp, skip):
    cat = json.load(open(os.path.join(cdir, 'catalogue.json')))
    sp = os.path.join(cdir, 'sample_shift.json'); shifts = json.load(open(sp)) if os.path.exists(sp) else {}
    out = {}; dbg = {}
    for key, e in cat['pcm'].items():
        if e['game'] in skip or not e['pitched']: continue
        pcm8 = np.load(os.path.join(cdir, 'pcm', e['file']))
        root = 60 + e['tuning_offset'] + shifts.get(key, 0)   # the catalogue's octave (not e['root'])
        k, inf = octave_of(pcm8, e['rate'], e['loop_start'], e['looped'], root)
        out[key] = k; dbg[key] = inf
    json.dump(out, open(outp, 'w'), indent=1)
    json.dump(dbg, open(outp.replace('.json', '_debug.json'), 'w'), indent=1)
    import collections
    for how in ('peak', 'peak-octave-up', 'unclear', 'short'):
        print(how, collections.Counter(v for k, v in out.items() if dbg[k].get('how') == how))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], set(sys.argv[3:]))
