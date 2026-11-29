"""Arrange the Lost Spatula songs for GAX and write a GSF set that plays them on Battle for Bikini
Bottom's own GAX 3 engine and instruments.

usage: build.py <work dir (from prepare.py)> <BfBB GSF set dir (JoshW)> <out dir> [song numbers...]

The set: lost_spatula_gax.gsflib (our song data only, at 0x08800000) chained to the game's
AGB-BSQE-USA.gsflib, and one minigsf per song that writes its song header address where JoshW's
minigsfs write theirs (0x08024B48)."""
import sys, os, json, pickle, struct, math, collections, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, BFBB_LIB
import gaxwrite as W, ghx2gax as A, gax3, mixcal


def game_levels(lib):
    """instrument -> the set-volume (0xC) the game's own songs play it at, for instruments that carry
    one on most notes; the rest play at full level."""
    rom = gax3.load_lib(lib); vols = collections.defaultdict(list); n = collections.Counter()
    for a in gax3.scan_headers(rom):
        try: h = gax3.song(rom, a)
        except Exception: continue
        for pats in h['chans']:
            for pt in pats:
                for r in pt['rows'] or []:
                    if r[1] != 'note' or not r[3] or r[2] == 1: continue
                    n[r[3]] += 1
                    if r[4] == 12: vols[r[3]].append(r[5])
    return {i: int(statistics.median(v)) for i, v in vols.items() if len(v) >= n[i] / 2}


def game_ranges(lib):
    """instrument -> (lowest, median, highest) note the game plays it at: the register its composer
    used it in (the tuning analysis can be octaves off for bell-like samples; this is not)."""
    rom = gax3.load_lib(lib); notes = collections.defaultdict(list)
    for a in gax3.scan_headers(rom):
        try: h = gax3.song(rom, a)
        except Exception: continue
        for pats in h['chans']:
            for pt in pats:
                for r in pt['rows'] or []:
                    if r[1] == 'note' and r[3] and r[2] > 1: notes[r[3]].append(r[2] + pt['transpose'])
    q = lambda v, f: sorted(v)[min(len(v) - 1, int(f * len(v)))]
    return {i: (min(v), q(v, 0.5), max(v)) for i, v in notes.items()}


def build(work, bfbb_dir, outdir, only=None, header_volume=0x1C0, calibrate=True, target_db=-15.0):
    TT = pickle.load(open(f'{work}/transcripts.pkl', 'rb')); loops = json.load(open(f'{work}/loops.json'))
    tpl = json.load(open(f'{DATA}/templates.json')); tune = json.load(open(f'{DATA}/tune.json'))['BfBB']
    meta = json.load(open(f'{DATA}/meta.json'))['BfBB']; songs = json.load(open(f'{DATA}/songs.json'))
    src = os.path.join(os.path.abspath(bfbb_dir), BFBB_LIB)
    os.makedirs(outdir, exist_ok=True)
    if not os.path.exists(f'{outdir}/{BFBB_LIB}'): os.symlink(src, f'{outdir}/{BFBB_LIB}')
    ivol = game_levels(src); irange = game_ranges(src)
    base = 0x08800000; blobs = b''; entries = []; infos = {}
    for s in songs:
        if only and s['gbs'] not in only: continue
        cfg = dict(tpl[str(s['gbs'])]); cfg['kit'] = tpl['_kit']
        T, lp0 = TT[s['gbs']], loops[str(s['gbs'])]
        S, lp, info = A.arrange(T, lp0, cfg, tune, 'BfBB', ivol, irange)
        if calibrate:     # mix like the model song: its drums / bass / tonal balance, measured on the engine
            target = mixcal.model_levels(cfg['model'], src, cfg)
            ours = mixcal.song_levels(S, lp, src)
            cfg['role_gain'] = mixcal.gains(target, ours)
            S, lp, info = A.arrange(T, lp0, cfg, tune, 'BfBB', ivol, irange)
            info['mix'] = dict(model=target, before=ours, gain_db={r: round(20 * math.log10(g), 1) for r, g in cfg['role_gain'].items()})
        vol = header_volume
        if target_db is not None:     # song volume (a per-song header field in the games too) for an overall level like BfBB's
            lv = mixcal.song_levels(S, lp, src, groups={'all': list(range(S.nch))})['all']
            vol = int(min(0x300, max(0x100, header_volume * 10 ** ((target_db - lv) / 20))))
            info['header_volume'] = vol
        blob, hdr = S.build(base + len(blobs), meta['iset'], meta['sset'], rate=15769, volume=vol, loop_pattern=lp)
        blobs += blob; entries.append((s, hdr)); infos[s['gbs']] = info
        print('%2d %-11s rows %3d, loop at pattern %d, volume %d, mix gains %s' % (s['gbs'], s['name'], info['rows'], lp, vol, info.get('mix', {}).get('gain_db')))
    W.psf(f'{outdir}/lost_spatula_gax.gsflib', base, blobs, {'_lib': BFBB_LIB})
    for s, hdr in entries:
        lp = loops[str(s['gbs'])]
        intro = lp['start_frame'] / 59.7275; loop = (lp['end_frame'] - lp['start_frame']) / 59.7275
        L = intro + 2 * loop
        tags = {'_lib': 'lost_spatula_gax.gsflib', 'title': s['name'], 'artist': 'Manfred Linzner (arranged for GAX)',
                'game': 'SpongeBob SquarePants: Legend of the Lost Spatula (GAX arrangement)', 'track': str(s['gbs']),
                'length': f'{int(L // 60)}:{L % 60:06.3f}', 'fade': '10',
                'comment': 'GHX song arranged in the style of the SpongeBob GBA games, played by the GAX engine of Battle for Bikini Bottom with its own instruments'}
        W.psf(f'{outdir}/{s["gbs"]:02d} {s["name"]}.minigsf', W.HOSTS['BfBB']['param'], struct.pack('<I', hdr), tags)
    json.dump(infos, open(f'{outdir}/info.json', 'w'), indent=1, default=str)
    return infos


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4:]] or None)
