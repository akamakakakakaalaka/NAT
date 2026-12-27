"""is the tune still all there? every note of the leading part of the GBA song looked up in our SPC, read back from the sound chip: same key (any octave) struck at the same moment; and the bass: its notes sounding low at their beat
mel.py <out> [n]"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,glob,math,pickle,random,collections,numpy as np,arr as A,parts as PT,read as RD
from multiprocessing import Pool
out=sys.argv[1]; FT=8000/134
def one(g):
    B=A.bank(); S=pickle.load(open('src/%s.pkl'%g,'rb')); kr=PT.krefs(S); R=[r for r in json.load(open('%s/log/%s.json'%(out,g))) if 'pal' in r and (PK is None or (g,r['i']) in PK)]; o=[]
    for r in R:
        s=S[r['i']]; N,D=PT.load(s,kr)
        if not N: continue
        N,_,_=PT.copies(N); N=A.unison(N); P=A.describe(N,D); l,b=A.roles(N,P,s['end'])
        SM={}; q=RD.song('%s/%s/%s'%(out,g,r['file']),SM); 
        if not q or not l: continue
        h={x[0] for x in r['pal'].values()}; by={B.S[x]['brr'][:40]:x for x in h}; T=q['dur']-1; at=collections.defaultdict(list)
        for n in q['notes']:
            x=by.get(SM[n[2]]['brr'][:40])
            if x and B.S[x]['pitched']: at[int(round(B.S[x]['m0']+12*math.log2(max(1,n[3])/4096)))%12].append((n[0]/32000,(n[0]+n[4])/32000))
        L=[n for n in N if (n['c'],n['e'],0)==l and n['t']/FT<T]; hit=0
        for n in L: t=n['t']/FT; k=int(round(n['k'])); hit+=any(abs(a-t)<.045 for p in((k)%12,) for a,_ in at[p])
        M=[n for n in N if (n['c'],n['e'],0)==b and n['t']/FT<T] if b else []; bh=0
        for n in M: t=n['t']/FT; bh+=any(a<t+.05 and z>t for a,z in at[int(round(n['k']))%12])
        o.append((g,r['i'],r['title'],hit/max(1,len(L)),len(L),bh/len(M) if M else None))
    return o
if __name__=='__main__':
    PK={(r['g'],r['i']) for r in json.load(open(os.environ['PICK']))} if os.environ.get('PICK') else None; A.bank(); G=[os.path.basename(p)[:-5] for p in glob.glob(out+'/log/*.json')]
    with Pool(3) as p: R=[x for o in p.imap_unordered(one,G) for x in o]
    m=np.array([x[3] for x in R if x[4]>=8]); b=np.array([x[5] for x in R if x[5] is not None]); print(out,len(R),'tracks: tune notes in place median %.3f p10 %.3f p2 %.3f | bass notes heard median %.3f p10 %.3f'%(np.median(m),np.percentile(m,10),np.percentile(m,2),np.median(b),np.percentile(b,10))); [print('  ',x[0][:26],x[1],x[2][:26],round(x[3],2),x[4]) for x in sorted(R,key=lambda x:x[3])[:8] if x[4]>=8]
