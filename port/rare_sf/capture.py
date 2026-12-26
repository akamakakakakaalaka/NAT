"""capture.py <out.pkl> <set dir>…: every song of the rips that use Rare's own GBA driver once through, as the notes, songs and recordings that port/gun_sf/gather.py reads
The driver (the same machine code in all eight games) mixes up to 96 voices to one 13379 Hz stream and never uses the PSG channels. A song is a set of MIDI-like tracks:
  00 tempo(3)   01/02/03 wait (1, 2 or 3 bytes)   c5 note velocity   c6 note velocity (off)   c7 controller value   c8 program   cA bend(2)   0B end          c = MIDI channel
Instrument, 17 words: type (20 one recording, 22 drum kit, 23 key split), mode (1 once, 2 looped, 3, 4), rate in Hz, root key, start, loop length, end, map of 128 keys, table of instruments, attack, decay, sustain, release (0-99), fine tune (cents), bend range (semitones), 0, vibrato depth.
In a kit every key plays its recording at the recording's own rate.
Voice, 40 bytes: state (10 free, 11 held, 12 let go), mode, note, velocity; stage, key, MIDI channel; step (blank after the frame); address; fraction (23 bits); envelope (0-80000); its step; sustain level; instrument; factor.
Notes, keys, velocities and envelopes are read from the voices after every video frame, the pitch from how far each voice's address moved."""
import os, sys, glob, pickle, subprocess, tempfile, collections, hashlib, struct
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R + '/analysis/drvstats', R + '/tools/trace']
import extract as X
from psf import load
RATE = 13379; FRAME = 224; MAX = 150.; BASE = 0x08000000
MIX = bytes.fromhex('00402de90330c5e5241085e50170c5e5')                     # the first four instructions of "start a voice"
NAMES = {'BKZE': "Banjo-Kazooie: Grunty's Revenge", 'BAJE': 'Banjo-Pilot', 'A5NE': 'Donkey Kong Country', 'B2DE': 'Donkey Kong Country 2', 'BDQE': 'Donkey Kong Country 3', 'BPIE': "It's Mr. Pants", 'RARE': 'Battletoads (prototype)', 'AWUE': 'Sabre Wulf'}


def layout(r):
    """the driver's work RAM, from the constants in its code"""
    w = lambda o: struct.unpack_from('<I', r, o)[0]; L = lambda o: w(o + 8 + (w(o) & 0xfff)); M = r.find(MIX); P = r.find(struct.pack('<2I', 0xE5904020, 0xE5943034), M, M + 0x1400); G = next(o for o in range(M, M + 0x1400, 4) if w(o) == 0xE4DB3001 and w(o + 4) & 0xfffff000 == 0xE59F2000 and w(o + 8) == 0xE5922000)
    c = L(M + 0xb8); b = L(P + 0x58); return dict(voices=c, n=w(L(M + 0xb0) - BASE) // 40, inst=L(P + 0x3c), mod=L(P + 0x94), chvol=b - 0x20 if b >> 24 == 3 and w(M + 0xb8) else 0, bend=b, pmap=L(G + 4), tab=L(G + 0x10), effects=L(M + 0x68), ne=w(L(M + 0x60) - BASE) // 40)


def run(f, N, y):
    q = [('v', y['voices'], y['n'] * 10), ('e', y['effects'], y['ne'] * 10), ('i', y['inst'], 16), ('m', y['mod'], 32), ('b', y['bend'], 16)]
    with tempfile.NamedTemporaryFile(dir=os.environ.get('TMPDIR')) as t:
        subprocess.run([X.G2W, '--probe', f, t.name, str(N)] + [x for k, p, n in q for x in ('0', hex(p), '4', str(n))], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900); a = np.fromfile(t.name, '<u4').reshape(N, -1); c = np.cumsum([0] + [n for _, _, n in q]); return {k: a[:, c[i]:c[i + 1]] for i, (k, _, _) in enumerate(q)}

class Song:
    def __init__(s): s.T = {}; s.tr = []; s.N = []
    def I(s, x):
        k = (x.dtype.str, x.tobytes())
        if k not in s.T: s.T[k] = len(s.tr); s.tr.append(x)
        return s.T[k]


def one(f):
    try:
        img = X.rom_image(f); y = layout(img); tg = load(f)[3]; sec = sum(float(x) * 60 ** i for i, x in enumerate(reversed(tg.get('length', '1:30').split(':')))); N = int(min(MAX, sec + 1) * X.FPS); d = run(f, N, y); o = Song(); rec = {}; own = {}
        w = lambda a: struct.unpack_from('<I', img, a - BASE)[0]; V = d['v'].reshape(N, -1, 10).astype(np.int64); fx = d['e'].reshape(N, -1, 10)[:, :, 0] & 255; T = lambda a: struct.unpack_from('<17I', img, a - BASE); st = V[:, :, 0] & 255; odd = 0; nf = int(np.isin(fx, (17, 18)).any(1).sum())
        for k in np.flatnonzero(((st == 17) | (st == 18)).any(0)):
            v = V[:, k]; s = st[:, k]; on = (s == 17) | (s == 18); t = 0
            while t < N:
                if not on[t]: t += 1; continue
                a = int(v[t, 8]); I = T(a) if BASE <= a < BASE + len(img) - 68 else None
                if I is None: t += 1; odd += 1; continue
                ty, mode, rate, root, start, ln, end = I[:7]; tune = struct.unpack('<i', struct.pack('<I', I[13]))[0]; t0 = t; pos = []; ki = BASE <= int(d['i'][t, int(v[t, 1]) >> 16 & 255]) < BASE + len(img) - 68 and w(int(d['i'][t, int(v[t, 1]) >> 16 & 255])) == 0x22; due = FRAME * rate / RATE * 2 ** (0 if ki else ((int(v[t, 1]) >> 8 & 255) - root + tune / 100) / 12); dw = due; same = (int(v[t, 0]) >> 8, int(v[t, 1]) >> 8, a); p0, f0 = start, 0
                while t < N and on[t] and (int(v[t, 0]) >> 8, int(v[t, 1]) >> 8, int(v[t, 8])) == same:
                    p, fr = int(v[t, 3]), int(v[t, 4]); adv = (p - p0 << 23) + fr - f0
                    if t > t0 and (s[t] == 17 and s[t - 1] == 18 or (v[t, 1] & 255) < (v[t - 1, 1] & 255) and s[t] == 17): break                                         # struck again
                    if mode in (2, 4) and 0 < ln and (adv < 0 or p >= end - ln):                                                   # rounds of the loop in this frame: a short wave goes by many times, so as many as the key (and the bend so far) asks for
                        k = max(0, -(adv // (ln << 23)), round((due - adv / 2 ** 23) / ln)); adv += k * (ln << 23)
                    if adv < 0: break
                    pos.append(adv / FRAME / 2 ** 23); due = adv / 2 ** 23 if t > t0 and .5 < adv / 2 ** 23 / dw < 2 else dw; p0, f0 = p, fr; t += 1
                if t == t0: t += 1; continue
                e = np.arange(t0, t); step = np.array(pos) * RATE / rate; env = v[e, 5] / 0x80000; held = int((s[e] == 17).sum()); step = step[:max(1, np.count_nonzero(env > 0))]; key = same[1] & 255; note = same[0] >> 8 & 255; vel = same[0] >> 16; ch = same[1] >> 8 & 255
                go = np.flatnonzero(step > 0); last = int(go[-1]) + 1 if len(go) else 1; step = step[:last]                                                        # a recording that has ended rests at its end
                m = float(key - root + tune / 100); c = 12 * np.log2(np.maximum(step, 1e-3)); pr = int(d['i'][t0, ch]); kit = BASE <= pr < BASE + len(img) - 68 and w(pr) == 0x22; rid = '%x' % start
                lv = np.clip(np.round(env[:len(step)] * 255), 1, 255).astype(np.uint8); L = max(1, min(held, len(lv)))
                o.N.append([4 + int(ch), t0, L, m, 'rec ' + rid, vel / 128, o.I(lv), o.I(np.clip(np.round((c - m) * 20), -32000, 32000).astype(np.int16)), 0, 3, None, int(note), None, bool(kit), int(pr)])
                q = (rate / RATE, end - ln - start if mode in (2, 4) and ln else None, end - start, bytes(img[start - BASE:end - BASE])); own.setdefault(rid, collections.Counter())[rate, root - tune / 100., mode, ln, end] += 1
                if rid not in rec: rec[rid] = q; r1 = q
                else: o.N[-1][3] += 12 * float(np.log2(rate / RATE / rec[rid][0]))                                                                                # two instruments, one recording: counted at the first one's rate
        o.N.sort(key=lambda z: (z[1], z[0]))
        if not o.N: return f, None, 'silent'
        return f, dict(notes=o.N, traces=o.tr, waves={}, end=N, K=RATE / X.FPS, lost=odd, rec=rec, own=own, vib=int((d['m'].reshape(N, 16, 2)[:, :, 0] != 0).any(1).sum()), effects=nf, voices=int(((st == 17) | (st == 18)).sum(1).max())), None
    except Exception: import traceback; return f, None, traceback.format_exc()[-600:]


def main(out, dirs):
    J = [f for D in dirs for f in sorted(glob.glob(glob.escape(D) + '/**/*.minigsf', recursive=True))]; RAW = []; seen = set(); T = collections.defaultdict(collections.Counter)
    with ProcessPoolExecutor(int(os.environ.get('JOBS', '4'))) as ex:
        for f, r, e in ex.map(one, J, chunksize=1):
            code = X.rom_image(f)[0xac:0xb0].decode('latin1'); g = NAMES.get(code, code); T[g]['files'] += 1
            if e: print('--', g, os.path.basename(f), e); continue
            key = g, hashlib.md5(repr([z[1:6] for z in r['notes']]).encode()).hexdigest()
            if key in seen: T[g]['twice'] += 1; print('-- twice:', g, os.path.basename(f)); continue
            seen.add(key); RAW.append((g, os.path.basename(f), r)); T[g].update(songs=1, notes=len(r['notes']), vibrato=bool(r['vib']), effects=bool(r['effects']), lost=r['lost']); T[g]['voices'] = max(T[g]['voices'], r['voices'])
    pickle.dump(RAW, open(out, 'wb'))
    for g, c in T.items(): print(g.ljust(34), dict(c), 'recordings', len({q for h, _, r in RAW if h == g for q in r['rec']}))


if __name__ == '__main__': main(sys.argv[1], sys.argv[2:])
