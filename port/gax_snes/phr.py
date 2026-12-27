"""recorded chords, riffs and drum loops of the GAX games written out as notes and hits -> phr.json {ent: {kind, fs, sec, ev: [(sec, len, midi or drum key, amp)]}} (times and pitches at the usual playback rate)"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,pickle,glob,collections,numpy as np; HH='work/snes'; sys.path.insert(0,'work/gm/bin')
from scipy.optimize import nnls; from multiprocessing import Pool
MI=np.arange(33,97)
def flux(x,fs,hop):
    w=int(.032*fs); n=max(1,(len(x)-w)//hop+1); F=np.array([np.abs(np.fft.rfft(np.pad(x[i*hop:i*hop+w],(0,max(0,w-len(x[i*hop:i*hop+w]))))*np.hanning(w))) for i in range(n)]); f=np.fft.rfftfreq(w,1/fs); return F,f
def onsets(x,fs,thr=.18,gap=.06):
    hop=int(.008*fs); F,f=flux(np.concatenate([np.zeros(int(.03*fs)),x]),fs,hop); L=np.log1p(20*F/(F.max()+1e-9)); d=np.maximum(0,np.diff(L,axis=0,prepend=0*L[:1])).sum(1); d=d/(d.max()+1e-9); o=[]
    for i in range(len(d)):
        if d[i]>=thr and d[i]==d[max(0,i-4):i+5].max() and (not o or (i-o[-1])*hop/fs>gap): o.append(i)
    return [max(0.,i*hop/fs-.012) for i in o] or [0.],F,f,hop
def poly(x,fs):
    """notes sounding in a stretch: harmonic series fitted to its spectrum"""
    n=len(x); z=1<<16; S=np.abs(np.fft.rfft(x*np.hanning(n),z)); f=np.arange(len(S))*fs/z; top=min(fs/2*.95,5000); g=np.arange(33*3,int(3*(69+12*np.log2(top/440))))/3.; q=440*2**((g-69)/12); b=np.array([S[max(0,int(a*2**(-1/72)*z/fs)):int(a*2**(1/72)*z/fs)+2].max() for a in q]); b=np.sqrt(b/(b.max()+1e-9)); b[b<.12]=0; D=[]
    res=max(1.2,2.2*fs/n)
    for m in MI:
        f0=440*2**((m-69)/12); d=np.zeros(len(q))
        for k in range(1,13): w=np.maximum(12*np.log2(1+res/(k*f0)),.35); d+=k**-.45*np.exp(-.5*((g-(m+12*np.log2(k)))/w)**2)
        D.append(d/np.linalg.norm(d))
    a,_=nnls(np.array(D).T,b); r=a/(a.max()+1e-9); P=[int(MI[i]) for i in np.argsort(-r) if r[i]>.3][:5]; out=[]
    for m in P:                                                   # neighbours a semitone apart are one note
        if all(abs(m-k)>1 for k in out): out.append(m)
    return [(m,float(r[m-33])) for m in out[:4]]
def job(a):
    i,kind,x,fs=a; x=x/(np.abs(x).max()+1e-9); sec=len(x)/fs; o,F,f,hop=onsets(x,fs,*((.2,.055) if kind=='dloop' else (.3,.11))); ev=[]
    if kind=='dloop':
        bands=[(30,130),(250,2500),(5000 if fs>11000 else 3000,fs/2)]; E=np.array([F[:,(f>=a)&(f<b)].sum(1) for a,b in bands]); R=[]
        for t in o:
            j=int((t+.012)*fs/hop); a=E[:,max(0,j-2):j+1].min(1); b=E[:,j:j+5].max(1); R.append(np.maximum(0,b-a))
        R=np.array(R); M=R.max(0)+1e-9; r=R/M; amp=np.sqrt((R**2).sum(1)); amp/=amp.max()
        for t,q,a in zip(o,r,amp):
            k=[]
            if q[0]>.4: k.append(36)
            if q[1]>.5 and not(q[0]>.8 and q[1]<.75): k.append(38)
            if not k or (q[2]>.45 and 38 not in k): k.append(42)
            for c in k: ev.append((round(t,4),.1,c,round(float(max(.25,min(1,a*(1 if c!=42 else .7)))),3)))
    else:
        ends=o[1:]+[sec]
        for t,e in zip(o,ends):
            s=x[int((t+.02)*fs):int(min(e,t+.5)*fs)]
            if len(s)<.03*fs or np.sqrt((s**2).mean())<.03: continue
            l=float(np.sqrt((s**2).mean()))
            for m,a in poly(s,fs): ev.append((round(t,4),round(e-t,4),m,round(l*a,3)))
        mx=max([v[3] for v in ev] or [1]); ev=[(a,b,c,round(d/mx,3)) for a,b,c,d in ev]
    return i,dict(kind=kind,fs=fs,sec=round(sec,3),ev=ev)
if __name__=='__main__':
    import lab as LB; from inh import slot
    E=pickle.load(open('work/gm/logs/ents.pkl','rb')); by={e['id']:e for e in E}; want={}
    for p in glob.glob(HH+'/src/*.pkl'):
        if '(Prototype)' in p: continue
        for s in pickle.load(open(p,'rb')):
            for n in s['notes']:
                if n['kind']=='phrase': want.setdefault(n['ent'],'phrase')
            for d in s['drums']:
                if d['cls']==100: want[d['ent']]='dloop'
    J=[]
    for i,k in want.items():
        try: u,s=slot(by[i]); d=np.asarray(s['data'],float); st=min(s.get('start') or 0,len(d)-1); d=d[st:]; J.append((i,k,d-d.mean(),float(u['fs'])))
        except Exception as e: print('no recording',i,k,repr(e)[:80])
    with Pool(3) as p: R=dict(p.map(job,J,chunksize=2))
    json.dump({str(k):v for k,v in R.items()},open(HH+'/phr.json','w')); print(len(R),collections.Counter(v['kind'] for v in R.values()))
    for i in(1862,1844,1926,2447,2374,1678,2734,1513,2306,619): 
        if i in R: print(i,R[i]['kind'],R[i]['sec'],R[i]['ev'][:14])
