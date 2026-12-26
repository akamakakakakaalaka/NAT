"""capture.py <out.pkl> <host.py's out dir>: every song of the Engine Software driver's games once through, as the notes, songs and recordings that port/gun_sf/gather.py reads
The driver plays XM-like modules (bank.py) on up to 18 mixed voices and never uses the PSG channels. A module channel has its own voice, 76 bytes:
  +4 flags (1 off, 4 let go)   +8 instrument   +c note, +d note struck, +e its relative note, +f volume (0-64)   +1c fade after letting go (0-ffff)   +22 volume envelope (0-64)   +3c end   +40 fraction (16 bits)   +44 step   +48 address
The player's own state gives order, row and tick. Everything is read after every video frame; the player's row and tick tell which written note a voice is playing; key, recording and address are compared with it."""
import os, sys, glob, pickle, subprocess, tempfile, collections, hashlib, struct
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R + '/analysis/drvstats', R + '/tools/trace']
import extract as X
from bank import bankat, inst, song, walk
RATE = 13378.; MIX = 5734.; MAX = 240.; BASE = 0x08000000; AT = 0x800000; PLAYER, VOICES, NV = 0x03004930, 0x030043d4, 18


def run(f, N):
    with tempfile.NamedTemporaryFile(dir=os.environ.get('TMPDIR')) as t:
        subprocess.run([X.G2W, '--probe', f, t.name, str(N), '0', hex(PLAYER), '4', '12', '0', hex(VOICES), '4', str(NV * 19)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900); a = np.fromfile(t.name, '<u4').reshape(N, -1); return a[:, :12].astype(np.int64), a[:, 12:].reshape(N, NV, 19).astype(np.int64)


class Song:
    def __init__(s): s.T = {}; s.tr = []; s.N = []
    def I(s, x):
        k = (x.dtype.str, x.tobytes())
        if k not in s.T: s.T[k] = len(s.tr); s.tr.append(x)
        return s.T[k]


def written(s, W, end=None):
    """the notes of the rows in playing order: (row number, tick, channel, note 1-96 or 97 for let go, instrument, slides there without a new stroke, effect, parameter)"""
    for i, (o, r, t, sp, bpm) in enumerate(W):
        for ch, (no, I, v, e, p) in enumerate(s['pat'][s['orders'][o]][r] or ()):
            if no: yield i, p & 15 if e == 14 and p >> 4 == 13 else 0, ch, no, I, no < 97 and e in (3, 5), e, p


def frames(P, W, back):
    """for each frame the row in playing order that sounds (-1 before the start), and its tick. The player counts row and tick on as soon as it has played them"""
    o = P[:, 1] >> 24; r = P[:, 3] & 0xffff; tk = P[:, 0] >> 24; at = np.full(len(P), -1); k = 0; Q = [w[:2] for w in W] + [W[back if back is not None else 0][:2]] * 2
    for t in range(len(P)):
        if not P[t, 0] & 1 or not P[t, 1] & 0xffff: continue
        q = int(o[t]), int(r[t]); n = next((j for j in range(max(1, k), min(len(Q), k + 8)) if Q[j] == q), None)
        if n is None: at[t] = k - 1; continue
        k = n; at[t] = k - 1
    return at, np.where(tk > 0, tk - 1, 255)


def one(f):
    try:
        img = X.rom_image(f); b = bytes(img[AT:]); K = bankat(b, 0); s = song(b, K, int(os.path.basename(f)[:3])); W, back, sec = walk(s); N = int(min(MAX, sec + 1.5) * X.FPS); P, V = run(f, N); o = Song(); rec = {}; own = {}; no = {BASE + AT + p: i for i, p in enumerate(K['inst'])}; IN = [inst(b, p) for p in K['inst']]; c = collections.Counter()
        at, tick = frames(P, W, back); T = at * 256 + tick; go = collections.defaultdict(list); gv = (P[:, 5] >> 16) / 256.; top = 0
        for i, d, ch, note, I, slide, e, p in written(s, W): go[ch].append((i * 256 + d, note, I, slide))
        for ch, Q in go.items():
            v = V[:, ch]; on = (v[:, 1] & 1) == 0; fl = v[:, 1]; F = np.searchsorted(np.maximum.accumulate(T), [q[0] for q in Q]); vol = (v[:, 3] >> 24) * (v[:, 8] >> 16) / 4096. * np.where(fl & 4, (v[:, 7] & 0xffff) / 65536., 1.) * gv; top = max(top, ch + 1)
            for j, (q, note, I, slide) in enumerate(Q):
                if note == 97 or slide or F[j] >= N: continue
                z = next((k for k in range(j + 1, len(Q)) if Q[k][1] != 97 and not Q[k][3]), None); t0 = int(F[j]); t1 = int(F[z]) if z is not None else N; c['written'] += 1
                if t1 <= t0: c['covered'] += 1; continue                                                               # the next note comes within the same video frame
                a = int(v[t0, 2]); x = no.get(a)
                if x is None or IN[x]['size'] < 16: c['empty'] += 1; continue                                          # a column that names no recording: the composers' way to keep one silent
                r = IN[x]; base = 8363 * 2 ** ((r['rel'] + r['fine'] / 128) / 12); c['key'] += int(v[t0, 3] & 255) == note or int(v[t0, 3] >> 8 & 255) == note; c['name'] += not I or x == I - 1; c['start'] += not I or v[t0, 18] - a - 0x7c <= 2.5 * MIX / X.FPS * v[t0, 17] / 65536 + 2 or r['ll'] > 0
                e = np.arange(t0, t1); off = np.flatnonzero(~on[e]); e = e[:off[0]] if len(off) else e; lv = vol[e]; heard = np.flatnonzero(lv > .003)
                if not len(heard): c['silent'] += 1; continue
                e = e[:heard[-1] + 1]; lv = lv[:len(e)]; let = np.flatnonzero(fl[e] & 4); L = max(1, int(let[0]) if len(let) else len(e)); m = float(note - 49); cn = 12 * np.log2(np.maximum(v[e, 17] / 65536. * MIX, 1) / base) - m; rid = '%d' % x; vel = float(lv.max()); c['heard'] += 1
                o.N.append([4 + ch, t0, L, m, 'rec ' + rid, vel, o.I(np.clip(np.round(lv / vel * 255), 1, 255).astype(np.uint8)), o.I(np.clip(np.round(cn * 20), -32000, 32000).astype(np.int16)), 0, 3, None, note + 11, None, False, x])
                if rid not in rec: y = a - BASE + 0x7c; n = r['ls'] + r['ll'] if r['ll'] else r['size']; rec[rid] = (base / RATE, r['ls'] if r['ll'] else None, n, bytes(img[y:y + n])); own[rid] = collections.Counter({(base, 60., 2 if r['ll'] else 1, r['ll'], n): 1})
        o.N.sort(key=lambda z: (z[1], z[0]))
        if not o.N: return f, None, 'silent'
        return f, dict(notes=o.N, traces=o.tr, waves={}, end=N, K=RATE / X.FPS, rec=rec, own=own, count=c, voices=top, rows=(int(at.max()) + 1, len(W)), sec=sec), None
    except Exception: import traceback; return f, None, traceback.format_exc()[-600:]


def main(out, d):
    J = sorted(glob.glob(glob.escape(d) + '/**/*.minigsf', recursive=True)); RAW = []; seen = {}; T = collections.defaultdict(collections.Counter)
    with ProcessPoolExecutor(int(os.environ.get('JOBS', '4'))) as ex:
        for f, r, e in ex.map(one, J, chunksize=2):
            g = os.path.basename(os.path.dirname(f)); T[g]['files'] += 1
            if e: print('--', g, os.path.basename(f), e); T[g]['silent'] += 1; continue
            key = hashlib.md5(repr([z[1:6] for z in r['notes']]).encode()).hexdigest()
            if (g, key) in seen: T[g]['twice'] += 1; continue
            seen[g, key] = 1; RAW.append((g, os.path.basename(f), r)); T[g].update(songs=1, rows=r['rows'][0], ofrows=r['rows'][1], **r['count']); T[g]['voices'] = max(T[g]['voices'], r['voices'])
    pickle.dump(RAW, open(out, 'wb'))
    for g, c in T.items(): print(g.ljust(58), dict(c), 'recordings', len({q for h, _, r in RAW if h == g for q in r['rec']}))


if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
