"""Summarise deep/results.jsonl per target and draw comparison plots for the chosen candidates."""
import json, collections, sys, os, numpy as np, re
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, '.')
INFO = json.load(open('sbm/info.json'))
RANK = {'identical': 4, 'same recording, with differences': 3, 'probably same recording, altered': 2, 'uncertain': 1, 'different recording': 0}
def vr(o): return RANK.get(re.split(r' \(| \[', o['verdict'])[0], 0)
def native_hz(o):   # candidate's own band edge, in Hz of the target's pitch frame
    return o['cand_edge_native'] * INFO[o['target']]['rate'] / 2 / o['stretch']
def closeness(o):   # how close it sounds overall, for ranking different recordings
    return (o['common'] + o['detail_hp']) / 2 + 0.01 * max(o['fir_cv_snr_db'], o.get('env_fit_cv_snr_db', 0)) + 0.2 * (o['env_corr'] or 0)
def game(o):
    p = o['path']; p = re.sub(r'^(Game Mods|VGM Rips)/', '', p); p = re.sub(r'^\w+/./', '', p); p = re.sub(r'^\w+/0-9/', '', p)
    return re.sub(r'\.7z$', '', p)
def pick(rs):
    same = [o for o in rs if vr(o) >= 2]
    out = {}
    if same:
        out['earliest'] = min(same, key=lambda o: (o['date'], -vr(o)))
        out['ear_to_ear'] = max(same, key=lambda o: (vr(o), min(max(o['fir_cv_snr_db'], o.get('env_fit_cv_snr_db', 0)), 30), o['detail']))
        out['fidelity'] = max(same, key=lambda o: (vr(o) >= 3, round(native_hz(o) / 250), o['cand_bits'], o['detail']))
    out['closest'] = max(rs, key=closeness) if rs else None
    return out
def plot(o, fn, title):
    a = np.load(f"deep/arr/{o['arr']}.npz"); t, yq, fit = a['tl'], a['yq'], a['fit']; rate = INFO[o['target']]['rate']
    fig, ax = plt.subplots(4, 1, figsize=(11, 10))
    tt = np.arange(len(t)) / rate * 1000
    ax[0].plot(tt, t, lw=0.7, label='SBM sample'); ax[0].plot(tt, fit, lw=0.7, alpha=0.8, label='candidate (aligned, EQ-fitted)')
    ax[0].plot(tt, t - fit, lw=0.6, color='r', alpha=0.7, label='leftover'); ax[0].legend(fontsize=7); ax[0].set_xlabel('ms'); ax[0].set_title(title, fontsize=9)
    for k, (sig, nm) in enumerate(((t, 'SBM sample'), (yq, 'candidate, same band & bit depth'))):
        ax[k + 1].specgram(sig + 1e-9, NFFT=128 if rate < 8000 else 512, Fs=rate, noverlap=96 if rate < 8000 else 384, cmap='magma', vmin=-110)
        ax[k + 1].set_ylabel('Hz'); ax[k + 1].set_title(nm, fontsize=8)
    g = o.get('gain_curve_db') or []
    ax[3].plot(np.arange(len(g)) * 20, g, label='volume difference (dB, SBM vs candidate)')
    eq = o.get('eq_db') or {}
    ax3 = ax[3].twiny(); ax3.semilogx([float(k) for k in eq], list(eq.values()), 'g.-', label='EQ (dB) vs Hz'); ax3.set_xlabel('Hz (EQ)')
    ax[3].legend(fontsize=7, loc='lower left'); ax3.legend(fontsize=7, loc='lower right'); ax[3].set_xlabel('ms (volume)')
    fig.tight_layout(); fig.savefig(fn, dpi=80); plt.close(fig)
if __name__ == '__main__':
    import deep
    R = [json.loads(l) for l in open('deep/results.jsonl')]; R = [r for r in R if 'verdict' in r]
    for r in R: r['verdict'] = deep.verdict(r)
    by = collections.defaultdict(list)
    for r in R: by[r['target']].append(r)
    os.makedirs('deep/plots', exist_ok=True); summ = {}
    for t in sorted(by):
        rs = by[t]; p = pick(rs); summ[t] = {}
        vc = collections.Counter(re.split(r' \(| \[', o['verdict'])[0] for o in rs)
        print(f"\n## {t} {INFO[t]['name']}  evaluated {len(rs)}  " + ', '.join(f'{k}: {v}' for k, v in vc.most_common()))
        for role in ('earliest', 'ear_to_ear', 'fidelity', 'closest'):
            o = p.get(role)
            if not o: continue
            summ[t][role] = o
            print(f"  {role:10s} {o['date']:10s} {game(o)[:70]:70s} | {o['sample'] or ''}"[:200])
            print(f"             {o['verdict']}; detail={o['detail']} hp={o['detail_hp']} ap={o.get('detail_ap','-')} common={o['common']} "
                  f"fit={o['fir_cv_snr_db']}/{o.get('env_fit_cv_snr_db')}dB env={o['env_corr']} cover={o['cover']} "
                  f"native≈{int(native_hz(o))}Hz bits={o['cand_bits']} group={o['group']['size']}")
            if role in ('earliest', 'ear_to_ear', 'closest'):
                plot(o, f"deep/plots/{t:02d}_{role}.png", f"{t} {INFO[t]['name']} vs {game(o)[:60]} [{o['verdict']}]")
    json.dump({t: {k: v for k, v in d.items()} for t, d in summ.items()}, open('deep/summary.json', 'w'), default=float)
