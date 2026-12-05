"""streaming scan: download each file, extract its samples, score them against the SpongeBob Movie targets, keep hits"""
import os,sys,json,subprocess,hashlib,tempfile,numpy as np,time
S=''+__import__('os').environ.get('SRCID_DIR','.')+''
sys.path.insert(0,S)
def fetch(href,dst):
    for t in range(4):
        r=subprocess.run(['curl','-s','-f','-m','300','-o',dst,href])
        if r.returncode==0: return True
        time.sleep(3*(t+1))
    return False
SEEN=set()
def score_samples(samples,meta,keep=0.7):
    import match_fast as match
    hits=[]
    for name,x in samples:
        x=np.asarray(x,np.float32)
        if len(x)<64: continue
        h=hashlib.md5(np.round(x[:4096]*127).astype(np.int8).tobytes()).hexdigest()
        if h in SEEN: continue
        SEEN.add(h)
        for ti,v in match.score(x).items():
            if v[0]>=keep and len(v)==4: hits.append(dict(meta,sample=name,n=len(x),target=ti,score=round(v[0],4),stretch=round(float(v[1]),5),offset=int(v[2]),full=len(v)==4))
    return hits
def run(items,extract,out,workers=4):
    """items: list of dict(path,href,...) ; extract(localfile,item) -> (samples, meta)"""
    from concurrent.futures import ProcessPoolExecutor
    done=set()
    if os.path.exists(out):
        for l in open(out):
            done.add(json.loads(l)['_path'])
    todo=[i for i in items if i['path'] not in done]
    print(len(items),'items',len(todo),'to do',flush=True)
    with ProcessPoolExecutor(workers) as ex, open(out,'a') as f:
        for k,res in enumerate(ex.map(_job,[(i,extract) for i in todo],chunksize=4)):
            f.write(json.dumps(res)+'\n'); f.flush()
            if k%200==0: print(k,len(todo),time.strftime('%H:%M:%S'),flush=True)
def _job(a):
    item,extract=a
    fd,tmp=tempfile.mkstemp(dir=S+'/tmp'); os.close(fd)
    try:
        if not fetch(item['href'],tmp): return dict(_path=item['path'],error='fetch')
        try: samples,meta=extract(tmp,item)
        except Exception as e: return dict(_path=item['path'],error=repr(e)[:200])
        hits=score_samples(samples,dict(path=item['path'],**meta))
        return dict(_path=item['path'],nsamples=len(samples),meta=meta,hits=hits)
    finally:
        os.path.exists(tmp) and os.remove(tmp)
