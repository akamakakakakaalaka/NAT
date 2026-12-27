"""real songs of the SNES games read as notes and played by our own sound program: still recognised as their game?  ceil.py [n sets]"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,pickle,glob,random,math,collections,subprocess,tempfile,shutil,numpy as np,like
import arr as A,spcfile as F
from multiprocessing import Pool
FT=8000/134
def build(i,g,out,env='own'):
    B=A.bank(); I=[];IX={};SM=[];SX={}; V=[[] for _ in range(8)]; E=int(24*FT); N=[n for n in g['notes'] if n[2] in B.S and n[0]/32000<24]
    mv=[max(-127,min(127,x)) for x in g['mvol']]; last=[None]*8
    for n in sorted(N):
        t=int(round(n[0]/32000*FT)); z=min(E,max(t+2,int(round((n[0]+n[4])/32000*FT)))); v=n[1]; s=B.S[n[2]]; hw=s['hw'] and n[8]&128
        if t>=E: continue
        if V[v] and V[v][-1][0]>=t: continue
        q=(n[2],(n[8],n[9]) if hw else s['env'])
        if q not in IX:
            if n[2] not in SX: SX[n[2]]=len(SM); SM.append((s['brr'],s['loop'] if s['loop']>=0 else -1))
            IX[q]=len(I); I.append(dict(s=SX[n[2]],a1=q[1][0]|128,a2=q[1][1],m0=round(s['m0'],3),vib=(0,0,0)))
        V[v].append([t,z,IX[q],n,s])
    VO=[]
    for L in V:
        o=[]; cur={}
        for j,(t,z,ix,n,s) in enumerate(L):
            up=2**s.get('up',0); f=1/up*(1 if s['hw'] and n[8]&128 else n[12]/127); l,r=[int(max(-127,min(127,round(x*f)))) for x in n[6:8]]; b=bytearray(); e=int(n[11]&1)
            if cur.get('i')!=ix: b+=bytes([0x60,ix]); cur['i']=ix
            if cur.get('v')!=(l,r): b+=bytes([0x61,abs(l),abs(r)]); cur['v']=(l,r)
            if cur.get('e')!=e and (g['echo'].get('edl',0)&15): b+=bytes([0x6c,e]); cur['e']=e
            k=s['m0']+12*math.log2(max(1,n[3])/4096); key=int(round(k))-12; det=k-round(k)
            while key<0: key+=12
            while key>0x5f: key-=12
            if b: o.append((t,bytes(b)))
            o.append((t,bytes([key]))); 
            if abs(det)>.02: w=int(round(det*256))&0xffff; o.append((t,bytes([0x64,w&255,w>>8])))
            nx=L[j+1][0] if j+1<len(L) else E
            if z<nx: o.append((z,b'\x62'))
        o=[x for x in o if x[0]<E]; o.append((E,None)); VO.append(o)
    e=g['echo']; s8=lambda x:(x&255)-256 if (x&255)>127 else x&255; ec=dict(edl=(e.get('edl',0)&15),efb=s8(e.get('efb',0)),evl=s8(e.get('evl',0)),evr=s8(e.get('evr',0)),fir=[s8(x) for x in e.get('fir',[127]+[0]*7)],eon=0)
    b,_=F.build(VO,0,I,SM,ec,mvol=(abs(mv[0]) or 1,abs(mv[1]) or 1),tag=dict(song='t',game='t',artist='',comment='',dumper='',sec=24,fade=1)); open(out,'wb').write(b)
def one(i):
    r=pickle.load(open('sets/%d.pkl'%i,'rb')); d=tempfile.mkdtemp(dir='/dev/shm'); G=[g for g in r['songs'] if len(g['notes'])>100 and g['dur']>24]; random.Random(i).shuffle(G); o=[]
    subprocess.run(['7z','x','-y','-o'+d,'rips/%d.7z'%i],capture_output=True)
    for g in G[:2]:
        f=glob.glob(d+'/**/'+glob.escape(g['file']),recursive=True)
        try: build(i,g,d+'/x.spc')
        except Exception as e: o.append((i,g['song'],repr(e)[:60],None)); continue
        o.append((i,g['song'],like.feat(like.wav(f[0],24)) if f else None,like.feat(like.wav(d+'/x.spc',24))))
    shutil.rmtree(d); return o
if __name__=='__main__':
    A.bank(); W=sorted(int(p[5:-4]) for p in glob.glob('sets/*.pkl')); random.Random(1).shuffle(W); W=W[:int(sys.argv[1]) if len(sys.argv)>1 else 60]
    with Pool(3) as p: R=[x for o in p.imap_unordered(one,W) for x in o]
    pickle.dump(R,open('ceil.pkl','wb')); print(len(R),'songs, failed',sum(isinstance(x[2],str) for x in R),[x[2] for x in R if isinstance(x[2],str)][:3])
