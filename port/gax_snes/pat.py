"""playing patterns of every SNES set: its own drum bars, bass bars and backing bars on a 16 or 12 step grid -> pat.pkl"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,glob,pickle,collections,math,numpy as np
from multiprocessing import Pool
import arr as A,parts as PT
FS=32000; FR=PT.FR
GRP={}
for g,L in dict(K=(35,36),S=(37,38,39,40,31),H=(42,44),O=(46,),C=(49,57,52,55),R=(51,59,53),T=(41,43,45,47,48,50)).items():
    for k in L: GRP[k]=g
grp=lambda k:GRP.get(k,'P')
def grid(t,w):
    """longest step that carries (almost) all onsets: (step s, phase s, share on the grid)"""
    f=np.arange(3.3,22,1/300); F=np.zeros(len(f)); 
    for a in range(0,len(f),1500): F[a:a+1500]=abs(np.exp(2j*np.pi*np.outer(f[a:a+1500],t))@w)
    F/=w.sum(); mx=F.max()
    if mx<.55: return None
    ok=np.nonzero((F>=.86*mx)&(F>=np.r_[0,F[:-1]])&(F>=np.r_[F[1:],0]))[0]; f0=f[ok[0]]
    g=np.linspace(f0-1/300,f0+1/300,41); G=abs(np.exp(2j*np.pi*np.outer(g,t))@w); f0=g[G.argmax()]; ph=-np.angle(np.exp(-2j*np.pi*f0*t)@w)/(2*np.pi*f0); return 1/f0,ph%(1/f0),float(G.max()/w.sum())
def bar(X,u,kick,snare,low,new,zero=0.):
    """bar length in steps and its phase from step features X (steps x kinds)"""
    n=len(X); o=[]
    for L,b in ((16,.05),(12,0.),(8,-.03),(24,-.01),(32,-.02),(6,-.09)):
        if not 1.05<=L*u<=4.3 or n<2.5*L: continue
        a=X[L:]; c=X[:-L]; r=float((a*c).sum()/(np.sqrt((a*a).sum()*(c*c).sum())+1e-9)); a2=X[L//2:]; c2=X[:-(L//2)]; o.append((r+b-.05*abs(math.log(L*u/2.1)),L))
    if not o: return None
    r,L=max(o); q=L//4; v=np.zeros(L)
    for i in range(L):
        f=lambda x,s:x[(i+s)%L::L].sum()/(x.sum()+1e-9)
        v[i]=1.0*f(kick,0)+.5*f(low,0)+.9*f(new,0)+(1.1*(f(snare,q)+f(snare,3*q))-.6*f(snare,0) if snare.sum() else 0)+.3*f(kick,2*q)
    v[0]+=zero; return L,int(v.argmax()),float(r)
def fold(L,u):
    """bars counted on 16 (straight) or 12 (three-part) steps: how many of our steps make one"""
    if L==32: return 16,.5 if 32*u<3.2 else 1
    return {16:(16,1),8:(16,2),12:(12,1),24:(12,.5),6:(12,2)}[L]
def one(i):
    B=A.bank(); r=pickle.load(open('sets/%d.pkl'%i,'rb')); out=[]
    for g in r['songs']:
        N=[n for n in g['notes'] if n[2] in B.S and n[4]>100 and max(abs(n[6]),abs(n[7]))*n[12]>60]
        if len(N)<40: continue
        t=np.array([n[0] for n in N])/FS; lv=np.array([max(abs(n[6]),abs(n[7]))*n[12]/127. for n in N]); G=grid(t,np.sqrt(lv/lv.max()+.02))
        if G is None or G[2]<.72: continue
        u,ph,q=G; st=np.round((t-ph)/u).astype(int); m=st.min(); st-=m; ph+=m*u; n0=st.max()+1
        dr=[];K=[]
        for n in N:
            v=B.S[n[2]]; P=B.S[n[2]]['aff']; 
            if '_d' not in v: p=B.P[v['x']] if 'x' in v else None; mp=B.my.get(n[2]); d=float(p[128:].sum()); c=int(p[128:].argmax()) if len(p[128:]) else 0; gm=int(p[:128].argmax()); 
            if '_d' not in v:
                if mp and mp['c']: c0=mp['c'][0]; d=float(c0>=128); c,gm=(c0-128,gm) if c0>=128 else (c,c0)
                v['_d']=((d>.5 and not (v['pitched'] and v['lv'][4]>-6)) or not v['pitched'],c,gm)
            K.append(v['_d']); dr.append(v['_d'][0])
        dr=np.array(dr); key=np.array([B.S[n[2]]['m0']+12*math.log2(max(1,n[3])/4096) for n in N]); gate=np.array([n[4]/FS/u for n in N]); X=np.zeros((n0,14)); kick=np.zeros(n0); snare=np.zeros(n0); low=np.zeros(n0); new=np.zeros(n0); last={}
        smp=collections.defaultdict(list); [smp[n[2]].append(j) for j,n in enumerate(N) if not dr[j]]
        bs=[h for h,J in smp.items() if np.median(key[J])<50 and len(J)>=6]; bh=max(bs,key=lambda h:sum(min(4,gate[j]) for j in smp[h])) if bs else None
        for j,n in enumerate(N):
            s=st[j]
            if dr[j]:
                x=grp(K[j][1]); X[s,'KSHOCRTP'.index(x)]=1; 
                if x=='K': kick[s]=1
                if x=='S': snare[s]=1
                if x=='C': new[s]+=1
            else:
                if n[2]==bh: X[s,8]=1; low[s]=1; new[s]+=.5*(last.get('b',99)!=round(key[j])); last['b']=round(key[j]); X[s,9+int(round(key[j]))%4]+=.3
                else: X[s,13]=1
                if gate[j]>7: new[s]+=.5
        z=bar(X,u,kick,snare,low,new)
        if not z: continue
        L,o,rr=z; S,f=fold(L,u); 
        if f==.5 and (st[np.abs(lv)>0]%2!=o%2).mean()>.12: 
            if L==32: f=1; S=16; L=16
            else: continue
        s1=(st-o)*f; b=np.floor(s1/S).astype(int); s2=(s1-b*S).astype(int); dur=S*u/f                                     # bar, step in the bar, length of a bar in seconds
        sg=dict(song=g['song'],bar=dur,S=S,q=round(q,2),r=round(rr,2),drums={},bass={},back={}); ref=np.median(lv)
        # chords
        T0=o*u; PN=[dict(t=int((st[j]-o)*u*FR)+int(4*dur*FR),z=int(((st[j]-o)*u+gate[j]*u)*FR)+int(4*dur*FR)+1,k=key[j],c=K[j][2],a=lv[j]) for j in range(len(N)) if not dr[j]]
        beat=dur*FR/4; nb=int(b.max())+6; ch=PT.chords(PN,nb*4*beat,beat) if PN else []
        for j in range(len(N)):
            if dr[j]: sg['drums'].setdefault(int(b[j]),[]).append((int(s2[j]),K[j][1],N[j][2],int(N[j][3]),round(float(lv[j]/ref),2)))
        if bh:
            for j in sorted(smp[bh],key=lambda j:st[j]): sg['bass'].setdefault(int(b[j]),[]).append((int(s2[j]),round(float(gate[j]*f),2),round(float(key[j]),1),round(float(lv[j]/ref),2)))
        lead=max((h for h in smp if h!=bh),key=lambda h:sum(lv[j]*min(4,gate[j])*(1+.02*(key[j]-60)) for j in smp[h]),default=None)
        for h,J in smp.items():
            if h==bh or len(J)<8: continue
            bars={}
            for j in J:
                cc=ch[min(len(ch)-1,max(0,int((b[j]+4)*2+s2[j]*2//S)))]; pc=(int(round(key[j]))-cc[2])%12; deg={0:0,3:1,4:1,7:2,10:3,11:3,2:4,9:5}.get(pc,6)
                bars.setdefault(int(b[j]),[]).append((int(s2[j]),round(float(gate[j]*f),2),deg,round(float(key[j]),1),round(float(lv[j]/ref),2),round(cc[4],2)))
            sg['back'][h]=dict(lead=h==lead,bars=bars)
        sg['nb']=int(b.max())+1; sg['bh']=bh; out.append(sg)
    return i,out
if __name__=='__main__':
    A.bank(); W=[int(p[5:-4]) for p in glob.glob('sets/*.pkl')]
    if len(sys.argv)>1: W=[int(x) for x in sys.argv[1:]]
    with Pool(4) as p: R=dict(p.imap_unordered(one,W,chunksize=2))
    if len(sys.argv)<2: pickle.dump(R,open('pat.pkl','wb'),4)
    n=sum(len(v) for v in R.values()); print(len(R),'sets',n,'songs on a grid; sets with none',[k for k,v in R.items() if not v][:20]); A2=[g for v in R.values() for g in v]
    print(collections.Counter(g['S'] for g in A2),'bar s',np.percentile([g['bar'] for g in A2],[5,50,95]).round(2),'repeat',np.percentile([g['r'] for g in A2],[5,50,95]).round(2),'with drums',np.mean([len(g['drums'])>3 for g in A2]).round(2),'bass',np.mean([len(g['bass'])>3 for g in A2]).round(2))
