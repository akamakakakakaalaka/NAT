"""capture.py <folder of GSF sets> <out folder>: the notes of every song as the running driver plays them, one file a game.
Each minigsf is run for its length (at most 3 minutes) through cap (built from cap.c, beside this file); the voice records of every frame are joined into notes:
  sample voices: a new note when the voice was silent the frame before, when its age counter starts again or its macro changes
  sound channels: when the voice was silent, its macro changes, or it is struck again (velocity or volume from zero)
Out: gzip pickle of dict(game, dir, songs=[(file, cap's first line, notes)]); a note holds its voice, first frame, frame count, macro, key, velocity, MIDI channel, the driver's note timer and the course of sample, loop, rate step and volume (sound channels: of the registers)."""
import sys, os, glob, gzip, pickle, subprocess, collections, struct
from concurrent.futures import ProcessPoolExecutor
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); FPS = 59.7275
DT = np.dtype([('f', '<u4'), ('v', 'u1'), ('kind', 'u1'), ('macro', '<u2'), ('hdr', '<u4'), ('loop', '<u4'), ('llen', '<u4'), ('pos', '<u4'), ('step', '<u2'), ('env', '<u2'), ('age', '<u2'), ('pitch', '<u2'), ('vol', 'u1'), ('vbase', 'u1'), ('key', 'u1'), ('vel', 'u1'), ('chan', 'u1'), ('chvol', 'u1'), ('rate', '<u2'), ('wave', 'V16'), ('timer', '<u4')])


def length(path):
    """seconds, from the length tag of a minigsf"""
    b = open(path, 'rb').read(); r, c = struct.unpack_from('<II', b, 4); t = b[16 + r + c:]
    for l in t[5:].decode('utf-8', 'replace').split('\n') if t[:5] == b'[TAG]' else ():
        if l.startswith('length='):
            s = 0.
            for p in l[7:].strip().replace(',', '.').split(':'): s = s * 60 + float(p)
            return s
    return 180.


def notes_of(r):
    out = []
    for v in np.unique(r['v']):
        x = r[r['v'] == v]; f = x['f'].astype(np.int64); age = x['age'].astype(np.int64); new = np.ones(len(x), bool)
        if x['kind'][0] == 0: new[1:] = (np.diff(f) > 1) | (age[1:] > age[:-1]) | (x['macro'][1:] != x['macro'][:-1])                           # the age counts down from 0xbfff
        else: new[1:] = (np.diff(f) > 1) | (x['macro'][1:] != x['macro'][:-1]) | (x['vel'][1:] > 0) & (x['vel'][:-1] == 0) | (x['vol'][1:] > 0) & (x['vol'][:-1] == 0)
        st = np.flatnonzero(new)
        for a, b in zip(st, np.append(st[1:], len(x))):
            y = x[a:b]; vv = y[y['vel'] > 0][:1]; had = len(vv) > 0
            d = dict(v=int(v), kind=int(y['kind'][0]), f0=int(y['f'][0]), n=len(y), macro=int(y['macro'][0]), key=int(vv['key'][0]) if had else int(y['pitch'][0] >> 8), vel=int(vv['vel'][0]) if had else 0,
                     chan=int(vv['chan'][0]) if had else 255, chvol=int(vv['chvol'][0]) if had else 0, timer=int(vv['timer'][0]) if had else -1, rate=int(y['rate'][0]))
            if d['kind'] == 0: d.update({k: np.array(y[k]) for k in ('hdr', 'loop', 'llen', 'step', 'vol', 'env', 'pitch', 'vbase')})
            else: d.update(reg=np.array(y['hdr']), vol=np.array(y['vol']), duty=np.array(y['pitch']), pan=int(y['vbase'][-1]), wave=bytes(y['wave'][min(2, len(y) - 1)]))
            out.append(d)
    return out


def one(path):
    p = subprocess.run([H + '/cap', path, str(int(min(length(path), 180) * FPS) + 30)], capture_output=True, timeout=600)
    r = np.frombuffer(p.stdout, DT); return os.path.basename(path), p.stderr.decode(errors='replace').strip().split('\n')[0], notes_of(r) if len(r) else []


def main(root, out):
    games = collections.defaultdict(list); os.makedirs(out, exist_ok=True)
    for f in glob.glob(glob.escape(root) + '/**/*.minigsf', recursive=True): games[os.path.dirname(f)].append(f)
    with ProcessPoolExecutor(4) as ex:
        for g in sorted(games, key=os.path.basename):
            name = os.path.basename(g); o = out + '/' + name + '.pkl'
            if os.path.exists(o): continue
            res = list(ex.map(one, sorted(games[g])))
            with gzip.open(o + '.tmp', 'wb', 1) as h: pickle.dump(dict(game=name, dir=g, songs=res), h, 4)
            os.replace(o + '.tmp', o)
            print('%-60s songs %3d with notes %3d notes %6d psg %5d %s' % (name[:60], len(res), sum(bool(r[2]) for r in res), sum(len(r[2]) for r in res), sum(d['kind'] for r in res for d in r[2]), 'ok' if res[0][1].startswith('S=') else 'NO STATE'), flush=True)


if __name__ == '__main__': main(*sys.argv[1:])
