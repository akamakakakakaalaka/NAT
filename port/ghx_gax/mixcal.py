"""Mix calibration: measure the role balance (drums / bass / melody / accompaniment) of a BfBB model
song by rendering its channels solo on the game's engine, and the same for an arrangement, and give
per-role gains that bring the arrangement to the model's balance (attenuation only)."""
import os, sys, glob, json, copy, struct, zlib, subprocess, tempfile, wave, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gax3, gaxwrite as W
from common import DATA, GSF2WAV
MODEL_TRACK = {'opening': '01', 'park': '03', 'sandy': '04', 'goo': '06', 'shady': '07', 'dutchman': '08',
               'mermalair': '09', 'chum': '10', 'bosslevels': '11', 'sbblock': '12', 'downtown': '13', 'night2': '14'}
OURS = {'drums': [0], 'bass': [1], 'tonal': [2, 3, 4, 5]}


def _render(lib_src, songs, seconds=30):
    """songs: {name: (Song, loop_pattern)} -> {name: rms dB}"""
    tmp = tempfile.mkdtemp(prefix='ghxgax_')
    os.symlink(os.path.realpath(lib_src), f'{tmp}/{os.path.basename(lib_src)}')
    meta = json.load(open(f'{DATA}/meta.json'))['BfBB']; base = 0x08800000; blobs = b''; hdrs = {}
    for name, (S, lp) in songs.items():
        blob, hdr = S.build(base + len(blobs), meta['iset'], meta['sset'], rate=15769, volume=0x1C0, loop_pattern=lp)
        blobs += blob; hdrs[name] = hdr
    W.psf(f'{tmp}/m.gsflib', base, blobs, {'_lib': os.path.basename(lib_src)})
    ps = []
    for name, hdr in hdrs.items():
        W.psf(f'{tmp}/{name}.minigsf', W.HOSTS['BfBB']['param'], struct.pack('<I', hdr), {'_lib': 'm.gsflib'})
        ps.append(subprocess.Popen([GSF2WAV, f'{tmp}/{name}.minigsf', f'{tmp}/{name}.wav', '22050', str(seconds), '0.1'],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    [p.wait() for p in ps]
    out = {}
    for name in hdrs:
        a = np.frombuffer(wave.open(f'{tmp}/{name}.wav').readframes(10 ** 8), np.int16).astype(float) / 32768
        out[name] = 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9)
    subprocess.run(['rm', '-rf', tmp])
    return out


def _keep(S, chans):
    T = copy.deepcopy(S)
    for ch in range(T.nch):
        if ch in chans: continue
        for r, (n, i, fx, p) in list(T.cells[ch].items()):
            if fx: T.cells[ch][r] = (None, 0, fx, p)
            else: del T.cells[ch][r]
    return T


def _db_sum(xs):
    xs = [x for x in xs if x > -150]
    return 10 * np.log10(sum(10 ** (x / 10) for x in xs)) if xs else -200.0


def model_levels(model, lib, tpl_cfg, cache=f'{DATA}/model_mix.json'):
    """role levels of the model song: drums (fixed-pitch hits), bass (low register), tonal (the rest:
    melody, doublings, chords), each from a solo render of those channels on the game's engine."""
    c = json.load(open(cache)) if os.path.exists(cache) else {}
    key = model
    if key in c: return c[key]
    d = os.path.dirname(os.path.realpath(lib)) + '/'
    f = glob.glob(glob.escape(d) + f'{MODEL_TRACK[model]} *.minigsf')[0]
    rom = gax3.load_lib(lib)
    b = open(f, 'rb').read(); rl, pl = struct.unpack('<II', b[4:12]); x = zlib.decompress(b[16 + rl:16 + rl + pl])
    h = gax3.song(rom, struct.unpack('<I', x[12:16])[0]); R = h['rows']
    S = W.Song(h['channels'], R); ins = collections.defaultdict(collections.Counter)
    for ch, pats in enumerate(h['chans']):
        for p, pt in enumerate(pats):
            for r in pt['rows'] or []:
                row = p * R + r[0]
                if r[1] == 'fx': S.cells[ch][row] = (None, 0, r[4], r[5]); continue
                note = r[2] + pt['transpose'] if r[2] > 1 else r[2]
                S.cells[ch][row] = (note, r[3], r[4], r[5])
                if r[2] > 1: ins[ch][(r[3], note)] += 1
    S.length = h['patterns'] * R
    tune = json.load(open(f'{DATA}/tune.json'))['BfBB']
    roles = collections.defaultdict(list)
    for ch, cnt in ins.items():
        top = cnt.most_common(1)[0][0][0]
        notes = [n for (i, n), k in cnt.items() for _ in range(k)]
        perc = len({n for (i, n) in cnt}) <= 4 and max(notes) - min(notes) <= 7
        off = tune.get(str(top), {}).get('offset') or 10.25
        off = 10 + 12 * round((off - 10.25) / 12)
        if perc: role = 'drums'
        elif np.median(notes) + off < 55: role = 'bass'
        else: role = 'tonal'
        roles[role].append(ch)
    lv = _render(lib, {f'r_{r}': (_keep(S, chs), h['loop']) for r, chs in roles.items()})
    res = {r: round(lv[f'r_{r}'], 1) for r in roles}
    c[key] = res; json.dump(c, open(cache, 'w'), indent=1)
    return res


def song_levels(S, lp, lib, groups=None):
    groups = groups or OURS
    lv = _render(lib, {f'r_{r}': (_keep(S, chs), lp) for r, chs in groups.items()})
    return {r: round(v, 1) for r, v in ((r, lv[f'r_{r}']) for r in groups) if v > -150}


def gains(model_lv, ours_lv, max_cut=6.0):
    """per-role linear gains (<= 1): bass against the tonal parts as in the model; drums only turned
    down when they stand out more than the model's (a sparse GHX drum part is not a reason to cut the
    rest of the mix)."""
    g = {}
    core = [r for r in ('bass', 'tonal') if r in model_lv and r in ours_lv]
    if len(core) == 2:
        diff = {r: model_lv[r] - ours_lv[r] for r in core}; ref = max(diff.values())
        g = {r: float(10 ** (max(-max_cut, diff[r] - ref) / 20)) for r in core}
    if all(r in model_lv and r in ours_lv for r in ('drums', 'bass')):
        bass_after = ours_lv['bass'] + 20 * np.log10(g.get('bass', 1.0))
        want = model_lv['drums'] - model_lv['bass'] + bass_after
        g['drums'] = float(10 ** (max(-max_cut, min(0.0, want - ours_lv['drums'])) / 20))
    return g
