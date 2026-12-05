"""Re-scan with the polarity-fixed matcher (inverted copies are the same recording; the first scans only
accepted positive correlation). Covers everything released up to SBM's release, oldest first, so the
earliest copies surface first. Output: hits_fix.jsonl (same record format as the other hits files, + kind).
usage: python3 scan_fix.py <workers> [cutoff-date]
SKIP_EMPTY=<json list of archive paths> skips archives an earlier scan (same extractors) found empty; workers share
one duplicate-sample filter."""
import os, sys, json, re
S = __import__('os').environ.get('SRCID_DIR', '.'); sys.path.insert(0, S)
os.environ.setdefault('SRCID_GATE', '0.75'); os.environ.setdefault('SRCID_MID', '0')
import scanlib, scan_mods, scan_vgm, scan_joshw, scan_n64
def item_list(cut):
    out = []
    for i in scan_joshw.items():
        if i['date'] <= cut: out.append((i['date'], 'joshw', i))
    for i in json.load(open(S + '/cat/usf.json')):
        if i['path'].endswith('.7z') and 'zzz_old' not in i['path']:
            d = scan_n64.date(i['path'])
            if d <= cut: out.append((d, 'n64', i))
    vd = {}
    for l in open(S + '/hits_vgm.jsonl'):
        r = json.loads(l); vd[r['_path']] = str((r.get('meta') or {}).get('date') or '')
    for i in scan_vgm.games():
        d = vd.get(i['path']) or ''
        m = re.match(r'(\d{4})(?:[-/.](\d\d))?(?:[-/.](\d\d))?', d)
        d = '-'.join(g for g in m.groups() if g) if m else '9999'
        if d <= cut: out.append((d, 'vgm', i))
    for i in json.load(open(S + '/cat/gamemods.json')):
        m = re.search(r',\s*(\d{4})\)', i['path'])
        d = m.group(1) if m else '9999'
        if d <= cut: out.append((d, 'mods', i))
    out.sort(key=lambda x: x[0])
    return out
def job(a):
    d, kind, i = a
    if kind == 'joshw': r = scan_joshw.job(i)
    elif kind == 'n64': r = scan_n64.one(i)
    elif kind == 'vgm': r = scan_vgm.job(i)
    else: r = scanlib._job((i, scan_mods.extract))
    r['kind'] = kind; r['date'] = d
    return r
class _Seen:
    """duplicate filter shared by all workers (a sample already scored in another worker is not scored again)"""
    def __init__(s, d): s.d = d; s.local = set()
    def __contains__(s, h):
        if h in s.local: return True
        if h in s.d: s.local.add(h); return True
        return False
    def add(s, h): s.local.add(h); s.d[h] = 1
def _init(d): scanlib.SEEN = _Seen(d)
if __name__ == '__main__':
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    cut = sys.argv[2] if len(sys.argv) > 2 else '2004-10-27'
    items = item_list(cut); out = S + '/hits_fix.jsonl'; done = set()
    if os.path.exists(out): done = {json.loads(l)['_path'] for l in open(out)}
    key = lambda a: ('usf/' + a[2]['path']) if a[1] == 'n64' else a[2]['path']
    skip = set(json.load(open(os.environ['SKIP_EMPTY']))) if os.environ.get('SKIP_EMPTY') else set()
    # archives the identical extractors already found empty (no samples -> no hits) are not fetched again
    todo = [a for a in items if key(a) not in done and key(a) not in skip]
    import collections, time
    print(len(items), 'items', dict(collections.Counter(k for _, k, _ in items)), len(todo), 'to do', flush=True)
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp
    mgr = mp.Manager(); shared = mgr.dict()
    with ProcessPoolExecutor(W, initializer=_init, initargs=(shared,)) as ex, open(out, 'a') as f:
        for k, r in enumerate(ex.map(job, todo, chunksize=2)):
            f.write(json.dumps(r, default=int) + '\n'); f.flush()
            if k % 100 == 0: print(k, len(todo), r.get('date'), time.strftime('%H:%M:%S'), flush=True)
