"""Timbre features of many reference soundfonts: fetch (whole file, or a range-request slim copy of a big one),
render every melodic slot and drum kit with FluidSynth (timbre.analyse), keep the features, delete the file.
usage: refrun.py <selection.json> <feature dir> [workers] [--keep] [--old <feature dir v1>]
--old: take the drum-kit features from an earlier run (their windows were right in v1) and render the melodic slots only
selection entries: {coll, name, url, size, kind}"""
import sys, os, json, hashlib, tempfile, shutil, subprocess, traceback, urllib.request, time
import concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf'))
MAX_SLOTS = 700
MAX_KITS = 16


def fetch_whole(url, out):
    for k in range(5):
        r = subprocess.run(['curl', '-sfL', '--retry', '3', '-o', out, url])
        if r.returncode == 0 and os.path.getsize(out) > 1000: return
        time.sleep(3 * (k + 1))
    raise IOError('download failed ' + url)


def one(x, fdir, keep=False, old=None):
    import sf2, sf2slim, timbre
    key = hashlib.sha1(x['url'].encode()).hexdigest()[:12]
    outp = os.path.join(fdir, key + '.json')
    if os.path.exists(outp): return 'have'
    work = tempfile.mkdtemp(prefix='rr', dir=os.environ.get('RR_TMP'))
    try:
        path = os.path.join(work, 'x.sf2')
        how = 'whole'
        if x['url'].startswith('/') and os.path.getsize(x['url']) > 300e6:   # a big local file: slim copy
            how = 'local-slim'; sf2slim.slim(x['url'], path)
        elif x['url'].startswith('/'):                  # a local file (the uploaded DS soundfonts)
            how = 'local'; shutil.copy(x['url'], path)
        elif x['kind'] == 'zipentry' or x['size'] <= 90e6:
            fetch_whole(x['url'], path)
        else:
            how = 'slim'; sf2slim.slim(x['url'], path)
        R = sf2.Reader(path); P = R.presets(); del R
        names = {f'{b}:{p}': n for n, b, p in P}
        slots = sorted({(b, p) for n, b, p in P if b < 128})
        bank0 = [s for s in slots if s[0] == 0]; other = [s for s in slots if s[0] != 0]
        slots = bank0 + other[:max(0, MAX_SLOTS - len(bank0))]
        drums = sorted({p for n, b, p in P if b == 128})[:MAX_KITS]
        prev = os.path.join(old, key + '.json') if old else None
        if prev and os.path.exists(prev):
            pd = json.load(open(prev))
            feats = {k: v for k, v in pd.get('features', {}).items() if k.startswith('drum:')}
            feats.update(timbre.analyse(path, slots, [], work)); how += '+old drums'
        else:
            feats = timbre.analyse(path, slots, drums, work)
        json.dump(dict(coll=x['coll'], name=x['name'], url=x['url'], how=how, names=names, slots=slots, drums=drums,
                       feat_v=timbre.FEAT_V, features=feats), open(outp, 'w'))
        if keep:
            kd = os.path.join(fdir, 'keep'); os.makedirs(kd, exist_ok=True); shutil.copy(path, os.path.join(kd, key + '.sf2'))
        return f'{len(slots)} slots {len(drums)} kits {len(feats)} feats ({how})'
    except Exception as e:
        json.dump(dict(coll=x['coll'], name=x['name'], url=x['url'], error=str(e)[:300]), open(outp + '.err', 'w'))
        return 'ERROR ' + str(e)[:120]
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(selp, fdir, workers=3, keep=False, old=None):
    sel = json.load(open(selp)); os.makedirs(fdir, exist_ok=True)
    with cf.ProcessPoolExecutor(workers) as ex:
        futs = {ex.submit(one, x, fdir, keep, old): x for x in sel}
        for i, f in enumerate(cf.as_completed(futs)):
            x = futs[f]
            try: r = f.result()
            except Exception as e: r = 'CRASH ' + str(e)[:120]
            print(i + 1, '/', len(sel), x['coll'], x['name'][:60], '->', r, flush=True)


if __name__ == '__main__':
    argv = sys.argv[1:]; old = None
    if '--old' in argv: i = argv.index('--old'); old = argv[i + 1]; del argv[i:i + 2]
    a = [v for v in argv if not v.startswith('--')]
    main(a[0], a[1], int(a[2]) if len(a) > 2 else 3, '--keep' in argv, old)
