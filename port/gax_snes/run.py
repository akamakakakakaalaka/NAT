"""all GAX sets -> <out>/<Game>/NN Title.spc + <out>/log/<Game>.json ; run.py <out> [filter]"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,pickle,glob,re,collections,time,traceback,numpy as np
import arr as A,parts as PT
from multiprocessing import Pool
OUT=sys.argv[1] if len(sys.argv)>1 else 'out/v1'; FLT=sys.argv[2] if len(sys.argv)>2 else ''
G=json.load(open('games.json')); ST=json.load(open('style.json')); IDX=json.load(open('snes_index.json')); OWN=json.load(open('own.json')); PICK={(r['g'],r['i']) for r in json.load(open(os.environ['PICK']))} if os.environ.get('PICK') else None; ONLY=os.environ.get('ONLY')          # ONLY=1: make just the outlier tracks again
def nice(t):
    t=(t or '').translate({0x91:"'",0x92:"'",0x93:'"',0x94:'"',0x96:'-',0x97:'-',0x85:'...'})
    t=re.sub(r'\.minigsf$','',t or '').replace('_',' ').strip(); t=re.sub(r'[\\/:*?"<>|]+','-',t); return re.sub(r'\s+',' ',t)[:70].strip(' .')
def outliers(g,S):
    """tracks that sound different from the rest of their game: distance from its middle track clearly above the others'"""
    P={p['si']:p for p in ST.get(g,[])}; f=np.array([p['far'] for p in P.values() if p['sec']>8]) if P else np.array([])
    if len(f)<4: return set()
    m=np.median(f); d=np.median(abs(f-m))*1.4826+.03; c=[(p['far'],k) for k,p in P.items() if p['far']>max(m+1.8*d,.45)]; c.sort(reverse=True)
    if not c: b=max(P.items(),key=lambda x:x[1]['far']); c=[(b[1]['far'],b[0])] if b[1]['far']>m+1.2*d else []
    W={k for _,k in c}; return {i for i,s in enumerate(S) if s['si'] in W}                     # places in the list, not the game's own numbers
def game(g):
    S=pickle.load(open('src/%s.pkl'%g,'rb')); x=G[g.replace(' (Prototype)','')]; B=A.bank(); pk=[int(i) for i in x['picks'] if int(i) in B.by and B.H.get(int(i))]; kr=PT.krefs(S); used=collections.Counter(); X={i:OWN['%s|%d'%(g,i)] for i in outliers(g,S)}; R=[r for r in json.load(open('%s/log/%s.json'%(OUT,g))) if r['i'] not in X] if ONLY else []; d='%s/%s'%(OUT,g); os.makedirs(d,exist_ok=True); w=len(str(len(S)))
    titles=[nice(s['title'] or s['name'] or s['file']) for s in S]; order=sorted(range(len(S)),key=lambda i:-len(S[i]['notes']))
    for i in order:
        if ONLY and i not in X or PICK is not None and (g,i) not in PICK: continue
        s=S[i]; t=titles[i]; pre='%0*d'%(max(2,w),i+1); fn=pre+' '+t if not re.match(r'^0*%d\b'%(i+1),t) else pre+t[len(re.match(r'^0*%d'%(i+1),t)[0]):]; f='%s/%s.spc'%(d,fn.strip()); sec=s['end']/PT.FR; once=sec<12.5
        tag=dict(song=t,game=g,artist='',comment='GAX track arranged for the SNES',dumper='',sec=int(round(sec+2)) if once else int(round(sec+(s['end']-(s['loop'] or 0))/PT.FR)),fade=0 if once else 8000)
        try: r=A.make(s,[X[i]]+pk if i in X else pk,collections.Counter({k:99 for k in pk}) if i in X else used,kr,f,tag)
        except Exception: r=dict(fail=traceback.format_exc()[-300:])
        if r is None: r=dict(empty=1)
        r.update(i=i,title=t,file=os.path.basename(f),sec=round(sec,1),out=X.get(i,0)); R.append(r)
    R.sort(key=lambda r:r['i']); json.dump(R,open('%s/log/%s.json'%(OUT,g),'w')); return g,len(R),sum('fail' in r for r in R),len(X)
if __name__=='__main__':
    os.makedirs(OUT+'/log',exist_ok=True); L=[p[4:-4] for p in sorted(glob.glob('src/*.pkl'),key=lambda p:-os.path.getsize(p)) if FLT in p]; t=time.time(); A.bank(); A.RS.pats(0); A.judge()
    with Pool(4) as p:
        for k,r in enumerate(p.imap_unordered(game,L)): print(k+1,r,round(time.time()-t),'s',flush=True)
    R=[(p[len(OUT)+5:-5],r) for p in glob.glob(OUT+'/log/*.json') for r in json.load(open(p))]; ok=[r for _,r in R if 'fail' not in r and 'empty' not in r]
    print(len(R),'tracks,',len(ok),'made, empty',[(g[:20],r['title']) for g,r in R if 'empty' in r],'failed',[(g[:20],r['i'],r['fail'][-120:]) for g,r in R if 'fail' in r][:6]); f=lambda k:np.round(np.percentile([r[k] for r in ok],[5,50,95]),2)
    for k in('fit','notes','lost','parts','song','samples','edl','peak','rms'): print(k,f(k),end=' | ')
    print('\ndouble',collections.Counter(r['double'] for r in ok),'pad',sum(r['pad'] for r in ok),'lost share %.4f'%(sum(r['lost'] for r in ok)/sum(r['notes'] for r in ok)),'outlier tracks',sum(bool(r['out']) for r in ok))
