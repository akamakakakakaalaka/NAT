"""Ubisoft PC .bnm banks (Rayman 2 [alt] set): u32 at 0x14 = header size; each sample record ends with
u32 size, u32 rate, u16 bits, u16 channels, u32 ?, char name[..] ('*.wav'); an earlier (size, offset) pair
gives the data offset from the header end. Data is little-endian PCM."""
import struct,re,numpy as np
def bnm_samples(d):
    hdr=struct.unpack_from('<I',d,0x14)[0]; out=[]
    for m in re.finditer(rb'[\x20-\x7e]{1,31}\.(?:wav|WAV)\x00',d[:hdr]):
        n=m.start()
        if n<0x20: continue
        size,rate,bits,ch=struct.unpack_from('<IIHH',d,n-16)
        if not (4000<=rate<=48000 and bits in (8,16) and ch in (1,2) and size): continue
        key=struct.pack('<I',size); off=None; j=n-16
        while True:
            j=d.rfind(key,0x20,j)
            if j<0: break
            o=struct.unpack_from('<I',d,j+4)[0]
            if hdr+o+size<=len(d): off=o; break
        if off is None: continue
        raw=d[hdr+off:hdr+off+size]
        x=(np.frombuffer(raw[:len(raw)//2*2],'<i2').astype(np.float32)/32768 if bits==16
           else (np.frombuffer(raw,np.uint8).astype(np.float32)-128)/128)
        if ch==2: x=x[:len(x)//2*2].reshape(-1,2).mean(1)
        out.append((m.group()[:-1].decode(),x,dict(layout='ubi-bnm',rate=rate)))
    return out
