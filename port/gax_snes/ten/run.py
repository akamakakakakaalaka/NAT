"""All games: run.py <work dir> <out dir> [songs per game: every k-th] [game part]. Skips games that are done."""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, glob, json, time, collections
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import make as M
P = None


def init(W):
    global P
    P = M.Palette(W)


def job(a):
    W, out, n, k = a; t = time.time()
    try: L = M.game(P, W, n, out, every=k)
    except Exception as e: return n, 0, 0, repr(e)[:200], 0
    return n, len(L), sum('st' in r for r in L), [(r['title'][:30], r['fail'][:90]) for r in L if 'fail' in r], round(time.time() - t)


if __name__ == '__main__':
    W = os.path.abspath(sys.argv[1]); out = sys.argv[2]; k = int(sys.argv[3]) if len(sys.argv) > 3 else 1; part = sys.argv[4] if len(sys.argv) > 4 else ''; os.chdir(os.path.dirname(W)); os.makedirs(out, exist_ok=True); J = sorted(glob.glob(W + '/gba/*.pkl'), key=os.path.getsize, reverse=True); J = [(W, out, os.path.basename(p)[:-4], k) for p in J if part.lower() in p.lower() and not os.path.exists('%s/%s.json' % (out, os.path.basename(p)[:-4]))]
    with Pool(4, init, (W,)) as p:
        for i, r in enumerate(p.imap_unordered(job, J, chunksize=1)): print(i + 1, len(J), *r, flush=True)
    print('done', flush=True)
