"""is each sampled instrument read at its true pitch?  a part that plays the same line (or an echo of it) on a square or wave channel tells"""
import pickle,numpy as np,ref,voices
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from arr import PSG
def one(a):
    k,p=a; r=voices.load(k,ref.ids(k,p)); out=defaultdict(Counter); T={t:[n for n in v if n.midi is not None] for t,v in r.tr.items()}
    for t,N in T.items():
        if t[:3]!='pcm': continue
        by=defaultdict(list)
        for n in N: by[n.inst[:2] if n.inst else None].append(n)
        for ins,M in by.items():
            M.sort(key=lambda n:n.t)
            if len(M)<8 or len({round(n.midi) for n in M})<3: continue
            for u,Q in T.items():
                if u==t or not Q: continue
                at=defaultdict(set)
                for q in Q: at[q.t].add(round(q.midi))
                for lag in range(-3,25):
                    c=Counter()
                    for n in M:
                        for d in(0,1,-1):
                            if n.t+lag+d in at:
                                for y in at[n.t+lag+d]: c[y-round(n.midi)]+=1
                                break
                    # the interval must follow changes of pitch, not one repeated note
                    if not c: continue
                    d,m=c.most_common(1)[0]; pit={round(n.midi) for n in M if any(round(n.midi)+d in at.get(n.t+lag+e,()) for e in(0,1,-1))}
                    if m>=.75*len(M) and len(pit)>=3 and m>=8: out[ins][(d,u,lag,m,len(M))]=1
    return k,p,{i:list(c) for i,c in out.items()}
if __name__=='__main__':
    L=ref.L; J=[(k,i+1) for k in '34567D' for i in range(len(L[k])) if (k,i+1) not in PSG]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,J,chunksize=4))
    E=defaultdict(lambda:defaultdict(Counter))
    for k,p,o in R:
        for ins,l in o.items():
            for d,u,lag,m,n in l:
                if lag<=3 and u[:3]=='pcm': continue
                E[k,ins][d%12][p]=max(E[k,ins][d%12][p],m)
    bad=0
    for (k,ins),c in sorted(E.items(),key=str):
        if any(d for d in c) : print(k,ins,{d:dict(s) for d,s in sorted(c.items(),key=lambda q:-sum(q[1].values()))}); bad+=1
    print(len(E),'instruments with a doubling part,',bad,'with an interval other than an octave')
