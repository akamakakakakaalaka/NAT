"""Best available version of each Schiøler sample, and its GM/GS slot.

For each target recording:
  1. same recording: every font sample that the deep comparator judged identical or the same recording (not on pure-tone
     evidence alone, not his own games' fonts, not FM renders), from the SoundFont scans (free fonts; their hit samples were
     kept as .npz) and the two GS fonts (Bill90's SoundFont, ColomboGMGS2), ranked by quality: covers the whole sound,
     bit depth, real bandwidth (highest frequency within 60 dB of the spectrum's peak, 1/3-octave smoothed), sample rate,
     length;
  2. similar sound (recreation): every sample of the two GS fonts compared by spectrum (1/6-octave bands 60-3800 Hz, on
     the attack and on the body) and level envelope, with the candidate set to the target's pitch (both fundamentals
     measured; drums and noises over +-24 semitones); where the label names an instrument, the candidates are limited to
     that GM program family or drum notes;
  3. GM/GS slot: read from the presets that play the chosen GS-font sample (the same-recording one if there is one, else
     the most similar): GM program and GS bank (variation) for melodic sounds, GS drum kit (program) and note for drums.
usage: python3 best_match.py <out.json> [target,...]   (cwd srcid_ms, SRCID_DIR set)"""
import os, sys, re, json, glob, math, collections, warnings
import numpy as np
warnings.filterwarnings('ignore'); sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(os.getcwd(), '../ms'))
import soundfile as sf
from scipy.signal import welch
import deep, match, time
from v2_search import load_fonts, at, judge

I = json.load(open('sbm/info.json'))
SFE = json.load(open('sf_evidence.json'))
OWN = ('[GBA] Crash Bandicoot Fusion', '[GBA] Crash Nitro Kart', 'Madagascar ds sf2 and midi')
GSF = ("Bill90's SoundFont.sf2", 'ColomboGMGS2.sf2')
FIRM = ('identical', 'same')
REJECTED = {(1436, 'MUS082_6'), (1436, 'Organ1')}   # as in sf_evidence.py (free-font matches come only from sf_evidence.json, which applies it and the FM rule)

GM = ('Acoustic Grand Piano|Bright Acoustic Piano|Electric Grand Piano|Honky-tonk Piano|Electric Piano 1|Electric Piano 2|Harpsichord|Clavi|'
      'Celesta|Glockenspiel|Music Box|Vibraphone|Marimba|Xylophone|Tubular Bells|Dulcimer|Drawbar Organ|Percussive Organ|Rock Organ|'
      'Church Organ|Reed Organ|Accordion|Harmonica|Tango Accordion|Acoustic Guitar (nylon)|Acoustic Guitar (steel)|Electric Guitar (jazz)|'
      'Electric Guitar (clean)|Electric Guitar (muted)|Overdriven Guitar|Distortion Guitar|Guitar Harmonics|Acoustic Bass|'
      'Electric Bass (finger)|Electric Bass (pick)|Fretless Bass|Slap Bass 1|Slap Bass 2|Synth Bass 1|Synth Bass 2|Violin|Viola|Cello|'
      'Contrabass|Tremolo Strings|Pizzicato Strings|Orchestral Harp|Timpani|String Ensemble 1|String Ensemble 2|Synth Strings 1|'
      'Synth Strings 2|Choir Aahs|Voice Oohs|Synth Voice|Orchestra Hit|Trumpet|Trombone|Tuba|Muted Trumpet|French Horn|Brass Section|'
      'Synth Brass 1|Synth Brass 2|Soprano Sax|Alto Sax|Tenor Sax|Baritone Sax|Oboe|English Horn|Bassoon|Clarinet|Piccolo|Flute|Recorder|'
      'Pan Flute|Blown Bottle|Shakuhachi|Whistle|Ocarina|Lead 1 (square)|Lead 2 (sawtooth)|Lead 3 (calliope)|Lead 4 (chiff)|'
      'Lead 5 (charang)|Lead 6 (voice)|Lead 7 (fifths)|Lead 8 (bass + lead)|Pad 1 (new age)|Pad 2 (warm)|Pad 3 (polysynth)|Pad 4 (choir)|'
      'Pad 5 (bowed)|Pad 6 (metallic)|Pad 7 (halo)|Pad 8 (sweep)|FX 1 (rain)|FX 2 (soundtrack)|FX 3 (crystal)|FX 4 (atmosphere)|'
      'FX 5 (brightness)|FX 6 (goblins)|FX 7 (echoes)|FX 8 (sci-fi)|Sitar|Banjo|Shamisen|Koto|Kalimba|Bag pipe|Fiddle|Shanai|Tinkle Bell|'
      'Agogo|Steel Drums|Woodblock|Taiko Drum|Melodic Tom|Synth Drum|Reverse Cymbal|Guitar Fret Noise|Breath Noise|Seashore|Bird Tweet|'
      'Telephone Ring|Helicopter|Applause|Gunshot').split('|')
DRUM = {27: 'High Q', 28: 'Slap', 29: 'Scratch Push', 30: 'Scratch Pull', 31: 'Sticks', 32: 'Square Click', 33: 'Metronome Click',
        34: 'Metronome Bell', 35: 'Acoustic Bass Drum', 36: 'Bass Drum 1', 37: 'Side Stick', 38: 'Acoustic Snare', 39: 'Hand Clap',
        40: 'Electric Snare', 41: 'Low Floor Tom', 42: 'Closed Hi-Hat', 43: 'High Floor Tom', 44: 'Pedal Hi-Hat', 45: 'Low Tom',
        46: 'Open Hi-Hat', 47: 'Low-Mid Tom', 48: 'Hi-Mid Tom', 49: 'Crash Cymbal 1', 50: 'High Tom', 51: 'Ride Cymbal 1',
        52: 'Chinese Cymbal', 53: 'Ride Bell', 54: 'Tambourine', 55: 'Splash Cymbal', 56: 'Cowbell', 57: 'Crash Cymbal 2',
        58: 'Vibraslap', 59: 'Ride Cymbal 2', 60: 'Hi Bongo', 61: 'Low Bongo', 62: 'Mute Hi Conga', 63: 'Open Hi Conga',
        64: 'Low Conga', 65: 'High Timbale', 66: 'Low Timbale', 67: 'High Agogo', 68: 'Low Agogo', 69: 'Cabasa', 70: 'Maracas',
        71: 'Short Whistle', 72: 'Long Whistle', 73: 'Short Guiro', 74: 'Long Guiro', 75: 'Claves', 76: 'Hi Wood Block',
        77: 'Low Wood Block', 78: 'Mute Cuica', 79: 'Open Cuica', 80: 'Mute Triangle', 81: 'Open Triangle', 82: 'Shaker',
        83: 'Jingle Bell', 84: 'Bell Tree', 85: 'Castanets', 86: 'Mute Surdo', 87: 'Open Surdo'}
KIT = {0: 'STANDARD', 1: 'STANDARD 2', 8: 'ROOM', 16: 'POWER', 24: 'ELECTRONIC', 25: 'TR-808', 26: 'DANCE', 32: 'JAZZ',
       40: 'BRUSH', 48: 'ORCHESTRA', 49: 'ETHNIC', 50: 'KICK & SNARE', 56: 'SFX', 57: 'RHYTHM FX', 127: 'CM-64/32L'}
# label -> (GM programs, GS drum notes) the similar-sound search is limited to; (None, None) = no instrument named
# label -> (GM programs, GS drum notes) the similar-sound search is limited to; programs before the None marker (all of
# them when there is none... see category()) are what the label means, the rest are relatives searched too
_ = None
CAT = [(r'^\?(sustained|plucked)|plucked tone|crashbass|suspence|chuck|^wave|^ice|^synth\d|^synth$|tabla|chinesedrum|gong|jungledrum', None, None),
       (r'snare-like', [], [38, 40]), (r'^\?low drum', [], [35, 36, 41, 43, 45, 47, 48, 50]), (r'noise percuss', [], list(range(27, 88))),
       (r'side ?stick', [], [37]), (r'snare', [], [38, 40]), (r'^sd\d', [], [38, 40]), (r'bassdrum|^bd\d|kick', [], [35, 36]),
       (r'open hi-?hat', [], [46]), (r'hi-?hat|hihat', [], [42, 44, 46]), (r'^crash', [], [49, 57]), (r'ride', [], [51, 59]),
       (r'cymbal', [], [49, 57, 51, 59, 52, 55]), (r'^tom\b|\btom$', [], [41, 43, 45, 47, 48, 50]), (r'bongo', [], [60, 61]),
       (r'hand ?clap|^clap', [], [39]), (r'shaker', [], [82, 70, 69]), (r'^timb', [], [65, 66]), (r'agogo', [113], [67, 68]),
       (r'timpani', [47], []), (r'glock', [9, _, 8, 10, 112], []), (r'marimba|balafon|barafon', [12, _, 13, 11, 108], []), (r'harpsi', [6], []),
       (r'harp', [46], []), (r'clav', [7], []), (r'pizzicato bass|acoustic bass|picked ?bass|octave bass', [32, 33, 34, 35, _, 43], []),
       (r'pizz', [45], []), (r'low strings', [42, 43, 48, 49], []), (r'synth ?bass', [38, 39, _, 87, 32, 33, 34, 35, 36, 37], []),
       (r'pad strings|synth strings', [50, 51, _, 48, 49, 88, 89, 92, 94], []), (r'string', [48, 49, _, 40, 41, 42, 44, 50, 51, 110], []),
       (r'orch', [48, 49, 55, _, 61], []), (r'oboe', [68, _, 69, 70, 71], []), (r'clarinet', [71, _, 68, 70], []), (r'trumpet', [56, _, 59, 61], []),
       (r'synth brass', [62, 63, _, 61], []), (r'brass', [61, 62, 63, _, 56, 57, 60], []), (r'piccolo', [72, _, 73, 74, 79], []),
       (r'flute', [73, _, 72, 74, 75, 79], []), (r'teki|shakuhachi', [77, 73, _, 75], []), (r'bottle', [76, _, 77, 75], []),
       (r'choir organ', [19, 20, 16, 52, 53], []), (r'choir', [52, 53, 54, _, 91, 85], []), (r'koto|gozheng|guzheng', [107, _, 15, 46], []),
       (r'banjo', [105, _, 24, 25, 106], []), (r'clean guitar', [27, _, 24, 25, 26], []), (r'guitar', [24, 25, 26, 27, 28, 29, 30, 31], []),
       (r'disty', [30, 29, _, 84], []), (r'moog', [81, 80, 38, 39, 87], []), (r'rock saw|saw', [81, _, 62, 63, 87, 30], []), (r'sine', [80, _, 79, 74], []),
       (r'bass', [38, 39, 32, 33, 34, 35, 36, 37, 87], []), (r'accordion', [21, 23], []), (r'french ?horn|horn', [60, _, 61], []),
       (r'piano', [0, 1, 2, 3], []), (r'tubular', [14], []), (r'steel ?drum', [114], []), (r'new age', [88], [])]
CL = json.load(open('../ms/clusters.json'))


def label_of(t):
    """the group's label, and the most telling member name when the label is a bare 'Wave N'"""
    if t >= len(CL): return I[t]['name'].split(' ', 1)[1], I[t]['name'].split(' ', 1)[1]
    lab = CL[t]['label']
    if not re.match(r'^Wave \d+$', lab): return lab, lab
    names = [m[1].split(' ', 1)[1] if ' ' in m[1] else m[1] for m in CL[t]['members']]
    real = [n for n in names if not re.match(r'^Wave \d+$', n) and not n.startswith('?')]
    q = [n for n in names if n.startswith('?')]
    pick = collections.Counter(real or q).most_common(1)
    return lab, pick[0][0] if pick else lab


def category(label):
    """(programs, drum notes, programs the label means) or None"""
    for rx, p, k in CAT:
        if re.search(rx, label, re.I):
            if p is None: return None
            eq = p[:p.index(None)] if None in p else list(p)
            return ([v for v in p if v is not None], k, eq)
    return None


def gm_name(p): return GM[p] if 0 <= p < 128 else str(p)


def parse_use(u):
    m = re.match(r'(\d+):(\d+) (.*?) / (.*) (\d+)-(\d+)$', u)
    return (int(m.group(1)), int(m.group(2)), m.group(3).strip(), int(m.group(5)), int(m.group(6))) if m else None


STD_LAYOUT = {0, 1, 8, 16, 24, 25, 26, 32, 40, 50, 127}   # GS kits that keep the GM note layout
GSKIT_RX = [(r'cm-?64|cm-?32|mt-?32', 127), (r'standard|std', 0), (r'room', 8), (r'power|rock', 16), (r'elec', 24), (r'808', 25),
            (r'dance|techno|house|hip', 26), (r'jazz', 32), (r'brush', 40), (r'orch', 48), (r'ethnic', 49), (r'sfx|effect', 56)]


def slot(uses, drum, cat=None, sample=''):
    """the most canonical GM/GS slot among a sample's uses: a GS drum kit + note, or a melodic GM program with the
    lowest GS bank (bank 0 = capital tone); programs or notes the label names come first. A kit the font numbers its own
    way is mapped to the GS kit its name points to (else STANDARD, if it keeps the GM note layout)"""
    progs, keys = (cat[0], cat[1]) if cat else ([], [])
    kits, mel = [], []
    for u in uses:
        p = parse_use(u)
        if not p: continue
        b, pg, name, lo, hi = p
        if b >= 120 and hi - lo <= 3:
            key = lo if lo == hi else (lo + hi) // 2
            pref = keys.index(key) if key in keys else 99
            if b == 128 and pg in KIT: gs, how = pg, 'gs'
            else:
                gs = next((v for rx, v in GSKIT_RX if re.search(rx, name, re.I)), None); how = 'name' if gs is not None else 'none'
            kits.append((pref, how != 'gs', how == 'none', b != 128, pg, key, name, gs, b))
        elif b < 64:
            pref = progs.index(pg) if pg in progs else 99
            mel.append((pref, b, pg, name, lo, hi))
    k = min(kits) if kits else None; m = min(mel) if mel else None
    if k and m: use_kit = (k[0] < m[0]) if (k[0] != m[0]) else drum
    else: use_kit = bool(k)
    if use_kit:
        pref, _, unmapped, _, pg, key, name, gs, b = k
        if gs is None: gs = 0
        std = (gs in STD_LAYOUT and not unmapped) or key in keys
        return dict(type='drum', kit_program=gs, kit=KIT.get(gs, str(gs)), kit_mapped=not unmapped, found_in=f'{b}:{pg} {name}',
                    note=key, note_name=DRUM.get(key, '') if std else f'({sample})')
    if m:
        _, b, pg, name, lo, hi = m
        return dict(type='melodic', program=pg, program_name=gm_name(pg), gs_bank=b, preset=name, keys=f'{lo}-{hi}')
    return None


def in_cat(uses, cat):
    progs, keys = cat[0], cat[1]
    for u in uses:
        p = parse_use(u)
        if not p: continue
        b, pg, _, lo, hi = p
        if b < 64 and pg in progs: return True
        if b >= 120 and hi - lo <= 3 and any(lo <= k <= hi for k in keys): return True
    return False


# ---------------------------------------------------------------- quality
def quality(x, rate):
    x = np.asarray(x, float); x = x - x.mean(); n = len(x)
    bits = deep.resolution_bits(x) if n > 64 else 0
    f, P = welch(x, rate, nperseg=min(4096, max(256, 1 << int(math.log2(max(n, 256))))))
    P = np.maximum(P, 1e-30)
    # 1/3-octave smoothing on a log grid, then the highest frequency within 60 dB of the peak
    grid = np.exp(np.linspace(np.log(40), np.log(rate / 2 * 0.98), 120)); sm = []
    for g in grid:
        w = (f >= g * 2 ** -(1 / 6)) & (f <= g * 2 ** (1 / 6))
        sm.append(P[w].mean() if w.any() else np.interp(g, f, P))
    sm = 10 * np.log10(np.array(sm)); ok = np.where(sm >= sm.max() - 60)[0]
    edge = float(grid[ok[-1]]) if len(ok) else 0.0
    return dict(rate=int(rate), bits=round(bits, 1), bandwidth_hz=int(round(min(edge, rate / 2))), length_s=round(n / rate, 3))


def qkey(c):
    q = c['quality']
    return (c.get('cover', 1) >= 0.9, min(q['bits'], 16) >= 14.5, min(q['bandwidth_hz'], 20000) // 1000, q['bits'], q['rate'], q['length_s'])


# ---------------------------------------------------------------- similarity features
# every sound is reduced to band energies on a 1/6-octave grid (edges 16 Hz * 2^(j/6), j = 0..63) in 10 ms frames over its
# first 4 s, stored doubly cumulative (over time and over bands), so a candidate played rho times higher can be read
# directly on the target's bands (60-3800 Hz) and time base with a few array look-ups, for all candidates at once.
NT, NE = 400, 64
EDGES = 16 * 2 ** (np.arange(NE) / 6)
U0 = 6 * math.log2(60 / 16)


def feat(x, rate):
    x = np.asarray(x, np.float64); x = x - x.mean()
    nf = 1 << int(math.ceil(math.log2(rate * 0.04))); hop = rate * 0.01
    st = np.round(np.arange(NT) * hop).astype(int)
    x = np.r_[x[:st[-1] + nf], np.zeros(max(0, st[-1] + nf - len(x)))]
    fr = x[st[:, None] + np.arange(nf)[None]] * np.hanning(nf)
    P = np.abs(np.fft.rfft(fr, axis=1)) ** 2
    Cf = np.c_[np.zeros(NT), np.cumsum(P, axis=1)]
    pos = np.clip(EDGES / (rate / nf) + 0.5, 0, Cf.shape[1] - 1)
    i0 = np.floor(pos).astype(int); w = pos - i0; i1 = np.minimum(i0 + 1, Cf.shape[1] - 1)
    CB = Cf[:, i0] * (1 - w) + Cf[:, i1] * w
    CT = np.vstack([np.zeros(NE), np.cumsum(CB, axis=0)])
    tot = np.diff(CB[:, [0, -1]], axis=1)[:, 0]; db = 10 * np.log10(tot + 1e-20)
    on = int(np.argmax(db >= db.max() - 30))
    return CT.astype(np.float32), on


def G(CT, n, t, u):
    """bilinear look-up of the doubly cumulative energy at fractional frame t and band edge u"""
    t = np.clip(t, 0, NT - 1e-3); u = np.clip(u, 0, NE - 1 - 1e-3)
    t0 = np.floor(t).astype(int); ft = t - t0; u0 = np.floor(u).astype(int); fu = u - u0
    a = CT[n, t0, u0]; b = CT[n, t0 + 1, u0]; c = CT[n, t0, u0 + 1]; d = CT[n, t0 + 1, u0 + 1]
    return (a * (1 - ft) + b * ft) * (1 - fu) + (c * (1 - ft) + d * ft) * fu


def views(CT, on, rho, nenv=100):
    """attack spectrum (first 120 ms), body spectrum (120-600 ms), level envelope (100 frames), all on the target's grid"""
    N = len(on); n = np.arange(N)
    u = U0 - 6 * np.log2(rho)[:, None] + np.arange(37)[None]
    t0 = on.astype(float)[:, None]; ta = t0 + 12 * rho[:, None]; tb = t0 + 60 * rho[:, None]
    nn = n[:, None]
    A = np.diff(G(CT, nn, np.broadcast_to(ta, u.shape), u) - G(CT, nn, np.broadcast_to(t0, u.shape), u), axis=1)
    B = np.diff(G(CT, nn, np.broadcast_to(tb, u.shape), u) - G(CT, nn, np.broadcast_to(ta, u.shape), u), axis=1)
    ti = t0 + np.arange(nenv)[None] * rho[:, None]
    ue = u[:, [0, 36]]
    E = []
    for tt in (ti, ti + rho[:, None]):
        g = G(CT, n[:, None, None], np.broadcast_to(tt[:, :, None], (N, nenv, 2)), np.broadcast_to(ue[:, None, :], (N, nenv, 2)))
        E.append(g[:, :, 1] - g[:, :, 0])
    env = np.maximum(E[1] - E[0], 1e-20)
    return A, B, env


def todb(S, floor):
    d = 10 * np.log10(np.maximum(S, 1e-30)); return np.maximum(d, d.max(axis=-1, keepdims=True) - floor)


def distances(T, A, B, env, nenv):
    tA, tB, tE, tlen = T
    out = np.zeros(len(A))
    for w, tS, S in ((0.45, tA, A), (0.35, tB if tlen > 0.15 else tA, B if tlen > 0.15 else A)):
        m = tS > tS.max() - 50; Sd = todb(S, 80)
        dd = (Sd[:, m] - Sd[:, m].mean(1, keepdims=True)) - (tS[m] - tS[m].mean())
        out += w * np.abs(dd).mean(1)
    Ed = 10 * np.log10(env); Ed = np.maximum(Ed - Ed[:, :nenv].max(1, keepdims=True), -60)
    out += 0.2 * np.abs(Ed[:, :nenv] - tE[:nenv]).mean(1)
    return out


# ---------------------------------------------------------------- same-recording candidates
def free_font_index():
    idx = {}
    for f in glob.glob('../sf/run_*/smp/*.npz'):
        try: z = np.load(f); m = json.loads(str(z['meta']))
        except Exception: continue
        for i, k in enumerate(m['keys']):
            name, full, rate = k.split('|', 1)[1].rsplit('|', 2)
            idx[(m['aid'], name)] = (f, f's{i}', int(rate), int(full), m.get('uses', {}).get(name, []), m['file'])
    return idx


def deep_rows():
    R = collections.defaultdict(dict)
    for f in glob.glob('deep/sf2_*.jsonl'):
        for l in open(f):
            try: r = json.loads(l)
            except Exception: continue
            k = (r['target'], r['aid'], r['sample'])
            if k not in R or (r['detail'] or 0) > (R[k]['detail'] or 0): R[k] = r
    return R


def gs_rows():
    """firm GS-font comparisons from every pass (version passes, melodic checks, v2 search, kit pass)"""
    R = {}
    fs = glob.glob('deep/version_*.jsonl') + glob.glob('deep/vrefine_*.jsonl') + glob.glob('deep/vdec_*.jsonl') + glob.glob('deep/mel_*.jsonl') \
        + glob.glob('v2s/s*.jsonl') + ['deep/kit_gs.jsonl'] + glob.glob('deep/bm_check_*.jsonl')
    for f in fs:
        if not os.path.exists(f): continue
        for l in open(f):
            try: r = json.loads(l)
            except Exception: continue
            if 'cand' not in r or 'verdict' not in r: continue
            k = (r['target'], r['font'], r['cand'])
            if k not in R or (r['detail'] or 0) > (R[k]['detail'] or 0): R[k] = r
    return R


def firm(v): return v.split()[0] in FIRM and 'pure-tone' not in v


def main():
    out = sys.argv[1]
    A = list(range(81)) + [1433, 1434, 1435, 1436, 1437, 1438]
    if len(sys.argv) > 2 and sys.argv[2] == 'all': tg = A + [t for t in range(len(I)) if t not in A]
    elif len(sys.argv) > 2: tg = [int(v) for v in sys.argv[2].split(',')]
    else: tg = A
    sh = os.environ.get('SHARD')
    if sh: k, n = map(int, sh.split('/')); tg = tg[k::n]
    else: k = 0
    TG = {T.i: T for T in match.TARGETS}
    chk = open(f'deep/bm_check_{k}.jsonl', 'a')
    C = load_fonts(); print('GS samples', len(C), flush=True)
    byname = {(c['font'], c['name']): c for c in C}
    cache = 'bm_feat.npz'
    if os.path.exists(cache) and np.load(cache)['n'] == len(C):
        z = np.load(cache); CT = z['CT']; CON = z['CON']
    else:
        F = [feat(c['x'], c['rate']) for c in C]
        CT = np.stack([f[0] for f in F]); CON = np.array([f[1] for f in F]); del F
        np.savez(cache, CT=CT, CON=CON, n=len(C))
    F0 = np.array([c['f0'] or 0 for c in C], float)
    print('features', CT.shape, round(CT.nbytes / 2 ** 20), 'MB', flush=True)
    FI = free_font_index(); DR = deep_rows(); GR = gs_rows()
    print('free-font samples kept', len(FI), 'deep rows', len(DR), 'gs rows', len(GR), flush=True)
    res = json.load(open(out)) if os.path.exists(out) else {}
    for t in tg:
        if str(t) in res: continue
        t_start = time.time()
        o = I[t]; lab, lab2 = label_of(t); f = sorted(glob.glob(f'sbm/{t:02d}_*.wav'))[0]; x, rate = sf.read(f)
        if x.ndim > 1: x = x[:, 0]
        cat = category(lab2)
        drumcat = bool(cat and cat[1] and not cat[0])
        f0 = o['f0'] if (o.get('voiced', 0) >= 0.6 and (o.get('f0') or 0) >= 45 and not drumcat) else None
        drum = drumcat or not f0
        g = f'G{t:04d}'

        def cand_free(font, sample, verdict, scan=None):
            fi = FI.get((font, sample)); dr = DR.get((t, font, sample), {})
            if not fi: return None
            z = np.load(fi[0]); q = quality(z[fi[1]], fi[2]); q['length_s'] = round(fi[3] / fi[2], 3)
            return dict(font=font, file=fi[5], sample=sample, verdict=verdict, src='free', detail=dr.get('detail'),
                        cover=dr.get('cover', 1.0), quality=q, uses=fi[4][:6])

        def cand_gs(font, sample, verdict, detail=None, cover=1.0):
            c = byname.get((font, sample))
            if not c: return None
            return dict(font=font, sample=sample, verdict=verdict, src='gs', detail=detail, cover=cover,
                        quality=quality(c['x'], c['rate']), uses=c['uses'])
        # ---- similar sounds in the GS fonts
        CTt, ont = feat(x, rate)
        tA, tB, tE = views(CTt[None], np.array([ont]), np.array([1.0]))
        tdur = len(x) / rate; nenv = int(min(100, max(10, tdur / 0.01))) if drum else int(min(40, max(10, tdur / 0.01)))
        T = (10 * np.log10(np.maximum(tA[0], 1e-30)), 10 * np.log10(np.maximum(tB[0], 1e-30)),
             np.maximum(10 * np.log10(tE[0]) - 10 * np.log10(tE[0][:nenv]).max(), -60), tdur)
        N = len(C); best = np.full(N, np.inf); brho = np.ones(N)
        if f0:
            ok = F0 > 0; r0 = np.where(ok, f0 / np.maximum(F0, 1e-9), 1.0)
            grid = [r0 * m for m in (0.5, 1.0, 2.0)]
        else:
            ok = np.ones(N, bool); grid = [np.full(N, 2 ** (k_ / 12)) for k_ in range(-24, 25)]
        for rho in grid:
            valid = ok & (rho >= 1 / 8) & (rho <= 8)
            A, B, env = views(CT, CON, np.clip(rho, 1 / 8, 8))
            d = np.where(valid, distances(T, A, B, env, nenv), np.inf)
            upd = d < best; best[upd] = d[upd]; brho[upd] = rho[upd]
        order = [i for i in np.argsort(best) if np.isfinite(best[i])]
        incat = [i for i in order if in_cat(C[i]['uses'], cat)] if cat else order

        def fmt(i):
            c = C[i]
            return dict(font=c['font'], sample=c['name'], distance_db=round(float(best[i]), 2), semitones=round(12 * math.log2(brho[i]), 1),
                        quality=quality(c['x'], c['rate']), slot=slot(c['uses'], drum, cat, c['name']), uses=c['uses'][:4])
        similar = [fmt(i) for i in incat[:5]]; similar_any = [fmt(i) for i in order[:3]]
        # ---- same-recording check of the closest GS-font sounds not compared before
        Tm = TG[t]; done_ = {(f_, c_) for (tt, f_, c_) in GR if tt == t}
        pick = []
        for i in incat[:10] + order[:8]:
            if i not in pick and (C[i]['font'], C[i]['name']) not in done_: pick.append(i)
        for i in pick:
            c = C[i]; base = Tm.rate / c['rate']; k0 = -1200 * math.log2(brho[i])
            if f0: win, mo, ks = 2048, 4096, [k0 + o_ + d for o_ in (-1200, 0, 1200) for d in range(-60, 61, 20)]
            else: win, mo, ks = 1024, 2048, [k0 + d for d in range(-120, 121, 10)]
            tt_ = deep.highpass(Tm.x[:win], 0.15)
            vals = sorted(((at(tt_, c['x'], base * 2 ** (kk / 1200), mo), kk) for kk in ks if abs(kk) <= 4800), reverse=True)
            if not vals: continue
            pk = [vals[0][1]] + [kk for v_, kk in vals[1:] if abs(kk - vals[0][1]) >= 40][:1]
            ref = [max((at(tt_, c['x'], base * 2 ** (kk / 1200), mo), kk) for kk in np.arange(p_ - 10, p_ + 11, 2)) for p_ in pk]
            if max(r_[0] for r_ in ref) < 0.4:
                row = dict(target=t, font=c['font'], cand=c['name'], ncc=round(float(max(ref)[0]), 3), cents=round(float(max(ref)[1]), 1),
                           detail=None, cover=None, verdict='different recording (attack correlation below 0.4)')
            else:
                res_ = judge(Tm, c, base, [kk for _, kk in ref])
                if not res_: continue
                o_, kk = res_
                row = dict(target=t, font=c['font'], cand=c['name'], ncc=round(float(max(ref)[0]), 3), cents=round(float(kk), 1),
                           detail=o_['detail'], cover=o_.get('cover'), verdict=o_['verdict'])
            row['uses'] = c['uses'][:6]
            chk.write(json.dumps(row, default=float) + '\n'); chk.flush()
            GR[(t, c['font'], c['name'])] = row
        # ---- same recording (firm) and probably-same
        same, near, seen = [], [], set()
        for m in SFE.get(g, {}).get('matches', []):
            if any(w in m['font'] for w in OWN) or m['sample'].startswith('MDGSC'): continue
            key = (m['font'], m['sample'])
            if key in seen: continue
            seen.add(key)
            c = cand_gs(m['font'], m['sample'], m['verdict']) if m['font'] in GSF else cand_free(m['font'], m['sample'], m['verdict'])
            if c: (same if firm(m['verdict']) else near).append(c)
        for (tt, font, cand), r in GR.items():
            if tt != t or (font, cand) in seen: continue
            v = r['verdict']
            if (t, cand) in REJECTED or not (firm(v) or (v.startswith('probably same') and (r.get('detail') or 0) >= 0.75)): continue
            seen.add((font, cand)); c = cand_gs(font, cand, v, r.get('detail'), r.get('cover', 1.0))
            if c: (same if firm(v) else near).append(c)
        same.sort(key=qkey, reverse=True); near.sort(key=lambda c: (c['detail'] or 0) > 0.9, reverse=True); near.sort(key=qkey, reverse=True)
        # ---- GM/GS slot: the same-recording GS sample if any, else a probably-same one, else the most similar
        chosen = None
        for basis, lst in (('same recording', same), ('probably same recording', near)):
            for s_ in lst:
                if s_['src'] == 'gs':
                    sl = slot(s_['uses'], drum, cat, s_['sample'])
                    if sl: chosen = dict(basis=f'{basis} in {s_["font"]}', sample=s_['sample'], slot=sl); break
            if chosen: break
        if not chosen and cat:
            # the label names the instrument: its GM program / GS note, keeping the closest sample's bank or kit when it agrees
            sl = similar[0]['slot'] if similar else None
            progs, keys, eq = cat
            if drumcat:
                if not (sl and sl['type'] == 'drum' and sl['note'] in keys):
                    sl = dict(type='drum', kit_program=0, kit='STANDARD', kit_mapped=True, found_in='', note=keys[0], note_name=DRUM.get(keys[0], ''))
            elif not (sl and sl['type'] == 'melodic' and sl['program'] in eq):
                p_ = eq[0] if eq else progs[0]
                sl = dict(type='melodic', program=p_, program_name=gm_name(p_), gs_bank=0, preset='', keys='0-127')
            chosen = dict(basis='the instrument the label names' + (f" (closest sample: {similar[0]['font']} \u201c{similar[0]['sample']}\u201d)" if similar else ''),
                          sample=similar[0]['sample'] if similar else '', slot=sl)
        if not chosen and similar and similar[0]['slot']:
            chosen = dict(basis=f"by sound only: most similar in {similar[0]['font']}", sample=similar[0]['sample'], slot=similar[0]['slot'])
        for lst in (same, near):
            for s_ in lst:
                if s_['src'] == 'gs': s_['uses'] = s_['uses'][:8]
        tq = quality(x, rate)
        better = lambda c: c and (c['quality']['rate'] > tq['rate'] * 1.2 or c['quality']['bits'] > tq['bits'] + 2)
        if same and better(same[0]): kind, bestc = 'same recording', same[0]
        elif near and better(near[0]): kind, bestc = 'probably same recording', near[0]
        elif similar: kind, bestc = 'similar sound', similar[0]
        else: kind, bestc = 'none', None
        res[str(t)] = dict(target=t, label=lab, label_used=lab2, n_checked=len(pick), seconds=round(time.time() - t_start, 1), group=f'G{o.get("parent", t):04d}', games=o.get('n_games'), pitched=bool(f0), f0_hz=f0,
                           drum=drum, category=cat and dict(programs=cat[0], notes=cat[1], label_programs=cat[2]), target_quality=tq, kind=kind, best=bestc, same_recording=same[:8],
                           probably_same=near[:5], similar=similar, similar_any=similar_any, gm=chosen)
        b = bestc; sl = chosen and chosen['slot']
        sls = '-' if not sl else (f"kit {sl['kit_program']} {sl['kit']} note {sl['note']} {sl['note_name']}" if sl['type'] == 'drum'
                                  else f"prog {sl['program']} {sl['program_name']} bank {sl['gs_bank']}")
        print(t, f'{time.time() - t_start:.0f}s', lab2[:16].ljust(16), kind[:9].ljust(9), (b['font'][-30:] + ' | ' + b['sample'][:22] + f" {b['quality']['rate']}Hz {b['quality']['bits']}b") if b else '-',
              '||', sls, flush=True)
        json.dump(res, open(out, 'w'), indent=1, default=float)
    print('BEST_MATCH_DONE', flush=True)


if __name__ == '__main__':
    main()
