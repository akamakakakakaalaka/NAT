"""Pitch-aligned, length-cut waveform similarity between the SpongeBob Movie (GBA) samples and any candidate sample.
score = max over offset of the normalised correlation between the target and the candidate resampled to the
target's pitch, cut to the target's length."""
import numpy as np, json, math
from scipy.signal import resample_poly, fftconvolve
from fractions import Fraction
INFO=json.load(open(''+__import__('os').environ.get('SRCID_DIR','.')+'/sbm/info.json'))
import soundfile as sf, glob
DUP={19:0,15:8}
def f0_cps(x,lo=1/2000.,hi=0.5):
    """fundamental in cycles per sample (CMND / YIN) on a steady part, or None"""
    x=np.asarray(x,float); n=len(x)
    if n<256: return None
    a=min(n//8,n-256); seg=x[a:a+min(4096,n-a)]; seg=seg-seg.mean()
    if np.sqrt((seg**2).mean())<1e-3: return None
    m=len(seg); X=np.fft.rfft(seg,2*m); ac=np.fft.irfft(X*np.conj(X))[:m]
    cs=np.cumsum(np.r_[0,seg*seg]); lags=np.arange(1,m//2)
    d=np.r_[1,cs[m]+(cs[m]-cs[lags])-2*ac[lags]]
    cm=d*np.arange(len(d))/np.maximum(np.cumsum(d),1e-9)
    lo_l=max(2,int(1/hi)); hi_l=min(len(cm)-2,int(1/lo) if lo>0 else len(cm)-2)
    if hi_l<=lo_l+2: return None
    k=lo_l+int(np.argmin(cm[lo_l:hi_l]))
    for j in range(lo_l,hi_l):
        if cm[j]<0.12 and cm[j]<=cm[j+1]: k=j; break
    if cm[k]>0.35: return None
    a_,b_,c_=cm[k-1],cm[k],cm[k+1]; k=k+0.5*(a_-c_)/(a_-2*b_+c_+1e-12)
    return 1/k
def centroid_cps(x):
    S=np.abs(np.fft.rfft(np.asarray(x[:16384],float)))**2; f=np.fft.rfftfreq(min(len(x),16384))
    return float((S*f).sum()/max(S.sum(),1e-12))
class Target:
    def __init__(s,i):
        o=INFO[i]; s.i=i; s.name=o['name']
        f=sorted(glob.glob(f''+__import__('os').environ.get('SRCID_DIR','.')+'/sbm/{i:02d}_*.wav'))[0]
        x,s.rate=sf.read(f); s.x=x-x.mean(); s.n=len(x)
        s.p=f0_cps(s.x) if o['voiced']>0.5 else None
        s.cent=centroid_cps(s.x); s.e=np.sqrt((s.x**2).sum())
TARGETS=[Target(i) for i in range(len(INFO)) if i not in DUP]
import os as _os
if _os.environ.get('SBM_ONLY'): TARGETS=[T for T in TARGETS if str(T.i) in _os.environ['SBM_ONLY'].split(',')]
def stretch(x,s):
    fr=Fraction(s).limit_denominator(256)
    if fr.numerator==0: return np.zeros(1)
    if fr.numerator>2000 or fr.denominator>2000: fr=Fraction(s).limit_denominator(64)
    return resample_poly(x,fr.numerator,fr.denominator)
def ncc(t,y,maxoff):
    """max normalised correlation of t against windows y[k:k+len(t)], k in [0,maxoff]; y padded"""
    n=len(t); need=n+maxoff
    if len(y)<need: y=np.r_[y,np.zeros(need-len(y))]
    y=y[:need]
    c=fftconvolve(y,t[::-1],'valid')[:maxoff+1]
    cs=np.cumsum(np.r_[0,y*y]); en=np.sqrt(cs[n:n+maxoff+1]-cs[:maxoff+1])
    r=c/(np.sqrt((t*t).sum())*np.maximum(en,1e-9))
    r[en<1e-6]=0
    k=int(np.argmax(r)); return float(r[k]),k
def stretches(T,x,pc,cc):
    if T.p and pc:
        base=pc/T.p; ks=[-12,0,12]; fine=np.arange(-0.5,0.51,0.125)
        return [base*2**((k+f)/12) for k in ks for f in fine]
    base=cc/T.cent
    return [base*2**(f/12) for f in np.arange(-7,7.01,0.25)]
def score_full(x,targets=None,maxrel=0.5):
    """candidate (float array, any rate) -> {target index: (score, stretch, offset)}"""
    x=np.asarray(x,float); x=x-x.mean()
    if len(x)<64 or np.abs(x).max()<1e-4: return {}
    pc=f0_cps(x); cc=centroid_cps(x); out={}
    for T in (targets or TARGETS):
        if (T.p is None)!=(pc is None) and T.p is not None: pass
        best=(0,0,0)
        for s in stretches(T,x,pc,cc):
            if s<0.01 or s>40: continue
            if len(x)*s<0.25*T.n: continue
            y=stretch(x,s)
            r,k=ncc(T.x,y,int(maxrel*len(y))+1)
            if r>best[0]: best=(r,s,k)
        # refine around the best stretch
        if best[0]>0.5:
            for f in np.arange(-0.12,0.121,0.02):
                s=best[1]*2**(f/12); y=stretch(x,s); r,k=ncc(T.x,y,int(maxrel*len(y))+1)
                if r>best[0]: best=(r,s,k)
        out[T.i]=best
    return out

COARSE=512
def score(x,targets=None,maxrel=0.5,gate=0.55):
    """two stages: the target's first 512 samples against the candidate's start over the stretch grid,
    then the full-length score (with a fine stretch search) for the candidates that pass the gate"""
    x=np.asarray(x,float); x=x-x.mean()
    if len(x)<64 or np.abs(x).max()<1e-4: return {}
    pc=f0_cps(x); cc=centroid_cps(x); out={}; full=[]
    for T in (targets or TARGETS):
        W=min(T.n,COARSE); tw=T.x[:W]; best=(0,0,0)
        for s in stretches(T,x,pc,cc):
            if s<0.01 or s>40 or len(x)*s<0.25*T.n: continue
            m=int((W+maxrel*len(x)*s)/s)+8
            y=stretch(x[:m],s); r,k=ncc(tw,y,int(maxrel*len(x)*s)+1)
            if r>best[0]: best=(r,s,k)
        out[T.i]=best
        if best[0]>=gate: full.append(T)
    if full:
        for i,v in score_full(x,full,maxrel).items(): out[i]=v
    return out

# ---------------------------------------------------------------- fast coarse stage
W=256
GRID=2**(np.arange(-80*4,40*4+1)/48)            # stretch grid, quarter semitones, ~ -80..+40 semitones
_TW=np.array([np.r_[T.x[:W],np.zeros(max(0,W-T.n))] for T in TARGETS])
_TWn=np.linalg.norm(_TW,axis=1)
_TF={}
def _tf(N):
    if N not in _TF: _TF[N]=np.conj(np.fft.rfft(_TW,N,axis=1))
    return _TF[N]
def _wanted(x,pc,cc):
    """grid indices each target wants"""
    want={}
    for j,T in enumerate(TARGETS):
        if T.p and pc: cs=[pc/T.p*2**o for o in (-1,0,1)]; half=3
        else: cs=[cc/T.cent]; half=28
        idx=set()
        for c in cs:
            k=int(round(np.log2(max(c,1e-9))*48))+80*4
            for d in range(-half,half+1):
                if 0<=k+d<len(GRID): idx.add(k+d)
        want[j]=idx
    return want
def score(x,targets=None,maxrel=0.5,gate=0.75,maxoff=4096):
    x=np.asarray(x,float); x=x-x.mean()
    if len(x)<64 or np.abs(x).max()<1e-4: return {}
    pc=f0_cps(x); cc=centroid_cps(x)
    want=_wanted(x,pc,cc); allk=sorted(set().union(*want.values()))
    best=np.zeros(len(TARGETS)); bests=np.ones(len(TARGETS))
    t0=np.arange(len(x))
    for k in allk:
        s=GRID[k]
        if s<0.01 or s>40: continue
        ny=int(len(x)*s)
        if ny<W//2: continue
        off=min(int(maxrel*ny)+1,maxoff); m=min(ny,off+W)
        y=np.interp(np.arange(m)/s,t0,x)
        N=1<<int(np.ceil(np.log2(m+W)))
        rows=[j for j in range(len(TARGETS)) if k in want[j]]
        c=np.fft.irfft(np.fft.rfft(y,N)[None,:]*_tf(N)[rows],N,axis=1)[:,:max(1,m-W+1)]
        cs=np.cumsum(np.r_[0,y*y]); L=max(1,m-W+1)
        en=np.sqrt(np.maximum(cs[W:W+L]-cs[:L],0)) if m>=W else np.full(1,np.sqrt(cs[-1]))
        r=c[:,:len(en)]/(_TWn[rows][:,None]*np.maximum(en,1e-9)[None,:]); r[:,en<1e-6]=0
        rm=r.max(axis=1)
        for q,j in enumerate(rows):
            if rm[q]>best[j]: best[j]=rm[q]; bests[j]=s
    out={T.i:(float(best[j]),float(bests[j]),0) for j,T in enumerate(TARGETS)}
    sel=[T for j,T in enumerate(TARGETS) if best[j]>=gate and (targets is None or T in targets)]
    for T in sel:
        j=TARGETS.index(T); r=(0,0,0)
        for f in np.arange(-0.25,0.251,0.0625):
            s=bests[j]*2**(f/12); y=stretch(x,s); rr,o=ncc(T.x,y,min(int(maxrel*len(y))+1,maxoff))
            if rr>r[0]: r=(rr,s,o)
        if r[0]>0.5:
            for f in np.arange(-0.05,0.051,0.01):
                s=r[1]*2**(f/12); y=stretch(x,s); rr,o=ncc(T.x,y,min(int(maxrel*len(y))+1,maxoff))
                if rr>r[0]: r=(rr,s,o)
        out[T.i]=(r[0],r[1],r[2],'full')
    return out
