"""samples whose own pitch hardly shows: strength of partials 1-4 (and 8) against the rest, for every one in use: hollow.py <out>"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import json,glob,collections,sys,numpy as np,part as PA; from multiprocessing import Pool
T=json.load(open('tune.json')); S=PA.S
def one(h):
    Q=PA.peaks(h,20); m=T.get(h,S[h]['m0']); f0=440*2**((m-69)/12)
    if not Q: return None
    k=np.array([f/f0 for f,_ in Q]); a=np.array([a for _,a in Q])**2; n=np.maximum(np.round(k),1); ok=abs(12*np.log2(np.maximum(k,.01)/n))<.35; t=a.sum(); low=sum(a[ok&(n==j)].sum() for j in(1,2,3,4,6,8,12,16)); return h,float(low/t),float(a[ok&(n==1)].sum()/t),float(a[~ok].sum()/t)
if __name__=='__main__':
    U=collections.defaultdict(list)
    for f in glob.glob(sys.argv[1]+'/log/*.json'):
        for r in json.load(open(f)):
            for k,(h,sc) in r.get('pal',{}).items():
                if not eval(k)[2] and S[h]['pitched'] and eval(k)[0] not in range(112,128): U[h].append((f.split('/')[-1][:-5],r['i'],eval(k)[0]))
    with Pool(3) as p: R=[r for r in p.map(one,list(U),chunksize=16) if r]
    R.sort(key=lambda r:r[1]); print(len(R),'pitched samples in use; share of root and fifth partials: percentiles',np.percentile([r[1] for r in R],[1,3,5,10,25,50]).round(2))
    for h,l,f,o in R[:45]: print('#%d %s root %.1f share %.2f base %.2f off-key %.2f used %d as %s'%(S[h]['x'],S[h]['how'],T.get(h,0),l,f,o,len(U[h]),dict(collections.Counter(c for *_,c in U[h]).most_common(4))))
    json.dump([(h,l,f,o,len(U[h])) for h,l,f,o in R],open('hollow.json','w'))
