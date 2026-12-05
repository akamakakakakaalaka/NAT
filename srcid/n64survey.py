import sys,os,glob,json,struct,subprocess,tempfile,shutil,collections,re,numpy as np
S=''+__import__('os').environ.get('SRCID_DIR','.')+''; sys.path.insert(0,S)
import extx,scanlib
def load_set(d):
    fs=sorted(f for f in glob.glob(d+'/**/*',recursive=True) if os.path.isfile(f))
    libs=[f for f in fs if f.lower().endswith('usflib')]; minis=[f for f in fs if f.lower().endswith(('miniusf','.usf'))]
    rom=bytearray(); st=bytearray(); tags={}
    for f in libs+minis[:1]:
        b=open(f,'rb').read()
        if b[:4]!=b'PSF\x21': continue
        v,res,prog,t=extx.psf(b); extx.usf_sections(res,rom,st); tags=tags or t
    rom=extx.swap32(rom); ram=extx.swap32(st[0x75C:0x75C+0x800000]) if len(st)>0x75C else b''
    return rom,ram,tags,len(minis)
def books_at(buf):
    a=np.frombuffer(buf[:len(buf)//4*4],'>u4'); idx=np.nonzero(a==2)[0]; idx=idx[idx+1<len(a)]
    idx=idx[(a[idx+1]>=1)&(a[idx+1]<=8)]; out=[]
    for i in idx:
        npred=int(a[i+1]); o=i*4
        bk=np.frombuffer(buf[o+8:o+8+32*npred],'>i2')
        if len(bk)<16*npred or not bk.any(): continue
        m=bk.reshape(npred,2,8)
        if np.any(np.abs(m[:,:,0])>8192) or np.all(m[:,1,0]==0): continue
        out.append((o,npred))
    return out
def resolve(v,rom,ram):
    if 0x80000000<=v<0x80800000: return 'ram',v-0x80000000
    if 0xA0000000<=v<0xA0800000: return 'ram',v-0xA0000000
    if 0xB0000000<=v<0xB4000000: return 'romB',v-0xB0000000
    if 0x10000000<=v<0x14000000: return 'rom1',v-0x10000000
    if v<len(rom): return 'off',v
    return 'bad',v
W=lambda b,o: struct.unpack_from('>I',b,o)[0] if 0<=o<=len(b)-4 else None
def classify(ram,rom,q):
    """q = position in RAM of a word pointing to a book; try known descriptor layouts"""
    c=[]
    # libultra ALWaveTable: base,len,type(u8),flags(u8),pad,loop*,book*
    s=q-16
    if s>=0:
        base,ln=W(ram,s),W(ram,s+4); typ=ram[s+8]; lp=W(ram,s+12)
        if typ in (0,1) and 0<ln<0x400000 and (lp==0 or 0x80000000<=lp<0x80800000): c.append(('libultra',base,ln,lp))
    # EAD Zelda-era: bits(codec:4 medium:2 ...size:24), addr, loop*, book*
    s=q-12
    if s>=0:
        w0,addr,lp=W(ram,s),W(ram,s+4),W(ram,s+8); codec=w0>>28; size=w0&0xFFFFFF
        if codec<=5 and 0<size<0x400000 and 0x80000000<=lp<0x80800000: c.append(('ead64',addr,size,lp,codec))
    # EAD SM64-era: u8 unused,u8 loaded,pad, addr, loop*, book*, size
        sz=W(ram,q+4)
        if ram[s]<=1 and ram[s+1]<=1 and sz and 0<sz<0x400000 and 0x80000000<=lp<0x80800000: c.append(('ead_sm64',addr,sz,lp))
    return c
def survey(rom,ram):
    info=collections.Counter(); samples=[]
    bk_ram=books_at(ram) if ram else []
    bk_rom=books_at(rom)
    info['books_ram']=len(bk_ram); info['books_rom']=len(bk_rom)
    a=np.frombuffer(ram[:len(ram)//4*4],'>u4') if ram else np.zeros(0,np.uint32)
    present=np.frombuffer(rom,np.uint8)!=0 if rom else None
    for o,npred in bk_ram:
        addr=0x80000000+o; refs=np.nonzero(a==addr)[0]*4
        info['book_refs']+=len(refs)
        for q in refs:
            for cl in classify(ram,rom,int(q)):
                info['cls_'+cl[0]]+=1
                sp,off=resolve(cl[1],rom,ram)
                info['addr_'+cl[0]+'_'+sp]+=1
                samples.append(dict(cls=cl[0],space=sp,off=off,len=cl[2],book=o,npred=npred,loop=cl[3],codec=cl[4] if len(cl)>4 else None))
    # unrelocated ALBank headers
    for buf,nm in ((rom,'rom'),(ram,'ram')):
        if not buf: continue
        b=np.frombuffer(buf[:len(buf)//2*2],'>u2'); cand=np.nonzero(b==0x4231)[0]*2
        good=0
        for c in cand:
            try:
                W_=extx.alctl_waves(buf,int(c))
                if W_: good+=1
            except Exception: pass
        info['B1_'+nm]=good
    txt=bytes(rom)+bytes(ram)
    for sig in (b'MusyX',b'MUSYX',b'Factor 5',b'FACTOR5',b'sdir',b'N64 Sound Tools',b'Copyright Rare',b'RARE',b'MIDI',b'Konami',b'KONAMI',b'HAL',b'Hudson',b'aud_',b'Audiobank',b'.ctl',b'.tbl',b'SEQ',b'Ac '):
        if sig in txt: info['str_'+sig.decode()]=1
    return info,samples
def one(item):
    t=tempfile.mkdtemp(dir=S+'/tmp')
    try:
        if not scanlib.fetch(item['href'],t+'/a.7z'): return dict(path=item['path'],error='fetch')
        subprocess.run(['7z','x','-y','-o'+t+'/x',t+'/a.7z'],capture_output=True)
        rom,ram,tags,nm=load_set(t+'/x')
        info,smp=survey(rom,ram)
        return dict(path=item['path'],rom=len(rom),ram=len(ram),nmini=nm,tags={k:tags.get(k) for k in ('game','artist','year','copyright','usfby')},info=dict(info),samples=smp[:4000])
    except Exception as e: return dict(path=item['path'],error=repr(e)[:300])
    finally: shutil.rmtree(t,ignore_errors=True)
if __name__=='__main__':
    items=[x for x in json.load(open(S+'/cat/usf.json')) if x['path'].endswith('.7z')]
    if len(sys.argv)>2: items=[x for x in items if any(k in x['path'] for k in sys.argv[2:])]
    out=S+'/n64/survey.jsonl'; done=set()
    if os.path.exists(out): done={json.loads(l)['path'] for l in open(out)}
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(int(sys.argv[1])) as ex, open(out,'a') as f:
        for r in ex.map(one,[i for i in items if i['path'] not in done]):
            f.write(json.dumps(r,default=int)+'\n'); f.flush(); print(r['path'][:60],r.get('error') or {k:v for k,v in r['info'].items() if not k.startswith('str_')},flush=True)
def load_states(d,maxmini=48):
    """lib ROM/state plus every miniusf's patched RAM (evenly sampled up to maxmini songs)"""
    fs=sorted(f for f in glob.glob(d+'/**/*',recursive=True) if os.path.isfile(f))
    libs=[f for f in fs if f.lower().endswith('usflib')]; minis=[f for f in fs if f.lower().endswith(('miniusf','.usf'))]
    rom=bytearray(); st=bytearray(); tags={}
    for f in libs:
        b=open(f,'rb').read()
        if b[:4]!=b'PSF\x21': continue
        v,res,prog,t=extx.psf(b); extx.usf_sections(res,rom,st); tags=tags or t
    if len(minis)>maxmini: minis=[minis[int(i*len(minis)/maxmini)] for i in range(maxmini)]
    rams=[]; seen=set()
    for f in minis:
        b=open(f,'rb').read()
        if b[:4]!=b'PSF\x21': continue
        s2=bytearray(st); v,res,prog,t=extx.psf(b); extx.usf_sections(res,rom,s2); tags=tags or t
        if len(s2)<=0x75C: continue
        r=s2[0x75C:0x75C+0x800000]; h=__import__("hashlib").md5(r).hexdigest()
        if h in seen: continue
        seen.add(h); rams.append(r)
    if not rams and len(st)>0x75C: rams=[st[0x75C:0x75C+0x800000]]
    return extx.swap32(rom),[extx.swap32(r) for r in rams],tags,len(minis)
