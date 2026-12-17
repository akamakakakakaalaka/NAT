"""Download freely distributed SoundFonts one at a time, score every new sample against the 81 targets,
keep only hit metadata, delete the download.
usage: python3 sf2_mass.py <select.json> <outdir>
select.json: [{id, name, author, license, tags, url}] in priority order.
outdir gets hits.jsonl, done.jsonl, seen.txt (md5 of every sample already scored, so shared samples are scored once)."""
import os, sys, json, time, hashlib, struct, subprocess, zipfile, threading, queue, io, numpy as np
S = os.environ.get('SRCID_DIR', '.'); sys.path.insert(0, S); sys.path.insert(0, S + '/../ms')
import sf2
from concurrent.futures import ProcessPoolExecutor
SEL = json.load(open(sys.argv[1])); OUT = sys.argv[2]; DL = OUT + '/dl'
import shutil
if DL.endswith('/dl'): shutil.rmtree(DL, ignore_errors=True)   # leftovers of an interrupted run
os.makedirs(DL, exist_ok=True)
MAXB = int(os.environ.get('SF_MAXB', 600 << 20)); NW = int(os.environ.get('SF_NW', 2)); PAUSE = float(os.environ.get('SF_PAUSE', 3))
CAP = 1 << 17
done = set()
if os.path.exists(OUT + '/done.jsonl'):
    for l in open(OUT + '/done.jsonl'):
        try: done.add(json.loads(l)['id'])
        except Exception: pass
def load_seen():
    # seen.txt keeps hashes of fonts that finished; hashes of a font interrupted mid-scan are dropped so it is redone fully
    if not os.path.exists(OUT + '/seen.txt'): return set()
    L = open(OUT + '/seen.txt').read().split('\n'); L = [l for l in L if l]
    if L and '\t' not in L[0]:   # old format: trim to the hashes counted by finished fonts
        keepn = 0
        for l in open(OUT + '/done.jsonl'):
            for f in json.loads(l).get('files', []): keepn += f.get('new', 0)
        L = ['old\t' + h for h in L[:keepn]]
        open(OUT + '/seen.txt', 'w').write(''.join(l + '\n' for l in L))
    return {l.split('\t')[1] for l in L if l.split('\t')[0] == 'old' or l.split('\t')[0] in done}
seen = load_seen()

def fetch(a):
    """download one artifact into its own empty dir; return list of soundfont paths (or error string)"""
    d = f'{DL}/' + hashlib.md5(str(a['id']).encode()).hexdigest()[:16]; os.makedirs(d, exist_ok=True); f = d + '/file.bin'
    r = subprocess.run(['curl', '-sL', '-f', '-m', '2400', '--max-filesize', str(MAXB), '-o', f, a['url']], capture_output=True)
    if r.returncode or not os.path.exists(f): return d, f'curl {r.returncode}'
    with open(f, 'rb') as h: mg = h.read(12)
    paths = []
    if mg[:4] == b'RIFF' and mg[8:12] == b'sfbk': paths = [f]
    elif mg[:2] == b'PK':
        try:
            z = zipfile.ZipFile(f); tot = 0
            for i, m in enumerate(z.infolist()):
                if m.is_dir() or not m.filename.lower().endswith(('.sf2', '.sf3')): continue
                tot += m.file_size
                if tot > 2 * MAXB: break
                p = f'{d}/m{i}.sf2'
                with z.open(m) as src, open(p, 'wb') as dst:
                    while True:
                        c = src.read(1 << 20)
                        if not c: break
                        dst.write(c)
                paths.append((p, m.filename))
            z.close()
        except Exception as e: return d, f'zip {e}'
        os.remove(f)
    elif mg[:6] == b'7z\xbc\xaf\x27\x1c':
        x = d + '/x'; os.makedirs(x, exist_ok=True)
        r = subprocess.run(['7z', 'x', '-y', '-o' + x, f, '-ir!*.sf2', '-ir!*.sf3', '-ir!*.SF2'], capture_output=True)
        os.remove(f)
        for root, _, fs in os.walk(x):
            for n in fs:
                if os.path.islink(os.path.join(root, n)): continue
                paths.append((os.path.join(root, n), os.path.relpath(os.path.join(root, n), x)))
    else: return d, 'not sf2/zip/7z: ' + mg[:8].hex()
    if paths and isinstance(paths[0], str): paths = [(paths[0], os.path.basename(a['url']))]
    return d, paths

def prefetch(q):
    for a in SEL:
        if a['id'] in done: continue
        t = time.time(); d, p = fetch(a); q.put((a, d, p, time.time() - t)); time.sleep(PAUSE)
    q.put(None)

def items_of(path):
    """(name, int16 or float array) for each distinct sample; SF3 samples are Ogg Vorbis and get decoded"""
    d = sf2.read(path)
    ver = d['info'].get(b'ifil', b'\2\0'); major = struct.unpack_from('<H', ver, 0)[0] if len(ver) >= 2 else 2
    raw = d['smpl'].tobytes() if major >= 3 else None
    k0 = set(); out = []; use = {}
    try:
        for p in sf2.presets(d):
            for ins in p['insts']:
                for z in ins['zones']:
                    u = use.setdefault(z['sample'], [])
                    if len(u) < 6: u.append(f"{p['bank']}:{p['prog']} {p['name'].strip()} / {ins['inst'].strip()} {z['kr'][0]}-{z['kr'][1]}")
    except Exception: pass
    for si, s in enumerate(d['shdr']):
        if s['name'] == 'EOS' or (s['start'], s['end']) in k0 or s['end'] - s['start'] < 64: continue
        k0.add((s['start'], s['end']))
        if major >= 3:
            import soundfile
            try: x, sr = soundfile.read(io.BytesIO(raw[s['start']:s['end']]), dtype='float32')
            except Exception: continue
            if x.ndim > 1: x = x[:, 0]
            x = (np.clip(x[:CAP], -1, 1) * 32767).astype(np.int16); rate = sr
        else: x = np.asarray(d['smpl'][s['start']:min(s['end'], s['start'] + CAP)]); rate = s['rate']
        if len(x) < 64 or not np.any(x): continue
        out.append((s['name'].strip(), x, rate, s['end'] - s['start'], use.get(si, [])))
    return out

def job(it):
    import match_fast
    n, x, rate, full = it[:4]
    r = match_fast.score(x.astype(np.float32) / 32768)
    return [dict(sample=n, n=full, rate=rate, target=t, score=round(v[0], 4), stretch=round(float(v[1]), 5), offset=int(v[2])) for t, v in r.items() if len(v) == 4 and v[0] >= 0.7]

if __name__ == '__main__':
    q = queue.Queue(1); threading.Thread(target=prefetch, args=(q,), daemon=True).start()
    fh = open(OUT + '/hits.jsonl', 'a'); fd = open(OUT + '/done.jsonl', 'a'); fs = open(OUT + '/seen.txt', 'a')
    while True:
        e = q.get()
        if e is None: break
        a, d, paths, dt = e; t = time.time(); rec = dict(id=a['id'], name=a['name'], fetch_s=round(dt, 1)); pend = []
        if isinstance(paths, str): rec['error'] = paths
        else:
            rec['files'] = []
            for p, fn in paths:
                try: its = items_of(p)
                except Exception as ex: rec['files'].append(dict(file=fn, error=str(ex)[:200])); continue
                new = []
                for it in its:
                    h = hashlib.md5(it[1].tobytes()).hexdigest()
                    if h in seen: continue
                    seen.add(h); pend.append(h); new.append(it)
                nh = 0; keep = {}; uses = {}; kid = set()
                if new:
                    with ProcessPoolExecutor(NW) as ex:
                        for it, hs in zip(new, ex.map(job, new, chunksize=4)):
                            for h in hs:
                                h.update(aid=a['id'], file=fn); fh.write(json.dumps(h) + '\n'); nh += 1
                                if h['score'] >= 0.75 and id(it) not in kid: kid.add(id(it)); keep[f"{len(keep)}|{it[0]}|{it[3]}|{it[2]}"] = it[1]; uses[it[0]] = it[4]
                if keep:   # the hit samples themselves (small), so they can be deep-checked after the font is deleted
                    os.makedirs(OUT + '/smp', exist_ok=True)
                    np.savez_compressed(OUT + '/smp/' + hashlib.md5((str(a['id']) + fn).encode()).hexdigest() + '.npz',
                                        meta=np.array(json.dumps(dict(aid=a['id'], file=fn, keys=list(keep), uses=uses))), **{f's{i}': v for i, v in enumerate(keep.values())})
                fh.flush()
                rec['files'].append(dict(file=fn, samples=len(its), new=len(new), hits=nh))
        rec['scan_s'] = round(time.time() - t, 1)
        subprocess.run(['rm', '-rf', '--', d])
        fd.write(json.dumps(rec) + '\n'); fd.flush()
        fs.write(''.join(f"{a['id']}\t{h}\n" for h in pend)); fs.flush()
        print(json.dumps(rec)[:300], flush=True)
    print('SF_MASS_DONE', flush=True)
