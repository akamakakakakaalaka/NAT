"""Who plays what: every Konami sample on a GM program or GS variation, a drum key or among the voices; samples of other SNES
games only where no Konami sample fits.
usage: cast.py <work dir> <out.json>
reads  table_k.json same_k.json ear_k.npz table_o.json ear_o.npz + the reference fonts' preset names and timbres"""
import sys, os, json, glob, re, collections, math
import numpy as np
from scipy.optimize import linear_sum_assignment
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'dsgm'), os.path.join(HERE, '..', 'port', 'kceo_sf')]
import gm, ear, teach
REF = os.environ.get('GM_FEATS', '/home/user/work/ref/feat2'); MODEL = os.environ.get('GM_MODEL', '/home/user/work/ref/model_final/classifier.joblib')
SUSTAIN = set(range(16, 24)) | {29, 30} | set(range(40, 45)) | set(range(48, 55)) | set(range(56, 104)) | {109, 110, 111}
FIT = .2                                                                  # a program's probability from which a sample counts as fitting it


GAMES = [('Batman', 'Adventures of Batman & Robin'), ('Batman_Ret', 'Batman Returns'), ('Animaniacs', 'Animaniacs'), ('Biker', 'Biker Mice from Mars'), ('Castlevania', 'Castlevania: Dracula X'), ('Chibi', 'Chibi Maruko-chan'), ('Goemon_2', 'Ganbare Goemon 2'), ('Goemon_3', 'Ganbare Goemon 3'),
         ('Goemon_4', 'Ganbare Goemon Kirakira Douchuu'), ('Goemon_Kira', 'Ganbare Goemon Kirakira Douchuu'), ('Gokujou', 'Gokujou Parodius'), ('Soccer_Deluxe', 'International Superstar Soccer Deluxe'), ('World_Soccer_2', 'International Superstar Soccer Deluxe'), ('Superstar_Soccer', 'International Superstar Soccer'), ('Oshaberi', 'Jikkyou Oshaberi Parodius'),
         ('Yakyuu_2', 'Jikkyou Powerful Pro Yakyuu 2'), ('Yakyuu_3', 'Jikkyou Powerful Pro Yakyuu 3'), ('Yakyuu_94', 'Jikkyou Powerful Pro Yakyuu 94'), ('Lethal', 'Lethal Enforcers'), ('Madara', 'Mouryou Senki Madara 2'), ('NBA', "NBA Give 'n Go"), ('Pop_n', "Pop'n TwinBee"), ('Mahjong', 'Shin Mahjong'), ('Ebisumaru', 'Soreyuke Ebisumaru'),
         ('Sparkster', 'Sparkster'), ('Stable', 'Stable Star'), ('Turtles', 'TMNT: Tournament Fighters'), ('Tiny_Toon', 'Tiny Toon Adventures: Buster Busts Loose!'), ('Tokimeki', 'Tokimeki Memorial'), ('Tsuyoshi', 'Tsuyoshi Shikkari Shinasai'), ('Rainbow', 'TwinBee: Rainbow Bell Adventure')]
ACOUSTIC = set(range(0, 16)) | set(range(20, 50)) | set(range(56, 62)) | set(range(64, 78)) | set(range(104, 118))      # not to be played by a bare wave of a few samples


def game(slug): return next((n for k, n in reversed(GAMES) if k in slug and ('Konami' in slug or slug.startswith('fx_'))), re.sub(r'_(19|20)\d\d.*', '', slug).replace('_', ' '))


def kind(r):
    """'mel', 'drum', 'voice' or 'fx' for a sample, from the people who named it, the listener and how the games play it"""
    if r['own']: return 'drum' if r['own']['bank'] == 128 else 'mel'
    if r['label'] is not None and r['label'] < 112: return 'mel'
    if r['drum'] and int(np.argmax(r['p'])) == 119 and max(r['p']) > .15: return 'drum'
    w = r['words']; mel = np.mean([d['mel'] for d in r['drum']]) if r['drum'] else 1.; wide = len([v for v in r['semis'].values() if v >= 2]); hit = max([d['roles'][0][0] * (1 - d['mel']) for d in r['drum']] or [0])
    if wide <= 8 and w['speech'] > 1.4 and w['speech'] > max(w['drum'], w['note']) + .5 and w['speech'] > w['noise'] and hit < .8: return 'voice'
    if r['root'] is not None and (wide >= 7 or mel > .5) and (max(r['p']) > .12 or wide >= 7): return 'mel'
    if r['drum'] and (mel <= .5 or r['root'] is None): return 'drum' if hit >= .4 or w['drum'] > .8 or r['notes'] > 200 and hit > .25 else 'fx'
    return 'mel' if r['root'] is not None else 'fx'


def shape(r):
    """(share of the 1st harmonic, share of even harmonics) of a sample that is nothing but a short repeating wave, else None"""
    if r['loop'] is None or r['root'] is None or r['played_loop'] > 900 or r['loop'] > 2500: return None
    x = np.load(r['dir'] + '/samples.npz')['s%d' % r['s']][r['loop']:].astype(float); x = np.tile(x, -(-8192 // len(x)))[:8192]; S = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2; f = 440 * 2 ** ((r['root'] - 69) / 12) * 8192 / 32000
    h = [S[max(1, int(k * f - 3)):int(k * f + 4)].sum() for k in range(1, 16) if k * f + 4 < len(S)]; t = sum(h) + 1e-9; return h[0] / t, sum(h[1::2]) / t


def reach(r, p):
    """how badly the sample has to be stretched to play where program p is played: semitones between its root and that register"""
    c = ear.centre(p); lo, hi = r['key_lo'], r['key_hi']; a = max(0, abs(c - r['root']) - 14) / 12; b = max(0, lo - c - 6, c - hi - 6) / 12; return a, b


def suits(r, p, notes):
    """how good this sample is as program p, apart from sounding like it"""
    a, b = reach(r, p); s = -.25 * a - .35 * b + .12 * min(3, math.log10(1 + notes)) + .1 * min(1, r['brr'] / 4000)
    if p in SUSTAIN and r['loop'] is None: s -= 1.2
    if p not in SUSTAIN and p < 112 and r['loop'] is None and r['brr'] < 1500: s -= .3
    if p < 112 and p not in (12, 13, 15, 28, 36, 45, 47, 55, 108) and r['loop'] is None and r['root'] is not None: s -= min(1.2, .8 * max(0., math.log2(.9 / (r['brr'] / 9 * 16 / 32000 * 2 ** ((r['root'] - 60) / 12)))))      # over before the note is
    return s + (1.5 if r['label'] == p else 0) + (1.5 if r['own'] and r['own']['bank'] == 0 and r['own']['prog'] == p else 0)


def reference_names():
    """{(bank, program): Counter of names} of the GM/GS fonts"""
    N = collections.defaultdict(collections.Counter)
    for f in glob.glob(os.path.join(REF, '*.json')):
        try: names = json.load(open(f)).get('names') or {}
        except Exception: continue
        ok = [gm.name_agrees(n, int(k.split(':')[1])) for k, n in names.items() if k.startswith('0:')]
        if len(ok) < 60 or np.mean(ok) < .6: continue
        for k, n in names.items():
            b, p = map(int, k.split(':')); n = clean(n)
            if n: N[(b, p)][n] += 1
    return N


def clean(n):
    n = re.sub(r'\[[^\]]*\]|\((sc|gs|xg|gm)[^)]*\)|-?\s*sc-?\d+\w*|\b8850\b|_?\bGS\b|_XG\b', ' ', n, flags=re.I); n = re.sub(r'^[\W_]+|[*+_]+|\s+(?=\s)', ' ', n); n = re.sub(r'\s+', ' ', n).strip(' -_.:*')
    return n if len(n) >= 3 and re.search('[A-Za-z]{2}', n) and not re.search(r'(?i)unused|empty|copy|preset|untitled|^bank|drum ?kit|%|\\', n) else ''


STD = {0: (8, 16), 4: (8, 16, 24), 5: (8, 16), 6: (8, 16, 24), 11: (8,), 12: (8,), 14: (8, 9), 16: (8, 16, 32), 17: (8, 32), 19: (8, 16), 21: (8,), 24: (8, 16, 32), 25: (8, 16), 26: (8,), 27: (8,), 28: (8, 16), 30: (8, 16), 31: (8,), 38: (1, 8), 39: (8, 16), 40: (8,), 48: (1, 8),
       49: (8,), 50: (1, 8), 52: (32,), 57: (1,), 60: (1,), 61: (8,), 62: (8, 16), 63: (8, 16), 80: (1, 6, 8), 81: (1, 2, 8), 98: (1,), 102: (1, 2), 104: (1,), 107: (8,), 115: (8,), 116: (8,), 117: (8,), 118: (8, 9)}       # variations of the GS standard


def title(p):
    nm = gm.GM[p].replace('Acoustic Grand Piano', 'Acoustic Grand').replace('Bright Acoustic Piano', 'Bright Acoustic').replace('Electric Grand Piano', 'Electric Grand').replace('Honky-tonk Piano', 'Honky-tonk'); nm = re.sub(r'(Lead|Pad|FX) \d \((.*)\)', lambda m: f'{m[2].title()} {m[1]}', nm); nm = re.sub(r'(\w+) Guitar \((\w).*\)', lambda m: {'n': 'Nylon Guitar', 's': 'Steel Guitar', 'j': 'Jazz Guitar', 'c': 'Clean Guitar', 'm': 'Muted Guitar'}[m[2]], nm)
    return nm


JUNK = re.compile(r"(?i)=|\bzz|sfx|\bkit\b|\b(tr-?)?[89]0?[89]\b.*(snare|12\d)|snare|^[^aeiouy]{5,}$|^\W|\b1[0-2]\d$|bark|dance|theatre|maou|xplosion|lasergun|\bdog\b|bubble|engin|footstep|impact|classical$|percent|weee|temmis|dut\b|xinyushe|cow ?bell|crash|\bsd\b|fuck|shit|^orchestra$|map\)|falls|dream$|untitled|test|copy")


class Names:
    """names out of the reference fonts, each used once in this font"""
    def __init__(self):
        self.N = {(b, p): x for (b, p), x in reference_names().items() if b < 64 or b == 128}; self.used = set(); self.often = collections.Counter()   # from 64 up: sound effects and drums of the XG fonts
        for (b, p), x in self.N.items():
            for n, c in x.items(): self.often[(n[:20].strip().lower(), p)] += c

    def take(self, *slots):
        for sl in slots:
            for n, _ in self.N.get(sl, collections.Counter()).most_common():
                n = n[:20].strip()
                if n.lower() not in self.used and self.fine(n, sl[1]) or sl[0] == 128 and n.lower() not in self.used: self.used.add(n.lower()); return n
        return None

    def fine(self, n, p):
        """a name that says what the program is, or that several fonts have there"""
        if JUNK.search(n): return False
        f = gm.name_program(n)
        if f is None: return self.often[(n.lower(), p)] >= 2
        return p >= 112 or teach.close(f, p)

    def any(self, p):                                                    # some other variation of the program
        c = collections.Counter()
        for (b, q), x in self.N.items():
            if q == p and b not in (0, 128): c.update(x)
        for n, _ in c.most_common():
            n = n[:20].strip()
            if n.lower() not in self.used and gm.name_program(n) == p and not JUNK.search(n): self.used.add(n.lower()); return n
        for n, _ in c.most_common():
            n = n[:20].strip()
            if n.lower() not in self.used and self.fine(n, p): self.used.add(n.lower()); return n


    def give(self, p, b, near=None):
        nm = self.take((b, p)) or self.any(p) or (near is not None and self.any(near)) or None; i = 2
        while not nm:
            nm = f'{title(p)[:17]} {i}'; i += 1
            if nm.lower() in self.used: nm = None
        self.used.add(nm.lower()); return nm


def recordings(T, G, feats):
    rec = []
    for g in G:
        r = dict(T[g[0]]); r['idx'] = g[0]; r['copies'] = g; P = np.mean([np.log(np.clip(T[i]['p'], 1e-4, 1)) for i in g], 0); P = np.exp(P - P.max()); r['P'] = P / P.sum(); r['total'] = sum(sum(n for _, _, n in T[i]['use']) for i in g)
        for i in g: r['label'] = r['label'] if r['label'] is not None else T[i]['label']; r['own'] = r['own'] or T[i]['own']
        r['feats'] = feats.get((r['path'], r['inst'])); r['kind'] = kind(r); r['gname'] = game(r['game']); rec.append(r)
    return rec


def features(d):
    out = {}
    for f in glob.glob(os.path.join(d, '*.json')):
        m = json.load(open(f))
        for i in m['instruments']:
            if i['kind'] != 'drum': out[(m['path'], i['id'])] = {int(n): x['v'] for n, x in (i.get('features') or {}).items() if x}
    return out


KIN = np.array([[teach.close(p, q) for q in range(120)] for p in range(120)])

SAME = [{0, 1, 2, 3}, {4, 5}, {6, 7}, {16, 17, 18, 19}, {20, 21, 22, 23}, {24, 25}, {26, 27, 28}, {29, 30}, {32, 33, 34, 35}, {36, 37}, {38, 39, 87}, {40, 41, 42}, {48, 49, 50, 51, 44}, {61, 62, 63}, {64, 65, 66, 67}, {72, 73}]   # one passes for the other
NEAR = .4                                                                   # what sounding like the Konami samples counts for a sample from elsewhere; being the instrument counts more


def matrix(R, trust=True):
    """(score, does it fit, probability) of every sample as every program. It fits when it is most likely that program, or surely of its family
    and quite possibly that member of it. trust: the names people gave are right even for a bare wave"""
    P = np.array([r['P'][:120] for r in R]).T; K = KIN @ P; top = P.argmax(0) == np.arange(120)[:, None]; Q = np.minimum(P, .6); Q = Q + .3 * (np.minimum(K, .8) - Q).clip(0)
    S = np.array([[math.log(max(1e-4, Q[p, n])) + suits(r, p, r['total']) for n, r in enumerate(R)] for p in range(120)])
    S = S + .25 * (P - .6).clip(0)
    ok = (P >= FIT) & (top | (K >= .4)) | top & (P >= .15) | (K >= .5) & (P >= .07); lab = np.array([-1 if r['label'] is None else r['label'] for r in R]); ok |= lab == np.arange(120)[:, None]
    for n, r in enumerate(R):
        for p in ACOUSTIC & set(range(120)):
            if r['brr'] < 300 and not (trust and r['label'] == p): ok[p, n] = False; S[p, n] -= 1.6
    return S, ok, P


def konami_likeness(EK, RK, EO):
    """how close each sample of another game comes to the general sound of the Konami samples: mean likeness to its 12 nearest among them"""
    c = np.sort(EO @ EK.T, 1)[:, -12:].mean(1); return (c - c.mean()) / (c.std() + 1e-9)


def main(w, out):
    import classify
    j = lambda f: json.load(open(os.path.join(w, f))); T = j('table_k.json'); Cl = classify.Classifier(MODEL); rec = recordings(T, j('same_k.json'), features(os.path.join(w, 'inst2'))); names = Names(); presets = []
    print(dict(collections.Counter(r['kind'] for r in rec))); mel = [r for r in rec if r['kind'] == 'mel' and r['root'] is not None]
    for r in mel: r['shape'] = shape(r)
    S, ok, P = matrix(mel); pin = {}
    # plain waves are told by their harmonics
    wave = lambda f: [n for n, r in enumerate(mel) if r['shape'] and r['label'] in (None, 80, 81) and f(*r['shape'])]
    sq = wave(lambda h, e: e < .03 and .6 < h < .93); si = wave(lambda h, e: h > .97); sa = wave(lambda h, e: .45 < h < .8 and .12 < e < .4)
    for (b, p), L in (((0, 80), sq), ((8, 80), si), ((1, 80), sq), ((0, 81), sa), ((1, 81), sa)):
        L = sorted((n for n in L if n not in pin.values()), key=lambda n: -suits(mel[n], p, mel[n]['total'])); pin.update({(b, p): L[0]} if L else {})
    for n in pin.values(): S[:, n] = -99; ok[:, n] = False
    # a reverse cymbal is a cymbal the game lets swell
    rv = sorted((r for r in rec if r['P'][119] > .2 and r['env'].get('attack', 0) >= .25), key=lambda r: r['P'][119] - .3 * abs(math.log(r['env']['attack'] / 1.3)), reverse=True); rev = {b: r for b, r in zip((0, 8), rv)}
    for r in rev.values(): r['kind'] = 'mel'; r['swell'] = True
    # another SNES game's sample steps in where no Konami sample fits
    emb = lambda R, f: (lambda z: (lambda ids, E: E[[ids[(r['game'], r['s'])] for r in R]] / np.linalg.norm(E[[ids[(r['game'], r['s'])] for r in R]], axis=1, keepdims=True))({tuple(i): n for n, i in enumerate(json.loads(str(z['ids'])))}, z['P'].astype(float)))(np.load(os.path.join(w, f)))
    SP = {}; EK = emb(mel, 'ear_k.npz'); top = [int(np.argmax(r['P'])) for r in mel]            # one instrument recorded twice, for two parts of the keyboard
    for a in range(len(mel)):
        for b in range(len(mel)):
            x, y = mel[a], mel[b]
            if a != b and x['game'] == y['game'] and top[a] == top[b] < 112 and min(x['notes'], y['notes']) >= 100 and x['key_hi'] < y['key_lo'] and y['key_hi'] - y['key_lo'] > 5 and float(EK[a] @ EK[b]) > .85: SP[a if x['notes'] > y['notes'] else b] = (a, b, int(round((x['key_hi'] + y['key_lo']) / 2)))
    for q, (a, b, k) in SP.items(): o = a + b - q; S[:, o] = -99; ok[:, o] = False; print('two parts of one instrument:', mel[a]['gname'], mel[a]['s'], mel[b]['s'], gm.GM[top[a]], 'split at key', k)
    halves = {a + b - q for q, (a, b, _) in SP.items()}
    TO = j('table_o.json') if os.path.exists(os.path.join(w, 'table_o.json')) else []; O = recordings(TO, [[i] for i in range(len(TO))], features(os.path.join(w, 'inst_o2'))); om = [r for r in O if r['root'] is not None and r['like'] and r['like'] > .7]; NO = 0
    for r in O: r['drole'] = teach.hit(r['names'])
    main_ = {p: n for (b, p), n in pin.items() if b == 0}; M = np.where(ok, S, -60.); M[list(main_)] = -60
    if om:
        SO, okO, PO = matrix(om, False); near = konami_likeness(EK, mel, emb(om, 'ear_o.npz')); near = np.clip(near, -2.5, 1.5)
    # Agogo, Woodblock, Taiko and the drum programs may be a sound the games hit as a drum: it keeps its drum key as well
    struck = {}
    for p in (113, 115, 116, 118):
        r = max((r for r in rec if r['kind'] == 'drum' and r['drum'] and not r['own'] and r['idx'] not in {q['idx'] for q in struck.values()}), key=lambda r: r['P'][p] + .05 * math.log10(1 + r['total'])); m = max((P[p, n] for n in range(len(mel)) if ok[p, n]), default=0)
        if r['P'][p] >= .5 and r['P'][p] > m + .2: struck[p] = r; M[p] = -60
    M[119] = -60; ri, ci = linear_sum_assignment(-M); main_.update({int(p): int(c) for p, c in zip(ri, ci) if M[p, c] > -50}); used = set(main_.values()) | set(pin.values())
    if om:                                                                 # sounds more like another instrument, and another game has the real thing: it does not fit
        kin = lambda p, q: p == q or any(p in g and q in g for g in SAME)
        for p, n in list(main_.items()):
            r = mel[n]; q = int(np.argmax(r['P'][:120])); have = max((PO[p, a] for a in range(len(om)) if okO[p, a]), default=0)
            if (0, p) not in pin and r['label'] != p and not (r['own'] and r['own']['prog'] == p) and not kin(p, q) and P[p, n] < .5 * P[q, n] and P[p, n] < .3 and have >= .6: main_.pop(p); used.discard(n); print('does not fit:', gm.GM[p], '-', r['gname'], r['s'], 'is rather', gm.GM[q], round(float(P[q, n]), 2))
    need = [p for p in range(120) if p not in main_ and p not in struck and p != 119 or p == 119 and not rev]; alt_ = {}
    if om and need:
        V = np.array([np.where(okO[p], SO[p], SO[p] - 3) + NEAR * near for p in need]); ri, ci = linear_sum_assignment(-V); alt_ = {need[a]: int(c) for a, c in zip(ri, ci)}
    for p in range(120):
        nm = title(p)
        nm = re.sub(r'Electric Bass \((\w+)\)', lambda m: m[1].title() + 'ed Bass', nm)[:20]; names.used.add(nm.lower())
        if p in struck: presets.append(dict(bank=0, program=p, name=nm, src='k', idx=struck[p]['idx'], how='fits', p=round(float(struck[p]['P'][p]), 3))); continue
        if p in main_: presets.append(dict(bank=0, program=p, name=nm, src='k', idx=mel[main_[p]]['idx'], how='fits', p=round(float(P[p, main_[p]]), 3))); continue
        if p == 119 and rev: presets += [dict(bank=b, program=p, name=nm if not b else names.give(p, b), src='k', idx=r['idx'], how='swell', p=round(float(r['P'][119]), 3)) for b, r in rev.items()]; continue
        if p in alt_:
            n = alt_[p]; q = om[n]; q['taken'] = True; NO += 1
            presets.append(dict(bank=0, program=p, name=nm, src='o', idx=q['idx'], how='other game', p=round(float(PO[p, n]), 3), konami=round(float(near[n]), 2)))
    print('GM programs with a Konami sample that fits:', len(main_) + len(struck), '| from other SNES games:', [f"{x['program']} {x['name']}: {TO[x['idx']]['game'][:22]} p {x['p']}" for x in presets if x['src'] == 'o'])
    # every other instrument sample: the GS slot of its program whose tone in the GS fonts it is closest to
    left = [n for n in range(len(mel)) if n not in used and n not in halves]; by = collections.defaultdict(list); best = {}
    for n in left: r = mel[n]; p = int(np.argmax(r['P'][:120] * np.array([.3 if q in ACOUSTIC and r['brr'] < 300 else 1. for q in range(120)]))) if r['label'] is None or r['label'] >= 120 else r['label']; by[p].append(n); best[n] = p
    slots = collections.defaultdict(list)
    for (b, p) in names.N:
        if b not in (0, 127, 128) and (b, p) not in pin and p < 120 and any((b, p, q) in Cl.centroids for q in range(3)): slots[p].append(b)
    for (b, p), n in pin.items():
        if b: presets.append(dict(bank=b, program=p, name=names.give(p, b), src='k', idx=mel[n]['idx'], how='wave', p=1.0))
    for p, L in sorted(by.items()):
        B = sorted(slots[p]); D = np.full((len(L), len(B)), 99.)
        for a, n in enumerate(L):
            for c, b in enumerate(B): d = Cl.gs_distance(mel[n]['feats'], b, p) if mel[n]['feats'] else None; D[a, c] = (d if d is not None else 30) - 1.5 * math.log(1 + sum(names.N[(b, p)].values())) - (6 if b in STD.get(p, ()) else 0)
        got = {}
        if B: ri, ci = linear_sum_assignment(D); got = {int(a): B[c] for a, c in zip(ri, ci)}
        free = [b for b in range(1, 127) if b not in B and (b, p) not in pin]
        for a, n in sorted(enumerate(L), key=lambda t: got.get(t[0], 200)):
            b = got.get(a) or free.pop(0); nm = names.give(p, b, max((q for q in range(120) if q != p), key=lambda q: mel[n]['P'][q] * teach.close(q, p))); presets.append(dict(bank=b, program=p, name=nm, src='k', idx=mel[n]['idx'], how='variation', p=round(float(P[p, n]), 3)))
    have = {(x['bank'], x['program']) for x in presets}; miss = [(b, p) for p, B in STD.items() for b in B if (b, p) not in have]
    if om:                                                                 # a variation of the GS standard that no Konami sample is left for
        for b, p in miss:
            d = [Cl.gs_distance(r['feats'], b, p) if r['feats'] else None for r in om]; v = np.where(okO[p], SO[p], SO[p] - 3) + NEAR * near - np.array([.15 * (30 if x is None else x) for x in d]) + np.array([-9 if r.get('taken') else 0 for r in om]); n = int(np.argmax(v)); q = om[n]; q['taken'] = True
            presets.append(dict(bank=b, program=p, name=names.give(p, b), src='o', idx=q['idx'], how='other game', p=round(float(PO[p, n]), 3), konami=round(float(near[n]), 2)))
    print('GS variations', len(miss), 'of', sum(map(len, STD.values())), 'have no Konami sample left:', miss)
    at = {x['idx']: (x['bank'], x['program']) for x in presets if x['src'] == 'k'}; sp = {}
    for q, (a, b, k) in SP.items(): sp['%d:%d' % at[mel[q]['idx']]] = [(mel[a]['idx'], 0, k), (mel[b]['idx'], k + 1, 127)]
    hk, ho = (np.load(os.path.join(w, f)) for f in ('hits_k.npz', 'hits_o.npz')); m = hk['E'].mean(0, dtype=float); u = lambda E: (lambda x: x / np.linalg.norm(x, axis=1, keepdims=True))(E.astype(float) - m)
    dn = np.sort(u(ho['E']) @ u(hk['E']).T, 1)[:, -10:].mean(1); dn = np.clip((dn - dn.mean()) / dn.std(), -2, 1.5)
    kits = drums(rec, O, names, {tuple(i): float(v) for i, v in zip(json.loads(str(ho['ids'])), dn)})
    if os.path.exists(os.path.join(w, 'sfx_rank.json')): kits['sfx'] = effects(j('sfx_rank.json'))
    import sfx
    fxn = {f'{b}:{p}': v[0] for v in sfx.R.values() for p, b in v[1]}                # the names the GS manuals give them
    json.dump(dict(presets=presets, kits=kits, splits=sp, fxnames=fxn, kinds={str(i): r['kind'] for r in rec for i in r['copies']}, copies=[r['copies'] for r in rec]), open(out, 'w'))
    print(len(presets), 'presets,', sum(x['bank'] > 0 for x in presets), 'of them variations;', {k: len(v['keys']) for k, v in kits.items() if k != 'sfx'})


# ---------------------------------------------------------------------------------------------------------------- drum kits
KITS = {0: 'Standard', 8: 'Room', 16: 'Power', 24: 'Electronic', 25: 'TR-808', 32: 'Jazz', 40: 'Brush', 48: 'Orchestra'}
CORE = {'kick': 2., 'snare': 2.5, 'hat_closed': 1.5, 'hat_open': .8, 'tom': 1., 'crash': 1.}
TOM = {41: -7, 43: -5, 45: -3, 47: -1, 48: 1, 50: 3}
PAIR = {35: 36, 44: 42, 57: 49, 59: 51, 40: 38, 61: 60, 62: 63, 64: 63, 66: 65, 68: 67, 71: 72, 73: 74, 77: 76, 78: 79, 80: 81, 86: 87, 52: 57, 55: 49, 53: 51, 30: 29, 82: 70, 34: 33}
SHIFT = {35: -2, 44: 1, 57: -3, 59: -2, 40: 2, 61: -5, 62: 1, 64: -4, 66: -4, 68: -4, 71: 0, 73: 0, 77: -4, 78: 3, 80: 0, 86: 0, 52: -3, 55: 5, 53: 5, 30: 2, 82: 0, 34: 7}
CUT = {44, 62, 71, 73, 78, 80, 86}                                         # the short one of a pair


# how often the drum judge is right when it names a sound, on 221 SNES drum samples named by people
TRUST = dict(kick=.95, snare=.97, crash=.9, clap=.97, tom=.85, bongo=.75, tambourine=.9, shaker=.9, cowbell=.9, timbale=.9, agogo=.85, hat_closed=.75, hat_open=.75, hat_pedal=.75, claves=.75, conga=.5, woodblock=.4, cuica=.45, triangle=.35, rim=.35, guiro=.25, castanets=.25, sticks=.3, click=.4, surdo=.4)

ALSO = dict(woodblock=115, agogo=113, surdo=116, tom=117)                  # the GM program that is the same instrument


# Pop'n TwinBee's hand-made kit has these on keys the music contradicts: s1 (noise, on every backbeat) on the kick's, s6 (98 % below 200 Hz, half
# way between the backbeats) on the snare's, s10 (on the off-beats, 988 times) on a crash's. The rest of its labels hold
HEARD = {('Pop_n_TwinBee_1993', 1): 38, ('Pop_n_TwinBee_1993', 6): 36, ('Pop_n_TwinBee_1993', 10): 42}


def low(r, semi, memo={}):
    """share of a hit's energy below 250 Hz, played `semi` semitones from its own rate"""
    k = (r['dir'], r['s'])
    if k not in memo: x = np.load(r['dir'] + '/samples.npz')['s%d' % r['s']].astype(float); x = x - x.mean(); S = np.abs(np.fft.rfft(x, 1 << 16 if len(x) < 1 << 16 else None)) ** 2; memo[k] = np.cumsum(S) / max(1e-9, S.sum())
    c = memo[k]; return float(c[min(len(c) - 1, int(250 / 2 ** (semi / 12) / 16000 * (len(c) - 1)))])


def entries(R, w=1.):
    """every drum sound at every pitch it is hit at"""
    E = []
    for r in R:
        if r.get('swell') or r['kind'] not in ('drum', 'fx') and not (r['kind'] == 'mel' and r['label'] is None and max(r['P'][:112]) < .5 and r['brr'] < 6000): continue
        sure = lambda n: 1 - (1 - TRUST.get(n, .6)) * (1 - (r['P'][ALSO[n]] if n in ALSO else 0))      # the other listener heard the same thing
        for d in r['drum']: E.append(dict(r=r, semi=d['semi'], q={n: v * (1 - d['mel']) * w * sure(n) for v, n in d['roles']}, style=d['style'], n=r['semis'].get(str(d['semi']), 0), own=None))
        if r['own'] and r['own']['bank'] == 128:                            # named by hand: at the pitch the game plays that drum
            fix = next((v for (g, n), v in HEARD.items() if r['game'].startswith(g) and r['s'] == n), None)
            for lo, hi in [(fix, fix)] if fix else r['own']['keys']:
                for k in range(lo, hi + 1):
                    ro = gm.ROLE.get(k, 'fx'); c = sorted(r['drum'], key=lambda d: dict((b, a) for a, b in d['roles']).get(ro, 0) + .6 * r['semis'].get(str(d['semi']), 0) / r['notes'], reverse=True) or [dict(semi=round(r['semi']))]
                    for e in E:                                            # and nothing else near that pitch
                        if e['r'] is r and not e['own'] and abs(e['semi'] - c[0]['semi']) < 7: e['q'] = {a: b for a, b in e['q'].items() if a == ro}
                    E.append(dict(r=r, semi=c[0]['semi'], q={ro: .9}, style=dict(acoustic=1.), n=r['notes'], own=k))
    for e in E:                                                            # surely that GM program: that drum too, at the pitch the game hits it most
        for ro in ('woodblock', 'agogo'):
            if e['r']['P'][ALSO[ro]] >= .7 and not e['own'] and e['q'].get(ro, 0) > .15 and e['semi'] == e['r']['drum'][0]['semi']: e['q'][ro] = max(e['q'].get(ro, 0), .75 * e['r']['P'][ALSO[ro]] * w)
    for e in E:                                                            # a kick is bass, a snare or a cymbal is not
        a = low(e['r'], e['semi']); e['low'] = round(a, 2)
        for ro, f in (('kick', min(1, a / .4)), ('snare', min(1, (1 - a) / .25)), *((c, min(1, (1 - a) / .7)) for c in ('hat_closed', 'hat_open', 'hat_pedal', 'crash', 'ride', 'splash', 'china'))):
            if ro in e['q']: e['q'][ro] *= f
    return E


def drums(rec, O, names, near):
    E = entries(rec); X = entries([dict(r, kind='drum', src='o', own=None) for r in O if r.get('drole') or r['kind'] == 'drum'])
    for e in X:
        n = near.get((e['r']['game'], e['r']['s'], e['semi']), 0.); e['near'] = n; e['q'] = {e['r']['drole']: (.55 if '?' in str(e['r']['names'][0][2]) else .7) + .3 * min(1, e['q'].get(e['r']['drole'], 0) / TRUST.get(e['r']['drole'], .6)) + .12 * n} if e['r'].get('drole') else {k: v * (1 + .15 * n) for k, v in e['q'].items()}
    games = sorted({e['r']['gname'] for e in E}); st = {24: 'electronic', 25: 'tr808'}; low = {8: .1, 16: .3, 32: -.2, 40: -.35}
    def val(e, role, K, key=None): s = e['q'].get(role, 0) * (.55 + .45 * e['style'].get(st.get(K, 'acoustic'), 0)); return s * (1 + .1 * min(1, math.log10(1 + e['n']) / 3)) + ((.25 + .4 * (e['own'] == key)) if e['own'] and K == 0 else 0)
    A = np.array([[sum(wt * max([val(e, ro, K) for e in E if e['r']['gname'] == g] or [0]) for ro, wt in CORE.items()) for g in games] for K in KITS]); ri, ci = linear_sum_assignment(-A); base = {K: games[c] for K, c in zip(list(KITS), ci)}; print('kits built around:', {KITS[k]: v for k, v in base.items()})
    out = {}; used = collections.Counter(); sid = lambda e: (e['r'] is not None and (e['r'].get('src', 'k'), e['r']['idx']))
    std = {}
    for K in KITS:
        keys = {}; own = [e for e in E if e['r']['gname'] == base[K]]
        def pick(role, avoid=(), least=.3, key=None):
            for pool, need in ((own, least), (E, .35 if role in CORE else .3), (X, .3), (E, .1), (X, 0)):
                c = [(v - .25 * (sid(e) in avoid) - (.12 * used[sid(e)] if pool is not own and role in CORE else 0), v, n) for n, e in enumerate(pool) if e['q'].get(role, 0) > 0 and (K == 0 or not e['own']) for v in [val(e, role, K, key)]]
                c = [x for x in c if x[1] - .25 * (sid(pool[x[2]]) in avoid) >= need]
                if c: return pool[max(c)[2]]
            return None
        for key in list(range(27, 88)):
            role = gm.ROLE[key]
            if key in TOM or key in PAIR: continue
            if K and role not in CORE and role not in ('rim', 'clap', 'ride') and std.get(key): keys[key] = std[key]; continue
            e = pick(role, key=key)
            if e: keys[key] = dict(e=e, semi=e['semi'], how='fits' if e['r'].get('src') != 'o' and val(e, role, K) >= .3 else 'other game' if e['r'].get('src') == 'o' else 'closest')
        t = pick('tom')
        if t:
            for k, o in TOM.items(): keys[k] = dict(e=t, semi=t['semi'] + o, how='fits')
        for k, o in PAIR.items():
            role = gm.ROLE[k]
            if K and role not in CORE and role not in ('ride', 'hat_pedal') and std.get(k): keys[k] = std[k]; continue
            main_e = keys.get(o); av = {sid(main_e['e'])} if main_e else set(); e = pick(role, av, .35, k)
            if e and (not main_e or sid(e) != sid(main_e['e']) or e['semi'] != main_e['semi']) and val(e, role, K, k) - .25 * (sid(e) in av) > (.45 if role in ('kick', 'snare', 'crash') else .3): keys[k] = dict(e=e, semi=e['semi'], how='other game' if e['r'].get('src') == 'o' else 'fits')
            elif main_e: keys[k] = dict(e=main_e['e'], semi=main_e['semi'] + SHIFT[k], how='pair of key %d' % o, cut=k in CUT)
        if K == 48:                                                        # an octave of timpani where the toms and rides are
            tp = max((r for r in rec if r['kind'] == 'mel' and r['root'] is not None and (r['label'] == 47 or np.argmax(r['P']) == 47)), key=lambda r: r['P'][47] + (.3 if r['own'] else 0) + .05 * math.log10(1 + r['total'])); cr = [keys[k] for k in (49, 57) if k in keys]
            for k in range(41, 54): keys[k] = dict(e=dict(r=tp), semi=round(k - tp['root'], 3), how='timpani', role='timpani')
            keys.update({k: v for k, v in zip((57, 59), (cr * 2)[:2])}); keys.pop(55, None)
        if K == 0: std = keys
        for k, v in keys.items(): used[sid(v['e'])] += 1
        out[K] = dict(name=names.take((128, K)) if K else 'Standard', base=base[K], keys=keys)
    # every drum sound that has no key yet, in the kits the SC-88 and SC-8850 have for more of them
    done = {sid(v['e']) for k in out.values() for q, v in k['keys'].items() if q not in (27, 28, 32, 34, 84)}                # (those keys play a sound of the SFX kit)
    rest = [r for r in rec if r['kind'] in ('drum', 'fx', 'voice') and ('k', r['idx']) not in done]; extra = collections.defaultdict(list)
    for r in rest:
        d = r['drum'][0] if r['drum'] else dict(semi=0, mel=0, roles=[[0, 'fx']]); ro = max(((v, n) for x in r['drum'] or [d] for v, n in x['roles'][:1]), default=(0, 'fx'))[1]; d = next((x for x in r['drum'] if x['roles'][0][1] == ro), d); asia = 'Goemon' in r['gname'] or 'Ebisumaru' in r['gname'] or 'Madara' in r['gname'] or 'Mahjong' in r['gname']
        k = 61 if r['kind'] == 'voice' else 60 if r['kind'] == 'fx' else 50 if ro in ('kick', 'snare', 'rim') else 53 if ro in ('crash', 'china', 'splash', 'ride', 'ride_bell', 'hat_closed', 'hat_open', 'hat_pedal', 'clap') else 57 if ro in ('fx', 'scratch', 'click', 'sticks') else 52 if asia else 49
        extra[k].append((sorted(gm.ROLE.values()).index(ro), r['gname'], r, d, ro))
    nxt = {50: 51, 53: 62, 57: 58, 58: 59, 60: 63, 49: 64, 52: 65, 61: 66}; more = {63: 'Sound Effects 3', 64: 'Ethnic 2', 65: 'Asia 2', 66: 'Voices 2'}
    for k0 in sorted(extra):
        L = sorted(extra[k0], key=lambda t: t[:2]); k = k0
        while L: part, L = L[:61], L[61:]; out[k] = dict(name=more.get(k) or names.take((128, k)) or f'Kit {k}', base='', keys={27 + n: dict(e=dict(r=r), semi=d['semi'], how='extra', role=ro) for n, (_, _, r, d, ro) in enumerate(part)}); k = nxt.get(k, k + 1)
    return {str(K): dict(name=v['name'], base=v['base'], keys={str(k): dict(src=x['e']['r'].get('src', 'k'), idx=x['e']['r']['idx'], semi=x['semi'], how=x['how'], cut=bool(x.get('cut')), role=x.get('role')) for k, x in sorted(v['keys'].items())}) for K, v in out.items()}


def effects(rank):
    """one game sound effect for every key of the GS SFX kit and every GS effect tone, no effect twice"""
    ks = [k for k in rank if rank[k]]; nm = sorted({x.get('same', x['name']) for k in ks for x in rank[k]}); at = {n: i for i, n in enumerate(nm)}; M = np.full((len(ks), len(nm)), -9.)
    for a, k in enumerate(ks):
        for x in rank[k]: c = at[x.get('same', x['name'])]; M[a, c] = max(M[a, c], x['score'])
    ri, ci = linear_sum_assignment(-M); return {ks[a]: next(x for x in rank[ks[a]] if x.get('same', x['name']) == nm[c]) for a, c in zip(ri, ci) if M[a, c] > -8}


if __name__ == '__main__': main(*sys.argv[1:3])
