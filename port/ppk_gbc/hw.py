"""play the built GBS, read the sound registers back and compare pitch, loudness, drums and the second pass with the plan"""
import sys,subprocess,tempfile,pickle,numpy as np,os
from concurrent.futures import ProcessPoolExecutor
import arr,build
import os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
G2W=ROOT+'/tools/gbs2wav'; CS=sys.argv[1] if len(sys.argv)>1 and os.path.exists(sys.argv[1]) else 'chipstate'
REC=np.dtype([('per','<u2',3),('vol','u1',4),('duty','u1',2),('noise','u1'),('trig','u1'),('dmc','u1',3),('pan','u1'),('init','u1',2),('wave','u1',16)])
A=None
def tick(o,loops=2):
    """driver call number of every subtick over the first pass and the second"""
    T=dict(o.tempo); L=o.end+((o.end-o.loop)*(loops-1) if o.loop is not None else 0); acc=0; v=0x80; out=np.zeros(L+1,int); f=0; vals={}
    cur=o.tempo[0][1]
    for t in range(L+1):
        q=t if t<=o.end or o.loop is None else o.loop+(t-o.end)
        if t==o.end and o.loop is not None: q=o.loop
        cur=T.get(q,cur)
        out[t]=f
        acc+=0
        # subtick length: calls until the accumulator carries
        n=0
        while True:
            acc+=cur; n+=1
            if acc>255: acc-=256; break
        f+=n
    return out
def capture(gbs,k,frames):
    with tempfile.TemporaryDirectory(dir='.') as d:
        subprocess.run([G2W,'--regs',gbs,d+'/q',str(k),str(int(frames*.6)+20)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        a=np.fromfile(d+'/q',np.dtype([('f','<u4'),('c','<u4'),('r','u1'),('v','u1')])); P=83968; cy=a['c'].astype(np.int64)
        cy+=np.r_[0,np.cumsum(np.diff(cy)<-2**31)]*2**32
        h=np.bincount((cy%P)*96//P,minlength=96)==0; best=(0,0); run=0          # one driver call = 83968 clock steps; cut the log where no call ever writes
        for i in range(192):
            run=run+1 if h[i%96] else 0
            if run>best[0]: best=(run,i%96)
        a['f']=(cy-best[1]*P//96-P//192)//P; a['f']-=a['f'].min(); a.tofile(d+'/r')
        subprocess.run([CS,'gb',d+'/r',str(frames),d+'/o'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return np.frombuffer(open(d+'/o','rb').read(),REC)
def one(a):
    global A
    k,i=a
    if A is None:
        A={}
        for o in pickle.load(open('arr.pkl','rb')): A.setdefault(o.k,[]).append(o)
    o=A[k][i]; T=tick(o); n=int(T[-1])+30; x=capture('out_%s.gbs'%k,i+1,n); r={}
    per=x['per'].astype(float); mid=[69+12*np.log2(np.array([131072,131072,65536])[c]/np.maximum(1,2048-per[:,c])/440) for c in range(3)]
    best=None
    for off in range(0,14):
        ok=tot=0
        for c,nm in enumerate(('sq1','sq2','wave')):
            for e in o.tr[nm][:40]:
                f=T[e.t]+off
                if 0<=f<n-2 and e.len>1: tot+=1; ok+=abs(mid[c][f+1]-(e.n+(24 if c==2 else 36)))<.5 and x['vol'][f+1,c]>0
        if tot and (best is None or ok>best[0]): best=(ok,off)
    if best is None: best=(0,8)
    off=best[1]; bad=[]
    for c,nm in enumerate(('sq1','sq2','wave')):
        ok=vok=tot=0; ok2=tot2=0
        second=[(e,o.end+e.t-o.loop) for e in o.tr[nm] if e.t>=o.loop] if o.loop is not None else []
        for e,t in second:
            f0=max(0,T[t]+off)
            if f0+2>=n: continue
            w=mid[c][f0:f0+3]; tot2+=1; ok2+=np.min(np.abs(w-(e.n+(24 if c==2 else 36)+(e.det or 0)*4/256)))<.35 and (c==2 or bool((x['init'][f0:f0+3,c]>>4==e.vol).any()))
        r.setdefault('p2',[]).append((ok2,tot2))
        for e in o.tr[nm]:
            f0=max(0,T[e.t]+off); f1=max(f0+1,T[min(len(T)-1,e.t+min(e.len,2))]+off)
            if f1>=n: continue
            tot+=1; w=mid[c][f0:f1+1]; tgt=e.n+(24 if c==2 else 36)+(e.det or 0)*4/256; p=np.min(np.abs(w-tgt)); v=int(x['vol'][f0:f1+1,c].max()); want={1:1,2:2,3:3}.get(e.vol,3) if c==2 else e.vol
            ok+=p<.35; 
            if c<2: vok+=bool((x['init'][f0:f1+1,c]>>4==want).any())
            else: vok+=v>0
            if p>=.35 and len(bad)<3: bad.append((nm,e.t,round(tgt,2),round(float(np.median(w)),2),v))
        r[nm]=(ok,vok,tot)
    # drums: a noise trigger at every planned hit
    D=o.tr['noise']; h=0
    for e in D:
        f0=T[e.t]+off; h+=bool((x['trig'][max(0,f0-1):f0+3]&8).any()) or bool(x['vol'][max(0,f0-1):f0+3,3].max(initial=0)>0)
    r['drums']=(h,len(D)); r['bad']=bad; r['off']=off
    if o.loop is not None:
        r['loop']=sum(a for a,b in r['p2'])/max(1,sum(b for a,b in r['p2'])) if sum(b for a,b in r['p2']) else 1.0
    r['sec']=n/99.9
    return k,o.p,r
if __name__=='__main__':
    A0=pickle.load(open('arr.pkl','rb')); J=[]; c={}
    for o in A0: J.append((o.k,c.get(o.k,0))); c[o.k]=c.get(o.k,0)+1
    S=sys.argv[2:] 
    if S: J=[j for j in J if '%s:%d'%(j[0],j[1]+1) in S]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,J,chunksize=2))
    pickle.dump(R,open('hw.pkl','wb'))
    for k in '34567D':
        X=[r for r in R if r[0]==k]
        if not X: continue
        s={c:tuple(sum(q[2][c][i] for q in X) for i in range(3)) for c in('sq1','sq2','wave')}; d=[sum(q[2]['drums'][i] for q in X) for i in(0,1)]
        print(k,len(X),{c:'pitch %.2f%% level %.2f%% of %d'%(100*v[0]/max(1,v[2]),100*v[1]/max(1,v[2]),v[2]) for c,v in s.items()},'drums %d/%d'%tuple(d),'second pass %.2f%% of %d'%(100*sum(a for q in X for a,b in q[2]['p2'])/max(1,sum(b for q in X for a,b in q[2]['p2'])),sum(b for q in X for a,b in q[2]['p2'])))
        for q in X:
            t=sum(q[2][c][2] for c in s); g=sum(q[2][c][0] for c in s)
            if t and g/t<.99 or q[2]['drums'][0]<.98*q[2]['drums'][1] or q[2].get('loop',1)<.97: print('   song',q[1],{c:q[2][c] for c in s},'loop',round(q[2].get('loop',1),3),'off',q[2]['off'],q[2]['bad'][:3])
