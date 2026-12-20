#!/usr/bin/env python3
"""Song lengths for GSF sets without length tags (rips made here from ROMs): render each song's DirectSound output
for SECS seconds and find where it falls silent. A song still sounding at the end is taken as looping background
music and given LONG seconds; one that stops earlier (a jingle) gets the time it stopped.

usage: songlen.py <set dir>... --json lengths.json [--secs 45] [--long 150] [-j 4]
mkjobs.py --lengths lengths.json uses these where a song has no length tag.
"""
import sys, os, json, subprocess, tempfile, glob
import numpy as np
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
G2W = os.path.join(HERE, '..', '..', 'tools', 'gsf2wav')
RATE = 8000


def length(args):
    f, secs, long_ = args
    import soundfile as sf
    with tempfile.TemporaryDirectory(dir=os.environ.get('DRV_TMP')) as td:
        w = os.path.join(td, 'a.wav')
        try:
            subprocess.run([G2W, f, w, str(RATE), str(secs), '0', '--only', 'pcm'], check=True, capture_output=True, timeout=300)
            x, sr = sf.read(w, dtype='float64')
        except Exception as e:
            return f, None
    x = x.mean(1) if x.ndim > 1 else x
    blk = sr // 2
    n = len(x) // blk
    if n < 4: return f, 0.0
    e = (x[:n * blk].reshape(n, blk) ** 2).mean(1)
    db = 10 * np.log10(e + 1e-12)
    on = np.nonzero(db > -55)[0]
    if not len(on): return f, 0.0
    last = (on[-1] + 1) * 0.5
    return f, float(long_ if last >= secs - 2 else last)


def main():
    a = sys.argv[1:]
    def opt(k, d):
        if k in a: i = a.index(k); v = a[i + 1]; del a[i:i + 2]; return v
        return d
    js = opt('--json', None); secs = float(opt('--secs', 45)); long_ = float(opt('--long', 150)); j = int(opt('-j', 4))
    out = json.load(open(js)) if js and os.path.exists(js) else {}
    files = [f for d in a for f in sorted(glob.glob(glob.escape(d) + '/**/*.minigsf', recursive=True)) if f not in out]
    with ProcessPoolExecutor(j) as ex:
        for i, (f, L) in enumerate(ex.map(length, [(f, secs, long_) for f in files])):
            out[f] = L
            if i % 25 == 0:
                print(i, len(files), os.path.basename(f)[:40], L, flush=True)
                if js: json.dump(out, open(js, 'w'), indent=0)
    if js: json.dump(out, open(js, 'w'), indent=0)
    print('done', len(out))


if __name__ == '__main__':
    main()
