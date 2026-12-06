import sys, numpy as np, librosa
a,sr=librosa.load(sys.argv[1],sr=32768); 
for p in sys.argv[2:]:
    b,_=librosa.load(p,sr=32768)
    oa=np.abs(librosa.stft(a[:sr*60],n_fft=2048,hop_length=1024)); 
    # align coarse via known lag search
    best=None
    for lag in range(0,1600,32):
        ob=np.abs(librosa.stft(b[lag:lag+sr*60],n_fft=2048,hop_length=1024)); n=min(oa.shape[1],ob.shape[1])
        A=20*np.log10(oa[:,:n]+1e-4); B=20*np.log10(ob[:,:n]+1e-4)
        d=np.sqrt(((A-B)**2).mean())
        if best is None or d<best[0]: best=(d,lag,A,B)
    d,lag,A,B=best; f=librosa.fft_frequencies(sr=sr,n_fft=2048)
    bands=[(0,500),(500,2000),(2000,5000),(5000,8000),(8000,16384)]
    print(p,'lag',lag,'LSD',round(d,2),[ (lo, round(float(np.sqrt(((A[(f>=lo)&(f<hi)]-B[(f>=lo)&(f<hi)])**2).mean())),1), round(float((B[(f>=lo)&(f<hi)]-A[(f>=lo)&(f<hi)]).mean()),1)) for lo,hi in bands])
