"""Per-sample pitch-class correction against the original audio (as port/gun_arr/tune.py), for the transcripts of
transcribe_all.py (listed and unlisted songs). A sample's notes are scored against the chroma of the original
render under each of the 12 shifts, summed over every song using it; a clear winner other than +-5 (a part also
correlates with the key a fourth / fifth away) is kept.
usage: tune_all.py <trans dir> <out sample_shift.json>"""
import sys, os, glob, json, pickle, subprocess, collections, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kceo_rip')); sys.path.insert(0, os.path.join(HERE, '..', 'gun_arr'))
import importlib.util
_spec = importlib.util.spec_from_file_location('gun_render', os.path.join(HERE, '..', 'gun_arr', 'render.py'))
R = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R)
import probe


def one(args):
    set_dir, lib, s, tmp = args
    N = [n for n in s['notes'] if n['kind'] == 'pcm' and n['midi'] is not None]
    if len(N) < 20: return {}
    os.makedirs(tmp, exist_ok=True)
    mg = s['minigsf'] and os.path.join(set_dir, os.path.basename(s['minigsf']))
    if mg is None:
        link = os.path.join(tmp, lib)
        if not os.path.exists(link): os.symlink(os.path.realpath(os.path.join(set_dir, lib)), link)
        mg = os.path.join(tmp, f"s{s['song_id']}.minigsf")
        probe.write_psf(mg, lib, s['patch'], s['song_id'].to_bytes(2, 'little') + b'\0' * (s['width'] - 2))
    wav = os.path.join(tmp, f"t{s['song_id']}.wav"); hop = 2048
    subprocess.run([R.G2W, mg, wav, str(R.SR), str(min(60, s['seconds'] + 2)), '0'], check=True, stdout=subprocess.DEVNULL)
    C = R.chroma(R.rd(wav), hop=hop); os.remove(wav)
    nf = C.shape[1]; by = collections.defaultdict(lambda: np.zeros((12, nf)))
    for n in N:
        a = int(n['f0'] * R.SR / R.FPS / hop); b = int(n['f1'] * R.SR / R.FPS / hop) + 1
        if a < nf: by[n['wave']][int(round(n['midi'])) % 12, a:min(b, nf)] += 1
    out = {}
    for w, A in by.items():
        if len(set(int(round(n['midi'])) for n in N if n['wave'] == w)) < 3: continue
        A = A - A.mean(0, keepdims=True); act = np.abs(A).sum(0) > 0
        out[w] = ([float((np.roll(A, k, 0)[:, act] * C[:, act]).sum()) for k in range(12)], int(act.sum()))
    return out


def main(tdir, outp):
    res = {}
    for pk in sorted(glob.glob(os.path.join(tdir, '*.pkl'))):
        G = pickle.load(open(pk, 'rb')); game = G['game']
        tmp = tempfile.mkdtemp(prefix='tune')
        with ProcessPoolExecutor(4) as pool:
            parts = list(pool.map(one, [(G['set_dir'], G['lib'], s, os.path.join(tmp, str(k % 4))) for k, s in enumerate(G['songs'])]))
        score = collections.defaultdict(lambda: np.zeros(12)); cnt = collections.Counter()
        for p in parts:
            for w, (sc, c) in p.items(): score[w] += sc; cnt[w] += c
        for w, sc in score.items():
            k = int(np.argmax(sc)); k = k - 12 if k > 6 else k
            margin = float((sc.max() - sc[0]) / (np.abs(sc).max() + 1e-9))
            if k != 0 and abs(k) != 5 and margin > 0.2 and cnt[w] > 40:
                res[f'{game}:{w:08x}'] = k
        print(game, 'shifted', sum(1 for k in res if k.startswith(game + ':')), 'of', len(score), flush=True)
    json.dump(res, open(outp, 'w'), indent=1)


if __name__ == '__main__':
    main(*sys.argv[1:3])
