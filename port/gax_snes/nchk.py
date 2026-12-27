"""notes the emulated chip plays against the notes the arranger wrote: nchk.py <n> [filter]"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,pickle,glob,random,subprocess,collections,numpy as np,arr as A,parts as PT; from multiprocessing import Pool
D=np.dtype([('k','u1'),('v','u1'),('s','u1'),('e','u1'),('g','u1'),('f','u1'),('l','i1'),('r','i1'),('t','<u4'),('x','u1',16),('p','u1',4)]); G=json.load(open('games.json'))
def one(j):
    g,i=j; S=pickle.load(open('src/%s.pkl'%g,'rb')); x=G[g.replace(' (Prototype)','')]; B=A.bank(); sets=[int(k) for k in x['picks'] if int(k) in B.by and B.H.get(int(k))]
    if not sets: return None
    s=S[i]; keep={}; o0=A.write
    def w(a,*q,**k): keep['a']=a; return o0(a,*q,**k)
    A.write=w; f='out/n_%d_%s.spc'%(i,abs(hash(g))%9999); r=A.make(s,sets,collections.Counter(),PT.krefs(S),f,{}); A.write=o0
    if not r or 'fail' in r: return (g,i,r)
    a=keep['a']; sec=min(40,a['E']/PT.FR if not a['once'] else 40); subprocess.run(['emu/spc','log',f,f+'.b',str(sec)],check=True); E=np.fromfile(f+'.b',D); os.remove(f); os.remove(f+'.b'); K=E[E['k']==1]; bad=n=miss=0; dt=[]; dp=[]
    for v in range(8):
        k=K[K['v']==v]; ev=[e for e in a['V'][v]['ev'] if e[0]<sec*A.F.TICK-2]; t=k['t'].astype(int)/32000*A.F.TICK; n+=len(ev); m=min(len(ev),len(t)); miss+=abs(len(ev)-len([q for q in t if q<sec*A.F.TICK-2]))
        for e,q,z in zip(ev,t[:m],k[:m]):
            dt.append(q-e[0]); I=a['I'][a['IN'][e[2]]]; p=int(z['x'][0])|int(z['x'][1])<<8; key=e[3]['k']+e[3]['bend'][0][1]+e[3].get('det',0); wp=min(16383,4096*2**((key-I['m0'])/12)); dp.append(1200*np.log2(max(p,1)/wp)) if wp<16383 else None
    dt=np.array(dt or [0]); dp=np.array(dp or [0]); return g,i,n,miss,round(float(np.median(dt)),2),round(float(np.ptp(dt)),2),round(float(np.percentile(abs(dp),99)),1),int((abs(dp)>12).sum())
if __name__=='__main__':
    random.seed(int(sys.argv[1])); L=[p[4:-4] for p in glob.glob('src/*.pkl') if (sys.argv[2] if len(sys.argv)>2 else '') in p]; J=[]
    for g in random.sample(L,min(len(L),int(sys.argv[1]))): S=pickle.load(open('src/%s.pkl'%g,'rb')); J.append((g,random.choice([i for i,s in enumerate(S) if s['notes'] or s['drums']])))
    with Pool(3) as p: R=[r for r in p.map(one,J,chunksize=1) if r]
    ok=[r for r in R if len(r)>3]; print(len(ok),'songs',sum(r[2] for r in ok),'notes; missing/extra',sum(r[3] for r in ok),'; offset ticks',np.median([r[4] for r in ok]),'worst spread',max(r[5] for r in ok),'; pitch error p99 cents',max(r[6] for r in ok),'notes off >12 cents',sum(r[7] for r in ok)); print([r for r in R if len(r)<=3 or r[3]>0 or r[5]>1.2 or r[7]>0][:12])
