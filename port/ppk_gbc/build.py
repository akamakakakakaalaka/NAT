"""Write the arrangements as PPKP driver byte code into the PPKP2 GBS: one GBS per GBA game."""
import struct,pickle,glob,sys
import gba,arr
def track(E,end,loop,tempo,kind,first=True):
    """byte code of one channel; everything is stated again at the loop point"""
    o=bytearray(); st={}; T=sorted(tempo); t=0; ti=0; marked=loop is None
    def cmd(k,v,b):
        if k not in st or st[k]!=v: o.extend(b); st[k]=v
    def rest(a,b):
        """silence from a to b, split at the loop point and at tempo changes"""
        nonlocal t
        while a<b:
            x=min([b]+[q for q,_ in T if a<q<b]+([loop] if not marked and a<loop<b else [])); sync(a)
            while a<x: d=min(240,x-a); o.extend((0xD9,d)); a+=d; st.pop('l',None)
        t=b
    def sync(a):
        nonlocal ti,marked
        if not marked and a==loop: o.append(0xC3); st.clear(); marked=True
        while ti<len(T) and T[ti][0]<=a: o.extend((0xD0,T[ti][1])); ti+=1
    for e in E:
        if e.t>t: rest(t,e.t)
        sync(e.t)
        if kind=='noise': q=()
        elif kind=='wave': cmd('w',e.duty,(0x84+e.duty,)); cmd('dec',e.dec,(0xA6+e.dec,))
        else: cmd('d',e.duty,(0x80+e.duty,)); cmd('dec',e.dec,(0xA6+e.dec,)); cmd('pan',e.pan or 3,({1:0xAE,2:0xAF,3:0xB0}[e.pan or 3],))
        if kind!='noise':
            cmd('det',e.det or 0,(0xD5,(e.det or 0)&255)); cmd('vib',e.vib,(0xF1,)+(tuple(e.vib) if e.vib else (0,0,0)))
            if e.slide: o.extend((0xE2,e.slide[2]&255,e.slide[2]>>8,0xE1,e.slide[0],e.slide[1]&255))
        # a note longer than 240, or one that crosses a tempo change, goes on as a tie
        cuts=[q for q,_ in T if e.t<q<e.t+e.len]; seg=[]; a=e.t; z=e.t+e.len
        while a<z: b=min([z,a+240]+[q for q in cuts if q>a]); seg.append((a,b)); a=b
        g=e.gate or 0
        l=seg[0][1]-seg[0][0]; g0=g if g and g<=l and len(seg)==1 else min(g,max(1,l-1)) if g and g<=l else 0
        b=e.vol; a=[]
        for bit,k,v in((0x10,'g',g0),(0x20,'l',l),(0x40,'n',e.n)):
            if st.get(k)==v: b|=bit
            else: a.append(v); st[k]=v
        assert 0<=e.n<0x80 and 0<=e.vol<16,(e.n,e.vol)
        o.append(b); o.extend(a); t=seg[0][1]
        for i,(p,q) in enumerate(seg[1:]):
            sync(p); rem=g-(p-e.t) if g else 0; rem=0 if g0 else rem; gg=max(0,rem) if rem<=q-p and rem>0 else 0
            if g and rem<=0: o.extend((0xD9,q-p))
            else: o.extend((0xE3,q-p,gg))
            st.pop('l',None); st.pop('g',None); t=q
    if t<end: rest(t,end)
    sync(end) if loop==end else None
    if loop is not None: o.append(0xC6)
    o.append(0xC0); return bytes(o)
class Rom:
    def __init__(s,path):
        b=open(path,'rb').read(); s.h=bytearray(b[:0x70]); s.load=struct.unpack('<H',b[6:8])[0]; s.img=bytearray(s.load)+bytearray(b[0x70:]); s.img=s.img[:0x8000]; s.banks=[]; s.kit=0x52FC
    def p(s,bank,a,b): o=a if a<0x4000 else bank*0x4000+a-0x4000; s.img[o:o+len(b)]=b
    def host(s):
        s.p(0,0x01F0,bytes((0xEA,0x00,0x20,0xC9)))                              # bank select: the bank itself
        s.p(0,0x0080,bytes((0xE0,0xF0,0xCD,0xBA,0x17,0x3E,0x10,0xC3,0xCA,0x17)))   # init: keep the song number, reset the driver, queue "song"
        s.p(1,0x4117,bytes((0xF0,0xF0,0x6F,0x5F,0x16,0x00,0x62,0x29,0x29,0x29,0x19,0x11,0x6C,0x4F,0x19)))   # table lookup by the full song number
        for g,i in(('3',0x56),('6',0x5E),('4',0x5D)):                            # drum sounds of the PSG-only songs
            r=gba.rom(g); tb={'3':0x3BD750,'4':0x513494,'6':0x55E574}[g]; a=struct.unpack('<I',r[tb+4*(i-0x50):tb+4*(i-0x50)+4])[0]&0x1FFFFFF; z=a
            b=bytes(r[a:a+40]); b=b[:b.index(b'\0\0\0')].rstrip(b'\0\xc0')+b'\xc0'      # the GBA copies are padded with zeros
            assert len(b)<30
            s.p(1,s.kit,b); s.p(1,0x4898+2*(i-0x50),struct.pack('<H',s.kit)); s.kit+=len(b)
        return s
    def song(s,i,tr):
        n=sum(map(len,tr)); assert n<=0x4000,n
        if not s.banks or len(s.banks[-1])+n>0x4000: s.banks.append(bytearray())
        b=s.banks[-1]; bk=2+len(s.banks)-1; P=[]
        for t in tr: P.append(0x4000+len(b)); b.extend(t)
        s.p(1,0x4F6C+9*i,bytes((bk,))+b''.join(struct.pack('<H',x) for x in P))
    def write(s,path,n,title,author,cr):
        s.h[4]=n; s.h[5]=1
        for o,x in((0x10,title),(0x30,author),(0x50,cr)): s.h[o:o+32]=x.encode('latin1')[:31].ljust(32,b'\0')
        img=bytes(s.img[s.load:])+b''.join(bytes(b).ljust(0x4000,b'\0') for b in s.banks); open(path,'wb').write(bytes(s.h)+img); return len(img)+0x70
NAME={'3':'PPKP 3 in PPKP1&2 GBC style','4':'PPKP 4 in PPKP1&2 GBC style','5':'PPKP 5 in PPKP1&2 GBC style','6':'PPKP 6 in PPKP1&2 GBC style','7':'PPKP 7 in PPKP1&2 GBC style','D':'Pawa Poke Dash PPKP GBC style'}
YEAR={'3':'2001','4':'2002','5':'2003','6':'2003','7':'2004','D':'2006'}
def code(o): return [track(o.tr[c],o.end,o.loop,o.tempo,c) for c in('sq1','sq2','wave','noise')]
if __name__=='__main__':
    A=pickle.load(open('arr.pkl','rb')); G={}
    for o in A: G.setdefault(o.k,[]).append(o)
    for k,L in G.items():
        r=Rom(glob.glob('gbs2/*.gbs')[0]).host(); m=0
        for i,o in enumerate(L): tr=code(o); m=max(m,sum(map(len,tr))); r.song(i,tr)
        print(k,len(L),'songs',len(r.banks),'banks, largest song',m,'bytes, file',r.write('out_%s.gbs'%k,len(L),NAME[k],'Konami (arr. from the GBA game)','%s Konami'%YEAR[k]))
