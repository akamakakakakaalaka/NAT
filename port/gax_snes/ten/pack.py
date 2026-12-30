"""MP3 files -> one zip per game with the game's folder inside (prototypes and other regions in sub-folders), more than one zip if it gets too big: pack.py <out dir> <zip dir> [list.json: rows that start with a game, only those]"""
import os, sys, glob, json, zipfile, re, collections
from multiprocessing import Pool
OUT, Z = sys.argv[1:3]; LIM = 92e6; SUB = r'^(.*) \((Prototypes|Japanese additions)\)$'


def one(a):
    g, F = a; parts = [[]]; n = 0; o = []
    for f, name in F:
        k = os.path.getsize(f) + 400
        if n + k > LIM: parts.append([]); n = 0
        parts[-1].append((f, name)); n += k
    for i, q in enumerate(parts):
        z = '%s/%s%s.zip' % (Z, g, ' (part %d of %d)' % (i + 1, len(parts)) if len(parts) > 1 else '')
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_STORED) as h:
            for f, name in q: h.write(f, name)
        assert zipfile.ZipFile(z).testzip() is None; o.append(os.path.getsize(z))
    return g, len(F), o


if __name__ == '__main__':
    os.makedirs(Z, exist_ok=True); G = collections.defaultdict(list); miss = []
    for p in sorted(glob.glob(OUT + '/*.json')):
        g = os.path.basename(p)[:-5]
        if g == 'check': continue
        F = sorted(glob.glob(glob.escape(OUT + '/' + g) + '/*.mp3')); want = {r['name'] for r in json.load(open(p)) if 'len' in r}; have = {os.path.basename(f)[:-4] for f in F}
        if want ^ have: miss.append((g, sorted(want ^ have)[:4]))
        m = re.match(SUB, g); top, d = (m[1], m[1] + '/' + m[2]) if m else (g, g); G[top] += [(f, d + '/' + os.path.basename(f)) for f in F]
    if len(sys.argv) > 3: only = {r[0] for r in json.load(open(sys.argv[3]))}; G = {g: F for g, F in G.items() if g in only}
    with Pool(3) as p: R = p.map(one, sorted(G.items()), chunksize=1)
    S = [x for r in R for x in r[2]]; print(len(R), 'games,', sum(r[1] for r in R), 'tracks,', len(S), 'zips, %.0f MB, biggest %.1f MB' % (sum(S) / 1e6, max(S) / 1e6), 'differences:', miss)
