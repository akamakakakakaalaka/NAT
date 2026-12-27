"""does the tempo drift? best time offset of 6 s windows near the start and near 24 s (onsets, 10 ms steps)"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import json,pickle,glob,subprocess,sys,numpy as np,chk; from multiprocessing import Pool
def off(a,b,s,m=40):
    w=600; x=a[s:s+w]; x=x-x.mean(); o=[]
    for l in range(-m,m+1):
        if s+l<0 or s+l+w>len(b) or len(x)<w: o.append(-1); continue
        y=b[s+l:s+l+w]; y=y-y.mean(); o.append(float((x*y).sum()/np.sqrt((x*x).sum()*(y*y).sum()+1e-9)))
    i=int(np.argmax(o)); return i-m,o[i]
def f(j):
    g,i,p,sec,spc=j; s=int(min(30,max(3,sec))); A,oa,_=chk.ref(p,s); r=subprocess.run(['emu/spc','render',spc,'-',str(s)],capture_output=True); y=np.frombuffer(r.stdout,'<i2').reshape(-1,2).astype(float)/32768; _,ob,_=chk.feat(y,32000); return g,i,off(oa,ob,50),off(oa,ob,2300)
if __name__=='__main__':
    d=sys.argv[1]; R=[r for r in json.load(open(sys.argv[2])) if r['st']!=1 or len(sys.argv)>3]; J=[]
    for r in R:
        S=pickle.load(open('src/%s.pkl'%r['g'],'rb')); q=next(x for x in json.load(open('%s/log/%s.json'%(d,r['g']))) if x['i']==r['i']); 
        if S[r['i']]['end']/59.73>31: J.append((r['g'],r['i'],S[r['i']]['path'],S[r['i']]['end']/59.73,'%s/%s/%s'%(d,r['g'],q['file'])))
    with Pool(3) as p: O=p.map(f,J)
    ok=[o for o in O if o[2][1]>.25 and o[3][1]>.25]; D=[o[3][0]-o[2][0] for o in ok]; print(len(J),'songs, clear in both windows',len(ok),'| shift start (10 ms) med',np.median([o[2][0] for o in ok]),'| drift over 22 s, 10 ms:',np.percentile(D,[5,25,50,75,95])); print([o for o in ok if abs(o[3][0]-o[2][0])>4][:14])
