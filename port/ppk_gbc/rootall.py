"""pool the fit test per recording over all games (the PPKP 1&2 set included): absolute root offset = off + shift"""
import numpy as np,ref,voices
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor
from arr import PSG,OFF
def one(a):
    k,p=a; r=voices.load(k,ref.ids(k,p))
    if not r: return []
    nb=r.end//48+2; H=np.zeros((nb,12)); by=defaultdict(list)
    for t,N in r.tr.items():
        for n in N:
            if n.midi is None: continue
            if t[:3]=='pcm': by[n.inst].append(n)
            else: H[min(nb-1,n.t//48),round(n.midi)%12]+=min(48,n.gate or n.len)**.5
    if H.sum()==0: return []
    G=H.sum(0); G=G/G.sum(); C=H.copy(); C[1:]+=.5*H[:-1]; C[:-1]+=.5*H[1:]; S=C.sum(1,keepdims=True); P=np.where(S>0,.6*C/np.maximum(S,1e-9)+.35*G,.95*G)+.05/12; o=defaultdict(lambda:[np.zeros(12),0,set()])
    for i,N in by.items():
        x=voices.info(k,i); seen={(n.t//48,round(n.pitch+(n.det or 0)*4/256)) for n in N}
        e=o[x['sound'],x['label'],x['gm'],k,i[1],x['off']]; e[1]+=len(seen); e[2]|={m for w,m in seen}
        e[0]+=np.array([sum(np.log(P[min(nb-1,w),(m+s)%12]) for w,m in seen) for s in range(12)])        # s = absolute offset mod 12
    return [(q,p,v[0],v[1],len(v[2])) for q,v in o.items()]
if __name__=='__main__':
    L=ref.L; J=[(k,i+1) for k in ('3','4','5','6','7','D','12') for i in range(len(L[k])) if (k,i+1) not in PSG]
    with ProcessPoolExecutor(4) as ex: R=[x for l in ex.map(one,J,chunksize=4) for x in l]
    E=defaultdict(list)
    for q,p,s,n,d in R: E[q[0]].append((q,p,s,n,d))
    for h,l in sorted(E.items()):
        T=sum(x[2] for x in l); n=sum(x[3] for x in l); use=Counter()
        for x in l: use[x[0][3],x[0][4],round(x[0][5],2)]+=x[3]
        b=int(T.argmax()); offs={round(o)%12 for _,_,o in use}; frac=any(abs(o-round(o))>.2 for _,_,o in use)
        cur=sum(x[2][round(x[0][5])%12] for x in l); g=(T[b]-cur)/n
        if n>=8 and (offs!={b} or frac): 
            o=np.argsort(-T)[:3]; votes=Counter(int(x[2].argmax()) for x in l if x[4]>=3)
            print(h,l[0][0][1],'|',l[0][0][2],'| read as',dict(use),'| best',[(int(i),round((T[i]-T[b])/n,2)) for i in o],'gain %.2f x %d'%(g,n),'votes',votes.most_common(4))
