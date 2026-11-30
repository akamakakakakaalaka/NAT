"""Arrange every MIDI of a collection in the KCE Osaka style for KCEO_GM_v2.sf2 (arrange_v2.py), render the arrangements with
FluidSynth, and zip them (MIDIs + FLACs, each zip under 90 MB). Every Nth file is also rendered as the original
through a reference soundfont (ColomboGMGS2) and scored against the arrangement (chroma similarity, level).
usage: batch_v2.py <collection dir> <out dir> <patterns.json> <KCEO_GM_v2.sf2> <work dir> <reference.sf2> <label>"""
import sys, os, glob, json, subprocess, zipfile, collections
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'gun_arr'))
import arrange_v2
import importlib.util
_spec = importlib.util.spec_from_file_location('gun_render', os.path.join(HERE, '..', 'gun_arr', 'render.py'))
R = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R)
RATE = 32000


def fsynth(sf, mid, wav, secs_cap=900):
    try:
        subprocess.run(['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', '0.5', '-r', str(RATE), '-F', wav,
                        '-o', 'synth.polyphony=256', sf, mid], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=secs_cap)
        return os.path.exists(wav)
    except Exception:
        return False


def one(job):
    src, rel, out, A, M, sf, ref, score = job
    P, MAP, GM, CN = A
    dst_mid = os.path.join(out, 'midi', os.path.splitext(rel)[0] + '.mid')
    dst_flac = os.path.join(out, 'flac', os.path.splitext(rel)[0] + '.flac')
    os.makedirs(os.path.dirname(dst_mid), exist_ok=True); os.makedirs(os.path.dirname(dst_flac), exist_ok=True)
    try:
        info = arrange_v2.arrange(src, dst_mid, P, MAP, GM, CN)
    except Exception as e:
        return rel, dict(error=f'arrange: {e}')
    if not info: return rel, dict(error='no notes')
    wav = dst_flac[:-5] + '.wav'
    if not fsynth(sf, dst_mid, wav): return rel, dict(info, error='render')
    res = dict(info)
    if score:
        rw = wav[:-4] + '_ref.wav'
        if fsynth(ref, src, rw):
            try:
                a, b = R.rd(rw), R.rd(wav)
                sr = R.SR; R.SR = RATE
                res['score'] = R.score(a, b, int(min(60, len(a) / RATE)))
                R.SR = sr
            except Exception as e: res['score_error'] = str(e)
            os.remove(rw)
    subprocess.run(['flac', '-8', '-f', '-s', '-o', dst_flac, wav, '--tag=TITLE=' + os.path.splitext(os.path.basename(rel))[0] + ' (KCEO arrangement)',
                    '--tag=ALBUM=' + os.path.dirname(rel), '--tag=COMMENT=arranged in the style of the KCE Osaka MP2000-variant GBA games; FluidSynth with KCEO_GM_v2.sf2'],
                   check=False)
    os.remove(wav)
    return rel, res


def main(coll, out, ap, sf, W, ref, label):
    cat = json.load(open(os.path.join(W, 'cat', 'catalogue.json')))
    A = (json.load(open(ap)), json.load(open(os.path.join(W, 'map_v2.json'))), json.load(open(os.path.join(os.path.dirname(sf), 'KCEO_GM_v2.json'))),
         {k: v['notes'] for kind in ('pulse', 'wave') for k, v in cat[kind].items()})
    M = None
    files = sorted(f for f in glob.glob(os.path.join(coll, '**', '*'), recursive=True)
                   if f.lower().endswith('.mid') and '__MACOSX' not in f and not os.path.basename(f).startswith('._'))
    jobs = [(f, os.path.relpath(f, coll), out, A, M, sf, ref, k % 6 == 0) for k, f in enumerate(files)]
    with ProcessPoolExecutor(4) as pool: res = dict(pool.map(one, jobs))
    json.dump(res, open(os.path.join(out, f'{label}_report.json'), 'w'), indent=1, default=str)
    # zips: arranged MIDIs together, FLACs in parts under 90 MB
    with zipfile.ZipFile(os.path.join(out, f'{label} - KCEO v2 arrangements (MIDI).zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(glob.glob(os.path.join(out, 'midi', '**', '*.mid'), recursive=True)):
            z.write(f, os.path.relpath(f, os.path.join(out, 'midi')))
    fl = sorted(glob.glob(os.path.join(out, 'flac', '**', '*.flac'), recursive=True)); parts = []; cur = []; size = 0
    for f in fl:
        s = os.path.getsize(f)
        if cur and size + s > 90e6: parts.append(cur); cur = []; size = 0
        cur.append(f); size += s
    if cur: parts.append(cur)
    for i, p in enumerate(parts, 1):
        with zipfile.ZipFile(os.path.join(out, f'{label} - KCEO v2 arrangements (FLAC) part {i}.zip'), 'w', zipfile.ZIP_STORED) as z:
            for f in p: z.write(f, os.path.relpath(f, os.path.join(out, 'flac')))
        for f in p: os.remove(f)
    sc = [r['score'] for r in res.values() if isinstance(r, dict) and 'score' in r]
    err = collections.Counter(r.get('error') for r in res.values() if isinstance(r, dict) and r.get('error'))
    print(label, len(files), 'files,', len(fl), 'rendered,', len(parts), 'FLAC zips; errors', dict(err),
          '; vs reference: sim %.3f baseline %.3f' % (np.mean([s['sim'] for s in sc]), np.mean([s['baseline'] for s in sc])) if sc else '')


if __name__ == '__main__':
    main(*sys.argv[1:8])
