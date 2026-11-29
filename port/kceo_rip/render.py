"""Render GSF sets to tagged FLAC zips (each under 90 MB), as is: JoshW's lengths and fades, no changes.
usage: render.py <out dir> <set dir> [<set dir> ...]     (set dirs hold one .gsflib, the .minigsf files and a playlist)
Extra songs found by probe.py can be added with  --extra <json>  (list of {"set": <dir name>, "ids": [..]}): they are
rendered with the set's own patch, 60 s, after the listed songs."""
import sys, os, re, glob, json, struct, subprocess, zlib
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
G2W = os.path.join(HERE, '..', '..', 'tools', 'gsf2wav')
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'trace'))
from psf import load


def secs(s):
    p = [float(x) for x in s.split(':')]; return sum(v * 60 ** i for i, v in enumerate(reversed(p)))


def game_name(d):
    n = re.sub(r'^[a-z0-9]__', '', os.path.basename(d.rstrip('/')))
    n = re.sub(r'\s*\(\d{4}[^)]*\)\(.*$', '', n)
    return re.sub(r'\s*\[[^\]]*\]$', '', n).replace('/', '-')


def run(d, out, extra_ids=()):
    name = game_name(d)
    fs = sorted(glob.glob(glob.escape(d) + '/*.minigsf'))
    pl = os.path.join(d, '!playlist.m3u')
    order = [l.strip() for l in open(pl, encoding='utf-8', errors='replace') if l.strip().endswith('.minigsf')] if os.path.exists(pl) else []
    by = {os.path.basename(f): f for f in fs}
    seq = [by[o] for o in order if o in by]; seq += [f for f in fs if f not in seq]
    jobs = []
    for k, f in enumerate(seq, 1):
        e, off, data, tg = load(f)
        L = secs(tg.get('length', '2:00')); fade = float(tg.get('fade', 0) or 0)
        jobs.append((k, tg.get('title') or 'Track %02d (song %d)' % (k, int.from_bytes(data[:2], 'little')), f, L, fade, tg))
    gd = os.path.join(out, name); os.makedirs(gd, exist_ok=True)
    def one(j):
        k, title, f, L, fade, tg = j
        subprocess.run([G2W, f, f'{gd}/{k:02d}.wav', '48000', '%.3f' % L, '%g' % fade], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, jobs))
    n = 0
    for k, title, f, L, fade, tg in jobs:
        w = f'{gd}/{k:02d}.wav'
        if not os.path.exists(w): print('missing', name, k); continue
        subprocess.run(['flac', '-8', '-f', '-s', '-o', f'{gd}/{k:02d} {title.replace("/", "-")}.flac', w, '--tag=TITLE=' + title,
                        '--tag=ALBUM=' + (tg.get('game') or name), '--tag=ARTIST=' + (tg.get('artist') or 'Konami'),
                        '--tag=TRACKNUMBER=%d' % k, "--tag=COMMENT=GBA, KCE Osaka's MP2000 variant (own sequencer on the MP2000 mixer); mGBA render of loveemu's GSF rip (gsf.joshw.info)"], check=True)
        os.remove(w); n += 1
    fl = sorted(glob.glob(gd + '/*.flac')); parts = []; cur = []; size = 0
    for f in fl:
        s = os.path.getsize(f)
        if cur and size + s > 90e6: parts.append(cur); cur = []; size = 0
        cur.append(f); size += s
    if cur: parts.append(cur)
    for i, p in enumerate(parts, 1):
        z = os.path.join(out, f'{name} (FLAC){" part %d" % i if len(parts) > 1 else ""}.zip')
        subprocess.run(['zip', '-q', '-9', '-j', z] + p, check=True)
    print(name, n, 'tracks', len(parts), 'zip(s)', flush=True)
    return name, n


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for d in sys.argv[2:]: run(d, out)
