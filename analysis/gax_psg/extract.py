"""Read every GAX game's songs + instruments (GAX 3 via gax3, GAX 1.99/2.x via gax1) -> per-game pickle."""
import os; ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys, os, re, json, pickle, glob, struct, zlib, traceback
sys.path.insert(0, ROOT + '/port/ghx_gax'); sys.path.insert(0, ROOT + '/port/iridion_ghx'); sys.path.insert(0, ROOT + '/port/gax_restyle')
import gax3, gax1, palette
from concurrent.futures import ProcessPoolExecutor
ROM = 0x08000000
OUT = 'games'; os.makedirs(OUT, exist_ok=True)

def title(d):
    t = re.sub(r'\s*[\(\[].*$', '', d).strip()
    return t

def minis_words(lib):
    out = []
    for f in sorted(glob.glob(glob.escape(os.path.dirname(lib)) + '/*.minigsf')):
        b = open(f, 'rb').read(); rl, pl = struct.unpack('<II', b[4:12]); x = zlib.decompress(b[16 + rl:16 + rl + pl])
        off, n = struct.unpack('<II', x[4:12]); data = x[12:12 + n]
        ws = [struct.unpack_from('<I', data, k)[0] for k in range(0, min(len(data), 16) - 3, 4)]
        out.append((os.path.basename(f)[:-8], off, ws))
    return out

def v3_song(rom, p):
    s = gax3.song(rom, p); s['ver'] = 3
    s['inst'] = {}
    for u in s['used_instruments']:
        try: x = gax3.instrument(rom, s['instruments'], u)
        except Exception: x = None
        if not x: continue
        blobs = []
        for k in x['sidx'][:max(1, len(x['samples']))]:
            try: blobs.append(gax3.sample_data(rom, s['samples'], k))
            except Exception: blobs.append(None)
        x['blobs'] = blobs; s['inst'][u] = x
    return s

def song12(rom, p):
    # gax1.song, with the 2.1x+ song info layout (a volume word at +8 before the pointers) recognised
    n = rom.u32(p); items = [rom.u32(p + 4 + 4 * i) for i in range(n)]
    top = gax1.handler(rom, items[0]); i = gax1.handler(rom, items[1])['data']
    k = 12 if not rom.ok(rom.u32(i + 8)) else 8
    info = dict(rows=rom.u16(i + 2), patterns=rom.u16(i + 4), loop=rom.u16(i + 6), seq=rom.u32(i + k),
                instruments=rom.u32(i + k + 4), samples=rom.u32(i + k + 8))
    assert 1 <= info['rows'] <= 256 and 1 <= info['patterns'] <= 256 and rom.ok(info['seq'])
    chans = []
    for c in range(top['nchild']):
        ch = gax1.handler(rom, rom.u32(top['children'] + 4 * c))
        pats = []
        for kk in range(info['patterns']):
            q = ch['data'] + 4 * kk
            rows, end = gax3.pattern(rom.b, info['seq'], rom.u16(q), info['rows'])
            pats.append(dict(transpose=rom.s8(q + 2), rows=rows))
        chans.append(pats)
    info['chans'] = chans
    used = sorted({r[3] for c in chans for pt in c if pt['rows'] for r in pt['rows'] if r[1] == 'note' and r[3]})
    info['used_instruments'] = used
    info['inst'] = {}
    for u in used:
        try: info['inst'][u] = gax1.instrument(rom, info['instruments'], u)
        except Exception: info['inst'][u] = None
    return info


def scan12(R):
    """GAX 1.99/2.x music entries: u32 count, then handler pointers; item 0 has the channel handlers."""
    b = R.b; out = []
    for o in range(0, len(b) - 64, 4):
        n = struct.unpack_from('<I', b, o)[0]
        if not 3 <= n <= 16: continue
        ws = struct.unpack_from('<%dI' % n, b, o + 4)
        if not all(R.ok(w) and w % 4 == 0 for w in ws): continue
        try:
            top = gax1.handler(R, ws[0])
            if not (1 <= top['nchild'] <= 32 and R.ok(top['children'])): continue
            s = song12(R, ROM + o)
            if sum(1 for c in s['chans'] for pt in c if pt['rows']) and s['used_instruments']: out.append(ROM + o)
        except Exception: continue
    return out


def v12_song(R, p):
    s = song12(R, p); s['ver'] = 2
    for u, x in s['inst'].items():
        if not x: continue
        blobs = []
        try: b = gax3.sample_data(R.b, s['samples'], x['sidx'][0])     # sample table: (pointer, length) pairs
        except Exception: b = None
        if not b:
            sm = x['samples'][0]; a = sm['start']
            n = sm['loop_end'] if 0 < sm['loop_end'] < 0x100000 else 0
            b = R.b[a - ROM:a - ROM + n] if (R.ok(a) and n) else None
        x['blobs'] = [b]
    return s

def job(item):
    game, lib = item
    try:
        rom = gax3.load_lib(lib); R = gax1.Rom(lib)
        songs = []; seen = set()
        cands = []
        for name, off, ws in minis_words(lib):
            for w in ws:
                if ROM <= w < ROM + len(rom): cands.append((name, w)); break
        if not cands: cands = [('scan_%x' % p, p) for p in gax3.scan_headers(rom)]
        if not cands: cands = [('scan2_%x' % p, p) for p in scan12(R)]
        for name, p in cands:
            if p in seen: continue
            seen.add(p); s = None
            if palette.is_v3(rom, p):
                try: s = v3_song(rom, p)
                except Exception: s = None
            if s is None:
                try: s = v12_song(R, p)
                except Exception: s = None
            if s is None or not s.get('chans'): continue
            try: rows, events, loop_row = gax1.timeline(s, max_passes=1)
            except Exception: continue
            if not rows: continue
            songs.append(dict(name=name, ver=s['ver'], nch=len(s['chans']), frames=rows[-1][2] + rows[-1][3], events=events,
                              rate=s.get('rate'), inst={u: dict(blobs=x.get('blobs'), envelope=x.get('envelope'), rows=x.get('rows'),
                                                               samples=x.get('samples'), vib=x.get('vib')) for u, x in s['inst'].items() if x},
                              iset=s.get('instruments')))
        pickle.dump(dict(game=game, lib=lib, songs=songs), open(os.path.join(OUT, re.sub(r'[^\w]+', '_', game) + '.pkl'), 'wb'))
        return game, len(cands), len(songs), sorted({s['ver'] for s in songs})
    except Exception as e:
        return game, -1, 0, repr(e)[:80]

if __name__ == '__main__':
    idx = json.load(open('index.json'))
    pri = {'gaxrom/sets': 0, 'gaxrom/fix': 1, 'gax/sets2': 2, 'gaxsim/jw': 3}
    best = {}
    for o in idx:
        src = '/'.join(os.path.relpath(o['lib'], os.environ.get('GAX_SP', 'work')).split('/')[:2])
        g = title(o['dir']) if src != 'gaxrom/sets' and src != 'gaxrom/fix' else title(o['dir'])
        k = g.lower()
        if k not in best or (pri[src], -o['minis']) < (pri[best[k][0]], -best[k][2]['minis']): best[k] = (src, g, o)
    items = [(v[1], v[2]['lib']) for v in best.values()]
    print(len(items), 'games')
    with ProcessPoolExecutor(3) as ex:
        res = list(ex.map(job, items))
    json.dump(res, open('extract.json', 'w'), indent=0)
    ok = [r for r in res if r[2] > 0]
    print('parsed', len(ok), 'songs', sum(r[2] for r in ok))
    for r in res:
        if r[2] == 0: print('FAIL', r)
