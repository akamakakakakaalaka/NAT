import numpy as np
BPO=48; FMIN=1/4096.; NB=int(np.log2(0.5/FMIN)*BPO)   # cycles/sample from 1/4096 to 0.5
_CF=FMIN*2**(np.arange(NB)/BPO)
def logspec(x,nfft=4096):
    x=np.asarray(x,float); x=x[:65536]
    if len(x)<nfft: x=np.r_[x,np.zeros(nfft-len(x))]
    hop=nfft//2; fr=[x[i:i+nfft]*np.hanning(nfft) for i in range(0,len(x)-nfft+1,hop)][:16]
    P=np.mean([np.abs(np.fft.rfft(f))**2 for f in fr],0); f=np.fft.rfftfreq(nfft)
    L=np.interp(_CF,f,np.log(P+1e-12*P.max()+1e-30))
    # only bins with real resolution (>= 2 fft bins per log bin is not needed; smooth a bit)
    L=np.convolve(L,np.ones(5)/5,'same')
    return L-L.mean()
def shift_scores(Lc,Lt,kmin=-80*4,kmax=40*4):
    """score for each grid shift k (candidate stretched by 2**(k/48) aligns its spectrum with the target)"""
    # stretching candidate by s moves its spectrum DOWN by log2(s) octaves: Lc_stretched(b)=Lc(b+k)
    ks=np.arange(kmin,kmax+1); out=np.full(len(ks),-1.0)
    for i,k in enumerate(ks):
        a=Lc[max(0,k):NB+min(0,k)]; b=Lt[max(0,-k):NB-max(0,k)]
        if len(a)<BPO*2: continue
        a=a-a.mean(); b=b-b.mean(); d=np.sqrt((a*a).sum()*(b*b).sum())
        out[i]=(a*b).sum()/d if d>0 else -1
    return ks,out
def shift_scores_fast(Lc,LtF,LtS,kmin=-80*4,kmax=40*4,minov=96):
    """vectorised Pearson correlation of Lc[b+k] with Lt[b] over the overlap, for all k; LtF/LtS precomputed per target"""
    n=NB; N=LtF['N']
    A=np.fft.rfft(Lc,N); c=np.fft.irfft(A[None,:]*LtF['F'],N)          # c[:,k] = sum_b Lc[b+k]*Lt[b]  (k mod N)
    ks=np.arange(kmin,kmax+1); kk=ks%N
    ov=n-np.abs(ks)
    ca=np.r_[0,np.cumsum(Lc)]; ca2=np.r_[0,np.cumsum(Lc*Lc)]
    lo_a=np.maximum(0,ks); hi_a=np.minimum(n,n+ks)
    sa=ca[hi_a]-ca[lo_a]; sa2=ca2[hi_a]-ca2[lo_a]
    lo_b=np.maximum(0,-ks); hi_b=np.minimum(n,n-ks)
    sb=LtS['c'][:,hi_b]-LtS['c'][:,lo_b]; sb2=LtS['c2'][:,hi_b]-LtS['c2'][:,lo_b]
    cov=c[:,kk]-sa*sb/ov; va=sa2-sa*sa/ov; vb=sb2-sb*sb/ov
    r=cov/np.sqrt(np.maximum(va*vb,1e-12)); r[:,ov<minov]=-1
    return ks,r
def prep_targets(Ls):
    Lt=np.array(Ls); N=1<<int(np.ceil(np.log2(2*NB)))
    F=np.conj(np.fft.rfft(Lt,N,axis=1))
    return dict(F=F,N=N),dict(c=np.c_[np.zeros(len(Lt)),np.cumsum(Lt,1)],c2=np.c_[np.zeros(len(Lt)),np.cumsum(Lt*Lt,1)])
