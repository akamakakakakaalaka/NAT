"""choose, bar by bar, which GBA voice becomes the lead (sq2), the second voice (sq1) and the bass (wave)"""
import pickle,numpy as np,math
from collections import defaultdict,Counter
from model import W,features,bywin,follows,fit,windows
def pairfeat(r,D,REL,w,a,t):
    """how voice t relates to the lead a in window w"""
    if a is None or a==t or not D[a][w]: return np.zeros(6)
    rl=REL.get(w,{}); dup=max(rl.get((a,t),(0,0))[0],0); d=rl.get((a,t),(0,0))[1]
    A={n.t:n for n in D[a][w]}; m=[n for n in D[t][w] if n.t in A or n.t-1 in A or n.t+1 in A]
    sync=len(m)/max(1,len(D[t][w])); iv=[n.midi-(A.get(n.t) or A.get(n.t-1) or A.get(n.t+1)).midi for n in m]
    return np.array([dup,float(dup>.7),float(dup>.7 and d>2),sync*(dup<.7),float(np.median(iv)<0) if iv else 0,float(3<=abs(np.median(iv))%12<=9) if iv else 0])
class Model:
    def fit(s,DS):
        s.b={}
        for c in('sq2','wave'):
            A=[(x['F'][q],x['Y'].get(q+(c,))) for x in DS for q in x['F']]; A=[(f,y) for f,y in A if y and y[1]>=2]
            X=np.array([f for f,y in A]); y=np.array([float(y[0]>=.6) for f,y in A]); s.b[c]=fit(X,y,np.ones(len(y)),2.0)
        X=[];Y=[]
        for x in DS:
            r=x['r']; lead={}
            for (w,t) in x['F']:
                y=x['Y'].get((w,t,'sq2')); 
                if y and y[0]>=.6 and (w not in lead or y[0]+(t[:3]=='pcm')*.01>lead[w][0]): lead[w]=(y[0]+(t[:3]=='pcm')*.01,t)
            for (w,t),f in x['F'].items():
                y=x['Y'].get((w,t,'sq1'))
                if y and y[1]>=2 and w in lead and lead[w][1]!=t: X.append(np.concatenate([f,pairfeat(r,x['D'],x['REL'],w,lead[w][1],t)])); Y.append(float(y[0]>=.6))
        s.b['sq1']=fit(np.array(X),np.array(Y),np.ones(len(Y)),2.0); return s
    def lead(s,f): return float(np.clip(f@s.b['sq2'],-6,6))
    def bass(s,f): return float(np.clip(f@s.b['wave'],-6,6))
    def second(s,f,p): return float(np.clip(np.concatenate([f,p])@s.b['sq1'],-6,6))
SW=dict(bass=1.2,lead=1.6,second=1.0)
def viterbi(nw,states,emit,sw):
    best={x:(emit(0,x),[x]) for x in states}
    for w in range(1,nw):
        m=max(best.items(),key=lambda q:q[1][0]); nb={}
        for x in states:
            st=best[x]; al=(m[1][0]-sw,m[1][1])
            p=st if st[0]>=al[0] else al
            nb[x]=(p[0]+emit(w,x),p[1]+[x])
        best=nb
    return max(best.values(),key=lambda q:q[0])[1]
def assign(r,M,F=None,REL=None,D=None):
    if F is None: F,REL,D=features(r)
    nw=windows(r); T=list(r.tr)
    dup=lambda w,a,b: a and b and max(REL.get(w,{}).get((a,b),(0,0))[0],REL.get(w,{}).get((b,a),(0,0))[0])>.7
    LB={q:M.lead(f) for q,f in F.items()}; BB={q:M.bass(f) for q,f in F.items()}
    med=lambda w,t: np.median([n.midi for n in D[t][w]])
    def eb(w,t):
        if t is None: return -3.0
        if (w,t) not in F: return -3.2 if any((w,u) in F for u in T) else 0
        return BB[w,t]
    bass=viterbi(nw,T+[None],eb,SW['bass'])
    # the tune of a full song is on a sampled voice (57 of 58 hand-read passages of the later games); a square leads only where none plays
    tune=[any(t[:3]=='pcm' and D[t][w] and t!=bass[w] and med(w,t)>=55 and not dup(w,bass[w],t) and sum(min(n.len,n.gate or n.len) for n in D[t][w])>=12 for t in T) for w in range(nw)]
    def el(w,t):
        if t is None: return -5.5
        if (w,t) not in F: return -5.6 if any((w,u) in F for u in T) else 0
        x=LB[w,t]
        if bass[w]==t or dup(w,bass[w],t) and med(w,t)<=med(w,bass[w])+13: x-=5
        if t[:3]!='pcm' and any(tune[max(0,w-1):w+2]): x-=6
        return x
    lead=viterbi(nw,T+[None],el,SW['lead'])
    def es(w,t):
        if t is None: return -2.2
        if (w,t) not in F: return -2.4 if any((w,u) in F for u in T) else 0
        x=M.second(F[w,t],pairfeat(r,D,REL,w,lead[w],t))
        if t==lead[w] or t==bass[w]: return -8
        if dup(w,lead[w],t): x-=3
        if dup(w,bass[w],t): x-=2
        return x
    second=viterbi(nw,T+[None],es,SW['second'])
    return lead,second,bass
