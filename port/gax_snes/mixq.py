"""where each SNES set puts its samples in the stereo picture and how loud drums, bass, lead and backing are against each other -> mix.json"""
import sys,glob,pickle,json,collections,math,numpy as np
from multiprocessing import Pool
import arr as A
def one(p):
    B=A.bank(); r=pickle.load(open(p,'rb')); i=r['id']; q=collections.defaultdict(list)
    for g in r['songs']:
        for n in g['notes']:
            if n[2] in B.S and n[4]>100 and n[12]>8:
                l,x=abs(n[6]),abs(n[7]); m=max(l,x)
                if m>3: q[n[2]].append((x-l)/m)
    pan={h:round(float(np.median(v)),2) for h,v in q.items()}; lev=collections.defaultdict(list)
    for g in PAT.get(i,[]):
        o=collections.defaultdict(list); en=lambda h,k:B.energy(h,k-B.S[h]['m0'])
        for L in g['drums'].values():
            for s,k,h,pt,l in L: o['d'].append(l*B.energy(h,12*math.log2(max(1,pt)/4096)))
        for L in g['bass'].values():
            for s,d,k,l in L: o['b'].append(l*en(g['bh'],k))
        for h,v in g['back'].items():
            for L in v['bars'].values():
                for x in L: o['l' if v['lead'] else 'm'].append(x[4]*en(h,x[3]))
        z={k:20*math.log10(np.percentile(v,75)+1e-9) for k,v in o.items() if len(v)>=6}
        if len(z)>1:
            m=np.mean(list(z.values())); [lev[k].append(v-m) for k,v in z.items()]
    return i,dict(pan=pan,lev={k:round(float(np.median(v)),1) for k,v in lev.items()})
if __name__=='__main__':
    PAT=pickle.load(open('pat.pkl','rb')); A.bank()
    with Pool(3) as p: R=dict(p.imap_unordered(one,sorted(glob.glob('sets/*.pkl')),chunksize=4))
    json.dump({str(k):v for k,v in R.items()},open('mix.json','w')); print(len(R)); 
    for k in 'dblm': print(k,np.percentile([v['lev'][k] for v in R.values() if k in v['lev']],[5,25,50,75,95]).round(1))
    print('sets with anything off the middle',np.mean([any(abs(x)>.2 for x in v['pan'].values()) for v in R.values()]).round(2))
