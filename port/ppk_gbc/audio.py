"""end to end: the GBA original as rendered from its GSF against the new GBC version, as audio: same tempo, same harmony at the same time?"""
import json,random,subprocess,tempfile,sys,os,numpy as np,soundfile as sf
from concurrent.futures import ProcessPoolExecutor
import os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
L=json.load(open('listed.json')); T=ROOT+'/tools/'
def chroma(x,r,hop=.1):
    x=x.mean(1); n=8192; h=int(r*hop); f=np.fft.rfftfreq(n,1/r); ok=(f>110)&(f<2200); pc=np.round(12*np.log2(f[ok]/440)).astype(int)%12; w=np.hanning(n); C=[]
    for i in range(0,len(x)-n,h): s=np.abs(np.fft.rfft(x[i:i+n]*w))[ok]; C.append(np.bincount(pc,s,12))
    C=np.array(C); C=C/np.maximum(C.max(1,keepdims=True),1e-6); return C-C.mean(1,keepdims=True)
def corr(a,b):
    n=min(len(a),len(b)); a,b=a[:n],b[:n]; return float((a*b).sum()/max(1e-9,np.sqrt((a*a).sum()*(b*b).sum())))
def one(q):
    k,p=q; s=min(45,L[k][p-1]['sec']-2)
    with tempfile.TemporaryDirectory(dir='.') as d:
        subprocess.run([T+'gsf2wav',L[k][p-1]['mg'],d+'/a.wav','32768','%d'%int(s),'0'],check=True,capture_output=True); subprocess.run([T+'gbs2wav','out_%s.gbs'%k,d+'/b.wav',str(p),'%.1f'%s,'0','32768'],check=True,capture_output=True)
        a,ra=sf.read(d+'/a.wav',always_2d=True); b,rb=sf.read(d+'/b.wav',always_2d=True)
    A=chroma(a,ra); B=chroma(b,rb); best=max((corr(np.roll(A[max(0,l):] ,0,0),B[max(0,-l):]),l) for l in range(-8,9)); l=best[1]; A=A[max(0,l):]; B=B[max(0,-l):]
    # tempo: stretch B a little; transposition: rotate
    st=max((corr(A,B[np.minimum(len(B)-1,(np.arange(int(len(B)/z))*z).astype(int))]),z) for z in(.94,.96,.98,.99,1,1.01,1.02,1.04,1.06))
    tr=int(np.argmax([corr(A,np.roll(B,z,1)) for z in range(12)])); return k,p,best[0],l,st[1],tr,s,A,B
if __name__=='__main__':
    n=int(sys.argv[1]) if len(sys.argv)>1 else 8; random.seed(5); J=[(k,p) for k in '34567D' for p in random.sample([i+1 for i in range(len(L[k])) if L[k][i]['sec']>12],n)]
    with ProcessPoolExecutor(3) as ex: R=list(ex.map(one,J))
    own=[r[2] for r in R]; oth=[corr(R[i][7],R[(i+j)%len(R)][8]) for i in range(len(R)) for j in(3,7,11)]
    print(len(R),'songs; harmony match with its own original: median %.2f, p10 %.2f; with another song: median %.2f, p90 %.2f'%(np.median(own),np.percentile(own,10),np.median(oth),np.percentile(oth,90)))
    print('tempo exact in',sum(r[4]==1 for r in R),'| key right in',sum(r[5]==0 for r in R),'| look at',[(r[0],r[1],round(r[2],2),'tempo x%.2f'%r[4],'shift %d'%r[5]) for r in R if r[4]!=1 or r[5] or r[2]<.35])
