import numpy as np, soundfile as sf, json, sys
SR=32768
def f0_of(x):
    """fundamental via normalized autocorrelation (YIN-like) on a mono window."""
    x=x-x.mean()
    if np.sqrt((x**2).mean())<30: return None
    n=len(x); X=np.fft.rfft(x,2*n); ac=np.fft.irfft(X*np.conj(X))[:n]
    cs=np.cumsum(np.r_[0,x*x]); e0=cs[n]-cs[0]
    lags=np.arange(1,n//2); d=e0+ (cs[n]-cs[lags])-2*ac[lags]  # approx difference function
    d=np.r_[1,d]; cm=d*np.arange(len(d))/np.maximum(np.cumsum(d),1e-9)
    lo=int(SR/2000); hi=int(SR/40)
    k=lo+np.argmin(cm[lo:hi])
    for j in range(lo,hi):           # first dip below threshold
        if cm[j]<0.15 and cm[j]<=cm[j+1]: k=j; break
    if cm[k]>0.5: return None
    # parabolic refine
    a,b,c=cm[k-1],cm[k],cm[k+1]; k=k+0.5*(a-c)/(a-2*b+c+1e-12)
    return SR/k
def chroma(x):
    S=np.abs(np.fft.rfft(x*np.hanning(len(x)))); f=np.fft.rfftfreq(len(x),1/SR)
    m=(f>50)&(f<5000); pc=(np.round(12*np.log2(f[m]/440))%12).astype(int)
    C=np.bincount(pc,weights=S[m]**2,minlength=12); return C/(C.sum()+1e-12)
def flatness(x):
    S=np.abs(np.fft.rfft(x*np.hanning(len(x))))+1e-9; return float(np.exp(np.mean(np.log(S)))/np.mean(S))
def triad_score(C):
    """best match of chroma to harmonic-weighted single note / major / minor templates."""
    def tmpl(ivs):
        t=np.zeros(12)
        for iv in ivs:
            for h,w in ((1,1.0),(2,0.6),(3,0.4),(4,0.3),(5,0.2),(6,0.15)):
                t[(iv+int(round(12*np.log2(h))))%12]+=w
        return t/np.linalg.norm(t)
    best=[]
    for root in range(12):
        for name,ivs in (('note',[0]),('maj',[0,4,7]),('min',[0,3,7]),('5th',[0,7])):
            t=np.roll(tmpl(ivs),root); best.append((float(C/np.linalg.norm(C)@t),name,root))
    best.sort(reverse=True); return best[:3]
def analyse(wav, instruments, seg=360/59.7275):
    x,_=sf.read(wav); x=x.mean(1)*32768
    out={}
    for k,i in enumerate(instruments):
        s0=int(k*seg*SR); A=x[s0:s0+int(2*SR)]; R=x[s0+int(20*6/59.7275*SR):s0+int(20*6/59.7275*SR)+int(SR)]; B=x[s0+int(30*6/59.7275*SR):s0+int(30*6/59.7275*SR)+int(2*SR)]
        env=np.array([np.sqrt((A[j:j+328]**2).mean()) for j in range(0,len(A)-328,328)])   # 10 ms
        if env.max()<20: out[i]=dict(silent=True); continue
        pk=int(np.argmax(env)); fa=f0_of(A[int(0.15*SR):int(0.15*SR)+4096]); fb=f0_of(B[int(0.15*SR):int(0.15*SR)+4096])
        ma=69+12*np.log2(fa/440) if fa else None; mb=69+12*np.log2(fb/440) if fb else None
        C=chroma(A[int(0.05*SR):int(0.6*SR)])
        out[i]=dict(silent=False, peak_db=float(20*np.log10(env.max()/32768)), attack_ms=pk*10,
                    sustain=float(env[min(len(env)-1,150)]/env.max()), dur_ms=int(10*np.sum(env>env.max()*0.1)),
                    release=float(np.sqrt((R[:3277]**2).mean())/env.max()),
                    midiA=ma, midiB=mb, tuneA=(ma-49) if ma else None, tuneB=(mb-37) if mb else None,
                    flat=flatness(A[:8192]), triads=triad_score(C))
    return out
if __name__=='__main__':
    meta=json.load(open('cat/meta.json')); res={}
    for host in ('BfBB','Movie'):
        res[host]=analyse(f'cat/{host}.wav', meta[host]['instruments'])
    json.dump(res,open('cat/features.json','w'),indent=0)
