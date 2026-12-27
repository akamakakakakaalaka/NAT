"""GAX songs arranged for the SNES sound chip: eight voices, 64 KB, samples and habits of the chosen SNES sets"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,pickle,glob,math,collections,subprocess,numpy as np
HH='work/snes'; sys.path.insert(0,HH)
import parts as PT,spcfile as F,snd as SN; from aff import A,SUST
FS=32000; RT=[0,2048,1536,1280,1024,768,640,512,384,320,256,192,160,128,96,80,64,48,40,32,24,20,16,12,10,8,6,5,4,3,2,1]
def adsr(a1,a2,sec=1.2):
    """envelope 0..1 at 250 steps a second"""
    n=int(sec*250); o=np.zeros(n); e=0; st=0; ar=a1&15; dr=(a1>>4&7)*2+16; sl=((a2>>5)+1)*256; sr=a2&31; t=0.; i=0; step=FS/250
    while i<n:
        if st==0: per=1 if ar==15 else RT[ar*2+1]; e=min(2047,e+(1024 if ar==15 else 32)); 
        elif st==1: per=RT[dr]; e-=((e-1)>>8)+1
        else:
            per=RT[sr]
            if not per: o[i:]=e; break
            e-=((e-1)>>8)+1
        e=max(0,e); t+=per
        while i<n and t>=(i+1)*step: o[i]=e; i+=1
        if st==0 and e>=2016: st=1
        if st==1 and e<=sl: st=2
        if st==2 and e<=0: break
    return o/2047
FIT=None
def fit(c):
    """nearest hardware envelope for a level curve a game drew by software"""
    global FIT
    if FIT is None: FIT=[((d<<4)|0x8f,(s<<5)|r) for d in range(8) for s in range(8) for r in (0,8,12,14,16,18,20,22,24,26,28)]; FIT=(FIT,np.array([adsr(*x,sec=1.0) for x in FIT]))
    e=c[2].astype(float)*c[3]; e=e[:max(1,min(int(c[4]),len(e)))]; e/=e.max()+1e-9; pk=int(np.argmax(e>.9)); ar=15 if pk<1 else next((a for a in range(14,1,-1) if 64*RT[a*2+1]/FS*250>=pk),2); q=e[pk:pk+250]; T=FIT[1][:,:len(q)]; d=np.abs(np.maximum(20*np.log10(T+1e-3),-40)-np.maximum(20*np.log10(q+1e-3),-40)).mean(1); a,b=FIT[0][int(d.argmin())]; return (a&0xf0)|ar,b
def boost(v):
    """quiet recordings louder by whole doublings: the scale of every block goes up, the waveform stays the same"""
    k=int(math.floor(math.log2(30000/max(v['peak'],1)))); b=np.frombuffer(v['brr'],np.uint8)
    if k<1: return
    sh=[int(x)>>4 for x,d in zip(b[::9],b.reshape(-1,9)[:,1:].any(1)) if d]
    k=min(k,12-max(sh)) if sh else 0
    while k>0:
        c=b.copy(); m=c[::9]; c[::9]=(np.minimum((m>>4)+k,12)<<4|(m&15)).astype(np.uint8); x=SN.unroll(c.tobytes(),v['loop'])[0]; p=float(abs(x.astype(int)).max())
        if p<=31500 and p>v['peak']*2**k*.9: v['brr']=c.tobytes(); v['peak']=p; v['up']=k; return
        k-=1
def attack(x,p):
    """the SNES game's envelope may swell in slowly: struck and plucked parts start at once, held ones within the note"""
    if not p['drum'] and p['c'] in NOISY: return x
    a,b=x; t=lambda k:64*RT[k*2+1]/FS if k<15 else 0; lim=.4*p['len'] if not p['drum'] and p['c'] in SUST else .012; k=a&15
    while k<15 and t(k)>max(lim,.012): k+=1
    return ((a&0xf0)|k,b)
NOISY=(119,120,121,122,125,126,127)
class Bank:
    def __init__(s):
        s.S=pickle.load(open(HH+'/snd.pkl','rb')); s.P=np.load(HH+'/cls_snes.npz')['both']; f=HH+'/mylab.json'; s.my=json.load(open(f)) if os.path.exists(f) else {}; bad=set(); f=HH+'/tune.json'; s.tune=json.load(open(f)) if os.path.exists(f) else {}; f=HH+'/own_key.json'; s.own=json.load(open(f)) if os.path.exists(f) else {}
        for h,v in s.S.items():
            p=np.zeros(256); p[:128]=s.P[v['x'],:128]; q=s.P[v['x'],128:]; p[128:128+len(q)]=q; m=s.my.get(h)
            if m:
                p*=.15
                for c in m['c']: p[c]+=.85/len(m['c'])
                if m.get('bad'): bad.add(h)
                if 'rot' in m: v['m0']+=m['rot']
                if 'pitched' in m: v['pitched']=m['pitched']
            v['m0']=s.tune.get(h,v['m0']) if not (m and 'rot' in m) else v['m0']
            v['key']=s.own.get(h,(1.,0.)); boost(v); v['aff']=p@A; u=v['uses']; v['nn']=sum(x['n'] for x in u.values()); c=collections.Counter()
            for x in u.values():
                for a,k in x['adsr']: c[a]+=k
            (a1,a2,g),_=c.most_common(1)[0]; e=v['cur'][3][:max(1,min(int(v['cur'][4]),250))].astype(float); soft=len(e)>20 and e.min()<.55*e.max()
            v['env']=(a1,a2) if a1&128 and a1&15 and not soft else fit(v['cur']); pit=np.array(v['pit'],float); ks=v['m0']+12*np.log2(pit/4096); v['lo'],v['hi']=float(np.percentile(ks,4)),float(np.percentile(ks,96)); vb=[x['vibp'] for x in u.values() if x['vib']>.3 and x['vibp'][0]>8]; v['vb']=vb[0] if vb else None; v['kb']=len(v['brr'])/1024
        for h in bad: del s.S[h]
        s.by=collections.defaultdict(list); [s.by[i].append(h) for h,v in s.S.items() for i in v['uses']]; s.H={int(k):v for k,v in json.load(open(HH+'/habits.json')).items()}; s.X={}
    def energy(s,h,m,env=None):
        """loudness (root of the energy in one second) at full volume, m = semitones over the native rate"""
        env=env or s.S[h]['env']; k=(h,round(m),env)
        if k not in s.X:
            v=s.S[h]
            if 'wav' not in v: v['wav']=SN.unroll(v['brr'],v['loop'])
            x,ls=v['wav']; y=SN.play(x,len(x),ls,4096*2**(round(m)/12),FS)/32768; e=adsr(*env,sec=1.05); s.X[k]=float(np.sqrt(((y*np.interp(np.arange(FS)/FS*250,np.arange(len(e)),e))**2).sum())); 
        return s.X[k]
    def score(s,h,p):
        """fit of a sample for a part: dict(c, lo, hi, med, len, drum)"""
        v=s.S[h]; c=p['c']+(128 if p['drum'] else 0); a=v['aff'][c]
        if not p['drum']:
            if not v['pitched']: a*=1 if p['c'] in NOISY else .75 if p['c'] in(116,118) else .45 if p['c'] in(47,117) else .25 if p['c']>119 else .04
            elif p['c'] in NOISY: a*=.3
            if v['pitched'] and p['hi']-v['m0']>23.5: a*=.2
            a-=(.018 if v['pitched'] else 0)*min(20,max(0,p['hi']-v['hi']-4)+max(0,v['lo']-4-p['lo'])); a-=.1*(v['clear']<.7 and p['c'] not in NOISY)
            L=p['len']; lv=np.interp(L,[0,.1,.2,.35,.6,.9],[0]+v['lv'])
            if p['c'] in SUST: a-=.4*min(1,max(0,-lv-9)/25)
            elif L>.45 and v['lv'][4]>-3: a-=.12
        else: a-=.05*(v['pitched'] and v['clear']>.97 and p['c'] in(35,36,38,40,42,44,46,49,57))
        if not p['drum'] and v['pitched'] and p['c'] not in NOISY and p['c']!=47: a-=(0 if p['c'] in(6,7,16,17,18,19,20,29,30) else .35)*max(0,.8-v['key'][0])+.25*(v['key'][1]>.5)      # its own key must be heard
        a-=.06*(v['nn']<8); return float(a)
BK=None
def bank():
    global BK
    if BK is None: BK=Bank()
    return BK
def level(n): return n['a']
def describe(N,D):
    """parts of a song: {key: dict(c, e, notes, drum, lo, hi, med, len, w)}"""
    P={}
    for n in N: P.setdefault((n['c'],n['e'],0),[]).append(n)
    o={}
    for k,L in P.items(): ks=np.array([n['k'] for n in L]); o[k]=dict(c=k[0],drum=False,n=len(L),lo=float(np.percentile(ks,5)),hi=float(np.percentile(ks,95)),med=float(np.median(ks)),len=float(np.percentile([(n['z']-n['t'])/PT.FR for n in L],70)),w=float(sum((n['a']**.7)*min(1.5,(n['z']-n['t'])/PT.FR) for n in L)))
    for k in {d[1] for d in D}: L=[d for d in D if d[1]==k]; o[(k,0,1)]=dict(c=k,drum=True,n=len(L),lo=60,hi=60,med=60,len=.2,w=float(sum(d[2]**.7*.2 for d in L)))
    t=sum(p['w'] for p in o.values())+1e-9
    for p in o.values(): p['w']=max(p['w']/t,.012)
    return o
def choose(P,sets,home,budget):
    """a sample for every part: the home set first, the other chosen sets where it has nothing fitting"""
    B=bank(); C={}
    for k,p in P.items():
        L=[]; seen=set()
        for i in sets:
            for h in B.by.get(i,()):
                if h in seen: continue
                seen.add(h); a=B.score(h,p)+(.16 if home in B.S[h]['uses'] else 0); L.append((a-.0012*B.S[h]['kb'],h))
        L.sort(reverse=True); C[k]=L[:40]
    X={k:0 for k in P}; size=lambda X:sum(len(B.S[h]['brr']) for h in {C[k][j][1] for k,j in X.items()})
    # two different leads should not share one sample when a near-equal one exists
    for k in sorted(P,key=lambda k:-P[k]['w']):
        used={C[q][X[q]][1] for q in P if q!=k and P[q]['c']!=P[k]['c'] and P[q]['w']>P[k]['w']}
        for j,(a,h) in enumerate(C[k][:12]):
            if a<C[k][0][0]-.07: break
            if h not in used: X[k]=j; break
    n=0
    while size(X)>budget and n<200:
        n+=1; s0=size(X); best=None
        for k in P:
            for j in range(len(C[k])):
                if j==X[k]: continue
                Y=dict(X); Y[k]=j; g=s0-size(Y)
                if g<=0: continue
                loss=(C[k][X[k]][0]-C[k][j][0])*(P[k]['w']**.5)+1e-4; r=loss/min(g,s0-budget+200)
                if best is None or r<best[0]: best=(r,k,j)
        if best is None: break
        X[best[1]]=best[2]
    return {k:C[k][j] for k,j in X.items()},size(X)
def model(N,D,E,sets,used,P):
    """home set and model song: instruments that fit, tempo and density alike, every chosen set gets its turn"""
    B=bank(); sec=E/PT.FR; nps=len(N)/sec; dps=len(D)/sec; o=[]
    for i in sets:
        hs=B.by.get(i,()); H=B.H.get(i,[])
        if not hs or not H: continue
        f=sum(p['w']*max([B.score(h,p) for h in hs]) for p in P.values())/sum(p['w'] for p in P.values()); m=min(H,key=lambda h:abs(math.log((h['nps']+1)/(nps+1)))+.6*abs(math.log((h['dps']+1)/(dps+1)))); d=abs(math.log((m['nps']+1)/(nps+1)))+.6*abs(math.log((m['dps']+1)/(dps+1)))
        o.append((f-.07*d-.05*used[i],i,m))
    if not o: return None
    o.sort(key=lambda x:-x[0]); return o[0]
def unison(N):
    """one instrument striking one key twice at once is one louder note"""
    at={}; o=[]
    for n in sorted(N,key=lambda n:(n['t'],-n['a'])):
        q=(n['c'],n['e'],round(n['k'])); m=at.get(q)
        if m and n['t']-m['t']<=2 and abs(n['z']-m['z'])<=max(6,.3*(m['z']-m['t'])): m['a']=float(min(1.41*max(m['a'],n['a']),math.hypot(m['a'],n['a']))); continue
        n=dict(n); at[q]=n; o.append(n)
    return o
def doubled(N,prio,own):
    """notes at a pitch that a more important part strikes at the same moment"""
    at=collections.defaultdict(list); [at[round(n['k'])].append(n) for n in N]; D=set()
    for L in at.values():
        L.sort(key=lambda n:n['t'])
        for i,n in enumerate(L):
            for d in (-1,1):
                j=i+d
                while 0<=j<len(L) and abs(L[j]['t']-n['t'])<=2:
                    m=L[j]
                    if (prio[own(m)],m['a'],-id(m))>(prio[own(n)],n['a'],-id(n)): D.add(id(n))
                    j+=d
    return D
def arrange(s,sets,used,kref,opt={}):
    """-> dict(voices events, instruments, samples, echo ...)"""
    B=bank(); N,D=PT.load(s,kref); E=s['end']; L=s['loop'] or 0; sec=E/PT.FR; info={}
    if not N and not D: return None
    N=[dict(n,a=n['a']*m,vol=[(t,x/m) for t,x in n['vol']]) if m>1.02 else n for n in N for m in [max(x for _,x in n['vol'])]]      # a swell counts by its loudest point
    N,ech,dl=PT.copies(N); N=unison(N); P=describe(N,D); md=model(N,D,E,sets,used,P)
    f,home,H=md; info.update(home=home,fit=round(f,3)); once=sec<12.5
    beat=s['tempi'][0][1]/1e6*PT.FR if s['tempi'] else 30.
    while beat<22: beat*=2
    while beat>62: beat/=2
    # roles
    M=[k for k in P if not k[2]]; T=collections.Counter(); bass=None
    g=np.zeros(E//4+2)-1; own=[None]*len(g)
    for n in N:
        for i in range(n['t']//4,min(len(g),n['z']//4+1)):
            if n['k']>g[i]: g[i]=n['k']; own[i]=(n['c'],n['e'],0)
    for k in own: T[k]+=1
    sal={k:(T[k]+1)*P[k]['w']**.5*(1 if P[k]['c'] not in range(32,40) else .1)*(.5 if any(n.get('ph') for n in N if (n['c'],n['e'],0)==k) else 1) for k in M}; lead=max(sal,key=sal.get) if M else None
    low=[k for k in M if P[k]['med']<52 or P[k]['c'] in range(32,40)]; bass=max(low,key=lambda k:P[k]['w']) if low else None
    if bass==lead: bass=None
    prio={}
    for k in P:
        if k[2]: prio[k]=5 if k[0] in(35,36,38,40,39) else 3.2 if k[0] in(49,57,41,43,45,47,48,50) else 2
        else: prio[k]=6 if k==lead else 5.5 if k==bass else 3+min(1.5,3*P[k]['w'])
    # voices free most of the time
    busy=np.zeros(E+1,int)
    for n in N: busy[n['t']:min(E,n['z'])]+=1
    dv=min(2,1+int(len(D)/sec>4)) if D else 0; nb=busy[:E]; free=8-dv-(np.percentile(nb[nb>0],90) if (nb>0).any() else 0); info['free']=int(free)
    med=lambda k:float(np.median([h[k] for h in B.H[home]])); extra=[]
    # backing chords where the SNES model is fuller than the song
    held=sum(P[k]['w'] for k in M if P[k]['len']>.7 and P[k]['c'] in SUST and k!=lead)
    padset=[(B.S[h]['aff'][48]+.0*B.S[h]['aff'][52],h) for i in [home]+list(sets) for h in B.by.get(i,()) if B.S[h]['pitched'] and B.S[h]['lv'][4]>-7 and B.S[h]['aff'][48]>.55]
    avg=float(nb.mean()); q95=np.percentile(nb,95)
    if not once and free>=3 and held<.12 and med('poly')>avg+.6 and len(M)>=2 and padset and not opt.get('nopad'):
        ch=PT.chords(N,E,beat); prev=None; sure=np.mean([c[4]>.72 and c[5]>=2 for c in ch]); info['chords']=round(float(sure),2)
        if sure>.6:
            run=[]
            for t0,t1,r,q,w,num in ch:
                ok=w>.7 and num>=2
                if ok and run and run[-1][2:4]==[r,q] and run[-1][1]==t0: run[-1][1]=t1
                elif ok: run.append([t0,t1,r,q])
            top=min(74,max(66,(P[lead]['med']-3) if lead else 70))
            for t0,t1,r,q in run:
                pc=[(r+i)%12 for i in (PT.MAJ if q=='maj' else PT.MIN)]; c=[]
                if prev: 
                    for x in prev: k=min([p+12*o for p in pc for o in range(3,8)],key=lambda z:(abs(z-x),z)); c.append(k)
                if not prev or len(set(c))<3 or max(c)>top+2 or min(c)<52:
                    b=[p+12*o for p in pc for o in range(3,8) if p+12*o<=top]; b.sort(); c=b[-3:]
                prev=sorted(c)[:3]
                for k in prev[:3]: extra.append(dict(t=t0,z=t1,k=k,c=48,e='pad',a=0,bend=[(t0,0.)],vol=[(t0,1.)],ch='pad'))
    a0=np.median([n['a'] for n in N if (n['c'],n['e'],0)==lead]) if lead else 1
    for n in extra: n['a']=a0*.30
    if extra: free-=3
    # the lead doubled the way the model set does it
    dbl=None
    if lead and free>=1 and not once and not opt.get('nodouble'):
        z=max((med('echovoice')/.12,'echo'),(med('unison')/.07,'wide'),(med('octave')/.17,'octave')); L0=[n for n in N if (n['c'],n['e'],0)==lead]; mono=np.mean([a['z']<=b['t']+2 for a,b in zip(L0,L0[1:])]) if len(L0)>1 else 0
        if z[0]>=1 and mono>.75 and len(L0)>10:
            dbl=z[1]; d=int(np.clip(round(med('delay')*PT.FR),5,16)) or 9
            for n in L0:
                m=dict(n,ch='dbl',e2=1); 
                if dbl=='echo': m.update(t=n['t']+d,z=n['z']+d,a=n['a']*.42,bend=[(t+d,b) for t,b in n['bend']],vol=[(t+d,b) for t,b in n['vol']])
                elif dbl=='wide': m.update(a=n['a']*.6,det=.09)
                else: m.update(k=n['k']-12 if P[lead]['med']>71 else n['k']+12,a=n['a']*.38)
                extra.append(m)
    info['double']=dbl; info['pad']=any(n['ch']=='pad' for n in extra)
    P2=dict(P)
    if info['pad']: ks=[n['k'] for n in extra if n['ch']=='pad']; P2[(48,'pad',0)]=dict(c=48,drum=False,n=len(ks),lo=min(ks),hi=max(ks),med=float(np.median(ks)),len=1.2,w=.1); prio[(48,'pad',0)]=1
    # room
    e0=H['echo']; edl=min(e0['edl']&15,5) if abs(e0['evl'])+abs(e0['evr'])>4 and max(H['eon'].values() or [0])>.05 else 0
    if not edl:
        c=[h for h in B.H[home] if h['echo']['edl'] and abs(h['echo']['evl'])>4]
        if c: H=dict(H,echo=c[0]['echo'],eon=c[0]['eon'],mvol=c[0]['mvol']); e0=H['echo']; edl=min(e0['edl']&15,5)
    song=opt.get('song',min(14000,600+int(5.2*(len(N)+len(extra)*1.0)+3.4*len(D))*(.5 if sec>25 else .8))); budget=65536-0x300-1150-edl*2048-song-600; pal,sz=choose(P2,sets,home,budget); info.update(samples=sz,edl=edl)
    # sound of every part
    I=[];IX={};SM=[];SX={}; med_len=[]
    def ins(k):
        a,h=pal[k]; v=B.S[h]; p=P2[k]; x=attack(v['env'],p); vb=(0,0,0); m0=v['m0']
        if p['drum']: m0=60-(12*math.log2(v['med']/4096))-{41:-5,43:-3.5,45:-2,47:0,48:1.5,50:3,60:2,61:-2,62:1.5,63:1,64:-2,65:1.5,66:-1.5,67:1.5,68:-1.5}.get(p['c'],0); m0=max(m0,36.6)
        elif not v['pitched']: m0=max(36.6,p['med']-12*math.log2(v['med']/4096))
        elif p['c'] in SUST or p['c'] in(40,41,42):
            if v['vb']: d,r,w=v['vb']; vb=(int(np.clip(w*PT.FR,0,255)),int(np.clip(round(r*256/PT.FR),8,60)),int(np.clip(round(d/100*256*2),4,120)))
            elif k==lead and med('vib')>.06: vb=(18,24,34)
        q=(h,x,vb,round(m0,3))
        if q not in IX:
            if h not in SX: SX[h]=len(SM); SM.append((v['brr'],v['loop'] if v['loop']>=0 else -1))
            IX[q]=len(I); I.append(dict(s=SX[h],a1=x[0]|128,a2=x[1],m0=m0,vib=vb,h=h))
        return IX[q]
    IN={k:ins(k) for k in P2}; gain={}
    for k,p in P2.items(): v=I[IN[k]]; gain[k]=B.energy(v['h'],(60 if p['drum'] else p['med'])-v['m0'],attack(B.S[v['h']]['env'],p))+1e-6
    # balance leans towards the model set's
    db=lambda x:20*math.log10(x+1e-9); role=lambda k:'d' if k[2] else 'b' if k==bass else 'm'; R=collections.defaultdict(list); own=lambda n:(n['c'],n['e'],0)
    for n in N: R[role(own(n))].append(db(n['a']))
    for d in D: R['d'].append(db(d[2]))
    r0={k:np.percentile(v,75) for k,v in R.items()}; bl=B.H[home]; r1={k:np.median([db(h['lev'][k]) for h in bl if k in h['lev']]) for k in r0 if any(k in h['lev'] for h in bl)}; off={}
    # panning: bass and drums in the middle, the rest spread as widely as the model
    pm=float(np.clip(H['pan'].get('m',.3),.12,.7)); pd=float(np.clip(H['pan'].get('d',0),0,.6)); pan={}; side=1
    for k in sorted(P2,key=lambda k:-P2[k]['w']):
        if k==lead: pan[k]=0.; continue
        if k==bass or (k[2] and k[0] in(35,36,38,40)): pan[k]=0.; continue
        if k[2]: pan[k]=pd*{42:.7,44:.7,46:.7,49:-.8,57:.8,51:-.7,59:-.7,41:.9,43:.6,45:.3,47:-.3,48:-.6,50:-.9}.get(k[0],.6*side); continue
        pan[k]=pm*side; side=-side
    eo={r:H['eon'].get(r,0)>.5 for r in 'dbm'}; 
    if edl and not any(eo.values()): eo['m']=True
    # notes onto voices
    V=[dict(u=-1,k=None,pr=0,ev=[],n=None,t=-9) for _ in range(8)]; J=[]
    dd=doubled(N,prio,own); dlost=0
    for n in N: J.append((n['t'],-prio[own(n)]+(1.6 if id(n) in dd else 0),n['k'],own(n),n))
    for n in extra: J.append((n['t'],0 if n['ch']=='dbl' else -.5,n['k'],own(n),n))
    ring={49:200,57:200,55:90,52:200,51:60,59:60,53:60,46:30}
    for t,k,a in D: J.append((t,-prio[(k,0,1)],60,(k,0,1),dict(t=t,z=min(E,t+ring.get(k,24)),k=60,a=a,bend=[(t,0.)],vol=[(t,1.)],drum=1)))
    J.sort(key=lambda x:(x[0],x[1],x[2])); lost=0; tot=0; cut=0
    for t,pr,_,k,n in J:
        if t>=E: continue
        dr=n.get('drum'); ad=not dr and n.get("ch") in("dbl","pad"); z=min(n['z'],E); tag=(k,n.get('ch') if not dr else 'd')
        if z<=t: continue
        c=[v for v in V if v['u']<=t]; ch=None
        if dr:
            same=[v for v in V if v['k'] and v['k'][1]=='d' and v['k'][0][0]==k[0]]                       # the same drum again cuts itself
            hat=[v for v in V if v['k'] and v['k'][1]=='d' and k[0] in(42,44,46) and v['k'][0][0] in(42,44,46) and v['u']>t]
            if hat and hat[0]['t']==t: continue
            ch=hat[0] if hat else same[0] if same and same[0] in V[8-max(dv,1):] and (same[0]['u']<=t or same[0]['t']<t) else None
            if ch is None: d=[v for v in V[::-1][:max(dv,1)] if v['u']<=t or (v['k'] and v['k'][1]=='d' and v['t']<=t-4)]; ch=d[0] if d else None
        if ch is None and c:
            ch=next((v for v in c if v['k']==tag),None) or next((v for v in c if v['k'] and v['k'][0]==k),None) or next((v for v in c if v['k'] is None),None) or min(c,key=lambda v:(v['k'][1]=='d')*1000+v['u'])
        tot+=not ad
        if ch is None:
            if ad: continue
            fade=lambda v:v['pr']-min(2.6,(t-v['t'])/(200. if v['k'][0][0] in SUST and not v['k'][0][2] else 22.))          # nothing free: the least important or most faded note gives way
            w=[v for v in V if v['t']<t and fade(v)<=-pr-.15]
            if not w: lost+=id(n) not in dd; dlost+=id(n) in dd; continue
            ch=min(w,key=fade); cut+=1
        if ch['n'] is not None and ch['u']>t: ch['ev'][-1][1]=t
        ch['ev'].append([t,z,k,n]); ch.update(u=z,k=tag,pr=-pr,n=n,t=t)
    info.update(notes=tot,lost=lost,dlost=dlost,cut=cut,parts=len(P)); 
    return dict(V=V,I=I,SM=SM,IN=IN,gain=gain,pan=pan,off=off,role=role,eo=eo,H=H,edl=edl,E=E,L=L,once=once,info=info,pal=pal,P=P2,r0=r0,r1=r1,lead=lead,bass=bass,sec=sec)
def write(a,scale,tag,mv=112):
    """events -> SPC bytes"""
    E,L=a['E'],a['L']; one=a['once']; VO=[]; db=lambda x:20*math.log10(x+1e-9); r0,r1=a['r0'],a['r1']; both=[k for k in r0 if k in r1]; adj={}
    if len(both)>1:
        m0=np.mean([r0[k] for k in both]); m1=np.mean([r1[k] for k in both]); adj={k:float(np.clip(.25*((r1[k]-m1)-(r0[k]-m0)),-2.5,2.5)) for k in both}
    top=0; q=lambda x:int(round(127*10**(-round(max(0,-20*math.log10(max(x,1e-4)/127))/1.25)*1.25/20))) if x>=1 else 1
    for v in a['V']:
        o=[]; cur={}; lp=False
        for i,(t,z,k,n) in enumerate(v['ev']):
            if not lp and t>=L: cur={}; lp=True                                      # everything is set again at the loop point
            r=a['role'](k); g=n['a']/a['gain'][k]*10**(adj.get(r,0)/20)*scale; top=max(top,g); p=a['pan'][k]
            if n.get('ch')=='dbl': p=.75 if a['info']['double']!='octave' else .3
            det=n.get('det',0)+n['k']-int(round(n['k']))                                  # notes between two keys keep their fraction
            if a['info']['double']=='wide' and k==a['lead'] and n.get('ch')!='dbl': p=-.45
            I=a['IN'][k]; g=min(127,g); full=(q(g*(1-max(0,p))),q(g*(1+min(0,p)))); f0=n['vol'][0][1] if n['vol'][0][0]<=t+1 else 1.; lr=full if f0>.97 else tuple(q(x*f0) for x in full); b=bytearray(); eo=int(bool(a['eo'][r] or (n.get('ch')=='pad')) and a['edl']>0)
            if cur.get('i')!=I: b+=bytes([0x60,I]); cur['i']=I
            if cur.get('v')!=lr: b+=bytes([0x61,*lr]); cur['v']=lr
            if a['edl'] and cur.get('e')!=eo: b+=bytes([0x6c,eo]); cur['e']=eo
            key=int(round(n['k']))-12
            while key<0: key+=12
            while key>0x5f: key-=12
            o.append((t,bytes(b)+bytes([key]) if not b else bytes(b))); 
            if b: o.append((t,bytes([key])))
            B=n['bend']; y0=B[0][1]+det
            if abs(y0)>.02: w=int(round(y0*256))&0xffff; o.append((t,bytes([0x64,w&255,w>>8])))
            for (t0,b0),(t1,b1) in zip(B,B[1:]):
                if t1>=z or t0<t: break
                d=t1-t0
                if abs(b1-b0)<.02 or d<=0: continue
                while d>0: st=min(d,255); w=int(round((b1-b0)/(t1-t0)*256))&0xffff; o.append((t0,bytes([0x65,st,w&255,w>>8]))); d-=st; t0+=st
            W=n['vol']; c=lr
            for (t0,b0),(t1,b1) in zip(W,W[1:]):
                if t1>=z or t0<t: break
                if abs(b1-b0)<.03: continue
                l1=[max(0,min(127,int(round(x*b1)))) for x in full]; d=min(255,t1-t0); st=[int(round((y-x)*256/d))&0xffff for x,y in zip(c,l1)]; o.append((t0,bytes([0x63,d,st[0]&255,st[0]>>8,st[1]&255,st[1]>>8]))); c=l1; cur['v']=None
            nx=v['ev'][i+1][0] if i+1<len(v['ev']) else (E if not one else 1<<30)
            if z<nx: o.append((z,b'\x62'))
        o.sort(key=lambda x:x[0]); o=[x for x in o if x[0]<E]; 
        if one: o.append((E+120,None)); 
        else: o.append((E,None))
        VO.append(o)
    e=a['H']['echo']; m=a['H']['mvol']; m=max(abs(m[0]),abs(m[1]),20); f=mv/m; ev=lambda x:int(np.clip(round(x*f),-90,90)); s8=lambda x:x-256 if x>127 else x
    fir=[s8(x&255) for x in e['fir']]; 
    if sum(map(abs,fir))<30: fir=[127]+[0]*7
    ec=dict(edl=a['edl'],efb=int(np.clip(s8(e['efb']&255),-105,105)),evl=ev(s8(e['evl']&255)),evr=ev(s8(e['evr']&255)),fir=fir,eon=0)
    return F.build(VO,E+60 if one else L,a['I'],a['SM'],ec,mvol=(mv,mv),tag=tag),top
def render(b,sec,path):
    open(path,'wb').write(b); r=subprocess.run([HH+'/emu/spc','render',path,'-',str(sec)],capture_output=True); return np.frombuffer(r.stdout,'<i2').reshape(-1,2)
def make(s,sets,used,kref,out,tag):
    os.makedirs(os.path.dirname(out),exist_ok=True); opt={}; scale=None
    for t in range(6):
        a=arrange(s,sets,used,kref,opt)
        if a is None: return None
        g=max(n['a']/a['gain'][k] for v in a['V'] for _,_,k,n in v['ev']); scale=90/g
        try: (b,inf),_=write(a,scale,tag); break
        except MemoryError as e:
            over=int(str(e).split()[0]); opt['song']=opt.get('song',a['edl']*0+65536-0x300-1150-a['edl']*2048-600-a['info']['samples'])+over+700
            if t==2: opt['nodouble']=1
            if t==3: opt['nopad']=1
    else: return dict(fail='too big')
    T=min(25,a['sec']+1); G=sorted(n['a']/a['gain'][k]*scale for v in a['V'] for _,_,k,n in v['ev']); cap=127/max(1e-6,G[int(.8*(len(G)-1))]); k=1.; tgt=4200      # at most the loudest fifth of the notes reaches full volume
    for t in range(7):
        y=render(b,T,out+'.tmp').astype(float); pk=np.abs(y).max(); hot=int((np.abs(y)>32700).sum()); w=y[:len(y)//1600*1600].reshape(-1,3200); r=np.sqrt((w**2).mean(1)); rms=float(np.sqrt((r[r>.25*r.max()]**2).mean())) if r.max()>0 else 1
        f=min(tgt/max(rms,1),29500/max(pk,1),cap/k)
        if hot<4 and (abs(f-1)<.07): break
        if hot>=4: f=min(f,.8)
        k*=f; (b,inf),_=write(a,scale*k,tag)
    else: y=render(b,T,out+'.tmp').astype(float); pk=np.abs(y).max(); hot=int((np.abs(y)>32700).sum())
    os.replace(out+'.tmp',out); inf.update(a['info'],peak=int(pk),rms=rms,gainup=round(k,2),hot=hot,pal={str(k):(h,round(sc,2)) for k,(sc,h) in a['pal'].items()},once=a['once'],lead=str(a['lead']),bass=str(a['bass'])); used[a['info']['home']]+=1; return inf
