"""onefont.py <folder with the per-game soundfonts> <out folder> [picks.json]: one General MIDI soundfont out of all games.
onefont.json (or the picks file given, which may carry its own name, texts and a "made" text per pick) names, for each of the 128 programs and the drum keys 27-87, the game, preset (or kit and key) and changes; the sounds themselves are read out of the finished game soundfonts (tools/make.py). Loops that click or run back and forth are
cross-faded into clean forward loops, envelopes are kept where ordinary General MIDI soundfonts behave the same way and moved to the edge of their range otherwise (course.json: how notes of 243 reference fonts run), and every preset and drum is
brought to the loudness its program or key has in those fonts (refstat.json)."""
import os, sys, json, math, re, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.dirname(H), os.path.join(os.path.dirname(os.path.dirname(H)), 'port', 'kceo_sf')]
import sf2, build as BD, patches as PA
SR = 22050; REF = BD.REF; RC = json.load(open(H + '/course.json')); T = (.25, .5, .9, 1.2); G = sf2.GEN
TOP = .98
TEXT = dict(name='GAX GM', comment='General MIDI soundfont of samples and macros from GAX sound engine games', head='General MIDI soundfont made of samples and macros from %d games with the GAX sound engine: for each program and drum key the best sound of all games.',
            note='"made of" gives sample and instrument numbers of the game\'s XM set. A * marks a stand-in: no game has a (usable) sound of that kind, so the nearest one plays.')
CHOKE = {42: 1, 44: 1, 46: 1, 71: 2, 72: 2, 73: 3, 74: 3, 78: 4, 79: 4, 80: 5, 81: 5, 86: 6, 87: 6, 29: 7, 30: 7}            # exclusive classes, as in General MIDI Level 2


class Game:
    """a finished game soundfont and its sound list"""
    def __init__(s, root, g):
        s.g = g; s.r = sf2.Reader('%s/%s/%s GM.sf2' % (root, g, g)); s.at = {(h[2], h[1]): i for i, h in enumerate(s.r.phdr[:-1])}; s.made = {}; kit = None; q = '%s/%s/%s sound list.txt' % (root, g, g)
        for l in open(q, encoding='utf-8') if os.path.exists(q) else ():
            m = re.match(r'DRUM KIT (\d+)', l)
            if m: kit = int(m[1]) - 1; continue
            m = re.match(r'\s+(\d+)\s+(\d+)  .{20} .{20} (sample|macro)\s+(.*?)  ', l)
            if m and kit is None: s.made[int(m[1]), int(m[2]) - 1] = (m[3], m[4].strip()); continue
            m = re.match(r'\s+(\d+) \S+\s+.{20} .{20} (.*)', l)
            if m and kit is not None: s.made[128, kit, int(m[1])] = ('macro' if 'baked' in m[2] or 'macro' in m[2] else 'sample', re.sub(r', (\d+ notes?|in no song).*', '', m[2]).strip())

    def take(s, bank, prog, key=None):
        """zones of a preset, or of one key of a kit, with samples and generators"""
        r = s.r; i = s.at[bank, prog]; bag = lambda B, GG, a, b: [{x: v for x, v in GG[B[k][0]:B[k + 1][0]]} for k in range(a, b)]; out = []; sg = lambda v: v - 65536 if v > 32767 else v
        for p in bag(r.pbag, r.pgen, r.phdr[i][3], r.phdr[i + 1][3]):
            if 41 not in p: continue
            n = p[41]; iz = bag(r.ibag, r.igen, r.inst[n][1], r.inst[n + 1][1]); gl = iz[0] if 53 not in iz[0] else {}
            for z in iz:
                if 53 not in z: continue
                lo, hi = (z[43] & 255, z[43] >> 8) if 43 in z else (0, 127)
                if key is not None and not lo <= key <= hi: continue
                e = {a: sg(v) for a, v in {**gl, **z}.items() if a not in (43, 44, 53)}; pcm, rate, root, corr, loop = r.sample_pcm(z[53]); on = e.pop(54, 0) & 1; root = e.pop(58, root)
                out.append(dict(pcm=pcm.astype(np.float32) / 32768, rate=rate, root=root, corr=corr, loop=tuple(map(int, loop)) if on else None, lo=lo, hi=hi, g=e))
        return dict(name=r.nm(r.phdr[i][0]), zones=out)


# ---------------------------------------------------------------- loops
def mirrored(x, a, b):
    """a loop that is played there and back again, written out: its second half is the first in reverse"""
    d = x[a:b]; return len(d) > 16 and any(float(np.abs(v - v[::-1]).max()) < 3e-4 for v in (d, d[1:], d[:-1]))


def click(x, a, b):
    """jump at the loop seam against the usual bend of the wave"""
    n = min(32, b - a); s = np.concatenate([x[max(0, b - n):b], x[a:a + n]]); d = np.abs(np.diff(s, 2)); m = min(n, b); w = np.diff(x[a:b], 2); return float(d[m - 2:m + 1].max() / (np.sqrt((w ** 2).mean()) * 3 + 1e-6)) if len(w) > 8 else 0.


def seam(x, rate, loop, f0=0):
    """cross-fades the end of the loop into what comes before its start, at the end where the waves match best. A loop that runs back and forth turns the wave round twice a pass (heard as a beat): its forward half becomes the loop. A loop that holds whole waves of `f0` keeps doing so"""
    a, b = loop; keep = x, loop; turn = mirrored(x, a, b); c0 = click(x, a, b)
    if turn: b = (a + b + 1) // 2; x = x[:b]
    n = b - a; N = int(min(.05 * rate, n // 3))
    if n < int(.03 * rate): return keep
    if a < max(24, int(.008 * rate)) and b - 2 * N > a: a = min(a + N, b - 2 * N)
    N = min(N, a)
    if N < 16: return keep
    p = x[a - N:a]; w = int(.45 * n) if turn else int(min(.012 * rate, n // 4)); E = np.arange(max(b - w, a + N), min(len(x), b + (0 if turn else w)) + 1)
    part = lambda n: np.abs(n * f0 / rate - np.round(n * f0 / rate)); whole = f0 and not turn and 1.5 < (b - a) * f0 / rate < 60 and part(b - a) < .06; bad = (part(E - a) > .1) * 9 if whole else 0
    num = np.correlate(x[E[0] - N:E[-1]], p, 'valid'); cs = np.concatenate([[0], np.cumsum(x[E[0] - N:E[-1]].astype(float) ** 2)]); q = num / np.sqrt((cs[N:] - cs[:-N]) * (p * p).sum() + 1e-9); j = int(np.argmax(q - bad - (.12 * (b - E) / n if turn else .00002 * np.abs(E - b))))
    r = float(np.clip(q[j], 0, 1)); e = int(E[j]); t = (np.arange(N) + .5) / N; f = 1 / np.sqrt((1 - t) ** 2 + t ** 2 + 2 * r * t * (1 - t)); k = math.sqrt((x[e - N:e] ** 2).mean() / ((p * p).mean() + 1e-9))
    y = x[:e].copy(); y[e - N:e] = f * ((1 - t) * x[e - N:e] + t * p * (1 + (k - 1) * (1 - t)))
    return (np.concatenate([y, y[a:a + 8]]), (a, e)) if turn or click(y, a, e) <= max(c0, .5) else keep


def autoloop(x, rate, f0):
    """a loop in the steady part of a recording that ends by itself"""
    P = rate / f0; n = len(x); w = int(.02 * rate); e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'same')); z = np.where(e > .25 * e.max())[0][-1]; best = None; cs = np.concatenate([[0], np.cumsum(x.astype(float) ** 2)])
    for a in range(int(.2 * z), int(.75 * z), max(1, int(P / 2))):
        b0 = a + max(int(.03 * rate), int(2 * P) - 3); b1 = min(z, n - w - 1)
        if b1 <= b0 + 4: continue
        u = x[a:a + w]; num = np.correlate(x[b0:b1 + w], u, 'valid'); en = cs[b0 + w:b1 + w + 1] - cs[b0:b1 + 1]; B = np.arange(b0, b1 + 1)
        s = num / np.sqrt((u * u).sum() * en + 1e-9) + .15 * np.minimum(1, (B - a) / (.15 * rate)) - .1 * np.abs(np.log(e[a] / np.maximum(e[b0:b1 + 1], 1e-6))); j = int(np.argmax(s))
        if best is None or s[j] > best[0]: best = float(s[j]), a, int(B[j])
    if best is None: return x, None
    _, a, b = best; y = x[:b + 8].copy(); return y * np.interp(np.arange(len(y)), [0, a, b], [1, 1, e[a] / max(e[b], 1e-6)]), (a, b)


# ---------------------------------------------------------------- envelopes
def env(g):
    tc = lambda k: 2 ** (g.get(G[k], -12000) / 1200); return dict(a=tc('attackVolEnv'), h=tc('holdVolEnv'), d=tc('decayVolEnv'), s=g.get(G['sustainVolEnv'], 0) / 10, r=tc('releaseVolEnv'))


def fall(f, t):
    """dB below the top of the volume envelope while the key is held"""
    t = np.asarray(t, float); u = t - f['a'] - f['h']; return np.where(t < f['a'], -20 * np.log10(np.maximum(t / max(f['a'], 1e-4), 1e-3)), np.clip(100 * u / f['d'], 0, f['s']))


def sound(z, key, sec=1.6):
    t = np.arange(int(sec * SR)) * z['rate'] * 2 ** ((key - z['root'] + z['corr'] / 100) / 12) / SR; d = z['pcm']
    if z['loop']: a, b = z['loop']; t = np.where(t >= b, a + (t - a) % (b - a), t)
    return np.interp(t, np.arange(len(d)), d, right=0)


def course(y):
    """level under its peak after .25, .5, .9 and 1.2 s, and the time it takes to rise"""
    w = int(.02 * SR); e = np.convolve(y ** 2, np.ones(w) / w, 'same')[::110]; r = SR / 110; p = e[:int(r)].max() + 1e-12; k = int(np.argmax(e[:int(r)] >= p / 2)); return [-10 * math.log10((e[int((t - .04) * r):int((t + .04) * r)].mean() + 1e-9 * p) / p) for t in T] + [k / r]


def fit(p, c, drop=None):
    """envelope of preset p as program c (from 0): the game's own where General MIDI fonts behave that way too, otherwise moved to the edge of what they do"""
    z0 = p['zones'][0]; f = env(z0['g']); q = REF['adsr'][str(c)]; keys = [36, 48] if 32 <= c < 40 else [48, 60, 72]; lo, md, hi = np.mean([RC['%d_%d' % (c, k)] for k in keys], 0); own = np.mean([course(sound(next(z for z in p['zones'] if z['lo'] <= k <= z['hi']), k)) for k in keys], 0)
    rise = own[4] + f['a'] * .6
    if rise < lo[4] * .8 and md[4] > .05: f['a'] = max(f['a'], (lo[4] + md[4]) / 2 / .7)
    elif rise > hi[4] * 1.4 + .03 and f['a'] > .03: f['a'] = max(.002, (hi[4] * 1.2 - own[4]) / .7)
    f['h'] = min(f['h'], .5); t9 = float(fall(f, .9)); now = own[2] + t9; want = float(np.clip(now, (lo[2] + md[2]) / 2, (hi[2] + md[2]) / 2)) if drop is None else drop
    if abs(want - now) > .75:
        need = max(0., want - own[2])
        if drop is None and (c in PA.SUSTAIN or md[2] < 6): f['s'] = need; f['d'] = min(f['d'], 60 / max(need, .5)) if need > .5 else 1.
        else: f['s'] = 100.; f['d'] = min(100., 100 * max(.2, .9 - f['a'] - f['h']) / max(need, .5))
    f['r'] = float(np.clip(f['r'], q['release'][0] * .7, q['release'][2] * 1.3)); tc = sf2.timecents; p['f'] = f
    p['g'] = {**{k: v for k, v in z0['g'].items() if k not in (33, 34, 35, 36, 37, 38, 54)}, G['attackVolEnv']: tc(f['a']) if f['a'] > .0015 else -12000, G['holdVolEnv']: tc(f['h']) if f['h'] > .0015 else -12000, G['decayVolEnv']: tc(min(100, max(.002, f['d']))), G['sustainVolEnv']: int(min(1000, round(f['s'] * 10))), G['releaseVolEnv']: tc(f['r'])}


# ---------------------------------------------------------------- presets and drums
def pattern(y, rate, o):
    """the hit played again every o[0] seconds, moved by the semitones of the other numbers (for effects no game has: a bird, a guiro, a bell tree); tails run into the next hits, at the end back into the start"""
    n = int(round(o[0] * rate)); x = np.zeros(n * len(o[1:]) + len(y) * 4, np.float32); L = n * len(o[1:])
    for i, s in enumerate(o[1:]): t = np.arange(0, len(y) - 1, 2 ** (s / 12)); h = np.interp(t, np.arange(len(y)), y); x[i * n:i * n + len(h)] += h
    return x, L


def gain(y, want): return 10 ** ((want - BD.loud(y)) / 20)


def program(p, c, o):
    """preset p as General MIDI program c (from 0)"""
    if o['slot'][0] == 128: p['zones'][0].update(lo=0, hi=127)
    for z in p['zones']:
        if o.get('cut') and o['cut'] * z['rate'] < len(z['pcm']): n = int(o['cut'] * z['rate']); w = max(8, min(n // 3, int(.02 * z['rate']))); z['pcm'], z['loop'] = np.array(z['pcm'][:n]), None; z['pcm'][-w:] *= np.linspace(1, 0, w)          # the game never plays on into what follows
        if o.get('reverse'): y = z['pcm'][int(o.get('start', 0) * z['rate']):]; y = y * 10 ** (o['reverse'] * np.arange(len(y)) / z['rate'] / 20); z['pcm'], z['loop'] = (y / np.abs(y).max())[::-1].astype(np.float32), None          # the decay evened out by so many dB a second, then backwards
        if o.get('repeat'): x, n = pattern(z['pcm'], z['rate'], o['repeat']); w = x[n:2 * n]; x[:len(w)] += w; z['pcm'], z['loop'] = np.concatenate([x[:n], x[:8]]), (0, n)
        elif o.get('loop') and not z['loop']: z['pcm'], z['loop'] = autoloop(z['pcm'], z['rate'], 440 * 2 ** ((z['root'] - z['corr'] / 100 - 69) / 12))
        elif z['loop']: z['pcm'], z['loop'] = seam(z['pcm'], z['rate'], z['loop'], 440 * 2 ** ((z['root'] - z['corr'] / 100 - 69) / 12))
        z['root'] -= o.get('semis', 0); z['corr'] += o.get('tune', 0)
        if z['loop'] and len(z['pcm']) - z['loop'][1] < 8: a, b = z['loop']; z['pcm'] = np.concatenate([z['pcm'][:b], np.resize(z['pcm'][a:b], 8)])                 # players read a few points past the end of a loop
        if z['loop'] and z['loop'][0] < 8: a, b = z['loop']; z['pcm'] = np.concatenate([np.resize(z['pcm'][a:b][::-1], 8)[::-1], z['pcm'][a:]]); z['loop'] = (8, b - a + 8)                              # and a few before it
    p['zones'][0]['lo'] = 0; p['zones'][-1]['hi'] = 127; fit(p, c, o.get('fall')); keys = (36, 48, 60) if c in BD.LOW else (48, 60, 72); D = []
    for k in keys:
        y = sound(next(z for z in p['zones'] if z['lo'] <= k <= z['hi']), k, 1.0); D.append(BD.BASE + REF['level'][str(c)][str(k)] - BD.loud(y * 10 ** (-fall(p['f'], np.arange(len(y)) / SR) / 20)))
    p['k'] = 10 ** (float(np.mean(D)) / 20); return p


def drum(p, key, o):
    """one hit on `key`, as a plain recording with its envelope and changes written in"""
    z = p['zones'][0]; y = z['pcm'].copy(); lp = z['loop']; e = env(z['g']); rate = z['rate'] * 2 ** ((o['slot'][2] - z['root'] + z['corr'] / 100 + o.get('semis', 0)) / 12)
    if lp and not mirrored(y, *lp): y, lp = seam(y, z['rate'], lp)
    if o.get('start'): s = int(o['start'] * rate); y = y[s:]; w = min(24, len(y)); y[:w] *= np.linspace(0, 1, w); lp = lp and (lp[0] - s, lp[1] - s)
    if lp or e['s'] > 0:
        t = np.arange(int(min(3., e['a'] + e['h'] + e['d'] if e['s'] > 60 else 3.) * rate))
        if lp: a, b = lp; t = np.where(t >= b, a + (t - a) % (b - a), t)
        y = y[t[t < len(y)]]; y = y * 10 ** (-fall(e, np.arange(len(y)) / rate) / 20)
    if o.get('reverse'): y = y * 10 ** (o['reverse'] * np.arange(len(y)) / rate / 20); y = (y / np.abs(y).max())[::-1].astype(np.float32)
    if o.get('repeat'): y, n = pattern(y, rate, o['repeat'])
    if o.get('ring'): y, (a, b) = autoloop(y, rate, 300.); t = np.arange(int(3 * rate)); y = y[np.where(t >= b, a + (t - a) % (b - a), t)]                 # rings on: its tail runs round a loop and dies away
    if o.get('decay'): y = y * 10 ** (-3 * np.arange(len(y)) / rate / o['decay'])
    if o.get('cut') and o['cut'] * rate < len(y): n = int(o['cut'] * rate); w = max(8, min(n // 3, int(.02 * rate))); y = y[:n]; y[-w:] *= np.linspace(1, 0, w)
    a = np.abs(y); y = y[:np.where(a > a.max() * 10 ** (-66 / 20))[0][-1] + 1]; w = min(64, len(y) // 8); y[-w:] *= np.linspace(1, 0, w); n = int(1.2 * SR); v = np.interp(np.arange(n) * rate / SR, np.arange(len(y)), y, right=0)
    return dict(pcm=y, rate=rate, k=gain(v, BD.BASE + REF['drum'][str(key)]))


def instrument(p, name, k):
    Z = []
    for z in p['zones']:
        r, rate = z['root'], z['rate']
        while r > 127: r -= 12; rate /= 2
        while r < 0: r += 12; rate *= 2
        Z.append(sf2.Zone(sf2.Sample(name if len(p['zones']) == 1 else '%s %s' % (name[:15], BD.key_name(r)), BD.pcm16(z['pcm'], k), int(round(rate)), r, z['corr'], z['loop']), z['lo'], z['hi'], {54: 1} if z['loop'] else {}))
    return sf2.Instrument(name, Z, p['g'], BD.MODS)


def hit(z, key, name, k):
    rate, root = z['rate'], key
    while rate > 48000: rate /= 2; root -= 12
    r = int(round(rate)); c = max(-99, min(99, int(round(1200 * math.log2(rate / r))))); g = {G['releaseVolEnv']: sf2.timecents(100.)}
    if key in CHOKE: g[G['exclusiveClass']] = CHOKE[key]
    return sf2.Zone(sf2.Sample(name, BD.pcm16(z['pcm'], k), r, root, c, None), key, key, g)


def main(root, out, picks=H + '/onefont.json'):
    W = json.load(open(picks)); X = {k: W.get(k, v) for k, v in TEXT.items()}; NAME = X['name']; games = {}; P = {}; D = {}; os.makedirs(out, exist_ok=True)
    def game(g):
        if g not in games: games[g] = Game(root, g)
        return games[g]
    for n, o in W['programs'].items(): P[int(n)] = program(game(o['game']).take(*o['slot']), int(n) - 1, o)
    for k, o in W['drums'].items(): D[int(k)] = drum(game(o['game']).take(*o['slot']), int(k), o)
    peak = lambda x: max(float(np.abs(z['pcm']).max()) for z in x.get('zones', [x])); room = {**{('program', n): TOP / (peak(p) * p['k']) for n, p in P.items()}, **{('key', k): TOP / (peak(z) * z['k']) for k, z in D.items()}}
    v = np.sort([20 * math.log10(r) for r in room.values()]); down = float(min(0, v[max(0, int(.01 * len(v)))])); s = 10 ** (down / 20)                         # the whole font steps down until all but the peakiest sounds reach their level
    short = {k: 20 * math.log10(r) - down for k, r in room.items() if 20 * math.log10(r) < down - .5}; k = lambda x: min(x['k'] * s, TOP / peak(x)); I = {}; pres = []
    for n in range(1, 129): o = W['programs'][str(n)]; pres.append(sf2.Preset(BD.SHORT[n - 1], 0, n - 1, [(instrument(P[n], re.sub(r' b\d+$', '', o['sound']) if o['own'] else re.sub(r' b\d+$', '', o['sound']), k(P[n])), 0, 127, {})]))
    pres.append(sf2.Preset('Standard Kit', 128, 0, [(sf2.Instrument('Standard Kit', [hit(D[x], x, BD.DNAME[x], k(D[x])) for x in sorted(D)], None, BD.MODS), 0, 127, {})])); q = os.path.join(out, NAME + '.sf2'); size = sf2.write(q, pres, NAME, dict(ICMT=X['comment']))
    listing(W, X, games, P, D, os.path.join(out, NAME + ' sound list.txt')); print('%d games, %d programs, %d drum keys, %.1f MB; level %.1f dB; quieter than wanted: %s' % (len(games), len(P), len(D), os.path.getsize(q) / 1e6, down, {'%s %d' % a: round(b, 1) for a, b in short.items()})); return q


def changes(o):
    w = []
    if o.get('semis'): w.append('%+g semitones' % o['semis'])
    if o.get('tune'): w.append('%+d cents' % o['tune'])
    if o.get('loop'): w.append('made to loop')
    if o.get('start'): w.append('from %g s' % o['start'])
    if o.get('cut'): w.append('cut to %g s' % o['cut'])
    if o.get('ring'): w.append('rings on')
    if o.get('reverse'): w.append('played backwards')
    if o.get('repeat'): w.append('%d hits, one every %g s' % (len(o['repeat']) - 1, o['repeat'][0]))
    return ', '.join(w)


def listing(W, X, games, P, D, path):
    made_of = lambda o: ('', o['made']) if 'made' in o else games[o['game']].made.get(tuple(o['slot']), ('', ''))
    t = lambda x: '%.3f' % x if x < 1 else '%.1f' % x; L = [X['name'], '=' * len(X['name']), '', X['head'] % len({o['game'] for v in ('programs', 'drums') for o in W[v].values()}),
        'Program numbers count from 1, as in the General MIDI list. ' + X['note'], '',
        'PRESETS', 'prog  preset            sound               game                                             made of                                       attack  decay    sustain  release  changes']
    for n in range(1, 129):
        o = W['programs'][str(n)]; f = P[n]['f']; kind, made = made_of(o); L.append(('%4d  %-17s %s%-18s %-48s %-45s %-7s %-8s %-8s %-8s %s' % (n, BD.SHORT[n - 1], ' ' if o['own'] else '*', re.sub(r' b\d+$', '', o['sound']), o['game'][:48], ('macro, ' if kind == 'macro' else '') + (made if len(made) < 38 else made[:36] + '…'), t(f['a'] if f['a'] > .0015 else 0), t(f['d']) if f['s'] > .05 else '-', 'silent' if f['s'] >= 99 else '-%.0f dB' % f['s'], t(f['r']), changes(o))).rstrip())
    L += ['', 'DRUM KIT', ' key      drum              sound               game                                             made of                                       changes']
    for x in sorted(D): o = W['drums'][str(x)]; kind, made = made_of(o); L.append(('%4d %-4s %-17s %s%-18s %-48s %-45s %s' % (x, BD.key_name(x), BD.DNAME[x], ' ' if o['own'] else '*', re.sub(r'( |-)\d+$', '', o['sound']), o['game'][:48], ('macro, ' if kind == 'macro' else '') + made[:38], changes(o))).rstrip())
    open(path, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__': main(*sys.argv[1:4])
