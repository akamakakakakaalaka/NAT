"""Transcribe every song of the KCE Osaka MP2000-variant games: the GSF sets' own songs and the unlisted
ones found by port/kceo_rip (probe.py + extras.py). Notes come from the MP2000 mixer channels and the KCE
Osaka PSG voice structs (port/gun_arr/capture.py), with loops found on the onset sequence.
usage: transcribe_all.py <out dir> <extras dir> <set dir> [<set dir> ...]  ->  <out dir>/<game>.pkl"""
import sys, os, glob, json, pickle, re
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'gun_arr')); sys.path.insert(0, os.path.join(HERE, '..', 'kceo_rip'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'trace'))
import capture, probe, render
from psf import load
FPS = 59.7275


def secs(s):
    p = [float(x) for x in s.split(':')]; return sum(v * 60 ** i for i, v in enumerate(reversed(p)))


def songs_of(d, extras):
    """[(label, minigsf path or (lib, off, width, id), seconds, listed)]"""
    fs = sorted(glob.glob(glob.escape(d) + '/*.minigsf'))
    pl = os.path.join(d, '!playlist.m3u')
    order = [l.strip() for l in open(pl, encoding='utf-8', errors='replace') if l.strip().endswith('.minigsf')] if os.path.exists(pl) else []
    by = {os.path.basename(f): f for f in fs}
    seq = [by[o] for o in order if o in by]; seq += [f for f in fs if f not in seq]
    out = []
    for f in seq:
        e, off, data, tg = load(f)
        out.append(dict(label=tg.get('title') or os.path.splitext(os.path.basename(f))[0], song_id=int.from_bytes(data[:2], 'little'),
                        minigsf=f, seconds=secs(tg.get('length', '2:00')), listed=True))
    if extras:
        for i, L, fade in render.extra_jobs(d, extras):
            out.append(dict(label=f'Unlisted song {i}', song_id=i, minigsf=None, seconds=L, listed=False,
                            patch=int(extras['patch'], 16), width=extras['width']))
    return out


def one(args):
    d, s, tmpdir = args
    os.makedirs(tmpdir, exist_ok=True)
    lib = os.path.basename(glob.glob(glob.escape(d) + '/*.gsflib')[0])
    rom = load(os.path.join(d, lib))[2]
    mg = s['minigsf']
    if mg is None:
        link = os.path.join(tmpdir, lib)
        if not os.path.exists(link): os.symlink(os.path.realpath(os.path.join(d, lib)), link)
        mg = os.path.join(tmpdir, f"song{s['song_id']}.minigsf")
        probe.write_psf(mg, lib, s['patch'], s['song_id'].to_bytes(2, 'little') + b'\0' * (s['width'] - 2))
    frames = int((s['seconds'] + 2) * FPS)
    tmp = os.path.join(tmpdir, f"p{s['song_id']}.bin")
    si, pcm, cgb = capture.capture(mg, frames, tmp)
    notes = capture.transcribe(si, pcm, cgb, rom)
    notes = sorted(notes + capture.kceo_psg(mg, frames, tmp), key=lambda n: (n['f0'], str(n['ch'])))
    loop = capture.find_loop(notes, frames) if notes else None
    for n in notes:                     # keep the pickle small: the per-frame traces are only needed as curves
        n.pop('freqs_head', None)
    return dict(s, frames=frames, notes=notes, loop=loop)


def main():
    out, exdir = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
    ex = {}
    for f in glob.glob(os.path.join(exdir, 'extras_*.json')):
        E = json.load(open(f)); ex[E['set']] = E
    for d in sys.argv[3:]:
        name = render.game_name(d); dst = os.path.join(out, name + '.pkl')
        if os.path.exists(dst): print('have', name); continue
        S = songs_of(d, ex.get(os.path.basename(d.rstrip('/'))))
        tmpdir = os.path.join(out, '_tmp', re.sub(r'\W+', '_', name))
        with ProcessPoolExecutor(4) as pool:
            res = list(pool.map(one, [(d, s, tmpdir + f"/{k % 4}") for k, s in enumerate(S)]))
        lib = os.path.basename(glob.glob(glob.escape(d) + '/*.gsflib')[0])
        pickle.dump(dict(game=name, set_dir=os.path.abspath(d), lib=lib, songs=res), open(dst, 'wb'))
        print(name, len(res), 'songs', sum(len(r['notes']) for r in res), 'notes',
              sum(1 for r in res if r['loop']), 'loops', flush=True)


if __name__ == '__main__':
    main()
