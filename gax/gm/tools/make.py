"""one game -> soundfont + MIDIs + list: make.py <out dir> <part of game name> ... (all without a name)"""
import os,sys; GM=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GAX=os.path.dirname(GM); ROOT=os.path.dirname(GAX)
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,pickle,json,glob,time,collections,traceback,numpy as np; sys.path[:0]=[GM,GAX,os.path.dirname(os.path.abspath(__file__))]
import build as BD, patches as PA, kits as K, usage as Q0, lab as LB
from inv import NO
S=os.environ.get('GM_WORK','.'); NEAR=json.load(open(os.path.join(GM,'nearest.json')))
E=pickle.load(open(S+'/logs/ents.pkl','rb')); L=LB.load(); P3=S+'/logs/pred3.npy'; Q=np.load(P3 if os.path.exists(P3) else S+'/logs/pred2.npy'); WV=json.load(open(S+'/logs/waves.json')); PC=json.load(open(S+'/logs/pc.json')); FIX=json.load(open(S+'/logs/rot.json')) if os.path.exists(S+'/logs/rot.json') else {}
W=collections.defaultdict(dict)
for e in E:
    for x in e['uses']: W[x['game']][tuple(x['k'])]=(e['id'],e['key'][0]=='M')
UN=json.load(open(S+'/logs/unused.json')); UL=json.load(open(S+'/logs/unlabelled.json')); SM=pickle.load(open(S+'/logs/spmac.pkl','rb')); GID=json.load(open(S+'/logs/gid.json')); BYG={}
for e in sorted(E,key=lambda e:(e['key'][0]=='M',-e['n'])):
    if LB.key(e) in L and not e.get('long'): BYG.setdefault(e['gid'],e)
CV=np.load(S+'/logs/cv.npy'); DLOOP=128+100; FINE=json.load(open(S+'/logs/fine.json'))
def conv(x,u,e,sines):
    """label -> (class, bank or None, kind): kind 'note' an instrument, 'var' a GS variation, 'phrase' a recorded phrase or chord, 'fx' a noise or voice, 'drum'"""
    if isinstance(x,(int,np.integer)): return (int(x),0,'drum' if x>=128 else 'note')
    if x in PA.WAVES or x in('sin',):
        if x in('sine','sin'): sines.add(e['id'])
        return (PA.by_role('sine' if x=='sin' else x,u,Q[e['id']]),0,'note')
    if x[:2]=='ph': return (int(x[2:]),None,'phrase')
    if '.' in x: a,b=x.split('.'); return (int(a),int(b),'var')
    if x=='vox': return (126,None,'fx')
    if x=='sfx': return (119+int(np.argmax(CV[e['id']][119:128])),None,'fx')
    if x=='dloop': return (DLOOP,0,'drum')
    if x=='mloop': return (55,None,'phrase')
    if x=='ask': return (int(np.argmax(CV[e['id']][:216])),0,'note')
    return (None,0,'out')
def classes(g,U):
    """class of every instrument of the game, alternatives by sound, sines, corrected pitches"""
    cl={}; alt={}; sines=set(); rot={}; kind={}; at={}
    for k,u in U.items():
        w=W[g].get(k)
        if w is None or u.get('main') is None: continue
        e=E[w[0]]
        if e.get('long'): cl[k]=None; continue
        q=L.get(LB.key(e))
        if (WV.get(str(e['id'])) or [None])[0]=='sine' and q and q['c'][0]=='sine': sines.add(e['id'])
        r=[conv(x,u,e,sines) for x in (q['c'] if q else ['ask'])]; r=[x for x in r if x[0] is not None]
        if not r: cl[k]=None; continue
        cl[k]=r[0][0]; kind[k]=r[0][1:]+((q['c'] if q else ['ask'])[0],); alt[e['id']]=[x[0] for x in r[1:] if x[2]=='note' and x[0]//8==r[0][0]//8]
        if q and q.get('midi'): rot[k]=('at',LB.pitch_at(q,e,u))
        elif q and (q.get('rot') or LB.key(e) in FINE): rot[k]=('by',float(q.get('rot') or 0)+FINE.get(LB.key(e),0))
        if q and q.get('at'): at[k]={int(n):conv((c[0] if isinstance(c,list) else c),u,e,sines)[0] for n,c in q['at'].items()}
    return cl,alt,sines,rot,kind,at
def spares(g,r,U,cl,alt,sines,rot,kind):
    """records of the recordings and macros that no song plays; adds their classes, kinds and pitches -> (usage records, entity numbers)"""
    X={}; W2={}; n=1000000; lost=0
    def add(k,u,q,e,mac,ent):
        """q: label, e: the labelled sound it was given to (None: this one)"""
        nonlocal n
        e0=e or dict(id=0); x=conv(q['c'][0],u,e0,sines)
        if x[0] is None: return
        cl[k]=x[0]; kind[k]=x[1:]+(q['c'][0],); X[k]=u; W2[k]=(ent,mac)
        if e is not None and u.get('fs'):
            w=max((y['u'] for y in e['uses']),key=lambda u:u['n'])
            if q.get('midi') and w.get('fs'): rot[k]=('at',LB.pitch_at(q,e,u))
            elif q.get('rot') or LB.key(e) in FINE: rot[k]=('by',float(q.get('rot') or 0)+FINE.get(LB.key(e),0))
        if e is not None: alt.setdefault(e['id'],[y[0] for y in [conv(c,u,e,sines) for c in q['c'][1:]] if y[0] is not None and y[2]=='note' and y[0]//8==x[0]//8])
    T={}
    for (iset,sset,*_),t in r['tables'].items(): T.setdefault((iset,sset),t)
    for x in UN.get(g,{}).get('un',[]):
        t=T.get((x['iset'],x['sset'])); u=None; n+=1; k=(x['iset'],100000+x['id'])
        if t is None: lost+=1; continue
        for i,_ in x['ins']:
            ins=(t['inst'] or {}).get(i)
            if ins is None or (x['iset'],i) in U: continue
            v=Q0.spare(ins)
            if v is None or ins['slots'][v['main'][0]].get('id')!=x['id'] or SH(ins)[0]>1: continue
            u=v; k=(x['iset'],i); break
        if u is None:
            d=t['samples'].get(x['id']) or t['samples'].get(str(x['id']))
            if d is None or d[1] is None or len(d[1])<16: lost+=1; continue
            u=Q0.spare(Q0.plain(d[1],id=x['id']))
        if u is None: lost+=1; continue
        e=E[x['ent']] if x.get('ent') is not None else None; e=e if e is None or not e.get('long') else None
        q=L.get(LB.key(e)) if e is not None else (dict(c=[UL[x['h']]]) if x['h'] in UL else None)
        if q is None: lost+=1; continue
        add(k,u,q,e,False,e['id'] if e is not None else n)
    for (g2,tk,i,mk,h,_,_,u) in SM:
        if g2!=g or (tk[0],i) in U or (tk[0],i) in X: continue
        n+=1; e=BYM.get(mk) or BYG.get(GID.get(h)); q=L.get(LB.key(e)) if e else (dict(c=[UL[h]]) if h in UL else None)
        if q is None: lost+=1; continue
        add((tk[0],i),u,q,e,True,n)
    return X,W2,lost
BYM={e['key']:e for e in E if e['key'][0]=='M'}
from inv import shape
def SH(ins): s=shape(ins); return s['segs']+bool(s['win']),
def make(g,out,midis=True):
    t=time.time(); U=pickle.load(open(S+'/use/%s.pkl'%g,'rb')); r=pickle.load(open(S+'/sets/%s.pkl'%g,'rb')); N=pickle.load(open(S+'/notes/%s.pkl'%g,'rb')); cl,alt,sines,rot,kind,at=classes(g,U); T=PA.tune(U); X,W2,lost=spares(g,r,U,cl,alt,sines,rot,kind); U2={**U,**X}; W2={**W[g],**W2}
    CC={k:c for k,c in cl.items() if c is not None}; P0=PA.patches(U,W[g],{k:c for k,c in CC.items() if c>=128 and k in U},.12,kind); of={k:p for p in P0 for k,_ in p.members}; H,EV=K.collect(N,r['songs'],of,cl,at); TU=K.tuned(H); F=BD.Font(g); F.tuned=set()
    if TU:                                                                       # drums that play a tune in some songs get a melodic preset for those songs
        by={}
        for si,(s,q) in enumerate(zip(r['songs'],N)):
            for v in (v for L in (q['chans'] if q else ()) for v in L):
                k=(s['iset'],v['ins']); w=W[g].get(k)
                if w and (si,)+tuple(w) in TU: F.tuned.add((si,k)); by.setdefault(k,[]).append((si,v))
        for k,vs in by.items():
            u=dict(U[k]); keys=collections.Counter(round(v['note']) for _,v in vs); med=sorted(keys.elements())[len(vs)//2]; d=0 if u['main'][2] else med-u['med']; e=E[W[g][k][0]]; k1=k+(1,)
            u.update(n=len(vs),keys=keys,songs=collections.Counter(si for si,_ in vs),dur=[v['aud']-v['t0'] for _,v in vs],gate=[(v['off'] if v['off'] is not None else v['end'])-v['t0'] for _,v in vs],vol=[v['vol'] for _,v in vs],offs=sum(v['off'] is not None for _,v in vs),med=med,fs=u['fs']*2**(d/12),hz=u['hz']*2**(d/12) if u.get('hz') else None,midi=u['midi']+d if u.get('midi') is not None else None)
            U2[k1]=u; W2[k1]=(e['id'],W[g][k][1]); CC[k1]=cl[k1]=TU[(vs[0][0],)+tuple(W[g][k])]; kind[k1]=(0,'note',cl[k1])
    P=PA.patches(U2,W2,CC,.12,kind); PA.place(P,alt); of={k:p for p in P for k,_ in p.members}; F.isdrum={k for k,c in cl.items() if c is not None and c>=128}; sh=BD.shifts(U2,T,cl,rot,r['songs'],N,W2)
    BD.melodic(F,sorted(P,key=lambda p:-p.weight),sh,T,sines,BD.preset_name,1_600_000); H,EV=K.collect(N,r["songs"],of,cl,at,F.tuned); G=K.share(H,EV); H.update(K.spare(p) for p in P if p.cls>=128 and p.spare); BD.bake_hits(F,H); BD.kits(F,H,G)
    BD.fill_programs(F,P,NEAR,sines); BD.fill_drums(F,H,NEAR); d=out+'/'+g; os.makedirs(d,exist_ok=True); BD.finish(F,'%s/%s GM.sf2'%(d,g),dict(ICMT='Every sample and macro of the game (GAX sound engine), placed by General MIDI')); own=[p for p in P if p.cls<128]; hits=[k for a in F.kitmap for k in a.values()]; st=dict(game=g,melodic=len(own),bank0=sum(p.slot is not None and p.slot[0]==0 for p in own),macros=sum(p.macro for p in own),spare=sum(p.spare for p in P),nospare=lost,tuned=len({k for _,k in F.tuned}),hits=len(H),kits=len(F.kits),mb=round(os.path.getsize('%s/%s GM.sf2'%(d,g))/1e6,1)); M=collections.Counter(); songs=0; TT=BD.titles(r['songs']); far=0
    for i,(ss,_) in enumerate(G):
        for s_ in ss: far+=sum(not 27<=F.kitmap[i][e[1]]<=87 for e in EV[s_] if e[1] in F.kitmap[i])
    st['far']=far
    json.dump(dict(rows=[dict(slot=x['slot'],name=x['name'],kind=x['kind'],cls=x['patch'].cls,pk=x['patch'].kind,word=x['patch'].word,ent=int(x['patch'].ent),macro=x['patch'].macro,keys=x['keys'],n=x['n'],songs=x['songs'],ok=bool(sh[x['patch'].members[0][0]][2]),clear=round(float(x['patch'].u['pitch']['clear']),2),med=x['patch'].u['med']+sh[x['patch'].members[0][0]][0],loops=bool(getattr(x['patch'],'loops',False))) for x in F.rows],kits=[dict(num=k['num'],songs=[int(s) for s in k['songs']],rows=[(int(key),H[hk]['cls']-128,H[hk]['name'],how,int(sum(H[hk]['songs'][s] for s in k['songs'])),int(H[hk]['p'].ent)) for key,hk,how in sorted(k['rows'],key=lambda x:x[0])]) for k in F.kits]),open(d+'/meta.json','w'),default=lambda o:o.item())
    left=[]
    for k,u in sorted(U.items(),key=lambda x:x[0][1]):
        w=W[g].get(k)
        if w and E[w[0]].get('long'): left.append('sample %d (instrument %d): %.1f s, used in %s'%(u['ins']['slots'][u['main'][0]]['id'],k[1],E[w[0]]['sec'],', '.join(sorted({TT[s] for s in u['songs'] if TT[s]})) or 'no song'))
    BD.listing(F,H,'%s/%s sound list.txt'%(d,g),TT,left)
    if midis:
        os.makedirs(d+'/MIDI',exist_ok=True)
        for si,(s,q,n) in enumerate(zip(r['songs'],N,TT)):
            if not q or n is None: continue
            z=BD.song_midi(F,H,EV,si,s,q,'%s/MIDI/%s.mid'%(d,n),n)
            if z: songs+=1; M.update({a:b for a,b in z.items() if a not in('bpm','lanes')}); M['maxlanes']=max(M['maxlanes'],z['lanes'])
    st.update(songs=songs,**M); st['s']=round(time.time()-t,1); return st,F,P,H,EV,G,r,N,U
if __name__=='__main__':
    out=sys.argv[1]; G=[os.path.basename(p)[:-4] for p in sorted(glob.glob(S+'/use/*.pkl'),key=lambda p:-os.path.getsize(p))]; part=None; args=sys.argv[2:]
    if args and args[0][:1]=='%': a,b=map(int,args[0][1:].split('/')); args=args[1:]; part=G[a::b]          # %0/4: every fourth game, the big ones spread out
    G=[g for g in (part or G) if not args or any(a.lower() in g.lower() for a in args)]
    for g in G:
        try:
            st=make(g,out)[0]; print(st,flush=True); json.dump(st,open(out+'/'+g+'/stat.json','w'))
        except Exception: print('FAILED',g); traceback.print_exc(); sys.stdout.flush()
