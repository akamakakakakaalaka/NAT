"""Per game: which parts the PSG bank takes over, how well they fit 2 squares + 1 noise, what is freed,
and how much PSG time is left for GHX-style additions."""
import sys, os, glob, pickle, json, hashlib, collections
import numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classify as C

CAP = 90          # frames a one-shot is assumed to sound at most (no note-off, no next event)


def loop_of(x, blob):
    sm = (x.get('samples') or [{}])[0]
    ls, le = sm.get('loop_start', 0), sm.get('loop_end', 0)
    if blob and 0 <= ls < le <= len(blob) and le - ls < len(blob) and x.get('vib') is not None:
        return (ls, le)
    return None


def song_stats(s, kinds):
    T = max(1, s['frames'])
    act = np.zeros((len(s['events']), T), np.int8)       # kind code per channel per frame: 0 none, 1 pcm, 2 pulse, 3 noise
    code = {'pcm': 1, 'pulse': 2, 'noise': 3}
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
            if not kinds.get(('loop', u)):          # one-shot: about its length at ~16 kHz playback
                end = min(end, e['frame'] + max(2, min(CAP, int(kinds.get(('len', u), 8000) / 16000 * 60) + 1)))
            act[c, e['frame']:end] = code[kd]; notes[kd] += 1
    playing = (act > 0).any(0)
    P = int(playing.sum()) or 1
    sq = (act == 2).sum(0); nz = (act == 3).sum(0); pcm = (act == 1).sum(0)
    tot = (act > 0).sum(0)
    on_sq = np.minimum(sq, 2); on_nz = np.minimum(nz, 1)
    spill = sq - on_sq + nz - on_nz                        # chip-like voices beyond 2 squares + 1 noise stay on PCM
    after = pcm + spill
    m = playing if playing.any() else np.ones(T, bool)
    vt = max(1, int(tot.sum()))
    return dict(frames=T, notes=dict(notes),
                sq_peak=int(sq.max()), nz_peak=int(nz.max()),
                overflow=float((spill > 0)[m].mean()),
                moved_time=float((on_sq + on_nz).sum() / vt), spill_time=float(spill.sum() / vt),
                pcm_peak_before=int(tot.max()), pcm_peak_after=int(after.max()),
                pcm_mean_before=float(tot[m].mean()), pcm_mean_after=float(after[m].mean()),
                sq_free=float((2 - on_sq[m]).mean() / 2), nz_free=float((on_nz[m] == 0).mean()),
                moved_chans=int(sum(1 for c in range(len(act)) if (act[c] > 1).any() and not (act[c] == 1).any())),
                nch=len(s['events']))


def job(path):
    g = pickle.load(open(path, 'rb'))
    inst_kind = {}; smp = {}
    songs = []
    vers = collections.Counter()
    for s in g['songs']:
        kinds = {}
        for u, x in s['inst'].items():
            blob = (x.get('blobs') or [None])[0]
            h = hashlib.md5(bytes(blob)).hexdigest() if blob else None
            lp = loop_of(x, blob)
            if h and h not in smp:
                smp[h] = dict(C.classify(blob, lp, signed=s['ver'] == 2), bytes=len(blob))
            k = smp[h]['kind'] if h else 'pcm'
            kinds[u] = k; kinds[('loop', u)] = bool(lp); kinds[('len', u)] = len(blob) if blob else 8000
            inst_kind[(s.get('iset'), u)] = (k, h)
        st = song_stats(s, kinds); st['name'] = s['name']; st['ver'] = s['ver']
        songs.append(st); vers[s['ver']] += 1
    used = collections.Counter(v[0] for v in inst_kind.values())
    moved_hashes = {v[1] for v in inst_kind.values() if v[0] != 'pcm' and v[1]}
    kept_hashes = {v[1] for v in inst_kind.values() if v[0] == 'pcm' and v[1]}
    allh = {v[1] for v in inst_kind.values() if v[1]}
    freed = sum(smp[h]['bytes'] for h in moved_hashes - kept_hashes)
    total = sum(smp[h]['bytes'] for h in allh)
    duties = collections.Counter(smp[h].get('duty') for h in moved_hashes if smp[h]['kind'] == 'pulse')
    N = collections.Counter()
    for s in songs:
        for k, v in s['notes'].items(): N[k] += v
    fr = np.array([s['frames'] for s in songs]) if songs else np.array([1])
    w = lambda key: float(np.average([s[key] for s in songs], weights=fr)) if songs else 0
    return dict(game=g['game'], songs=len(songs), ver=max(vers) if vers else None,
                instruments=dict(used), samples=len(allh), sample_bytes=total, freed_bytes=freed,
                duties={str(k): v for k, v in duties.items()},
                notes=dict(N), moved_share=(N['pulse'] + N['noise']) / max(1, sum(N.values())),
                fits=float(np.mean([s['overflow'] < 0.01 for s in songs])) if songs else 0,
                moved_time=w('moved_time'), spill_time=w('spill_time'), pcm_peak_after=max([s['pcm_peak_after'] for s in songs] or [0]),
                overflow=w('overflow'), sq_peak=max([s['sq_peak'] for s in songs] or [0]), nz_peak=max([s['nz_peak'] for s in songs] or [0]),
                pcm_mean_before=w('pcm_mean_before'), pcm_mean_after=w('pcm_mean_after'),
                pcm_peak_before=max([s['pcm_peak_before'] for s in songs] or [0]), nch=max([s['nch'] for s in songs] or [0]),
                sq_free=w('sq_free'), nz_free=w('nz_free'),
                song_detail=songs, sample_detail={h: smp[h] for h in allh})


if __name__ == '__main__':
    files = sorted(glob.glob('games/*.pkl'))
    with ProcessPoolExecutor(3) as ex: res = list(ex.map(job, files))
    res = [r for r in res if r['songs']]
    json.dump(res, open('analysis.json', 'w'))
    print(len(res), 'games')
    for r in sorted(res, key=lambda r: -r['moved_time'])[:12]:
        print('%-40s v%s songs %3d inst %s moved %.2f time %.2f fits %.2f sqpk %d nzpk %d pcm %.1f->%.1f freedKB %d/%d sqfree %.2f nzfree %.2f duty %s' % (
            r['game'][:40], r['ver'], r['songs'], r['instruments'], r['moved_share'], r['moved_time'], r['fits'], r['sq_peak'], r['nz_peak'],
            r['pcm_mean_before'], r['pcm_mean_after'], r['freed_bytes'] // 1024, r['sample_bytes'] // 1024, r['sq_free'], r['nz_free'], r['duties']))
