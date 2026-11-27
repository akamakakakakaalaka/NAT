import sys,os
import sys,glob,subprocess,struct,os,collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gamemap import G
T='/home/user/NAT/tools/gbarun'
def snap(gsf, frames, region, tag):
    a,l=region; outs=[]
    args=[T,gsf,str(max(frames)+1)]
    for f in frames:
        o=f'trace/{tag}_{f:05d}_{a:08x}.bin'; outs.append(o); args+=['--dump',str(f),hex(a),hex(l),o]
    subprocess.run(args,check=True)
    return [struct.unpack('<%dI'%(l//4),open(o,'rb').read()) for o in outs]
def find(gdir, tag):
    files=sorted(glob.glob(f'gsf/{gdir}/*.minigsf'))
    gsf=files[len(files)//3]
    res=collections.Counter()
    for region in [(0x03000000,0x8000),(0x02000000,0x40000)]:
        fr=[60,90,120,150,180,240]
        S=snap(gsf,fr,region,tag)
        n=len(S[0])
        for i in range(n):
            vals=[s[i] for s in S]
            if all(0x08000000<=v<0x0a000000 for v in vals) and len(set(vals))>=3:
                res[region[0]+4*i]+=1
    addrs=sorted(res)
    # group by stride 0x74
    best=None
    for a in addrs:
        k=sum(1 for b in addrs if (b-a)%0x74==0 and 0<=b-a<0x74*16)
        if best is None or k>best[1]: best=(a,k)
    return gsf, [hex(a) for a in addrs], best
if __name__=='__main__':
    for g in sys.argv[1:]:
        gsf,addrs,best=find(g, g[:6].replace(' ','_'))
        print(g, '| changing ROM-pointer words:', addrs[:24], '| best stride-0x74 base:', hex(best[0]) if best else None, best[1] if best else '')
