import os,sys,json
os.environ['SBM_ONLY']='23'
S=''+__import__('os').environ.get('SRCID_DIR','.')+''; sys.path.insert(0,S)
from concurrent.futures import ProcessPoolExecutor
import scanlib,scan_mods,scan_vgm,scan_joshw
def run(kind,W):
    pre={json.loads(l)['_path'] for l in open(f'{S}/pre23_{kind}.jsonl')}
    out=f'{S}/s23_{kind}.jsonl'; done=set()
    if os.path.exists(out): done={json.loads(l)['_path'] for l in open(out)}
    if kind=='mods':
        items=[dict(i,_x=1) for i in json.load(open(S+'/cat/gamemods.json')) if i['path'] in pre and i['path'] not in done]
        f=lambda: ((scanlib._job,[(i,scan_mods.extract) for i in items]))
    elif kind=='vgm': items=[i for i in scan_vgm.games() if i['path'] in pre and i['path'] not in done]; f=lambda:(scan_vgm.job,items)
    else: items=[i for i in scan_joshw.items() if i['path'] in pre and i['path'] not in done]; f=lambda:(scan_joshw.job,items)
    fn,args=f(); print(kind,len(items),flush=True)
    with ProcessPoolExecutor(W) as ex, open(out,'a') as fo:
        for r in ex.map(fn,args): fo.write(json.dumps(r)+'\n'); fo.flush()
if __name__=='__main__':
    for k in sys.argv[2:]: run(k,int(sys.argv[1]))
