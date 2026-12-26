"""bank.py: finds and reads the music banks of the Engine Software GBA driver.
bank:  u8 ?, u8 ?, u8 instruments, u8 songs, u32 song offset[songs], then the instruments one after another (4-aligned)
instrument (124 bytes + data): u32 size, u32 loop start, u32 loop length, u8 volume, u8 pan, s8 finetune, s8 relative note, u32 fade-out,
   volume envelope at 0x14 and pan envelope at 0x48: u8 points, u8 sustain, u8 loop start, u8 loop end (255 = off), 12 x (u16 tick, u16 value); s8 data[size] at 0x7c
song:  u8 channels, u8 orders, u8 restart, u8 patterns, u8 ticks per row, u8 bpm, u16 ?, u8 order[orders] (4-aligned), then patterns: u16 rows, u16 ?, u32 row offset[rows] (from the bank, 0 = empty)
row:   5 flag bits per channel (note, instrument, volume, effect, parameter), then the bytes that are there. Notes, volume column and effects as in XM."""
import struct,numpy as np
U4=lambda b,o:struct.unpack_from('<I',b,o)[0]; U2=lambda b,o:struct.unpack_from('<H',b,o)[0]
def inst(b,p):
    n,ls,ll=struct.unpack_from('<3I',b,p); v,pan,ft,rel=struct.unpack_from('<BBbb',b,p+12)
    def env(o): k,s,a,e=struct.unpack_from('<4B',b,p+o); return dict(n=k,sus=s,ls=a,le=e,pts=[struct.unpack_from('<2H',b,p+o+4+4*i) for i in range(min(k,12))])
    return dict(p=p,size=n,ls=ls,ll=ll,vol=v,pan=pan,fine=ft,rel=rel,fade=U4(b,p+16),venv=env(0x14),penv=env(0x48))
def okinst(b,p):
    if p+0x7c>len(b): return False
    n,ls,ll=struct.unpack_from('<3I',b,p)
    return n<=0x80000 and (not ll or not n or ls<=0x80000 and ll<=0x80000) and b[p+12]<=64 and b[p+0x14]<=12 and b[p+0x48]<=12
def bankat(b,p):
    ni,ns=b[p+2],b[p+3]
    if not ni or not ns: return None
    so=struct.unpack_from('<%dI'%ns,b,p+4); q=p+4+4*ns
    if min(so)<=4*ns or p+max(so)+8>len(b): return None
    I=[]
    for i in range(ni):
        if not okinst(b,q): return None
        I.append(q); q+=(U4(b,q)+0x7f)&~3
    for s in so:
        h=b[p+s:p+s+8]
        if not(1<=h[0]<=32 and h[1] and h[3] and h[4]<=31 and h[5]>=32): return None                # a speed of 0: leftover songs that stand still (Kong)
    return dict(p=p,inst=I,songs=[p+s for s in so],end=q,head=(b[p],b[p+1]))
def banks(b):
    a=np.frombuffer(b[:len(b)//4*4],'<u4'); n=len(a); c=((a>>16)&255)*((a>>24)&255)>0; nx=np.append(a[1:],0); c&=(nx>4)&(nx<0x1000000)&(nx%4==0)&((nx>>2)>(a>>24)); out=[]; last=0
    for i in np.nonzero(c)[0]:
        p=int(i)*4
        if p<last: continue
        q=p+4+4*b[p+3]
        if q+0x7c>len(b) or not okinst(b,q): continue
        k=bankat(b,p)
        if k: out.append(k); last=k['end']
    return out
def song(b,k,s):
    p=k['songs'][s]; ch,no,rs,np_,sp,bpm=b[p:p+6]; od=list(b[p+8:p+8+no]); q=p+8+(no+3)//4*4; pat=[]; B=k['p']; fl=(ch*5+7)//8
    for i in range(np_):
        n=U2(b,q); of=struct.unpack_from('<%dI'%n,b,q+4); q+=4+4*n; R=[]
        for o in of:
            if not o: R.append(None); continue
            m=int.from_bytes(b[B+o:B+o+fl],'big'); w=fl*8; d=B+o+fl; r=[]
            for c in range(ch):
                e=[0]*5
                for j in range(5):
                    w-=1
                    if m>>w&1: e[j]=b[d]; d+=1
                r.append(e)
            R.append(r)
        pat.append(R)
    return dict(ch=ch,orders=od,restart=rs,speed=sp,bpm=bpm,x=U2(b,p+6),pat=pat,end=q)
def music(b):
    """the banks that hold songs (heads 33 1; James Pond 0 0)"""
    return [k for k in banks(b) if k['head'] == (33, 1) or k['head'] == (0, 0) and len(k['inst']) > 2]


def walk(s, most=1200.):
    """the rows of a song in playing order, once through: (order, row, seconds, ticks per row, bpm); and the row it goes back to (None when it ends)"""
    o = r = 0; sp, bpm = s['speed'], s['bpm']; t = 0.; seen = {}; out = []
    while t < most:
        if (o, r) in seen: return out, seen[o, r], t
        P = s['pat'][s['orders'][o]]
        if not P: return out, None, t                                          # an empty pattern: the song stays there, silent
        if r >= len(P): r = 0; o = (o + 1) if o + 1 < len(s['orders']) else s['restart'] if s['restart'] < len(s['orders']) else 0; continue
        seen[o, r] = len(out); jump = brk = None; wait = 0
        for c in P[r] or ():
            e, p = c[3], c[4]
            if e == 11: jump = p
            elif e == 13: brk = p
            elif e == 14 and p >> 4 == 14: wait = p & 15
            elif e == 15 and p: sp, bpm = (p, bpm) if p < 16 else (sp, p)
        out.append((o, r, t, sp, bpm)); t += 2.5 / bpm * sp * (1 + wait)
        if jump is not None or brk is not None: r = brk or 0; o = jump if jump is not None else o + 1
        else: r += 1; o, r = (o, r) if r < len(P) else (o + 1, 0)
        if o >= len(s['orders']): o = s['restart'] if s['restart'] < len(s['orders']) else 0
    return out, None, t


if __name__ == '__main__':
    import sys
    for f in sys.argv[1:]:
        b = open(f, 'rb').read()
        for k in music(b):
            S = [song(b, k, i) for i in range(len(k['songs']))]; print(f, hex(k['p']), len(k['inst']), 'recordings', len(S), 'songs', [(s['ch'], len(s['pat']), round(walk(s)[2])) for s in S])
