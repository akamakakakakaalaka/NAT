"""macros (moving instruments) that no song plays -> logs/spmac.pkl [(game, table key, ins, key, main hash, label of the base recording)]"""
import os,sys; GM=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GAX=os.path.dirname(GM); ROOT=os.path.dirname(GAX)
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,pickle,glob,json,hashlib,collections,numpy as np; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),GM,GAX]; import lab as LB,usage as Q
from inv import shape,NO
gid=json.load(open('logs/gid.json')); L=LB.load(); UL=json.load(open('logs/unlabelled.json')); HC={}
E=pickle.load(open('logs/ents.pkl','rb')); used={e['key']:e for e in E}
def hh(d):
    if id(d) not in HC: HC[id(d)]=(hashlib.sha1(d.tobytes()).hexdigest()[:12],d)
    return HC[id(d)][0]
def mkey(ins): return ('M',tuple(gid.get(hh(s['data']),-1) if s['data'] is not None else None for s in ins['slots']),ins['speed'],tuple((r['rel'],r['fixed'],r['smp'],tuple(map(tuple,r['fx']))) for r in ins['rows']),tuple((s['pitch']//8,s['b2'],s['i10'],s['u14'],s['u16']) for s in ins['slots']))
if __name__=='__main__':
    out=[]; seen={}; bad=0
    for p in sorted(glob.glob('use/*.pkl')):
        g=os.path.basename(p)[:-4]; r=pickle.load(open('sets/%s.pkl'%g,'rb')); mine={tuple(x) for e in E if e['key'][0]=='M' for x in [(e['key'],)] if any(y['game']==g for y in e['uses'])}
        for tk,t in r['tables'].items():
            for i,ins in (t['inst'] or {}).items():
                if not ins['rows'] or not any(s['data'] is not None and len(s['data'])>16 for s in ins['slots']): continue
                try: sh=shape(ins)
                except Exception as x: bad+=1; continue
                if sh['segs']==1 and not sh['win']: continue
                k=mkey(ins)
                if (k,) in mine or (g,k) in seen: continue
                seen[(g,k)]=1; u=Q.spare(ins)
                if u is None: bad+=1; continue
                h=hh(ins['slots'][u['main'][0]]['data']); base=L.get(h); out.append((g,tk,i,k,h,LB.name(base) if base else UL.get(h),LB.name(L[LB.key(used[k])]) if k in used else None,u))
    pickle.dump(out,open('logs/spmac.pkl','wb'),4); print(len(out),'unused macros',bad,'unreadable',len({x[3] for x in out}),'distinct')
    for j,x in enumerate(out): u=x[7]; print('V%d %s i%d base %s used elsewhere as %s | rows %d speed %d hz %s clear %.2f segs %s'%(j,x[0][:22],x[2],x[5],x[6],len(u['ins']['rows']),u['ins']['speed'],'%.0f'%u['hz'] if u['hz'] else '-',u['pitch']['clear'],[(q['rel']//32,q['smp'])+tuple(a for f in q['fx'] for a in f if a) for q in u['ins']['rows']][:7]))
