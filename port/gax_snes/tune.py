"""second opinion on the pitch of every sample in use: harmonic comb on the played sound against the stored root -> tune.json"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import part as PA
import json,glob,pickle,collections,numpy as np,sys; from multiprocessing import Pool; import snd as SN
S=pickle.load(open('snd.pkl','rb')); U=collections.Counter(); C=collections.defaultdict(collections.Counter); OUT=sys.argv[1]
for f in glob.glob(OUT+'/log/*.json'):
    for r in json.load(open(f)):
        for k,(h,sc) in r.get('pal',{}).items():
            c,_,d=eval(k)
            if not d and S[h]['pitched']: U[h]+=1; C[h][c]+=1
for h,v in S.items():
    if v['pitched']: U[h]+=0
def comb(h,m0):
    v=S[h]; x,ls=SN.unroll(v['brr'],v['loop']); y=SN.play(x,len(x),ls,4096,32000).astype(float); p=1
    e=np.abs(y); 
    if not np.isfinite(e).all() or e.max()<1: return None
    # skip the attack; analyse up to 0.5 s where it is still strong
    n0=min(len(y)//4,1600); y=y[n0:n0+16000]; k=np.nonzero(np.abs(y)>.05*np.abs(y).max())[0]; y=y[:max(2048,k[-1]+1)] if len(k) else y
    if len(y)<800: return None
    N=1<<17; F=np.abs(np.fft.rfft(y*np.hanning(len(y)),N)); fr=32000/N; L=np.log1p(F/F.max()*60); res=32000/len(y)*1.5; g=np.arange(-12.6,12.61,.05); o=[]
    for d in g:
        f0=440*2**((m0+d-69)/12); s=0;w=0
        for q in range(1,13):
            z=f0*q
            if z>9000: break
            i=int(round(z/fr)); s+=L[i]*.86**q; w+=.86**q
            j=int(round((z-f0/2)/fr)); s-=.5*L[max(0,j)]*.86**q                                    # nothing should sound between the partials
        o.append(s/w if w else 0)
    o=np.array(o); near=np.abs(g)<=1.5; a=g[near][int(np.argmax(o[near]))]; b=g[int(np.argmax(o))]; return h,round(float(a),2),round(float(o[near].max()),2),round(float(o[np.argmin(abs(g))]),2),round(float(b),2),round(float(o.max()),2),round(res/ (440*2**((m0-69)/12))*17.3,2)
def pure(h):
    """a sound that is little more than one partial: its pitch"""
    v=S[h]; x,ls=SN.unroll(v['brr'],v['loop']); y=SN.play(x,len(x),ls,4096,32000).astype(float); n0=min(len(y)//4,800); y=y[n0:n0+9600]
    if len(y)<2400 or np.abs(y).max()<1: return None
    F=np.abs(np.fft.rfft(y*np.hanning(len(y)),1<<17))**2; i=int(F[80:].argmax())+80; a=int(i*.06)+40; e=F[max(0,i-a):i+a].sum()/F.sum(); return 69+12*np.log2(i*32000/(1<<17)/440) if e>.9 else None
wrap=lambda x:(x+6)%12-6
def resid(v,m):
    """where the played notes fall between the keys for a root, and how sure"""
    z=np.exp(2j*np.pi*((12*np.log2(np.array(v['pit'],float)/4096)+m)%1)).mean(); return float(np.angle(z)/2/np.pi),float(abs(z))
def offsets():
    """tuning of each SNES game against concert pitch, from its looped samples, whose pitch is exact"""
    X=collections.defaultdict(list); G={}
    for h,v in S.items():
        if v['pitched'] and v['how'].startswith('loop') and 'body' not in v['how'] and v['hz'] and len(v['pit'])>8:
            c,a=resid(v,69+12*np.log2(v['hz']/440))
            if a>.8:
                for i in v['uses']: X[i].append((c,min(len(v['pit']),200)**.5))
    for i,L in X.items():
        z=sum(w*np.exp(2j*np.pi*c) for c,w in L)/sum(w for _,w in L)
        if len(L)>=3 and abs(z)>.75: G[i]=float(np.angle(z)/2/np.pi)
    return G
def periods(v):
    p=v['how'].split('/'); return int(p[1].split()[0]) if len(p)>1 else round(v['hz']/(32000/max(1,len(v['brr'])//9*16-v['loop']//9*16)))
def f(h):
    """-> stored root, better root, why"""
    v=S[h]; m=v['m0']; q=comb(h,m); tail=tuple(q[2:]) if q else (0,0,0,0,0)
    if v['how'].startswith('loop') and 'body' not in v['how'] and v['hz'] and periods(v)<=12:                           # short loop: its length is the pitch (a long one fits several pitches)
        d=wrap(69+12*np.log2(v['hz']/440)-m); b=m+d if abs(d)<.75 else m
        if q and abs(q[1]+m-b)>.12 and q[2]>1.0:
            q2=comb(h,b)
            if q2 and q2[2]>q2[3]+.35 and abs(q2[1])<.6: return (h,m,b+q2[1],'loop+partials',*tail)
        return (h,m,b,'loop',*tail)
    r=PA.refine(h,m); r=r if r and r[1]<.08 and r[2]>.6 and r[3]>1 else None                          # its own strong partials, when they agree
    if r: return (h,m,r[0],'partials',*tail)
    c,a=resid(v,m) if len(v['pit'])>3 else (0,0); g=[G[i] for i in v['uses'] if i in G]; g=float(np.mean(g)) if g else 0.; u=pure(h)      # not looped: the game's own tuning
    if a>.6 and abs(wrap2(g-c))<.45: 
        b=m+wrap2(g-c); n=round(wrap(u-b)) if u is not None else 0
        return (h,m,b+n if abs(n)==1 and abs(wrap(u-b)-n)<.35 else b,'pure tone' if n else 'game',*tail)
    if u is not None and abs(wrap(u-m))<1.6: return (h,m,m+wrap(u-m),'pure tone',*tail)
    if q and q[2]>q[3]+.12 and q[6]<.45 and abs(q[1])<.6: return (h,m,m+q[1],'partials',*tail)
    return (h,m,m,'as before',*tail)
wrap2=lambda x:(x+.5)%1-.5
G=offsets()
if __name__=='__main__':
    with Pool(4) as p: R=[r for r in p.imap_unordered(f,list(U),chunksize=8) if r]
    json.dump({r[0]:round(r[2],3) for r in R},open('tune.json','w')); json.dump(R,open('tune_all.json','w'))
    ch=np.array([r[2]-r[1] for r in R]); print(len(R),collections.Counter(r[3] for r in R),'| change over 0.1 semitone',int((abs(ch)>.1).sum()),'over 0.3',int((abs(ch)>.3).sum()),'over 0.6',int((abs(ch)>.6).sum()))
    for r in sorted([r for r in R if abs(r[2]-r[1])>.6 and U[r[0]]],key=lambda r:-U[r[0]])[:24]: v=S[r[0]]; print('#%d'%v['x'],'used',U[r[0]],dict(C[r[0]].most_common(3)),'%.2f -> %.2f'%(r[1],r[2]),r[3],v['how'],'clear %.2f'%v['clear'],'scores %.2f / %.2f, best %+.2f %.2f'%(r[4],r[5],r[6],r[7]))
