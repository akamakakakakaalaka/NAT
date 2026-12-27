"""tempo of the GBA original as heard against the GBC version, from the audio: whole song and by thirds"""
import sys,json,numpy as np
from concurrent.futures import ProcessPoolExecutor
import audio,subprocess,tempfile,soundfile as sf
def fit(A,B,Z,lags):
    best=(-1,1,0)
    for z in Z:
        i=np.minimum(len(B)-1,(np.arange(int(len(B)/z))*z).astype(int)); C=B[i]
        for l in lags: best=max(best,(audio.corr(A[max(0,l):],C[max(0,-l):]),float(z),l))
    return best
def one(q):
    k,p=q; s=int(min(75,audio.L[k][p-1]['sec']-1))
    with tempfile.TemporaryDirectory(dir='.') as d:
        subprocess.run([audio.T+'gsf2wav',audio.L[k][p-1]['mg'],d+'/a.wav','16384',str(s),'0'],check=True,capture_output=True); subprocess.run([audio.T+'gbs2wav','out_%s.gbs'%k,d+'/b.wav',str(p),str(int(s*1.1)),'0','16384'],check=True,capture_output=True)
        a,ra=sf.read(d+'/a.wav',always_2d=True); b,rb=sf.read(d+'/b.wav',always_2d=True)
    A=audio.chroma(a,ra,.05); B=audio.chroma(b,rb,.05); c=fit(A,B,np.arange(.80,1.06,.005),range(-8,9,4)); f=fit(A,B,np.arange(c[1]-.005,c[1]+.0051,.001),range(c[2]-4,c[2]+5,2))
    # drift: the ratio needed by the first and by the second half on their own
    h=len(A)//2; g=fit(A[:h],B,np.arange(f[1]-.03,f[1]+.031,.003),range(-8,9,4)); return k,p,s,round(f[0],3),round(f[1],4),round(g[1],4)
if __name__=='__main__':
    a=sys.argv[1:]; J=[(x.split(':')[0],int(x.split(':')[1])) for x in a if ':' in x] or [(k,i+1) for k in a for i in range(len(audio.L[k])) if audio.L[k][i]['sec']>9]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,J))
    json.dump(R,open('tempo_%s.json'%'_'.join(a)[:20].replace(':','-'),'w'))
    for r in R: print(r[0]+':%d'%r[1],r[2],'s match',r[3],'ratio',r[4],'first half',r[5])
