import pickle,sys,math
import numpy as np
from collections import Counter,defaultdict
import flat,ref,voices
W=96
FAM=['bass','strings','voice','brass','organ','reed','pipe','keys','mallet','pluck','synth','sq1','sq2','wave']
def windows(r): return max(1,-(-r.end//W))
def bywin(r):
    nW=windows(r); D={t:[[] for _ in range(nW)] for t in r.tr}
    for t,N in r.tr.items():
        for n in N:
            if n.t<r.end and n.net>0: D[t][max(0,n.t)//W].append(n)
    return D
def follows(A,B,maxd=14):
    """does B repeat A (same pitch class) with a delay? returns share of B's notes, delay"""
    if len(A)<2 or len(B)<2: return 0,0
    ix=defaultdict(set)
    for n in A: ix[n.t].add(round(n.midi)%12)
    best=(0,0)
    for d in range(-maxd,maxd+1):
        h=sum(1 for n in B if round(n.midi)%12 in ix.get(n.t-d,()))/len(B)
        if h>best[0]+1e-9 or (h==best[0] and abs(d)<abs(best[1])): best=(h,d)
    return best
def features(r,D=None):
    """[(window, track, feature vector)], follow relations"""
    D=D or bywin(r); F={}; REL={}
    songmax=max([n.net for t in r.tr for n in r.tr[t]] or [1])
    medp={t:np.median([n.midi for n in r.tr[t]]) for t in r.tr if r.tr[t]}
    for w in range(windows(r)):
        act={t:D[t][w] for t in D if len(D[t][w])>=1}
        if not act: continue
        med={t:np.median([n.midi for n in N]) for t,N in act.items()}
        order=sorted(med,key=lambda t:-med[t])
        rel={}
        for a in act:
            for b in act:
                if a!=b: rel[a,b]=follows(act[a],act[b])
        REL[w]=rel
        for t,N in act.items():
            fam=Counter(n.sec for n in N).most_common(1)[0][0]
            L=np.array([n.len for n in N],float); G=np.array([(n.gate if n.gate else n.len) for n in N],float)
            net=np.array([n.net for n in N],float); P=np.array([n.midi for n in N])
            dup=[u for u in act if u!=t and rel[t,u][0]>.7]          # tracks that copy this one
            copyof=[u for u in act if u!=t and rel[u,t][0]>.7 and rel[u,t][1]>0]   # this one comes later than its model
            iv=np.abs(np.diff(P)); 
            x=[1,net.max()/15,np.average(net,weights=L)/15,(np.median(P)-66)/12,((np.median(P)-66)/12)**2,min(1,G.sum()/W),len(N)/16,min(3,L.mean()/12),
               float((iv==0).mean()) if len(iv) else 0,float(((iv>0)&(iv<=4)).mean()) if len(iv) else 0,float((iv>12).mean()) if len(iv) else 0,len(set(P.round()))/8,
               order.index(t)/max(1,len(order)-1),float(order[0]==t),float(order[-1]==t),len(dup),float(any(u[:2]=='sq' for u in dup)),float(any(u[:3]=='pcm' for u in dup)),float(bool(copyof)),float(any(u[:3]=='pcm' for u in copyof)),
               float(t[:3]=='pcm'),float(t in('sq1','sq2')),float(t=='wave'),float(t=='sq1'),float(t=='sq2'),
               float(any(n.vib for n in N)),float(any(n.slide for n in N)),float(sum(1 for n in r.tr[t])/max(1,sum(len(v) for v in r.tr.values())))]
            x+=[float(fam==f) for f in FAM]
            # position of the drumless accompaniment: same rhythm as another pcm track (chords)
            chord=max([sum(1 for n in N if n.t in {m.t for m in act[u]})/len(N) for u in act if u!=t and u[:3]=='pcm' and t[:3]=='pcm' and rel[t,u][0]<.7] or [0]); x.append(chord)
            # figure or tune: how much of it comes back at a fixed short distance, how varied the rhythm is, how it stands among the sampled voices
            at={(n.t,round(n.midi)) for n in r.tr[t]}; x.append(max(sum((n.t+q,round(n.midi)) in at or (n.t-q,round(n.midi)) in at for n in N)/len(N) for q in(12,18,24,36,48)))
            io=np.diff(sorted({n.t for n in N})); x.append(len(set((io+1)//3))/5 if len(io) else 0)
            pm=[u for u in act if u[:3]=='pcm' and med[u]>=55 and act[u][0].sec!='bass']; mx=max([max(n.net for n in act[u]) for u in pm] or [15])
            x.append(net.max()/max(1,mx)); x.append(float(t in pm and med[t]>=max(med[u] for u in pm))); x.append(float(any(rel[t,u][0]>.7 for u in act if u=='wave' and u!=t)))
            F[w,t]=np.array(x)
    return F,REL,D
def labels(r,g,sc,d,k0,D):
    """share of the GBC channel's notes in the window that a GBA track plays"""
    Y={}
    for c in('sq1','sq2','wave'):
        gn=defaultdict(list)
        N=voices.extend(g[c],int(r.end/sc)+1,g[c]['loop'])
        b=24 if c=='wave' else 36
        for n in N:
            x=n.vol+n.dvol-n.att
            if (x&3 if c=='wave' else x)<=0: continue
            T=n.t*sc+d
            if 0<=T<r.end: gn[int(T)//W].append((T,round(n.pitch+b+k0)%12))
        for w,L in gn.items():
            for t in D:
                if not D[t][w]: continue
                ix=defaultdict(set)
                for n in D[t][w]: ix[n.t].add(round(n.midi)%12)
                best=0
                for e in range(-1,8):
                    h=sum(1 for T,p in L if p in ix.get(T+e,()))/len(L)
                    best=max(best,h)
                m=len(L); Y[w,t,c]=(best,m)
    top=defaultdict(float)
    for (w,t,c),(h,m) in Y.items(): top[w,c]=max(top[w,c],h)
    return {q:v for q,v in Y.items() if top[q[0],q[2]]>=.6}
def fit(X,y,wt,l2=1.0,it=60):
    b=np.zeros(X.shape[1]); R=np.eye(len(b))*l2; R[0,0]=1e-3
    for _ in range(it):
        p=1/(1+np.exp(-np.clip(X@b,-30,30))); g=X.T@(wt*(p-y))+R@b; H=(X*(wt*p*(1-p))[:,None]).T@X+R
        s=np.linalg.solve(H,g); b-=s
        if abs(s).max()<1e-6: break
    return b
def dataset():
    P=pickle.load(open('pairs3.pkl','rb')); out=[]; seen=set()
    for j,key,(sh,t0,u0,sc,d,k0) in P:
        if key in seen or j in(5,): continue
        seen.add(key)
        g=flat.gbc_song(key[0],key[1]-1); r=voices.load('12',ref.ids('12',j)); F,REL,D=features(r); Y=labels(r,g,sc,d,k0,D)
        out.append(dict(j=j,key=key,g=g,r=r,F=F,REL=REL,D=D,Y=Y,sc=sc,d=d,k0=k0))
    return out
if __name__=='__main__':
    DS=dataset(); pickle.dump(DS,open('ds.pkl','wb')); print(len(DS),'songs',sum(len(x['F']) for x in DS),'window-tracks')
    for c in('sq2','sq1','wave'):
        A=[(x['j'],w,t,x['F'][w,t],x['Y'].get((w,t,c))) for x in DS for (w,t) in x['F']]
        A=[a for a in A if a[4] is not None and a[4][1]>=2]
        X=np.array([a[3] for a in A]); y=np.array([float(a[4][0]>=.6) for a in A]); G=np.array([a[0] for a in A])
        ok=tot=ch=0; pr=np.zeros(len(y))
        for j in set(G):
            tr=G!=j; b=fit(X[tr],y[tr],np.ones(tr.sum()),2.0); pr[~tr]=X[~tr]@b
        by=defaultdict(list)
        for a,p,yy in zip(A,pr,y): by[a[0],a[1]].append((p,yy,a[2]))
        for q in by.values():
            if any(v[1] for v in q): tot+=1; ok+=max(q)[1]; ch+=np.mean([v[1] for v in q])
        acc=((pr>0)==(y>0)).mean()
        print(c,'track right in unseen songs: top pick %.1f%% of %d windows (random pick %.1f%%), yes/no accuracy %.1f%%'%(100*ok/tot,tot,100*ch/tot,100*acc))
