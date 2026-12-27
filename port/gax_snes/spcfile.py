"""Builds an SPC file: driver + instruments + samples + eight voice streams + echo."""
import numpy as np,os
from asm import asm
H=os.path.dirname(os.path.abspath(__file__)); SRC=open(H+'/drv.asm').read(); DIR=0x200; ORG=0x300
TICK=8000/134
def tables():
    p=[round(0x2000*2**(i/12)) for i in range(13)]; s=[int(round(127*np.sin(2*np.pi*i/64))) for i in range(64)]
    return 'ptab: dw '+','.join(map(str,p[:12]))+'\ndtab: dw '+','.join(str(b-a) for a,b in zip(p,p[1:]))+'\nsine: db '+','.join(str(x&255) for x in s)+'\n'
def wait(n):
    o=[]
    while n>0: k=min(96,n); o.append(bytes([0x9f+k])); n-=k
    return o
def squeeze(voices,subs_max=120):
    """repeated stretches become calls. voices: lists of tokens (bytes) -> lists of tokens or ('call',i,n), subs"""
    V=[list(v) for v in voices]; subs=[]
    for _ in range(subs_max):
        ids={}; seq=[]; ln=[]; pos=[]
        for a,v in enumerate(V):
            for b,t in enumerate(v):
                if isinstance(t,tuple) or t[:1]==b'\x68': seq.append(-1-len(seq)); ln.append(0)
                else: seq.append(ids.setdefault(t,len(ids))); ln.append(len(t))
                pos.append((a,b))
            seq.append(-1-len(seq)); ln.append(0); pos.append((a,len(v)))
        n=len(seq); s=np.array(seq); L=np.concatenate([[0],np.cumsum(ln)]); r=np.unique(s,return_inverse=True)[1].astype(np.int64); k=1; best=(0,)
        while k<n:                                                             # repeats of length k, 2k, ... by doubling ranks
            cnt=np.bincount(r); 
            if cnt.max()<2: break
            i=np.nonzero((cnt[r]>1)&(s>=0))[0]
            if not len(i): break
            i=i[i+k<=n]; ok=np.array([s[a:a+k].min()>=0 for a in i]) if len(i)<4000 else (np.concatenate([[0],np.cumsum(s<0)])[np.minimum(i+k,n)]-np.concatenate([[0],np.cumsum(s<0)])[i]==0); i=i[ok]
            if not len(i): break
            by=L[i+k]-L[i]; o=np.lexsort((i,r[i])); i=i[o]; by=by[o]; q=r[i]; st=np.nonzero(np.concatenate([[True],q[1:]!=q[:-1]]))[0]; en=np.concatenate([st[1:],[len(i)]])
            for a,b in zip(st,en):
                if b-a<2 or by[a]*(b-a)<=best[0]+4*(b-a): continue
                e=-1; hits=[]
                for x in i[a:b]:
                    if x>=e: hits.append(int(x)); e=x+k
                if len(hits)<2: continue
                g=by[a]*(len(hits)-1)-4*len(hits)-1
                if g>best[0]: best=(int(g),k,hits)
            r2=np.full(n,-1,np.int64); r2[:n-k]=r[k:]; r=np.unique(r*(n+2)+r2+1,return_inverse=True)[1].astype(np.int64); k*=2
        if best[0]<6: break
        g,k,hits=best
        m=min(hits[j+1]-hits[j] for j in range(len(hits)-1)) if len(hits)>1 else k   # grow the stretch as far as all copies agree
        while all(h+k<n and s[h+k]>=0 and s[h+k]==s[hits[0]+k] for h in hits) and k<m: k+=1
        a,b=pos[hits[0]]; subs.append(V[a][b:b+k])
        for h in reversed(hits): a,b=pos[h]; V[a][b:b+k]=[('call',len(subs)-1,1)]
    for v in V:                                                               # the same call several times in a row
        i=0
        while i+1<len(v):
            if isinstance(v[i],tuple) and isinstance(v[i+1],tuple) and v[i][1]==v[i+1][1] and v[i][2]+v[i+1][2]<256: v[i]=('call',v[i][1],v[i][2]+v[i+1][2]); del v[i+1]
            else: i+=1
    return V,subs
def build(voices,loops,inst,samples,echo,mvol=(100,100),tag=None):
    """voices: 8 lists of (tick, bytes) in time order, last entry (end, None); loops: tick to loop to; inst: list of dict(s,a1,a2,m0,vib=(delay,rate,depth)); samples: list of (brr, loop block or -1); echo: dict(edl,efb,evl,evr,fir,eon) -> bytes of the file, info"""
    T=[]; 
    for ev in voices:
        t=0; o=[]; lp=None
        for x,b in ev:
            if lp is None and x>=loops: o+=wait(loops-t); t=loops; lp=True; o.append(b'\x68LOOP')
            o+=wait(x-t); t=x
            if b: o.append(bytes(b))
        T.append(o)
    V,subs=squeeze(T); edl=echo['edl']; ebuf=edl*2048 or 0; esa=(0x10000-ebuf)>>8 if edl else 0xff
    dl=[(0x5d,DIR>>8),(0x6d,esa),(0x7d,edl),(0x0c,mvol[0]),(0x1c,mvol[1]),(0x2c,0),(0x3c,0),(0x0d,echo['efb']&255),(0x2d,0),(0x3d,0),(0x4d,echo['eon']),(0x4c,0),(0x5c,0xff),(0x6c,0x20)]+[(i*16+15,echo['fir'][i]&255) for i in range(8)]
    I='INST: '+'\n'.join('db %d,%d,%d,%d,%d,%d,%d,%d'%((i['s'],i['a1'],i['a2'])+(lambda q:(q&255,q>>8&255))(int(round((120-i['m0'])*256)))+tuple(i.get('vib',(0,0,0)))) for i in inst)
    src='WARM = %d\nEON0 = %d\nFLG1 = %d\nEVL = %d\nEVR = %d\n'%(max(1,edl+2),echo['eon'],0 if edl else 0x20,echo['evl']&255,echo['evr']&255)+SRC+tables()+'dspt: '+'\n'.join('db %d,%d'%x for x in dl)+'\ndb 255\n'+I+'\nHEAD: '+'\n'.join('dw V%d'%v for v in range(8))+'\n'
    def tok(t):
        if isinstance(t,tuple): return 'db $66\ndw S%d\ndb %d'%(t[1],t[2])
        return 'db '+','.join(map(str,t))
    for v,o in enumerate(V):
        src+='V%d:\n'%v; seen=False
        for t in o:
            if t==b'\x68LOOP': src+='L%d:\n'%v; seen=True
            else: src+=tok(t)+'\n'
        src+=('' if seen else 'L%d:\ndb $a0\n'%v)+'db $68\ndw L%d\n'%v
    for i,s in enumerate(subs): src+='S%d:\n'%i+'\n'.join(tok(t) for t in s)+'\ndb $67\n'
    code,S=asm(src,ORG); ram=bytearray(65536); ram[ORG:ORG+len(code)]=code; p=ORG+len(code)
    for i,(b,lb) in enumerate(samples): ram[DIR+4*i:DIR+4*i+4]=p.to_bytes(2,'little')+(p+9*max(lb,0)).to_bytes(2,'little'); ram[p:p+len(b)]=b; p+=len(b)
    top=0x10000-ebuf if edl else 0xff00
    info=dict(code=len(code),drv=S['ptab']-ORG,song=len(code)-(S['HEAD']-ORG),samples=sum(len(b) for b,_ in samples),end=p,free=top-p,tick=TICK)
    if p>top or len(ram)!=65536: raise MemoryError('%d bytes over'%(p-top))
    ram[0xf1]=0; dsp=bytearray(128); dsp[0x6c]=0x60; dsp[0x5d]=DIR>>8; dsp[0x6d]=esa; dsp[0x7d]=edl; dsp[0x4c]=0
    h=bytearray(0x100); h[:0x21]=b'SNES-SPC700 Sound File Data v0.30'; h[0x21]=h[0x22]=26; h[0x23]=26; h[0x24]=30; h[0x25:0x27]=S['start'].to_bytes(2,'little'); h[0x2b]=0xef; tag=tag or {}
    def put(a,n,x): b=str(x).encode('latin1','replace')[:n]; h[a:a+len(b)]=b
    put(0x2e,32,tag.get('song','')); put(0x4e,32,tag.get('game','')); put(0x6e,16,tag.get('dumper','')); put(0x7e,32,tag.get('comment','')); put(0xa9,3,int(tag.get('sec',0))); put(0xac,5,int(tag.get('fade',0))); put(0xb0,32,tag.get('artist',''))
    return bytes(h)+bytes(ram)+bytes(dsp)+bytes(64)+bytes(64),info
