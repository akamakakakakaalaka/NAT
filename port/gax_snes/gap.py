"""where arrangements differ from the real songs of their own game, by kind of feature (in units of the scatter among that game's songs)"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,numpy as np,like
from multiprocessing import Pool
out=sys.argv[1]; Z=np.load('like_ref.npz'); I,X=Z['i'],Z['X']; sd=X.std(0)+1e-6; U=np.unique(I); W=np.sqrt(np.mean([((X[I==u]-X[I==u].mean(0))**2).mean(0) for u in U],0))+1e-6
Q=[(a,h) for a,h,*_ in json.load(open(out.replace('/','_')+'_like.json'))]; Q=[q[0]+[] if 0 else q for q in Q]
R=[(f,h,r,s) for f,h,r,s in json.load(open(out.replace('/','_')+'_like.json'))]
def g(x): return x,like.feat(like.wav(x[0],24))
with Pool(4) as p: F=p.map(g,R,chunksize=4)
D=np.array([(f-X[I==x[1]].mean(0))/W for x,f in F if f is not None]); rk=np.array([x[2] for x,f in F if f is not None])
B=[('mfcc mean',0,15),('mfcc spread',15,31),('mfcc movement',31,47),('quiet spectrum',47,68),('mid spectrum',68,89),('loud spectrum',89,110),('onset strength',110,131),('rhythm movement',131,151),('stereo',151,152)]
print(out,'expected size 1.0-1.1 for a real song of that game')
for n,a,b in B: d=D[:,a:b]; print(n.ljust(16),'size %.2f'%np.sqrt((d**2).mean()),'typical signed',np.round(np.median(d,0),1).tolist())
c=np.array([np.sqrt((D[:,a:b]**2).mean(1)) for _,a,b in B]); print('size against rank (correlation)',{B[i][0]:round(float(np.corrcoef(c[i],np.log(rk))[0,1]),2) for i in range(len(B))})
