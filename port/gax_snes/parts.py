"""a GAX song as parts ready for arranging: recordings written out, delayed and detuned copies found, roles, chords"""
import json,collections,numpy as np
FR=59.7275; PHR=None
def phr():
    global PHR
    if PHR is None: PHR=json.load(open('work/snes/phr.json'))
    return PHR
def rdp(p,tol):
    """few straight pieces for a curve [(t, value)]"""
    if len(p)<3: return p
    a,b=p[0],p[-1]; m=0;j=0
    for i in range(1,len(p)-1):
        e=abs(p[i][1]-(a[1]+(b[1]-a[1])*(p[i][0]-a[0])/max(1,b[0]-a[0])))
        if e>m: m,j=e,i
    return [a,b] if m<=tol else rdp(p[:j+1],tol)[:-1]+rdp(p[j:],tol)
def curve(p,t,tol,lo=None):
    """step curve (value holds until the next point) -> straight pieces from t"""
    q=[(max(a,t),v) for a,v in p]; o=[q[0]]
    for a,v in q[1:]:
        if a==o[-1][0]: o[-1]=(a,v); continue
        if a-o[-1][0]>3: o.append((a-1,o[-1][1]))
        o.append((a,v))
    return rdp(o,tol)
def load(s,kref):
    """-> notes [dict(t,z,k,c,e,a,bend,vol,ch)], drums [(t,k,a)]"""
    N=[];D=[];P=phr(); E=s['end']; real=sum(n['kind']!='fx' for n in s['notes'])+len(s['drums'])
    for n in s['notes']:
        a=n['loud']*n['vol'][0][1] if n['vol'] else 0; t,z=n['t'],min(n['z'],E+240)
        if n['vol'] and a<=0:
            i=[j for j,(x,v) in enumerate(n['vol']) if v>0]
            if not i: continue
            n=dict(n,vol=n['vol'][i[0]:]); t=n['vol'][0][0]; a=n['loud']*n['vol'][0][1]
        if a<=0 or z<=t or t>=E: continue
        if n['kind']=='fx' and n['word'] in('vox','sfx') and real>=16: continue           # voices and noises are not music
        v0=n['vol'][0][1]; vol=curve([(x,v/v0) for x,v in n['vol'] if x<z],t,.09); bend=curve([(x,v) for x,v in n['bend'] if x<z] or [(t,0.)],t,.13)
        p=P.get(str(n['ent'])) if n['kind']=='phrase' else None
        if p and p['ev']:
            sh=n['key']-kref.get((s['game'],n['ent']),n['key']); r=2**(sh/12)
            for o,l,m,am in p['ev']:
                x=t+int(round(o/r*FR)); y=min(z,x+max(3,int(round(l/r*FR))))
                if x<z and am>.2: N.append(dict(t=x,z=y,k=m+sh,c=n['cls'],e=n['ent'],a=a*am*.6,bend=[(x,0.)],vol=[(x,1.)],ch=n['ch'],ph=1))
            continue
        N.append(dict(t=t,z=z,k=n['key'],c=n['cls'],e=n['ent'],a=a,bend=bend,vol=vol,ch=n['ch']))
    for d in s['drums']:
        a=d['loud']*d['vol']; k=d['cls']
        if a<=0 or d['t']>=E: continue
        if k==25: k=38
        if k==100:
            p=P.get(str(d['ent']))
            if not p: continue
            r=2**((d['rp']-kref.get((s['game'],'d',d['ent']),d['rp']))/12)
            for o,l,m,am in p['ev']:
                x=o/r*FR
                if x<max(d['ticks'],2): D.append((d['t']+int(round(x)),m,a*am*.5))
            continue
        D.append((d['t'],k,a))
    N.sort(key=lambda n:(n['t'],-n['k'])); D.sort(); q={}
    for t,k,a in D: q[(t,k)]=max(a,q.get((t,k),0))
    return N,[(t,k,a) for (t,k),a in sorted(q.items()) if t<E]
def krefs(songs):
    c=collections.defaultdict(list)
    for s in songs:
        for n in s['notes']:
            if n['kind']=='phrase': c[(s['game'],n['ent'])].append(n['key'])
        for d in s['drums']:
            if d['cls']==100: c[(s['game'],'d',d['ent'])].append(d['rp'])
    return {k:float(np.median(v)) for k,v in c.items()}
def copies(N):
    """channels that only repeat another one, later and softer (tracker echo) or at once (doubling) -> notes without them, share echoed, delay"""
    C=collections.defaultdict(list)
    for i,n in enumerate(N): C[n['ch']].append(i)
    drop=set(); echoed=collections.Counter(); dl=[]; K=list(C)
    for b in K:
        if len(C[b])<6: continue
        for a in K:
            if a==b or a in {k for k in K if all(i in drop for i in C[k])}: continue
            at=collections.defaultdict(list)
            for i in C[a]: at[N[i]['k']].append(N[i]['t'])
            cnt=collections.Counter()
            for j in C[b]:
                for t in at.get(N[j]['k'],()):
                    if 0<=N[j]['t']-t<=40: cnt[N[j]['t']-t]+=1
            if not cnt: continue
            d,_=cnt.most_common(1)[0]; near=sum(v for k,v in cnt.items() if abs(k-d)<=1 or (d>4 and abs(k-d)<=2)); la=np.median([N[i]['a'] for i in C[a]]); lb=np.median([N[i]['a'] for i in C[b]])
            if near<.8*len(C[b]): continue
            if d>=2 and lb<=la*1.02 or d<2 and (lb<la*.98 or (lb<=la*1.02 and str(b)>str(a))):
                drop|=set(C[b]); dl.append(d)
                for i in C[a]: echoed[(N[i]['c'],N[i]['e'])]+=1
                break
    return [n for i,n in enumerate(N) if i not in drop],echoed,dl
MAJ=[0,4,7]; MIN=[0,3,7]
def chords(N,E,beat,st=0):
    """one chord for every two beats -> [(t0,t1,root,'maj'/'min',sure)]"""
    seg=beat*2; n=int(np.ceil(E/seg)); W=np.zeros((n,12)); B=np.zeros((n,12))
    for x in N:
        if x['c']>=112: continue
        w=x['a']**.5
        for i in range(int(x['t']//seg),min(n,int((x['z']-1)//seg)+1)):
            o=min(x['z'],(i+1)*seg)-max(x['t'],i*seg); o=min(o,beat); W[i,int(round(x['k']))%12]+=w*o; B[i,int(round(x['k']))%12]+=w*o*(x['k']<52)
    T=[];L=[]
    for r in range(12):
        for q in(MAJ,MIN): v=np.full(12,-.75); v[[(r+k)%12 for k in q]]=1; v[r]=1.15; T.append(v); L.append((r,'maj' if q is MAJ else 'min'))
    T=np.array(T); S=W/(W.sum(1,keepdims=True)+1e-9)@T.T
    b=B/(B.sum(1,keepdims=True)+1e-9)
    for j,(r,q) in enumerate(L): S[:,j]+=.35*b[:,r]
    S[W.sum(1)<1e-6]=0; n2=len(L); D=np.zeros((n,n2)); bk=np.zeros((n,n2),int); D[0]=S[0]          # stay on a chord unless the notes ask for another
    for i in range(1,n):
        m=D[i-1].max()-.22; j=int(D[i-1].argmax()); st_=D[i-1]>=m; D[i]=S[i]+np.where(st_,D[i-1],m); bk[i]=np.where(st_,np.arange(n2),j)
    p=[int(D[-1].argmax())]
    for i in range(n-1,0,-1): p.append(int(bk[i,p[-1]]))
    p=p[::-1]; o=[]
    for i,j in enumerate(p):
        tot=W[i].sum(); r,q=L[j]; inn=W[i,[(r+k)%12 for k in (MAJ if q=='maj' else MIN)]]; o.append((int(round(i*seg)),int(round(min(E,(i+1)*seg))),r,q,float(inn.sum()/tot) if tot>0 else 0,int((inn>.04*tot).sum()) if tot>0 else 0))
    return o
