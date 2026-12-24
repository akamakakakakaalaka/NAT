"""A General MIDI soundfont for one GAX game, made of its own recordings and macros, and the game's songs as MIDI files for it.

    font(game, ...)  -> soundfont, and what the MIDI writer needs to know about every instrument
    midis(game, ...) -> one MIDI file per song"""
import os, sys, math, json, collections
import numpy as np
from scipy.signal import bilinear_zpk, zpk2sos, sosfilt
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.dirname(H), os.path.join(os.path.dirname(os.path.dirname(H)), 'port', 'kceo_sf')]
import gaxsim as M
import sf2, bake as B, shape as SH, render as R, midi as MI, patches as PA, kits as K, presets as PR, harmony as HA
FPS = M.FPS; REF = json.load(open(H + '/refstat.json')) if os.path.exists(H + '/refstat.json') else None
KEYS = (36, 48, 60, 72, 84); SR = 22050; BASE = -15.0                              # BASE: A-weighted level (dB) of an average program at full velocity
NEAR = json.load(open(H + '/nearest.json')) if os.path.exists(H + '/nearest.json') else None      # classes in order of likeness, for the slots a game has no sound for


def _aw():
    z = [0, 0, 0, 0]; p = np.array([-20.6, -20.6, -107.7, -737.9, -12194, -12194]) * 2 * np.pi; z, p, k = bilinear_zpk(z, p, (12194 * 2 * np.pi) ** 2 * 1.2589, SR); return zpk2sos(z, p, k)


AW = _aw()


def loud(y, n=6):
    """A-weighted level in dB of the loudest n x 50 ms (as the reference fonts were measured)"""
    y = sosfilt(AW, y); w = int(.05 * SR); y = np.pad(y, (0, max(0, w * 2 - len(y)))); r = (y[:len(y) // w * w].reshape(-1, w) ** 2).mean(1); return 10 * math.log10(np.sort(r)[::-1][:n].mean() + 1e-12)


def preview(z, semis, sec=1.0, env=None):
    """a baked sample read `semis` semitones above its own pitch, for level measurements"""
    n = int(sec * SR); x = np.arange(n) * z['rate'] * 2 ** (semis / 12) / SR; d = z['pcm']
    if z['loop']: a, b = z['loop']; x = np.where(x >= b, a + (x - a) % (b - a), x)
    y = np.interp(x, np.arange(len(d)), d, right=0.0)
    if env: y = y * SH.model((env['a'], env['h'], env['d'], env['s']), np.arange(n) / SR)
    return y


def pcm16(y, k): return np.clip(np.round(y * k * 32767), -32768, 32767).astype(np.int16)


# ---------------------------------------------------------------- envelopes
def adsr(c, p):
    """soundfont envelope of a patch: the engine's own over the notes of the songs, completed the way a General MIDI preset of that kind behaves"""
    ref = REF['adsr'][str(c)]; env = p.u['ins']['env']; gate = np.concatenate([np.asarray(u['gate'], float) for _, u in p.members]) / FPS; span = float(np.clip(np.percentile(gate, 90), .25, 4)); f = SH.fit(env, span); holds = c in PA.SUSTAIN; note = []
    if not holds and f['s'] < 60:                                                 # struck and plucked sounds die away, also under a held key
        g = np.sort(gate); long = float(g[np.searchsorted(np.cumsum(g), .75 * g.sum())]); sp = max(span, long)       # three quarters of the sounding time is in notes up to this length
        lo, mid, hi = ref['decay']; end = SH.model((f['a'], f['h'], f['d'], f['s']), np.array([sp]))[0]; drop = -20 * math.log10(max(end, 1e-3))
        if f['s'] < 12 and long > 3: f['held'] = True                              # the engine holds it and so do the songs
        elif drop < 3: d = max(min(max(mid, 100 * sp / 3), 100), 2.0); f.update(d=d, s=100.0)
        else:
            d = 100 * max(sp - f['a'] - f['h'], .05) / drop; t = np.linspace(0, sp, 60); e = float(np.sqrt(((SH.model((f['a'], f['h'], d, 100), t) ** .5 - SH.model((f['a'], f['h'], f['d'], f['s']), t) ** .5) ** 2).mean()))
            if e < .09: f.update(d=min(d, 100), s=100.0)
            else: f['s'] = max(f['s'], 12.0) if sp > 1 else f['s']
        note.append('held' if f.get('held') else 'decays')
    q = ref['release'][1]; least = float(np.clip(q * .5, .06, .6)); own = SH.release(env); rel = SH.release(env, np.concatenate([np.asarray(u['dur'], float) - np.asarray(u['gate'], float) for _, u in p.members]))
    if own is None: rel = least; note.append('release added')
    else: rel = min(own, max(rel, least))                                          # tails that the next note cuts short in the songs do not ring on here
    f['r'] = float(np.clip(rel, .02, 8)); f['note'] = note; f['span'] = span; return f


def gens(f, vib=None):
    tc = sf2.timecents; g = dict(attackVolEnv=tc(f['a']) if f['a'] > .001 else -12000, holdVolEnv=tc(f['h']) if f['h'] > .001 else -12000, decayVolEnv=tc(min(100, max(.002, f['d']))), sustainVolEnv=int(min(1000, round(f['s'] * 10))), releaseVolEnv=tc(f['r']))
    if vib: g.update(vibLfoToPitch=int(round(vib['cents'])), freqVibLFO=int(round(1200 * math.log2(vib['hz'] / 8.176))), delayVibLFO=tc(vib['delay']) if vib['delay'] > .001 else -12000)
    if f.get('trem'): t = f['trem']; g.update(modLfoToVolume=int(round(t['db'] * 10 / 2)), freqModLFO=int(round(1200 * math.log2(t['hz'] / 8.176))), delayModLFO=tc(t['at']) if t['at'] > .001 else -12000)
    return g


MODS = [(0x0102, 'initialFilterFc', 0, 0, 0), (0x0102, 'initialFilterFc', 0, 0x0D02, 0)]      # velocity changes the loudness only, as in the engine


def vibrato(u, sine):
    v = u['ins']['vib']
    if v and v[1] and v[2]: return dict(delay=v[0] / FPS, cents=v[1] * 100 / 64, hz=v[2] * FPS / 64)
    return dict(delay=.3, cents=18.0, hz=5.5) if sine else None


# ---------------------------------------------------------------- the font
class Font:
    def __init__(f, title): f.title = title; f.tuned = set(); f.presets = {}; f.rows = []; f.route = {}; f.kits = []; f.hits = {}; f.size = 0


def shifts(U, T, classes, rot, songs=(), notes=(), ents=None):
    """MIDI key minus GAX note of every instrument, its fine tuning (semitones) against the exact pitch, and whether it has a pitch.
    rot: {(set, ins): ('at', MIDI pitch at the middle key) or ('by', semitones to add to the measured pitch)}"""
    out = {}; x = {}
    for k, u in U.items():
        c = classes.get(k)
        if c is None or c >= 128 or u.get('main') is None: continue
        r = rot.get(k); off = u.get('off')
        if r and r[0] == 'at': off = r[1] - u['med']
        elif r and off is not None: off += r[1]
        if off is not None and (u['pitch']['clear'] > .5 or r): x[k] = off - T.get(k[0], 0.0)
    near = HA.settle(songs, notes, x, {k for k in x if U[k]['pitch']['clear'] > .6 or k in rot}, ents)
    for k, u in U.items():
        c = classes.get(k)
        if c is None or c >= 128 or u.get('main') is None: continue
        if k in x: sh = near[k]; fine = x[k] - sh; ok = True
        else: sh = 60 - u['med']; fine = 0.0; ok = False                            # no pitch to speak of: middle C is the usual note
        sh += PA.OCT.get(c, 0)
        if 113 <= c <= 118 and c != 114: sh += 12 * int(round((60 - u['med'] - sh) / 12))      # General MIDI's drums and blocks sit around middle C whatever they sound
        while u['med'] + sh > 108: sh -= 12
        while u['med'] + sh < 21: sh += 12
        out[k] = (sh, fine, ok)
    return out


def melodic(F, P, sh, T, sines, names, budget):
    """bakes the melodic patches and makes their presets"""
    for p in P:
        if p.cls >= 128 or p.slot is None: continue
        k0, u = p.members[0]; ins = u['ins']; c = p.slot[1]; s0, fine, pitched = sh[k0]; t = T.get(k0[0], 0.0); f = adsr(c, p); sine = p.ent in sines; vib = vibrato(u, sine); keys = [round(n) + sh[k][0] for k, w in p.members for n in w['keys']]; lo, hi = min(keys), max(keys)
        med = u['med'] + s0; kq = min(KEYS, key=lambda x: abs(x - med)); want = BASE + (REF['level'][str(c)].get(str(kq)) or 0); name = names(p); zones = []
        if not p.macro:
            z = B.plain(ins, u['main'][0], u['fs'], u['pitch']['P']); shift = 12 * math.log2(z['exact'] / u['fs'])      # the stored rate against the rate of the middle note
            root = med + shift; lev = loud(preview(z, -shift, 1.0, f)); k = min(10 ** ((want - lev) / 20), .98 / (np.abs(z['pcm']).max() + 1e-9))          # root: the key at which the stored rate is right
            S = sf2.Sample(name, pcm16(z['pcm'], k), z['rate'], 60, 0, z['loop']); S.root, S.corr = keyed(root, (fine + t) if pitched else 0); zones.append(sf2.Zone(S)); n = len(z['pcm'])
        else:
            step = 1 if hi - lo <= 26 else 2; ks = list(range(lo, hi + 1, step)); ks += [a for a in range(lo - 3, 20, -3)] + [a for a in range(ks[-1] + 3, 109, 3)]; ks = sorted(set(a for a in ks if 12 <= a <= 115)); k = None; n = 0; Z = []
            hz = u['hz'] if u.get('hz') and u['pitch']['clear'] > .6 else None; zm = B.macro(ins, med - s0, hz); lev = loud(preview(zm, 0, 1.0, f)); peak = np.abs(zm['pcm']).max(); size = len(zm['pcm'])
            room = budget // 5 if p.spare else budget
            if size * len(ks) > room: ks = thin(ks, lo, hi, max(12, int(room / size)))
            for a in ks: z = B.macro(ins, a - s0, hz * 2 ** ((a - med) / 12) if hz else None); Z.append((a, z)); peak = max(peak, np.abs(z['pcm']).max())
            k = min(10 ** ((want - lev) / 20), .98 / (peak + 1e-9)); edge = [0] + [(a + b + 1) // 2 for (a, _), (b, _) in zip(Z, Z[1:])] + [128]
            for i, (a, z) in enumerate(Z):
                S = sf2.Sample('%s %d' % (name[:15], a), pcm16(z['pcm'], k), z['rate'], a, 0, z['loop']); S.root, S.corr = keyed(a, (fine + t) if pitched else 0); zones.append(sf2.Zone(S, edge[i], edge[i + 1] - 1)); n += len(z['pcm'])
        p.k = k; p.f = f; p.vib = vib; g = gens(f, vib); I = sf2.Instrument(name, zones, g, MODS); F.presets[p.slot] = sf2.Preset(name, p.slot[0], p.slot[1], [(I, 0, 127, {})]); p.inst = I; F.size += n * 2; p.keys = (lo, hi); p.loops = zones[0].sample.loop is not None
        for kk, w in p.members:
            s, fi, ok = sh[kk]
            fi = fi - fine if ok and pitched else 0.0
            if u.get('fs') and w.get('fs') and u['main'][0] == w['main'][0]:       # one recording, one pitch per key: the key that reads it at the rate this member wants
                d = s + w['med'] - (med + 12 * math.log2(w['fs'] / u['fs'])); n0 = int(round(d)) if abs(d) > .75 else 0; s -= n0; fi = n0 - d
            F.route[kk] = dict(slot=p.slot, sh=s, fine=fi if abs(fi) > .004 else 0.0, k=k, gain=SH.fit(w['ins']['env'], f['span'])['gain'] * (1.0 if p.macro else level(w)) * ratio(w, u, p.macro), hold=f['s'] < 40, at=w['med'] if w.get('fixed') else None)
        F.rows.append(dict(kind='macro' if p.macro else 'sample', slot=p.slot, name=name, patch=p, f=f, vib=vib, keys=(lo, hi), n=p.n, songs=len({s for _, w in p.members for s in w['songs']})))


def level(u):
    """volume the instrument's own macro sets (0-1); a baked macro has it in its samples, a plain recording gets it in the MIDI"""
    return max([a[2] for a in R.segments(u['ins'], u['med'], 30) if a[4]] or [255]) / 255


def ratio(w, u, macro):
    """loudness of one member's recording against that of the patch it shares"""
    a, b = (x['ins']['slots'][min(x['main'][0], len(x['ins']['slots']) - 1)]['data'] for x in (w, u))
    if a is b or len(a) == len(b) and np.array_equal(a, b): return 1.0
    x, y = (float(np.sqrt((R.play(v['ins'], v['med'], 30, None, 22050, env=False, raw=not macro) ** 2).mean())) for v in (w, u)); return float(np.clip(x / y, .1, 10)) if x > 1e-5 and y > 1e-5 else 1.0


def keyed(root, tune):
    """root key and correction in cents for a sample whose pitch lies `tune` semitones above key number `root`"""
    x = root + tune; r = int(math.floor(x + .5)); return max(0, min(127, r)), int(round((r - x) * 100))


def thin(ks, lo, hi, n):
    a = np.linspace(0, len(ks) - 1, min(n, len(ks))); return sorted({ks[int(round(i))] for i in a})


# ---------------------------------------------------------------- drums
def bake_hits(F, H):
    """one sample per hit, at the level a drum of its kind has in the reference fonts"""
    count = collections.Counter()
    for key, h in sorted(H.items(), key=lambda x: (-x[1]['n'], x[1]['cls'], x[1]['rp'])):
        u = h['u']; ins = u['ins']; c = h['cls'] - 128; t = min(h['ticks'], 178); z = B.hit(ins, h['note'], t, None if h['bend'] is None else list(h['bend']), None if h['vols'] is None else list(h['vols']))
        if z is None: h['z'] = None; continue
        y = preview(z, 0, min(2.0, len(z['pcm']) / z['rate'] + .05)); want = BASE + REF['drum'].get(str(38 if c == 100 else min(87, max(27, c))), -1.0); k = min(10 ** ((want - loud(y, 2)) / 20), .98 / (np.abs(z['pcm']).max() + 1e-9)); count[c] += 1; name = DNAME.get(c, 'Drum %d' % c); name += ' %d' % count[c] if count[c] > 1 and not name[-1].isdigit() else '-%d' % count[c] if count[c] > 1 else ''
        h['k'] = k; h['z'] = z; h['name'] = name[:20]; h['S'] = sf2.Sample(name[:20], pcm16(z['pcm'], k), z['rate'], 60, 0, None); F.size += 2 * len(z['pcm'])


HAT = {42, 44, 46}
DG = dict(attackVolEnv=-12000, holdVolEnv=-12000, decayVolEnv=0, sustainVolEnv=0, releaseVolEnv=sf2.timecents(60), sampleModes=0)      # rings out whatever the key does
DNAME = {25: 'Snare Roll', 26: 'Finger Snap', 27: 'High Q', 28: 'Slap', 29: 'Scratch Push', 30: 'Scratch Pull', 31: 'Sticks', 32: 'Square Click', 33: 'Metronome', 34: 'Metronome Bell', 35: 'Kick 2', 36: 'Kick 1', 37: 'Side Stick', 38: 'Snare 1', 39: 'Hand Clap', 40: 'Snare 2', 41: 'Low Floor Tom', 42: 'Closed Hat',
         43: 'High Floor Tom', 44: 'Pedal Hat', 45: 'Low Tom', 46: 'Open Hat', 47: 'Low-Mid Tom', 48: 'Hi-Mid Tom', 49: 'Crash 1', 50: 'High Tom', 51: 'Ride 1', 52: 'China', 53: 'Ride Bell', 54: 'Tambourine', 55: 'Splash', 56: 'Cowbell', 57: 'Crash 2', 58: 'Vibraslap', 59: 'Ride 2', 60: 'High Bongo', 61: 'Low Bongo',
         62: 'Mute Conga', 63: 'High Conga', 64: 'Low Conga', 65: 'High Timbale', 66: 'Low Timbale', 67: 'High Agogo', 68: 'Low Agogo', 69: 'Cabasa', 70: 'Maracas', 71: 'Short Whistle', 72: 'Long Whistle', 73: 'Short Guiro', 74: 'Long Guiro', 75: 'Claves', 76: 'High Woodblock', 77: 'Low Woodblock', 78: 'Mute Cuica',
         79: 'Open Cuica', 80: 'Mute Triangle', 81: 'Open Triangle', 82: 'Shaker', 83: 'Jingle Bell', 84: 'Bell Tree', 85: 'Castanets', 86: 'Mute Surdo', 87: 'Open Surdo', 100: 'Drum Loop'}
VNAME = {'12.8': 'Barafon', '12.16': 'Barafon 2', '14.8': 'Church Bell', '24.8': 'Ukulele', '25.8': '12-String Gt', '25.16': 'Mandolin', '26.8': 'Hawaiian Gt', '28.8': 'Funk Guitar', '80.8': 'Sine Lead', '122.1': 'Rain', '122.2': 'Thunder', '122.3': 'Wind', '122.4': 'Stream', '122.5': 'Bubble', '123.1': 'Dog', '123.5': 'Animal',
         '124.2': 'Creak', '124.4': 'Scratch', '124.5': 'Wind Chimes', '125.5': 'Siren', '125.6': 'Train', '125.7': 'Jet', '126.1': 'Laughing', '126.2': 'Screaming', '126.3': 'Punch', '127.1': 'Machine Gun', '127.2': 'Lasergun', '127.3': 'Explosion'}


def called(p):
    """what a melodic patch is, in words"""
    c = SHORT[p.cls]
    return VNAME.get(p.word, c) if p.kind == 'var' else {'vox': 'Voice', 'mloop': 'Music Loop'}.get(p.word, 'Effect') if p.kind == 'fx' or p.word == 'mloop' else c + (' Phrase' if p.kind == 'phrase' else '')


def preset_name(p):
    """GM name of the slot in bank 0; in the variation banks the name of the sound with its bank"""
    b, c = p.slot; n = called(p)
    if p.kind == 'note': n = SHORT[c]
    if not b: return n[:20]
    s = ' b%d' % b; n = n.replace(' Phrase', ' Phr') if len(n) + len(s) > 20 else n; return n[:20 - len(s)] + s


def drum_zone(h, key, semis=0, cls=None):
    g = dict(DG); g['overridingRootKey'] = max(0, min(127, key - int(semis)))
    if (cls if cls is not None else h['cls'] - 128) in HAT: g['exclusiveClass'] = 1
    return sf2.Zone(h['S'], key, key, g)


def kits(F, H, G):
    """G: [(songs, {hit: key})] -> drum presets in bank 128, kit number per song. Drums no song plays take free keys of the first kit"""
    nums = [0, 8, 16, 24, 32, 40, 48, 25, 56, 1, 2, 3, 4, 5, 6, 7]; F.kitof = {}; F.kitmap = []; main = {}; G = list(G); spare = [k for k, h in H.items() if h.get('spare') and h.get('z') is not None]
    if spare:
        songs, a = G[0] if G else ([], {}); a = dict(a); used = set(a.values())
        for k in sorted(spare, key=lambda k: (H[k]['cls'], pitch_order(H[k]))):
            c = H[k]['cls'] - 128; row = next((r for r, _ in K.ROWS if c in r), ()); near = sorted(row, key=lambda x: abs(row.index(x) - row.index(c))) if row else (c,) + K.TWIN.get(c, ()); a[k] = next(x for x in list(near) + K.EXTRA if x not in used and not (x in range(27, 35) and x == c and x not in near)); used.add(a[k])
        G[:1] = [(songs, a)]
    for i, (songs, a) in enumerate(G):
        num = nums[i]; zones = {}; rows = []
        for hk, key in sorted(a.items(), key=lambda x: x[1]):
            h = H[hk]
            if h.get('z') is None: continue
            zones[key] = drum_zone(h, key); rows.append((key, hk, 'own'))
        if i == 0: main = {key: hk for key, hk, _ in rows}
        else:
            for key, hk in main.items():
                if key not in zones and 27 <= key <= 87: zones[key] = drum_zone(H[hk], key, cls=key); rows.append((key, hk, 'kit 0'))
        F.kits.append(dict(num=num, zones=zones, rows=rows, songs=songs)); F.kitmap.append(a)
        for s in songs: F.kitof[s] = i


def pitch_order(h): f, r = K.pitch_of(h); return f or 0, r


def fill_drums(F, H, near):
    """GM keys 35-81 (and the GS ones around them) without a sound of their own get the game's most similar drum"""
    pool = [(hk, h) for hk, h in H.items() if h.get('z') is not None and h['cls'] - 128 < 88]
    for kit in F.kits:
        own = {key: hk for key, hk, w in kit['rows'] if w != 'fill'}; here = list(dict.fromkeys(own.values())) or [hk for hk, _ in pool]
        for key in range(27, 88):
            if key in kit['zones'] or not pool: continue
            order = near['drum'].get(str(key), []); rank = {c: i for i, c in enumerate(order)}
            def cost(hk): h = H[hk]; c = h['cls'] - 128; return (rank.get(c, 99) + (0 if hk in here else 3) + (.5 if h['bend'] is not None else 0), -h['n'])
            hk = min({x[0] for x in pool}, key=cost); h = H[hk]; semi = 0
            if key in K.TOMS and h['cls'] - 128 in K.TOMS:
                f = K.pitch_of(h)[0]; f = f if f and 40 < f < 500 else K.TOMHZ[h['cls'] - 128]; semi = max(-9, min(9, round(12 * math.log2(K.TOMHZ[key] / f))))
            kit['zones'][key] = drum_zone(h, key, semi, cls=key); kit['rows'].append((key, hk, 'fill'))


# ---------------------------------------------------------------- programs the game has no sound for
LOW = set(range(32, 40)) | {43, 47, 58}


def fill_programs(F, P, near, sines):
    every = [p for p in P if p.slot and p.cls < 128 and getattr(p, 'inst', None)]; mains = {}
    for p in sorted(every, key=lambda p: (p.kind != 'var', -p.weight)):                 # a variation stands in for its own program
        if p.kind == 'var' and p.cls < 119 and (0, p.cls) not in F.presets: q = F.presets[p.slot]; F.presets[(0, p.cls)] = sf2.Preset(q.name, 0, p.cls, q.layers); F.rows.append(dict(kind='same', slot=(0, p.cls), name=q.name, patch=p, f=p.f, vib=p.vib, keys=None, n=0, songs=0))
    for p in sorted(every, key=lambda p: -p.weight):
        if p.kind in ('note', 'var') and p.cls < 119: mains.setdefault(p.ent, p)
    pool = list(mains.values()) or every
    if not pool: return
    top = max(p.weight for p in pool) or 1; noise = [p for p in every if p.cls >= 119]
    for c in range(128):
        if (0, c) in F.presets: continue
        rank = {x: i for i, x in enumerate(near['prog'][str(c)])}; hold = c in PA.SUSTAIN
        def cost(p): return rank.get(p.cls, 127) + (25 if hold and not p.loops else 0) + (25 if (p.cls in LOW) != (c in LOW) else 0) + (6 if p.macro else 0) - 3 * (p.weight / top) ** .5
        p = min(noise if c >= 119 and noise else pool, key=cost); r = REF['adsr'][str(c)]; loops = p.loops; f = dict(a=min(r['attack'], 1.2) if r['attack'] > .004 else 0.0, h=0.0, d=r['decay'][1], s=min(100.0, r['sustain'][1]), r=min(r['release'][1], 3.0), trem=None)
        if f['s'] >= 60 and not hold: f['d'] = min(45.0, max(.3, f['d']))
        elif hold: f['s'] = min(f['s'], 9.0); f['d'] = max(f['d'], .5)
        if hold and p.f['s'] < 30 and p.f['a'] < .4: f.update(a=max(f['a'], p.f['a']))
        vib = dict(delay=.3, cents=18.0, hz=5.5) if p.ent in sines and hold else None; name = '%s (%s)' % (SHORT[c][:9], SHORT[p.cls][:8]); I = sf2.Instrument(name, p.inst.zones, gens(f, vib), MODS); L = REF['level'][str(c)].get('60') or 0; L0 = REF['level'][str(p.cls)].get('60') or 0; g = {}
        if L < L0 - .5: g['initialAttenuation'] = int(round(min(12, L0 - L) * 10))
        F.presets[(0, c)] = sf2.Preset(name, 0, c, [(I, 0, 127, g)]); F.rows.append(dict(kind='fill', slot=(0, c), name=name, patch=p, f=f, vib=vib, keys=None, n=0, songs=0))


SHORT = ['Piano 1', 'Piano 2', 'El.Grand', 'Honky-tonk', 'E.Piano 1', 'E.Piano 2', 'Harpsichord', 'Clavinet', 'Celesta', 'Glockenspiel', 'Music Box', 'Vibraphone', 'Marimba', 'Xylophone', 'Tubular Bells', 'Dulcimer', 'Organ 1', 'Perc.Organ', 'Rock Organ', 'Church Organ', 'Reed Organ', 'Accordion', 'Harmonica', 'Bandoneon',
         'Nylon Guitar', 'Steel Guitar', 'Jazz Guitar', 'Clean Guitar', 'Muted Guitar', 'Overdrive Gt', 'Distortion Gt', 'Gt Harmonics', 'Acoustic Bass', 'Finger Bass', 'Picked Bass', 'Fretless Bass', 'Slap Bass 1', 'Slap Bass 2', 'Synth Bass 1', 'Synth Bass 2', 'Violin', 'Viola', 'Cello', 'Contrabass', 'Tremolo Str', 'Pizzicato', 'Harp', 'Timpani',
         'Strings 1', 'Strings 2', 'Syn.Strings 1', 'Syn.Strings 2', 'Choir Aahs', 'Voice Oohs', 'Synth Voice', 'Orchestra Hit', 'Trumpet', 'Trombone', 'Tuba', 'Muted Trumpet', 'French Horn', 'Brass', 'Synth Brass 1', 'Synth Brass 2', 'Soprano Sax', 'Alto Sax', 'Tenor Sax', 'Baritone Sax', 'Oboe', 'English Horn', 'Bassoon', 'Clarinet',
         'Piccolo', 'Flute', 'Recorder', 'Pan Flute', 'Bottle Blow', 'Shakuhachi', 'Whistle', 'Ocarina', 'Square Lead', 'Saw Lead', 'Calliope', 'Chiffer Lead', 'Charang', 'Voice Lead', 'Fifths Lead', 'Bass & Lead', 'Fantasia', 'Warm Pad', 'Polysynth', 'Space Voice', 'Bowed Glass', 'Metal Pad', 'Halo Pad', 'Sweep Pad',
         'Ice Rain', 'Soundtrack', 'Crystal', 'Atmosphere', 'Brightness', 'Goblin', 'Echo Drops', 'Star Theme', 'Sitar', 'Banjo', 'Shamisen', 'Koto', 'Kalimba', 'Bagpipe', 'Fiddle', 'Shanai', 'Tinkle Bell', 'Agogo', 'Steel Drums', 'Woodblock', 'Taiko', 'Melodic Tom', 'Synth Drum', 'Reverse Cym', 'Fret Noise', 'Breath Noise', 'Seashore', 'Bird', 'Telephone', 'Helicopter', 'Applause', 'Gun Shot']


def origin(p):
    """which samples and instruments of the game a patch is made of"""
    ids = sorted({s['id'] for k, u in p.members for s in u['ins']['slots'] if s.get('data') is not None and s.get('id', -1) >= 0} if p.macro else {u['ins']['slots'][u['main'][0]].get('id', -1) for k, u in p.members}); ins = sorted({k[1] for k, _ in p.members if k[1] < 100000}); s = lambda L: ', '.join(map(str, L[:8])) + (', ...' if len(L) > 8 else '')
    return ('macro' if p.macro else 'sample'), ('sample %s' % s([x for x in ids if x >= 0])).replace('sample ', 'samples ' if len(ids) > 1 else 'sample '), ('instrument%s %s' % ('s' if len(ins) > 1 else '', s(ins)) if ins else 'no instrument')


NOTE = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
def key_name(k): return '%s%d' % (NOTE[k % 12], k // 12 - 1)


def listing(F, H, path, songs, left, spare_kit=''):
    """the text file that says what sits where"""
    L = [F.title, '=' * len(F.title), '', 'General MIDI soundfont made of the samples and macros of the game (GAX sound engine), and its songs as MIDI files for it.',
         'Program numbers count from 1, as in the General MIDI list. Sample and instrument numbers are those of the XM set. C4 is key 60.', '']
    own = [r for r in F.rows if r['kind'] in ('macro', 'sample')]; own.sort(key=lambda r: (r['slot'][0], r['slot'][1])); fill = sorted([r for r in F.rows if r['kind'] in ('fill', 'same')], key=lambda r: r['slot'][1])
    def sec(x): return '%.3f' % x if x < 1 else '%.1f' % x
    L += ['PRESETS (%d)' % len(own), '%4s %4s  %-20s %-20s %-6s  %-34s %-9s  %-36s %s' % ('bank', 'prog', 'preset', 'sound', 'kind', 'made of', 'keys', 'attack hold decay sustain release', 'used')]
    for r in own:
        p = r['patch']; f = r['f']; kind, smp, ins = origin(p); lo, hi = r['keys']; use = '%d notes in %d song%s' % (r['n'], r['songs'], '' if r['songs'] == 1 else 's') if r['n'] else 'in no song'
        L.append('%4d %4d  %-20s %-20s %-6s  %-34s %-9s  %-36s %s' % (r['slot'][0], r['slot'][1] + 1, r['name'], called(p), kind, (smp + ', ' + ins)[:60], key_name(lo) + '-' + key_name(hi) if r['n'] else 'any', '%s s  %s s  %s s  %s  %s s' % (sec(f['a']), sec(f['h']), sec(f['d']), ('-%.0f dB' % f['s']) if f['s'] < 99 else 'silent', sec(f['r'])), use) + (', vibrato %.1f Hz %.0f cents' % (r['vib']['hz'], r['vib']['cents']) if r['vib'] else ''))
    L += ['', 'STAND-INS (%d): General MIDI programs the game has no sound of its own for play its nearest sound' % len(fill)]
    for r in fill: L.append('%4d %4d  %-20s = %s' % (0, r['slot'][1] + 1, SHORT[r['slot'][1]], called(r['patch']) + ' (bank %d, program %d)' % (r['patch'].slot[0], r['patch'].slot[1] + 1)))
    for i, kit in enumerate(F.kits):
        rows = sorted(kit['rows']); mine = [r for r in rows if r[2] == 'own']; L += ['', 'DRUM KIT %d (%s): %d drums of its own%s' % (kit['num'] + 1, KITS.get(kit['num'], 'Kit %d' % kit['num']), len(mine), ', used by ' + ', '.join(songs[s] for s in kit['songs'] if songs[s]) if any(songs[s] for s in kit['songs']) else ''), '%4s %-5s %-20s %-20s %s' % ('key', '', 'General MIDI', 'sound', 'made of')]
        for key, hk, how in mine:
            h = H[hk]; kind, smp, ins = origin(h['p']); moved = [w for w, on in (('pitch slide', h['bend'] is not None), ('volume move', h['vols'] is not None)) if on]; n = sum(h['songs'][s] for s in kit['songs'])
            L.append('%4d %-5s %-20s %-20s %s' % (key, key_name(key), DNAME[key] if 27 <= key <= 87 else '-', h['name'], '%s, %s%s, %s' % (kind + ' of ' + smp if kind == 'macro' else smp, ins, ', ' + ' and '.join(moved) + ' baked in' if moved else '', '%d notes' % n if n else 'in no song')))
        rest = collections.defaultdict(list)
        for key, hk, how in rows:
            if how != 'own': rest[H[hk]['name']].append(key)
        if rest: L += ['  other keys: ' + '; '.join('%s = %s' % (n, ' '.join(map(str, k))) for n, k in sorted(rest.items(), key=lambda x: x[1][0]))]
    if left: L += ['', 'LEFT OUT: recordings over 3 seconds (loops and pieces of music, not samples)'] + ['  ' + x for x in left]
    open(path, 'w', encoding='utf-8').write('\n'.join(x.rstrip() for x in L) + '\n')


KITS = {0: 'Standard Kit', 8: 'Room Kit', 16: 'Power Kit', 24: 'Electronic Kit', 25: 'TR-808 Kit', 32: 'Jazz Kit', 40: 'Brush Kit', 48: 'Orchestra Kit', 56: 'SFX Kit'}


def finish(F, path, info):
    """writes the soundfont"""
    pres = [F.presets[k] for k in sorted(F.presets)]
    for kit in F.kits:
        I = sf2.Instrument('Kit %d' % kit['num'], [kit['zones'][k] for k in sorted(kit['zones'])], None, MODS); pres.append(sf2.Preset(KITS.get(kit['num'], 'Kit %d' % kit['num']), 128, kit['num'], [(I, 0, 127, {})]))
    return sf2.write(path, pres, F.title[:60], info)


# ---------------------------------------------------------------- songs
def song_midi(F, H, EV, si, s, q, path, title):
    """one song as a MIDI file for this font -> statistics"""
    clock = MI.Clock(q['rows']); N = []; D = []; st = collections.Counter(); kit = F.kitof.get(si); fines = {}
    def route(k): return F.route.get(k + (1,)) if (si, k) in F.tuned else F.route.get(k)          # a tuned drum has a melodic preset beside its kit keys
    for L in q['chans']:
        for v in L:
            r = route((s['iset'], v['ins']))
            if r is None or not v['vol'] and not v['vols']: continue
            fines.setdefault(r['slot'], collections.Counter())[round(r['fine'] * 100)] += 1
    for L in q['chans']:
        for v in L:
            k = (s['iset'], v['ins']); r = route(k)
            if r is None: st['left out'] += k not in F.isdrum; continue
            if not v['vol'] and not v['vols']: continue
            fc = fines[r['slot']]; base = fc.most_common(1)[0][0]; cents = round(r['fine'] * 100) - base; cents = cents if len(fc) > 1 and 3 <= abs(cents) <= 50 else 0
            if r.get('at') is not None and v['note'] != r['at']:                       # a fixed pitch: the note number does not matter
                v = dict(v, bend=[(t, x - v['note'] + r['at']) for t, x in v['bend']], note=r['at'])
            for a, z, key, vc, bc in MI.notes_of(v, r, r['hold']):
                N.append(((r['slot'][0], r['slot'][1], cents), (a, z, key + r['sh'], [(t, x * r['gain'] / r['k']) for t, x in vc], bc)))
    if kit is not None:
        a = F.kitmap[kit]
        for t, hk, vol, k in EV.get(si, []):
            h = H[hk]
            if h.get('z') is not None and hk in a: D.append((t, a[hk], vol / h['k']))
    if not N and not D: return None
    lane = [np.percentile([max(x for _, x in n[3]) for n in l.notes], 85) for l in MI.lanes(N)] if N else []; top = max([x / (104 / 127) ** 2 for x in lane] + ([np.percentile([d[2] for d in D], 90) / (112 / 127) ** 2] if D else [])); G = (118 / 127) ** 2 / max(top, 1e-9)
    N = [(p, (a, z, key, [(t, x * G) for t, x in vc], bc)) for p, (a, z, key, vc, bc) in N]; D = [(t, key, a * G) for t, key, a in D]; e = s.get('echo'); rev = 0
    if e and e[2]: rev = int(min(100, 20 + 90 * e[2] / 16))
    names = {p: F.presets[(p[0], p[1])].name + (' %+dc' % p[2] if p[2] else '') for p, _ in N}; kn = F.kits[kit]['num'] if kit is not None else 0
    routes = dict(name=lambda p: names[p], kit=kn, kitname='Drums', kitbank=0); r = MI.write(path, N, title, routes, D, clock, q['end'], q['loop'], rev); st.update(r); st['bpm'] = round(60e6 / clock.tempi()[0][1], 1); F.gain = G; return dict(st)


def titles(songs):
    """file names of the songs, the same as in the XM sets; None for doubles"""
    import re, gax2xm as X
    out = []; seen = set()
    for s in songs:
        n = os.path.splitext(os.path.basename(s['file']))[0]; t = s['name'].strip(); q = re.fullmatch(r'AGB-\w+-\w+-(\w+)', n)
        if q: n = '%s %s' % (q.group(1)[-2:], t) if t else 'Song ' + q.group(1)[-2:]
        elif re.fullmatch(r'\d+', n) and t and t != n: n = '%s %s' % (n.zfill(2), t)
        elif re.fullmatch(r'\d', n): n = n.zfill(2)
        n = X.clean(n)
        if s.get('dup'): out.append(None); continue
        while n.lower() in seen: n += ' (2)'
        seen.add(n.lower()); out.append(n)
    return out
