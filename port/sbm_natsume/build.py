#!/usr/bin/env python3
"""Build the set: build.py <config.json> <out dir> [song index ...]

config.json (paths of your own rips and of the notes read from them; nothing of that is in this repo):
  host      Hachiemon GSF set directory
  donors    {game name as in natw: GSF set directory, ...}
  natw      pickle made by port/natq_sf (sample hashes -> addresses, roots)
  source    directory with source.py's `load(i)` for The SpongeBob SquarePants Movie's songs
"""
import glob, json, os, pickle, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'hachi_mp2k')]
import importlib.util
_s = importlib.util.spec_from_file_location('hachi_build', os.path.join(HERE, '..', 'hachi_mp2k', 'build.py')); hb = importlib.util.module_from_spec(_s); _s.loader.exec_module(hb)
import bank, natsong


def lib_image(d): return bytes(hb.flatten_lib(sorted(glob.glob(glob.escape(d) + '/*.gsflib'))[0]))


class Bank:
    def __init__(self, cfg):
        self.cfg = cfg; self.pcm = pickle.load(open(cfg['natw'], 'rb'))['pcm']; self.img = {}; self.host = natsong.Host(lib_image(cfg['host'])); self.idx = {}
        for k, (d, off) in bank.KEYS.items():
            h, pk, native = bank.DRUM[d]; im, a = self.where(h); self.host.add_drum(k, im, a, pk / max(1, abs(self.pcm[h]['pcm'].astype(int)).max()), root=k - off)
        for k, s in bank.NOISE.items(): self.host.add_noise(k, s)
    def where(self, h):
        for g, a in self.pcm[h]['at'].items():
            d = next((v for k, v in self.cfg['donors'].items() if g.startswith(k) or k.startswith(g)), None)
            if d:
                if d not in self.img: self.img[d] = lib_image(d)
                return self.img[d], int(a, 16)
        raise KeyError(h)
    def loud(self, h):
        import numpy as np
        p = self.pcm[h]; a = p['pcm'].astype(float); k = min(len(a), int(.1 * p['rate'])); c = np.concatenate([[0], np.cumsum(a ** 2)]); return float(np.sqrt((c[k:] - c[:-k]) / k).max())
    def ins(self, name):
        if name not in self.idx:
            h, tgt = bank.PCM[name]; im, a = self.where(h); g = tgt * bank.LEAD / self.loud(h); g = min(g, 126 / max(1, abs(self.pcm[h]['pcm'].astype(int)).max())) if g > 1 else g
            self.idx[name] = self.host.add_instrument(im, a, g, root=int(round(self.pcm[h]['root'])))
        return self.idx[name]
    def song(self, tracks, loop, end):
        o = {}
        for s, v in tracks.items(): o[s] = [(a, b, p, dict(pt, ins=self.ins(pt['ins'])) if s == 8 else pt, l, g) for a, b, p, pt, l, g in v]
        return self.host.add_song(o, loop, end)


def title(name):
    """'05 long_the_desert' -> 'The Desert'"""
    t = re.sub(r'^\d+ ', '', name); j = t.startswith('jingle_'); t = re.sub(r'^(long|short|jingle|j)_', '', t).replace('_', ' '); t = re.sub(r'\s*0*(\d+)$', r' \1', t).title() if not t.endswith(' 01') else t[:-3].title()
    return (t.replace('Mindys', "Mindy's").replace('Stageboss', 'Stage Boss').replace('Spongebob', 'SpongeBob').replace('Boss Boss Music', 'Boss').replace('Nojob', 'No Job').replace('Recieve', 'Receive').replace('Gameover', 'Game Over').replace('Hasselhof ', 'Hasselhoff ') + (' (jingle)' if j else '')).strip()


def write_set(B, songs, out, game):
    """songs: [(file name, title, song number, loop, end)]"""
    os.makedirs(out, exist_ok=True); img = B.host.finish(); lib = 'sbm_natsume.gsflib'
    hb.write_psf(os.path.join(out, lib), struct.pack('<III', natsong.B, natsong.B, len(img)) + img, {})
    for fn, title, n, loop, end in songs:
        ln = (end + (end - loop if loop is not None else 90)) / natsong.FPS
        tags = {'_lib': lib, 'title': title, 'game': game, 'artist': 'Martin Schioler', 'length': '%d:%06.3f' % (ln // 60, ln % 60), 'fade': '8' if loop is not None else '0', 'gsfby': 'Natsume driver arrangement'}
        hb.write_psf(os.path.join(out, fn + '.minigsf'), struct.pack('<III', natsong.B, hb.SONG_LIT, 4) + struct.pack('<I', n), tags)
    return len(img)


def main():
    cfg = json.load(open(sys.argv[1])); out = sys.argv[2]; sys.path.append(cfg['source']); import source, songs
    want = [int(x) for x in sys.argv[3:]] or sorted(songs.PLANS); B = Bank(cfg); L = []
    for i in want:
        src = source.load(i); s = songs.PLANS[i](src); t, lp, end = s.tracks(); L.append((src['name'], title(src['name']), B.song(t, lp, end), lp, end))
    print('image', write_set(B, L, out, 'The SpongeBob SquarePants Movie (Natsume driver)'), 'instruments', len(B.idx), 'songs', len(L))


if __name__ == '__main__': main()
