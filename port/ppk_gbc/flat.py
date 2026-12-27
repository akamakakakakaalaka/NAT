"""Unroll KCE Osaka song bytes (GBC or GBA) into notes, following the driver's own command handlers."""
import glob, functools
import gba
from gbc import Rom, NAME
S8=lambda v: v-256 if v>127 else v
class Note:
    __slots__=('t','len','gate','n','vol','duty','wave','att','dec','vib','slide','det','pan','henv','sweep','inst','tempo','legato','pitch','rnd','sec','addr','dvol','midi','net','echo')
    def __init__(s,**k):
        for a in s.__slots__: setattr(s,a,k.get(a))
    def __repr__(s): return 'N(t%d l%d g%s n%s v%s)'%(s.t,s.len,s.gate,s.pitch,s.vol)
def flat(rd, a, kind, maxt=200000, loops=1, nbytes=2):
    """kind: 'sq','wave','noise','pcm'.  returns dict(notes, end, loop (t of loop start) or None, tempo [(t,val)])"""
    st=dict(duty=2 if kind=='sq' else 0,wave=0,att=0,dec=0,vib=None,det=0,pan=3,henv=0,sweep=8,inst=None,tempo=0x80,rnd=None,tr=0,bank=0,tvol=127)
    L={1:[None,0,0,0],2:[None,0,0,0]}   # start,count,dvol,dpitch(1/32 semitone)
    alt=[0,None,None]; mark=None; markt=None; t=0; notes=[]; g=l=n=None; tm=[]; slide=None; spd=None; end=None; passes=0; guard=0
    ln=1; cur=None; nev=0
    while t<maxt and guard<400000:
        guard+=1; a0=a; c=rd(a); a+=1
        if c<0x80:
            if not c&0x10: g=rd(a); a+=1
            if not c&0x20: l=rd(a); a+=1
            if not c&0x40: n=rd(a); a+=1
            if n is None: n=0
            dv=L[1][2]+L[2][2]; dp=L[1][3]+L[2][3]
            pitch=n+st['tr']+dp/32
            N=Note(t=t,len=l,gate=g,n=n,vol=c&15,duty=st['duty'],wave=st['wave'],att=st['att'],dec=st['dec'],vib=st['vib'],slide=slide and (slide[0],S8(slide[1]),spd),
                   det=st['det'],pan=st['pan'],henv=st['henv'],sweep=st['sweep'],inst=(st['bank'],st['inst'],st['tvol']) if kind=='pcm' else None,tempo=st['tempo'],pitch=pitch,rnd=st['rnd'],addr=a0,dvol=dv)
            slide=None; notes.append(N); cur=N; t+=l; continue
        q=(c>>4)&3 if c>=0xD0 else 0; A=[rd(a+i) for i in range(q)]; a+=q
        if c<0x84: st['duty']=c&3
        elif c<0x94: st['wave']=c-0x84
        elif c==0x94: st['duty']=0
        elif c==0x95: st['duty']=8
        elif c<0xA6: st['att']=c-0x96
        elif c<0xAE: st['dec']=c-0xA6
        elif c==0xAE: st['pan']=1
        elif c==0xAF: st['pan']=2
        elif c==0xB0: st['pan']=3
        elif c in(0xC1,0xC2): L[c-0xC0]=[a,0,0,0]
        elif c==0xC3: mark=a; markt=t
        elif c==0xC4: alt=[0,a,None]
        elif c==0xC5:
            if alt[0]==0: alt[0]=1
            elif alt[0]==1: alt[0]=2; alt[2]=a; a=alt[1]
            else: alt[0]=1; a=alt[2]
        elif c in(0xC6,0xE4):
            if c==0xE4: raise ValueError('GOTO')
            passes+=1
            if end is None: end=t
            if passes>loops or t==markt: return dict(notes=notes,end=end,loop=markt,tempo=tm,t=t)
            a=mark
        elif 0xB1<=c<=0xC0 or c>=0xF7 or 0xC7<=c<0xD0: return dict(notes=notes,end=t,loop=None,tempo=tm,t=t)
        elif c==0xD0:
            st['tempo']=A[0]
            if not tm or tm[-1][1]!=A[0]: tm.append((t,A[0]))
        elif c==0xD1:
            if kind=='pcm': st['inst']=A[0]
            else: st['duty']=A[0]>>6; st['wave']=A[0]>>4
        elif c==0xD2:
            if kind=='pcm': st['tvol']=A[0]
            else: st['att']=A[0]
        elif c==0xD3: st['pan']=A[0]
        elif c==0xD4: st['tr']=S8(A[0])
        elif c==0xD5: st['det']=S8(A[0])
        elif c==0xD6: st['dec']=A[0]
        elif c==0xD9: ln=A[0]; l=A[0]; t+=ln; cur=None
        elif c==0xDA: st['henv']=A[0]
        elif c==0xDB: st['sweep']=A[0]
        elif c==0xDC: st['bank']=A[0]
        elif c==0xE0: st['att']=A[0]; st['duty']=A[1]>>6
        elif c==0xE1: slide=(A[0],A[1])
        elif c==0xE2: spd=A[0]|A[1]<<8
        elif c==0xE3:
            l=A[0]; g=A[1]
            if cur is not None:           # tie: the note goes on, with a new gate
                cur.gate=(cur.len+A[1]) if A[1] else 0; cur.len+=A[0]
            t+=A[0]
        elif c==0xF0: st['att']=A[0]; st['duty']=A[1]>>6; st['pan']=A[2]
        elif c==0xF1: st['vib']=None if A[2]==0 else tuple(A)
        elif c==0xF2: st['rnd']=tuple(A)
        elif c in(0xF3,0xF4):
            X=L[c-0xF2]
            if A[0]:
                X[1]+=1
                if X[1]==A[0]: X[1]=X[2]=X[3]=0; continue
            X[2]=max(-240,min(240,X[2]+S8(A[1]))) if kind=='pcm' else max(-15,min(15,X[2]+S8(A[1]))); X[3]+=S8(A[2])
            if A[0]==0:
                passes+=1
                if end is None: end=t; markt=X[0]
                return dict(notes=notes,end=t,loop=None,tempo=tm,t=t,inf=True)
            a=X[0]
    return dict(notes=notes,end=end or t,loop=markt,tempo=tm,t=t,cut=True)
KI={0:'sq1',1:'sq2',2:'wave',3:'noise',4:'noise',8:'pcm0',9:'pcm1',10:'pcm2',11:'pcm3'}
def gba_song(k,sid,loops=1):
    b=gba.rom(k); out={}
    t,m=gba.tracks(k,sid)
    for bit,a in t:
        nm=KI[bit]; out[nm]=flat(b.__getitem__,a,'pcm' if nm[:3]=='pcm' else 'sq' if nm[:2]=='sq' else nm,loops=loops)
    return out
@functools.lru_cache(None)
def grom(g): return Rom(glob.glob(gba.D+'gbs%d/*.gbs'%g)[0])
def gbc_song(g,i,loops=1):
    r=grom(g); bk,p=r.song(r.map[i])
    return {nm:flat(functools.partial(r.rd,bk),x,'sq' if nm[:2]=='sq' else nm,loops=loops) for nm,x in zip(('sq1','sq2','wave','noise'),p)}
def secs(tr,rate):
    """onset times in seconds"""
    t=0;s=0.0;out=[];tm=list(tr['tempo']) or [(0,0x80)]
    return s
if __name__=='__main__':
    import json
    for g in (1,2):
        r=grom(g)
        for i in range(r.n):
            s=gbc_song(g,i); print(g,i+1,{k:(len(v['notes']),v['loop'],v['end'],[x[1] for x in v['tempo']][:4],v.get('cut',''),v.get('inf','')) for k,v in s.items()})
