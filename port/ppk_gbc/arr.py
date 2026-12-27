"""Arrange a PPKP GBA song (or a Pawa Poke Dash one) for the four channels of the PPKP 1/2 Game Boy Color driver."""
import copy,math,pickle,functools,json
import numpy as np
from collections import Counter,defaultdict
import ref,voices,model,assign,lib
W=96
RATE={'3':61.02}; GB=99.9
RATE3=json.load(open('rate3.json'))                    # PPKP3's driver slows down when many voices play: driver calls per second measured song by song (tempo.py)
PSG={('3',10),('3',34),('6',8),('6',10),('6',13),('6',15),('6',34),('D',1)}
ID=[20,21,22,23,24,39,40,41]                                   # features that name a channel: not used, a line is judged by how it moves
OFF={('3',60):19}                                     # pitch correction: this instrument's notes fit the other parts only here
class Ev:
    __slots__=('t','len','gate','n','vol','dec','duty','vib','det','pan','slide','src')
    def __init__(s,**k):
        for a in s.__slots__: setattr(s,a,k.get(a))
class Out: pass
class M2(assign.Model):
    def fit(s,DS):
        DS=[dict(x,F={q:cut(f) for q,f in x['F'].items()}) for x in DS]; return super().fit(DS)
FINAL=True                                            # the shipped set also learns from the test bars (scored first without them)
def cut(f): f=f.copy(); f[ID]=0; return f
@functools.lru_cache(None)
def mdl(hold=None):
    DS=pickle.load(open('ds.pkl','rb')); import hand; DS+=hand.extra(hand.DEV+(('|'+hand.TEST) if FINAL else '')); return M2().fit([x for x in DS if x['key']!=hold])
CROWD={(1,21),(1,24),(1,25),(2,22),(2,23),(2,24),(2,25)}
@functools.lru_cache(None)
def library(hold=None):
    L=[x for x in pickle.load(open('lib.pkl','rb')) if (x['g'],x['song']) not in CROWD and (x['g'],x['song'])!=hold and len(x['N'])>=16]
    for x in L:
        T=defaultdict(Counter); D=Counter(); V=Counter()
        for n in x['N']:
            if n.len<=2: continue
            a=lib.art(n); T[round(math.log2(lib.sec1(n))*2)][(a,round(n.gate/n.len,2) if a in 'fp' else 0,n.dec)]+=1; D[n.duty if x['c']!='wave' else n.wave]+=1; V[n.vib]+=1
        x['T']={b:c.most_common(1)[0][0] for b,c in T.items()}; x['cnt']={b:sum(c.values()) for b,c in T.items()}; x['duty']=D.most_common(1)[0][0]; x['vib']=next((v for v,m in V.most_common() if v),None) if V[None]<.7*sum(V.values()) else None
        x['det']=Counter(n.det for n in x['N']).most_common(1)[0][0]
    return L
DUTY=dict(strings=(3,1),voice=(2,0),brass=(1,2),organ=(3,2),pipe=(2,3),reed=(3,1),keys=(2,3),mallet=(2,3),pluck=(1,0),synth=(2,1))
def patch(c,N,secf,fam,hold=None):
    f=lib.desc(N,secf); best=None
    for x in library(hold):
        if x['c']!=c or not x['T']: continue
        d=float((((f-x['f'])*lib.WT)**2).sum())
        if c!='wave' and fam in DUTY and x['duty'] not in DUTY[fam]: d+=.35
        if c=='wave' and x['duty'] not in(7,8,10,11,12): d+=1
        if best is None or d<best[0]: best=(d,x)
    return best[1]
def settings(P,s):
    """articulation the library song uses for a note of this length (seconds)"""
    b=round(math.log2(max(.03,s))*2); q=min(P['T'],key=lambda x:(abs(x-b),-P['cnt'][x])); a,fr,dec=P['T'][q]
    if q!=b and a=='1' and dec: dec=max(1,min(7,round(dec*2**((b-q)/2*.6))))     # the fade follows the note length
    return a,fr,dec
def raw(n): return (n.vol*8+(n.dvol or 0))*(n.inst[2] or 0)/127/8 if n.sec[:2]!='sq' and n.sec!='wave' and n.inst else n.net
def fold(N,down=2,on=True):
    """'the same note again, quieter' is an echo that the GBC versions leave to the hardware envelope"""
    o=[]
    if not on:
        for n in N:
            m=copy.copy(n); m.echo=0; o.append(m)
        return o
    for n in N:
        if o and n.sec[:2]!='sq' and round(o[-1].midi)==round(n.midi) and n.net<=o[-1].net-down and n.t<=o[-1].t+o[-1].len+1:
            p=o[-1]; p.len=n.t+n.len-p.t; p.echo=1; continue
        m=copy.copy(n); m.echo=0; o.append(m)
    return o
def shift(r,d):
    for N in r.tr.values():
        for n in N: n.t+=d
def tempo_at(r):
    T=sorted(r.tempo) or [(0,0x80)]
    return lambda t: next((v for a,v in reversed(T) if a<=t),T[0][1])
def arrange(k,p,S=None,hold=None,info=None):
    r=voices.load(k,ref.ids(k,p),S)
    if r is None: return None
    for (kk,i),o in OFF.items():
        if k==kk:
            for t,N in r.tr.items():
                for n in N:
                    if t[:3]=='pcm' and n.inst[1]==i: n.midi=n.pitch+o
    rt=RATE3[str(p)] if k=='3' else 62.45; tp=tempo_at(r); secf=lambda n: n.len*256/max(1,tp(n.t))/rt
    o=Out(); o.k=k; o.p=p; o.end=r.end; o.loop=r.loop; o.tempo=[(t,max(1,min(255,round(v*rt/GB)))) for t,v in (sorted(r.tempo) or [(0,0x80)])]
    o.psg=(k,p) in PSG or not any(t[:3]=='pcm' for t in r.tr) and bool(r.tr); o.tr=dict(sq1=[],sq2=[],wave=[],noise=[]); o.sel=None; lagless=lambda n:n
    if o.psg: verbatim(o,r,rt)
    elif r.tr: parts(o,r,rt,secf,tp,hold)
    drums(o,r)
    for c in('sq1','sq2','wave'): o.tr[c]=tidy(o.tr[c],o.end,o.loop)
    return o
def tidy(E,end,loop):
    """sorted, one note at a time, nothing past the end; a note that crosses the loop point is started again there"""
    E=sorted((e for e in E if 0<=e.t<end),key=lambda e:e.t); o=[]
    for e in E:
        if o and o[-1].t==e.t: o[-1]=e; continue
        o.append(e)
    for i,e in enumerate(o):
        nx=o[i+1].t if i+1<len(o) else end
        if e.t+e.len>nx: e.len=nx-e.t
        if loop is not None and e.t<loop<e.t+e.len: e.len=loop-e.t
        if e.gate and e.gate>=e.len: e.gate=max(1,e.len-1) if e.len>1 else 0
        if e.gate==0 and e.t+e.len<nx: e.gate=max(1,e.len-1)          # nothing follows at once: the note must be ended
    return o
def sld(n,rt): return n.slide and (n.slide[0],n.slide[1],max(1,round((n.slide[2] if n.slide[2]<0x8000 else 0x10000-n.slide[2])*rt/GB))*(1 if n.slide[2]<0x8000 else -1)&0xFFFF) if n.slide and n.slide[2] else None
def rng(m,lo,hi):
    m=round(m)
    while m<lo: m+=12
    while m>hi: m-=12
    return m
def verbatim(o,r,rt):
    for c in('sq1','sq2','wave'):
        for n in r.tr.get(c,()):
            x=max(0,min(15,n.vol+n.dvol-n.att))
            if x<=0: continue
            o.tr[c].append(Ev(t=n.t,len=n.len,gate=n.gate,n=rng(n.midi,24 if c=='wave' else 36,107)-(24 if c=='wave' else 36),vol=min(3,x) if c=='wave' else x,dec=min(7,n.dec),duty=n.wave if c=='wave' else n.duty&3,vib=n.vib,det=n.det,pan=n.pan,slide=sld(n,rt),src=c))
    o.sel=(['sq2'],['sq1'],['wave'])
def runs(sel,D,T0):
    """[(track, notes)] of consecutive windows that use the same track"""
    out=[]
    for w,t in enumerate(sel):
        if t is None: out.append((None,[])); continue
        if out and out[-1][0]==t: out[-1][1].extend(D[t][w])
        else: out.append((t,list(D[t][w])))
    return [(t,N) for t,N in out if t and N]
def k0st(k): return k in '36D'                          # games with PSG-only songs of their own: their recipe is used
def parts(o,r,rt,secf,tp,hold):
    ph=(W-(r.loop or 0)%W)%W; shift(r,ph); r.end+=ph
    F,REL,D=model.features(r); F={q:cut(f) for q,f in F.items()}; M=mdl(hold)
    L,S,B=assign.assign(r,M,F,REL,D); shift(r,-ph); r.end-=ph; o.sel=(L,S,B); nw=len(L)
    if not any(L):                                    # a lone high voice is the melody, not a bass
        q=[n.midi for w,t in enumerate(B) if t for n in D[t][w]]
        if q and np.median(q)>=62: L,B=B,[None]*nw; o.sel=(L,S,B)
    tw=lambda t:(t+ph)//W; st=k0st(o.k)
    # where a square plays the chosen line itself, its notes are the composer's own square version: they are used, at one octave for the whole line
    alias={}; house={}
    def own(sel,other):
        for t in {t for t in sel if t and t[:3]=='pcm'}:
            ws=[w for w,u in enumerate(sel) if u==t and D[t][w]]; best=None
            for u in('sq2','sq1'):
                if not D.get(u): continue
                q=[]
                for w in ws:
                    a=REL.get(w,{}).get((t,u),(0,0)); b=REL.get(w,{}).get((u,t),(0,0))
                    if D[u][w] and a[0]>=.8 and b[0]>=.8 and abs(a[1])<=2: q.append(w)
                if len(q)>=.5*len(ws) and (best is None or len(q)>len(best[1])): best=(u,q)
            if best:
                u,q=best; alias[t]=(u,12*round(float(np.median([np.median([n.midi for n in D[u][w]])-np.median([n.midi for n in D[t][w]]) for w in q]))/12))
                N=[n for w in q for n in D[u][w]]; md=lambda f:Counter(f(n) for n in N).most_common(1)[0][0]
                house[t]=dict(duty=md(lambda n:n.duty&3),dec=min(7,md(lambda n:n.dec)),vib=md(lambda n:n.vib),gate=md(lambda n:-1 if n.gate==1 else round(4*n.gate/n.len)/4 if n.gate else 0),det=md(lambda n:n.det))
                for w in q:
                    sel[w]=u
                    if other[w]==u: other[w]=None
        return sel
    L=own(list(L),S:=list(S)); S=own(S,[None]*nw); o.sel=(L,S,B)
    def dbl(w,t):                                     # a square that plays the same line: its settings are the composer's own for this line
        return [u for u in('sq2','sq1') if u!=t and D.get(u) and D[u][w] and max(REL.get(w,{}).get((t,u),(0,0))[0],REL.get(w,{}).get((u,t),(0,0))[0])>.7]
    def refnet(t):
        x=[raw(n) for n in r.tr[t] for _ in range(max(1,n.len//6)) if n.net>1]; return float(np.percentile(x,75)) if x else 8
    def level(n,ref_,base,lo,hi):
        q=math.log2(max(.05,raw(n)/max(.5,ref_))); return max(lo,min(hi,round(base+(1.5 if q>0 else 3.3 if st else 5)*q)))
    def line(c,sel,base,lo,hi):
        R=runs(sel,D,0); grp=defaultdict(list)
        for t,N in R:
            for n in N: grp[t,n.sec].append(n)
        P={}
        for (t,fam),N in grp.items():
            N2=fold(sorted(N,key=lambda n:n.t))
            if len(N2)>=8: P[t,fam]=patch(c,N2,secf,fam,hold)
        allN=fold(sorted((n for t,N in R for n in N),key=lambda n:n.t))
        if not allN: return
        P0=patch(c,allN,secf,Counter(n.sec for n in allN).most_common(1)[0][0],hold); med={}
        for t in {t for t,N in R}:
            q=[n.midi for n in D_all(t,sel,D)]; med[t]=(np.median(q),np.percentile(q,90))
        for t,N in R:
            q=P.get; ref_=refnet(t); up=0
            if c!='wave':
                al=alias.get(t) if alias.get(t) and alias[t][0] in med else None; m0,m9=med[al[0]] if al else med[t]
                if m0<56: up=12*math.ceil((56-m0)/12)
                elif c=='sq2' and m0>=75 and m9>=82 or c=='sq1' and (m0>=74 and m9>=83 or m9>=90): up=-12
                if al: up+=al[1]
            if st and r.k!='3' and o.loop is None and c!='wave':
                # PPKP6 9->10, 12->13: the played note lies an octave under the square that doubles the line, its echo at the square's own pitch
                on={}; NN=sorted(N,key=lambda n:n.t); rep=sum(round(a.midi)==round(b.midi) and raw(b)<raw(a)*.7 for a,b in zip(NN,NN[1:]))
                for u in('sq1','sq2'):
                    for n in r.tr.get(u,()): on.setdefault(n.t,[]).append(n.midi)
                q=[round(max(x-n.midi for x in on[n.t] if abs((x-n.midi+6)%12-6)<.6)) for n in NN if any(abs((x-n.midi+6)%12-6)<.6 for x in on.get(n.t,()))]
                if rep>=2 and len(q)>=.6*len(NN): up=max(-24,min(12,int(np.median(q))//12*12-12))
            prev=None
            for n in fold(N,on=not st):
                x=P.get((t,n.sec),P0); s=secf(n); w=tw(n.t); a,fr,dec=settings(x,s); duty=x['duty']; vib=n.vib or x['vib']; det=0; sl=sld(n,rt); g=n.gate
                short=n.gate and n.gate<.8*n.len and not n.echo
                if t[:2]=='sq':                       # the composer's own square part: length, fade, duty and vibrato stay
                    duty=n.duty&3; gate=n.gate; dec=min(7,n.dec); vib=n.vib or (x['vib'] if c=='sq2' and s>.3 else None); det=n.det
                else:
                    if al:                            # bars in which that square rests or varies: the sampled voice's notes with the square's settings
                        h=house[t]; duty=h['duty']; dec=h['dec']; vib=h['vib']; det=h['det']; gate=1 if h['gate']==-1 else 0 if h['gate']==0 else min(n.len,max(1,round(n.len*h['gate'])))
                    else:
                        db=dbl(w,t); m=None
                        if db: m=next((q for q in D[db[0]][w] if abs(q.t-n.t)<=1),None) or D[db[0]][w][0]
                        if m is not None:
                            duty=m.duty&3; vib=m.vib or vib
                            if m.dec and not(a=='1'): dec=min(7,m.dec)
                            sl=sl or sld(m,rt)
                        if a=='1': gate=1
                        elif short: gate=n.gate
                        elif not n.gate and not n.echo and a=='0': gate=0
                        elif a=='p': gate=max(1,round(n.len*fr))
                        elif a=='f': gate=max(1,round(n.len*fr))
                        else: gate=max(1,n.len-1)
                        if a!='1' and s>.2 and dec==0: dec=2
                        if st:                            # PSG-only recipe: the written length, release 1, vibrato on long notes only
                            gate=n.gate if n.gate and n.gate<n.len else 0 if not n.gate else n.len-1; dec=1; vib=vib if s>.45 else None
                        det=x['det'] if c=='sq1' and abs(x['det'])<=5 else 0
                v=level(n,ref_,base,lo,hi) if not(c=='sq1' and t=='sq1' and 4<=ref_<=9) else max(lo,n.net); echo12=0
                if st and r.k!='3' and o.loop is None and prev is not None and round(prev.midi)==round(n.midi) and raw(n)<raw(prev)*.7 and n.t<=prev.t+prev.len+1: echo12=12   # PPKP6 9->10, 12->13: the echo sits an octave up
                else: prev=n
                o.tr[c].append(Ev(t=n.t,len=n.len,gate=gate,n=rng(n.midi+up+echo12,37,100)-36,vol=max(lo,min(hi,round(v))),dec=dec,duty=duty,vib=vib,det=det,pan=3,slide=sl,src=t))
    line('sq2',L,11 if st else 12,3,15)
    line('sq1',S,8 if st else 6.5,2,10)
    if not st:                                        # nine in ten GBC leads carry vibrato; a lead written without gets the usual one (backings stay as written: 10 of 10 pairs kept it so)
        E=o.tr['sq2']
        if E and sum(bool(e.vib) and e.vib[2]>0 for e in E)<.2*len(E):
            for e in E: e.vib=e.vib or (6,120,5)
    bass(o,r,B,D,secf,hold,rt)
    under(o) if st and o.loop is None else fill(o,r,tp,rt)
def D_all(t,sel,D): return [n for w,u in enumerate(sel) if u==t for n in D[t][w]] or [n for N in D[t] for n in N]
def bass(o,r,B,D,secf,hold,rt):
    R=runs(B,D,0)
    if not R: return
    allN=fold(sorted((n for t,N in R for n in N),key=lambda n:n.t)); 
    up={}
    for t in {t for t,N in R}:
        for fam in {n.sec for tt,N in R if tt==t for n in N}:
            m=np.median([n.midi for tt,N in R if tt==t for n in N if n.sec==fam]); up[t,fam]=min((0,12,24) if m<55 else (-12,) if m<78 else (-12,-24),key=lambda s:(abs(m+s-47),-s))
    P=patch('wave',allN,secf,None,hold); st=k0st(o.k)
    for t,N in R:
        for n in fold(N,on=not st):
            s=secf(n); a,fr,dec=settings(P,s); short=n.gate and n.gate<.8*n.len and not n.echo
            if short: gate=n.gate
            elif a=='1': gate=max(1,min(4,n.len-1))
            elif not n.gate and not n.echo: gate=0
            elif a in 'pf': gate=max(1,round(n.len*fr))
            else: gate=max(1,n.len-1)
            if t=='wave': v=max(1,min(3,n.vol+n.dvol-n.att)) or 3; gate=n.gate; dec=min(7,n.dec); wv=n.wave
            else:
                v=3 if n.net>=9 else 2 if n.net>=5 else 1; wv=P['duty']
                if st: gate=n.gate if n.gate and n.gate<n.len else 0 if not n.gate else n.len-1; dec=0; wv=12
            o.tr['wave'].append(Ev(t=n.t,len=n.len,gate=gate,n=rng(n.midi+up[t,n.sec],26,84)-24,vol=v,dec=dec,duty=wv,vib=n.vib,det=0,pan=3,slide=sld(n,rt),src=t))
def under(o):
    """PPKP6 9->10: in a jingle with no second voice the other square doubles the melody an octave below"""
    S=sorted((e.t,e.t+e.len) for e in o.tr['sq1'])
    for e in o.tr['sq2']:
        if not any(a<e.t+e.len and b>e.t for a,b in S):
            m=copy.copy(e); m.n=e.n-12 if e.n>=13 else e.n; m.src='under'; m.vol=max(2,e.vol-1); o.tr['sq1'].append(m)
def fill(o,r,tp,rt):
    """where the backing has nothing to play, it repeats the melody late, quieter and slightly flat, as PPKP 1/2 do"""
    L=sorted(o.tr['sq2'],key=lambda e:e.t); S=sorted(o.tr['sq1'],key=lambda e:e.t); busy=[(e.t,e.t+e.len) for e in S]
    ends=[]; cur=0
    for a,b in busy+[(o.end,o.end)]:
        if a-cur>=48: ends.append((cur,a))
        cur=max(cur,b)
    if not ends: return
    step=256/max(1,tp(0))/rt; d=min((17,13,11,7),key=lambda x:abs(x*step-.24)); a=[]
    for e in L:
        if e.len<3: continue
        for g0,g1 in ends:
            if g0<=e.t+d<g1-2:
                m=copy.copy(e); m.t=e.t+d; m.len=min(e.len,g1-m.t); m.vol=max(2,e.vol-7); m.det=-2; m.src='echo'; a.append(m); break
    o.tr['sq1'].extend(a)
SN={'3':0x56,'6':0x5E,'D':0x5E}
PRI=dict(crash=4,snare=6,snare2=6,kick=5,tom=3,perc=2,ride=1,hat=0)
KL={'3':22.4,'4':10.0,'5':27.6,'6':21.3,'7':17.0,'D':17.0,'12':18.0}          # usual loudness of the kick in each game
def drums(o,r):
    k=r.k; H={}
    def put(t,c,num,att):
        if t<0 or t>=o.end: return
        q=H.get(t)
        if q is None or (PRI[c],-att)>(PRI[q[0]],-q[2]): H[t]=(c,num,max(0,min(15,att)))
    kicks=Counter((n.inst[1],round(n.pitch)) for n in r.drums if n.sec=='kick'); kmain=kicks.most_common(1)[0][0] if kicks else None
    smain=Counter((n.inst[1],round(n.pitch)) for n in r.drums if n.sec=='snare').most_common(1); smain=smain[0][0] if smain else None
    toms=sorted({round(n.pitch) for n in r.drums if n.sec=='tom'})
    K=(0x51,0x50) if k in '36D' else (0x50,0x51)
    jing=k in '6D' and o.loop is None and not o.psg and o.end<=480        # PPKP6 9->10 and 12->13: crash on the first beat, sound 5E for the snares, no quiet hats
    for n in r.drums:
        x=(n.vol*8+(n.dvol or 0))*(n.inst[2] or 0)/127/8*18/KL[k]
        if x<7: continue                              # ghost hits: the GBC versions leave them out
        soft=max(0,12.5-.5*x)
        if (voices.info(k,n.inst).get('sound') or '')[:6]=='43bdaf': put(n.t,'perc',0x54,2); continue
        if (voices.info(k,n.inst).get('sound') or '')[:6]=='be3ebb': put(n.t,'crash',0x56,max(1,round(soft-1))); continue      # PPKP3 33->34: the composer's own choice for this hit
        if n.sec=='kick': a=K[0] if (n.inst[1],round(n.pitch))==kmain or n.inst[1]==kmain[0] and abs(n.pitch-kmain[1])<=1 else K[1]; put(n.t,'kick',a,max(1,round(soft)))
        elif n.sec=='snare': lowhit=smain is not None and n.inst[1]==smain[0] and n.pitch<=smain[1]-2; put(n.t,'snare',0x52 if lowhit else SN.get(k,0x59),max(1,round(soft-1.5)))
        elif n.sec=='snare2': put(n.t,'snare2',0x5E if jing else 0x52,4 if jing else max(1,round(soft-1)))
        elif jing and n.sec=='tom' and n.t<=2: put(0,'crash',0x5B,5)
        elif n.sec=='tom': put(n.t,'tom',0x5A if len(toms)>1 and n.pitch<=toms[(len(toms)-1)//2] else 0x5D,max(2,round(soft)))
        elif n.sec=='crash': put(n.t,'crash',0x5B,max(4,round(soft)))
        elif n.sec=='ride': put(n.t,'ride',0x55,round(4+soft))
        elif n.sec=='perc': put(n.t,'perc',0x54,round(1+soft))
    if jing: r.hats=[n for n in r.hats if n.vol+n.dvol+n.att<11]
    hd=0 if o.psg else 2 if k in '36D' else 6
    for n in r.hats:
        i=round(n.n)
        if not 0x50<=i<=0x5F: continue
        if k=='3' and i==0x50: i=0x59                 # PPKP3's own sound 50 is what the GBC games call 59, a snare
        att=n.vol+n.dvol+n.att
        c={0x54:'hat',0x55:'hat',0x5B:'crash',0x50:'kick',0x51:'kick'}.get(i,'snare' if i in(0x52,0x53,0x56,0x59,0x5C,0x5E) else 'tom')
        if att>=15 and not o.psg: continue
        put(n.t,c,i,att-(hd if c=='hat' else 0) if c!='hat' or o.psg else max(3,att-hd))
    T=sorted(H); o.tr['noise']=[Ev(t=t,len=(T[i+1] if i+1<len(T) else o.end)-t,n=H[t][1],vol=H[t][2],src=H[t][0],gate=0) for i,t in enumerate(T)]
    for e in o.tr['noise']:
        if o.loop is not None and e.t<o.loop<e.t+e.len: e.len=o.loop-e.t
def main():
    from concurrent.futures import ProcessPoolExecutor
    J=[(k,p+1) for k in '34567D' for p in range(len(ref.L[k]))]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(arrange,[j[0] for j in J],[j[1] for j in J],chunksize=8))
    pickle.dump([r for r in R],open('arr.pkl','wb')); print(sum(r is not None for r in R),'of',len(R)); print('empty',[j for j,r in zip(J,R) if r is None or not any(r.tr.values())]); print('no lead',[j for j,r in zip(J,R) if r and not r.tr['sq2'] and any(r.tr.values())])
if __name__=='__main__':
    import arr; arr.main()
