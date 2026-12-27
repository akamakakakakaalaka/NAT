"""which table entry does each listed minigsf really play? (sequencer pointers seen in IWRAM against the parsed track ranges)"""
import sys,json,struct
import os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0]=[ROOT+'/port/gun_arr',ROOT+'/tools/trace']
import capture,gba
from concurrent.futures import ProcessPoolExecutor
L=json.load(open('listed.json'))
R={'3':(16,68),'4':(64,240),'5':(64,150),'6':(64,150),'7':(64,250),'12':(64,240),'D':(64,130)}
def ranges(k):
    out={}
    for i in range(*R[k]):
        try:
            t,m=gba.tracks(k,i); out[i]=[(a,gba.events(k,a)[1]) for b,a in t if 0<a<len(gba.rom(k))]
        except Exception: pass
    return out
def one(a):
    k,j=a; s=L[k][j]; RG=ranges(k)
    rr=capture.probe(s['mg'],110,0x03000000,0x1f00,'tmp/v%s_%d.bin'%(k,j))
    sc={}
    for f in (12,30,60,109):
        X=[x-0x8000000 for x in struct.unpack('<%dI'%(len(rr[f])//4),rr[f]) if 0x8080000<=x<0x8200000]
        for i,t in RG.items():
            h=sum(1 for a,z in t if z-a>1 and any(a<=x<=z for x in X)); n=sum(1 for a,z in t if z-a>1)
            sc[i]=sc.get(i,0)+(h/n if n else 0)
    b=max(sc,key=sc.get); return k,j,s['id'],b,round(sc[b]/4,2),round(sc.get(s['id'],0)/4,2)
if __name__=='__main__':
    J=[(k,j) for k in L for j in range(len(L[k]))]; mp={}
    with ProcessPoolExecutor(4) as ex:
        for k,j,i,b,x,y in ex.map(one,J,chunksize=8):
            mp['%s:%d'%(k,i)]=(b,x,y)
            if b!=i: print(k,'track',j+1,'id',i,'plays entry',b,x,y,flush=True)
    json.dump(mp,open('verid.json','w'))
