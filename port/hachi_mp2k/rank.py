#!/usr/bin/env python3
"""Rank MP2000 games by how closely their sound-hardware use matches a target game.

usage: rank.py target.jsonl target_game mp2000.jsonl [N]
Each game's songs (hwprofile.py records) are averaged.  The distance is the root mean square of
per-feature differences, each divided by a scale that means "clearly different" for that feature.
Features that only one driver family can have (FIFO B on timer 1, timer reloads changing mid-song)
are reported but not scored: no MP2000 game could match them.
"""
import json, sys, math, collections

SCALE = {}
for i in range(1, 5):
    SCALE[f'psg{i}_use'] = 0.15; SCALE[f'psg{i}_level'] = 0.15; SCALE[f'psg{i}_side'] = 0.15
for sq in ('sq1', 'sq2'):
    for d in (12, 25, 50, 75): SCALE[f'{sq}_duty{d}'] = 0.25
SCALE.update(sq1_sweep=0.15, noise_7bit=0.25, noise_clocks=2.0, wave_changes_s=1.0,
             fifoA_use=0.15, fifoA_level=0.03, fifoB_use=0.15, fifoB_level=0.03,
             fifoA_centre=0.15, fifoB_centre=0.15, pcm_rate_log2=0.25)
STRUCTURAL = ('fifoB_timer1', 'timers', 'timer_changes_s', 'fifoA_full', 'fifoB_full', 'psg_master', 'psg_lr_vol', 'bias_res')


def load(path, keep=None):
    g = collections.defaultdict(list)
    for l in open(path):
        r = json.loads(l)
        if 'error' in r or (keep and r['game'] != keep): continue
        g[r['game']].append(r)
    return {k: {f: sum(x[f] for x in v) / len(v) for f in list(SCALE) + list(STRUCTURAL)} | {'n': len(v)}
            for k, v in g.items()}


def dist(a, b):
    d = {f: (a[f] - b[f]) / s for f, s in SCALE.items()}
    return math.sqrt(sum(x * x for x in d.values()) / len(d)), d


def main():
    tgt = load(sys.argv[1], sys.argv[2])[sys.argv[2]]
    games = load(sys.argv[3])
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 15
    rows = sorted((dist(tgt, g)[0], k) for k, g in games.items())
    print(f'{len(games)} MP2000 games; target {sys.argv[2]} ({tgt["n"]} songs)')
    for s, k in rows[:n]:
        _, d = dist(tgt, games[k])
        worst = sorted(d, key=lambda f: -abs(d[f]))[:3]
        print(f'{s:6.3f}  {k[:70]:70s}  worst: ' + ', '.join(f'{f} {games[k][f]:.2f} vs {tgt[f]:.2f}' for f in worst))
    json.dump({'target': tgt, 'ranking': [{'game': k, 'distance': s, 'features': games[k]} for s, k in rows]},
              open('ranking.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
