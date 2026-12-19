#!/usr/bin/env python3
"""Songs to measure, per GSF set: tracks whose length tag is at least MIN seconds (BGM, not jingles/SFX),
evenly spread over the set when there are more than CAP; each is measured for min(length, MAXS) seconds
(after any skip= lead-in).

usage: mkjobs.py <group> <out.jsonl> <set dir> [<set dir> ...] [--cap N] [--min S] [--max S]
"""
import json, os, re, sys, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'tools', 'trace'))
from psf import load


def secs(v):
    try:
        t = 0.0
        for p in v.strip().split(':'): t = t * 60 + float(p.replace(',', '.'))
        return t
    except ValueError:
        return None


def main():
    a = sys.argv[1:]
    def opt(n, d):
        if n in a: i = a.index(n); v = a[i + 1]; del a[i:i + 2]; return float(v)
        return d
    cap, mn, mx = int(opt('--cap', 12)), opt('--min', 25), opt('--max', 120)
    group, out, dirs = a[0], a[1], a[2:]
    n = 0
    with open(out, 'a') as fo:
        for d in dirs:
            game = os.path.basename(d.rstrip('/'))
            songs = []
            fs = sorted(glob.glob(glob.escape(d) + '/**/*.minigsf', recursive=True))
            fs = fs or sorted(glob.glob(glob.escape(d) + '/**/*.gsf', recursive=True))   # sets of self-contained .gsf files
            for f in fs:
                try: tags = load(f)[3]
                except Exception: continue
                L = secs(tags.get('length', '')) if tags.get('length') else None
                sk = secs(tags.get('skip', '0') or '0') or 0.0      # this repo's skip= tag: lead-in cut before the music
                if L is None or L - sk < mn: continue
                songs.append((f, L, sk))
            if len(songs) > cap:
                idx = sorted({round(i * (len(songs) - 1) / (cap - 1)) for i in range(cap)})
                songs = [songs[i] for i in idx]
            for f, L, sk in songs:
                fo.write(json.dumps(dict(group=group, game=game, file=f, seconds=min(L, sk + mx))) + '\n'); n += 1
    print(n, 'jobs')


if __name__ == '__main__':
    main()
