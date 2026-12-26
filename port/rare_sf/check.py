"""check.py <raw.pkl> <set dir>…: the notes capture.py read from the running driver against the songs' own bytecode: of the notes one side has, how many the other has on the same MIDI channel, at the same key and velocity, at the same frame (+-1)
The tracks a song plays are read from the driver's track pointers; they are then played here from the image alone: waits in ticks, tempo in microseconds per beat, controllers 102 and 103 as start and end of a loop."""
import sys, os, pickle, glob, struct, collections, subprocess, tempfile, heapq, bisect
import numpy as np
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]
import capture as C
X = C.X; US = 6e7 / 3600                                              # the driver counts 1/60 s a frame


def where(r):
    """track pointers, their number and the ticks per beat, from the sequencer's constants"""
    w = lambda o: struct.unpack_from('<I', r, o)[0]; L = lambda o: w(o + 8 + (w(o) & 0xfff)); M = r.find(C.MIX); a = r.find(struct.pack('<I', 0xE79BB100), M, M + 0x1400); b = r.find(struct.pack('<I', 0xE782B100), M, M + 0x1400); k = next(o for o in range(M, M + 0x1400, 4) if w(o) & 0xfffff000 == 0xE59F5000 and w(o + 4) == 0xE5955000 and w(o + 8) == 0xE4DB1001)
    return L(a - 8), L(b + 4), L(k)


def event(r, p, sep):
    """kind, channel, first data byte's address and end of the event at p; None when there is none. The 2003 and 2004 builds give the channel a byte of its own (sep), the others the command's upper half"""
    c = r[p]; k = c & 15
    if k > 11 or k == 4 or c > 15 and (sep or k < 5): return None
    if k == 0 or k == 11: return k, 0, p + 1, p + (4 if k == 0 else 1)
    if k < 4: return k, 0, p + 1, p + 1 + k
    a = p + 1 + sep; h = r[p + 1] if sep else c >> 4
    if h > 15 or k in (5, 6, 7) and (r[a] | r[a + 1]) > 127: return None
    return k, h, a, a + (2, 2, 2, 1, 0, 2)[k - 5]


def entries(r):
    """addresses named anywhere in the image, in order: a track's start is one of them"""
    w = np.frombuffer(r[:len(r) // 4 * 4], '<u4').astype(np.int64); return (np.unique(w[(w > C.BASE) & (w < C.BASE + len(r) - 8)]) - C.BASE).tolist()


def start(r, Q, p, sep):
    """the start of the track that has an event at p: the nearest named address from which reading leads to p"""
    i = bisect.bisect_right(Q, p) - 1; seen = set()
    while i >= 0 and p - Q[i] < 40000:
        q = Q[i]; path = []
        while q < p and q not in seen:
            e = event(r, q, sep); path.append(q)
            if e is None or e[0] == 11: break
            q = e[3]
        if q == p: return Q[i]
        seen.update(path); i -= 1
    return None


def play(r, starts, ppq, N, sep):
    """notes (frame, channel, key, velocity) of the tracks, played together"""
    tempo = 500000; out = []; Q = [(0., i, p) for i, p in enumerate(starts)]; heapq.heapify(Q); loop = dict(enumerate(starts)); lim = N * US
    while Q:
        t, i, p = heapq.heappop(Q); idle = 0
        while t <= lim and idle < 1000:
            e = event(r, p, sep)
            if e is None or e[0] == 11: break
            k, h, a, p = e; idle += 1
            if k == 0: tempo = int.from_bytes(r[a:a + 3], 'little')
            elif k < 4: heapq.heappush(Q, (t + int.from_bytes(r[a:a + k], 'little') * tempo / ppq, i, p)); break
            elif k == 5: out.append((t / US, h, r[a], r[a + 1]))
            elif k == 7 and r[a] == 0x66: loop[i] = p
            elif k == 7 and r[a] == 0x67 and h < 16: p = loop[i]
    return out


def one(a):
    f, s, r, y, S, sep = a; N = s['end']
    with tempfile.NamedTemporaryFile(dir=os.environ.get('TMPDIR')) as t: subprocess.run([X.G2W, '--probe', f, t.name, str(N), '0', hex(y[0]), '4', '16', '0', hex(y[1]), '4', '1', '0', hex(y[2]), '4', '1'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); q = np.fromfile(t.name, '<u4').reshape(N, -1)
    n = q[:, 16].astype(int); cut = [int(i) + 1 for i in np.flatnonzero(np.diff(n)) if n[i + 1]] or [0]; X1 = []; P = []; st = []; t0 = min(z[1] for z in s['notes'])       # a file may go on with a second song when the first has ended: the tracks change
    for i, a0 in enumerate(cut):
        a0 = max(a0, t0) if i == 0 else a0; pp = [int(p) - C.BASE for p in q[a0, :min(16, n[a0])]]; ss = [v for v in (start(r, S, p, sep) for p in pp) if v is not None]; e = cut[i + 1] if i + 1 < len(cut) else N; P += pp; st += ss; X1 += [(t + a0, *o) for t, *o in play(r, ss, int(q[a0, 17]) or 480, e - a0, sep)]
    B = collections.defaultdict(list); G = collections.defaultdict(list)
    for t, c, k, v in X1: B[c, k, v].append(t)
    for z in s['notes']: G[z[0] - 4, z[11], round(z[5] * 128) - 1].append(z[1])
    B = {k: np.sort(v) for k, v in B.items()}; G = {k: np.sort(v) for k, v in G.items()}
    near = lambda A, B, o: sum(int((np.minimum(np.abs(B[k][np.clip(np.searchsorted(B[k], v + o), 0, len(B[k]) - 1)] - v - o), np.abs(B[k][np.clip(np.searchsorted(B[k], v + o) - 1, 0, len(B[k]) - 1)] - v - o)) <= 1.6).sum()) for k, v in A.items() if k in B)
    hd = collections.Counter(int(round(b - a)) for k in G if k in B for a in G[k][:12] for b in B[k][:12]); best = max(set(np.arange(-3, 3.1, .5)) | {o + x for o, _ in hd.most_common(4) for x in (-1, -.5, 0, .5, 1)}, key=lambda o: near(G, B, o)); B1 = {k: v[v < N - 4 + best] for k, v in B.items()}
    return len(P), len(st), sum(map(len, G.values())), near(G, B, best), sum(map(len, B1.values())), near(B1, G, -best)


def main(raw, dirs):
    D = pickle.load(open(raw, 'rb'))
    for d in dirs:
        F = sorted(glob.glob(glob.escape(d) + '/*.minigsf')); r = bytes(X.rom_image(F[0])); g = C.NAMES[r[0xac:0xb0].decode()]; y = where(r); sep = int(r.find(struct.pack('<2I', 0xE1A01220, 0xE3C000F0), r.find(C.MIX), r.find(C.MIX) + 0x1400) < 0); S = entries(r); J = [(os.path.join(d, f), s, r, y, S, sep) for gg, f, s in D if gg == g]
        with ThreadPoolExecutor(2) as ex: R = list(ex.map(one, J))
        T = np.array(R).sum(0); low = [(os.path.basename(j[0])[:28], *q[:2], round(q[3] / max(1, q[2]), 3), round(q[5] / max(1, q[4]), 3)) for j, q in zip(J, R) if q[3] < .95 * q[2] or q[5] < .95 * q[4]]
        print(g.ljust(34), 'songs', len(R), 'tracks', T[1], 'of', T[0], '| heard %d, written so %.4f | written %d, heard so %.4f' % (T[2], T[3] / T[2], T[4], T[5] / max(1, T[4])), low[:12], flush=True)


if __name__ == '__main__': main(sys.argv[1], sys.argv[2:])
