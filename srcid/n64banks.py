"""Exact N64 sample-bank parsing for banks resident in ROM (unrelocated offsets) and in RAM (relocated pointers)."""
import struct,collections,numpy as np,sys
sys.path.insert(0,__import__('os').environ.get('SRCID_DIR','.'))
import extx
from n64survey import books_at
W=lambda b,o: struct.unpack_from('>I',b,o)[0] if 0<=o<=len(b)-4 else None
def book_arr(buf,o,npred): return np.ascontiguousarray(np.frombuffer(buf[o+8:o+8+32*npred],'>i2').astype(np.int16))
def descriptor(buf,h,bs,B):
    """sample descriptor whose book field at h holds B-bs; returns (layout, addr, size, loopoff) or None"""
    out=[]
    # EAD Zelda-era (OoT/MM/...): [codec:4 medium:2 ... size:24][addr][loop][book]
    s=h-12
    if s>=0:
        w0,addr,lp=W(buf,s),W(buf,s+4),W(buf,s+8); size=w0&0xFFFFFF; codec=w0>>28
        if codec<=5 and 0<size<0x400000 and lp is not None and 0<lp<0x400000 and lp+bs<len(buf): out.append(('ead64',addr,size,lp,codec))
    # EAD SM64-era: [u8 unused,u8 loaded,..][addr][loop][book][size]
        sz=W(buf,h+4)
        if buf[s]<=1 and buf[s+1]<=1 and sz and 0<sz<0x400000 and lp is not None and 0<lp<0x400000: out.append(('sm64',addr,sz,lp,0))
    # Paper Mario BK instrument: [base][len][loopPred][loopStart][loopEnd][loopCount][predictor][u16 bookSize][u16 keyBase]
    s=h-0x18
    if s>=0:
        base,ln=W(buf,s),W(buf,s+4); bsz=W(buf,h+4)
        if bsz is not None and ln and 0<ln<0x400000 and (bsz>>16) in (32,64,96,128,160,192,224,256):
            out.append(('pmario',base,ln,None,0))
    # libultra ALWaveTable unrelocated: [base][len][type,flags,pad][loop][book]
    s=h-16
    if s>=0:
        base,ln=W(buf,s),W(buf,s+4); typ=buf[s+8]; lp=W(buf,s+12)
        if typ in (0,1) and 0<ln<0x400000 and lp is not None and (lp==0 and buf[s+9]<=1 and buf[s+10]==0 and buf[s+11]==0 and base%2==0 or lp and lp<0x2000000 and 0<=lp+bs<len(buf)): out.append(('libultra',base,ln,lp,typ))
    return out
def rom_banks(buf,win=1024,minvotes=3):
    bks=books_at(buf); n=len(buf)
    if not bks: return []
    a=np.frombuffer(buf[:n//4*4],'>u4')
    votes=collections.Counter(); cand={}
    for B,npred in bks:
        lo=max(0,(B-win)//4); hi=min(len(a),(B+win)//4)
        v=a[lo:hi].astype(np.int64); ok=(v>0)&(v<=B)&(v<0x400000)
        for k in np.nonzero(ok)[0]:
            bs=int(B-v[k]); votes[bs]+=1; cand.setdefault(bs,[]).append((int((lo+k)*4),B,npred))
    banks=[bs for bs,c in votes.items() if c>=minvotes]
    samples={}
    for bs in sorted(banks,key=lambda b:-votes[b]):
        for h,B,npred in cand[bs]:
            for lay,addr,size,lp,codec in descriptor(buf,h,bs,B):
                key=(lay,bs,addr,size)
                if key not in samples: samples[key]=dict(layout=lay,bank=bs,addr=addr,size=size,book=B,npred=npred,loop=lp+bs,codec=codec)
    def loop_ok(x):
        L=x['loop']; st,en,cnt=W(buf,L),W(buf,L+4),W(buf,L+8)
        if st is None or en is None: return False
        frames=x['size']//9*16
        return st<en<=frames+16 and (cnt in (0,0xFFFFFFFF) or cnt<1000)
    groups={}
    for x in samples.values():
        if loop_ok(x): groups.setdefault((x['bank'],x['layout']),[]).append(x)
    sc={k:len({x['book'] for x in v}) for k,v in groups.items()}
    keep=[]
    for k in sorted(sc,key=lambda k:-sc[k]):
        if sc[k]<minvotes: break
        if any(abs(k[0]-j[0])<0x400 for j in keep): continue
        keep.append(k)
    out=[]
    for k in keep: out+=groups[k]
    return out
_RUNS={}
def _runs(rom):
    k=id(rom)
    if k not in _RUNS:
        u=np.frombuffer(rom,np.uint8); res=np.zeros(2*200000,np.int32)
        n=extx.L.vadpcm_runs(extx._ptr(u),len(u),8,extx._ptr(res),200000)
        _RUNS.clear(); _RUNS[k]=[(int(res[2*i]),int(res[2*i+1])) for i in range(n)]
    return _RUNS[k]
def table_score(rom,smp,T,maxf=12):
    """+1 per non-zero valid frame header, -4 per non-zero invalid one"""
    n=len(rom); sc=0; cov=0
    for s in smp:
        if s['size']<9: continue
        for f in range(min(maxf,s['size']//9)):
            o=T+s['addr']+9*f
            if o+9>n or o<0: return -1e9,0
            fr=rom[o:o+9]
            if not any(fr): continue
            h=fr[0]; cov+=1
            sc+= 1 if ((h&15)<s['npred'] and (h>>4)<=12) else -4
    return sc,cov
def locate_table(rom,smp):
    """sample-table base T: seeded from runs of real VADPCM frames, scored on every sample's frames"""
    adp=[s for s in smp if not (s['layout']=='libultra' and s['codec']==1)]
    if not adp: return None
    runs=_runs(rom); cands=set()
    big=sorted(runs,key=lambda r:-r[1])[:4000]
    for r0,nf in big:
        for s in adp:
            T=r0-s['addr']
            if T>=0: cands.add(T)
    best=(0,None,0)
    for T in cands:
        sc,cov=table_score(rom,adp,T,6)
        if sc>best[0]: best=(sc,T,cov)
    if best[1] is None: return None
    sc,cov=table_score(rom,adp,best[1],24)
    return best[1] if cov>=8 and sc>=0.8*cov else None
def decode(buf,s,T,bookbuf):
    d=buf[T+s['addr']:T+s['addr']+s['size']]
    if s['layout']=='libultra' and s['codec']==1 or s['layout']=='ead64' and s['codec']==5:   # raw PCM16 / s16
        return np.frombuffer(d[:len(d)//2*2],'>i2').astype(np.float32)/32768
    return extx._vad(d,book_arr(bookbuf,s['book'],s['npred']))
def _loop_ok(buf,L,size,allow_null=False):
    st,en,cnt=W(buf,L),W(buf,L+4),W(buf,L+8)
    if st is None or en is None: return False
    if allow_null and st==0 and en==0 and cnt==0: return True   # null loop record = unlooped sample (RAM pointers only)
    return st<en<=size//9*16+16 and (cnt in (0,0xFFFFFFFF) or cnt<1000)
def ram_relocated(rom,ram):
    """descriptors in RAM pointing at books in RAM (relocated banks); exact addresses"""
    a=np.frombuffer(ram[:len(ram)//4*4],'>u4'); out={}
    for o,npred in books_at(ram):
        for q in np.nonzero(a==0x80000000+o)[0]*4:
            q=int(q)
            for lay,start,blen,lptr in _ram_desc(ram,q):
                sp,off=_space(start,rom,ram)
                if sp is None: continue
                if lptr and not _loop_ok(ram,lptr-0x80000000,blen): continue
                out[(lay,sp,off,blen)]=dict(layout=lay,space=sp,addr=off,size=blen,book=o,npred=npred,codec=0)
    # pick the layout explaining most books
    by=collections.defaultdict(list)
    for v in out.values(): by[v['layout']].append(v)
    if not by: return []
    lay=max(by,key=lambda k:len({v['book'] for v in by[k]}))
    return by[lay]
def _ram_desc(ram,q):
    r=[]
    s=q-0x18
    if s>=0:
        base,ln=W(ram,s),W(ram,s+4); bsz=W(ram,q+4)
        if bsz is not None and ln and 0<ln<0x400000 and (bsz>>16) in (32,64,96,128,160,192,224,256): r.append(('pmario',base,ln,0))
    s=q-16
    if s>=0:
        base,ln=W(ram,s),W(ram,s+4); typ=ram[s+8]; lp=W(ram,s+12)
        if typ==0 and 0<ln<0x400000 and (lp==0 or 0x80000000<=lp<0x80800000): r.append(('libultra',base,ln,lp))
    s=q-12
    if s>=0:
        w0,addr,lp=W(ram,s),W(ram,s+4),W(ram,s+8)
        if lp is not None and 0x80000000<=lp<0x80800000:
            if w0>>28<=5 and 0<(w0&0xFFFFFF)<0x400000: r.append(('ead64',addr,w0&0xFFFFFF,lp))
            sz=W(ram,q+4)
            if ram[s]<=1 and ram[s+1]<=1 and sz and 0<sz<0x400000: r.append(('sm64',addr,sz,lp))
    return r
def _space(v,rom,ram):
    if 0x80000000<=v<0x80000000+len(ram): return 'ram',v-0x80000000
    if 0xA0000000<=v<0xA0000000+len(ram): return 'ram',v-0xA0000000
    if 0xB0000000<=v<0xB0000000+len(rom): return 'rom',v-0xB0000000
    if 0x10000000<=v<0x10000000+len(rom): return 'rom',v-0x10000000
    if v<len(rom): return 'rom',v
    return None,None
def n64_exact(rom,ram):
    """all samples with exact boundaries: returns list of (name, float32 array, meta)"""
    res=[]; seen=set()
    def add(nm,x,meta):
        if len(x)<32 or np.std(x)<2e-3: return
        h=hash(x[:4096].tobytes())
        if h in seen: return
        seen.add(h); res.append((nm,x,meta))
    # 1. relocated descriptors in RAM
    for s in ram_relocated(rom,ram):
        buf=rom if s['space']=='rom' else ram
        d=buf[s['addr']:s['addr']+s['size']]
        if len(d)<s['size'] or not any(d): continue
        add(f"{s['layout']}-ram@{s['addr']:x}",extx._vad(d,book_arr(ram,s['book'],s['npred'])),s)
    # 2. unrelocated banks in ROM and in RAM; sample table searched in ROM, then RAM
    for src,buf in (('rom',rom),('ram',ram)):
        if not buf: continue
        smp=rom_banks(buf)
        banks=collections.defaultdict(list)
        for s in smp: banks[s['bank']].append(s)
        Ts=collections.Counter(); solved={}
        for bk,ss in banks.items():
            for tb_name,tb in (('rom',rom),('ram',ram)):
                if not tb: continue
                T=locate_table(tb,ss)
                if T is not None: solved[bk]=(tb_name,T); Ts[(tb_name,T)]+=1; break
        # consensus: re-test the most common table bases on every bank
        for bk,ss in banks.items():
            best=solved.get(bk); bsc=-1e9
            if best: bsc=table_score(rom if best[0]=='rom' else ram,ss,best[1],24)[0]
            for (tn,T),c in Ts.most_common(3):
                sc,cov=table_score(rom if tn=='rom' else ram,ss,T,24)
                if cov>=4 and sc>=bsc-1: best,bsc=(tn,T),sc
            if not best: continue
            tn,T=best; tb=rom if tn=='rom' else ram
            for s in ss:
                d=tb[T+s['addr']:T+s['addr']+s['size']]
                if len(d)<s['size'] or not any(d): continue
                add(f"{s['layout']}-{src}bank{bk:x}@{T+s['addr']:x}",decode(tb,s,T,buf),dict(s,table=T,tspace=tn,src=src))
    return res
# ======================= generalised codebooks (recursion detector) =======================
import n64pred
def books_any(buf):
    """books from AR-recursion predictor rows; each book yields pointer candidates (rows-8, rows-4, rows)"""
    p=n64pred.predictor_rows(buf); out=[]
    if len(p)==0: return out
    g=[[int(p[0])]]
    for x in p[1:]:
        x=int(x)
        if x-g[-1][-1]==32: g[-1].append(x)
        elif x-g[-1][-1]==64: g[-1]+= [g[-1][-1]+32,x]          # one undetected predictor row
        else: g.append([x])
    for rows in g:
        r=rows[0]; npred=len(rows)
        hdr=W(buf,r-8),W(buf,r-4)
        if hdr==(2,npred) or (hdr[1]==2): pass
        out.append(dict(rows=r,npred=min(npred,16),ptrs=(r-8,r-4,r)))
    return out
def rows_arr(buf,r,npred): return np.ascontiguousarray(np.frombuffer(buf[r:r+32*npred],'>i2').astype(np.int16))
def ram_relocated2(rom,ram):
    a=np.frombuffer(ram[:len(ram)//4*4],'>u4'); out={}; used=set()
    for bk in books_any(ram):
        for P_ in bk['ptrs']:
            for q in np.nonzero(a==0x80000000+P_)[0]*4:
                for lay,start,blen,lptr in _ram_desc(ram,int(q)):
                    sp,off=_space(start,rom,ram)
                    if sp is None: continue
                    if lptr and not _loop_ok(ram,lptr-0x80000000,blen,True): continue
                    out[(lay,sp,off,blen)]=dict(layout=lay,space=sp,addr=off,size=blen,rows=bk['rows'],npred=bk['npred'],codec=0,ptroff=bk['rows']-P_)
                    used.add(bk['rows'])
    by=collections.defaultdict(list)
    for v in out.values(): by[v['layout']].append(v)
    if not by: return [],used
    lay=max(by,key=lambda k:len({v['rows'] for v in by[k]}))
    return by[lay],used
def rom_banks2(buf,win=1024,minvotes=3):
    bks=books_any(buf); n=len(buf)
    if not bks: return [],set()
    a=np.frombuffer(buf[:n//4*4],'>u4'); votes=collections.Counter(); cand={}
    for bk in bks:
        for P_ in bk['ptrs']:
            lo=max(0,(P_-win)//4); hi=min(len(a),(P_+win)//4)
            v=a[lo:hi].astype(np.int64); ok=(v>0)&(v<0x2000000)&(v!=P_)
            for k in np.nonzero(ok)[0]:
                bs=int(P_-v[k]); votes[bs]+=1; cand.setdefault(bs,[]).append((int((lo+k)*4),P_,bk))
    samples={}
    for bs,c in votes.items():
        if c<minvotes: continue
        for h,P_,bk in cand[bs]:
            for lay,addr,size,lp,codec in descriptor(buf,h,bs,P_):
                samples.setdefault((lay,bs,addr,size),dict(layout=lay,bank=bs,addr=addr,size=size,rows=bk['rows'],npred=bk['npred'],loop=(lp+bs if lp else None),codec=codec,ptroff=bk['rows']-P_))
    groups={}
    for x in samples.values():
        if x['layout']=='pmario' or (x['loop'] is None and x['layout']=='libultra') or (x['loop'] is not None and _loop_ok(buf,x['loop'],x['size'])): groups.setdefault((x['bank'],x['layout'],x['ptroff']),[]).append(x)
    sc={k:len({x['rows'] for x in v}) for k,v in groups.items()}; keep=[]
    for k in sorted(sc,key=lambda k:-sc[k]):
        if sc[k]<minvotes: break
        if any(abs(k[0]-j[0])<0x400 for j in keep): continue
        keep.append(k)
    # one layout family per buffer: the family explaining the most codebooks (mixed families are misreadings)
    if keep:
        fam=collections.Counter()
        for k in keep: fam[k[1]]+=sc[k]
        dom=fam.most_common(1)[0][0]; keep=[k for k in keep if k[1]==dom]
    out=[]; used=set()
    for k in keep: out+=groups[k]; used|={x['rows'] for x in groups[k]}
    return out,used
def inline_samples(buf,bks,used):
    """books not referenced by any descriptor whose data follows directly: data = book end .. next book"""
    out=[]; rows=sorted(b['rows'] for b in bks); nxt={r:(rows[i+1] if i+1<len(rows) else len(buf)) for i,r in enumerate(rows)}
    for b in bks:
        if b['rows'] in used: continue
        e=b['rows']+32*b['npred']; best=None
        for skip in range(0,48,4):
            st=e+skip; fr=buf[st:st+9*16]
            if len(fr)<144: break
            hv=[fr[9*k] for k in range(16)]
            ok=sum(1 for h in hv if (h&15)<b['npred'] and (h>>4)<=12)
            if ok==16: best=st; break
        if best is None: continue
        end=nxt[b['rows']]-8
        while end>best and not any(buf[end-9:end]): end-=9
        ln=(end-best)//9*9
        if ln<9*8: continue
        out.append(dict(layout='inline',addr=best,size=ln,rows=b['rows'],npred=b['npred'],codec=0))
    return out
def n64_exact2(rom,ram):
    res=[]; seen=set(); covered=collections.defaultdict(list)
    def add(nm,x,meta,src):
        if len(x)<32 or np.std(x)<2e-3: return
        h=hash(x[:4096].tobytes())
        if h in seen: return
        seen.add(h); res.append((nm,x,meta))
    if ram:
        for nm_,x_,m_ in libmus_ram(rom,ram): add(nm_,x_,m_,'ram')
    rr,used_ram=ram_relocated2(rom,ram) if ram else ([],set())
    for s in rr:
        buf=rom if s['space']=='rom' else ram
        d=buf[s['addr']:s['addr']+s['size']]
        if len(d)<s['size'] or not any(d): continue
        add(f"{s['layout']}-ram@{s['addr']:x}",extx._vad(d,rows_arr(ram,s['rows'],s['npred'])),s,'ram')
    for src,buf,used0 in (('rom',rom,set()),('ram',ram,used_ram)):
        if not buf: continue
        smp,used=rom_banks2(buf); used|=used0
        banks=collections.defaultdict(list)
        for s in smp: banks[s['bank']].append(s)
        Ts=collections.Counter(); solved={}
        for bk,ss in banks.items():
            for tn,tb in (('rom',rom),('ram',ram)):
                if not tb: continue
                T=locate_table(tb,ss)
                if T is not None: solved[bk]=(tn,T); Ts[(tn,T)]+=1; break
        for bk,ss in banks.items():
            best=solved.get(bk); bsc=-1e9
            if best: bsc=table_score(rom if best[0]=='rom' else ram,ss,best[1],24)[0]
            for (tn,T),c in Ts.most_common(3):
                sc,cov=table_score(rom if tn=='rom' else ram,ss,T,24)
                if cov>=4 and sc>=bsc-1: best,bsc=(tn,T),sc
            if not best: continue
            tn,T=best; tb=rom if tn=='rom' else ram
            for s in ss:
                d=tb[T+s['addr']:T+s['addr']+s['size']]
                if len(d)<s['size'] or not any(d): continue
                x=np.frombuffer(d[:len(d)//2*2],'>i2').astype(np.float32)/32768 if (s['layout']=='libultra' and s['codec']==1) else extx._vad(d,rows_arr(buf,s['rows'],s['npred']))
                add(f"{s['layout']}-{src}bank{bk:x}@{T+s['addr']:x}",x,dict(s,table=T,tspace=tn,src=src),src)
        for nm_,x_,m_ in wbk_samples(buf):
            add(nm_+'-'+src,x_,dict(m_,src=src),src); used.add(m_['rows'])
        for s in inline_samples(buf,books_any(buf),used):
            d=buf[s['addr']:s['addr']+s['size']]
            add(f"inline-{src}@{s['addr']:x}",extx._vad(d,rows_arr(buf,s['rows'],s['npred'])),dict(s,src=src),src)
    return res

def pcm16_runs(buf,W_=2048,minwin=2):
    """raw big-endian 16-bit PCM regions (smooth, non-silent), split at silences"""
    out=[]; n=len(buf)//W_; good=np.zeros(n,bool)
    for i in range(n):
        d=buf[i*W_:(i+1)*W_]
        if not any(d[:32]): continue
        x=np.frombuffer(d,'>i2').astype(np.float32); s=x.std()
        if s>150 and np.mean(np.abs(np.diff(x)))/s<0.35: good[i]=True
    i=0
    while i<n:
        if good[i]:
            j=i
            while j<n and good[j]: j+=1
            if j-i>=minwin:
                x=np.frombuffer(buf[i*W_:j*W_],'>i2').astype(np.float32)/32768
                out+= [('pcm16',seg) for seg in extx.isolated(x,16000,maxdur=8)] or [('pcm16',x)]
            i=j
        else: i+=1
    return out
def musyx40(buf,bks=None):
    """MusyX-N64 style inline data: codebook followed by 40-byte blocks = 4 x s16 + 2 x [hdr + 15 bytes]; returns #books with that signature"""
    bks=bks if bks is not None else books_any(buf); hit=0
    for b in bks:
        e=b['rows']+32*b['npred']
        if e+40*64>len(buf): continue
        ok=0
        for o in (8,24):
            hs=np.frombuffer(buf[e+o:e+o+40*64],np.uint8)[::40]
            ok+=np.mean((hs!=0)&((hs>>4)<=12)&((hs&15)<=12))>=0.95
        a=np.frombuffer(buf[e+9:e+9+40*64],np.uint8)
        hit+= ok==2 and np.mean(np.frombuffer(buf[e+40:e+40*64],np.uint8)[8::40]!=0)>0.95
    return hit
def musyx_samples(buf,bks=None,maxblk=0x8000):
    """MusyX-N64 samples: 256-byte 8-predictor codebook directly followed by 40-byte blocks (see musyx_dec).
    Partly-detected books (near-zero rows missed) are placed by trying every 8-row codebook position that
    covers the detected rows and keeping the one whose decode is continuous across frame edges.
    A sample runs while block headers stay valid, up to the next codebook; trailing all-zero blocks are dropped."""
    import musyx_dec as md
    bks=sorted(bks if bks is not None else books_any(buf),key=lambda b:b['rows'])
    cand=[]
    for b in bks:
        best=None
        for j in range(0,9-min(b['npred'],8)):
            e=b['rows']+32*b['npred']+32*j; c=e-256
            if c<0 or e+40*4>len(buf): continue
            nb_=0
            while nb_<16 and md.block_ok(buf,e+40*nb_): nb_+=1
            if nb_<4: continue
            book=np.frombuffer(buf[c:e],'>i2').reshape(8,2,8)
            q=md.continuity(md.decode(buf,e,book,nb_))
            if best is None or q<best[0]: best=(q,e)
        if best and best[0]<1.6: cand.append(best[1])
    out=[]
    for i,e in enumerate(cand):
        lim=min(cand[i+1]-256 if i+1<len(cand) else len(buf), e+40*maxblk)
        n=0
        while e+40*(n+1)<=lim and md.block_ok(buf,e+40*n): n+=1
        while n and not any(buf[e+40*(n-1):e+40*n]): n-=1
        if n<2: continue
        x=md.decode(buf,e,np.frombuffer(buf[e-256:e],'>i2').reshape(8,2,8),n)
        if not np.any(x): continue
        out.append((f'musyx-{e:x}',(x.astype(np.float32)/32768.0),dict(layout='musyx40',off=e,blocks=n)))
    return out
def n64_all(rom,ram):
    """exact families first; approximate codebook-run fallback when exact parsing finds little or only inline data"""
    for buf in (rom,ram):
        if buf:
            bk=books_any(buf)
            if len(bk)>=8 and musyx40(buf,bk)>=0.4*len(bk):
                return musyx_samples(buf,bk) or [('musyx40',np.zeros(0,np.float32),dict(layout='musyx40'))]
    r=n64_exact2(rom,ram)
    fams={m['layout'] for _,_,m in r}
    if len(r)<12:
        seen={hash(x[:4096].tobytes()) for _,x,_ in r}
        bks=[]
        for buf in (rom,ram):
            if buf: bks+=[(b['npred'],np.pad(rows_arr(buf,b['rows'],b['npred']),(0,128-16*b['npred']))) for b in books_any(buf) if b['npred']<=8]
        if bks:
            for nm,x in extx.n64_samples(rom,ram,books=bks):
                h=hash(x[:4096].tobytes())
                if h not in seen: seen.add(h); r.append(('approx-'+nm,x,dict(layout='approx')))
        else:
            for buf,src in ((rom,'rom'),(ram,'ram')):
                if buf:
                    for nm,x in pcm16_runs(buf): r.append((f'pcm16-{src}',x,dict(layout='pcm16',src=src)))
    return r
def n64_all_states(rom,rams):
    """n64_all on the first song's state, plus RAM-relocated instruments from every other song's state"""
    r=n64_all(rom,rams[0] if rams else b'')
    if r and r[0][2].get('layout')=='musyx40': return r
    seen={hash(x[:4096].tobytes()) for _,x,_ in r}; n0=len(r)
    for ram in rams[1:]:
        for nm_,x_,m_ in libmus_ram(rom,ram):
            h=hash(x_[:4096].tobytes())
            if h not in seen and len(x_)>=32 and np.std(x_)>=2e-3: seen.add(h); r.append((nm_,x_,dict(m_,src='states')))
        rr,_=ram_relocated2(rom,ram)
        for s in rr:
            buf=rom if s['space']=='rom' else ram
            d=buf[s['addr']:s['addr']+s['size']]
            if len(d)<s['size'] or not any(d): continue
            x=extx._vad(d,rows_arr(ram,s['rows'],s['npred']))
            if len(x)<32 or np.std(x)<2e-3: continue
            h=hash(x[:4096].tobytes())
            if h not in seen: seen.add(h); r.append((f"{s['layout']}-ram@{s['addr']:x}",x,dict(s,src='states')))
    # approximate fallback samples are dropped when the song states supplied enough exact ones
    if len(r)-n0>=12: r=[t for t in r if t[2].get('layout')!='approx']
    return r
# ======================= Eurocom "N64 PtrTablesV2" wave banks (.WBK) =======================
import re as _re
_PTRMAGIC=_re.compile(rb'N64 Ptr(?:TablesV2|File )')
def _ptr_headers(buf):
    return [m.start() for m in _PTRMAGIC.finditer(buf)]
def wbk_banks(buf):
    """header: 'N64 PtrTablesV2'(16) name(16) u32 n, u32 ?, u32 ?, u32 entry-offset table; entry: u32 data_off, u32 size,
    0, 0, u32 book_off, 0, then ALADPCMBook (order, npred, rows). Data offsets are into a separate sample blob."""
    out=[]
    for p in _ptr_headers(buf):
        if p%4==0 and p+0x40<=len(buf):
            n=W(buf,p+0x20); tab=W(buf,p+0x2c); ss=[]
            if 0<n<512 and tab and p+tab+4*n<=len(buf):
                for i in range(n):
                    e=p+W(buf,p+tab+4*i)
                    if e+0x18>len(buf): break
                    off,size,bo=W(buf,e),W(buf,e+4),W(buf,e+0x10)
                    b=p+bo
                    if b+8>len(buf): continue
                    order,npred=W(buf,b),W(buf,b+4)
                    if order==2 and 0<npred<=16 and 0<size<0x400000:
                        ss.append(dict(layout='wbk',bank=p,addr=off,size=size,rows=b+8,npred=npred,codec=0,name=buf[p+0x10:p+0x20].replace(b'\0',b' ').strip().decode('latin1')))
            if ss: out.append(ss)
    return out
def wbk_base(buf,ss,span=0x8000,maxf=24):
    """first T after the bank header where every sample's first frames have valid, non-zero VADPCM headers"""
    hdr_end=max(x['rows']+32*x['npred'] for x in ss); amax=max(x['addr']+9*maxf for x in ss)
    lo=hdr_end; hi=min(len(buf),hdr_end+span+amax)
    u=np.frombuffer(buf[lo:hi],np.uint8); nT=max(0,min(span,len(u)-amax))
    if nT<=0: return None
    ok=np.ones(nT,bool); anyframe=False
    for x in ss:
        npf=min(maxf,x['size']//9)
        for f in range(npf):
            o=x['addr']+9*f; h=u[o:o+nT]
            ok&=(h!=0)&((h&15)<x['npred'])&((h>>4)<=12); anyframe=True
    idx=np.nonzero(ok)[0]
    return int(lo+idx[0]) if anyframe and len(idx) else None
def wbk_samples(rom):
    res=[]
    for ss in wbk_banks(rom):
        T=wbk_base(rom,ss)
        if T is None: continue
        for s in ss:
            d=rom[T+s['addr']:T+s['addr']+s['size']]
            if len(d)<s['size']: continue
            res.append((f"wbk-{s['name']}@{T+s['addr']:x}",extx._vad(d,rows_arr(rom,s['rows'],s['npred'])),dict(s,table=T)))
    return res
def _ptr(v,p,ram):
    """libmus table pointer: relocated KSEG0 address, or offset from the table start p"""
    if v is None: return None
    if 0x80000000<=v<0x80000000+len(ram): return v-0x80000000
    if v<0x100000 and p+v<len(ram): return p+v
    return None
def libmus_ram(rom,ram):
    """libmus 'N64 PtrTablesV2' tables loaded in RAM: walk the entry table directly (no codebook detection needed).
    entry (ALWaveTable): base (ROM offset / 0xB0... cart address / wave-bank offset), len, type, flags, loop*, book*"""
    res=[]
    for p in _ptr_headers(ram):
        n=W(ram,p+0x20); tab=_ptr(W(ram,p+0x2c),p,ram)
        if p%4==0 and n and 0<n<1024 and tab is not None:
            ents=[]
            for i in range(n):
                e=_ptr(W(ram,tab+4*i),p,ram)
                if e is None or e+0x14>len(ram): continue
                base,ln,typ,lp,bk=W(ram,e),W(ram,e+4),ram[e+8],W(ram,e+12),W(ram,e+16)
                b=_ptr(bk,p,ram)
                if b is None or not (0<ln<0x400000) or typ>1: continue
                order,npred=W(ram,b),W(ram,b+4)
                if order!=2 or not (0<npred<=16): continue
                ents.append(dict(layout='libmus',base=base,size=ln,rows=b+8,npred=npred,codec=typ))
            # resolve base: absolute cart address, plain ROM offset, or offset into an unknown wave bank (located by frame validity)
            def fix(x):
                v=x['base']
                if 0xB0000000<=v<0xB0000000+len(rom): return v-0xB0000000
                return v
            for x in ents: x['addr']=fix(x)
            T=0
            if ents and table_score(rom,ents,0,12)[0]<0.8*max(1,table_score(rom,ents,0,12)[1]):
                T=locate_table(rom,ents) or 0
            for x in ents:
                d=rom[T+x['addr']:T+x['addr']+x['size']]
                if len(d)<x['size'] or not any(d): continue
                xs=np.frombuffer(d[:len(d)//2*2],'>i2').astype(np.float32)/32768 if x['codec']==1 else extx._vad(d,rows_arr(ram,x['rows'],x['npred']))
                res.append((f"libmus-ram@{T+x['addr']:x}",xs,dict(x,table=T,src='ram')))
    return res
