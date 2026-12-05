import sys,os,json,subprocess,tempfile,shutil,collections,numpy as np
S=''+__import__('os').environ.get('SRCID_DIR','.')+''; sys.path.insert(0,S)
import n64banks as nb, n64survey as sv, scanlib, extx
def one(item):
    t=tempfile.mkdtemp(dir=S+'/tmp')
    try:
        if not scanlib.fetch(item['href'],t+'/a.7z'): return dict(path=item['path'],error='fetch')
        subprocess.run(['7z','x','-y','-o'+t+'/x',t+'/a.7z'],capture_output=True)
        rom,ram,tags,nm=sv.load_set(t+'/x')
        r=nb.n64_exact(rom,ram)
        lay=collections.Counter(m['layout']+'/'+m.get('src',m.get('space','')) for _,_,m in r)
        lens=[len(x) for _,x,_ in r]
        return dict(path=item['path'],exact=len(r),layouts=dict(lay),median=int(np.median(lens)) if lens else 0,
                    books_rom=len(sv.books_at(rom)),books_ram=len(sv.books_at(ram)) if ram else 0)
    except Exception as e: return dict(path=item['path'],error=repr(e)[:300])
    finally: shutil.rmtree(t,ignore_errors=True)
if __name__=='__main__':
    items=[x for x in json.load(open(S+'/cat/usf.json')) if x['path'].endswith('.7z')]
    out=S+'/n64/coverage.jsonl'; done=set()
    if os.path.exists(out): done={json.loads(l)['path'] for l in open(out)}
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(int(sys.argv[1])) as ex, open(out,'a') as f:
        for r in ex.map(one,[i for i in items if i['path'] not in done]):
            f.write(json.dumps(r,default=int)+'\n'); f.flush()
