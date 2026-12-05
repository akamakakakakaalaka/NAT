import sys,glob,pickle,json,numpy as np,os
sys.path.insert(0,''+__import__('os').environ.get('SRCID_DIR','.')+'')
from concurrent.futures import ProcessPoolExecutor
def job(p):
    import match
    d=pickle.load(open(p,'rb')); res=[]
    for k,b in d['samples'].items():
        x=(np.frombuffer(b,np.uint8).astype(float)-128)/128
        if (x==-1).mean()>0.3: continue
        for ti,(r,s,o) in match.score(x).items():
            if r>0.7: res.append(dict(game=d['name'],artists=list(d.get('artists',{})),sample=k,len=len(b),target=ti,score=r,stretch=s,offset=o))
    return res
if __name__=='__main__':
    ps=sorted(glob.glob('/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad/gaxsim/data/*.pkl'))
    out=[]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv)>1 else 8) as ex:
        for r in ex.map(job,ps): out+=r
    json.dump(out,open('hits_gax.json','w'),indent=0); print(len(out))
