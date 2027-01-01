#!/usr/bin/env python3
"""build.py <config.json> <out dir> [game or sequence ...]: the three sets, one library per DS game.

config.json (your own files; nothing of them is in this repository):
  ds       folder with the three 2SF sets          pool     pickle made by pool.py (the reference songs as notes, with their images)
  models   pickle made by survey.py                host     GSF set of Harukanaru Toki no Naka de
  titles   pickle made by titles.py (the three streamed title tracks written down as notes)
  sounds   (may be left out) where sounds.py keeps what it has counted"""
import collections, glob, json, multiprocessing, os, pickle, struct, sys, types, warnings, zlib
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); sys.path[:0] = [H, P + '/hachi_mp2k', os.path.dirname(P) + '/analysis/drvstats']
import donor, ds, host, own, sdat, songs, sound, sounds
from extract import load as gsf
warnings.filterwarnings('ignore')
FULL = {'Buffy the Vampire Slayer - Wrath of the Darkhul King': 'Buffy the Vampire Slayer: Wrath of the Darkhul King', 'Monsters Inc.': 'Monsters, Inc.', 'Power Rangers - Dino Thunder': 'Power Rangers: Dino Thunder', 'Power Rangers Ninja Storm': 'Power Rangers: Ninja Storm', 'Power Rangers SPD': 'Power Rangers S.P.D.', 'WWF Road to Wrestlemania': 'WWF Road to WrestleMania', 'WWE - Road to WrestleMania X8': 'WWE Road to WrestleMania X8', 'WWE - Survivor Series': 'WWE Survivor Series', 'Kidou Senshi Gundam Seed Destiny': 'Kidou Senshi Gundam SEED Destiny', 'Mobile Suit Gundam Seed Battle Assault': 'Mobile Suit Gundam SEED: Battle Assault'}
LIB = {'VI': 'volcano_natsume.gsflib', 'TB': 'toybots_natsume.gsflib', 'GD': 'globs_natsume.gsflib'}


def every(W, f, keys=None, n=4):
    """{track: f(track)}, worked out on several processors"""
    global _F
    K = list(keys or (k for k in W.T if k in W.ds)); _F = f
    with multiprocessing.get_context('fork').Pool(n) as p: return dict(zip(K, p.map(_call, K, chunksize=1)))
def _call(k): return _F(k)


class World:
    def __init__(self, cfg):
        P = pickle.load(open(cfg['pool'], 'rb')); self.cfg = cfg; self.D = donor.load(P); self.MS = {(m.game, m.n): m for m in pickle.load(open(cfg['models'], 'rb'))}; self.ds = ds.load(cfg['ds']); self.T = songs.table(); self.N = {g: sound.Nat(D) for g, D in self.D.items()}; self.Q = sound.DS({g: sdat.load(glob.glob(os.path.join(cfg['ds'], d, '*.2sflib'))[0]) for g, d in ds.GAMES.items()})
        f = sorted(glob.glob(glob.escape(cfg['host']) + '/*.minigsf'))[0]; self.host = next(d for k, d in self.D.items() if k.startswith(host.HOST)); self.sel = gsf(f)[1]
        if cfg.get('titles') and os.path.exists(cfg['titles']): self.ds.update({k: types.SimpleNamespace(**v) for k, v in pickle.load(open(cfg['titles'], 'rb')).items()})
        self.S = sounds.load(self, cfg.get('sounds')); self.H = sounds.habits(self.S); self.home = {}
    def plan(self, k, home=None, crowd=None):
        """the arrangement of one track; home: the game whose sounds it gets (else the one chosen by share(), else the best)"""
        t = self.T[k]; r = ds.Read(self.ds[k]); return own.Own(r, self, self.S, self.H, t['q'] or songs.frames(self.ds[k].bpm), home or self.home.get(k), crowd, t['tune'])
    def share(self, price=.0016):
        """the sound set of every track: the best one, with a small price for every track that has it already"""
        A = every(self, lambda k: self.plan(k).all); n = collections.Counter()
        for k in sorted(A, key=lambda k: A[k][0][0] - next((x[0] for x in A[k] if x[1] != A[k][0][1]), 0), reverse=True): self.home[k] = max(A[k], key=lambda x: x[0] - price * n[x[1]])[1]; n[self.home[k]] += 1
        return n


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
        psf(x[0], struct.pack('<III', host.B, W.sel, 1) + bytes([x[6]]), {'_lib': LIB[g], 'title': t['title'], 'game': ds.FULL[g] + ' (Natsume GBA driver)', 'length': '%d:%06.3f' % (ln // 60, ln % 60), 'fade': '8' if x[4] is not None else '0', 'comment': 'own arrangement with sounds of ' + FULL.get(x[2].home, x[2].home)})
    return R, Ho, len(img)


def main():
    W = World(json.load(open(sys.argv[1]))); want = sys.argv[3:]; print('sound sets', W.share().most_common())
    for g in ('VI', 'TB', 'GD'):
        K = [k for k in W.T if k.startswith(g) and k in W.ds and (not want or any(k.startswith(w) for w in want))]
        if K: R, Ho, n = make(W, g, K, os.path.join(sys.argv[2], g)); print(g, 'songs', len(R), 'image', n, 'instruments', len(Ho.ins), 'drums', len(Ho.kit), 'noise', len(Ho.nz), 'waves', len(Ho.wav))


if __name__ == '__main__': main()
