"""what each SNES sample is: three networks + nearest labelled sounds -> cls_snes.npz"""
import os; os.environ['OPENBLAS_NUM_THREADS']='3'
import sys,glob,pickle,json,numpy as np
G='work/gm'; sys.path[:0]=['/home/user/NAT/port/natq_sf/gm','/home/user/NAT/gax/gm',G+'/bin']; import net as N,vote as V
X=np.load('feats_snes.npz')['X']; P=0; GG=sorted(glob.glob(G+'/logs/m3_*.npz'))
for g in GG: mu,sg,n=V.load(g); P=P+n.proba(V.Z(X,mu,sg))/len(GG)
mu,sg,n=V.load(GG[0])
def emb(X): h=n.hidden(V.Z(X,mu,sg)); return h/(np.linalg.norm(h,axis=1,keepdims=True)+1e-9)
H=emb(X); W=np.zeros((len(X),216)); q=np.load(G+'/feat_n/all.npz'); RN=emb(q['X'].astype(np.float32)); YN=q['Y']; FF=[];FY=[]
for f in sorted(glob.glob(G+'/feat2/*.npz')):
    d=np.load(f,allow_pickle=True)
    if len(d['Y']): FF.append(emb(d['X'].astype(np.float32))); FY.append(d['Y'][:,0].astype(int))
FF=np.concatenate(FF); FY=np.concatenate(FY)
for a in range(0,len(X),1000):
    s=H[a:a+1000]@FF.T; o=np.argpartition(-s,40,1)[:,:40]
    for i in range(len(o)): np.add.at(W[a+i],FY[o[i]],np.exp((s[i,o[i]]-s[i,o[i]].max())*25))
    s=H[a:a+1000]@RN.T; o=np.argpartition(-s,24,1)[:,:24]
    for i in range(len(o)):
        for j in o[i]:
            if YN[j,0]>=0: W[a+i,YN[j,0]]+=1.5*np.exp((s[i,j]-s[i].max())*25)
W/=W.sum(1,keepdims=True)+1e-9; R=np.maximum(P,1e-6)*np.maximum(W,1e-4)**.4; R/=R.sum(1,keepdims=True); np.savez('cls_snes.npz',net=P,knn=W,both=R); print(R.shape, 'top-1 mean',R.max(1).mean())
