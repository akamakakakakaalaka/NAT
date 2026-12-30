"""Is every finished file sound? Silence, clicks, clipping, holes, level: ears.py <out dir>"""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, glob, json, subprocess, numpy as np
from multiprocessing import Pool


def one(p):
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 's16le', '-ac', '2', '-ar', '32000', '-'], capture_output=True).stdout, '<i2').reshape(-1, 2).astype(float) / 32768
    if len(y) < 3200: return p, dict(bad='short')
    m = y.mean(1); h = 1600; e = np.sqrt((m[:len(m) // h * h].reshape(-1, h) ** 2).mean(1)); q = e > 10 ** (-60 / 20); run = 0; hole = 0
    for v in q[:-1]: run = 0 if v else run + 1; hole = max(hole, run)
    l = e[e > .003]; return p, dict(sec=len(y) / 32000, rms=float(np.sqrt((l ** 2).mean())) if len(l) else 0, clip=int((np.abs(y) > .985).sum()), hole=hole * .05, lr=float(20 * np.log10((np.sqrt((y[:, 0] ** 2).mean()) + 1e-6) / (np.sqrt((y[:, 1] ** 2).mean()) + 1e-6))), dc=float(abs(m.mean())))


if __name__ == '__main__':
    F = sorted(glob.glob(sys.argv[1] + '/*/*.mp3'))
    with Pool(4) as p: R = p.map(one, F, chunksize=4)
    G = [(p, r) for p, r in R if 'bad' not in r]; print(len(R), 'files,', len(R) - len(G), 'too short', [p for p, r in R if 'bad' in r][:9]); a = np.array([[r[k] for k in ('sec', 'rms', 'clip', 'hole', 'lr', 'dc')] for p, r in G]); print('total %.1f h' % (a[:, 0].sum() / 3600), 'level p1/50/99', np.percentile(a[:, 1], [1, 50, 99]).round(3), 'with clipping', int((a[:, 2] > 20).sum()), 'left-right dB p1/99', np.percentile(a[:, 4], [1, 99]).round(1))
    s = lambda p: '/'.join(p.split('/')[-2:]); print('quiet:', [(s(p), round(r['rms'], 3)) for p, r in sorted(G, key=lambda x: x[1]['rms'])[:8]]); print('holes:', [(s(p), round(r['hole'], 1)) for p, r in sorted(G, key=lambda x: -x[1]['hole'])[:14]]); print('one-sided:', [(s(p), round(r['lr'], 1)) for p, r in sorted(G, key=lambda x: -abs(x[1]['lr']))[:10]])
