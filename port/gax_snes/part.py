"""refine a sample's root from its own strong partials"""
import pickle,json,numpy as np,snd as SN
S=pickle.load(open('snd.pkl','rb'))
def peaks(h,n=14):
    v=S[h]; x,ls=SN.unroll(v['brr'],v['loop']); y=SN.play(x,len(x),ls,4096,32000).astype(float); y=y[min(len(y)//4,800):][:16000]
    if len(y)<1600 or abs(y).max()<1: return []
    N=1<<17; F=np.abs(np.fft.rfft(y*np.hanning(len(y)),N)); r=32000/N; a=int(1.6*32000/len(y)/r)+int(12/r); lo=int(30/r); G=F.copy(); G[:lo]=0; m=G.max(); Q=[]
    for _ in range(n):
        i=int(G.argmax())
        if G[i]<m*.04: break
        if 0<i<len(F)-1 and F[i]>=F[i-1] and F[i]>=F[i+1]: Q.append((i*r,F[i]/m))
        G[max(0,i-a):i+a]=0
    return Q
def refine(h,m,Q=None,top=14):
    """-> root, spread, share of the partials' strength that fits"""
    Q=peaks(h) if Q is None else Q
    if not Q: return None
    b=m; w0=sum(a for _,a in Q)
    for rng in (.45,.3,.2):
        f0=440*2**((b-69)/12); D=[]
        for f,a in Q:
            k=round(f/f0)
            if 1<=k<=top:
                d=12*np.log2(f/k/f0)
                if abs(d)<min(rng,8.6/k): D.append((d,a))                                # above the 12th the neighbours come too close to tell
        if not D: return None
        d=np.array(D); o=np.argsort(d[:,0]); c=np.cumsum(d[o,1]); b+=float(d[o,0][np.searchsorted(c,c[-1]/2)])
    f0=440*2**((b-69)/12); D=np.array([(12*np.log2(f/round(f/f0)/f0),a) for f,a in Q if 1<=round(f/f0)<=top and abs(12*np.log2(f/round(f/f0)/f0))<.2] or [(9,0.)]); s=D[:,1].sum()
    return b,float(np.sqrt((D[:,1]*D[:,0]**2).sum()/max(s,1e-9))),float(s/w0),len(D)
if __name__=='__main__':
    T=json.load(open('tune.json')); by={v['x']:h for h,v in S.items()}
    for x in (4688,2219,2165,948,8956,9000,4465,4080,329,8354,1717,1077,6584,7355,1631): h=by[x]; v=S[h]; r=refine(h,T[h]) if h in T else None; print(x,v['how'],'first %.2f run5 %.2f'%(v['m0'],T.get(h,0)),'partials',tuple(round(q,2) for q in r) if r else None)
    L=[h for h in T if S[h]['how'].startswith('loop/') and 'body' not in S[h]['how'] and int(S[h]['how'].split('/')[1].split()[0])<=3][:700]; D=[(refine(h,T[h]),T[h]) for h in L]
    for sp,sh in ((.05,.85),(.08,.8),(.08,.6),(.12,.6)): e=np.array([abs(r[0]-t) for r,t in D if r and r[1]<sp and r[2]>sh and r[3]>1]); print('check on exact loops: spread<',sp,'share>',sh,'covers',len(e),'of',len(D),'within .08:',(e<.08).mean().round(3),'p95',np.percentile(e,95).round(3))
