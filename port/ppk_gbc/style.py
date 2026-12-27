"""how the arrangements compare with the 69 GBC songs and the PSG-only songs, channel by channel"""
import pickle,numpy as np,flat,ref,voices,arr
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
RT=dict(g=99.9,a=62.45)
def rows(tr,end,loop,tempo,rate,isarr):
    """per channel: per-beat stats; notes given as (t,len,gate,midi,vol,dec,duty,vib)"""
    out={}; sec=0; T=sorted(tempo) or [(0,128)]; T=[x for x in T if x[0]<end]; 
    if T[0][0]>0: T=[(0,128)]+T
    for i,(t,v) in enumerate(T): sec+=((T[i+1][0] if i+1<len(T) else end)-t)*256/max(1,v)/rate
    occ={}
    for c,N in tr.items():
        N=[n for n in N if n[0]<end and (c=='noise' or n[4]>0)]
        if not N: out[c]=None; continue
        out[c]=dict(nps=len(N)/max(1,sec),use=min(1,sum(min(n[1],48) for n in N)/end))
        if c!='noise':
            m=np.array([n[3] for n in N]); w=np.array([n[4] for n in N]); 
            out[c].update(p10=np.percentile(m,10),p50=np.median(m),p90=np.percentile(m,90),vol=np.median(w),v10=np.percentile(w,10),v90=np.percentile(w,90),gate1=np.mean([n[2]==1 for n in N]),hold=np.mean([not n[2] for n in N]),cut=np.mean([1<(n[2] or 0)<.8*n[1] for n in N]),dec=np.mean([n[5]>0 for n in N]),vib=np.mean([bool(n[7]) and n[7][2]>0 for n in N]))
            if c!='wave':
                for d in range(4): out[c]['d%d'%d]=np.mean([n[6]==d for n in N])
        else: out[c]['quiet']=np.mean([n[4]>=8 for n in N])
    # clash: sounding semitone pairs between the two squares and against the bass, per beat third
    g={}
    for c in('sq1','sq2','wave'):
        for n in tr.get(c,()):
            if n[4]<=0: continue
            for t in range(n[0]-n[0]%6 if n[0]%6==0 else n[0]+6-n[0]%6,min(end,n[0]+max(1,min(n[1],(n[2] or n[1])+6))),6): g.setdefault(t,{})[c]=round(n[3])
    x=[abs(v['sq1']-v['sq2'])%12 for v in g.values() if 'sq1' in v and 'sq2' in v]; y=[abs(v[c]-v['wave'])%12 for v in g.values() for c in('sq1','sq2') if c in v and 'wave' in v]
    out['mix']=dict(semi_sq=np.mean([q in(1,11) for q in x]) if x else np.nan,unis_sq=np.mean([q==0 for q in x]) if x else np.nan,semi_bass=np.mean([q in(1,11) for q in y]) if y else np.nan,both=len(x)/max(1,len(g)),sec=sec)
    return out
def fl(S,psg):
    T=[(t,v) for t,v in S.items() if v['notes'] and t[:3]!='pcm']
    if not T: return None
    ls=[v for t,v in T if v['loop'] is not None]; end=max(v['end'] for t,v in T); tr={}
    for t,v in T:
        o=24 if t=='wave' else 36; tr[t]=[(n.t,n.len,n.gate,(n.pitch or 0)+o+n.det*4/256 if t!='noise' else 0,n.vol+n.dvol-n.att if t!='noise' else n.vol,n.dec,n.wave if t=='wave' else n.duty&3,n.vib) for n in v['notes']]
    return rows(tr,end,None,max((v['tempo'] for t,v in T),key=len),RT['a' if psg else 'g'],0)
def job(a):
    if a[0]=='g': return 'GBC',fl(flat.gbc_song(a[1],a[2]),0)
    if a[0]=='p': return 'PSG-only '+a[1],fl(ref.gsong(a[1],a[2]),1)
def mine(A):
    for o in A:
        if o.psg: continue
        yield ('mine 4,5,7' if o.k in '457' else 'mine 3,6,D'),rows({c:[(e.t,e.len,e.gate,e.n+(24 if c=='wave' else 36)+(e.det or 0)*4/256,e.vol,e.dec or 0,e.duty,e.vib) for e in E] for c,E in o.tr.items()},o.end,o.loop,o.tempo,99.9,1)
if __name__=='__main__':
    import json; P=json.load(open('psgonly.json')); J=[('g',g,i) for g in(1,2) for i in range(80)]+[('p',k,p) for k in P for p in P[k]]
    R=[]
    def safe(a):
        try: return job(a)
        except Exception: return None
    for a in J:
        x=safe(a)
        if x and x[1] and x[1]['mix']['sec']>12: R.append(x)
    R+=[x for x in mine(pickle.load(open('arr.pkl','rb'))) if x[1]['mix']['sec']>12]
    G=['GBC','PSG-only','mine 4,5,7','mine 3,6,D']; col=lambda g:[x for n,x in R if n.startswith(g)]
    print('songs over 12 s:',{g:len(col(g)) for g in G})
    for c,ks in(('sq2','nps use p10 p50 p90 vol v10 v90 gate1 hold cut dec vib d0 d1 d2 d3'),('sq1','nps use p10 p50 p90 vol v10 v90 gate1 hold cut dec vib d0 d1 d2 d3'),('wave','nps use p10 p50 p90 vol gate1 hold cut dec vib'),('noise','nps quiet'),('mix','both semi_sq unis_sq semi_bass sec')):
        for q in ks.split():
            z=[]
            for g in G:
                v=[x[c][q] for x in col(g) if x.get(c)]; z.append('%8.2f (%.2f-%.2f)'%(np.nanmedian(v),np.nanpercentile(v,10),np.nanpercentile(v,90)) if v else '-')
            print('%-6s%-10s'%(c,q),'  '.join('%-24s'%a for a in z))
