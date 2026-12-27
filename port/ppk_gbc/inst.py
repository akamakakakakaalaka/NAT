import pickle,glob,json,bisect,os
from collections import Counter,defaultdict
import flat,ref
from align2 import fp
T=os.environ.get('PPK_TRANS','trans')+'/'
import sys
import os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0]=[ROOT+'/port/gun_arr',ROOT+'/tools/trace',ROOT+'/port/kceo_sf',ROOT+'/port/kceo_rip']
from rom3 import G
def cap(k):
    pat=G[k].rstrip('/'); 
    f=[x for x in glob.glob(T+'*.pkl') if glob.fnmatch.fnmatch(os.path.basename(x)[:-4],pat.split('/')[-1]+'*') or os.path.basename(x)[:-4] in pat]
    return f
RATE=62.45
RT={'3':61.02}
def tmap(tr,RATE=RATE):
    """tick -> second, following the tempo changes of one track (first pass)"""
    ev=list(tr['tempo']) or [(0,128)]
    pts=[];s=0.0;pt=0;v=128
    for t,x in ev:
        s+=(t-pt)*256/(RATE*v); pt=t; v=x; pts.append((t,s,v))
    def f(t):
        i=max(0,bisect.bisect_right([p[0] for p in pts],t)-1); a,b,c=pts[i]; return b+(t-a)*256/(RATE*c)
    return f
if __name__=='__main__':
    for k in G: print(k,G[k],cap(k))
    d=pickle.load(open(cap('3')[0],'rb')); print(d.keys(),d['songs'][3].keys()); s=d['songs'][3]; print(s['label'],s['song_id'],s['frames'],s['loop'],s['notes'][:3]); 
    X=[n for n in s['notes'] if n[3]=='pcm'][:12]; print(X)
    S=ref.gsong('3',4)
    for t,v in S.items():
        f=tmap(v)
        if fp(v): print(t,[(round(f(n.t)*59.7275,1),n.pitch,n.inst) for n in fp(v)[:8]])
