import sys,os,json,re,glob,struct,subprocess
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from gamemap import G
T='/home/user/NAT/tools/gbarun'
def run(gdir, frames=9000, mode=['--keys','trace/empty.keys']):
    P=json.load(open(f'trace/{re.sub(r"\W","_",gdir)}.prints.json')); base,stride=P['base'],P['stride']; slots=16; W=slots*stride//4
    tag=re.sub(r'\W','',gdir)[:10]
    def seq(f,n,extra):
        o=f'test/te_{tag}.bin'
        subprocess.run([T,f,str(n),'--watch',o,hex(base),str(W)]+extra,check=True)
        raw=open(o,'rb').read(); v=struct.unpack('<%dI'%(len(raw)//4),raw)
        d={}
        for fr in range(len(v)//W):
            for i in range(slots):
                x=v[fr*W+i*stride//4]
                if 0x08000000<=x<0x0a000000: d.setdefault(x,fr)
        return d
    g=seq(glob.glob('roms/'+G[gdir])[0],frames,mode)
    best=None
    for n,addrs in P['songs'].items():
        k=len(set(addrs)&set(g))
        if best is None or k>best[0]: best=(k,n)
    k,n=best
    if k<30: return gdir, None
    r=seq(f'gsf/{gdir}/{n}.minigsf',3000,[])
    c=sorted(set(g)&set(r),key=lambda x:r[x]); xr=np.array([r[x] for x in c]); xg=np.array([g[x] for x in c])
    d=xg-xr; med=np.median(d); inl=np.abs(d-med)<=2
    if inl.sum()>10: slope=np.polyfit(xr[inl],xg[inl],1)[0]
    else: slope=np.polyfit(xr,xg,1)[0]
    return gdir,(n,len(c),round(float(slope),4),int(np.percentile(d,90)-np.percentile(d,10)),round(float(inl.mean()),3))
if __name__=='__main__':
    for g in sys.argv[1:]:
        print(run(g)); sys.stdout.flush()
