"""Time-resolved agreement: high-passed correlation in 40 ms windows between SBM and the aligned candidate,
plus each window's share of SBM energy. Shows WHERE two copies agree (attack only? whole tail?)."""
import sys, json, numpy as np
sys.path.insert(0, '.'); import deep
INFO = json.load(open('sbm/info.json'))
def seg(o, win_s=0.04, hp=0.15):
    a = np.load(f"deep/arr/{o['arr']}.npz"); t, y = a['tl'], a['yq']; rate = INFO[o['target']]['rate']
    th, yh = deep.highpass(t, hp), deep.highpass(y, hp); w = max(16, int(rate * win_s))
    E = (th ** 2).sum() + 1e-20; out = []
    for i in range(0, len(t) - w // 2, w):
        a_, b_ = th[i:i + w], yh[i:i + w]
        sh = float((a_ ** 2).sum() / E)
        c = float(a_ @ b_ / np.sqrt((a_ @ a_) * (b_ @ b_) + 1e-20))
        lv = 10 * np.log10((b_ @ b_ + 1e-20) / (a_ @ a_ + 1e-20))    # candidate level vs SBM in this window (dB)
        out.append((round(i / rate * 1000), round(sh, 3), round(c, 2), round(lv, 1)))
    return out
def summary(o):
    if 'arr' not in o or not __import__('os').path.exists(f"deep/arr/{o['arr']}.npz"):   # row stored without its aligned arrays
        return dict(attack=None, tail=None, tail_energy=0.0, worst=None)
    s = seg(o)
    att = [c for ms, sh, c, lv in s if ms < 100]
    tail = [(sh, c) for ms, sh, c, lv in s if ms >= 100 and sh > 0.002]
    tc = sum(sh * c for sh, c in tail) / max(sum(sh for sh, c in tail), 1e-9) if tail else None
    return dict(attack=round(float(np.mean(att)), 2) if att else None, tail=round(tc, 2) if tc is not None else None,
                tail_energy=round(sum(sh for sh, c in tail), 3), worst=min(((c, ms) for ms, sh, c, lv in s if sh > 0.01), default=None))
if __name__ == '__main__':
    t = int(sys.argv[1]); R = [json.loads(l) for l in open('deep/results.jsonl')]
    R = [r for r in R if r.get('target') == t and 'verdict' in r]
    R.sort(key=lambda r: (r['date'], -r['detail']))
    for r in R:
        if 'different' in deep.verdict(r) and len(sys.argv) < 3: continue
        print(f"{r['date']:10s} {r['path'][-50:]:50s} {deep.verdict(r)[:24]:24s} hp {r['detail_hp']:.3f}", summary(r))
