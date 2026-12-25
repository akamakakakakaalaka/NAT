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


def game(slug): return next((n for k, n in reversed(GAMES) if k in slug), re.sub(r'_(19|20)\d\d.*', '', slug).replace('_', ' '))


def kind(r):
    """'mel', 'drum', 'voice' or 'fx' for a sample, from the people who named it, the listener and how the games play it"""
    if r['own']: return 'drum' if r['own']['bank'] == 128 else 'mel'
    if r['label'] is not None and r['label'] < 112: return 'mel'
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


class Names:
    """names out of the reference fonts, each used once in this font"""
    def __init__(self): self.N = reference_names(); self.used = set()

    def take(self, *slots):
        for sl in slots:
            for n, _ in self.N.get(sl, collections.Counter()).most_common():
                n = n[:20].strip()
                if n.lower() not in self.used and not self.wrong(n, sl[1]) or sl[0] == 128 and n.lower() not in self.used: self.used.add(n.lower()); return n
        return None

    @staticmethod
    def wrong(n, p): f = gm.name_program(n); return f is not None and not teach.close(f, p) and p < 112

    def any(self, p):                                                    # some other variation of the program
        c = collections.Counter()
        for (b, q), x in self.N.items():
            if q == p and b not in (0, 128): c.update(x)
        for n, _ in c.most_common():
            n = n[:20].strip()
            if n.lower() not in self.used and gm.name_program(n) == p: self.used.add(n.lower()); return n
        for n, _ in c.most_common():
            n = n[:20].strip()
            if n.lower() not in self.used and not self.wrong(n, p): self.used.add(n.lower()); return n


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


def matrix(R):
    S = np.array([[math.log(max(1e-4, r['P'][p])) + suits(r, p, r['total']) - (1.6 if p in ACOUSTIC and r['brr'] < 300 and r['label'] != p else 0) for r in R] for p in range(120)])
    top = np.array([int(np.argmax(r['P'][:120])) for r in R]); P = np.array([r['P'][:120] for r in R]).T
    ok = (P >= FIT) | ((top == np.arange(120)[:, None]) & (P >= .16)); lab = np.array([-1 if r['label'] is None else r['label'] for r in R]); ok |= lab == np.arange(120)[:, None]
    for n, r in enumerate(R):
        for p in ACOUSTIC & set(range(120)):
            if r['brr'] < 300 and r['label'] != p: ok[p, n] = False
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
    # another SNES game's sample steps in where no Konami sample fits
    TO = j('table_o.json') if os.path.exists(os.path.join(w, 'table_o.json')) else []; O = recordings(TO, [[i] for i in range(len(TO))], features(os.path.join(w, 'inst_o'))); om = [r for r in O if r['root'] is not None and r['like'] and r['like'] > .7]; NO = 0
    for r in O: r['drole'] = teach.hit(r['names'])
    emb = lambda R, f: (lambda z: (lambda ids, E: E[[ids[(r['game'], r['s'])] for r in R]] / np.linalg.norm(E[[ids[(r['game'], r['s'])] for r in R]], axis=1, keepdims=True))({tuple(i): n for n, i in enumerate(json.loads(str(z['ids'])))}, z['P'].astype(float)))(np.load(os.path.join(w, f)))
    main_ = {p: n for (b, p), n in pin.items() if b == 0}; M = np.where(ok, S, -60.); M[list(main_)] = -60
    if om:
        SO, okO, PO = matrix(om); near = konami_likeness(emb(mel, 'ear_k.npz'), mel, emb(om, 'ear_o.npz')); bestO = np.where(okO, PO, 0).max(1)
        for p in range(120):                                              # a doubtful Konami sample gives way to a clear one
            if bestO[p] >= .55: M[p, (P[p] < .3) & np.array([r['label'] != p for r in mel])] = -60
    ri, ci = linear_sum_assignment(-M); main_.update({int(p): int(c) for p, c in zip(ri, ci) if M[p, c] > -50}); used = set(main_.values()) | set(pin.values())
    for p in range(120):
        nm = gm.GM[p].replace('Acoustic Grand Piano', 'Acoustic Grand').replace('Bright Acoustic Piano', 'Bright Acoustic').replace('Electric Grand Piano', 'Electric Grand').replace('Honky-tonk Piano', 'Honky-tonk'); nm = re.sub(r'(Lead|Pad|FX) \d \((.*)\)', lambda m: f'{m[2].title()} {m[1]}', nm); nm = re.sub(r'(\w+) Guitar \((\w).*\)', lambda m: {'n': 'Nylon Guitar', 's': 'Steel Guitar', 'j': 'Jazz Guitar', 'c': 'Clean Guitar', 'm': 'Muted Guitar'}[m[2]], nm)
        nm = re.sub(r'Electric Bass \((\w+)\)', lambda m: m[1].title() + 'ed Bass', nm)[:20]; names.used.add(nm.lower())
        if p in main_: presets.append(dict(bank=0, program=p, name=nm, src='k', idx=mel[main_[p]]['idx'], how='fits', p=round(float(P[p, main_[p]]), 3))); continue
        if om:
            v = np.where(okO[p], SO[p], SO[p] - 3) + .5 * near + np.array([-9 if r.get('taken') else 0 for r in om]); n = int(np.argmax(v)); q = om[n]; q['taken'] = True; NO += 1
            presets.append(dict(bank=0, program=p, name=nm, src='o', idx=q['idx'], how='other game', p=round(float(PO[p, n]), 3), konami=round(float(near[n]), 2)))
    print('GM programs with a Konami sample that fits:', len(main_), '| from other SNES games:', [f"{x['program']} {x['name']}: {TO[x['idx']]['game'][:22]} p {x['p']}" for x in presets if x['src'] == 'o'])
    # every other instrument sample: the GS slot of its program whose tone in the GS fonts it is closest to
    left = [n for n in range(len(mel)) if n not in used]; by = collections.defaultdict(list); best = {}
    for n in left: r = mel[n]; p = int(np.argmax(r['P'][:120] * np.array([.3 if q in ACOUSTIC and r['brr'] < 300 else 1. for q in range(120)]))) if r['label'] is None or r['label'] >= 120 else r['label']; by[p].append(n); best[n] = p
    slots = collections.defaultdict(list)
    for (b, p) in names.N:
        if b not in (0, 127, 128) and (b, p) not in pin and p < 120 and any((b, p, q) in Cl.centroids for q in range(3)): slots[p].append(b)
    for (b, p), n in pin.items():
        if b: presets.append(dict(bank=b, program=p, name=names.take((b, p)), src='k', idx=mel[n]['idx'], how='wave', p=1.0))
    for p, L in sorted(by.items()):
        B = sorted(slots[p]); D = np.full((len(L), len(B)), 99.)
        for a, n in enumerate(L):
            for c, b in enumerate(B): d = Cl.gs_distance(mel[n]['feats'], b, p) if mel[n]['feats'] else None; D[a, c] = (d if d is not None else 30) - 1.5 * math.log(1 + sum(names.N[(b, p)].values()))
        got = {}
        if B: ri, ci = linear_sum_assignment(D); got = {int(a): B[c] for a, c in zip(ri, ci)}
        free = [b for b in range(1, 127) if b not in B and (b, p) not in pin]
        for a, n in sorted(enumerate(L), key=lambda t: got.get(t[0], 200)):
            b = got.get(a) or free.pop(0); nm = names.take((b, p)) or names.any(p) or names.any(max((q for q in range(120) if q != p), key=lambda q: mel[n]['P'][q] * teach.close(q, p))) or f'{gm.GM[p][:16]} {b}'; presets.append(dict(bank=b, program=p, name=nm, src='k', idx=mel[n]['idx'], how='variation', p=round(float(P[p, n]), 3)))
    kits = drums(rec, O, names)
    if os.path.exists(os.path.join(w, 'sfx_rank.json')): kits['sfx'] = effects(j('sfx_rank.json'))
    json.dump(dict(presets=presets, kits=kits, kinds={str(i): r['kind'] for r in rec for i in r['copies']}, copies=[r['copies'] for r in rec]), open(out, 'w'))
    print(len(presets), 'presets,', sum(x['bank'] > 0 for x in presets), 'of them variations;', {k: len(v['keys']) for k, v in kits.items() if k != 'sfx'})


# ---------------------------------------------------------------------------------------------------------------- drum kits
KITS = {0: 'Standard', 8: 'Room', 16: 'Power', 24: 'Electronic', 25: 'TR-808', 32: 'Jazz', 40: 'Brush', 48: 'Orchestra'}
CORE = {'kick': 2., 'snare': 2.5, 'hat_closed': 1.5, 'hat_open': .8, 'tom': 1., 'crash': 1.}
TOM = {41: -7, 43: -5, 45: -3, 47: -1, 48: 1, 50: 3}
PAIR = {35: 36, 44: 42, 57: 49, 59: 51, 40: 38, 61: 60, 62: 63, 64: 63, 66: 65, 68: 67, 71: 72, 73: 74, 77: 76, 78: 79, 80: 81, 86: 87, 52: 57, 55: 49, 53: 51, 30: 29, 82: 70, 34: 33}
SHIFT = {35: -2, 44: 1, 57: -3, 59: -2, 40: 2, 61: -5, 62: 1, 64: -4, 66: -4, 68: -4, 71: 0, 73: 0, 77: -4, 78: 3, 80: 0, 86: 0, 52: -3, 55: 5, 53: 5, 30: 2, 82: 0, 34: 7}
CUT = {44, 62, 71, 73, 78, 80, 86}                                         # the short one of a pair


def entries(R, w=1.):
    """every drum sound at every pitch it is hit at"""
    E = []
    for r in R:
        if r['kind'] not in ('drum', 'fx') and not (r['kind'] == 'mel' and r['label'] is None and max(r['P'][:112]) < .5 and r['brr'] < 6000): continue
        for d in r['drum']: E.append(dict(r=r, semi=d['semi'], q={n: v * (1 - d['mel']) * w for v, n in d['roles']}, style=d['style'], n=r['semis'].get(str(d['semi']), 0), own=None))
        if r['own'] and r['own']['bank'] == 128:
            for lo, hi in r['own']['keys']:
                for k in range(lo, hi + 1): E.append(dict(r=r, semi=int(round(k - r['own']['root'])), q={gm.ROLE.get(k, 'fx'): .8}, style=dict(acoustic=1.), n=r['notes'], own=k))
    return E


def drums(rec, O, names):
    E = entries(rec); X = [e for e in entries([dict(r, kind='drum') for r in O if r.get('drole') or r['kind'] == 'drum']) if not e['r'].get('drole') or True]
    for e in X:
        if e['r'].get('drole'): e['q'] = {e['r']['drole']: .5 + .5 * e['q'].get(e['r']['drole'], 0)}
    games = sorted({e['r']['gname'] for e in E}); st = {24: 'electronic', 25: 'tr808'}; low = {8: .1, 16: .3, 32: -.2, 40: -.35}
    def val(e, role, K): s = e['q'].get(role, 0) * (.55 + .45 * e['style'].get(st.get(K, 'acoustic'), 0)); return s * (1 + .1 * min(1, math.log10(1 + e['n']) / 3)) + (.25 if e['own'] and K == 0 else 0)
    A = np.array([[sum(wt * max([val(e, ro, K) for e in E if e['r']['gname'] == g] or [0]) for ro, wt in CORE.items()) for g in games] for K in KITS]); ri, ci = linear_sum_assignment(-A); base = {K: games[c] for K, c in zip(list(KITS), ci)}; print('kits built around:', {KITS[k]: v for k, v in base.items()})
    out = {}; used = collections.Counter(); sid = lambda e: (e['r'] is not None and (e['r'].get('src', 'k'), e['r']['idx']))
    for r in O: r['src'] = 'o'
    std = {}
    for K in KITS:
        keys = {}; own = [e for e in E if e['r']['gname'] == base[K]]
        def pick(role, avoid=(), least=.3):
            for pool, need in ((own, least), (E, .35 if role in CORE else .3), (X, .3), (E, .12), (X, 0)):
                c = [(val(e, role, K) - .25 * (sid(e) in avoid) - (.12 * used[sid(e)] if pool is not own and role in CORE else 0), n) for n, e in enumerate(pool) if e['q'].get(role, 0) > 0 and (K == 0 or not e['own'])]
                if c and max(c)[0] >= need: return pool[max(c)[1]]
            return None
        for key in list(range(27, 88)):
            role = gm.ROLE[key]
            if key in TOM or key in PAIR: continue
            if K and role not in CORE and role not in ('rim', 'clap', 'ride') and std.get(key): keys[key] = std[key]; continue
            e = pick(role)
            if e: keys[key] = dict(e=e, semi=e['semi'], how='fits' if e['r'].get('src') != 'o' and val(e, role, K) >= .3 else 'other game' if e['r'].get('src') == 'o' else 'closest')
        t = pick('tom')
        if t:
            for k, o in TOM.items(): keys[k] = dict(e=t, semi=t['semi'] + o, how='fits')
        for k, o in PAIR.items():
            role = gm.ROLE[k]
            if K and role not in CORE and role not in ('ride', 'hat_pedal') and std.get(k): keys[k] = std[k]; continue
            main_e = keys.get(o); av = {sid(main_e['e'])} if main_e else set(); e = pick(role, av, .35)
            if e and (not main_e or sid(e) != sid(main_e['e']) or e['semi'] != main_e['semi']) and val(e, role, K) - .25 * (sid(e) in av) > (.45 if role in ('kick', 'snare', 'crash') else .3): keys[k] = dict(e=e, semi=e['semi'], how='other game' if e['r'].get('src') == 'o' else 'fits')
            elif main_e: keys[k] = dict(e=main_e['e'], semi=main_e['semi'] + SHIFT[k], how='pair of key %d' % o, cut=k in CUT)
        if K == 0: std = keys
        for k, v in keys.items(): used[sid(v['e'])] += 1
        out[K] = dict(name=names.take((128, K)) if K else 'Standard', base=base[K], keys=keys)
    # every drum sound that has no key yet, in the kits the SC-88 and SC-8850 have for more of them
    done = {sid(v['e']) for k in out.values() for v in k['keys'].values()}; rest = [r for r in rec if r['kind'] in ('drum', 'fx', 'voice') and ('k', r['idx']) not in done]; extra = collections.defaultdict(list)
    for r in rest:
        d = r['drum'][0] if r['drum'] else dict(semi=0, mel=0, roles=[[0, 'fx']]); ro = max(((v, n) for x in r['drum'] or [d] for v, n in x['roles'][:1]), default=(0, 'fx'))[1]; d = next((x for x in r['drum'] if x['roles'][0][1] == ro), d); asia = 'Goemon' in r['gname'] or 'Ebisumaru' in r['gname'] or 'Madara' in r['gname'] or 'Mahjong' in r['gname']
        k = 61 if r['kind'] == 'voice' else 60 if r['kind'] == 'fx' else 50 if ro in ('kick', 'snare', 'rim') else 53 if ro in ('crash', 'china', 'splash', 'ride', 'ride_bell', 'hat_closed', 'hat_open', 'hat_pedal', 'clap') else 57 if ro in ('fx', 'scratch', 'click', 'sticks') else 52 if asia else 49
        extra[k].append((sorted(gm.ROLE.values()).index(ro), r['gname'], r, d, ro))
    nxt = {50: 51, 53: 62, 57: 58, 58: 59, 60: 98, 49: 64, 52: 65, 61: 63}
    for k0 in sorted(extra):
        L = sorted(extra[k0], key=lambda t: t[:2]); k = k0
        while L: part, L = L[:61], L[61:]; out[k] = dict(name=names.take((128, k)) or f'Kit {k}', base='', keys={27 + n: dict(e=dict(r=r), semi=d['semi'], how='extra', role=ro) for n, (_, _, r, d, ro) in enumerate(part)}); k = nxt.get(k, k + 1)
    return {str(K): dict(name=v['name'], base=v['base'], keys={str(k): dict(src=x['e']['r'].get('src', 'k'), idx=x['e']['r']['idx'], semi=x['semi'], how=x['how'], cut=bool(x.get('cut')), role=x.get('role')) for k, x in sorted(v['keys'].items())}) for K, v in out.items()}


def effects(rank):
    """one game sound effect for every key of the GS SFX kit and every GS effect tone, no effect twice"""
    ks = [k for k in rank if rank[k]]; nm = sorted({x['name'] for k in ks for x in rank[k]}); at = {n: i for i, n in enumerate(nm)}; M = np.full((len(ks), len(nm)), -9.)
    for a, k in enumerate(ks):
        for x in rank[k]: M[a, at[x['name']]] = x['score']
    ri, ci = linear_sum_assignment(-M); return {ks[a]: next(x for x in rank[ks[a]] if x['name'] == nm[c]) for a, c in zip(ri, ci) if M[a, c] > -8}


if __name__ == '__main__': main(*sys.argv[1:3])
