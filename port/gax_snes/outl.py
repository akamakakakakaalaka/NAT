"""an SNES game of its own for every outlier track: rank all sets for each one -> outl.json"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import json,pickle,glob,math,collections,numpy as np,arr as A,parts as PT,run as RN,style as SY; from multiprocessing import Pool
G=json.load(open('games.json')); IX=json.load(open('snes_index.json')); ST=json.load(open('style.json')); KS=['dist','gtr','strings','choir','brass','reed','pipe','piano','chrom','organ','bass','lead','pad','ethnic','perc','timp','fx','hit']
def mix(p,f=300):
    """share of each kind of instrument"""
    return p
def songs(p):
    r=pickle.load(open(p,'rb')); B=A.bank(); O=[]
    for g in r['songs']:
        F=collections.Counter(); n=d=0; T=[1e9,0]
        for q in g['notes']:
            v=B.S.get(q[2])
            if v is None: continue
            T=[min(T[0],q[0]),max(T[1],q[0])]; c=int(v['aff'].argmax())
            if c>=128 or not v['pitched']: d+=1; continue
            n+=1; F[SY.fam(c)]+=min(q[4]/32000,4)**.5
        if n+d<40: continue
        s=max(1,(T[1]-T[0])/32000); t=sum(F.values()) or 1; O.append((np.array([F[k]/t for k in KS]),n/s,d/s))
    return int(r['id']),O
def one(j):
    g,i=j; S=pickle.load(open('src/%s.pkl'%g,'rb')); x=G[g.replace(' (Prototype)','')]; B=A.bank(); s=S[i]; p=next(q for q in ST[g] if q['si']==s['si'])
    N,D=PT.load(s,PT.krefs(S)); N,_,_=PT.copies(N); P=A.describe(A.unison(N),D); f=np.array([p['fam'].get(k,0) for k in KS]); R=[]; W=sum(q['w'] for q in P.values()); pk=set(map(int,x['picks']))
    for k,O in SG.items():
        if k in pk or not O or k not in B.by or not B.H.get(k): continue
        c=sum(q['w']*max(B.score(h,q) for h in B.by[k]) for q in P.values())/W
        z=sorted((1-abs(f-m).sum()/2-.12*abs(math.log((a+1)/(p['nps']+1)))-.1*abs(math.log((b+1)/(p['dps']+1))) for m,a,b in O),reverse=True)[:2]; R.append((round(.6*c+.4*float(np.mean(z)),3),round(float(c),2),round(float(z[0]),2),k))
    R.sort(reverse=True); return dict(g=g,i=i,title=p['title'],sec=p['sec'],bpm=p['bpm'],mode=p['mode'],top=p['top'][:4],dps=p['dps'],far=p['far'],rank=R)
if __name__=='__main__':
    A.bank()
    with Pool(4) as p: SG=dict(p.imap_unordered(songs,sorted(glob.glob('sets/*.pkl')),chunksize=4))
    J=[]
    for f in sorted(glob.glob('src/*.pkl')): g=f[4:-4]; J+=[(g,i) for i in sorted(RN.outliers(g,pickle.load(open(f,'rb'))))]
    with Pool(4) as p: R=p.map(one,J,chunksize=2)
    json.dump(R,open('outl.json','w')); print(len(R),'outlier tracks in',len({r['g'] for r in R}),'sets')
