"""The 117-game analysis again, now with the wave channel: per GHX-A revision class
(1.0-2.0: 32-point waves; 2.1-2.4: 32- or 64-point waves), what moves to 2 squares + wave + noise."""
import sys, os, glob, pickle, json, hashlib, collections
import numpy as np
from concurrent.futures import ProcessPoolExecutor
SP = os.environ.get('WORK', '.')
sys.path.insert(0, SP + '/gpsg'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A, wclass as W
CAP = A.CAP
CODE = {'pcm': 1, 'pulse': 2, 'noise': 3, 'wave': 4}
CAPS = {'pulse': 2, 'noise': 1, 'wave': 1}


def kind_for(k, w64):
    if k in ('wave32',): return 'wave'
    if k == 'wave64': return 'wave' if w64 else 'pcm'
    return k


def song_stats(s, kinds):
    T = max(1, s['frames'])
    act = np.zeros((len(s['events']), T), np.int8)
    ins_cur = [None] * len(s['events']); notes = collections.Counter()
    for c, ev in enumerate(s['events']):
        ev = [e for e in ev if e['note'] is not None]
        for k, e in enumerate(ev):
            if e['note'] == 1: continue
            if e['ins']: ins_cur[c] = e['ins']
            u = ins_cur[c]
            if u is None: continue
            kd = kinds.get(u, 'pcm')
            end = ev[k + 1]['frame'] if k + 1 < len(ev) else T
            if not kinds.get(('loop', u)):
                end = min(end, e['frame'] + max(2, min(CAP, int(kinds.get(('len', u), 8000) / 16000 * 60) + 1)))
            act[c, e['frame']:end] = CODE[kd]; notes[kd] += 1
    playing = (act > 0).any(0); m = playing if playing.any() else np.ones(T, bool)
    tot = (act > 0).sum(0); pcm = (act == 1).sum(0)
    on = {}; spill = np.zeros(T, int)
    for kd, cap in CAPS.items():
        n = (act == CODE[kd]).sum(0); on[kd] = np.minimum(n, cap); spill += n - on[kd]
    after = pcm + spill; vt = max(1, int(tot.sum()))
    moved = sum(on.values())
    return dict(frames=T, notes=dict(notes), overflow=float((spill > 0)[m].mean()),
                moved_time=float(moved.sum() / vt), spill_time=float(spill.sum() / vt),
                wave_time=float(on['wave'].sum() / vt),
                pcm_mean_before=float(tot[m].mean()), pcm_mean_after=float(after[m].mean()),
                pcm_peak_before=int(tot.max()), pcm_peak_after=int(after.max()),
                busy={kd: float((on[kd][m] > 0).mean()) for kd in CAPS})


def job(path):
    g = pickle.load(open(path, 'rb'))
    out = {}
    for mode in ('r10', 'r21'):
        smp = {}; songs = []; inst_kind = {}
        for s in g['songs']:
            kinds = {}
            for u, x in s['inst'].items():
                blob = (x.get('blobs') or [None])[0]
                h = hashlib.md5(bytes(blob)).hexdigest() if blob else None
                lp = A.loop_of(x, blob)
                if h and h not in smp: smp[h] = dict(W.classify(blob, lp, signed=s['ver'] == 2), bytes=len(blob))
                k = kind_for(smp[h]['kind'], mode == 'r21') if h else 'pcm'
                kinds[u] = k; kinds[('loop', u)] = bool(lp); kinds[('len', u)] = len(blob) if blob else 8000
                inst_kind[(s.get('iset'), u)] = (k, h)
            st = song_stats(s, kinds); st['name'] = s['name']; songs.append(st)
        moved_h = {v[1] for v in inst_kind.values() if v[0] != 'pcm' and v[1]}; kept_h = {v[1] for v in inst_kind.values() if v[0] == 'pcm' and v[1]}
        allh = {v[1] for v in inst_kind.values() if v[1]}
        N = collections.Counter()
        for st in songs:
            for k, v in st['notes'].items(): N[k] += v
        fr = np.array([st['frames'] for st in songs]) if songs else np.array([1])
        w = lambda key: float(np.average([st[key] for st in songs], weights=fr)) if songs else 0
        out[mode] = dict(instruments=dict(collections.Counter(v[0] for v in inst_kind.values())), notes=dict(N),
                         moved_share=sum(N[k] for k in ('pulse', 'noise', 'wave')) / max(1, sum(N.values())),
                         fits=float(np.mean([st['overflow'] < 0.01 for st in songs])) if songs else 0,
                         moved_time=w('moved_time'), wave_time=w('wave_time'), spill_time=w('spill_time'), overflow=w('overflow'),
                         pcm_mean_before=w('pcm_mean_before'), pcm_mean_after=w('pcm_mean_after'),
                         freed_bytes=sum(smp[h]['bytes'] for h in moved_h - kept_h), sample_bytes=sum(smp[h]['bytes'] for h in allh),
                         wave_busy=float(np.average([st['busy']['wave'] for st in songs], weights=fr)) if songs else 0,
                         songs_detail=[dict(name=st['name'], moved_time=st['moved_time'], wave_time=st['wave_time'], overflow=st['overflow'], notes=st['notes']) for st in songs])
        out['samples'] = {h: {k: v for k, v in smp[h].items() if k in ('kind', 'w32', 'w64', 'wperiod', 'periodicity', 'pulse', 'duty', 'bytes')} for h in allh}
    return dict(game=g['game'], songs=len(g['songs']), **out)


if __name__ == '__main__':
    files = sorted(glob.glob(SP + '/gpsg/games/*.pkl'))
    with ProcessPoolExecutor(3) as ex: res = list(ex.map(job, files))
    res = [r for r in res if r['songs']]
    json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'analysis4.json'), 'w'))
    print(len(res), 'games')
