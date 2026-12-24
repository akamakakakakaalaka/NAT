import os,sys; GM=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GAX=os.path.dirname(GM); ROOT=os.path.dirname(GAX)
import sys,os,glob,pickle,collections,json,hashlib; sys.path[:0]=[GM,GAX]; import gax2xm as X, numpy as np
from concurrent.futures import ProcessPoolExecutor
S=os.environ.get('GM_WORK','.')
NO={'Road Rash - Jailbreak','Harry Potter - Quidditch World Cup','Top Spin 2',"Baldur's Gate - Dark Alliance",'Ghost Rider',"Tony Hawk's Underground 2"}
def shape(ins,T=600):
    """how an instrument's macro behaves: ticks until it repeats, loop length, number of distinct steps, moves"""
    q=X.simulate(ins,0,T); ns=len(ins['slots'])
    st=[(a[0],a[1],a[2],a[3]) for a in q]
    # settle: first tick after which nothing changes
    s0=len(q)-1
    while s0>0 and q[s0-1][:3]==q[-1][:3] and not q[s0][3]: s0-=1
    loop=0
    if s0>T-60:
        for L in range(1,240):
            if st[-240:-L]==st[-240+L:]: loop=L; break
    if loop:
        a=0
        while st[a]!=st[a+loop] or st[a:T-loop]!=st[a+loop:T]: a+=1
        s0=a
    head=q[:s0+max(loop,1)]
    segs=sum(1 for i in range(1,len(head)) if head[i][:3]!=head[i-1][:3] or head[i][3])+1
    smp={a[0] for a in head if ins['slots'][a[0]]['data'] is not None and a[2]}
    pit=[a[1] for a in head]; fx=sum(1 for i in range(1,len(head)) if head[i][1]!=head[i-1][1])
    return dict(settle=s0,loop=loop,segs=segs,smps=len(smp),pmoves=fx,prange=(max(pit)-min(pit))/32,fixed=q[0][4]==1 and all(a[4]==1 for a in head),anyfixed=any(a[4]==1 for a in head),win=any(sl['b2'] and sl['i10'] and sl['u16'] for k,sl in enumerate(ins['slots']) if k in smp),vol=len({a[2] for a in head})>1,none=not smp)
def f(p):
    r=pickle.load(open(p,'rb')); N=pickle.load(open(S+'/notes/'+os.path.basename(p),'rb')); U={}
    if r['game'] in NO: return r['game'],None
    for s,q in zip(r['songs'],N):
        if not q: continue
        for L in q['chans']:
            for v in L:
                ins=s['inst'].get(v['ins'])
                if ins is None: continue
                k=(s['iset'],v['ins']); u=U.get(k)
                if u is None: u=U[k]=dict(sh=shape(ins),n=0,ids=[sl['id'] for sl in ins['slots']],env=len(ins['env']['pts']) if ins['env'] else 0,vib=ins['vib'],keys=collections.Counter(),songs=set())
                u['n']+=1; u['keys'][round(v['note'])]+=1; u['songs'].add(s['p'] if 'p' in s else s.get('file'))
    return r['game'],U
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex: R=dict(ex.map(f,sorted(glob.glob(S+'/sets/*.pkl')),chunksize=3))
    pickle.dump(R,open(S+'/logs/inv.pkl','wb')); c=collections.Counter(); H=collections.Counter(); pr=collections.Counter(); set_=[]; lp=collections.Counter(); per=[]
    for g,U in R.items():
        if U is None: continue
        k=collections.Counter()
        for u in U.values():
            h=u['sh']; a='none' if h['none'] else 'plain' if h['segs']==1 and not h['win'] else ('fixed' if h['fixed'] else 'melodic')+('-loop' if h['loop'] else '')+('-win' if h['win'] else '')
            c[a]+=1; k[a]+=1
            if a.startswith('melodic'): set_.append((h['settle']+h['loop'],h['segs'],h['smps'],h['prange'],len(u['keys']),h['loop'],h['pmoves'],h['anyfixed'])); lp[h['loop']]+=1
        per.append((g,dict(k)))
    print(sum(c.values()),c); a=np.array(set_,float); print('melodic macros',len(a)); print('pcts settle+loop ticks',np.percentile(a[:,0],[10,25,50,75,90,99])); print('segs',np.percentile(a[:,1],[10,25,50,75,90,99])); print('smps',collections.Counter(a[:,2])); print('range semis',np.percentile(a[:,3],[10,50,90])); print('distinct keys used',np.percentile(a[:,4],[10,50,75,90])); print('loops',lp.most_common(25)); print('any fixed',a[:,7].mean()); print('pmoves',np.percentile(a[:,6],[10,50,90]))
    for x in per[::9]: print(x)
