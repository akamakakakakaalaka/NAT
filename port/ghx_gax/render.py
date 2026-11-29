"""Render a built set to tagged FLACs (intro + 2 loops + 10 s fade, as the minigsf tags say), and
optionally score each song against the GBS original (aligned chroma similarity).

usage: render.py <set dir> <flac out dir> [--compare <CGB-BQPE-USA.gbs>]"""
import sys, os, glob, struct, zlib, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import GSF2WAV, GBS2WAV


def tags(path):
    b = open(path, 'rb').read(); rl, pl = struct.unpack('<II', b[4:12])
    t = b[16 + rl + pl:].decode('utf-8', 'replace')
    return dict(l.split('=', 1) for l in t[5:].splitlines() if '=' in l)


def main(setdir, out, gbs=None):
    os.makedirs(out, exist_ok=True); jobs = []
    for f in sorted(glob.glob(os.path.join(glob.escape(setdir), '*.minigsf'))):
        t = tags(f); m, s = t['length'].split(':'); L = int(m) * 60 + float(s)
        n = os.path.basename(f)[:-8]; jobs.append((f, n, L, t))
    ps = [subprocess.Popen([GSF2WAV, f, f'{out}/{n}.wav', '48000', '%.3f' % L, '10'], stdout=subprocess.DEVNULL) for f, n, L, t in jobs]
    [p.wait() for p in ps]
    for f, n, L, t in jobs:
        subprocess.run(['flac', '-8', '-f', '-s', '-o', f'{out}/{n}.flac', f'{out}/{n}.wav',
                        f'--tag=TITLE={t["title"]}', '--tag=ARTIST=Manfred Linzner (arranged in the style of the SpongeBob GBA games)',
                        '--tag=ALBUM=SpongeBob SquarePants: Legend of the Lost Spatula - GAX arrangement', f'--tag=TRACKNUMBER={t["track"]}',
                        "--tag=COMMENT=GHX (Game Boy) songs arranged for the GAX engine: played by Battle for Bikini Bottom's own GAX 3 sound driver and instruments (mGBA render)"], check=True)
        if gbs:
            import evalchroma
            o = tempfile.mktemp(suffix='.wav'); subprocess.run([GBS2WAV, gbs, o, t['track'], '60', '1', '48000'], check=True, stdout=subprocess.DEVNULL)
            r = evalchroma.compare(f'{out}/{n}.wav', o, 58); os.remove(o)
            print('%-16s chroma similarity %.3f (shuffled baseline %.3f), dominant pitch class agrees %.0f%%' % (n, r['sim'], r['shuffled_baseline'], 100 * r['top_bin_agree']))
        os.remove(f'{out}/{n}.wav')


if __name__ == '__main__':
    a = sys.argv[1:]; gbs = None
    if '--compare' in a: i = a.index('--compare'); gbs = a[i + 1]; del a[i:i + 2]
    main(a[0], a[1], gbs)
