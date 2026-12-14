import json,collections,subprocess,os,sys
from concurrent.futures import ThreadPoolExecutor
R=[json.loads(l) for l in open('deep/results_fix.jsonl')]
C=collections.defaultdict(dict)
for r in R:
    if r['verdict'].startswith(('identical','same','probably')):
        C[r['target']][f"{r['src']}|{r['path']}|{r.get('sample')}"]=1
def run(job):
    t,i,n=job; tag=f'_p{i}of{n}'
    if os.path.exists(f'deep/xcheck2_{t}.json') or os.path.exists(f'deep/xcheck2_{t}{tag}.json'): return t,'skip'
    specs=[f'sbm|{t}|x']+sorted(C[t])
    env=dict(os.environ,XC_PART=f'{i}/{n}',XCHECK_TAG=tag)
    with open(f'deep/xc_{t}{tag}.log','w') as f: rc=subprocess.call(['python3','xcheck2_p.py',str(t)]+specs,stdout=f,stderr=subprocess.STDOUT,env=env)
    import time,glob
    for g in glob.glob('cache/**',recursive=True):
        try:
            if os.path.isfile(g) and time.time()-os.path.getmtime(g)>1800: os.unlink(g)
        except OSError: pass
    return t,rc
jobs=[]
for t in sorted(C,key=lambda t:-len(C[t])):
    m=len(C[t])+1; n=max(1,-(-m*(m-1)//7000))
    jobs+=[(t,i,n) for i in range(n)]
with ThreadPoolExecutor(4) as ex:
    for t,rc in ex.map(run,jobs): print(t,rc,flush=True)
print('XC_DONE',flush=True)
