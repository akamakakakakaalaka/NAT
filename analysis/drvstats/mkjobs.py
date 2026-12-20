#!/usr/bin/env python3
"""Songs to measure, per GSF set: tracks whose length tag is at least MIN seconds (BGM, not jingles/SFX),
evenly spread over the set when there are more than CAP; each is measured for min(length, MAXS) seconds
(after any skip= lead-in).

usage: mkjobs.py <group> <out.jsonl> <set dir> [<set dir> ...] [--cap N] [--min S] [--max S]
                 [--driver quintet|gun] [--gun-channels gun_channels.json]
--driver marks the jobs for extract.py's Quintet or GUN reader; for GUN each set's mixer channel records
(base, stride, n) are taken from --gun-channels by set name (sets not listed there are skipped).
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
    def sopt(n):
        if n in a: i = a.index(n); v = a[i + 1]; del a[i:i + 2]; return v
    cap, mn, mx = int(opt('--cap', 12)), opt('--min', 25), opt('--max', 120)
    driver, gchp = sopt('--driver'), sopt('--gun-channels')
    gch = json.load(open(gchp)) if gchp else {}
    group, out, dirs = a[0], a[1], a[2:]
    n = 0
    with open(out, 'a') as fo:
        for d in dirs:
            game = os.path.basename(d.rstrip('/'))
            extra = {'driver': driver} if driver else {}
            if driver == 'gun':
                if game not in gch: print('no channel records for', game, file=sys.stderr); continue
                c = gch[game]; extra['gun'] = dict(base=int(str(c['base']), 0), stride=c['stride'], n=c['n'])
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
                fo.write(json.dumps(dict(group=group, game=game, file=f, seconds=min(L, sk + mx), **extra)) + '\n'); n += 1
    print(n, 'jobs')


if __name__ == '__main__':
    main()
