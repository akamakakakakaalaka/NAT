"""how every song of every SNES set sets up its own sounds: for each sample its level, place, echo, envelope and register; the song's echo unit and loudness -> use.pkl"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import glob,pickle,collections,math,numpy as np
from multiprocessing import Pool
import arr as A
def one(p):
    B=A.bank(); r=pickle.load(open(p,'rb')); o={}
    for g in r['songs']:
        q=collections.defaultdict(list); 
        for n in g['notes']:
            if n[2] in B.S and n[4]>100 and n[12]>6 and max(abs(n[6]),abs(n[7]))>2: q[n[2]].append(n)
        if sum(map(len,q.values()))<12: continue
        S={}; T=max(8.,max(n[0]+n[4] for L in q.values() for n in L)/32000)
        for h,L in q.items():
            l=np.array([abs(n[6]) for n in L],float); x=np.array([abs(n[7]) for n in L],float); m=np.maximum(l,x); e=np.array([B.energy(h,12*math.log2(max(1,n[3])/4096)) for n in L[::max(1,len(L)//40)]]); lo=20*math.log10(float(np.percentile(m,75)*np.median(e))+1e-9)
            pn=(x-l)/m; c=collections.Counter((n[8],n[9],n[10]) for n in L); mid=np.median([n[3] for n in L]); v=B.S[h]
            S[h]=dict(n=len(L),lev=round(lo,1),pan=round(float(np.median(pn)),2),pv=sorted({round(float(z),1) for z in np.percentile(pn,[15,85])}),echo=round(float(np.mean([n[11]&1 for n in L])),2),adsr=c.most_common(1)[0][0],med=round(float(v['m0']+12*math.log2(max(1,mid)/4096)),1),gate=round(float(np.median([n[4] for n in L])/32000),3),vib=round(float(np.mean([n[13]>8 for n in L if n[4]>9000] or [0])),2),vp=tuple(np.round(np.median([(n[13],n[14],n[15]) for n in L if n[13]>8 and n[4]>9000],0),2).tolist()) if sum(n[13]>8 and n[4]>9000 for n in L)>2 else None)
        V=collections.defaultdict(list); [V[n[1]].append(n) for L in q.values() for n in L]; lg=collections.defaultdict(list)
        for L in V.values():
            L.sort()
            for a,b in zip(L,L[1:]):
                io=b[0]-a[0]
                if 1500<io<38000: lg[a[2]].append(min(1.,a[4]/io))
        for h in S: S[h]['leg']=round(float(np.median(lg[h])),2) if len(lg[h])>5 else None
        W={h:x['n']*min(1.2,x['gate'])*10**(x['lev']/20) for h,x in S.items() if B.S[h]['pitched'] and B.S[h]['clear']>.6 and x['n']>=8 and not (B.S[h]['aff'][128:].max()>B.S[h]['aff'][:128].max()+.1)}
        bh=max((h for h in W if S[h]['med']<51),key=lambda h:S[h]['n']*min(1.2,S[h]['gate']),default=None); ld=max((h for h in W if h!=bh),key=lambda h:W[h]*(1+.03*(S[h]['med']-60)),default=None)
        z=np.zeros(int(T*50)+60)
        for L in q.values():
            for n in L: z[n[0]//640:(n[0]+n[4])//640+1]+=1
        o[g['song']]=dict(s=S,bh=bh,lead=ld,echo=g['echo'],mvol=g['mvol'],file=g['file'],poly=float(z[z>0].mean()),n=sum(map(len,q.values())),dur=T)
    return r['id'],o
if __name__=='__main__':
    A.bank()
    with Pool(4) as p: R=dict(p.imap_unordered(one,sorted(glob.glob('sets/*.pkl')),chunksize=3))
    pickle.dump(R,open('use.pkl','wb'),4); A2=[g for v in R.values() for g in v.values()]; print(len(R),'sets',len(A2),'songs; sounds a song uses',np.percentile([len(g['s']) for g in A2],[5,50,95]),'edl',collections.Counter(g['echo'].get('edl',0) for g in A2).most_common(9),'voices',np.percentile([g['poly'] for g in A2],[5,50,95]).round(1))
