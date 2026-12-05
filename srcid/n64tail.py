import sys,json,subprocess,os,tempfile,shutil,collections,numpy as np
S=''+__import__('os').environ.get('SRCID_DIR','.')+''; sys.path.insert(0,S)
import n64pred as P, n64survey as sv, scanlib
R=[json.loads(l) for l in open(S+'/n64/survey.jsonl')]
tail=[r['path'] for r in R if not r.get('error') and r['info'].get('books_ram',0)==0 and r['info'].get('books_rom',0)==0]
cat={x['path']:x for x in json.load(open(S+'/cat/usf.json'))}
def groups(p):
    if len(p)==0: return []
    g=[[int(p[0])]]
    for x in p[1:]:
        if x-g[-1][-1] in (32,64): g[-1].append(int(x))
        else: g.append([int(x)])
    return g
def one(path):
    t=tempfile.mkdtemp(dir=S+'/tmp')
    try:
        scanlib.fetch(cat[path]['href'],t+'/a.7z'); subprocess.run(['7z','x','-y','-o'+t+'/x',t+'/a.7z'],capture_output=True)
        rom,ram,tags,nm=sv.load_set(t+'/x'); res={}
        for nm_,b in (('rom',rom),('ram',ram)):
            if not b: continue
            g=groups(P.predictor_rows(b))
            res[nm_]=dict(rows=sum(len(x) for x in g),groups=len(g),rows_per=collections.Counter(len(x) for x in g).most_common(4),
                          gap=collections.Counter(int(g[i+1][0]-g[i][-1]) for i in range(len(g)-1)).most_common(3) if len(g)>1 else [])
        os.makedirs(S+'/n64/tail',exist_ok=True)
        key=path.split('/')[-1][:40].replace(' ','_')
        open(f'{S}/n64/tail/{key}.rom','wb').write(rom); open(f'{S}/n64/tail/{key}.ram','wb').write(ram)
        return path,res
    finally: shutil.rmtree(t,ignore_errors=True)
from concurrent.futures import ThreadPoolExecutor
for path,res in map(one,tail):
    print(path.split('/')[-1][:60]); [print('   ',k,v) for k,v in res.items()]
