"""settings library: how each GBC part (sq2 lead, sq1 backing, wave bass) is played, described by the line it plays; nearest-line lookup with held-out test"""
import flat,pickle,math,numpy as np
from collections import Counter,defaultdict
def sec1(n): return n.len*256/n.tempo/99.9
def art(n):
    k='0' if not n.gate else 'f' if n.gate>=.8*n.len else '1' if n.gate<=2 else 'p'
    return k
def desc(N,secf):
    """line features from (t,len,pitch) only"""
    L=np.array([max(.02,secf(n)) for n in N]); P=np.array([n.midi for n in N]); iv=np.abs(np.diff(P)) if len(P)>1 else np.array([0])
    return np.array([np.median(np.log2(L)),np.log2(np.mean(L)),np.percentile(np.log2(L),85),(np.median(P)-66)/12,(iv==0).mean(),((iv>0)&(iv<=4)).mean(),(iv>9).mean()])
WT=np.array([1.2,.7,.8,.6,.5,.5,.5])
def build():
    out=[]
    for g,n in((1,29),(2,40)):
        for i in range(n):
            s=flat.gbc_song(g,i)
            for c in('sq1','sq2','wave'):
                N=[q for q in s[c]['notes'] if (q.vol+q.dvol-q.att)>0 and q.len>1]
                for q in N: q.midi=q.pitch+(24 if c=='wave' else 36)
                if len(N)<8: continue
                out.append(dict(g=g,song=i+1,c=c,N=N,f=desc(N,sec1),maintempo=N[0].tempo))
    return out
if __name__=='__main__':
    L=build(); pickle.dump(L,open('lib.pkl','wb')); print(len(L))
    def summ(x):
        C=Counter((art(n),n.dec) for n in x['N']); A=Counter(); 
        for (a,d),m in C.items(): A[a]+=m
        return dict(art=A,vib=Counter(n.vib for n in x['N']).most_common(1)[0][0],duty=Counter(n.duty if x['c']!='wave' else n.wave for n in x['N']).most_common(1)[0][0],dec=Counter(n.dec for n in x['N']).most_common(1)[0][0])
    for x in L: x['s']=summ(x)
    def ov(a,b):
        sa=sum(a.values());sb=sum(b.values()); return sum(min(a[k]/sa,b[k]/sb) for k in a)
    rng=np.random.default_rng(1)
    for c in('sq2','sq1','wave'):
        X=[x for x in L if x['c']==c]; r=defaultdict(list)
        for x in X:
            # hold out the song itself and near-identical tunes
            Y=sorted((float((((x['f']-y['f'])*WT)**2).sum()),j) for j,y in enumerate(X) if y is not x); Y=[X[j] for d,j in Y if ((x['f']-X[j]['f'])**2).sum()>1e-3]
            for nm,y in(('nearest',Y[0]),('random',X[rng.integers(len(X))])):
                r[nm,'articulation overlap'].append(ov(x['s']['art'],y['s']['art'])); r[nm,'main decay +-1'].append(abs(x['s']['dec']-y['s']['dec'])<=1); r[nm,'duty/wave same'].append(x['s']['duty']==y['s']['duty']); r[nm,'vib same'].append((x['s']['vib'] is None)==(y['s']['vib'] is None))
        print(c,len(X),{k:round(float(np.mean(v)),2) for k,v in r.items()})
