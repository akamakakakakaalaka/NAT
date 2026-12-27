"""GBA song -> normalised voices: loops unrolled to one common length, start lag of the PSG tracks removed, drums split off, true pitch"""
import pickle,json,copy,functools
from collections import Counter,defaultdict
from fractions import Fraction
import ref,flat
from align2 import fp
I=pickle.load(open('inst.pkl','rb'))
KICK='84fab9 03104d 6d89d9 7811b9 242cc7 3274a6 67a468 8300ce da0864 74f145 6597f6 588e82'.split()
SNARE='a5c4d1 6cd166 2e9a8f 21d336 6d961c a6cd0f 7ff515 ccb1f1 f36699 09bd56 e4a19b 82480c 3f9ebf e02bc3 16e6d9 2d8b63 ba7a2d'.split()
SNARE2='bb8041 3b5c46 117814 ad924a'.split()
TOM='eeac76 1a30c0 2d0fcb 19a3dc eb4917 7e2e9b ff2933 b72333 93972c 484b05 20d068 e4ef8f 6f61ea 43bdaf'.split()
CRASH='9d7770 be3ebb 518371 7d287d 63956c 2fc98c 172b4d b9aa90 ccf700 2d6afa'.split()
RIDE='50d7cc'.split()
PERC='a74a1a 011576 59ed48 148a81 7e66be 2092e0 8558f8 365090 a087e7 7050bc'.split()
DROP='3c4bd7 fcbc74 9391eb 6ddc59 f590ad'.split()
CLS={h:c for c,l in (('kick',KICK),('snare',SNARE),('snare2',SNARE2),('tom',TOM),('crash',CRASH),('ride',RIDE),('perc',PERC),('drop',DROP)) for h in l}
def drum(k,inst):
    v=I[k][0].get('%s:%s'%inst[:2])
    if not v: return 'drop' if inst[1] is None or inst[0] else None
    c=CLS.get((v['sound'] or '')[:6])
    if c is None and v['fam']=='voice_sfx': return 'drop'
    return c
# roots settled by how each recording's notes fit the square and wave channels in all games (rootall.py): every one is tuned to a C
ROOT={'4570d5':36,'73b4d8':24,'8d29e2':24,'ad32fc':36,'6b317d':12}
@functools.lru_cache(None)
def info(k,inst):
    x=I[k][0].get('%s:%s'%inst[:2]) or dict(label='strings',fam='strings',off=36); h=(x.get('sound') or '')[:6]
    if h in ROOT: x=dict(x,off=ROOT[h])
    if h=='6b317d': x.update(label='brass_section',fam='brass')           # an orchestra hit, not a slapped bass
    return x
class V: pass
def extend(v,length,loop):
    """notes of a track up to `length`, repeating its loop"""
    N=[n for n in v['notes'] if n.t<v['end']]
    if v['loop'] is None or v['end']<=v['loop']: return [copy.copy(n) for n in N if n.t<length]
    P=v['end']-v['loop']; out=[copy.copy(n) for n in N]; L=[n for n in N if n.t>=v['loop']]; j=1
    if not L: return out
    while v['end']+(j-1)*P<length:
        for n in L:
            m=copy.copy(n); m.t+=j*P; out.append(m)
        j+=1
    return [n for n in out if n.t<length]
def clock(tm):
    """subtick -> time (in 1/256 driver calls) for a tempo list"""
    tm=sorted(tm); tm=([(0,0x80)] if not tm or tm[0][0]>0 else [])+tm; P=[(0,0.0,0x80)]
    for t,v in tm: a,b,c=P[-1]; P.append((t,b+(t-a)*256/max(1,c),v))
    def f(t):
        for a,b,c in reversed(P):
            if t>=a: return b+(t-a)*256/max(1,c)
        return t*2.0
    return f
def inverse(tm):
    f=clock(tm); X=[f(i) for i in range(12001)]
    import bisect
    return lambda s:min(range(max(0,(j:=bisect.bisect_left(X,s))-1),j+2),key=lambda i:abs(f(i)-s))
def warp(T):
    """tracks that run at a tempo of their own are put on the clock of the others"""
    vals=lambda v:[x[1] for i,x in enumerate(v['tempo']) if i+1==len(v['tempo']) or v['tempo'][i+1][0]>x[0]]
    c=Counter(tuple(vals(v)) for t,v in T); top=max(c,key=lambda x:(c[x],len(x)))
    odd=[(t,v) for t,v in T if tuple(vals(v))!=top and any(abs(clock(v['tempo'])(x)-clock(next(w for _,w in T if tuple(vals(w))==top)['tempo'])(x))>6*256/90 for x in (n.t for n in v['notes']))]
    if not odd: return T,None
    ref=next(v for t,v in T if tuple(vals(v))==top)['tempo']
    if len({v['end']-v['loop'] for t,v in T if v['loop'] is not None})>2: ref=[(0,240 if len(top)>4 else 250)]; odd=T      # several clocks at once: one fine common clock
    inv=inverse(ref); out=[]
    for t,v in T:
        if any(t==a for a,b in odd):
            f=clock(v['tempo']); w=dict(v); w['notes']=[]
            for n in v['notes']: m=copy.copy(n); m.t=inv(f(n.t)); m.len=max(1,inv(f(n.t+n.len))-m.t); m.gate=min(m.len,max(1,round(n.gate*m.len/max(1,n.len)))) if n.gate else n.gate; w['notes'].append(m)
            w['end']=inv(f(v['end'])); w['loop']=None if v['loop'] is None else inv(f(v['loop'])); w['tempo']=list(ref); v=w
        out.append((t,v))
    return out,ref
def load(k,sid,S=None):
    S=S or flat.gba_song(k,sid); T=[(t,v) for t,v in S.items() if v['notes']]
    if not T: return None
    T,warped=warp(T)
    ls=[v for t,v in T if v['loop'] is not None]
    if ls:
        # common loop: longest period; other periods must fit into it, otherwise take their multiple while it stays short
        import math
        per=Counter(v['end']-v['loop'] for v in ls); P=max(per); 
        for p in per:
            l=P*p//math.gcd(P,p) if p else P
            if l<=P*2 and l*1.0<30000 and l>P and per[p]>=1 and p>=48: P=l
        pc=[v for t,v in T if t[:3]=='pcm' and v['loop'] is not None] or ls
        st=max(Counter(v['loop'] for v in pc).items(),key=lambda x:(x[1],x[0]))[0]
        st=max(st,max(v['loop'] for v in pc)); end=st+P; loop=st
    else: end=max(max(n.t+n.len for n in v['notes']) for t,v in T); loop=None
    c=Counter(len(v['tempo']) for t,v in T); tm=sorted(max((v['tempo'] for t,v in T),key=lambda x:(c[len(x)],len(x)))); tm=([(0,0x80)] if not tm or tm[0][0]>0 else [])+tm
    while len(tm)>1 and tm[1][0]<=2: tm=[(0,tm[1][1])]+tm[2:]
    if loop is not None:
        # the tempo has to repeat too: move the loop on until it does
        at=lambda t:[v for a,v in tm if a<=t][-1]; ch=[a for a,v in tm]; d=0; P=end-loop
        pts=sorted({loop}|{x for a in ch for x in(a,a-P) if x>=loop})
        for i,t in enumerate(pts):
            if t<ch[-1]-P+1 and at(t)!=at(t+P) and i+1<len(pts) and pts[i+1]-t>2: d=max(d,pts[i+1]-loop)
        if d<P: loop+=d; end+=d
        tm=[x for x in tm if x[0]<end]
    r=V(); r.k=k; r.sid=sid; r.end=end; r.loop=loop; r.tempo=tm; r.tr={}; r.drums=[]; r.hats=[]; r.warped=bool(warped)
    for t,v in T:
        N=extend(v,end+(24 if loop is not None else 10**6),loop)
        if t=='noise': r.hats=N; continue
        for n in N:
            if t[:3]=='pcm':
                c=drum(k,n.inst)
                if c: n.sec=c; r.drums.append(n) if c!='drop' else None; continue
                i=info(k,n.inst); n.midi=n.pitch+i['off']+ (n.det or 0)*4/256; n.sec=i['fam']; n.net=max(0,min(15,(n.vol*8+(n.dvol or 0))*(n.inst[2] or 0)/127/8))
            else:
                n.midi=n.pitch+(24 if t=='wave' else 36); n.sec=t; x=n.vol+n.dvol-n.att
                n.net={0:0,1:4,2:8,3:14,4:11}[max(0,min(4,x))] if t=='wave' else max(0,min(15,x))
                if n.henv: n.net=n.henv>>4
            r.tr.setdefault(t,[]).append(n)
    # start lag of the PSG tracks
    grid=Counter(n.t for t,N in r.tr.items() if t[:3]=='pcm' for n in N); grid.update(n.t for n in r.drums)
    r.lag={}; ph=0
    for t in('sq1','sq2','wave'):
        N=r.tr.get(t)
        if not N: continue
        on=set(grid); ph=max(range(12),key=lambda q:sum(c for t0,c in grid.items() if (t0-q)%12==0)+.5*sum(c for t0,c in grid.items() if (t0-q)%6==0)) if grid else 0
        def sc(d):
            return sum(((n.t-d-ph)%12==0)+.6*((n.t-d-ph)%6==0)+.4*((n.t-d-ph)%8==0)+1.2*((n.t-d) in on) for n in N)-.02*d*len(N)
        r.lag[t]=max(range(0,14),key=sc) if grid else 0
        for n in N: n.t-=r.lag[t]
    if r.hats:
        d=max(range(0,6),key=lambda d:sum(((n.t-d-ph)%6==0)+((n.t-d-ph)%8==0)*.5+((n.t-d-ph)%3==0)*.2 for n in r.hats)-.02*d*len(r.hats)) if grid else 0
        r.lag['noise']=d
        for n in r.hats: n.t-=d
    return r
if __name__=='__main__':
    for k in ref.L:
        lens=[];bad=[]
        for i,s in enumerate(ref.L[k]):
            r=load(k,ref.ids(k,i+1))
            if r is None: print('empty',k,i+1); continue
            sec=0; 
            tr=dict(tempo=r.tempo); from inst import tmap; f=tmap(tr,61.02 if k=='3' else 62.45)
            est=(f(r.end)*2-(f(r.loop)) +10) if r.loop is not None else f(r.end)
            if r.loop is not None and abs(est-s['sec'])>4 and abs((est-10-f(r.loop))/2+f(r.loop)-s['sec'])>4: bad.append((i+1,round(est,1),round(s['sec'],1),r.loop,r.end))
        print(k,'length differs from the rip list:',bad)
