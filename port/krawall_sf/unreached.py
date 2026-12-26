"""unreached.py <raw.pkl> <out dir> <folders with Tracks.csv…>: parts of modules that a song never comes to (it jumps back before them), where they use recordings that no song of the game strikes
-> one GSF for each such module, its order list cut down to those parts, and a Tracks.csv, for capture.py. The files hold ROM data: for local use only."""
import os, sys, csv, pickle, collections, hashlib, zlib, struct
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R + '/analysis/drvstats', R + '/tools/trace']
import extract as X, bank as B
from concurrent.futures import ProcessPoolExecutor
OLD = ('Digimon', 'Harry Potter and the Prisoner', 'Lemony', 'Lord of the Rings', 'Robots', 'Urbz')                                         # games with the first pattern format
name = lambda b, s: hashlib.md5(b[s['p']:s['p'] + min(s['n'], 4000)]).hexdigest()


def job(a):
    g, L, out = a; heard = set(); W = []; want = {}; n = 0
    for f, path, m, ps in L:
        b = bytes(X.rom_image(path)); h = b[m:m + B.HEAD]
        for p in ps:
            s = B.sample(b, p - 18)
            if s: heard.add(name(b, s))
        if len(h) == B.HEAD and h[1] and not h[358]: W.append((f, path, m, ps))                                                    # modules made with instruments: their samples are not in the patterns
    for f, path, m, ps in W:
        b = bytes(X.rom_image(path)); h = b[m:m + B.HEAD]; w = np.frombuffer(b[:len(b) // 4 * 4], '<u4'); at = [int(z) for p in ps for z in np.flatnonzero(w == p - 18 + B.BASE)]
        if not at: continue
        z = max(at); ok = lambda q: 0 < int(w[q]) - B.BASE < len(b) - 18 and B.sample(b, int(w[q]) - B.BASE) is not None
        while z > 0 and ok(z - 1): z -= 1                                                                                          # the first entry of the table is sample 1
        O = []
        for i, o in enumerate(h[3:3 + h[1]]):
            if o >= 254: continue
            try: rows = B.pattern(b, B.u32(b, m + B.HEAD + 4 * o) - B.BASE, 0 if g.startswith(OLD) else 2)[0]
            except Exception: continue
            new = set()
            for x in {x[2] for r in rows for x in r if x[1] and x[1] < 120 and x[2]}:
                s = B.sample(b, int(w[z + x - 1]) - B.BASE) if z + x - 1 < len(w) and 0 < int(w[z + x - 1]) - B.BASE < len(b) - 18 else None
                if s and s['n'] > 32 and name(b, s) not in heard: new.add(name(b, s))
            if new and o not in O: O.append(o); [want.setdefault(k, f) for k in new]
        if not O: continue
        c = bytearray(b); O = (O + [254])[:255]; c[m + 1] = len(O); c[m + 2] = 0; c[m + 3:m + 3 + len(O)] = bytes(O); z = zlib.compress(struct.pack('<3I', B.BASE, B.BASE, len(c)) + bytes(c), 1); n += 1
        d = out + '/GSFs/' + g.replace('/', ' '); os.makedirs(d, exist_ok=True); open('%s/unreached %s.gsf' % (d, os.path.splitext(f)[0]), 'wb').write(b'PSF\x22' + struct.pack('<3I', 0, len(z), zlib.crc32(z)) + z)
    return g, len(heard), len(want), n


def main(raw, out, *dirs):
    F = {(r['Game'], os.path.basename(r['File'])): d + '/' + r['File'] for d in dirs for r in csv.DictReader(open(d + '/Tracks.csv', encoding='utf-8-sig'))}; J = collections.defaultdict(list); os.makedirs(out, exist_ok=True)
    for g, f, r in pickle.load(open(raw, 'rb')): J[g].append((f, F[g, f], r['module'], {z[14] for z in r['notes']}))
    with ProcessPoolExecutor(3) as ex:
        for g, h, w, n in ex.map(job, [(g, v, out) for g, v in J.items()]):
            if w: print('%-60s heard %d, not heard %d, in %d modules' % (g, h, w, n), flush=True)
    with open(out + '/Tracks.csv', 'w', newline='') as o:
        c = csv.writer(o); c.writerow(['Game', 'Title', 'File', 'Source type', 'Length'])
        for d, _, fs in sorted(os.walk(out + '/GSFs')):
            for f in sorted(fs): c.writerow([os.path.basename(d), f[:-4], os.path.relpath(d + '/' + f, out), 'Unreached part', '2:30'])


if __name__ == '__main__': main(*sys.argv[1:])
