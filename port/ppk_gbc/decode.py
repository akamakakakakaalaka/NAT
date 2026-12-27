"""read the built GBS back with the song decoder and compare with the arrangement (first pass and loop point)"""
import pickle,glob,functools
import flat,arr
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
def one(k):
    b=open('out_%s.gbs'%k,'rb').read(); img=bytes(0x70)+b[0x70:]; A=[o for o in pickle.load(open('arr.pkl','rb')) if o.k==k]; bad=[]; tot=0
    rd1=lambda bk,a:img[a] if a<0x4000 else img[bk*0x4000+a-0x4000]
    for i,o in enumerate(A):
        q=0x4F6C+9*i; bk=rd1(1,q)
        for j,c in enumerate(('sq1','sq2','wave','noise')):
            p=rd1(1,q+1+2*j)|rd1(1,q+2+2*j)<<8; f=flat.flat(functools.partial(rd1,bk),p,'sq' if c[:2]=='sq' else c)
            X=[(n.t,n.len,n.gate,round(n.pitch),n.vol,n.dec,n.duty if c!='wave' else n.wave,n.vib,n.det) for n in f['notes'] if n.t<o.end]
            Y=[(e.t,e.len,e.gate or 0,e.n,e.vol,e.dec or 0,e.duty if c!='noise' else None,e.vib,e.det or 0) for e in o.tr[c]]
            if c=='noise': X=[x[:2]+x[3:5] for x in X]; Y=[y[:2]+y[3:5] for y in Y]
            tot+=len(Y); m=sum(a!=b and not(c!='noise' and a[0]==b[0] and a[3:]==b[3:] and b[2] and abs(a[2]-b[2])<=1) for a,b in zip(X,Y))+abs(len(X)-len(Y))
            if m or f['end']!=o.end or f['loop']!=o.loop: bad.append((o.p,c,m,len(X),len(Y),f['end'],o.end,f['loop'],o.loop,[(a,b) for a,b in zip(X,Y) if a!=b][:1]))
    return k,len(A),tot,bad
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one,'34567D'): print(r[0],r[1],'songs',r[2],'notes; differences:',len(r[3]),r[3][:4])
