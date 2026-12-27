"""our SPCs read back as notes next to the real song they take their set-up from: voices, note lengths, notes a second, levels per sound"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,glob,math,collections,random,numpy as np,arr as A,read as RD
from multiprocessing import Pool
out=sys.argv[1]
def one(a):
    f,r=a; B=A.bank(); SM={}; s=RD.song(f,SM); u=B.use.get(r['home'],{}).get(r.get('song0'))
    if not s or not u or len(s['notes'])<40: return None
    byb={}
    for h in {x[0] for x in r['pal'].values()}: byb[B.S[h]['brr'][:40]]=h
    q=collections.defaultdict(list); [q[byb.get(SM[n[2]]['brr'][:40])].append(n) for n in s['notes']]; T=s['dur']; z=np.zeros(int(T*50)+99); tot=0
    for L in q.values():
        for n in L: z[n[0]//640:(n[0]+n[4])//640+1]+=1
    o=dict(poly=float(z[:int(T*50)].mean()),hpoly=u['poly'],nps=len(s['notes'])/T,hnps=u['n']/u['dur'],s=[]); lm=[];hm=[];S=[]
    for h,L in q.items():
        if h in u['s'] and len(L)>4:
            v=B.S[h]; x=u['s'][h]; m=np.array([max(abs(n[6]),abs(n[7])) for n in L],float); e=B.energy(h,12*math.log2(np.median([n[3] for n in L])/4096)); lev=20*math.log10(np.percentile(m,75)*e+1e-9); dr=not v['pitched'] ; S.append((dr,lev,x['lev'],np.median([n[4] for n in L])/32000,x['gate'],len(L)/T,x['n']/u['dur'],float(v['m0']+12*math.log2(np.median([n[3] for n in L])/4096)),x['med']))
    if S:
        a=np.array([(x[1],x[2]) for x in S]); d=(a[:,0]-a[:,0].mean())-(a[:,1]-a[:,1].mean()); o['s']=[(x[0],float(y),math.log2(x[3]/max(.01,x[4])),math.log2(x[5]/max(.01,x[6])),x[7]-x[8]) for x,y in zip(S,d)]
    return o
if __name__=='__main__':
    A.bank(); Q=[(os.path.join(out,os.path.basename(p)[:-5],r['file']),r) for p in glob.glob(out+'/log/*.json') for r in json.load(open(p)) if 'pal' in r and r['sec']>20]; random.Random(2).shuffle(Q); Q=Q[:160]
    with Pool(3) as p: R=[x for x in p.imap_unordered(one,Q,chunksize=4) if x]
    f=lambda k:np.percentile([x[k] for x in R],[10,50,90]).round(1).tolist(); print(out,len(R),'voices sounding ours',f('poly'),'game',f('hpoly'),'| notes/s ours',f('nps'),'game',f('hnps'))
    for d in(0,1):
        S=np.array([s[1:] for x in R for s in x['s'] if s[0]==d]); print('drums' if d else 'tonal',len(S),*[('%s p10/50/90 %s spread %.2f |'%(n,np.percentile(S[:,i],[10,50,90]).round(2).tolist(),S[:,i].std())) for i,n in enumerate(['level dB','length (octaves)','notes/s (octaves)','pitch'])])
