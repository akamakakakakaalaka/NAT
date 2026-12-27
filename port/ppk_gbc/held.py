import pickle,numpy as np,sys
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor
import arr,ref,voices,flat
DS=None
def ns(E,base): return [(e.t,e.n+base,e.vol,e.gate,e.dec,e.duty,e.vib,e.len) for e in E]
def truth(x,c):
    b=24 if c=='wave' else 36; o=[]
    for n in voices.extend(x['g'][c],int(x['r'].end/x['sc'])+1,x['g'][c]['loop']):
        v=n.vol+n.dvol-n.att; v=v&3 if c=='wave' else min(15,v)
        if v<=0: continue
        T=n.t*x['sc']+x['d']
        if 0<=T<x['r'].end: o.append((T,round(n.pitch)+b+x['k0'],v,n.gate,n.dec,n.wave if c=='wave' else n.duty,n.vib,n.len))
    return o
def cmpn(P,Q,tol=6):
    ix=defaultdict(list)
    for i,p in enumerate(P): ix[p[1]%12].append(i)
    used=set(); m=[]
    for q in Q:
        c=[i for i in ix.get(q[1]%12,()) if abs(P[i][0]-q[0])<=tol and i not in used]
        if c: i=min(c,key=lambda i:abs(P[i][0]-q[0])); used.add(i); m.append((P[i],q))
    pr=len(m)/max(1,len(P)); rc=len(m)/max(1,len(Q)); f=2*pr*rc/max(1e-9,pr+rc)
    r=dict(f1=f,prec=pr,rec=rc)
    if len(m)>5:
        r['octave']=np.mean([a[1]==b[1] for a,b in m]); r['vol']=np.mean([abs(a[2]-b[2]) for a,b in m]); r['vold']=np.mean([a[2]-b[2] for a,b in m]); r['duty']=np.mean([a[5]==b[5] for a,b in m]); r['vib']=np.mean([(a[6] is None)==(b[6] is None) for a,b in m])
        kd=lambda z:('0' if not z[3] else 'f' if z[3]>=.8*z[7] else '1' if z[3]<=2 else 'p'); r['gate']=np.mean([kd(a)==kd(b) for a,b in m]); r['dec']=np.mean([abs(a[4]-b[4])<=1 for a,b in m]); r['len']=np.mean([abs(a[7]-b[7])<=1 for a,b in m])
    return r
CL={0x50:'k',0x51:'k',0x52:'s',0x53:'s',0x59:'s',0x5C:'s',0x56:'s',0x57:'t',0x5A:'t',0x5D:'t',0x5E:'s',0x54:'h',0x55:'h',0x58:'h',0x5B:'c',0x5F:'c'}
def dr(P,Q):
    A={t:CL.get(n) for t,n in P}; h=0
    for t,n in Q:
        if any(A.get(t+e)==CL.get(n) for e in(0,1,-1)): h+=1
    pr=h/max(1,len(P)); rc=h/max(1,len(Q)); return dict(f1=2*pr*rc/max(1e-9,pr+rc),prec=pr,rec=rc)
def one(i):
    global DS
    DS=DS or pickle.load(open('ds.pkl','rb')); x=DS[i]; o=arr.arrange('12',x['j'],hold=x['key']); r={}
    for c in('sq2','sq1','wave'):
        T=truth(x,c)
        if T: r[c]=cmpn(ns(o.tr[c],24 if c=='wave' else 36),T)
    T=[n for c in('sq1','sq2') for n in truth(x,c)]; r['squares']=cmpn(ns(o.tr['sq1'],36)+ns(o.tr['sq2'],36),T)
    g=x['g']['noise']
    N=[(n.t*x['sc']+x['d'],round(n.n)) for n in voices.extend(g,int(x['r'].end/x['sc'])+1,g['loop']) if n.vol+n.dvol+n.att<15 and n.n>=0x50] if g['notes'] and len(g['notes'])<20000 else []
    N=[q for q in N if 0<=q[0]<x['r'].end]
    if len(N)>7: r['drums']=dr([(e.t,e.n) for e in o.tr['noise']],N)
    return x['j'],x['key'],r
def psg(a):
    k,p,q=a; o=arr.arrange(k,p); u=arr.arrange(k,q); r={}
    for c in('sq2','sq1','wave'):
        r[c]=cmpn(ns(o.tr[c],24 if c=='wave' else 36),ns(u.tr[c],24 if c=='wave' else 36))
    r['squares']=cmpn(ns(o.tr['sq1'],36)+ns(o.tr['sq2'],36),ns(u.tr['sq1'],36)+ns(u.tr['sq2'],36)); r['drums']=dr([(e.t,e.n) for e in o.tr['noise']],[(e.t,e.n) for e in u.tr['noise']]); return k,(p,q),r
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,range(42))); Q=list(ex.map(psg,[('3',33,34),('6',9,10),('6',12,13)]))
    for c in('sq2','sq1','squares','wave','drums'):
        X=[q[2][c] for q in R if c in q[2]]; ks=[k for k in('f1','prec','rec','octave','vol','vold','gate','dec','len','duty','vib') if any(k in x for x in X)]
        print(c.ljust(8),len(X),'songs',{k:round(float(np.mean([x[k] for x in X if k in x])),2) for k in ks},'median f1 %.2f'%np.median([x['f1'] for x in X]))
    for q in Q: print(q[0],q[1],{c:{k:round(float(v),2) for k,v in x.items() if k in('f1','rec','octave','vold')} for c,x in q[2].items()})
    print('weakest:',[(q[0],q[1],{c:round(v['f1'],2) for c,v in q[2].items()}) for q in sorted(R,key=lambda q:q[2]['squares']['f1'])[:8]])
    pickle.dump((R,Q),open('held.pkl','wb'))
