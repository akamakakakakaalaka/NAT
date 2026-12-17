"""Deep same-recording check of SoundFont scan hits.
usage: python3 deep_sf2.py <hits.jsonl> <out.jsonl> [--sf2 file.sf2 | --smp dir] [min_score=0.80] [per_target=12]
--sf2: samples are read from that SoundFont (local reference fonts);
--smp: samples come from the npz files sf2_mass.py saved for hits >= 0.75."""
import os, sys, json, glob, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep, segcorr
INFO = json.load(open('sbm/info.json')); TT = {t.i: t for t in match.TARGETS}
hits, out, mode, src = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
smin = float(sys.argv[5]) if len(sys.argv) > 5 else 0.80; per = int(sys.argv[6]) if len(sys.argv) > 6 else 12
done = set()
if os.path.exists(out):
    for l in open(out):
        r = json.loads(l); done.add((r['target'], r.get('aid'), r['file'], r['sample'], r['n']))
H = [json.loads(l) for l in open(hits)]
H = [h for h in H if h['score'] >= smin]
best = {}
for h in H:
    k = (h['target'], h.get('aid'), h.get('file'), h['sample'], h['n'])
    if k not in best or h['score'] > best[k]['score']: best[k] = h
bt = {}
for k, h in sorted(best.items(), key=lambda kv: -kv[1]['score']):
    if k in done: continue
    if len(bt.setdefault(k[0], [])) < per: bt[k[0]].append(h)
P = [h for v in bt.values() for h in v]
print(len(P), 'to check', flush=True)
audio = {}
if mode == '--sf2':
    import sf2
    d = sf2.read(src); idx = {}
    for s in d['shdr']: idx.setdefault((s['name'].strip(), s['end'] - s['start']), s)
    def get(h):
        s = idx.get((h['sample'], h['n']))
        return None if s is None else d['smpl'][s['start']:s['end']].astype(np.float32) / 32768
else:
    for f in glob.glob(src + '/*.npz'):
        z = np.load(f); m = json.loads(str(z['meta']))
        for i, k in enumerate(m['keys']):
            _, name, full, rate = k.split('|', 3)
            audio[(m['aid'], m['file'], name, int(full))] = (f, f's{i}')
    def get(h):
        r = audio.get((h['aid'], h['file'], h['sample'], h['n']))
        if r is None: return None
        return np.load(r[0])[r[1]].astype(np.float32) / 32768
with open(out, 'a') as fo:
    for h in P:
        t = h['target']; x = get(h)
        if x is None: print('noaudio', h['sample']); continue
        f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
        try: o, arrs = deep.compare(TT[t], x, float(h['stretch']), f0)
        except Exception as e: print('ERR', h['sample'], repr(e)[:100], flush=True); continue
        try: o['seg'] = segcorr.summary(o)
        except Exception: pass
        o.update(target=t, aid=h.get('aid'), file=h.get('file', os.path.basename(src)), sample=h['sample'], n=h['n'], scan_score=h['score'])
        fo.write(json.dumps(o, default=float) + '\n'); fo.flush()
        print(t, h['score'], '|', o['verdict'][:44], '|', h.get('aid', ''), h['sample'], flush=True)
