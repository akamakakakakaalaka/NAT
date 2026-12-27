import json,pickle,sys
from collections import defaultdict,Counter
import flat,gba
L=json.load(open('listed.json')); V=json.load(open('verid.json'))
def seq(tr):
    """monophonic pitch/onset sequence of one loop pass, repeated notes merged"""
    N=[n for n in tr['notes'] if n.t<tr['end']+1]; return [(n.t,n.pitch) for n in N]
def grams(s,q=6,scale=1.0):
    o=[]
    for i in range(len(s)-q):
        w=s[i:i+q+1]; iv=tuple(round(w[j+1][1]-w[j][1]) for j in range(q)); 
        if len(set(iv))<3: continue
        d=[w[j+1][0]-w[j][0] for j in range(q)]; m=min(d) or 1
        o.append((iv,tuple(round(x/m,1) for x in d)))
    return o
def songs():
    GB={(g,i+1):flat.gbc_song(g,i) for g in (1,2) for i in range(flat.grom(g).n)}
    GA={j+1:flat.gba_song('12',V['12:%d'%s['id']][0]) for j,s in enumerate(L['12'])}
    return GB,GA
if __name__=='__main__':
    GB,GA=songs()
    I=defaultdict(set); ng=Counter()
    for key,s in GB.items():
        for t in('sq1','sq2','wave'):
            G=set(grams(seq(s[t]))); ng[key,t]=len(G)
            for x in G: I[x].add((key,t))
    print('GBA 1&2 -> GBC (share of the GBC melody phrases found in the GBA song)')
    res={}
    for j,s in GA.items():
        hit=defaultdict(set); per=defaultdict(Counter)
        for t,tr in s.items():
            if t=='noise': continue
            for x in set(grams(seq(tr))):
                for kt in I.get(x,()): hit[kt[0]].add((kt[1],x)); per[kt[0]][(kt[1],t)]+=1
        sc=sorted(((len(v)/max(1,sum(ng[k,t] for t in('sq1','sq2','wave'))),k) for k,v in hit.items()),reverse=True)[:3]
        res[j]=[(round(a,2),k,{ '%s>%s'%q:c for q,c in per[k].most_common(6)}) for a,k in sc if a>.08]
        print(j,L['12'][j-1]['sec'],{t:len(tr['notes']) for t,tr in s.items() if len(tr['notes'])},res[j][:2])
    pickle.dump(res,open('pairs.pkl','wb'))
