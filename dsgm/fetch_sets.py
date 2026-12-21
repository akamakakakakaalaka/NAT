"""Download 2SF / NCSF sets from 2sf.joshw.info, rip their SDATs (rip.load_set) and keep only what the rest of the
pipeline needs: <out>/<slug>/sdat_<n>.sdat and <out>/<slug>/tracks.json. The 7z and the extracted minis are deleted.
For NCSF sets the SDAT *is* the lib's program section (that is the "NCSF -> SDAT" conversion); for 2SF sets the
SDAT is cut out of the rebuilt ROM image.
usage: fetch_sets.py <catalog.json> <titles.json (list of catalog paths)> <out dir> [workers]"""
import sys, os, json, re, subprocess, tempfile, shutil, hashlib
import concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def slug(path):
    s = re.sub(r'[^A-Za-z0-9]+', '_', os.path.basename(path).rsplit('.', 1)[0]).strip('_')
    return s[:80] + '_' + hashlib.sha1(path.encode()).hexdigest()[:6]


def one(ent, outdir):
    import rip, sdatplay
    d = os.path.join(outdir, slug(ent['path']))
    if os.path.exists(os.path.join(d, 'tracks.json')) or os.path.exists(os.path.join(d, 'nosdat.json')): return 'have'
    work = tempfile.mkdtemp(prefix='fs', dir=os.environ.get('FS_TMP'))
    try:
        arc = os.path.join(work, 'set.7z')
        for k in range(4):
            r = subprocess.run(['curl', '-sfL', '--retry', '3', '-o', arc, ent['href']])
            if r.returncode == 0: break
        else: return 'download failed'
        x = os.path.join(work, 'x'); os.makedirs(x)
        r = subprocess.run(['7z', 'x', '-y', '-o' + x, arc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if r.returncode != 0: return '7z failed'
        tracks, sdats = rip.load_set(x)
        if not tracks:
            exts = {}
            for root, _, fs in os.walk(x):
                for f in fs:
                    e = f.rsplit('.', 1)[-1].lower() if '.' in f else '?'
                    if e not in ('m3u', 'txt', 'nfo', 'jpg', 'png'): exts[e] = exts.get(e, 0) + 1
            kinds = ', '.join(f'{n} .{e}' for e, n in sorted(exts.items(), key=lambda z: -z[1])[:4])
            if exts and not any(e.startswith(('2sf', 'mini2sf', 'ncsf', 'minincsf')) for e in exts):
                why = f'no 2SF/NCSF in the set, only streamed or non-Nitro audio ({kinds}): no SDAT instruments to extract'
            else:
                why = rip.NOSDAT.get(x, f'2SF/NCSF set without a readable SDAT ({kinds})')
            os.makedirs(d, exist_ok=True)
            json.dump(dict(path=ent['path'], title=ent['title'], fmt=ent['fmt'], nosdat=why), open(os.path.join(d, 'nosdat.json'), 'w'))
            return 'no SDAT: ' + why[:120]
        os.makedirs(d, exist_ok=True)
        keys = {}
        for i, (k, b) in enumerate(sdats.items()):
            fn = f'sdat_{i}.sdat'; open(os.path.join(d, fn), 'wb').write(b); keys[k] = fn
            try:
                sd = sdatplay.load_sdat(b); nseq = len(sd.sequences)
            except Exception: nseq = None
            keys[k + '#n'] = nseq
        for t in tracks: t['sdat_file'] = keys[t['sdat']]
        json.dump(dict(path=ent['path'], title=ent['title'], fmt=ent['fmt'], tracks=tracks,
                       sdats={v: keys[k + '#n'] for k, v in keys.items() if not k.endswith('#n')}),
                  open(os.path.join(d, 'tracks.json'), 'w'), indent=0)
        return f'{len(tracks)} tracks {len(sdats)} sdat'
    except Exception as e:
        return 'ERROR ' + str(e)[:150]
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(catp, selp, outdir, workers=4):
    cat = {x['path']: x for x in json.load(open(catp))}
    sel = json.load(open(selp)); os.makedirs(outdir, exist_ok=True)
    ents = [cat[p] for p in sel if p in cat]
    with cf.ProcessPoolExecutor(workers) as ex:
        futs = {ex.submit(one, e, outdir): e for e in ents}
        for i, f in enumerate(cf.as_completed(futs)):
            e = futs[f]
            try: r = f.result()
            except Exception as ex_: r = 'CRASH ' + str(ex_)[:100]
            print(i + 1, '/', len(ents), e['title'][:60], '->', r, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 4)
