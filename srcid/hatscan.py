"""Targeted re-scan for SBM's open hi-hat (#9) and its tail, the ride (#2), after the Gallop Racer find showed the
regular scan is blind to copies that start a few ms late (it only searched offsets where the copy starts at or before
SBM's sample) and, with the middle window off, to copies shorter than ~0.6 s.
Fixes: zero-pad every candidate in front (copies may start up to PAD native samples late), middle window on, gate 0.5
(noise-like cymbals of other recordings correlate at ~0.3, see hatscan_ctrl in the report).
Archives: every game the VGM Sound Sources sheet credits with a drum kit, hi-hat or cymbal (deep/credit_hits.json),
plus every Tecmo game and every game by Gallop Racer's composers in the corpora.
usage: python3 hatscan.py <workers> [list]   Output: hits_hat.jsonl
Other unpitched targets: SBM_ONLY=10,11,13,17 PERC_GATE=0.55 PERC_OUT=hits_perc2.jsonl PERC_CRED=<regex> PERC_OWN=<regex> PERC_PRODUCT=<regex>"""
import os, sys, json, re
S = os.environ.get('SRCID_DIR', '.'); sys.path.insert(0, S)
os.environ.setdefault('SBM_ONLY', '2,9'); os.environ['SRCID_GATE'] = os.environ.get('PERC_GATE', '0.5'); os.environ['SRCID_MID'] = '1'
TGTS = os.environ['SBM_ONLY'].split(',')
OUT = os.environ.get('PERC_OUT', 'hits_hat.jsonl')
import numpy as np
import match_fast, scanlib
PAD = 1024
match_fast.EARLY = 0.4
_orig = match_fast.score
TT = {T.i: T for T in match_fast.TARGETS}
def phase_exact(xp, T, s):
    """exact score at the chosen stretch, best of 4 sub-sample phases: a cymbal's energy reaches SBM's Nyquist, so a
    half-sample misalignment alone can drop a true copy from 0.91 to 0.6"""
    y4 = match_fast.stretch_exact(xp, 4 * s); best = (0.0, 0)
    for ph in range(4):
        y = y4[ph::4]
        r, o = match_fast.ncc_exact(T.x, y, min(int(0.5 * len(y)) + 1, 4096))
        if r > best[0]: best = (r, o)
    return best
def score_padded(x, *a, **k):
    x = np.asarray(x, float); xp = np.r_[np.zeros(PAD), x - x.mean()]
    out = _orig(xp, *a, **k)
    for t, v in list(out.items()):
        if v[0] >= 0.4 and v[1] > 0:
            r, o = phase_exact(xp, TT[t], v[1])
            if r > v[0]: out[t] = (r, v[1], o, 'full')
    return out
match_fast.score = score_padded
scanlib.score_samples.__defaults__ = (float(os.environ['SRCID_GATE']),)
import scan_fix
CRED = re.compile(os.environ.get('PERC_CRED', r'hat|hh\b|cymbal|ride|crash|kit|drum ?set|standard|rhythm|percussion|\bset\b'), re.I)
PROD = re.compile(os.environ.get('PERC_PRODUCT', ''), re.I)   # optional: only credits of these products
OWN = re.compile(os.environ.get('PERC_OWN', r'tecmo|gallop|hanaoka|okuda'), re.I)
def items():
    c = json.load(open(S + '/deep/credit_hits.json'))
    want = set()
    for t in TGTS:
        for r in c['rows'].get(t, []):
            if CRED.search(' '.join([r['path'], r['program'], r['notes']])) and PROD.search(r.get('product', '')): want.add(r['archive'])
    key = lambda a: ('usf/' + a[2]['path']) if a[1] == 'n64' else a[2]['path']
    out = []
    for a in scan_fix.item_list('9999'):
        k = key(a)
        if k in want or OWN.search(k): out.append(a)
    return out, key
if __name__ == '__main__':
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    its, key = items()
    out = S + '/' + OUT; done = set()
    if os.path.exists(out): done = {json.loads(l)['_path'] for l in open(out)}
    todo = [a for a in its if key(a) not in done]
    import collections, time
    print(len(its), 'items', dict(collections.Counter(k for _, k, _ in its)), len(todo), 'to do', flush=True)
    if len(sys.argv) > 2:
        for a in todo: print(a[0], a[1], key(a))
        sys.exit()
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(W) as ex, open(out, 'a') as f:
        for k, r in enumerate(ex.map(scan_fix.job, todo, chunksize=1)):
            f.write(json.dumps(r, default=int) + '\n'); f.flush()
            h = [x for x in r.get('hits', []) if x['score'] >= float(os.environ['SRCID_GATE'])]
            if h: print('HIT', r['_path'][-70:], [(x['target'], x['score'], x.get('sample')) for x in h][:4], flush=True)
            if k % 50 == 0: print(k, len(todo), time.strftime('%H:%M:%S'), flush=True)
