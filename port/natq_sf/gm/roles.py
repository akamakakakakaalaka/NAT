"""roles.py <capture dir> nat|qt <out.pkl>: every note of the captured songs with its sound, true pitch, place in the bar and part in the arrangement.
Sounds: 'pcm <hash>' (a recording several games share is one), 'pulse <duty>[><duty>@<frames>][~<pitch slide>]', 'wave <hash>', 'noise <key or macro>'. The part is judged for stretches of up to 32 notes with one sound on one channel, from the bytecode's exact onsets:
bass (lowest voice, low), echo (another channel's notes again, later), double (the same notes at the same time), arpeggio (quick repeating figure), pad (long notes under others), chords (repeated notes in harmony), harmony (same rhythm as a higher voice), lead (highest voice), counter (anything else)."""
import sys, os, glob, pickle, hashlib, collections, json
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R0 = os.path.dirname(os.path.dirname(os.path.dirname(H))); sys.path[:0] = [H, os.path.dirname(H), R0 + '/gax/gm', R0 + '/analysis/drvstats']
import pitch as P, struct
FPS = 59.7275; SAME = {'Medarot G (2002-07-19)(Natsume)[GBA]'}            # the same game as Medabots AX
ROLES = ('bass', 'echo', 'double', 'arpeggio', 'pad', 'chords', 'harmony', 'lead', 'counter')


def beat(on):
    """frames per quarter: the strongest repeat distance of the onsets, sharpened on their sixteenths"""
    on = np.unique(on)
    if len(on) < 16: return None
    x = np.zeros(int(on[-1]) + 1); x[on] = 1; lags = np.arange(18, 61); ac = np.array([(x[:-l] * x[l:]).sum() for l in lags]) if len(x) > 80 else None
    if ac is None: return None
    c = [lags[i] for i in np.argsort(-ac)[:4]]; best = (0, None)
    for b in c:
        g = np.arange(b - .8, b + .8, .01); s = np.abs(np.exp(2j * np.pi * 4 * np.outer(1 / g, on)).sum(1)) * (1 + .25 * ac[b - 18] / ac.max()); i = int(np.argmax(s)); best = max(best, (float(s[i]), float(g[i])))
    return best[1]


def true_pitch(x, rate, loop):
    """MIDI pitch of a recording at its own rate and how clear it is"""
    y = x.astype(float)
    if loop: a, b = loop; y = np.concatenate([y[:b], np.tile(y[a:b], int(min(400, rate * .8 / (b - a))) + 1)])[:int(rate * 1.6)]
    v = []; w = int(.09 * rate); w = max(512, w)
    for a in range(int(.03 * rate), max(int(.03 * rate) + 1, len(y) - w), max(1, w // 3)):
        z = y[a:a + 2 * w]; q = np.sqrt((z ** 2).mean())
        if q < .02 * np.abs(y).max(): continue
        p, c = P.periods(z, rate)
        if p: v.append((69 + 12 * np.log2(rate / p / 440), c, q))
    if not v: return None, 0.
    v = np.array(v); o = np.argsort(v[:, 0]); cw = np.cumsum((v[:, 1] * v[:, 2])[o]); m = v[o][np.searchsorted(cw, cw[-1] / 2), 0]; near = np.abs(v[:, 0] - m) < .5; return float(m), float((v[:, 1] * near * v[:, 2]).sum() / v[:, 2].sum())


def chord(x, rate, loop, m):
    """semitones from the shared period up to the root when the recording is a power chord or has even partials only (its partials 5, 7, 11, 13 are missing): 12, or 24 for a fifth below its root"""
    f0 = 440 * 2 ** ((m - 69) / 12); y = x.astype(float)
    if loop: a, b = loop; y = np.concatenate([y[:b], np.tile(y[a:b], int(min(400, rate * 1.2 / (b - a))) + 1)])
    y = y[int(.03 * rate):][:int(rate)]
    if len(y) < 512: return 0
    N = 1 << 18; A = np.abs(np.fft.rfft((y - y.mean()) * np.hanning(len(y)), N)); q = lambda f: A[int(f * .982 / rate * N):int(f * 1.018 / rate * N) + 2].max() if f * 1.02 < rate / 2 else 0.
    d = 20 * np.log10(np.array([q(f0 * h) for h in range(1, 17)]) / A.max() + 1e-3); v = [d[h - 1] - (d[h - 2] + d[h]) / 2 for h in (5, 7, 11, 13) if d[h - 2] > -45 or d[h] > -45]
    return 0 if len(v) < 2 or np.mean(v) > -9 or d[1:8].max() < -20 else 24 if d[0] < -25 and d[1] < -25 else 12


def load(D, kind):
    """captures with the recordings read out of the songs' memory images"""
    from extract import rom_image
    PC = {}; G = []
    for f in sorted(glob.glob(D + '/*.pkl')):
        R = pickle.load(open(f, 'rb'))
        if R['kind'] != kind or R['game'] in SAME: continue
        G.append(R)
    return G


def read_pcm(img, src, off, kind):
    """(key, rate, header root, recording, loop) of the sample a note's DMA source points at"""
    h = src + off - (32 if kind == 'nat' else 38) - 0x08000000
    for o in dict.fromkeys((h, src - 0x08000000)):
        if o < 0 or o + 16 > len(img): continue
        if kind == 'nat':
            size, rate, fine, root, lp, ls = struct.unpack_from('<IHBBII', img, o)
            if 16 <= size < 0x400000 and 1000 <= rate <= 48000 and 0 < root < 128 and lp < 2 and ls <= size and o + 16 + size <= len(img): return o, float(rate), root - fine / 256 * 0, np.frombuffer(img, np.int8, size, o + 16).copy(), (ls, size) if lp and size - ls > 8 else None
        else:
            size, rate = struct.unpack_from('<IH', img, o)
            if 64 <= size < 0x200000 and 1000 <= rate <= 48000 and o + size <= len(img): return o, float(rate), 60, np.frombuffer(img, np.int8, size - 6, o + 6).copy(), None
    return None


def role(on, ln, mid, lev, oth, bt):
    """part of one stretch of notes of one channel; oth = [(onsets, ends, pitches, levels)] of the other pitched channels"""
    n = len(on); top = np.ones(n, bool); bot = np.ones(n, bool); alone = np.ones(n, bool); sync = np.zeros(n); same = np.zeros(n); delays = collections.Counter(); med = float(np.median(mid))
    for O, E, M, V in oth:
        i = np.searchsorted(O, on + 2, 'right') - 1; ok = i >= 0; j = np.maximum(i, 0); live = ok & (E[j] > on + 2); top &= ~(live & (M[j] > mid + .5)); bot &= ~(live & (M[j] < mid - .5)); alone &= ~live
        s = live & (np.abs(O[j] - on) <= 1); d = np.abs(M[j] - mid); u = s & ((d % 12 < .6) | (d % 12 > 11.4)); same = np.maximum(same, u); sync = np.maximum(sync, s & ~u)
        for a in range(n):
            lo = np.searchsorted(O, on[a] - 45); hi = np.searchsorted(O, on[a] - 2)
            for k in {int(on[a] - O[k]) for k in range(lo, hi) if abs(M[k] - mid[a]) < .6}: delays[k] += 1
    step = np.diff(on); iv = np.diff(mid); rep = float((np.abs(iv) < .5).mean()) if n > 1 else 0.; d = max(((delays[k] + delays[k + 1] + delays[k - 1]) / n, k) for k in delays) if delays else (0, 0); f = dict(top=float(top.mean()), bot=float(bot.mean()), sync=float(sync.mean()), same=float(same.mean()), rep=rep, echo=min(1., d[0]), delay=d[1], alone=float(alone.mean()))
    q = lambda k: float(np.mean(np.abs(mid[k:] - mid[:-k]) < .5)) if n > k + 3 else 0.; per = max((q(k), k) for k in range(2, 9)) if n > 8 else (0, 0); quick = n > 1 and np.median(step) <= max(6, (.3 if bt else 0) * (bt or 30)); kinds = len(set(np.round(mid[:max(8, per[1])]))); f['fig'] = per[0]
    if f['bot'] >= .7 and med < 55 and (f['alone'] < .9 or med < 48): r = 'bass'
    elif f['echo'] >= .75 and d[1] >= 3 and rep < .6 and f['same'] < .7: r = 'echo'
    elif quick and n >= 8 and kinds >= 3 and (per[0] >= .7 or np.abs(iv).mean() >= 3.5) and rep < .4: r = 'arpeggio'
    elif f['same'] >= .7 and n >= 4: r = 'double'
    elif np.median(ln) >= 1.75 * (bt or 30) and f['top'] < .6: r = 'pad'
    elif rep >= .5 and n >= 6 and f['sync'] >= .5: r = 'chords'
    elif f['sync'] >= .6 and f['top'] < .5: r = 'harmony'
    elif f['top'] >= .5: r = 'lead'
    else: r = 'counter'
    return r, f


def main(D, kind, out):
    from extract import rom_image
    G = load(D, kind); SETS = [l.rstrip('\n').split('\t')[1] for l in open(D + '/../allsets.txt')]; PCM = {}; WAV = {}; NOTES = []; SONGS = []
    for R in G:
        g = R['game']; d = next(s for s in SETS if os.path.basename(s) == g); img = rom_image(d + '/' + next(iter(R['songs'].values()))['file']); at = {}
        for n, s in sorted(R['songs'].items()):
            T = s['traces']; si = len(SONGS); N = []; by = collections.defaultdict(list)
            for x in s['notes']:
                x = x if len(x) > 14 else x + (None,)
                st = dict(s['sts'][x[5]]); ch = x[1]; L = x[3]; v = T[x[6]].astype(int); p = T[x[7]]; q = T[x[8]]; lead = 0
                if ch >= 4:
                    if not x[10] or not v[:L].any(): continue
                    k = (x[10], int(q[0]) if len(q) else 0)
                    if k not in at:
                        r = read_pcm(img, k[0], k[1], kind)
                        if r is None: at[k] = None
                        else:
                            o, rate, root, y, lp = r; e = np.flatnonzero(y); e = int(e[-1]) + 1 if len(e) else 0; cut = len(y) - e >= 64 and not lp; y2 = y[:e] if cut else y; h = hashlib.md5(y2.tobytes()).hexdigest()[:10]; at[k] = h
                            if len(y2) < 32: at[k] = None
                            else: q0 = PCM.setdefault(h, dict(pcm=y2, size=len(y), rate=rate, roots=collections.Counter(), loops=collections.Counter(), at={}, drum=collections.Counter())); q0['at'][g] = '%08x' % (o + 0x08000000); q0['loops'][lp] += 1; q0['roots'][root] += 1
                    h = at[k]
                    if h is None: continue
                    snd = 'pcm ' + h; m = 12 * np.log2(x[11] / PCM[h]['rate']); win = st.get('win'); drum = kind == 'nat' and st['mode'] == 2                 # semitones against the recording's own rate
                    if drum: PCM[h]['drum'][x[4]] += 1
                    N.append((si, ch, x[2], L, float(m), snd, 1. if v.max() > 1 else .5, x[6], x[7], x[8], x[9], x[12], x[14], x[4], win, drum, x[5])); continue
                if not v[:max(1, L)].any(): continue
                lead = int(np.flatnonzero(v)[0]) if v.any() else 0; lead = lead if lead <= 2 else 0; lev = float(v[lead:lead + 4].max())
                if ch == 3:
                    drum = kind == 'nat' and st['mode'] == 2; snd = 'noise %s' % (x[4] if kind == 'nat' else 'm%s' % st['macro']); N.append((si, ch, x[2], L, float(x[4]), snd, lev, x[6], x[7], x[8], x[9], x[12], x[14], x[4], None, drum, x[5])); continue
                a = p[lead:L] if L > lead else p[:1]; m = x[4] + (0 if kind == 'nat' else 36) - (12 if ch == 2 else 0) + (float(np.median(a[len(a) // 3:])) / 20 if len(a) else 0)
                if ch == 2:
                    c = q[:-1]; m += 12 * float(np.log2(max(1, q[-1])))                         # a shape held several times in the wave memory sounds that many times higher
                    F = np.abs(np.fft.rfft(c - c.mean()))
                    while len(c) >= 16 and F[1::2].max() < .15 * F.max(): c = np.round((c[:len(c) // 2].astype(float) + c[len(c) // 2:]) / 2).astype(int); m += 12; F = np.abs(np.fft.rfft(c - c.mean()))
                    c = min(np.roll(c, -i).tolist() for i in range(len(c))); h = hashlib.md5(bytes(c)).hexdigest()[:8]; WAV.setdefault(h, dict(cyc=c, at=collections.Counter()))['at'][g] += 1; snd = 'wave ' + h
                else:
                    sw = st.get('sw'); snd = 'pulse %d' % (q[lead] if len(q) > lead else st['duty'])
                    if sw and sw[1] != sw[2]: snd = 'pulse %d>%d@%d' % (sw[1] & 3, sw[2] & 3, sw[0])
                N.append((si, ch, x[2], L, float(m), snd, lev, x[6], x[7], x[8], x[9], x[12], x[14], x[4], None, False, x[5]))
            SONGS.append(dict(game=g, n=n, traces=T, sts=s['sts'], end=s['end'], loop=s['loop'], match=s['match'], bt=None if kind == 'qt' else beat(np.array(sorted({z[2] for z in N}))) if N else None)); NOTES.append(N)
    for h, p in PCM.items():
        lp = p['loops'].most_common(1)[0][0]; p['loop'] = lp; p['nominal'] = p['roots'].most_common(1)[0][0]; p['midi'], p['clear'] = true_pitch(p['pcm'].astype(np.float32) / 128, p['rate'], lp)
        if p['midi'] and p['clear'] > .5: p['midi'] += chord(p['pcm'], p['rate'], lp, p['midi'])
        p['root'] = p['midi'] if p['midi'] and p['clear'] > (.8 if kind == 'nat' else .5) else p['nominal']
    # ------------------------------------------------ parts
    out_n = []
    for si, N in enumerate(NOTES):
        bt = SONGS[si]['bt']; ROL = {}; ch = collections.defaultdict(list)
        for i, z in enumerate(N):
            if z[1] == 3 or z[15]: continue
            m = z[4]
            if z[1] >= 4: m += PCM[z[5][4:]]['root']
            ch[z[1]].append((z[2], z[2] + z[3], m, z[6], i))
        A = {c: tuple(np.array(q) for q in zip(*sorted(v))) for c, v in ch.items()}
        for c, (on, en, mid, lev, ix) in A.items():
            ix = ix.astype(int); ln = en - on; a = 0; lim = 4 * (bt or 40)
            while a < len(on):
                b = a + 1
                while b < len(on) and b - a < 32 and N[ix[b]][5] == N[ix[a]][5] and on[b] - en[b - 1] < lim: b += 1
                if len(on) - b < 6 and all(N[ix[k]][5] == N[ix[a]][5] for k in range(b, len(on))): b = len(on)
                r, f = role(on[a:b], ln[a:b], mid[a:b], lev[a:b], [(o[0], o[1], o[2], o[3]) for d, o in A.items() if d != c], bt) if b - a >= 3 else (None, None)
                for k in range(a, b): ROL[ix[k]] = r
                a = b
        for i, z in enumerate(N): out_n.append(z + (ROL.get(i),))
    pickle.dump(dict(kind=kind, notes=out_n, songs=SONGS, pcm=PCM, wav=WAV), open(out, 'wb')); print(kind, len(G), 'games', len(SONGS), 'songs', len(out_n), 'notes', len(PCM), 'recordings', len(WAV), 'waves')


if __name__ == '__main__': main(*sys.argv[1:4])
