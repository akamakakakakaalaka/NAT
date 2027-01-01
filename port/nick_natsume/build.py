#!/usr/bin/env python3
"""build.py <config.json> <out dir> [game or sequence ...]: the three sets, one library per DS game.

config.json (your own files; nothing of them is in this repository):
  ds       folder with the three 2SF sets          pool     pickle made by pool.py (the reference songs as notes, with their images)
  models   pickle made by survey.py                host     GSF set of Harukanaru Toki no Naka de
  titles   pickle made by titles.py (the three streamed title tracks written down as notes)"""
import functools, glob, json, os, pickle, struct, sys, types, warnings, zlib
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); sys.path[:0] = [H, P + '/hachi_mp2k', os.path.dirname(P) + '/analysis/drvstats']
import donor, ds, host, sdat, songs, arr, sound
from extract import load as gsf
warnings.filterwarnings('ignore')
LIB = {'VI': 'volcano_natsume.gsflib', 'TB': 'toybots_natsume.gsflib', 'GD': 'globs_natsume.gsflib'}


@functools.lru_cache(None)
def names(d, g):
    """song number -> title in this repository's tracklists, else the file's own name"""
    T = {}; O = {}
    for f in glob.glob(os.path.dirname(P) + '/tracklists/*.json'):
        if g in os.path.basename(f)[:-5].split(' + '): T.update({t['file']: t.get('title') for t in json.load(open(f))['tracks']})
    for f in glob.glob(glob.escape(d) + '/*.minigsf'):
        b = open(f, 'rb').read(); r, c = struct.unpack_from('<II', b, 4); n = os.path.basename(f); O[zlib.decompress(b[16 + r:16 + r + c])[12]] = '"%s"' % T[n] if T.get(n) else n[3:-8]
    return O


class World:
    def __init__(self, cfg):
        P = pickle.load(open(cfg['pool'], 'rb')); self.D = donor.load(P); self.MS = {(m.game, m.n): m for m in pickle.load(open(cfg['models'], 'rb'))}; self.ds = ds.load(cfg['ds']); self.T = songs.table(); self.N = {g: sound.Nat(D) for g, D in self.D.items()}; self.Q = sound.DS({g: sdat.load(glob.glob(os.path.join(cfg['ds'], d, '*.2sflib'))[0]) for g, d in ds.GAMES.items()})
        f = sorted(glob.glob(glob.escape(cfg['host']) + '/*.minigsf'))[0]; self.host = next(d for k, d in self.D.items() if k.startswith(host.HOST)); self.sel = gsf(f)[1]
        for m in self.MS.values():                                    # the songs' numbers in the games themselves, and their names in the sets (some song lists were found an entry or two late)
            m.num = m.n + (P[m.game]['table'] - self.D[m.game].songs) // 4; m.label = names(P[m.game]['set'], m.game).get(m.num) if m.num != m.n else ('"%s"' % m.title if m.title else None)
        if cfg.get('titles') and os.path.exists(cfg['titles']): self.ds.update({k: types.SimpleNamespace(**v) for k, v in pickle.load(open(cfg['titles'], 'rb')).items()})
    def plan(self, k):
        r = ds.Read(self.ds[k]); sp = songs.layout(r, self.T[k], self.MS, self.D); sp['nat'] = self.N; A = arr.Arr(r, sp); return A


def psf(p, data, tags):
    c = zlib.compress(data, 9); open(p, 'wb').write(b'PSF\x22' + struct.pack('<III', 0, len(c), zlib.crc32(c)) + c + ('[TAG]' + ''.join('%s=%s\n' % kv for kv in tags.items())).encode() if tags else b'PSF\x22' + struct.pack('<III', 0, len(c), zlib.crc32(c)) + c)


def make(W, g, keys, out):
    """one set -> [(file, sequence, Arr, events, loop, end, song number)]"""
    os.makedirs(out, exist_ok=True); Ho = host.Host(W.host); R = []
    for k in keys:
        A = W.plan(k); E, lp, end = A.events(); n = Ho.song(E, lp, end); R.append([None, k, A, E, lp, end, n])
    img = Ho.finish(); psf(os.path.join(out, LIB[g]), struct.pack('<III', host.B, host.B, len(img)) + img, {})
    for x in R:
        t = W.T[x[1]]; ln = (x[5] + (x[5] - x[4] if x[4] is not None else 90)) / host.FPS; nm = '%02d %s.minigsf' % (t['no'], t['title'].replace(':', ' -').replace('/', '-').replace('?', '')); x[0] = os.path.join(out, nm)
        psf(x[0], struct.pack('<III', host.B, W.sel, 1) + bytes([x[6]]), {'_lib': LIB[g], 'title': t['title'], 'game': ds.FULL[g] + ' (Natsume GBA driver)', 'length': '%d:%06.3f' % (ln // 60, ln % 60), 'fade': '8' if x[4] is not None else '0', 'comment': 'modelled on ' + ', '.join(songs.credit(W.MS, m) for m in t['models'])})
    return R, Ho, len(img)


def main():
    W = World(json.load(open(sys.argv[1]))); want = sys.argv[3:]
    for g in ('VI', 'TB', 'GD'):
        K = [k for k in W.T if k.startswith(g) and k in W.ds and (not want or any(k.startswith(w) for w in want))]
        if K: R, Ho, n = make(W, g, K, os.path.join(sys.argv[2], g)); print(g, 'songs', len(R), 'image', n, 'instruments', len(Ho.ins), 'drums', len(Ho.kit), 'noise', len(Ho.nz), 'waves', len(Ho.wav))


if __name__ == '__main__': main()
