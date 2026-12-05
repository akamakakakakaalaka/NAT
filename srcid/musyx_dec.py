"""MusyX (N64) ADPCM, as run by the MusyX RSP microcode.
Sample data = 8-predictor codebook (8 x 2 x 8 s16, 256 bytes) followed by 40-byte blocks:
  4 x s16 (2 stored samples for frame A, 2 for frame B), frame A (16 bytes), frame B (16 bytes).
Frame: header [pred<<4 | rshift], then 15 bytes = 30 residuals r = (nibble<<12 as s16) >> rshift.
Each frame -> 32 samples: the 2 stored samples, then 30 predicted VADPCM-style in groups 6, 8, 8, 8
(out[i] = (r[i]<<11 + b1[i]*s[-2] + b2[i]*s[-1] + sum_k b2[k]*r[i-1-k]) >> 11, clamped).
Frames never depend on earlier frames, so all frames are decoded at once."""
import numpy as np
def frames_of(buf,start,nblk):
    a=np.frombuffer(buf[start:start+40*nblk],np.uint8).reshape(-1,40)
    st=a[:,:8].copy().view('>i2').astype(np.int64).reshape(-1,2,2).reshape(-1,2)   # (2*nblk, 2)
    fr=np.stack([a[:,8:24],a[:,24:40]],1).reshape(-1,16)                         # (2*nblk, 16)
    return st,fr
def decode(buf,start,book,nblk):
    """book: (8,2,8) ints. returns int16 array of 64*nblk samples"""
    nblk=min(nblk,(len(buf)-start)//40)
    if nblk<=0: return np.zeros(0,np.int16)
    st,fr=frames_of(buf,start,nblk); F=len(fr)
    h=fr[:,0].astype(np.int64); p=(h>>4)%len(book); rs=h&15
    nib=np.stack([fr[:,1:]>>4,fr[:,1:]&15],2).reshape(F,30).astype(np.int64)
    r=((nib<<12)^0x8000)-0x8000 if False else np.where(nib>7,(nib-16)<<12,nib<<12)
    r=r>>rs[:,None]
    bk=np.asarray(book,np.int64); B1=bk[p,0]; B2=bk[p,1]
    out=np.zeros((F,32),np.int64); out[:,:2]=st
    pos=2
    for c in (6,8,8,8):
        l1=out[:,pos-2]; l2=out[:,pos-1]; R=r[:,pos-2:pos-2+c]
        for i in range(c):
            acc=(R[:,i]<<11)+B1[:,i]*l1+B2[:,i]*l2
            for k in range(i): acc=acc+B2[:,k]*R[:,i-1-k]
            out[:,pos+i]=np.clip(acc>>11,-32768,32767)
        pos+=c
    return out.reshape(-1).astype(np.int16)
def block_ok(buf,o,npd=8):
    if o+40>len(buf): return False
    h1,h2=buf[o+8],buf[o+24]
    return (h1>>4)<npd and (h1&15)<=12 and (h2>>4)<npd and (h2&15)<=12
def continuity(x):
    x=x.astype(float); d=np.abs(np.diff(x)); i=np.arange(len(d)); inn=d[(i%32)!=31].mean()
    return d[(i%32)==31].mean()/inn if inn>0 else 9.0
