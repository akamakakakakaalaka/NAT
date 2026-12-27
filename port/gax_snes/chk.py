"""every SNES track against its GBA original as audio: harmony over time, key, tempo, level by frequency range -> chk.json
chk.py <out dir> [n songs per game] [game filter]"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,pickle,glob,subprocess,random,hashlib,numpy as np,soundfile as sf
from multiprocessing import Pool
T='/home/user/NAT/tools/'; HH='work/snes/'; SEC=30
def feat(x,r,hop=.1):
    """chroma, onset strength (100/s) and levels by octave"""
    x=x.mean(1) if x.ndim>1 else x; n=8192; h=int(r*hop); f=np.fft.rfftfreq(n,1/r); ok=(f>90)&(f<2200); pc=np.round(12*np.log2(f[ok]/440)).astype(int)%12; w=np.hanning(n); C=[];P=0; x=np.pad(x,(n//2,n))
    for i in range(0,len(x)-n,h): s=np.abs(np.fft.rfft(x[i:i+n]*w)); C.append(np.bincount(pc,s[ok],12)); P=P+s**2
    C=np.array(C); C=C/np.maximum(C.max(1,keepdims=True),1e-6)
    m=512; g=r//100; L=[np.log1p(np.abs(np.fft.rfft(x[i:i+m]*np.hanning(m)))/(np.abs(x).max()*3+1e-9)) for i in range(0,len(x)-m,g)]; L=np.array(L); o=np.maximum(0,np.diff(L,axis=0,prepend=L[:1])).sum(1)
    e=[45,90,180,360,720,1440,2880,5760,11000]; B=[10*np.log10(P[(f>=a)&(f<b)].sum()+1e-9) for a,b in zip(e,e[1:])]; return C.astype(np.float32),o.astype(np.float32),np.array(B)-max(B)
def nc(C): return C-C.mean(1,keepdims=True)
def corr(a,b): n=min(len(a),len(b)); a,b=a[:n],b[:n]; return float((a*b).sum()/max(1e-9,np.sqrt((a*a).sum()*(b*b).sum())))
def ref(path,sec):
    k=HH+'ref/'+hashlib.md5(('%s|%d'%(path,sec)).encode()).hexdigest()[:16]+'.npz'
    if not os.path.exists(k):
        w=k[:-4]+'.wav'; subprocess.run([T+'gsf2wav',path,w,'32768','%d'%sec,'0'],check=True,capture_output=True); a,r=sf.read(w,always_2d=True); os.remove(w); C,o,B=feat(a[:sec*r],r); np.savez(k,C=C,o=o,B=B)
    q=np.load(k); return q['C'],q['o'],q['B']
def one(j):
    g,i,path,sec,spc=j; s=int(min(SEC,max(3,sec)))
    try: A,oa,Ba=ref(path,s)
    except Exception as e: return dict(g=g,i=i,err=repr(e)[:90])
    r=subprocess.run([HH+'emu/spc','render',spc,'-',str(s)],capture_output=True); y=np.frombuffer(r.stdout,'<i2').reshape(-1,2).astype(float)/32768; B,ob,Bb=feat(y,32000)
    # time offset from onsets, then harmony
    n=min(len(oa),len(ob)); lag=max((corr(oa[max(0,l):n]-oa.mean(),ob[max(0,-l):n]-ob.mean()),l) for l in range(-60,61)); l=int(round(lag[1]/10)); a=nc(A)[max(0,l):]; b=nc(B)[max(0,-l):]
    c=corr(a,b); st=max((corr(a,b[np.minimum(len(b)-1,(np.arange(int(len(b)/z))*z).astype(int))]),z) for z in (.96,.98,.99,1,1.01,1.02,1.04)); tr=[corr(a,np.roll(b,z,1)) for z in range(12)]
    return dict(g=g,i=i,harm=round(c,3),on=round(lag[0],3),lag=lag[1],st=st[1] if st[0]>c+.01 else 1,tr=int(np.argmax(tr)),trc=round(max(tr),3),band=[round(x,1) for x in Bb-Ba],rms=round(float(np.sqrt((y**2).mean())),4))
if __name__=='__main__':
    d=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 3; flt=sys.argv[3] if len(sys.argv)>3 else ''; J=[]; random.seed(4)
    for p in sorted(glob.glob('src/*.pkl')):
        g=p[4:-4]
        if flt not in g or not os.path.isdir('%s/%s'%(d,g)): continue
        S=pickle.load(open(p,'rb')); Q={r['i']:r for r in json.load(open('%s/log/%s.json'%(d,g))) if 'peak' in r}; I=[i for i in Q if len(S[i]['notes'])>12]; I=I if len(I)<=n else sorted(random.sample(I,n)); J+=[(g,i,S[i]['path'],S[i]['end']/59.73,'%s/%s/%s'%(d,g,Q[i]['file'])) for i in I]
    with Pool(3) as p: R=p.map(one,J,chunksize=2)
    json.dump(R,open(d.strip('/').replace('/','_')+'_chk.json','w')); X=[r for r in R if 'err' not in r]; print(len(R),'tracks,',len(R)-len(X),'errors',[r for r in R if 'err' in r][:3])
    h=np.array([r['harm'] for r in X]); print('harmony: p10 %.2f median %.2f p90 %.2f | onsets median %.2f | key right %d of %d | tempo right %d'%(*np.percentile(h,[10,50,90]),np.median([r['on'] for r in X]),sum(r['tr']==0 for r in X),len(X),sum(r['st']==1 for r in X))); print('band dB vs original',np.round(np.median([r['band'] for r in X],0),1))
    for r in sorted(X,key=lambda r:r['harm'])[:12]: print(r['g'][:30],r['i'],r['harm'],'on',r['on'],'lag',r['lag'],'key+%d %.2f'%(r['tr'],r['trc']),'tempo',r['st'],r['band'])
