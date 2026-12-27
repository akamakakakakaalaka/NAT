"""does an arrangement sound like its own SNES game? every game of the pool is heard in up to six of its songs; a track is ranked against all of them
like.py ref            -> like_ref.npz
like.py <out> [n]      -> rank of the own game (1 = the closest of all) for n tracks per game"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,glob,json,subprocess,tempfile,shutil,random,numpy as np
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__)); FS=32000; W=np.hanning(1024)
mf=np.linspace(np.log(100),np.log(14500),41); fr=np.fft.rfftfreq(1024,1/FS); FB=np.array([np.interp(fr,[np.exp(mf[i])-max(32.,np.exp(mf[i])*.13),np.exp(mf[i]),np.exp(mf[i])+max(32.,np.exp(mf[i])*.13)],[0,1,0]) for i in range(41)]); assert (FB.sum(1)>0).all()
def wav(f,sec):
    r=subprocess.run([H+'/emu/spc','render',f,'-',str(sec)],capture_output=True); return np.frombuffer(r.stdout[:len(r.stdout)//4*4],'<i2').reshape(-1,2).astype(np.float32)
def feat(y):
    """timbre, dynamics, movement and stereo; loudness and song (key) taken out as far as possible"""
    if len(y)<FS*4 or abs(y).max()<200: return None
    w=y[:len(y)//1600*1600].reshape(-1,3200); w=np.sqrt((w**2).mean(1)); y=y*(3000/max(1e-3,np.sqrt((w[w>.25*w.max()]**2).mean())))                    # loudness does not count
    m=y.mean(1); d=y[:,0]-y[:,1]; n=(len(m)-1024)//512; F=np.lib.stride_tricks.sliding_window_view(m,1024)[::512][:n]; S=abs(np.fft.rfft(F*W))**2@FB.T; L=10*np.log10(S+3e3); e=L.max(1); ok=e>e.max()-45; L=L[ok]; L-=np.percentile(L,95)
    c=np.array([np.cos(np.pi*k*(np.arange(41)+.5)/41) for k in range(16)]); C=L@c.T/41; dC=C[2:]-C[:-2]; on=np.maximum(0,np.diff(L,axis=0)); b=np.array([on[:,i:i+10].mean(1) for i in(0,10,20,30)]); 
    M=np.array([abs(np.fft.rfft((x-x.mean())[:1024],2048))[4:260] for x in b]); M=np.array([[z[i:j].mean() for i,j in((0,16),(16,48),(48,100),(100,170),(170,256))] for z in M]); M=np.log(M+1e-3)
    q=lambda p:np.percentile(L,p,axis=0)[::2]; st=np.log10((d**2).mean()+1)-np.log10((m**2).mean()+1)
    return np.concatenate([C.mean(0)[1:]*2,C.std(0)*2,dC.std(0)*2,q(20)*.4,q(50)*.4,q(90)*.4,on.mean(0)[::2]*2,M.ravel(),[st*2]])
def refone(i):
    d=tempfile.mkdtemp(dir='/dev/shm'); subprocess.run(['7z','x','-y','-o'+d,H+'/rips/%d.7z'%i],capture_output=True); L=[]
    for f in sorted(glob.glob(d+'/**/*.sp[c0-9]',recursive=True)):
        b=open(f,'rb').read(0xac)[0xa9:0xac].split(b'\0')[0]; L.append((int(b) if b.isdigit() else 0,f))
    L=[f for s,f in L if s>=25] or [f for s,f in L]; L=L[::max(1,len(L)//6)][:6]; o=[feat(wav(f,24)) for f in L]; shutil.rmtree(d); return i,[x for x in o if x is not None]
def trk(a): f,h,g=a; return a,feat(wav(f,24))
NN=bool(os.environ.get('NN'))
def refs(h=None):
    """the real songs' features; h='0' or '1': only every second song of each game"""
    Z=np.load(H+'/like_ref.npz'); I=Z['i']; X=Z['X']
    if h is None: return I,X
    q=np.zeros(len(I),int)
    for u in np.unique(I): j=np.nonzero(I==u)[0]; q[j]=np.arange(len(j))%2
    m=q==int(h); return I[m],X[m]
class Judge:
    """how close a recording is to a game's real songs (cosine to the game's middle, directions that tell games apart)"""
    def __init__(s):
        I,X=refs(os.environ.get('JHALF')); s.mu=X.mean(0); s.sd=X.std(0)+1e-6; A=(X-s.mu)/s.sd; U=np.unique(I); w=np.concatenate([A[I==u]-A[I==u].mean(0) for u in U]); C=w.T@w/len(w); C=.7*C+.3*np.eye(len(C))*np.trace(C)/len(C); e,v=np.linalg.eigh(C); s.T=v/np.sqrt(e); c=np.array([(A[I==u]@s.T).mean(0) for u in U]); s.m=c.mean(0); c=c-s.m; s.c={int(u):x/np.linalg.norm(x) for u,x in zip(U,c)}
    def __call__(s,y,own):
        x=feat(y)
        if x is None or own not in s.c: return None
        z=((x-s.mu)/s.sd)@s.T-s.m; return float(z@s.c[own]/(np.linalg.norm(z)+1e-9))
B9=[('mfcc mean',0,15),('mfcc spread',15,31),('mfcc movement',31,47),('quiet spectrum',47,68),('mid spectrum',68,89),('loud spectrum',89,110),('onset strength',110,131),('rhythm movement',131,151),('stereo',151,152)]
def main():
    if sys.argv[1]=='ref':
        import pickle; I=[int(os.path.basename(p)[:-4]) for p in glob.glob('sets/*.pkl')]; I=[i for i in I if os.path.exists('rips/%d.7z'%i)]
        with Pool(4) as p: R=p.map(refone,I,chunksize=2)
        np.savez('like_ref.npz',i=np.array([i for i,f in R for _ in f]),X=np.array([x for _,f in R for x in f])); print(len(R),'sets',sum(len(f) for _,f in R),'songs'); return
    I,X=refs(os.environ.get('EHALF')); mu=X.mean(0); 
    # directions that tell games apart (within-game scatter whitened)
    U=np.unique(I); A=X-mu; sd=A.std(0)+1e-6; A=A/sd; cen=np.array([A[I==u].mean(0) for u in U]); w=np.concatenate([A[I==u]-A[I==u].mean(0) for u in U]); Cw=w.T@w/len(w); Cw=.7*Cw+.3*np.eye(len(Cw))*np.trace(Cw)/len(Cw); e,v=np.linalg.eigh(Cw); T=v/np.sqrt(e); cen=cen@T; A=A@T
    def rank(x,own,skip=None):
        c=cen.copy()
        if skip is not None: k=np.nonzero(U==own)[0][0]; J=(I==own)&(np.arange(len(I))!=skip); c[k]=A[J].mean(0)
        if NN:
            a=A-A.mean(0); y=x-A.mean(0); s=(a@y)/(np.linalg.norm(a,axis=1)*np.linalg.norm(y)+1e-9)
            if skip is not None: s=s.copy(); s[skip]=-9
            b=np.full(len(U),-9.); np.maximum.at(b,np.searchsorted(U,I),s); o=float(b[U==own][0]); return int((b>o).sum())+1,o
        c2=c-cen.mean(0); y=x-cen.mean(0); s=(c2@y)/(np.linalg.norm(c2,axis=1)*np.linalg.norm(y)+1e-9); o=float(s[U==own][0]); return int((s>o).sum())+1,o
    if sys.argv[1]=='ceil':
        import pickle; Q=[x for x in pickle.load(open('ceil.pkl','rb')) if x[2] is not None and x[3] is not None and not isinstance(x[2],str) and x[0] in U]; f=lambda j:np.array([rank(((x[j]-mu)/sd)@T,x[0])[0] for x in Q]); a,b=f(2),f(3)
        for n,r in(('the real files',a),('same songs through our player',b)): print(n,len(r),'songs: median rank',np.median(r),'first %.2f top 10 %.2f top 43 %.2f'%(np.mean(r==1),np.mean(r<=10),np.mean(r<=43)))
        w=np.sqrt(np.mean([((X[I==u]-X[I==u].mean(0))**2).mean(0) for u in U],0))+1e-6; D=np.array([(x[3]-x[2])/w for x in Q]); [print(n.ljust(16),'off by %.2f'%np.sqrt((D[:,i:j]**2).mean()),np.round(np.median(D[:,i:j],0),1).tolist()) for n,i,j in B9]; return
    if sys.argv[1]=='self': 
        r=[rank(A[j],I[j],j)[0] for j in range(len(I)) if (I==I[j]).sum()>2]; print('a game\'s own real songs rank their game: median',np.median(r),'first',np.mean(np.array(r)==1).round(2),'top 10',np.mean(np.array(r)<=10).round(2),'of',len(U)); return
    out=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 2; Q=[]; random.seed(5)
    for f in sorted(glob.glob(out+'/log/*.json')):
        g=os.path.basename(f)[:-5]; R=[r for r in json.load(open(f)) if 'pal' in r and r['sec']>15 and r['home'] in U]; PK={(r['g'],r['i']) for r in json.load(open(os.environ['PICK']))} if os.environ.get('PICK') else None; R=[r for r in R if (g,r['i']) in PK] if PK else R; random.Random(g).shuffle(R); Q+=[('%s/%s/%s'%(out,g,r['file']),r['home'],g) for r in R[:n]]
    fc=out.replace('/','_')+'_feat.pkl'
    import pickle
    if NN and os.path.exists(fc): R=pickle.load(open(fc,'rb'))
    else:
        with Pool(4) as p: R=[(a,x) for a,x in p.imap(trk,Q,chunksize=4) if x is not None]
        pickle.dump(R,open(fc,'wb'))
    r=[(rank(((x-mu)/sd)@T,a[1]),a) for a,x in R]; k=np.array([z[0][0] for z in r]); s=np.array([z[0][1] for z in r]); print(out,len(k),'tracks: own game ranks median %d of %d, first %.2f, top 10 %.2f, top 43 (a tenth) %.2f, closeness %.3f'%(np.median(k),len(U),np.mean(k==1),np.mean(k<=10),np.mean(k<=43),s.mean())); json.dump([(a[0],a[1],int(x),float(y)) for (x,y),a in r],open(out.replace('/','_')+'_like.json','w'))
if __name__=='__main__': main()
