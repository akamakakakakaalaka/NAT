"""last word on a sample's root: a partial that stands alone is the pitch one hears; otherwise the near root that explains the partials. Also how much of the sound carries its own key -> tune.json, own_key.json"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import json,numpy as np,part as PA; from multiprocessing import Pool
T=json.load(open('tune.json')); S=PA.S; M=lambda f:69+12*np.log2(f/440)
def shares(Q,m):
    f0=440*2**((m-69)/12); k=np.array([f/f0 for f,_ in Q]); a=np.array([a for _,a in Q])**2; n=np.maximum(np.round(k),1); ok=abs(12*np.log2(np.maximum(k,.01)/n))<.35; t=a.sum()
    return float(sum(a[ok&(n==j)].sum() for j in(1,2,3,4,6,8,12,16))/t),float(a[~ok].sum()/t)
def one(h):
    Q=PA.peaks(h,20); m=T[h]
    if not Q: return h,m,'silent',1.,0.
    key,off=shares(Q,m); why=''
    if off>.5:
        s=max(Q,key=lambda q:q[1]); sp=M(s[0]); alone=s[1]**2/sum(a*a for _,a in Q); O=[r for d in np.arange(-2,2.01,.25) for r in [PA.refine(h,m+d,Q)] if r and r[2]>=.69 and abs(r[0]-m)<2.2 and r[3]>2]
        if alone>=.5 and abs((sp-m+6)%12-6)>.3: m=sp if alone>.8 else m+(sp-m+6)%12-6; why='one partial'
        elif O: m=max(O,key=lambda r:r[2]-r[1])[0]; why='near root'
        key,off=shares(Q,m)
    return h,float(m),why,key,off
if __name__=='__main__':
    with Pool(4) as p: R=p.map(one,list(T),chunksize=32)
    import collections; print(len(R),collections.Counter(w for _,_,w,_,_ in R),'still off-key',sum(o>.5 for *_,o in R)); json.dump({h:m for h,m,*_ in R},open('tune.json','w')); json.dump({h:(round(k,3),round(o,3)) for h,_,_,k,o in R},open('own_key.json','w')); by={S[h]['x']:(m,k,o) for h,m,_,k,o in R}; O=json.load(open('tune_v6.json')); hx={S[h]['x']:h for h in T}
    for x in (7725,611,3881,1841,8213,8190,5425,5902,6970,8073,2458,4080,5935,4833,8956,948): print('#%d %.2f -> %.2f key %.2f off %.2f'%(x,O[hx[x]],*by[x]),end=' | ')
