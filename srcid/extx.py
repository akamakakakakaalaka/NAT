"""sample extraction for SPC, GSF, PSF, PSF2 files"""
import ctypes,zlib,struct,os,numpy as np
L=ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),'libadpcm.so'))
P=ctypes.c_void_p
def _ptr(a): return a.ctypes.data_as(P)
def vag(buf,nb):
    a=np.frombuffer(buf,np.uint8); out=np.empty(nb*28,np.float32)
    k=L.vag_decode(_ptr(a),nb,_ptr(out)); return out[:k]
def vag_scan(buf,minblocks=10,maxres=20000):
    a=np.frombuffer(bytes(buf),np.uint8); res=np.zeros(2*maxres,np.int32)
    n=L.vag_scan(_ptr(a),len(a),_ptr(res),maxres,minblocks)
    out=[]
    for i in range(n):
        s,nb=int(res[2*i]),int(res[2*i+1])
        x=vag(bytes(a[16*s:16*(s+nb)]),nb)
        if np.std(x)>2e-3 and np.mean(np.abs(np.diff(x)))/(np.std(x)+1e-9)<1.2: out.append((f'@{16*s:x}',x))
    return out
# ---------------- SPC
def spc(b):
    if len(b)<0x10180: return []
    ram=np.frombuffer(b[0x100:0x10100],np.uint8).copy(); dsp=b[0x10100:0x10180]
    d=dsp[0x5D]*256; out=[]; seen=set(); used={dsp[0x04+0x10*v] for v in range(8)}
    for i in range(256):
        o=d+4*i
        if o+4>65536: break
        st,lp=struct.unpack_from('<HH',ram.tobytes(),o)
        if st in seen or st<0x200 and i not in used: continue
        buf=np.empty(16*4000,np.float32); nb=ctypes.c_int(0)
        k=L.brr_decode(_ptr(ram),st,4000,_ptr(buf),ctypes.byref(nb))
        if nb.value<2 or nb.value>=4000: continue
        hdr=ram[st:st+9*nb.value:9]
        if (hdr>>4).max()>12 and i not in used: continue
        if not ram[st+9*(nb.value-1)]&1: continue
        x=buf[:k]
        if np.std(x)<2e-3: continue
        seen.add(st); out.append((f'src{i:02x}',x))
    return out
# ---------------- PSF container
def psf(b):
    if b[:3]!=b'PSF': return None
    ver=b[3]; rs,ps,crc=struct.unpack_from('<III',b,4)
    res=b[16:16+rs]; prog=zlib.decompress(b[16+rs:16+rs+ps]) if ps else b''
    tag=b[16+rs+ps:]; tags={}
    if tag[:5]==b'[TAG]':
        for l in tag[5:].decode('latin1').split('\n'):
            if '=' in l: k,v=l.split('=',1); tags[k.strip().lower()]=v.strip()
    return ver,res,prog,tags
# ---------------- GSF: merge ROM and scan MP2000 sample headers
def gsf_rom(prog,rom):
    if len(prog)<12: return
    entry,off,sz=struct.unpack_from('<III',prog,0); off&=0x1FFFFFF; data=prog[12:12+sz]
    if len(rom)<off+len(data): rom.extend(bytes(off+len(data)-len(rom)))
    rom[off:off+len(data)]=data
def mp2000(rom):
    r=bytes(rom); n=len(r); out=[]; a=np.frombuffer(r[:n//4*4],'<u4')
    idx=np.nonzero((a==0)|(a==0x40000000))[0]
    idx=idx[idx+4<len(a)]
    fr=a[idx+1]; lp=a[idx+2]; sz=a[idx+3]
    ok=(fr>=1000*1024)&(fr<=65535*1024)&(sz>=32)&(sz<=0x400000)&(lp<=sz)&(idx*4+16+sz<=n)&((fr%1024==0)|(fr>4000*1024))
    for i in idx[ok]:
        s=int(a[i+3]); d=np.frombuffer(r[i*4+16:i*4+16+s],np.int8).astype(np.float32)/128
        if np.std(d)>4e-3 and np.mean(np.abs(np.diff(d)))/(np.std(d)+1e-9)<1.0: out.append((f'mp@{i*4:x}',d))
    return out
# ---------------- PSF2 virtual filesystem
def psf2_files(res):
    files={}
    def walk(off,path):
        n=struct.unpack_from('<I',res,off)[0]
        for i in range(n):
            e=off+4+48*i; name=res[e:e+36].split(b'\0')[0].decode('latin1'); o,us,bs=struct.unpack_from('<III',res,e+36)
            if us==0 and bs==0: walk(o,path+name+'/'); continue
            nbk=(us+bs-1)//bs; sizes=struct.unpack_from(f'<{nbk}I',res,o); p=o+4*nbk; data=bytearray()
            for s in sizes: data+=zlib.decompress(res[p:p+s]); p+=s
            files[path+name]=bytes(data)
    walk(0,''); return files
# ---------------- USF (N64): libultra ALBank ctl + tbl, VADPCM
def usf_rom(res,rom):
    if len(res)<8 or res[:4]!=b'SR64': return
    p=4; ln=struct.unpack_from('<I',res,p)[0]; p+=4
    while ln and p+4<=len(res):
        st=struct.unpack_from('<I',res,p)[0]; p+=4; d=res[p:p+ln]; p+=ln
        if len(rom)<st+len(d): rom.extend(bytes(st+len(d)-len(rom)))
        rom[st:st+len(d)]=d
        if p+4>len(res): break
        ln=struct.unpack_from('<I',res,p)[0]; p+=4
def _be(fmt,b,o): return struct.unpack_from('>'+fmt,b,o)
def alctl_waves(rom,c):
    """parse an ALBankFile at c -> list of (base,len,type,book(np int16)|None)"""
    n=len(rom); nb=_be('h',rom,c+2)[0]
    if not 0<nb<=64: return None
    waves={}
    def ok(o): return 0<o<0x400000 and c+o+4<=n
    for bi in range(nb):
        bo=_be('i',rom,c+4+4*bi)[0]
        if not ok(bo): return None
        ic=_be('h',rom,c+bo)[0]
        if not 0<=ic<=128: return None
        perc=_be('i',rom,c+bo+8)[0]
        insts=[_be('i',rom,c+bo+12+4*i)[0] for i in range(ic)]+([perc] if perc else [])
        for io in insts:
            if io==0: continue
            if not ok(io): return None
            sc=_be('h',rom,c+io+14)[0]
            if not 0<=sc<=128: return None
            for s in range(sc):
                so=_be('i',rom,c+io+16+4*s)[0]
                if not ok(so): return None
                wo=_be('i',rom,c+so+8)[0]
                if not ok(wo): return None
                base,ln,typ=_be('iiB',rom,c+wo)
                if typ>1 or ln<=0 or ln>0x200000 or base<0: return None
                book=None
                if typ==0:
                    bko=_be('i',rom,c+wo+16)[0]
                    if not ok(bko): return None
                    order,npred=_be('ii',rom,c+bko)
                    if order!=2 or not 0<npred<=8: return None
                    book=np.array(_be(f'{16*npred}h',rom,c+bko+8),np.int16)
                waves[(base,ln)]=(base,ln,typ,book)
    return list(waves.values())
def _vad(buf,book):
    a=np.frombuffer(bytes(buf),np.uint8); nf=len(a)//9; out=np.empty(nf*16,np.float32)
    k=L.vadpcm_decode(_ptr(a),nf,_ptr(np.ascontiguousarray(book)),len(book)//16,_ptr(out)); return out[:k]
def _plaus(x):
    if len(x)<32 or np.std(x)<1e-3: return 0
    clip=np.mean(np.abs(x)>0.98); r=np.mean(np.abs(np.diff(x)))/(np.std(x)+1e-9)
    return (clip<0.01)*(r<0.9)
def usf(rom):
    r=bytes(rom); n=len(r); out=[]; seen=set()
    a=np.frombuffer(r[:n//2*2],'>u2'); cand=np.nonzero(a==0x4231)[0]*2
    present=np.frombuffer(r,np.uint8)!=0
    for c in cand:
        try: W=alctl_waves(r,int(c))
        except Exception: W=None
        if not W: continue
        W=sorted(W); adp=[w for w in W if w[2]==0][:12]
        # brute force the tbl base: header bytes of the first frames must be valid for every probe wave
        span=max(w[0]+w[1] for w in W)
        pos=np.arange(0,max(1,n-span))
        mask=np.ones(len(pos),bool)
        probes=adp[:8] or W[:4]
        u8=np.frombuffer(r,np.uint8)
        for (b,l,t,bk) in probes:
            if t!=0: continue
            npred=len(bk)//16
            for f in range(min(4,l//9)):
                h=u8[pos+b+9*f]; mask&=((h&15)<npred)&((h>>4)<=12)
            mask&=present[pos+b]|present[np.minimum(pos+b+8,n-1)]
            if not mask.any(): break
        bases=np.nonzero(mask)[0]
        best=None
        for tb in bases[:400]:
            sc=0
            for (b,l,t,bk) in probes[:6]:
                d=r[tb+b:tb+b+min(l,9*64)]
                x=_vad(d,bk) if t==0 else np.frombuffer(d[:len(d)//2*2],'>i2').astype(np.float32)/32768
                sc+=_plaus(x)
            if best is None or sc>best[0]: best=(sc,int(tb))
        if not best or best[0]<max(1,len(probes[:6])*0.6): continue
        tb=best[1]
        for (b,l,t,bk) in W:
            key=(tb+b,l)
            if key in seen or tb+b+l>n: continue
            seen.add(key); d=r[tb+b:tb+b+l]
            x=_vad(d,bk) if t==0 else np.frombuffer(d[:len(d)//2*2],'>i2').astype(np.float32)/32768
            if np.std(x)>2e-3: out.append((f'ctl{c:x}@{tb+b:x}',x))
    return out
def n64_books(buf):
    """find ADPCM codebooks: be32 order=2, be32 npred 1..8, then npred*16 s16"""
    r=bytes(buf); a=np.frombuffer(r[:len(r)//4*4],'>u4'); out={}
    for al in range(0,4,4):
        idx=np.nonzero(a==2)[0]
        idx=idx[idx+1<len(a)]; npv=a[idx+1]; idx=idx[(npv>=1)&(npv<=8)]
        for i in idx:
            npred=int(a[i+1]); o=i*4+8
            if o+32*npred>len(r): continue
            bk=np.frombuffer(r[o:o+32*npred],'>i2').astype(np.int16)
            if not bk.any(): continue
            m=bk.reshape(npred,2,8)
            # row structure: first coefficient magnitudes typical of 2nd-order predictors
            if np.any(np.abs(m[:,1,0])>8192) or np.any(np.abs(m[:,0,0])>8192) or np.all(m[:,1,0]==0): continue
            key=bk.tobytes()
            if key not in out: out[key]=(npred,np.pad(bk,(0,128-len(bk))))
    return list(out.values())
def n64_samples(rom,extra=b'',chunk=24,maxbooks=600,books=None):
    r=bytes(rom); u=np.frombuffer(r,np.uint8)
    books=books if books is not None else n64_books(r)+n64_books(extra)
    seen=set(); books=[b for b in books if not (b[1].tobytes() in seen or seen.add(b[1].tobytes()))][:maxbooks]
    if not books: return []
    B=np.ascontiguousarray(np.stack([b[1] for b in books]).astype(np.int16)); NP=np.array([b[0] for b in books],np.int32)
    res=np.zeros(2*20000,np.int32); nr=L.vadpcm_runs(_ptr(u),len(u),32,_ptr(res),20000)
    out=[]; sc=np.zeros(len(books),np.float32)
    for i in range(nr):
        p,nf=int(res[2*i]),int(res[2*i+1])
        # per chunk best book
        lab=[]
        for c in range(0,nf,chunk):
            m=min(chunk,nf-c)
            if m<8: lab.append(lab[-1] if lab else -1); continue
            seg=np.ascontiguousarray(u[p+9*c:p+9*(c+m)])
            L.vadpcm_score(_ptr(seg),m,_ptr(B),_ptr(NP),len(books),_ptr(sc))
            j=int(sc.argmin()); cur=lab[-1] if lab else -1
            if cur>=0 and sc[cur]<0.8 and sc[cur]<=sc[j]*1.5+0.03: lab.append(cur)
            else: lab.append(j if sc[j]<0.8 else -1)
        # merge equal labels into samples
        s=0
        for k in range(1,len(lab)+1):
            if k==len(lab) or lab[k]!=lab[s]:
                if lab[s]>=0 and (k-s)*chunk>=32:
                    a_=p+9*s*chunk; b_=p+9*min(nf,k*chunk)
                    x=_vad(r[a_:b_],B[lab[s]][:16*NP[lab[s]]])
                    if np.std(x)>2e-3: out.append((f'n64@{a_:x}',x))
                s=k
    return out
def swap32(b,al=0):
    b=bytes(b)[al:]; n=len(b)//4*4
    return np.frombuffer(b[:n],'<u4').byteswap().tobytes()
def usf_samples(rom,extra):
    r=swap32(rom); ex=b''.join(swap32(extra,a) for a in range(4))
    return n64_samples(r,ex)
# ---------------- DS: SWAR wave archives
def _f32(n): return np.empty(n,np.float32)
def ima(b):
    a=np.frombuffer(bytes(b),np.uint8); out=_f32(2*len(a)); k=L.ima_decode(_ptr(a),len(a),_ptr(out)); return out[:k]
def swar_all(buf):
    r=bytes(buf); out=[]; p=r.find(b'SWAR')
    while p>=0:
        try:
            if r[p+4:p+6]==b'\xff\xfe' and r[p+16:p+20]==b'DATA':
                n=struct.unpack_from('<I',r,p+56)[0]
                if 0<n<4096:
                    offs=struct.unpack_from(f'<{n}I',r,p+60)
                    for i,o in enumerate(offs):
                        q=p+o
                        if q+12>len(r): continue
                        typ,lp,rate,tm,lo=struct.unpack_from('<BBHHH',r,q); nl=struct.unpack_from('<I',r,q+8)[0]
                        ln=(lo+nl)*4; d=r[q+12:q+12+ln]
                        if typ>2 or ln<64 or len(d)<ln: continue
                        x=s8(d) if typ==0 else (np.frombuffer(d[:ln//2*2],'<i2').astype(np.float32)/32768 if typ==1 else ima(d))
                        if np.std(x)>2e-3: out.append((f'swar@{p:x}#{i}',np.asarray(x,np.float32)))
        except Exception: pass
        p=r.find(b'SWAR',p+4)
    return out
def nds_rom(prog,rom):
    if len(prog)<8: return
    off,sz=struct.unpack_from('<II',prog,0); d=prog[8:8+sz]
    if len(rom)<off+len(d): rom.extend(bytes(off+len(d)-len(rom)))
    rom[off:off+len(d)]=d
# ---------------- 3DS: CWAV
def dsp(d,n,coef,h1=0,h2=0):
    a=np.frombuffer(bytes(d),np.uint8); out=_f32(n+16)
    n=min(n,len(a)//8*14); k=L.dsp_decode(_ptr(a),n,_ptr(np.ascontiguousarray(coef,np.int16)),int(h1),int(h2),_ptr(out)); return out[:k]
def cwav_all(buf):
    r=bytes(buf); out=[]; p=r.find(b'CWAV')
    while p>=0:
        try:
            if r[p+4:p+6]==b'\xff\xfe':
                nb=struct.unpack_from('<H',r,p+16)[0]; blocks={}
                for i in range(min(nb,4)):
                    t,_,o,s=struct.unpack_from('<HHII',r,p+20+12*i); blocks[t]=p+o
                inf,dat=blocks.get(0x7000),blocks.get(0x7001)
                if inf and dat and r[inf:inf+4]==b'INFO':
                    enc,lp,_,rate,ls,le=struct.unpack_from('<BBHIII',r,inf+8)
                    rt=inf+0x1C; nch=struct.unpack_from('<I',r,rt)[0]
                    if 0<nch<=8:
                        _,_,co=struct.unpack_from('<HHi',r,rt+4); ci=rt+co
                        _,_,so=struct.unpack_from('<HHi',r,ci); _,_,ao=struct.unpack_from('<HHi',r,ci+8)
                        sd=dat+8+so; n=le
                        if enc==0: x=s8(r[sd:sd+n])
                        elif enc==1: x=np.frombuffer(r[sd:sd+2*n],'<i2').astype(np.float32)/32768
                        elif enc==2:
                            ai=ci+ao; coef=np.frombuffer(r[ai:ai+32],'<i2'); h1,h2=struct.unpack_from('<hh',r,ai+34)
                            x=dsp(r[sd:sd+(n+13)//14*8],n,coef,h1,h2)
                        else: x=ima(r[sd:sd+n//2+4])
                        if len(x)>=64 and np.std(x)>2e-3: out.append((f'cwav@{p:x}',np.asarray(x,np.float32)))
        except Exception: pass
        p=r.find(b'CWAV',p+4)
    return out
# ---------------- GameCube streams / dsp
def dtk(b):
    a=np.frombuffer(bytes(b),np.uint8); nf=len(a)//32; out=_f32(nf*28); k=L.dtk_decode(_ptr(a),nf,_ptr(out)); return out[:k]
def dspfile(b):
    n,nn,rate=struct.unpack_from('>III',b,0); coef=np.frombuffer(b[0x1C:0x3C],'>i2').astype(np.int16)
    return dsp(b[0x60:],n,coef),rate
# ---------------- PC Engine DDA
def dda(b,minlen=512):
    a=np.frombuffer(bytes(b),np.uint8); res=np.zeros(2*4000,np.int32); n=L.dda_runs(_ptr(a),len(a),minlen,_ptr(res),4000)
    return [(f'dda@{int(res[2*i]):x}',(a[res[2*i]:res[2*i]+res[2*i+1]].astype(np.float32)-15.5)/16) for i in range(n)]
# ---------------- isolate notes/hits in mixed streams
def isolated(x,sr,maxdur=3.0,gap=0.06,floor_db=-38):
    x=np.asarray(x,np.float32)
    if len(x)<sr*0.1: return []
    h=max(1,int(sr*0.005)); e=np.sqrt(np.convolve(x[:len(x)//h*h].reshape(-1,h).astype(np.float64)**2 .mean(1) if False else (x[:len(x)//h*h].reshape(-1,h)**2).mean(1),np.ones(1),'same'))
    pk=e.max()+1e-9; q=e<pk*10**(floor_db/20); g=int(gap*sr/h); out=[]; i=0; n=len(e)
    while i<n:
        if q[i]:
            j=i
            while j<n and q[j]: j+=1
            if j-i>=g and j<n:
                k=j
                while k<n and not (q[k] and all(q[k:min(n,k+g)])): k+=1
                seg=x[j*h:min(k*h,j*h+int(maxdur*sr))]
                if len(seg)>=sr*0.05: out.append(seg)
                i=k; continue
            i=j
        else: i+=1
    return out
def usf_sections(res,rom,state):
    """USF reserved: [SR64 (len,start,data)* 0] [SR64 (len,start,data)* 0]  -> ROM image, save-state image"""
    p=0; n=len(res)
    def chunks(p,buf):
        ln=struct.unpack_from('<I',res,p)[0]; p+=4
        while ln and p+4<=n:
            st=struct.unpack_from('<I',res,p)[0]; p+=4; d=res[p:p+ln]; p+=ln
            if len(buf)<st+len(d): buf.extend(bytes(st+len(d)-len(buf)))
            buf[st:st+len(d)]=d
            if p+4>n: return p
            ln=struct.unpack_from('<I',res,p)[0]; p+=4
        return p
    if p+4<=n and res[p:p+4]==b'SR64': p=chunks(p+4,rom)
    elif p+4<=n: p+=4
    if p+4<=n and res[p:p+4]==b'SR64': p=chunks(p+4,state)
