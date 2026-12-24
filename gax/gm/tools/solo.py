"""every instrument alone, the engine's rules against the finished font: solo.py run <k>/<n> [game] | show [rows]"""
import os,sys; GM=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GAX=os.path.dirname(GM); ROOT=os.path.dirname(GAX)
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,glob,json,collections,tempfile,time,traceback,numpy as np; sys.path[:0]=[GM,GAX,os.path.dirname(os.path.abspath(__file__))]
import compare as C; S=C.S; FPS=59.7275; SR=C.SR; LEN=int(8*FPS); OUT=S+'/'+os.environ.get('OUT','out4')
def shift(v,T0):
    w=dict(v); 
    for k in('t0','end','off','aud'): w[k]=None if v[k] is None else v[k]-T0
    w['bend']=[(t-T0,x) for t,x in v['bend']]; w['vols']=[(t-T0,x) for t,x in v['vols']]; return w
def one(K,R,F,H,EV,s,q,si,i,V,f):
    BD=K.BD; k=(s['iset'],i); a0=V[0]['t0']; rows=[r for r in q['rows'] if r[2]<=a0]; T0=rows[-1][2] if rows else 0; T1=T0+LEN; W=[shift(v,T0) for v in V if v['t0']<T1]; ins=s['inst'][i]
    q2=dict(q,rows=[(p,r,t-T0,n) for p,r,t,n in q['rows'] if T0<=t<T1+60],chans=[W],loop=0,end=LEN+60); ev={si:[(t-T0,hk,vol,kk) for t,hk,vol,kk in EV.get(si,[]) if T0<=t<T1 and kk==k]}
    y=np.zeros(int((LEN+90)/FPS*SR),np.float32)
    for v in W:
        n=max(1,min(v['aud'],LEN+60)-v['t0']); n=min(n,int(5*FPS)); b=None
        if v['bend']: b=[0.0]*n; 
        for t,x in v['bend']:
            for j in range(max(0,t-v['t0']),n): b[j]=x-v['note']
        z=R.play(ins,v['note'],n,None if v['off'] is None else v['off']-v['t0'],SR,bend=b); vol=np.full(n,v['vol']/255,np.float32)
        for t,x in v['vols']: vol[max(0,t-v['t0']):]=x/255
        z=z*np.repeat(vol,int(np.ceil(len(z)/n)))[:len(z)] if len(z) else z; o=int(v['t0']/FPS*SR); m=min(len(z),len(y)-o)
        if m>0: y[o:o+m]+=z[:m]
    m=tempfile.mktemp('.mid',dir=S+'/tmp'); w=m[:-4]+'.wav'; e2=EV.get(si); s2=dict(s,echo=None); F.gain=None
    try:
        st=BD.song_midi(F,H,ev,si,s2,q2,m,'x')
        if st is None: return dict(none=1)
        C.render(f,m,w); x=C.load(w)[:len(y)]
    finally:
        for p in(m,w):
            if os.path.exists(p): os.remove(p)
    if np.abs(y).max()<1e-4: return dict(quiet=1)
    rs,rm=C.feats(y); ts,tm=C.feats(x); r=C.compare(rs,rm,ts,tm)
    if 'sim' in r: a,b=np.sqrt((y**2).mean()),np.sqrt((x**2).mean()); r['db']=round(float(20*np.log10(b/a/F.gain)),1)
    return r
def run(part,only=None):
    import make as K,render as R; a,b=map(int,part.split('/')); out=[]; t0=time.time(); tot=[os.path.basename(p)[:-4] for p in sorted(glob.glob(S+'/use/*.pkl'),key=lambda p:-os.path.getsize(p))][a::b]
    for g in tot:
        if only and only.lower() not in g.lower(): continue
        try: st,F,P,H,EV,G,r,N,U=K.make(g,OUT,True); json.dump(st,open(OUT+'/'+g+'/stat.json','w'),default=lambda o:o.item())
        except Exception: print('FAILED',g); traceback.print_exc(); continue
        f=OUT+'/%s/%s GM.sf2'%(g,g); best={}
        for si,(s,q) in enumerate(zip(r['songs'],N)):
            if not q: continue
            c=collections.defaultdict(list)
            for L in q['chans']:
                for v in L:
                    if v['vol'] or v['vols']: c[v['ins']].append(v)
            for i,V in c.items():
                k=(s['iset'],i)
                if k in U and len(V)>len(best.get(k,(0,0,0,[]))[3]): best[k]=(si,s,q,sorted(V,key=lambda v:v['t0']))
        for (iset,i),(si,s,q,V) in best.items():
            u=U[(iset,i)]; w=K.W[g].get((iset,i)); d=dict(g=g,set=iset,ins=i,song=si,n=u['n'],ent=w and int(K.E[w[0]]['id']),macro=bool(w and w[1]),cls=K.classes and None)
            if w and K.E[w[0]].get('long'): continue
            rt=F.route.get((iset,i)); d['slot']=rt and rt['slot']; d['name']=F.presets[rt['slot']].name if rt else 'drum'
            try: d.update(one(K,R,F,H,EV,s,q,si,i,V,f))
            except Exception as e: d['err']=repr(e)[:200]
            out.append(d)
        json.dump(out,open(OUT+'/solo_%s.json'%(str(a) if not only else ''.join(c for c in only if c.isalnum())),'w'),default=lambda o:o.item()); print(g,len(out),round(time.time()-t0),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='run': run(sys.argv[2],sys.argv[3] if len(sys.argv)>3 else None)
    else:
        A=[x for p in glob.glob(OUT+'/solo_*.json') for x in json.load(open(p))]; ok=[x for x in A if 'sim' in x]; s=np.array([x['sim'] for x in ok]); print(len(A),'instruments',len(ok),'compared, likeness median %.3f, 10%% %.3f, under .8 %d, under .6 %d'%(np.median(s),np.percentile(s,10),(s<.8).sum(),(s<.6).sum()),'none',sum('none' in x for x in A),'quiet',sum('quiet' in x for x in A),'err',collections.Counter(x['err'] for x in A if 'err' in x).most_common(4))
        by=collections.defaultdict(list)
        for x in ok: by[x['g']].append(x['db'])
        for x in ok: x['rel']=x['db']-np.median(by[x['g']])
        l=np.array([x['rel'] for x in ok]); print('level against the game median: within 2 dB %.0f %%, 4 dB %.0f %%, 8 dB %.0f %%'%tuple(100*(abs(l)<q).mean() for q in(2,4,8)),'shift better',sum(max(x['sh'],key=x['sh'].get)!='0' and x['sh'][max(x['sh'],key=x['sh'].get)]>x['sim']+.03 for x in ok))
        n=int(sys.argv[2]) if len(sys.argv)>2 else 40; key=(lambda x:x['sim']) if len(sys.argv)<4 else (lambda x:-abs(x['rel']))
        for x in sorted(ok,key=key)[:n]: b=max(x['sh'],key=x['sh'].get); print('%.2f best %s %.2f lev %+.0f mel %.2f fr %d off %d | %s set%s i%d %s%s %s %s n%d | %s'%(x['sim'],b,x['sh'][b],x['rel'],x['mel'],x['fr'],x['off'],x['g'][:20],str(x['set'])[-5:],x['ins'],'M' if x['macro'] else '#',x['ent'],x['name'],x['slot'],x['n'],x['band']))
