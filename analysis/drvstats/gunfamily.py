#!/usr/bin/env python3
"""GUN (Konami KCE Japan) sound driver: find the mixer's channel records, and split the games into driver families.

usage:
  gunfamily.py channels <song.minigsf>...
      IWRAM words that hold a ROM pointer advancing every frame (the mixer's read positions), with the share of frames
      they advance and their median step. Their spacing is the channel-record size (12, 16, 20, 24 or 28 bytes);
      extract.py's GUN jobs take {"base", "stride", "n"} from this (gun_channels.json holds the values used).
  gunfamily.py family <sets.txt> <out.csv> --old NAME,NAME --new NAME,NAME [--cache runs.json]
      For each GSF set (one directory per line of sets.txt) play two songs for 40 s with tools/gsfcov in exec mode,
      keep the Thumb code that ran, mask operands that only encode addresses (BL targets, PC-relative loads, branch
      offsets, ADR), cut it into 6-instruction windows, and report per game the share of its windows found in each
      anchor game (shared windows / the smaller window set), averaged over the --old and over the --new anchors
      (anchors match by name prefix; an anchor is not compared with itself).
      --cache keeps the masked code runs, so the comparison can be re-run without playing the songs again;
      the cache holds code from the games, so keep it with the GSF sets, not in the repository.
"""
import sys, os, glob, json, csv, subprocess, tempfile
import numpy as np
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, '..', '..', 'tools')
sys.path.insert(0, HERE)
import extract as X

GRAM = 6


def probe(mini, frames, base, words, tmp):
    p = os.path.join(tmp, 'ram.bin')
    subprocess.run([os.path.join(TOOLS, 'gsf2wav'), '--probe', mini, p, str(frames), '0', hex(base), '4', str(words)],
                   check=True, capture_output=True)
    return np.fromfile(p, '<u4').reshape(frames, words).astype(np.int64)


def channels(mini, frames=600):
    with tempfile.TemporaryDirectory() as tmp:
        a = probe(mini, frames, 0x03000000, 8192, tmp)[frames // 3:]
    rom = (a >= 0x08000000) & (a < 0x0A000000)
    dl = np.diff(a, axis=0)
    adv = rom[1:] & rom[:-1] & (dl > 16) & (dl < 2000)
    frac = adv.mean(0)
    return [(0x03000000 + 4 * i, float(frac[i]), int(np.median(dl[adv[:, i], i]))) for i in np.nonzero(frac > 0.2)[0]]


def mask(h):
    if h >= 0xF000: return h & 0xF800                                     # BL halves
    if h & 0xF800 == 0x4800: return h & 0xFF00                            # LDR rd, [pc, #]
    if h & 0xF000 == 0xD000 and h & 0x0F00 != 0x0F00: return h & 0xFF00   # B<cond>
    if h & 0xF800 == 0xE000: return 0xE000                                # B
    if h & 0xF800 == 0xA000: return h & 0xFF00                            # ADR
    return h


def code_runs(setdir, seconds=40):
    fs = sorted(glob.glob(glob.escape(setdir) + '/*.minigsf'))
    pick = [fs[min(3, len(fs) - 1)], fs[min(9, len(fs) - 1)]]
    with tempfile.TemporaryDirectory() as td:
        cv = os.path.join(td, 'cov.bin')
        for m in pick:
            subprocess.run([os.path.join(TOOLS, 'gsfcov'), m, cv, str(seconds), 'exec'], check=True, capture_output=True)
        cov = np.fromfile(cv, np.uint8)
    img = X.rom_image(pick[0])
    n = min(len(img), len(cov)) // 2
    hw = np.frombuffer(img[:2 * n], '<u2'); ran = cov[:2 * n].reshape(n, 2).max(1) > 0
    runs, cur, prev = [], [], -2
    for i in np.nonzero(ran)[0].tolist():
        if i != prev + 1 and cur: runs.append(cur); cur = []
        cur.append(mask(int(hw[i]))); prev = i
    if cur: runs.append(cur)
    return os.path.basename(setdir.rstrip('/')), runs


def grams(runs):
    return {tuple(r[i:i + GRAM]) for r in runs for i in range(len(r) - GRAM + 1)}


def family(a):
    setsf, outp = a[0], a[1]
    opt = dict(zip(a[2::2], a[3::2]))
    old = [x for x in opt['--old'].split(',') if x]; new = [x for x in opt['--new'].split(',') if x]
    cache = opt.get('--cache')
    sets = [l.strip() for l in open(setsf) if l.strip()]
    runs = json.load(open(cache)) if cache and os.path.exists(cache) else {}
    todo = [s for s in sets if os.path.basename(s.rstrip('/')) not in runs]
    with ProcessPoolExecutor(2) as ex:
        for g, r in ex.map(code_runs, todo):
            runs[g] = r; print(g[:60], sum(map(len, r)), 'halfwords run', file=sys.stderr, flush=True)
    if cache: json.dump(runs, open(cache, 'w'))
    names = [os.path.basename(s.rstrip('/')) for s in sets]
    G = {g: grams(runs[g]) for g in names}
    def anchors(pre): return [g for g in names if g.startswith(tuple(pre))]
    A_old, A_new = anchors(old), anchors(new)
    def sim(x, y): return len(G[x] & G[y]) / max(1, min(len(G[x]), len(G[y])))
    def avg(g, A):
        v = [sim(g, b) for b in A if b != g]
        return float(np.mean(v)) if v else None
    rows = [dict(game=g, windows=len(G[g]), old=avg(g, A_old), new=avg(g, A_new)) for g in names]
    with open(outp, 'w', newline='') as fo:
        w = csv.writer(fo)
        w.writerow(['game', 'code windows run', 'share with old anchors', 'share with new anchors', 'family'])
        for r in rows:
            fam = '' if r['old'] is None or r['new'] is None else ('old' if r['old'] > r['new'] else 'new')
            w.writerow([r['game'], r['windows'], None if r['old'] is None else round(r['old'], 3),
                        None if r['new'] is None else round(r['new'], 3), fam])
    print('anchors old:', len(A_old), 'new:', len(A_new), '->', outp, file=sys.stderr)


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    if sys.argv[1] == 'channels':
        for m in sys.argv[2:]:
            print(os.path.basename(os.path.dirname(m))[:60], '|', ' '.join('%x(%.2f,%d)' % x for x in channels(m)[:24]), flush=True)
    elif sys.argv[1] == 'family':
        family(sys.argv[2:])
    else:
        sys.exit(__doc__)
