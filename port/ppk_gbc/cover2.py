"""does the arrangement still hold the tune of the GBA original?  share of the original's strongest voices found again, per song, and doubtful spots"""
import pickle,numpy as np,voices,ref,arr
from collections import defaultdict
A=pickle.load(open('arr.pkl','rb')); R=[]
for o in A:
    r=voices.load(o.k,ref.ids(o.k,o.p)); end=o.end; n=end//6+1
    def grid(L): 
        g=[set() for _ in range(n)]
        for t,l,m in L:
            for q in range(max(0,t+3)//6,min(n,max(t+3,t+l+2)//6+1)): g[q].add(round(m)%12)
        return g
    src=grid([(x.t,x.gate if x.gate and x.gate<x.len else x.len,x.midi) for t,N in r.tr.items() for x in N if x.net and x.net>1])
    out=grid([(e.t,max(e.gate or e.len,min(e.len,12)),e.n+(24 if c=='wave' else 36)) for c in('sq1','sq2','wave') for e in o.tr[c] if c=='wave' or e.vol>=4])
    foreign=sum(len(a-b) for a,b in zip(out,src))/max(1,sum(len(a) for a in out)); missing=sum(len(b-a) for a,b in zip(out,src))/max(1,sum(len(b) for b in src))
    empty=sum(1 for a,b in zip(out,src) if b and not a)/max(1,sum(1 for b in src if b))
    # squares silent for a bar or longer while the original plays
    R.append((o.k,o.p,foreign,missing,empty,{c:len(o.tr[c]) for c in o.tr}))
for k in '34567D':
    X=[r for r in R if r[0]==k]; print(k,len(X),'foreign pitch median %.3f p90 %.3f'%tuple(np.percentile([x[2] for x in X],[50,90])),'missing pitch classes %.2f'%np.median([x[3] for x in X]),'silent while original plays median %.3f p90 %.3f'%tuple(np.percentile([x[4] for x in X],[50,90])))
print('most foreign',[(r[0],r[1],round(r[2],2)) for r in sorted(R,key=lambda r:-r[2])[:14]]); print('most silent',[(r[0],r[1],round(r[4],2)) for r in sorted(R,key=lambda r:-r[4])[:14]])
print('few notes',[(r[0],r[1],r[5]) for r in R if sum(r[5][c]>0 for c in('sq1','sq2','wave'))<3])
pickle.dump(R,open('cover2.pkl','wb'))
