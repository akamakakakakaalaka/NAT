"""KCE Osaka GBA song reader: same event language as the GBC driver, 32-bit pointers, 4 PSG + up to 4-5 PCM tracks."""
import struct, os, sys, glob
D=os.environ.get('PPK','.')+'/'
HDR={'6':(0x135f38-8-12*3,12,64),'7':(0x160ae8-4-8*4,8,64),'12':(0x13efe0-4-8*4,8,64),'D':(0x19ed20-4-8*4,8,64)}
TAB={'3':(0x3bc304,16),'4':(0x511844,64),'5':(0x4e6394,64)}
_c={}
def rom(k):
    if k not in _c: _c[k]=open(D+'gba%s.bin'%k,'rb').read()
    return _c[k]
def tracks(k,sid):
    """[(mask bit, address)]"""
    b=rom(k)
    if k in TAB:
        o,b0=TAB[k]; o+=(sid-b0)*32
        return [(i if i<4 else i+4,struct.unpack_from('<I',b,o+4*i)[0]-0x8000000) for i in range(8)], 0xF0F
    o,st,b0=HDR[k]; o+=(sid-b0)*st
    m=struct.unpack_from('<H',b,o)[0]; p=struct.unpack_from('<I',b,o+st-4)[0]
    if not 0x8000000<=p<0x8800000: return [],m
    out=[];j=0
    for bit in range(16):
        if m>>bit&1: out.append((bit,struct.unpack_from('<I',b,p-0x8000000+4*j)[0]-0x8000000)); j+=1
    return out,m
from gbc import NAME
def events(k,a,maxn=30000):
    b=rom(k); out=[]
    while len(out)<maxn:
        a0=a; c=b[a]; a+=1
        if c<0x80:
            g=l=n=None
            if not c&0x10: g=b[a]; a+=1
            if not c&0x20: l=b[a]; a+=1
            if not c&0x40: n=b[a]; a+=1
            out.append((a0,'note',(c&15,g,l,n))); continue
        q=(c>>4)&3 if c>=0xD0 else 0
        args=tuple(b[a:a+q]); a+=q
        nm={0xDC:'bank',0xF5:'F5'}.get(c) or NAME.get(c)
        if nm is None:
            if c<0x84: nm='duty%d'%(c&3)
            elif c<0x94: nm='wave%d'%(c-0x84)
            elif 0x96<=c<=0xA5: nm='att%d'%(c-0x96)
            elif 0xA6<=c<=0xAD: nm='dec%d'%(c-0xA6)
            else: nm='END%02x'%c
        out.append((a0,nm,args))
        if nm.startswith('END'): break
        if nm in ('GOTO','GOMARK'):
            if b[a]==0xC0: a+=1
            break
    return out,a
if __name__=='__main__':
    from collections import Counter
    R={'3':(21,68),'4':(64,228),'5':(64,145),'6':(64,144),'7':(65,248),'12':(65,239),'D':(65,129)}
    for k,(lo,hi) in R.items():
        kinds={}; ends=Counter(); gap=0; n=0; M=Counter(); starts=[];stops=[]
        for sid in range(lo,hi):
            t,m=tracks(k,sid); M[hex(m)]+=1
            for bit,a in t:
                if not 0<=a<len(rom(k)): continue
                e,z=events(k,a); n+=1; ends[e[-1][1]]+=1; starts.append(a); stops.append(z)
                kinds.setdefault(bit,Counter()).update(x[1] for x in e if x[1] in('duty0','duty1','duty2','duty3','noise15','noise7','duty','att','wave8','bank','dec','F5','rnd','detune','transp') )
        S=set(starts)|set(); bad=[hex(z) for z in stops if z not in S]
        print(k,n,'tracks; ends',dict(ends),'stops not at a start:',len(bad),bad[:8],dict(M))
        for b,c in sorted(kinds.items()): print('   ',b,dict(c))
