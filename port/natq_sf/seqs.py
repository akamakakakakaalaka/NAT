"""seqs.py: the songs of the Natsume and Quintet GBA drivers as notes, straight from their bytecode.
natsume_songs(img) / quintet_songs(img) find the song table of any game of the driver; events(...) plays one song.
Each track (0, 1 square, 2 wave, 3 noise, 4, 5 PCM A/B) becomes [dict(f=start frame, len=frames, key=note, st=settings)], and the song's loop is (first frame, end frame)."""
import os, sys, struct, bisect, collections
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); sys.path[:0] = [P, P + '/ochiai', os.path.dirname(P) + '/analysis/drvstats', os.path.dirname(P) + '/tools/trace']
import natsume_seq as NS, ochiai_seq as OS


# ---------------------------------------------------------------- Natsume
def natsume_songs(img):
    """(address of the longest run of pointers to song headers, its length): header = [u16 slots, 0x800 >> slot][u8 priority][u8][u32 track x n]"""
    n = len(img) // 4 * 4; w = np.frombuffer(img[:n], '<u4'); L = len(w); isp = (w >= 0x08000000) & (w < 0x08000000 + n); fl = w & 0xFFFF; pc = sum((fl >> b) & 1 for b in range(12)).astype(int)
    cs = np.concatenate([[0], np.cumsum(isp)]); i = np.arange(L); e = np.minimum(L, i + 1 + pc); ok = (fl > 0) & (fl < 0x1000) & (pc > 0) & (cs[e] - cs[np.minimum(L, i + 1)] == pc)
    al = isp & (w % 4 == 0); o = np.where(al, (w - 0x08000000) // 4, 0).astype(int); good = al & ok[np.minimum(o, L - 1)]; q = np.flatnonzero(np.diff(np.concatenate([[0], good.astype(int), [0]]))); best = (0, 0)
    for a, b in zip(q[::2], q[1::2]):
        if b - a >= 8 and pc[o[a:b]].mean() > 3: best = max(best, (int(b - a), 0x08000000 + 4 * int(a)))
    return best[1], best[0]


def natsume_events(img, table, n, max_frames=60 * 200):
    rd = NS.gba_reader(img); s = NS.gba_song(img, table, n); T = {}; loop = None; end = 0
    for k, slot in enumerate(s['slots']):
        q = NS.Seq(rd, s['ptrs'][slot], max_frames=max_frames)
        T[slot] = [dict(f=e[1], len=e[2], key=e[3], st=e[4]) for e in q.events if e[0] == 'note']; end = max(end, q.end_frame)
        if q.loop_frame is not None and (loop is None or q.end_frame > loop[1]): loop = (q.loop_frame, q.end_frame)
    return T, loop, end


# ---------------------------------------------------------------- Quintet
UNKNOWN = collections.Counter()


def quintet_songs(img):
    """offsets of the songs: the longest run of [u16 size][6 x u16 offset, the first 14, rising, inside the song] back to back"""
    n = len(img) // 2 * 2; h = np.frombuffer(img[:n], '<u2').astype(np.int64); N = len(h) - 8; a = h[:N]; ok = (a >= 20) & (a < 0x4000) & (a % 2 == 0) & (h[1:N + 1] == 14)
    for k in range(1, 6): ok &= h[1 + k:N + 1 + k] >= h[k:N + k]
    ok &= h[6:N + 6] <= a; good = set(np.flatnonzero(ok).tolist()); seen = set(); best = []
    for x in sorted(good):
        if x in seen: continue
        r = []; y = x
        while y in good: seen.add(y); r.append(2 * y); y += int(h[y]) // 2
        if len(r) > len(best): best = r
    y = best[0]; r = []                                                          # the list itself: sizes back to back, ended by 0
    while y + 2 <= n and h[y // 2] and h[y // 2] >= 14 and len(r) < 200: r.append(y); y += int(h[y // 2]) & ~1
    return r


# SutaKomi (July 2001) runs an earlier build: notes are [pitch class, 0C/0E again, 0F rest][length as 1/n], commands are the later ones under other numbers
OLD = {0x84: 0x2E, 0x85: 0x2F, 0x89: 0x4F, 0x8A: 0x5E, 0x8B: 0x5F, 0x8C: 0x6E, 0x8D: 0x6F, 0x8E: 0x7E, 0x8F: 0x7F, 0x93: 0x9F, 0x94: 0xAE, 0x97: 0xBF, **{0x9A + i: 0xD0 + i for i in range(22)}, 0xB1: 0xE6, 0xB2: 0xE7, 0xB3: 0xE8, 0xB4: 0xE9, 0xB5: 0xEA,
       0xB6: 0xEB, 0xFF: 0xFF}


def quintet_track(d, start, max_ticks, old=False):
    """one track played: ([(tick, length, note index, settings, tie)], tempo changes [(tick, tempo)], loop (tick, end tick) or None, end tick)"""
    st = dict(oct=4, vol=15, duty=2, sw=None, env=None, vib=None, penv=None, tr=0, tr2=0, pan=(0xFF, 0), wave=0, macro=None, smp=0, win=(0, 0, 0), det=0, e5=0)
    p = start; t = 0; ev = []; tempo = []; reps = []; last = None; bf = None; slur = False; guard = 0
    while t < max_ticks and guard < 400000:
        guard += 1; b = d[p] if p < len(d) else 0xFF
        if (b < 16 and p + 1 < len(d)) if old else OS.is_note(b):
            if old: L = L0 = 384 // max(1, d[p + 1]); n = b if b < 12 else 13 if b == 15 else 12; p += 2
            else: L = L0 = 384 // OS.LEN[b >> 4]; n = b & 15; p += 1
            dot = False
            while p < len(d) and d[p] == (0x9B if old else 0xD1): L += L0 // 2 if not dot else 0; dot = True; p += 1
            if n == 13: ev.append((t, L, None, None, False)); last = None if False else last; slur = False
            else:
                if n < 12: last = 12 * st['oct'] + n + st['tr'] + st['tr2']
                tie = slur and ev and ev[-1][2] == last
                if tie: ev[-1] = (ev[-1][0], ev[-1][1] + L, last, ev[-1][3], ev[-1][4])
                else: ev.append((t, L, last, dict(st), bool(slur)))
                slur = False
            t += L; continue
        if old: b = OLD.get(b, 0x100 + b)
        n = OS.ARGS.get(b)
        if n is None: UNKNOWN[b] += 1; p += 1; continue
        a = d[p + 1:p + 1 + n]; p += 1 + n; s8 = lambda v: v - 256 if v > 127 else v
        if b == 0x2F: st['duty'] = a[0] & 3; st['sw'] = None
        elif b == 0x4F: st['oct'] = a[0]
        elif b == 0x6F: st['oct'] += 1
        elif b == 0x7E: st['oct'] = max(0, st['oct'] - 1)
        elif b == 0x5E: st['vol'] = a[0]
        elif b == 0x5F: st['vol'] += 1
        elif b == 0x6E: st['vol'] -= 1
        elif b == 0xF1: st['vol'] += s8(a[0])
        elif b == 0x7F: tempo.append((t, a[0]))
        elif b == 0xBF: bf = (p, t, len(reps))
        elif b == 0xD0: st['pan'] = (a[0], a[1])
        elif b == 0xD2: st['env'] = tuple(a)
        elif b == 0xD3: st['env'] = None
        elif b == 0xD4: slur = True
        elif b == 0xD5: st['det'] = s8(a[0])
        elif b == 0xD6: reps.append([p, None])
        elif b == 0xD7:
            if reps:
                r = reps[-1]; r[1] = a[0] if r[1] is None else r[1]; r[1] -= 1
                if r[1] > 0: p = r[0]
                else: reps.pop()
        elif b == 0xDA: st['wave'] = a[0]
        elif b == 0xDB: st['macro'] = a[0]
        elif b in (0xDC, 0xDD): st['smp'] = a[0]
        elif b == 0xDE: st['sw'] = tuple(a)
        elif b == 0xDF: st['vib'] = tuple(a)
        elif b == 0xE0: st['vib'] = None
        elif b == 0xE2: st['penv'] = tuple(a)
        elif b == 0xE3: st['penv'] = None
        elif b == 0xE4: st['tr'] = s8(a[0])
        elif b == 0xE9: st['tr2'] = s8(a[0])
        elif b == 0xEE: st['tr'] += 1
        elif b == 0xEF: st['tr'] -= 1
        elif b == 0x9F: st['w64'] = a[0]
        elif b == 0xE6: st['e6'] = tuple(a)
        elif b in (0x0E, 0x1F, 0x3E): st['p%02x' % b] = a[0]
        elif b == 0xE5: st['e5'] = a[0]
        elif b == 0xE7: st['win'] = tuple(a)
        elif b == 0xFF: return ev, tempo, (bf[1], t) if bf and t > bf[1] else None, t
    return ev, tempo, None, t


def is_old(img, o):
    n = []
    for old in (False, True):
        UNKNOWN.clear()
        for x in o[:12]: sz, *q = struct.unpack_from('<H6H', img, x); [quintet_track(img[x:x + sz], y, 384 * 40, old) for y in q]
        n.append(sum(UNKNOWN.values()))
    UNKNOWN.clear(); return n[1] < n[0]


def quintet_events(img, off, max_ticks=384 * 400, old=False):
    sz, *o = struct.unpack_from('<H6H', img, off); d = img[off:off + sz]; R = [quintet_track(d, x, max_ticks, old) for x in o]; tm = list(dict(sorted((x for r in R for x in r[1]), key=lambda x: x[0])).items()) or [(0, 120)]
    if tm[0][0] > 0: tm.insert(0, (0, tm[0][1]))
    at = [0.]                                                                     # frame of each tempo change
    for (a, v), (b, _) in zip(tm, tm[1:]): at.append(at[-1] + (b - a) * 37 / max(1, v))
    ks = [x[0] for x in tm]
    def fr(t): i = bisect.bisect_right(ks, t) - 1; return at[i] + (t - ks[i]) * 37 / max(1, tm[i][1])
    T = {}; end = 0; loop = None
    for k, (ev, _, lp, e) in enumerate(R):
        N = [dict(f=fr(t), len=fr(t + L) - fr(t), key=n, st=s, slur=tie, tick=t) for t, L, n, s, tie in ev if n is not None]
        if N: T[k] = N; end = max(end, fr(e))
        if lp and (loop is None or fr(lp[1]) > loop[1]): loop = (fr(lp[0]), fr(lp[1]))
    return T, loop, end


if __name__ == '__main__':
    import json, glob, collections
    from extract import rom_image
    D = '/tmp/claude-0/s/180215692131/scratchpad/drv/'
    for f in ('jobs_nat.jsonl', 'jobs_qt.jsonl'):
        S = {}
        for l in open(D + f): j = json.loads(l); S.setdefault(j['game'], j['file'])
        for g, x in S.items():
            img = rom_image(D + x)
            if 'nat' in f: tb, n = natsume_songs(img); R = [natsume_events(img, tb, i) for i in range(n)]
            else: o = quintet_songs(img); n = len(o); R = [quintet_events(img, x) for x in o]
            c = collections.Counter(k for T, _, _ in R for k in T); print('%-40s %3d songs  notes %6d  tracks %s  looped %d  median end %.0f s  max %.0f' % (g[:40], n, sum(len(v) for T, _, _ in R for v in T.values()), dict(sorted(c.items())), sum(1 for _, l, _ in R if l), np.median([e for *_, e in R]) / 59.73, max(e for *_, e in R) / 59.73))
