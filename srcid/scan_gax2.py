import sys,glob,pickle,json,numpy as np
S='/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad'
sys.path.insert(0,S+'/srcid')
from concurrent.futures import ProcessPoolExecutor
def job(p):
    import scanlib
    d=pickle.load(open(p,'rb'))
    smp=[]
    for k,b in d['samples'].items():
        x=(np.frombuffer(b,np.uint8).astype(np.float32)-128)/128
        if (x==-1).mean()>0.3: continue
        smp.append((str(k),x))
    hits=scanlib.score_samples(smp,dict(path='GAX/'+d['name'],game=d['name'],artists=list(d.get('artists',{}))))
    return dict(_path='GAX/'+d['name'],nsamples=len(smp),hits=hits)
if __name__=='__main__':
    ps=sorted(glob.glob(S+'/gaxsim/data/*.pkl'))
    ps=[p for p in ps if 'SpongeBob SquarePants Movie, The' != pickle.load(open(p,'rb'))['name']]
    with ProcessPoolExecutor(int(sys.argv[1])) as ex, open(S+'/srcid/hits_gax.jsonl','w') as f:
        for r in ex.map(job,ps): f.write(json.dumps(r)+'\n'); f.flush()
