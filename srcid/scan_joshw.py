import json,re,os,sys,time,tempfile,glob,shutil,subprocess,hashlib,numpy as np
S=''+__import__('os').environ.get('SRCID_DIR','.')+''
sys.path.insert(0,S); import scanlib,extx
def sz(s):
    m={'K':1e3,'M':1e6,'G':1e9}; return float(s[:-1])*m[s[-1]] if s[-1] in m else float(s) if s!='-' else 0
def date(p): return (re.findall(r'\((\d{4}(?:-\d\d)?(?:-\d\d)?)\)',p) or ['9999'])[0]
CAP={'spc':200e6,'gsf':200e6,'psf':40e6,'psf2':40e6,'2sf':40e6,'3sf':40e6,'hes':40e6,'gcn':40e6,'3do':40e6}
NODATE=('2sf','3sf')
def items():
    out=[]
    for h,cap in CAP.items():
        for x in json.load(open(f'{S}/cat/{h}.json')):
            if x['path'].lower().endswith('.7z') and (h in NODATE or date(x['path'])<='2004-11') and sz(x['size'])<=cap:
                out.append(dict(x,path=h+'/'+x['path'],date=date(x['path'])))
    return sorted(out,key=lambda i:i['date'])
MODEXT=('.mod','.s3m','.xm','.it')
SKIP=('.flac','.wav','.mp3','.ogg','.txt','.m3u','.jpg','.png','.nfo','.pdf','.ape','.wv')
def modsmp(f):
    r=subprocess.run([S+'/modsmp',f],capture_output=True,timeout=120); b=r.stdout; o=0; out=[]
    while o<len(b):
        e=b.index(b'\n',o); name,ln,*_=b[o:e].decode('latin1').split('\t'); ln=int(ln); o=e+1
        out.append((name,np.frombuffer(b[o:o+4*ln],np.float32))); o+=4*ln
    return out
STREAMEXT=('.wav','.ogg','.aif','.aiff','.aifc')
def stream_segments(x,sr):
    x=np.asarray(x,np.float32)
    if x.ndim>1: x=x.mean(1)
    return [s for s in extx.isolated(x,sr)] if len(x)>sr*6 else [x]
def process(d,plat):
    import soundfile as sf
    smp=[]; rom=bytearray(); extra=bytearray(); seen=set()
    for f in sorted(glob.glob(d+'/**/*',recursive=True)):
        if not os.path.isfile(f): continue
        fl=f.lower(); base=os.path.basename(f)
        if os.path.getsize(f)>64e6: continue
        try:
            if plat in ('3sf','gcn','3do') and fl.endswith(STREAMEXT):
                x,sr=sf.read(f,dtype='float32'); smp+=[(base,s) for s in stream_segments(x,sr)]; continue
            if fl.endswith(SKIP): continue
            if fl.endswith('.spc'): smp+=[(base+':'+n,x) for n,x in extx.spc(open(f,'rb').read())]; continue
            if fl.endswith(MODEXT): smp+=[(base+':'+n,x) for n,x in modsmp(f)]; continue
            b=open(f,'rb').read()
            if plat=='hes': smp+=[(base+n,x) for n,x in extx.dda(b)]; continue
            if plat=='gcn':
                if fl.endswith('.adp'): smp+=[(base,s) for s in stream_segments(extx.dtk(b),48000)]
                elif fl.endswith('.dsp'):
                    x,sr=extx.dspfile(b); smp+=[(base,s) for s in stream_segments(x,sr)]
                continue
            if plat=='3sf' or b'CWAV' in b[:64]:
                for n,x in extx.cwav_all(b): smp+=[(base+n,s) for s in stream_segments(x,32000)]
                if b[:3]!=b'PSF': continue
            if b[:3]==b'PSF':
                ver,res,prog,tags=extx.psf(b)
                if ver==0x22: extx.gsf_rom(prog,rom); continue
                if ver==0x21: extx.usf_rom(res,rom); extra+=res; continue
                if ver==0x24: extx.nds_rom(prog,rom); continue
                parts=[prog] if ver==1 else (list(extx.psf2_files(res).values()) if ver==2 and res else [])
                if plat=='3sf':
                    for p_ in [prog,res]:
                        for n,x in extx.cwav_all(p_): smp+=[(base+n,s) for s in stream_segments(x,32000)]
                    continue
            elif plat in ('psf','psf2'): parts=[b]
            else: continue
            for p in parts:
                h=hashlib.md5(p).hexdigest()
                if h in seen or not p: continue
                seen.add(h); smp+=[(base+n,x) for n,x in extx.vag_scan(p)]
        except Exception as e: pass
    if rom:
        if plat=='gsf': smp+=extx.mp2000(rom)
        elif plat=='usf': smp+=extx.usf_samples(rom,bytes(extra))
        elif plat=='2sf': smp+=extx.swar_all(rom)
    return smp
def job(item):
    t=tempfile.mkdtemp(dir=S+'/tmp')
    try:
        a=t+'/a.7z'
        if not scanlib.fetch(item['href'],a): return dict(_path=item['path'],error='fetch')
        subprocess.run(['7z','x','-y','-o'+t+'/x',a],capture_output=True); os.remove(a)
        plat=item['path'].split('/')[0]
        smp=process(t+'/x',plat)
        smp=[(n,x[:65536]) for n,x in smp if len(x)>=256][:4000]
        meta=dict(date=item['date'],platform=plat,matcher='fast')
        hits=scanlib.score_samples(smp,dict(path=item['path'],**meta))
        return dict(_path=item['path'],nsamples=len(smp),meta=meta,hits=hits)
    except Exception as e: return dict(_path=item['path'],error=repr(e)[:200])
    finally: shutil.rmtree(t,ignore_errors=True)
if __name__=='__main__':
    out=S+'/hits_joshw.jsonl'; it=items(); done=set()
    if os.path.exists(out): done={json.loads(l)['_path'] for l in open(out)}
    todo=[i for i in it if i['path'] not in done]
    print(len(it),'archives',len(todo),'to do',flush=True)
    from concurrent.futures import ProcessPoolExecutor
    W=int(sys.argv[1]) if len(sys.argv)>1 else 2
    with ProcessPoolExecutor(W) as ex, open(out,'a') as f:
        for k,res in enumerate(ex.map(job,todo)):
            f.write(json.dumps(res)+'\n'); f.flush()
            if k%25==0: print(k,len(todo),time.strftime('%H:%M:%S'),flush=True)
