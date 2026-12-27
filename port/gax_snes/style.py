"""per track: tempo, mode, drums, instrument families, length; per game: summary and the tracks unlike the rest -> style.json"""
import pickle,glob,os,sys,json,numpy as np,collections
FR=59.7275
FAM=['piano','chrom','organ','guitar','bass','strings','ens','brass','reed','pipe','lead','pad','fx','ethnic','perc','sfx']
KSM=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]); KSm=np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
def fam(c):
    if c in(29,30): return 'dist'
    if 24<=c<=28 or c==31: return 'gtr'
    if c==47: return 'timp'
    if 40<=c<=46: return 'strings'
    if 48<=c<=51: return 'strings'
    if 52<=c<=55: return 'choir' if c<55 else 'hit'
    return FAM[c//8]
def prof(s):
    T=max(1,s['end']); nt=s['notes']; F=collections.Counter(); C=collections.Counter(); ch=np.zeros(12)
    for n in nt:
        c=n['cls']; z=min(n['z'],240); v=np.mean([x[1] for x in n['vol']]) if len(n['vol']) else 1
        w=(z**.5)*float(max(n['loud'],1e-4)*max(v,.01))**.5; F[fam(c)]+=w; C[c]+=w
        if not 112<=c: ch[n['key']%12]+=min(z,120)
    tot=sum(F.values()) or 1; F={k:v/tot for k,v in F.items()}; top=[(c,round(v/tot,2)) for c,v in C.most_common(6)]
    d=s['drums']; dk=collections.Counter(x['cls'] for x in d)
    kick=sum(dk[k] for k in(35,36)); sn=sum(dk[k] for k in(38,40,39,37)); hat=sum(dk[k] for k in(42,44,46,51,53,59,54,69,70,82))
    sec=T/FR
    best=max(((np.corrcoef(np.roll(m,k),ch)[0,1],k,n) for n,m in(('maj',KSM),('min',KSm)) for k in range(12)),default=(0,0,'')) if ch.sum() else (0,0,'?')
    # tempo: beat from the row length (4 rows a beat), folded to 70-170
    r=[]; 
    for t,b in (s['tempi'] if isinstance(s['tempi'],(list,tuple)) else []): r.append(b)
    on=np.zeros(T+2)
    for n in nt: on[min(T,int(n['t']))]+=1
    for x in d: on[min(T,int(x['t']))]+=1.5
    f=np.fft.rfft(on-on.mean(),1<<int(np.ceil(np.log2(4*T+8)))); ac=np.fft.irfft(abs(f)**2); bl=[]
    for bpm in np.arange(70,176,.5):
        lag=FR*60/bpm; sc=sum(np.interp(lag*k,np.arange(len(ac)//2),ac[:len(ac)//2])/k**.5 for k in(1,2,4)); bl.append((sc,bpm))
    return dict(si=s['si'],title=s['title'],name=s['name'],file=s['file'],sec=round(sec,1),loop=s['loop'],bpm=float(max(bl)[1]),key=int(best[1]),mode=best[2],conf=round(float(best[0]),2),fam={k:round(v,3) for k,v in F.items()},top=top,nps=round(len(nt)/sec,2),dps=round(len(d)/sec,2),kick=kick,snare=sn,hat=hat,tom=sum(dk[k] for k in(41,43,45,47,48,50)),eth=sum(v for k,v in dk.items() if k>=60),nch=len({n['ch'] for n in nt}),drumtop=dk.most_common(5))
def vec(p):
    ks=['dist','gtr','strings','choir','brass','reed','pipe','piano','chrom','organ','bass','lead','pad','ethnic','perc','timp','fx']
    return np.array([p['fam'].get(k,0) for k in ks]+[min(p['dps'],8)/12,p['bpm']/300,.15*(p['mode']=='maj'),min(p['eth']/max(p['sec'],1),3)/6])
if __name__=='__main__':
    from multiprocessing import Pool
    R={}
    for f in sorted(glob.glob('src/*.pkl')):
        P=[prof(s) for s in pickle.load(open(f,'rb')) if s['notes'] or s['drums']]; 
        if not P: print('EMPTY',f); continue
        V=np.array([vec(p) for p in P]); m=np.median(V,0)
        for p,v in zip(P,V): p['far']=round(float(np.linalg.norm(v-m)),3)
        R[os.path.basename(f)[:-4]]=P
    json.dump(R,open('style.json','w'))
    G=json.load(open('/dev/stdin')) if 0 else None
    for g,P in R.items():
        L=[p for p in P if p['sec']>12] or P; mf=collections.Counter()
        for p in L:
            for k,v in p['fam'].items(): mf[k]+=v/len(L)
        print('%s | %d songs %.0f min | bpm %d-%d-%d | maj %d%% | drums/s %.1f | %s'%(g,len(P),sum(p['sec'] for p in P)/60,*np.percentile([p['bpm'] for p in L],[10,50,90]),100*np.mean([p['mode']=='maj' for p in L]),np.median([p['dps'] for p in L]),' '.join('%s %d'%(k,100*v) for k,v in mf.most_common(7))))
        far=sorted(L,key=lambda p:-p['far'])[:4]; print('    far: '+'; '.join('%s%s %.2f bpm%d %s [%s]'%((p['title'] or p['name'] or '')[:30],'#%d'%p['si'],p['far'],p['bpm'],p['mode'],' '.join('%s%d'%(k,100*v) for k,v in sorted(p['fam'].items(),key=lambda x:-x[1])[:3])) for p in far))
