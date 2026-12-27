"""do my SPC files play the same in ffmpeg's libgme? envelope + spectrum match over windows, gme.py files..."""
import sys,subprocess,numpy as np
def one(f,sec=20):
    a=np.frombuffer(subprocess.run(['emu/spc','render',f,'-',str(sec)],capture_output=True).stdout,'<i2').reshape(-1,2).astype(float).mean(1)
    b=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-t',str(sec),'-ac','1','-ar','32000','-f','s16le','-'],capture_output=True).stdout,'<i2').astype(float)
    B0=b; R=[]
    for z in (1.0022,1/1.0022,1.): b=np.interp(np.arange(int(len(B0)/z))*z,np.arange(len(B0)),B0); R.append(cmp(a,b)+(round(z,4),))
    return max(R,key=lambda r:r[2])
def cmp(a,b):
    n=3200; S=lambda x:np.array([np.log1p(abs(np.fft.rfft(x[i:i+n]*np.hanning(n)))[:1200]/3000) for i in range(0,len(x)-n,n)])
    best=(-1,0)
    for l in range(-800,2400,80):
        A=a[max(0,l):]; B=b[max(0,-l):]; m=min(len(A),len(B)); p,q=S(A[:m][:32000*6]),S(B[:m][:32000*6]); k=min(len(p),len(q)); c=np.corrcoef(p[:k].ravel(),q[:k].ravel())[0,1]
        if c>best[0]: best=(c,l)
    l=best[1]; A=a[max(0,l):]; B=b[max(0,-l):]; m=min(len(A),len(B)); p,q=S(A[:m]),S(B[:m]); return round(float(best[0]),3),l,round(float(np.corrcoef(p.ravel(),q.ravel())[0,1]),3),round(float(np.sqrt((B**2).mean()/(A**2).mean())),2)
for f in sys.argv[1:]: print(f[-40:],one(f))
