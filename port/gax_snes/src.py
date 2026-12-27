"""every GAX song as parts: melodic notes (GM class, true key, volume and bend curves, loudness as heard) and drum hits -> src/<game>.pkl"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,pickle,glob,json,collections,traceback,importlib.util,math,hashlib
S0='work'; GMW=S0+'/gm'; HERE=S0+'/snes'
sys.path[:0]=['/home/user/NAT/gax/gm','/home/user/NAT/gax',GMW+'/bin']
import numpy as np
P='/WayForward - Native Prototype GSFs'
def proto():
    """the four prototype sets: song data, notes, usage"""
    import gaxsong as G, tracks as T, usage as Q
    argv=sys.argv; sys.argv=['x']; sp=importlib.util.spec_from_file_location('cachejob',GMW+'/bin/cache.py'); C=importlib.util.module_from_spec(sp); sp.loader.exec_module(C); sys.argv=argv
    for d in sorted(glob.glob(HERE+'/proto'+P+'/*/')):
        g=d.rstrip('/').split('/')[-1]+' (Prototype)'; C.O=HERE+'/pg/sets'; C.PK.game=lambda x,g=g:g; C.PK.P=None; print(C.job(d.rstrip('/')))
        r=pickle.load(open(HERE+'/pg/sets/%s.pkl'%g,'rb')); N=[]
        for s in r['songs']:
            q=T.voices(s)
            for L in q['chans']:
                for v in L:
                    try: v['aud']=T.audible(s['inst'].get(v['ins']),v)
                    except Exception: v['aud']=v['end']
            N.append(q)
        U=Q.roles(r['songs'],N,Q.profile(r['songs'],N)); pickle.dump(N,open(HERE+'/pg/notes/%s.pkl'%g,'wb'),4); pickle.dump(U,open(HERE+'/pg/use/%s.pkl'%g,'wb'),4)
def ents(MK):
    """add the prototype uses to the known sounds; unknown ones get new numbers -> list of unknown"""
    from inv import shape
    gid=json.load(open(GMW+'/logs/gid.json')); E=MK.E; by={e['key']:e for e in E}; new=[]; hh=lambda d: hashlib.sha1(d.tobytes()).hexdigest()[:12]; ng=max(gid.values())+1
    for p in sorted(glob.glob(HERE+'/pg/use/*.pkl')):
        g=os.path.basename(p)[:-4]; U=pickle.load(open(p,'rb'))
        for k,u in U.items():
            ins=u['ins']; sh=shape(ins)
            if u.get('main') is None: continue
            h=hh(ins['slots'][u['main'][0]]['data'])
            if h not in gid: gid[h]=ng; ng+=1
            if sh['segs']==1 and not sh['win']: key=('S',gid[h])
            else:
                q=[(r['rel'],r['fixed'],r['smp'],tuple(map(tuple,r['fx']))) for r in ins['rows']]
                key=('M',tuple(gid.get(hh(s['data']),-1) if s['data'] is not None else None for s in ins['slots']),ins['speed'],tuple(q),tuple((s['pitch']//8,s['b2'],s['i10'],s['u14'],s['u16']) for s in ins['slots']))
            e=by.get(key)
            if e is None: e=by[key]=dict(key=key,gid=gid[h],uses=[],id=len(E),n=0,games=[],sec=len(ins['slots'][u['main'][0]]['data'])/max(1,u.get('fs') or 16000)); E.append(e); new.append(e)
            e['uses'].append(dict(game=g,k=k,u=u,h=h)); e['n']+=u['n']; MK.W[g][tuple(k)]=(e['id'],e['key'][0]=='M')
    for a in('Q','CV'):
        m=getattr(MK,a); setattr(MK,a,np.vstack([m,np.zeros((len(E)-len(m),m.shape[1]),m.dtype)]))
    MK.BYM.update({e['key']:e for e in new if e['key'][0]=='M'}); return new
def boot():
    import make as MK
    new=ents(MK); f=HERE+'/pg/labels.txt'
    if os.path.exists(f): MK.LB.put(MK.E,MK.L,open(f).read())
    return MK,new
# songs that hold several versions of each part of which the game plays one: channels that sound
LAYERS={('Iridion II','024 Title'):{0,4,5,12,16}}
def dump(MK,g,pg=False):
    import build as BD, kits as K, midi as MI
    if pg: MK.S=HERE+'/pg'
    out=[]
    def song(F,H,EV,si,s,q,path,title):
        keep=LAYERS.get((g,(title or '')[:9])); q=dict(q,chans=[L if keep is None or i in keep else [] for i,L in enumerate(q['chans'])])
        clock=MI.Clock(q['rows']); N=[]; D=[]; U=MK_U[0]; W=MK.W[g]
        def route(k): return F.route.get(k+(1,)) if (si,k) in F.tuned else F.route.get(k)
        rows={tuple(x['slot']):x for x in F.rows}; lo={}
        for ci,L in enumerate(q['chans']):
            for v in L:
                k=(s['iset'],v['ins']); r=route(k)
                if r is None or (not v['vol'] and not v['vols']): continue
                n0=v['note']
                if r.get('at') is not None and v['note']!=r['at']: v=dict(v,bend=[(t,x-v['note']+r['at']) for t,x in v['bend']],note=r['at'])
                if k not in lo:
                    try: lo[k]=float(K.loud_of(U[k],n0))
                    except Exception: lo[k]=.1
                x=rows.get(tuple(r['slot'][:2])); pt=x['patch'] if x else None
                for a,z,key,vc,bc in MI.notes_of(v,r,r['hold']):
                    N.append(dict(ch=ci,t=a,z=z,key=int(round(key+r['sh'])),cls=pt.cls if pt else r['slot'][1],kind=pt.kind if pt else None,word=str(pt.word) if pt else '',slot=tuple(r['slot'][:2]),ins=v['ins'],ent=W[k][0],macro=W[k][1],vol=vc,bend=bc,loud=lo[k],off=v['off'] is not None,end=v['end']))
        heard={(v['t0'],v['ins']) for L in q['chans'] for v in L} if keep else None
        for t,hk,vol,k in EV.get(si,[]):
            if heard is not None and (t,k[1]) not in heard: continue
            h=H[hk]
            try: l=float(K.loud_of(h['u'],h['note']))
            except Exception: l=.1
            D.append(dict(t=t,cls=h['cls']-128,vol=vol,loud=l,hit=hk[1:2]+(hk[0],),ins=k[1],ent=W[k][0],ticks=h['heard'],rp=h['rp']))
        out.append(dict(game=g,title=title,name=s['name'],file=os.path.basename(s['file']),si=si,rows=q['rows'],end=q['end'],loop=q['loop'],tempi=clock.tempi(),per=clock.per,notes=N,drums=D,nch=s['nch'],echo=s.get('echo'),ver=s['ver'],path=s['file'],volume=s.get('volume')))
        return dict(ok=1,lanes=0)
    MK_U=[pickle.load(open(MK.S+'/use/%s.pkl'%g,'rb'))]
    BD.song_midi=song; BD.finish=lambda F,p,i: open(p,'wb').write(b'x'); BD.listing=lambda *a,**k:None; BD.fill_programs=lambda *a:None; BD.fill_drums=lambda *a:None
    MK.make(g,HERE+'/tmpf',True); pickle.dump(out,open(HERE+'/src/%s.pkl'%g,'wb'),4); return g,len(out),sum(len(o['notes']) for o in out),sum(len(o['drums']) for o in out)
if __name__=='__main__':
    a=sys.argv[1]
    if a=='proto': proto()
    elif a=='new':
        MK,new=boot()
        for e in new: u=e['uses'][0]; print(e['id'],e['key'][0],u['game'],u['k'][1],'n',e['n'],'sec %.2f'%e['sec'],'keys',sorted(u['u']['keys'])[:1],sorted(u['u']['keys'])[-1:],'known' if MK.LB.key(e) in MK.L else '')
    else:
        i,n=map(int,a.split('/')); MK,new=boot(); G=[(os.path.basename(p)[:-4],False) for p in sorted(glob.glob(GMW+'/use/*.pkl'),key=lambda p:-os.path.getsize(p))]+[(os.path.basename(p)[:-4],True) for p in sorted(glob.glob(HERE+'/pg/use/*.pkl'))]
        S1=MK.S
        for g,pg in G[i::n]:
            if len(sys.argv)>2 and sys.argv[2] not in g: continue
            if os.path.exists(HERE+'/src/%s.pkl'%g) and len(sys.argv)<3: continue
            MK.S=S1
            try: print(dump(MK,g,pg),flush=True)
            except Exception: print('FAILED',g); traceback.print_exc()
