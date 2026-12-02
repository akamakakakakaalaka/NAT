"""Render a built set to tagged FLACs (length and fade from the minigsf tags).
usage: render.py <set dir> <flac dir>"""
import sys, os, glob, subprocess
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hostlib
GSF2WAV = os.path.join(HERE, '..', '..', 'tools', 'gsf2wav')


def one(job):
    f, out = job; t = hostlib.read_psf(f)[2]; n = os.path.basename(f)[:-8]
    m, s = t.get('length', '2:00').split(':'); L = int(m) * 60 + float(s); fade = t.get('fade', '10')
    wav = os.path.join(out, n + '.wav')
    subprocess.run([GSF2WAV, f, wav, '48000', '%.3f' % L, fade], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(['flac', '-8', '-f', '-s', '-o', os.path.join(out, n + '.flac'), wav, f'--tag=TITLE={t.get("title", n)}',
                    f'--tag=ARTIST={t.get("artist", "")}', f'--tag=ALBUM={t.get("game", "")}', f'--tag=TRACKNUMBER={t.get("track", "")}',
                    f'--tag=COMMENT={t.get("comment", "")}'], check=True)
    os.remove(wav)


if __name__ == '__main__':
    out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    jobs = [(f, out) for f in sorted(glob.glob(glob.escape(sys.argv[1]) + '/*.minigsf'))]
    with ThreadPoolExecutor(8) as ex: list(ex.map(one, jobs))
    print(len(jobs), 'songs rendered')
