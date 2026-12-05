"""Fast drop-in for match.score: same coarse/fine design, batched coarse FFTs, cheap fine search,
exact (resample_poly) final score at the chosen stretch."""
import numpy as np, scipy.fft as sfft
from fractions import Fraction
from scipy.signal import resample_poly, firwin
import match, logspec as _ls
from scipy.signal import find_peaks as _fp
from match import TARGETS, f0_cps, centroid_cps, _wanted, GRID, W, _TW, _TWn
_FIR={}
def ratfrac(s):
    fr=Fraction(s).limit_denominator(256)
    if fr.numerator>2000 or fr.denominator>2000: fr=Fraction(s).limit_denominator(64)
    return fr
def stretch_exact(x,s):
    fr=Fraction(s).limit_denominator(256)
    if fr.numerator==0: return np.zeros(1)
    if fr.numerator>2000 or fr.denominator>2000: fr=Fraction(s).limit_denominator(64)
    up,dn=fr.numerator,fr.denominator
    if up==dn: return np.array(x,float,copy=True)
    k=(up,dn)
    if k not in _FIR:
        if len(_FIR)>4096: _FIR.clear()
        mx=max(up,dn); hl=10*mx; _FIR[k]=firwin(2*hl+1,1.0/mx,window=('kaiser',5.0))   # same filter resample_poly designs
    return resample_poly(x,up,dn,window=_FIR[k]) if True else None
def ncc_exact(t,y,maxoff):
    """match.ncc but either polarity (an inverted copy is the same recording)"""
    from scipy.signal import fftconvolve
    n=len(t); need=n+maxoff
    if len(y)<need: y=np.r_[y,np.zeros(need-len(y))]
    y=y[:need]
    c=fftconvolve(y,t[::-1],'valid')[:maxoff+1]
    cs=np.cumsum(np.r_[0,y*y]); en=np.sqrt(np.maximum(cs[n:n+maxoff+1]-cs[:maxoff+1],0))
    r=c/(np.sqrt((t*t).sum())*np.maximum(en,1e-9)); r[en<1e-6]=0
    k=int(np.argmax(np.abs(r))); return float(abs(r[k])),k
_TFC={}
def _tf(N):
    if N not in _TFC: _TFC[N]=np.conj(sfft.rfft(_TW,N,axis=1))
    return _TFC[N]
# second set of target windows from the middle of each sample: catches copies whose start was edited/trimmed
_MID=np.array([max(0,min(T.n-W,T.n//2-W//2)) for T in TARGETS])
_TW2=np.array([np.r_[T.x[m:m+W],np.zeros(max(0,W-len(T.x[m:m+W])))] for T,m in zip(TARGETS,_MID)])
_TWn2=np.maximum(np.linalg.norm(_TW2,axis=1),1e-9)
def _tf32(N,which=0):
    k=(N,which)
    if k not in _TFC: _TFC[k]=np.conj(sfft.rfft((_TW if which==0 else _TW2).astype(np.float32),N,axis=1)).astype(np.complex64)
    return _TFC[k]
_LTF,_LTS=_ls.prep_targets([_ls.logspec(T.x) for T in TARGETS])
NPV,HV,NPU,HU,HC,HP=2,2,4,2,8,2
def wanted2(x,pc,cc):
    ks,R=_ls.shift_scores_fast(_ls.logspec(x),_LTF,_LTS); off=ks[0]-(-80*4)
    want={}
    for j,T in enumerate(TARGETS):
        sc=R[j]; pk,_=_fp(np.r_[-2,sc,-2]); pk=pk-1
        voiced=bool(T.p and pc)
        pk=pk[np.argsort(-sc[pk])][:(NPV if voiced else NPU)]
        idx=set()
        def add(k,h):
            for d in range(-h,h+1):
                if 0<=k+d<len(GRID): idx.add(k+d)
        for p in pk: add(int(ks[p])+80*4,HV if voiced else HU)
        if voiced:
            for o in (-1,0,1): add(int(round(np.log2(max(pc/T.p*2**o,1e-9))*48))+80*4,HP)
        else: add(int(round(np.log2(max(cc/T.cent,1e-9))*48))+80*4,HC)
        want[j]=idx
    return want
def coarse(x,pc,cc,maxrel=0.5,maxoff=4096,which=0,want=None):
    want=want or wanted2(x,pc,cc); allk=sorted(set().union(*want.values()))
    nT=len(TARGETS); best=np.zeros(nT); bests=np.ones(nT); boff=np.zeros(nT,int)
    wl={}
    for j,ks in want.items():
        for k in ks: wl.setdefault(k,[]).append(j)
    t0=np.arange(len(x)); groups={}
    # anti-alias: when a stretch shrinks the candidate (s<1) its content above s*Nyquist must be removed first,
    # or bright candidates (choirs, cymbals, hi-fi copies) alias and fall below the gate. Quarter-octave tiers.
    Xf=sfft.rfft(x); _bl={}
    def band(s):
        if s>=1: return x
        tier=2**(np.floor(np.log2(s)*4)/4)
        if tier not in _bl:
            Y=Xf.copy(); Y[int(len(Y)*tier*0.97):]=0; _bl[tier]=sfft.irfft(Y,len(x))
        return _bl[tier]
    for k in allk:
        s=GRID[k]
        if s<0.01 or s>40: continue
        ny=int(len(x)*s)
        if ny<W//2: continue
        off=min(int(maxrel*ny)+1,maxoff)+(int(_MID.max()) if which else 0); m=min(ny,off+W)
        N=sfft.next_fast_len(m+W,real=True)
        N=min(N,1<<int(np.ceil(np.log2(m+W))))
        groups.setdefault(N,[]).append((k,s,m))
    for N,G in groups.items():
        g=len(G); Y=np.zeros((g,N),np.float32); M=np.array([m for _,_,m in G])
        for q,(k,s,m) in enumerate(G): Y[q,:m]=np.interp(np.arange(m)/s,t0,band(s))
        F=sfft.rfft(Y,axis=1)
        qs=[];js=[]
        for q,(k,_,_) in enumerate(G):
            for j in wl[k]: qs.append(q); js.append(j)
        qs=np.array(qs); js=np.array(js)
        C=sfft.irfft(F[qs]*_tf32(N,which)[js],N,axis=1)                           # (pairs, N)
        cs=np.concatenate([np.zeros((g,1)),np.cumsum(Y.astype(float)**2,axis=1)],axis=1)
        Lmax=max(1,int(M.max())-W+1); idx=np.arange(Lmax)
        en=np.sqrt(np.maximum(cs[:,W:W+Lmax]-cs[:,:Lmax],0))
        valid=idx[None,:]<np.maximum(1,M-W+1)[:,None]
        small=M<W
        if small.any(): en[small,0]=np.sqrt(cs[small,M[small]]); valid[small,0]=True
        inv=np.where(valid&(en>=1e-6),1.0/np.maximum(en,1e-9),0).astype(np.float32)
        R=C[:,:Lmax]; R*=inv[qs]
        Ra=np.abs(R); am=Ra.argmax(axis=1); rm=Ra[np.arange(len(am)),am]/(_TWn if which==0 else _TWn2)[js]     # either polarity
        for p in np.argsort(rm):
            j=js[p]
            if rm[p]>best[j]: best[j]=rm[p]; bests[j]=G[qs[p]][1]; boff[j]=am[p]-(_MID[j] if which else 0)
    return best,bests,boff
def _lp(X,n,s):
    """band-limit x (spectrum X) for stretch s<1 so linear interpolation does not alias"""
    if s>=1: return None
    Y=X.copy(); Y[int(len(Y)*s*0.97):]=0; return sfft.irfft(Y,n)
def ncc_win(t,y,lo,hi):
    """max normalised correlation of t against y[k:k+len(t)] for k in [lo,hi]"""
    n=len(t); lo=max(0,lo); need=hi+n
    if len(y)<need: y=np.r_[y,np.zeros(need-len(y))]
    seg=y[lo:need]
    if len(seg)<n: return 0.0,lo
    c=sfft.irfft(sfft.rfft(seg,L:=sfft.next_fast_len(len(seg)+n))*np.conj(sfft.rfft(t,L)),L)[:len(seg)-n+1]
    cs=np.cumsum(np.r_[0,seg*seg]); en=np.sqrt(np.maximum(cs[n:]-cs[:-n],0))
    r=c/(np.sqrt((t*t).sum())*np.maximum(en,1e-9)); r[en<1e-6]=0
    k=int(np.argmax(np.abs(r))); return float(abs(r[k])),lo+k
WIN=64
EARLY=0.0
def fine(x,T,s0,k0,maxrel,maxoff):
    X=sfft.rfft(x); n=len(x); t0=np.arange(n)
    xl=_lp(X,n,s0*2**(0.3/12)); xs=x if xl is None else xl
    def ev(s,src):
        s=float(ratfrac(s)) or s
        ny=int(n*s); mo=min(int(maxrel*ny)+1,maxoff); kc=int(round(k0*s/s0))
        y=np.interp(np.arange(min(ny,kc+WIN+T.n+1))/s,t0,src) if src is not None else stretch_exact(x,s)
        return ncc_win(T.x,y,max(0,kc-WIN),min(mo,kc+WIN))
    r=(0,s0,0)
    for f in np.arange(-0.5,0.501,0.0625):
        s=s0*2**(f/12); rr,o=ev(s,xs)
        if rr>r[0]: r=(rr,s,o)
    if r[0]<EARLY: return r                      # cannot reach the 0.875 line: skip refinement and exact scoring
    if r[0]>0.5:
        b=r
        for f in np.arange(-0.05,0.051,0.01):
            s=b[1]*2**(f/12); rr,o=ev(s,xs)
            if rr>r[0]: r=(rr,s,o)
    # exact final score at the chosen stretch, full offset range
    y=stretch_exact(x,r[1]); rr,o=ncc_exact(T.x,y,min(int(maxrel*len(y))+1,maxoff))
    return (rr,r[1],o)
GATE=float(__import__('os').environ.get('SRCID_GATE','0.75'))
MIDWIN=__import__('os').environ.get('SRCID_MID','0')=='1'
def score(x,targets=None,maxrel=0.5,gate=None,maxoff=4096):
    gate=GATE if gate is None else gate
    x=np.asarray(x,float); x=x-x.mean()
    if len(x)<64 or np.abs(x).max()<1e-4: return {}
    pc=f0_cps(x); cc=centroid_cps(x)
    want=wanted2(x,pc,cc)
    best,bests,boff=coarse(x,pc,cc,maxrel,maxoff,0,want)
    if MIDWIN:
        b2,s2,o2=coarse(x,pc,cc,maxrel,maxoff,1,want)
        up=b2>best; best=np.where(up,b2,best); bests=np.where(up,s2,bests); boff=np.where(up,np.maximum(o2,0),boff)
    out={T.i:(float(best[j]),float(bests[j]),0) for j,T in enumerate(TARGETS)}
    for j,T in enumerate(TARGETS):
        if best[j]>=gate and (targets is None or T in targets):
            r=fine(x,T,bests[j],boff[j],maxrel,maxoff); out[T.i]=(r[0],r[1],r[2],'full')
    return out
