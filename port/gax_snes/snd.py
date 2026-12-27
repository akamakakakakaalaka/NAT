"""all unique samples of the chosen SNES sets: true pitch, use, render, classifier features -> snd.pkl, feats_snes.npz"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,glob,pickle,ctypes,collections,numpy as np
sys.path[:0]=['/home/user/NAT/gax/gm']; import pitch as P,feats as F
HH='work/snes'; B=ctypes.CDLL(HH+'/emu/brr2.so'); FS=32000; SR=22050
def dec(raw,loop,extra=0):
    n=len(raw)//9; t=n*16+extra; o=np.zeros(t,np.int16); a=np.frombuffer(raw,np.uint8); k=B.brr_dec(a.ctypes.data_as(ctypes.c_void_p),n,loop if loop>=0 else -1,t,o.ctypes.data_as(ctypes.c_void_p)); return o[:k]
def play(x,n,ls,pitch,total):
    o=np.zeros(total,np.float32); x=np.ascontiguousarray(x,np.int16); B.voice_play(x.ctypes.data_as(ctypes.c_void_p),len(x),int(ls),ctypes.c_double(pitch),total,o.ctypes.data_as(ctypes.c_void_p)); return o
def unroll(raw,loop):
    """decoded once through plus the loop a second time (the filter memory settles there) -> samples, loop start"""
    n=len(raw)//9
    if loop<0: return dec(raw,-1),-1
    L=(n-loop)*16; x=dec(raw,loop,L); return x,n*16
def curve(c,total,hold=1.0):
    """level over time as the game plays it, key held for one second"""
    e=c[2].astype(float)*c[3]; g=min(int(c[4]),len(e)); h=int(hold*250); t=e[:g] if g else e[:1]
    if len(t)<h:
        k=max(1,len(t)//4); a,b=t[-k:].mean()+1e-6,t[-2*k:-k].mean()+1e-6 if len(t)>=2*k else t.mean()+1e-6; sl=np.clip(20*np.log10(a/b)/k,-.24,0); t=np.concatenate([t,t[-1]*10**(sl*np.arange(1,h-len(t)+1)/20)])
    t=t[:h]; t=np.concatenate([t,t[-1]*np.maximum(0,1-np.arange(1,4)/2.5),np.zeros(200)]); return np.interp(np.arange(total)/FS*250,np.arange(len(t)),t)/127/127
def job(a):
    h,s=a; x,ls=unroll(s['brr'],s['loop']); 
    if len(x)<16 or abs(x).max()<200 or not s['pit']: return h,None
    sl=dict(ls=max(ls,0),le=len(x) if ls>=0 else 0,start=0) if ls>=0 else dict(ls=0,le=0,start=0)
    f=P.fundamental(x.astype(float),sl,FS,n=min(8192,max(2048,len(x)))); per=f['P']; hz=FS/per if per else 0; ks=np.array(s['pit']); med=float(np.median(ks)); pitched=bool(per and f['clear']>.6)
    y=play(x,len(x),ls,med,int(1.6*FS)); y=y*curve(s['cur'],len(y)); 
    if abs(y).max()<1: return h,None
    m=int(1.6*SR); z=np.interp(np.arange(m)*FS/SR,np.arange(len(y)),np.convolve(y,np.hanning(5)/2,'same')).astype(np.float32); f0=hz*med/4096 if pitched else 0; X=F.feats(z,f0 if 25<f0<6000 else 0)
    # key each native-rate note stands for: measured, then snapped to the pitch grid the game itself plays it on
    m0=69+12*np.log2(hz/440) if hz else 60.
    if pitched:
        w=collections.Counter()
        for p in s['pit']: w[round((12*np.log2(p/4096)+m0)%1*20)%20]+=1
        q=np.array([w[i]+w[(i+1)%20]+w[i-1] for i in range(20)]); b=int(q.argmax())
        if q[b]>.5*len(s['pit']): c=np.angle(sum(np.exp(2j*np.pi*(12*np.log2(p/4096)+m0)) for p in s['pit'] if min((round((12*np.log2(p/4096)+m0)%1*20)-b)%20,(b-round((12*np.log2(p/4096)+m0)%1*20))%20)<2))/2/np.pi; m0-=c if abs(c)<.35 else 0
    lv=[float(20*np.log10(np.sqrt((y[int(a*FS):int((a+.06)*FS)]**2).mean())/ (np.sqrt(np.convolve(y[:int(.5*FS)]**2,np.ones(1920)/1920,'valid').max())+1e-9)+1e-6)) for a in (.1,.2,.35,.6,.9)]
    return h,dict(m0=float(m0),lv=lv,hz=hz,clear=f['clear'],how=f['how'],pitched=pitched,med=med,clip=(z[:16000]/abs(z).max()*32000).astype(np.int16),rms=float(np.sqrt((y[:int(.4*FS)]**2).mean())),peak=float(abs(x).max()),X=X,f0=f0)
def pool():
    S={}
    for p in sorted(glob.glob(HH+'/sets/*.pkl')):
        r=pickle.load(open(p,'rb')); i=r['id']; use=collections.defaultdict(list)
        for j,g in enumerate(r['songs']):
            for n in g['notes']: use[n[2]].append((j,)+n[:2]+n[3:])
        for h,s in r['samples'].items():
            u=use.get(h)
            if not u or 'cur' not in s: continue
            q=S.setdefault(h,dict(brr=s['brr'],loop=s['loop'],n=s['n'],cur=s['cur'],uses={}))
            if s['cur'][0]>q['cur'][0]: q['cur']=s['cur']
            q['uses'][i]=dict(n=len(u),songs=len({x[0] for x in u}),pit=collections.Counter(x[3] for x in u),gate=float(np.median([x[4] for x in u]))/FS,adsr=collections.Counter((x[8],x[9],x[10] if not x[8]&128 else 0) for x in u).most_common(3),vol=float(np.median([max(abs(x[6]),abs(x[7]))*x[12]/127 for x in u])),pan=[float(np.mean([x[6]<x[7]*.7 for x in u])),float(np.mean([x[7]<x[6]*.7 for x in u]))],echo=float(np.mean([x[11]&1 for x in u])),noise=float(np.mean([x[11]>>1&1 for x in u])),vib=float(np.mean([x[13]>8 for x in u if x[4]>.4*FS] or [0])),vibp=tuple(float(np.median([x[k] for x in u if x[13]>8 and x[4]>.4*FS] or [0])) for k in (13,14,15)))
    for h,s in S.items(): s['pit']=[p for u in s['uses'].values() for p,c in u['pit'].items() if p>0 for _ in range(min(c,40))]
    return S
if __name__=='__main__':
    from multiprocessing import Pool; S=pool(); print(len(S),'unique samples'); K=list(S); X=[]; 
    with Pool(3) as p:
        for h,r in p.imap_unordered(job,[(k,S[k]) for k in K],chunksize=32):
            if r is None: S.pop(h); continue
            S[h].update({k:v for k,v in r.items() if k!='X'}); S[h]['x']=len(X); X.append(r['X'])
    pickle.dump(S,open(HH+'/snd.pkl','wb'),4); np.savez(HH+'/feats_snes.npz',X=np.array(X,np.float32)); print(len(X),'rendered; pitched',sum(s['pitched'] for s in S.values()))
