"""fixed list of GBA<->GBC pairs with alignment: gbc_t*scale+delay=gba_t"""
import pickle,flat,ref
from align2 import match,fp
from collections import Counter,defaultdict
R=pickle.load(open('pairs.pkl','rb'))
def build():
    out=[]
    for j,r in R.items():
        if not r or r[0][0]<.24: continue
        key=r[0][1]; g=flat.gbc_song(key[0],key[1]-1); a=ref.gsong('12',j); best=None
        for t in('wave','sq2','sq1'):
            for u in a:
                if u=='noise': continue
                m=match(g[t],a[u],scales=(1,1.5,2,.5,2/3))
                if m and m[0]>.55:
                    q=m[0]*(1 if u[:3]=='pcm' else .97)-abs(m[3])*.012
                    if best is None or q>best[0]: best=(q,t,u,m[2],m[3],m[4])
        out.append((j,key,best))
    return out
if __name__=='__main__':
    o=build(); pickle.dump(o,open('pairs3.pkl','wb'))
    for x in o: print(x[0],x[1],x[2] and (round(x[2][0],2),)+x[2][1:])
