"""Upgraded GM/GS-layout SoundFont per game: every sample of the game's catalog replaced by the best version found
(same recording at higher quality > clean recreation of a steady synthetic wave > most similar GS-font sound > the
game's own sample), placed at its GM program / GS bank, or in a GS drum kit at its note.

Pitch: every replacement is tuned so that it sounds where the game's sample sounds (alignment of the replacement to
the group's reference copy, plus the pitch of this game's copy relative to that reference).
Length and loops: a game sample that loops gets the replacement's own loop, or a loop of whole periods found at the
same place and blended; a one-shot game sample gets a one-shot replacement (a looped one is unrolled to the game
sample's length). Level: RMS matched to the game sample over its first half second. Envelopes, attenuation and tuning
generators are the game catalog's.
usage: python3 build_sf2.py <out_dir> [game substring ...]"""
import os, sys, re, json, glob, math, csv, collections, importlib.util, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, os.getcwd()); sys.path.insert(0, '../ms')
import numpy as np, soundfile as sf
import sf2 as msf2, deep
from v2_search import at
from recreate import recreate, harmonicity, yin_f0
from best_match import free_font_index, DRUM, KIT, gm_name
spec = importlib.util.spec_from_file_location('sfw', '/home/user/NAT/port/kceo_sf/sf2.py'); W = importlib.util.module_from_spec(spec); spec.loader.exec_module(W)

OUT = sys.argv[1]; ONLY = sys.argv[2:]
os.makedirs(OUT, exist_ok=True)
I = json.load(open('sbm/info.json'))
R = {int(k): v for k, v in json.load(open(os.environ.get('BM_JSON', 'bm/best_match_final.json'))).items()}   # finalize_bm.py output
CI = json.load(open('bm/catalog_index.json'))
for _g in CI.values():
    for _r in _g['presets']: _r['gens'] = {int(k): v for k, v in _r['gens'].items()}
VC = json.load(open('bm/variant_cents.json'))
ALIGN = json.load(open('bm/align.json')) if os.path.exists('bm/align.json') else {}
GSP = {"Bill90's SoundFont.sf2": "../refs/x_Bill90s_SoundFont/Bill90's SoundFont.sf2", 'ColomboGMGS2.sf2': '../refs/x_ColomboGMGS2/ColomboGMGS2.sf2'}
from build_sf2_rules import SYNTH

# ---------------------------------------------------------------- sources
GS = {}
for fn, p in GSP.items():
    d = msf2.read(p); S = d['shdr']; looped = set()
    for pr in msf2.presets(d):
        for ins in pr['insts']:
            for z in ins['zones']:
                if z['sample'] is not None and z['gens'].get('54', z['gens'].get(54, 0)) in (1, 3): looped.add(z['sample'])
    for i, s in enumerate(S):
        k = (fn, s['name'].strip())
        if k in GS or s['end'] - s['start'] < 64: continue
        pcm = np.array(d['smpl'][s['start']:s['end']], np.int16)
        lp = (int(s['ls'] - s['start']), int(s['le'] - s['start'])) if i in looped and s['le'] - s['ls'] > 16 else None
        GS[k] = (pcm, int(s['rate']), lp)
    del d
FI = free_font_index()


def source_audio(font, sample, cand=None):
    if (font, sample) in GS: return GS[(font, sample)]
    if cand and cand.get('uid') is not None:   # a sample kept by the all-fonts scan (allscan.py)
        p = f"../sf/all/saved/{cand['uid']}.npy"
        if os.path.exists(p):
            lp = cand.get('loop'); return (np.load(p).astype(np.int16), int(cand['rate'] if 'rate' in cand else cand['quality']['rate']), tuple(lp) if lp else None)
    fi = FI.get((font, sample))
    if fi: return (np.array(np.load(fi[0])[fi[1]], np.int16), fi[2], None)
    return None


def ref_target(cid):
    f = sorted(glob.glob(f'sbm/{cid:02d}_*.wav'))[0]; t, _ = sf.read(f)
    return t[:, 0] if t.ndim > 1 else t


def align(cid, font, sample, x, rate, hint=None):
    """cents k such that the replacement, played 2^(-k/1200)... i.e. stretch (8363/rate)*2^(k/1200) matches the reference"""
    key = f'{cid}|{font}|{sample}'
    if key in ALIGN: return ALIGN[key]
    t = ref_target(cid); th = deep.highpass(t[:1024], 0.15); base = 8363 / rate; xf = x.astype(float) / 32768
    grid = range(int(hint) - 200, int(hint) + 201, 10) if hint is not None else range(-3600, 3601, 20)
    v0, k0 = max((at(th, xf, base * 2 ** (k / 1200), 2048), k) for k in grid)
    v1, k1 = max((at(th, xf, base * 2 ** (k / 1200), 2048), k) for k in np.arange(k0 - 10, k0 + 11, 2))
    ALIGN[key] = dict(cents=float(k1), ncc=float(v1)); return ALIGN[key]


# ---------------------------------------------------------------- loops, length, level
def onset(y):
    a = np.abs(y.astype(float)); pk = a.max()
    return int(np.argmax(a >= pk * 0.03)) if pk > 0 else 0


def find_loop(y, P, a, b):
    """a loop of a whole number of periods P near [a, b), start chosen for the best match, end blended into start"""
    y = y.astype(float); n = len(y)
    m = max(1, int(round((b - a) / P))); L = int(round(m * P)); Wn = int(min(max(2 * P, 64), 512))
    lo = max(int(2 * P) + 1, int(a - P)); hi = min(int(a + P), n - L - Wn - 1)
    if hi <= lo: return None
    best = None
    for s in range(lo, hi):
        u = y[s:s + Wn]; v = y[s + L:s + L + Wn]
        c = np.dot(u, v) / math.sqrt(np.dot(u, u) * np.dot(v, v) + 1e-9)
        if best is None or c > best[0]: best = (c, s)
    c, s = best; e = s + L
    F = int(min(2 * P, s))
    w = np.linspace(0, 1, F)
    y[e - F:e] = y[e - F:e] * (1 - w) + y[s - F:s] * w
    return np.clip(np.round(y), -32768, 32767).astype(np.int16), (s, e), c


def fit_length(pcm, loop, need):
    """one-shot of at least `need` samples (loop unrolled), 10 ms fade at the end"""
    y = pcm.astype(float)
    if loop and len(y) < need:
        s, e = loop; seg = y[s:e]; reps = int(math.ceil((need - len(y)) / max(1, len(seg)))) + 1
        y = np.r_[y[:e], np.tile(seg, reps)][:max(need, e)]
    return y


def rms(y):
    y = np.asarray(y, float); return math.sqrt(np.mean(y ** 2)) if len(y) else 0.0


# ---------------------------------------------------------------- per copy: the replacement sample
CACHE = {}


def replacement(row):
    cid = row['cid']; r = R.get(cid); h = row['hash']
    xg = np.load(f'../ms/wav/{h}.npy').astype(np.int16)
    g_loop = row['gens'].get(54, 0) in (1, 3) and row['loop'][1] - row['loop'][0] > 8
    cv = VC.get(f'{cid}|{h}', {}).get('cents', 0.0)
    key = (cid, h, g_loop, tuple(row['loop']))
    if key in CACHE:
        c_ = CACHE[key]; return dict(c_, root=min(127, max(0, row['root'] + c_['root_rel'])))
    info = dict(cid=cid, kind='original', font='', sample='')
    out = None
    lab = (r or {}).get('label_used') or (r or {}).get('label') or ''
    f0r = r and r.get('f0_hz')
    dur_g = len(xg) / 8363; i_on_g = onset(xg)
    # 1) same recording at higher quality
    if r and r['kind'] in ('same recording', 'probably same recording') and r['best']:
        b = r['best']; srcd = source_audio(b['font'], b['sample'], b)
        if srcd:
            pcm, rate, lp = srcd
            hint = None
            if b.get('cents') is not None: hint = b['cents']
            al = align(cid, b['font'], b['sample'], pcm, rate, hint)
            out = (pcm, rate, lp, al['cents']); info.update(kind=r['kind'], font=b['font'], sample=b['sample'], ncc=round(al['ncc'], 3))
    # 2) clean recreation of a steady synthetic wave
    if out is None and r and (not r.get('category') or SYNTH.search(lab)) and f0r:
        f0v = f0r * 2 ** (cv / 1200)
        hm = harmonicity(xg.astype(float), 8363, f0v)
        if hm >= 0.97:
            o = recreate(xg.astype(float), 8363, f0v, tuple(row['loop']) if g_loop else None)
            if o:
                pcm = o['pcm']; lp = o['loop']
                CACHE[key] = res = dict(pcm=pcm, rate=o['rate'], loop=lp, root=row['root'], root_rel=0, corr=int(round(o['corr_cents'])), info=dict(
                    info, kind='recreation', harmonicity=o['harmonicity'], extended=o['extended'], law=o['law'], harmonics=o['harmonics']))
                return res
    # 3) most similar GS-font sound
    if out is None and r and (r['similar'] or r.get('similar_any')):
        s = r['best'] if r['kind'] == 'similar sound' and r.get('best') else (r['similar'] or r['similar_any'])[0]; srcd = source_audio(s['font'], s['sample'], s)
        if srcd:
            pcm, rate, lp = srcd
            out = (pcm, rate, lp, -100 * s['semitones']); info.update(kind='similar sound', font=s['font'], sample=s['sample'], distance_db=s['distance_db'])
    if out is None:   # 4) the game's own sample
        CACHE[key] = res = dict(pcm=xg, rate=8363, loop=tuple(row['loop']) if g_loop else None, root=row['root'], root_rel=0, corr=row.get('corr', 0), info=info)
        return res
    pcm, rate, lp, k = out
    # tuning: root such that at the game's root key the replacement sounds where this copy does
    Rr = row['root'] + (k - cv) / 100
    # check against measured pitch: octave slips always, the full residue for stand-ins when both sounds are clearly periodic
    fg = yin_f0(xg.astype(float), 8363); fr = yin_f0(pcm.astype(float), rate)
    if fg and fr:
        c = 1200 * math.log2(fr * 2 ** ((row['root'] - Rr) / 12) / fg); cm = (c + 600) % 1200 - 600
        if info['kind'] == 'similar sound' and harmonicity(xg.astype(float), 8363, fg) >= 0.9 and harmonicity(pcm.astype(float), rate, fr) >= 0.9:
            Rr += c / 100; info['pitch_fix_cents'] = round(c)
        elif abs(cm) <= 50 and abs(c) > 600:
            Rr += round(c / 1200) * 12; info['pitch_fix_cents'] = round(c / 1200) * 1200
    Ri = int(round(Rr)); corr = int(round(100 * (Ri - Rr)))
    Ri = min(127, max(0, Ri))
    q = 2 ** ((row['root'] - Rr) / 12)                  # playback-rate factor of the replacement at the game's root key
    sps = rate * q                                      # replacement samples per second of game time
    y = pcm.astype(float)
    # onset alignment
    shift = onset(pcm) - int(round(i_on_g / 8363 * sps))
    if shift > 0:
        y = y[shift:]
        if lp: lp = (lp[0] - shift, lp[1] - shift) if lp[0] - shift > 0 else None
    elif shift < 0:
        y = np.r_[np.zeros(-shift), y]
        if lp: lp = (lp[0] - shift, lp[1] - shift)
    need = int(round(dur_g * sps))
    if g_loop:
        if not lp:
            f0v = (f0r or 0) * 2 ** (cv / 1200)
            if f0v:
                P = sps / f0v
                a = row['loop'][0] / 8363 * sps; bb = row['loop'][1] / 8363 * sps
                if bb > len(y) - 4 * P:      # the replacement is shorter than the game loop region: loop where it can
                    bb = len(y) - 4 * P - 512; a = max(4 * P, min(a, bb - 8 * P))
                fl = find_loop(y, P, a, bb) if bb - a > 4 * P else None
                if fl: y, lp, _ = fl[0].astype(float), fl[1], fl[2]
    else:
        y = fit_length(y, lp, need); lp = None
        if len(y) > need * 1.5 + 0.2 * sps: y = y[:int(need * 1.5 + 0.2 * sps)]
        F = int(min(len(y) // 4, 0.01 * sps)); y[len(y) - F:] *= np.linspace(1, 0, F)
    # level
    wg = xg[:int(min(len(xg), 0.5 * 8363))].astype(float); wr = y[:int(min(len(y), 0.5 * sps))]
    gain = rms(wg) / max(rms(wr), 1e-9)
    y = y * gain
    pk = np.abs(y).max()
    if pk > 32000: y *= 32000 / pk
    res = dict(pcm=np.round(y).astype(np.int16), rate=int(rate), loop=lp, root=Ri, root_rel=Ri - row['root'], corr=corr, info=info)
    CACHE[key] = res
    return res


# ---------------------------------------------------------------- per game
# notes a drum may move to when its own note is taken in the game kit (same instrument family first)
_FAM = [[35, 36], [38, 40], [37, 39, 31], [42, 44, 46], [49, 57, 55, 52], [51, 59, 53], [41, 43, 45, 47, 48, 50], [60, 61], [62, 63, 64],
        [65, 66], [67, 68], [69, 70, 82], [73, 74], [75, 76, 77], [78, 79], [80, 81], [86, 87], [54, 83, 84], [27, 28, 29, 30, 32, 33, 34]]
ALT = {n: f for f in _FAM for n in f}
def build(game):
    rows = CI[game]['presets']
    mel = {}; kits = collections.defaultdict(dict); table = []; placed = {}
    samples = {}
    for row in rows:
        cid = row['cid']; r = R.get(cid); rep = replacement(row)
        sk = (id(rep['pcm']), rep['corr'])
        if sk not in samples:
            samples[sk] = W.Sample(f"{cid:04d} {(r or {}).get('label', '')}"[:20], rep['pcm'], rep['rate'], rep['root'], rep['corr'], rep['loop'])
        smp = samples[sk]
        gens = {k: v for k, v in row['gens'].items() if k not in (53, 54, 43, 44, 41, 58)}
        gens[54] = 1 if rep['loop'] else 0
        sl = (r or {}).get('gm', {}) or {}
        sl = sl.get('slot')
        name = (r or {}).get('label', row['preset'])
        dk = (cid, row['hash'], row['root'], tuple(sorted(gens.items())), bool(rep['loop']))
        if dk in placed:                    # the same sample with the same settings: one slot
            where = placed[dk]
        elif sl and sl['type'] == 'drum':
            # every drum of the game in one kit (program 0), on its GM note or the nearest equivalent note; overflow to kit 1, 2...
            note = sl['note']; kp = 0
            cands = [note] + [n for n in ALT.get(note, []) if n != note]
            while True:
                free = [n for n in cands if n not in kits[kp]]
                if free: note = free[0]; break
                kp += 1
            g2 = dict(gens); g2[58] = min(127, max(0, rep['root'] + note - row['root']))
            kits[kp][note] = W.Zone(smp, note, note, g2)
            where = dict(bank=128, program=kp, note=note, note_name=DRUM.get(note, sl.get('note_name', '')),
                         gs_kit=f"{sl['kit_program']} {sl['kit']}", gs_note=sl['note'])
        else:
            prog = sl['program'] if sl else 0; bank = sl['gs_bank'] if sl else 0
            while (bank, prog) in mel: bank = bank + 1 if bank < 127 else 0
            g2 = dict(gens); g2[58] = rep['root']
            mel[(bank, prog)] = (W.Instrument(f'{prog:03d} {name}'[:20], [W.Zone(smp, 0, 127, g2)]), name)
            where = dict(bank=bank, program=prog, program_name=gm_name(prog))
        placed[dk] = where
        inf = rep['info']
        table.append(dict(preset=row['preset'], group=cid, label=name, kind=inf['kind'], font=inf.get('font', ''), sample=inf.get('sample', ''),
                          rate=rep['rate'], loop=bool(rep['loop']), **where))
    presets = []
    for (bank, prog), (ins, name) in mel.items():
        presets.append(W.Preset(f'{gm_name(prog)}'[:20] if bank == 0 else f'{gm_name(prog)[:14]} b{bank}', bank, prog, [(ins, 0, 127, {})]))
    for kp, zones in kits.items():
        ins = W.Instrument(f'Game kit {kp}'[:20], [zones[n] for n in sorted(zones)])
        presets.append(W.Preset(f'Game kit {kp}'[:20], 128, kp, [(ins, 0, 127, {})]))
    safe = re.sub(r'[\\/:*?"<>|]', '_', game)
    W.write(os.path.join(OUT, f'{safe} GM-GS Upgraded.sf2'), presets, name=f'{game[:180]} GM/GS upgraded')
    with open(os.path.join(OUT, f'{safe} GM-GS map.csv'), 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=['preset', 'group', 'label', 'kind', 'font', 'sample', 'rate', 'loop', 'bank', 'program', 'program_name', 'note', 'note_name', 'gs_kit', 'gs_note'])
        w.writeheader(); [w.writerow(t) for t in table]
    return table


if __name__ == '__main__':
    games = [g for g in sorted(CI) if not ONLY or any(o.lower() in g.lower() for o in ONLY)]
    allk = collections.Counter()
    for g in games:
        t = build(g); c = collections.Counter(x['kind'] for x in t); allk.update(c)
        print(g[:50].ljust(50), len(t), dict(c), flush=True)
        json.dump(ALIGN, open('bm/align.json', 'w'))
    print('TOTAL', dict(allk))
