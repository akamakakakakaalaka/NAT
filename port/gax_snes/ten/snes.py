"""All samples of the candidate SNES sets with pitch, level curve, use per set and what the recogniser hears -> ten/snd.pkl
usage: snes.py <work dir>"""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, pickle, numpy as np
from multiprocessing import Pool
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(H), H]
import snd as S


def main(W):
    os.chdir(os.path.dirname(os.path.abspath(W))) if os.path.basename(os.path.abspath(W)) == 'work' else None
    P = S.pool(); K = list(P); X = []; print(len(P), 'samples')
    with Pool(3) as p:
        for h, r in p.imap_unordered(S.job, [(k, P[k]) for k in K], chunksize=16):
            if r is None: P.pop(h); continue
            P[h].update({k: v for k, v in r.items() if k != 'X'}); P[h]['x'] = len(X); X.append(r['X'])
    os.makedirs('work/ten', exist_ok=True); pickle.dump(P, open('work/ten/snd.pkl', 'wb'), 4); np.savez('work/ten/feats.npz', X=np.array(X, np.float32)); print(len(X), 'rendered; pitched', sum(s['pitched'] for s in P.values()))


if __name__ == '__main__': main(sys.argv[1])
