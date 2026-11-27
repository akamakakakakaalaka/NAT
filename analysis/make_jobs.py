#!/usr/bin/env python3
"""Build jobs.jsonl: Natsume tracks (from tracklists/) and MP2000 tracks (from extracted sets).
usage: make_jobs.py <gsf_root> <mp2k_sets_dir> <classify.json> <out.jsonl> [--per-game 30] [--min-len 15]"""
import glob, json, os, re, struct, sys

def tags(p):
    b = open(p, 'rb').read(); rl, pl = struct.unpack('<II', b[4:12]); t = b[16 + rl + pl:]
    return dict(re.findall(r'^\s*([^=\n]+?)\s*=(.*)$', t[5:].decode('utf-8', 'replace'), re.M)) if t[:5] == b'[TAG]' else {}

def secs(s):
    try:
        v = 0.0
        for x in str(s).strip().split(':'): v = v * 60 + float(x)
        return v
    except ValueError:
        return 0.0

def main():
    gsf_root, sets_dir, cls, outp = sys.argv[1:5]
    per = int(sys.argv[sys.argv.index('--per-game') + 1]) if '--per-game' in sys.argv else 30
    minlen = float(sys.argv[sys.argv.index('--min-len') + 1]) if '--min-len' in sys.argv else 15
    here = os.path.dirname(os.path.abspath(__file__))
    jobs = []
    for tl in sorted(glob.glob(os.path.join(here, '..', 'tracklists', '*.json'))):
        d = json.load(open(tl))
        for t in d['tracks']:
            if t.get('skip'): continue
            p = os.path.join(gsf_root, t.get('gsf_dir', d.get('gsf_dir', d['game'])), t['file'])
            tg = tags(p); L = secs(tg.get('length', 0))
            if L - secs(tg.get('skip', 0)) < minlen: continue
            jobs.append({'group': 'natsume', 'game': d.get('album', d['game']), 'file': p, 'length': L, 'skip': secs(tg.get('skip', 0))})
    nat = len(jobs)
    c = json.load(open(cls))
    for k, v in sorted(c.items()):
        if not (v['libs'] and any(x['Smsh'] for x in v['libs'].values())): continue
        d = os.path.join(sets_dir, k[:-3])
        files = sorted(f for f in glob.glob(os.path.join(glob.escape(d), '**', '*'), recursive=True)
                       if f.lower().endswith(('.minigsf', '.gsf')))
        cand = []
        for f in files:
            L = secs(tags(f).get('length', 0))
            if L >= minlen: cand.append((f, L))
        if len(cand) > per:
            step = len(cand) / per
            cand = [cand[int(i * step)] for i in range(per)]
        name = re.sub(r'^\w__', '', k[:-3])
        for f, L in cand:
            jobs.append({'group': 'mp2000', 'game': name, 'file': f, 'length': L, 'skip': 0})
    with open(outp, 'w') as o:
        for j in jobs: o.write(json.dumps(j) + '\n')
    print(f'natsume tracks: {nat}  mp2000 tracks: {len(jobs) - nat}  mp2000 games: {len(set(j["game"] for j in jobs if j["group"] == "mp2000"))}')

if __name__ == '__main__':
    main()
