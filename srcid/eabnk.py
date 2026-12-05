"""EA 'BNKb' banks (FIFA Soccer 64): header 'BNKb' u16 ver, u16 count, u32 header size, then count x u32
entry offsets (relative to 0x0C + 4*i? -> resolved by locating 'PT'), each entry an EA 'PT' patch header:
tag bytes with (tag, size, big-endian value); 0x84 sample rate, 0x85 sample count, 0x86/0x87 loop,
0x88 data offset; 0xFC/0xFD/0xFE markers. N64 data is VADPCM; the codebook (order, npred, rows)
follows the PT header inside the entry."""
import struct,numpy as np,sys
sys.path.insert(0,__import__('os').path.dirname(__file__) or '.')
import extx
def pt_tags(d,o):
    assert d[o:o+2]==b'PT'; o+=4; t={}
    while o<len(d):
        tag=d[o]; o+=1
        if tag in (0xFC,0xFD,0xFE,0xFF):
            if tag==0xFF or (tag==0xFC and d[o]==0xFC): break
            continue
        n=d[o]; o+=1; t.setdefault(tag,int.from_bytes(d[o:o+n],'big')); o+=n
        if tag==0x8A: break
    return t,o
def bnk_samples(d):
    assert d[:4]==b'BNKb'
    n=struct.unpack('>H',d[6:8])[0]; out=[]
    for i in range(n):
        off=struct.unpack('>I',d[0x0C+4*i:0x10+4*i])[0]
        if not off: continue
        o=off+0x0C+4*i
        if d[o:o+2]!=b'PT':
            j=d.find(b'PT',off,off+0x40)
            if j<0: continue
            o=j
        t,e=pt_tags(d,o)
        if 0x85 not in t or 0x88 not in t: continue
        bo=d.find(b'\x00\x00\x00\x02',e,e+0x40)
        if bo<0: continue
        npred=struct.unpack('>I',d[bo+4:bo+8])[0]
        if not 1<=npred<=8: continue
        book=np.frombuffer(d[bo+8:bo+8+32*npred],'>i2').astype(np.int16)
        ns=t[0x85]; nf=(ns+15)//16; da=t[0x88]
        x=extx._vad(d[da:da+9*nf],book)[:ns]
        out.append((f'eabnk{i}',x,dict(layout='ea-bnk',rate=t.get(0x84),loop=(t.get(0x86),t.get(0x87)),off=da)))
    return out
