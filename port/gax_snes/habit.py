"""arrangement habits of each SNES set: echo, balance by role, pan, doubling, backing -> habits.json"""
import sys,glob,pickle,json,collections,numpy as np
from multiprocessing import Pool
FS=32000
def one(p):
    r=pickle.load(open(p,'rb')); S=pickle.load(open('snd.pkl','rb')) if 'SND' not in globals() else SND; H=[]
    for g in r['songs']:
        N=[n for n in g['notes'] if n[2] in S and n[4]>150]
        if len(N)<40: continue
        t=np.array([n[0] for n in N])/FS; v=np.array([n[1] for n in N]); pit=np.array([12*np.log2(max(1,n[3]*S[n[2]]['hz']/4096)/440)+69 if S[n[2]]['pitched'] else -1 for n in N]); lv=np.array([max(abs(n[6]),abs(n[7]))*n[12]/127 for n in N],float); L=np.array([abs(n[6]) for n in N],float); R=np.array([abs(n[7]) for n in N],float); d=np.array([n[4] for n in N])/FS; ec=np.array([n[11]&1 for n in N])
        dur=max(1,t.max()-t.min()); dr=pit<0; role=np.full(len(N),'x',object); role[dr]='d'
        # a voice stretch's role: bass = lowest median pitch, lead = loudest/highest moving, rest = back
        for a in range(8):
            q=(v==a)&~dr
            if q.sum()<4: continue
            m=np.median(pit[q]); role[q]='b' if m<50 else 'm'
        out=dict(bpm=0,dps=float(dr.sum()/dur),nps=float((~dr).sum()/dur),voices=int(len(set(v))),echo=g['echo'],mvol=g['mvol'],eon={k:float(ec[role==k].mean()) for k in 'dbm' if (role==k).any()},pan={k:float(np.mean(np.abs(L-R)[role==k]/(np.maximum(L,R)[role==k]+1e-9))) for k in 'dbm' if (role==k).any()},lev={k:float(np.median(lv[role==k])) for k in 'dbm' if (role==k).any()},vib=float(np.mean([n[13]>8 for n in N if n[4]>.4*FS] or [0])))
        # doubling: another voice with the same pitch, at once (unison) or 0.03-0.35 s later (echo voice), octave
        o=np.argsort(t); T=t[o]; un=ev=oc=0; M=np.nonzero(~dr)[0]; pick=M[::max(1,len(M)//300)]
        dl=[]
        for i in pick:
            a,b=np.searchsorted(T,[t[i]-.005,t[i]+.36]); w=o[a:b]; w=w[(v[w]!=v[i])&~dr[w]]; same=np.abs(pit[w]-pit[i])<.5
            z=np.abs(t[w]-t[i])<.02
            un+=bool((same&z).any()); oc+=bool((z&(np.abs(np.abs(pit[w]-pit[i])-12)<.5)).any()); q=w[same&~z&(t[w]>t[i])&(np.abs(d[w]-d[i])<.25*d[i]+.03)]
            if len(q): ev+=1; dl.append(float(t[q[0]]-t[i]))
        k=max(1,len(pick)); out.update(unison=un/k,echovoice=ev/k,octave=oc/k,delay=float(np.median(dl)) if dl else 0)
        # poly
        e=np.zeros(int((t.max()+3)*50)+2)
        for i in M: e[int(t[i]*50):int((t[i]+d[i])*50)+1]+=1
        out['poly']=float(np.mean(e[:int(t.max()*50)])); H.append(out)
    return r['id'],H
if __name__=='__main__':
    SND={h:dict(hz=s['hz'],pitched=s['pitched']) for h,s in pickle.load(open('snd.pkl','rb')).items()}
    with Pool(3) as p: R=dict(p.imap_unordered(one,sorted(glob.glob('sets/*.pkl')),chunksize=4))
    json.dump({str(k):v for k,v in R.items()},open('habits.json','w')); A=[h for v in R.values() for h in v]; f=lambda k:np.round(np.percentile([h[k] for h in A],[10,50,90]),2)
    for k in('dps','nps','voices','unison','echovoice','octave','delay','poly','vib'): print(k,f(k))
    for k in 'dbm': print(k,'eon',np.round(np.mean([h['eon'][k]>.5 for h in A if k in h['eon']]),2),'pan',np.round(np.percentile([h['pan'][k] for h in A if k in h['pan']],[10,50,90]),2),'lev',np.round(np.percentile([h['lev'][k]/(max(h['lev'].values())+1e-9) for h in A if k in h['lev']],[10,50,90]),2))
    print('edl',collections.Counter(h['echo']['edl'] for h in A).most_common(10)); print('efb',np.percentile([abs(h['echo']['efb']) for h in A],[10,50,90]),'evl/mvol',np.round(np.percentile([abs(h['echo']['evl'])/(abs(h['mvol'][0] if isinstance(h['mvol'],(list,tuple)) else h['mvol'])+1) for h in A],[10,50,90]),2)); print(len(A),'songs')
