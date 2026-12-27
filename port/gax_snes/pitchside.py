"""which side is off: chroma of the written notes against the GBA recording and against the SPC, per transposition; then every melodic sample on its own"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import json,pickle,subprocess,sys,numpy as np,chk,parts as PT; from multiprocessing import Pool
def f(r):
    d=sys.argv[1]; S=pickle.load(open('src/%s.pkl'%r['g'],'rb')); s=S[r['i']]; N,D=PT.load(s,PT.krefs(S)); L=next(x for x in json.load(open('%s/log/%s.json'%(d,r['g']))) if x['i']==r['i']); sec=int(min(30,max(3,s['end']/59.73))); A,_,_=chk.ref(s['path'],sec)
    y=np.frombuffer(subprocess.run(['emu/spc','render','%s/%s/%s'%(d,r['g'],L['file']),'-',str(sec)],capture_output=True).stdout,'<i2').reshape(-1,2).astype(float)/32768; B,_,_=chk.feat(y,32000)
    W=np.zeros((sec*10+1,12))
    for n in N:
        for h,g in ((0,1),(19,.3),(12,.4),(28,.15)): W[int(n['t']/5.97):int(n['z']/5.97)+1,int(round(n['k']+h-69))%12]+=n['a']*g
    c=[(chk.corr(chk.nc(A),chk.nc(np.roll(W,z,1))),z) for z in range(12)]; e=[(chk.corr(chk.nc(B),chk.nc(np.roll(W,z,1))),z) for z in range(12)]
    return '%-20s %2d harm %.2f(+%d %.2f) | GBA vs notes %.2f best %+d %.2f | SNES vs notes %.2f best %+d %.2f'%(r['g'][:20],r['i'],r['harm'],r['tr'],r['trc'],c[0][0],max(c)[1],max(c)[0],e[0][0],max(e)[1],max(e)[0])
if __name__=='__main__':
    R=[r for r in json.load(open(sys.argv[2])) if len(sys.argv)>3 or r["harm"]<.36 or r["tr"]]
    with Pool(4) as p: print('\n'.join(p.map(f,sorted(R,key=lambda r:r['harm']-r['trc']))))
