"""VGM sample extraction: every PCM/ADPCM sample a VGM file carries, decoded to float arrays."""
import struct, gzip, numpy as np, collections
u32=lambda b,o: struct.unpack_from('<I',b,o)[0]
# command lengths (bytes after the opcode) for skipping
def cmdlen(c):
    if c in (0x4F,0x50): return 1
    if 0x51<=c<=0x5F: return 2
    if c==0x61: return 2
    if c in (0x62,0x63,0x66): return 0
    if 0x70<=c<=0x8F: return 0
    if 0x30<=c<=0x3F: return 1
    if 0x40<=c<=0x4E: return 2
    if 0xA0<=c<=0xBF: return 2
    if 0xC0<=c<=0xDF: return 3
    if 0xE0<=c<=0xFF: return 4
    if c==0x90 or c==0x91: return 4
    if c==0x92: return 5
    if c==0x93: return 10
    if c==0x94: return 1
    if c==0x95: return 4
    return 0
def parse(b):
    if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
    if b[:4]!=b'Vgm ': raise ValueError('not vgm')
    ver=u32(b,8); off=0x40 if ver<0x150 else 0x34+u32(b,0x34)
    if off==0x34: off=0x40
    hdr=b[:max(0x40,off)]
    gd3=u32(b,0x14); tags={}
    if gd3:
        g=0x14+gd3
        if b[g:g+4]==b'Gd3 ':
            s=b[g+12:g+12+u32(b,g+8)].decode('utf-16-le','replace').split('\0')
            keys=['title','title_j','game','game_j','system','system_j','author','author_j','date','ripper','notes']
            tags={k:v for k,v in zip(keys,s)}
    tables={}; blocks=[]; writes=collections.defaultdict(list); ramw=collections.defaultdict(list); e0=[]; streams=[]; pwm=[]; t=0
    p=off; n=len(b); end=0x04+u32(b,4) if u32(b,4) else n
    while p<min(n,end):
        c=b[p]
        if c==0x66: break
        if c==0x67:
            tt=b[p+2]; sz=u32(b,p+3)&0x7FFFFFFF; d=b[p+7:p+7+sz]
            if tt<0x40: blocks.append(('stream',tt,d))
            elif tt<0x7F: blocks.append(('cstream',tt,d))
            elif tt==0x7F: tables[d[0]]=d
            elif tt<0xC0:
                rs,st=u32(d,0),u32(d,4); blocks.append(('rom',tt,st,d[8:],rs))
            elif tt<0xE0:
                st=struct.unpack_from('<H',d,0)[0]; ramw[tt].append((st,d[2:]))
            else:
                st=u32(d,0); ramw[tt].append((st,d[4:]))
            p+=7+sz; continue
        if c==0x61: t+=struct.unpack_from('<H',b,p+1)[0]
        elif c==0x62: t+=735
        elif c==0x63: t+=882
        elif 0x70<=c<=0x7F: t+=(c&15)+1
        elif 0x80<=c<=0x8F: t+=c&15
        if c==0xE0: e0.append(u32(b,p+1))
        elif c==0x93: streams.append(struct.unpack_from('<BIBI',b,p+1))
        elif c==0x95: streams.append(('fast',)+struct.unpack_from('<BHB',b,p+1))
        elif c==0xB2: pwm.append((t,b[p+1]>>4,((b[p+1]&15)<<8)|b[p+2]))
        elif 0x51<=c<=0x5F or 0xA0<=c<=0xBF or c in (0x4F,0x50):
            if c in (0x4F,0x50): pass
            else: writes[c].append((b[p+1],b[p+2],t))
        elif 0xC0<=c<=0xC8:
            writes[c].append((b[p+1]|b[p+2]<<8,b[p+3],t))
        elif 0xD0<=c<=0xD6:
            writes[c].append(((b[p+1],b[p+2]),b[p+3],t))
        p+=1+cmdlen(c)
    blocks=[('stream',x[1]-0x40,decomp(x[2],tables)) if x[0]=='cstream' else x for x in blocks]
    blocks=[x for x in blocks if x[0]!='stream' or x[2] is not None]
    return dict(hdr=hdr,ver=ver,tags=tags,blocks=blocks,writes=writes,ramw=ramw,e0=e0,streams=streams,pwm=pwm)
def decomp(d,tables):
    try:
        ct=d[0]; size=u32(d,1); bd,bc,sub=d[5],d[6],d[7]; add=struct.unpack_from('<H',d,8)[0]; src=d[10:]
        tab=None
        if (ct==0 and sub==2) or ct==1:
            t=tables.get(ct)
            if t is None: return None
            tb=t[2]; cnt=struct.unpack_from('<H',t,4)[0]; w=(tb+7)//8
            tab=[int.from_bytes(t[6+i*w:6+i*w+w],'little') for i in range(cnt)]
        ob=(bd+7)//8; n=size//ob
        bits=np.unpackbits(np.frombuffer(src,np.uint8))[:n*bc]
        n=len(bits)//bc; bits=bits[:n*bc].reshape(n,bc).astype(np.int64)
        iv=(bits*(1<<np.arange(bc-1,-1,-1))).sum(1)
        if ct==0:
            if sub==0: ov=iv+add
            elif sub==1: ov=(iv<<(bd-bc))+add
            else: ov=np.array(tab)[iv]
        else:
            ov=(add+np.cumsum(np.array(tab)[iv]))
        ov=ov&((1<<(8*ob))-1)
        return (ov.astype('<u2' if ob==2 else np.uint8)).tobytes()
    except Exception: return None
# ---------------------------------------------------------------- decoders
def adpcma(d):            # YM2610 ADPCM-A
    steps=[16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552]
    adj=[-1,-1,-1,-1,2,5,7,9]; acc=0; si=0; out=np.empty(len(d)*2)
    k=0
    for byte in d:
        for nib in (byte>>4,byte&15):
            st=steps[si]; delta=(2*(nib&7)+1)*st//8
            acc=acc-delta if nib&8 else acc+delta; acc&=0xFFF
            if acc&0x800: acc|=~0xFFF
            si=min(48,max(0,si+adj[nib&7])); out[k]=acc/2048; k+=1
            acc&=0xFFF
            if acc&0x800: acc-=0x1000
    return out
def deltat(d):            # Y8950 / YM2608 / YM2610 ADPCM-B
    tab=[57,57,57,57,77,102,128,153]; x=0; st=127; out=np.empty(len(d)*2); k=0
    for byte in d:
        for nib in (byte>>4,byte&15):
            dd=((nib&7)*2+1)*st//8
            x=x-dd if nib&8 else x+dd; x=max(-32768,min(32767,x))
            st=max(127,min(24576,st*tab[nib&7]//64)); out[k]=x/32768; k+=1
    return out
def oki(d):               # OKIM6295 / MSM6258
    steps=[int(16*(1.1**i)) for i in range(49)]
    adj=[-1,-1,-1,-1,2,4,6,8]; s=0; si=0; out=np.empty(len(d)*2); k=0
    for byte in d:
        for nib in (byte>>4,byte&15):
            st=steps[si]; diff=st//8
            if nib&1: diff+=st//4
            if nib&2: diff+=st//2
            if nib&4: diff+=st
            s=s-diff if nib&8 else s+diff; s=max(-2048,min(2047,s)); si=min(48,max(0,si+adj[nib&7])); out[k]=s/2048; k+=1
    return out
def dpcm(d):
    lv=64; out=[]
    for byte in d:
        for i in range(8):
            if (byte>>i)&1:
                if lv<=125: lv+=2
            elif lv>=2: lv-=2
            out.append(lv)
    a=np.array(out,float); return (a-a.mean())/64
def u8(d): return (np.frombuffer(bytes(d),np.uint8).astype(float)-128)/128
def s8(d): return np.frombuffer(bytes(d),np.int8).astype(float)/128
def signmag(d):
    a=np.frombuffer(bytes(d),np.uint8).astype(int); v=np.where(a&0x80,a&0x7F,-(a&0x7F)); return v/128
def rough(x): return float(np.mean(np.abs(np.diff(x))))/(float(np.std(x))+1e-9)
def split_silence(x,thr=0.012,run=48,minlen=128):
    """split a long sample stream at runs of near-silence / constant value"""
    q=np.abs(np.diff(x,prepend=x[:1]))<1e-9
    q|=np.abs(x-np.median(x))<thr
    segs=[]; i=0; n=len(x)
    # find silent runs
    cs=np.r_[0,np.cumsum(q)]
    starts=[]; s=None; k=0
    while k<n:
        if q[k]:
            j=k
            while j<n and q[j]: j+=1
            if j-k>=run:
                if s is not None and k-s>=minlen: segs.append((s,k))
                s=None
            k=j
        else:
            if s is None: s=k
            k+=1
    if s is not None and n-s>=minlen: segs.append((s,n))
    return [x[a:b] for a,b in segs]
def best_linear(d):
    if len(d)<256: return []
    cands=[u8(d),s8(d)]
    x=min(cands,key=rough)
    return split_silence(x)
def segments_by_starts(x,starts,minlen=64):
    st=sorted({s for s in starts if 0<=s<len(x)})
    out=[]
    for a,b in zip(st,st[1:]+[len(x)]):
        seg=x[a:b]
        # stop at a long silent tail
        if len(seg)>=minlen: out.append(seg)
    return out
# ---------------------------------------------------------------- per chip
def extract(b):
    v=parse(b); out=[]; hdr=v['hdr']
    clk=lambda o: u32(hdr,o) if len(hdr)>=o+4 else 0
    # YM2612 DAC stream (type 0x00)
    s0=[d for k,tt,d in [x[:3] for x in v['blocks'] if x[0]=='stream'] if tt==0]
    if s0:
        cat=b''.join(s0); x=u8(cat); starts={0}; acc=0
        for d in s0: starts.add(acc); acc+=len(d)
        starts|=set(v['e0'])
        for st in v['streams']:
            if st[0]!='fast': starts.add(st[2])
        for seg in segments_by_starts(x,starts):
            out+=[('ym2612',s) for s in split_silence(seg,run=96)] or [('ym2612',seg)]
    # RF5C68 / RF5C164 (Sega CD, FM Towns): stream blocks 0x01/0x02, RAM writes 0xC0/0xC1
    for tt in (1,2):
        ds=[x[2] for x in v['blocks'] if x[0]=='stream' and x[1]==tt]
        if ds: out+=[('rf5c',s) for s in split_rf(b''.join(ds))]
    for tt in (0xC0,0xC1):
        if v['ramw'][tt]:
            ram=bytearray(0x10000)
            seen=set()
            for st,d in v['ramw'][tt]:
                ram[st:st+len(d)]=d[:0x10000-st]
                key=(st,len(d),hash(bytes(d[:64])))
                if key in seen: continue
                seen.add(key); out+=[('rf5c',s) for s in split_rf(d)]
    # NES DPCM: RAM writes 0xC2 or block 0x07, sample addresses from $4012/$4013
    ram=bytearray(0x10000); has=False
    for st,d in v['ramw'][0xC2]: ram[st:st+len(d)]=d[:0x10000-st]; has=True
    for x in v['blocks']:
        if x[0]=='stream' and x[1]==7: ram[0xC000:0xC000+len(x[2])]=x[2][:0x4000]; has=True
    if has:
        addr=None; pairs=set()
        for a,d,t in v['writes'][0xB4]:
            if a==0x12: addr=0xC000+d*64
            if a==0x13 and addr is not None: pairs.add((addr,d*16+1))
        for a,l in sorted(pairs): out.append(('dpcm',dpcm(ram[a:a+l])))
    # ROM / RAM images by type
    roms=collections.defaultdict(lambda: bytearray())
    for x in v['blocks']:
        if x[0]=='rom':
            _,tt,st,d,rs=x; r=roms[tt]
            if len(r)<st+len(d): r.extend(bytes(st+len(d)-len(r)))
            r[st:st+len(d)]=d
    for tt,lst in v['ramw'].items():
        if tt>=0xE0:
            r=roms[tt]
            for st,d in lst:
                if len(r)<st+len(d): r.extend(bytes(st+len(d)-len(r)))
                r[st:st+len(d)]=d
    # YM2610 ADPCM-A (0x82) / ADPCM-B (0x83) from register writes (port 1 = 0x59, port 0 = 0x58)
    if 0x82 in roms:
        R=roms[0x82]; reg={}; pairs=set()
        for a,d,t in v['writes'][0x59]+v['writes'][0xA9]:
            reg[a]=d
            chs=[a-0x28] if 0x28<=a<=0x2D else ([c for c in range(6) if d>>c&1] if a==0 and not d&0x80 else [])
            for ch in chs:
                s=(reg.get(0x18+ch,0)<<8|reg.get(0x10+ch,0))<<8; e=((reg.get(0x28+ch,0)<<8|reg.get(0x20+ch,0))<<8)+0xFF
                if e>s and e-s<0x100000: pairs.add((s,e))
        for s,e in sorted(pairs): out.append(('adpcma',adpcma(R[s:e+1])))
    for tt,port in ((0x83,(0x58,0xA8)),(0x81,(0x57,0xA7)),(0x88,(0x5C,0xAC))):
        if tt in roms:
            R=roms[tt]; reg={}; pairs=set(); unit=256 if tt==0x83 else 32
            for c in port:
                for a,d,t in v['writes'][c]:
                    base=0x10 if tt==0x83 else (0x00 if tt==0x81 else 0x07)
                    reg[a]=d
                    if tt==0x83 and a==0x15 or tt==0x81 and a==0x05 or tt==0x88 and a==0x0C:
                        if tt==0x83: s=(reg.get(0x13,0)<<8|reg.get(0x12,0))*256; e=(reg.get(0x15,0)<<8|reg.get(0x14,0))*256+255
                        elif tt==0x81: s=(reg.get(0x03,0)<<8|reg.get(0x02,0))*unit; e=(reg.get(0x05,0)<<8|reg.get(0x04,0))*unit+unit-1
                        else: s=(reg.get(0x0A,0)<<8|reg.get(0x09,0))*32; e=(reg.get(0x0C,0)<<8|reg.get(0x0B,0))*32+31
                        if e>s: pairs.add((s,e))
            for s,e in sorted(pairs): out.append(('deltat',deltat(R[s:e+1])))
    # OKIM6295 (0x8B): sample table at the start of each 256 KB bank
    if 0x8B in roms:
        R=bytes(roms[0x8B])
        for bank in range(0,max(1,len(R)),0x40000):
            for i in range(1,128):
                o=bank+i*8
                if o+8>len(R): break
                s=int.from_bytes(R[o:o+3],'big')&0x3FFFF; e=int.from_bytes(R[o+3:o+6],'big')&0x3FFFF
                if 0x400<=s<e<=0x40000 and e-s<0x40000: out.append(('oki',oki(R[bank+s:bank+e+1])))
    # OKIM6258 (X68000, stream block 0x04)
    for x in v['blocks']:
        if x[0]=='stream' and x[1]==4: out+=[('msm6258',s) for s in split_silence(oki(x[2]))]
    # YMF278B (OPL4): wave headers (ROM 0x84 at 0, RAM 0x87)
    for tt in (0x84,0x87):
        if tt in roms: out+=[('opl4',s) for s in opl4(bytes(roms[tt]),tt)]
    # 32X PWM data blocks (stream type 0x03, 16-bit words, 12 bits used)
    ds=[x[2] for x in v['blocks'] if x[0]=='stream' and x[1]==3]
    if ds:
        cat=b''.join(ds); w=np.frombuffer(cat[:len(cat)//2*2],'<u2').astype(float); w=w if w.max()<4096 else (w/16)
        x=(w-np.median(w))/2048; starts={0}; acc=0
        for d in ds: starts.add(acc//2); acc+=len(d)
        for st in v['streams']:
            if st[0]!='fast': starts.add(st[2]//2)
        for seg in segments_by_starts(x,starts):
            out+=[('pwm',q) for q in split_silence(seg,thr=0.004,run=96)] or [('pwm',seg)]
    # 32X PWM
    if v['pwm']: out+=[('pwm',s) for s in pwm_stream(v['pwm'])]
    # everything else: linear PCM, split on silence
    for tt,R in roms.items():
        if tt in (0x82,0x83,0x81,0x88,0x8B,0x84,0x87): continue
        out+=[('rom%02x'%tt,s) for s in best_linear(R)]
    return out,v['tags']
def split_rf(d):
    d=bytes(d); parts=[p for p in d.split(b'\xff') if len(p)>=128]
    res=[]
    for p in parts: res+=split_silence(signmag(p)) or []
    return res
def opl4(R,tt):
    res=[]; base=0 if tt==0x84 else 0
    nh=384 if tt==0x84 else 128
    for i in range(nh):
        o=base+i*12
        if o+12>len(R): break
        h=R[o:o+12]; fmt=h[0]>>6; st=((h[0]&0x3F)<<16)|(h[1]<<8)|h[2]; end=((h[5]<<8)|h[6])^0xFFFF
        if fmt==3 or end<32 or st>=len(R): continue
        if tt==0x87: st-=0x200000 if st>=0x200000 else 0
        if fmt==0: d=s8(R[st:st+end+1])
        elif fmt==2: d=np.frombuffer(R[st:st+2*(end+1)][:2*(end+1)//2*2],'>i2').astype(float)/32768
        else:
            raw=np.frombuffer(R[st:st+(end+1)*3//2+3],np.uint8).astype(int); n=len(raw)//3
            a=raw[:3*n].reshape(-1,3); s1=(a[:,0]<<4)|(a[:,1]>>4); s2=(a[:,2]<<4)|(a[:,1]&15)
            d=np.stack([s1,s2],1).ravel(); d=np.where(d&0x800,d-0x1000,d)/2048.
        if len(d)>=64 and np.std(d)>1e-3: res.append(d)
    return res
def pwm_stream(ev):
    if not ev: return []
    # registers 3/4/5 = left / right / mono width (12-bit); reconstruct per write order
    vals=[d for t,r,d in ev if r in (3,5)] or [d for t,r,d in ev if r==4]
    x=np.array(vals,float)
    if len(x)<256: return []
    x=(x-np.median(x))/max(1,np.percentile(np.abs(x-np.median(x)),99.9))
    return split_silence(x,thr=0.01,run=256,minlen=256)[:400]
