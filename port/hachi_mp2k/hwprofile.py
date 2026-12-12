#!/usr/bin/env python3
"""How a song drives the GBA sound hardware, from `gsf2wav --hw` (one record per video frame).

usage: hwprofile.py <jobs.jsonl> <out.jsonl> [--per-game N] [--group G] [-j N]
jobs: {"group", "game", "file", "length", "skip"} as in analysis/make_jobs.py. Resumable (skips done files).
"""
import json, os, subprocess, sys, tempfile, collections
import numpy as np
from concurrent.futures import ProcessPoolExecutor

GSF2WAV = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'gsf2wav')
SECONDS = 45.0


def features(h):
    """h: frames x 24 u16 records -> dict of hardware-usage features."""
    h = h.astype(np.int64)
    lv = h[:, 0:4]
    act = (lv.sum(1) > 0) | (h[:, 21] > 8) | (h[:, 22] > 8)
    if act.sum() < 30:
        return None
    h = h[np.argmax(act):]                     # from the first sound on
    lv = h[:, 0:4]
    f = {}
    full = np.array([15, 15, 16, 15])
    for c in range(4):
        u = lv[:, c] > 0
        f[f'psg{c+1}_use'] = float(u.mean())
        f[f'psg{c+1}_level'] = float((lv[u, c] / full[c]).mean()) if u.any() else 0.0
        rt = h[u, 4 + c]
        f[f'psg{c+1}_side'] = float((rt != 3).mean()) if u.any() else 0.0
    for c, col in ((1, 8), (2, 9)):
        u = lv[:, c - 1] > 0
        d = h[u, col]
        for k, name in enumerate(('12', '25', '50', '75')):
            f[f'sq{c}_duty{name}'] = float((d == k).mean()) if u.any() else 0.0
    u1 = lv[:, 0] > 0
    f['sq1_sweep'] = float(h[u1, 10].mean()) if u1.any() else 0.0
    u4 = lv[:, 3] > 0
    f['noise_7bit'] = float(h[u4, 11].mean()) if u4.any() else 0.0
    f['noise_clocks'] = float(len(set(h[u4, 12]))) if u4.any() else 0.0
    f['wave_changes_s'] = float((np.diff(h[:, 13]) != 0).sum() / (len(h) / 59.7275))
    cnth = h[:, 15]
    f['psg_master'] = float(np.choose(np.clip(cnth & 3, 0, 2), [0.25, 0.5, 1.0]).mean())
    cl = h[:, 14]
    f['psg_lr_vol'] = float((((cl & 7) + ((cl >> 4) & 7)) / 14).mean())
    f['bias_res'] = float(((h[:, 16] >> 14) & 3).mean())
    for k, (lvl, rbit, lbit, vbit, tbit) in enumerate(((21, 8, 9, 2, 10), (22, 12, 13, 3, 14))):
        n = 'AB'[k]
        u = h[:, lvl] > 8
        f[f'fifo{n}_use'] = float(u.mean())
        f[f'fifo{n}_level'] = float((h[u, lvl] / 16 / 128).mean()) if u.any() else 0.0
        r, l = (cnth >> rbit) & 1, (cnth >> lbit) & 1
        f[f'fifo{n}_centre'] = float(((r & l)[u]).mean()) if u.any() else 0.0
        f[f'fifo{n}_full'] = float(((cnth >> vbit) & 1)[u].mean()) if u.any() else 0.0
        f[f'fifo{n}_timer1'] = float(((cnth >> tbit) & 1)[u].mean()) if u.any() else 0.0
    rates, chg = [], []
    for t, (lo, hi) in enumerate(((17, 18), (19, 20))):
        en = (h[:, hi] & 0x80) > 0
        if en.mean() < 0.05:
            continue
        rel = h[en, lo]
        pres = np.array([1, 64, 256, 1024])[h[en, hi] & 3]
        rates.append(np.median(16777216 / (pres * (65536 - rel))))
        chg.append((np.diff(rel) != 0).sum() / (en.sum() / 59.7275))
    f['timers'] = float(len(rates))
    f['pcm_rate_log2'] = float(np.log2(max(np.mean(rates), 1000))) if rates else 0.0
    f['timer_changes_s'] = float(np.mean(chg)) if chg else 0.0
    return f


def run(job):
    with tempfile.TemporaryDirectory() as td:
        hw = os.path.join(td, 'hw.bin')
        secs = min(job['length'], SECONDS + job.get('skip', 0))
        r = subprocess.run([GSF2WAV, job['file'], os.devnull, '32768', str(secs), '0', '--hw', hw],
                           capture_output=True, timeout=600)
        if r.returncode or not os.path.exists(hw):
            return dict(job, error=r.stderr.decode()[-200:])
        h = np.fromfile(hw, '<u2').reshape(-1, 24)
        skipf = int(job.get('skip', 0) * 59.7275)
        f = features(h[skipf:])
        return dict(job, **(f or {'error': 'silent'}))


def main():
    a = sys.argv[1:]
    per = int(a[a.index('--per-game') + 1]) if '--per-game' in a else 0
    grp = a[a.index('--group') + 1] if '--group' in a else None
    nj = int(a[a.index('-j') + 1]) if '-j' in a else 3
    jobs = [json.loads(l) for l in open(a[0])]
    if grp:
        jobs = [j for j in jobs if j['group'] == grp]
    if per:
        by = collections.defaultdict(list)
        for j in jobs:
            by[(j['group'], j['game'])].append(j)
        jobs = []
        for v in by.values():
            idx = np.linspace(0, len(v) - 1, min(per, len(v))).round().astype(int)
            jobs += [v[i] for i in sorted(set(idx))]
    done = set()
    if os.path.exists(a[1]):
        done = {json.loads(l)['file'] for l in open(a[1])}
    jobs = [j for j in jobs if j['file'] not in done]
    print(len(jobs), 'jobs', flush=True)
    with open(a[1], 'a') as out, ProcessPoolExecutor(nj) as ex:
        for i, r in enumerate(ex.map(run, jobs, chunksize=4)):
            out.write(json.dumps(r) + '\n')
            if i % 100 == 0:
                out.flush(); print(i, flush=True)


if __name__ == '__main__':
    main()
