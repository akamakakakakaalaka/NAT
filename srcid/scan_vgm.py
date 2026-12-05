import json,re,os,sys,time,tempfile,collections,numpy as np
S=''+__import__('os').environ.get('SRCID_DIR','.')+''
sys.path.insert(0,S); import scanlib,vgmx
SYS=('Sega Genesis','SNK Neo Geo','Arcade','Nintendo NES','MSX','Sharp X68000','Fujitsu FM Towns')
def games():
    v=json.load(open(S+'/cat/vgmrips.json')); g=collections.OrderedDict()
    for x in v:
        p=x['path'].split('/')
        if p[1] not in SYS: continue
        folder='/'.join(p[:-1])
        if p[-1].lower().endswith(('.vgz','.vgm')): g.setdefault(folder,[]).append(x['href'])
    return [dict(path=k,hrefs=h) for k,h in g.items()]
def job(item):
    allsmp=[]; tags={}; nerr=0
    fd,tmp=tempfile.mkstemp(dir=S+'/tmp'); os.close(fd)
    try:
        for h in item['hrefs']:
            if not scanlib.fetch(h,tmp): nerr+=1; continue
            try:
                s,t=vgmx.extract(open(tmp,'rb').read())
                tags=tags or t; allsmp+=[(k+':'+h.rsplit('/',1)[-1],x[:65536]) for k,x in s][:600]
            except Exception as e: nerr+=1
    finally:
        os.path.exists(tmp) and os.remove(tmp)
    meta=dict(game=tags.get('game'),system=tags.get('system'),date=tags.get('date'),author=tags.get('author'))
    hits=scanlib.score_samples(allsmp,dict(path=item['path'],**meta))
    return dict(_path=item['path'],nsamples=len(allsmp),errors=nerr,meta=meta,hits=hits)
if __name__=='__main__':
    out=S+'/hits_vgm.jsonl'; items=games(); done=set()
    if os.path.exists(out): done={json.loads(l)['_path'] for l in open(out)}
    todo=[i for i in items if i['path'] not in done]
    # small systems first
    order={s:k for k,s in enumerate(('Nintendo NES','MSX','Sharp X68000','Fujitsu FM Towns','Sega Genesis','SNK Neo Geo','Arcade'))}
    todo.sort(key=lambda i:order[i['path'].split('/')[1]])
    print(len(items),'games',len(todo),'to do',flush=True)
    from concurrent.futures import ProcessPoolExecutor
    W=int(sys.argv[1]) if len(sys.argv)>1 else 2
    with ProcessPoolExecutor(W) as ex, open(out,'a') as f:
        for k,res in enumerate(ex.map(job,todo)):
            f.write(json.dumps(res)+'\n'); f.flush()
            if k%50==0: print(k,len(todo),time.strftime('%H:%M:%S'),flush=True)
