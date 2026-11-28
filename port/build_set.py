#!/usr/bin/env python3
"""Build a playable GSF set (and FLACs) of an MP2000 game's music running on the Natsume driver.

usage: build_set.py <host.gba> <mp2k_set_dir> <song_table> <out_dir> [opts.json] [--no-flac] [--rate 48000]

<host.gba>      Medarot Ni Core - Kabuto (Japan) (Rev 1) (Virtual Console) ROM (the driver host)
<mp2k_set_dir>  the MP2000 game's GSF set (gsflib + minigsfs; each minigsf's first two bytes are its
                song number, as in gsf.joshw.info sets)
<song_table>    the MP2000 song table address in that gsflib
Every song of the set is ported in playlist order; each port minigsf gets the original file's name,
title, length and fade, so the set plays the same songs for the same time. Writes
<out_dir>/gsf (gsflib + minigsfs + playlist), <out_dir>/flac, <out_dir>/port.json.
"""
import argparse, glob, json, os, shutil, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, '..', 'tools')
sys.path.insert(0, os.path.join(TOOLS, 'trace')); sys.path.insert(0, TOOLS)
from psf import load
import settags

PATCH_OFF, PLAY_BGM = 0x2B0, 0x080758D8      # Kabuto (Rev 1) VC: free space for the player stub, play-BGM routine


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('host'); ap.add_argument('set_dir'); ap.add_argument('table'); ap.add_argument('out')
    ap.add_argument('opts', nargs='?')
    ap.add_argument('--no-flac', action='store_true')
    ap.add_argument('--rate', type=int, default=48000)
    a = ap.parse_args()
    libs = glob.glob(os.path.join(glob.escape(a.set_dir), '*.gsflib'))
    assert len(libs) == 1, 'expected one gsflib in the set'
    pl = os.path.join(a.set_dir, '!playlist.m3u')
    minis = [l.strip() for l in open(pl, encoding='utf-8', errors='replace') if l.strip() and not l.startswith('#')] \
        if os.path.exists(pl) else sorted(os.path.basename(p) for p in glob.glob(os.path.join(glob.escape(a.set_dir), '*.minigsf')))
    songs = []
    for m in minis:
        p = os.path.join(a.set_dir, m)
        songs.append((m, struct.unpack('<H', load(p)[2][:2])[0], settags.read(p)[1]))
    work = os.path.join(a.out, 'work'); gdir = os.path.join(a.out, 'gsf')
    os.makedirs(work, exist_ok=True)
    shutil.rmtree(gdir, ignore_errors=True)
    rom, js = os.path.join(work, 'port.gba'), os.path.join(a.out, 'port.json')
    cmd = [sys.executable, '-I', os.path.join(HERE, 'natsume_port.py'), a.host, libs[0], a.table,
           ','.join(str(n) for _, n, _ in songs), rom, js]
    if a.opts: cmd.append(open(a.opts).read())
    subprocess.run(cmd, check=True)
    info = json.load(open(js))
    first = info['songs'][0]['natsume_song']; last = info['songs'][-1]['natsume_song']
    subprocess.run([sys.executable, '-I', os.path.join(TOOLS, 'rip_natsume.py'), rom, gdir, hex(PATCH_OFF), hex(PLAY_BGM),
                    str(first), str(last), '--literal', '--prefix', 'port'], check=True)
    names = []
    for (m, n, tags), d in zip(songs, info['songs']):
        src = os.path.join(gdir, f"port-{d['natsume_song']:04d}.minigsf")
        dst = os.path.join(gdir, m)
        os.replace(src, dst)
        head, t = settags.read(dst)
        for k in ('length', 'fade', 'title', 'year', 'copyright', 'utf8'):
            if k in tags: t[k] = tags[k]
        t['game'] = tags.get('game', 'MP2000 game') + ' (Natsume driver port)'
        t['comment'] = f"MP2000 song {n} converted to the Natsume GBA driver (Medarot Ni Core) by port/natsume_port.py"
        settags.write(dst, head, t)
        names.append(m); d['file'] = m
    open(os.path.join(gdir, '!playlist.m3u'), 'w', encoding='utf-8').write('\n'.join(names) + '\n')
    json.dump(info, open(js, 'w'), indent=1)
    if a.no_flac: return
    fdir = os.path.join(a.out, 'flac'); os.makedirs(fdir, exist_ok=True)
    jobs = []
    for i, m in enumerate(names, 1):
        t = settags.read(os.path.join(gdir, m))[1]
        title = t.get('title', os.path.splitext(m)[0])
        dst = os.path.join(fdir, f"{i:02d} - {title.replace('/', '_').replace('#', 'No.')}.flac")
        jobs.append((os.path.join(gdir, m), dst, t, i))
    def render(job):
        src, dst, t, i = job
        with tempfile.TemporaryDirectory() as td:
            wav = os.path.join(td, 'o.wav')
            subprocess.run([os.path.join(TOOLS, 'gsf2wav'), src, wav, str(a.rate)], check=True, capture_output=True)
            meta = ['-T', f"TITLE={t.get('title', '')}", '-T', f"ALBUM={t.get('game', '')}", '-T', f'TRACKNUMBER={i}',
                    '-T', f"DATE={t.get('year', '')}", '-T', f"COMMENT={t.get('comment', '')}"]
            subprocess.run(['flac', '-s', '-8', '-f', '-o', dst] + meta + [wav], check=True)
        return dst
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        for d in ex.map(render, jobs):
            print('ok', os.path.basename(d))


if __name__ == '__main__':
    main()
