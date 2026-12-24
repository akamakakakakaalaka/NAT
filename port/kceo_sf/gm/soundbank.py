"""soundbank.py <work dir> <out dir>: the sounds of sounds.py as playable fonts, one per game, in the layout gax/gm/onefont.py reads (<game>/<game> GM.sf2); each sound in the font of the game that plays it most.
Every sound is there twice: as a preset (bank 0.., at its true pitch, with the envelope the games play it with; vibrato is left to the MIDI's modulation wheel) and as a key of a kit (bank 128, programs 0..), as the games play it: at their usual pitch, with pitch slides and loudness moves inside the recording.
bank.json says where each sound is. Names come from <work>/labels_gm.json ({sound key: {"name", ...}})."""
import sys, os, json, math, pickle, collections
import numpy as np
import scipy.signal
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(os.path.dirname(H))); sys.path[:0] = [H, os.path.dirname(H), R + '/gax/gm']
import sf2
FPS = 59.7275; tc = sf2.timecents


def envelope(s):
    """the games' envelope as generators: hold, fall to a level, release (a soundfont's fall and release run over 100 dB)"""
    e = s['env']; g = {}
    if s['kind'] == 'pulse' or s['kind'] == 'noise' or s['kind'] == 'wave' or (e.get('decay', 0) > .05 and e.get('sustain', 0) < -1):
        if e.get('decay', 0) > .05 and e.get('sustain', 0) < -1: g = dict(holdVolEnv=tc(max(e['hold'], .5) / FPS), decayVolEnv=tc(100 / e['decay'] / FPS), sustainVolEnv=int(min(1000, -10 * e['sustain'])))
    r = e.get('release') or 0; g['releaseVolEnv'] = tc(min(2.5, max(.06, 100 / r / FPS if s['kind'] == 'pcm' and s['tail'] > 6 and r > .05 else max(2, s['tail']) / FPS))); return g


WHEEL = dict(freqVibLFO=int(round(1200 * math.log2(5.5 / 8.176))))      # no vibrato of its own: depth 0. Only the speed is set, for when the MIDI's modulation wheel asks for one


def baked(s):
    """one note of a hit as the games play it, played out to its end: (recording at its own rate, loop or None)"""
    d = s['pcm']; b = np.array([0.] if s['vib'] or not s['bend'] else s['bend']); v = np.array(s['vol'] or [1.]); k0 = 60 if not s['pitched'] or not s['u']['keys'] else float(np.median(list(s['u']['keys'].elements()))); r = 2 ** ((k0 - s['root']) / 12); T = len(v) / FPS
    n = int(min(3., T + .02 if s['loop'] or np.abs(b).max() > .15 or v.min() < .9 else len(d) / s['rate'] / r) * s['rate'] * r); t = np.arange(n); f = t / (s['rate'] * r) * FPS
    p = np.concatenate([[0], np.cumsum(2 ** (np.interp(f, np.arange(len(b)), b) / 12))[:-1]]) if np.abs(b).max() > .15 else t.astype(float)
    if s['loop']: a, e = s['loop']; p = np.where(p >= e, a + (p - a) % (e - a), p)
    y = np.interp(p, np.arange(len(d)), d, right=0) * np.interp(f, np.arange(len(v)), np.minimum(v, 1.2))
    if n / (s['rate'] * r) > T: w = f > len(v) - 1; y[w] *= 10 ** (-(f[w] - len(v) + 1) * 3 / 20)
    q = np.where(np.abs(y) > np.abs(y).max() * 10 ** (-66 / 20))[0]; y = y[:q[-1] + 1] if len(q) else y; w = min(48, len(y) // 8)
    if w: y[-w:] *= np.linspace(1, 0, w)
    q = s['rate'] * r
    if q > 48000: y = scipy.signal.resample(y, max(16, int(round(len(y) * 32000 / q)))); q = 32000.
    return y.astype(np.float32), q


def sample(name, pcm, rate, root, loop=None):
    """a recording that sounds as recorded at MIDI pitch `root` (which may be broken)"""
    R = int(round(root)); c = int(round((R - root) * 100))
    while R > 127: R -= 12; rate /= 2
    while R < 0: R += 12; rate *= 2
    while rate > 50000: rate /= 2; R -= 12
    if R < 0: raise ValueError(name)
    return sf2.Sample(name, np.clip(np.round(pcm * 32767), -32768, 32767).astype(np.int16), int(round(rate)), R, c, loop)


def main(W, out):
    E = pickle.load(open(W + '/sounds.pkl', 'rb')); L = json.load(open(W + '/labels_gm.json')) if os.path.exists(W + '/labels_gm.json') else {}; own = collections.defaultdict(list); rows = []
    for s in E: s.update({k: v for k, v in L.get(s['key'], {}).items() if k == 'root'}); own[s['u']['per'].most_common(1)[0][0]].append(s)
    for g, v in sorted(own.items()):
        v.sort(key=lambda s: -s['u']['n']); P = []; kits = collections.defaultdict(list)
        for i, s in enumerate(v):
            name = L.get(s['key'], {}).get('name', s['key'])[:20]; slot = (i // 128, i % 128); kit, key = i // 100, i % 100 + 14; y, rate = baked(s)
            P.append(sf2.Preset(name, *slot, [(sf2.Instrument(name, [sf2.Zone(sample(name, s['pcm'], s['rate'], s['root'], s['loop']), 0, 127, {**envelope(s), **WHEEL})]), 0, 127, {})])); kits[kit].append(sf2.Zone(sample(name, y, rate, key), key, key, {'releaseVolEnv': tc(100.)}))
            rows.append(dict(id=s['id'], key=s['key'], kind=s['kind'], game=g, slot=slot, kit=(128, kit, key), name=name, ids=s['ids'], n=s['u']['n'], per=dict(s['u']['per'])))
        for k, z in kits.items(): P.append(sf2.Preset('kit %d' % k, 128, k, [(sf2.Instrument('kit %d' % k, z), 0, 127, {})]))
        os.makedirs('%s/%s' % (out, g), exist_ok=True); sf2.write('%s/%s/%s GM.sf2' % (out, g, g), P, g)
    json.dump(sorted(rows, key=lambda r: r['id']), open(out + '/bank.json', 'w'), indent=0); print(len(rows), 'sounds in', len(own), 'fonts')


if __name__ == '__main__': main(*sys.argv[1:3])
