"""the notes read from the original GBC songs against what the sound chip is really told"""
import glob,numpy as np
from concurrent.futures import ProcessPoolExecutor
import flat,hw
class O: pass
def one(a):
    g,i=a; s=flat.gbc_song(g,i); tr={c:v for c,v in s.items() if c!='noise' and v['notes'] and v['end']}
    if not tr: return g,i,None
    W={}
    for c,v in tr.items():
        o=O(); o.tempo=[(0,0x80)]+[x for x in v['tempo']] if not v['tempo'] or v['tempo'][0][0]>0 else list(v['tempo']); o.end=v['end']; o.loop=None; W[c]=hw.tick(o)
    n=min(6000,max(int(w[-1]) for w in W.values())+30); x=hw.capture(glob.glob('gbs%d/*.gbs'%g)[0],i+1,n); per=x['per'].astype(float); mid=[69+12*np.log2(np.array([131072,131072,65536])[c]/np.maximum(1,2048-per[:,c])/440) for c in range(3)]
    ix={'sq1':0,'sq2':1,'wave':2}; best=(-1,0,0)
    for off in range(0,14):
        ok=tot=0
        for c,v in tr.items():
            k=ix[c]
            for e in v['notes']:
                if e.t>=v['end'] or e.vol+(e.dvol or 0)==0 or e.vol+(e.dvol or 0)-e.att<=0 and c!='wave': continue
                f=int(W[c][e.t])+off
                if f+3>=n: continue
                w=mid[k][f:f+3]; tot+=1; ok+=np.min(np.abs(w-(e.pitch+(24 if k==2 else 36)+(e.det or 0)*4/256)))<.35 and x['vol'][f:f+3,k].max()>0
        if ok>best[0]: best=(ok,tot,off)
    return g,i,best
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,[(1,i) for i in range(29)]+[(2,i) for i in range(40)]))
    Q=[r for r in R if r[2]]; print(len(Q),'songs, notes at the right pitch %.2f %% of %d'%(100*sum(r[2][0] for r in Q)/sum(r[2][1] for r in Q),sum(r[2][1] for r in Q)))
    print('below 97 %:',[(r[0],r[1]+1,r[2]) for r in Q if r[2][0]<.97*r[2][1]],'empty',[r[:2] for r in R if not r[2]])
