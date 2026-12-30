"""Single tracks again: redo.py <work dir> <out dir> <list.json: rows of (game, song number)>; the log goes to <out>/redo.json"""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, json, collections
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import make as M

def job(a): W, out, g, I = a; return g, M.game(W, g, out, only=set(I))


if __name__ == '__main__':
    W, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); by = collections.defaultdict(list); [by[r[0]].append(r[1]) for r in json.load(open(sys.argv[3]))]; os.makedirs(out, exist_ok=True); os.chdir(os.path.dirname(W)); L = {}
    J = [(W, out, g, I[k::max(1, len(I) // 4)]) for g, I in by.items() for k in range(max(1, len(I) // 4))]
    with Pool(4, maxtasksperchild=4) as p:
        for g, r in p.imap_unordered(job, sorted(J, key=lambda j: -len(j[3])), chunksize=1): L.setdefault(g, []).extend(r); print(g, [(x['name'][:30], x.get('ride'), x.get('fail', '')[:80]) for x in r], flush=True)
    json.dump(L, open(out + '/redo.json', 'w'), default=str)
