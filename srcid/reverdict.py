"""Apply the harmonics guard (deep.MIN_HARM) to stored deep results of pitched SBM samples: a copy whose shared
band with SBM's sample holds fewer than MIN_HARM harmonics cannot show same-recording evidence (control:
deep/puretone_ctrl*.json), so its verdict becomes 'inconclusive'.  The old verdict is kept as verdict_raw.
Idempotent.  usage: python3 reverdict.py <pool.jsonl> ..."""
import sys, json, os, shutil
sys.path.insert(0, '.')
import deep
INFO = json.load(open('sbm/info.json'))
for f in sys.argv[1:]:
    rows = [json.loads(l) for l in open(f)]; n = 0
    for r in rows:
        t = r.get('target')
        if t is None or INFO[t]['voiced'] <= 0.5 or 'common_band_hz' not in r: continue
        hib = round(r['common_band_hz'] / INFO[t]['f0'], 2); r['harm_in_band'] = hib
        v = r.get('verdict_raw', r.get('verdict', ''))
        if hib < deep.MIN_HARM and not v.startswith('different'):
            cov = '' if r.get('cover', 1) >= 0.9 else ' (candidate covers %d%% of the sample)' % (r['cover'] * 100)
            r['verdict_raw'] = v; r['verdict'] = 'inconclusive: only %.1f harmonics survive in the shared band' % hib + cov; n += 1
    if not os.path.exists(f + '.bak_preguard'): shutil.copy(f, f + '.bak_preguard')
    tmp = f + '.tmp'
    with open(tmp, 'w') as o:
        for r in rows: o.write(json.dumps(r, default=float) + '\n')
    os.replace(tmp, f); print(f, len(rows), 'rows,', n, 'set inconclusive')
