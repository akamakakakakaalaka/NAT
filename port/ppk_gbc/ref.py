import json,flat,pickle
from collections import Counter
from align2 import fp
L=json.load(open('listed.json')); V=json.load(open('verid.json'))
def ids(k,pos): return V['%s:%d'%(k,L[k][pos-1]['id'])][0]
def gsong(k,pos): return flat.gba_song(k,ids(k,pos))
def ent(v):   # a track that really plays
    return [n for n in fp(v) if n.vol-n.att>0 or n.inst]
def psgonly(k):
    o=[]
    for i in range(len(L[k])):
        s=gsong(k,i+1)
        if not any(fp(v) for t,v in s.items() if t[:3]=='pcm') and any(fp(v) for v in s.values()): o.append(i+1)
    return o
if __name__=='__main__':
    P={k:psgonly(k) for k in L}
    for k,v in P.items(): print(k,[(p,L[k][p-1]['sec']) for p in v])
    # PSG-only parts inside mixed songs: stretches >= 96 ticks in which only the PSG tracks start notes
    for k in L:
        for i in range(len(L[k])):
            s=gsong(k,i+1)
            if i+1 in P[k]: continue
            pc=sorted((n.t,n.t+n.len) for t,v in s.items() if t[:3]=='pcm' for n in fp(v)); ps=sorted(n.t for t,v in s.items() if t in('sq1','sq2','wave') for n in fp(v)); ns=len({t for t in('sq1','sq2','wave') if s.get(t) and fp(s[t])})
            if not pc or not ps: continue
            end=max(v['end'] for v in s.values()); cur=0; gaps=[]
            for a,b in pc+[(end,end)]:
                if a-cur>=96 and sum(cur<=x<a for x in ps)>=16: gaps.append((cur,a))
                cur=max(cur,b)
            if gaps and k in '36D': print(k,i+1,L[k][i]['label'][-4:],gaps,end)
    json.dump(P,open('psgonly.json','w'))
