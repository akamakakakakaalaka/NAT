"""re-extract Game Mods hits and check them: exact score, plus NCC after high-pass (fine structure) at the same alignment,
plus the same high-pass NCC for a pitch-matched generic waveform as a control"""
import sys,json,os,numpy as np,tempfile; sys.path.insert(0,'.')
import scanlib, scan_mods, match, match_fast as mf
from scipy.signal import butter,sosfiltfilt
items={i['path']:i for i in json.load(open('cat/gamemods.json'))}
H=[json.loads(l) for l in open('hits_mods.jsonl')]
def hp(x,fc=0.15): return sosfiltfilt(butter(4,fc,'high',output='sos'),x)
def ncc(a,b): a=a-a.mean(); b=b-b.mean(); return float(a@b/np.sqrt((a@a)*(b@b)+1e-12))
for want_path,want_t in [(a,int(b)) for a,b in zip(sys.argv[1::2],sys.argv[2::2])]:
    cand=[(h,r) for r in H if want_path in r['_path'] for h in r.get('hits',[]) if h['target']==want_t]
    hit,rec=max(cand,key=lambda c:c[0]['score'])
    it=items[rec['_path']]; t=tempfile.mkdtemp(dir='tmp'); f=t+'/m'
    scanlib.fetch(it['href'],f); smp,_=scan_mods.extract(f,it)
    x=[s for n,s in smp if n==hit['sample']] if hit['sample'] else []
    x=x[0] if x else [s for n,s in smp if len(s)==hit['n']][0]
    T=[T for T in match.TARGETS if T.i==want_t][0]
    sc=match.score_full(np.asarray(x,np.float32),targets=[T])[want_t]
    best_s=None
    for s0 in hit['stretch']*2**(np.arange(-8,9)*0.005/12*10):
        y0=np.r_[mf.stretch_exact(x,s0),np.zeros(T.n)]; v=match.ncc(T.x,y0,4096)[0]
        if best_s is None or v>best_s[0]: best_s=(v,s0)
    s=best_s[1]; y=mf.stretch_exact(x,s); y=np.r_[y,np.zeros(T.n)]
    # best offset by NCC
    L=T.n; best=(-1,0)
    for o in range(0,max(1,len(y)-L)):
        v=ncc(T.x[:L],y[o:o+L]) if o+L<=len(y) else -1
        if v>best[0]: best=(v,o)
    seg=y[best[1]:best[1]+L]; tx=T.x[:len(seg)]
    print(f"{rec['_path'][10:60]:50s} T{want_t} {T.name:14s} scan={hit['score']:.3f} exact={sc[0]:.3f} raw={best[0]:.3f} highpass={ncc(hp(tx),hp(seg)):.3f} stretch={s:.3f}")
