#!/usr/bin/env python3
"""Compare a driver's profile (default: the Natsume driver) with every MP2000 game.

usage: compare.py <features.jsonl> <outdir> [--min-tracks 5] [--target GROUP] [--label NAME] [--entries N]
--target is the "group" value of the target tracks in features.jsonl, --label its display name.
Writes outdir/ranking.csv, outdir/stats.csv, outdir/report.md
"""
import json, os, sys, math
import numpy as np

GROUPS = {
    'loudness & dynamics': ['rms_dbfs', 'peak_dbfs', 'crest_db', 'loudness_range_db', 'silence_frac'],
    'spectrum & timbre': ['centroid_hz', 'centroid_std_hz', 'bandwidth_hz', 'rolloff85_hz', 'flatness', 'zcr', 'chroma_clarity',
                          'band_0_150', 'band_150_600', 'band_600_2400', 'band_2400_6000', 'band_6000_10000', 'band_10000_16384']
                         + [f'mfcc{i}' for i in range(1, 14)],
    'stereo image': ['stereo_corr', 'side_mid_db'],
    'rhythm & length': ['onset_rate', 'tempo_bpm', 'length_s'],
    'driver / hardware usage': ['ds_active_frac', 'ds_two_timers_frac', 'ds_split_stereo_frac', 'ds_mono_both_sides_frac',
                                'ds_vol_full_frac', 'ds_rate_hz', 'ds_rate_spread', 'psg1_active_frac', 'psg2_active_frac',
                                'psg3_active_frac', 'psg4_active_frac', 'psg_any_active_frac', 'psg_master_vol', 'bias_resolution'],
}
FEATS = [f for g in GROUPS.values() for f in g]
LABEL = {
    'rms_dbfs': 'RMS level (dBFS)', 'peak_dbfs': 'Peak level (dBFS)', 'crest_db': 'Crest factor (dB)',
    'loudness_range_db': 'Loudness range p95-p10 (dB)', 'silence_frac': 'Silent fraction',
    'centroid_hz': 'Spectral centroid (Hz)', 'centroid_std_hz': 'Centroid variation (Hz)', 'bandwidth_hz': 'Spectral bandwidth (Hz)',
    'rolloff85_hz': '85% rolloff (Hz)', 'flatness': 'Spectral flatness', 'zcr': 'Zero-crossing rate', 'chroma_clarity': 'Chroma clarity',
    'band_0_150': 'Energy < 150 Hz', 'band_150_600': 'Energy 150-600 Hz', 'band_600_2400': 'Energy 600-2400 Hz',
    'band_2400_6000': 'Energy 2.4-6 kHz', 'band_6000_10000': 'Energy 6-10 kHz', 'band_10000_16384': 'Energy > 10 kHz',
    'stereo_corr': 'L/R correlation', 'side_mid_db': 'Side/mid energy (dB)',
    'onset_rate': 'Note onsets per second', 'tempo_bpm': 'Tempo estimate (BPM)', 'length_s': 'Track length tag (s)',
    'ds_active_frac': 'DirectSound active (frames)', 'ds_two_timers_frac': 'FIFOs on two timers', 'ds_split_stereo_frac': 'FIFO A/B split L/R',
    'ds_mono_both_sides_frac': 'FIFO sent to both sides', 'ds_vol_full_frac': 'DirectSound at 100% volume',
    'ds_rate_hz': 'DirectSound sample rate (Hz)', 'ds_rate_spread': 'Sample-rate spread (max/min)',
    'psg1_active_frac': 'PSG square 1 active', 'psg2_active_frac': 'PSG square 2 active', 'psg3_active_frac': 'PSG wave active',
    'psg4_active_frac': 'PSG noise active', 'psg_any_active_frac': 'Any PSG active', 'psg_master_vol': 'PSG master volume',
    'bias_resolution': 'SOUNDBIAS resolution code',
}
for i in range(1, 14): LABEL[f'mfcc{i}'] = f'MFCC {i}'


def main():
    src, outdir = sys.argv[1], sys.argv[2]
    mint = int(sys.argv[sys.argv.index('--min-tracks') + 1]) if '--min-tracks' in sys.argv else 5
    target = sys.argv[sys.argv.index('--target') + 1] if '--target' in sys.argv else 'natsume'
    global TL
    TL = sys.argv[sys.argv.index('--label') + 1] if '--label' in sys.argv else 'Natsume'
    os.makedirs(outdir, exist_ok=True)
    rows = [json.loads(l) for l in open(src)]
    rows = [r for r in rows if 'error' not in r]
    X = np.full((len(rows), len(FEATS)), np.nan)
    for i, r in enumerate(rows):
        for j, f in enumerate(FEATS):
            v = r.get(f)
            if v is not None and not (isinstance(v, float) and math.isnan(v)): X[i, j] = v
    # tracks with no DirectSound activity have no FIFO stats: those fractions are 0, the rate is imputed
    for f in ['ds_two_timers_frac', 'ds_split_stereo_frac', 'ds_mono_both_sides_frac', 'ds_vol_full_frac']:
        j = FEATS.index(f); X[np.isnan(X[:, j]), j] = 0.0
    raw = X.copy()
    med = np.nanmedian(X, axis=0)
    for j in range(len(FEATS)): X[np.isnan(X[:, j]), j] = med[j]
    mu, sd = X.mean(0), X.std(0); sd[sd == 0] = 1
    Z = (X - mu) / sd
    grp = np.array([r['group'] for r in rows]); game = np.array([r['game'] for r in rows])
    nat = grp == target; mp = grp == 'mp2000'
    gidx = {g: [FEATS.index(f) for f in fs] for g, fs in GROUPS.items()}

    def gdist(a, b):
        d = {g: float(np.sqrt(np.mean((a[ix] - b[ix]) ** 2))) for g, ix in gidx.items()}
        d['overall'] = float(np.mean(list(d.values())))
        return d

    prof_track = Z[nat].mean(0)                                     # every Natsume track equally
    natgames = sorted(set(game[nat]))
    prof_game = np.mean([Z[nat & (game == g)].mean(0) for g in natgames], axis=0)   # every Natsume game equally
    games = sorted(set(game[mp]))
    res = []
    for g in games:
        m = mp & (game == g)
        if m.sum() < mint: continue
        p = Z[m].mean(0)
        d = gdist(p, prof_track); d2 = gdist(p, prof_game)
        res.append(dict(game=g, tracks=int(m.sum()), **{f'd_{k}': v for k, v in d.items()}, d_overall_gameweighted=d2['overall']))
    # nearest-neighbour vote: closest MP2000 track to each Natsume track (group-weighted distance)
    Zm = Z[mp]; gm = game[mp]
    W = np.zeros(len(FEATS))
    for g, ix in gidx.items(): W[ix] = 1.0 / (len(gidx) * len(ix))
    votes = {}
    for z in Z[nat]:
        dd = (((Zm - z) ** 2) * W).sum(1)
        win = str(gm[int(np.argmin(dd))]); votes[win] = votes.get(win, 0) + 1
    for r in res: r['nn_votes'] = votes.get(r['game'], 0)
    res.sort(key=lambda r: r['d_overall'])
    for i, r in enumerate(res, 1): r['rank'] = i
    rk_gw = {r['game']: i for i, r in enumerate(sorted(res, key=lambda r: r['d_overall_gameweighted']), 1)}
    for r in res: r['rank_gameweighted'] = rk_gw[r['game']]
    with open(os.path.join(outdir, 'ranking.csv'), 'w') as o:
        cols = ['rank', 'game', 'tracks', 'd_overall'] + [f'd_{g}' for g in GROUPS] + ['d_overall_gameweighted', 'rank_gameweighted', 'nn_votes']
        o.write(','.join(cols) + '\n')
        for r in res:
            o.write(','.join(('"%s"' % r[c].replace('"', "'")) if c == 'game' else (f'{r[c]:.4f}' if isinstance(r[c], float) else str(r[c])) for c in cols) + '\n')
    # raw averages
    top = res[0]['game']
    def avg(mask): return np.nanmean(raw[mask], axis=0)
    A_nat, A_mp, A_top = avg(nat), avg(mp), avg(mp & (game == top))
    with open(os.path.join(outdir, 'stats.csv'), 'w') as o:
        o.write('group,stat,natsume_mean,mp2000_mean,closest_game_mean,natsume_z_vs_all\n')
        for g, fs in GROUPS.items():
            for f in fs:
                j = FEATS.index(f)
                o.write(f'"{g}","{LABEL[f]}",{A_nat[j]:.4f},{A_mp[j]:.4f},{A_top[j]:.4f},{prof_track[j]:.3f}\n')
    json.dump({'n_tracks_natsume': int(nat.sum()), 'n_tracks_mp2000': int(mp.sum()), 'n_games_ranked': len(res),
               'natsume_games': natgames, 'top': res[:25], 'votes': sorted(votes.items(), key=lambda x: -x[1])[:15]},
              open(os.path.join(outdir, 'summary.json'), 'w'), indent=1)
    # closest MP2000 game for each Natsume game
    per_nat = []
    for ng in natgames:
        p = Z[nat & (game == ng)].mean(0)
        best = min(((gdist(Z[mp & (game == g)].mean(0), p)['overall'], g) for g in [r['game'] for r in res]))
        per_nat.append((ng, best[1], best[0]))
    write_report(outdir, res, votes, per_nat, A_nat, A_mp, A_top, prof_track, top, int(nat.sum()), int(mp.sum()))
    # per-group winners
    print(f'{TL} tracks {nat.sum()}  MP2000 tracks {mp.sum()}  MP2000 games ranked {len(res)}')
    print(f'Top 15 overall (track-weighted {TL} profile):')
    for r in res[:15]:
        print(f"{r['rank']:3d} {r['game'][:60]:60s} n={r['tracks']:2d} d={r['d_overall']:.3f}  gw-rank={r['rank_gameweighted']:3d}  nn={r['nn_votes']}  " +
              ' '.join(f"{k[:4]}={r['d_' + k]:.2f}" for k in GROUPS))
    for g in GROUPS:
        b = sorted(res, key=lambda r: r['d_' + g])[:3]
        print(f'closest by {g}:', '; '.join(f"{x['game'][:40]} ({x['d_' + g]:.2f})" for x in b))
    print('nearest-neighbour votes:', sorted(votes.items(), key=lambda x: -x[1])[:8])


TL = 'Natsume'


def short(g):
    import re
    return re.sub(r'\s*\(\d{4}.*$', '', g)


def write_report(outdir, res, votes, per_nat, A_nat, A_mp, A_top, prof, top, nn, nm):
    L = []
    L.append(f'# Which MP2000 game sounds most like the {TL} driver?\n')
    L.append(f'{nn} {TL}-driver tracks ({len(per_nat)} entries) vs {nm} tracks from {len(res)} MP2000 games on gsf.joshw.info '
             '(MP2000 identified by the `Smsh` engine signature in each GSF lib; up to 12 BGM tracks per game, '
             'first 20 s of music each, rendered on the mGBA core at 32768 Hz).\n')
    L.append('Every statistic is z-scored over all tracks; the distance is the RMS z-difference within each group, '
             'and the overall distance is the mean of the five group distances (each group weighted equally). '
             f'The {TL} profile is the mean of every {TL} track; "game-weighted rank" uses each {TL} game equally instead. '
             f'"NN votes" = how many {TL} tracks have their single nearest MP2000 track in that game.\n')
    L.append('## Closest MP2000 games\n')
    L.append('| # | Game | Tracks | Overall | Loudness | Spectrum/timbre | Stereo | Rhythm/length | Driver/hardware | Game-weighted rank | NN votes |')
    L.append('|---|---|---|---|---|---|---|---|---|---|---|')
    for r in res[:20]:
        L.append(f"| {r['rank']} | {short(r['game'])} | {r['tracks']} | {r['d_overall']:.3f} | " +
                 ' | '.join(f"{r['d_' + g]:.2f}" for g in GROUPS) + f" | {r['rank_gameweighted']} | {r['nn_votes']} |")
    L.append('\n## Closest by group\n')
    for g in GROUPS:
        b = sorted(res, key=lambda r: r['d_' + g])[:5]
        L.append(f'* **{g}:** ' + '; '.join(f"{short(x['game'])} ({x['d_' + g]:.2f})" for x in b))
    L.append('\n## Most nearest-neighbour votes\n')
    for g, v in sorted(votes.items(), key=lambda x: -x[1])[:10]:
        L.append(f'* {short(g)}: {v}')
    L.append(f'\n## Closest MP2000 game for each {TL} entry\n')
    L.append(f'| {TL} entry | Closest MP2000 game | Distance |')
    L.append('|---|---|---|')
    for ng, g, d in per_nat:
        L.append(f'| {ng} | {short(g)} | {d:.3f} |')
    L.append(f'\n## Every statistic: {TL} average vs MP2000 average vs {short(top)}\n')
    L.append(f'| Group | Statistic | {TL} | All MP2000 | ' + short(top) + f' | {TL} z |')
    L.append('|---|---|---|---|---|---|')
    for g, fs in GROUPS.items():
        for f in fs:
            j = FEATS.index(f)
            L.append(f'| {g} | {LABEL[f]} | {A_nat[j]:.3f} | {A_mp[j]:.3f} | {A_top[j]:.3f} | {prof[j]:+.2f} |')
    open(os.path.join(outdir, 'report.md'), 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
