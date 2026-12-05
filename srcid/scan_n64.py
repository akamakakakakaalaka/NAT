import sys,os,json,subprocess,tempfile,shutil,collections,re,numpy as np
S=__import__('os').environ.get('SRCID_DIR','.'); sys.path.insert(0,S)
import n64banks as nb, n64survey as sv, scanlib, glob, eabnk, ubibnm, sf2
def date(p): return (re.findall(r'\((\d{4}(?:-\d\d)?(?:-\d\d)?)\)',p) or ['9999'])[0]
def extras(d):
    """sample banks shipped as plain files in a set instead of USF data (FIFA 64 EA .bnk, Rayman 2 [alt] .bnm/.sf2)"""
    r=[]; seen=set()
    for f in sorted(glob.glob(d+'/**/*',recursive=True)):
        fl=f.lower(); b=None
        try:
            if fl.endswith('.bnk') and 'speech' not in fl:
                b=open(f,'rb').read()
                if b[:4]==b'BNKb': r+=[x for x in eabnk.bnk_samples(b) if (f,x[2]['off']) not in seen and not seen.add((f,x[2]['off']))]
            elif fl.endswith('.bnm'):
                for n,x,m in ubibnm.bnm_samples(open(f,'rb').read()):
                    if n.lower() not in seen: seen.add(n.lower()); r.append(('bnm-'+n,x,m))
            elif fl.endswith('.sf2'):
                s_=sf2.read(f)
                for h in s_['shdr']:
                    if h['end']>h['start']: r.append(('sf2-'+h['name'],s_['smpl'][h['start']:h['end']].astype(np.float32)/32768,dict(layout='sf2',rate=h['rate'])))
        except Exception: pass
    return r
def one(item):
    t=tempfile.mkdtemp(dir=S+'/tmp')
    try:
        if not scanlib.fetch(item['href'],t+'/a.7z'): return dict(_path='usf/'+item['path'],error='fetch')
        subprocess.run(['7z','x','-y','-o'+t+'/x',t+'/a.7z'],capture_output=True)
        for z in glob.glob(t+'/x/**/*.7z',recursive=True): subprocess.run(['7z','x','-y','-o'+z+'_x',z],capture_output=True)
        try: rom,rams,tags,nm=sv.load_states(t+'/x'); r=nb.n64_all_states(rom,rams) if rom or rams else []
        except Exception: r=[]
        r+=extras(t+'/x')
        lay=collections.Counter(m['layout']+'/'+m.get('src',m.get('space','')) for _,_,m in r)
        smp=[(n,np.asarray(x,np.float32)[:65536]) for n,x,_ in r if len(x)>=256]
        meta=dict(date=date(item['path']),platform='usf',matcher='fast')
        hits=scanlib.score_samples(smp,dict(path='usf/'+item['path'],**meta))
        L=[len(x) for _,x,_ in r]
        return dict(_path='usf/'+item['path'],nsamples=len(smp),layouts=dict(lay),median=int(np.median(L)) if L else 0,meta=meta,hits=hits)
    except Exception as e: return dict(_path='usf/'+item['path'],error=repr(e)[:300])
    finally: shutil.rmtree(t,ignore_errors=True)
if __name__=='__main__':
    items=[x for x in json.load(open(S+'/cat/usf.json')) if x['path'].endswith('.7z') and 'zzz_old' not in x['path']]
    out=S+'/hits_n64.jsonl'; done=set()
    if os.path.exists(out): done={json.loads(l)['_path'] for l in open(out)}
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(int(sys.argv[1])) as ex, open(out,'a') as f:
        for r in ex.map(one,[i for i in items if 'usf/'+i['path'] not in done]):
            f.write(json.dumps(r,default=int)+'\n'); f.flush()
